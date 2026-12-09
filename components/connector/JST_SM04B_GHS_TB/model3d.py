"""JST GH PDF p. 3 side-entry shrouded header and four-circuit table."""

from components.connector.JST_BM02B_GHS_TBT.wafer_geometry import WaferProfile, build_wafer


PROFILE = WaferProfile(
    entry='side', key='gh',
    molded_depth=4.05, standoff=0.1,
    end_wall=0.85, front_wall=0.38, rear_wall=0.53,
    # The centered foot reaches the 4.85 mm overall outline in the side view.
    contact_width=0.3, foot_length=1.1, foot_thickness=0.17,
    tab_width=0.42, tab_length=1.85, tab_thickness=0.18,
)


def build_model(spec, footprint, model):
    build_wafer(spec, footprint, model, PROFILE)
