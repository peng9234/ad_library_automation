"""JST GH PDF p. 3 top-entry shrouded header and order table."""

from components.connector.JST_BM02B_GHS_TBT.wafer_geometry import WaferProfile, build_wafer


PROFILE = WaferProfile(
    entry='top', key='gh',
    molded_depth=4.25, standoff=0.15,
    end_wall=0.85, front_wall=0.45, rear_wall=0.53,
    contact_width=0.3, foot_length=1.0, foot_thickness=0.17,
    tab_width=0.42, tab_length=1.85, tab_thickness=0.18,
)


def build_model(spec, footprint, model):
    build_wafer(spec, footprint, model, PROFILE)
