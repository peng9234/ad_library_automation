"""Kinghelm KH-BM2.54-2P slide switch, KF1001 drawing p. 1.

Guide, lever and seam details that lack dimensions use drawing-based estimates.
"""

from components.switch.HROPARTS_DP_02RP.dip import DipGeometry, build_dip

SECTION = DipGeometry("slide", 0.60, 0.20, 1.16, 1.52)


def build_model(spec, footprint, model):
    build_dip(spec, footprint, model, SECTION)
