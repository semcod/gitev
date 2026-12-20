---
{
  "schema": "wellmanifest.docs/document/v2",
  "id": "projan-refactoring",
  "kind": "analysis",
  "version": 2,
  "title": "Jak pomiary Projana zmieniają kolejkę refaktoryzacji GitEv",
  "status": "proposed",
  "owner": "semcod/gitev",
  "scope": "repository",
  "updated": "2026-12-20",
  "source_revision": "923a03f68877cb3c4838dd6439fbefd3e68de746",
  "priority": "P2",
  "evidence": [
    "receipt:sha256:28f6e76cebe544dbe85c3484df37bbfafad50d7a057ebbcb5bfdcfd255ab7d3b",
    "receipt:sha256:99987d7618acc98122169ea6f355910afbd32ca594fd8e283d47b020ed3ac278",
    "receipt:sha256:2c9df2f45016e9c8f67a6ad38fcbe1a01686db3ec93291f16f42027c2628294f",
    "receipt:sha256:6d285e8710398c1807b530c8be5b6057c0e47c14d318db94ed586c47af739259",
    "receipt:sha256:4684d69f66fb2ec049cf43ec8e04ea442f389000c67a7a1614c2c1f785f5e4fe",
    "receipt:sha256:cf12b94387e9b43039a7622b3b0d2a1bb28cff346f8dbc1b8b21db6ff02c8c32"
  ]
}
---

# Jak pomiary Projana zmieniają kolejkę refaktoryzacji GitEv

<!-- docs:section summary -->
## Którą zmianę warto przejrzeć

Lokalny GitEv z zadania 091 przygotował plany dla czterech z 15 funkcji
w `fixop`. Tylko wydzielenie `_collect_deploy_paths`
zmniejszyło liczbę wskazań bez nowych ostrzeżeń. Propozycja czeka na
przegląd. Warto dopisać typy `dirpath: Path` i `-> list[str]` w pomocniku.
Projekt pozostał bez zmian.

<!-- docs:section details -->
## Od źródeł do listy pracy

W `semcod/fixop` (`bf01e4e2c543a4596859b9e01ffae581159a8750`
z lokalnymi raportami) sprawdzono 20 artefaktów. Analiza 35 plików
(w tym 20 plików Pythona) wykazała 91 funkcji i 9 klas.

Ten sam pomiar dał `REFACTOR[0]` w TOON i 17 wskazań w
`project/planfile-tickets.yaml`. Złożoność cyklomatyczna (CC) 15 funkcji
oznaczonych jako `god_function` wynosiła 4–11, poniżej progu 15 w TOON.
14 funkcji miało ponad sześć zapisów, a pięć wywoływało ponad dziesięć innych.
Cztery spełniały oba kryteria. Pozostałe dwa wskazania dotyczyły wspólnych zapisów.

Dwie grupy podobieństw reDUP i 196 zgłoszeń Prefact z Ruff pomagają ocenić ryzyko.
DOQL, eksporty i streszczenia nie wyzwalają refaktoryzacji.

Adapter wykorzystuje bibliotekę Projana 0.3.0, code2llm 0.5.183,
reDUP 0.4.49 i Prefact 0.1.69. Liczy wspólne zapisy dla co najmniej
pięciu rozpoznanych funkcji w pliku. Wybór przypadkowej funkcji przez
code2llm zmieniał wcześniej wynik między przebiegami. Dziesięć pomiarów
repozytorium Projana po korekcie dało zgodne wyniki.

Po przekazaniu dziewięciu plików testowych siedem funkcji wymagało
podziału, cztery nie miały dopasowanego testu, a cztery dały plan.
Statyczne dopasowanie importu i wywołania wymaga potwierdzenia testem.

<!-- docs:section validation -->
## Co wykazało ponowne mierzenie

| Funkcja | CC przed → po oraz CC pomocnika | Pary przypadków | Wynik |
| --- | --- | ---: | --- |
| `scan_deploy_dir` | 6 → 2 oraz 5 | 108 | Jeden sygnał mniej |
| `check_port` | 7 → 4 oraz 4 | 288 | Obie funkcje oznaczone |
| `check_containers_running` | 7 → 3 oraz 5 | 252 | Nowe ostrzeżenie o wspólnych zapisach |
| `classify_error` | 10 → 7 oraz 5 | 2093 | Problem przeszedł do pomocnika, doszły dwa sygnały `data_clump` |

Dla każdej pary wersji w kontenerach bez sieci przeszły te same 102 testy.
Wyniki 2741 dodatkowych par przypadków były zgodne.
Polecenia zdalne symulowano.
Po pierwszym wydzieleniu w kopii liczba wskazań spadła z 15 do 14,
a planów z czterech do trzech. GitEv odrzucił stary wybór dla kolejnej
funkcji. Wycofanie zmiany przywróciło pierwotną listę.

GitEv przeszedł 678 testów oraz 10 podtestów. Na 276 plikach GitEv
dwa pełne skany i odczyt z pamięci podręcznej dały identyczne wyniki.
Po uproszczeniu `_inventory` i `_summarize` ich CC
spadła odpowiednio z 20 do 11 oraz z 20 do 9. Dla `update` spadła
z 15 do 10. Te funkcje nadal przekraczają próg liczby zapisów.

Koru w zadaniu 520 wybrał identyczne zakresy dla `scan_deploy_dir` oraz
`classify_error` i odrzucił osiem innych poleceń. W dwóch wersjach Willmana wyniki
`clarify` oraz `no_work` zatrzymały zależne zadania. Kolejka zapisała je
jako `failed`. Obsługę wyboru i zatwierdzenia warto oddzielić od wykonania.

<!-- docs:section risks -->
## Jak włączyć odświeżanie

Po zmianie źródeł wywołuj `gitev.projan.refresh` albo wysyłaj wiersz
`refresh` do `python -m gitev.projan --stream`. Przykład znajduje się
w `semcod/gitev/PROJAN.md` w rewizji źródłowej. Błąd skanu zachowuje ostatni
poprawny stan. Zmiana zawartości wymaga ponownego pomiaru całego zakresu.
Tylko odświeżenie zapisuje stan. Odrzucenie starego planu zachowuje
zmiany do kolejnego odczytu. Zdarzenia dostarcza proces wywołujący.
Przed zastosowaniem zmiany oceń czytelność, zgodność i skutki uboczne.
Pilotaż nie uruchamiał modelu ani wdrożenia.
