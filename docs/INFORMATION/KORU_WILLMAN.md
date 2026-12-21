---
{
  "schema": "wellmanifest.docs/document/v2",
  "id": "koru-willman",
  "kind": "information",
  "version": 1,
  "title": "Jak skierować refaktoryzację z Willmana przez Koru do GitEv",
  "status": "proposed",
  "owner": "semcod/gitev",
  "scope": "repository",
  "updated": "2026-12-20",
  "source_revision": "f3a7a45562f8192c1c94d833f2d2fb9c2ca025b9",
  "priority": "P2",
  "evidence": [
    "repo://semcod/gitev/semcod/gitev/gitev/slm/plan.py",
    "repo://semcod/koru/src/koru/repair_runs/gitev_route.py",
    "repo://heyasa/willman/willman/gitev_dispatch.py"
  ]
}
---

# Jak skierować refaktoryzację z Willmana przez Koru do GitEv

<!-- docs:section summary -->
## Kiedy użyć

Lokalny prototyp przygotowuje zmiany pojedynczych funkcji Pythona do przeglądu.
Willman wybiera zadanie, Koru sprawdza aktualny fragment, GitEv przygotowuje
kandydata i porównuje zachowanie. [Raport pilotażu](../ANALYSIS/KORU_WILLMAN_PILOT.md)
podaje wersje, wyniki i ograniczenia.

<!-- docs:section details -->
## Uruchomienie lokalne

W układzie katalogów z pilotażu użyj Pythona 3.12 ze środowiska Willmana.
Obie gałęzie implementacyjne muszą być dostępne. Zwykła instalacja może
jeszcze nie zawierać modułów pilotażu.

```bash
ROOT="$HOME/github"
W="$ROOT/paxlet-com/willman"
A=$(realpath "$W"/.worktrees/ticket-665--*)
K=$(realpath "$ROOT"/semcod/koru/.worktrees/ticket-520--*)
G="$ROOT/semcod/gitev"
cd "$A"
export PYTHONPATH="$A:$K/src:$G/semcod/gitev:$G/semcod/uriops"
PY="$W/.venv/bin/python"
P="$ROOT/semcod/code2logic"
STATE="$W/.subactor/recovery/gitev-code2logic"
"$PY" -m willman.gitev_dispatch --project "$P" --suggest --max-tickets 2
"$PY" -m willman.gitev_dispatch --project "$P" --state "$STATE" --dry-run
```

Pierwsze polecenie wyszukuje propozycje w raportach analizy i duplikacji
przy bezczynnej kolejce. Drugie sprawdza istniejący sprint i wcześniejsze próby.
Oba działają lokalnie. Pusta lista oznacza brak dopasowań w danym trybie.
Plik `tests/test_engine.py` może być wskazówką dzięki nazwie funkcji.
Przed zapytaniem do modelu test musi wywołać ją z właściwego pliku
w tym samym wątku interpretera. Import i zbieżność nazw nie wystarczą.

Do planowania pomiń `--dry-run`. Kontroler wymaga aktywnego sprintu
`.planfile/sprints/current.yaml`, otwartego wpisu `HEALTH-*` zgodnego z szablonem
Willmana, stanu `ready`, domyślnej kolejki i spełnionych zależności.
W repozytorium zarządzanym potrzebny jest przydzielony katalog roboczy,
zgodny HEAD, zakres oraz aktualne zmienne właściciela, sesji, rewizji i tokenu
z kontrolera. Router nie tworzy przydziałów.

W Pythonie wywołaj `willman_ops.koru.autonomous_stimulus_cycle` z
`base_dir` ustawionym na katalog projektu, `max_tickets=1` i obiektem
`GitEvPolicy` w argumencie `gitev`. Jedno wywołanie wykonuje jeden cykl.
Dla polecenia „Uprość calc.py bez zmiany zachowania” ścieżka `apply_nl`
w Koru wymaga jawnego `gitev_bundle` i tworzy lokalny plan.

<!-- docs:section validation -->
## Zgoda na podgląd i ocena wyniku

Operator tworzy prywatny plik JSON poza projektem. Przykład pokazuje układ
pól dla syntetycznej funkcji `positive`. Uzupełnij rzeczywiste wartości.

```json
{
  "project": "/absolute/project",
  "image": "python@sha256:DIGEST",
  "suite": "unittest",
  "targets": {
    "HEALTH-001": {
      "file": "pkg/engine.py",
      "symbol": "positive",
      "sha256": "SOURCE_SHA256",
      "tests": ["tests/test_engine.py"],
      "cases": [{"id":"zero","args":[0]}, {"id":"bool","args":[true]}]
    }
  }
}
```

Oba skróty mają po 64 cyfry szesnastkowe. Wskaż lokalny obraz z Pythonem
i wymaganymi zależnościami. Dostępne są `unittest` i `pytest`.
Najpierw dodaj `--policy /ścieżka/policy.json --preview --dry-run`.
Usunięcie `--dry-run` przy włączonym `--preview` zezwala na wysłanie
zatwierdzonej funkcji do oqllm. Klient używa `OQLLM_API_KEY` lub zapisanych
poświadczeń. Opcja `--max-tickets 1` ogranicza cykl do jednego zadania.

`gitev_review_required` oznacza zgodność w sprawdzonych przypadkach.
Przejrzyj plik w `artifacts/stage/preview/candidate/`, podstawiając wartości
`artifacts` i `stage` z wyniku. Przed przyjęciem zmiany uruchom pełne testy projektu.

<!-- docs:section risks -->
## Wznowienie i zatrzymanie

Dla tych samych wejść i uprawnień obowiązuje limit dwóch żądań. Ponowienie jest możliwe
po HTTP 429, 502, 503 lub 504 przy krótkim czasie oczekiwania albo po
wykryciu zmiany zachowania. Wskazówka o typach ma stałą treść i pozostaje
w obrębie projektu. Zmiana katalogu zadania nie usuwa tej wskazówki.

Zachowaj ten sam prywatny katalog stanu z prawami 0700. Kolejny cykl pomija
zapisane próby. Przy `gitev_uncertain` sprawdź rozliczenie żądania i jego
potwierdzenie u dostawcy. Nie kasuj rezerwacji. Zaprzestanie wywołań kończy
pilotaż. Domyślna kolejka pozostaje bez zmian.
