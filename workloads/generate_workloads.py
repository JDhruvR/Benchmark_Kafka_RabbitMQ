#!/usr/bin/env python3
"""
workloads/generate_workloads.py

Generates all OMB workload YAML files programmatically so the parameters are
in one place and easy to change.

Run once: python3 workloads/generate_workloads.py
"""

import os
from pathlib import Path

ROOT = Path(__file__).parent

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def write(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    print(f"  wrote {path}")


def spsc_throughput(size_label: str, size_bytes: int) -> str:
    """Max-rate throughput workload (producerRate=0 → OMB finds max rate)."""
    return f"""\
# workloads/spsc/throughput-{size_label}.yaml
# Single Producer × Single Consumer — throughput sweep at {size_label} message size.
# producerRate: 0 tells OMB to ramp up until the broker saturates (max-rate test).
# Duration: 5 min warmup-free run (300 s), matching the original paper.

name: spsc-throughput-{size_label}

topics: 1
partitionsPerTopic: 1
messageSize: {size_bytes}

# 0 = find maximum sustainable rate
producerRate: 0

producersPerTopic: 1
useRandomizedPayloads: true
randomizedPayloadPoolSize: 1000
subscriptionsPerTopic: 1
consumerPerSubscription: 1

testDurationMinutes: 5
warmupDurationMinutes: 1
"""


def spsc_latency(mbps: int, msg_size: int = 32768) -> str:
    """Controlled-rate latency workload. Uses 32 KB messages, varies events/s."""
    events_per_sec = (mbps * 1024 * 1024) // msg_size
    return f"""\
# workloads/spsc/latency-{mbps}mbps.yaml
# Single Producer × Single Consumer — latency at controlled {mbps} MBps load.
# Message size: 32 KB.  Events/sec: {events_per_sec}  (= {mbps} MBps)
# Matches the original paper's latency experiment methodology exactly.

name: spsc-latency-{mbps}mbps

topics: 1
partitionsPerTopic: 1
messageSize: {msg_size}

producerRate: {events_per_sec}

producersPerTopic: 1
useRandomizedPayloads: true
randomizedPayloadPoolSize: 1000
subscriptionsPerTopic: 1
consumerPerSubscription: 1

testDurationMinutes: 5
warmupDurationMinutes: 1
"""


def mpmc(n_producers: int, n_consumers: int, msg_size: int = 1024) -> str:
    """Multi-producer multi-consumer workload."""
    # Give each producer enough partitions to avoid contention
    partitions = max(n_producers, n_consumers)
    return f"""\
# workloads/mpmc/mpmc-{n_producers}p{n_consumers}c.yaml
# {n_producers} Producers × {n_consumers} Consumers — MPMC scaling experiment.
# Uses {partitions} partitions so each producer/consumer has its own partition.
# Message size: 1 KB (mid-range, keeps results comparable across topologies).
#
# Scaling insight: Kafka's throughput should scale near-linearly with P because
# each producer writes to a separate partition (no lock contention).
# RabbitMQ routes through a single exchange, so lock contention grows with P.

name: mpmc-{n_producers}p{n_consumers}c

topics: 1
partitionsPerTopic: {partitions}
messageSize: 1024

# 0 = find max sustainable rate
producerRate: 0

producersPerTopic: {n_producers}
useRandomizedPayloads: true
randomizedPayloadPoolSize: 1000
subscriptionsPerTopic: {n_consumers}
consumerPerSubscription: 1

testDurationMinutes: 5
warmupDurationMinutes: 1
"""


def core_scaling(threads: int, msg_size: int = 1024) -> str:
    """Thread-count scaling workload (simulates core utilisation)."""
    partitions = threads  # one partition per thread for Kafka
    return f"""\
# workloads/core-scaling/threads-{threads}.yaml
# Thread-count scaling experiment: {threads} producer thread(s), {threads} consumer thread(s).
# On macOS M1, threads map to cores when the OS scheduler co-operates.
# Increasing threads reveals whether each broker can exploit parallelism.
#
# Expected behaviour:
#   Kafka:    near-linear scaling up to ~8 threads (partition-level parallelism)
#   RabbitMQ: sub-linear scaling (single-threaded queue core is a bottleneck)

name: core-scaling-{threads}t

topics: 1
partitionsPerTopic: {partitions}
messageSize: {msg_size}

producerRate: 0

producersPerTopic: {threads}
useRandomizedPayloads: true
randomizedPayloadPoolSize: 1000
subscriptionsPerTopic: {threads}
consumerPerSubscription: 1

testDurationMinutes: 5
warmupDurationMinutes: 1
"""


# ---------------------------------------------------------------------------
# Generate everything
# ---------------------------------------------------------------------------

print("Generating SPSC throughput workloads…")
SIZES = [
    ("10b",   10),
    ("100b",  100),
    ("1kb",   1024),
    ("10kb",  10240),
    ("50kb",  51200),
    ("100kb", 102400),
]
for label, nbytes in SIZES:
    write(ROOT / "spsc" / f"throughput-{label}.yaml", spsc_throughput(label, nbytes))

print("Generating SPSC latency workloads…")
for mbps in [1, 3, 6, 10, 15]:
    write(ROOT / "spsc" / f"latency-{mbps}mbps.yaml", spsc_latency(mbps))

print("Generating MPMC workloads…")
for n in [2, 4, 8]:
    write(ROOT / "mpmc" / f"mpmc-{n}p{n}c.yaml", mpmc(n, n))

print("Generating core-scaling workloads…")
for t in [1, 2, 4, 8]:
    write(ROOT / "core-scaling" / f"threads-{t}.yaml", core_scaling(t))

print("\nDone. All workload YAMLs written.")
