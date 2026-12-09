"""Hirose DF12NB receptacle with solder tabs, DF12 Series PDF p. 4.

Undimensioned mating, forming and retention details are engineering estimates
from the drawing. The preserved Spec controls envelope and seating locations.
"""

from components.connector.HRS_DF12NB_20DS_0_5V_51.btb import MatingGeometry, build_btb

SECTION = MatingGeometry(
    socket=True, wall=0.52, sill=0.78, island_width=1.14, floor=0.67,
    contact_width=0.20, contact_thickness=0.14, underside=0.25,
    fitting_width=1.50, fitting_foot=0.20, corner=0.13,
)


def build_model(spec, footprint, model):
    build_btb(spec, footprint, model, SECTION)
