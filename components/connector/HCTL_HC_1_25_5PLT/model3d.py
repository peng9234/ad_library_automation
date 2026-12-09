"""HCTL NPLT-X p. 1 top-entry drawing and five-circuit table."""

from components.connector.JST_BM02B_GHS_TBT.wafer_geometry import WaferProfile, build_wafer


PROFILE = WaferProfile(
    entry='top', key='hctl',
    molded_depth=4.2, standoff=0.08,
    end_wall=1.55, front_wall=0.45, rear_wall=0.56,
    contact_width=0.3, foot_length=1.0, foot_thickness=0.15,
    tab_width=1.45, tab_length=1.7, tab_thickness=0.18,
)


def build_model(spec, footprint, model):
    build_wafer(spec, footprint, model, PROFILE)
