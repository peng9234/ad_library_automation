"""XUNPU-WAFER-GH1.25-10PLB drawing p. 1 outline and PCB layout."""

from components.connector.JST_BM02B_GHS_TBT.wafer_geometry import WaferProfile, build_wafer


PROFILE = WaferProfile(
    entry='top', key='gh',
    molded_depth=4.25, standoff=0.15,
    end_wall=0.85, front_wall=0.45, rear_wall=0.53,
    contact_width=0.2, foot_length=1.05, foot_thickness=0.15,
    tab_width=0.2, tab_length=1.4, tab_thickness=0.15,
)


def build_model(spec, footprint, model):
    build_wafer(spec, footprint, model, PROFILE)
