#!/usr/bin/env bash
# Run MPMC benchmarks for Kafka throughput only

set -euo pipefail
source "$(dirname "$0")/scripts/_common.sh"

DRIVERS_DIR="$PROJECT_ROOT/drivers"
WL_DIR="$PROJECT_ROOT/workloads/mpmc"
WL_DIR_SPSC="$PROJECT_ROOT/workloads/spsc"

echo "============================================================"
echo " MPMC Scaling Experiment - KAFKA ONLY"
echo " Topologies: 1P1C → 2P2C → 4P4C → 8P8C"
echo " Est. time: ~25 minutes"
echo "============================================================"
echo ""

# 1P1C baseline (use existing SPSC 1KB workload)
run_benchmark "mpmc_kafka_1p1c" "$DRIVERS_DIR/kafka/kafka-throughput.yaml" "$WL_DIR_SPSC/throughput-1kb.yaml"

# 2P2C, 4P4C, 8P8C
for n in 2 4 8; do
    workload="$WL_DIR/mpmc-${n}p${n}c.yaml"
    run_benchmark "mpmc_kafka_${n}p${n}c" "$DRIVERS_DIR/kafka/kafka-throughput.yaml" "$workload"
done

echo "============================================================"
echo " Kafka MPMC throughput benchmarks complete!"
echo " Results saved to: $RESULTS_DIR"
echo " Next: python3 analysis/plot_mpmc_scaling.py"
echo "============================================================"
