"""Render STEP meshes and PCB inspection overlays using Matplotlib Agg."""

from __future__ import annotations

from math import atan, cos, radians, sin, sqrt
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyBboxPatch, Patch, Rectangle
from matplotlib.transforms import Affine2D

from tools.spec.geometry import Bounds, ResolvedFootprint, centered_bounds


def _triangles(mesh: dict) -> np.ndarray:
    vertices = np.asarray(mesh["vertices_mm"], dtype=float).reshape((-1, 3))
    indices = np.asarray(mesh["triangles"], dtype=int).reshape((-1, 3))
    return vertices[indices]


def _rasterize(faces: np.ndarray, colors: np.ndarray, camera: np.ndarray):
    """Project triangles and resolve occlusion per pixel for an orthographic view."""
    projected = faces @ camera.T
    flat = projected.reshape(-1, 3)
    low, high = flat[:, :2].min(axis=0), flat[:, :2].max(axis=0)
    margin = (high - low).max() * 0.07
    low, high = low - margin, high + margin
    width, height = np.maximum(2, np.ceil(900 * (high - low) / (high - low).max()).astype(int))
    pixels = (projected[:, :, :2] - low) * (width, height) / (high - low)
    triangles = np.concatenate((pixels, projected[:, :, 2:]), axis=2)
    normals = np.cross(projected[:, 1] - projected[:, 0], projected[:, 2] - projected[:, 0])
    lengths = np.linalg.norm(normals, axis=1)
    unit_normals = np.divide(normals, lengths[:, None], out=np.zeros_like(normals), where=lengths[:, None] > 0)
    intensity = 0.60 + 0.47 * np.maximum(0.0, unit_normals @ np.array([-0.32, 0.62, 0.71]))
    shaded = np.clip(colors * intensity[:, None], 0, 1)
    image = np.ones((height, width, 4), dtype=np.uint8) * 255
    image[:, :, 3] = 0
    depth = np.full((height, width), -np.inf)
    for triangle, color in zip(triangles, shaded, strict=True):
        a, b, c = triangle
        ab, ac = b - a, c - a
        area = ab[0] * ac[1] - ab[1] * ac[0]
        if abs(area) < 1e-9:
            continue
        x0, y0 = np.floor(triangle[:, :2].min(axis=0)).astype(int)
        x1, y1 = np.ceil(triangle[:, :2].max(axis=0)).astype(int)
        xx = np.arange(x0, x1)[None, :] + 0.5 - a[0]
        yy = np.arange(y0, y1)[:, None] + 0.5 - a[1]
        u = (xx * ac[1] - yy * ac[0]) / area
        v = (ab[0] * yy - ab[1] * xx) / area
        z = a[2] + u * ab[2] + v * ac[2]
        section = np.s_[y0:y1, x0:x1]
        visible = (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (z > depth[section])
        depth[section][visible] = z[visible]
        image[section][visible] = (*np.round(255 * color).astype(np.uint8), 255)
    return image, (low[0], high[0], low[1], high[1])


def render_step(mesh: dict, metrics: dict, output: str | Path, name: str) -> None:
    """Render an isometric view and orthographic top and front views."""
    view_faces, colors = [], []
    for solid, role in zip(mesh["solids"], metrics["part_roles"], strict=True):
        faces = _triangles(solid)
        view_faces.extend(faces)
        colors.extend([role["color"]] * len(faces))
    faces, colors = np.asarray(view_faces), np.asarray(colors)
    azimuth, elevation = radians(-45), atan(1 / sqrt(2))
    camera = np.array([cos(elevation) * cos(azimuth), cos(elevation) * sin(azimuth), sin(elevation)])
    right = np.array([-sin(azimuth), cos(azimuth), 0])
    iso_camera = np.vstack((right, np.cross(camera, right), camera))
    fig = plt.figure(figsize=(11, 5.8), layout="constrained")
    try:
        grid = fig.add_gridspec(2, 2, width_ratios=(1.75, 1))
        fig.suptitle(f"{name}  /  STEP inspection", fontweight="bold")
        iso = fig.add_subplot(grid[:, 0])
        top, front = fig.add_subplot(grid[0, 1]), fig.add_subplot(grid[1, 1])
        views = [(iso, "Isometric", iso_camera),
                 (top, "Top (XY)", np.eye(3)),
                 (front, "Front (XZ)", np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]]))]
        for ax, title, orientation in views:
            raster, extent = _rasterize(faces, colors, orientation)
            ax.imshow(raster, origin="lower", extent=extent, interpolation="hanning", zorder=1)
            ax.set_title(title)
            if ax is iso:
                ax.set_axis_off()
                continue
            ax.set(xlabel="X (mm)", ylabel="Y (mm)" if ax is top else "Z (mm)")
            if ax is front:
                ax.axhline(0, color="#286e83", linestyle="--", linewidth=0.85, zorder=0)
            ax.grid(color="#e2e8f0", linewidth=0.6)
            ax.set_axisbelow(True)
        fig.savefig(output, dpi=190, facecolor="white")
    finally:
        plt.close(fig)


def _patch(box: Bounds, radius: float = 0.0, **style):
    size = (box.xmax - box.xmin, box.ymax - box.ymin)
    if radius:
        return FancyBboxPatch((box.xmin, box.ymin), *size,
                              boxstyle=f"round,pad=0,rounding_size={radius}", **style)
    return Rectangle((box.xmin, box.ymin), *size, **style)


def render_footprint(footprint: ResolvedFootprint, metrics: dict, output: str | Path) -> None:
    """Compare the PCB primitives with the actual STEP underside in an XY plot."""
    from tools.auditor.overlay import polygon_patch
    from tools.auditor.pcb_geometry import arc_shape, region_shape

    fig, ax = plt.subplots(figsize=(9, 7.1), layout="constrained")
    try:
        palette = {"copper": "#cb801d", "mask": "#248560", "paste": "#428bd0", "silk": "#243140",
                   "assembly": "#96557c", "courtyard": "#773ec1", "projection": "#3c536d",
                   "terminal": "#0d5966", "reference": "#8090a0"}
        for pad in footprint.pads:
            radius = pad.corner_radius_mm
            if pad.plated or not pad.hole_mm:
                ax.add_patch(_patch(pad.bounds, radius, facecolor="#f5d7a3", edgecolor=palette["copper"], zorder=2))
            if pad.solder_mask_enabled:
                expansion = pad.solder_mask_expansion_mm
                ax.add_patch(_patch(pad.bounds.expand(expansion), max(0, radius + expansion),
                                    fill=False, edgecolor=palette["mask"], linestyle="--", zorder=4))
            if pad.paste_mask_enabled:
                expansion = pad.paste_mask_expansion_mm
                ax.add_patch(_patch(pad.bounds.expand(expansion), max(0, radius + expansion),
                                    facecolor=palette["paste"], edgecolor="none", alpha=0.28, zorder=3))
            if pad.hole_mm:
                hole = centered_bounds(pad.x_mm, pad.y_mm, pad.slot_length_mm or pad.hole_mm, pad.hole_mm)
                rotation = Affine2D().rotate_deg_around(pad.x_mm, pad.y_mm, pad.slot_rotation_deg)
                ax.add_patch(_patch(hole, pad.hole_mm / 2, facecolor="white", edgecolor="#526173",
                                    linewidth=0.7, zorder=5, transform=rotation + ax.transData))
            ax.text(pad.x_mm, pad.y_mm, pad.designator, fontsize=8, color="#172331", zorder=9,
                    ha="center", va="center", bbox={"fc": "white", "ec": "none", "alpha": 0.68, "pad": 0.5})
        for fill in footprint.paste_windows:
            ax.add_patch(_patch(fill.bounds, facecolor=palette["paste"], alpha=0.5, edgecolor="none", zorder=3))
        aperture_styles = {
            "TopLayer": dict(facecolor="#f5d7a3", edgecolor=palette["copper"], zorder=2),
            "TopSolder": dict(fill=False, edgecolor=palette["mask"], linestyle="--", zorder=4),
            "TopPaste": dict(facecolor=palette["paste"], edgecolor="none", alpha=0.28, zorder=3),
        }
        for arc in footprint.pad_arcs:
            shape = arc_shape(dict(cx_mm=arc.center_mm[0], cy_mm=arc.center_mm[1], radius_mm=arc.radius_mm,
                                   start_deg=arc.start_deg, end_deg=arc.end_deg, width_mm=arc.width_mm))
            ax.add_patch(polygon_patch(shape, **aperture_styles[arc.layer]))
        for region in footprint.regions:
            shape = region_shape({"points_mm": region.points_mm})
            ax.add_patch(polygon_patch(shape, **aperture_styles[region.layer]))
        for lines, key, linestyle, zorder in (
            (footprint.reference_outline, "reference", ":", 1),
            (footprint.courtyard, "courtyard", "--", 1),
            (footprint.assembly, "assembly", "-.", 6),
            (footprint.silkscreen, "silk", "-", 8),
        ):
            for line in lines:
                ax.plot(*zip(line.start_mm, line.end_mm), color=palette[key],
                        linestyle=linestyle, solid_capstyle="round", linewidth=1.25, zorder=zorder)
        marker = footprint.pin1_marker
        if marker is not None:
            ax.add_patch(Circle(marker.center_mm, marker.diameter_mm / 2, color=palette["silk"], zorder=8))
        for piece in metrics["bottom_slice"]["pieces"]:
            polygon = _triangles(piece)[:, :, :2]
            ax.add_collection(PolyCollection(polygon, facecolors=palette["projection"],
                                            edgecolors="none", alpha=0.10, zorder=5))
        for contact in metrics["lead_contact_boxes_z0"]:
            box = contact["bbox_mm"]
            bounds = Bounds(box["xmin"], box["xmax"], box["ymin"], box["ymax"])
            ax.add_patch(_patch(bounds, fill=False, edgecolor=palette["terminal"],
                                linewidth=1.0, linestyle=":", zorder=7))
        ax.axhline(0, color="#8794a2", linewidth=0.65, zorder=0)
        ax.axvline(0, color="#8794a2", linewidth=0.65, zorder=0)
        ax.plot(0, 0, marker="+", color="#334155", markersize=8, zorder=9)
        ax.set(aspect="equal", xlabel="X (mm)", ylabel="Y (mm)",
               title=f"{footprint.name}  /  PCB and STEP underside")
        ax.autoscale()
        ax.margins(0.09)
        ax.set_axisbelow(True)
        ax.grid(color="#e2e8f0", linewidth=0.65)
        handles = [Patch(facecolor="#f5d7a3", edgecolor=palette["copper"], label="Copper"),
                   Line2D([], [], color=palette["mask"], ls="--", label="Solder mask opening"),
                   Patch(facecolor=palette["paste"], alpha=0.5, label="Paste"),
                   Line2D([], [], color=palette["silk"],
                          label="Silkscreen / pin 1" if marker is not None else "Silkscreen"),
                   Line2D([], [], color=palette["assembly"], ls="-.", label="Assembly"),
                   Line2D([], [], color=palette["courtyard"], ls="--", label="Courtyard"),
                   Patch(facecolor=palette["projection"], alpha=0.3, label="STEP −0.05 to +0.15 mm"),
                   Line2D([], [], color=palette["terminal"], ls=":", label="Terminal at Z = 0")]
        if footprint.reference_outline:
            handles.append(Line2D([], [], color=palette["reference"], ls=":", label="Reference outline"))
        fig.legend(handles=handles, loc="outside lower center", ncols=3, frameon=False)
        fig.savefig(output, dpi=200, facecolor="white")
    finally:
        plt.close(fig)
