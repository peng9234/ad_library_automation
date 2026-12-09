"""Measure an arbitrary STEP by independently reading its OpenCASCADE geometry."""

from __future__ import annotations

import argparse
from functools import partial
import json
from pathlib import Path

if __package__:
    from ._brep import bounds, measure, mesh, placed, read_step, run_with_freecad, slab
else:
    from _brep import bounds, measure, mesh, placed, read_step, run_with_freecad, slab

DEFLECTION_MM = 0.015
DENSE_ARRAY_SOLIDS = 128


def mesh_absolute(shape, deflection):
    from MeshPart import meshFromShape

    tessellation = meshFromShape(Shape=shape, LinearDeflection=deflection,
                                 AngularDeflection=0.5, Relative=False)
    vertices, triangles = tessellation.Topology
    return {"vertices_mm": [tuple(vertex) for vertex in vertices], "triangles": triangles}


def section(solids, app, part, zmin, zmax, tessellate):
    pieces = []
    for index, solid in enumerate(solids):
        clipped = slab(solid, app, part, zmin, zmax)
        if clipped is None:
            continue
        for segment in clipped.Solids:
            bbox = bounds(segment)
            pieces.append({"solid_index": index, "bbox_mm": bbox, **tessellate(segment)})
    return {"z_range_mm": [zmin, zmax], "pieces": pieces}


def inspect(args, app, part):
    shape = read_step(part, args.input)
    shape = placed(shape, app, args.rotation, args.offset)
    metrics = measure(shape)
    solids = shape.Solids
    # Relative tessellation creates thousands of facets per miniature terminal.
    # Dense arrays use an absolute mesh tolerance and retain exact BRep bounds,
    # solid validity, and the true intersection with each seating slab.
    mesh_shape = mesh_absolute if len(solids) >= DENSE_ARRAY_SOLIDS else mesh
    tessellate = partial(mesh_shape, deflection=DEFLECTION_MM)
    metrics["solids"] = [
        {"bbox_mm": bounds(solid), "volume_mm3": solid.Volume} for solid in solids
    ]
    metrics["cylindrical_faces"] = [
        {"center_mm": tuple(surface.Center), "axis": tuple(surface.Axis),
         "radius_mm": surface.Radius, "bbox_mm": bounds(face)}
        for face in shape.Faces if isinstance(surface := face.Surface, part.Cylinder)
    ]
    metrics["bottom_slice"] = section(solids, app, part, -0.05, 0.15, tessellate)
    metrics["seating_slice"] = section(solids, app, part, -1e-5, 1e-5, tessellate)
    tessellation = {"solids": [tessellate(solid) for solid in solids]}
    if not solids:
        tessellation["other_geometry"] = mesh(shape, DEFLECTION_MM)
    if args.mesh:
        args.mesh.write_text(json.dumps(tessellation, separators=(",", ":")), encoding="utf-8")
    else:
        metrics["mesh"] = tessellation
    payload = json.dumps(metrics, indent=2)
    if args.output:
        args.output.write_text(payload, encoding="utf-8")
    else:
        print(payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", "--metrics", type=Path)
    parser.add_argument("--mesh", type=Path)
    parser.add_argument("--rotation", nargs=3, type=float, default=(0.0, 0.0, 0.0))
    parser.add_argument("--offset", nargs=3, type=float, default=(0.0, 0.0, 0.0))
    run_with_freecad(inspect, parser.parse_args())


if __name__ == "__main__":
    main()
