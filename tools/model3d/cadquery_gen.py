"""Build colored STEP assemblies from trusted, component-local CadQuery scripts."""

from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_file_location
from math import radians
from pathlib import Path
import sys
from uuid import uuid4

import cadquery as cq
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.gp import gp_Ax1, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec
from OCP.TopLoc import TopLoc_Location

from tools.spec.geometry import ResolvedFootprint
from tools.spec.schema import ComponentSpec

AXES = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
ZERO = (0.0, 0.0, 0.0)
SECTION_HALF_WIDTH = 1e-5


def placement(rotation, offset=ZERO) -> TopLoc_Location:
    """Extrinsic X, Y, Z rotations followed by a PCB-coordinate translation."""
    transform = gp_Trsf()
    for axis, angle in zip(AXES, rotation, strict=True):
        if angle:
            turn = gp_Trsf()
            turn.SetRotation(gp_Ax1(gp_Pnt(), gp_Dir(*axis)), radians(angle))
            transform.PreMultiply(turn)
    transform.SetTranslationPart(gp_Vec(*offset))
    return TopLoc_Location(transform)


def exact_bounds(shape: cq.Shape) -> dict:
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape.wrapped, box, False, False)
    xmin, ymin, zmin, xmax, ymax, zmax = box.Get()
    return dict(xmin=xmin, xmax=xmax, ymin=ymin, ymax=ymax, zmin=zmin, zmax=zmax,
                length=xmax - xmin, width=ymax - ymin, height=zmax - zmin)


def section(shape: cq.Shape, z: float, bounds: dict) -> list[cq.Solid]:
    """Keep separate cross-section regions, including contacts tangent to the plane."""
    lo, hi = z - SECTION_HALF_WIDTH, z + SECTION_HALF_WIDTH
    if bounds["zmax"] <= lo or bounds["zmin"] >= hi:
        return []
    cutter = cq.Solid.makeBox(bounds["length"] + 2, bounds["width"] + 2, hi - lo,
                             cq.Vector(bounds["xmin"] - 1, bounds["ymin"] - 1, lo))
    return shape.intersect(cutter).Solids()


class CadQueryModel:
    """Collect named solids and their optional PCB contact identities."""

    def __init__(self, spec: ComponentSpec):
        model = spec.package.model3d
        self.assembly = cq.Assembly(name=spec.package.footprint_name)
        self.parts: list[dict] = []
        self.solids: list[cq.Solid] = []
        self._placement = cq.Location(placement(model.rotation_deg, model.offset_mm))
        self._body_color = model.body_color
        self._lead_color = model.lead_color

    def add(self, shape: cq.Workplane | cq.Shape, *, name: str,
            color: tuple[float, float, float] | None = None, designator: str | None = None,
            designators: tuple[str, ...] | None = None) -> None:
        """Register individual solids, or export named contacts as one compound node."""
        values = shape.vals() if isinstance(shape, cq.Workplane) else [shape]
        solids = [solid for value in values if isinstance(value, cq.Shape) for solid in value.Solids()]
        if not solids:
            raise ValueError(f"CadQuery part {name!r} has no solids")
        grouped = designators is not None
        if designators is None:
            contacts = (designator,) * len(solids)
        else:
            if designator is not None or len(designators) != len(solids) or len(set(designators)) != len(solids):
                raise ValueError(f"CadQuery compound {name!r} requires one unique designator per solid")
            contacts = designators
        default_color = self._lead_color if grouped or designator is not None else self._body_color
        rgb = tuple(color if color is not None else default_color)
        if len(rgb) != 3 or not all(0 <= channel <= 1 for channel in rgb):
            raise ValueError(f"CadQuery part {name!r} requires three RGB channels in [0, 1]")
        placed_solids = []
        style = cq.Color(*rgb, 1.0)
        for index, (solid, contact) in enumerate(zip(solids, contacts, strict=True), 1):
            part_name = name if len(solids) == 1 else f"{name}_{index}"
            solid = solid.moved(self._placement)
            if not solid.isValid() or solid.Volume() <= 0:
                raise ValueError(f"CadQuery part {part_name!r} is not a valid positive-volume solid")
            if not grouped:
                self.assembly.add(solid, name=part_name, color=style)
            placed_solids.append(solid)
            self.parts.append(dict(designator=contact, bbox_mm=exact_bounds(solid), color=rgb))
        self.solids.extend(placed_solids)
        if grouped:
            self.assembly.add(cq.Compound.makeCompound(placed_solids), name=name, color=style)


def build_cadquery_step(script_path: Path, spec: ComponentSpec, footprint: ResolvedFootprint,
                        output_step: Path) -> dict:
    script_path = script_path.resolve(strict=True)
    module_name = f"_cadquery_model_{uuid4().hex}"
    module_spec = spec_from_file_location(module_name, script_path,
                                          loader=SourceFileLoader(module_name, str(script_path)))
    module = module_from_spec(module_spec)
    model = CadQueryModel(spec)
    sys.modules[module_spec.name] = module
    try:
        exec(compile(script_path.read_bytes(), str(script_path), "exec", dont_inherit=True), module.__dict__)
        build_model = getattr(module, "build_model", None)
        if not callable(build_model):
            raise ValueError("expected build_model(spec, footprint, model)")
        build_model(spec, footprint, model)
    except Exception as error:
        raise ValueError(f"CadQuery script {script_path}: {error}") from error
    finally:
        sys.modules.pop(module_spec.name)
    if not model.solids:
        raise ValueError(f"CadQuery script produced no solids: {script_path}")
    compound = cq.Compound.makeCompound(model.solids)
    if not compound.isValid():
        raise ValueError(f"CadQuery assembly is invalid: {script_path}")
    # The independent FreeCAD round trip measures the exported seating slice.
    model.assembly.export(str(output_step.resolve()), exportType="STEP")
    return dict(solid_count=len(model.solids), volume_mm3=sum(solid.Volume() for solid in model.solids),
                is_valid=True, bbox_mm=exact_bounds(compound), parts=model.parts)


def external_assembly_colors(path: Path, rotation, offset) -> dict | None:
    """Read solid-level styles for preview. A plain or faceted STEP may have none."""
    try:
        assembly = cq.Assembly.importStep(str(path))
    except (ValueError, RuntimeError):
        return None
    transform = cq.Location(placement(rotation, offset))
    parts = []
    volume = 0.0
    for shape, _, location, color in assembly:
        for solid in shape.moved(transform * location).Solids():
            parts.append(dict(designator=None, bbox_mm=exact_bounds(solid),
                              color=color.toTuple()[:3] if color is not None else None))
            volume += solid.Volume()
    if any(part["color"] is not None for part in parts):
        return dict(solid_count=len(parts), volume_mm3=volume, parts=parts)
    return None
