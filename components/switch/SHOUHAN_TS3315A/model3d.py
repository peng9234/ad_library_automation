"""Shouhan TS3315A, mechanical and exploded views in Rev PA p. 1.

Undimensioned molding, stamping and plunger details use engineering estimates.
"""

from components.switch.SHOUHAN_TS3315A.smt import build_tactile


def build_model(spec, footprint, model):
    build_tactile(spec, footprint, model, cover_z=1.15, base_z=0.06, cap_size=(1.80, 1.80),
                  frame_size=(3.10, 3.10), round_cap=True)
