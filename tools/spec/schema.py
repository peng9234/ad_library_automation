"""Typed, versioned single source of truth for a component."""

from __future__ import annotations

import json
from math import cos, hypot, pi, radians, sin
import re
from pathlib import Path, PureWindowsPath
from typing import Annotated, Literal

import yaml
from shapely.geometry import Polygon, box
from pydantic import (
    BaseModel, ConfigDict, Field, StringConstraints, ValidationError, ValidationInfo,
    field_validator, model_validator,
)

from tools.config import DesignStandards, DnpValue, _load_yaml, load_design_standards

from .naming import symbol_name_errors

Text = Annotated[str, Field(min_length=1)]
Positive = Annotated[float, Field(gt=0, strict=True)]
Count = Annotated[int, Field(gt=0, strict=True)]
Channel = Annotated[float, Field(ge=0, le=1)]
Color = tuple[Channel, Channel, Channel]
XYZ = tuple[float, float, float]
Side = Literal["left", "right", "top", "bottom"]
GraphicTemplate = Literal[
    "inductor", "ferrite_bead", "capacitor", "capacitor_polarized",
    "resistor", "resistor_ntc", "fuse", "fuse_ptc", "crystal_2p", "crystal_4p",
    "diode", "diode_schottky", "diode_schottky_series", "diode_zener", "tvs_uni", "tvs_bi", "diode_led",
    "tvs_uni_3p", "tvs_dual_ca", "bjt_npn", "bjt_pnp", "mosfet_n", "mosfet_p",
    "switch_spst_2p", "switch_tact_4p", "switch_dip_2p", "switch_dip_4p", "switch_dpdt_6p",
]
Origin = Literal["geometric_center", "tht_pin_1"]
Density = Literal["A", "B", "C"]
LandSource = Literal["datasheet_recommended", "ipc_nominal"]
PadShape = Literal["rect", "round", "rounded_rect", "oval"]
CUSTOM_PAD_TOLERANCE_MM = 1e-5
MIN_PAD_POLYGON_AREA_MM2 = 1e-6


def _pad_polygon(points: list[tuple[float, float]], name: str) -> Polygon:
    if len(points) < 3:
        raise ValueError(f"{name} requires at least three vertices")
    polygon = Polygon(points)
    if polygon.is_empty or not polygon.is_valid or polygon.area <= MIN_PAD_POLYGON_AREA_MM2:
        raise ValueError(f"{name} requires a valid simple positive-area polygon")
    return polygon


class SpecModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)


class DimRange(SpecModel):
    min: Annotated[float, Field(ge=0, strict=True)] | None = None
    nom: Annotated[float, Field(ge=0, strict=True)]
    max: Annotated[float, Field(ge=0, strict=True)] | None = None

    @model_validator(mode="after")
    def check_order(self) -> DimRange:
        if (self.min is None) != (self.max is None):
            raise ValueError("provide nom alone or min, nom and max together")
        if not self.low <= self.nom <= self.high:
            raise ValueError("dimension must satisfy min <= nom <= max")
        return self

    @property
    def low(self) -> float:
        return self.nom if self.min is None else self.min

    @property
    def high(self) -> float:
        return self.nom if self.max is None else self.max


class DatasheetManufacturerLogo(SpecModel):
    page: Count
    sha256: Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{64}$")]


class DatasheetSeriesTable(SpecModel):
    page: Count
    prefix: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9]{3,}$")]
    suffix: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9]+$")]


class Metadata(SpecModel):
    designator_prefix: Annotated[str, StringConstraints(pattern=r"^[A-Z]$", strip_whitespace=False)]
    component_type: Annotated[str, StringConstraints(min_length=1, strip_whitespace=False)]
    part_code: str = ""
    parameter_detail: Annotated[str, StringConstraints(strip_whitespace=False)] = ""
    do_not_populate: DnpValue = "否"
    comment: Text
    description: Text
    manufacturer: Text
    mpn: Text
    datasheet_file: Text
    datasheet_revision: Text
    datasheet_text_mode: Literal["text", "visual_cad", "hybrid_cad"] = "text"
    datasheet_mpn_match: Text | None = None
    datasheet_order_code_template: Annotated[str, Field(pattern=r"^\(Type Number\)[A-Z0-9-]+$")] | None = None
    datasheet_mpn_tokens: list[Text] | None = None
    datasheet_series_table: DatasheetSeriesTable | None = None
    datasheet_manufacturer_match: Text | None = None
    datasheet_manufacturer_logo: DatasheetManufacturerLogo | None = None
    datasheet_url: Text | None = None
    package_variant: Text | None = None

    @model_validator(mode="after")
    def check_bom_metadata(self, info: ValidationInfo) -> Metadata:
        if table := self.datasheet_series_table:
            if (self.datasheet_text_mode != "text" or self.datasheet_mpn_match is not None
                    or self.datasheet_order_code_template is not None or self.datasheet_mpn_tokens is not None):
                raise ValueError("datasheet_series_table requires a text datasheet and an exclusive MPN source")
            if (table.prefix + table.suffix).casefold() != self.mpn.casefold():
                raise ValueError("datasheet_series_table prefix and suffix must form the declared mpn")
        if (tokens := self.datasheet_mpn_tokens) is not None:
            if len(tokens) < 2:
                raise ValueError("datasheet_mpn_tokens requires at least two tokens")
            if self.datasheet_mpn_match is not None or self.datasheet_order_code_template is not None:
                raise ValueError("datasheet_mpn_tokens is mutually exclusive with datasheet_mpn_match and datasheet_order_code_template")
            if "".join(tokens).casefold() != self.mpn.casefold():
                raise ValueError("datasheet_mpn_tokens must concatenate to the declared mpn")
            if sum(character.isalnum() for character in tokens[0]) < 4:
                raise ValueError("the first datasheet_mpn_tokens entry must contain at least four alphanumeric characters")
        if self.datasheet_order_code_template and (not self.datasheet_mpn_match or self.datasheet_text_mode != "text"):
            raise ValueError("datasheet_order_code_template requires a text datasheet and its exact base type in datasheet_mpn_match")
        standards = (info.context or {}).get("standards") or load_design_standards()
        schematic = standards.schematic
        prefix = schematic.component_types.get(self.component_type)
        if prefix is None:
            raise ValueError(f"component_type {self.component_type!r} is not in schematic.component_types")
        if self.designator_prefix != prefix:
            raise ValueError(f"designator_prefix must be {prefix!r} for component_type {self.component_type!r}")
        if self.do_not_populate not in schematic.dnp_values:
            raise ValueError(f"do_not_populate {self.do_not_populate!r} is not in schematic.dnp_values")
        detail_rule = schematic.parameter_detail_rules.get(self.component_type)
        if detail_rule and not detail_rule.matches(self.parameter_detail):
            raise ValueError(f"parameter_detail for {self.component_type!r} must match {detail_rule.template}, "
                             f"e.g. {detail_rule.examples[0]!r}")
        return self


class SourceRef(SpecModel):
    item: Text
    page: Count
    table_or_figure: str = ""
    note: str = ""


class SymbolPin(SpecModel):
    designator: Text
    name: str
    electrical_type: Text
    side: Side
    group: str = ""
    hidden: bool = False
    pin_length_mil: Positive | None = None
    source_page: Count
    part_id: Count = 1


class Symbol(SpecModel):
    name: Text
    style: Literal["ic_box", "two_pin_passive", "discrete", "connector", "custom"]
    body_width_mil: Positive | None = None
    body_height_mil: Positive | None = None
    pins: Annotated[list[SymbolPin], Field(min_length=1)]
    part_count: Count = 1
    part_names: dict[int, Text] = Field(default_factory=dict)
    graphic_template: GraphicTemplate | None = None
    show_pin_names: bool | None = None

    @model_validator(mode="after")
    def check_parts(self) -> Symbol:
        for pin in self.pins:
            if not 1 <= pin.part_id <= self.part_count:
                raise ValueError(f"pin {pin.designator} part_id {pin.part_id} is outside 1..{self.part_count}")
        for part_id in self.part_names:
            if not 1 <= part_id <= self.part_count:
                raise ValueError(f"part_names key {part_id} is outside 1..{self.part_count}")
        if self.part_count > 1 and len({pin.part_id for pin in self.pins}) != self.part_count:
            raise ValueError("every symbol part must have at least one pin")
        return self


class ThermalPad(SpecModel):
    width: DimRange
    length: DimRange
    designator: Text
    paste_coverage: Annotated[float, Field(gt=0, le=100)] = 60.0
    paste_grid: tuple[Count, Count] = (2, 2)

    @field_validator("width", "length", mode="before")
    @classmethod
    def nominal_size(cls, value: object) -> object:
        return {"nom": value} if type(value) in (int, float) else value

    @model_validator(mode="after")
    def check_size(self) -> ThermalPad:
        if min(self.width.low, self.length.low) <= 0:
            raise ValueError("thermal pad dimensions must be positive")
        return self

    @property
    def coverage_percent(self) -> float:
        return self.paste_coverage * 100 if self.paste_coverage <= 1 else self.paste_coverage


class PhysicalTerminal(SpecModel):
    """Nominal metal contact envelope in PCB top-view coordinates."""

    x_mm: float
    y_mm: float
    width_mm: Positive
    height_mm: Positive


class PackageDimensions(SpecModel):
    body_length: DimRange
    body_width: DimRange
    body_height: DimRange
    standoff: DimRange = Field(default_factory=lambda: DimRange(nom=0))
    substrate_thickness: DimRange | None = None
    pitch: DimRange | None = None
    lead_length: DimRange | None = None
    lead_width: DimRange | None = None
    lead_span_x: DimRange | None = None
    lead_span_y: DimRange | None = None
    lead_thickness: DimRange | None = None
    pin_count: Count
    rows: Count | None = None
    cols: Count | None = None
    tht_pin_tail_length: DimRange | None = None
    tht_lead_diameter: DimRange | None = None
    tht_pin_above_body_length: DimRange | None = None
    thermal_pad: ThermalPad | None = None
    physical_terminals: dict[Text, PhysicalTerminal] = Field(default_factory=dict)

    @model_validator(mode="after")
    def check_sizes(self) -> PackageDimensions:
        for name in type(self).model_fields:
            value = getattr(self, name)
            if isinstance(value, DimRange) and name != "standoff" and value.low <= 0:
                raise ValueError(f"{name} must be positive")
        if self.standoff.nom >= self.body_height.nom:
            raise ValueError("standoff must be below the package top")
        if (self.substrate_thickness is not None
                and self.standoff.nom + self.substrate_thickness.nom >= self.body_height.nom):
            raise ValueError("standoff and substrate thickness must leave room for the mold cap")
        return self


class PasteWindow(SpecModel):
    """A rectangular TopPaste aperture in footprint coordinates."""

    x_mm: float
    y_mm: float
    width_mm: Positive
    height_mm: Positive


class PadDef(PasteWindow):
    designator: Text
    shape: PadShape = "rect"
    hole_mm: Positive | None = None
    slot_length_mm: Positive | None = None
    slot_rotation_deg: float = 0.0
    plated: bool = True
    solder_mask_expansion_mm: float = 0.0
    paste_mask_expansion_mm: float = 0.0
    solder_mask_enabled: bool = True
    paste_mask_enabled: bool = True
    corner_radius_pct: Annotated[float, Field(ge=0, le=100)] | None = None
    paste_windows: list[PasteWindow] = Field(default_factory=list)
    annular_inner_diameter_mm: Positive | None = None
    paste_ring_segments: Count | None = None
    paste_ring_bridge_mm: Positive | None = None
    paste_ring_rotation_deg: Annotated[float, Field(allow_inf_nan=False)] = 0.0
    custom_outline_mm: list[tuple[float, float]] | None = None
    paste_polygons_mm: list[list[tuple[float, float]]] | None = None

    @model_validator(mode="after")
    def check_geometry(self) -> PadDef:
        smallest = min(self.width_mm, self.height_mm)
        if self.shape == "round" and self.width_mm != self.height_mm:
            raise ValueError("round pads require equal width and height")
        if self.slot_length_mm is not None:
            if self.hole_mm is None or self.slot_length_mm <= self.hole_mm:
                raise ValueError("slot_length_mm requires hole_mm and must exceed it")
            # The drill is a line segment swept by a circle. Check the worst
            # endpoint against the pad's rounded-rectangle boundary.
            angle = radians(self.slot_rotation_deg % 180)
            half_axis = (self.slot_length_mm - self.hole_mm) / 2
            radius = self.corner_radius_mm
            dx = abs(half_axis * cos(angle)) - (self.width_mm / 2 - radius)
            dy = abs(half_axis * sin(angle)) - (self.height_mm / 2 - radius)
            room = radius - hypot(max(dx, 0), max(dy, 0)) - min(max(dx, dy), 0) - self.hole_mm / 2
            if room < -1e-12 or (self.plated and room <= 1e-12):
                raise ValueError("slot must fit within the pad with room for any plated ring")
        elif self.hole_mm is not None and (self.hole_mm > smallest or (self.hole_mm == smallest and self.plated)):
            raise ValueError("hole_mm must fit within the pad with room for any plated ring")
        if not self.plated and self.hole_mm is None:
            raise ValueError("plated: false requires a drill diameter")
        if self.custom_outline_mm is not None:
            self._check_custom_geometry()
        elif self.paste_polygons_mm is not None:
            raise ValueError("paste_polygons_mm requires custom_outline_mm")
        elif self.solder_mask_enabled and smallest + 2 * self.solder_mask_expansion_mm <= 0:
            raise ValueError("solder mask aperture must have positive dimensions")
        if (self.custom_outline_mm is None and self.hole_mm is None
                and self.paste_mask_enabled and not self.paste_windows):
            if smallest + 2 * self.paste_mask_expansion_mm <= 0:
                raise ValueError("paste mask aperture must have positive dimensions")
        self._check_annular_geometry()
        return self

    def _check_custom_geometry(self) -> None:
        if self.hole_mm is not None or self.slot_length_mm is not None:
            raise ValueError("custom_outline_mm requires an SMD pad")
        if self.annular_inner_diameter_mm is not None or self.paste_windows:
            raise ValueError("custom_outline_mm cannot be combined with annular copper or paste_windows")
        copper = _pad_polygon(self.custom_outline_mm, "custom_outline_mm")
        dx, dy = self.width_mm / 2, self.height_mm / 2
        anchor = box(self.x_mm - dx, self.y_mm - dy, self.x_mm + dx, self.y_mm + dy)
        if not copper.buffer(CUSTOM_PAD_TOLERANCE_MM).covers(anchor):
            raise ValueError("custom_outline_mm must cover the anchor rectangle")
        if self.paste_polygons_mm is not None:
            envelope = copper.buffer(max(0.0, self.paste_mask_expansion_mm) + CUSTOM_PAD_TOLERANCE_MM,
                                     join_style=2, mitre_limit=5.0)
            for points in self.paste_polygons_mm:
                if not envelope.covers(_pad_polygon(points, "paste_polygons_mm")):
                    raise ValueError("paste_polygons_mm must lie inside the copper or its paste-expanded envelope")

    def _check_annular_geometry(self) -> None:
        inner = self.annular_inner_diameter_mm
        segments, bridge = self.paste_ring_segments, self.paste_ring_bridge_mm
        if inner is None:
            if segments is not None or bridge is not None or self.paste_ring_rotation_deg != 0:
                raise ValueError("paste ring settings require annular_inner_diameter_mm")
            return
        if (self.shape != "round" or self.hole_mm is not None or self.slot_length_mm is not None
                or not self.plated or self.paste_windows or inner >= self.width_mm):
            raise ValueError("annular SMD pads require round undrilled copper, no paste windows and ID < OD")
        ring_width = (self.width_mm - inner) / 2
        if self.solder_mask_enabled:
            expansion = self.solder_mask_expansion_mm
            if not (ring_width + 2 * expansion > 0 and inner - 2 * expansion > 0):
                raise ValueError("annular solder aperture requires positive line width and inner diameter")
        if segments is not None and (segments < 2 or bridge is None):
            raise ValueError("paste_ring_segments must be at least 2 and requires paste_ring_bridge_mm")
        if self.paste_mask_enabled:
            paste_width = ring_width + 2 * self.paste_mask_expansion_mm
            if not paste_width > 0:
                raise ValueError("annular paste aperture requires positive line width")
            radius = (self.width_mm + inner) / 4
            if segments is not None and (paste_width + bridge) / (2 * radius) >= sin(pi / segments):
                raise ValueError("paste_ring_bridge_mm leaves no positive arc sweep")

    @property
    def corner_radius_mm(self) -> float:
        if self.shape in {"round", "oval"}:
            return min(self.width_mm, self.height_mm) / 2
        if self.shape == "rounded_rect":
            percentage = 25.0 if self.corner_radius_pct is None else self.corner_radius_pct
            return min(self.width_mm, self.height_mm) * percentage / 200
        return 0.0


class PinMappingException(SpecModel):
    kind: Literal["mechanical", "multiple_pads", "shared", "no_pad"]
    designator: Text
    pad_designators: list[Text] = Field(default_factory=list)
    reason: Text


class ReferenceSegment(SpecModel):
    start_mm: tuple[float, float]
    end_mm: tuple[float, float]
    width_mm: Positive | None = None

    @model_validator(mode="after")
    def check_length(self) -> ReferenceSegment:
        if self.start_mm == self.end_mm:
            raise ValueError("reference segment endpoints must differ")
        return self


class LandPattern(SpecModel):
    source: LandSource
    source_page: Count | None = None
    no_recommended_pattern_reason: Text | None = None
    ipc_density: Density = "B"
    pads: list[PadDef] = Field(default_factory=list)
    tht_lead_diameters: dict[Text, DimRange] = Field(default_factory=dict)
    pin_mapping_exceptions: list[PinMappingException] = Field(default_factory=list)
    courtyard_excess_mm: Annotated[float, Field(ge=0)] | None = None
    include_reference_outline: bool = False
    reference_outline_reason: str | None = None
    reference_outline_segments: list[ReferenceSegment] = Field(default_factory=list)
    fine_pitch_copper_clearance_mm: Positive | None = None
    fine_pitch_clearance_reason: Text | None = None

    @model_validator(mode="after")
    def check_source(self) -> LandPattern:
        if self.source == "datasheet_recommended" and (not self.pads or self.source_page is None):
            raise ValueError("datasheet_recommended requires explicit pads and source_page")
        if self.fine_pitch_copper_clearance_mm is not None:
            if self.source != "datasheet_recommended":
                raise ValueError("fine_pitch_copper_clearance_mm requires datasheet_recommended lands")
            if not 0.10 <= self.fine_pitch_copper_clearance_mm < 0.127:
                raise ValueError("fine_pitch_copper_clearance_mm must be at least 0.10 mm and below 0.127 mm")
            if not self.fine_pitch_clearance_reason:
                raise ValueError("fine_pitch_clearance_reason must cite the datasheet figure/page and user approval")
        elif self.fine_pitch_clearance_reason is not None:
            raise ValueError("fine_pitch_clearance_reason requires fine_pitch_copper_clearance_mm")
        if self.tht_lead_diameters:
            plated = {pad.designator for pad in self.pads if pad.plated and pad.hole_mm is not None}
            if self.tht_lead_diameters.keys() - plated:
                raise ValueError("tht_lead_diameters must reference declared plated through-hole pads")
            if any(diameter.low <= 0 for diameter in self.tht_lead_diameters.values()):
                raise ValueError("tht_lead_diameters must be positive")
        if not self.include_reference_outline and self.reference_outline_segments:
            raise ValueError("reference_outline_segments requires include_reference_outline: true")
        if self.include_reference_outline:
            if not self.reference_outline_reason:
                raise ValueError("reference_outline_reason must explain the Mechanical 1 board-edge or slot reference")
        else:
            self.reference_outline_reason = None
        return self


class CustomPrimitive(SpecModel):
    kind: Literal["box", "cylinder"]
    origin_mm: XYZ = (0.0, 0.0, 0.0)
    size_mm: tuple[Positive, Positive, Positive] | None = None
    radius_mm: Positive | None = None
    inner_radius_mm: Positive | None = None
    height_mm: Positive | None = None
    rotation_deg: XYZ = (0.0, 0.0, 0.0)
    color: Color | None = None
    designator: Text | None = None
    polarity_band: bool = False
    cutout: bool = False

    @model_validator(mode="after")
    def check_shape(self) -> CustomPrimitive:
        if self.kind == "box":
            correct = self.size_mm is not None and self.radius_mm is None and self.height_mm is None
        else:
            correct = self.size_mm is None and self.radius_mm is not None and self.height_mm is not None
        if not correct:
            raise ValueError("box requires size_mm, cylinder requires radius_mm and height_mm")
        if self.inner_radius_mm is not None and (self.kind != "cylinder" or self.inner_radius_mm >= self.radius_mm):
            raise ValueError("inner_radius_mm requires a cylinder and must be smaller than radius_mm")
        if self.cutout and (self.designator or self.color or self.polarity_band):
            raise ValueError("cutout cannot carry a terminal designator, color or polarity band")
        if self.polarity_band and (self.kind != "box" or self.designator or any(self.rotation_deg)):
            raise ValueError("polarity_band requires an unrotated, non-terminal box")
        return self


class PolarityBand(SpecModel):
    """Geometry expected in the exported STEP, measured in PCB coordinates."""

    origin_mm: XYZ
    size_mm: tuple[Positive, Positive, Positive]


class Model3d(SpecModel):
    filename: Text | None = None
    generator: Literal["freecad_parametric", "cadquery_script", "external_step"] = "freecad_parametric"
    script: Text | None = None
    offset_mm: XYZ = (0.0, 0.0, 0.0)
    rotation_deg: XYZ = (0.0, 0.0, 0.0)
    body_color: Color = (0.15, 0.15, 0.16)
    lead_color: Color = (0.78, 0.78, 0.80)
    polarity_band: PolarityBand | None = None
    custom_primitives: list[CustomPrimitive] = Field(default_factory=list)

    @field_validator("script")
    @classmethod
    def script_basename(cls, value: str | None) -> str | None:
        if value is not None and (
            ".." in value or PureWindowsPath(value).is_reserved()
            or re.search(r'[<>:"/\\|?*\x00-\x1f]', value) or Path(value).suffix.lower() != ".py"
        ):
            raise ValueError("script must be a relative Python filename inside the component directory")
        return value

    @model_validator(mode="after")
    def script_generator(self) -> Self:
        if self.generator == "cadquery_script":
            if self.custom_primitives:
                raise ValueError("cadquery_script cannot be combined with custom_primitives")
            self.script = self.script or "model3d.py"
        elif self.script is not None:
            raise ValueError("script requires generator cadquery_script")
        if self.polarity_band is not None and self.generator != "cadquery_script":
            raise ValueError("model3d.polarity_band requires generator cadquery_script")
        return self

    @field_validator("filename")
    @classmethod
    def step_basename(cls, value: str | None) -> str | None:
        if value is not None and (
            PureWindowsPath(value).is_reserved()
            or re.search(r'[<>:"/\\|?*\x00-\x1f]', value)
            or Path(value).suffix.lower() not in {".step", ".stp"}
        ):
            raise ValueError("filename must be a STEP basename")
        return value


class Package(SpecModel):
    footprint_name: Text
    shared_footprint_users: list[Text] = Field(default_factory=list)
    family: Literal["chip", "sot23", "soic", "qfp", "qfn", "dfn", "pin_header", "custom"]
    mount_type: Literal["smd", "tht", "mixed"]
    origin_convention: Origin = "geometric_center"
    pin1_quadrant: Literal["top_left", "top_right", "left", "right", "bottom_left", "bottom_right"] = "top_left"
    pin1_designator: Text | None = None
    pin1_reference: SourceRef | None = None
    polarity_mark_required: bool | None = None
    units: Literal["mm"] = "mm"
    mounting_plane_z_mm: float = 0.0
    body_center_mm: tuple[float, float] | None = None
    component_center_mm: tuple[float, float] | None = None
    dimensions: PackageDimensions
    land_pattern: LandPattern
    model3d: Model3d = Field(default_factory=Model3d)

    @property
    def custom_tht_upper_length_mm(self) -> float:
        upper = self.dimensions.tht_pin_above_body_length
        return upper.nom if self.family == "custom" and self.mount_type != "smd" and upper else 0.0

    @model_validator(mode="after")
    def check_package(self) -> Package:
        if self.pin1_designator is not None and (
            self.pin1_reference is None
            or sum(pad.designator == self.pin1_designator for pad in self.land_pattern.pads) != 1
        ):
            raise ValueError("pin1_designator requires a source reference and one matching explicit pad")
        if self.origin_convention == "tht_pin_1" and self.mount_type == "smd":
            raise ValueError("tht_pin_1 requires a through-hole mounting pin")
        if self.family == "pin_header" and self.mount_type != "tht":
            raise ValueError("pin_header requires tht mounting")
        if self.family not in {"custom", "pin_header"} and self.mount_type != "smd":
            raise ValueError("this package family requires smd mounting")
        if contacts := self.dimensions.physical_terminals:
            if self.family != "custom" or self.mount_type != "smd":
                raise ValueError("physical_terminals requires a custom SMD package")
            pads = {pad.designator for pad in self.land_pattern.pads}
            thermal = self.dimensions.thermal_pad
            if contacts.keys() - pads or (thermal and thermal.designator in contacts):
                raise ValueError("physical_terminals must reference explicit non-thermal SMD pads")
        if self.family == "custom":
            if not self.land_pattern.pads:
                raise ValueError("custom packages require explicit pads")
            if self.land_pattern.source == "ipc_nominal" and not (
                self.mount_type in {"smd", "tht"} and self.land_pattern.source_page
                and self.land_pattern.no_recommended_pattern_reason
            ):
                raise ValueError("custom IPC lands require an SMD or THT package, source_page and no_recommended_pattern_reason")
            if self.model3d.generator == "freecad_parametric" and not self.model3d.custom_primitives:
                raise ValueError("a parametric custom package requires custom_primitives")
        else:
            if self.land_pattern.source == "ipc_nominal" and self.land_pattern.pads:
                raise ValueError("explicit IPC lands require package family custom")
            if self.model3d.custom_primitives or self.body_center_mm is not None or self.component_center_mm is not None:
                raise ValueError("custom_primitives and explicit envelope centers require package family custom")
        primitive_bands = [part for part in self.model3d.custom_primitives if part.polarity_band]
        if (primitive_bands or self.model3d.polarity_band is not None) and (
            self.family != "custom" or len(primitive_bands) > 1
            or self.pin1_reference is None or self.polarity_mark_required is False
            or self.pin1_quadrant not in {"left", "right"}
            or (primitive_bands and self.model3d.generator != "freecad_parametric")
            or any(self.model3d.rotation_deg) or any(self.model3d.offset_mm)
        ):
            raise ValueError("polarity_band requires one sourced left or right band on an untransformed custom model")
        if self.model3d.filename is None:
            self.model3d.filename = Model3d(filename=f"{self.footprint_name}.step").filename
        return self


class AuditWaiver(SpecModel):
    rule_id: Annotated[str, Field(pattern=r"^R[1-6]-[A-Z0-9]+-[0-9]{3}$")]
    reason: Text
    approved_by: Text


class ComponentSpec(SpecModel):
    schema_version: Literal[1] = 1
    part_id: Text
    category: Literal["ic", "passive", "discrete", "connector", "switch", "power", "sensor", "other"]
    metadata: Metadata
    sources: Annotated[list[SourceRef], Field(min_length=1)]
    symbol: Symbol
    package: Package
    audit_waivers: list[AuditWaiver] = Field(default_factory=list)

    @model_validator(mode="after")
    def check_standards(self, info: ValidationInfo) -> ComponentSpec:
        standards: DesignStandards = (info.context or {}).get("standards") or load_design_standards()
        if errors := symbol_name_errors(self, standards):
            raise ValueError(" ".join(errors))
        pcb = standards.pcb
        package = self.package
        if package.origin_convention not in pcb.coordinates.allowed_origins:
            raise ValueError("origin_convention is not allowed by the design standards")
        if package.land_pattern.source not in pcb.land_pattern.source_priority:
            raise ValueError("land pattern source is not allowed by the design standards")
        pads = package.land_pattern.pads
        # Acoustic drills use the stricter process target as their minimum.
        clearance = max(pcb.process.min_copper_clearance_mm, pcb.process.warn_copper_clearance_below_mm)
        npths = [pad for pad in pads if not pad.plated and pad.hole_mm is not None]
        for ring in pads:
            if ring.annular_inner_diameter_mm is None:
                continue
            radius = ring.annular_inner_diameter_mm / 2
            for drill in npths:
                dx, dy = drill.x_mm - ring.x_mm, drill.y_mm - ring.y_mm
                distance = hypot(dx, dy)
                if distance > radius:
                    continue
                extent = distance + drill.hole_mm / 2
                if drill.slot_length_mm is not None:
                    angle = radians(drill.slot_rotation_deg)
                    half_axis = (drill.slot_length_mm - drill.hole_mm) / 2
                    sx, sy = half_axis * cos(angle), half_axis * sin(angle)
                    extent = max(hypot(dx + sx, dy + sy), hypot(dx - sx, dy - sy)) + drill.hole_mm / 2
                if radius - extent < clearance - 1e-12:
                    raise ValueError(f"NPTH {drill.designator} to annular copper {ring.designator} clearance "
                                     f"{radius - extent:.6g} mm is below {clearance:g} mm")
        thermal = package.dimensions.thermal_pad
        coverage = pcb.process.thermal_pad_paste_coverage_percent
        if thermal and not coverage.min <= thermal.coverage_percent <= coverage.max:
            raise ValueError(f"thermal paste_coverage must be within {coverage.min:g}–{coverage.max:g}%")
        grid = standards.schematic.grid_mil
        if any(pin.pin_length_mil and pin.pin_length_mil % grid for pin in self.symbol.pins):
            raise ValueError(f"pin_length_mil must be a multiple of the {grid:g} mil grid")
        return self


def load_spec(path: str | Path, *, standards: DesignStandards | None = None) -> ComponentSpec:
    """Load YAML with unique keys and validate using the shared workspace rules."""
    path = Path(path)
    try:
        return ComponentSpec.model_validate(_load_yaml(path), context={"standards": standards})
    except (OSError, UnicodeError, yaml.YAMLError, ValidationError) as error:
        raise ValueError(f"{path}: {error}") from error


def dump_spec_schema_json() -> str:
    return json.dumps(ComponentSpec.model_json_schema(), ensure_ascii=False, indent=2)
