# Resource Utilization Monitoring
## Files
- `monitor.py`          — samples CPU + memory of a broker process
- `run_with_monitor.sh` — runs one OMB workload + monitor together
- `run_all_loads.sh`    — runs all 5 load levels for both brokers
- `plot_resources.py`   — generates 4 plots from the JSON results

---

## Step 0 — Install dependency

```bash
pip install psutil
```

---

## Step 1 — Verify monitor can find your broker

Start your broker first, then test:

```bash
# For Kafka
python monitor.py --process kafka --interval 1 --output test.json --duration 10 --label test

# For RabbitMQ
python monitor.py --process rabbitmq --interval 1 --output test.json --duration 10 --label test
```

You should see live output like:
```
[monitor] Found PID 12345. Sampling every 1.0s for 10s → test.json
  t=   10s  CPU= 12.3%  RSS=  342.1 MB
```

If it says "Could not find process", check what the process is actually called:
```bash
ps aux | grep -i kafka
ps aux | grep -i rabbit
```
Then edit PROCESS_PATTERNS in monitor.py to match.

---

## Step 2 — Run a single experiment manually

This is the safest way to start. Run your broker, then in a second terminal:

```bash
# Terminal 1 — start monitor
python monitor.py \
    --process kafka \
    --interval 1 \
    --output resource_results/kafka/1MBps_resources.json \
    --label 1MBps \
    --duration 0    # 0 = run until you Ctrl+C

# Terminal 2 — run OMB as you normally would
# (start your OMB benchmark command here)
# When OMB finishes, go back to Terminal 1 and press Ctrl+C
```

---

## Step 3 — Run with the helper script (both in parallel)

```bash
chmod +x run_with_monitor.sh

# Single load level
./run_with_monitor.sh kafka 1MBps /path/to/workloads/1mbps.yaml
./run_with_monitor.sh rabbitmq 1MBps /path/to/workloads/1mbps.yaml

# All 5 load levels for one broker
for load in 1MBps 3MBps 6MBps 10MBps 15MBps; do
    ./run_with_monitor.sh kafka $load /path/to/workloads/${load,,}.yaml
    sleep 15
done
```

---

## Step 4 — Run everything automatically

Edit the paths at the top of run_all_loads.sh to match your setup:
```bash
WORKLOADS_DIR="$HOME/openmessaging-benchmark/workloads"
KAFKA_START_CMD="..."
KAFKA_STOP_CMD="..."
```

Then:
```bash
chmod +x run_all_loads.sh
./run_all_loads.sh
```

---

## Step 5 — Plot the results

```bash
python plot_resources.py \
    --results-dir ./resource_results \
    --output-dir  ./plots
```

This produces 4 files in ./plots/:
- `cpu_vs_load.png`       — bar chart of mean CPU per broker per load
- `memory_vs_load.png`    — bar chart of mean RSS per broker per load
- `cpu_timeseries.png`    — CPU over time for each load level
- `resource_summary.png`  — 2x2 grid: CPU mean, CPU peak, RSS mean, RSS peak

---

## Expected Results Directory Structure

```
resource_results/
    kafka/
        1MBps_resources.json
        3MBps_resources.json
        6MBps_resources.json
        10MBps_resources.json
        15MBps_resources.json
    rabbitmq/
        1MBps_resources.json
        ...
```

Each JSON file contains:
```json
{
  "broker": "kafka",
  "label": "1MBps",
  "pid": 12345,
  "summary": {
    "cpu_mean": 12.3,
    "cpu_max": 45.6,
    "rss_mean_mb": 342.1,
    "rss_max_mb": 398.4
  },
  "samples": [
    {"elapsed_s": 0.0, "cpu_percent": 5.2, "rss_mb": 330.1, ...},
    ...
  ]
}
```

---

## Troubleshooting

**Monitor finds the wrong process:**
Edit PROCESS_PATTERNS in monitor.py. Add more specific strings from your `ps aux` output.

**CPU always reads 0.0:**
psutil's first cpu_percent() call always returns 0. The script handles this by priming the counter on startup, but if you still see zeros, increase --interval to 2.

**OMB finishes before monitor is ready:**
Add `sleep 5` before your OMB command in run_with_monitor.sh.

**Permission denied on process:**
Run with sudo, or check that the broker is owned by your user.
