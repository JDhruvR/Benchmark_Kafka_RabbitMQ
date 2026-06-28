"""
analysis/utils/parse_omb.py
Parses raw OMB JSON output files into clean Python dicts/DataFrames.

OMB writes one JSON file per run. The relevant fields are:
  publishRate        — list of per-interval publish rates (msg/s)
  consumeRate        — list of per-interval consume rates (msg/s)
  publishLatency*    — dicts with keys: p50, p75, p95, p99, p999, p9999, avg, max
  endToEndLatency*   — same structure as publishLatency
  aggregatedPublishLatencyAvg, aggregatedEndToEnd* — final aggregated values

Usage:
    from utils.parse_omb import load_result, load_results_dir

    result = load_result("results/raw/spsc_throughput_kafka_1kb_20240101.json")
    df = load_results_dir("results/raw/", prefix="spsc_throughput")
"""

import json
import re
from pathlib import Path
from typing import Optional
import pandas as pd


# ---------------------------------------------------------------------------
# Single-file loader
# ---------------------------------------------------------------------------

def load_result(path: str | Path) -> dict:
    """Load one OMB JSON result file and return a normalised dict."""
    path = Path(path)
    with open(path) as f:
        raw = json.load(f)

    # OMB JSON can have results nested under a list or directly as a dict
    if isinstance(raw, list):
        data = raw[0]
    else:
        data = raw

    name = path.stem  # filename without extension used as experiment label

    # Pull per-interval series (may be absent in older OMB versions)
    publish_rates  = data.get("publishRate", [])
    consume_rates  = data.get("consumeRate", [])

    # Aggregate throughput
    avg_pub_rate = _safe_mean(publish_rates)   # msg/s
    max_pub_rate = max(publish_rates) if publish_rates else None

    # Message size is embedded in the workload section when present
    workload_val = data.get("workload")
    if isinstance(workload_val, dict):
        workload_size = workload_val.get("messageSize")
    else:
        workload_size = None

    msg_size_bytes = (
        workload_size
        or data.get("messageSize")
        or _infer_msg_size_from_name(name)
    )

    # MBps = msg/s × bytes / 1_048_576
    avg_mbps = (avg_pub_rate * msg_size_bytes / 1_048_576) if (avg_pub_rate and msg_size_bytes) else None
    max_mbps = (max_pub_rate * msg_size_bytes / 1_048_576) if (max_pub_rate and msg_size_bytes) else None

    # End-to-end latency percentiles (ms) — aggregated values
    lat = _extract_latency(data, "aggregatedEndToEndLatency")

    # Also grab publish latency for comparison
    pub_lat = _extract_latency(data, "aggregatedPublishLatency")

    # Per-interval latency series for stability analysis
    e2e_series = _extract_latency_series(data, "endToEndLatency")

    return {
        "name":            name,
        "path":            str(path),
        # Throughput
        "avg_pub_rate":    avg_pub_rate,
        "max_pub_rate":    max_pub_rate,
        "avg_mbps":        avg_mbps,
        "max_mbps":        max_mbps,
        "publish_rates":   publish_rates,
        "consume_rates":   consume_rates,
        # Message metadata
        "msg_size_bytes":  msg_size_bytes,
        # End-to-end latency (ms)
        "lat_p50":         lat.get("p50"),
        "lat_p75":         lat.get("p75"),
        "lat_p95":         lat.get("p95"),
        "lat_p99":         lat.get("p99"),
        "lat_p999":        lat.get("p999"),
        "lat_p9999":       lat.get("p9999"),
        "lat_avg":         lat.get("avg"),
        "lat_max":         lat.get("max"),
        # Publish latency (ms) — useful for perf root-cause
        "pub_lat_p50":     pub_lat.get("p50"),
        "pub_lat_p99":     pub_lat.get("p99"),
        # Latency stability series
        "e2e_lat_series":  e2e_series,
        # Raw data for anything else
        "_raw":            data,
    }


# ---------------------------------------------------------------------------
# Multi-file loader
# ---------------------------------------------------------------------------

def load_results_dir(
    directory: str | Path,
    prefix: str = "",
    broker: Optional[str] = None,
) -> pd.DataFrame:
    """
    Load all JSON result files from a directory into a DataFrame.

    Parameters
    ----------
    directory : path to results/raw/
    prefix    : only load files whose stem starts with this string
    broker    : filter to a specific broker name (inferred from filename)
    """
    directory = Path(directory)
    files = sorted(directory.glob("*.json"))

    if prefix:
        files = [f for f in files if f.stem.startswith(prefix)]

    records = []
    for f in files:
        try:
            rec = load_result(f)
            rec["broker"]     = _infer_broker(f.stem)
            rec["experiment"] = _infer_experiment(f.stem)
            rec["msg_label"]  = _infer_size_label(f.stem)
            records.append(rec)
        except Exception as e:
            print(f"[WARN] Could not parse {f.name}: {e}")

    df = pd.DataFrame(records)

    if broker and not df.empty:
        df = df[df["broker"] == broker]

    return df


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _safe_mean(values: list) -> Optional[float]:
    return sum(values) / len(values) if values else None


def _extract_latency(data: dict, key: str) -> dict:
    """Extract latency dict under `key`, converting µs → ms where needed."""
    raw = data.get(key, {})
    if not raw:
        # Fallback to flat keys if nested dict is empty
        raw = {}
        for pct in ["50pct", "75pct", "95pct", "99pct", "999pct", "9999pct", "Avg", "Max"]:
            flat_key = f"{key}{pct}"
            if flat_key in data:
                # Map "50pct" -> "p50", "Avg" -> "avg"
                k = f"p{pct.replace('pct', '')}" if "pct" in pct else pct.lower()
                raw[k] = data[flat_key]

    if not raw:
        return {}
    # OMB stores latency in microseconds in some versions, milliseconds in others.
    # Heuristic: if p50 > 100_000 it's probably microseconds.
    scale = 1000.0 if (raw.get("p50", 0) or 0) > 100_000 else 1.0
    return {k: v / scale for k, v in raw.items() if isinstance(v, (int, float))}


def _extract_latency_series(data: dict, key: str) -> list[dict]:
    """Pull the per-interval latency list (for stability over time charts)."""
    series = data.get(key, [])
    result = []
    for entry in series:
        lat = _extract_latency(entry, "quantiles") if "quantiles" in entry else entry
        result.append(lat)
    return result


def _infer_broker(stem: str) -> str:
    for b in ("kafka", "rabbitmq"):
        if b in stem.lower():
            return b
    return "unknown"


def _infer_experiment(stem: str) -> str:
    for exp in ("spsc_throughput", "spsc_latency", "mpmc", "core_scaling"):
        if stem.startswith(exp):
            return exp
    return stem


_SIZE_MAP = {
    "10b": 10, "100b": 100, "1kb": 1024, "10kb": 10240,
    "50kb": 51200, "100kb": 102400,
}

def _infer_size_label(stem: str) -> Optional[str]:
    for label in _SIZE_MAP:
        if label in stem.lower():
            return label
    return None


def _infer_msg_size_from_name(stem: str) -> Optional[int]:
    label = _infer_size_label(stem)
    return _SIZE_MAP.get(label) if label else None
