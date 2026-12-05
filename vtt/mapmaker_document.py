"""Bounded server validation of the editor's rd-mapmaker v1 interchange format.

Keep limits in step with static/mapmaker/js/document.js. Only normalized fields
are stored; image URLs, arbitrary paths and executable content are not accepted.

Own images are embedded per project in the optional ``assets`` list: decoded
single-frame PNG bytes only, identified by ``custom:<sha256 of the PNG bytes>``.
They are never published as global assets; documents without ``assets`` keep
exactly their previous normalized form.
"""

import base64
import binascii
from functools import lru_cache
import hashlib
import io
import json
import math
from pathlib import Path
import re
from types import MappingProxyType

from PIL import Image

MAX_PROJECT_BYTES = 50 * 1024 * 1024
MAX_TILES = 65536
MAX_TILE_PALETTE = 256
PREFIX = "data:image/png;base64,"
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")

# Project-bound own PNG images (document.js LIMITS.customAsset*).
MAX_CUSTOM_ASSETS = 32
MAX_CUSTOM_ASSET_BYTES = 4 * 1024 * 1024
MAX_CUSTOM_TOTAL_BYTES = 12 * 1024 * 1024
MAX_CUSTOM_SIDE = 2048
MAX_CUSTOM_PIXELS = 8_000_000
CUSTOM_ID = re.compile(r"custom:[0-9a-f]{64}")
ASSET_STYLES = ("pixel", "painted", "ink", "other")
ASSET_PERSPECTIVES = ("top", "side", "isometric", "other")
LABEL_FAMILIES = ("cinzel", "badscript", "literata")
# Base64 text of the largest accepted PNG; checked before decoding.
MAX_CUSTOM_DATA_URL = len(PREFIX) + 4 * math.ceil(MAX_CUSTOM_ASSET_BYTES / 3)


# Map-format capability gate (document.js CAPABILITIES). The production registry
# lists only fully implemented tokens with their gated (scope, key) rows and is
# immutable; it is never extended from a request, document or setting. Output is
# version 1 unless a token's field is actually emitted.
TILE_TRANSFORM = "tile-transform"
PATH_STYLE = "path-style"
PATH_NODES = "path-nodes"
CAPABILITIES = MappingProxyType({
    "path-mouth": (("path", "mouth"),),
    "path-places": (("path", "places"),),
    "label-arc": (("label", "arc"),),
    "label-tracking": (("label", "tracking"),),
    PATH_NODES: (("point", "round"),),
    TILE_TRANSFORM: (("tiles", "transforms"),),
    PATH_STYLE: (("path", "dash"), ("path", "color"), ("path", "material", "trail"), ("path", "material", "border")),
})
GATE_MESSAGE = "Kein unterstütztes Roll-Drauf-Kartenprojekt (Version 1)."
MAX_REQUIRES = 16
TOKEN = re.compile(r"[a-z][a-z0-9-]{0,31}")
# Gated rows (production or internal probe) may only name these containers.
PROBE_SCOPES = ("label", "asset", "tiles", "path", "point")
MAX_SCAN_LAYERS = 32
MAX_SCAN_ITEMS = 2000
NEWER_REASONS = ("version_unsupported", "capability_unsupported")


class InvalidDocument(ValueError):
    """Refused document. ``reason``/``tokens`` are internal; str(error) stays the public message."""

    def __init__(self, message, reason="invalid", tokens=()):
        super().__init__(message)
        self.reason = reason
        self.tokens = tuple(tokens)


def _refuse_capability(reason, tokens=()):
    message = GATE_MESSAGE
    if reason == "requires_invalid":
        message = "Die Funktionsliste („requires“) der Karte ist ungültig."
    elif reason == "capability_inconsistent":
        message = "Die Karte ist widersprüchlich: Angaben einer neueren Version fehlen oder passen nicht zur Versionsnummer."
    elif reason == "capability_unsupported":
        summary = ", ".join(tokens[:3]) + (f" +{len(tokens) - 3}" if len(tokens) > 3 else "")
        message = (f"Diese Karte nutzt Funktionen einer neueren Kartenwerkstatt ({summary}). "
                   "Sie wurde nicht geöffnet und bleibt unverändert gespeichert.")
    raise InvalidDocument(message, reason, tokens)


def _declared_capabilities(requires):
    if type(requires) is not list or not 1 <= len(requires) <= MAX_REQUIRES:
        _refuse_capability("requires_invalid")
    for token in requires:
        if type(token) is not str or len(token) > 32 or not TOKEN.fullmatch(token):
            _refuse_capability("requires_invalid")
    if any(a >= b for a, b in zip(requires, requires[1:], strict=False)):
        _refuse_capability("requires_invalid")
    return tuple(requires)


def check_capabilities(raw, registry=CAPABILITIES):
    """Read only the three header keys and at most16short tokens, before any decode."""
    if not isinstance(raw, dict) or raw.get("format") != "rd-mapmaker":
        _refuse_capability("format_invalid")
    version = raw.get("version")
    if type(version) is not int or version < 1:
        _refuse_capability("format_invalid")
    if version > 2:
        _refuse_capability("version_unsupported")
    if version == 1:
        if "requires" in raw:
            _refuse_capability("capability_inconsistent")
        return 1, ()
    requires = _declared_capabilities(raw.get("requires"))
    unknown = tuple(token for token in requires if token not in registry)
    if unknown:
        _refuse_capability("capability_unsupported", unknown)
    return 2, requires


def _undeclared_probe_rows(registry, declared):
    rows = []
    for token, entries in registry.items():
        for row in entries:
            if len(row) not in (2, 3) or row[0] not in PROBE_SCOPES:
                raise ValueError("unsupported probe scope or row")
            if token not in declared:
                rows.append(row)
    return rows


def _item_probe_items(layers, kind):
    if type(layers) is not list:
        return
    budget = MAX_SCAN_ITEMS
    for layer in layers[:MAX_SCAN_LAYERS]:
        if type(layer) is not dict or layer.get("kind") != kind or type(layer.get("items")) is not list:
            continue
        for item in layer["items"][:budget]:
            if type(item) is dict:
                yield item
        budget -= min(budget, len(layer["items"]))


def _point_probe_entries(layers):
    for item in _item_probe_items(layers, "paths"):
        if type(item.get("points")) is list:
            for point in item["points"][:128]:
                if type(point) is dict:
                    yield point


def _asset_probe_entries(raw):
    assets = raw.get("assets")
    if type(assets) is list:
        for entry in assets[:MAX_CUSTOM_ASSETS]:
            if type(entry) is dict:
                yield entry


def _tile_layers(layers):
    if type(layers) is list:
        for layer in layers[:MAX_SCAN_LAYERS]:
            if type(layer) is dict and layer.get("kind") == "tiles":
                yield layer


def _scan_gated_keys(raw, declared, registry):
    """Bounded scan before any decode: an undeclared gated key is refused, never stripped."""
    rows = _undeclared_probe_rows(registry, declared)
    if not rows:
        return
    containers = (("label", _item_probe_items(raw.get("layers"), "labels")), ("asset", _asset_probe_entries(raw)),
                  ("tiles", _tile_layers(raw.get("layers"))), ("path", _item_probe_items(raw.get("layers"), "paths")),
                  ("point", _point_probe_entries(raw.get("layers"))))
    for scope, entries in containers:
        for container in entries:
            if any(row[0] == scope and row[1] in container and (len(row) == 2 or container[row[1]] == row[2]) for row in rows):
                _refuse_capability("capability_inconsistent")


def require(condition, message):
    if not condition:
        raise InvalidDocument(message)


def number(value, low, high):
    require(type(value) in (int, float) and math.isfinite(value) and low <= value <= high,
            "Ungültige Zahl im Kartenprojekt.")
    return value


def integer(value, low, high):
    require(type(value) is int, "Ganzzahl erwartet.")
    return number(value, low, high)


def text(value, limit, fallback=""):
    require(value is None or isinstance(value, str), "Text erwartet.")
    return CONTROL.sub("", value or "").strip()[:limit] or fallback


def boolean(value):
    require(type(value) is bool, "Ja/Nein-Wert erwartet.")
    return value


def color(value):
    require(isinstance(value, str) and re.fullmatch(r"#[a-fA-F0-9]{6}", value), "Ungültige Farbe.")
    return value.lower()


@lru_cache(maxsize=1)
def known_assets():
    assets = Path(__file__).parent / "static" / "mapmaker" / "assets"
    result = {"builtin:" + name: None for name in ("compass", "pin", "mountain", "tree", "house", "castle")}
    packs = json.loads((assets / "packs.json").read_text())["packs"]
    for pack in packs:
        manifest = json.loads((assets / pack.get("palette", pack["manifest"])).read_text())
        if manifest.get("schemaVersion") == 2:
            entries = ({"id": row[0], "w": row[3], "h": row[4]} for row in manifest["rows"])
        else:
            entries = manifest["stamps"]
        for entry in entries:
            result[entry["id"]] = (entry["w"], entry["h"])
    return result


def choice(value, allowed, fallback):
    if value is None:
        return fallback
    require(isinstance(value, str) and value in allowed, "Ungültige Bildangabe.")
    return value


def custom_assets(entries):
    """Validate embedded own PNG images; returns (normalized list, {id: (w, h)})."""
    if entries is None:
        return [], {}
    require(isinstance(entries, list) and len(entries) <= MAX_CUSTOM_ASSETS,
            f"Höchstens {MAX_CUSTOM_ASSETS} eigene Bilder pro Karte erlaubt.")
    result, dims, total, pixels = [], {}, 0, 0
    for entry in entries:
        require(isinstance(entry, dict), "Ungültiges eigenes Bild.")
        png = entry.get("png")
        require(isinstance(png, str) and png.startswith(PREFIX) and len(png) <= MAX_CUSTOM_DATA_URL,
                "Eigene Bilder müssen eingebettete PNG-Daten bis 4 MiB sein.")
        width = integer(entry.get("width"), 1, MAX_CUSTOM_SIDE)
        height = integer(entry.get("height"), 1, MAX_CUSTOM_SIDE)
        pixels += width * height
        require(pixels <= MAX_CUSTOM_PIXELS, "Eigene Bilder haben zusammen mehr als 8 Millionen Pixel.")
        try:
            data = base64.b64decode(png[len(PREFIX):], validate=True)
        except (binascii.Error, ValueError) as error:
            raise InvalidDocument("Beschädigtes eigenes Bild.") from error
        require(len(data) <= MAX_CUSTOM_ASSET_BYTES, "Ein eigenes Bild ist größer als 4 MiB.")
        total += len(data)
        require(total <= MAX_CUSTOM_TOTAL_BYTES, "Eigene Bilder sind zusammen größer als 12 MiB.")
        identity = "custom:" + hashlib.sha256(data).hexdigest()
        require(entry.get("id") == identity and identity not in dims,
                "Kennung eines eigenen Bilds passt nicht zu seinen Bilddaten oder ist doppelt.")
        try:
            with Image.open(io.BytesIO(data)) as image:
                require(image.format == "PNG" and image.size == (width, height)
                        and getattr(image, "n_frames", 1) == 1, "Eigenes Bild ist kein einzelnes PNG der angegebenen Größe.")
                image.verify()
            with Image.open(io.BytesIO(data)) as image:
                image.load()
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            raise InvalidDocument("Beschädigtes oder ungültiges eigenes Bild.") from error
        dims[identity] = (width, height)
        result.append({"id": identity, "label": text(entry.get("label"), 80, "Eigenes Bild"),
                       "png": png, "width": width, "height": height,
                       "style": choice(entry.get("style"), ASSET_STYLES, "other"),
                       "perspective": choice(entry.get("perspective"), ASSET_PERSPECTIVES, "top"),
                       "source": text(entry.get("source"), 200),
                       "license": text(entry.get("license"), 120)})
    return result, dims


def _tile_transforms(value, occupied, declared):
    """``transforms: [col, row, t, …]`` of one tile layer → row-major list of nonzero cells."""
    # Defence in depth: the gated-key scan already refused undeclared keys before any decode.
    if TILE_TRANSFORM not in declared:
        _refuse_capability("capability_inconsistent")
    message = "Ungültige Kacheldrehungen."
    require(isinstance(value, list) and len(value) % 3 == 0 and len(value) <= 3 * len(occupied), message)
    seen = {}
    for i in range(0, len(value), 3):
        col, row, turn = value[i:i + 3]
        require(all(type(v) is int for v in (col, row, turn)) and 1 <= turn <= 7
                and (col, row) in occupied and (col, row) not in seen, message)
        seen[(col, row)] = turn
    result = []
    for (col, row), turn in sorted(seen.items(), key=lambda entry: (entry[0][1], entry[0][0])):
        result.extend((col, row, turn))
    return result


def normalize_document(raw, *, registry=CAPABILITIES):
    # ``registry`` is an internal test seam only; endpoints never pass it.
    _, declared = check_capabilities(raw, registry)
    if registry:
        _scan_gated_keys(raw, declared, registry)
    size = raw.get("size")
    require(isinstance(size, dict), "Kartengröße fehlt.")
    w, h = (integer(size.get(side), 256, 4096) for side in ("w", "h"))
    meta = raw.get("meta", {})
    sea = raw.get("sea", {})
    require(isinstance(meta, dict) and isinstance(sea, dict), "Kartenmetadaten sind ungültig.")
    result = {
        "format": "rd-mapmaker", "version": 1,
        "size": {"w": w, "h": h},
        "meta": {"title": text(meta.get("title"), 80, "Unbenannte Karte"),
                 "seed": meta.get("seed") if type(meta.get("seed")) is int else 0,
                 "created": text(meta.get("created"), 40),
                 "modified": text(meta.get("modified"), 40),
                 "showTitle": boolean(meta.get("showTitle", False))},
        "sea": {"top": color(sea.get("top", "#2f5d6e")),
                "bottom": color(sea.get("bottom", "#7fa9a8"))},
        "layers": [],
    }
    layers = raw.get("layers")
    require(isinstance(layers, list) and 1 <= len(layers) <= 32, "1 bis 32 Ebenen erwartet.")
    ids, raster_count, item_count, tile_count = set(), 0, 0, 0
    assets = known_assets()
    own_assets, own_dims = custom_assets(raw.get("assets"))

    def identifier(value):
        require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,40}", value)
                and value not in ids, "Ungültige oder doppelte Kennung.")
        ids.add(value)
        return value

    def asset(value):
        # Own images resolve only against this document's embedded list.
        known = value in own_dims if isinstance(value, str) and CUSTOM_ID.fullmatch(value) else (
            isinstance(value, str) and value in assets)
        require(known, "Unbekanntes Kartensymbol.")
        return value

    def dimensions(value):
        return own_dims[value] if value in own_dims else assets[value]

    for incoming in layers:
        require(isinstance(incoming, dict), "Ungültige Ebene.")
        kind = incoming.get("kind")
        require(kind in ("raster", "paths", "stamps", "labels", "tiles"), "Unbekannte Ebenenart.")
        layer = {"id": identifier(incoming.get("id")), "kind": kind,
                 "name": text(incoming.get("name"), 40, "Ebene"),
                 "visible": boolean(incoming.get("visible", True)),
                 "opacity": number(incoming.get("opacity", 1), 0, 1)}
        if kind == "raster":
            raster_count += 1
            require(raster_count <= 8 and raster_count * w * h <= 32000000, "Zu viele oder zu große Malebenen.")
            effects = incoming.get("effects", {})
            require(isinstance(effects, dict), "Ungültige Ebeneneffekte.")
            layer["effects"] = {"coast": boolean(effects.get("coast", False))}
            if "coastColor" in effects:
                layer["effects"]["coastColor"] = color(effects["coastColor"])
            if "coastWidth" in effects:
                layer["effects"]["coastWidth"] = number(effects["coastWidth"], 0, 16)
            png = incoming.get("png")
            require(isinstance(png, str) and png.startswith(PREFIX), "Eingebettetes PNG erwartet.")
            try:
                data = base64.b64decode(png[len(PREFIX):], validate=True)
                with Image.open(io.BytesIO(data)) as image:
                    require(image.format == "PNG" and image.size == (w, h)
                            and getattr(image, "n_frames", 1) == 1, "PNG-Größe oder Format passt nicht zur Karte.")
                    image.verify()
                with Image.open(io.BytesIO(data)) as image:
                    image.load()
            except (OSError, ValueError, binascii.Error, Image.DecompressionBombError) as error:
                raise InvalidDocument("Beschädigte oder ungültige PNG-Malebene.") from error
            layer["png"] = png
        elif kind == "tiles":
            grid = incoming.get("grid")
            require(isinstance(grid, dict), "Kachelraster fehlt.")
            size = integer(grid.get("size"), 8, 256)
            palette = incoming.get("palette")
            require(isinstance(palette, list) and len(palette) <= MAX_TILE_PALETTE
                    and all(isinstance(entry, str) for entry in palette)
                    and len(set(palette)) == len(palette), "Ungültige Kachelliste.")
            for entry in palette:
                asset(entry)
            cells = incoming.get("cells")
            require(isinstance(cells, list) and len(cells) % 3 == 0, "Ungültige Kachelzellen.")
            cols, rows = math.ceil(w / size), math.ceil(h / size)
            occupied = set()
            for i in range(0, len(cells), 3):
                col, row, index = cells[i:i + 3]
                require(all(type(v) is int for v in (col, row, index))
                        and 0 <= col < cols and 0 <= row < rows and 0 <= index < len(palette)
                        and (col, row) not in occupied, "Kachel außerhalb der Karte oder doppelt belegt.")
                occupied.add((col, row))
            tile_count += len(occupied)
            require(tile_count <= MAX_TILES, f"Höchstens {MAX_TILES} Kacheln pro Karte erlaubt.")
            layer.update(grid={"size": size}, palette=list(palette), cells=list(cells))
            if "transforms" in incoming:
                transforms = _tile_transforms(incoming["transforms"], occupied, declared)
                if transforms:
                    layer["transforms"] = transforms
        else:
            items = incoming.get("items")
            require(isinstance(items, list), "Elementliste fehlt.")
            item_count += len(items)
            require(item_count <= 2000, "Höchstens 2000 Kartenelemente erlaubt.")
            layer["items"] = []
            for entry in items:
                require(isinstance(entry, dict), "Ungültiges Kartenelement.")
                item = {"id": identifier(entry.get("id")),
                        "x": number(entry.get("x"), -w, 2*w),
                        "y": number(entry.get("y"), -h, 2*h)}
                if kind == "stamps":
                    item.update(asset=asset(entry.get("asset")), size=number(entry.get("size"), 4, 512),
                                rot=number(entry.get("rot", 0), -360, 360), flip=boolean(entry.get("flip", False)))
                    if entry.get("crop") is not None:
                        crop, dims = entry["crop"], dimensions(item["asset"])
                        require(isinstance(crop, dict) and dims is not None, "Ungültiger Bildausschnitt.")
                        c = {k: integer(crop.get(k), 0 if k in ("x", "y") else 1, 65536) for k in ("x", "y", "w", "h")}
                        require(c["x"]+c["w"] <= dims[0] and c["y"]+c["h"] <= dims[1], "Bildausschnitt liegt außerhalb des Symbols.")
                        item["crop"] = c
                elif kind == "paths":
                    require(entry.get("material") in ("road", "river", "trail", "border"), "Ungültiges Wegmaterial.")
                    if entry["material"] in ("trail", "border") or "dash" in entry or "color" in entry:
                        if PATH_STYLE not in declared:
                            _refuse_capability("capability_inconsistent")
                    if "mouth" in entry:
                        if "path-mouth" not in declared:
                            _refuse_capability("capability_inconsistent")
                        require(entry["material"] == "river" and entry["mouth"] in ("start", "end"), "Ungültige Flussmündung.")
                        item["mouth"] = entry["mouth"]
                    if "places" in entry:
                        if "path-places" not in declared:
                            _refuse_capability("capability_inconsistent")
                        links = entry["places"]
                        require(type(links) is list and len(links) <= 16, "Ungültige verknüpfte Orte.")
                        require(all(type(value) is str and re.fullmatch(r"[A-Za-z0-9_-]{1,40}", value) for value in links), "Ungültige verknüpfte Orte.")
                        require(len(set(links)) == len(links), "Ungültige verknüpfte Orte.")
                        if links:
                            item["places"] = links[:]
                    if "dash" in entry:
                        require(entry["dash"] in ("dashed", "dotted"), "Ungültiges Wegmuster.")
                        item["dash"] = entry["dash"]
                    if "color" in entry:
                        item["color"] = color(entry["color"])
                    points = entry.get("points")
                    require(isinstance(points, list) and 2 <= len(points) <= 128, "Ungültige Wegpunkte.")
                    clean_points = []
                    for index, point in enumerate(points):
                        require(isinstance(point, dict), "Ungültiger Wegpunkt.")
                        clean_point = {"x": number(point.get("x"), -2*w, 2*w), "y": number(point.get("y"), -2*h, 2*h)}
                        if "round" in point:
                            if PATH_NODES not in declared:
                                _refuse_capability("capability_inconsistent")
                            require(0 < index < len(points) - 1, "Ungültiger Wegpunkt.")
                            clean_point["round"] = number(point["round"], 0, 1)
                        clean_points.append(clean_point)
                    require(clean_points[0] == {"x": 0, "y": 0}, "Erster Wegpunkt muss 0,0 sein.")
                    item.update(material=entry["material"], width=number(entry.get("width"), 2, 80), points=clean_points, curve=boolean(entry.get("curve", False)))
                    name = text(entry.get("name"), 80)
                    if name:
                        item["name"] = name
                else:
                    label = text(entry.get("text"), 80)
                    require(entry.get("style") in ("realm", "region", "city", "town", "water", "feature"), "Ungültige Beschriftung.")
                    item.update(text=label, style=entry["style"], size=number(entry.get("size"), 8, 200),
                                rot=number(entry.get("rot", 0), -360, 360), color=color(entry.get("color", "#3b2a1a")),
                                pin=boolean(entry.get("pin", False)), place=None, symbol=None)
                    for key, token, low, high in (("tracking", "label-tracking", 0, .5), ("arc", "label-arc", -180, 180)):
                        if key in entry:
                            if token not in declared:
                                _refuse_capability("capability_inconsistent")
                            item[key] = number(entry[key], low, high)
                            if key == "arc":
                                require(int(item[key]) == item[key], "Ungültiger Beschriftungsbogen.")
                    if entry.get("font") is not None:
                        # Family only; size/spacing/case stay with the style.
                        require(entry["font"] in LABEL_FAMILIES, "Unbekannte Schriftfamilie.")
                        item["font"] = entry["font"]
                    place = entry.get("place")
                    if place is not None:
                        require(isinstance(place, dict) and place.get("kind") in ("city", "town", "castle", "harbor", "ruin", "landmark"), "Ungültiger Ort.")
                        item["place"] = {"kind": place["kind"], "lore": text(place.get("lore"), 500)}
                    symbol = entry.get("symbol")
                    if symbol is not None:
                        require(place is not None and isinstance(symbol, dict), "Ungültiges Ortssymbol.")
                        item["symbol"] = {"asset": asset(symbol.get("asset")), "size": number(symbol.get("size"), 16, 320)}
                    require(label or item["pin"] or item["symbol"], "Leere Beschriftung braucht ein Symbol oder eine Ortsnadel.")
                layer["items"].append(item)
        result["layers"].append(layer)
    targets = {item["id"] for layer in result["layers"] if layer["kind"] == "labels" for item in layer["items"] if item["place"]}
    for layer in result["layers"]:
        if layer["kind"] == "paths":
            for item in layer["items"]:
                require(all(value in targets for value in item.get("places", [])), "Ein verknüpfter Ort fehlt in dieser Karte.")
    if own_assets:
        result["assets"] = own_assets
    used = []
    if any("transforms" in layer for layer in result["layers"]):
        used.append(TILE_TRANSFORM)
    if any(layer["kind"] == "paths" and any(item["material"] in ("trail", "border") or "dash" in item or "color" in item
                                              for item in layer["items"]) for layer in result["layers"]):
        used.append(PATH_STYLE)
    if any(layer["kind"] == "paths" and any("round" in point for item in layer["items"] for point in item["points"]) for layer in result["layers"]):
        used.append(PATH_NODES)
    for key, token in (("tracking", "label-tracking"), ("arc", "label-arc")):
        if any(layer["kind"] == "labels" and any(key in item for item in layer["items"]) for layer in result["layers"]):
            used.append(token)
    for key, token in (("mouth", "path-mouth"), ("places", "path-places")):
        if any(layer["kind"] == "paths" and any(key in item for item in layer["items"]) for layer in result["layers"]):
            used.append(token)
    if used:
        # Minimal version: only features actually emitted, sorted for the header gate.
        result = {"format": result.pop("format"), "version": 2, "requires": sorted(used),
                  **{key: value for key, value in result.items() if key != "version"}}
    data = json.dumps(result, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    require(len(data) <= MAX_PROJECT_BYTES, "Das Kartenprojekt ist größer als 50 MiB.")
    return result, data
