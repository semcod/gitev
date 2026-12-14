# GitEv workspace v0.99 - release qualification

Status: RC preview, production blocked. Source baseline: v0.98. No runtime source changes.

GitEv: 267 collected; 251 passed and 2 skipped in fast partition, 12 passed in extra partition. E2E partition status: see rc-e2e-exit.txt and rc-gitev-e2e.txt. Initial full run timed out. URIOps: 31 passed, 1 skipped. Wellmanifest Refactoring: 45 passed.

Docker, Podman and Ollama CLI unavailable in qualification environment. Native mesh, model inference, container isolation, policy enforcement and supply-chain verification remain production gates. Installation and CLI smoke tests not certified. No remote repositories changed.

Run locally from workspace:

    cd semcod/gitev
    PYTHONPATH=.:../uriops python -m pytest -q tests

    cd ../uriops
    PYTHONPATH=. python -m pytest -q tests

    cd ../../wellmanifest/refactoring
    python -m unittest discover -s tests

Do not promote to production until all required gates pass.
