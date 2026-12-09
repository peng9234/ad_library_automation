"""Build a ceramic chip resistor with a thick-film layer and tin terminations."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length = dims.body_length.nom
    width = dims.body_width.nom
    height = dims.body_height.nom
    cap_length = dims.lead_length.nom
    standoff = dims.standoff.nom
    center_length = length - 2 * cap_length
    film_z = height * 0.82

    # Only the end caps intersect the Z=0 seating slice.
    ceramic = cq.Workplane("XY", origin=(0, 0, standoff)).box(
        center_length, width, film_z - standoff, centered=(True, True, False)
    )
    film = cq.Workplane("XY", origin=(0, 0, film_z)).box(
        center_length, width, height - film_z, centered=(True, True, False)
    )
    model.add(ceramic, name="alumina_substrate")
    model.add(film, name="thick_film_layer", color=(0.14, 0.14, 0.16))

    cap_x = (length - cap_length) / 2
    for number, x in (("1", -cap_x), ("2", cap_x)):
        cap = cq.Workplane("XY", origin=(x, 0, 0)).box(
            cap_length, width, height, centered=(True, True, False)
        )
        model.add(cap, name=f"tin_termination_{number}", designator=number)
