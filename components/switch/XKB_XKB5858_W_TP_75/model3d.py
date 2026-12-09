"""XKB XKB5858-W-TP-75 momentary switch, Rev A1 p. 1.

Undimensioned molding, stamping and plunger details use engineering estimates.
"""

from components.switch.SHOUHAN_TS3315A.smt import build_push


def build_model(spec, footprint, model):
    build_push(spec, footprint, model, housing_z=0.10, housing_top=5.30,
               shaft_size=(3.00, 3.60), latch=False)
