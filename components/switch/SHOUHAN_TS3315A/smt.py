"""Stampings, bases and plungers for the Wave 4 SMT switches."""

from math import copysign

import cadquery as cq

from components.connector.HRS_DF12NB_20DS_0_5V_51.mechanics import (
    BLACK, STEEL, TIN, WHITE, add_contacts, block, clipped_box, cylinder, gullwing, profile,
    stamped_frame,
)


def solder_leads(spec, footprint, body_top):
    dims = spec.package.dimensions
    body, bounds = footprint.body_bounds, footprint.component_bounds
    terminals = []
    for pad in footprint.pads:
        toe = bounds.xmax
        heel = 2 * abs(pad.x_mm) - toe
        shoulder = min(body.xmax + 0.04, heel - 0.06)
        root = min(body.xmax - 0.35, shoulder - 0.10)
        section = gullwing(toe, heel, shoulder, root, body_top, dims.lead_thickness.nom)
        terminal = profile(section, dims.lead_width.nom, pad.y_mm, copysign(1, pad.x_mm), "X")
        terminals.append((terminal, pad.designator))
    return terminals


def obround(length, width, base, top):
    return cq.Workplane("XY", origin=(0, 0, base)).slot2D(length, width).extrude(top - base).val()


def build_tactile(spec, footprint, model, *, cover_z, base_z, cap_size, frame_size, round_cap):
    dims = spec.package.dimensions
    length, width, top = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    frame_l, frame_w = frame_size
    cap_l, cap_w = cap_size
    base_top = cover_z - 0.30
    housing = clipped_box(0, 0, length, width, base_z, base_top, 0.16)
    upper = clipped_box(0, 0, frame_l - 0.10, frame_w - 0.10,
                        base_top - 0.02, cover_z - 0.095, 0.20)
    housing = housing.fuse(upper)
    contacts = solder_leads(spec, footprint, base_z + 0.16)

    # Stamped cap rim and down-folded tabs partially cover the molded base.
    frame = stamped_frame(frame_l, frame_w, cap_l + 0.23, cap_w + 0.23,
                          cover_z - 0.16, cover_z, base_top - 0.22, tab_span=0.32, corner=0.21)
    if round_cap:
        actuator = cylinder(0, 0, cap_l / 2, cover_z - 0.08, top)
        flange = cylinder(0, 0, cap_l / 2 + 0.07, cover_z - 0.21, cover_z - 0.055)
        dimple = cylinder(-0.32, 0.32, 0.10, top - 0.08, top + 0.025)
        color = (0.23, 0.24, 0.25)
    else:
        actuator = obround(cap_l, cap_w, cover_z - 0.08, top)
        flange = obround(cap_l + 0.14, cap_w + 0.14, cover_z - 0.21, cover_z - 0.055)
        dimple = cylinder(-0.74, 0, 0.14, top - 0.09, top + 0.025)
        color = WHITE
    actuator = actuator.fuse(flange).clean().cut(dimple)
    housing = housing.cut(frame, actuator, cq.Compound.makeCompound([part for part, _ in contacts])).clean()
    model.add(housing, name="Molded tactile base", color=BLACK)
    model.add(frame, name="Stamped stainless cover and tabs", color=STEEL)
    model.add(actuator, name="Recessed-index push plunger", color=color)
    add_contacts(model, contacts, "Tin plated gull-wing terminals", TIN)


def build_push(spec, footprint, model, *, housing_z, housing_top, shaft_size, latch):
    dims = spec.package.dimensions
    length, width, top = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    shaft_l, shaft_w = shaft_size
    bezel_base = housing_top - 0.23
    body = clipped_box(0, 0, length, width, housing_z, bezel_base, 0.21)

    # Retainer windows and terminal exits in the housing sidewalls.
    catches = [block(0, sign * width / 2, 1.48, 0.55, housing_top - 1.85, housing_top - 0.49)
               for sign in (-1, 1)]
    guide = clipped_box(0, 0, shaft_l + 0.30, shaft_w + 0.30,
                        housing_top - 1.45, housing_top + 0.05, 0.13)
    body = body.cut(*catches, guide)
    bezel = stamped_frame(length, width, shaft_l + 0.41, shaft_w + 0.41,
                          bezel_base, housing_top, housing_top - 1.32, tab_span=0.64, corner=0.21)

    shaft = clipped_box(0, 0, shaft_l, shaft_w, housing_top - 0.36, top, 0.14)
    # Keys terminate below the exposed plunger head.
    key_top = housing_top + (0.48 if latch else 0.34)
    keys = [block(0, sign * shaft_w / 2, 0.64, 0.29, housing_top - 0.42, key_top)
            for sign in (-1, 1)]
    shaft = shaft.fuse(*keys).clean()
    shaft = cq.Workplane(obj=shaft).edges(">Z").chamfer(0.08).val()
    shaft = shaft.cut(cylinder(0, 0, 0.46, top - 0.57, top + 0.03))
    contacts = solder_leads(spec, footprint, housing_z + 0.29)
    body = body.cut(bezel, shaft, cq.Compound.makeCompound([part for part, _ in contacts])).clean()

    model.add(body, name="Molded switch housing", color=(0.66, 0.66, 0.63) if latch else (0.79, 0.78, 0.72))
    model.add(bezel, name="Metal retainer bezel and clips", color=STEEL)
    model.add(shaft, name="Keyed push shaft", color=WHITE)
    add_contacts(model, contacts, "Tin plated gull-wing terminals", TIN)
