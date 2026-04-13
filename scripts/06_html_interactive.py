#!/usr/bin/env python3
"""
scripts/06_html_interactive.py — Generate a standalone interactive HTML map.

Reads all station data, serializes to JSON, and embeds it in a self-contained
HTML file with SVG rendering and step-by-step layer navigation.

If the template file mt_rainier_multi_sensor_digital_twin.html exists in the
project root, its data block is updated in-place. Otherwise a minimal
placeholder HTML is written.
"""
import json
import re
from pathlib import Path

from rainier_sensing.config import (
    BBOX, STATION_DIR, DAS_DIR, OUTPUT_DIR, ROOT,
    SURFACE_EVENT_CSV,
)
from rainier_sensing.stations import (
    load_seismic_stations, load_infrasound_stations,
    load_streamflow_stations, load_precip_stations,
    load_snotel_stations, load_earthquake_catalog,
    load_surface_events, load_das_cable, load_das_road,
)


def compact_data() -> dict:
    """Load all data and return a compact JSON-serializable dict."""
    seis  = load_seismic_stations(STATION_DIR, bbox=BBOX)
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

    d = {
        "seis":   [[round(r.lat, 5), round(r.lon, 5), r.network, r.station]
                   for _, r in seis.iterrows()],
        "infra":  [[round(r.lat, 5), round(r.lon, 5), r.network, r.station]
                   for _, r in infra.iterrows()],
        "stream": [[round(r.lat, 5), round(r.lon, 5)] for _, r in strm.iterrows()],
        "precip": [[round(r.lat, 5), round(r.lon, 5)] for _, r in prcp.iterrows()],
        "snotel": [[round(r.lat, 5), round(r.lon, 5)] for _, r in sntl.iterrows()],
    }

    if eq is not None:
        big   = eq[eq["magnitude"] >= 1.0]
        small = eq[eq["magnitude"] < 1.0]
        if len(small) > 150:
            small = small.sample(150, random_state=42)
        eq_sub = big._append(small)
        d["eq"] = [[round(r.lat, 4), round(r.lon, 4), round(r.magnitude, 1)]
                   for _, r in eq_sub.iterrows()]
    else:
        d["eq"] = []

    if surf is not None:
        surf_sub = surf.sample(min(200, len(surf)), random_state=42) if len(surf) > 200 else surf
        d["surf"] = [[round(r.lat, 4), round(r.lon, 4), round(r.prob, 2)]
                     for _, r in surf_sub.iterrows()]
    else:
        d["surf"] = []

    if cable is not None:
        cable_sub = cable.iloc[::15]
        d["das"] = [[round(r.lat, 5), round(r.lon, 5)] for _, r in cable_sub.iterrows()]
    else:
        d["das"] = []

    if road is not None:
        road_sub = road.iloc[::4]
        d["road"] = [[round(r.lat, 5), round(r.lon, 5)] for _, r in road_sub.iterrows()]
    else:
        d["road"] = []

    return d


def generate_html(data: dict, output_path: Path):
    """Write the self-contained HTML interactive map."""
    data_json = json.dumps(data, separators=(",", ":"))

    # Prefer the template shipped with the project
    template_path = ROOT / "mt_rainier_multi_sensor_digital_twin.html"

    if template_path.exists():
        print(f"  Using project template: {template_path}")
        html = template_path.read_text()
        html = re.sub(
            r"const D=\{.*?\};",
            f"const D={data_json};",
            html,
            count=1,
            flags=re.DOTALL,
        )
        output_path.write_text(html)
    else:
        print("  Template not found — writing minimal placeholder HTML")
        html = f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8">
<title>Mt. Rainier Smart Sensing — Interactive Map</title>
<style>
body{{font-family:sans-serif;background:#1e1e1c;color:#e0ded6;
      display:flex;justify-content:center;padding:20px}}
.info{{max-width:600px;text-align:center}}
</style></head><body>
<div class="info">
<h1>Mt. Rainier Multi-Sensor Smart Sensing</h1>
<p>Data payload generated: {len(data.get("seis",[]))} seismic stations,
{len(data.get("infra",[]))} infrasound sensors,
{len(data.get("das",[]))} DAS points,
{len(data.get("eq",[]))} earthquakes,
{len(data.get("surf",[]))} surface events.</p>
<p>Place <code>mt_rainier_multi_sensor_digital_twin.html</code> in the project
root and re-run this script to embed live data into the interactive viewer.</p>
</div></body></html>"""
        output_path.write_text(html)

    print(f"  ✓ Saved interactive HTML → {output_path}")


def main():
    print("06_html_interactive.py — Generating interactive HTML map")
    data = compact_data()
    for k, v in data.items():
        print(f"  {k}: {len(v)} features")
    out = OUTPUT_DIR / "mt_rainier_digital_twin_interactive.html"
    generate_html(data, out)


if __name__ == "__main__":
    main()
