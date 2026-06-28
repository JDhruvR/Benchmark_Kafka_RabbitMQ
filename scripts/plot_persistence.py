
import os
import json
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from glob import glob

# --- CONFIGURABLE PATHS ---
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS_BASE = os.path.join(PROJECT_ROOT, "results/raw/persistence")
NO_PERSIST_BASE = os.path.join(PROJECT_ROOT, "results/raw") # Original results
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "results/figures")
FRONTEND_DIR = os.path.join(PROJECT_ROOT, "frontend/public/plots")

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(FRONTEND_DIR, exist_ok=True)

def get_latest_json(pattern):
    files = glob(pattern)
    if not files:
        return None
    return max(files, key=os.path.getmtime)

def load_result(path):
    if not path or not os.path.exists(path):
        return None
    with open(path, 'r') as f:
        return json.load(f)

def get_throughput(data):
    if not data: return 0, 0
    rates = data.get("publishRate", [])
    avg_rate = np.mean(rates) if rates else 0
    msg_size = data.get("messageSize", 1024)
    throughput_mb = (avg_rate * msg_size) / (1024 * 1024)
    return avg_rate, throughput_mb

def save_plots(filename):
    plt.savefig(os.path.join(OUTPUT_DIR, filename))
    plt.savefig(os.path.join(FRONTEND_DIR, filename))
    plt.close()

def plot_persistence_comparison():
    sizes = ["10b", "100b", "1kb", "10kb", "50kb", "100kb"]
    brokers = ["kafka", "rabbitmq"]
    
    results = {b: {"persist": [], "no_persist": []} for b in brokers}
    
    for b in brokers:
        for s in sizes:
            # Persistent
            p_data = load_result(get_latest_json(os.path.join(RESULTS_BASE, f"{b}/persistence_{b}_{s}_*.json")))
            p_rate, p_mb = get_throughput(p_data)
            results[b]["persist"].append((p_rate, p_mb))
            
            # No-Persist (from baseline)
            np_data = load_result(get_latest_json(os.path.join(NO_PERSIST_BASE, f"spsc_throughput_{b}_{s}*.json")))
            np_rate, np_mb = get_throughput(np_data)
            results[b]["no_persist"].append((np_rate, np_mb))

    # Plot Throughput MB/s
    plt.figure(figsize=(10, 6))
    for b in brokers:
        color = 'red' if b == 'kafka' else 'gold'
        label_b = 'Kafka' if b == 'kafka' else 'RabbitMQ'
        plt.plot(sizes, [r[1] for r in results[b]["no_persist"]], 'o-', color=color, label=f'{label_b} No-Persist')
        plt.plot(sizes, [r[1] for r in results[b]["persist"]], 'o--', color=color, label=f'{label_b} Persist')
    
    plt.yscale('log')
    plt.xlabel('Message Size')
    plt.ylabel('Throughput (MB/s) - Log Scale')
    plt.title('Impact of Persistence on Throughput (MB/s)')
    plt.legend()
    plt.grid(True, which="both", ls="-", alpha=0.3)
    save_plots('persistence_throughput_mbps.png')

    # Plot Throughput Events/s
    plt.figure(figsize=(10, 6))
    for b in brokers:
        color = 'blue' if b == 'kafka' else 'orange'
        label_b = 'Kafka' if b == 'kafka' else 'RabbitMQ'
        plt.plot(sizes, [r[0] for r in results[b]["no_persist"]], 's-', color=color, label=f'{label_b} No-Persist')
        plt.plot(sizes, [r[0] for r in results[b]["persist"]], 's--', color=color, label=f'{label_b} Persist')
    
    plt.yscale('log')
    plt.xlabel('Message Size')
    plt.ylabel('Throughput (Events/s) - Log Scale')
    plt.title('Impact of Persistence on Throughput (Events/s)')
    plt.legend()
    plt.grid(True, which="both", ls="-", alpha=0.3)
    save_plots('persistence_throughput_events.png')

    # Plot Overhead (%)
    plt.figure(figsize=(10, 6))
    x = np.arange(len(sizes))
    width = 0.35
    
    k_drop = []
    r_drop = []
    for i in range(len(sizes)):
        knp = results["kafka"]["no_persist"][i][0]
        kp = results["kafka"]["persist"][i][0]
        k_drop.append(100 * (knp - kp) / knp if knp > 0 else 0)
        
        rnp = results["rabbitmq"]["no_persist"][i][0]
        rp = results["rabbitmq"]["persist"][i][0]
        r_drop.append(100 * (rnp - rp) / rnp if rnp > 0 else 0)

    plt.bar(x - width/2, k_drop, width, label='Kafka Overhead', color='red')
    plt.bar(x + width/2, r_drop, width, label='RabbitMQ Overhead', color='gold')
    
    plt.xticks(x, sizes)
    plt.ylabel('Throughput Drop (%)')
    plt.title('Performance Overhead of Persistence')
    plt.legend()
    plt.ylim(0, 100)
    save_plots('persistence_overhead.png')

if __name__ == "__main__":
    plot_persistence_comparison()
    print(f"Persistence plots generated in {OUTPUT_DIR} and {FRONTEND_DIR}")
