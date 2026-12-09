"""Closed-position model. FH34SRJ pp. 3-4, back-flip section and right-hand PCB Pin 1."""

from components.connector.HCTL_HC_FPC_05_09_5RLTAG.fpc_geometry import (
    RightAngle,
    build_right_angle,
)


DRAWING = RightAngle(-1, "back", "dual", 1.36, 0.26, 0.15, 0.86)


def build_model(spec, footprint, model):
    build_right_angle(spec, footprint, model, DRAWING)
