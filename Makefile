PYTHON ?= 3.13
UV ?= $(if $(wildcard .venv/bin/uv),$(abspath .venv/bin/uv),uv)
IMAGE ?= genomicc-app:local
PORT ?= 8501

.PHONY: install venv run test check build container clean

install:
	"$(UV)" sync --locked --inexact --python "$(PYTHON)"

venv: install

run:
	cd app && "$(UV)" run --locked --no-dev --python "$(PYTHON)" python -m streamlit run app.py --server.address=127.0.0.1 --server.port=$(PORT)

test:
	cd app && "$(UV)" run --locked --python "$(PYTHON)" python -m pytest -q

check: test

build:
	docker build -t $(IMAGE) .

container:
	docker run --rm -p 127.0.0.1:$(PORT):8501 $(IMAGE)

clean:
	find app -type d \( -name __pycache__ -o -name .pytest_cache \) -prune -exec rm -rf {} +
	rm -rf __pycache__ .pytest_cache
