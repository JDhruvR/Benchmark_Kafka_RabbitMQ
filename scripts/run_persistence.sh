#!/usr/bin/env bash
# run_persistence.sh
# Runs SPSC throughput experiments with persistence ON for Kafka and RabbitMQ.

set -euo pipefail
source "$(dirname "$0")/_common.sh"

KAFKA_DRIVER="$PROJECT_ROOT/configs/kafka_persistent.yaml"
RABBITMQ_DRIVER="$PROJECT_ROOT/configs/rabbitmq_persistent.yaml"
WL_DIR="$PROJECT_ROOT/workloads/spsc"
BASE_RESULTS_DIR="$PROJECT_ROOT/results/raw/persistence"

SIZES=(10b 100b 1kb 10kb 50kb 100kb)

run_persist_experiment() {
    local broker="$1"
    local driver="$2"
    local results_dir="$BASE_RESULTS_DIR/$broker"
    mkdir -p "$results_dir"
    
    local OLD_RESULTS_DIR="$RESULTS_DIR"
    RESULTS_DIR="$results_dir"
    
    local total=${#SIZES[@]}
    local count=0
    
    for size in "${SIZES[@]}"; do
        count=$((count + 1))
        local workload="$WL_DIR/throughput-${size}.yaml"
        local full_name="persistence_${broker}_${size}"

        if ls "$results_dir/${full_name}"_*.json >/dev/null 2>&1; then
            echo "[$(date +%T)] Skipping $full_name (Result exists)"
            continue
        fi
        
        echo "[$(date +%T)] Running Persistence experiment for $broker ($count/$total): $size"
        run_benchmark "$full_name" "$driver" "$workload"
        
        if [ $count -lt $total ]; then
            echo "Waiting 15 seconds before next run..."
            sleep 15
        fi
    done
    
    RESULTS_DIR="$OLD_RESULTS_DIR"
}

# Run Kafka persistence-on
run_persist_experiment "kafka" "$KAFKA_DRIVER"

# Wait between brokers
sleep 30

# Run RabbitMQ persistence-on
run_persist_experiment "rabbitmq" "$RABBITMQ_DRIVER"

echo "Persistence experiments completed."
