"""Hanxia Rev A p. 1 HX SH-1.0-5PLT profile and recommended layout."""

from components.connector.JST_BM02B_GHS_TBT.wafer_geometry import WaferProfile, build_wafer


PROFILE = WaferProfile(
    entry='top', key='sh',
    molded_depth=3.05, standoff=0.15,
    end_wall=0.71, front_wall=0.38, rear_wall=0.47,
    contact_width=0.2, foot_length=0.9, foot_thickness=0.15,
    tab_width=0.2, tab_length=1.0, tab_thickness=0.15,
)


def build_model(spec, footprint, model):
    build_wafer(spec, footprint, model, PROFILE)
