"""Closed-position model. HC-FPC-05-09 Rev A, p. 1 side sections and cable dimensions."""

from components.connector.HCTL_HC_FPC_05_09_5RLTAG.fpc_geometry import (
    RightAngle,
    build_right_angle,
)


DRAWING = RightAngle(-1, "back", "dual", 1.30, 0.26, 0.15, 0.76)


def build_model(spec, footprint, model):
    build_right_angle(spec, footprint, model, DRAWING)
