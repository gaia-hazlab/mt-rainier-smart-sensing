#!/usr/bin/env python3
"""
scripts/03_plot_layers.py — Generate sequential layer PNGs for the presentation.

Each PNG adds one more sensor type, building from basemap to full sensor network.
Reads the DEM/hillshade from 02 and overlays station data from 01.
"""
import numpy as np
import matplotlib.pyplot as plt

from rainier_sensing.config import (
    BBOX, DEM_FILE, RIVER_DIR, STATION_DIR, DAS_DIR,
    OUTPUT_DIR, DPI, FIG_WIDTH_IN,
    SUMMIT_LAT, SUMMIT_LON, SUMMIT_ELEV_M,
    SURFACE_EVENT_CSV, COLORS, SIZES, LAYER_ORDER,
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
    setup_light_style, create_map_figure, add_hillshade,
    add_rivers, add_seismic, add_nodal, add_infrasound, add_das_cable,
    add_precip, add_snotel, add_streamflow, add_earthquakes,
    add_surface_events, add_tiltmeter, add_summit_label, add_attribution,
    add_title_subtitle, build_legend,
)


def main():
    print("03_plot_layers.py — Generating sequential layer maps")
    setup_light_style()

    # ── Load basemap data ────────────────────────────────────────────────────────
    rgb, extent = None, None
    if DEM_FILE.exists():
        print("  Loading DEM ...")
        elev, _, _, extent = load_dem(DEM_FILE)
        rgb = make_shaded_relief(elev, cmap_name="Greys", blend_mode="soft")

    # ── Load rivers ──────────────────────────────────────────────────────────
    rivers = None
    river_file = RIVER_DIR / "nhd_flowlines.gpkg"
    if river_file.exists():
        import geopandas as gpd
        from shapely.geometry import box
        rivers = gpd.clip(gpd.read_file(river_file), box(*BBOX))

    # ── Load all station data ────────────────────────────────────────────────
    print("  Loading station data ...")
    data = {}
    data["seismic"]    = load_seismic_stations(STATION_DIR, bbox=BBOX)
    data["nodal"]      = load_nodal_stations(STATION_DIR, bbox=BBOX)
    data["infrasound"] = load_infrasound_stations(STATION_DIR, bbox=BBOX)
    data["streamflow"] = load_streamflow_stations(STATION_DIR, bbox=BBOX)
    data["precip"]     = load_precip_stations(STATION_DIR, bbox=BBOX)
    data["snotel"]     = load_snotel_stations(STATION_DIR, bbox=BBOX)
    data["tiltmeter"]  = load_tiltmeter()

    eq_geojson = STATION_DIR / "pnw_eq_catalog_2025.geojson"
    if eq_geojson.exists():
        data["earthquake"] = load_earthquake_catalog(STATION_DIR, bbox=BBOX)
    else:
        print("  ⚠ Earthquake GeoJSON not found — skipping EQ layer")
        data["earthquake"] = None

    if SURFACE_EVENT_CSV.exists():
        data["surface"] = load_surface_events(SURFACE_EVENT_CSV)
    else:
        print(f"  ⚠ Surface event CSV not found at {SURFACE_EVENT_CSV}")
        data["surface"] = None

    das_channels = DAS_DIR / "Paradise2NisquallyEntrace_Channels.csv"
    das_road_csv = DAS_DIR / "Ashford-Paradise.csv"
    if das_channels.exists():
        data["das_cable"] = load_das_cable(DAS_DIR)
        data["das_road"]  = load_das_road(DAS_DIR) if das_road_csv.exists() else None
        data["das"]       = data["das_cable"]   # alias used by LAYER_ORDER guard
    else:
        print("  ⚠ DAS channel CSV not found")
        data["das_cable"] = None
        data["das_road"]  = None
        data["das"]       = None

    for name, df in data.items():
        if df is not None:
            print(f"    {name}: {len(df)} features")

    # ── Layer plotters ────────────────────────────────────────────────────────
    layer_plotters = {
        "seismic":    lambda ax: add_seismic(
            ax, data["seismic"], color=COLORS["seismic"], size=SIZES["seismic_marker"]),
        "nodal":      lambda ax: add_nodal(
            ax, data["nodal"], color=COLORS["nodal"], size=SIZES["nodal_marker"]),
        "infrasound": lambda ax: add_infrasound(
            ax, data["infrasound"], color=COLORS["infrasound"], size=SIZES["infrasound_marker"]),
        "das":        lambda ax: add_das_cable(
            ax, data["das_cable"], road_df=data.get("das_road"),
            color=COLORS["das"], lw_cable=SIZES["das_linewidth"], lw_road=SIZES["das_road_linewidth"]),
        "precip":     lambda ax: add_precip(
            ax, data["precip"], color=COLORS["precip"], size=SIZES["precip_marker"]),
        "snotel":     lambda ax: add_snotel(
            ax, data["snotel"], color=COLORS["snotel"], size=SIZES["snotel_marker"]),
        "streamflow": lambda ax: add_streamflow(
            ax, data["streamflow"], color=COLORS["streamflow"], size=SIZES["streamflow_marker"]),
        "earthquake": lambda ax: add_earthquakes(
            ax, data["earthquake"], color=COLORS["earthquake"], scale=SIZES["eq_scale"]),
        "surface":    lambda ax: add_surface_events(
            ax, data["surface"], color=COLORS["surface"], size=SIZES["surface_marker"]),
        "tiltmeter":  lambda ax: add_tiltmeter(
            ax, data["tiltmeter"], color=COLORS["tiltmeter"], size=SIZES["tiltmeter_marker"]),
    }

    # ── Generate one PNG per layer step ──────────────────────────────────────
    for i, step in enumerate(LAYER_ORDER):
        print(f"\n  [{i+1}/{len(LAYER_ORDER)}] {step['title']} ...")
        fig, ax = create_map_figure(BBOX, width_in=FIG_WIDTH_IN, dpi=DPI)

        if rgb is not None:
            add_hillshade(ax, rgb, extent)
        else:
            ax.set_facecolor("#E8E8E8")

        if rivers is not None:
            add_rivers(ax, rivers, color=COLORS["river"],
                       linewidth=0.5, alpha=0.3, zorder=2)

        for layer_name in step["layers"]:
            if data.get(layer_name) is not None and layer_name in layer_plotters:
                layer_plotters[layer_name](ax)

        add_summit_label(ax, SUMMIT_LAT, SUMMIT_LON, elev_m=SUMMIT_ELEV_M)
        build_legend(ax, step["layers"], dark_bg=False)
        add_attribution(ax)

        out = OUTPUT_DIR / f"layer_{i:02d}_{step['id']}.png"
        fig.savefig(out, dpi=DPI, bbox_inches="tight", pad_inches=0.05)
        plt.close(fig)
        print(f"    → {out}")

    print(f"\n✓ Generated {len(LAYER_ORDER)} layer maps in {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
