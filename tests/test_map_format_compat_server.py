"""R0 map-format compatibility gate on the server validator.

Shared capability cases (tests/fixtures/map_format/compat_cases.json), zero
decode before a gate refusal, the empty immutable production registry, the
unchanged public library response, and the exact pre-R0 C1 legacy results that
root captured from the assigned base (legacy/assigned-base.json, read only).
"""
import base64
import copy
import hashlib
import inspect
import json
from pathlib import Path
from types import MappingProxyType

import pytest
from PIL import Image

from vtt import mapmaker_document as md

FIXTURES = Path(__file__).parent / "fixtures" / "map_format"
SHARED = json.loads((FIXTURES / "compat_cases.json").read_text(encoding="utf-8"))
LEGACY = json.loads((FIXTURES / "legacy" / "assigned-base.json").read_text(encoding="utf-8"))
PROBE = MappingProxyType({token: tuple(tuple(row) for row in rows) for token, rows in SHARED["probe_registry"].items()})


def build(case):
    doc = copy.deepcopy(SHARED["base"])
    for key in case.get("unset", []):
        doc.pop(key, None)
    doc.update(copy.deepcopy(case.get("set", {})))
    doc["layers"][0]["items"][0].update(case.get("label_extra", {}))
    if case.get("poison"):
        doc["layers"].append(copy.deepcopy(SHARED["poison"]["layer"]))
        doc["assets"] = [dict(SHARED["poison"]["asset"], **case.get("asset_extra", {}))]
    return doc


@pytest.fixture
def decode_calls(monkeypatch):
    calls = []

    def spy(name, original):
        def wrapper(*args, **kwargs):
            calls.append(name)
            return original(*args, **kwargs)
        return wrapper

    monkeypatch.setattr(md.base64, "b64decode", spy("b64decode", base64.b64decode))
    monkeypatch.setattr(md.hashlib, "sha256", spy("sha256", hashlib.sha256))
    monkeypatch.setattr(md.Image, "open", spy("Image.open", Image.open))
    return calls


def test_production_registry_is_scoped_immutable_and_matches_the_snapshot():
    snapshot = json.loads((FIXTURES / "capabilities.json").read_text(encoding="utf-8"))
    assert snapshot == {"label-arc": [["label", "arc"]], "label-tracking": [["label", "tracking"]], "path-mouth": [["path", "mouth"]], "path-nodes": [["point", "round"]], "path-places": [["path", "places"]], "path-style": [["path", "dash"], ["path", "color"], ["path", "material", "trail"], ["path", "material", "border"]], "tile-transform": [["tiles", "transforms"]]}
    assert {token: [list(row) for row in rows] for token, rows in md.CAPABILITIES.items()} == snapshot
    assert isinstance(md.CAPABILITIES, MappingProxyType)
    with pytest.raises(TypeError):
        md.CAPABILITIES["x-probe"] = (("label", "probe"),)
    # The probe registry is an internal keyword-only argument; endpoints pass one positional document.
    parameter = inspect.signature(md.normalize_document).parameters["registry"]
    assert parameter.kind is inspect.Parameter.KEYWORD_ONLY and parameter.default is md.CAPABILITIES


@pytest.mark.parametrize("case", SHARED["cases"], ids=lambda case: case["id"])
def test_shared_capability_case(case, decode_calls):
    registry = PROBE if case["registry"] == "probe" else md.CAPABILITIES
    doc = build(case)
    before = json.dumps(doc, sort_keys=True)
    expect = case["expect"]
    if expect["ok"]:
        result, data = md.normalize_document(doc, registry=registry)
        # Production and probe readers emit only version 1; nothing re-emits requires.
        assert result["version"] == 1 and "requires" not in result
        assert json.loads(data.decode("utf-8")) == result
    else:
        with pytest.raises(md.InvalidDocument) as info:
            md.normalize_document(doc, registry=registry)
        assert info.value.reason == expect["reason"]
        assert list(info.value.tokens) == expect.get("tokens", [])
        if expect["reason"] == "invalid":
            assert decode_calls, "control row must reach the existing image decode"
        else:
            assert decode_calls == [], decode_calls  # refused before any base64/hash/PIL call
            message = md.GATE_MESSAGE
            if expect["reason"] == "requires_invalid":
                message = "Die Funktionsliste („requires“) der Karte ist ungültig."
            elif expect["reason"] == "capability_inconsistent":
                message = "Die Karte ist widersprüchlich: Angaben einer neueren Version fehlen oder passen nicht zur Versionsnummer."
            elif expect["reason"] == "capability_unsupported":
                tokens = expect.get("tokens", [])
                summary = ", ".join(tokens[:3]) + (f" +{len(tokens) - 3}" if len(tokens) > 3 else "")
                message = (f"Diese Karte nutzt Funktionen einer neueren Kartenwerkstatt ({summary}). "
                           "Sie wurde nicht geöffnet und bleibt unverändert gespeichert.")
            assert str(info.value) == message
    assert json.dumps(doc, sort_keys=True) == before  # the input is never mutated


def test_gate_reads_only_header_keys_and_bounded_tokens():
    class Tripwire(dict):
        def __getitem__(self, key):
            if key not in ("format", "version", "requires"):
                raise AssertionError(f"gate read {key!r}")
            return super().__getitem__(key)

        def get(self, key, default=None):
            if key not in ("format", "version", "requires"):
                raise AssertionError(f"gate read {key!r}")
            return super().get(key, default)

    doc = Tripwire(format="rd-mapmaker", version=2, requires=["zz-future"], layers="never read", assets="never read")
    with pytest.raises(md.InvalidDocument) as info:
        md.check_capabilities(doc)
    assert info.value.reason == "capability_unsupported" and info.value.tokens == ("zz-future",)
    assert md.check_capabilities(Tripwire(format="rd-mapmaker", version=1, layers="never read")) == (1, ())


def test_production_never_accepts_any_token_and_errors_keep_existing_classes():
    for token in ("x-probe", "label-text", "path-material", "zz-future"):
        with pytest.raises(md.InvalidDocument) as info:
            md.check_capabilities({"format": "rd-mapmaker", "version": 2, "requires": [token]})
        assert info.value.reason == "capability_unsupported" and isinstance(info.value, ValueError)
    # Existing checks keep reason "invalid" and their own message.
    with pytest.raises(md.InvalidDocument) as info:
        md.normalize_document({"format": "rd-mapmaker", "version": 1, "size": {"w": 1, "h": 1}, "layers": []})
    assert info.value.reason == "invalid" and info.value.tokens == ()


@pytest.mark.parametrize(("tokens", "summary"), [
    (["zz-future"], "zz-future"),
    (["a", "b", "c", "d"], "a, b, c +1"),
])
def test_public_capability_refusal_names_bounded_tokens_before_decode(tokens, summary, decode_calls):
    raw = {"format": "rd-mapmaker", "version": 2, "requires": tokens,
           "assets": [{"png": "data:image/png;base64,!!!!"}]}
    with pytest.raises(md.InvalidDocument) as info:
        md.normalize_document(raw)
    assert info.value.reason == "capability_unsupported" and info.value.tokens == tuple(tokens)
    assert str(info.value) == (
        f"Diese Karte nutzt Funktionen einer neueren Kartenwerkstatt ({summary}). "
        "Sie wurde nicht geöffnet und bleibt unverändert gespeichert.")
    assert decode_calls == []


@pytest.mark.parametrize("case", LEGACY["cases"], ids=lambda case: case["id"])
def test_legacy_c1_normalized_values_and_encoded_bytes_are_unchanged(case):
    source = copy.deepcopy(case["input"])
    result, data = md.normalize_document(source)
    assert result == case["normalized"]
    assert data == case["encoded_utf8"].encode("utf-8")
    assert hashlib.sha256(data).hexdigest() == case["encoded_sha256"]
    assert source == case["input"]


def test_library_save_of_a_newer_document_keeps_the_public_response_and_quota(library):  # noqa: F811
    from tests.test_mapmaker_library import API, used

    _, users, clients, _ = library
    client, headers = clients[0]
    doc = build({"set": {"version": 2, "requires": ["zz-future"]}, "poison": True})
    before = used(users[0])
    response = client.post(API, json={"document": doc}, headers=headers)
    assert response.status_code == 400
    body = response.get_json()
    assert body == {
        "error": "Diese Karte nutzt Funktionen einer neueren Kartenwerkstatt (zz-future). Sie wurde nicht geöffnet und bleibt unverändert gespeichert.",
        "code": "invalid_document",
    }
    assert used(users[0]) == before


from tests.test_mapmaker_library import library  # noqa: E402,F401
