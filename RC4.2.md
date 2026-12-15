# RC4.2 — Native qualification collector

Run after installation: `make qualify-native IMAGE="$APPROVED_IMAGE_DIGEST" NATIVE_OUT="$HOME/gitev-native-001"`.
For an interactive deterministic demo, run `python scripts/native_qualify.py --image "$APPROVED_IMAGE_DIGEST" --out "$HOME/gitev-native-002" --demo`.
Reports and logs are local and may contain environment details. Review before sharing. A successful demo is review-only; URTLog and Lockerless remain unverified. Report hashes are not signatures. A timeout does not guarantee cleanup of descendants. The collector does not install dependencies or pull images.
Two mocked orchestration tests passed. Actual diagnostic run blocked on pip check, Podman and Ollama; placeholder image digest used only for diagnostics. No native demo executed. Historical RC4 regression not rerun.
