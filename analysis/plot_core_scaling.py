"""
Plot core/thread scaling for Kafka vs RabbitMQ.
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).parent))
from utils.parse_omb import load_results_dir
from utils.stats import scaling_efficiency
from utils.style import BROKER_COLORS, BROKER_LABELS, BROKER_MARKERS, apply_style, save

apply_style()

BROKERS = ["kafka", "rabbitmq"]
THREAD_COUNTS = [1, 2, 4, 8]


def _infer_threads(name: str) -> int | None:
    lower = name.lower()
    for count in [8, 4, 2, 1]:
        if f"{count}t" in lower or f"threads_{count}" in lower:
            return count
    return None


def load_core_results() -> dict[str, dict[int, dict[str, float]]]:
    """Return {broker: {threads: {avg_pub_rate, lat_p50, lat_p99}}}."""
    results: dict[str, dict[int, dict[str, float]]] = {broker: {} for broker in BROKERS}
    df = load_results_dir("results/raw/", prefix="core_scaling")

    for _, row in df.iterrows():
        broker = row.get("broker")
        if broker not in BROKERS:
            continue
        threads = _infer_threads(row.get("name", ""))
        if not threads:
            continue
        results[broker][threads] = {
            "avg_pub_rate": row.get("avg_pub_rate", 0),
            "lat_p50": row.get("lat_p50"),
            "lat_p99": row.get("lat_p99"),
        }

    return results


def plot_throughput(results: dict[str, dict[int, dict[str, float]]], out_dir: str):
    fig, ax = plt.subplots(figsize=(8.5, 5))

    for broker in BROKERS:
        broker_data = results.get(broker, {})
        if not broker_data:
            continue
        xs = sorted(broker_data)
        ys = [broker_data[x]["avg_pub_rate"] / 1000 for x in xs]
        ax.plot(
            xs,
            ys,
            marker=BROKER_MARKERS[broker],
            color=BROKER_COLORS[broker],
            label=BROKER_LABELS[broker],
        )

    baselines = [results[b].get(1, {}).get("avg_pub_rate", 0) for b in BROKERS]
    ref = max(baselines) / 1000 if baselines else 0
    if ref:
        ax.plot(THREAD_COUNTS, [ref * t for t in THREAD_COUNTS], "k--", alpha=0.35, label="Ideal linear")

    ax.set_xticks(THREAD_COUNTS)
    ax.set_xlabel("Producer threads (= consumer subscriptions)")
    ax.set_ylabel("Throughput (k events/s)")
    ax.set_title("Core Scaling Throughput")
    ax.legend()

    fig.tight_layout()
    save(fig, "core_scaling_throughput", out_dir)


def plot_efficiency(results: dict[str, dict[int, dict[str, float]]], out_dir: str):
    fig, ax = plt.subplots(figsize=(8.5, 5))
    ax.axhline(1.0, color="k", linestyle="--", alpha=0.35, label="Perfect linear scaling")

    for broker in BROKERS:
        broker_data = results.get(broker, {})
        baseline = broker_data.get(1, {}).get("avg_pub_rate")
        if not baseline:
            continue
        xs = sorted(t for t in broker_data if t > 1)
        ys = [scaling_efficiency(baseline, broker_data[t]["avg_pub_rate"], t) for t in xs]
        ax.plot(
            xs,
            ys,
            marker=BROKER_MARKERS[broker],
            color=BROKER_COLORS[broker],
            label=BROKER_LABELS[broker],
        )

    ax.set_xticks([t for t in THREAD_COUNTS if t > 1])
    ax.set_xticklabels([f"{t}x" for t in THREAD_COUNTS if t > 1])
    ax.set_ylim(0, 1.3)
    ax.set_xlabel("Scale factor")
    ax.set_ylabel("Parallel efficiency")
    ax.set_title("Core Scaling Efficiency")
    ax.legend()

    fig.tight_layout()
    save(fig, "core_scaling_efficiency", out_dir)


def plot_latency(results: dict[str, dict[int, dict[str, float]]], out_dir: str):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=False)

    for ax, percentile, label in zip(axes, ["lat_p50", "lat_p99"], ["P50", "P99"]):
        for broker in BROKERS:
            broker_data = results.get(broker, {})
            if not broker_data:
                continue
            xs = sorted(broker_data)
            ys = [broker_data[x].get(percentile) for x in xs]
            if not any(v is not None for v in ys):
                continue
            ax.plot(
                xs,
                ys,
                marker=BROKER_MARKERS[broker],
                color=BROKER_COLORS[broker],
                label=BROKER_LABELS[broker],
            )

        ax.set_yscale("log")
        ax.set_xticks(THREAD_COUNTS)
        ax.set_xlabel("Thread count")
        ax.set_ylabel("Latency (ms, log)")
        ax.set_title(f"{label} latency vs thread count")
        ax.legend(fontsize=9)

    fig.text(0.5, 0.01, "Latency is end-to-end (produce call to consume receipt). Consumer thread count matches producer thread count (1-to-1).", 
             ha="center", fontsize=8, alpha=0.7)
    
    fig.tight_layout(rect=[0, 0.03, 1, 1])
    save(fig, "core_scaling_latency", out_dir)


if __name__ == "__main__":
    output_dir = "results/figures"
    data = load_core_results()
    loaded = sum(bool(v) for v in data.values())
    print(f"Loaded core-scaling data for {loaded}/{len(BROKERS)} brokers")

    plot_throughput(data, output_dir)
    plot_efficiency(data, output_dir)
    plot_latency(data, output_dir)
    print("Done.")
