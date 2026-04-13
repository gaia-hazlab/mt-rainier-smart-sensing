#!/usr/bin/env python3
"""
scripts/04_plot_combined.py — Generate the full Mt. Rainier smart sensing map
with all sensor layers visible simultaneously.
"""
import matplotlib.pyplot as plt

from rainier_sensing.config import (
    BBOX, DEM_FILE, RIVER_DIR, STATION_DIR, DAS_DIR,
    OUTPUT_DIR, DPI, FIG_WIDTH_IN,
    SUMMIT_LAT, SUMMIT_LON, SUMMIT_ELEV_M,
    SURFACE_EVENT_CSV, COLORS, SIZES,
)
from rainier_sensing.dem import load_dem, make_shaded_relief
from rainier_sensing.stations import (
    load_seismic_stations, load_nodal_stations, load_infrasound_stations,
    load_streamflow_stations, load_precip_stations,
    load_snotel_stations, load_earthquake_catalog,
    load_surface_events, load_das_cable, load_das_road,
    load_tiltmeter,
)
from rainier_sensing.plotting import (
    setup_dark_style, create_map_figure, add_hillshade,
    add_rivers, add_seismic, add_nodal, add_infrasound, add_das_cable,
    add_precip, add_snotel, add_streamflow, add_earthquakes,
    add_surface_events, add_tiltmeter, add_summit_label, add_attribution,
    add_title_subtitle, build_legend,
)


def main():
    print("04_plot_combined.py — Full Mt. Rainier smart sensing map")
    setup_dark_style()

    # Load basemap
    rgb, extent = None, None
    if DEM_FILE.exists():
        elev, _, _, extent = load_dem(DEM_FILE)
        rgb = make_shaded_relief(elev, cmap_name="Greys_r", blend_mode="overlay")

    # Load rivers
    rivers = None
    river_file = RIVER_DIR / "nhd_flowlines.gpkg"
    if river_file.exists():
        import geopandas as gpd
        from shapely.geometry import box
        rivers = gpd.clip(gpd.read_file(river_file), box(*BBOX))

    # Load all data
    seis  = load_seismic_stations(STATION_DIR, bbox=BBOX)
    nodal = load_nodal_stations(STATION_DIR, bbox=BBOX)
    infra = load_infrasound_stations(STATION_DIR, bbox=BBOX)
    strm  = load_streamflow_stations(STATION_DIR, bbox=BBOX)
    prcp  = load_precip_stations(STATION_DIR, bbox=BBOX)
    sntl  = load_snotel_stations(STATION_DIR, bbox=BBOX)

    eq_path = STATION_DIR / "pnw_eq_catalog_2025.geojson"
    eq = load_earthquake_catalog(STATION_DIR, bbox=BBOX) if eq_path.exists() else None

    surf = load_surface_events(SURFACE_EVENT_CSV) if SURFACE_EVENT_CSV.exists() else None

    das_csv = DAS_DIR / "Paradise2NisquallyEntrace_Channels.csv"
    cable = load_das_cable(DAS_DIR) if das_csv.exists() else None
    road_csv = DAS_DIR / "Ashford-Paradise.csv"
    road = load_das_road(DAS_DIR) if road_csv.exists() else None

    tilt = load_tiltmeter()

    # ── Plot ─────────────────────────────────────────────────────────────────
    fig, ax = create_map_figure(BBOX, width_in=FIG_WIDTH_IN, dpi=DPI)

    if rgb is not None:
        add_hillshade(ax, rgb, extent)
    else:
        ax.set_facecolor(COLORS["background"])

    if rivers is not None:
        add_rivers(ax, rivers, color=COLORS["river"], linewidth=0.5, alpha=0.3)

    # Back-to-front layer order
    if eq is not None:
        add_earthquakes(ax, eq, color=COLORS["earthquake"], scale=SIZES["eq_scale"])
    if surf is not None:
        add_surface_events(ax, surf, color=COLORS["surface"], size=SIZES["surface_marker"])
    add_precip(ax, prcp, color=COLORS["precip"], size=SIZES["precip_marker"])
    add_snotel(ax, sntl, color=COLORS["snotel"], size=SIZES["snotel_marker"])
    add_streamflow(ax, strm, color=COLORS["streamflow"], size=SIZES["streamflow_marker"])
    if cable is not None:
        add_das_cable(ax, cable, road_df=road, color=COLORS["das"],
                      lw_cable=SIZES["das_linewidth"], lw_road=SIZES["das_road_linewidth"])
    add_infrasound(ax, infra, color=COLORS["infrasound"], size=SIZES["infrasound_marker"])
    add_nodal(ax, nodal, color=COLORS["nodal"], size=SIZES["nodal_marker"])
    add_seismic(ax, seis, color=COLORS["seismic"], size=SIZES["seismic_marker"])
    add_tiltmeter(ax, tilt, color=COLORS["tiltmeter"], size=SIZES["tiltmeter_marker"])

    add_summit_label(ax, SUMMIT_LAT, SUMMIT_LON, elev_m=SUMMIT_ELEV_M,
                     color="white", stroke_color="#1A1A1A")
    build_legend(ax, ["seismic", "nodal", "infrasound", "das", "precip", "snotel",
                       "streamflow", "earthquake", "surface", "tiltmeter"])
    add_attribution(ax)

    out = OUTPUT_DIR / "combined_digital_twin.png"
    fig.savefig(out, dpi=DPI, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    print(f"✓ Saved combined map → {out}")


if __name__ == "__main__":
    main()
