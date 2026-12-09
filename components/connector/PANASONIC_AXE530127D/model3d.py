"""Panasonic A4S socket D variant, AXE530127D PDF p. 4.

Undimensioned mating, forming and retention details are engineering estimates
from the drawing. The preserved Spec controls envelope and seating locations.
"""

from components.connector.HRS_DF12NB_20DS_0_5V_51.btb import MatingGeometry, build_btb

SECTION = MatingGeometry(
    socket=True, wall=0.30, sill=0.58, island_width=0.70, floor=0.20,
    contact_width=0.15, contact_thickness=0.085, underside=0.06,
    fitting_width=0.50, fitting_foot=0.18, corner=0.10,
)


def build_model(spec, footprint, model):
    build_btb(spec, footprint, model, SECTION)
