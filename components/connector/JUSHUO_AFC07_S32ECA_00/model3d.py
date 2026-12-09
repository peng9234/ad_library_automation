"""Closed-position model. AFC07 p. 1, section A-A, upper-contact option E and matte tin."""

from components.connector.HCTL_HC_FPC_05_09_5RLTAG.fpc_geometry import (
    TIN,
    RightAngle,
    build_right_angle,
)


DRAWING = RightAngle(-1, "front", "upper", 2.70, 0.76, 0.20, 1.32,
               housing_end_inset=0.55, contact_color=TIN)


def build_model(spec, footprint, model):
    build_right_angle(spec, footprint, model, DRAWING)
