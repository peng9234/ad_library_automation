"""UTF-8 job records for AD23, with escapes for ASCII controls and delimiters."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from math import sqrt
from pathlib import Path

from tools.config import DesignStandards
from tools.spec.geometry import (
    ResolvedFootprint, ResolvedSymbol, SymbolArc, SymbolEllipse, SymbolGraphic, SymbolLine, SymbolPolygon,
)
from tools.spec.schema import ComponentSpec

# s = text, i = integer, d = four decimal places, b = boolean
_FORMATS = {
    "META": "ssssb",
    "META_SCH_BATCH": "isssb",
    "META_PCB_BATCH": "issb",
    "SCH_DELETE": "s",
    "SCH_COMP": "sssssiiiibii",
    "SCH_PART": "iiiii",
    "SCH_PARAM": "ssbii",
    "SCH_PIN": "ssiiiisb",
    "SCH_LINE": "iiiiiii",
    "SCH_ARC": "iiiiiiii",
    "SCH_ELLIPSE": "iiiiiiiib",
    "SCH_POLY": "iiiibs",
    "PCB_COMP": "ssdd",
    "PCB_LAYER_PAIR": "sss",
    "PCB_PAD": "sddddssddddddd",
    "PCB_PAD_FLAGS": "ibbb",
    "PCB_TRACK": "sddddd",
    "PCB_ARC": "sdddddd",
    "PCB_FILL": "sdddd",
    "PCB_REGION": "ss",
    "PCB_3D_STEP": "ssdddddddb",
}
SCH_GRAPHIC_REPORT_KEYS = {
    "SCH_LINE": "SCH_LINES",
    "SCH_ARC": "SCH_ARCS",
    "SCH_ELLIPSE": "SCH_ELLIPSES",
    "SCH_POLY": "SCH_POLYS",
}
Field = str | int | Decimal | bool
_ORIENTATION = {"left": 180, "bottom": 270, "right": 0, "top": 90}
_ELECTRICAL = {
    "input": "input", "io": "io", "i/o": "io", "bidirectional": "io", "inout": "io",
    "output": "output", "open_collector": "open_collector", "oc": "open_collector",
    "open_drain": "open_collector", "od": "open_collector",
    "passive": "passive", "hi_z": "hi_z", "hiz": "hi_z", "high_z": "hi_z",
    "tri_state": "hi_z", "tristate": "hi_z", "open_emitter": "open_emitter",
    "oe": "open_emitter", "power": "power", "power_in": "power", "power_out": "power",
    "ground": "power", "nc": "passive", "no_connect": "passive",
}


def encode_field(value: str) -> str:
    return "".join(f"%{ord(char):04X}" if char < " " or char in "%|" else char for char in value)


def _decode_field(field: str) -> str:
    if not re.fullmatch(r"(?:[^\x00-\x1f%|]|%00(?:[01][0-9A-F]|25|7C))*", field):
        raise ValueError(f"invalid job text field {field!r}")
    return re.sub(r"%([0-9A-F]{4})", lambda match: chr(int(match[1], 16)), field)


def _record_format(key: str, field_count: int) -> str:
    base = _FORMATS[key]
    if key == "SCH_PIN" and field_count in (9, 10):
        return base + ("i" if field_count == 9 else "ib")
    return base


@dataclass(frozen=True)
class JobRecord:
    key: str
    fields: tuple[Field, ...]

    def to_line(self) -> str:
        fmt = _record_format(self.key, len(self.fields))
        return "|".join((self.key, *(_format_field(kind, value) for kind, value in
                                    zip(fmt, self.fields, strict=True))))


@dataclass(frozen=True)
class BuildJob:
    records: tuple[JobRecord, ...]

    def to_text(self) -> str:
        return "".join(record.to_line() + "\n" for record in self.records)

    def fields_for(self, key: str) -> tuple[tuple[Field, ...], ...]:
        return tuple(record.fields for record in self.records if record.key == key)


def _format_field(kind: str, value: Field) -> str:
    if kind == "s":
        return encode_field(str(value))
    if kind == "b":
        return "1" if value else "0"
    if kind == "i":
        if value != int(value):
            raise ValueError(f"expected an integer, got {value!r}")
        return str(int(value))
    number = Decimal(str(value))
    if not number.is_finite():
        raise ValueError(f"expected a finite number, got {value!r}")
    result = f"{number:.4f}"
    return "0.0000" if result == "-0.0000" else result


def _parse_field(kind: str, value: str) -> Field:
    if kind == "s":
        return _decode_field(value)
    if kind == "i" and re.fullmatch(r"-?[0-9]+", value):
        return int(value)
    if kind == "d" and re.fullmatch(r"-?[0-9]+\.[0-9]{4}", value):
        return Decimal(value)
    if kind == "b" and value in ("0", "1"):
        return value == "1"
    raise ValueError(f"invalid {kind} field {value!r}")


def _parse_records(payload: str) -> tuple[JobRecord, ...]:
    records = []
    for number, line in enumerate(payload.removesuffix("\n").split("\n"), 1):
        key, *fields = line.removesuffix("\r").split("|")
        if key == "PCB_PAD" and len(fields) == len(_FORMATS[key]) - 2:
            fields.extend(("0.0000", "0.0000"))
        try:
            fmt = _record_format(key, len(fields))
            records.append(JobRecord(key, tuple(_parse_field(kind, value) for kind, value in
                                               zip(fmt, fields, strict=True))))
        except (KeyError, ValueError) as error:
            raise ValueError(f"invalid job record at line {number} ({key}): {error}") from error
    return tuple(records)


def parse_build_job(payload: str) -> BuildJob:
    """Parse and type-check the job sent to DelphiScript."""
    records = _parse_records(payload)
    job = BuildJob(records)
    if not records or records[0].key != "META":
        raise ValueError("META must be the first job record")
    for key in ("META", "SCH_COMP", "PCB_COMP", "PCB_3D_STEP"):
        if len(job.fields_for(key)) != 1:
            raise ValueError(f"job requires exactly one {key} record")
    if job.fields_for("META_SCH_BATCH") or job.fields_for("META_PCB_BATCH"):
        raise ValueError("unexpected batch header in single-component job")
    if job.fields_for("SCH_DELETE"):
        raise ValueError("SCH_DELETE requires a schematic batch")
    _validate_symbol_records(job)
    _validate_footprint_records(job)
    return job


def _validate_footprint_records(job: BuildJob) -> None:
    records = job.records
    pad_indices = [index for index, record in enumerate(records) if record.key == "PCB_PAD"]
    flag_indices = [index for index, record in enumerate(records) if record.key == "PCB_PAD_FLAGS"]
    if flag_indices != [index + 1 for index in pad_indices] or any(
        records[index].fields[0] != number for number, index in enumerate(flag_indices, 1)
    ):
        raise ValueError("job requires an ordered PCB_PAD_FLAGS record immediately after every pad")
    steps = job.fields_for("PCB_3D_STEP")
    if len(steps) != 1 or not steps[0][-1]:
        raise ValueError("each footprint requires one embedded PCB_3D_STEP")
    for _, vertices in job.fields_for("PCB_REGION"):
        if not re.fullmatch(r"-?[0-9]+\.[0-9]{4},-?[0-9]+\.[0-9]{4}"
                            r"(?:;-?[0-9]+\.[0-9]{4},-?[0-9]+\.[0-9]{4}){2,}", vertices):
            raise ValueError("PCB_REGION requires at least three four-decimal coordinate pairs")


def parse_pcb_batch_job(payload: str) -> BuildJob:
    """Validate the batch header and each PCB_COMP record group."""
    records = _parse_records(payload)
    header, *body = records
    if header.key != "META_PCB_BATCH":
        raise ValueError("META_PCB_BATCH must be the first job record")
    starts = []
    names = set()
    for index, record in enumerate(body):
        if record.key == "PCB_COMP":
            name = record.fields[0].casefold()
            if name in names:
                raise ValueError(f"duplicate batch footprint: {record.fields[0]}")
            names.add(name)
            starts.append(index)
        elif not starts or not record.key.startswith("PCB_"):
            raise ValueError(f"unexpected {record.key} record in PCB batch")
    if not starts or len(starts) != header.fields[0]:
        raise ValueError("META_PCB_BATCH count differs from the number of PCB_COMP records")
    for start, end in zip(starts, [*starts[1:], len(body)], strict=True):
        _validate_footprint_records(BuildJob(tuple(body[start:end])))
    return BuildJob(records)


def parse_sch_batch_job(payload: str) -> BuildJob:
    """Validate the batch header, leading deletions, and ordered SCH_COMP groups."""
    records = _parse_records(payload)
    header, *body = records
    if header.key != "META_SCH_BATCH":
        raise ValueError("META_SCH_BATCH must be the first job record")
    starts = []
    names = set()
    deletions = []
    for index, record in enumerate(body):
        if record.key == "SCH_COMP":
            name = record.fields[0].casefold()
            if name in names:
                raise ValueError(f"duplicate batch symbol: {record.fields[0]}")
            names.add(name)
            starts.append(index)
        elif record.key == "SCH_DELETE":
            if starts:
                raise ValueError("SCH_DELETE records must precede the first SCH_COMP")
            deletions.append(record.fields[0])
        elif not starts or not record.key.startswith("SCH_"):
            raise ValueError(f"unexpected {record.key} record in schematic batch")
    if not starts or len(starts) != header.fields[0]:
        raise ValueError("META_SCH_BATCH count differs from the number of SCH_COMP records")
    if _normalize_sch_deletions(deletions, names) != tuple(deletions):
        raise ValueError("SCH_DELETE names must be stripped")
    for start, end in zip(starts, [*starts[1:], len(body)], strict=True):
        _validate_symbol_records(BuildJob(tuple(body[start:end])))
    return BuildJob(records)


def _normalize_sch_deletions(delete_symbols: Sequence[str], folded_symbol_names: set[str]) -> tuple[str, ...]:
    names = []
    seen = set()
    for raw_name in delete_symbols:
        if not isinstance(raw_name, str) or not (name := raw_name.strip()):
            raise ValueError("SCH_DELETE requires a non-empty symbol name")
        folded = name.casefold()
        if folded in seen:
            raise ValueError(f"duplicate SCH_DELETE symbol: {name}")
        if folded in folded_symbol_names:
            raise ValueError(f"SCH_DELETE symbol overlaps with SCH_COMP: {name}")
        names.append(name)
        seen.add(folded)
    return tuple(names)


def _validate_symbol_records(job: BuildJob) -> None:
    part_ids = [fields[0] for fields in job.fields_for("SCH_PART")]
    if part_ids and (len(part_ids) < 2 or sorted(part_ids) != list(range(1, len(part_ids) + 1))):
        raise ValueError("SCH_PART IDs must uniquely cover 1..N with N >= 2")
    part_count = len(part_ids) or 1
    for pin in job.fields_for("SCH_PIN"):
        part_id = pin[8] if len(pin) >= 9 else 1
        if not 1 <= part_id <= part_count:
            raise ValueError(f"SCH_PIN {pin[0]!r} part_id {part_id} is outside 1..{part_count}")
    for record in job.records:
        if record.key not in SCH_GRAPHIC_REPORT_KEYS:
            continue
        part_id = record.fields[0]
        if not 1 <= part_id <= part_count:
            raise ValueError(f"{record.key} part_id {part_id} is outside 1..{part_count}")
        if record.key == "SCH_POLY" and not re.fullmatch(
            r"-?[0-9]+,-?[0-9]+(?:;-?[0-9]+,-?[0-9]+){2,}", record.fields[-1]
        ):
            raise ValueError("SCH_POLY requires at least three integer coordinate pairs")


def _step_height(spec: ComponentSpec) -> float:
    dims = spec.package.dimensions
    height = dims.body_height.nom + spec.package.custom_tht_upper_length_mm
    if spec.package.family == "pin_header":
        upper = dims.tht_pin_above_body_length or dims.lead_length
        if upper:
            height += upper.nom
        elif dims.tht_lead_diameter:
            height += dims.tht_lead_diameter.nom / sqrt(2) * 4
    return height


def _mechanical(number: int) -> str:
    return f"Mechanical{number}"


def _graphic_record(graphic: SymbolGraphic) -> JobRecord:
    style = (graphic.line_width, graphic.color_bgr)
    match graphic:
        case SymbolLine(part, x1, y1, x2, y2):
            return JobRecord("SCH_LINE", (part, x1, y1, x2, y2, *style))
        case SymbolArc(part, cx, cy, radius, start, end):
            return JobRecord("SCH_ARC", (part, cx, cy, radius, start, end, *style))
        case SymbolEllipse(part, cx, cy, rx, ry):
            return JobRecord("SCH_ELLIPSE", (part, cx, cy, rx, ry, *style, graphic.area_color_bgr,
                                             graphic.is_solid))
        case SymbolPolygon(part, points):
            vertices = ";".join(f"{x},{y}" for x, y in points)
            return JobRecord("SCH_POLY", (part, *style, graphic.area_color_bgr, graphic.is_solid, vertices))


def _symbol_records(
    spec: ComponentSpec, symbol: ResolvedSymbol, footprint_name: str, standards: DesignStandards,
) -> list[JobRecord]:
    params = symbol.parameters
    # Rectangle coordinates are unused by jobs that carry native graphics.
    x = 0 if symbol.graphics else symbol.body_width_mil / 2
    y = 0 if symbol.graphics else symbol.body_height_mil / 2
    body = symbol.body_style
    records = [
        JobRecord("SCH_COMP", (symbol.name, spec.metadata.designator_prefix, params["Comment"],
                               params["Description"], footprint_name, -x, -y, x, y,
                               body.is_solid, body.fill_color_bgr, body.line_color_bgr)),
    ]
    if symbol.part_count > 1:
        for part in symbol.parts:
            half_x = 0 if symbol.graphics else part.body_width_mil / 2
            half_y = 0 if symbol.graphics else part.body_height_mil / 2
            records.append(JobRecord("SCH_PART", (part.part_id, -half_x, -half_y, half_x, half_y)))
    records.extend(_graphic_record(graphic) for graphic in symbol.graphics)
    for name in standards.schematic.required_parameters:
        visible = name in standards.schematic.visible_parameters
        location = symbol.parameter_locations_mil[name] if visible else (0, 0)
        records.append(JobRecord("SCH_PARAM", (name, params[name], visible, *location)))
    for pin in symbol.pins:
        kind = re.sub(r"[ -]+", "_", pin.electrical_type.casefold())
        if kind not in _ELECTRICAL:
            raise ValueError(f"unsupported Altium electrical type for pin {pin.designator}: {pin.electrical_type}")
        fields = (pin.designator, pin.name, pin.x_mil, pin.y_mil, pin.pin_length_mil,
                  _ORIENTATION[pin.side], _ELECTRICAL[kind], pin.hidden)
        if symbol.part_count > 1 or not symbol.show_pin_names:
            fields += (pin.part_id,)
        if not symbol.show_pin_names:
            fields += (False,)
        records.append(JobRecord("SCH_PIN", fields))
    return records


def serialize_sch_batch_job(
    entries: Sequence[tuple[ComponentSpec, ResolvedSymbol]], *, standards: DesignStandards,
    schlib_path: Path, pcblib_name: str, result_path: Path, close_docs_after_save: bool = True,
    delete_symbols: Sequence[str] = (),
) -> str:
    """Serialize a schematic-only job linked to the existing PCB library by name."""
    deletions = _normalize_sch_deletions(delete_symbols, {symbol.name.casefold() for _, symbol in entries})
    records = [JobRecord("META_SCH_BATCH", (len(entries), str(schlib_path.absolute()), pcblib_name,
                                           str(result_path.absolute()), close_docs_after_save))]
    records.extend(JobRecord("SCH_DELETE", (name,)) for name in deletions)
    for spec, symbol in entries:
        records.extend(_symbol_records(spec, symbol, spec.package.footprint_name, standards))
    return BuildJob(tuple(records)).to_text()


def _footprint_records(
    spec: ComponentSpec, footprint: ResolvedFootprint, step_path: Path, standards: DesignStandards,
) -> list[JobRecord]:
    layers = standards.pcb.mechanical_layers
    dims = spec.package.dimensions
    model = spec.package.model3d
    placement = model.generator == "external_step"
    dx, dy, dz = model.offset_mm if placement else (0, 0, 0)
    angles = model.rotation_deg if placement else (0, 0, 0)
    height = _step_height(spec)
    records = [JobRecord("PCB_COMP", (footprint.name, spec.metadata.description, height, dims.standoff.nom))]
    for kind, pair in (("Assembly", layers.layer_pairs.assembly_3d),
                       ("Courtyard", layers.layer_pairs.courtyard)):
        records.append(JobRecord("PCB_LAYER_PAIR", (_mechanical(pair.top), _mechanical(pair.bottom), kind)))
    # Quantize the ring center and radius first so an anchor stays on the
    # saved centerline even when its original Y would round independently.
    anchor_y = {
        (arc.pad_designator, arc.center_mm[0], arc.center_mm[1] + arc.radius_mm):
        Decimal(_format_field("d", arc.center_mm[1])) + Decimal(_format_field("d", arc.radius_mm))
        for arc in footprint.pad_arcs if arc.layer == "TopLayer"
    }
    for index, pad in enumerate(footprint.pads, start=1):
        y_mm = anchor_y.get((pad.designator, pad.x_mm, pad.y_mm), pad.y_mm)
        records.append(JobRecord("PCB_PAD", (pad.designator, pad.x_mm, y_mm, pad.width_mm, pad.height_mm,
                                             pad.shape, pad.layer, pad.hole_mm or 0, 0,
                                             pad.solder_mask_expansion_mm, pad.paste_mask_expansion_mm,
                                             pad.corner_radius_pct, pad.slot_length_mm or 0,
                                             pad.slot_rotation_deg if pad.slot_length_mm else 0)))
        records.append(JobRecord("PCB_PAD_FLAGS", (index, pad.plated, pad.solder_mask_enabled,
                                                  pad.paste_mask_enabled)))
    for line in (*footprint.silkscreen, *footprint.assembly, *footprint.courtyard, *footprint.reference_outline):
        records.append(JobRecord("PCB_TRACK", (line.layer.replace(" ", ""), *line.start_mm,
                                               *line.end_mm, line.width_mm)))
    dot = footprint.pin1_marker
    if dot is not None:
        # An annulus with zero inner radius preserves the circular pin-one marker.
        records.append(JobRecord("PCB_ARC", (dot.layer, *dot.center_mm, dot.diameter_mm / 4, 0, 360,
                                             dot.diameter_mm / 2)))
    for arc in footprint.pad_arcs:
        end = arc.end_deg % 360 if arc.end_deg > 360 else arc.end_deg
        records.append(JobRecord("PCB_ARC", (arc.layer, *arc.center_mm, arc.radius_mm,
                                             arc.start_deg, end, arc.width_mm)))
    for fill in footprint.paste_windows:
        box = fill.bounds
        records.append(JobRecord("PCB_FILL", (fill.layer, box.xmin, box.ymin, box.xmax, box.ymax)))
    for region in footprint.regions:
        vertices = ";".join(",".join(_format_field("d", value) for value in point)
                            for point in region.points_mm)
        records.append(JobRecord("PCB_REGION", (region.layer, vertices)))
    records.append(JobRecord("PCB_3D_STEP", (str(step_path.absolute()), _mechanical(layers.mechanical_assembly_3d),
                                            dx, dy, dz, height, *angles, True)))
    return records


def serialize_build_job(
    spec: ComponentSpec, symbol: ResolvedSymbol, footprint: ResolvedFootprint, step_path: Path, *,
    standards: DesignStandards, schlib_path: Path, pcblib_path: Path, result_path: Path,
    close_docs_after_save: bool = True,
) -> str:
    """Serialize Phase 1 geometry and model placement for a native AD23 build."""
    records = [JobRecord("META", (spec.part_id, str(schlib_path.absolute()), str(pcblib_path.absolute()),
                                  str(result_path.absolute()), close_docs_after_save))]
    records.extend(_symbol_records(spec, symbol, footprint.name, standards))
    records.extend(_footprint_records(spec, footprint, step_path, standards))
    return BuildJob(tuple(records)).to_text()


def serialize_pcb_batch_job(
    entries: Sequence[tuple[ComponentSpec, ResolvedFootprint, Path]], *, standards: DesignStandards,
    pcblib_path: Path, result_path: Path, close_docs_after_save: bool = True,
) -> str:
    """Serialize one or more footprint upserts in a shared PCB library."""
    records = [JobRecord("META_PCB_BATCH", (len(entries), str(pcblib_path.absolute()),
                                           str(result_path.absolute()), close_docs_after_save))]
    for spec, footprint, step_path in entries:
        records.extend(_footprint_records(spec, footprint, step_path, standards))
    return BuildJob(tuple(records)).to_text()
