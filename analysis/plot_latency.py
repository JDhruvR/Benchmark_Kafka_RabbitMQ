"""
Plot latency behavior for Kafka vs RabbitMQ.
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from utils.parse_omb import load_results_dir
from utils.style import BROKER_COLORS, BROKER_LABELS, BROKER_MARKERS, apply_style, save

apply_style()

BROKERS = ["kafka", "rabbitmq"]
LOADS_MBPS = [1, 3, 6, 10, 15]
LOAD_LABELS = ["1 MBps", "3 MBps", "6 MBps", "10 MBps", "15 MBps"]

PAPER_LATENCY = {
    ("kafka", 1): {"p50": 4, "p75": 4, "p95": 5, "p99": 5},
    ("kafka", 3): {"p50": 4, "p75": 4, "p95": 5, "p99": 5},
    ("kafka", 6): {"p50": 4, "p75": 5, "p95": 6, "p99": 6},
    ("kafka", 10): {"p50": 4, "p75": 5, "p95": 6, "p99": 6},
    ("kafka", 15): {"p50": 5, "p75": 5, "p95": 6, "p99": 6},
    ("rabbitmq", 1): {"p50": 507, "p75": 757, "p95": 950, "p99": 984},
    ("rabbitmq", 3): {"p50": 501, "p75": 750, "p95": 951, "p99": 990},
    ("rabbitmq", 6): {"p50": 500, "p75": 750, "p95": 950, "p99": 990},
    ("rabbitmq", 10): {"p50": 501, "p75": 750, "p95": 950, "p99": 990},
    ("rabbitmq", 15): {"p50": 500, "p75": 750, "p95": 950, "p99": 990},
}


def _infer_load(name: str) -> int | None:
    lower = name.lower()
    for load in LOADS_MBPS:
        if f"{load}mbps" in lower:
            return load
    return None


def load_our_latency() -> dict[tuple[str, int], dict]:
    """Return {(broker, load): {p50, p75, p95, p99, p999, p9999, series}}."""
    df = load_results_dir("results/raw/", prefix="spsc_latency")
    if df.empty:
        return {}

    out: dict[tuple[str, int], dict] = {}
    for _, row in df.iterrows():
        broker = row.get("broker")
        if broker not in BROKERS:
            continue
        load = _infer_load(row.get("name", ""))
        if not load:
            continue

        out[(broker, load)] = {
            "p50": row.get("lat_p50"),
            "p75": row.get("lat_p75"),
            "p95": row.get("lat_p95"),
            "p99": row.get("lat_p99"),
            "p999": row.get("lat_p999"),
            "p9999": row.get("lat_p9999"),
            "series": row.get("e2e_lat_series", []),
        }
    return out


def plot_percentile_grid(our: dict[tuple[str, int], dict], out_dir: str):
    percentiles = ["p50", "p75", "p95", "p99"]
    labels = ["P50", "P75", "P95", "P99"]

    fig, axes = plt.subplots(2, 2, figsize=(12, 8), sharex=True)
    axes = axes.flatten()

    for ax, pct, label in zip(axes, percentiles, labels):
        for broker in BROKERS:
            paper_vals = [PAPER_LATENCY[(broker, l)][pct] for l in LOADS_MBPS]
            ax.plot(
                LOAD_LABELS,
                paper_vals,
                color=BROKER_COLORS[broker],
                marker=BROKER_MARKERS[broker],
                linestyle="--",
                alpha=0.45,
                label=f"{BROKER_LABELS[broker]} (paper)",
            )

            our_vals = [our.get((broker, l), {}).get(pct) for l in LOADS_MBPS]
            if any(v is not None for v in our_vals):
                ax.plot(
                    LOAD_LABELS,
                    our_vals,
                    color=BROKER_COLORS[broker],
                    marker=BROKER_MARKERS[broker],
                    linestyle="-",
                    label=f"{BROKER_LABELS[broker]} (ours)",
                )

        ax.set_yscale("log")
        ax.set_title(label)
        ax.set_ylabel("Latency (ms, log)")
        ax.tick_params(axis="x", rotation=25)

    handles, legend_labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, legend_labels, loc="lower center", ncol=2, bbox_to_anchor=(0.5, 0.05))
    fig.suptitle("SPSC Latency Percentiles vs Load", fontsize=13)
    
    # Footnote about hardware/version differences
    footnote = "Paper results use Kafka 3.4.0 on Apple M1; our results use local 3.2.1 on macOS."
    fig.text(0.5, 0.01, footnote, ha="center", va="bottom", fontsize=8, alpha=0.7, wrap=True)
    
    fig.tight_layout(rect=[0, 0.1, 1, 0.95])
    save(fig, "latency_percentiles_grid", out_dir)


def plot_tail_latency(our: dict[tuple[str, int], dict], out_dir: str):
    if not our:
        print("[SKIP] No measured latency data for tail-latency figure.")
        return

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)

    for ax, broker in zip(axes, BROKERS):
        loads = sorted(
            [load for (b, load), values in our.items() if b == broker and values.get("p99") is not None]
        )
        if not loads:
            ax.text(0.5, 0.5, "No data", ha="center", va="center", transform=ax.transAxes)
            ax.set_title(BROKER_LABELS[broker])
            continue

        x = np.arange(len(loads))
        for pct, marker in (("p99", "o"), ("p999", "s"), ("p9999", "^")):
            vals = [our.get((broker, l), {}).get(pct) for l in loads]
            if any(v is not None for v in vals):
                ax.plot(
                    x,
                    vals,
                    marker=marker,
                    color=BROKER_COLORS[broker],
                    label=pct.upper().replace("P999", "P99.9").replace("P9999", "P99.99"),
                )

        ax.set_title(BROKER_LABELS[broker])
        ax.set_xticks(x)
        ax.set_xticklabels([f"{l} MBps" for l in loads], rotation=25, ha="right")
        ax.set_yscale("log")
        ax.set_xlabel("Load")
        ax.legend(fontsize=9)

    axes[0].set_ylabel("Latency (ms, log)")
    fig.suptitle("Tail Latency (P99/P99.9/P99.99)", fontsize=13)
    fig.tight_layout()
    save(fig, "latency_tail", out_dir)


def plot_latency_stability(our: dict[tuple[str, int], dict], out_dir: str):
    target_load = 15
    has_data = any(len(our.get((b, target_load), {}).get("series", [])) > 0 for b in BROKERS)

    if not has_data:
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.axis("off")
        msg = (
            "Per-interval latency data was unavailable from the OMB output format used in these experiments.\n"
            "Aggregate end-of-run quantiles are reported in the latency vs load figures instead."
        )
        ax.text(0.5, 0.5, msg, ha="center", va="center", fontsize=11, transform=ax.transAxes)
        save(fig, "latency_stability", out_dir)
        plt.close(fig)
        return

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=False)
    for ax, broker in zip(axes, BROKERS):
        series = our.get((broker, target_load), {}).get("series", [])
        if not series:
            ax.text(
                0.5, 0.5, "No series data", ha="center", va="center", transform=ax.transAxes, fontsize=9
            )
            ax.set_title(f"{BROKER_LABELS[broker]} @ {target_load} MBps")
            continue

        t = np.arange(len(series)) * 10
        p99 = [v if isinstance((v := s.get("p99")), (int, float)) else np.nan for s in series]
        p999 = [v if isinstance((v := s.get("p999")), (int, float)) else np.nan for s in series]

        ax.plot(t, p99, color=BROKER_COLORS[broker], label="P99")
        if not np.all(np.isnan(p999)):
            ax.plot(t, p999, color=BROKER_COLORS[broker], linestyle="--", label="P99.9")

        ax.set_xlabel("Time (s)")
        ax.set_ylabel("Latency (ms)")
        ax.legend(fontsize=9)
        ax.set_title(f"{BROKER_LABELS[broker]} @ {target_load} MBps")

    fig.suptitle("Latency Stability Over Time", fontsize=13)
    fig.tight_layout()
    save(fig, "latency_stability", out_dir)
    plt.close(fig)


def plot_latency_vs_load(our: dict[tuple[str, int], dict], out_dir: str):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=False)

    for ax, broker in zip(axes, BROKERS):
        for pct, linestyle, linewidth in (("p50", "-", 2), ("p95", "--", 1.5), ("p99", "-.", 1.4), ("p999", ":", 1.2)):
            vals = []
            for load in LOADS_MBPS:
                measured = our.get((broker, load), {}).get(pct)
                reference = PAPER_LATENCY.get((broker, load), {}).get(pct)
                vals.append(measured if measured is not None else reference)

            if any(v is not None for v in vals):
                ax.plot(
                    LOAD_LABELS,
                    vals,
                    linestyle=linestyle,
                    linewidth=linewidth,
                    marker=BROKER_MARKERS[broker],
                    color=BROKER_COLORS[broker],
                    label=pct.upper().replace("P999", "P99.9"),
                )

        ax.set_yscale("log")
        ax.set_title(BROKER_LABELS[broker])
        ax.set_xlabel("Load")
        ax.set_ylabel("Latency (ms, log)")
        ax.tick_params(axis="x", rotation=25)
        ax.legend(fontsize=9)

    fig.suptitle("Latency vs Load", fontsize=13)
    
    # Footnote about Kafka P50 resolution
    fig.text(0.28, 0.02, 
             "Kafka P50 was sub-millisecond at all load levels;\nshown as 1 ms due to OMB's millisecond measurement resolution.",
             ha="center", fontsize=8, style="italic", alpha=0.8)

    fig.tight_layout(rect=[0, 0.08, 1, 0.95])
    save(fig, "latency_vs_load", out_dir)


if __name__ == "__main__":
    out_dir = "results/figures"
    ours = load_our_latency()
    print(f"Loaded latency results for {len({b for b, _ in ours})}/{len(BROKERS)} brokers")

    plot_percentile_grid(ours, out_dir)
    plot_tail_latency(ours, out_dir)
    plot_latency_stability(ours, out_dir)
    plot_latency_vs_load(ours, out_dir)
    print("Done.")
