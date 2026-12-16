---
{
  "schema": "wellmanifest.docs/document/v1",
  "id": "gitev-refactoring-programme",
  "kind": "refactoring-plan",
  "version": 2,
  "title": "Program refaktoryzacji bibliotek semcod z GitEv",
  "status": "draft",
  "owner": "semcod/gitev",
  "scope": "repository",
  "created": "2026-12-16",
  "updated": "2026-12-16",
  "review_after": "2027-01-16",
  "source_revision": "3eef38c60cf12afd8251ab584b92d07902b299c5",
  "affected_repositories": [
    "semcod/gitev"
  ],
  "evidence": [
    "artifact://semcod/gitev/hotspot-scan/2026-12-16/14-repositories",
    "github://semcod/gitev/pull/56",
    "repo://semcod/gitev/docs/analysis/semcod-pilot-campaign.md",
    "repo://semcod/gitev/semcod/gitev/docs/slm-slices.md",
    "repo://semcod/gitev/semcod/gitev/docs/slm-pilot-swop.report.json",
    "repo://semcod/gitev/semcod/gitev/docs/slm-pilot-diagit.report.json",
    "github://semcod/gitev/pull/65"
  ]
}
---

# Plan refaktoryzacji: Program refaktoryzacji bibliotek semcod z GitEv

<!-- docs:section goal -->
## Goal

GitEv ma stać się zwykłym narzędziem do refaktoryzacji bibliotek semcod z lokalnymi
małymi modelami. Program obejmuje dwie równoległe ścieżki. Pierwsza to pilotaże na
rzeczywistych funkcjach o największej zmienności. Druga to poprawki GitEv, które te
pilotaże wykażą. Każda zmiana w bibliotece przechodzi przez ticket i PR repozytorium
docelowego. Każdy pilotaż kończy się raportem w GitEv.

<!-- docs:section current_state -->
## Current state

`gitev.slm` planuje wycinki funkcji, buduje polecenia z przykładami i wskazówkami z AST,
a `preview` składa odpowiedzi w osobnym katalogu. Lokalnie działa `qwen3.5:4b`
oraz mocniejszy `qwen3:8b`.

| Stan | Element |
| --- | --- |
| scalone | dobór testów dla prywatnych funkcji przez publicznych wywołujących (ticket-058, #56) |
| gotowe, czeka na ticket-056 | wskazówki dla cyfr ASCII: 4/12 na `main`, 8/12 po zmianie |
| przygotowane, czeka na ticket-056 | normalizacja bloków Markdown i metod od kolumny zero, URN w błędach (ticket-057) |
| brak | wbudowany runner inferencji, automatyczna eskalacja, tryb ekstrakcji długich funkcji |

Pilotaż na `semcod/swop` naprawił 6 nieudanych testów do 192 z 192. `qwen3.5:4b`
rozwiązał dwa z trzech wycinków w pierwszej próbie. Trzeci wymagał eskalacji do
`qwen3:8b`. Cztery z sześciu odpowiedzi ścisły podgląd odrzucił z powodu formatu.
Jedna odpowiedź przeszła testy, choć psuła ścieżkę bez opcjonalnej zależności.
Wynik w `swop` nie jest jeszcze scalony: repozytorium czeka na decyzję o adopcji
`wellmanifest/new-project`.

<!-- docs:section scope -->
## Scope

Biblioteki z pełną adopcją `new-project`, w których GitEv może dostarczać zmiany
przez tickety: `diagit`, `find`, `redup`, `fixplesk`, `planfile` i `koru`.
Kolejność wyznacza skan historii oraz rozmiar funkcji względem budżetu 60 wierszy.

| Fala | Kryterium | Przykładowe cele |
| --- | --- | --- |
| A | funkcja do 60 wierszy, aktywna w historii | `koru` `apply_patch_with_retry` (53), `execute_patch_transaction` (53) |
| B | 61–200 wierszy, tryb instrukcji | `diagit` `parse_process_uri` (82), `planfile` `Store._update_ticket_unlocked` (94), `_update_local_ticket` (96), `diagit` `_dispatch` (194) |
| C | ponad 200 wierszy, wymaga ekstrakcji | `diagit` `AuditService.execute` (829), `find` `main` (381), `diagit` `_parser` (325), `planfile` `sync_to_external` (306), `find` `adapt` (287), `planfile` `reconcile_index` (286) |
| D | duplikaty między repozytoriami | `llx`↔`prellm` (166 symboli), rodzina `code2*` |

Zakres po stronie GitEv obejmuje funkcje G1–G6 z sekcji Target design.

<!-- docs:section non_goals -->
## Non goals

- Program nie scala zmian w repozytoriach bez ticketu i bramek tego repozytorium.
- Nie adoptuje governance w repozytoriach, które świadomie jej nie mają, w tym
  `swop`, `llx` i `prellm`, bez decyzji właściciela.
- Nie zastępuje przeglądu architektury dla funkcji z fali C.
- Nie traktuje wyników małych próbek jako dowodu pełnej autonomii modeli.

<!-- docs:section evidence -->
## Evidence

Skan `gitev --no-llm --since 2026-06-01` na lokalnych klonach 14 repozytoriów
objął 2145 commitów i 33 446 encji. GitEv oznaczył 608 encji jako hotspoty.

| Repozytorium | Hotspoty |
| --- | ---: |
| koru | 385 |
| planfile | 110 |
| find | 41 |
| diagit | 31 |
| redup | 19 |
| wup | 12 |
| fixplesk | 6 |

Spośród 161 funkcji-hotspotów 100 mieści się w 60 wierszach, 45 ma 61–200 wierszy,
a 16 przekracza 200 wierszy. Największe mają do 147 rozgałęzień. Wcześniejszy skan
duplikacji 102 repozytoriów znalazł 423 zduplikowane symbole, w tym 166 między
`llx` i `prellm`. Pilotaż `swop` opisuje `semcod/gitev/docs/slm-slices.md`
po scaleniu ticket-057.

<!-- docs:section target_design -->
## Target design

| ID | Funkcja GitEv | Powód z pilotażu |
| --- | --- | --- |
| G1 | `gitev.slm run`: wbudowany runner Ollama z zamrożonymi opcjami, skrótami odpowiedzi i raportem | pilotaże używały jednorazowych skryptów |
| G2 | normalizacja odpowiedzi i URN w błędach | 4 z 6 odrzuceń w `swop` wynikało z formatu |
| G3 | automatyczna eskalacja: trzy próby `qwen3.5:4b` z `--retry`, potem `qwen3:8b`, potem człowiek | ręczna eskalacja w `swop` |
| G4 | tryb ekstrakcji: deterministyczne wydzielenie spójnych bloków instrukcji z długiej funkcji na bazie `extraction.py`, model upraszcza dopiero wydzielone części | 61 z 161 hotspotów przekracza budżet |
| G5 | macierz zależności opcjonalnych w `checks.json` | odpowiedź przeszła testy, łamiąc ścieżkę bez `doql` |
| G6 | porównanie zachowania przed i po zmianie dla zmienionych funkcji | testy nie pokrywają wszystkich ścieżek |

GitEv pozostaje doradczy: plan nie zapisuje źródeł, a publikacja wymaga bramek
repozytorium docelowego.

<!-- docs:section migration -->
## Migration

1. Scal ticket-056, potem normalizację G2. Wykonane: ticket-056 i ticket-064.
2. Dostarcz G1 i G3, aby kolejne pilotaże były powtarzalne bez skryptów.
   G1 wykonane w ticket-060, ticket-062 (`stage`) i ticket-063 (strumień).
   G3 pozostaje: `run` uzupełnia już tylko brakujące odpowiedzi silniejszym modelem.
3. Fala A w `koru` po odblokowaniu kolejki Heyasa, aby uniknąć konfliktu z aktywnymi
   agentami. Przed każdym celem sprawdź tablicę autonomii i dzierżawy repozytorium.
4. Dostarcz G5 i G6, potem falę B w `diagit` i `planfile`. G5 wykonane w ticket-061.
   Pierwszy cel fali B, `diagit` `parse_process_uri`, zakończył się eskalacją
   do człowieka. Oba modele zmieniły zachowanie, a pełny zestaw testów to wykrył.
5. Dostarcz G4 i wykonaj falę C, zaczynając od `diagit` `_parser`, który ma mało rozgałęzień.
   Ticket-065 dodał przyjmowanie nowych funkcji pomocniczych od modelu. Deterministyczne
   wydzielanie bloków pozostaje warunkiem fal B i C powyżej około 60 wierszy.
6. Fala D po decyzji właścicieli `llx` i `prellm` o adopcji governance.

Każdy cel przechodzi ten sam cykl: ticket w repozytorium docelowym, plan z zamrożonego
snapshotu, odpowiedzi modelu, podgląd, testy wybrane i pełne, macierz zależności,
porównanie zachowania, raport w GitEv, PR w repozytorium docelowym.

<!-- docs:section acceptance -->
## Acceptance

- Każda funkcja G1–G6 ma testy jednostkowe i przechodzi bramki GitEv.
- Każda fala publikuje raport z odsetkiem przyjęć w pierwszej próbie, liczbą eskalacji
  i czasem odpowiedzi.
- Żadna scalona zmiana nie obniża wyniku pełnego zestawu testów ani macierzy zależności.
- Fala A osiąga co najmniej 60% przyjęć bez eskalacji. Niższy wynik zatrzymuje fale B i C
  do czasu poprawek w GitEv.

<!-- docs:section validation -->
## Validation

Dla każdego celu: wybrane testy przed zmianą muszą wykazać problem lub stan bazowy,
a po zmianie przejść. Pełny zestaw testów repozytorium docelowego, `governance-check.sh`
i `wellman check` muszą przejść. Dla GitEv: pełny zestaw testów pakietu i raport JSON
z odpowiedziami identyfikowanymi przez SHA-256.

<!-- docs:section rollback -->
## Rollback

Zmiany w bibliotekach są osobnymi PR-ami i można je cofnąć przez `git revert`.
Funkcje GitEv są doradcze i nie zapisują źródeł. Wycofanie funkcji GitEv
cofa jej PR bez wpływu na repozytoria docelowe.

<!-- docs:section risks -->
## Risks

- Małe próbki: wyniki 8/12 czy 2/3 nie są istotne statystycznie.
- Ukryte regresje w ścieżkach bez testów. Ograniczenie: G5 i G6.
- Pojemność lokalnych modeli. Przy 82 wierszach oba modele złamały zachowanie.
  Ograniczenie: deterministyczne wydzielanie bloków i mniejsze kroki.
- Lokalna bramka modeli przerywa odpowiedź po 180 s. Ograniczenie: strumień w `run`.
- Konflikty z innymi agentami w `koru` i `planfile`, które są najczęściej zmieniane.
- Miejsce na dysku: około 17 GB wolnego miejsca podczas skanu.
- Zmiana modelu lokalnego. Raporty zapisują skrót modelu, a pilotaże go weryfikują.

<!-- docs:section ownership -->
## Ownership

Program prowadzi `semcod/gitev`. Zmiany w bibliotekach należą do ich repozytoriów
i właścicieli. Decyzje o adopcji governance w `swop`, `llx` i `prellm` należą do
człowieka-właściciela. Wykonawca: agent pracujący przez tickety `new-project`.
