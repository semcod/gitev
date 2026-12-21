# GitEv z bieżącymi pomiarami Projana

Moduł `gitev.projan` wymaga systemu POSIX, zaufanego środowiska GitEv oraz
osobnego interpretera z bibliotekami Projana. Działa lokalnie. Podczas
pomiaru nie uruchamia aplikacji, testów, modelu ani polecenia `projan`.
Katalog planu zawiera fragmenty kodu i skróty plików. Chroń go jak źródła.

## Pierwszy pomiar

Przykład dla Bash i instalacji Projana przez uv. Uruchom z katalogu
`semcod/gitev` wewnątrz checkoutu zawierającego ten moduł lub z zainstalowaną
paczką GitEv. Ustaw `primary` na główny katalog repozytorium GitEv.

```bash
set -euo pipefail
primary="$HOME/github/semcod/gitev"
repo="$(realpath "$HOME/github/semcod/fixop")"
state="$primary/.subactor/recovery/live-projan/fixop"
projan_python="$(dirname "$(realpath "$(command -v projan)")")/python"
cmd=(python -B -m gitev.projan --project "$repo" --state "$state"
     --projan-python "$projan_python" --ruff "$(command -v ruff)")
tests=()
for file in "$repo"/tests/test_*.py; do
  tests+=(--test "tests/$(basename "$file")")
done
obs="$("${cmd[@]}" "${tests[@]}")"
jq '{snapshot, cached, delta, counts:.triage.counts,
     matches:[.triage.rows[] | select(.status=="test_match")]}' <<<"$obs"
```

Każdy projekt potrzebuje osobnego katalogu stanu (0700) poza badanym
drzewem. Pominięcie `--ruff` wyłącza reguły Ruff w Prefact. Bez `--test`
GitEv pokazuje pomiary i funkcje bez dopasowania testów.

## Kolejne zmiany

Do istniejącego procesu obsługującego zmiany podłącz
`"${cmd[@]}" "${tests[@]}" --stream`. Każdy wiersz `refresh` na wejściu
wyzwala jeden wynik JSON. Zamknięcie wejścia kończy pracę. Sam proces
nie obserwuje systemu plików. Po dodaniu lub usunięciu testu odśwież
listę argumentów. Z Pythona wywołuj `gitev.projan.refresh` po każdym
zdarzeniu. Opcja `--force` wymusza ponowne liczenie.

GitEv sprawdza zawartość plików, konfigurację i biblioteki. Zmiana
wymaga pełnego skanu wybranego zakresu. Przy `cached=true` dopasowanie
testów nadal jest aktualizowane. `delta` opisuje dodane, wycofane,
zmienione i przesunięte funkcje względem ostatniego zapisanego pomiaru.
Plan i podgląd odczytują stan. Tylko odświeżenie zapisuje nowy pomiar,
więc odrzucony plan nie ukryje zmian przy następnym odświeżeniu.
Usunięcie z listy nie dowodzi naprawy. Błąd zwraca `blocked`, zachowuje
ostatni poprawny pomiar i ustawia kod końcowy 2 również po kolejnych
udanych zdarzeniach. Konsument powinien sprawdzać każdy wynik.

## Plan dla wybranej funkcji

Sprawdź zakres i testy. Przykład wymaga dokładnie jednego dopasowania.

```bash
target="$(jq -er '[.triage.rows[] | select(.status=="test_match"
  and .file=="src/fixop/deploy.py" and .symbol=="scan_deploy_dir")]
  | if length==1 then .[0].id else error("review selection") end' <<<"$obs")"
snapshot="$(jq -er .snapshot <<<"$obs")"
"${cmd[@]}" --snapshot "$snapshot" --target "$target" --test tests/test_deploy.py
```

Po sprawdzeniu aktualnych wierszy dodaj do ostatniego polecenia
`--extract 205 216 _collect_deploy_paths`, aby uzyskać prywatny podgląd
i powtórny pomiar z podmienionym plikiem. Zakres dotyczy jednej wersji
`fixop`. Zmiana źródeł unieważnia stary wybór. GitEv ponownie wiąże
bieżące testy ze skrótem planu. `review_concerns` wskazuje zastrzeżenia,
a `fewer_signals` opisuje jedynie zmianę metryk.

## Granice

- Sprawdzone biblioteki to Projan 0.3.0, code2llm 0.5.183, reDUP 0.4.49
  i Prefact 0.1.69. Adapter korzysta z wewnętrznych metod wyboru plików.
  Wykorzystuje zakres domyślny bez raportów TOON, etapu DOQL i eksportów.
- Do planu trafia jedna synchroniczna funkcja Pythona bez dekoratorów,
  generatorów i powtórzonych definicji, z CC ≥ 15 lub sygnałem
  `god_function`. Granice planu to 60 wierszy i 4096 bajtów komunikatów.
  reDUP i Prefact dostarczają kontekstu. Współdzielone zapisy liczymy
  dla pięciu lub więcej rozpoznanych funkcji w pliku.
- Zakres wejściowy obejmuje do 4096 plików, 4 MB na plik i 64 MB łącznie.
  Pomiar dopasowuje do 4096 jawnie wskazanych plików testowych w ramach
  32 MB łącznego wejścia, bez limitu 512 kandydatów przeznaczonego dla planów.
  Każdy kandydat ma jeden wynik z globalnego indeksu testów. Przy tworzeniu
  propozycji nadal wybieramy do 100 plików testowych.
  Dopasowanie rozpoznaje bezpośrednie wywołania przez
  importy. Pośrednie testy wymagają osobnej oceny.
- Każdy plan wymaga przeglądu, pełnych testów oraz kontroli skutków
  ubocznych. Moduł nie zmienia projektu ani kolejki. Wynik `clarify`
  wstrzymuje zależne kroki w Willmanie. Starsze wersje kolejki oznaczają
  takie zadania jako `failed`. Lokalna integracja z zadaniami Willmana
  668 i 669 zachowuje stan `needs_input` i obsługuje pomiar na jawne
  wywołanie. Po zastosowaniu zatwierdzonej zmiany wyślij kolejne `refresh`.
