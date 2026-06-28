#!/usr/bin/env python3
"""
monitor.py — Sample CPU and memory of a broker process during a benchmark run.

Usage:
    python monitor.py --process kafka --interval 1 --output results/kafka_1mbps.json --duration 300
    python monitor.py --process rabbitmq --interval 1 --output results/rabbit_1mbps.json --duration 300

The script finds the broker process by name, samples it every --interval seconds,
and writes a JSON file with a time-series of CPU % and RSS memory (MB).
"""

import argparse
import json
import os
import signal
import sys
import time

import psutil


# Process name fragments to search for
PROCESS_PATTERNS = {
    "kafka": ["kafka.Kafka"],
    "rabbitmq": ["beam.smp"],
    "pulsar": ["pulsar.broker"],
}


def find_broker_process(broker: str) -> psutil.Process | None:
    patterns = PROCESS_PATTERNS.get(broker, [broker])
    for proc in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            cmdline = " ".join(proc.info["cmdline"] or [])
            name = proc.info["name"] or ""
            for pattern in patterns:
                if pattern.lower() in cmdline.lower() or pattern.lower() in name.lower():
                    return proc
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return None


def sample_process(proc: psutil.Process) -> dict:
    try:
        with proc.oneshot():
            cpu = proc.cpu_percent(interval=None)
            mem = proc.memory_info()
            threads = proc.num_threads()
        return {
            "cpu_percent": cpu,
            "rss_mb": mem.rss / 1024 / 1024,
            "vms_mb": mem.vms / 1024 / 1024,
            "threads": threads,
        }
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return None


def main():
    parser = argparse.ArgumentParser(description="Monitor broker resource usage")
    parser.add_argument("--process", required=True, choices=list(PROCESS_PATTERNS.keys()),
                        help="Which broker to monitor")
    parser.add_argument("--interval", type=float, default=1.0,
                        help="Sampling interval in seconds (default: 1)")
    parser.add_argument("--duration", type=int, default=300,
                        help="How long to monitor in seconds (default: 300). "
                             "Set to 0 to run until SIGINT.")
    parser.add_argument("--output", required=True,
                        help="Output JSON file path")
    parser.add_argument("--label", default="",
                        help="Optional label stored in output (e.g. '1MBps')")
    args = parser.parse_args()

    os.makedirs(os.path.dirname(args.output) if os.path.dirname(args.output) else ".", exist_ok=True)

    print(f"[monitor] Looking for {args.process} process...", flush=True)
    proc = find_broker_process(args.process)
    if proc is None:
        print(f"[monitor] ERROR: Could not find {args.process} process. Is the broker running?")
        sys.exit(1)

    print(f"[monitor] Found PID {proc.pid}. Sampling every {args.interval}s "
          f"for {args.duration if args.duration > 0 else '∞'}s → {args.output}", flush=True)

    # Prime the CPU counter (first call always returns 0.0)
    proc.cpu_percent(interval=None)

    samples = []
    start_time = time.time()
    stopped = False

    def _stop(sig, frame):
        nonlocal stopped
        stopped = True

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    try:
        while not stopped:
            elapsed = time.time() - start_time
            if args.duration > 0 and elapsed >= args.duration:
                break

            s = sample_process(proc)
            if s is None:
                print(f"[monitor] Process {proc.pid} disappeared at t={elapsed:.1f}s. Stopping.")
                break

            s["elapsed_s"] = round(elapsed, 2)
            samples.append(s)

            # Print live summary every 10 samples
            if len(samples) % 10 == 0:
                print(f"  t={elapsed:5.0f}s  CPU={s['cpu_percent']:5.1f}%  "
                      f"RSS={s['rss_mb']:7.1f} MB", flush=True)

            time.sleep(args.interval)

    finally:
        result = {
            "broker": args.process,
            "label": args.label,
            "pid": proc.pid,
            "interval_s": args.interval,
            "duration_s": round(time.time() - start_time, 1),
            "n_samples": len(samples),
            "summary": {
                "cpu_mean": round(sum(s["cpu_percent"] for s in samples) / len(samples), 2) if samples else 0,
                "cpu_max": round(max(s["cpu_percent"] for s in samples), 2) if samples else 0,
                "rss_mean_mb": round(sum(s["rss_mb"] for s in samples) / len(samples), 1) if samples else 0,
                "rss_max_mb": round(max(s["rss_mb"] for s in samples), 1) if samples else 0,
            },
            "samples": samples,
        }

        with open(args.output, "w") as f:
            json.dump(result, f, indent=2)

        print(f"\n[monitor] Done. {len(samples)} samples written to {args.output}")
        print(f"  CPU mean={result['summary']['cpu_mean']}%  max={result['summary']['cpu_max']}%")
        print(f"  RSS mean={result['summary']['rss_mean_mb']} MB  max={result['summary']['rss_max_mb']} MB")


if __name__ == "__main__":
    main()
