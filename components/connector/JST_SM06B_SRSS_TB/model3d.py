"""JST SR/SZ PDF p. 3 side-entry SMT shrouded header and order table."""

from components.connector.JST_BM02B_GHS_TBT.wafer_geometry import WaferProfile, build_wafer


PROFILE = WaferProfile(
    entry='side', key='sr',
    molded_depth=4.25, standoff=0.04,
    end_wall=0.62, front_wall=0.3, rear_wall=0.48,
    contact_width=0.3, foot_length=0.75, foot_thickness=0.15,
    tab_width=0.42, tab_length=1.1, tab_thickness=0.15,
)


def build_model(spec, footprint, model):
    build_wafer(spec, footprint, model, PROFILE)
