"""Closed-position model. CSH20 p. 1, section A-A, 40P row and reversed PCB view."""

from components.connector.HCTL_HC_FPC_05_09_5RLTAG.fpc_geometry import (
    TIN,
    RightAngle,
    build_right_angle,
)


DRAWING = RightAngle(1, "front", "lower", 2.70, 0.60, 0.20, 1.60, contact_color=TIN)


def build_model(spec, footprint, model):
    build_right_angle(spec, footprint, model, DRAWING)
