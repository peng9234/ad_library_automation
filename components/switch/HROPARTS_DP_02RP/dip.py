"""Raised-side, slide and piano DIP switch mechanics."""

from dataclasses import dataclass

import cadquery as cq

from components.connector.HRS_DF12NB_20DS_0_5V_51.mechanics import (
    TIN, WHITE, add_contacts, block, clipped_box, cylinder, profile,
)


@dataclass(frozen=True)
class DipGeometry:
    kind: str
    lead_width: float
    lead_thickness: float
    actuator_width: float
    channel_width: float
    projection: float = 0


def build_dip(spec, footprint, model, detail):
    dims = spec.package.dimensions
    base, top = dims.standoff.nom, dims.body_height.nom
    bounds = footprint.body_bounds
    width = bounds.ymax - bounds.ymin
    length = bounds.xmax - bounds.xmin
    pins = footprint.pads
    columns = sorted({pad.x_mm for pad in pins})
    pin1 = next(pad for pad in pins if pad.designator == "1")
    housing_width = width - detail.projection
    housing_front = bounds.ymin + detail.projection
    center = (housing_front + bounds.ymax) / 2
    housing = clipped_box(0, center, length, housing_width, base, top, 0.17)
    actuators, slots = [], []

    if detail.kind == "slide":
        for x in columns:
            slots.append(clipped_box(x, 0, detail.channel_width, 3.50,
                                     top - 0.99, top + 0.02, 0.11))
            # The head sits in one detent of the elongated guide opening.
            head = clipped_box(x, 0.68, detail.actuator_width, 1.47,
                               top - 0.66, top, 0.09)
            stem = block(x, 0.68, 0.68, 1.09, top - 0.99, top - 0.60)
            actuators.append(head.fuse(stem).clean())
    else:
        high = top - (0.82 if detail.kind == "raised" else 0.70)
        low = high - (3.20 if detail.kind == "raised" else 2.15)
        # Molded guides establish the outer envelope next to the moving levers.
        edges = [bounds.xmin + 0.30, bounds.xmax - 0.30]
        edges += [(left + right) / 2 for left, right in zip(columns, columns[1:])]
        guides = [block(x, housing_front - (detail.projection - 0.08) / 2,
                        0.60, detail.projection + 0.08, low, high) for x in edges]
        housing = housing.fuse(*guides).clean()
        for x in columns:
            slots.append(clipped_box(x, housing_front + 0.09, detail.channel_width, 1.90,
                                     low - 0.13, high + 0.10, 0.07))
            toe = -bounds.ymin
            root = -housing_front - 0.94
            if detail.kind == "raised":
                # Tall side slider with a stepped gripping surface.
                section = [(toe, low + 0.19), (toe, high - 0.32),
                           (toe - 0.37, high - 0.10), (toe - 0.84, high - 0.10),
                           (toe - 0.84, high - 0.40), (root, high - 0.40),
                           (root, low + 0.23)]
            else:
                # Piano lever pivots at the recessed end and has a sloping nose.
                section = [(toe, low + 0.41), (toe, high - 0.40),
                           (toe - 0.25, high - 0.14), (root, high - 0.16),
                           (root, low + 0.70), (toe - 0.22, low + 0.41)]
            lever = profile(section, detail.actuator_width, x, -1, "Y")
            actuators.append(lever)

    mark_y = housing_front + (0.65 if detail.kind != "slide" else 1.14)
    dimple = cylinder(pin1.x_mm, mark_y, 0.19, top - 0.14, top + 0.025)
    pin1_ink = cylinder(pin1.x_mm, mark_y, 0.185, top - 0.14, top - 0.025)
    housing = housing.cut(cq.Compound.makeCompound(slots), dimple).clean()

    # Separate molded base and cover with a shallow horizontal seam.
    seam_z = base + 0.86
    seam_outer = block(0, center, length + 0.06, housing_width + 0.06, seam_z, seam_z + 0.13)
    seam_inner = clipped_box(0, center, length - 0.23, housing_width - 0.23,
                             seam_z - 0.02, seam_z + 0.15, 0.15)
    housing = housing.cut(seam_outer.cut(seam_inner)).clean()
    tail = -dims.tht_pin_tail_length.nom
    leads = []
    for pad in pins:
        pin = block(pad.x_mm, pad.y_mm, detail.lead_width, detail.lead_thickness, tail, base + 0.32)
        pin = cq.Workplane(obj=pin).edges("<Z").chamfer(0.035).val()
        leads.append((pin, pad.designator))
    housing = housing.cut(cq.Compound.makeCompound([part for part, _ in leads])).clean()
    model.add(housing, name="Molded switch housing", color=spec.package.model3d.body_color)
    for index, actuator in enumerate(actuators, 1):
        model.add(actuator, name=f"Position {index} {detail.kind} actuator", color=WHITE)
    model.add(pin1_ink, name="Pin 1 recessed index", color=WHITE)

    add_contacts(model, leads, "Tin plated through-hole terminals", TIN)
