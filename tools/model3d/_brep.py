"""Small OpenCASCADE helpers shared by the two FreeCAD entry points."""

import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def load_freecad(profile: Path):
    """Initialize the bundled Windows Python with a private FreeCAD profile."""
    for key in ("FREECAD_USER_HOME", "FREECAD_USER_DATA", "FREECAD_USER_TEMP"):
        os.environ[key] = str(profile)
    if os.name == "nt":
        bin_dir = Path(sys.executable).parent
        lib_dir = bin_dir.parent / "lib"
        if (lib_dir / "Part.pyd").is_file():
            sys.path.insert(0, str(lib_dir))
            os.environ["PATH"] = os.pathsep.join((str(bin_dir), str(lib_dir), os.environ["PATH"]))
    import FreeCAD
    import Part

    return FreeCAD, Part


def run_with_freecad(callback, args):
    with TemporaryDirectory(prefix="freecad-profile-") as profile:
        app, part = load_freecad(Path(profile))
        callback(args, app, part)


def bounds(shape) -> dict:
    box = shape.optimalBoundingBox(False, False)
    return {
        "xmin": box.XMin, "xmax": box.XMax, "ymin": box.YMin, "ymax": box.YMax,
        "zmin": box.ZMin, "zmax": box.ZMax,
        "length": box.XLength, "width": box.YLength, "height": box.ZLength,
    }


def mesh(shape, deflection: float) -> dict:
    vertices, triangles = shape.tessellate(deflection)
    return {"vertices_mm": [tuple(v) for v in vertices], "triangles": triangles}


def measure(shape) -> dict:
    if shape.isNull():
        raise ValueError("STEP geometry is empty")
    solids = shape.Solids
    return {
        "bbox_mm": bounds(shape),
        "solid_count": len(solids),
        "volume_mm3": sum(solid.Volume for solid in solids),
        "is_valid": bool(solids) and shape.isValid() and all(solid.isValid() for solid in solids),
    }


def placed(shape, app, rotation, offset):
    """Rotate about PCB axes in X, Y, Z order and then translate in PCB coordinates."""
    for axis, angle in zip(((1, 0, 0), (0, 1, 0), (0, 0, 1)), rotation):
        if angle:
            shape.rotate(app.Vector(), app.Vector(*axis), angle)
    if any(offset):
        shape.translate(app.Vector(*offset))
    return shape


def read_step(part, path):
    return part.read(str(path.resolve()))


def slab(shape, app, part, zmin, zmax):
    """Intersect a solid with a horizontal slab using its true BRep geometry."""
    box = bounds(shape)
    if box["zmax"] <= zmin or box["zmin"] >= zmax:
        return None
    cutter = part.makeBox(box["length"] + 2, box["width"] + 2, zmax - zmin,
                          app.Vector(box["xmin"] - 1, box["ymin"] - 1, zmin))
    clipped = shape.common(cutter)
    return None if clipped.isNull() or not clipped.Solids else clipped
