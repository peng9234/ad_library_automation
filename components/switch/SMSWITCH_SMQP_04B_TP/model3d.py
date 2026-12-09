"""SM Switch SMQP-04B-TP piano actuator, SMQP drawing p. 3.

Guide, lever and seam details that lack dimensions use drawing-based estimates.
"""

from components.switch.HROPARTS_DP_02RP.dip import DipGeometry, build_dip

SECTION = DipGeometry("piano", 0.56, 0.18, 1.24, 1.66, projection=1.48)


def build_model(spec, footprint, model):
    build_dip(spec, footprint, model, SECTION)
