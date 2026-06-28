#!/usr/bin/env bash
# scripts/run_mpmc.sh
# MPMC Scaling: Multi-Producer × Multi-Consumer (1P1C → 2P2C → 4P4C → 8P8C).
# Tests how each broker scales with increased concurrency.
# Expected: Kafka scales linearly (partitions), RabbitMQ sub-linear (bottleneck).
# 4 topologies × 2 brokers = 8 runs × ~5 min ≈ 40 minutes

set -euo pipefail
source "$(dirname "$0")/_common.sh"

DRIVERS_DIR="$PROJECT_ROOT/drivers"
WL_DIR="$PROJECT_ROOT/workloads/mpmc"
WL_DIR_SPSC="$PROJECT_ROOT/workloads/spsc"   # for the 1P1C baseline

BROKERS=(
    "kafka:$DRIVERS_DIR/kafka/kafka-throughput.yaml"
    "rabbitmq:$DRIVERS_DIR/rabbitmq/rabbitmq.yaml"
)

echo "============================================================"
echo " MPMC Scaling Experiment  (1P1C → 2P2C → 4P4C → 8P8C)"
echo " Brokers : ${#BROKERS[@]}  |  Topologies : 4"
echo " Est. time: ~40 minutes"
echo "============================================================"
echo ""

for broker_entry in "${BROKERS[@]}"; do
    broker="${broker_entry%%:*}"
    driver="${broker_entry##*:}"

    # 1P1C baseline (use existing SPSC 1KB workload)
    run_benchmark "mpmc_${broker}_1p1c" "$driver" "$WL_DIR_SPSC/throughput-1kb.yaml"

    # 2P2C, 4P4C, 8P8C
    for n in 2 4 8; do
        workload="$WL_DIR/mpmc-${n}p${n}c.yaml"
        run_benchmark "mpmc_${broker}_${n}p${n}c" "$driver" "$workload"
    done
done

echo "============================================================"
echo " MPMC done.  Results in: $RESULTS_DIR"
echo " Next: python3 analysis/plot_mpmc_scaling.py"
echo "============================================================"
