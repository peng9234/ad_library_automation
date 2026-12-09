"""Closed-position model. HC-FPC-05-10 Rev A, p. 1 front cover and 2.35 mm insertion datum."""

from components.connector.HCTL_HC_FPC_05_09_5RLTAG.fpc_geometry import (
    BROWN,
    RightAngle,
    build_right_angle,
)


DRAWING = RightAngle(-1, "front", "lower", 2.35, 0.24, 0.15, 0.96, latch_color=BROWN)


def build_model(spec, footprint, model):
    build_right_angle(spec, footprint, model, DRAWING)
