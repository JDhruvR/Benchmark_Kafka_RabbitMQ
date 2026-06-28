
import os

def generate():
    workload_template = """# workloads/param/{filename}
name: {name}
topics: 1
partitionsPerTopic: 1
messageSize: 1024
producerRate: 0
producersPerTopic: 1
useRandomizedPayloads: true
randomizedPayloadPoolSize: 1000
subscriptionsPerTopic: 1
consumerPerSubscription: 1
testDurationMinutes: 5
warmupDurationMinutes: 1

# Kafka driver config override section
configurations:
  producerConfig: |
{overrides}
"""

    def write_wl(filename, name, overrides):
        content = workload_template.format(
            filename=filename,
            name=name,
            overrides="\n".join([f"    {k}={v}" for k, v in overrides.items()])
        )
        path = f"workloads/param/{filename}"
        with open(path, "w") as f:
            f.write(content)
        print(f"Created {path}")

    # Set A: linger.ms sweep
    for l in [0, 5, 25, 100]:
        write_wl(f"linger_{l}ms.yaml", f"linger-{l}ms", {"linger.ms": l, "batch.size": 16384})

    # Set B: batch.size sweep
    batches = {16384: "16kb", 65536: "64kb", 262144: "256kb", 1048576: "1mb"}
    for b, label in batches.items():
        write_wl(f"batch_{label}.yaml", f"batch-{label}", {"linger.ms": 0, "batch.size": b})

    # Set C: acks sweep
    for a in ["0", "1", "all"]:
        write_wl(f"acks_{a}.yaml", f"acks-{a}", {"linger.ms": 0, "batch.size": 16384, "acks": a})

    # Heatmap: linger x batch
    for l in [0, 5, 25, 100]:
        for b, label in batches.items():
            write_wl(f"heatmap_l{l}_b{label}.yaml", f"heatmap-l{l}-b{label}", {"linger.ms": l, "batch.size": b})

if __name__ == "__main__":
    generate()
