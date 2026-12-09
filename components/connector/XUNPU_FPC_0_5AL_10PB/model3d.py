"""Closed-position model. FPC-0.5AL-NPB rev A p. 1, section A-A and 1.35 mm latch."""

from components.connector.HCTL_HC_FPC_05_09_5RLTAG.fpc_geometry import (
    Vertical,
    build_vertical,
)


DRAWING = Vertical(3.20, 0.20, collar_height=1.35)


def build_model(spec, footprint, model):
    build_vertical(spec, footprint, model, DRAWING)
