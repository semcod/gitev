# Katalog Runbooków Błędów — semcod/gitev

Katalog kodów błędów i runbooków diagnostycznych zgodny ze standardem `wellmanifest/logs` (`adopter-error-catalog/v1`, przestrzeń nazw `GITEV`).

- Kanoniczny katalog adopter-owned: [`catalog.json`](catalog.json)
- Przypięty kontrakt `wellmanifest/logs`: `72e16ac823359879e01722e1e3e7017f50524c8cdf54e8eaec9d8802bc804e36`

## Zarejestrowane kody diagnostyczne

- [`GITEV-CONTAINER-001`](codes/GITEV-CONTAINER-001.md) — brak silnika kontenerów, rootless Podman lub przypiętego obrazu Python `@sha256:`
- [`GITEV-EVIDENCE-001`](codes/GITEV-EVIDENCE-001.md) — odrzucenie uwierzytelnionego dowodu wydania, podpisu HMAC lub powtórzonego nonce
- [`GITEV-OLLAMA-001`](codes/GITEV-OLLAMA-001.md) — brak modeli `qwen3:4b`/`qwen3:8b` lub odrzucenie `/api/chat` przez `d1:3b`
- [`GITEV-POLICY-001`](codes/GITEV-POLICY-001.md) — naruszenie polityki `LocalPolicy`, `model_profile` lub uprawnień plików grantów/SQLite
- [`GITEV-SUPPLY-001`](codes/GITEV-SUPPLY-001.md) — brak weryfikacji CVE/SPDX/wheelhouse dla inwentarza CycloneDX 1.5
