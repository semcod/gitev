---
{
  "schema": "wellmanifest.docs/document/v1",
  "id": "gitev-refactoring-status-2026-12-17",
  "kind": "refactoring-plan",
  "version": 1,
  "title": "GitEv refactoring status after wave C and api.oqllm.com switch",
  "status": "draft",
  "owner": "semcod/gitev",
  "scope": "repository",
  "created": "2026-12-17",
  "updated": "2026-12-17",
  "review_after": "2027-01-16",
  "source_revision": "354720fbc9badb49be98318157083355e13caa69",
  "affected_repositories": [
    "semcod/gitev",
    "semcod/diagit",
    "semcod/find",
    "semcod/planfile"
  ],
  "evidence": [
    "repo://semcod/gitev/docs/refactoring/gitev-refactoring-programme.md",
    "github://semcod/gitev/pull/75",
    "github://semcod/gitev/pull/76",
    "github://semcod/gitev/pull/77",
    "github://semcod/gitev/pull/81",
    "github://semcod/diagit/pull/122",
    "github://semcod/diagit/pull/125",
    "github://semcod/diagit/pull/126",
    "github://semcod/diagit/pull/127",
    "github://semcod/diagit/pull/128",
    "github://semcod/diagit/pull/129",
    "github://semcod/diagit/pull/130",
    "github://semcod/find/pull/109",
    "github://semcod/find/pull/110",
    "github://semcod/find/pull/111",
    "github://semcod/planfile/pull/607",
    "github://semcod/planfile/pull/608"
  ]
}
---

# Status programu refaktoryzacji GitEv — 2026-12-17

<!-- docs:section summary -->
## Podsumowanie

Fala C jest w części dostarczona deterministycznym `gitev.slm extract`.
Pilotaże wykryły i naprawiły pięć ograniczeń ekstraktora (wyniki, `Try`,
`nonlocal`, gałęzie siostrzane, lambda/comprehension). Routing modeli
w `gitev` i `diagit` został przełączony na `https://api.oqllm.com`.
Pozostałe prace są rozpisane w ticketach Planfile.

<!-- docs:section completed -->
## Wykonane

- **API modeli:** `gitev` #75, #76, #77 oraz `diagit` #123, #124;
  klucz z `OQLLM_API_KEY` lub `~/.config/oqllm/credentials.json`.
- **GitEv extract:** #72, #79, #80, #81 — poprawki analizy wyników,
  `Try`, `nonlocal`, gałęzi siostrzanych i lokalnych nazw lambd/comprehension.
- **diagit:** #122 `_parser` 325 → 29; #125 `_dispatch` 194 → 51;
  #126 `main` 228 → 116; #127 `window_comparison` 241 → 197;
  #128 `derive_worktree_findings` 132 → 19; #129 `reconcile_repository`
  161 → 25; #130 `_load_and_validate_resume_receipt` 126 → 95.
- **planfile:** #603 `_update_local_ticket` 96 → 27; #607
  `_process_external_ticket` 148 → 103; #608 `check_sync_consistency`
  137 → 35.
- **find:** #109 `validate_pipeline_plan`/`simulate_pipeline_execution`
  pierwszy krok; #110 `validate_pipeline_plan` 205 → 57; #111
  `simulate_pipeline_execution` 156 → 54.

<!-- docs:section remaining -->
## Co jeszcze zostało

| Planfile | Zakres | Priorytet |
| --- | --- | --- |
| PLF-26088 | GitEv G6: porównanie zachowania przed i po zmianie funkcji | wysoki |
| PLF-26080 | `gitev.slm extract`: obsługa bloków wewnątrz `With` | wysoki |
| PLF-26081 | `diagit` `AuditService.execute` (829 wierszy) | wysoki |
| PLF-26082 | `diagit` pozostałe hotspoty fali C (`_generate_repair_plan_set`, `_apply_event`, `governance_plan`, reszta `window_comparison`) | normalny |
| PLF-26083 | `find` `main` (381) i `adapt` (287) | normalny |
| PLF-26084 | `planfile` `sync_from_external` (215) i `reconcile_index` (286) — wymaga PLF-26080 | normalny |
| PLF-26085 | `koru` fala A (`apply_patch_with_retry`, `execute_patch_transaction`) po odblokowaniu Heyasa | normalny |
| PLF-26086 | decyzja właściciela o governance w `llx`/`prellm` przed falą D | normalny |
| PLF-26087 | konfiguracja `OQLLM_DECIDE_UPSTREAM_URL` na `api.oqllm.com` | wysoki |
| PLF-26089 | decyzja właściciela o governance w `swop` przed scaleniem pilota | normalny |

<!-- docs:section blockers -->
## Blokery i ostrzeżenia

- `api.oqllm.com/v1/decide` zwraca `503 decide_upstream_not_configured`;
  `qwen3.5:4b` przez `/v1/chat/completions` działa. Decyzje `d1:2b`
  pozostają fail-closed do konfiguracji upstreamu (PLF-26087).
- Fala A w `koru` czeka na brak aktywnych agentów / autonomię Heyasa;
  przed pracą sprawdź `.subactor/cache/autonomy-board.md` i lease.
- Fala D (`llx`↔`prellm`, 166 duplikatów) wymaga decyzji właściciela
  o adopcji `wellmanifest/new-project`.
- `swop` ma wynik pilota 192/192, ale bez adopcji governance nie jest
  scalany (PLF-26089).
- W repozytoriach z `mypy --strict` wynik `extract` wymaga ręcznego
  otypowania pomocników.

<!-- docs:section next -->
## Kolejność

1. PLF-26087 — naprawić decyzje na `api.oqllm.com`.
2. PLF-26088 — domknąć G6, warunek kolejnych celów bez pełnego pokrycia testami.
3. PLF-26080 → PLF-26084 — odblokować `With` i domknąć `planfile`.
4. PLF-26081/26082/26083 — pozostałe hotspoty fali C w `diagit` i `find`.
5. PLF-26085/26086/26089 — decyzje i fala A/D po odblokowaniu właścicieli.
