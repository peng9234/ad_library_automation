"""Molex 5040500000-SD PSD 000 Rev B sheet 1 eight-circuit profile."""

from components.connector.JST_BM02B_GHS_TBT.wafer_geometry import WaferProfile, build_wafer


PROFILE = WaferProfile(
    entry='side', key='pico',
    molded_depth=6.1, standoff=0.06,
    end_wall=1.95, front_wall=0.32, rear_wall=0.54,
    contact_width=0.31, foot_length=0.7, foot_thickness=0.15,
    tab_width=0.84, tab_length=1.2, tab_thickness=0.15,
)


def build_model(spec, footprint, model):
    build_wafer(spec, footprint, model, PROFILE)
