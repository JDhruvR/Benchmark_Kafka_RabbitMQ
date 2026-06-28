# Kafka vs RabbitMQ Root-Cause Notes
Generated: 2026-04-27 15:30

## Quantitative summary
- Median Kafka/RabbitMQ throughput ratio across message sizes: 39.3x
- Peak Kafka/RabbitMQ throughput ratio across message sizes: 67.9x
- Median RabbitMQ/Kafka P50 latency ratio across tested loads: 501.0x (~2 orders of magnitude)

## Why Kafka can be 1-2 orders faster in throughput
1. Kafka batches many messages per request (`batch.size`, `linger.ms`) so fixed syscall/protocol overhead is amortized.
2. Kafka writes to an append-only log and serves consumers sequentially, which is cache- and I/O-friendly.
3. RabbitMQ pays per-message routing/framing and queueing work through AMQP, so small-message overhead dominates faster.
4. Under multi-producer and higher-thread tests, Kafka can spread work via partitions while RabbitMQ tends to hit queue/exchange bottlenecks earlier.

## How this maps to your todo list
- Message sizes: throughput ratio by size is visualized in `root_cause_kafka_vs_rabbitmq.png`.
- Concurrency (multi-producer/multi-consumer): MPMC subplot quantifies scaling behavior.
- Scaling across cores: core-scaling subplot shows thread-level scaling gaps.
- Throughput and latency: top-row plots keep both metrics side by side.
