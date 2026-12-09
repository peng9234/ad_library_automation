"""Read saved AD23 schematic records, in the schematic positive-Y-up convention."""

from collections import Counter
from hashlib import sha256
import struct
import zlib

from ._binary import LibraryFormatError, Reader, flag, index_issues, open_library, properties, storage_key, stream

ELECTRICAL_TYPES = ("input", "io", "output", "open_collector", "passive", "hi_z", "open_emitter", "power")
DIRECTIONS = ((1, 0), (0, 1), (-1, 0), (0, -1))


def _coord(record, key):
    return int(record.get(key, 0)) * 10 + int(record.get(key + "_FRAC", 0)) / 10000


def _pin(x, y, length, electrical, bits, name, designator, **extra):
    if electrical not in range(len(ELECTRICAL_TYPES)) or length <= 0:
        raise LibraryFormatError(f"invalid schematic pin {designator!r}")
    dx, dy = DIRECTIONS[bits & 3]
    return dict(designator=designator, name=name, x_mil=x, y_mil=y,
                body_x_mil=x, body_y_mil=y, connection_x_mil=x + dx * length,
                connection_y_mil=y + dy * length, length_mil=length,
                orientation_deg=(bits & 3) * 90, electrical_type=ELECTRICAL_TYPES[electrical],
                is_hidden=bool(bits & 4), show_name=bool(bits & 8),
                show_designator=bool(bits & 16), **extra)


def _binary_pin(data, fraction):
    reader = Reader(data)
    if reader.integer() != 2:
        raise LibraryFormatError("unknown schematic binary record")
    reader.take(8)  # Owner access/part/display mode and four pin decoration enums.
    description = reader.string()
    formal = reader.integer("B")
    electrical, bits = reader.integer("B"), reader.integer("B")
    length, x, y = struct.unpack("<hhh", reader.take(6))
    color = reader.integer()
    name, designator = reader.string(), reader.string()
    fx, fy, fl = fraction
    return _pin(x * 10 + fx / 10000, y * 10 + fy / 10000, length * 10 + fl / 10000,
                electrical, bits, name, designator,
                owner_part_id=struct.unpack_from("<h", data, 5)[0],
                description=description, formal_type=formal, color=color)


def _pin_auxiliary(data, name, max_bytes):
    reader = Reader(data)
    header = properties(reader.block())
    if header.get("HEADER") != name:
        raise LibraryFormatError(f"invalid {name} header")
    result = {}
    for _ in range(int(header.get("WEIGHT", 0))):
        size = reader.integer()
        if size >> 24 != 1:
            raise LibraryFormatError(f"invalid {name} block flags")
        entry = Reader(reader.take(size & 0xffffff))
        if entry.integer("B") != 0xD0:
            raise LibraryFormatError(f"unexpected {name} record")
        idx = int(entry.string())
        decoder = zlib.decompressobj()
        payload = decoder.decompress(entry.block(), max_bytes + 1)
        entry.end()
        if not decoder.eof or decoder.unused_data or len(payload) > max_bytes:
            raise LibraryFormatError(f"invalid compressed {name} payload")
        if idx < 0 or idx in result:
            raise LibraryFormatError(f"duplicate or invalid {name} index: {idx}")
        result[idx] = payload
    reader.end()
    return result


def _wide_pin_name(payload):
    reader = Reader(payload)
    data = reader.block().decode("utf-16-le")
    reader.end()
    key, _, name = data.lstrip("|").partition("=")
    if key.upper() != "NAME":
        raise LibraryFormatError("invalid PinWideText name")
    return name.rstrip("\0")


def _pin_text(payload):
    """Read name and designator settings from one PinTextData payload."""
    reader = Reader(payload)
    settings = {}
    for label in ("name", "designator"):
        flags = reader.integer("B")
        if flags & ~0x1f or (flags & 0x0e and not flags & 1):
            raise LibraryFormatError("invalid PinTextData flags")
        position = (flags & 0x0f, reader.integer("i")) if flags & 1 else None
        font = reader.integer("h") if flags & 0x10 else None
        color = reader.integer() if font is not None else None
        settings[label] = dict(position=position, font_id=font, color=color)
    reader.end()
    return settings


def _symbol_graphic(record):
    kind = record["RECORD"]
    style = dict(owner_part_id=int(record.get("OWNERPARTID", 1)),
                 line_width=int(record.get("LINEWIDTH", 0)), color=int(record.get("COLOR", 0)))
    x, y = _coord(record, "LOCATION.X"), _coord(record, "LOCATION.Y")
    if kind == "13":
        return dict(style, x1_mil=x, y1_mil=y, x2_mil=_coord(record, "CORNER.X"),
                    y2_mil=_coord(record, "CORNER.Y"))
    if kind == "12":
        return dict(style, cx_mil=x, cy_mil=y, radius_mil=_coord(record, "RADIUS"),
                    start_deg=float(record.get("STARTANGLE", 0)), end_deg=float(record.get("ENDANGLE", 0)))
    style.update(area_color=int(record.get("AREACOLOR", 0)), is_solid=flag(record.get("ISSOLID", "")))
    if kind == "8":
        return dict(style, cx_mil=x, cy_mil=y, rx_mil=_coord(record, "RADIUS"),
                    ry_mil=_coord(record, "SECONDARYRADIUS"))
    points = tuple((_coord(record, f"X{i}"), _coord(record, f"Y{i}"))
                   for i in range(1, int(record.get("LOCATIONCOUNT", 0)) + 1))
    return dict(style, points_mil=points)


def _symbol(data, extras, fonts):
    reader = Reader(data)
    pins, records, pin_blocks = [], [], []
    fractions = ({idx: struct.unpack("<iii", payload) for idx, payload in
                  _pin_auxiliary(extras["PinFrac"], "PinFrac", 12).items()} if "PinFrac" in extras else {})
    wide = ({idx: _wide_pin_name(payload) for idx, payload in
             _pin_auxiliary(extras["PinWideText"], "PinWideText", 65536).items()} if "PinWideText" in extras else {})
    pin_text = ({idx: _pin_text(payload) for idx, payload in
                 _pin_auxiliary(extras["PinTextData"], "PinTextData", 22).items()} if "PinTextData" in extras else {})
    while reader:
        size = reader.integer()
        payload = reader.take(size & 0xffffff)
        if size >> 24 == 1:
            pin_blocks.append(payload.hex())
            pins.append(_binary_pin(payload, fractions.get(len(pins), (0, 0, 0))))
            records.append(None)
        elif size >> 24 == 0:
            record = properties(payload)
            kind = int(record["RECORD"])
            records.append(record)
            if kind == 2:
                pins.append(_pin(_coord(record, "LOCATION.X"), _coord(record, "LOCATION.Y"),
                                 _coord(record, "PINLENGTH"), int(record.get("ELECTRICAL", 0)),
                                 int(record.get("PINCONGLOMERATE", 0)), record.get("NAME", ""),
                                 record["DESIGNATOR"], owner_part_id=int(record.get("OWNERPARTID", 0))))
        else:
            raise LibraryFormatError("unknown schematic block flags")
    if (fractions.keys() | wide.keys() | pin_text.keys()) - set(range(len(pins))):
        raise LibraryFormatError("orphan schematic pin auxiliary entry")
    for idx, name in wide.items():
        pins[idx]["name"] = name
    component = records[0]
    if component is None or component["RECORD"] != "1":
        raise LibraryFormatError("symbol must start with a component record")
    params, implementations, rectangles = [], [], []
    graphics = {"13": [], "12": [], "8": [], "7": []}
    for index, record in enumerate(records):
        if record is None:
            continue
        kind = record["RECORD"]
        if kind in {"34", "41"}:
            params.append(record | {"NAME": record.get("NAME", "Designator" if kind == "34" else "")})
        elif kind in graphics:
            graphics[kind].append(_symbol_graphic(record))
        elif kind == "14":
            rectangle = {key.lower().replace(".", "_") + "_mil": _coord(record, key)
                         for key in ("LOCATION.X", "LOCATION.Y", "CORNER.X", "CORNER.Y")}
            rectangle["owner_part_id"] = int(record.get("OWNERPARTID", 1))
            rectangle["is_solid"] = record.get("ISSOLID") == "T"
            rectangle["area_color"] = int(record["AREACOLOR"]) if "AREACOLOR" in record else None
            rectangle["color"] = int(record["COLOR"]) if "COLOR" in record else None
            rectangles.append(rectangle)
        elif kind == "45":
            links = [{"file": record.get(f"MODELDATAFILE{i}", ""),
                      "entity": record.get(f"MODELDATAFILEENTITY{i}", ""),
                      "kind": record.get(f"MODELDATAFILEKIND{i}", "")}
                     for i in range(int(record.get("DATAFILECOUNT", 0)))]
            for child in records:
                if child and child["RECORD"] == "48" and int(child.get("OWNERINDEX", -1)) == index:
                    if file := child.get("DATAFILELINK"):
                        links.append({"file": file, "entity": child.get("MODELDATAFILEENTITY", ""),
                                      "kind": record["MODELTYPE"]})
            implementations.append({"model_type": record["MODELTYPE"], "model_name": record["MODELNAME"],
                                    "is_current": flag(record.get("ISCURRENT", "")), "data_file_links": links})
    # AD23 omits TEXT for an empty parameter while keeping the record and its name.
    parameters = {item["NAME"]: item.get("TEXT", "") for item in params}
    description = component.get("COMPONENTDESCRIPTION", "")
    if "COMPONENTDESCRIPTION" in component:
        parameters["Description"] = description
    duplicates = [name for name, n in Counter(p["NAME"].casefold() for p in params).items() if n > 1]
    if int(component.get("ALLPINCOUNT", len(pins))) != len(pins):
        raise LibraryFormatError("schematic pin count disagrees with Data")
    part_count = max(1, int(component.get("PARTCOUNT", 2)) - 1)
    return dict(lib_reference=component["LIBREFERENCE"], description=description, part_count=part_count,
                designator=parameters.get("Designator"), comment=parameters.get("Comment"), parameters=parameters,
                parameter_records=params, duplicate_parameters=duplicates, pins=pins, rectangles=rectangles,
                lines=graphics["13"], arcs=graphics["12"], ellipses=graphics["8"], polygons=graphics["7"],
                implementations=implementations, records=records, binary_pins=pin_blocks, fonts=fonts,
                pin_text=pin_text,
                extra_streams={name: sha256(value).hexdigest() for name, value in extras.items()})


def parse_schlib(path):
    with open_library(path) as ole:
        reader = Reader(stream(ole, "FileHeader"))
        header = properties(reader.block())
        reader.end()
        if "Schematic Library Editor Binary File" not in header["HEADER"]:
            raise LibraryFormatError("unexpected SchLib FileHeader")
        count = int(header["COMPCOUNT"])
        if count < 0:
            raise LibraryFormatError("negative SchLib component count")
        names = [header[f"LIBREF{i}"] for i in range(count)]
        descriptions = {name: header.get(f"COMPDESCR{i}", "") for i, name in enumerate(names)}
        fonts = {i: (header.get(f"FONTNAME{i}", ""), int(header.get(f"SIZE{i}", 0)))
                 for i in range(1, int(header.get("FONTIDCOUNT", 0)) + 1)}
        font_styles = {
            i: (int(header.get(f"ROTATION{i}", 0)),
                *(flag(header.get(f"{style}{i}", "")) for style in ("BOLD", "ITALIC", "UNDERLINE", "STRIKEOUT")))
            for i in fonts
        }
        sections = (properties(Reader(stream(ole, "SectionKeys")).block())
                    if ole.exists("SectionKeys") else {})
        sections = {sections[f"LIBREF{i}"]: sections[f"SECTIONKEY{i}"] for i in range(int(sections.get("KEYCOUNT", 0)))}
        symbols = {}
        for name in dict.fromkeys(names):
            key = sections.get(name, storage_key(name))
            if not ole.exists([key, "Data"]):
                continue
            extras = {"/".join(s[1:]): stream(ole, s) for s in ole.listdir()
                      if s[0].casefold() == key.casefold() and s[1:] != ["Data"]}
            symbols[name] = _symbol(stream(ole, [key, "Data"]), extras, fonts)
            symbols[name]["font_styles"] = font_styles
        dup, orphan, issues = index_issues(ole, names, sections, reserved=("fileversioninfo",))
        issues.extend(f"SchLib index disagrees with symbol: {name}" for name in names
                      if name not in symbols or symbols[name]["lib_reference"] != name
                      or symbols[name]["description"] != descriptions[name])
        if int(header.get("WEIGHT", -1)) != 1 + sum(len(symbol["records"]) for symbol in symbols.values()):
            issues.append("SchLib FileHeader Weight disagrees with saved record counts")
        return dict(header=header, names=set(names), symbols=symbols, fonts=fonts, descriptions=descriptions,
                    duplicates=dup, orphans=orphan, issues=issues)


def normalize_symbol(parsed_sym):
    records = parsed_sym["records"]
    owners = {int(record["OWNERINDEX"]) for record in records if record is not None and "OWNERINDEX" in record}
    description = records[0].get("COMPONENTDESCRIPTION")
    legacy_fields = {"RECORD", "NAME", "TEXT", "ISHIDDEN", "COLOR", "FONTID", "INDEXINSHEET", "UNIQUEID"}
    # AD23 removes the hidden copy formerly emitted alongside ComponentDescription.
    redundant = {
        i for i, record in enumerate(records)
        if record is not None and record["RECORD"] == "41" and record.get("NAME") == "Description"
        and description is not None and record.get("TEXT") == description and flag(record.get("ISHIDDEN", ""))
        and record.keys() <= legacy_fields and i not in owners
    }
    omitted = redundant if len(redundant) == 1 else set()
    hidden = [i for i, record in enumerate(records) if i not in omitted and record is not None
              and record["RECORD"] == "41" and flag(record.get("ISHIDDEN", ""))]
    movable = set(hidden) | omitted
    order = [i for i in range(len(records)) if i not in movable]
    order.extend(sorted(hidden, key=lambda i: records[i].get("NAME", "")))
    owner_indices = {old: new for new, old in enumerate(order)}

    def font(font_id):
        return (parsed_sym["fonts"].get(font_id), parsed_sym["font_styles"].get(font_id))

    def clean(record):
        normalized = {key: value for key, value in record.items() if key != "UNIQUEID"}
        # AD23 can renumber artwork and parameters when it resaves the library.
        if record["RECORD"] in {"6", "7", "8", "12", "13", "14", "41"}:
            normalized.pop("INDEXINSHEET", None)
        if record["RECORD"] == "41":
            normalized.setdefault("TEXT", "")
        if "OWNERINDEX" in record:
            owner = int(record["OWNERINDEX"])
            normalized["OWNERINDEX"] = owner_indices.get(owner, ("unresolved", owner))
        if "FONTID" in record or record["RECORD"] in {"4", "17", "28", "34", "41"}:
            normalized["FONTID"] = font(int(record.get("FONTID", 1)))
        return normalized

    normalized = dict(parsed_sym)
    normalized["records"] = [clean(records[i]) if records[i] is not None else None for i in order]
    component = normalized["records"][0]
    # A newly appended single-unit component can save with PARTCOUNT=1.
    # On reopen AD23 writes the same unit with the common part included (2).
    if (component.get("PARTCOUNT") == "1"
            and component.get("CURRENTPARTID", "1") == "1"
            and all(pin["owner_part_id"] <= 1 for pin in parsed_sym["pins"])
            and all(record is None or int(record.get("OWNERPARTID", 0)) <= 1 for record in records)):
        component["PARTCOUNT"] = "2"
    normalized["parameter_records"] = [
        record | {"NAME": record.get("NAME", "Designator" if record["RECORD"] == "34" else "")}
        for record in normalized["records"] if record is not None and record["RECORD"] in {"34", "41"}
    ]
    normalized["pin_text"] = [
        {label: (font(settings["font_id"] if settings["font_id"] is not None else 1),
                 settings["position"], settings["color"])
         for label, settings in parsed_sym["pin_text"].get(index, {}).items()}
        for index in range(len(parsed_sym["pins"]))
    ]
    # Default labels use entry 1 when the pin has no override for that label.
    for settings in normalized["pin_text"]:
        for label in ("name", "designator"):
            settings.setdefault(label, (font(1), None, None))
    normalized["extra_streams"] = {name: digest for name, digest in parsed_sym["extra_streams"].items()
                                   if name != "PinTextData"}
    del normalized["fonts"], normalized["font_styles"]
    return normalized
