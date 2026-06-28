"""
analysis/utils/stats.py
Statistical helpers used across all analysis scripts.
"""

import numpy as np
from typing import Sequence


def confidence_interval(values: Sequence[float], confidence: float = 0.95) -> tuple[float, float]:
    """
    Return (lower, upper) confidence interval for the mean of `values`.
    Uses a t-distribution (appropriate for small samples, n < 30).
    """
    import scipy.stats as st
    n = len(values)
    if n < 2:
        mean = float(np.mean(values)) if n == 1 else 0.0
        return mean, mean
    mean = float(np.mean(values))
    se = st.sem(values)
    h = se * st.t.ppf((1 + confidence) / 2, df=n - 1)
    return mean - h, mean + h


def remove_outliers_iqr(values: Sequence[float], k: float = 1.5) -> np.ndarray:
    """Remove outliers beyond k × IQR from Q1/Q3."""
    arr = np.asarray(values, dtype=float)
    q1, q3 = np.percentile(arr, [25, 75])
    iqr = q3 - q1
    mask = (arr >= q1 - k * iqr) & (arr <= q3 + k * iqr)
    return arr[mask]


def scaling_efficiency(baseline: float, scaled: float, scale_factor: int) -> float:
    """
    Returns the parallel efficiency [0, 1] when going from 1 to `scale_factor` workers.
    efficiency = (scaled / baseline) / scale_factor
    1.0 = perfect linear scaling, <1.0 = sub-linear, >1.0 = super-linear
    """
    if baseline == 0:
        return 0.0
    return (scaled / baseline) / scale_factor


def throughput_per_producer(total_throughput: float, n_producers: int) -> float:
    return total_throughput / n_producers if n_producers else 0.0
