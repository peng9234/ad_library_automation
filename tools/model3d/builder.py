"""Orchestrate a STEP build and independently verify the exported geometry."""

from __future__ import annotations

from collections.abc import Callable
import json
import shutil
import subprocess
from dataclasses import asdict, dataclass
from hashlib import sha256
from math import hypot
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.config import WORKSPACE_ROOT, DesignStandards, load_design_standards
from tools.spec.geometry import ResolvedFootprint, resolve_footprint
from tools.spec.schema import ComponentSpec, load_spec

SCRIPTS = Path(__file__).resolve().parent
BBOX_KEYS = ("xmin", "xmax", "ymin", "ymax", "zmin", "zmax")


@dataclass(frozen=True)
class BuildResult:
    step_path: Path
    metrics_path: Path
    mesh_path: Path
    preview_path: Path
    overlay_path: Path
    metrics: dict


def _run_freecad(script: str, standards: DesignStandards, *arguments: object) -> None:
    python = standards.tools.freecad_python.resolve().absolute()
    if not python.is_file():
        raise FileNotFoundError(f"FreeCAD Python executable not found: {python}")
    process = subprocess.run(
        [str(python), str(SCRIPTS / script), *(str(value) for value in arguments)],
        capture_output=True, encoding="utf-8", errors="replace", timeout=180,
    )
    if process.returncode:
        detail = (process.stderr.strip() or process.stdout.strip() or f"exit code {process.returncode}")
        raise RuntimeError(f"{script}: {detail}")


def inspect_step(
    path: str | Path,
    *,
    standards: DesignStandards | None = None,
    mesh_path: str | Path | None = None,
    rotation_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    offset_mm: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> dict:
    """Read a STEP with a separate FreeCAD process and return BRep measurements."""
    standards = standards or load_design_standards()
    path = Path(path).resolve(strict=True)
    with TemporaryDirectory(prefix="step-inspect-") as tmp:
        metrics = Path(tmp) / "inspection.json"
        args = ["--input", path, "--output", metrics,
                "--rotation", *(f"{value:.16f}" for value in rotation_deg),
                "--offset", *(f"{value:.16f}" for value in offset_mm)]
        if mesh_path is not None:
            args.extend(("--mesh", Path(mesh_path).absolute()))
        _run_freecad("freecad_inspect.py", standards, *args)
        return json.loads(metrics.read_text(encoding="utf-8"))


def _resolved_input(spec: ComponentSpec, footprint: ResolvedFootprint) -> dict:
    package = spec.package
    thermal = package.dimensions.thermal_pad
    ep = None
    if thermal:
        pad = next(pad for pad in footprint.pads if pad.designator == thermal.designator)
        ep = {"designator": thermal.designator, "x_mm": pad.x_mm, "y_mm": pad.y_mm,
              "length_mm": thermal.length.nom, "width_mm": thermal.width.nom}
    return {
        "family": package.family,
        "dimensions": package.dimensions.model_dump(mode="json"),
        "body_bounds": asdict(footprint.body_bounds),
        "terminals": [asdict(terminal) for terminal in footprint.terminals],
        "thermal": ep,
        "model3d": package.model3d.model_dump(mode="json") | {
            "pin1_quadrant": package.pin1_quadrant,
            "polarity_mark_required": (package.polarity_mark_required if package.polarity_mark_required is not None
                                       else package.pin1_reference is not None),
        },
    }


def _match_parts(inspection: dict, generated: dict) -> list[dict]:
    if generated["solid_count"] != inspection["solid_count"]:
        raise ValueError("STEP round trip changed the number of solids")
    unused = set(range(inspection["solid_count"]))
    parts = [None] * len(unused)
    for part in generated["parts"]:
        expected = part["bbox_mm"]

        def error(index: int) -> float:
            actual = inspection["solids"][index]["bbox_mm"]
            return max(abs(actual[key] - expected[key]) for key in BBOX_KEYS)

        index = min(unused, key=error)
        if error(index) > 1e-4:
            raise ValueError("STEP round trip changed a solid envelope")
        parts[index] = {"designator": part["designator"], "color": part["color"]}
        unused.remove(index)
    if abs(inspection["volume_mm3"] - generated["volume_mm3"]) > max(
        1e-6, generated["volume_mm3"] * 1e-6
    ):
        raise ValueError("STEP round trip changed the BRep volume")
    return parts


def _within(actual: float, expected: float, limit: float, name: str) -> float:
    error = abs(actual - expected)
    if error > limit + 1e-9:
        raise ValueError(f"{name}: expected {expected:.6g} mm, read {actual:.6g} mm (limit {limit:g} mm)")
    return error


def _contains_copper_center(pad, point: tuple[float, float], tolerance: float) -> bool:
    if pad.custom_outline_mm is not None:
        from shapely.geometry import Point, Polygon

        return Polygon(pad.custom_outline_mm).distance(Point(point)) <= tolerance
    radius = pad.corner_radius_mm
    dx = abs(pad.x_mm - point[0])
    dy = abs(pad.y_mm - point[1])
    return hypot(max(0, dx - pad.width_mm / 2 + radius),
                 max(0, dy - pad.height_mm / 2 + radius)) <= radius + tolerance


def _contact_targets(spec: ComponentSpec, footprint: ResolvedFootprint) -> dict:
    targets = {}
    for terminal in footprint.terminals:
        width, height = terminal.length_mm, terminal.width_mm
        if terminal.side in {"top", "bottom"}:
            width, height = height, width
        targets[terminal.designator] = (terminal.x_mm, terminal.y_mm, width, height)
    thermal = spec.package.dimensions.thermal_pad
    if thermal:
        pad = next(pad for pad in footprint.pads if pad.designator == thermal.designator)
        targets[thermal.designator] = (pad.x_mm, pad.y_mm, thermal.length.nom, thermal.width.nom)
    for ring in footprint.annular_rings:
        targets[ring.designator] = (ring.x_mm, ring.y_mm, ring.outer_diameter_mm, ring.outer_diameter_mm)
    return targets


def _verify(
    spec: ComponentSpec, footprint: ResolvedFootprint, standards: DesignStandards,
    inspection: dict, generated: dict | None,
) -> None:
    if not inspection["is_valid"] or inspection["volume_mm3"] <= 0:
        raise ValueError("STEP does not contain valid positive-volume solids")
    package = spec.package
    dims, model = package.dimensions, package.model3d
    limits = standards.pcb.model_3d
    envelope = footprint.model_bounds
    body = footprint.body_bounds
    bbox = inspection["bbox_mm"]
    expected_xy = asdict(envelope)
    bbox_errors = {axis: _within(bbox[axis], expected, limits.max_bbox_error_mm, f"STEP {axis}")
                   for axis, expected in expected_xy.items()}
    z0 = limits.seating_plane_z_mm
    tail = dims.tht_pin_tail_length
    expected_zmin = z0 if package.mount_type == "smd" else (-tail.nom if tail else None)
    expected_zmax = dims.body_height.nom + package.custom_tht_upper_length_mm
    if package.family == "pin_header":
        male = dims.tht_pin_above_body_length or dims.lead_length
        if male is None and dims.tht_lead_diameter is None:
            raise ValueError("pin_header STEP verification requires upper pin length or lead diameter")
        expected_zmax += male.nom if male else dims.tht_lead_diameter.nom / 2**0.5 * 4
    bbox_errors["zmax"] = _within(bbox["zmax"], expected_zmax, limits.max_bbox_error_mm, "STEP zmax")
    for key, value in (("length", envelope.xmax - envelope.xmin), ("width", envelope.ymax - envelope.ymin)):
        bbox_errors[key] = _within(bbox[key], value, limits.max_bbox_error_mm, f"STEP {key}")
    if expected_zmin is not None:
        bbox_errors["zmin"] = _within(bbox["zmin"], expected_zmin, limits.max_seating_plane_error_mm, "STEP zmin")
        bbox_errors["height"] = _within(bbox["height"], expected_zmax - expected_zmin,
                                        limits.max_bbox_error_mm, "STEP height")

    if generated:
        parts = _match_parts(inspection, generated)
    else:
        # A detached STEP may be fused. Only a separately recognizable body gets a body assignment.
        def body_error(solid: dict) -> float:
            bounds = solid["bbox_mm"]
            return max(abs(bounds[key] - expected) for key, expected in asdict(body).items())

        solid_index = min(range(inspection["solid_count"]),
                          key=lambda index: body_error(inspection["solids"][index]))
        parts = [{"designator": None, "color": model.body_color} for _ in inspection["solids"]]
        if body_error(inspection["solids"][solid_index]) <= limits.max_bbox_error_mm:
            parts = [{"designator": None, "color": model.body_color if index == solid_index else model.lead_color}
                     for index in range(inspection["solid_count"])]
    inspection["part_roles"] = parts
    body_plane_error = None
    if package.mount_type != "smd":
        body_boxes = [solid["bbox_mm"] for solid, role in zip(inspection["solids"], parts)
                      if role["designator"] is None and all(
                          abs(solid["bbox_mm"][key] - value) <= limits.max_bbox_error_mm
                          for key, value in asdict(body).items()
                      )]
        if not body_boxes:
            raise ValueError("could not identify the through-hole body from the STEP envelope")
        body_plane_error = _within(min(box["zmin"] for box in body_boxes), z0,
                                   limits.max_seating_plane_error_mm, "STEP body seating plane")
        _within(max(box["zmax"] for box in body_boxes), dims.body_height.nom,
                limits.max_bbox_error_mm, "STEP through-hole body top")
    elif package.family in {"sot23", "soic", "qfp", "qfn", "dfn"} and generated:
        body_boxes = [solid["bbox_mm"] for solid, role in zip(inspection["solids"], parts)
                      if role["designator"] is None]
        body_plane_error = _within(min(box["zmin"] for box in body_boxes), dims.standoff.nom,
                                   limits.max_seating_plane_error_mm, "STEP molded body standoff")
        for bound, expected in asdict(body).items():
            actual = min(box[bound] for box in body_boxes) if bound.endswith("min") else max(
                box[bound] for box in body_boxes
            )
            _within(actual, expected, limits.max_bbox_error_mm, f"STEP molded body {bound}")

    targets = _contact_targets(spec, footprint)
    rings = {ring.designator: ring for ring in footprint.annular_rings}
    contacts = []
    checked = set()
    for piece in inspection["seating_slice"]["pieces"]:
        designator = parts[piece["solid_index"]]["designator"]
        box = piece["bbox_mm"]
        center = ((box["xmin"] + box["xmax"]) / 2, (box["ymin"] + box["ymax"]) / 2)
        if generated is None:
            candidates = [name for name, (x, y, width, height) in targets.items() if name not in checked
                          and hypot(center[0] - x, center[1] - y) <= limits.max_pin_to_pad_xy_error_mm
                          and max(abs(width - box["length"]), abs(height - box["width"]))
                          <= limits.max_bbox_error_mm]
            if len(candidates) == 1:
                designator = candidates[0]
        if designator is None:
            continue
        matching = [pad for pad in footprint.pads if pad.designator == designator]
        for mapping in package.land_pattern.pin_mapping_exceptions:
            if mapping.designator == designator:
                matching.extend(pad for pad in footprint.pads if pad.designator in mapping.pad_designators)
        if ring := rings.get(designator):
            limit = limits.max_pin_to_pad_xy_error_mm
            if any((box[key] < value - limit if key.endswith("min") else box[key] > value + limit)
                   for key, value in asdict(ring.bounds).items()):
                raise ValueError(f"STEP terminal {designator} extends outside the annular copper OD")
        elif not any(_contains_copper_center(pad, center, limits.max_pin_to_pad_xy_error_mm) for pad in matching):
            raise ValueError(f"STEP terminal {designator} has no corresponding copper at its contact center")
        error = None
        if designator in targets:
            x, y, _, _ = targets[designator]
            error = hypot(center[0] - x, center[1] - y)
            if error > limits.max_pin_to_pad_xy_error_mm:
                raise ValueError(f"STEP terminal {designator} deviates {error:.4g} mm from its nominal contact")
        checked.add(designator)
        contacts.append({"designator": designator, "bbox_mm": box, "nominal_xy_error_mm": error})
    if generated:
        required = set(targets) | {part["designator"] for part in parts if part["designator"] is not None}
        if missing := required - checked:
            raise ValueError(f"STEP terminals missing from Z=0 seating slice: {', '.join(sorted(missing))}")
    inspection["lead_contact_boxes_z0"] = contacts
    inspection["verification"] = {
        "envelope_errors_mm": bbox_errors, "body_plane_error_mm": body_plane_error,
        "verified_terminal_count": len(checked),
        "unresolved_terminals": sorted(targets.keys() - checked),
    }


def _publish(staged: list[tuple[Path, Path]], lock: Path, *, check_inputs: Callable[[], None] | None = None) -> None:
    """Serialize writes for a footprint and restore its prior outputs on a failed replace."""
    try:
        lock.mkdir()
    except FileExistsError as error:
        raise RuntimeError(f"another build is publishing this footprint: {lock}") from error
    try:
        if check_inputs is not None:
            check_inputs()
        snapshots = {}
        for source, target in staged:
            if target.exists():
                backup = source.with_name(f"{source.name}.previous")
                shutil.copyfile(target, backup)
                snapshots[target] = backup
        replaced = []
        try:
            for source, target in staged:
                source.replace(target)
                replaced.append(target)
        except BaseException:
            for target in reversed(replaced):
                if target in snapshots:
                    snapshots[target].replace(target)
                else:
                    target.unlink()
            raise
    finally:
        lock.rmdir()


def build_3d(
    spec_path: str | Path, *, standards: DesignStandards | None = None,
    models_dir: str | Path | None = None, audit_dir: str | Path | None = None,
    preview_external_colors: bool = False,
) -> BuildResult:
    """Build or inspect the Spec's model and publish verified STEP evidence."""
    from .render import render_footprint, render_step

    spec_path = Path(spec_path).resolve()
    standards = standards or load_design_standards()
    spec = load_spec(spec_path, standards=standards)
    footprint = resolve_footprint(spec, standards)
    model = spec.package.model3d
    models = Path(models_dir) if models_dir is not None else WORKSPACE_ROOT / standards.library_files.models_3d
    audit = Path(audit_dir) if audit_dir is not None else spec_path.parent / "audit"
    step_path = models / model.filename
    stem = step_path.stem
    metrics_path = audit / f"{stem}.inspection.json"
    mesh_path = audit / f"{stem}.mesh.json"
    preview_path = audit / f"{stem}.3d.png"
    overlay_path = audit / f"{stem}.overlay.png"
    models.mkdir(parents=True, exist_ok=True)
    audit.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".step-", dir=models) as tmp, TemporaryDirectory(prefix=".evidence-", dir=audit) as evidence:
        tmp, evidence = Path(tmp), Path(evidence)
        staged_step = tmp / model.filename
        staged_mesh = evidence / mesh_path.name
        generated = None
        if model.generator == "freecad_parametric":
            if spec.package.family != "custom" and not footprint.terminals:
                raise ValueError("parametric STEP generation requires nominal terminal dimensions")
            payload = tmp / "input.json"
            raw_metrics = tmp / "generated.json"
            payload.write_text(json.dumps(_resolved_input(spec, footprint)), encoding="utf-8")
            _run_freecad("freecad_gen.py", standards, "--input", payload, "--output", staged_step,
                         "--metrics", raw_metrics)
            generated = json.loads(raw_metrics.read_text(encoding="utf-8"))
        elif model.generator == "cadquery_script":
            from .cadquery_gen import build_cadquery_step

            script = spec_path.parent / model.script
            if script.resolve().parent != spec_path.parent:
                raise ValueError(f"CadQuery script resolves outside its component directory: {script}")
            generated = build_cadquery_step(script, spec, footprint, staged_step)
        else:
            input_step = spec_path.with_name(model.filename)
            if not input_step.is_file():
                input_step = step_path
            shutil.copyfile(input_step, staged_step)
        placement = {} if generated is not None else {
            "rotation_deg": model.rotation_deg, "offset_mm": model.offset_mm,
        }
        inspection = inspect_step(staged_step, standards=standards, mesh_path=staged_mesh, **placement)
        _verify(spec, footprint, standards, inspection, generated)
        if preview_external_colors and model.generator == "external_step":
            from .cadquery_gen import external_assembly_colors

            styles = external_assembly_colors(staged_step, model.rotation_deg, model.offset_mm)
            if styles is not None:
                try:
                    matched_styles = _match_parts(inspection, styles)
                except ValueError:
                    matched_styles = []  # Geometry is still independently verified by FreeCAD.
                for role, style in zip(inspection["part_roles"], matched_styles):
                    if style["color"] is not None:
                        role["color"] = style["color"]
        inspection["step_sha256"] = sha256(staged_step.read_bytes()).hexdigest()
        inspection["step_placement"] = {
            "mode": "baked_in_step" if generated else "external_placement",
            "offset_mm": model.offset_mm, "rotation_deg": model.rotation_deg,
        }
        staged_metrics = evidence / metrics_path.name
        preview, overlay = evidence / preview_path.name, evidence / overlay_path.name
        render_step(json.loads(staged_mesh.read_text(encoding="utf-8")), inspection, preview, footprint.name)
        render_footprint(footprint, inspection, overlay)
        staged_metrics.write_text(json.dumps(inspection, indent=2), encoding="utf-8")
        _publish([(staged_mesh, mesh_path), (preview, preview_path), (overlay, overlay_path),
                  (staged_metrics, metrics_path), (staged_step, step_path)], models / f".{stem}.publish")
    return BuildResult(step_path, metrics_path, mesh_path, preview_path, overlay_path, inspection)
