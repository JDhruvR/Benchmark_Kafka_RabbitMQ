#!/usr/bin/env bash
# scripts/run_core_scaling.sh
# Core/Thread Scaling: Varies thread count (1 → 2 → 4 → 8 threads).
# Each thread maps to a producer+consumer pair on separate partition.
# Reveals broker-level parallelism limits and thread efficiency.
# 4 thread configs × 2 brokers = 8 runs × ~5 min ≈ 40 minutes

set -euo pipefail
source "$(dirname "$0")/_common.sh"

DRIVERS_DIR="$PROJECT_ROOT/drivers"
WL_DIR="$PROJECT_ROOT/workloads/core-scaling"

BROKERS=(
    "kafka:$DRIVERS_DIR/kafka/kafka-throughput.yaml"
    "rabbitmq:$DRIVERS_DIR/rabbitmq/rabbitmq.yaml"
)

THREAD_COUNTS=(1 2 4 8)

# Set JVM active processor count for effective core usage
set_cpu_count() {
    local n="$1"
    export JVM_OPTS="-XX:ActiveProcessorCount=${n} -Xmx4g -Xms1g"
    info "  JVM_OPTS set: ActiveProcessorCount=$n"
}

echo "============================================================"
echo " Core/Thread Scaling Experiment  (1 → 2 → 4 → 8 threads)"
echo " Brokers : ${#BROKERS[@]}  |  Thread configs : ${#THREAD_COUNTS[@]}"
echo " Est. time: ~$(( ${#BROKERS[@]} * ${#THREAD_COUNTS[@]} * 6 )) minutes"
echo "============================================================"
echo ""

for broker_entry in "${BROKERS[@]}"; do
    broker="${broker_entry%%:*}"
    driver="${broker_entry##*:}"

    for t in "${THREAD_COUNTS[@]}"; do
        set_cpu_count "$t"
        workload="$WL_DIR/threads-${t}.yaml"
        run_benchmark "core_scaling_${broker}_${t}t" "$driver" "$workload"
    done
done

# Unset JVM_OPTS so later scripts aren't affected
unset JVM_OPTS

echo "============================================================"
echo " Core scaling done.  Results in: $RESULTS_DIR"
echo " Next: python3 analysis/plot_core_scaling.py"
echo "============================================================"
