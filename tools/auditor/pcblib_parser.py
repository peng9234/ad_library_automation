"""Read saved AD23 PCB library indexes, layer mappings, primitives and STEP bytes."""

import json
import re
import struct
import zlib
from collections import Counter, defaultdict
from hashlib import sha256
from math import isfinite

from ._binary import (
    LibraryFormatError, Reader, flag, index_issues, key_mapping, open_library, properties,
    storage_key, stream, stream_count,
)

COORD_MM = 0.0254 / 10000
PASTE_DISABLED_COORD = -990_000_000  # AD23 saves -99,999 mil for a disabled opening.
LAYERS = {1: "TopLayer", 32: "BottomLayer", 33: "TopOverlay", 34: "BottomOverlay", 35: "TopPaste",
          36: "BottomPaste", 37: "TopSolder", 38: "BottomSolder", 74: "MultiLayer"}
LAYERS.update({56 + n: f"Mechanical{n}" for n in range(1, 17)})
PRIMITIVES = {1: "arcs", 2: "pads", 4: "tracks", 6: "fills", 11: "regions", 12: "bodies"}
KNOWN_OTHER = {3, 5}
REGION_LAYERS = {"TOP": "TopLayer", "BOTTOM": "BottomLayer", "TOPSOLDER": "TopSolder",
                 "BOTTOMSOLDER": "BottomSolder", "TOPPASTE": "TopPaste", "BOTTOMPASTE": "BottomPaste"}


def _fields(data, fmt, offset):
    values = struct.unpack_from("<" + fmt, data, offset)
    if any(isinstance(value, float) and not isfinite(value) for value in values):
        raise LibraryFormatError("non-finite PCB coordinate or angle")
    return values


def _coords(data, fmt, offset):
    return (value * COORD_MM for value in _fields(data, fmt, offset))


def _layer(data, extended_offset=None):
    if extended_offset is not None and len(data) >= extended_offset + 4:
        extended, = _fields(data, "I", extended_offset)
        if 0x01020000 < extended <= 0x0102ffff:
            return f"Mechanical{extended & 0xffff}"
        if extended >> 16 == 0x0103 and (extended & 0xffff) in (6, 7, 8, 9, 10, 11, 15):
            return LAYERS[59 + (extended & 0xffff) if extended & 0xffff == 15 else 27 + (extended & 0xffff)]
        if extended == 0x01000001:
            return "TopLayer"
        if extended == 0x0100ffff:
            return "BottomLayer"
    return LAYERS.get(data[0], f"Layer{data[0]}")


def _number(text):
    value = float(text)
    if not isfinite(value):
        raise LibraryFormatError("non-finite PCB property")
    return value


def _dimension(text, *, internal=False):
    value = text.strip().lower()
    if value.endswith("mil"):
        return _number(value[:-3]) * 0.0254
    if value.endswith("mm"):
        return _number(value[:-2])
    return _number(value) * (COORD_MM if internal else 0.0254)


def _pstring(data):
    reader = Reader(data)
    name = reader.string()
    reader.end()
    return name


def _pad(blocks):
    name, _, _, _, data, stack = blocks
    if len(data) < 110 or stack and len(stack) < 596:
        raise LibraryFormatError("unsupported pad record length")
    x, y, w, h, mw, mh, bw, bh, hole = _coords(data, "9i", 13)
    if min(w, h) <= 0 or hole < 0:
        raise LibraryFormatError(f"invalid pad dimensions: {_pstring(name)}")
    rotation, = _fields(data, "d", 52)
    paste, = _fields(data, "i", 86)
    mask_raw, = _fields(data, "i", 90)
    paste_disabled = paste <= PASTE_DISABLED_COORD
    mask_disabled = mask_raw <= PASTE_DISABLED_COORD
    mask = 0.0 if mask_disabled else mask_raw * COORD_MM
    shape_code = stack[532] if stack and stack[531] and stack[532] else data[49]
    shape = {1: "round" if w == h else "oval", 2: "rect", 3: "octagonal", 9: "rounded_rect"}.get(
        shape_code, f"shape_{shape_code}")
    # The shared expansion cache can disable paste despite the extension bits.
    use_paste = not paste_disabled and (bool(data[184]) if len(data) >= 186 else hole == 0)
    paste_flags = data[185] if len(data) >= 186 else (3 if hole == 0 else 0)
    hole_shape = stack[262] if stack else 0
    slot_length, = _coords(stack, "i", 263) if hole_shape == 2 else (0.0,)
    slot_rotation, = _fields(stack, "d", 267) if hole_shape == 2 else (0.0,)
    hole_dx, = _coords(stack, "i", 275) if stack else (0,)
    hole_dy, = _coords(stack, "i", 403) if stack else (0,)
    return dict(designator=_pstring(name), layer=_layer(data, 114), x_mm=x, y_mm=y, width_mm=w, height_mm=h,
                hole_mm=hole, shape=shape, rotation_deg=rotation, plated=bool(data[60]),
                solder_mask_exp_mm=mask, paste_mask_exp_mm=0.0 if paste_disabled else paste * COORD_MM,
                tenting_top=bool(data[1] & 32) or mask_disabled,
                tenting_bottom=bool(data[1] & 64), paste_enabled=use_paste and bool(paste_flags & 1),
                paste_enabled_bottom=use_paste and bool(paste_flags & 2), mask_mode=data[102], paste_mode=data[101],
                corner_radius_pct=stack[564] if shape == "rounded_rect" and stack else 0,
                stack_mode=data[62], hole_shape=hole_shape,
                slot_length_mm=slot_length, slot_rotation_deg=slot_rotation,
                hole_offset_mm=(hole_dx, hole_dy),
                middle_size_mm=(mw, mh), bottom_size_mm=(bw, bh))


def _track(data):
    x1, y1, x2, y2, w = _coords(data, "5i", 13)
    return dict(layer=_layer(data, 41), x1_mm=x1, y1_mm=y1, x2_mm=x2, y2_mm=y2, width_mm=w)


def _arc(data):
    x, y, r = _coords(data, "3i", 13)
    start, end = _fields(data, "dd", 25)
    w, = _coords(data, "i", 41)
    return dict(layer=_layer(data, 52), cx_mm=x, cy_mm=y, radius_mm=r, start_deg=start, end_deg=end, width_mm=w)


def _fill(data):
    x1, y1, x2, y2 = _coords(data, "4i", 13)
    rotation, = _fields(data, "d", 29)
    return dict(layer=_layer(data, 42), x1_mm=x1, y1_mm=y1, x2_mm=x2, y2_mm=y2, rotation_deg=rotation)


def _region(data):
    reader = Reader(data)
    reader.take(18)
    props = properties(reader.block())
    count = reader.integer()
    if count < 3:
        raise LibraryFormatError("PCB region requires at least three vertices")
    vertices = reader.take(16 * count)
    reader.end()
    points = [tuple(_coords(vertices, "dd", offset)) for offset in range(0, len(vertices), 16)]
    layer = REGION_LAYERS.get(props.get("V7_LAYER", "").upper(), _layer(data))
    try:
        kind = int(props.get("KIND", 0))
    except ValueError as error:
        raise LibraryFormatError("invalid PCB region kind") from error
    return dict(layer=layer, kind=kind, points_mm=points, properties=props)


def _body(data):
    reader = Reader(data)
    reader.take(18)
    props = properties(reader.block())
    return dict(layer=props.get("V7_LAYER", _layer(data)).title().replace("Mechanical ", "Mechanical"),
                model_id=props.get("MODELID", ""), model_name=props.get("MODEL.NAME", ""),
                embed=flag(props.get("MODEL.EMBED", "")),
                x_mm=_dimension(props.get("MODEL.2D.X", "0")), y_mm=_dimension(props.get("MODEL.2D.Y", "0")),
                rot_x=_number(props.get("MODEL.3D.ROTX", "0")), rot_y=_number(props.get("MODEL.3D.ROTY", "0")),
                rot_z=_number(props.get("MODEL.3D.ROTZ", "0")), dz_mm=_dimension(props.get("MODEL.3D.DZ", "0")),
                rotation_2d_deg=_number(props.get("MODEL.2D.ROTATION", "0")),
                standoff_mm=_dimension(props.get("STANDOFFHEIGHT", "0")),
                overall_height_mm=_dimension(props.get("OVERALLHEIGHT", "0")),
                checksum=int(props.get("MODEL.CHECKSUM", "0")), properties=props,
                common_header=data[:18].hex(), profile=reader.take(
                    len(data) - reader.pos).hex())


def _parse_primitives(reader, count, models):
    result = {kind: [] for kind in (*PRIMITIVES.values(), "other")}
    raw = []
    for _ in range(count):
        record_type = reader.integer("B")
        if record_type not in PRIMITIVES and record_type not in KNOWN_OTHER:
            raise LibraryFormatError(f"unsupported PCB primitive type {record_type:#x}")
        blocks = [reader.block() for _ in range({2: 6, 5: 2}.get(record_type, 1))]
        data = blocks[0]
        if record_type == 2:
            item = _pad(blocks)
        elif record_type == 12:
            item = _body(data)
            candidates = models.get(item["model_id"].casefold(), [])
            if len(candidates) > 1:
                candidates = [model for model in candidates if model["embed"] == item["embed"]
                              and model["name"] == item["model_name"]
                              and model["checksum"] & 0xffffffff == item["checksum"] & 0xffffffff
                              and all(abs(model[k]-item[k]) <= 0.001
                                      for k in ("rot_x", "rot_y", "rot_z"))
                              and abs(model["dz_mm"]-item["dz_mm"]) <= COORD_MM]
            signatures = {(m["sha256"], m["rot_x"], m["rot_y"], m["rot_z"], m["dz_mm"],
                           m["embed"], m["name"], m["checksum"]) for m in candidates}
            item["model"] = candidates[0] if len(signatures) == 1 else None
        elif decoder := {1: _arc, 4: _track, 6: _fill, 11: _region}.get(record_type):
            item = decoder(data)
        else:
            item = {"type": record_type, "layer": _layer(data)}
        result[PRIMITIVES.get(record_type, "other")].append(item)
        # Model IDs are resolved through the model table before normalization.
        raw.append((record_type, [block.hex() for block in blocks] if record_type != 12 else []))
    reader.end()
    return result | {"raw_primitives": raw}


def _model_table(ole, table, issues):
    root = ["Library", table]
    if not ole.exists([*root, "Data"]):
        if ole.exists(root):
            issues.append(f"missing {table}/Data")
        return []
    reader = Reader(stream(ole, [*root, "Data"]))
    expected_streams, models = set(), []
    for index in range(stream_count(ole, [*root, "Header"])):
        props = properties(reader.block())
        model_id = props["ID"].casefold()
        embed = flag(props.get("EMBED", "")) and table == "Models"
        model_path = [*root, str(index)]
        content = None
        if table == "Models" and (embed or ole.exists(model_path)):
            expected_streams.add(str(index))
            if ole.exists(model_path):
                try:
                    decoder = zlib.decompressobj()
                    content = decoder.decompress(stream(ole, model_path), 256 * 1024 * 1024)
                    if not decoder.eof or decoder.unused_data or not content:
                        raise ValueError("incomplete or trailing compressed data")
                except (ValueError, zlib.error) as error:
                    content = None
                    issues.append(f"{'/'.join(model_path)}: {error}")
            else:
                issues.append(f"missing model stream: {'/'.join(model_path)}")
        if not model_id:
            issues.append(f"empty model ID: {table}/{index}")
        models.append(dict(id=props["ID"], name=props["NAME"], embed=embed,
                           rot_x=_number(props.get("ROTX", "0")), rot_y=_number(props.get("ROTY", "0")),
                           rot_z=_number(props.get("ROTZ", "0")), dz_mm=_dimension(
                               props.get("DZ", "0"), internal=True),
                           checksum=int(props.get("CHECKSUM", "0")),
                           step_bytes=content, sha256=sha256(content).hexdigest() if content else None,
                           properties=props, table=table, stream_index=index))
    reader.end()
    actual = {s[2] for s in ole.listdir() if len(s) == 3 and s[:2] == root and s[2].isdigit()}
    issues.extend(f"orphan model stream: {table}/{index}" for index in sorted(actual - expected_streams))
    return models


def _mechanical_layers(ole, props):
    kinds = {}
    path = ["Library", "LayerKindMapping", "Data"]
    if ole.exists(path):
        if stream_count(ole, ["Library", "LayerKindMapping", "Header"]) != 1:
            raise LibraryFormatError("invalid LayerKindMapping Header")
        reader = Reader(stream(ole, path))
        if reader.block().decode("utf-16-le").rstrip("\0") != "1.0":
            raise LibraryFormatError("unknown LayerKindMapping version")
        reader.integer()  # Mapping signature.
        for _ in range(reader.integer()):
            layer, kind = reader.integer(), reader.integer()
            name = _layer(bytes([layer])) if layer <= 255 else _layer(b"\0" + struct.pack("<I", layer), 1)
            if name in kinds:
                raise LibraryFormatError(f"duplicate mechanical layer kind: {name}")
            kinds[name] = kind
        reader.end()
    pairs = []
    expected = {(1, 2): "Assembly", (11, 12): "Courtyard"}
    for key, value in props.items():
        if match := re.fullmatch(r"MECHPAIR(\d+)L1", key):
            top = value.capitalize()
            bottom = props[f"MECHPAIR{match[1]}L2"].capitalize()
            kind = expected.get((kinds.get(top), kinds.get(bottom)))
            pairs.append(dict(top=top, bottom=bottom, kind=kind, kind_verified=kind is not None))
    return kinds, pairs


def parse_pcblib(path):
    with open_library(path) as ole:
        header = Reader(stream(ole, "FileHeader"))
        identifier_size = header.integer()
        if header.string() != "PCB 6.0 Binary Library File" or identifier_size != 27:
            raise LibraryFormatError("unexpected PcbLib FileHeader")
        header_version = header.integer("d")
        header_id = ""
        if header:
            id_size = header.integer()
            header_id = header.string()
            if id_size != len(header_id):
                raise LibraryFormatError("invalid PcbLib header ID length")
        header.end()
        directory = Reader(stream(ole, ["Library", "Data"]))
        configuration = properties(directory.block())
        names = [_pstring(directory.block()) for _ in range(directory.integer())]
        directory.end()
        sections = key_mapping(ole)
        dup, orphan, issues = index_issues(ole, names, sections, reserved=("library", "fileversioninfo"))
        if stream_count(ole, ["Library", "Header"]) != 1:
            issues.append("PcbLib Library/Header must declare one library metadata record")
        toc_path = ["Library", "ComponentParamsTOC"]
        toc_reader = Reader(stream(ole, [*toc_path, "Data"]))
        toc_bytes = toc_reader.block()
        # AD23 prepends "|UNICODE=EXISTS" directly before the first "Name=" without a pipe when any TOC description is non-ASCII.
        if toc_bytes.startswith(b"|UNICODE=EXISTS") and not toc_bytes.startswith(b"|UNICODE=EXISTS|"):
            toc_bytes = toc_bytes[len(b"|UNICODE=EXISTS"):]
        toc_lines = []
        for raw_line in toc_bytes.splitlines():
            clean = raw_line.strip(b"\0")
            if not clean:
                continue
            if clean.startswith(b"|") and toc_lines:
                toc_lines[-1] += clean
            else:
                toc_lines.append(clean)
        toc = [properties(line) for line in toc_lines]
        toc_reader.end()
        if (stream_count(ole, [*toc_path, "Header"]) != 1
                or Counter(item.get("NAME", "") for item in toc) != Counter(names)):
            issues.append("ComponentParamsTOC disagrees with Library/Data")
        toc_by_name = {item["NAME"]: item for item in toc if item.get("NAME", "")}
        kinds, pairs = _mechanical_layers(ole, configuration)
        embedded = _model_table(ole, "Models", issues)
        external = _model_table(ole, "ModelsNoEmbed", issues)
        models = defaultdict(list)
        for model in embedded + external:
            models[model["id"].casefold()].append(model)
        footprints = {}
        for name in dict.fromkeys(names):
            key = sections.get(name, storage_key(name))
            if not ole.exists([key, "Data"]):
                issues.append(f"missing footprint Data: {name}")
                continue
            reader = Reader(stream(ole, [key, "Data"]))
            data_name = _pstring(reader.block())
            params = Reader(stream(ole, [key, "Parameters"]))
            fields = properties(params.block())
            params.end()
            primitives = _parse_primitives(reader, stream_count(ole, [key, "Header"]), models)
            extra = {"/".join(p[1:]): sha256(stream(ole, p)).hexdigest() for p in ole.listdir()
                     if p[0].casefold() == key.casefold() and p[1] not in
                     {"Data", "Header", "Parameters", "UniqueIDPrimitiveInformation"}}
            footprints[name] = {"name": data_name, "parameters": fields, "extra_streams": extra, **primitives}
            toc_item = toc_by_name.get(name, {})
            if (name != data_name or name != fields["PATTERN"]
                    or int(toc_item.get("PAD COUNT", -1)) != len(primitives["pads"])
                    or toc_item.get("DESCRIPTION", "") != fields.get("DESCRIPTION", "")):
                issues.append(f"PcbLib index disagrees with footprint: {name}")
            for body in primitives["bodies"]:
                if body["embed"] and (not body["model"] or not body["model"]["sha256"]):
                    issues.append(f"embedded model unresolved: {name}/{body['model_id']}")
        return dict(header={"version": header_version, "id": header_id}, names=set(names), footprints=footprints,
                    configuration=configuration, toc=toc, layer_kinds=kinds, layer_pairs=pairs,
                    models={key: records[0] for key, records in models.items()},
                    model_records=embedded + external, models_no_embed=external,
                    duplicates=dup, orphans=orphan, issues=issues)


def _normalize_primitive_record(record_type, blocks):
    if record_type == 2:
        data = bytearray.fromhex(blocks[4])
        if len(data) >= 194:
            # Ignore the paste cache validity byte and the two save-time identity GUIDs.
            data[103] = 0
            data[126:158] = bytes(32)
            # AD23 lazily mirrors manual top solder-mask expansion (90:94) into the linked
            # bottom mask-expansion slot (121:125) on the first reopen + re-save of a pad.
            if data[102] == 2 and bytes(data[121:125]) in (b"\x00\x00\x00\x00", bytes(data[90:94])):
                data[121:125] = data[90:94]
        blocks = [*blocks[:4], data.hex(), blocks[5]]
    elif record_type == 4:
        data = bytearray.fromhex(blocks[0])
        x1, y1, x2, y2 = _fields(data, "4i", 13)
        first, second = sorted(((x1, y1), (x2, y2)))
        struct.pack_into("<4i", data, 13, *first, *second)
        blocks = [data.hex()]
    elif record_type == 11:
        data = bytes.fromhex(blocks[0])
        reader = Reader(data)
        reader.take(18)
        reader.block()
        # Preserve the header and all opaque properties while canonicalizing the closed contour.
        prefix = reader.pos
        count = reader.integer()
        points = _canonical_contour(struct.iter_unpack("<dd", reader.take(16 * count)))
        reader.end()
        blocks = [data[:prefix].hex(), repr(points)]
    return record_type, tuple(blocks)


def _canonical_contour(points):
    points = tuple(map(tuple, points))
    if len(points) > 1 and points[0] == points[-1]:
        points = points[:-1]
    start = min(points)
    return min(ring[i:] + ring[:i] for ring in (points, points[::-1])
               for i, point in enumerate(ring) if point == start)


def normalize_footprint(parsed_fp):
    """Compare independent artwork by content, preserving record multiplicity."""
    result = dict(parsed_fp)
    tracks = []
    for track in parsed_fp["tracks"]:
        first, second = sorted(((track["x1_mm"], track["y1_mm"]), (track["x2_mm"], track["y2_mm"])))
        tracks.append(track | dict(x1_mm=first[0], y1_mm=first[1], x2_mm=second[0], y2_mm=second[1]))
    bodies = []
    for body in parsed_fp["bodies"]:
        canonical = {k: v for k, v in body.items() if k not in {"model_id", "model", "properties"}}
        canonical["properties"] = {k: v for k, v in body["properties"].items() if k != "MODELID"}
        model = body["model"]
        canonical["model"] = None if model is None else {
            k: v for k, v in model.items() if k not in {"id", "step_bytes", "properties", "stream_index"}
        } | {"properties": {k: v for k, v in model["properties"].items() if k != "ID"}}
        bodies.append(canonical)
    regions = [item | {"points_mm": _canonical_contour(item["points_mm"])}
               for item in parsed_fp.get("regions", ())]
    result.update(tracks=tracks, bodies=bodies, regions=regions)
    for kind in PRIMITIVES.values():
        result[kind] = sorted(result[kind], key=lambda item: json.dumps(item, sort_keys=True))

    # Retain opaque payloads for all other primitive fields and preserve their order
    # for record types whose rendering or semantics we do not decode.
    artwork, other = [], []
    for record_type, blocks in parsed_fp["raw_primitives"]:
        section = artwork if record_type in PRIMITIVES else other
        section.append(_normalize_primitive_record(record_type, blocks))
    result["raw_primitives"] = sorted(artwork) + other
    return result

