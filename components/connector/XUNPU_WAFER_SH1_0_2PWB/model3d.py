"""XUNPU-WAFER-SH1.0-2PWB drawing p. 1 outline and PCB layout."""

from components.connector.JST_BM02B_GHS_TBT.wafer_geometry import WaferProfile, build_wafer


PROFILE = WaferProfile(
    entry='side', key='sh',
    molded_depth=4.3, standoff=0.15,
    end_wall=0.875, front_wall=0.29, rear_wall=0.46,
    contact_width=0.2, foot_length=1.25, foot_thickness=0.15,
    tab_width=0.2, tab_length=1.25, tab_thickness=0.15,
)


def build_model(spec, footprint, model):
    build_wafer(spec, footprint, model, PROFILE)
