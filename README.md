# MQ Benchmark (Kafka vs RabbitMQ)

This repository is focused on reproducing and extending the SSP paper benchmark with only two brokers:
- Apache Kafka
- RabbitMQ

Primary metrics:
- Throughput
- Latency

Primary experiment goals:
1. Scaling across cores (`workloads/core-scaling`, `scripts/run_core_scaling.sh`)
2. Concurrency impact (`workloads/mpmc`, `scripts/run_mpmc.sh`)
3. Message size impact (`workloads/spsc`, `scripts/run_spsc_throughput.sh`)
4. Resource Utilization (`scripts/run_resource_utilization.sh`)
5. Explain Kafka performance gap (`analysis/perf_root_cause.py`)

## Directory layout

```text
mq-benchmark/
├── analysis/
│   ├── plot_throughput.py
│   ├── plot_latency.py
│   ├── plot_mpmc_scaling.py
│   ├── plot_core_scaling.py
│   ├── perf_root_cause.py
│   └── utils/
├── drivers/
│   ├── kafka/
│   └── rabbitmq/
├── scripts/
│   ├── run_spsc_throughput.sh
│   ├── run_spsc_latency.sh
│   ├── run_mpmc.sh
│   ├── run_core_scaling.sh
│   ├── run_resource_utilization.sh
│   ├── run_clean.sh
│   ├── monitor.py
│   └── run_all.sh
├── setup/
│   ├── install.sh
│   ├── verify.sh
│   ├── brokers.sh
│   └── omb_build.sh
├── workloads/
│   ├── spsc/
│   ├── mpmc/
│   ├── core-scaling/
│   └── generate_workloads.py
└── results/
    ├── raw/
    └── figures/
```

## Quick start

```bash
bash setup/install.sh
bash setup/omb_build.sh
bash setup/verify.sh
```

Run all benchmark suites:

```bash
bash scripts/run_all.sh
```

Or run only one suite:

```bash
bash scripts/run_spsc_throughput.sh
bash scripts/run_spsc_latency.sh
bash scripts/run_mpmc.sh
bash scripts/run_core_scaling.sh
bash scripts/run_resource_utilization.sh
```

Generate analysis figures:

```bash
python3 analysis/plot_throughput.py
python3 analysis/plot_latency.py
python3 analysis/plot_mpmc_scaling.py
python3 analysis/plot_core_scaling.py
python3 analysis/plot_resources.py --results-dir results/resources --output-dir results/figures
python3 analysis/perf_root_cause.py
```

## Notes

- The SSP reference paper is expected at `/Users/rakshith/Downloads/ssp_paper.pdf`.
- `analysis/perf_root_cause.py` is the script that quantifies and explains why Kafka can outperform RabbitMQ by very large factors under some workloads.
