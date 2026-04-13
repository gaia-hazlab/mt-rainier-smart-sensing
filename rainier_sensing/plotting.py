"""
utils/plotting.py — Shared matplotlib styling for the map suite.

Sets up a dark TED-talk-ready theme and provides helper functions
for plotting each sensor layer.
"""
from __future__ import annotations

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.lines import Line2D
from pathlib import Path


def setup_dark_style():
    """Apply a dark, projection-friendly matplotlib style."""
    plt.rcParams.update({
        "figure.facecolor":  "#1A1A1A",
        "axes.facecolor":    "#1A1A1A",
        "savefig.facecolor": "#1A1A1A",
        "text.color":        "#E0DED6",
        "axes.labelcolor":   "#E0DED6",
        "xtick.color":       "#888883",
        "ytick.color":       "#888883",
        "font.family":       "sans-serif",
        "font.sans-serif":   ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
        "font.size":         10,
        "axes.titlesize":    14,
        "axes.titleweight":  "medium",
    })


def setup_light_style():
    """Apply a clean light theme for print / white-background slides."""
    plt.rcParams.update({
        "figure.facecolor":  "#FFFFFF",
        "axes.facecolor":    "#F5F4F0",
        "savefig.facecolor": "#FFFFFF",
        "text.color":        "#1A1A1A",
        "axes.labelcolor":   "#1A1A1A",
        "xtick.color":       "#555555",
        "ytick.color":       "#555555",
        "font.family":       "sans-serif",
        "font.size":         10,
    })


def create_map_figure(bbox, width_in=10, dpi=300):
    """Create a figure + axes sized to the bounding box aspect ratio.

    Returns (fig, ax) with ax limits set to bbox and ticks off.
    """
    west, south, east, north = bbox
    aspect = (north - south) / (east - west)
    height_in = width_in * aspect

    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=dpi)
    ax.set_xlim(west, east)
    ax.set_ylim(south, north)
    ax.set_aspect("equal")
    ax.tick_params(left=False, bottom=False, labelleft=False, labelbottom=False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    return fig, ax


def add_hillshade(ax, rgb_image, extent):
    """Overlay a shaded-relief RGBA image."""
    ax.imshow(
        rgb_image,
        extent=extent,
        origin="upper",
        aspect="equal",
        interpolation="bilinear",
        zorder=0,
    )


def add_rivers(ax, river_gdf, color="#5B9BD5", linewidth=0.6, alpha=0.5, zorder=2):
    """Plot river network from a GeoDataFrame of LineStrings."""
    river_gdf.plot(
        ax=ax,
        color=color,
        linewidth=linewidth,
        alpha=alpha,
        zorder=zorder,
    )


def add_seismic(ax, df, color="#1E88E5", size=50, zorder=5):
    ax.scatter(
        df["lon"], df["lat"],
        marker="^", s=size, c=color, edgecolors="white",
        linewidth=0.3, alpha=0.9, zorder=zorder, label="Seismic",
    )


def add_nodal(ax, df, color="#64B5F6", size=10, zorder=4):
    """Plot nodal seismometer array — small light-blue triangles."""
    ax.scatter(
        df["lon"], df["lat"],
        marker="^", s=size, c=color, edgecolors="none",
        alpha=0.75, zorder=zorder, label="Nodal array",
    )


def add_infrasound(ax, df, color="#8E24AA", size=55, zorder=5):
    ax.scatter(
        df["lon"], df["lat"],
        marker="^", s=size, c=color, edgecolors="white",
        linewidth=0.3, alpha=0.9, zorder=zorder, label="Infrasound",
    )


def add_das_cable(ax, cable_df, road_df=None, color="#22D68A",
                  lw_cable=2.5, lw_road=1.0, zorder=6):
    ax.plot(
        cable_df["lon"], cable_df["lat"],
        color=color, linewidth=lw_cable, alpha=0.9, zorder=zorder,
        solid_capstyle="round", label="DAS cable",
        path_effects=[pe.Stroke(linewidth=lw_cable + 1.5, foreground=color, alpha=0.3),
                      pe.Normal()],
    )
    if road_df is not None and len(road_df) > 0:
        ax.plot(
            road_df["lon"], road_df["lat"],
            color=color, linewidth=lw_road, alpha=0.35, linestyle="--",
            zorder=zorder - 1,
        )


def add_precip(ax, df, color="#43A047", size=45, zorder=4):
    ax.scatter(
        df["lon"], df["lat"],
        marker="^", s=size, c=color, edgecolors="white",
        linewidth=0.3, alpha=0.85, zorder=zorder, label="Precip gauge",
    )


def add_snotel(ax, df, color="#26C6DA", size=50, zorder=4):
    ax.scatter(
        df["lon"], df["lat"],
        marker="^", s=size, c=color, edgecolors="white",
        linewidth=0.3, alpha=0.9, zorder=zorder, label="SNOTEL",
    )


def add_streamflow(ax, df, color="#00897B", size=55, zorder=5):
    ax.scatter(
        df["lon"], df["lat"],
        marker="^", s=size, c=color, edgecolors="white",
        linewidth=0.3, alpha=0.85, zorder=zorder, label="Stream gage",
    )


def add_tiltmeter(ax, df, color="#D4A017", size=80, zorder=8):
    """Plot Paros borehole tiltmeter(s) — gold triangles."""
    ax.scatter(
        df["lon"], df["lat"],
        marker="^", s=size, c=color, edgecolors="white",
        linewidth=0.8, alpha=0.95, zorder=zorder, label="Tiltmeter",
    )


def add_earthquakes(ax, df, color="#E53935", scale=15, zorder=3):
    sizes = df["magnitude"].clip(lower=0.3) * scale
    ax.scatter(
        df["lon"], df["lat"],
        s=sizes, c=color, alpha=0.35, edgecolors="none",
        zorder=zorder, label="Earthquake",
    )


def add_surface_events(ax, df, color="#FB8C00", size=18, zorder=3):
    alpha_vals = 0.3 + df["prob"].values * 0.7
    ax.scatter(
        df["lon"], df["lat"],
        s=size, c=color, alpha=alpha_vals.clip(0, 0.9),
        edgecolors="none", zorder=zorder, label="Surface event",
    )


def add_summit_label(ax, lat, lon, name="Mt. Rainier", elev_m=4392,
                     color="#1A1A1A", stroke_color="white"):
    ax.plot(lon, lat, marker="*", color=color, markersize=11,
            markeredgecolor=color, markeredgewidth=0.5, zorder=10)
    ax.annotate(
        f"{name}\n{elev_m:,} m",
        xy=(lon, lat), xytext=(0, 12),
        textcoords="offset points", ha="center", va="bottom",
        fontsize=9, fontweight="medium", color=color, alpha=0.85,
        path_effects=[pe.withStroke(linewidth=2, foreground=stroke_color)],
        zorder=10,
    )


def add_attribution(ax, text="CRESST · Denolle Group · UW ESS", fontsize=7):
    ax.text(
        0.99, 0.01, text,
        transform=ax.transAxes, ha="right", va="bottom",
        fontsize=fontsize, color="#888883", alpha=0.6, zorder=20,
    )


def add_title_subtitle(ax, title, subtitle="", fontsize_title=16, fontsize_sub=10,
                       text_color="white", stroke_color="#1A1A1A",
                       subtitle_color=None):
    if subtitle_color is None:
        subtitle_color = "#AAAAAA" if text_color == "white" else "#555555"
    ax.text(
        0.02, 0.97, title,
        transform=ax.transAxes, ha="left", va="top",
        fontsize=fontsize_title, fontweight="medium", color=text_color,
        path_effects=[pe.withStroke(linewidth=3, foreground=stroke_color)],
        zorder=20,
    )
    if subtitle:
        ax.text(
            0.02, 0.93, subtitle,
            transform=ax.transAxes, ha="left", va="top",
            fontsize=fontsize_sub, color=subtitle_color,
            path_effects=[pe.withStroke(linewidth=2, foreground=stroke_color)],
            zorder=20,
        )


def build_legend(ax, layers_shown: list[str], dark_bg: bool = True):
    """Build a compact legend for the layers currently visible."""
    handles = []
    marker_edge = "white" if dark_bg else "#333333"
    label_map = {
        "seismic":    ("^", "#1E88E5", "Seismic"),
        "nodal":      ("^", "#64B5F6", "Nodal array"),
        "infrasound": ("^", "#8E24AA", "Infrasound"),
        "das":        ("-", "#22D68A", "DAS cable"),
        "precip":     ("^", "#43A047", "Precip gauge"),
        "snotel":     ("^", "#26C6DA", "SNOTEL"),
        "streamflow": ("^", "#00897B", "Stream gage"),
        "earthquake": ("o", "#E53935", "Earthquake"),
        "surface":    ("o", "#FB8C00", "Surface event"),
        "tiltmeter":  ("^", "#D4A017", "Tiltmeter"),
    }
    for layer in layers_shown:
        if layer in label_map:
            m, c, lab = label_map[layer]
            if m == "-":
                h = Line2D([0], [0], color=c, linewidth=2, label=lab)
            else:
                h = Line2D([0], [0], marker=m, color="none", markerfacecolor=c,
                           markeredgecolor=marker_edge, markeredgewidth=0.3,
                           markersize=7, label=lab)
            handles.append(h)

    if handles:
        if dark_bg:
            ax.legend(
                handles=handles, loc="lower left", fontsize=7,
                frameon=True, framealpha=0.6, facecolor="#1A1A1A",
                edgecolor="#444444", labelcolor="white",
                handletextpad=0.4, borderpad=0.4, columnspacing=0.8,
                ncol=min(len(handles), 4),
            )
        else:
            ax.legend(
                handles=handles, loc="lower left", fontsize=7,
                frameon=True, framealpha=0.75, facecolor="white",
                edgecolor="#BBBBBB", labelcolor="#1A1A1A",
                handletextpad=0.4, borderpad=0.4, columnspacing=0.8,
                ncol=min(len(handles), 4),
            )
