"""
rainier_sensing/config.py — Shared configuration for the Mt. Rainier Smart Sensing project.

Edit this file to change the study area, color scheme, or data paths.
All paths are resolved relative to the project root (the parent of this package).
"""
from pathlib import Path

# ── Directories ──────────────────────────────────────────────────────────────
ROOT        = Path(__file__).resolve().parent.parent
DATA_DIR    = ROOT / "data"
DEM_DIR     = DATA_DIR / "dem"
STATION_DIR = DATA_DIR / "stations"
CATALOG_DIR = DATA_DIR / "catalogs"
DAS_DIR     = DATA_DIR / "das"
RIVER_DIR   = DATA_DIR / "rivers"
OUTPUT_DIR  = ROOT / "outputs"

for d in [DATA_DIR, DEM_DIR, STATION_DIR, CATALOG_DIR, DAS_DIR, RIVER_DIR, OUTPUT_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# ── Study area ───────────────────────────────────────────────────────────────
# WGS 84 bounding box  (west, south, east, north)
BBOX = (-122.30, 46.50, -121.40, 47.15)
LON_MIN, LAT_MIN, LON_MAX, LAT_MAX = BBOX

# Mt. Rainier summit
SUMMIT_LAT, SUMMIT_LON = 46.8523, -121.7603
SUMMIT_ELEV_M = 4392

# ── DEM ──────────────────────────────────────────────────────────────────────
DEM_RESOLUTION = 10          # meters — 3DEP 1/3 arc-sec ≈ 10 m
DEM_CRS        = "EPSG:4326" # geographic for easy overlay
DEM_FILE       = DEM_DIR / "rainier_dem.tif"
HILLSHADE_FILE = DEM_DIR / "rainier_hillshade.tif"

# ── GitHub repos (data sources) ──────────────────────────────────────────────
CATALOG_REPO = "https://github.com/gaia-hazlab/catalog.git"
DAS_REPO     = "https://github.com/velgueta/VElgueta-2025.git"
HYDRO_REPO   = "https://github.com/gaia-hazlab/seis-hydro-2-sed.git"

# Metadata CSV for station↔gage pairs (bedload transport)
GAIA_GAGE_CSV_URL = (
    "https://raw.githubusercontent.com/gaia-hazlab/gaia-data-downloaders/"
    "main/stations_by_basin_with_gages.csv"
)

# ── Surface event CSV (user-provided) ────────────────────────────────────────
SURFACE_EVENT_CSV = ROOT / "surface_events_enveloc_located_2025.csv"

# ── Map styling ──────────────────────────────────────────────────────────────
DPI = 300
FIG_WIDTH_IN = 10     # inches — yields 3000 px at 300 DPI

# Color palette — sensors are triangles, events/hazards are circles
# Sensors: distinct hues across the perceptual spectrum
# Events:  warm red/orange to pop against blue-green sensor palette
COLORS = {
    "seismic":      "#1E88E5",   # blue triangles — broadband
    "nodal":        "#64B5F6",   # light-blue triangles — nodal array (smaller)
    "infrasound":   "#8E24AA",   # purple triangles
    "das":          "#22D68A",   # green fiber line
    "precip":       "#43A047",   # forest-green triangles
    "snotel":       "#26C6DA",   # cyan triangles (snow/ice)
    "streamflow":   "#00897B",   # teal triangles (river)
    "earthquake":   "#E53935",   # red circles — hazard
    "surface":      "#FB8C00",   # amber-orange circles — hazard
    "tiltmeter":    "#D4A017",   # gold triangles — Paros tiltmeter (Longmire)
    "river":        "#5B9BD5",   # muted blue for river lines
    "summit":       "#FFFFFF",   # white label
    "background":   "#1A1A1A",   # dark basemap bg
    "hillshade_lo": "#1E1E1C",   # shadow
    "hillshade_hi": "#4A4A46",   # lit slope
}

# Symbol sizes (matplotlib marker sizes or linewidths)
SIZES = {
    "seismic_marker":     50,
    "nodal_marker":       15,
    "infrasound_marker":  55,
    "precip_marker":      30,
    "snotel_marker":      45,
    "streamflow_marker":  55,
    "das_linewidth":      2.5,
    "das_road_linewidth": 1.0,
    "river_linewidth":    0.6,
    "eq_scale":           15,      # multiplied by magnitude
    "surface_marker":     18,
    "tiltmeter_marker":   80,
}

# ── Layer definitions (for sequential slides) ────────────────────────────────
LAYER_ORDER = [
    {
        "id":    "basemap",
        "title": "The sleeping giant",
        "desc":  "Mt. Rainier — the most dangerous volcano in the Cascades",
        "layers": [],
    },
    {
        "id":    "seismic",
        "title": "Listening to the ground",
        "desc":  "50 seismometers from PNSN + CVO",
        "layers": ["seismic", "nodal"],
    },
    {
        "id":    "infrasound",
        "title": "Hearing the atmosphere",
        "desc":  "21 infrasound sensors for pressure-wave detection",
        "layers": ["seismic", "nodal", "infrasound"],
    },
    {
        "id":    "das",
        "title": "A fiber optic nervous system",
        "desc":  "22 km DAS cable → 4,494 virtual sensors",
        "layers": ["seismic", "nodal", "infrasound", "das"],
    },
    {
        "id":    "weather",
        "title": "Weather and snowpack",
        "desc":  "15 precip gauges + 8 SNOTEL stations",
        "layers": ["seismic", "nodal", "infrasound", "das", "precip", "snotel"],
    },
    {
        "id":    "rivers",
        "title": "The river pulse",
        "desc":  "9 USGS stream gages + NHD river network",
        "layers": ["seismic", "nodal", "infrasound", "das", "precip", "snotel", "streamflow"],
    },
    {
        "id":    "tiltmeter",
        "title": "Measuring ground deformation",
        "desc":  "Paros borehole tiltmeter — Longmire, Mt. Rainier National Park",
        "layers": ["seismic", "nodal", "tiltmeter"],
    },
    {
        "id":    "earthquakes",
        "title": "What we detect — earthquakes",
        "desc":  "1,939 earthquakes in 2025 (mag −0.7 to 2.8)",
        "layers": ["seismic", "nodal", "earthquake"],
    },
    {
        "id":    "surface_events",
        "title": "What we discover — surface hazards",
        "desc":  "601 ML-detected rockfalls, avalanches, lahars",
        "layers": ["seismic", "nodal", "surface"],
    },
    {
        "id":    "all",
        "title": "Mt. Rainier smart sensing",
        "desc":  "8 sensor types · 2,540+ detections · 4,500+ sensing channels",
        "layers": ["seismic", "nodal", "infrasound", "das", "precip", "snotel",
                   "streamflow", "earthquake", "surface", "tiltmeter"],
    },
]

# ── Bedload transport (GIF) ──────────────────────────────────────────────────
BEDLOAD_START          = "2025-12-01"
BEDLOAD_END            = "2025-12-24"
BEDLOAD_STATION        = "CC.PR01"          # focus station
BEDLOAD_NETWORK_FILTER = ["CC"]
BEDLOAD_BANDS          = [(5, 15), (10, 25), (15, 35)]  # Hz bands to sweep
BEDLOAD_WIN_S          = 600                             # 10-min proxy windows
BEDLOAD_STEP_S         = 600
BEDLOAD_GIF_FPS        = 8
