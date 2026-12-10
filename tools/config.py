"""Load and validate the workspace design standards and audit rules."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Annotated, Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from yaml.constructor import ConstructorError
from yaml.nodes import MappingNode

WORKSPACE_ROOT = Path(__file__).resolve().parents[1]
DESIGN_STANDARDS_PATH = WORKSPACE_ROOT / "rules" / "design_standards.yaml"
AUDIT_RULES_PATH = WORKSPACE_ROOT / "rules" / "audit_rules.yaml"

NonEmptyText = Annotated[str, Field(min_length=1)]
PositiveNumber = Annotated[float, Field(gt=0)]
NonNegativeNumber = Annotated[float, Field(ge=0)]
MechanicalLayer = Annotated[int, Field(gt=0)]
RuleCategory = Literal["spec", "schematic", "pcb", "model_3d", "cross_reference", "regression"]
Severity = Literal["BLOCKER", "WARNING", "INFO"]
DnpValue = Literal["否", "是"]
BgrColor = Annotated[int, Field(ge=0, le=0xFFFFFF)]
HexColor = Annotated[str, Field(pattern=r"^#[0-9A-Fa-f]{6}$")]

RULE_PREFIXES: dict[RuleCategory, str] = {
    "spec": "R1-SPEC",
    "schematic": "R2-SCH",
    "pcb": "R3-PCB",
    "model_3d": "R4-3D",
    "cross_reference": "R5-XREF",
    "regression": "R6-REG",
}


class ConfigError(ValueError):
    """A required configuration file could not be loaded or validated."""


class _ConfigModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, str_strip_whitespace=True, allow_inf_nan=False
    )


class LibraryPaths(_ConfigModel):
    schematic: NonEmptyText
    pcb: NonEmptyText
    models_3d: NonEmptyText
    backups: NonEmptyText


class ToolPath(_ConfigModel):
    default_path: NonEmptyText
    env_var: Annotated[str, Field(pattern=r"^[A-Z_][A-Z0-9_]*$")]

    def resolve(self) -> Path:
        """Select the user override when the configured environment variable is set."""
        return Path(os.environ.get(self.env_var) or self.default_path).expanduser()


class ToolPaths(_ConfigModel):
    ad23: ToolPath
    freecad_python: ToolPath


class Font(_ConfigModel):
    family: NonEmptyText
    size_pt: PositiveNumber


class SchematicBodyStyle(_ConfigModel):
    is_solid: bool
    fill_color_bgr: BgrColor
    fill_color_hex: HexColor
    line_color_bgr: BgrColor
    line_color_hex: HexColor

    @model_validator(mode="after")
    def check_color_encodings(self) -> SchematicBodyStyle:
        for bgr, rgb in ((self.fill_color_bgr, self.fill_color_hex), (self.line_color_bgr, self.line_color_hex)):
            if bgr != int.from_bytes(bytes.fromhex(rgb[1:]), "little"):
                raise ValueError(f"schematic body color {rgb} does not correspond to BGR {bgr}")
        return self


class ParameterDetailRule(_ConfigModel):
    template: NonEmptyText
    examples: Annotated[list[NonEmptyText], Field(min_length=1)]
    regex: NonEmptyText

    def matches(self, value: str) -> bool:
        return bool(value) and re.fullmatch(self.regex, value) is not None

    @model_validator(mode="after")
    def check_examples(self) -> ParameterDetailRule:
        try:
            if not all(self.matches(example) for example in self.examples):
                raise ValueError("parameter detail examples must match the regex")
        except re.error as error:
            raise ValueError(f"invalid parameter detail regex: {error}") from error
        return self


class SymbolNamingStandards(_ConfigModel):
    pattern: NonEmptyText
    exempt_component_types: list[NonEmptyText]
    description: NonEmptyText


class SchematicStandards(_ConfigModel):
    symbol_naming: SymbolNamingStandards
    grid_mil: PositiveNumber
    default_pin_length_mil: PositiveNumber
    default_font: Font
    body_style: SchematicBodyStyle
    required_parameters: Annotated[list[NonEmptyText], Field(min_length=1)]
    visible_parameters: list[NonEmptyText]
    mpn_body_gap_mil: Annotated[int, Field(gt=0)]
    mpn_bottom_pin_gap_mil: Annotated[int, Field(gt=0)]
    allow_empty_parameters: list[NonEmptyText]
    parameter_detail_rules: Annotated[dict[str, ParameterDetailRule], Field(min_length=10, max_length=10)]
    component_types: Annotated[
        dict[Annotated[str, Field(pattern=r"^[A-Z]:[^:]+$")], Annotated[str, Field(pattern=r"^[A-Z]$")]],
        Field(min_length=16, max_length=16),
    ]
    dnp_values: list[DnpValue]
    default_dnp: Literal["否"]
    pin_naming: NonEmptyText
    pin_grouping: NonEmptyText

    @model_validator(mode="after")
    def check_parameter_rules(self) -> SchematicStandards:
        if len(set(self.required_parameters)) != len(self.required_parameters):
            raise ValueError("required_parameters contains duplicates")
        if not set(self.visible_parameters) <= set(self.required_parameters) - {"Description"}:
            raise ValueError("visible_parameters must list schematic parameter records")
        if not set(self.allow_empty_parameters) <= set(self.required_parameters):
            raise ValueError("allow_empty_parameters must only list required parameters")
        if any(kind.partition(":")[0] != prefix for kind, prefix in self.component_types.items()):
            raise ValueError("component_types keys must begin with their designator prefix")
        unknown_exemptions = set(self.symbol_naming.exempt_component_types) - self.component_types.keys()
        if unknown_exemptions:
            raise ValueError(f"symbol_naming.exempt_component_types must be in component_types: {sorted(unknown_exemptions)}")
        detail_types = {kind for kind, prefix in self.component_types.items() if prefix in "RCLFX"}
        if self.parameter_detail_rules.keys() != detail_types:
            raise ValueError("parameter_detail_rules must cover every R, C, L, F and X component type")
        if len(self.dnp_values) != 2 or set(self.dnp_values) != {"否", "是"}:
            raise ValueError("dnp_values must contain 否 and 是 exactly once")
        return self


class Coordinates(_ConfigModel):
    reference: NonEmptyText
    units: Literal["mm"]
    view: NonEmptyText
    allowed_origins: Annotated[
        list[Literal["geometric_center", "tht_pin_1"]], Field(min_length=1)
    ]
    origin_policy: NonEmptyText
    pin_1_orientation: NonEmptyText


class LayerPair(_ConfigModel):
    top: MechanicalLayer
    bottom: MechanicalLayer


class LayerPairs(_ConfigModel):
    assembly_3d: LayerPair
    courtyard: LayerPair


class MechanicalLayers(_ConfigModel):
    mechanical_outline: MechanicalLayer
    allow_outline_in_footprint_by_default: Literal[False] = False
    mechanical_assembly_3d: MechanicalLayer
    mechanical_courtyard: MechanicalLayer
    layer_pairs: LayerPairs

    @model_validator(mode="after")
    def validate_layer_pairs(self) -> MechanicalLayers:
        assembly = self.layer_pairs.assembly_3d
        courtyard = self.layer_pairs.courtyard
        if (assembly.top, courtyard.top) != (
            self.mechanical_assembly_3d, self.mechanical_courtyard
        ):
            raise ValueError("layer pair top layers must match the mechanical layer mapping")
        layer_numbers = {
            self.mechanical_outline, assembly.top, assembly.bottom, courtyard.top, courtyard.bottom
        }
        if len(layer_numbers) != 5:
            raise ValueError("outline and paired layers must use distinct numbers")
        return self


class NumericRange(_ConfigModel):
    min: NonNegativeNumber
    max: NonNegativeNumber

    @model_validator(mode="after")
    def validate_bounds(self) -> NumericRange:
        if self.min > self.max:
            raise ValueError("min must be less than or equal to max")
        return self


class PcbProcess(_ConfigModel):
    min_copper_clearance_mm: PositiveNumber
    warn_copper_clearance_below_mm: PositiveNumber
    min_solder_mask_web_mm: PositiveNumber
    min_silkscreen_line_width_mm: PositiveNumber
    min_silkscreen_clearance_mm: PositiveNumber
    min_tht_annular_ring_mm: PositiveNumber
    tht_drill_allowance_mm: NumericRange
    thermal_pad_paste_coverage_percent: NumericRange

    @model_validator(mode="after")
    def validate_thresholds(self) -> PcbProcess:
        if self.warn_copper_clearance_below_mm <= self.min_copper_clearance_mm:
            raise ValueError("copper clearance warning must be above the minimum clearance")
        if self.thermal_pad_paste_coverage_percent.max > 100:
            raise ValueError("thermal pad paste coverage cannot exceed 100 percent")
        return self


class Model3dStandards(_ConfigModel):
    max_bbox_error_mm: PositiveNumber
    seating_plane_z_mm: float
    max_seating_plane_error_mm: PositiveNumber
    max_pin_to_pad_xy_error_mm: PositiveNumber
    bbox_reference: NonEmptyText
    seating_plane_reference: NonEmptyText
    pin_projection_reference: NonEmptyText


class FilletGoals(_ConfigModel):
    toe_mm: float
    heel_mm: float
    side_mm: float
    courtyard_excess_mm: NonNegativeNumber


class LandPatternProfile(FilletGoals):
    applies_to: NonEmptyText
    table_ref: NonEmptyText


class IpcNominal(_ConfigModel):
    standard: NonEmptyText
    density: Literal["B"]
    units: Literal["mm"]
    tolerance_basis: NonEmptyText
    fabrication_tolerance_mm: NonNegativeNumber
    placement_tolerance_mm: NonNegativeNumber
    source_url: NonEmptyText
    profiles: Annotated[dict[NonEmptyText, LandPatternProfile], Field(min_length=1)]
    alternate_densities: dict[Literal["A", "C"], dict[NonEmptyText, FilletGoals]] = Field(default_factory=dict)
    short_gull_wing_heel_mm: dict[Literal["A", "B", "C"], NonNegativeNumber] = Field(default_factory=dict)
    qfn_ep_min_clearance_mm: NonNegativeNumber = 0.20

    @model_validator(mode="after")
    def validate_profiles(self) -> IpcNominal:
        if self.alternate_densities and (
            self.alternate_densities.keys() != {"A", "C"} or any(
                profiles.keys() != self.profiles.keys() for profiles in self.alternate_densities.values()
            )
        ):
            raise ValueError("IPC profiles must cover density levels A, B and C")
        if self.short_gull_wing_heel_mm and self.short_gull_wing_heel_mm.keys() != {"A", "B", "C"}:
            raise ValueError("short gull-wing heel goals must cover all density levels")
        return self


class LandPattern(_ConfigModel):
    source_priority: Annotated[
        list[Literal["datasheet_recommended", "ipc_nominal"]], Field(min_length=2, max_length=2)
    ]
    ipc_nominal: IpcNominal

    @model_validator(mode="after")
    def validate_source_priority(self) -> LandPattern:
        if self.source_priority != ["datasheet_recommended", "ipc_nominal"]:
            raise ValueError("datasheet recommendation must precede IPC nominal calculation")
        return self


class PcbStandards(_ConfigModel):
    coordinates: Coordinates
    mechanical_layers: MechanicalLayers
    process: PcbProcess
    model_3d: Model3dStandards
    land_pattern: LandPattern


class DatasheetStandards(_ConfigModel):
    visual_cad_text_limit: Literal[200] = 200


class DesignStandards(_ConfigModel):
    schema_version: Literal[1]
    library_files: LibraryPaths
    tools: ToolPaths
    datasheet: DatasheetStandards = Field(default_factory=DatasheetStandards)
    schematic: SchematicStandards
    pcb: PcbStandards


class AuditRule(_ConfigModel):
    id: Annotated[str, Field(pattern=r"^R[1-6]-[A-Z0-9]+-[0-9]{3}$")]
    category: RuleCategory
    severity: Severity
    title: NonEmptyText
    description: NonEmptyText
    threshold_ref: Annotated[str, Field(pattern=r"^[a-z0-9_]+(?:\.[a-z0-9_]+)*$")] | None
    remediation: NonEmptyText

    @model_validator(mode="after")
    def validate_category(self) -> AuditRule:
        if self.id.rsplit("-", 1)[0] != RULE_PREFIXES[self.category]:
            raise ValueError(f"{self.id} does not match category {self.category}")
        return self


class AuditRules(_ConfigModel):
    schema_version: Literal[1]
    rules: Annotated[list[AuditRule], Field(min_length=25)]

    @model_validator(mode="after")
    def validate_rules(self) -> AuditRules:
        rule_ids = [rule.id for rule in self.rules]
        if len(set(rule_ids)) != len(rule_ids):
            raise ValueError("duplicate audit rule IDs")
        missing_categories = RULE_PREFIXES.keys() - {rule.category for rule in self.rules}
        if missing_categories:
            absent = ", ".join(RULE_PREFIXES[category] for category in sorted(missing_categories))
            raise ValueError(f"missing audit categories: {absent}")
        return self


class _UniqueKeyLoader(yaml.SafeLoader):
    def construct_mapping(self, node: MappingNode, deep: bool = False) -> dict[str, Any]:
        mapping = {}
        for key, value in self.construct_pairs(node, deep=deep):
            if not isinstance(key, str) or key in mapping:
                raise ConstructorError(
                    "while loading configuration", node.start_mark,
                    f"expected a unique string key, got {key!r}", node.start_mark,
                )
            mapping[key] = value
        return mapping


def _load_yaml(path: Path) -> Any:
    with path.open(encoding="utf-8-sig") as stream:
        return yaml.load(stream, Loader=_UniqueKeyLoader)


def load_design_standards(path: str | Path = DESIGN_STANDARDS_PATH) -> DesignStandards:
    """Read the typed design standards from the workspace or a supplied file."""
    path = Path(path)
    try:
        return DesignStandards.model_validate(_load_yaml(path))
    except (OSError, UnicodeError, yaml.YAMLError, ValidationError) as error:
        raise ConfigError(f"{path}: {error}") from error


def load_audit_rules(
    path: str | Path = AUDIT_RULES_PATH, *, standards: DesignStandards | None = None
) -> AuditRules:
    """Read the typed audit rules and verify their design-standard references."""
    path = Path(path)
    try:
        rules = AuditRules.model_validate(_load_yaml(path))
    except (OSError, UnicodeError, yaml.YAMLError, ValidationError) as error:
        raise ConfigError(f"{path}: {error}") from error

    if standards is None:
        standards = load_design_standards()
    standard_values = standards.model_dump()
    for rule in rules.rules:
        if rule.threshold_ref is None:
            continue
        value: object = standard_values
        for key in rule.threshold_ref.split("."):
            if not isinstance(value, dict) or key not in value:
                raise ConfigError(
                    f"{path}: {rule.id} references unknown threshold {rule.threshold_ref!r}"
                )
            value = value[key]
    return rules
