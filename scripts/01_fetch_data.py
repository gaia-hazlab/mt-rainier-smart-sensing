#!/usr/bin/env python3
"""
scripts/01_fetch_data.py — Download all data needed for the map suite.

- USGS 3DEP DEM (via py3dep)
- Station GeoJSONs (clone gaia-hazlab/catalog)
- DAS channel coordinates (clone velgueta/VElgueta-2025)
- NHDPlus HR river network (via pynhd)

Run once; everything is cached in data/.
"""
import subprocess
import shutil
from pathlib import Path

from rainier_sensing.config import (
    BBOX, DATA_DIR, DEM_DIR, STATION_DIR, CATALOG_DIR,
    DAS_DIR, RIVER_DIR, DEM_FILE, CATALOG_REPO, DAS_REPO,
    DEM_RESOLUTION, DEM_CRS,
)


def clone_or_pull(repo_url: str, target_dir: Path) -> Path:
    """Clone a git repo (shallow) or skip if it already exists."""
    if target_dir.exists() and (target_dir / ".git").exists():
        print(f"  Repo already exists: {target_dir}")
        return target_dir
    if target_dir.exists():
        shutil.rmtree(target_dir)
    print(f"  Cloning {repo_url} → {target_dir}")
    subprocess.run(
        ["git", "clone", "--depth", "1", repo_url, str(target_dir)],
        check=True, capture_output=True,
    )
    return target_dir


def fetch_dem():
    """Download the DEM via py3dep."""
    from rainier_sensing.dem import fetch_dem_py3dep
    fetch_dem_py3dep(
        bbox=BBOX,
        resolution=DEM_RESOLUTION,
        out_path=DEM_FILE,
        crs=DEM_CRS,
    )


def fetch_stations():
    """Clone the catalog repo for station GeoJSONs."""
    repo_dir = clone_or_pull(CATALOG_REPO, STATION_DIR / "catalog_repo")
    for gj in repo_dir.glob("*.geojson"):
        dest = STATION_DIR / gj.name
        if not dest.exists():
            shutil.copy2(gj, dest)
    print(f"  Station GeoJSONs copied to {STATION_DIR}")
    return repo_dir


def fetch_das():
    """Clone the DAS repo for fiber channel coordinates."""
    repo_dir = clone_or_pull(DAS_REPO, DAS_DIR / "velgueta_repo")
    text_dir = repo_dir / "text-file"
    for fname in [
        "Paradise2NisquallyEntrace_Channels.csv",
        "Ashford-Paradise.csv",
        "MtRainier_seis.txt",
    ]:
        src = text_dir / fname
        if src.exists():
            shutil.copy2(src, DAS_DIR / fname)
    print(f"  DAS data copied to {DAS_DIR}")
    return repo_dir


def fetch_rivers():
    """Download NHDPlus HR river network for the study area via pynhd."""
    import geopandas as gpd

    cache_file = RIVER_DIR / "nhd_flowlines.gpkg"
    if cache_file.exists():
        print(f"  Rivers already cached: {cache_file}")
        return gpd.read_file(cache_file)

    try:
        from pynhd import NHDPlusHR
        print("  Fetching NHDPlus HR flowlines ...")
        nhd = NHDPlusHR("flowline")
        gdf = nhd.bybox(BBOX)
        gdf.to_file(cache_file, driver="GPKG")
        print(f"  Saved {len(gdf)} flowlines → {cache_file}")
        return gdf
    except Exception as e:
        print(f"  pynhd NHDPlusHR failed ({e}), trying WaterData ...")

    try:
        from pynhd import WaterData
        wd = WaterData("nhdflowline_network")
        gdf = wd.bybox(BBOX)
        gdf.to_file(cache_file, driver="GPKG")
        print(f"  Saved {len(gdf)} flowlines → {cache_file}")
        return gdf
    except Exception as e2:
        print(f"  WaterData also failed ({e2}), trying NLDI ...")

    try:
        from pynhd import NLDI
        nldi = NLDI()
        gdf = nldi.navigate_byid(
            fsource="nwissite",
            fid="USGS-12082500",
            navigation="upstreamTributaries",
            source="flowlines",
            distance=150,
        )
        gdf.to_file(cache_file, driver="GPKG")
        print(f"  Saved {len(gdf)} flowlines → {cache_file}")
        return gdf
    except Exception as e3:
        print(f"  All NHD methods failed ({e3}). River overlay will be skipped.")
        print("  You can manually download NHD data from https://apps.nationalmap.gov/downloader/")
        return None


def main():
    print("=" * 60)
    print("01_fetch_data.py — Downloading all data")
    print("=" * 60)

    print("\n[1/4] DEM (USGS 3DEP) ...")
    try:
        fetch_dem()
    except Exception as e:
        print(f"  ⚠ DEM download failed: {e}")
        print("  Install py3dep: pixi add py3dep")
        print("  Or manually download from https://apps.nationalmap.gov/downloader/")

    print("\n[2/4] Station GeoJSONs (gaia-hazlab/catalog) ...")
    fetch_stations()

    print("\n[3/4] DAS cable coordinates (VElgueta-2025) ...")
    fetch_das()

    print("\n[4/4] River network (NHDPlus HR) ...")
    fetch_rivers()

    print("\n✓ Data fetch complete.")
    print(f"  DEM:      {DEM_FILE}")
    print(f"  Stations: {STATION_DIR}")
    print(f"  DAS:      {DAS_DIR}")
    print(f"  Rivers:   {RIVER_DIR}")


if __name__ == "__main__":
    main()
