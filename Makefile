# Makefile - MQ benchmark (Kafka vs RabbitMQ)

.PHONY: setup verify workloads run run-all run-throughput run-latency run-mpmc run-cores plots root-cause dashboard clean clean-all

PYTHON := python3
SCRIPTS := scripts
ANALYSIS := analysis

setup:
	@echo "==> Installing dependencies and preparing brokers..."
	bash setup/install.sh
	bash setup/omb_build.sh

verify:
	@echo "==> Verifying Kafka and RabbitMQ services..."
	bash setup/verify.sh

workloads:
	@echo "==> Regenerating workload YAML files..."
	$(PYTHON) workloads/generate_workloads.py

run:
	@echo "==> Running smart benchmark suite (skips completed)..."
	bash $(SCRIPTS)/run_clean.sh

run-all:
	@echo "==> Running full experiment suite..."
	bash $(SCRIPTS)/run_all.sh

run-throughput:
	bash $(SCRIPTS)/run_spsc_throughput.sh

run-latency:
	bash $(SCRIPTS)/run_spsc_latency.sh

run-mpmc:
	bash $(SCRIPTS)/run_mpmc.sh

run-cores:
	bash $(SCRIPTS)/run_core_scaling.sh

plots: results/figures
	@echo "==> Generating figures from results/raw/..."
	$(PYTHON) $(ANALYSIS)/plot_throughput.py
	$(PYTHON) $(ANALYSIS)/plot_latency.py
	$(PYTHON) $(ANALYSIS)/plot_mpmc_scaling.py
	$(PYTHON) $(ANALYSIS)/plot_core_scaling.py

root-cause:
	@echo "==> Generating Kafka vs RabbitMQ root-cause analysis..."
	$(PYTHON) $(ANALYSIS)/perf_root_cause.py

dashboard:
	@echo "==> Exporting data and starting dashboard..."
	$(PYTHON) $(ANALYSIS)/export_frontend_data.py
	cd frontend && npm run dev

results/figures:
	mkdir -p results/figures

clean:
	rm -rf results/figures/*.png results/figures/*.pdf
	rm -f results/*.md
	find . -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true
	@echo "Cleaned generated figures and reports."

clean-all: clean
	@echo "WARNING: This will delete all raw result JSON/log files."
	@read -p "Are you sure? [y/N] " ans && [ "$$ans" = "y" ] || exit 1
	rm -rf results/raw/*.json results/raw/*.log
	@echo "Cleaned raw results."
