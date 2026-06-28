#!/usr/bin/env bash
# scripts/run_spsc_throughput.sh
# SPSC Throughput: Single Producer × Single Consumer across message sizes.
# Focus: Baseline performance, batching effects, zero-copy impact.
# 6 message sizes × 2 brokers = 12 runs × ~6 min each ≈ 72 minutes total.

set -euo pipefail
source "$(dirname "$0")/_common.sh"

DRIVERS_DIR="$PROJECT_ROOT/drivers"
WL_DIR="$PROJECT_ROOT/workloads/spsc"

BROKERS=(
    "kafka:$DRIVERS_DIR/kafka/kafka-throughput.yaml"
    "rabbitmq:$DRIVERS_DIR/rabbitmq/rabbitmq.yaml"
)

SIZES=(10b 100b 1kb 10kb 50kb 100kb)

echo "============================================================"
echo " SPSC Throughput Sweep  (Kafka vs RabbitMQ)"
echo " Brokers : ${#BROKERS[@]}  |  Sizes : ${#SIZES[@]}"
echo " Est. time: ~$(( ${#BROKERS[@]} * ${#SIZES[@]} * 6 )) minutes"
echo "============================================================"
echo ""

for broker_entry in "${BROKERS[@]}"; do
    broker="${broker_entry%%:*}"
    driver="${broker_entry##*:}"

    for size in "${SIZES[@]}"; do
        workload="$WL_DIR/throughput-${size}.yaml"
        run_benchmark "spsc_throughput_${broker}_${size}" "$driver" "$workload"
    done
done

echo "============================================================"
echo " SPSC Throughput done.  Results in: $RESULTS_DIR"
echo " Next: python3 analysis/plot_throughput.py"
echo "============================================================"
