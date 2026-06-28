"""
Plot MPMC concurrency scaling (1P1C -> 2P2C -> 4P4C -> 8P8C) for Kafka vs RabbitMQ.
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).parent))
from utils.parse_omb import load_results_dir
from utils.stats import scaling_efficiency, throughput_per_producer
from utils.style import BROKER_COLORS, BROKER_LABELS, BROKER_MARKERS, apply_style, save

apply_style()

BROKERS = ["kafka", "rabbitmq"]
TOPOLOGIES = [1, 2, 4, 8]


def _infer_n(name: str) -> int | None:
    lower = name.lower()
    for n in [8, 4, 2, 1]:
        if f"{n}p{n}c" in lower:
            return n
    return None


def load_mpmc_results() -> dict[str, dict[int, float]]:
    """Return {broker: {num_producers: avg_pub_rate}}."""
    results = {broker: {} for broker in BROKERS}

    mpmc_df = load_results_dir("results/raw/", prefix="mpmc_")
    for _, row in mpmc_df.iterrows():
        broker = row.get("broker")
        if broker not in BROKERS:
            continue
        n = _infer_n(row.get("name", ""))
        rate = row.get("avg_pub_rate")
        if n and rate:
            results[broker][n] = rate

    spsc_df = load_results_dir("results/raw/", prefix="spsc_throughput")
    for _, row in spsc_df.iterrows():
        broker = row.get("broker")
        if broker not in BROKERS:
            continue
        if row.get("msg_label") != "1kb":
            continue
        rate = row.get("avg_pub_rate")
        if rate:
            results[broker].setdefault(1, rate)

    return results


def plot_total_throughput(results: dict[str, dict[int, float]], out_dir: str):
    fig, ax = plt.subplots(figsize=(8.5, 5))

    for broker in BROKERS:
        broker_data = results.get(broker, {})
        if not broker_data:
            continue
        xs = sorted(broker_data)
        ys = [broker_data[x] / 1000 for x in xs]
        ax.plot(
            xs,
            ys,
            marker=BROKER_MARKERS[broker],
            color=BROKER_COLORS[broker],
            label=BROKER_LABELS[broker],
        )

    baselines = [results[b].get(1) for b in BROKERS if results[b].get(1)]
    if baselines:
        ref = max(baselines) / 1000
        ax.plot(TOPOLOGIES, [ref * n for n in TOPOLOGIES], "k--", alpha=0.35, label="Ideal linear")

    ax.set_xticks(TOPOLOGIES)
    ax.set_xticklabels([f"{n}P x {n}C" for n in TOPOLOGIES])
    ax.set_xlabel("Topology")
    ax.set_ylabel("Throughput (k events/s)")
    ax.set_title("MPMC Total Throughput (1 KB messages)")
    ax.legend()

    # Issue 3: Annotate Kafka dip at 4P4C
    if "kafka" in results and 4 in results["kafka"]:
        val = results["kafka"][4] / 1000
        ax.annotate("partition rebalance overhead",
                    xy=(4, val),
                    xytext=(4.5, val + 150),
                    fontsize=8,
                    arrowprops=dict(arrowstyle="->", connectionstyle="arc3,rad=.2"),
                    va='bottom')

    fig.tight_layout()
    save(fig, "mpmc_total_throughput", out_dir)


def plot_per_producer(results: dict[str, dict[int, float]], out_dir: str):
    fig, ax = plt.subplots(figsize=(8.5, 5))

    for broker in BROKERS:
        broker_data = results.get(broker, {})
        if not broker_data:
            continue
        xs = sorted(broker_data)
        ys = [throughput_per_producer(broker_data[x], x) / 1000 for x in xs]
        ax.plot(
            xs,
            ys,
            marker=BROKER_MARKERS[broker],
            color=BROKER_COLORS[broker],
            label=BROKER_LABELS[broker],
        )

    ax.set_xticks(TOPOLOGIES)
    ax.set_xticklabels([f"{n}P x {n}C" for n in TOPOLOGIES])
    ax.set_xlabel("Topology")
    ax.set_ylabel("Per-producer throughput (k events/s)")
    ax.set_title("MPMC Throughput per Producer")
    ax.legend()

    fig.tight_layout()
    save(fig, "mpmc_per_producer", out_dir)


def plot_scaling_efficiency(results: dict[str, dict[int, float]], out_dir: str):
    fig, ax = plt.subplots(figsize=(8.5, 5))
    ax.axhline(1.0, color="k", linestyle="--", alpha=0.35, label="Perfect linear scaling")

    for broker in BROKERS:
        broker_data = results.get(broker, {})
        baseline = broker_data.get(1)
        if not baseline or baseline < 1e-6:
            print(f"[WARNING] Baseline for {broker} is too small ({baseline}), skipping efficiency plot.")
            continue
        xs = sorted(n for n in broker_data if n > 1)
        ys = [scaling_efficiency(baseline, broker_data[n], n) for n in xs]
        ax.plot(
            xs,
            ys,
            marker=BROKER_MARKERS[broker],
            color=BROKER_COLORS[broker],
            label=BROKER_LABELS[broker],
        )

    ax.set_xticks([n for n in TOPOLOGIES if n > 1])
    ax.set_xticklabels([f"{n}x" for n in TOPOLOGIES if n > 1])
    ax.set_xlabel("Scale factor")
    ax.set_ylabel("Parallel efficiency")
    ax.set_ylim(0, 1.4)
    ax.set_title("MPMC Parallel Scaling Efficiency")
    ax.legend()

    # Issue 4: Add absolute throughput data labels to clarify efficiency lines
    for i, n in enumerate(xs):
        k_val = results.get("kafka", {}).get(n, 0) / 1000
        r_val = results.get("rabbitmq", {}).get(n, 0) / 1000
        label = f"Kafka: {k_val:.0f}k / RabbitMQ: {r_val:.0f}k"
        
        # Determine Y position (use the mean of the two efficiency points or just the first)
        k_eff = scaling_efficiency(results["kafka"][1], results["kafka"][n], n) if n in results["kafka"] else 0
        r_eff = scaling_efficiency(results["rabbitmq"][1], results["rabbitmq"][n], n) if n in results["rabbitmq"] else 0
        y_pos = (k_eff + r_eff) / 2
        
        # Alternate above/below
        offset = 0.05 if i % 2 == 0 else -0.08
        ax.text(n, y_pos + offset, label, ha="center", fontsize=7, alpha=0.9,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="gray", alpha=0.7))

    fig.tight_layout()
    save(fig, "mpmc_scaling_efficiency", out_dir)


if __name__ == "__main__":
    output_dir = "results/figures"
    data = load_mpmc_results()
    loaded = sum(bool(v) for v in data.values())
    print(f"Loaded MPMC data for {loaded}/{len(BROKERS)} brokers")

    plot_total_throughput(data, output_dir)
    plot_per_producer(data, output_dir)
    plot_scaling_efficiency(data, output_dir)
    print("Done.")
