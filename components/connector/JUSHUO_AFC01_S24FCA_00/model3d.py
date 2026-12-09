"""Closed-position model. AFC01 p. 2, section A-A and lower-contact matte-tin option C."""

from components.connector.HCTL_HC_FPC_05_09_5RLTAG.fpc_geometry import (
    TIN,
    RightAngle,
    build_right_angle,
)


DRAWING = RightAngle(-1, "front", "lower", 2.80, 0.58, 0.20, 1.48, contact_color=TIN)


def build_model(spec, footprint, model):
    build_right_angle(spec, footprint, model, DRAWING)
