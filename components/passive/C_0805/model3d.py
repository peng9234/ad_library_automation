"""Build an MLCC ceramic chip with two tin end caps."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length = dims.body_length.nom
    width = dims.body_width.nom
    height = dims.body_height.nom
    cap_length = dims.lead_length.nom
    standoff = dims.standoff.nom

    # Only the end caps intersect the Z=0 seating slice.
    ceramic = cq.Workplane("XY", origin=(0, 0, standoff)).box(
        length - 2 * cap_length, width, height - standoff, centered=(True, True, False)
    )
    model.add(ceramic, name="mlcc_ceramic_body")

    cap_x = (length - cap_length) / 2
    for number, x in (("1", -cap_x), ("2", cap_x)):
        cap = cq.Workplane("XY", origin=(x, 0, 0)).box(
            cap_length, width, height, centered=(True, True, False)
        )
        model.add(cap, name=f"tin_termination_{number}", designator=number)
