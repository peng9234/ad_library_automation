"""Closed-position model. FPC-05FB-NPH20 p. 1, 2.10 mm entry and dual-contact back-flip section."""

from components.connector.HCTL_HC_FPC_05_09_5RLTAG.fpc_geometry import (
    RightAngle,
    build_right_angle,
)


DRAWING = RightAngle(-1, "back", "dual", 2.10, 0.59, 0.15, 0.94)


def build_model(spec, footprint, model):
    build_right_angle(spec, footprint, model, DRAWING)
