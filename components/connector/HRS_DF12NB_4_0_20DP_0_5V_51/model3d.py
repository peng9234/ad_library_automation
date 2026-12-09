"""Hirose DF12NB (4.0) header with solder tabs, DF12 Series PDF p. 8.

Undimensioned mating, forming and retention details are engineering estimates
from the drawing. The preserved Spec controls envelope and seating locations.
"""

from components.connector.HRS_DF12NB_20DS_0_5V_51.btb import MatingGeometry, build_btb

SECTION = MatingGeometry(
    socket=False, wall=0.54, sill=0.76, island_width=0, floor=1.03,
    contact_width=0.25, contact_thickness=0.15, underside=0.25,
    fitting_width=1.50, fitting_foot=0.10, corner=0.13,
)


def build_model(spec, footprint, model):
    build_btb(spec, footprint, model, SECTION)
