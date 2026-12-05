"""FV05 B native tile transforms on the server validator (token ``tile-transform``).

Shared accept/refuse cases (tests/fixtures/fv05-tile-transform-cases.json, also run
through the browser validator), refusal before any decode, minimal-version writing
and byte identity of untransformed documents. Synthetic builtin ids only.
"""
import base64
import copy
import hashlib
import json
from pathlib import Path

import pytest
from PIL import Image

from vtt import mapmaker_document as md

SHARED = json.loads((Path(__file__).parent / "fixtures" / "fv05-tile-transform-cases.json").read_text(encoding="utf-8"))
GATE_REASONS = {"capability_inconsistent", "capability_unsupported", "version_unsupported", "requires_invalid"}


def build(case):
    doc = copy.deepcopy(SHARED["base"])
    doc.update(copy.deepcopy(case.get("set", {})))
    if "transforms" in case:
        doc["layers"][0]["transforms"] = copy.deepcopy(case["transforms"])
    if case.get("poison"):
        doc["assets"] = [copy.deepcopy(SHARED["poison_asset"])]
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


@pytest.mark.parametrize("case", SHARED["cases"], ids=lambda case: case["id"])
def test_shared_tile_transform_case(case, decode_calls):
    doc = build(case)
    before = json.dumps(doc, sort_keys=True)
    expect = case["expect"]
    if expect["ok"]:
        result, data = md.normalize_document(doc)
        assert json.loads(data.decode("utf-8")) == result
        assert result["version"] == expect["version"]
        if expect["version"] == 2:
            assert result["requires"] == [SHARED["token"]]
            assert list(result)[:3] == ["format", "version", "requires"]
        else:
            assert "requires" not in result
        layer = result["layers"][0]
        assert layer.get("transforms") == expect["transforms"]
        # Palette and cells keep the original asset ids and triples.
        assert layer["palette"] == SHARED["base"]["layers"][0]["palette"]
        assert layer["cells"] == SHARED["base"]["layers"][0]["cells"]
    else:
        with pytest.raises(md.InvalidDocument) as info:
            md.normalize_document(doc)
        assert info.value.reason == expect["reason"]
        assert list(info.value.tokens) == expect.get("tokens", [])
        if expect["reason"] in GATE_REASONS:
            assert decode_calls == [], decode_calls
    assert json.dumps(doc, sort_keys=True) == before


def test_untransformed_and_declared_unused_documents_write_identical_v1_bytes():
    legacy = build({})
    _, legacy_bytes = md.normalize_document(legacy)
    declared = build({"set": {"version": 2, "requires": [SHARED["token"]]}, "transforms": []})
    _, declared_bytes = md.normalize_document(declared)
    assert declared_bytes == legacy_bytes
    # Re-normalizing the stored v1 output is a fixed point.
    again, again_bytes = md.normalize_document(json.loads(legacy_bytes))
    assert again_bytes == legacy_bytes and again["version"] == 1


def test_transformed_output_is_a_fixed_point_and_refused_by_an_r0_reader(decode_calls):
    doc = build({"set": {"version": 2, "requires": [SHARED["token"]]}, "transforms": [3, 0, 5, 0, 0, 2]})
    result, data = md.normalize_document(doc)
    assert result["layers"][0]["transforms"] == [0, 0, 2, 3, 0, 5]
    again, again_bytes = md.normalize_document(json.loads(data))
    assert again_bytes == data
    # The delivered R0 image has an empty registry: it refuses by token name before any decode
    # instead of stripping the transforms (stored bytes stay untouched).
    stored = json.loads(data)
    stored["assets"] = [copy.deepcopy(SHARED["poison_asset"])]
    decode_calls.clear()
    with pytest.raises(md.InvalidDocument) as info:
        md.normalize_document(stored, registry={})
    assert info.value.reason == "capability_unsupported" and info.value.tokens == (SHARED["token"],)
    assert decode_calls == []


def test_registry_lists_exactly_the_implemented_token_and_stays_immutable():
    assert dict(md.CAPABILITIES) == {"label-arc": (("label", "arc"),), "label-tracking": (("label", "tracking"),), "path-mouth": (("path", "mouth"),), "path-nodes": (("point", "round"),), "path-places": (("path", "places"),), SHARED["token"]: (("tiles", "transforms"),),
                                     "path-style": (("path", "dash"), ("path", "color"), ("path", "material", "trail"), ("path", "material", "border"))}
    with pytest.raises(TypeError):
        md.CAPABILITIES["x-probe"] = (("label", "probe"),)
    for token in ("x-probe", "asset-sheet", "label-future", "zz-future"):
        with pytest.raises(md.InvalidDocument) as info:
            md.check_capabilities({"format": "rd-mapmaker", "version": 2, "requires": [token]})
        assert info.value.reason == "capability_unsupported"
