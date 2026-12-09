"""TO-252AA case outline, integral stepped drain tab, and formed outer leads."""

import cadquery as cq


def gull_wing(x, toe, edge, dims):
    width, thickness = dims.lead_width.nom, dims.lead_thickness.nom
    heel = toe + dims.lead_length.nom
    root = edge + 0.34
    # Y/Z cross section. Flat toe, two slopes through the bend, straight inner shank.
    profile = [(toe, 0), (heel, 0), (heel+0.20, 0.12), (edge-0.40, 0.72), (edge-0.12, 0.86),
               (root, 0.86), (root, 0.86+thickness), (edge-0.23, 0.86+thickness),
               (edge-0.49, 0.72+thickness), (heel+0.04, 0.12+thickness),
               (heel-0.11, thickness), (toe, thickness)]
    return cq.Workplane("YZ", origin=(x-width/2, 0, 0)).polyline(profile).close().extrude(width)


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    b = footprint.body_bounds
    height = dims.body_height.nom
    standoff = dims.standoff.nom
    toe, tab_end = footprint.component_bounds.ymin, footprint.component_bounds.ymax
    half_tab = dims.thermal_pad.length.nom / 2
    tab_heel = tab_end - dims.thermal_pad.width.nom
    tab_thickness = 0.675  # C2

    mold = (cq.Workplane("XY").workplane(offset=standoff).center(0, (b.ymin+b.ymax)/2)
            .box(dims.body_length.nom, dims.body_width.nom, height-standoff, centered=(True, True, False))
            .edges(">Z").chamfer(0.25))
    dimple = (cq.Workplane("XY").workplane(offset=height-0.055)
              .center(-2.12, b.ymin+0.77).circle(0.22).extrude(0.11))

    # The underside stamping has a narrow paddle, a relief at its heel and raised
    # ears on the tab. Its two ears establish the measured pad span.
    h, e, y = half_tab, tab_end, tab_heel
    profile = [(-h+0.42, y+0.13), (-0.60, y+0.13), (-0.42, y), (0.42, y),
               (0.60, y+0.13), (h-0.42, y+0.13), (h-0.42, b.ymax-0.48),
               (h-0.20, b.ymax-0.48), (h-0.20, b.ymax), (h, b.ymax),
               (h, e), (h-0.42, e), (h-0.42, e-0.20), (-h+0.42, e-0.20),
               (-h+0.42, e), (-h, e), (-h, b.ymax), (-h+0.20, b.ymax),
               (-h+0.20, b.ymax-0.48), (-h+0.42, b.ymax-0.48)]
    lower_tab = cq.Workplane("XY").polyline(profile).close().extrude(tab_thickness)
    recess = (cq.Workplane("XY").center(0, b.ymax-0.46)
              .slot2D(1.75, 0.30).extrude(0.10))
    step = (cq.Workplane("XY").workplane(offset=tab_thickness-0.025)
            .center(0, b.ymax-0.63).rect(3.76, 1.42).extrude(0.17))
    stub = (cq.Workplane("XY").workplane(offset=0.86)
            .center(0, b.ymin-0.25).rect(0.95, 1.20).extrude(dims.lead_thickness.nom))
    # Inside the overmold a web joins the raised truncated lead to the lower paddle.
    web_profile = [(-2.02, 0.94), (-1.48, 0.94), (-0.72, 0.64), (-0.18, 0.61),
                   (-0.18, 0.82), (-0.64, 0.84), (-1.43, 1.15), (-2.02, 1.15)]
    web = cq.Workplane("YZ", origin=(-0.33, 0, 0)).polyline(web_profile).close().extrude(0.66)
    drain = lower_tab.cut(recess).union(step).union(web).union(stub)

    gate = gull_wing(-dims.pitch.nom/2, toe, b.ymin, dims)
    source = gull_wing(dims.pitch.nom/2, toe, b.ymin, dims)
    model.add(mold.cut(dimple).cut(drain).cut(recess).cut(gate).cut(source), name="Chamfered_epoxy_mold")
    model.add(drain, name="Stepped_drain_tab_and_truncated_stub", designator="2")
    model.add(gate, name="Gull_wing_gate", designator="1")
    model.add(source, name="Gull_wing_source", designator="3")
