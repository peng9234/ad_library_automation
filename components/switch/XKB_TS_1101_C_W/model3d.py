"""XKB TS-1101-C-W, drawing and stamped cover section in Rev A2 p. 1.

Undimensioned molding, stamping and plunger details use engineering estimates.
"""

from components.switch.SHOUHAN_TS3315A.smt import build_tactile


def build_model(spec, footprint, model):
    build_tactile(spec, footprint, model, cover_z=1.80, base_z=0.12, cap_size=(2.65, 1.30),
                  frame_size=(5.92, 3.55), round_cap=False)
