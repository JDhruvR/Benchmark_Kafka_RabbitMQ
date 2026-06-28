#!/usr/bin/env bash
# scripts/run_clean.sh
# Smart benchmark runner: checks existing results and skips completed experiments

set -euo pipefail
source "$(dirname "$0")/_common.sh"

DRIVERS_DIR="$PROJECT_ROOT/drivers"
SPSC_WL="$PROJECT_ROOT/workloads/spsc"
MPMC_WL="$PROJECT_ROOT/workloads/mpmc"
CORES_WL="$PROJECT_ROOT/workloads/core-scaling"

# Define benchmarks as space-separated list
BENCHMARKS=(
    # SPSC Throughput
    "spsc_throughput_kafka_10b kafka $DRIVERS_DIR/kafka/kafka-throughput.yaml $SPSC_WL/throughput-10b.yaml"
    "spsc_throughput_kafka_100b kafka $DRIVERS_DIR/kafka/kafka-throughput.yaml $SPSC_WL/throughput-100b.yaml"
    "spsc_throughput_kafka_1kb kafka $DRIVERS_DIR/kafka/kafka-throughput.yaml $SPSC_WL/throughput-1kb.yaml"
    "spsc_throughput_kafka_10kb kafka $DRIVERS_DIR/kafka/kafka-throughput.yaml $SPSC_WL/throughput-10kb.yaml"
    "spsc_throughput_kafka_50kb kafka $DRIVERS_DIR/kafka/kafka-throughput.yaml $SPSC_WL/throughput-50kb.yaml"
    "spsc_throughput_kafka_100kb kafka $DRIVERS_DIR/kafka/kafka-throughput.yaml $SPSC_WL/throughput-100kb.yaml"
    "spsc_throughput_rabbitmq_10b rabbitmq $DRIVERS_DIR/rabbitmq/rabbitmq.yaml $SPSC_WL/throughput-10b.yaml"
    "spsc_throughput_rabbitmq_100b rabbitmq $DRIVERS_DIR/rabbitmq/rabbitmq.yaml $SPSC_WL/throughput-100b.yaml"
    "spsc_throughput_rabbitmq_1kb rabbitmq $DRIVERS_DIR/rabbitmq/rabbitmq.yaml $SPSC_WL/throughput-1kb.yaml"
    "spsc_throughput_rabbitmq_10kb rabbitmq $DRIVERS_DIR/rabbitmq/rabbitmq.yaml $SPSC_WL/throughput-10kb.yaml"
    "spsc_throughput_rabbitmq_50kb rabbitmq $DRIVERS_DIR/rabbitmq/rabbitmq.yaml $SPSC_WL/throughput-50kb.yaml"
    "spsc_throughput_rabbitmq_100kb rabbitmq $DRIVERS_DIR/rabbitmq/rabbitmq.yaml $SPSC_WL/throughput-100kb.yaml"
    
    # SPSC Latency
    "spsc_latency_kafka_1mbps kafka $DRIVERS_DIR/kafka/kafka-latency.yaml $SPSC_WL/latency-1mbps.yaml"
    "spsc_latency_kafka_3mbps kafka $DRIVERS_DIR/kafka/kafka-latency.yaml $SPSC_WL/latency-3mbps.yaml"
    "spsc_latency_kafka_6mbps kafka $DRIVERS_DIR/kafka/kafka-latency.yaml $SPSC_WL/latency-6mbps.yaml"
    "spsc_latency_kafka_10mbps kafka $DRIVERS_DIR/kafka/kafka-latency.yaml $SPSC_WL/latency-10mbps.yaml"
    "spsc_latency_kafka_15mbps kafka $DRIVERS_DIR/kafka/kafka-latency.yaml $SPSC_WL/latency-15mbps.yaml"
    "spsc_latency_rabbitmq_1mbps rabbitmq $DRIVERS_DIR/rabbitmq/rabbitmq.yaml $SPSC_WL/latency-1mbps.yaml"
    "spsc_latency_rabbitmq_3mbps rabbitmq $DRIVERS_DIR/rabbitmq/rabbitmq.yaml $SPSC_WL/latency-3mbps.yaml"
    "spsc_latency_rabbitmq_6mbps rabbitmq $DRIVERS_DIR/rabbitmq/rabbitmq.yaml $SPSC_WL/latency-6mbps.yaml"
    "spsc_latency_rabbitmq_10mbps rabbitmq $DRIVERS_DIR/rabbitmq/rabbitmq.yaml $SPSC_WL/latency-10mbps.yaml"
    "spsc_latency_rabbitmq_15mbps rabbitmq $DRIVERS_DIR/rabbitmq/rabbitmq.yaml $SPSC_WL/latency-15mbps.yaml"
    
    # MPMC Scaling
    "mpmc_kafka_1p1c kafka $DRIVERS_DIR/kafka/kafka-throughput.yaml $MPMC_WL/mpmc-1p1c.yaml"
    "mpmc_kafka_2p2c kafka $DRIVERS_DIR/kafka/kafka-throughput.yaml $MPMC_WL/mpmc-2p2c.yaml"
    "mpmc_kafka_4p4c kafka $DRIVERS_DIR/kafka/kafka-throughput.yaml $MPMC_WL/mpmc-4p4c.yaml"
    "mpmc_kafka_8p8c kafka $DRIVERS_DIR/kafka/kafka-throughput.yaml $MPMC_WL/mpmc-8p8c.yaml"
    "mpmc_rabbitmq_1p1c rabbitmq $DRIVERS_DIR/rabbitmq/rabbitmq.yaml $MPMC_WL/mpmc-1p1c.yaml"
    "mpmc_rabbitmq_2p2c rabbitmq $DRIVERS_DIR/rabbitmq/rabbitmq.yaml $MPMC_WL/mpmc-2p2c-rmq.yaml"
    "mpmc_rabbitmq_4p4c rabbitmq $DRIVERS_DIR/rabbitmq/rabbitmq.yaml $MPMC_WL/mpmc-4p4c-rmq.yaml"
    "mpmc_rabbitmq_8p8c rabbitmq $DRIVERS_DIR/rabbitmq/rabbitmq.yaml $MPMC_WL/mpmc-8p8c-rmq.yaml"
    
    # Core Scaling
    "core_scaling_kafka_1t kafka $DRIVERS_DIR/kafka/kafka-throughput.yaml $CORES_WL/threads-1.yaml"
    "core_scaling_kafka_2t kafka $DRIVERS_DIR/kafka/kafka-throughput.yaml $CORES_WL/threads-2.yaml"
    "core_scaling_kafka_4t kafka $DRIVERS_DIR/kafka/kafka-throughput.yaml $CORES_WL/threads-4.yaml"
    "core_scaling_kafka_8t kafka $DRIVERS_DIR/kafka/kafka-throughput.yaml $CORES_WL/threads-8.yaml"
    "core_scaling_rabbitmq_1t rabbitmq $DRIVERS_DIR/rabbitmq/rabbitmq.yaml $CORES_WL/threads-1-rmq.yaml"
    "core_scaling_rabbitmq_2t rabbitmq $DRIVERS_DIR/rabbitmq/rabbitmq.yaml $CORES_WL/threads-2-rmq.yaml"
    "core_scaling_rabbitmq_4t rabbitmq $DRIVERS_DIR/rabbitmq/rabbitmq.yaml $CORES_WL/threads-4-rmq.yaml"
    "core_scaling_rabbitmq_8t rabbitmq $DRIVERS_DIR/rabbitmq/rabbitmq.yaml $CORES_WL/threads-8-rmq.yaml"
)

echo "============================================================"
echo " MQ Benchmark Runner (Smart Mode)"
echo " Kafka vs RabbitMQ — Full Test Suite"
echo "============================================================"
echo ""
echo " Total benchmarks: ${#BENCHMARKS[@]}"

completed=0
pending=0

has_result() {
    local name="$1"
    if [[ -f "$RESULTS_DIR/${name}.json" ]]; then
        return 0
    fi
    if ls "$RESULTS_DIR"/${name}_*.json >/dev/null 2>&1; then
        return 0
    fi
    return 1
}

for benchmark in "${BENCHMARKS[@]}"; do
    name=$(echo "$benchmark" | awk '{print $1}')
    if has_result "$name"; then
        ((completed++)) || true
    else
        ((pending++)) || true
    fi
done
echo " Existing results: $completed"
echo " Pending: $pending"

echo ""
echo "Completed benchmarks:"
for benchmark in "${BENCHMARKS[@]}"; do
    name=$(echo "$benchmark" | awk '{print $1}')
    if has_result "$name"; then
        echo "  ✓ $name"
    fi
done | sort

echo ""
echo "Pending benchmarks:"
for benchmark in "${BENCHMARKS[@]}"; do
    name=$(echo "$benchmark" | awk '{print $1}')
    if ! has_result "$name"; then
        echo "  ☐ $name"
    fi
done | sort

echo ""
echo "============================================================"
read -p "Continue with pending benchmarks? [y/N] " ans
if [[ "$ans" != "y" && "$ans" != "Y" ]]; then
    echo "Aborted."
    exit 0
fi

echo ""
echo "Starting benchmarks at $(date)..."
echo "============================================================"
echo ""

total_start=$(date +%s)
ran=0
skipped=0
failed=0

for benchmark in "${BENCHMARKS[@]}"; do
    name=$(echo "$benchmark" | awk '{print $1}')
    driver=$(echo "$benchmark" | awk '{print $3}')
    workload=$(echo "$benchmark" | awk '{print $4}')
    
    # Skip if already exists
    if has_result "$name"; then
        info "SKIP: $name (already completed)"
        ((skipped++)) || true
        continue
    fi
    
    # Run benchmark
    info "Running: $name"
    info "  Driver: $(basename $(dirname $driver))"
    info "  Workload: $(basename $workload)"
    
    if run_benchmark "$name" "$driver" "$workload"; then
        ((ran++)) || true
    else
        err "FAILED: $name"
        ((failed++)) || true
    fi
    
    echo ""
done

total_end=$(date +%s)
total_elapsed=$(( (total_end - total_start) / 60 ))

echo "============================================================"
echo " Results Summary"
echo "============================================================"
echo " Ran: $ran"
echo " Skipped: $skipped"
echo " Failed: $failed"
echo " Total time: ${total_elapsed} minutes"
echo ""
echo " Results location: $RESULTS_DIR"
echo ""
echo " Next steps:"
echo "  1. Generate plots: make plots"
echo "  2. Review root-cause analysis: python3 analysis/perf_root_cause.py"
echo "============================================================"
