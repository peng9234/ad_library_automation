"""Draw millimetre-scaled PCB artwork and the measured embedded STEP projection."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.path import Path
from matplotlib.patches import Circle, Patch, PathPatch
from shapely.geometry.polygon import orient

from .model_rules import project
from .pcb_geometry import artwork, hole_shape, pad_shape


def polygon_patch(polygon, **style):
    polygon = orient(polygon, sign=1)
    paths = [Path(ring.coords, closed=True) for ring in (polygon.exterior, *polygon.interiors)]
    return PathPatch(Path.make_compound_path(*paths), **style)


def render_overlay(footprint, inspection, path):
    def draw(shape, face, edge, alpha):
        if shape.geom_type == "Polygon":
            axes.add_patch(polygon_patch(shape, facecolor=face, edgecolor=edge, linewidth=0.8, alpha=alpha))
        elif hasattr(shape, "geoms"):
            for part in shape.geoms:
                draw(part, face, edge, alpha)

    figure, axes = plt.subplots(figsize=(8, 6.5))
    try:
        for collection in ("TopOverlay", "TopPaste", "TopSolder"):
            color = {"TopOverlay": "#454650", "TopPaste": "#9064af", "TopSolder": "#539b65"}[collection]
            for _, shape in artwork(footprint, collection):
                draw(shape, color, color, 0.6)
        mechanical = {item["layer"] for kind in ("tracks", "arcs", "fills", "regions")
                      for item in footprint.get(kind, ()) if item["layer"].startswith("Mechanical")}
        for layer in sorted(mechanical):
            for _, shape in artwork(footprint, layer):
                draw(shape, "none", "#999999", 0.7)
        for _, shape in artwork(footprint, "TopLayer"):
            draw(shape, "#e8a249", "#ac6113", 0.7)
        for pad in footprint["pads"]:
            if pad["plated"] or not pad["hole_mm"]:
                draw(pad_shape(pad), "#e8a249", "#ac6113", 0.7)
            if pad["hole_mm"] and pad["hole_shape"] in (0, 2):
                draw(hole_shape(pad), "white", "#526173", 1)
            axes.text(pad["x_mm"], pad["y_mm"], pad["designator"], ha="center", va="center", fontsize=8)
        for mesh in inspection["mesh"]["solids"]:
            draw(project(mesh), "#39a2bd", "#166177", 0.32)
        for terminal in inspection["seating_slice"]["pieces"]:
            draw(project(terminal), "none", "#167d83", 0.9)
        for face in inspection["cylindrical_faces"]:
            if abs(face["axis"][2]) > 0.999:
                axes.add_patch(Circle(face["center_mm"][:2], face["radius_mm"], fill=False,
                                      edgecolor="#166177", linestyle="--", linewidth=0.8))
        axes.set_aspect("equal")
        axes.autoscale_view()
        axes.margins(0.13)
        xmin, xmax = axes.get_xlim()
        ymin, ymax = axes.get_ylim()
        bar = min(1.0, (xmax-xmin)/4)
        axes.plot([xmin+bar/5, xmin+1.2*bar], [ymin+bar/5]*2, color="black", linewidth=2)
        axes.text(xmin+0.7*bar, ymin+bar/3, f"{bar:g} mm", ha="center", va="bottom")
        arrow = min(xmax-xmin, ymax-ymin) * 0.09
        for label, end, text_offset in (("+X", (arrow, 0), (5, -4)), ("+Y", (0, arrow), (1, 5))):
            axes.annotate("", xy=end, xytext=(0, 0), arrowprops={"arrowstyle": "->"})
            axes.annotate(label, xy=end, xytext=text_offset, textcoords="offset points", fontsize=9)
        axes.plot(0, 0, "k+")
        axes.set(xlabel="X (mm)", ylabel="Y (mm)", title=f"{footprint['name']} | top view")
        axes.legend(handles=[Patch(color="#e8a249", label="PcbLib copper"),
                             Patch(color="#39a2bd", label="Embedded STEP",
                                   alpha=0.5), Line2D([], [], color="#167d83", label="STEP seating slice")],
                    loc="upper right")
        figure.tight_layout()
        figure.savefig(path, dpi=180)
    finally:
        plt.close(figure)
