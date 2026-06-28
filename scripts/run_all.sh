#!/usr/bin/env bash
# scripts/run_all.sh
# Runs the full experiment suite: Kafka vs RabbitMQ
# Total estimated time: ~4.5 hours.
# Each sub-script also works independently.
# Results automatically skip if already completed.

set -euo pipefail
cd "$(dirname "$0")/.."

START=$(date +%s)
echo "============================================================"
echo " MQ Benchmark — Full Experiment Suite (Kafka vs RabbitMQ)"
echo " $(date)"
echo "============================================================"
echo ""

echo ">>> [1/5] SPSC Throughput (baseline — 6 message sizes)"
bash scripts/run_spsc_throughput.sh

echo ">>> [2/5] SPSC Latency (controlled load)"
bash scripts/run_spsc_latency.sh

echo ">>> [3/5] MPMC Scaling (concurrency impact)"
bash scripts/run_mpmc.sh

echo ">>> [4/5] Core/Thread Scaling (parallelism impact)"
bash scripts/run_core_scaling.sh

echo ">>> [5/5] Resource Utilization (CPU + Memory impact)"
bash scripts/run_resource_utilization.sh

END=$(date +%s)
ELAPSED=$(( (END - START) / 60 ))

echo ""
echo "============================================================"
echo " All experiments complete in ${ELAPSED} minutes."
echo ""
echo " Generate analysis plots:"
echo "  python3 analysis/plot_throughput.py"
echo "  python3 analysis/plot_latency.py"
echo "  python3 analysis/plot_mpmc_scaling.py"
echo "  python3 analysis/plot_core_scaling.py"
echo "  python3 analysis/plot_resources.py --results-dir results/resources --output-dir results/figures"
echo "  python3 analysis/perf_root_cause.py"
echo "============================================================"
