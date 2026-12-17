---
{
  "schema": "wellmanifest.docs/document/v1",
  "id": "gitev-refactoring-status-2026-12-17",
  "kind": "refactoring-plan",
  "version": 2,
  "title": "GitEv refactoring status after wave C and api.oqllm.com switch",
  "status": "draft",
  "owner": "semcod/gitev",
  "scope": "repository",
  "created": "2026-12-17",
  "updated": "2026-12-17",
  "review_after": "2027-01-16",
  "source_revision": "d4067e97c3a67d113352a591b335c0de7fef275f",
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
    "github://semcod/planfile/pull/608",
    "github://semcod/gitev/pull/83",
    "github://semcod/gitev/pull/87",
    "receipt:cotutorial.run_gitev-slm-compare-qualification_79454185",
    "receipt:cotutorial.run_gitev-oqllm-model-access_4359e6a9"
  ]
}
---

# Status programu refaktoryzacji GitEv — 2026-12-17

<!-- docs:section goal -->
## Podsumowanie

Fala C wykorzystuje deterministyczne `gitev.slm extract`. GitEv potrafi teraz
także uruchomić te same przypadki przed refaktoryzacją i po niej. Routing modeli
w `gitev` i `diagit` prowadzi przez `https://api.oqllm.com`.

<!-- docs:section current_state -->
## Wykonane

- **API modeli:** `gitev` #75, #76, #77 oraz `diagit` #123, #124;
  klucz z `OQLLM_API_KEY` lub `~/.config/oqllm/credentials.json`.
- **GitEv extract:** #72, #79, #80, #81 — poprawki analizy wyników,
  `Try`, `nonlocal`, gałęzi siostrzanych i lokalnych nazw lambd/comprehension.
- **GitEv extract w `with` oraz G6:** [PR #83](https://github.com/semcod/gitev/pull/83)
  dostarczył ekstrakcję bloków `with`. [PR #87](https://github.com/semcod/gitev/pull/87)
  dodał `gitev.slm compare`.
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

<!-- docs:section scope -->
## Zakres zaplanowanych prac

Identyfikatory w tabeli pochodzą z wcześniejszego planu. W bieżącej instancji
Planfile Central numery `PLF-26080`, `PLF-26084`, `PLF-26087` i `PLF-26088`
wskazują zadania `subactor/platform`. Przed zmianą statusu lub zależności
należy powiązać identyfikator z repozytorium i magazynem. Dla G6 źródłem
statusu jest [GitEv #86](https://github.com/semcod/gitev/issues/86).

| Referencja wcześniejszego planu | Zakres | Priorytet |
| --- | --- | --- |
| PLF-26088 | GitEv G6, scalone w GitEv #87 | wysoki |
| PLF-26080 | Ekstrakcja bloków `with`, scalona w GitEv #83 | wysoki |
| PLF-26081 | `diagit` `AuditService.execute` (829 wierszy) | wysoki |
| PLF-26082 | `diagit` pozostałe hotspoty fali C (`_generate_repair_plan_set`, `_apply_event`, `governance_plan`, reszta `window_comparison`) | normalny |
| PLF-26083 | `find` `main` (381) i `adapt` (287) | normalny |
| PLF-26084 | `planfile` `sync_from_external` (215) i `reconcile_index` (286) — wymaga PLF-26080 | normalny |
| PLF-26085 | `koru` fala A (`apply_patch_with_retry`, `execute_patch_transaction`) po odblokowaniu Heyasa | normalny |
| PLF-26086 | decyzja właściciela o governance w `llx`/`prellm` przed falą D | normalny |
| PLF-26087 | Publiczny odczyt decyzji `d1:2b`, potwierdzony przez Cotutorial | wysoki |
| PLF-26089 | decyzja właściciela o governance w `swop` przed scaleniem pilota | normalny |

<!-- docs:section risks -->
## Blokery i ostrzeżenia

- Odczyt publicznego API potwierdza model odpowiedzi. Powiązanie konkretnego
  wywołania z maszyną NVIDIA wymaga zbieżnych danych TellMesh i backendu.
- Wynik porównania G6 obejmuje jawnie podane przypadki oraz obserwowane skutki
  uboczne. Kolejne cele nadal wymagają testów własnego repozytorium.
- Fala A w `koru` czeka na brak aktywnych agentów / autonomię Heyasa;
  przed pracą sprawdź `.subactor/cache/autonomy-board.md` i lease.
- Fala D (`llx`↔`prellm`, 166 duplikatów) wymaga decyzji właściciela
  o adopcji `wellmanifest/new-project`.
- `swop` ma wynik pilota 192/192, ale bez adopcji governance nie jest
  scalany (PLF-26089).
- W repozytoriach z `mypy --strict` wynik `extract` wymaga ręcznego
  otypowania pomocników.

<!-- docs:section migration -->
## Kolejność

1. Powiązać pozostałe zadania z właściwym repozytorium i magazynem Planfile.
2. Wykorzystać ekstrakcję `with` i G6 w kolejnych refaktoryzacjach
   `semcod/planfile`, `semcod/diagit` i `semcod/find`.
3. Wznowić falę A/D po decyzjach właścicieli opisanych w tabeli.

<!-- docs:section non_goals -->
## Granice raportu

Decyzje o konfiguracji publicznej usługi i uprawnienia do publikacji pozostają
w procesach właścicieli tych usług.

<!-- docs:section evidence -->
## Źródła

Rewizje i identyfikatory PR-ów są zapisane w metadanych. Kolejność fal pochodzi
z [programu refaktoryzacji GitEv](gitev-refactoring-programme.md).

- `run_gitev-oqllm-model-access_4359e6a9`,
  `sha256:5dbca2f891f95c7e87c8b585455be5d0610a6de021dfb42fe6c9ca8eaa73c114`.
  GitEv uzyskał oczekiwaną decyzję `d1:2b` przez `/v1/decide` i zweryfikował
  odpowiedź `qwen3.5:4b` przez `/v1/chat/completions`.
- `run_gitev-slm-compare-qualification_79454185`,
  `sha256:592034c4279ee67eca6bce3d438e6a2ee753f53780068220f8e0597a4e0b4407`.
  Izolowane uruchomienia wykazały zgodną ekstrakcję, zmieniony wynik i brak
  obserwacji dla niedostępnej funkcji.

<!-- docs:section target_design -->
## Docelowy przebieg

GitEv przygotowuje zmiany i porównuje zachowanie. Repozytorium docelowe
publikuje zaakceptowaną zmianę po przejściu własnych bramek.

`python -m gitev.slm compare --baseline BASELINE_ROOT --candidate CANDIDATE_ROOT
--function module:function --cases cases.json --image IMAGE@sha256:DIGEST` przyjmuje
dwa katalogi importu Pythona i jawne przykłady w postaci `id`, `args` oraz
opcjonalnego `kwargs`. GitEv porównuje wyniki i obserwowane skutki uboczne w
osobnych kontenerach. Różnica lub brak obserwacji daje kod wyjścia `1`.

<!-- docs:section acceptance -->
## Kryteria odbioru

Porównanie przed zmianą i po niej powinno wykryć różnicę w jawnie podanym
przypadku. Ukończenie celu potwierdza scalony PR repozytorium właściciela.

<!-- docs:section validation -->
## Walidacja

Kandydat przechodzi testy repozytorium docelowego oraz niezależną walidację PR.
`make check` dla G6 zaliczył lokalnie 658 testów i pominął trzy. OneDev zaliczył
dwie bramki dla dokładnego commita PR #87 względem ówczesnego `main`.

<!-- docs:section rollback -->
## Wycofanie

Repozytorium właściciela może wycofać konkretny scalony PR po odtworzeniu regresji.

<!-- docs:section ownership -->
## Właściciele

`semcod/gitev` utrzymuje program refaktoryzacji. Każde repozytorium odpowiada
za testy i publikację własnych zmian.
