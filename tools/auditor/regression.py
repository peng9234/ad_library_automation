"""R6 checks over the entire saved pair and its verified paired baseline."""

from tools.ad_builder.backup import _verified_files

from .checks import check, na
from .model_rules import footprint_links
from .pcblib_parser import normalize_footprint, parse_pcblib
from .schlib_parser import normalize_symbol, parse_schlib


def baseline_files(ctx):
    if ctx.backup_dir is None:
        raise ValueError("no pre-write backup batch specified (--backup-dir)")
    files, entries = _verified_files(ctx.backup_dir, ctx.standards, allow_external=True)
    if entries["schematic"]["exists"] != entries["pcb"]["exists"]:
        raise ValueError("pre-write backup only covers one library")
    ctx.report.evidence["baseline"] = {
        "manifest": str(ctx.backup_dir / "manifest.json"),
        "sha256": {k: e["sha256"] for k, e in entries.items()},
        "empty": files["schematic"] is None,
    }
    return files


def baseline_pair(ctx):
    files = ctx.baseline_files
    pair = ctx.parsed_baseline_pair
    if pair is None:
        return parse_baseline_pair(files)
    if files["schematic"] is None:
        raise ValueError("parsed baseline pair supplied for an empty baseline")
    _check_baseline_pair(*pair)
    return pair


def parse_baseline_pair(files):
    if files["schematic"] is None:
        return None
    sch, pcb = parse_schlib(files["schematic"]), parse_pcblib(files["pcb"])
    _check_baseline_pair(sch, pcb)
    return sch, pcb


def _check_baseline_pair(sch, pcb):
    issues = sch["issues"] + pcb["issues"] + residual_entries(sch, pcb)
    if issues:
        raise ValueError(f"baseline index errors: {issues}")


def baseline(ctx):
    files = ctx.baseline_files
    if ctx.baseline_pair is None:
        return check(True, f"{ctx.backup_dir.name}: explicit empty baseline")
    return check(True, f"verified paired SHA256 in {ctx.backup_dir.name}; {files}")


def residual_entries(sch, pcb):
    issues = []
    for names, default in ((sch["names"], "component_1"), (pcb["names"], "pcbcomponent_1")):
        issues.extend(f"leftover default entry: {name}" for name in names if name.casefold() == default)
    return issues


def integrity(ctx):
    sch, pcb = ctx.sch_lib, ctx.pcb_lib
    issues = sch["issues"] + pcb["issues"] + residual_entries(sch, pcb)
    return check(not issues, f"{len(sch['names'])} SchLib entries, {len(pcb['names'])} PcbLib entries; {issues}")


def entry_sets(ctx):
    baseline = ctx.baseline_pair
    old_sch, old_pcb = (x["names"] for x in baseline) if baseline else (set(), set())
    new_sch, new_pcb = ctx.sch_lib["names"], ctx.pcb_lib["names"]
    removed_sch = ctx.removed_symbols
    declared_sch, allowed_pcb = ctx.declared_symbols, ctx.declared_footprints
    errors = []
    for names, detail in (
        (removed_sch & declared_sch, "declared as both updated and removed"),
        (removed_sch - old_sch, "absent from baseline"),
        (removed_sch & new_sch, "still present in saved SchLib"),
    ):
        if names:
            errors.append(f"removed symbols {detail}: {sorted(names)}")
    allowed_sch = declared_sch | removed_sch
    unexpected = [(name, kind) for old, new, allowed, kind in (
        (old_sch, new_sch, allowed_sch, "symbol"), (old_pcb, new_pcb, allowed_pcb, "footprint"))
                  for name in sorted((old ^ new) - allowed)]
    missing = (declared_sch - new_sch) | (allowed_pcb - new_pcb)
    detail = f"unexpected entry changes {unexpected}; missing declared targets {sorted(missing)}"
    return check(not unexpected and not missing and not errors, "; ".join([detail, *errors]))


def symbols(ctx):
    baseline = ctx.baseline_pair
    if baseline is None:
        return na("explicit empty baseline has no existing symbols")
    old, new = baseline[0]["symbols"], ctx.sch_lib["symbols"]
    names = old.keys() - ctx.declared_symbols - ctx.removed_symbols
    changed = [name for name in sorted(names) if name not in new or
               normalize_symbol(old[name]) != normalize_symbol(new[name])]
    return check(not changed, f"{len(names)} undeclared symbols compared; changed or missing {changed}")


def _used_layers(entry):
    return {item["layer"] for kind in ("pads", "tracks", "arcs", "fills", "regions", "bodies", "other")
            for item in entry.get(kind, ())}


def _pair_context(library, layers):
    return ({k: v for k, v in library["layer_kinds"].items() if k in layers},
            sorted((p["top"], p["bottom"], p["kind"] or "") for p in library["layer_pairs"]
                   if layers & {p["top"], p["bottom"]}))


def footprints(ctx):
    baseline = ctx.baseline_pair
    if baseline is None:
        return na("explicit empty baseline has no existing footprints")
    old_lib, new_lib = baseline[1], ctx.pcb_lib
    old, new = old_lib["footprints"], new_lib["footprints"]
    names = old.keys() - ctx.declared_footprints
    changed = []
    for name in sorted(names):
        layers = _used_layers(old[name])
        if (name not in new or (old[name] != new[name] and
                              normalize_footprint(old[name]) != normalize_footprint(new[name]))
                or _pair_context(old_lib, layers) != _pair_context(new_lib, layers)):
            changed.append(name)
    return check(not changed, f"{len(names)} undeclared footprints and embedded models compared; changed {changed}")


def existing_links(ctx):
    baseline = ctx.baseline_pair
    if baseline is None:
        return na("explicit empty baseline has no existing links")
    current = ctx.sch_lib["symbols"]
    fp = ctx.pcb_lib["footprints"]
    names = baseline[0]["symbols"].keys() - ctx.removed_symbols
    if ctx.allowed_changed_symbols is not None:
        names = names | current.keys()
    declared_symbols = ctx.declared_symbols
    errors = []
    for name in sorted(names):
        if name not in current:
            errors.append(f"missing symbol {name}")
        else:
            errors.extend(f"{name}: {issue}" for issue in
                          footprint_links(current[name], fp, ctx.pcb_filename, ctx.pcb_aliases,
                                          allow_legacy_parameter=name not in declared_symbols))
    target = ctx.spec.package.footprint_name
    prior = baseline[1]["footprints"]
    if (target in ctx.declared_footprints and target in prior and target in fp
            and normalize_footprint(prior[target]) != normalize_footprint(fp[target])):
        users = {name for name, symbol in baseline[0]["symbols"].items() if name != ctx.spec.symbol.name
                 and any(link["model_type"].upper() == "PCBLIB" and link["model_name"] == target
                         for link in symbol["implementations"])}
        undeclared = users - set(ctx.spec.package.shared_footprint_users)
        if undeclared:
            errors.append(f"undeclared users of modified shared footprint {target}: {sorted(undeclared)}")
    return check(not errors, f"{len(names)} existing symbols checked for live footprint links; {errors}")


REGRESSION_CHECKS = {
    "R6-REG-001": baseline, "R6-REG-002": integrity, "R6-REG-003": entry_sets, "R6-REG-004": symbols,
    "R6-REG-005": footprints, "R6-REG-006": existing_links,
}
