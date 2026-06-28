#!/usr/bin/env python3
"""
plot_resources.py — Generate CPU and memory utilization plots from monitor JSON files.

Produces four plots:
  1. cpu_vs_load.png          — Mean CPU % per broker per load level (bar chart)
  2. memory_vs_load.png       — Mean RSS MB per broker per load level (bar chart)
  3. cpu_timeseries.png       — CPU % over time for each load (line, one panel per broker)
  4. resource_summary.png     — 2x2 summary: CPU mean, CPU max, RSS mean, RSS max

Usage:
    python plot_resources.py --results-dir ./resource_results --output-dir ./plots

Expected directory structure (produced by run_with_monitor.sh):
    resource_results/
        kafka/
            1MBps_resources.json
            3MBps_resources.json
            ...
        rabbitmq/
            1MBps_resources.json
            ...
"""

import argparse
import json
import os
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np

# ── Style ──────────────────────────────────────────────────────────────────────
KAFKA_COLOR   = "#e05c5c"
RABBIT_COLOR  = "#f0b429"
LOAD_LABELS   = ["1 MBps", "3 MBps", "6 MBps", "10 MBps", "15 MBps"]
LOAD_KEYS     = ["1MBps", "3MBps", "6MBps", "10MBps", "15MBps"]

plt.rcParams.update({
    "font.family": "sans-serif",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "grid.linestyle": "--",
    "figure.dpi": 150,
})


def load_results(results_dir: Path) -> dict:
    """Load all JSON files. Returns nested dict: broker → label → data."""
    data = {}
    for broker in ["kafka", "rabbitmq"]:
        broker_dir = results_dir / broker
        if not broker_dir.exists():
            print(f"[warn] No directory found for {broker}: {broker_dir}")
            continue
        data[broker] = {}
        for key in LOAD_KEYS:
            fpath = broker_dir / f"{key}_resources.json"
            if not fpath.exists():
                print(f"[warn] Missing: {fpath}")
                continue
            with open(fpath) as f:
                data[broker][key] = json.load(f)
    return data


def extract_summary(data: dict, metric: str) -> dict:
    """Extract summary metric for each broker and load level."""
    out = {}
    for broker, loads in data.items():
        out[broker] = []
        for key in LOAD_KEYS:
            if key in loads:
                out[broker].append(loads[key]["summary"].get(metric, 0))
            else:
                out[broker].append(None)
    return out


def bar_chart(ax, values: dict, title: str, ylabel: str, colors: dict):
    x = np.arange(len(LOAD_LABELS))
    brokers = list(values.keys())
    width = 0.35
    offsets = [-width / 2, width / 2]

    for i, broker in enumerate(brokers):
        vals = [v if v is not None else 0 for v in values[broker]]
        bars = ax.bar(x + offsets[i], vals, width,
                      label=broker.capitalize() if broker == "kafka" else "RabbitMQ",
                      color=colors[broker], alpha=0.85, edgecolor="white")
        for bar, v in zip(bars, values[broker]):
            if v is not None and v > 0:
                ax.text(bar.get_x() + bar.get_width() / 2,
                        bar.get_height() + max(vals) * 0.01,
                        f"{v:.1f}", ha="center", va="bottom", fontsize=7)

    ax.set_xticks(x)
    ax.set_xticklabels(LOAD_LABELS)
    ax.set_xlabel("Load")
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontweight="bold")
    ax.legend(framealpha=0.7)


def plot_cpu_vs_load(data: dict, output_dir: Path):
    fig, ax = plt.subplots(figsize=(9, 5))
    values = extract_summary(data, "cpu_mean")
    colors = {"kafka": KAFKA_COLOR, "rabbitmq": RABBIT_COLOR}
    bar_chart(ax, values, "Mean CPU Usage vs Load", "CPU (%)", colors)
    fig.tight_layout()
    fig.savefig(output_dir / "cpu_vs_load.png", bbox_inches="tight")
    plt.close(fig)
    print("Saved: cpu_vs_load.png")


def plot_memory_vs_load(data: dict, output_dir: Path):
    fig, ax = plt.subplots(figsize=(9, 5))
    values = extract_summary(data, "rss_mean_mb")
    colors = {"kafka": KAFKA_COLOR, "rabbitmq": RABBIT_COLOR}
    bar_chart(ax, values, "Mean RSS Memory Usage vs Load", "Memory (MB)", colors)
    fig.tight_layout()
    fig.savefig(output_dir / "memory_vs_load.png", bbox_inches="tight")
    plt.close(fig)
    print("Saved: memory_vs_load.png")


def plot_cpu_timeseries(data: dict, output_dir: Path):
    brokers = list(data.keys())
    n_brokers = len(brokers)
    if n_brokers == 0:
        return

    fig, axes = plt.subplots(1, n_brokers, figsize=(7 * n_brokers, 5), sharey=True)
    if n_brokers == 1:
        axes = [axes]

    cmap = plt.cm.get_cmap("Reds", len(LOAD_KEYS) + 2)
    cmap_y = plt.cm.get_cmap("YlOrBr", len(LOAD_KEYS) + 2)

    for ax, broker in zip(axes, brokers):
        color_fn = cmap if broker == "kafka" else cmap_y
        for i, key in enumerate(LOAD_KEYS):
            if key not in data[broker]:
                continue
            samples = data[broker][key]["samples"]
            t = [s["elapsed_s"] for s in samples]
            cpu = [s["cpu_percent"] for s in samples]
            ax.plot(t, cpu, label=LOAD_LABELS[i],
                    color=color_fn(i + 2), linewidth=1.5, alpha=0.85)

        title = "Apache Kafka" if broker == "kafka" else "RabbitMQ"
        ax.set_title(title, fontweight="bold")
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("CPU (%)")
        ax.legend(fontsize=8, title="Load", title_fontsize=8)

    fig.suptitle("CPU Usage Over Time", fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout()
    fig.savefig(output_dir / "cpu_timeseries.png", bbox_inches="tight")
    plt.close(fig)
    print("Saved: cpu_timeseries.png")


def plot_summary_grid(data: dict, output_dir: Path):
    """2x2 grid: CPU mean, CPU max, RSS mean, RSS max."""
    metrics = [
        ("cpu_mean",    "Mean CPU (%)",    "CPU mean"),
        ("cpu_max",     "Peak CPU (%)",    "CPU peak"),
        ("rss_mean_mb", "Mean RSS (MB)",   "RSS mean"),
        ("rss_max_mb",  "Peak RSS (MB)",   "RSS peak"),
    ]
    colors = {"kafka": KAFKA_COLOR, "rabbitmq": RABBIT_COLOR}

    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle("Resource Utilization: Kafka vs RabbitMQ", fontsize=14, fontweight="bold")

    for ax, (metric, ylabel, title) in zip(axes.flat, metrics):
        values = extract_summary(data, metric)
        bar_chart(ax, values, title, ylabel, colors)

    fig.tight_layout()
    fig.savefig(output_dir / "resource_summary.png", bbox_inches="tight")
    plt.close(fig)
    print("Saved: resource_summary.png")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results-dir", default="./resource_results",
                        help="Directory containing kafka/ and rabbitmq/ subdirs")
    parser.add_argument("--output-dir", default="./plots",
                        help="Where to save the output PNG files")
    args = parser.parse_args()

    results_dir = Path(args.results_dir)
    output_dir  = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    data = load_results(results_dir)
    if not data:
        print("No data loaded. Check that your results directory contains JSON files.")
        return

    plot_cpu_vs_load(data, output_dir)
    plot_memory_vs_load(data, output_dir)
    plot_cpu_timeseries(data, output_dir)
    plot_summary_grid(data, output_dir)

    print(f"\nAll plots saved to {output_dir}/")


if __name__ == "__main__":
    main()
