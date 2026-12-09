"""Build parametric component solids and write a STEP in bundled FreeCAD Python."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

if __package__:
    from ._brep import bounds, measure, placed, run_with_freecad, slab
else:
    from _brep import bounds, measure, placed, run_with_freecad, slab


class PackageBuilder:
    def __init__(self, payload, app, part):
        self.app = app
        self.part = part
        self.vector = app.Vector
        self.family = payload["family"]
        self.dims = payload["dimensions"]
        self.model = payload["model3d"]
        self.body = payload["body_bounds"]
        self.terminals = payload["terminals"]
        self.thermal = payload["thermal"]

    def dim(self, name, default=None):
        value = self.dims.get(name)
        return default if value is None else value["nom"]

    def box(self, x, y, z, width, height, depth):
        return self.part.makeBox(width, height, depth, self.vector(x, y, z))

    def body_box(self, base):
        return self.box(self.body["xmin"], self.body["ymin"], base,
                        self.dim("body_length"), self.dim("body_width"), self.dim("body_height") - base)

    def marked_body(self, base):
        body = self.body_box(base)
        height = self.dim("body_height")
        length, width = self.dim("body_length"), self.dim("body_width")
        quadrant = self.model["pin1_quadrant"]
        right = quadrant.endswith("right")
        bottom = quadrant.startswith("bottom")
        edge_x = self.body["xmax"] if right else self.body["xmin"]
        inward_x = -1 if right else 1
        corner_y = self.body["ymin"] if bottom else self.body["ymax"]
        dy = 1 if bottom else -1
        if self.family == "soic":
            # Bevel the upper edge of the pin-one side while preserving the molded envelope.
            bevel = min(length / 12, (height - base) / 4)
            y = self.body["ymin"] - 0.1
            top = height + 0.1
            outside = edge_x - inward_x * 0.1
            cutter_points = [(outside, y, height - bevel - 0.1),
                             (edge_x + inward_x * (bevel + 0.1), y, top), (outside, y, top)]
            body = body.cut(self.prism(cutter_points, (0, width + 0.2, 0)))
        radius = min(length, width) * 0.06
        depth = min((height - base) * 0.15, radius / 2)
        x = edge_x + inward_x * length * 0.22
        y = (self.body["ymax"] + self.body["ymin"]) / 2 if quadrant in {"left", "right"} else (
            corner_y + dy * width * 0.22
        )
        pit = self.part.makeCylinder(radius, depth * 2, self.vector(x, y, height - depth))
        return body.cut(pit)

    def prism(self, coordinates, direction):
        vertices = [self.vector(*point) for point in coordinates]
        return self.part.Face(self.part.makePolygon(vertices + vertices[:1])).extrude(self.vector(*direction))

    def chip(self):
        height = self.dim("body_height")
        envelope = self.body_box(0)
        electrodes = []
        for terminal in self.terminals:
            x, y = terminal["x_mm"], terminal["y_mm"]
            length, width = terminal["length_mm"], terminal["width_mm"]
            if width > self.dim("body_width"):
                raise ValueError("chip electrode width exceeds the body")
            wall = min(height, length, width) / 6
            xlo, ylo = x - length / 2, y - width / 2
            cap = self.box(xlo, ylo, 0, length, width, height)
            inner_x = xlo + wall if terminal["side"] == "left" else xlo - wall
            core = self.box(inner_x, ylo + wall, wall, length, width - 2 * wall, height - 2 * wall)
            electrodes.append((terminal["designator"], cap.cut(core)))
        return envelope.cut(self.part.makeCompound([shape for _, shape in electrodes])), electrodes

    def gull_lead(self, terminal, base, thickness):
        side = terminal["side"]
        horizontal = side in {"left", "right"}
        sign = -1 if side in {"left", "bottom"} else 1
        center = sign * terminal["x_mm" if horizontal else "y_mm"]
        along = terminal["y_mm" if horizontal else "x_mm"]
        length, width = terminal["length_mm"], terminal["width_mm"]
        heel, toe = center - length / 2, center + length / 2
        edge = self.body[{"left": "xmin", "right": "xmax", "bottom": "ymin", "top": "ymax"}[side]] * sign
        body_span = self.dim("body_length" if horizontal else "body_width")
        root = min(edge, heel) - min(body_span / 8, max(thickness, (toe - heel) / 2))
        if toe <= edge or max(heel, root) <= edge - body_span:
            raise ValueError(f"gull-wing lead {terminal['designator']} cannot reach its body and toe")
        root_z = base + (self.dim("body_height") - base - thickness) / 3
        if root_z <= 0 or root_z + thickness > self.dim("body_height"):
            raise ValueError("gull-wing lead thickness exceeds available body height")

        def vertex(radial, z):
            other = along - width / 2
            return self.vector(sign * radial, other, z) if horizontal else self.vector(other, sign * radial, z)

        # The cubic blends are tangent to the flat seating foot and to the inner lead.
        def bend(dz, reverse=False):
            run = heel - root
            poles = [vertex(root, root_z + dz), vertex(root + run / 3, root_z + dz),
                     vertex(heel - run / 3, dz), vertex(heel, dz)]
            curve = self.part.BezierCurve()
            curve.setPoles(list(reversed(poles)) if reverse else poles)
            return curve.toShape()

        edges = [bend(0), self.part.makeLine(vertex(heel, 0), vertex(toe, 0)),
                 self.part.makeLine(vertex(toe, 0), vertex(toe, thickness)),
                 self.part.makeLine(vertex(toe, thickness), vertex(heel, thickness)),
                 bend(thickness, reverse=True),
                 self.part.makeLine(vertex(root, root_z + thickness), vertex(root, root_z))]
        profile = self.part.Face(self.part.Wire(edges))
        return profile.extrude(self.vector(0, width, 0) if horizontal else self.vector(width, 0, 0))

    def gull_wing(self):
        base = self.dim("standoff", 0)
        thickness = self.dim("lead_thickness", min(0.15, self.dim("body_height") / 4))
        leads = [(terminal["designator"], self.gull_lead(terminal, base, thickness))
                 for terminal in self.terminals]
        body = self.marked_body(base)
        return body.cut(self.part.makeCompound([shape for _, shape in leads])), leads

    def no_lead(self):
        base = self.dim("standoff", 0)
        thickness = self.dim("lead_thickness", max(base, min(0.15, self.dim("body_height") / 4)))
        if not base <= thickness < self.dim("body_height"):
            raise ValueError("no-lead terminal thickness must reach the body and stay below the package top")
        leads = []
        for t in self.terminals:
            width, height = t["length_mm"], t["width_mm"]
            if t["side"] in {"top", "bottom"}:
                width, height = height, width
            shape = self.box(t["x_mm"] - width / 2, t["y_mm"] - height / 2, 0, width, height, thickness)
            leads.append((t["designator"], shape))
        if self.thermal:
            ep = self.thermal
            leads.append((ep["designator"], self.box(ep["x_mm"] - ep["length_mm"] / 2,
                         ep["y_mm"] - ep["width_mm"] / 2, 0, ep["length_mm"], ep["width_mm"], thickness)))
        body = self.marked_body(base)
        return body.cut(self.part.makeCompound([shape for _, shape in leads])), leads

    def pin_header(self):
        tail = self.dim("tht_pin_tail_length")
        if tail is None:
            raise ValueError("package.dimensions.tht_pin_tail_length is required")
        top = self.dim("body_height")
        mate = self.dim("tht_pin_above_body_length", self.dim("lead_length", self.terminals[0]["width_mm"] * 4))
        pins = []
        for t in self.terminals:
            width = t["width_mm"]
            shape = self.box(t["x_mm"] - width / 2, t["y_mm"] - width / 2, -tail, width, width, tail + top + mate)
            pins.append((t["designator"], shape))
        body = self.body_box(0)
        if self.model.get("polarity_mark_required"):
            # Place the full recess in the plastic strip beyond the metal on the Pin 1 end.
            quadrant = self.model["pin1_quadrant"]
            right = quadrant.endswith("right")
            inward_x = -1 if right else 1
            xmin, xmax = self.body["xmin"], self.body["xmax"]
            ymin, ymax = self.body["ymin"], self.body["ymax"]
            edge_x = xmax if right else xmin
            strip = min((xmax - xmin) / 2, *(inward_x * (t["x_mm"] - edge_x) - t["width_mm"] / 2
                                               for t in self.terminals))
            if strip <= 0:
                raise ValueError("pin header has no plastic strip beyond the Pin 1 end")
            x, y = edge_x + inward_x * strip / 2, (ymin + ymax) / 2
            if quadrant.startswith("top"):
                y = (y + ymax) / 2
            elif quadrant.startswith("bottom"):
                y = (y + ymin) / 2
            radius = min(strip / 4, (ymax - ymin) / 10)
            depth = min(top / 6, radius / 2)
            recess = self.part.makeCylinder(radius, depth * 2, self.vector(x, y, top - depth))
            body = body.cut(recess)
        return body.cut(self.part.makeCompound([shape for _, shape in pins])), pins

    def custom(self):
        parts = []
        for primitive in self.model["custom_primitives"]:
            if primitive["kind"] == "box":
                shape = self.box(0, 0, 0, *primitive["size_mm"])
            else:
                shape = self.part.makeCylinder(primitive["radius_mm"], primitive["height_mm"])
                if (inner := primitive.get("inner_radius_mm")) is not None:
                    shape = shape.cut(self.part.makeCylinder(inner, primitive["height_mm"]))
            placed(shape, self.app, primitive["rotation_deg"], primitive["origin_mm"])
            designator = primitive["designator"]
            color = primitive["color"] or self.model["lead_color" if designator else "body_color"]
            parts.append((designator, shape, color, primitive.get("cutout", False)))
        # Later primitives occupy shared volume, keeping the exported material solids disjoint.
        exposed = []
        covered = None
        for designator, shape, color, cutout in reversed(parts):
            if not cutout:
                visible = shape if covered is None else shape.cut(covered)
                if visible.Solids:
                    exposed.append((designator, visible, color))
            covered = shape if covered is None else covered.fuse(shape)
        return list(reversed(exposed))

    def build(self):
        if self.family == "custom":
            parts = self.custom()
        else:
            methods = {"chip": self.chip, "pin_header": self.pin_header, "sot23": self.gull_wing,
                       "soic": self.gull_wing, "qfp": self.gull_wing, "qfn": self.no_lead, "dfn": self.no_lead}
            body, terminals = methods[self.family]()
            parts = [(None, body, self.model["body_color"])]
            parts.extend((designator, shape, self.model["lead_color"]) for designator, shape in terminals)
        return [(name, placed(shape, self.app, self.model["rotation_deg"], self.model["offset_mm"]), color)
                for name, shape, color in parts]


def generate(args, app, part):
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    modeled = PackageBuilder(payload, app, part).build()
    compound = part.makeCompound([shape for _, shape, _ in modeled])
    metrics = measure(compound)
    if not metrics["is_valid"]:
        raise ValueError("generated OpenCASCADE compound is invalid")
    contacts = []
    parts = []
    for name, shape, color in modeled:
        if shape.isNull() or not shape.Solids:
            raise ValueError("generated component part has no solids")
        for solid in shape.Solids:
            parts.append({"designator": name, "bbox_mm": bounds(solid), "color": color})
        if name is not None:
            contact = slab(shape, app, part, -1e-5, 1e-5)
            if contact is not None:
                contacts.append({"designator": name, "bbox_mm": bounds(contact)})
    metrics["parts"] = parts
    metrics["lead_contact_boxes_z0"] = contacts
    compound.exportStep(str(args.output.resolve()))
    args.metrics.write_text(json.dumps(metrics, indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--metrics", type=Path, required=True)
    run_with_freecad(generate, parser.parse_args())


if __name__ == "__main__":
    main()
