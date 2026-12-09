"""JST SR/SZ PDF p. 3 top-entry SMT header and six-circuit table."""

from components.connector.JST_BM02B_GHS_TBT.wafer_geometry import WaferProfile, build_wafer


PROFILE = WaferProfile(
    entry='top', key='sr',
    molded_depth=2.9, standoff=0.04,
    end_wall=0.7, front_wall=0.33, rear_wall=0.43,
    contact_width=0.3, foot_length=0.75, foot_thickness=0.15,
    tab_width=0.42, tab_length=1.1, tab_thickness=0.15,
)


def build_model(spec, footprint, model):
    build_wafer(spec, footprint, model, PROFILE)
