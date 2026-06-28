#!/usr/bin/env bash
# setup/omb_build.sh
# Clones the OpenMessaging Benchmark fork used by the original paper and builds it.

set -euo pipefail

REPO_URL="https://github.com/rokinmaharjan/openmessaging.git"
OMB_DIR="$(dirname "$0")/../omb"

echo "============================================================"
echo " Building OpenMessaging Benchmark Framework"
echo "============================================================"

if [[ -d "$OMB_DIR/.git" ]]; then
    echo "[INFO] OMB repo already cloned at $OMB_DIR — pulling latest."
    git -C "$OMB_DIR" pull --ff-only
else
    echo "[CLONE] $REPO_URL → $OMB_DIR"
    git clone "$REPO_URL" "$OMB_DIR"
fi

echo ""
echo "[BUILD] Running Maven (this takes ~2 minutes on first run)…"
cd "$OMB_DIR"
mvn clean install -DskipTests -q

echo ""
echo "[LINK] Creating convenience symlinks in project root…"
SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

# Symlink the built binary so scripts can call ./omb/bin/benchmark directly
ln -sf "$OMB_DIR/package/target/openmessaging-benchmark-0.0.1-SNAPSHOT-bin/bin/benchmark" \
    "$SCRIPT_DIR/omb_benchmark" 2>/dev/null || true

echo ""
echo "============================================================"
echo " OMB build complete."
echo " Binary: $OMB_DIR/package/target/openmessaging-benchmark-0.0.1-SNAPSHOT-bin/bin/benchmark"
echo " Test:   ./omb_benchmark --help"
echo "============================================================"
