"""BOOMELE Rev A p. 1 NPWB profile and PCB layout."""

from components.connector.JST_BM02B_GHS_TBT.wafer_geometry import WaferProfile, build_wafer


PROFILE = WaferProfile(
    entry='side', key='gh',
    molded_depth=4.35, standoff=0.08,
    end_wall=0.89, front_wall=0.38, rear_wall=0.57,
    contact_width=0.2, foot_length=1.1, foot_thickness=0.14,
    tab_width=0.2, tab_length=1.95, tab_thickness=0.15,
)


def build_model(spec, footprint, model):
    build_wafer(spec, footprint, model, PROFILE)
