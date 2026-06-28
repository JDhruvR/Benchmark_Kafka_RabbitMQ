#!/usr/bin/env bash
# setup/install.sh
# Installs Kafka and RabbitMQ via Homebrew (macOS, no Docker).
# Versions match the original paper where possible.

set -euo pipefail

echo "============================================================"
echo " MQ Benchmark — Broker Installation"
echo "============================================================"

# ---------- helpers ----------------------------------------------------------
require_brew() {
    if ! command -v brew &>/dev/null; then
        echo "[ERROR] Homebrew not found. Install from https://brew.sh first."
        exit 1
    fi
}

brew_install_or_upgrade() {
    local pkg="$1"
    if brew list "$pkg" &>/dev/null; then
        echo "[INFO] $pkg already installed — skipping."
    else
        echo "[INSTALL] $pkg"
        brew install "$pkg"
    fi
}

# ---------- Java & Maven (required by OMB) -----------------------------------
require_brew

echo ""
echo "--- Java & Maven ---"
brew_install_or_upgrade openjdk@17
brew_install_or_upgrade maven

# Make Java 17 active for this shell (Homebrew shims may not be on PATH yet)
if [[ -d "/opt/homebrew/opt/openjdk@17/bin" ]]; then
    export PATH="/opt/homebrew/opt/openjdk@17/bin:$PATH"
elif [[ -d "/usr/local/opt/openjdk@17/bin" ]]; then
    export PATH="/usr/local/opt/openjdk@17/bin:$PATH"
fi
java -version

# ---------- Kafka (includes Zookeeper) ---------------------------------------
echo ""
echo "--- Apache Kafka ---"
brew_install_or_upgrade kafka
# Homebrew installs kafka 3.x; confirm version
kafka-topics.sh --version 2>/dev/null || true

# ---------- RabbitMQ ---------------------------------------------------------
echo ""
echo "--- RabbitMQ ---"
brew_install_or_upgrade rabbitmq

# ---------- Python deps -------------------------------------------------------
echo ""
echo "--- Python dependencies ---"
if ! command -v python3 &>/dev/null; then
    brew_install_or_upgrade python
fi
pip3 install -r "$(dirname "$0")/../analysis/requirements.txt" --quiet

echo ""
echo "============================================================"
echo " Installation complete."
echo " Next: bash setup/verify.sh   (start & health-check brokers)"
echo "       bash setup/omb_build.sh (build the benchmark framework)"
echo "============================================================"
