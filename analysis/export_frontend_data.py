import json
import os
import sys
from pathlib import Path

# Add analysis directory to path to import utils
sys.path.insert(0, str(Path(__file__).parent))
from utils.parse_omb import load_results_dir

def export_data():
    results = {
        "throughput": {"kafka": [], "rabbitmq": []},
        "latency": {"kafka": [], "rabbitmq": []},
        "mpmc": {"kafka": [], "rabbitmq": []},
        "core_scaling": {"kafka": [], "rabbitmq": []}
    }

    # 1. SPSC Throughput
    df_throughput = load_results_dir("results/raw/", prefix="spsc_throughput")
    if not df_throughput.empty:
        for _, row in df_throughput.iterrows():
            broker = row.get("broker")
            if broker in results["throughput"]:
                results["throughput"][broker].append({
                    "msg_label": row.get("msg_label"),
                    "max_pub_rate": row.get("max_pub_rate"),
                    "avg_mbps": row.get("avg_mbps")
                })

    # 2. SPSC Latency
    df_latency = load_results_dir("results/raw/", prefix="spsc_latency")
    if not df_latency.empty:
        for _, row in df_latency.iterrows():
            broker = row.get("broker")
            name = row.get("name", "")
            # extract load from name
            load = None
            for l in [1, 3, 6, 10, 15]:
                if f"{l}mbps" in name.lower():
                    load = f"{l} MBps"
                    break
            if broker in results["latency"] and load:
                results["latency"][broker].append({
                    "load": load,
                    "lat_p50": row.get("lat_p50"),
                    "lat_p95": row.get("lat_p95"),
                    "lat_p99": row.get("lat_p99"),
                    "lat_p999": row.get("lat_p999"),
                    "lat_p9999": row.get("lat_p9999")
                })

    # 3. MPMC Scaling
    df_mpmc = load_results_dir("results/raw/", prefix="mpmc")
    if not df_mpmc.empty:
        for _, row in df_mpmc.iterrows():
            broker = row.get("broker")
            name = row.get("name", "")
            # extract topology
            topology = None
            for t in ["1p1c", "2p2c", "4p4c", "8p8c"]:
                if t in name.lower():
                    topology = t.upper()
                    break
            if broker in results["mpmc"] and topology:
                results["mpmc"][broker].append({
                    "topology": topology,
                    "avg_pub_rate": row.get("avg_pub_rate"),
                    "avg_mbps": row.get("avg_mbps"),
                    "lat_p50": row.get("lat_p50"),
                    "lat_p99": row.get("lat_p99")
                })

    # 4. Core Scaling
    df_cores = load_results_dir("results/raw/", prefix="core_scaling")
    if not df_cores.empty:
        for _, row in df_cores.iterrows():
            broker = row.get("broker")
            name = row.get("name", "")
            # extract threads
            threads = None
            for t in ["1t", "2t", "4t", "8t"]:
                if t in name.lower():
                    threads = t.upper()
                    break
            if broker in results["core_scaling"] and threads:
                results["core_scaling"][broker].append({
                    "threads": threads,
                    "avg_pub_rate": row.get("avg_pub_rate")
                })

    # Save to frontend directory
    out_dir = Path("frontend/public")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "data.json"
    
    with open(out_file, "w") as f:
        json.dump(results, f, indent=2)
    
    print(f"Successfully exported data to {out_file}")

if __name__ == "__main__":
    export_data()
