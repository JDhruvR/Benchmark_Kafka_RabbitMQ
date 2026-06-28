#!/usr/bin/env bash
# scripts/run_spsc_latency.sh
# SPSC Latency: Controlled-rate latency tests (1/3/6/10/15 MBps) for each broker.
# Uses latency-tuned driver (linger.ms=0) to isolate protocol overhead from batching.
# 5 loads × 2 brokers = 10 runs × ~6 min each ≈ 60 minutes total.

set -euo pipefail
source "$(dirname "$0")/_common.sh"

DRIVERS_DIR="$PROJECT_ROOT/drivers"
WL_DIR="$PROJECT_ROOT/workloads/spsc"

# Kafka uses latency-tuned driver (linger.ms=0) to isolate protocol overhead
BROKERS=(
    "kafka:$DRIVERS_DIR/kafka/kafka-latency.yaml"
    "rabbitmq:$DRIVERS_DIR/rabbitmq/rabbitmq.yaml"
)

LOADS=(1mbps 3mbps 6mbps 10mbps 15mbps)

echo "============================================================"
echo " SPSC Latency Sweep  (Kafka vs RabbitMQ)"
echo " Brokers : ${#BROKERS[@]}  |  Loads : ${#LOADS[@]}"
echo " Est. time: ~$(( ${#BROKERS[@]} * ${#LOADS[@]} * 6 )) minutes"
echo "============================================================"
echo ""

for broker_entry in "${BROKERS[@]}"; do
    broker="${broker_entry%%:*}"
    driver="${broker_entry##*:}"

    for load in "${LOADS[@]}"; do
        workload="$WL_DIR/latency-${load}.yaml"
        run_benchmark "spsc_latency_${broker}_${load}" "$driver" "$workload"
    done
done

echo "============================================================"
echo " SPSC Latency done.  Results in: $RESULTS_DIR"
echo " Next: python3 analysis/plot_latency.py"
echo "============================================================"
