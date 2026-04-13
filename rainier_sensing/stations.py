"""
utils/stations.py — Load sensor locations from the gaia-hazlab/catalog GeoJSON
files and the VElgueta-2025 DAS channel CSV.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


def _in_bbox(lon: float, lat: float, bbox: tuple) -> bool:
    west, south, east, north = bbox
    return south <= lat <= north and west <= lon <= east


def load_geojson_points(
    path: Path,
    bbox: tuple[float, float, float, float] | None = None,
) -> list[dict[str, Any]]:
    """Load a GeoJSON FeatureCollection and return list of dicts with lat/lon + properties."""
    with open(path) as f:
        gj = json.load(f)

    out = []
    for feat in gj.get("features", []):
        geom = feat.get("geometry", {})
        coords = geom.get("coordinates", [])
        if len(coords) < 2:
            continue
        lon, lat = coords[0], coords[1]
        if bbox and not _in_bbox(lon, lat, bbox):
            continue
        rec = dict(feat.get("properties", {}))
        rec["lat"] = lat
        rec["lon"] = lon
        out.append(rec)
    return out


def load_seismic_stations(catalog_dir: Path, bbox=None) -> pd.DataFrame:
    path = catalog_dir / "seismic-stations.geojson"
    recs = load_geojson_points(path, bbox)
    df = pd.DataFrame(recs)
    return df[["network", "station", "lat", "lon"]].drop_duplicates(
        subset=["lat", "lon"]
    )


def load_nodal_stations(catalog_dir: Path, bbox=None) -> pd.DataFrame:
    """Load nodal seismometer array from df_station_locations.csv."""
    path = catalog_dir / "df_station_locations.csv"
    df = pd.read_csv(path)
    df = df.rename(columns={"latitude": "lat", "longitude": "lon"})
    if bbox is not None:
        west, south, east, north = bbox
        df = df[(df["lat"] >= south) & (df["lat"] <= north)
                & (df["lon"] >= west) & (df["lon"] <= east)]
    return df[["station", "lat", "lon"]].reset_index(drop=True)


def load_infrasound_stations(catalog_dir: Path, bbox=None) -> pd.DataFrame:
    path = catalog_dir / "infrasound-stations.geojson"
    recs = load_geojson_points(path, bbox)
    df = pd.DataFrame(recs)
    return df[["network", "station", "lat", "lon"]].drop_duplicates(
        subset=["lat", "lon"]
    )


def load_streamflow_stations(catalog_dir: Path, bbox=None) -> pd.DataFrame:
    path = catalog_dir / "streamflow-stations.geojson"
    recs = load_geojson_points(path, bbox)
    df = pd.DataFrame(recs)
    return df[["lat", "lon"]]


def load_precip_stations(catalog_dir: Path, bbox=None) -> pd.DataFrame:
    path = catalog_dir / "precip-stations.geojson"
    recs = load_geojson_points(path, bbox)
    df = pd.DataFrame(recs)
    return df[["lat", "lon"]]


def load_snotel_stations(catalog_dir: Path, bbox=None) -> pd.DataFrame:
    path = catalog_dir / "snotel_stations.geojson"
    recs = load_geojson_points(path, bbox)
    df = pd.DataFrame(recs)
    return df[["lat", "lon"]]


def load_earthquake_catalog(catalog_dir: Path, bbox=None) -> pd.DataFrame:
    path = catalog_dir / "pnw_eq_catalog_2025.geojson"
    recs = load_geojson_points(path, bbox)
    df = pd.DataFrame(recs)
    return df[["lat", "lon", "magnitude", "depth", "origin_time"]]


def load_surface_events(csv_path: Path) -> pd.DataFrame:
    """Load the student's surface-event CSV (envelope-location method)."""
    rows = []
    with open(csv_path) as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["location_status"] != "located":
                continue
            if not row["enveloc_latitude"]:
                continue
            rows.append({
                "lat":  float(row["enveloc_latitude"]),
                "lon":  float(row["enveloc_longitude"]),
                "prob": float(row["mean_prob"]),
                "nsta": int(row["num_stations"]),
                "time": row["rounded_start"],
            })
    return pd.DataFrame(rows)


def load_das_cable(das_dir: Path) -> pd.DataFrame:
    """Load Paradise-to-Nisqually DAS channel coordinates."""
    path = das_dir / "Paradise2NisquallyEntrace_Channels.csv"
    df = pd.read_csv(path)
    df = df.rename(columns={
        "Latitude [°]":  "lat",
        "Longitude [°]": "lon",
        "Channel":       "channel",
        "Elevation [m]": "elev",
    })
    # Drop NaN coordinates (channels beyond mapped range)
    df = df.dropna(subset=["lat", "lon"])
    return df[["channel", "lat", "lon", "elev"]]


def load_tiltmeter() -> pd.DataFrame:
    """Return the Paros borehole tiltmeter location at Longmire (USGS CVO).

    Coordinates from FDSN / PNSN station list (stations LON / LO2).
    """
    return pd.DataFrame([{
        "station": "LON",
        "network": "UW",
        "name":    "Longmire tiltmeter",
        "lat":     46.7506,
        "lon":     -121.8096,
    }])


def load_das_road(das_dir: Path) -> pd.DataFrame:
    """Load Ashford-to-Paradise road GPS track."""
    path = das_dir / "Ashford-Paradise.csv"
    df = pd.read_csv(path)
    df = df.rename(columns={"lat": "lat", "lon": "lon"})
    df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
    df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
    return df[["lat", "lon"]].dropna()
