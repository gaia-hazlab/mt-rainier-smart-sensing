"""
utils/dem.py — Download USGS 3DEP DEM and compute shaded relief.

Two strategies, in order of preference:
  1. py3dep (wraps USGS 3D Elevation Program — best quality, 10 m)
  2. SRTM fallback via elevation package or rasterio with SRTM tiles

The hillshade is computed with matplotlib.colors.LightSource so the
entire pipeline stays within the scientific-Python stack.
"""
from __future__ import annotations

import numpy as np
from pathlib import Path


def fetch_dem_py3dep(
    bbox: tuple[float, float, float, float],
    resolution: int = 10,
    out_path: Path | str = "dem.tif",
    crs: str = "EPSG:4326",
) -> Path:
    """Download DEM from USGS 3DEP via py3dep.

    Parameters
    ----------
    bbox : (west, south, east, north) in WGS 84
    resolution : target resolution in meters (10 for 1/3 arc-sec)
    out_path : where to save the GeoTIFF
    crs : output CRS

    Returns
    -------
    Path to the saved GeoTIFF.
    """
    import py3dep

    out_path = Path(out_path)
    if out_path.exists():
        print(f"  DEM already cached: {out_path}")
        return out_path

    print(f"  Fetching 3DEP DEM at {resolution} m for bbox={bbox} ...")
    dem = py3dep.get_dem(bbox, resolution=resolution, crs=crs)
    dem.rio.to_raster(str(out_path))
    print(f"  Saved DEM → {out_path}  ({out_path.stat().st_size / 1e6:.1f} MB)")
    return out_path


def fetch_dem_srtm(
    bbox: tuple[float, float, float, float],
    out_path: Path | str = "dem.tif",
) -> Path:
    """Fallback: download SRTM 1-arc-sec via the `elevation` CLI wrapper.

    Requires the `elevation` package (pip install elevation).
    """
    import elevation

    out_path = Path(out_path)
    if out_path.exists():
        print(f"  DEM already cached: {out_path}")
        return out_path

    west, south, east, north = bbox
    bounds = (west, south, east, north)
    print(f"  Fetching SRTM DEM for bounds={bounds} ...")
    elevation.clip(bounds=bounds, output=str(out_path))
    print(f"  Saved DEM → {out_path}")
    return out_path


def load_dem(path: Path | str):
    """Load a GeoTIFF DEM and return (data, transform, crs).

    Returns
    -------
    data : 2D numpy array (elevation in meters)
    transform : affine.Affine
    crs : rasterio CRS
    extent : (left, right, bottom, top) for matplotlib imshow
    """
    import rasterio

    path = Path(path)
    with rasterio.open(path) as src:
        data = src.read(1).astype(np.float32)
        transform = src.transform
        crs = src.crs
        left   = transform[2]
        top    = transform[5]
        right  = left + transform[0] * src.width
        bottom = top  + transform[4] * src.height
        extent = (left, right, bottom, top)

    # Mask nodata
    data[data < -1000] = np.nan
    return data, transform, crs, extent


def compute_hillshade(
    elevation: np.ndarray,
    azimuth: float = 315,
    altitude: float = 45,
    vert_exag: float = 2.0,
) -> np.ndarray:
    """Compute analytical hillshade using matplotlib LightSource.

    Parameters
    ----------
    elevation : 2D array of elevations
    azimuth   : sun azimuth in degrees (315 = NW, classic cartographic light)
    altitude  : sun altitude in degrees above horizon
    vert_exag : vertical exaggeration factor

    Returns
    -------
    2D float32 array in [0, 1] — 0 = shadow, 1 = fully lit.
    """
    from matplotlib.colors import LightSource

    ls = LightSource(azdeg=azimuth, altdeg=altitude)
    hs = ls.hillshade(elevation, vert_exag=vert_exag)
    return hs.astype(np.float32)


def make_shaded_relief(
    elevation: np.ndarray,
    azimuth: float = 315,
    altitude: float = 45,
    vert_exag: float = 2.0,
    cmap_name: str = "gray",
    blend_mode: str = "overlay",
) -> np.ndarray:
    """Produce an RGBA shaded-relief image ready for imshow.

    Blends hillshade with a grayscale color-mapped elevation.
    """
    from matplotlib.colors import LightSource
    import matplotlib.pyplot as plt

    ls = LightSource(azdeg=azimuth, altdeg=altitude)
    cmap = plt.get_cmap(cmap_name)

    # Normalize elevation to [0, 1]
    vmin = np.nanmin(elevation)
    vmax = np.nanmax(elevation)
    normed = (elevation - vmin) / (vmax - vmin + 1e-10)
    normed = np.nan_to_num(normed, nan=0.0)

    rgb = ls.shade(
        elevation,
        cmap=cmap,
        vert_exag=vert_exag,
        blend_mode=blend_mode,
        vmin=vmin,
        vmax=vmax,
    )
    return rgb
