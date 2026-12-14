test:
	cd semcod/gitev && PYTHONPATH=.:../uriops python3 -m unittest discover -s tests
	cd semcod/uriops && PYTHONPATH=. python3 -m unittest discover -s tests

# Use a dedicated output outside the scanned workspace.
REGISTRY_OUT ?= $(CURDIR)/../uriops-ci-registry
.PHONY: registry-refresh ci
registry-refresh:
	PYTHONPATH=semcod/uriops python3 -m uriops.refresh --root "$(CURDIR)" --out "$(REGISTRY_OUT)"
ci:
	$(MAKE) registry-refresh
	$(MAKE) test
	$(MAKE) registry-refresh

GRAPH_OUT ?= $(CURDIR)/../gitev-graph-runtime
.PHONY: graph-refresh ci-graph
graph-refresh:
	PYTHONPATH=semcod/gitev:semcod/uriops python3 -m gitev.graph_refresh --root "$(CURDIR)" --out "$(GRAPH_OUT)"
ci-graph:
	$(MAKE) graph-refresh
	@status=0; $(MAKE) test || status=$$?; $(MAKE) graph-refresh || exit $$?; exit $$status
