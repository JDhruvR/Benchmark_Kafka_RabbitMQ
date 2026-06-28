"""
Plot SPSC throughput for Kafka vs RabbitMQ across message sizes.
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from utils.parse_omb import load_results_dir
from utils.style import BROKER_COLORS, BROKER_LABELS, apply_style, save

apply_style()

PAPER = {
    "kafka": {
        "10b": 666517,
        "100b": 599794,
        "1kb": 427361,
        "10kb": 333145,
        "50kb": 298590,
        "100kb": 255285,
    },
    "rabbitmq": {
        "10b": 92658,
        "100b": 91326,
        "1kb": 83400,
        "10kb": 56692,
        "50kb": 25342,
        "100kb": 18221,
    },
}

BROKERS = ["kafka", "rabbitmq"]
SIZE_ORDER = ["10b", "100b", "1kb", "10kb", "50kb", "100kb"]
SIZE_LABELS = ["10 B", "100 B", "1 KB", "10 KB", "50 KB", "100 KB"]
SIZE_BYTES = [10, 100, 1024, 10240, 51200, 102400]


def load_our_results() -> dict[str, dict[str, float]]:
    """Return {broker: {size_label: max_pub_rate}} from results/raw."""
    df = load_results_dir("results/raw/", prefix="spsc_throughput")
    if df.empty:
        return {}

    results: dict[str, dict[str, float]] = {}
    for _, row in df.iterrows():
        broker = row.get("broker")
        if broker not in BROKERS:
            continue
        label = row.get("msg_label")
        rate = row.get("max_pub_rate")
        if not label or rate is None:
            continue
        results.setdefault(broker, {})[label] = rate
    return results


def _plot_grouped(data: dict[str, dict[str, float]], title: str, ylabel: str, out_name: str):
    fig, ax = plt.subplots(figsize=(10, 5))

    x = np.arange(len(SIZE_ORDER))
    width = 0.36
    offsets = np.array([-width / 2, width / 2])

    for i, broker in enumerate(BROKERS):
        vals = [data.get(broker, {}).get(size, 0) for size in SIZE_ORDER]
        ax.bar(
            x + offsets[i],
            vals,
            width=width * 0.92,
            label=BROKER_LABELS[broker],
            color=BROKER_COLORS[broker],
            alpha=0.88,
        )

    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(SIZE_LABELS, rotation=25, ha="right")
    ax.set_xlabel("Message Size")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend()
    ax.yaxis.set_major_formatter(
        ticker.FuncFormatter(lambda v, _: f"{int(v):,}" if v >= 1 else f"{v:.2f}")
    )

    fig.tight_layout()
    save(fig, out_name, "results/figures")


def plot_events_per_second(our_results: dict[str, dict[str, float]]):
    _plot_grouped(
        our_results if our_results else PAPER,
        "SPSC Max Throughput (Kafka vs RabbitMQ)",
        "Throughput (events/s, log scale)",
        "throughput_events_per_second",
    )


def plot_mbps(our_results: dict[str, dict[str, float]]):
    source = our_results if our_results else PAPER
    mbps: dict[str, dict[str, float]] = {}
    for broker, broker_data in source.items():
        mbps[broker] = {}
        for label, nbytes in zip(SIZE_ORDER, SIZE_BYTES):
            evts = broker_data.get(label, 0)
            mbps[broker][label] = evts * nbytes / 1_048_576

    _plot_grouped(
        mbps,
        "SPSC Max Throughput in MB/s (Kafka vs RabbitMQ)",
        "Throughput (MB/s, log scale)",
        "throughput_mbps",
    )


if __name__ == "__main__":
    results = load_our_results()
    print(f"Loaded throughput results for {len(results)}/{len(BROKERS)} brokers")
    if not results:
        print("No local SPSC throughput data found; plotting paper reference values.")

    plot_events_per_second(results)
    plot_mbps(results)
    print("Done.")
