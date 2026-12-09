"""Closed-position model. FPC-0.5AD-NPB rev A p. 1, non-ZIF section and alternating PCB rows."""

from components.connector.HCTL_HC_FPC_05_09_5RLTAG.fpc_geometry import (
    Vertical,
    build_vertical,
)


DRAWING = Vertical(2.60, 0.20)


def build_model(spec, footprint, model):
    build_vertical(spec, footprint, model, DRAWING)
