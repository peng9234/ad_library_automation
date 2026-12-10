"""Canonical schematic symbol naming under ADR-020."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from tools.config import DesignStandards

    from .schema import ComponentSpec


def sanitize_symbol_model(raw: str) -> str:
    text = re.sub(r"[^A-Za-z0-9.\-]+", "_", raw.strip())
    text = re.sub(r"_+", "_", text)
    text = re.sub(r"_-", "-", text)
    text = re.sub(r"-_", "-", text)
    return text.strip("_")


def manufacturer_slug(part_id: str) -> str:
    return part_id.split("_")[0].upper()


def _alnum_id(text: str) -> str:
    return "".join(char for char in text.casefold() if char.isalnum())


def _comment_matches_part_id(spec: ComponentSpec) -> bool:
    _, separator, suffix = spec.part_id.partition("_")
    return bool(separator) and _alnum_id(spec.metadata.comment) == _alnum_id(suffix)


def is_symbol_naming_exempt(spec: ComponentSpec, standards: DesignStandards) -> bool:
    return (spec.metadata.component_type in standards.schematic.symbol_naming.exempt_component_types
            or spec.metadata.manufacturer == "Common Library Reference")


def derive_symbol_name(spec: ComponentSpec, standards: DesignStandards, *, variant: str | None = None) -> str:
    if is_symbol_naming_exempt(spec, standards):
        return spec.symbol.name
    model = spec.metadata.mpn
    if _comment_matches_part_id(spec) and _alnum_id(spec.metadata.comment) != _alnum_id(model):
        model = spec.metadata.comment
    base = sanitize_symbol_model(model)
    if variant is not None:
        base += f"-{variant.upper()}"
    return f"{base}_{manufacturer_slug(spec.part_id)}"


def symbol_name_errors(spec: ComponentSpec, standards: DesignStandards) -> list[str]:
    if is_symbol_naming_exempt(spec, standards):
        return []

    name = spec.symbol.name
    mfg = manufacturer_slug(spec.part_id)
    pattern = standards.schematic.symbol_naming.pattern
    canonical = derive_symbol_name(spec, standards)
    errors = []
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*_[A-Z0-9]+", name):
        errors.append(f"ADR-020: symbol.name {name!r} must follow {pattern} using ASCII letters, digits, "
                      f"'.', '-' and '_' with an uppercase manufacturer suffix. Try {canonical!r}.")
    if not re.fullmatch(r"[A-Z0-9]+", mfg):
        errors.append(f"ADR-020: manufacturer slug {mfg!r} from part_id {spec.part_id!r} "
                      "must contain only ASCII uppercase letters and digits.")
    suffix = f"_{mfg}"
    if not name.endswith(suffix):
        errors.append(f"ADR-020: symbol.name {name!r} must end with {suffix!r}. Try {canonical!r}.")
        return errors

    model_part = name.removesuffix(suffix)
    allowed_bases = {sanitize_symbol_model(spec.metadata.mpn)}
    if _comment_matches_part_id(spec):
        allowed_bases.add(sanitize_symbol_model(spec.metadata.comment))
    if model_part in allowed_bases:
        return errors
    part_id = _alnum_id(spec.part_id)
    for base in allowed_bases:
        prefix = f"{base}-"
        if model_part.startswith(prefix):
            variant = model_part.removeprefix(prefix)
            if re.fullmatch(r"[A-Z0-9]+(?:-[A-Z0-9]+)*", variant) and part_id.endswith(_alnum_id(variant)):
                return errors
    errors.append(f"ADR-020: symbol.name model {model_part!r} must match one of {sorted(allowed_bases)} "
                  f"or append an uppercase '-<Variant>' matching the end of part_id. Try {canonical!r}.")
    return errors
