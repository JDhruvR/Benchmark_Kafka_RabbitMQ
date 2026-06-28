#!/usr/bin/env bash
# scripts/_common.sh
# Sourced by all run_*.sh scripts. Not executed directly.

# Resolve project root (one level above scripts/)
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

OMB_BIN="$PROJECT_ROOT/omb/bin/benchmark"

RESULTS_DIR="$PROJECT_ROOT/results/raw"
mkdir -p "$RESULTS_DIR"

# If OMB writes the final JSON and then hangs while shutting down,
# force-stop after this many seconds and continue to next benchmark.
OMB_POST_WRITE_GRACE_SECONDS="${OMB_POST_WRITE_GRACE_SECONDS:-30}"

# Colour helpers
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'
info()    { echo -e "${GREEN}[INFO]${NC}  $*"; }
warn()    { echo -e "${YELLOW}[WARN]${NC}  $*"; }
err()     { echo -e "${RED}[ERROR]${NC} $*"; }

check_omb() {
    if [[ ! -f "$OMB_BIN" ]]; then
        err "OMB binary not found at $OMB_BIN"
        err "Run: bash setup/omb_build.sh"
        exit 1
    fi
}

# run_benchmark EXPERIMENT_NAME DRIVER_YAML WORKLOAD_YAML
# Saves JSON result to results/raw/<name>_<timestamp>.json
run_benchmark() {
    local name="$1"
    local driver="$2"
    local workload="$3"
    local ts
    ts=$(date +%Y%m%d_%H%M%S)
    local out="$RESULTS_DIR/${name}_${ts}.json"

    info "Running: $name"
    info "  Driver:   $driver"
    info "  Workload: $workload"
    info "  Output:   $out"

    local log_file
    log_file="${out%.json}.log"
    local run_dir
    run_dir="$PROJECT_ROOT/omb"
    local started_at
    started_at=$(date +%s)
    local use_sudo=0
    if [[ "${OMB_USE_SUDO:-0}" == "1" ]]; then
        use_sudo=1
    fi
    local cmd_pid=0
    local wrote_result=0
    local wrote_result_at=0
    local forced_stop=0

    if [[ "$use_sudo" -eq 1 ]]; then
        (
            cd "$run_dir"
            if sudo -n true 2>/dev/null; then
                sudo -n "$OMB_BIN" \
                    --drivers "$driver" \
                    "$workload"
            else
                sudo "$OMB_BIN" \
                    --drivers "$driver" \
                    "$workload"
            fi
        ) 2>&1 | tee "$log_file" &
    else
        (
            cd "$run_dir"
            "$OMB_BIN" \
                --drivers "$driver" \
                "$workload"
        ) 2>&1 | tee "$log_file" &
    fi
    cmd_pid=$!

    while kill -0 "$cmd_pid" 2>/dev/null; do
        if [[ "$wrote_result" -eq 0 ]] && grep -q "Writing test result into" "$log_file"; then
            wrote_result=1
            wrote_result_at=$(date +%s)
            warn "  OMB wrote JSON result; waiting up to ${OMB_POST_WRITE_GRACE_SECONDS}s for clean exit"
        fi

        if [[ "$wrote_result" -eq 1 ]]; then
            local now
            now=$(date +%s)
            if (( now - wrote_result_at >= OMB_POST_WRITE_GRACE_SECONDS )); then
                warn "  OMB did not exit after writing result; sending TERM"
                kill -TERM "$cmd_pid" 2>/dev/null || true
                pkill -TERM -f 'io.openmessaging.benchmark.Benchmark' 2>/dev/null || true
                sleep 3
                if kill -0 "$cmd_pid" 2>/dev/null; then
                    warn "  OMB still alive; sending KILL"
                    kill -KILL "$cmd_pid" 2>/dev/null || true
                fi
                pkill -KILL -f 'io.openmessaging.benchmark.Benchmark' 2>/dev/null || true
                forced_stop=1
                break
            fi
        fi

        sleep 2
    done

    local cmd_rc
    set +e
    wait "$cmd_pid"
    cmd_rc=$?
    set -e

    if [[ "$forced_stop" -eq 1 ]]; then
        cmd_rc=0
    fi

    # OMB writes results to the current directory; move them
    local generated_json
    generated_json=$(grep -oE 'Writing test result into [^ ]+\.json' "$log_file" | tail -1 | sed 's/.*into //')

    local source_json
    source_json=""
    if [[ -n "$generated_json" && -f "$run_dir/$generated_json" ]]; then
        source_json="$run_dir/$generated_json"
    else
        local newest_json
        newest_json=$(ls -t "$run_dir"/*.json 2>/dev/null | head -1 || true)
        if [[ -n "$newest_json" && -f "$newest_json" ]]; then
            local mtime
            mtime=$(stat -f %m "$newest_json" 2>/dev/null || echo 0)
            if (( mtime >= started_at )); then
                source_json="$newest_json"
            fi
        fi
    fi

    if [[ -n "$source_json" && -f "$source_json" ]]; then
        mv "$source_json" "$out"
        info "  Saved -> $out"
    else
        warn "  No JSON output found - check log at $log_file"
    fi

    if [[ "$cmd_rc" -ne 0 ]]; then
        err "  Benchmark process exited with code $cmd_rc"
        return "$cmd_rc"
    fi

    echo ""
}

check_omb
