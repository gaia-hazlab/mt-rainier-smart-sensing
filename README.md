# Mt. Rainier Multi-Sensor Digital Twin

Reproducible Python package to generate publication-quality, TED-talk-ready
map layers showing the integrated sensor network and detected hazards around
Mt. Rainier (CRESST / Denolle Group, UW ESS).

## What it produces

| Script | Output |
|--------|--------|
| `01_fetch_data.py` | Downloads DEM, station GeoJSONs, earthquake catalog, DAS coordinates, river network |
| `02_make_basemap.py` | Shaded-relief hillshade basemap with river network overlay |
| `03_plot_layers.py` | Sequential PNG map layers (one sensor type per slide) |
| `04_plot_combined.py` | Single combined "digital twin" figure with all layers |
| `05_bedload_gif.py` | Animated GIF of bedload transport proxy vs. river discharge |
| `06_html_interactive.py` | Standalone interactive HTML stepper |

---

## Setup — from scratch with pixi

[Pixi](https://pixi.sh) manages the full conda-forge environment, including
compiled geospatial libs (GDAL, GEOS, PROJ), ObsPy, and the local package.

```bash
# 1. Install pixi (once per machine)
curl -fsSL https://pixi.sh/install.sh | bash

# 2. Clone the repo
git clone https://github.com/UW-ESS/mt-rainier-smart-sensing.git
cd mt-rainier-smart-sensing

# 3. Create the environment and install the package
pixi install

# 4. Verify
pixi run python -c "import rainier_twin; print(rainier_twin.__version__)"
```

---

## Quick start

```bash
# Fetch all remote data (DEM, stations, catalogs) — run once
pixi run fetch-data

# Shaded-relief basemap + river network
pixi run basemap

# All nine sequential layer maps
pixi run plot-layers

# Combined digital-twin map (all layers at once)
pixi run plot-combined

# Interactive HTML stepper
pixi run html-map

# Or run the full pipeline (steps 1–4 + 6) in one command:
pixi run maps

# Bedload transport animation (heavy — downloads ~500 MB of waveforms)
pixi run bedload-gif
```

All outputs land in `outputs/`.

---

## Project structure

```
mt-rainier-smart-sensing/
├── pixi.toml                     ← environment + task definitions
├── pyproject.toml                ← PEP 517 package metadata
├── rainier_twin/                 ← installable Python package
│   ├── __init__.py
│   ├── config.py                 ← paths, bbox, colors, layer order
│   ├── dem.py                    ← DEM fetching + hillshade
│   ├── plotting.py               ← matplotlib styling & per-layer helpers
│   └── stations.py               ← station loaders (GeoJSON + CSV)
├── scripts/
│   ├── 01_fetch_data.py
│   ├── 02_make_basemap.py
│   ├── 03_plot_layers.py
│   ├── 04_plot_combined.py
│   ├── 05_bedload_gif.py
│   └── 06_html_interactive.py
├── surface_events_enveloc_located_2025.csv   ← shipped with the repo
├── mt_rainier_multi_sensor_digital_twin.html ← HTML template (committed)
├── data/                         ← created by 01_fetch_data.py (gitignored)
│   ├── dem/
│   ├── stations/
│   ├── das/
│   ├── rivers/
│   └── bedload/
└── outputs/                      ← all figures + HTML (gitignored)
```

### Configuration

All shared parameters (bounding box, colors, data paths, layer definitions,
bedload window settings) live in `rainier_twin/config.py`. Edit that single
file to change the study area or styling.

---

## Data sources

| Data | Source |
|------|--------|
| Seismic / infrasound / precip / streamflow stations | [gaia-hazlab/catalog](https://github.com/gaia-hazlab/catalog) |
| DAS cable coordinates | [velgueta/VElgueta-2025](https://github.com/velgueta/VElgueta-2025) |
| Bedload transport pipeline | [gaia-hazlab/seis-hydro-2-sed](https://github.com/gaia-hazlab/seis-hydro-2-sed) |
| DEM | USGS 3DEP 1/3 arc-second via `py3dep` |
| River network | NHDPlus HR via `pynhd` |
| Earthquake catalog | Pre-built GeoJSON from catalog repo |
| Surface events | `surface_events_enveloc_located_2025.csv` (shipped) |

---

## Attribution

CRESST · Denolle Group · University of Washington ESS
