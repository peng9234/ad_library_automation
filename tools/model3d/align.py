"""Register supplier STEP geometry in the footprint's PCB coordinate system."""

from dataclasses import asdict, replace
from hashlib import sha256
from itertools import product
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import cadquery as cq
import numpy as np
from scipy.optimize import linear_sum_assignment
import yaml
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPCAFControl import STEPCAFControl_Reader, STEPCAFControl_Writer
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDF import TDF_Label, TDF_LabelSequence
from OCP.TDocStd import TDocStd_Document
from OCP.XCAFDoc import XCAFDoc_DocumentTool

from tools.auditor import model_rules
from tools.config import DesignStandards, _load_yaml, load_design_standards
from tools.spec.geometry import resolve_footprint
from tools.spec.schema import Model3d, load_spec

from . import builder
from .cadquery_gen import ZERO, exact_bounds, placement, section


def _quarter_turns():
    # Integer right-hand matrices for a single quarter turn around each PCB axis.
    turns = (np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]),
             np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]]),
             np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]]))
    choices = sorted(product((0, 90, -90, 180), repeat=3), key=lambda r: (sum(a != 0 for a in r), sum(map(abs, r))))
    rotations = {}
    for rx, ry, rz in choices:
        x, y, z = (np.linalg.matrix_power(a, n // 90 % 4) for a, n in zip(turns, (rx, ry, rz)))
        matrix = z @ y @ x
        actual = placement((rx, ry, rz)).Transformation()
        if not np.allclose(matrix, [[actual.Value(i, j) for j in range(1, 4)] for i in range(1, 4)],
                           rtol=0, atol=1e-12) or round(np.linalg.det(matrix)) != 1:
            raise RuntimeError("STEP rotation disagrees with extrinsic X/Y/Z placement")
        rotations.setdefault(tuple(matrix.flat), ((rx, ry, rz), matrix))
    if len(rotations) != 24:
        raise RuntimeError("expected 24 proper cube rotations")
    return tuple(rotations.values())


def _read_solids(path):
    try:
        values = cq.importers.importStep(str(path)).vals()
        solids = [solid for value in values for solid in value.Solids()]
    except Exception as error:
        raise ValueError(f"CadQuery could not import STEP {path}: {error}") from error
    if not solids or any(not solid.isValid() or solid.Volume() <= 0 for solid in solids):
        raise ValueError(f"STEP has no valid assembly of positive-volume solids: {path}")
    return solids


def _center(bounds):
    return np.array([(bounds[f"{a}min"] + bounds[f"{a}max"]) / 2 for a in "xy"])


def _section_boxes(solids, z):
    return [exact_bounds(piece) for solid in solids for piece in section(solid, z, exact_bounds(solid))]


def _match(boxes, targets, pad_sizes, offset, limits, distance):
    if not boxes or not targets:
        return np.empty((0, 2))
    target_xy = np.array([xy[:2] for xy in targets.values()])
    contact_xy = np.array([_center(box) for box, _ in boxes]) + offset
    contact_size = np.array([[box["length"], box["width"]] for box, _ in boxes])
    pad_size = np.array([pad_sizes[name][:2] for name in targets])
    through_hole = np.array([pad_sizes[name][2] for name in targets], dtype=bool)
    nominal = np.array([target[2:] for target in targets.values()], dtype=float)
    nominal_size = np.isfinite(nominal).all(axis=1)
    size_fit = np.all(contact_size[None, :, :] <= pad_size[:, None, :] + limits.max_bbox_error_mm, axis=2)
    size_fit[nominal_size] = np.all(abs(contact_size[None, :, :] - nominal[nominal_size, None, :])
                                    <= limits.max_bbox_error_mm + 1e-9, axis=2)
    depth_fit = through_hole[:, None] | ~np.array([below for _, below in boxes])[None, :]
    residuals = target_xy[:, None, :] - contact_xy[None, :, :]
    error = np.linalg.norm(residuals, axis=2)
    valid = (error <= distance + 1e-9) & size_fit & depth_fit
    # Prefer the largest one-to-one match, then the smallest XY residual.
    missing_cost = (len(targets) + 1) * (distance + 1)
    rows, cols = linear_sum_assignment(np.where(valid, error, missing_cost))
    found = valid[rows, cols]
    return residuals[rows[found], cols[found]]


def _fit_xy(boxes, targets, pad_sizes, initial, limits):
    seed_gate = 4 * limits.max_pin_to_pad_xy_error_mm
    seed = _match(boxes, targets, pad_sizes, (0, 0), limits, seed_gate)
    nudges = [(0.0, 0.0)]
    if len(seed):
        nudges.append(np.median(seed, axis=0))
    fits = [(shift, _match(boxes, targets, pad_sizes, shift, limits, limits.max_pin_to_pad_xy_error_mm))
            for shift in nudges]
    shift, residuals = min(fits, key=lambda fit: (-len(fit[1]), float(np.linalg.norm(fit[1]))))
    worst = float(max(np.linalg.norm(residuals, axis=1))) if len(residuals) else None
    return initial + shift, len(residuals), worst


def _cylinders(solids, xy_shift):
    for solid in solids:
        for face in solid.Faces():
            surface = BRepAdaptor_Surface(face.wrapped)
            if surface.GetType() == GeomAbs_Cylinder:
                cylinder = surface.Cylinder()
                x, y, z = cylinder.Location().Coord()
                yield dict(center_mm=(x + xy_shift[0], y + xy_shift[1], z),
                           axis=cylinder.Axis().Direction().Coord(), bbox_mm=exact_bounds(face))


def _external_spec(spec):
    model = spec.package.model3d
    package = spec.package.model_copy(update={"model3d": Model3d(
        filename=f"{spec.package.footprint_name}.step", generator="external_step",
        body_color=model.body_color, lead_color=model.lead_color)})
    return spec.model_copy(update={"package": package})


def _candidate(solids, rotation, size_error, spec, footprint, standards, targets, pad_sizes, expected_z):
    limits = standards.pcb.model_3d
    package = spec.package
    base, top = expected_z
    loc = cq.Location(placement(rotation))
    rotated = [solid.moved(loc) for solid in solids]
    bbox = exact_bounds(cq.Compound.makeCompound(rotated))
    dz = base - bbox["zmin"] if package.mount_type == "smd" else top - bbox["zmax"]
    initial = _center(asdict(footprint.model_bounds)) - _center(bbox)
    positioned = [solid.moved(cq.Location(cq.Vector(*initial, dz))) for solid in rotated]
    boxes = _section_boxes(positioned, 0.0)
    body = footprint.body_bounds
    body_in_slice = any(b["length"] > (body.xmax - body.xmin) / 2
                        and b["width"] > (body.ymax - body.ymin) / 2 for b in boxes)
    contacts = [(b, False) for b in boxes]
    if package.mount_type != "smd" and body_in_slice:
        for b in _section_boxes(positioned, -0.25):
            if all(max(abs(a[k] - b[k]) for k in ("xmin", "xmax", "ymin", "ymax")) > 1e-5 for a in boxes):
                contacts.append((b, True))
    xy, count, worst = _fit_xy(contacts, targets, pad_sizes, initial, limits)
    bbox = exact_bounds(cq.Compound.makeCompound(positioned))
    delta = xy - initial
    xy_error = max(abs(bbox[k] + delta[i] - getattr(footprint.model_bounds, k))
                   for i, axis in enumerate("xy") for k in (f"{axis}min", f"{axis}max"))
    z_error = abs(bbox["zmin"] - base) if base is not None else None
    seating_error, body_top_error = None, None
    if package.mount_type != "smd":
        bodies = model_rules._body_candidates(
            model_rules.step_preflight_context(spec, footprint, standards, {}),
            {"solids": [{"bbox_mm": exact_bounds(solid.moved(cq.Location(cq.Vector(*delta, 0))))}
                        for solid in positioned]})
        if bodies:
            _, body_box = min(bodies, key=lambda item: abs(item[1]["zmax"] - package.dimensions.body_height.nom))
            seating_error = abs(body_box["zmin"] - package.mounting_plane_z_mm)
            body_top_error = abs(body_box["zmax"] - package.dimensions.body_height.nom)
    else:
        seating_error = z_error
    cylinder_data = dict(cylindrical_faces=list(_cylinders(positioned, delta)))
    pin1 = model_rules.direction(model_rules.step_preflight_context(spec, footprint, standards, cylinder_data))
    return dict(rotation_deg=list(rotation), offset_mm=[float(xy[0]), float(xy[1]), dz],
                dimension_error_mm=size_error, xy_envelope_error_mm=xy_error,
                lower_z_error_mm=z_error, seating_error_mm=seating_error, body_top_error_mm=body_top_error,
                matched_pad_count=count, matched_pad_ratio=count / len(targets),
                max_pad_error_mm=worst, pin1_matches=pin1.status == "PASS")


def _r4_preflight(spec, footprint, standards, measured):
    context = model_rules.step_preflight_context(spec, footprint, standards, measured)
    rules = {rule_id: asdict(rule(context)) for rule_id, rule in model_rules.MODEL_AND_XREF_CHECKS.items()
             if rule_id.startswith("R4-")}
    pad_failures, pad_errors = model_rules.terminal_errors(context, measured)
    return dict(rules=rules, pad_errors_mm=pad_errors, pad_failures=pad_failures,
                bbox_mm=measured["bbox_mm"], solid_count=measured["solid_count"], volume_mm3=measured["volume_mm3"])


def _score(row, limits):
    plausible = (max(row["dimension_error_mm"], row["xy_envelope_error_mm"]) <= limits.max_bbox_error_mm + 1e-9
                 and row["seating_error_mm"] is not None
                 and row["seating_error_mm"] <= limits.max_seating_plane_error_mm + 1e-9
                 and (row["body_top_error_mm"] or 0.0) <= limits.max_bbox_error_mm + 1e-9
                 and (row["lower_z_error_mm"] is None
                      or row["lower_z_error_mm"] <= limits.max_seating_plane_error_mm + 1e-9))
    pad_error = row["max_pad_error_mm"]
    return (not plausible, -row["matched_pad_count"], round(pad_error, 6) if pad_error is not None else float("inf"),
            not row["pin1_matches"], round(row["dimension_error_mm"], 6),
            round(row["xy_envelope_error_mm"], 6), round(row["lower_z_error_mm"] or 0.0, 6))


def align_external_step(spec_path: Path, step_path: Path, *, standards: DesignStandards | None = None,
                        top_k: int = 5) -> dict:
    """Rank right-handed quarter turns, then check the winner in a separate FreeCAD process."""
    if top_k < 1:
        raise ValueError("top_k must be positive")
    spec_path, step_path = Path(spec_path).resolve(strict=True), Path(step_path).resolve(strict=True)
    standards = standards or load_design_standards()
    spec_digest, step_digest = (sha256(path.read_bytes()).hexdigest() for path in (spec_path, step_path))
    spec = _external_spec(load_spec(spec_path, standards=standards))
    footprint = resolve_footprint(spec, standards)
    limits = standards.pcb.model_3d
    layout_context = model_rules.step_preflight_context(spec, footprint, standards, {})
    targets = model_rules._targets(layout_context)
    if not targets:
        raise ValueError("Spec has no terminal or electrical pad positions for alignment")
    pad_sizes = {p.designator: (p.width_mm, p.height_mm, bool(p.hole_mm)) for p in footprint.pads}
    for name, (_, _, width, height) in targets.items():
        if name not in pad_sizes:
            pad_sizes[name] = (width, height, spec.package.mount_type == "tht")
    base, top = model_rules._expected_z(layout_context)
    body = footprint.model_bounds
    target_size = np.array((body.xmax - body.xmin, body.ymax - body.ymin,
                            top - (base if base is not None else spec.package.mounting_plane_z_mm)))
    solids = _read_solids(step_path)
    bounds = exact_bounds(cq.Compound.makeCompound(solids))
    size = np.array([bounds["length"], bounds["width"], bounds["height"]])
    # No nominal underside is available for tail-less through-hole models.
    axes = slice(None) if base is not None else slice(0, 2)
    rough = [(float(max(abs((abs(matrix) @ size - target_size)[axes]))), rotation)
             for rotation, matrix in _quarter_turns()]
    rough.sort(key=lambda row: row[0])
    shortlisted = [row for row in rough if row[0] <= limits.max_bbox_error_mm + 1e-9]
    if len(shortlisted) < max(8, top_k):
        shortlisted = rough[:max(8, top_k)]
    candidates = [_candidate(solids, rotation, error, spec, footprint, standards, targets, pad_sizes, (base, top))
                  for error, rotation in shortlisted]
    candidates.sort(key=lambda row: _score(row, limits))
    best = candidates[0]
    ambiguous = _score(best, limits) == _score(candidates[1], limits)
    measured = builder.inspect_step(step_path, standards=standards,
                                    rotation_deg=best["rotation_deg"], offset_mm=best["offset_mm"])
    result = _r4_preflight(spec, footprint, standards, measured)
    try:
        builder._verify(spec, footprint, standards, measured, None)
    except ValueError as error:
        result["verification_error"] = str(error)
    else:
        result["verification"] = measured["verification"]
    best["r4_ready"] = ("verification_error" not in result
                        and all(row["status"] != "FAIL" for row in result["rules"].values()))
    return dict(spec_sha256=spec_digest, step_sha256=step_digest, rotations_evaluated=len(rough),
                candidates_refined=len(candidates), target_pad_count=len(targets), candidates=candidates[:top_k],
                best=best, ambiguous=ambiguous, r4_ready=best["r4_ready"], freecad=result)


def bake_step(source: Path, destination: Path, rotation_deg, offset_mm) -> None:
    """Apply a rigid parent placement in XCAF without rebuilding styled parts or faces."""
    reader = STEPCAFControl_Reader()
    reader.SetColorMode(True)
    reader.SetSHUOMode(True)
    document = TDocStd_Document(TCollection_ExtendedString("BinXCAF"))
    if reader.ReadFile(str(source.resolve())) != IFSelect_RetDone or not reader.Transfer(document):
        raise ValueError(f"XCAF could not import styled STEP: {source}")
    tool = XCAFDoc_DocumentTool.ShapeTool_s(document.Main())
    roots = TDF_LabelSequence()
    tool.GetFreeShapes(roots)
    if not roots.Length():
        raise ValueError(f"XCAF STEP has no free shapes: {source}")
    assembly = tool.NewShape()
    TDataStd_Name.Set_s(assembly, TCollection_ExtendedString("PCB aligned assembly"))
    loc = placement(rotation_deg, offset_mm)
    for index, root in enumerate(roots, 1):
        children = TDF_LabelSequence()
        tool.GetComponents_s(root, children)
        if children.Length() == 1:
            child = TDF_Label()
            if tool.GetReferredShape_s(children.Value(1), child) and tool.IsAssembly_s(child):
                root_name, child_name = TDataStd_Name(), TDataStd_Name()
                if (root.FindAttribute(TDataStd_Name.GetID_s(), root_name)
                        and child.FindAttribute(TDataStd_Name.GetID_s(), child_name)
                        and root_name.Get().ToExtString() == child_name.Get().ToExtString()):
                    # A redundant same-name root is tolerated at the top level of a
                    # CadQuery STEP. Nested under the placement it needs its own name.
                    title = f"{root_name.Get().ToExtString()} (source assembly {index})"
                    TDataStd_Name.Set_s(root, TCollection_ExtendedString(title))
        tool.AddComponent(assembly, root, loc)
    tool.UpdateAssemblies()
    writer = STEPCAFControl_Writer()
    writer.SetColorMode(True)
    writer.SetSHUOMode(True)
    if not writer.Transfer(document) or writer.Write(str(destination.resolve())) != IFSelect_RetDone:
        raise ValueError(f"XCAF could not export aligned STEP: {destination}")


def _with_model3d(spec_path, data, model):
    """Replace the model block while retaining the original Spec's source comments."""
    text = spec_path.read_text(encoding="utf-8-sig")
    root = yaml.compose(text, Loader=yaml.SafeLoader)
    package = next(value for key, value in root.value if key.value == "package")
    fields = [(key, value) for key, value in package.value if key.value == "model3d"]
    if not root.flow_style and not package.flow_style and fields:
        key, value = fields[0]
        lines = text.splitlines(keepends=True)
        start = key.start_mark.line
        inline = value.start_mark.line == start
        if value.start_mark.line >= start and (not inline or value.flow_style):
            end = value.end_mark.line + int(bool(value.flow_style))
            while end > start + 1 and (not lines[end - 1].strip() or lines[end - 1].lstrip().startswith("#")):
                end -= 1
            block = yaml.safe_dump({"model3d": model}, allow_unicode=True, sort_keys=False)
            replacement = [" " * key.start_mark.column + line for line in block.splitlines(keepends=True)]
            return "".join([*lines[:start], *replacement, *lines[end:]])
    data["package"]["model3d"] = model
    return yaml.safe_dump(data, allow_unicode=True, sort_keys=False)


def apply_alignment(spec_path: Path, step_path: Path, alignment: dict | None = None, *,
                    bake: bool = False, standards: DesignStandards | None = None,
                    models_dir: Path | None = None, audit_dir: Path | None = None) -> builder.BuildResult:
    """Stage the updated Spec and STEP, then publish them with verified preview evidence."""
    spec_path, step_path = Path(spec_path).resolve(strict=True), Path(step_path).resolve(strict=True)
    standards = standards or load_design_standards()
    report = alignment or align_external_step(spec_path, step_path, standards=standards)
    if not report["r4_ready"] or report["ambiguous"]:
        raise ValueError("alignment requires an unambiguous, FreeCAD-verified candidate")
    best = report["best"]

    def check_inputs():
        if any(sha256(path.read_bytes()).hexdigest() != report[key] for path, key in (
                (spec_path, "spec_sha256"), (step_path, "step_sha256"))):
            raise ValueError("Spec or external STEP changed since alignment")

    check_inputs()
    spec = _external_spec(load_spec(spec_path, standards=standards))
    model = spec.package.model3d
    data = _load_yaml(spec_path)
    model_fields = model.model_dump(mode="json", exclude={"script", "custom_primitives"}) | {
        "rotation_deg": list(ZERO) if bake else best["rotation_deg"],
        "offset_mm": list(ZERO) if bake else best["offset_mm"],
    }
    models = models_dir or builder.WORKSPACE_ROOT / standards.library_files.models_3d
    audit = audit_dir or spec_path.parent / "audit"
    models.mkdir(parents=True, exist_ok=True)
    audit.mkdir(parents=True, exist_ok=True)
    with (TemporaryDirectory(prefix=".align-spec-", dir=spec_path.parent) as spec_tmp,
          TemporaryDirectory(prefix=".align-step-", dir=models) as step_tmp,
          TemporaryDirectory(prefix=".align-evidence-", dir=audit) as audit_tmp):
        staged_spec = Path(spec_tmp) / spec_path.name
        staged_spec.write_text(_with_model3d(spec_path, data, model_fields), encoding="utf-8")
        source = staged_spec.with_name(model.filename)
        if bake:
            bake_step(step_path, source, best["rotation_deg"], best["offset_mm"])
        else:
            shutil.copyfile(step_path, source)
        sibling = spec_path.with_name(model.filename)
        if sibling.is_file() and sibling.read_bytes() != source.read_bytes():
            raise ValueError(f"component-local STEP would shadow the aligned archive: {sibling}")
        staged = builder.build_3d(staged_spec, standards=standards, models_dir=step_tmp, audit_dir=audit_tmp,
                                  preview_external_colors=True)
        verified_spec = load_spec(staged_spec, standards=standards)
        footprint = resolve_footprint(verified_spec, standards)
        checks = _r4_preflight(verified_spec, footprint, standards, staged.metrics)
        if any(row["status"] == "FAIL" for row in checks["rules"].values()):
            raise ValueError(f"aligned STEP failed staged R4 checks: {checks['rules']}")
        result = replace(staged, step_path=models / staged.step_path.name,
                         **{name: audit / getattr(staged, name).name for name in
                            ("metrics_path", "mesh_path", "preview_path", "overlay_path")})
        paths = [(getattr(staged, name), getattr(result, name)) for name in
                 ("step_path", "metrics_path", "mesh_path", "preview_path", "overlay_path")]
        builder._publish([*paths, (staged_spec, spec_path)], models / f".{result.step_path.stem}.publish",
                         check_inputs=check_inputs)
    return result
