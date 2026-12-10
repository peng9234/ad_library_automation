"""SMAF molded body, flat metal terminals and cathode band from Rev. 1.1."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width = dims.body_length.nom, dims.body_width.nom
    base, top = dims.standoff.nom, dims.body_height.nom
    # The outline slopes inward above the underside. The draft amount is undimensioned.
    body = (
        cq.Workplane("XY", origin=(0, 0, base)).rect(length, width)
        .workplane(offset=top - base).rect(length - 0.16, width - 0.12)
        .loft(ruled=True).val()
    )
    for terminal in footprint.terminals:
        lead = cq.Solid.makeBox(
            terminal.length_mm, terminal.width_mm, dims.lead_thickness.nom,
            cq.Vector(terminal.x_mm - terminal.length_mm / 2,
                      terminal.y_mm - terminal.width_mm / 2, 0),
        )
        body = body.cut(lead)
        model.add(lead, name=f"flat terminal {terminal.designator}", designator=terminal.designator)

    band_spec = spec.package.model3d.polarity_band
    band = cq.Solid.makeBox(*band_spec.size_mm, cq.Vector(*band_spec.origin_mm))
    model.add(body.cut(band), name="drafted epoxy mold", color=(0.11, 0.11, 0.13))
    model.add(band, name="flush cathode band", color=(0.91, 0.91, 0.93))
