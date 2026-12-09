"""JST SUR PDF p. 3 side-entry shrouded header and order table."""

from components.connector.JST_BM02B_GHS_TBT.wafer_geometry import WaferProfile, build_wafer


PROFILE = WaferProfile(
    entry='side', key='sur',
    molded_depth=2.7, standoff=0.05,
    end_wall=0.68, front_wall=0.24, rear_wall=0.35,
    contact_width=0.25, foot_length=0.37, foot_thickness=0.08,
    tab_width=0.4, tab_length=1.0, tab_thickness=0.08,
)


def build_model(spec, footprint, model):
    build_wafer(spec, footprint, model, PROFILE)
