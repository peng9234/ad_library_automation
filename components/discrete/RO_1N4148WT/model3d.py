"""SOD-523, RO 1N4148WT Rev. 2.0, PDF pages 1 and 3."""

import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width = dims.body_length.nom, dims.body_width.nom
    edge, tip = length / 2, dims.lead_span_x.nom / 2
    lead_width, thickness = dims.lead_width.nom, dims.lead_thickness.nom
    # The SOD-523 drawing seats the flat lead at the underside of the mold.
    # The stamped root tapers into the epoxy above the seating datum.
    terminal = (
        cq.Workplane("XZ")
        .polyline([(edge - 0.08, 0.04), (edge, 0), (tip, 0),
                   (tip, thickness - 0.015), (tip - 0.02, thickness),
                   (edge - 0.08, thickness)])
        .close().extrude(lead_width / 2, both=True).val()
    )
    body = (
        cq.Workplane("XY").rect(length, width)
        .workplane(offset=dims.body_height.nom).rect(length - 0.11, width - 0.11)
        .loft(ruled=True).val()
    )
    for pad in footprint.pads:
        lead = terminal.mirror("YZ") if pad.x_mm < 0 else terminal
        body = body.cut(lead)
        model.add(lead, name=f"flat tin plated terminal {pad.designator}", designator=pad.designator)

    band_spec = spec.package.model3d.polarity_band
    band = cq.Solid.makeBox(*band_spec.size_mm, cq.Vector(*band_spec.origin_mm))
    model.add(body.cut(band), name="drafted charcoal epoxy", color=(0.12, 0.12, 0.13))
    model.add(band, name="flush silver cathode band", color=(0.90, 0.90, 0.92))
