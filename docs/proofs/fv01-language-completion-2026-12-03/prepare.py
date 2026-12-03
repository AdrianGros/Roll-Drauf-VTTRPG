"""Commit-only FV01 language-completion overlay, preserving the checked live image and its artwork.

The existing source-overlay helper supplies source hashing; the existing release tool supplies
backup/schema and guarded activation. This script prepares the reviewed diagnostics, shared-reader and canonical-term display slice.
"""
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys


REPO = Path(__file__).resolve().parents[3]
BASE_SOURCE = "70830c612b43e083f37a46c0067c0cc106aeeba2"
BASE_IMAGE = "sha256:fa626e899fbf21a3aab3e5817f42e61111303afd349306f99d43be5aaa09673b"
APP_FILES = ['vtt/characters/srd_party.py', 'vtt/rules_content/srd-5.2.1-en/generated/creator-display.json', 'vtt/static/css/srd-party.css', 'vtt/static/css/srd-progression.css', 'vtt/static/i18n/ui.de.json', 'vtt/static/i18n/ui.en.json', 'vtt/static/js/srd-creator.js', 'vtt/static/js/srd-inventory-ui.js', 'vtt/static/js/srd-progression-ui.js', 'vtt/static/js/srd-rules-display.js', 'vtt/static/js/srd-shared-ui.js', 'vtt/static/js/ui-catalog.js', 'vtt/templates/character-sheet.html', 'vtt/templates/shared-sheet.html', 'vtt/templates/srd-creator.html']


spec = importlib.util.spec_from_file_location(
    "checked_source_overlay", REPO / "docs/proofs/night-book-surfaces-2026-11-27/prepare.py")
overlay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(overlay)


def release_verdict():
    sys.path.insert(0, str(REPO))
    from tools import gauntlet

    return gauntlet.release_verdict()


def checked_inputs():
    verdict = release_verdict()
    assert not overlay.output(["git", "status", "--porcelain", "--", "vtt", "app.py", "requirements.txt"]).strip()
    app = overlay.inspect("roll-drauf-vtt-app-1")
    assert app["Image"] == BASE_IMAGE, "Running image changed; reconcile first"
    assert app["Config"]["Labels"]["org.opencontainers.image.revision"] == BASE_SOURCE
    commit = overlay.output(["git", "rev-parse", "HEAD"], text=True).strip()
    changed = overlay.output(["git", "diff", "--name-only", BASE_SOURCE, commit,
                              "--", "vtt", "app.py", "requirements.txt"], text=True).splitlines()
    assert changed == APP_FILES, "Only the reviewed FV01 language-completion files belong in this overlay"
    display_path = "vtt/rules_content/srd-5.2.1-en/generated/creator-display.json"
    pins = json.loads((REPO / display_path).read_text())["sourceHashes"]
    extra = sorted({*APP_FILES, display_path, *pins, "vtt/static/i18n/ui.de.json", "vtt/static/i18n/ui.en.json"})
    baseline = overlay.source_hashes(extra)
    assert all(baseline.get(path) == digest for path, digest in pins.items())
    assert all(hashlib.sha256(overlay.output(["git", "show", f"{BASE_SOURCE}:{path}"])).hexdigest() == digest
               for path, digest in baseline.items()), "Live source drifted from the recorded source"
    return verdict, app, commit, extra, baseline


def other_services():
    before = {}
    for container in overlay.output(["docker", "ps", "-q"], text=True).splitlines():
        item = overlay.inspect(container)
        if item["Name"].startswith("/roll-drauf-vtt-") and item["Name"] != "/roll-drauf-vtt-app-1":
            before[item["Name"]] = {"id": item["Id"], "started_at": item["State"]["StartedAt"]}
    return before


def create_build(app, commit):
    directory = Path("/srv/migration/2026-12-03/fv01-language-completion") / commit[:9]
    directory.mkdir(parents=True, exist_ok=True)
    directory.chmod(0o700)
    assert not (directory / "release.json").exists(), "Resume the existing release record"
    prior = "roll-drauf-vtt-app:fv01-language-completion-rollback-fa626e899fbf"
    subprocess.run(["docker", "tag", BASE_IMAGE, prior], check=True)
    image = f"roll-drauf-vtt-app:fv01-language-completion-20261203-{commit[:9]}"
    manifest = {}
    for path in APP_FILES:
        target = directory / "build/files" / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO / path, target)
        manifest[path] = hashlib.sha256(target.read_bytes()).hexdigest()
    (directory / "build/Dockerfile").write_text(
        f'FROM {prior}\nCOPY files/ /app/\nLABEL org.opencontainers.image.revision="{commit}"\n'
        f'LABEL de.roll-drauf.feedback-program.base-image="{BASE_IMAGE}"\n')
    compose_files = app["Config"]["Labels"]["com.docker.compose.project.config_files"].split(",")
    assert compose_files == ["/srv/migration/2026-10-07/setup/production.compose.json",
                             "/srv/migration/2026-10-07/setup/production.duck-species.override.yml"]
    shutil.copy2(compose_files[1], directory / "previous.override.yml")
    return directory, prior, image, manifest, compose_files


def verify_image(directory, image, extra, manifest):
    actual = overlay.source_hashes(extra, image)
    expected = {path: hashlib.sha256((REPO / path).read_bytes()).hexdigest() for path in actual}
    wrong = [path for path in actual if actual[path] != expected[path]]
    assert not wrong and all(actual.get(path) == digest for path, digest in manifest.items())
    with (directory / "factory-check.log").open("w") as log:
        subprocess.run(["docker", "run", "--rm", "--network", "none", "--entrypoint", "python", image,
                        "-c", 'import warnings;warnings.filterwarnings("ignore");from vtt import create_app;create_app("testing");from vtt.rules_content.creator_locale import load_creator_display;assert len(load_creator_display()["names"])==847;assert len(load_creator_display()["terms"])==150;assert len(load_creator_display()["speciesOptionDescriptions"])==6;print("Factory and reviewed display OK")'],
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    return {"checked": len(actual), "mismatches": wrong}


def main():
    verdict, app, commit, extra, baseline = checked_inputs()
    directory, prior, image, manifest, compose_files = create_build(app, commit)
    record = {"commit": commit, "base_source": BASE_SOURCE, "running_revision_label": BASE_SOURCE,
              "image": image, "base_image_id": BASE_IMAGE, "prior_image": prior, "overlay_manifest": manifest,
              "compose_project": app["Config"]["Labels"]["com.docker.compose.project"],
              "compose_files": compose_files, "other_services_before": other_services(),
              "prepared_at": datetime.now(timezone.utc).isoformat(), "release_gate": verdict,
              "verification_scope": "all shipped Python/JS/CSS/HTML, app.py, requirements.txt, 64 pinned rules inputs and creator overlay; artwork inherited unchanged",
              "baseline_source_verification": {"checked": len(baseline), "mismatches": []}}
    overlay.save(directory, record)
    subprocess.run(["docker", "build", "--network", "none", "-t", image, str(directory / "build")], check=True)
    record["built_source_verification"] = verify_image(directory, image, extra, manifest)
    record["image_id"] = overlay.inspect(image)["Id"]
    overlay.save(directory, record)
    print(json.dumps({"release_directory": str(directory), "image": image,
                      "verified_source_files": record["built_source_verification"]["checked"]}))


if __name__ == "__main__":
    main()
