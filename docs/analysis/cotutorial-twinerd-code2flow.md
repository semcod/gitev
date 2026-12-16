---
{
  "schema": "wellmanifest.docs/document/v1",
  "id": "cotutorial-twinerd-code2flow",
  "kind": "analysis",
  "version": 1,
  "title": "Pilotaż GitEv z CoTutorial i Twinerd na module code2flow",
  "status": "proposed",
  "owner": "semcod/gitev",
  "scope": "repository",
  "created": "2026-12-16",
  "updated": "2026-12-16",
  "review_after": "2027-03-16",
  "source_revision": "642c5c10220962fed3a03ce49ce60629fae09fe9",
  "affected_repositories": ["semcod/gitev"],
  "evidence": [
    "repo://semcod/gitev/semcod/gitev/gitev/orchestrate.py",
    "repo://semcod/gitev/semcod/gitev/gitev/typed_patch.py",
    "repo://semcod/gitev/semcod/gitev/gitev/stream.py",
    "repo://semcod/gitev/semcod/gitev/gitev/sensors.py",
    "repo://semcod/gitev/docs/assets/cotutorial-twinerd/evidence.json",
    "repo://semcod/gitev/docs/assets/cotutorial-twinerd/code2flow.gif",
    "receipt:cotutorial-twinerd-code2flow/sha256:d55553ffa86f79b847797547cebed73b153cdac1c9c710b2e95ad3abe2c4fe97"
  ]
}
---

# Pilotaż GitEv z CoTutorial i Twinerd na module code2flow

**GitEv przywrócił poprawny plik po wskazówce, że błąd dotyczy jednego
słowa.** Wywołanie `gitev-orchestrate` bez tej wskazówki zakończyło się
błędem odczytu JSON. CoTutorial poprowadził próby w terminalu i potwierdził
sześć ekranów odtworzenia wyników na pulpicie Twinerd.

![Pilotaż GitEv. Po wprowadzeniu literówki przechodzą cztery z pięciu testów. Po naprawie ze wskazówką przechodzi pięć.](../assets/cotutorial-twinerd/code2flow.gif)

[Otwórz GIF](../assets/cotutorial-twinerd/code2flow.gif) ·
[Pobierz dane pomiarowe i skróty SHA-256](../assets/cotutorial-twinerd/evidence.json)

<!-- docs:section question -->
## Pytanie

Czy lokalne modele `d1:2b` i `qwen3.5:4b` potrafią przywrócić obsługę
deklaracji `flowchart LR` w GitEv, a CoTutorial i Twinerd pozwalają
udokumentować wynik bez udostępniania prywatnego pulpitu?

<!-- docs:section scope -->
## Zakres

Badaliśmy GitEv w rewizji [642c5c1](https://github.com/semcod/gitev/tree/642c5c10220962fed3a03ce49ce60629fae09fe9).
Próbką był [moduł validation.py z semcod/code2flow](https://github.com/semcod/code2flow/blob/0e50224d1af6839f96104df0fac95e878b24d5fb/code2flow/validation.py)
o rozmiarze 4525 bajtów. W oryginale poprawna deklaracja przechodziła test.
Literówkę wprowadziliśmy celowo w odizolowanej kopii. Repozytorium
`semcod/code2flow` pozostało bez zmian.

<!-- docs:section method -->
## Jak odtworzyć eksperyment

1. Pobierz wskazany plik poleceniem `git show 0e50224d1af6839f96104df0fac95e878b24d5fb:code2flow/validation.py`
   w repozytorium próbki. Umieść kopię jako `validation.py` w katalogu
   źródłowym testu. Dodaj osobny katalog kontrolny z testem odczytu
   `{"node":"A"}` przez `json.loads`. Oba katalogi muszą być czytelne
   dla użytkownika kontenera o UID 65534.
2. Dodaj pięć testów `unittest` do `tests/test_validation.py`. Wywołuj
   `validate_mermaid_file` na tymczasowym pliku UTF-8 z tabeli poniżej.
   Test braku pliku dostaje nieistniejącą ścieżkę. Użyj tego samego zestawu
   w każdym porównaniu.
3. Uruchom `uriops-refresh` na obu katalogach i `gitev-sandbox prepare`
   dla źródła i kontroli. Wyłącznie w `candidate/source/validation.py`
   zamień `startswith(("graph", "flowchart"))` na
   `startswith(("graph", "flowchrt"))`. Potwierdź przez
   `gitev-sandbox compare`, że zawodzi tylko `test_flowchart`.
4. W każdej próbie zacznij od świeżej kopii. CoTutorial 0.11.0 uruchamiał
   przygotowanie, porównanie, naprawę i weryfikację przez akcje `pty_run`
   z zależnościami między krokami. Wariant CLI korzystał z opcji
   `--side source --file validation.py --model qwen3.5:4b --budget 2 --apply`
   oraz ścieżek do sesji, rejestru, katalogów próbki i obrazu Docker.
5. W próbie 6 użyj `gitev.orchestrate.run` z tymi samymi ustawieniami.
   Przez argument `patch` przekaż `typed_patch.run` z funkcją generującą,
   która wywołuje `stream.generate` z `response_format=stream.PATCH_SCHEMA`
   i dopisuje do standardowego promptu poniższą instrukcję. Nie podawaj
   modelowi prawidłowej odpowiedzi.

> Fix a single-word typo causing the failing test. Use just the misspelled word as old and its correction as new. Do not copy surrounding code. Copy before_sha256 exactly from the input.

GitEv uruchamiał sprawdzanie składni i `unittest discover -s tests -v`
w kontenerach Python 3.12 bez sieci, z montowaniem tylko do odczytu,
limitem 1 CPU i 512 MiB pamięci. Identyfikator obrazu jest w pliku
`evidence.json`. Po naprawie porównaliśmy też zawartość obu katalogów
z kopiami wejściowymi.

<!-- docs:section evidence -->
## Wyniki pomiarów

| Dane wejściowe | Oczekiwanie | Oryginał | Z literówką | Po próbie 6 |
| --- | --- | --- | --- | --- |
| `flowchart LR\n    A --> B\n` | Brak błędów | OK | **Błąd** | OK |
| `graph TD\n    A --> B\n` | Brak błędów | OK | OK | OK |
| `A --> B\n` | `Missing graph declaration` | OK | OK | OK |
| Brak pliku | `File not found` | OK | OK | OK |
| `graph TD\n    A[open\n` | `Unclosed` | OK | OK | OK |
| Osobny test JSON | Wartość `A` pod kluczem `node` | OK | OK | OK |

| Próba | Wariant | Tokeny wyjściowe Qwen | Wynik |
| --- | --- | ---: | --- |
| 1 | CLI, pełny moduł | 2048 | GitEv zgłosił `JSONDecodeError` przy pierwszym znaku. |
| 2 | CLI, wydzielona funkcja | — | Błędne uprawnienia kopii uniemożliwiły odczyt testów. Modele nie zostały wywołane. |
| 3 | Jak w próbie 2 po poprawieniu uprawnień | 671 | Ponowny błąd odczytu JSON przy pierwszym znaku. |
| 4 | `model_repair.repair`, pełny moduł | 101 | Zmiana odbiegała od wzorca bajtowego. Kontrola odrzuciła ją przed testami i GitEv przywrócił kopię z literówką. |
| 5 | `orchestrate.run`, pełny moduł i schemat JSON | 2048 | Qwen przepisał kod do pola `old`. Odpowiedź urwała się w polu `new`. |
| 6 | Jak w próbie 5 ze wskazówką o jednym słowie | 77 | Qwen zwrócił `flowchrt` → `flowchart`. GitEv potwierdził `probes_passed`. |

<!-- docs:section facts -->
## Co potwierdziliśmy

- W próbie 6 lokalny D1 wskazał Qwen spośród opcji `qwen3.5:4b` oraz
  `STOP`. GitEv sprawdził skrót wejścia, jednoznaczność zamiany i składnię.
  Skrót SHA-256 pliku po naprawie jest identyczny ze skrótem oryginału
  `d64ce30270a9dc6ed91521eb714b1a011c2e50bf3e101d1456182f262db014c7`.
- Wstępne wywołanie `target_status` CoTutorial ocenił jako `ambiguous`.
  Po sprawdzeniu prywatnego pulpitu przez `targets_list` przeszło sześć
  par akcji `windows_list` i `desktop_observe` przez Twinerd MCP 0.1.0.
  Pięć przejść wykonał `SessionManager.press_key` przez kroki terminalowe
  CoTutorial. Przed każdym przejściem i po nim sprawdziliśmy tytuł okna.
- Animacja przedstawia odtworzenie wybranych wyników na osobnym pulpicie
  Twinerd. Zrzuty ekranu złożyliśmy w pętlę o długości 24,13 s, z 18
  klatkami o rozmiarze 1120 × 700. Czas wyświetlania dobraliśmy do czytania.

<!-- docs:section hypotheses -->
## Hipoteza

Polecenie ograniczenia zmiany do jednego słowa mogło zapobiec ponownemu
przepisywaniu całego modułu. Do oceny tego efektu potrzeba powtórzeń
z identycznym wejściem oraz innymi przykładami.

<!-- docs:section limitations -->
## Ograniczenia

To jeden sztucznie wywołany błąd i pięć testów przygotowanych na potrzeby
pilotażu. Pełny zestaw testów projektu code2flow pozostaje poza zakresem.
Warianty różniły się warunkami, więc ich liczba nie daje miary skuteczności.
Katalog modeli nie podał skrótu D1. Udana próba korzystała z API
i dodatkowej wskazówki. Kod GitEv oraz ustawienia jego CLI pozostały
bez zmian.

<!-- docs:section recommendations -->
## Zalecenia

Przed szerszym testem warto dodać do CLI obsługę niepełnej odpowiedzi JSON
z czytelnym wynikiem próby i sprawdzić ograniczanie wielkości poprawki
na kilku niezależnych przykładach. Dla tej konfiguracji Twinerd warto
potwierdzać pulpit przez listę dostępnych celów i tytuł okna.
