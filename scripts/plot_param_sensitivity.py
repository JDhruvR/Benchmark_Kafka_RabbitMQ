
import os
import json
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from glob import glob

# --- CONFIGURABLE PATHS ---
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS_BASE = os.path.join(PROJECT_ROOT, "results/raw/param")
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

def get_stats(data):
    if not data: return 0, 0, (0, 0, 0)
    rates = data.get("publishRate", [])
    avg_rate = np.mean(rates) if rates else 0
    p50 = data.get("aggregatedPublishLatency50pct", 0)
    p95 = data.get("aggregatedPublishLatency95pct", 0)
    p99 = data.get("aggregatedPublishLatency99pct", 0)
    msg_size = data.get("messageSize", 1024)
    throughput_mb = (avg_rate * msg_size) / (1024 * 1024)
    return avg_rate, throughput_mb, (p50, p95, p99)

def save_plots(filename):
    plt.savefig(os.path.join(OUTPUT_DIR, filename))
    plt.savefig(os.path.join(FRONTEND_DIR, filename))
    plt.close()

def plot_linger():
    values = [0, 5, 25, 100]
    rates = []
    tps = []
    latencies = []
    
    for v in values:
        data = load_result(get_latest_json(os.path.join(RESULTS_BASE, f"linger/param_linger_{v}ms_*.json")))
        rate, tp, lat = get_stats(data)
        rates.append(rate / 1000.0) # k events/s
        tps.append(tp)
        latencies.append(lat)
    
    # Plot Throughput
    fig, ax1 = plt.subplots(figsize=(10, 6))
    ax1.plot(values, rates, 'o-', color='red', label='k events/s')
    ax1.set_xlabel('linger.ms')
    ax1.set_ylabel('Throughput (k events/s)', color='red')
    ax1.tick_params(axis='y', labelcolor='red')
    
    ax2 = ax1.twinx()
    ax2.plot(values, tps, 's--', color='darkred', label='MB/s')
    ax2.set_ylabel('Throughput (MB/s)', color='darkred')
    ax2.tick_params(axis='y', labelcolor='darkred')
    
    plt.title('Kafka Parameter Sensitivity: linger.ms vs Throughput')
    fig.tight_layout()
    plt.figtext(0.5, 0.01, "Kafka only. RabbitMQ does not expose equivalent producer batching parameters.", ha="center", fontsize=8)
    save_plots('param_linger_throughput.png')
    
    # Plot Latency
    plt.figure(figsize=(10, 6))
    p50 = [l[0] for l in latencies]
    p95 = [l[1] for l in latencies]
    p99 = [l[2] for l in latencies]
    plt.plot(values, p50, 'o-', label='P50')
    plt.plot(values, p95, 's-', label='P95')
    plt.plot(values, p99, '^-', label='P99')
    plt.yscale('log')
    plt.xlabel('linger.ms')
    plt.ylabel('Latency (ms) - Log Scale')
    plt.title('Kafka Parameter Sensitivity: linger.ms vs Latency')
    plt.legend()
    plt.grid(True, which="both", ls="-", alpha=0.5)
    plt.figtext(0.5, 0.01, "Kafka only. RabbitMQ does not expose equivalent producer batching parameters.", ha="center", fontsize=8)
    save_plots('param_linger_latency.png')

def plot_batch():
    labels = ["16kb", "64kb", "256kb", "1mb"]
    rates = []
    tps = []
    latencies = []
    
    for l in labels:
        data = load_result(get_latest_json(os.path.join(RESULTS_BASE, f"batch/param_batch_{l}_*.json")))
        rate, tp, lat = get_stats(data)
        rates.append(rate / 1000.0)
        tps.append(tp)
        latencies.append(lat)
    
    # Plot Throughput
    fig, ax1 = plt.subplots(figsize=(10, 6))
    ax1.plot(labels, rates, 'o-', color='blue', label='k events/s')
    ax1.set_xlabel('batch.size')
    ax1.set_ylabel('Throughput (k events/s)', color='blue')
    ax1.tick_params(axis='y', labelcolor='blue')
    
    ax2 = ax1.twinx()
    ax2.plot(labels, tps, 's--', color='darkblue', label='MB/s')
    ax2.set_ylabel('Throughput (MB/s)', color='darkblue')
    ax2.tick_params(axis='y', labelcolor='darkblue')
    
    plt.title('Kafka Parameter Sensitivity: batch.size vs Throughput')
    fig.tight_layout()
    plt.figtext(0.5, 0.01, "Kafka only. RabbitMQ does not expose equivalent producer batching parameters.", ha="center", fontsize=8)
    save_plots('param_batch_throughput.png')
    
    # Plot Latency
    plt.figure(figsize=(10, 6))
    p50 = [l[0] for l in latencies]
    p95 = [l[1] for l in latencies]
    p99 = [l[2] for l in latencies]
    plt.plot(labels, p50, 'o-', label='P50')
    plt.plot(labels, p95, 's-', label='P95')
    plt.plot(labels, p99, '^-', label='P99')
    plt.yscale('log')
    plt.xlabel('batch.size')
    plt.ylabel('Latency (ms) - Log Scale')
    plt.title('Kafka Parameter Sensitivity: batch.size vs Latency')
    plt.legend()
    plt.grid(True, which="both", ls="-", alpha=0.5)
    plt.figtext(0.5, 0.01, "Kafka only. RabbitMQ does not expose equivalent producer batching parameters.", ha="center", fontsize=8)
    save_plots('param_batch_latency.png')

def plot_acks():
    labels = ["0", "1", "all"]
    rates = []
    p99s = []
    
    for l in labels:
        data = load_result(get_latest_json(os.path.join(RESULTS_BASE, f"acks/param_acks_{l}_*.json")))
        rate, tp, lat = get_stats(data)
        rates.append(rate / 1000.0)
        p99s.append(lat[2])
    
    x = np.arange(len(labels))
    width = 0.35
    
    fig, ax1 = plt.subplots(figsize=(10, 6))
    ax1.bar(x - width/2, rates, width, label='Throughput (k events/s)', color='red')
    ax1.set_xlabel('acks')
    ax1.set_ylabel('Throughput (k events/s)', color='red')
    ax1.tick_params(axis='y', labelcolor='red')
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    
    ax2 = ax1.twinx()
    ax2.bar(x + width/2, p99s, width, label='P99 Latency (ms)', color='lightcoral')
    ax2.set_ylabel('P99 Latency (ms)', color='darkred')
    ax2.tick_params(axis='y', labelcolor='darkred')
    
    plt.title('Kafka Parameter Sensitivity: acks Tradeoff')
    plt.figtext(0.5, 0.01, "Kafka only. RabbitMQ does not expose equivalent producer batching parameters.", ha="center", fontsize=8)
    save_plots('param_acks_comparison.png')

def plot_heatmap():
    lingers = [0, 5, 25, 100]
    batches = ["16kb", "64kb", "256kb", "1mb"]
    grid = np.zeros((len(batches), len(lingers)))
    
    for i, b in enumerate(batches):
        for j, l in enumerate(lingers):
            data = load_result(get_latest_json(os.path.join(RESULTS_BASE, f"heatmap/param_heatmap_l{l}_b{b}_*.json")))
            rate, _, _ = get_stats(data)
            grid[i, j] = rate / 1000.0
            
    plt.figure(figsize=(10, 8))
    plt.imshow(grid, cmap='Reds', aspect='auto', origin='lower')
    plt.colorbar(label='Throughput (k events/s)')
    
    plt.xticks(np.arange(len(lingers)), lingers)
    plt.yticks(np.arange(len(batches)), batches)
    plt.xlabel('linger.ms')
    plt.ylabel('batch.size')
    plt.title('Kafka Parameter Sensitivity: linger.ms vs batch.size Heatmap')
    
    for i in range(len(batches)):
        for j in range(len(lingers)):
            plt.text(j, i, f"{grid[i, j]:.1f}", ha="center", va="center", color="black" if grid[i, j] < grid.max()/2 else "white")
            
    plt.figtext(0.5, 0.01, "Kafka only. RabbitMQ does not expose equivalent producer batching parameters.", ha="center", fontsize=8)
    save_plots('param_heatmap.png')

if __name__ == "__main__":
    plot_linger()
    plot_batch()
    plot_acks()
    plot_heatmap()
    print(f"Parameter sensitivity plots generated in {OUTPUT_DIR} and {FRONTEND_DIR}")
