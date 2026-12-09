"""HRO DP-02RP raised side actuator, DP series drawing p. 1.

Guide, lever and seam details that lack dimensions use drawing-based estimates.
"""

from components.switch.HROPARTS_DP_02RP.dip import DipGeometry, build_dip

SECTION = DipGeometry("raised", 0.60, 0.15, 1.30, 1.62, projection=2.50)


def build_model(spec, footprint, model):
    build_dip(spec, footprint, model, SECTION)
