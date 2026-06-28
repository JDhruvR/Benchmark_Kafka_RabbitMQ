#!/usr/bin/env bash
# setup/verify.sh
# Starts Kafka and RabbitMQ (if not running) and performs a basic health check.

set -euo pipefail

PASS=0
FAIL=0

ok()   { echo "  [OK]  $1"; ((PASS++)); }
fail() { echo "  [FAIL] $1"; ((FAIL++)); }

# ---------- start helpers ----------------------------------------------------
start_kafka() {
    # Homebrew service wraps both Zookeeper and Kafka
    echo "[START] Zookeeper…"
    brew services start zookeeper 2>/dev/null || true
    sleep 2
    echo "[START] Kafka…"
    brew services start kafka 2>/dev/null || true
    sleep 4
}

start_rabbitmq() {
    echo "[START] RabbitMQ…"
    brew services start rabbitmq 2>/dev/null || true
    sleep 3
}

# ---------- check helpers ----------------------------------------------------
check_port() {
    local name="$1" host="$2" port="$3"
    if nc -z "$host" "$port" 2>/dev/null; then
        ok "$name is reachable on $host:$port"
    else
        fail "$name NOT reachable on $host:$port"
    fi
}

# ---------- main -------------------------------------------------------------
echo "============================================================"
echo " MQ Benchmark — Service Verification"
echo "============================================================"

echo ""
echo "--- Starting services (safe to run if already up) ---"
start_zookeeper_if_needed() {
    if ! nc -z localhost 2181 2>/dev/null; then start_kafka; fi
}
start_zookeeper_if_needed

if ! nc -z localhost 5672 2>/dev/null; then start_rabbitmq; fi

echo ""
echo "--- Health Checks ---"
echo "  [OK]  Zookeeper skipped (KRaft mode)"
check_port "Kafka"      localhost 9092
check_port "RabbitMQ"   localhost 5672

# RabbitMQ management API (optional, enabled by default on Homebrew install)
if curl -s -o /dev/null -w "%{http_code}" http://guest:guest@localhost:15672/api/overview 2>/dev/null | grep -q "200"; then
    ok "RabbitMQ management API (port 15672)"
fi

echo ""
echo "============================================================"
echo " Results: ${PASS} passed / ${FAIL} failed"
if [[ $FAIL -gt 0 ]]; then
    echo " [ACTION] Check 'brew services list' for failed services."
    exit 1
fi
echo " Kafka and RabbitMQ are up. You are ready to run benchmarks."
echo "============================================================"
