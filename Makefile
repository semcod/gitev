PYTHON ?= python3

.PHONY: test test-scripts check
test:
	cd semcod/gitev && PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.:../uriops $(PYTHON) -m pytest -q -p no:cacheprovider -p no:wellmanifest_governance tests
	cd semcod/uriops && PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. $(PYTHON) -m pytest -q -p no:cacheprovider -p no:wellmanifest_governance tests

test-scripts:
	PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=scripts:semcod/gitev:semcod/uriops $(PYTHON) -m pytest -q -p no:cacheprovider -p no:wellmanifest_governance scripts/test_demo.py scripts/test_podman_qualify.py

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
