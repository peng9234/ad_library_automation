"""HCTL NPWT p. 20 side-entry drawing and two-circuit key detail."""

from components.connector.JST_BM02B_GHS_TBT.wafer_geometry import WaferProfile, build_wafer


PROFILE = WaferProfile(
    entry='side', key='hctl',
    molded_depth=4.3, standoff=0.08,
    end_wall=1.55, front_wall=0.4, rear_wall=0.63,
    contact_width=0.3, foot_length=1.26, foot_thickness=0.15,
    tab_width=1.55, tab_length=1.7, tab_thickness=0.18,
)


def build_model(spec, footprint, model):
    build_wafer(spec, footprint, model, PROFILE)
