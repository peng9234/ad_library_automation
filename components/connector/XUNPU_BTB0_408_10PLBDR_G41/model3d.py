"""Xunpu BTB0.408 G41 header, drawing p. 1.

Undimensioned mating, forming and retention details are engineering estimates
from the drawing. The preserved Spec controls envelope and seating locations.
"""

from components.connector.HRS_DF12NB_20DS_0_5V_51.btb import MatingGeometry, build_btb

SECTION = MatingGeometry(
    socket=False, wall=0.21, sill=0.61, island_width=0, floor=0.19,
    contact_width=0.15, contact_thickness=0.085, underside=0.06,
    fitting_width=0.25, fitting_foot=0.30, corner=0.08,
)


def build_model(spec, footprint, model):
    build_btb(spec, footprint, model, SECTION)
