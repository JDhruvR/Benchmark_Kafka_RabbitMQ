#!/usr/bin/env bash
# setup/brokers.sh
# Convenience wrapper to start or stop both brokers at once.
#
# Usage:
#   bash setup/brokers.sh start
#   bash setup/brokers.sh stop
#   bash setup/brokers.sh restart
#   bash setup/brokers.sh status

set -euo pipefail

ACTION="${1:-status}"

start_all() {
    echo "Starting Zookeeper…"
    brew services start zookeeper 2>/dev/null || true
    sleep 2
    echo "Starting Kafka…"
    brew services start kafka 2>/dev/null || true
    sleep 3
    echo "Starting RabbitMQ…"
    brew services start rabbitmq 2>/dev/null || true
    sleep 2
    echo ""
    echo "All services started. Run: bash setup/verify.sh"
}

stop_all() {
    echo "Stopping Kafka…"
    brew services stop kafka 2>/dev/null || true
    echo "Stopping Zookeeper…"
    brew services stop zookeeper 2>/dev/null || true
    echo "Stopping RabbitMQ…"
    brew services stop rabbitmq 2>/dev/null || true
    echo ""
    echo "All services stopped."
}

status_all() {
    brew services list | grep -E "kafka|zookeeper|rabbitmq" || true
}

case "$ACTION" in
    start)   start_all ;;
    stop)    stop_all ;;
    restart) stop_all; sleep 2; start_all ;;
    status)  status_all ;;
    *)
        echo "Usage: $0 {start|stop|restart|status}"
        exit 1
        ;;
esac
