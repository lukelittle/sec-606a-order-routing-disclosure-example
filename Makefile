.PHONY: help install local-quarter clean test deploy destroy

help:
	@echo "SEC 606(a) Order Routing Disclosure System"
	@echo ""
	@echo "Available targets:"
	@echo "  install         - Install Python dependencies"
	@echo "  generate-data   - Generate synthetic order data"
	@echo "  local-quarter   - Run quarterly report locally (requires YEAR and Q)"
	@echo "  test            - Run unit tests"
	@echo "  deploy          - Deploy infrastructure to AWS"
	@echo "  destroy         - Destroy AWS infrastructure"
	@echo "  clean           - Clean local artifacts"
	@echo ""
	@echo "Example: make local-quarter YEAR=2024 Q=1"

install:
	pip install -r requirements.txt

generate-data:
	python tools/generate_synthetic_data.py --year $(YEAR) --quarter $(Q) --output data/sample_orders.csv

local-quarter:
	@if [ -z "$(YEAR)" ] || [ -z "$(Q)" ]; then \
		echo "Error: YEAR and Q parameters required"; \
		echo "Usage: make local-quarter YEAR=2024 Q=1"; \
		exit 1; \
	fi
	python local/run_report.py --year $(YEAR) --quarter $(Q) --input data/sample_orders.csv --output dist/

test:
	pytest tests/ -v

deploy:
	cd terraform/envs/dev && terraform init && terraform apply

destroy:
	cd terraform/envs/dev && terraform destroy

clean:
	rm -rf dist/
	rm -rf data/*.csv
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
