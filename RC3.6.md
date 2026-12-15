# RC3.6 — combined demonstration preflight
Run `make demo-autonomous IMAGE="$APPROVED_IMAGE_DIGEST" AUTONOMOUS_OUT="$HOME/gitev-autonomous-001"`.
Both native preflights must pass before the existing interactive demo runs. The demo remains deterministic; model repair E2E, Lockerless and URTLog native integration are not qualified. No production authorization is granted. Use a new output directory each time. The native diagnostic uses a placeholder digest only to exercise the unavailable-engine path.
