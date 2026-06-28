#!/usr/bin/env bash
# scratch/fix_rabbitmq_1mbps.sh
set -euo pipefail
PROJECT_ROOT=$(pwd)
source scripts/_common.sh

BROKER="rabbitmq"
LOAD="1MBps"
DRIVER="$PROJECT_ROOT/drivers/rabbitmq/rabbitmq.yaml"
WORKLOAD="$PROJECT_ROOT/workloads/spsc/latency-1mbps.yaml"
MONITOR_SCRIPT="$PROJECT_ROOT/scripts/monitor.py"
PYTHON_BIN="$PROJECT_ROOT/.venv/bin/python3"
RESOURCE_RESULTS_DIR="$PROJECT_ROOT/results/resources"
MONITOR_OUT="$RESOURCE_RESULTS_DIR/${BROKER}/${LOAD}_resources.json"

info "Re-running $BROKER @ $LOAD to fix resource data..."
"$PYTHON_BIN" "$MONITOR_SCRIPT" --process "$BROKER" --interval 1 --output "$MONITOR_OUT" --label "$LOAD" --duration 0 &
MONITOR_PID=$!

info "Sleeping 10s for broker settling..."
sleep 10

set +e
run_benchmark "resource_${BROKER}_${LOAD}_fixed" "$DRIVER" "$WORKLOAD"
set -e

kill "$MONITOR_PID" 2>/dev/null || true
wait "$MONITOR_PID" 2>/dev/null || true
info "Fixed data written to $MONITOR_OUT"
