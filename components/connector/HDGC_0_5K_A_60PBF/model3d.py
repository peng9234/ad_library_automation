"""Closed-position model. 0.5K-A-NPBF rev A001 p. 1, reverse-foot layout and vertical section A-A."""

from components.connector.HCTL_HC_FPC_05_09_5RLTAG.fpc_geometry import (
    Vertical,
    build_vertical,
)


DRAWING = Vertical(3.08, 0.20, collar_height=1.30, housing_end_inset=0.65)


def build_model(spec, footprint, model):
    build_vertical(spec, footprint, model, DRAWING)
