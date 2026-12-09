"""Littelfuse 452 NANO2 Slo-Blo package, 2016-11-23 datasheet page 3."""
import cadquery as cq


def build_model(spec, footprint, model):
    dims = spec.package.dimensions
    length, width, height = dims.body_length.nom, dims.body_width.nom, dims.body_height.nom
    cap_length = dims.lead_length.nom
    wall = 0.08
    radius = 0.06
    cap_x = (length - cap_length) / 2

    # The hollow stamped cap covers each ceramic end and forms the Z=0 contact.
    for number, sign in (("1", -1), ("2", 1)):
        outside = (cq.Workplane("XY", origin=(sign * cap_x, 0, height / 2))
                   .box(cap_length, width, height).edges().fillet(radius))
        relief = (cq.Workplane("XY", origin=(sign * (cap_x - wall), 0, height / 2))
                  .box(cap_length, width - 2 * wall, height - 2 * wall)
                  .edges("|X").fillet(radius / 2))
        model.add(outside.cut(relief), name=f"gold_plated_cap_{number}", designator=number)

    clearance = 0.005
    ceramic = (cq.Workplane("XY", origin=(0, 0, height / 2))
               .box(length - 2 * (wall + clearance), width - 2 * (wall + clearance),
                    height - 2 * (wall + clearance))
               .edges().chamfer(0.04))
    model.add(ceramic, name="ceramic_body")

    # Brand and rating identify the variant. Their font and depth are nominal.
    rating = spec.metadata.parameter_detail.split()[0]
    if rating.endswith("mA"):
        rating = f"{int(rating[:-2]) / 1000:g}A"
    ink_z = height - wall - clearance
    ink = (0.16, 0.14, 0.12)
    for title, value, y in (("brand_and_delay", "LF   T", 0.48), ("ampere_rating", rating, -0.40)):
        mark = (cq.Workplane("XY", origin=(0, y, ink_z))
                .text(value, 0.51, 0.008, combine=False, font="Arial"))
        model.add(mark, name=title, color=ink)
