"""Commit-only FV05 grid and tile-transform overlay, preserving the checked live image and its artwork.

The existing source-overlay helper supplies source hashing; the existing release tool supplies
backup/schema and guarded activation. This script prepares the reviewed field-count sizing and native tile-cell transforms.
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
BASE_SOURCE = "31da21ab02133a17547f1b4c6ad17595db7741a3"
BASE_IMAGE = "sha256:f1c5e4bed7a2ab50e79c8089d0f188e02cda4158c77fd174c3c3d48bee851929"
APP_FILES = ['vtt/mapmaker_document.py', 'vtt/static/i18n/ui.de.json', 'vtt/static/i18n/ui.en.json', 'vtt/static/js/ui-catalog.js', 'vtt/static/mapmaker/index.html', 'vtt/static/mapmaker/js/app.js', 'vtt/static/mapmaker/js/credits.js', 'vtt/static/mapmaker/js/document.js', 'vtt/static/mapmaker/js/render.js', 'vtt/static/mapmaker/js/stamps.js', 'vtt/static/mapmaker/js/starter.js', 'vtt/static/mapmaker/js/ui.js']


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
    assert changed == APP_FILES, "Only the reviewed FV05 grid and tile-transform files belong in this overlay"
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
    directory = Path("/srv/migration/2026-12-04/fv05-prototype-grids") / commit[:9]
    directory.mkdir(parents=True, exist_ok=True)
    directory.chmod(0o700)
    assert not (directory / "release.json").exists(), "Resume the existing release record"
    prior = "roll-drauf-vtt-app:fv05-prototype-grids-rollback-f1c5e4bed7a2"
    subprocess.run(["docker", "tag", BASE_IMAGE, prior], check=True)
    image = f"roll-drauf-vtt-app:fv05-prototype-grids-20261204-{commit[:9]}"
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
