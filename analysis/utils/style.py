"""
analysis/utils/style.py
Shared colour palette, fonts, and figure helpers for all plots.
"""

import matplotlib.pyplot as plt
import matplotlib as mpl

# ── Broker colour palette (consistent across all figures) ────────────────────
BROKER_COLORS = {
    "kafka":    "#E53935",   # red    (matches paper)
    "rabbitmq": "#FDD835",   # yellow (matches paper)
}

BROKER_LABELS = {
    "kafka":    "Apache Kafka",
    "rabbitmq": "RabbitMQ",
}

BROKER_MARKERS = {
    "kafka":    "o",
    "rabbitmq": "s",
}

# ── Global rcParams ───────────────────────────────────────────────────────────
def apply_style():
    mpl.rcParams.update({
        "figure.dpi":        150,
        "figure.facecolor":  "white",
        "axes.spines.top":   False,
        "axes.spines.right": False,
        "axes.grid":         True,
        "grid.alpha":        0.3,
        "font.family":       "DejaVu Sans",
        "font.size":         11,
        "axes.titlesize":    13,
        "axes.labelsize":    11,
        "legend.fontsize":   10,
        "xtick.labelsize":   10,
        "ytick.labelsize":   10,
        "lines.linewidth":   2.0,
        "lines.markersize":  7,
    })


def save(fig: plt.Figure, name: str, out_dir: str = "results/figures"):
    """Save figure as both PNG (for reports) and PDF (for LaTeX)."""
    import os
    os.makedirs(out_dir, exist_ok=True)
    for ext in ("png", "pdf"):
        path = f"{out_dir}/{name}.{ext}"
        fig.savefig(path, bbox_inches="tight")
    print(f"  saved → {out_dir}/{name}.png / .pdf")
    plt.close(fig)
