"""Closed-position model. FHH10 p. 1, section A-A and alternating front/rear terminal rows."""

from components.connector.HCTL_HC_FPC_05_09_5RLTAG.fpc_geometry import (
    RightAngle,
    build_right_angle,
)


DRAWING = RightAngle(-1, "back", "dual", 1.45, 0.23, 0.12, 0.88, cable_margin=0.38)


def build_model(spec, footprint, model):
    build_right_angle(spec, footprint, model, DRAWING)
