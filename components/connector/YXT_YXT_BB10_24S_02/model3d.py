"""YXT BB10 socket, revision H CAD data p. 4.

Undimensioned mating, forming and retention details are engineering estimates
from the drawing. The preserved Spec controls envelope and seating locations.
"""

from components.connector.HRS_DF12NB_20DS_0_5V_51.btb import MatingGeometry, build_btb

SECTION = MatingGeometry(
    socket=True, wall=0.32, sill=0.56, island_width=0.78, floor=0.19,
    contact_width=0.10, contact_thickness=0.085, underside=0.08,
    fitting_width=0.25, fitting_foot=0.32, corner=0.10, end_rail_rise=0.15,
)


def build_model(spec, footprint, model):
    build_btb(spec, footprint, model, SECTION)
