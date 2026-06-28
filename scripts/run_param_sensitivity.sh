#!/usr/bin/env bash
# run_param_sensitivity.sh
# Runs Kafka parameter sensitivity experiments (linger, batch, acks, heatmap).

set -euo pipefail
source "$(dirname "$0")/_common.sh"

DRIVER="$PROJECT_ROOT/drivers/kafka/kafka-throughput.yaml"
WORKLOADS_DIR="$PROJECT_ROOT/workloads/param"
BASE_RESULTS_DIR="$PROJECT_ROOT/results/raw/param"

run_set() {
    local set_name="$1"
    local workloads=($2)
    local results_dir="$BASE_RESULTS_DIR/$set_name"
    mkdir -p "$results_dir"
    
    # Temporarily override RESULTS_DIR from _common.sh
    local OLD_RESULTS_DIR="$RESULTS_DIR"
    RESULTS_DIR="$results_dir"
    
    local total=${#workloads[@]}
    local count=0
    
    for wl in "${workloads[@]}"; do
        count=$((count + 1))
        local wl_path="$WORKLOADS_DIR/$wl"
        local name="${wl%.yaml}"
        local full_name="param_${name}"

        # Skip if result already exists
        if ls "$results_dir/${full_name}"_*.json >/dev/null 2>&1; then
            echo "[$(date +%T)] Skipping $full_name (Result exists)"
            continue
        fi
        
        echo "[$(date +%T)] Running $set_name experiment ($count/$total): $name"
        run_benchmark "$full_name" "$DRIVER" "$wl_path"
        
        if [ $count -lt $total ]; then
            echo "Waiting 15 seconds before next run..."
            sleep 15
        fi
    done
    
    RESULTS_DIR="$OLD_RESULTS_DIR"
}

# 1. Linger Sweep
run_set "linger" "linger_0ms.yaml linger_5ms.yaml linger_25ms.yaml linger_100ms.yaml"

# 2. Batch Sweep
run_set "batch" "batch_16kb.yaml batch_64kb.yaml batch_256kb.yaml batch_1mb.yaml"

# 3. Acks Sweep
run_set "acks" "acks_0.yaml acks_1.yaml acks_all.yaml"

# 4. Heatmap Sweep
run_set "heatmap" "$(ls $WORKLOADS_DIR/heatmap_*.yaml | xargs -n 1 basename)"

echo "Parameter sensitivity experiments completed."
