PYTHON ?= python3

.PHONY: test test-scripts check
test:
	cd semcod/gitev && PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.:../uriops $(PYTHON) -m pytest -q -p no:cacheprovider -p no:wellmanifest_governance tests
	cd semcod/uriops && PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. $(PYTHON) -m pytest -q -p no:cacheprovider -p no:wellmanifest_governance tests

test-scripts:
	PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=scripts:semcod/gitev:semcod/uriops $(PYTHON) -m pytest -q -p no:cacheprovider -p no:wellmanifest_governance \
		scripts/test_demo.py scripts/test_podman_qualify.py scripts/test_ollama_qualify.py \
		scripts/test_demo_autonomous.py scripts/test_native_qualify.py scripts/test_isolation_probe.py \
		scripts/test_python_supply.py scripts/test_production_qualify.py

check: test test-scripts

# Use a dedicated output outside the scanned workspace.
REGISTRY_OUT ?= $(CURDIR)/../uriops-ci-registry
.PHONY: registry-refresh ci
registry-refresh:
	PYTHONPATH=semcod/uriops $(PYTHON) -m uriops.refresh --root "$(CURDIR)" --out "$(REGISTRY_OUT)"
ci:
	$(MAKE) registry-refresh
	$(MAKE) test
	$(MAKE) registry-refresh

GRAPH_OUT ?= $(CURDIR)/../gitev-graph-runtime
.PHONY: graph-refresh ci-graph
graph-refresh:
	PYTHONPATH=semcod/gitev:semcod/uriops $(PYTHON) -m gitev.graph_refresh --root "$(CURDIR)" --out "$(GRAPH_OUT)"
ci-graph:
	$(MAKE) graph-refresh
	@status=0; $(MAKE) test || status=$$?; $(MAKE) graph-refresh || exit $$?; exit $$status

.PHONY: demo demo-prepare
DEMO_OUT ?= $(CURDIR)/../gitev-demo
DEMO_ENGINE ?= podman
demo:
	PYTHONPATH=semcod/gitev:semcod/uriops $(PYTHON) scripts/demo.py --out "$(DEMO_OUT)" --engine "$(DEMO_ENGINE)" --image "$(IMAGE)"
demo-prepare:
	PYTHONPATH=semcod/gitev:semcod/uriops $(PYTHON) scripts/demo.py --out "$(DEMO_OUT)" --engine "$(DEMO_ENGINE)" --image "$(IMAGE)" --prepare-only

.PHONY: qualify-podman
PODMAN_REPORT ?= $(CURDIR)/../podman-report.json
qualify-podman:
	PYTHONPATH=semcod/gitev:semcod/uriops $(PYTHON) scripts/podman_qualify.py --image "$(IMAGE)" --out "$(PODMAN_REPORT)"

.PHONY: qualify-ollama
OLLAMA_PORT ?= 11434
OLLAMA_REPORT ?= $(CURDIR)/../ollama-report.json
qualify-ollama:
	PYTHONPATH=semcod/gitev:semcod/uriops $(PYTHON) scripts/ollama_qualify.py --port "$(OLLAMA_PORT)" --out "$(OLLAMA_REPORT)"

.PHONY: demo-autonomous
AUTONOMOUS_OUT ?= $(CURDIR)/../gitev-autonomous
demo-autonomous:
	PYTHONPATH=semcod/gitev:semcod/uriops $(PYTHON) scripts/demo_autonomous.py --out "$(AUTONOMOUS_OUT)" --image "$(IMAGE)" --port "$(OLLAMA_PORT)"

.PHONY: qualify-native
NATIVE_OUT ?= $(CURDIR)/../gitev-native
qualify-native:
	$(PYTHON) scripts/native_qualify.py --image "$(IMAGE)" --port "$(OLLAMA_PORT)" --out "$(NATIVE_OUT)"

.PHONY: qualify-isolation
qualify-isolation:
	$(PYTHON) scripts/isolation_probe.py

.PHONY: qualify-supply
SUPPLY_REPORT ?= $(CURDIR)/../python-supply.json
qualify-supply:
	$(PYTHON) scripts/python_supply.py --out "$(SUPPLY_REPORT)"

.PHONY: qualify-production
PRODUCTION_OUT ?= $(CURDIR)/../gitev-production
qualify-production:
	$(PYTHON) scripts/production_qualify.py --image "$(IMAGE)" --port "$(OLLAMA_PORT)" --out "$(PRODUCTION_OUT)" --regression
