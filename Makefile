# Common tasks. `make help` lists them.

# Everything runs in a project virtual environment (.venv), so nothing is installed into
# the system Python (which Homebrew and recent Linux distributions refuse, PEP 668).
BASE_PYTHON ?= python3
VENV        ?= .venv
PYTHON      := $(abspath $(VENV))/bin/python
PORT        ?= 8010
WEB         := studio/web
# The web tests call the Python processor; they find it on this PATH.
VENV_PATH   := PATH="$(abspath $(VENV))/bin:$$PATH"

.DEFAULT_GOAL := help
.PHONY: help env setup setup-studio test test-python test-web check docs docs-serve \
        studio studio-build studio-dev dxf all clean distclean

help: ## List the targets
	@awk 'BEGIN {FS = ":.*## "} /^[a-zA-Z_-]+:.*## / {printf "  %-14s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

env: $(PYTHON) ## Create the virtual environment .venv (BASE_PYTHON=python3.12 to choose)

$(PYTHON):
	$(BASE_PYTHON) -m venv $(VENV)
	$(PYTHON) -m pip install -q --upgrade pip

setup: env ## Install the Python package, the docs tools and the test extras into .venv
	$(PYTHON) -m pip install -r tools/requirements.txt
	$(PYTHON) -m pip install -e "validator[test]" -r tools/agents/requirements.txt

setup-studio: setup ## Also install the studio server and web app dependencies
	$(PYTHON) -m pip install -r studio/requirements.txt
	cd $(WEB) && pnpm install

test: test-python test-web ## Run every test

test-python: ## Python tests: syntax checker, processor, studio server, agent tools
	$(PYTHON) -m pytest validator/tests studio/tests tools/agents -q

test-web: ## Web tests: the preview against the Python processor
	cd $(WEB) && $(VENV_PATH) pnpm test

check: ## Parse every example and docs code block, reject tests/invalid
	$(PYTHON) tools/check.py

docs: ## Build the documentation site (strict)
	$(PYTHON) -m mkdocs build --strict

docs-serve: ## Serve the documentation with live reload
	$(PYTHON) -m mkdocs serve

studio-build: ## Build the studio web app into studio/web/dist
	cd $(WEB) && pnpm build

studio: studio-build ## Build and run ODL Studio at http://localhost:8010 (PORT=...)
	cd studio && $(PYTHON) -m uvicorn server:app --port $(PORT)

studio-dev: ## Run the studio server and the Vite dev server (http://localhost:5173)
	(cd studio && exec $(PYTHON) -m uvicorn server:app --port $(PORT) --reload \
	    --reload-dir . --reload-exclude 'web/*' --reload-exclude 'examples/*' --reload-exclude 'tests/*') & pid=$$!; \
	(cd $(WEB) && exec node_modules/.bin/vite) & web=$$!; \
	trap 'kill $$pid $$web 2>/dev/null' EXIT INT TERM; \
	while kill -0 $$pid 2>/dev/null && kill -0 $$web 2>/dev/null; do sleep 1; done

dxf: ## Write a DXF of FILE (make dxf FILE=examples/00-sleeve.odl [OUT=sleeve.dxf])
	@test -n "$(FILE)" || (echo "usage: make dxf FILE=design.odl [OUT=design.dxf]" && exit 2)
	$(PYTHON) -m odl_lang dxf $(FILE) -o $(or $(OUT),$(basename $(notdir $(FILE))).dxf)

all: check test docs studio-build ## Everything CI and a release need

clean: ## Remove build output
	rm -rf site $(WEB)/dist .pytest_cache

distclean: clean ## Also remove .venv and node_modules
	rm -rf $(VENV) $(WEB)/node_modules
