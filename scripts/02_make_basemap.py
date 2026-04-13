#!/usr/bin/env python3
"""
scripts/02_make_basemap.py — Generate a shaded-relief basemap with river overlay.

Reads the DEM from 01_fetch_data, computes hillshade, overlays NHD rivers,
and saves the basemap as a reusable PNG.
"""
import numpy as np
import matplotlib.pyplot as plt

from rainier_twin.config import (
    BBOX, DEM_FILE, RIVER_DIR, OUTPUT_DIR, DPI,
    SUMMIT_LAT, SUMMIT_LON, SUMMIT_ELEV_M, COLORS, FIG_WIDTH_IN,
)
from rainier_twin.dem import load_dem, make_shaded_relief
from rainier_twin.plotting import (
    setup_dark_style, create_map_figure, add_hillshade,
    add_rivers, add_summit_label, add_attribution,
)


def main():
    print("02_make_basemap.py — Generating shaded relief + river network")
    setup_dark_style()

    # ── Load DEM ─────────────────────────────────────────────────────────────
    if not DEM_FILE.exists():
        print(f"  ⚠ DEM not found at {DEM_FILE}. Run 01_fetch_data.py first.")
        print("  Generating a flat placeholder basemap instead.")
        fig, ax = create_map_figure(BBOX, width_in=FIG_WIDTH_IN, dpi=DPI)
        ax.set_facecolor(COLORS["background"])
        add_summit_label(ax, SUMMIT_LAT, SUMMIT_LON, elev_m=SUMMIT_ELEV_M)
        add_attribution(ax)
        out = OUTPUT_DIR / "basemap.png"
        fig.savefig(out, dpi=DPI, bbox_inches="tight", pad_inches=0.05)
        plt.close(fig)
        print(f"  Saved placeholder basemap → {out}")
        return

    print("  Loading DEM ...")
    elev, transform, crs, extent = load_dem(DEM_FILE)
    print(f"  DEM shape: {elev.shape}, elev range: "
          f"{np.nanmin(elev):.0f} – {np.nanmax(elev):.0f} m")

    # ── Shaded relief ────────────────────────────────────────────────────────
    print("  Computing shaded relief ...")
    rgb = make_shaded_relief(
        elev,
        azimuth=315,
        altitude=45,
        vert_exag=2.0,
        cmap_name="Greys_r",
        blend_mode="overlay",
    )

    # ── Plot ─────────────────────────────────────────────────────────────────
    fig, ax = create_map_figure(BBOX, width_in=FIG_WIDTH_IN, dpi=DPI)
    add_hillshade(ax, rgb, extent)

    # ── River network ────────────────────────────────────────────────────────
    river_file = RIVER_DIR / "nhd_flowlines.gpkg"
    if river_file.exists():
        import geopandas as gpd
        from shapely.geometry import box
        print("  Loading river network ...")
        rivers = gpd.read_file(river_file)
        rivers = gpd.clip(rivers, box(*BBOX))
        if "streamorde" in rivers.columns:
            rivers_main  = rivers[rivers["streamorde"] >= 3]
            rivers_small = rivers[(rivers["streamorde"] >= 1) & (rivers["streamorde"] < 3)]
            add_rivers(ax, rivers_small, color=COLORS["river"], linewidth=0.3, alpha=0.25)
            add_rivers(ax, rivers_main,  color=COLORS["river"], linewidth=0.8, alpha=0.5)
        elif "stream_order" in rivers.columns:
            rivers_main  = rivers[rivers["stream_order"] >= 3]
            rivers_small = rivers[(rivers["stream_order"] >= 1) & (rivers["stream_order"] < 3)]
            add_rivers(ax, rivers_small, color=COLORS["river"], linewidth=0.3, alpha=0.25)
            add_rivers(ax, rivers_main,  color=COLORS["river"], linewidth=0.8, alpha=0.5)
        else:
            add_rivers(ax, rivers, color=COLORS["river"], linewidth=0.5, alpha=0.4)
        print(f"  Plotted {len(rivers)} river segments")
    else:
        print("  No river network file found — skipping river overlay")

    add_summit_label(ax, SUMMIT_LAT, SUMMIT_LON, elev_m=SUMMIT_ELEV_M)
    add_attribution(ax)

    # ── Save ─────────────────────────────────────────────────────────────────
    out = OUTPUT_DIR / "basemap.png"
    fig.savefig(out, dpi=DPI, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    print(f"✓ Saved basemap → {out}")


if __name__ == "__main__":
    main()
