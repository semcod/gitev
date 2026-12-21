# Documentation Index (`semcod/gitev`)

Canonical index for `semcod/gitev` documentation per `wellmanifest/docs`.

## Placement Rules

- Durable information: `docs/information/<id>.md`
- Analysis and final reports: `docs/analysis/<id>.md` (with `wellmanifest/report` sidecar `docs/analysis/<id>.report.json` when emitted)
- Refactoring plans: `docs/refactoring/<id>.md`
- Architecture decisions: `docs/decisions/<id>.md`
- Error catalog and runbooks: [`../errors/README.md`](../errors/README.md) and [`../errors/catalog.json`](../errors/catalog.json) (per `wellmanifest/logs`)

## Specifications & Architecture Information

- [Obsługa GitEv przez Koru i Willmana](INFORMATION/KORU_WILLMAN.md) — wybór zadań, uprawnienia, kontrola zachowania i wznowienie.

- [`information/runtime-specification.md`](information/runtime-specification.md) — GitEv v1.0 runtime architecture, security boundary, CLI, and specification (`4ba6bf7`)

## Analysis & Execution Reports

- [Pilotaż refaktoryzacji z Koru i Willmanem](ANALYSIS/KORU_WILLMAN_PILOT.md) — dwa kolejne zadania oqllm, próby regresji i zakres dostępnych testów.

- [Raport refaktoryzacji GitEv z metrykami Projana](ANALYSIS/PROJAN_REFACTORING.md) — wyniki selekcji kandydatów, różnice eksporterów i powtarzalne zmiany (ticket-091/092).

- [GitEv, CoTutorial and Twinerd on code2flow](analysis/cotutorial-twinerd-code2flow.md) — controlled Mermaid regression, CLI failures and a verified one-word repair with D1 and Qwen. [Animated replay](assets/cotutorial-twinerd/code2flow.gif) · [Evidence](assets/cotutorial-twinerd/evidence.json)

- [`analysis/runtime-execution-report.md`](analysis/runtime-execution-report.md) — full runtime execution, qualification, and conformance audit on `main` (`4ba6bf7`); report manifest: [`analysis/runtime-execution-report.report.json`](analysis/runtime-execution-report.report.json)
- [`analysis/native-runtime-qualification.md`](analysis/native-runtime-qualification.md) — three Docker regression repairs with `d1:2b` and `qwen3.5:4b` on `73b808b`, with test results, model digests and resource usage
- [`analysis/semcod-pilot-campaign.md`](analysis/semcod-pilot-campaign.md) — fleet duplication benchmark (`102` repos) and live Docker/Ollama pilot refactoring campaign (`code2flow->code2graph`, `usbc->fixop`, `content->portalmenu`, `retire->content`, plus `d1:3b` + `qwen2.5-coder:3b` pilots `bottlenecks->pentests` and `monag->portalhub`, `v2`) on `main` (`b04bd5a`)
- [GitEv SLM repair pilot](analysis/slm-repair-pilot.md) — CLI restoration, interrupted writes, paired hint trials and diagnostic retries.
- [GitEv SLM guidance](analysis/slm-guidance.md) — paired URL and iterator trials, [policy evidence](assets/slm-guidance/attempts.json) and [report manifest](analysis/slm-guidance.report.json).

## Refactoring Plans

- [Program refaktoryzacji bibliotek semcod z GitEv](refactoring/gitev-refactoring-programme.md) — fale A–D według skanu hotspotów 14 repozytoriów i funkcje GitEv G1–G6 wynikające z pilotaży.
- [Plan wykonania wdrożenia ApiFit i WellManifest NL](refactoring/apifit-nl-execution-plan.md) — kolejność gałęzi A i B, graf zależności Planfile i kryteria akceptacji (PLF-012 / ticket-095).
- [Status po fali C i przełączeniu api.oqllm.com](refactoring/gitev-refactoring-status-2026-12-17.md) — wykonane PR-y, poprawki ekstraktora i otwarte tickety Planfile (PLF-26080–26089).

## Architecture Decisions

- [`decisions/tellmesh-lease-integration.md`](decisions/tellmesh-lease-integration.md) — extract change-lease lifecycle into standalone TellMesh repo `tellmesh/urilease` (`lease://`) and integrate `semcod/gitev` via `gitev.lease_mesh` (`semcod/gitev#26`)

## Repository Documents

- [`../README.md`](../README.md) — project overview, quick start, and architecture
- [`../TODO.md`](../TODO.md) — tracked delivery backlog and conformance checklist
- [`../CHANGELOG.md`](../CHANGELOG.md) — release changelog
- [`../RELEASE-QUALIFICATION.md`](../RELEASE-QUALIFICATION.md) — release qualification status
- [`../RUNTIME-PREVIEW.md`](../RUNTIME-PREVIEW.md) — runtime preview notes
- [`../SESSION-ORCHESTRATOR.md`](../SESSION-ORCHESTRATOR.md) — session orchestrator notes
- [`../errors/README.md`](../errors/README.md) — error runbooks index

## Release Candidate Notes

- Previews: [`PREVIEW3.md`](../PREVIEW3.md), [`PREVIEW4.md`](../PREVIEW4.md), [`PREVIEW5.md`](../PREVIEW5.md), [`PREVIEW6.md`](../PREVIEW6.md)
- RC1: [`RC1.md`](../RC1.md), [`RC1.1.md`](../RC1.1.md), [`RC1.2.md`](../RC1.2.md), [`RC1.3.md`](../RC1.3.md)
- RC2: [`RC2.md`](../RC2.md), [`RC2.1.md`](../RC2.1.md), [`RC2.2.md`](../RC2.2.md), [`RC2.3.md`](../RC2.3.md), [`RC2.4.md`](../RC2.4.md), [`RC2.5.md`](../RC2.5.md)
- RC3: [`RC3.md`](../RC3.md), [`RC3.1.md`](../RC3.1.md), [`RC3.2.md`](../RC3.2.md), [`RC3.3.md`](../RC3.3.md), [`RC3-FINAL.md`](../RC3-FINAL.md), [`RC3.4.md`](../RC3.4.md), [`RC3.5.md`](../RC3.5.md), [`RC3.6.md`](../RC3.6.md)
- RC4: [`RC4.md`](../RC4.md), [`RC4.1.md`](../RC4.1.md), [`RC4.2.md`](../RC4.2.md), [`RC4.3.md`](../RC4.3.md)
- RC5: [`RC5.md`](../RC5.md), [`RC5.1.md`](../RC5.1.md), [`RC5.2.md`](../RC5.2.md), [`RC5.3.md`](../RC5.3.md), [`RC5.4.md`](../RC5.4.md), [`RC5.5.md`](../RC5.5.md), [`RC5.6.md`](../RC5.6.md), [`RC5.7.md`](../RC5.7.md)
- RC6: [`RC6.md`](../RC6.md)
