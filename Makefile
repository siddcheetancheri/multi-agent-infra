.PHONY: venv activate format test
venv:
	python3 -m venv venv

activate:
	@echo "Run: source venv/bin/activate"

format:
	ruff check . --fix

test:
	pytest -q
