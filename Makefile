# Run CLI manually (no install)
run:
	PYTHONPATH=src python smanet.py $(ARGS)

# Shortcuts
scan: run ARGS=client scan
get: run ARGS=client get / --host 127.0.0.1
list: run ARGS=client list /
server: run ARGS=server start --config config/example.yaml

# Tests
test:
	PYTHONPATH=src python -m pytest tests/ -v
.PHONY: test run scan get list server
