"""Yiyuan YTS58L250DWS latching switch, Rev A1 p. 1.

Undimensioned molding, stamping and plunger details use engineering estimates.
"""

from components.switch.SHOUHAN_TS3315A.smt import build_push


def build_model(spec, footprint, model):
    build_push(spec, footprint, model, housing_z=0.50, housing_top=5.50,
               shaft_size=(2.90, 3.60), latch=True)
