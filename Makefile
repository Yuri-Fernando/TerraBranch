.PHONY: install test lint demo benchmark docker-demo

install:
	python -m pip install -e ".[dev]"

test:
	python -m pytest

lint:
	python -m ruff check src tests

demo:
	python -m terrabench demo --output outputs/demo

benchmark:
	python -m terrabench benchmark run --suite smoke

docker-demo:
	docker compose run --rm terrabench

