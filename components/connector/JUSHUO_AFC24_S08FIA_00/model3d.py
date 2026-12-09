"""Closed-position model. AFC24 p. 1, section A-A, lower-contact back-flip variant."""

from components.connector.HCTL_HC_FPC_05_09_5RLTAG.fpc_geometry import (
    RightAngle,
    build_right_angle,
)


DRAWING = RightAngle(-1, "back", "lower", 2.10, 0.57, 0.15, 0.95)


def build_model(spec, footprint, model):
    build_right_angle(spec, footprint, model, DRAWING)
