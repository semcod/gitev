---
{
  "schema": "wellmanifest.docs/document/v1",
  "id": "apifit-nl-execution-plan",
  "kind": "refactoring-plan",
  "version": 5,
  "title": "Plan wykonania adopcji ApiFit i WellManifest NL w semcod",
  "status": "draft",
  "owner": "semcod/gitev",
  "scope": "repository",
  "created": "2026-12-20",
  "updated": "2026-12-22",
  "review_after": "2027-01-22",
  "source_revision": "1525055de035d25fbd3cf0d69c4a28507dcee43d",
  "affected_repositories": [
    "semcod/gitev",
    "semcod/apifit",
    "semcod/algitex",
    "semcod/algocode",
    "semcod/prefact",
    "semcod/redup",
    "semcod/grapholog",
    "semcod/code2llm",
    "semcod/reko",
    "semcod/vallm",
    "semcod/testless",
    "semcod/planfile",
    "semcod/koru",
    "wellmanifest/new-project",
    "subactor/onedev-agent",
    "semcod/projan",
    "heyasa/willman",
    "heyasa/willgui",
    "oqllm/api"
  ],
  "evidence": [
    "github://semcod/gitev/issues/93",
    "github://semcod/gitev/pull/94",
    "github://semcod/gitev/pull/95",
    "github://semcod/gitev/pull/96",
    "github://semcod/apifit/pull/20",
    "github://semcod/redup/pull/52",
    "github://wellmanifest/new-project/pull/802",
    "github://wellmanifest/new-project/issues/803",
    "github://semcod/grapholog/pull/4",
    "github://subactor/onedev-agent/issues/1411",
    "github://semcod/algitex/issues/5",
    "repo://semcod/gitev/docs/refactoring/gitev-refactoring-programme.md",
    "github://semcod/grapholog/issues/7",
    "github://semcod/grapholog/issues/5",
    "github://semcod/grapholog/issues/6",
    "github://semcod/algitex/issues/19",
    "github://semcod/algocode/issues/3",
    "github://semcod/prefact/issues/520",
    "github://semcod/code2llm/issues/40",
    "github://semcod/reko/issues/18",
    "github://semcod/vallm/issues/40",
    "github://semcod/testless/issues/28",
    "github://oqllm/api/issues/98",
    "github://semcod/gitev/issues/98",
    "github://semcod/gitev/issues/99",
    "github://semcod/gitev/pull/87",
    "github://semcod/gitev/pull/97",
    "github://semcod/gitev/pull/100",
    "github://semcod/gitev/pull/101",
    "github://semcod/gitev/pull/105",
    "github://semcod/gitev/pull/106",
    "github://semcod/algitex/pull/21",
    "github://semcod/algocode/pull/5",
    "github://semcod/grapholog/pull/8",
    "github://semcod/reko/pull/24",
    "github://semcod/testless/pull/35",
    "github://semcod/planfile/pull/628",
    "github://semcod/planfile/pull/632",
    "github://semcod/planfile/pull/633",
    "github://semcod/koru/pull/814",
    "github://heyasa/willman/pull/923",
    "github://heyasa/willgui/pull/35",
    "github://semcod/gitev/pull/107",
    "github://semcod/planfile/pull/637",
    "github://semcod/planfile/pull/638"
  ]
}
---

# Plan wykonania adopcji ApiFit i WellManifest NL w semcod

<!-- docs:section goal -->
## Cel

Doprowadzić program Planfile `PLF-012` ([GitEv #93](https://github.com/semcod/gitev/issues/93)) do niezależnie zweryfikowanej integracji. Każde narzędzie ma udostępniać deterministyczne, typowane polecenia PL/EN do odczytu i przygotowania operacji. GitEv ma wykorzystywać wspólną analizę historii i wydzielone obliczenia Sorust, a model otrzymywać możliwie mały, walidowalny krok refaktoryzacji.

<!-- docs:section current_state -->
## Stan na 22 grudnia 2026

| Etap | Stan i dowód |
|---|---|
| `PLF-010`–`011` | Normalizacja małych modeli i inwentaryzacja obliczeń ukończone. Qwen 4B po poprawce osiągnął 5/5 kontrolowanych przypadków. |
| `PLF-013`–`014` | GitEv PL/EN i ApiFit scalone w [GitEv #94](https://github.com/semcod/gitev/pull/94) i [ApiFit #20](https://github.com/semcod/apifit/pull/20). |
| `PLF-018` | reDUP [#52](https://github.com/semcod/redup/pull/52) scalony przez właściciela, 321 lokalnych testów przeszło. Profil Rust pozostaje do kwalifikacji. |
| `PLF-025`–`026` | Wydzielony pakiet refactor-kernels oraz wywołanie Sorust w GitEv scalone w [#95](https://github.com/semcod/gitev/pull/95) i [#96](https://github.com/semcod/gitev/pull/96). Analiza 305 commitów zachowała 7492 hotspoty, 336 krawędzi i 28 kandydatów; lokalne przyspieszenie 1,53–1,68×. Zainstalowane środowisko GitEv przeszło 695 testów. |
| Standard | [new-project 0.20.178](https://github.com/wellmanifest/new-project/releases/tag/v0.20.178) opublikowany, tag wskazuje `02a665282d32d634028b1ca99036c3ce07821741`. 1246 testów, 1812 podtestów zaliczone, 5 pominiętych. |
| AlgItEx | Opublikowany adopter potwierdził 139 planowanych zmian. Dopuszczenie zachowanego starszego worktree nadal odrzucone. |
| AlgoCode | Opublikowany adopter potwierdził 140 planowanych zmian, 17 testów bazowych przeszło. |
| Grapholog | [PR #4](https://github.com/semcod/grapholog/pull/4), head `6f20a0a72b1c4c5f21085b02af9a0f9e37830291`, baza `604d5f38c88fcdae09b9aded255bebc687079d27`. Governance przeszło, 58 testów z pełnym zestawem dodatkowych zależności lockfile, 19 pominiętych. Właściciel scalił PR jako `5774d5c013056ff648e871a226fc3d7a95edbc45` (manual-owner-override). Dokładne drzewo, fast-forward i terminalny backfill zweryfikowane, dzierżawa zwolniona i własny checkout zarchiwizowany oraz usunięty. Profil OneDev pozostaje wymagany dla przyszłego dostarczenia produktu. |
| `PLF-015` | AlgItEx: natywna adopcja (`PLF-028`/`PLF-029`) i integracja ApiFit scalone w [AlgItEx #21](https://github.com/semcod/algitex/pull/21) (`2047de2`). |
| `PLF-016` | AlgoCode: natywna adopcja (`PLF-030`) i integracja NL–DSL–MCP scalone w [AlgoCode #5](https://github.com/semcod/algocode/pull/5) (`a99d573`). |
| `PLF-042` | Grapholog: implementacja `PLF-004` scalona w [Grapholog #8](https://github.com/semcod/grapholog/pull/8) (`cebca68`, manual-owner-override); profil OneDev (`PLF-032`), ustawienia hosted (`PLF-034`) i docs/errors (`PLF-035`) otwarte. |
| `PLF-021` | reko: natywna adopcja (`PLF-037`) i ekstrakcja ApiFit scalone w [reko #24](https://github.com/semcod/reko/pull/24) (`a02b237`). |
| `PLF-023` | testless: natywna adopcja (`PLF-039`) i zapytania pokrycia scalone w [testless #35](https://github.com/semcod/testless/pull/35) (`de88293`). |
| `PLF-027`, `PLF-041` | Plan w [GitEv #97](https://github.com/semcod/gitev/pull/97) (`a548345`) wraz z bezpośrednim wpisem w `docs/README.md` po scaleniu `PLF-045` ([#105](https://github.com/semcod/gitev/pull/105), [#106](https://github.com/semcod/gitev/pull/106)). |
| `PLF-049` | Powtarzalny benchmark Qwen 4B scalony w [GitEv #100](https://github.com/semcod/gitev/pull/100). |
| `PLF-048` | 14 z 24 krawędzi między magazynami spełnionych (10 niespełnionych, 4 gotowe węzły otwarte, 2 wstrzymane): scalone `GitEv` (`PLF-043` [#101](https://github.com/semcod/gitev/pull/101), `PLF-045` [#105](https://github.com/semcod/gitev/pull/105)/[#106](https://github.com/semcod/gitev/pull/106), `GITHUB-89`/`90`, `G6` [#87](https://github.com/semcod/gitev/pull/87)/`PLF-26088`, synchronizacja dokumentacji [#107](https://github.com/semcod/gitev/pull/107)), `Koru` ([#811](https://github.com/semcod/koru/pull/811)–[#814](https://github.com/semcod/koru/pull/814)), `Planfile` (`PLF-29432` [#628](https://github.com/semcod/planfile/pull/628), `PLF-29323`, silnik i CLI [#632](https://github.com/semcod/planfile/pull/632)/[#633](https://github.com/semcod/planfile/pull/633), projekcja cross-store i diagnostyka kolejki [#637](https://github.com/semcod/planfile/pull/637)/[#638](https://github.com/semcod/planfile/pull/638) → `PLF-29322` i `PLF-29433` done, żywa projekcja `:18769` `PLF-39349`–`PLF-39355` bez duplikatów), `Willman` ([#917](https://github.com/heyasa/willman/pull/917)–[#923](https://github.com/heyasa/willman/pull/923)) i `Willgui` (`PLF-135` [#35](https://github.com/heyasa/willgui/pull/35)). |

<!-- docs:section scope -->
## Zakres i właściciele

Graf zadań jest zapisany w Planfile repozytorium GitEv. Węzły `PLF-028`–`PLF-042` są rekordami koordynacyjnymi z odnośnikami do zadań w repozytoriach właścicieli. Implementacja odbywa się w rzeczywistych ticketach właścicieli. `PLF-027` odpowiada temu plikowi w natywnym tickecie `ticket-095`.

| Węzeł zależności | Zadanie właściciela i warunek zakończenia |
|---|---|
| `PLF-028` | [new-project #803](https://github.com/wellmanifest/new-project/issues/803), `NP-093`, centralny `PLF-38215` (ready). Opracować i opublikować bezpieczną obsługę zachowanego terminalnego niekanonicznego checkoutu AlgItEx, z dowodami autorytetu, refów, PR i zachowania danych. |
| `PLF-029` | [AlgItEx #5](https://github.com/semcod/algitex/issues/5), centralny `PLF-38068` oczekuje na dane. Po `PLF-028` wykonać natywną adopcję i dostarczyć sprawdzony alokator. |
| `PLF-030` | AlgoCode `STARTER-010`. Wykorzystać zweryfikowany plan ignorowanych plików i brakujących wymaganych plików; potwierdzić natywną alokację i dostarczenie. |
| `PLF-031` | [Prefact #519](https://github.com/semcod/prefact/issues/519), `PLF-1891`. Uzgodnić zmiany właściciela, rozbieżność gałęzi i historyczne worktree przed adopcją. |
| `PLF-032` | [OneDev #1411](https://github.com/subactor/onedev-agent/issues/1411), `PLF-36331`, centralny `PLF-38211`. Dostarczyć izolowany profil Grapholog i zweryfikować dokładny head oraz aktualną bazę przyszłego PR produktowego. PR4 został scalony przez właściciela. |
| `PLF-033` | [Grapholog #3](https://github.com/semcod/grapholog/issues/3), `PLF-001` i [PR #4](https://github.com/semcod/grapholog/pull/4). Zakończony przez manualny merge właściciela i potwierdzony terminalny cykl życia. |
| `PLF-034` | [Grapholog #5](https://github.com/semcod/grapholog/issues/5), `PLF-002`. Po manualnym merge główna gałąź zawiera opublikowany lock 0.20.177, więc kolejna kontrola może odczytać zaufany runtime z bazy. Właściciel uzgadnia automatyczne usuwanie gałęzi oraz chroniony pin jedynie w przypadku realnej odmowy zaufanego runtime. Potwierdzić hosted CI. |
| `PLF-035` | [Grapholog #6](https://github.com/semcod/grapholog/issues/6), `PLF-003`. Po zakończonym `PLF-033` uzupełnić istniejące braki indeksów docs/logs i wymagane mapowanie ścieżek, w osobnym tickecie. |
| `PLF-036` | code2llm `PLF-213`. Zachować lokalny unikatowy commit i uzgodnić primary z upstream, następnie uzyskać natywną adopcję. |
| `PLF-037` | reko `PLF-011`. Ponownie sprawdzić aktualny adopter i dokładne ignorowane pliki na czystej bazie, dostarczyć alokator. |
| `PLF-038` | vallm `PLF-010`. Uzgodnić zmieniony plik standard-requirements i pozostałe wymagania adopcji. |
| `PLF-039` | testless `PLF-17174`. Potwierdzić natywną adopcję i dopuszczenie wykonawcy. |
| `PLF-040` | [OneDev #1404](https://github.com/subactor/onedev-agent/issues/1404), `PLF-36328`, centralny `PLF-38089`. Niezależnie zakwalifikować profil offline Rust dla reDUP. |
| `PLF-042` | [Grapholog #7](https://github.com/semcod/grapholog/issues/7), właściciel `PLF-004`, centralny `PLF-38228` (ready). Wdrożyć ograniczony PL/EN podgląd planu ekstrakcji i odczyt statusu ticketów, sprawdzić parity, testy i późniejszą chronioną publikację. |
| `PLF-041` | GitEv `ticket-086` rezerwuje `docs/README.md`. Bezpośredni wpis tego planu w indeksie po uzgodnieniu rezerwacji w istniejącym `PLF-045`; obecnie dostęp przez już indeksowany program. |

<!-- docs:section non_goals -->
## Granice zadania

Zakres każdej implementacji wynika z właściwego ticketu i aktualnej dzierżawy. Operacje zapisujące mają jawny efekt i wymagane dopuszczenie kontrolera. Historyczne worktree, unikatowe commity i dane właścicieli są zachowywane w trakcie uzgadniania stanu. Weryfikacja modeli korzysta z kontrolowanych przykładów, a źródła repozytoriów wysyła się wyłącznie w ramach udzielonej zgody. Trust root i chroniona publikacja pozostają przypisane do właściwych aktorów.

<!-- docs:section evidence -->
## Dowody i przygotowanie

- Bazy w planach diagnostycznych: AlgItEx `9d848fc`, AlgoCode `0d643ac`, Prefact `081acac` (ahead 1/behind 3), code2llm `a0074a3` (ahead 1/behind 11), reko `267706a`, vallm `02a4957` (zmiany requirements), testless `14e6a7b`. Przed wykonaniem odczytać aktualne HEAD i stan właściciela.
- AlgItEx, dawna gałąź `chore/replace-qwen25-coder-3b-with-qwen35-4b` na `ba01a70a`, PR [#18](https://github.com/semcod/algitex/pull/18). Brak pasującej dzierżawy, zachowane ignorowane dane, odmowa publikowanego kontrolera `Bootstrap worktree is not a preserved canonical checkout`. Nowe [#803](https://github.com/wellmanifest/new-project/issues/803) ma precyzyjny zakres; dotychczasowe #796 i #639 dotyczą innych przypadków historii.
- Profili Grapholog dotyczy job `c82ae5ee1993d1908c97b153`. OneDev zaliczył bramkę governance, ale globalne wersje Planfile, Koru, Protobuf i tree-sitter oraz kolekcja `examples/workspace` spowodowały błędy produktu. Zweryfikowany lokalny przepis to Python 3.12, `uv sync --frozen --all-extras`, pytest 9.2.0 i jawne `tests/`. Błędy hosted dotyczyły braku runtime z zaufanej bazy przed pierwszą adopcją oraz ustawień cyklu życia gałęzi. Po manualnym merge lock jest obecny na main; weryfikacja kolejnego hosted head pozostaje zadaniem właściciela.
- Dokładne checkpointy, plany adopcji, wyniki i potwierdzenia intake są w ignorowanym `.subactor/recovery/` każdego właściciela, a snapshot `programme-dag.json` w katalogu `apifit-execution-plan` GitEv. Źródłem aktualnych stanów pozostaje Planfile.

<!-- docs:section target_design -->
## Docelowy wzorzec wykonania

1. Kwalifikacja miejsca do refaktoryzacji na podstawie historii Git, hotspotów i współzmian. Sorust przyspiesza deterministyczne obliczenia, z równoważnym wykonaniem Python.
2. Analiza AST, zależności, wejść/wyjść i skutków ubocznych. Wyznaczenie zamkniętego, małego zakresu oraz testów kontraktu. Dane wejściowe i dopuszczalne operacje są typowane.
3. ApiFit i kontrakty WellManifest NL mapują całe polecenie PL/EN na jedną dozwoloną komendę. Niejednoznaczne, nieprawidłowe i wieloczynnościowe polecenia kończą się kontrolowaną odmową. CLI, API i MCP mają zgodne odczyty i podglądy.
4. Model generuje ograniczoną zmianę na podstawie przygotowanego kontraktu. Deterministyczna normalizacja, kompilacja, kontrola ścieżek, testy i porównanie zachowania zatwierdzają kolejny krok. Nieudana próba ma zachowany stan i jednoznaczny powód.
5. Planfile przyjmuje zadania, Koru kieruje je do właściwego wykonawcy, GitEv odczytuje aktualny stan, a odpowiedzialny kontroler publikuje zweryfikowaną zmianę. Oddzielne dowody lokalnego wykonania, commitu, PR i merge umożliwiają wznowienie.

<!-- docs:section migration -->
## Kolejność wykonania

Dwie niezależne gałęzie programu mogą wykonywać czynności przygotowawcze jednocześnie, przy zachowaniu kolejności etapów produktowych w każdej gałęzi. Każdy etap jest otwierany przez spełnienie rzeczywistych `blocked_by` w Planfile. Końcowy `PLF-024` łączy obie gałęzie, ukończone `PLF-025`–`026` i zależności konformancji.

| Kolejność | Etap | Wynik do dostarczenia | Warunki wejścia |
|---|---|---|---|
| A1 | `PLF-015` AlgItEx | Status mikrozadań i ograniczone planowanie workflow, zgodny CLI i ApiFit | `PLF-014`, `PLF-028` → `PLF-029` |
| A2 | `PLF-016` AlgoCode | Zgodność obecnego NL–DSL–MCP z ApiFit, deterministyczne dopasowanie i walidacja parametrów | `PLF-015`, `PLF-030` |
| A3 | `PLF-017` Prefact | Diagnostyka oraz podgląd refaktoryzacji, testy równoważności | `PLF-016`, `PLF-031` |
| B0 | `PLF-018` reDUP | Skan duplikatów i podgląd planu | Zakończony, profil `PLF-040` w konformancji końcowej |
| B1 | `PLF-019` Grapholog | Kandydaci ekstrakcji, status ticketów i podglądy w typowanym interfejsie | `PLF-018`, `PLF-033` wykonany; produktowy `PLF-042` oraz `PLF-032` dla publikacji |
| B2 | `PLF-020` code2llm | Analizy i odczyty grafów, wspólny kontrakt zapytań | `PLF-019`, `PLF-036` |
| B3 | `PLF-021` reko | Inspekcja ekstrakcji i dry-run planów | `PLF-020`, `PLF-037` |
| B4 | `PLF-022` vallm | Zapytania walidacji i raportów | `PLF-021`, `PLF-038` |
| B5 | `PLF-023` testless | Zapytania o pokrycie i wybór testów | `PLF-022`, `PLF-039` |
| C | `PLF-024` integracja | End-to-end Planfile/Koru/GitEv, kontrakty wszystkich konsumentów, porównanie modeli i benchmark Sorust | `PLF-017`, `PLF-023`, `PLF-025`, `PLF-026`, `PLF-034`, `PLF-035`, `PLF-040`, `PLF-047` |

### Zadania implementacyjne w repozytoriach właścicieli

Siedem nowych zgłoszeń produktowych zapisano przez Planfile i odczytano po synchronizacji z GitHub. Każde zawiera kryteria akceptacji i rzeczywistą lokalną zależność natywnego dopuszczenia. Węzły koordynacyjne GitEv zachowują kolejność poprzednich etapów. Zgłoszenia oczekujące nie mają etykiety uruchamiającej autonomiczne wykonanie.

| Etap GitEv | Właściciel implementacji (Planfile / GitHub) | Lokalny warunek natywnej adopcji | Stan |
|---|---|---|---|
| `PLF-015` | `algitex:PLF-015` / [algitex #19](https://github.com/semcod/algitex/issues/19) | `algitex:PLF-001` (`PLF-029` w GitEv) | done (scalone [#21](https://github.com/semcod/algitex/pull/21)) |
| `PLF-016` | `algocode:STARTER-011` / [algocode #3](https://github.com/semcod/algocode/issues/3) | `algocode:STARTER-010` (`PLF-030` w GitEv) | done (scalone [#5](https://github.com/semcod/algocode/pull/5)) |
| `PLF-017` | `prefact:PLF-1892` / [prefact #520](https://github.com/semcod/prefact/issues/520) | `prefact:PLF-1891` (`PLF-031` w GitEv) | blocked (adopcja/uzgodnienie primary) |
| `PLF-019` | `grapholog:PLF-004` / [Grapholog #7](https://github.com/semcod/grapholog/issues/7), centralny `PLF-38228` | Native zakończony, profil OneDev `PLF-032` | produkt scalony ([#8](https://github.com/semcod/grapholog/pull/8)), oczekuje profil OneDev `PLF-032` |
| `PLF-020` | `code2llm:PLF-22348` / [code2llm #40](https://github.com/semcod/code2llm/issues/40) | `code2llm:PLF-213` (`PLF-036` w GitEv) | blocked (adopcja/uzgodnienie primary) |
| `PLF-021` | `reko:PLF-013` / [reko #18](https://github.com/semcod/reko/issues/18) | `reko:PLF-011` (`PLF-037` w GitEv) | done (scalone [#24](https://github.com/semcod/reko/pull/24)) |
| `PLF-022` | `vallm:PLF-011` / [vallm #40](https://github.com/semcod/vallm/issues/40) | `vallm:PLF-010` (`PLF-038` w GitEv) | blocked (adopcja/uzgodnienie primary) |
| `PLF-023` | `testless:PLF-17176` / [testless #28](https://github.com/semcod/testless/issues/28) | `testless:PLF-17174` (`PLF-039` w GitEv) | done (scalone [#35](https://github.com/semcod/testless/pull/35)) |

### Pomiar modeli

| Ticket GitEv | Dostarczenie | Zależność i stan |
|---|---|---|
| `PLF-049` / [GitEv #98](https://github.com/semcod/gitev/issues/98) | Powtarzalna macierz syntetycznych przypadków i pomiar Qwen 3.5 4B na aktualnym algorytmicznym runtime | done (scalone w [GitEv #100](https://github.com/semcod/gitev/pull/100)) |
| `PLF-050` | Potwierdzić wydanie publicznej bramy i dowód dostawcy/modelu | blocked na [oqllm/api #98](https://github.com/oqllm/api/issues/98) (`GITHUB-98`) |
| `PLF-044` | Dostarczyć istniejący GitEv ticket-089 i ponownie zweryfikować trasę OQLLM → OpenRouter | blocked po `PLF-050` i zewnętrznym routingu 1214 |
| `PLF-047` / [GitEv #99](https://github.com/semcod/gitev/issues/99) | Porównać Qwen 4B i DeepSeek 1214 na tej samej macierzy, zachować dokładne wyniki, czasy, tokeny i koszt | blocked po `PLF-044`; bramka `PLF-024` |

### Powiązany program ciągłej refaktoryzacji

GitEv `PLF-048` zawiera istniejącą listę prac GitEv–Projan–Koru–Willman. Rozliczenie tych prac wykorzystuje wspólne dowody modelu, pomiaru i kontraktów. Wykonać istniejące zadania właścicieli według ich zależności.

| Obszar | Istniejące tickety | Stan i następny wynik |
|---|---|---|
| GitEv pomiar i G6 | `PLF-043`, `PLF-26088` | done (`PLF-043` [#101](https://github.com/semcod/gitev/pull/101), `G6` [#87](https://github.com/semcod/gitev/pull/87) / `PLF-26088` done) |
| GitEv poprawki | `GITHUB-89`, `GITHUB-90`, `PLF-009` | `GITHUB-89`/`90` done ([#102](https://github.com/semcod/gitev/pull/102), [#104](https://github.com/semcod/gitev/pull/104)); `PLF-009` oczekuje na przekazanie (`HANDOFF_REQUIRED`) |
| Dokumentacja GitEv | `PLF-045`, `PLF-041` | done (`PLF-045` [#105](https://github.com/semcod/gitev/pull/105)/[#106](https://github.com/semcod/gitev/pull/106), `PLF-041` zamknięty po wpisie w `docs/README.md`) |
| Koru | `PLF-26008`–`PLF-26010` | done ([#811](https://github.com/semcod/koru/pull/811)–[#814](https://github.com/semcod/koru/pull/814)) |
| Planfile | `PLF-29432`, `PLF-29323`, `PLF-29322`, `PLF-29433` | done (`PLF-29432` [#628](https://github.com/semcod/planfile/pull/628), `PLF-29323`, CLI [#632](https://github.com/semcod/planfile/pull/632)/[#633](https://github.com/semcod/planfile/pull/633), projekcja cross-store [#637](https://github.com/semcod/planfile/pull/637)/[#638](https://github.com/semcod/planfile/pull/638), `PLF-29322` i `PLF-29433` zamknięte po kwalifikacji `:18769`) |
| Willman | `PLF-31292`–`PLF-31296`, `PLF-31291` | `PLF-31292`–`31293` done ([#917](https://github.com/heyasa/willman/pull/917)–[#923](https://github.com/heyasa/willman/pull/923)); `PLF-31294`→`31295` i `PLF-31296`→`PLF-31291` otwarte |
| Willgui | `PLF-135` | done ([#35](https://github.com/heyasa/willgui/pull/35)) |
| code2llm | `PLF-213`, `PLF-22346`, `PLF-22347` | otwarte po uzgodnieniu primary `PLF-213` |
| Projan | `PLF-005`, `PLF-003`, `PLF-004` + `OneDev PLF-36335` | otwarte (najpierw natywna adopcja `PLF-005` i profil `PLF-36335`) |
| GitEv adapter | `PLF-046` | blocked po `Projan PLF-003` i `code2llm PLF-22346`/`22347` |

Pełna kolejność, warunki repozytorium i dodatkowe zależności wspólnego pilota znajdują się w Planfile `PLF-048`. Zachować istniejące zadania i ich lokalne dowody.

Operacyjne rozpoczęcie etapu: odczytać właściwy ticket Planfile i faktyczne zależności, potwierdzić aktualny stan Git i właściciela, uruchomić `work_start_check` dla dokładnych ścieżek, zaalokować ticket przez `./project/new-ticket.sh` i przejąć tylko prawidłowo dopuszczoną dzierżawę. W razie blokady technicznej przygotować dokładny dowód i jedno zadanie w repozytorium odpowiedzialnego komponentu; wrócić do tego samego ticketu po zmianie stanu. Po testach zapisać commit, push i dokładny PR, przekazać niezależnej walidacji oraz odczytać faktyczny merge.

<!-- docs:section acceptance -->
## Kryteria akceptacji

- Każdy etap ma przypisany ticket właściciela, dokładny base/head, stan dzierżawy i wynik wymaganych testów. Ticket koordynacyjny kończy się dopiero po odczycie dowodu wykonania właściwego zadania.
- Te same poprawne komendy bezpośrednio i przez ApiFit dają zgodne wyniki. Testy pokrywają PL/EN, brakujące parametry, nieznane polecenia, granice efektu i jednoznaczne odmowy.
- Test końcowy obejmuje podgląd zadania, jawnie dopuszczone utworzenie zadania, odczyt jego unikatowego ID i wynik chronionej publikacji. Operacje odczytu i podglądu nie powodują zapisu projektu.
- Benchmark tych samych commitów porównuje implementację Python i zainstalowany pakiet Sorust. Zachowane są identyczne wyniki, ograniczenia i kolejność; raport zawiera medianę, duplikaty prób i dokładne artefakty.
- Porównanie modeli Qwen 3.5 4B i DeepSeek `deepseek/deepseek-v4.1-flash-1214` używa tych samych dopuszczonych mikrozadań oraz testów zachowania. Raportuje trafność, poprawność składni, przechodzące testy, ponowienia, czas i koszt. Jawny dowód modelu i providera poprzedza akceptację odpowiedzi. Lokalny ticket-089 z potwierdzeniem routingu OpenRouter pozostaje odrębnym dowodem do czasu dopuszczenia publikacji.

<!-- docs:section validation -->
## Weryfikacja planu i wykonania

- Graf Planfile przeszedł `Planfile.validate_dependencies()` po dodaniu 16 wcześniejszych węzłów `PLF-027`–`PLF-042`, siedmiu nowych zadań produktowych u właścicieli oraz trzech węzłów `PLF-047`, `PLF-049`, `PLF-050`. Dwa zadania modelowe zsynchronizowano jako GitEv #99 i #98. Sprawdzono grafy wszystkich siedmiu repozytoriów i odczytano każde nowe zgłoszenie GitHub. `PLF-043`–`PLF-046` i `PLF-048` są powiązanym, istniejącym programem ciągłej refaktoryzacji.
- `wellman check` w GitEv wykazał 0 błędów i 1 istniejące ostrzeżenie o weryfikacji skanera sekretów. Plik planu podlega opublikowanemu checkerowi dokumentacji i normalnej bramce governance.
- Test pełnego programu pozostaje oczekujący na wszystkie wymagane zależności. Raport końcowy ma zawierać osobne stany wykonania, lokalnego commitu, push/PR i niezależnego merge/wdrożenia.

<!-- docs:section rollback -->
## Wznowienie i wycofanie

Źródłem wznowienia jest aktualny Planfile oraz checkpoint właściciela zawierający ticket, branch, HEAD, worktree, rewizję i fencing dzierżawy oraz następny krok. Po wygaśnięciu stosować kontynuację tego samego właściciela na dokładnym CAS albo chronione przekazanie. Wydane artefakty wycofywać przez recenzowany revert i opublikowany mechanizm rollback. Archiwa dokładnych bootstrapów oraz niezmienione dane legacy pozostają dostępne do uzgodnienia.

<!-- docs:section risks -->
## Ryzyka i działania

- Krytyczne obecne ścieżki to dopuszczenie AlgItEx przez właściciela standardu oraz profil OneDev dla przyszłego PR produktowego Grapholog. Obydwie mają istniejące zgłoszenia i jawne węzły Planfile. Aktualizować stan po realnym merge/wdrożeniu, bez powtarzania identycznej deterministycznej odmowy.
- Grapholog ma osobne działania właściciela dotyczące weryfikacji zaufanego runtime i ustawień gałęzi oraz zaległe docs/logs. Native PR4 jest już zintegrowany przez właściciela; `PLF-042` jest następnym zadaniem produktowym. `PLF-034` i `PLF-035` blokują pełną konformancję końcową; aktualna bramka chronionej publikacji PR4 pozostaje `onedev/local-verify`.
- Prefact, code2llm i vallm wymagają uzgodnienia stanu właściciela; rekordy `PLF-031`, `PLF-036`, `PLF-038` wskazują istniejące zadania właścicieli zamiast konkurencyjnych alokacji.
- `PLF-041` zakończony po scaleniu `PLF-045` i bezpośrednim wpisie w `docs/README.md`, `PLF-028`/`PLF-029` (AlgItEx) zostały scalone w [#21](https://github.com/semcod/algitex/pull/21), a `Planfile PLF-29322` i `PLF-29433` zostały zamknięte po scaleniu [#637](https://github.com/semcod/planfile/pull/637) i [#638](https://github.com/semcod/planfile/pull/638) (projekcja `:18769` `PLF-39349`–`PLF-39355`, `0` duplikatów); aktywne blokery to `PLF-031`/`032`/`036`/`038`/`040`, `PLF-009` (`HANDOFF_REQUIRED`), `Projan PLF-005` z `OneDev PLF-36335` i `PLF-36336` (`ticket-1219` `HANDOFF_REQUIRED`), `Willman PLF-31296` oraz `oqllm/api#98`.

<!-- docs:section ownership -->
## Odpowiedzialność

Program i plik planu prowadzi GitEv. Każdy etap produktu należy do repozytorium wskazanego w tabeli, poprawka wspólnego standardu do wellmanifest/new-project, profile wykonawcze do subactor/onedev-agent, a owner-controlled ustawienia Grapholog do uwierzytelnionego właściciela repozytorium. Niezależny Validator pozostaje właścicielem decyzji o scaleniu.
