#!/usr/bin/env bash
# scripts/run_resource_utilization.sh
# Resource Utilization: Samples CPU/Memory of brokers while running fixed load.
# Loads: 1MBps, 3MBps, 6MBps, 10MBps, 15MBps.
# Est. time: ~60 minutes (10 runs total)

set -euo pipefail
source "$(dirname "$0")/_common.sh"

WL_DIR="$PROJECT_ROOT/workloads/spsc"
DRIVERS_DIR="$PROJECT_ROOT/drivers"
MONITOR_SCRIPT="$PROJECT_ROOT/scripts/monitor.py"
RESOURCE_RESULTS_DIR="$PROJECT_ROOT/results/resources"
PYTHON_BIN="python3"

# Use virtual environment if it exists
if [[ -d "$PROJECT_ROOT/.venv" ]]; then
    PYTHON_BIN="$PROJECT_ROOT/.venv/bin/python3"
fi

mkdir -p "$RESOURCE_RESULTS_DIR"

LOADS=("1MBps" "3MBps" "6MBps" "10MBps" "15MBps")
BROKERS=(
    "kafka:$DRIVERS_DIR/kafka/kafka-throughput.yaml"
    "rabbitmq:$DRIVERS_DIR/rabbitmq/rabbitmq.yaml"
)

echo "============================================================"
echo " Resource Utilization Experiment (CPU + Memory)"
echo " Brokers : ${#BROKERS[@]}  |  Load Levels : ${#LOADS[@]}"
echo " Est. time: ~60 minutes"
echo "============================================================"
echo ""

for broker_entry in "${BROKERS[@]}"; do
    broker="${broker_entry%%:*}"
    driver="${broker_entry##*:}"

    info "Starting suite for $broker..."

    for load in "${LOADS[@]}"; do
        load_lower=$(echo "$load" | tr '[:upper:]' '[:lower:]')
        workload_file="$WL_DIR/latency-${load_lower}.yaml"
        if [[ ! -f "$workload_file" ]]; then
            warn "  Workload $workload_file not found, skipping $load"
            continue
        fi

        monitor_out="$RESOURCE_RESULTS_DIR/${broker}/${load}_resources.json"
        mkdir -p "$(dirname "$monitor_out")"

        info "--- Running $broker @ $load ---"
        
        # Start monitor in background
        "$PYTHON_BIN" "$MONITOR_SCRIPT" \
            --process "$broker" \
            --interval 1 \
            --output "$monitor_out" \
            --label "$load" \
            --duration 0 &
        
        MONITOR_PID=$!
        
        # Give monitor a moment to find the process
        sleep 3
        
        # Run benchmark (using the common run_benchmark function which handles logs/moving JSON)
        # Note: run_benchmark will wait for OMB to finish.
        set +e
        run_benchmark "resource_${broker}_${load}" "$driver" "$workload_file"
        set -e

        # Stop monitor
        info "Stopping monitor (PID $MONITOR_PID)..."
        kill "$MONITOR_PID" 2>/dev/null || true
        wait "$MONITOR_PID" 2>/dev/null || true

        sleep 10 # cool-down
    done
done

echo "============================================================"
echo " Resource Utilization complete."
echo " Results in: $RESOURCE_RESULTS_DIR"
echo " Generate plots:"
echo "  $PYTHON_BIN analysis/plot_resources.py --results-dir $RESOURCE_RESULTS_DIR --output-dir results/figures"
echo "============================================================"
