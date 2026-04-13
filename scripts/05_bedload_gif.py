#!/usr/bin/env python3
"""
scripts/05_bedload_gif.py — Animated GIF of bedload transport proxy vs. discharge.

Pipeline:
  1. Download station↔gage metadata
  2. Fetch USGS discharge time series
  3. Download seismic waveforms via ObsPy / IRIS
  4. Compute band-power proxy (10–25 Hz sediment-transport band)
  5. Animate as a progressive time-series reveal GIF

⚠ Requires internet access for waveform downloads (~500 MB for 24 days).
  Uses caching, so subsequent runs are fast.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime
from zoneinfo import ZoneInfo

from rainier_sensing.config import (
    OUTPUT_DIR, DATA_DIR,
    BEDLOAD_START, BEDLOAD_END,
    BEDLOAD_STATION, BEDLOAD_WIN_S, BEDLOAD_STEP_S, BEDLOAD_GIF_FPS,
    GAIA_GAGE_CSV_URL, COLORS,
)

BEDLOAD_DATA_DIR = DATA_DIR / "bedload"
BEDLOAD_DATA_DIR.mkdir(parents=True, exist_ok=True)


def load_gage_pairs():
    """Load station↔gage metadata from the GAIA CSV."""
    import requests
    cache = BEDLOAD_DATA_DIR / "stations_by_basin_with_gages.csv"
    if cache.exists():
        return pd.read_csv(cache)
    print("  Downloading station-gage metadata ...")
    r = requests.get(GAIA_GAGE_CSV_URL, timeout=30)
    r.raise_for_status()
    cache.write_bytes(r.content)
    return pd.read_csv(cache)


def fetch_discharge(gage_id: str, start: str, end: str) -> pd.DataFrame:
    """Fetch USGS NWIS instantaneous discharge for a gage."""
    import requests
    cache = BEDLOAD_DATA_DIR / f"usgs_iv_{gage_id}_{start}_{end}.csv"
    if cache.exists():
        df = pd.read_csv(cache, parse_dates=["time_utc"], index_col="time_utc")
        df.index = pd.to_datetime(df.index, utc=True)
        return df

    print(f"  Fetching USGS discharge for gage {gage_id} ...")
    url = "https://waterservices.usgs.gov/nwis/iv/"
    params = {
        "format": "json",
        "sites": gage_id,
        "startDT": start,
        "endDT": end,
        "parameterCd": "00060,00065",
        "siteStatus": "all",
    }
    r = requests.get(url, params=params, timeout=60)
    r.raise_for_status()
    js = r.json()

    series_list = js.get("value", {}).get("timeSeries", [])
    out = None
    for ts in series_list:
        var_code = (ts.get("variable", {}).get("variableCode") or [{}])[0].get("value")
        values = (ts.get("values") or [{}])[0].get("value", [])
        if not values:
            continue
        times = pd.to_datetime([v["dateTime"] for v in values], utc=True, errors="coerce")
        vals = pd.to_numeric([v["value"] for v in values], errors="coerce")
        col = "discharge_cfs" if var_code == "00060" else f"param_{var_code}"
        s = pd.Series(vals.values, index=pd.DatetimeIndex(times, name="time_utc"), name=col)
        df1 = s.to_frame()
        out = df1 if out is None else out.join(df1, how="outer")

    if out is None or out.empty:
        raise RuntimeError(f"No discharge data for gage {gage_id}")

    out = out.sort_index()
    out["site"] = gage_id
    out.to_csv(cache)
    return out


def compute_seismic_proxy(net: str, sta: str, start: str, end: str,
                          fmin=10.0, fmax=25.0) -> pd.Series:
    """Compute band-power seismic proxy by downloading waveforms day-by-day."""
    from obspy import UTCDateTime
    from obspy.clients.fdsn import Client
    from scipy.signal import welch

    client = Client("IRIS", timeout=120)
    t0 = UTCDateTime(start)
    t1 = UTCDateTime(end)

    cache_dir = BEDLOAD_DATA_DIR / "mseed"
    cache_dir.mkdir(exist_ok=True)

    all_times, all_vals = [], []

    current = t0
    while current < t1:
        day_end = min(current + 86400, t1)
        day_str = f"{current.year:04d}{current.month:02d}{current.day:02d}"
        cache_file = cache_dir / f"{net}.{sta}.{day_str}.mseed"

        st = None
        if cache_file.exists() and cache_file.stat().st_size > 0:
            from obspy import read
            try:
                st = read(str(cache_file))
                print(f"    Cached: {cache_file.name}")
            except Exception:
                st = None

        if st is None:
            try:
                print(f"    Downloading {net}.{sta} {day_str} ...")
                st = client.get_waveforms(
                    net, sta, "*", "HH?,EH?,BH?",
                    current - BEDLOAD_WIN_S, day_end + BEDLOAD_WIN_S,
                    attach_response=True,
                )
                st.write(str(cache_file), format="MSEED")
            except Exception as e:
                print(f"    ⚠ Failed: {e}")
                current = day_end
                continue

        try:
            st.merge(method=1, fill_value="interpolate")
            tr = None
            for t in st:
                if t.stats.channel.endswith("Z"):
                    tr = t
                    break
            if tr is None:
                tr = st[0]

            tr = tr.copy()
            tr.detrend("demean")
            tr.taper(0.01)
            try:
                tr.remove_response(
                    output="VEL",
                    pre_filt=[0.5 * fmin, 0.8 * fmin, 1.2 * fmax, 1.5 * fmax],
                )
            except Exception:
                pass

            sr = tr.stats.sampling_rate
            x = tr.data.astype("float64")
            win = int(BEDLOAD_WIN_S * sr)
            step = int(BEDLOAD_STEP_S * sr)
            t_start = tr.stats.starttime.timestamp

            for i in range(0, len(x) - win + 1, step):
                seg = x[i : i + win]
                nperseg = min(win, int(10 * sr))
                f, pxx = welch(seg, fs=sr, nperseg=nperseg, detrend="constant", scaling="density")
                mask = (f >= fmin) & (f <= min(fmax, 0.99 * 0.5 * sr))
                if mask.any():
                    power = float(np.trapz(pxx[mask], f[mask]))
                    t_mid = t_start + (i + win / 2) / sr
                    all_times.append(pd.Timestamp(t_mid, unit="s", tz="UTC"))
                    all_vals.append(power)
        except Exception as e:
            print(f"    ⚠ Processing error: {e}")

        current = day_end

    if not all_vals:
        raise RuntimeError(f"No proxy data computed for {net}.{sta}")

    proxy = pd.Series(all_vals, index=pd.DatetimeIndex(all_times, name="time_utc"))
    proxy = proxy[~proxy.index.duplicated(keep="first")].sort_index()
    return proxy


def make_gif(proxy: pd.Series, discharge: pd.DataFrame, station_name: str):
    """Create an animated GIF showing proxy and discharge building over time."""
    import imageio.v3 as iio

    q = discharge["discharge_cfs"].dropna() if "discharge_cfs" in discharge.columns else None

    pst = ZoneInfo("America/Los_Angeles")
    proxy_pst = proxy.copy()
    proxy_pst.index = proxy_pst.index.tz_convert(pst)

    if q is not None:
        q_pst = q.copy()
        q_pst.index = q_pst.index.tz_convert(pst)

    total_hours = (proxy_pst.index[-1] - proxy_pst.index[0]).total_seconds() / 3600
    n_frames = min(120, max(30, int(total_hours / 4)))
    frame_times = pd.date_range(proxy_pst.index[0], proxy_pst.index[-1], periods=n_frames)

    frames = []
    frame_dir = BEDLOAD_DATA_DIR / "gif_frames"
    frame_dir.mkdir(exist_ok=True)

    print(f"  Rendering {n_frames} frames ...")
    for fi, ft in enumerate(frame_times):
        fig, ax1 = plt.subplots(figsize=(10, 3.5), dpi=150)
        fig.patch.set_facecolor("#1A1A1A")
        ax1.set_facecolor("#1A1A1A")

        mask = proxy_pst.index <= ft
        ax1.fill_between(proxy_pst.index[mask], 0, proxy_pst.values[mask],
                         color=COLORS["seismic"], alpha=0.4, linewidth=0)
        ax1.plot(proxy_pst.index[mask], proxy_pst.values[mask],
                 color=COLORS["seismic"], linewidth=0.8, label="Seismic proxy (10–25 Hz)")
        ax1.set_xlim(proxy_pst.index[0], proxy_pst.index[-1])
        ax1.set_ylim(0, proxy_pst.quantile(0.99) * 1.3)
        ax1.set_ylabel("Seismic power", color=COLORS["seismic"], fontsize=9)
        ax1.tick_params(axis="y", colors=COLORS["seismic"], labelsize=8)
        ax1.tick_params(axis="x", colors="#888883", labelsize=8)
        ax1.xaxis.set_major_formatter(mdates.DateFormatter("%b %d", tz=pst))
        ax1.xaxis.set_major_locator(mdates.DayLocator(interval=3, tz=pst))

        if q is not None:
            ax2 = ax1.twinx()
            mask_q = q_pst.index <= ft
            ax2.plot(q_pst.index[mask_q], q_pst.values[mask_q],
                     color=COLORS["streamflow"], linewidth=1.0, linestyle="--",
                     label="Discharge (cfs)")
            ax2.set_ylim(0, q_pst.quantile(0.99) * 1.3)
            ax2.set_ylabel("Discharge (cfs)", color=COLORS["streamflow"], fontsize=9)
            ax2.tick_params(axis="y", colors=COLORS["streamflow"], labelsize=8)
            ax2.spines["right"].set_color(COLORS["streamflow"])
            ax2.spines["right"].set_alpha(0.3)

        ax1.axvline(ft, color="white", linewidth=0.5, alpha=0.4, linestyle=":")
        date_str = ft.strftime("%b %d %H:%M PST")
        ax1.set_title(
            f"{station_name} — Bedload transport proxy    {date_str}",
            fontsize=11, fontweight="medium", color="white", pad=8,
        )
        for spine in ax1.spines.values():
            spine.set_color("#444444")
            spine.set_alpha(0.3)

        fig.tight_layout()
        frame_path = frame_dir / f"frame_{fi:04d}.png"
        fig.savefig(frame_path, dpi=150, bbox_inches="tight", pad_inches=0.1)
        plt.close(fig)
        frames.append(iio.imread(frame_path))

        if (fi + 1) % 20 == 0:
            print(f"    Frame {fi+1}/{n_frames}")

    gif_path = OUTPUT_DIR / f"bedload_transport_{station_name.replace('.','_')}.gif"
    iio.imwrite(gif_path, frames, duration=int(1000 / BEDLOAD_GIF_FPS), loop=0)
    print(f"  ✓ Saved GIF → {gif_path}  ({gif_path.stat().st_size / 1e6:.1f} MB)")

    import shutil
    static_path = OUTPUT_DIR / f"bedload_transport_{station_name.replace('.','_')}_final.png"
    shutil.copy2(frame_dir / f"frame_{len(frames)-1:04d}.png", static_path)
    print(f"  ✓ Saved static → {static_path}")


def main():
    print("=" * 60)
    print("05_bedload_gif.py — Bedload transport animation")
    print("=" * 60)

    net, sta = BEDLOAD_STATION.split(".")
    print(f"\n  Station: {net}.{sta}")
    print(f"  Window:  {BEDLOAD_START} → {BEDLOAD_END}")

    pairs = load_gage_pairs()
    pairs["seis_key"] = pairs["network"].str.strip() + "." + pairs["station"].str.strip()
    row = pairs[pairs["seis_key"] == BEDLOAD_STATION]

    if row.empty:
        print(f"  ⚠ No gage pairing found for {BEDLOAD_STATION}")
        print(f"  Available keys: {sorted(pairs['seis_key'].unique()[:20])}")
        sys.exit(1)

    gage_id = str(row.iloc[0]["gage_id"]).strip()
    print(f"  Paired USGS gage: {gage_id}")

    discharge = fetch_discharge(gage_id, BEDLOAD_START, BEDLOAD_END)
    print(f"  Discharge records: {len(discharge)}")

    print(f"\n  Computing seismic proxy (10–25 Hz band power) ...")
    proxy = compute_seismic_proxy(net, sta, BEDLOAD_START, BEDLOAD_END,
                                  fmin=10.0, fmax=25.0)
    print(f"  Proxy samples: {len(proxy)}")
    proxy.to_csv(BEDLOAD_DATA_DIR / f"proxy_{net}_{sta}.csv")

    print(f"\n  Generating animation ...")
    make_gif(proxy, discharge, BEDLOAD_STATION)

    print("\n✓ Done!")


if __name__ == "__main__":
    main()
