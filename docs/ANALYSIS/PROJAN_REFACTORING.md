---
{
  "schema": "wellmanifest.docs/document/v2",
  "id": "projan-refactoring",
  "kind": "analysis",
  "version": 1,
  "title": "Jak pomiary Projana zmieniają kolejkę refaktoryzacji GitEv",
  "status": "proposed",
  "owner": "semcod/gitev",
  "scope": "repository",
  "updated": "2026-12-20",
  "source_revision": "96504028c5ce8575f49963e4f7bc76a12fc6a21e",
  "priority": "P2",
  "evidence": [
    "receipt:sha256:c1c2082ebad7a0b4b45b2b7e3c0a49b847c90945d80b0a7bc38b01c129f6dbb4",
    "receipt:sha256:0bae8f2213a1580d0a275e26cb845f50550f0f7d56471c04bd380d6fb4b4bbf0",
    "receipt:sha256:b8f8d95ac1317928ac8b1f6c7f89a21e009bdd92bd0b5bd9fec0e6cd7f05c598",
    "receipt:sha256:6d285e8710398c1807b530c8be5b6057c0e47c14d318db94ed586c47af739259"
  ]
}
---

# Jak pomiary Projana zmieniają kolejkę refaktoryzacji GitEv

<!-- docs:section summary -->
## Którą zmianę warto przejrzeć

W lokalnej wersji GitEv z zadania 091 spośród 15 funkcji w `fixop` cztery
kwalifikowały się do planu. Tylko wydzielenie `_collect_deploy_paths`
zmniejszyło liczbę wskazań bez nowych ostrzeżeń. Propozycja czeka na
przegląd. Projekt pozostał bez zmian.

<!-- docs:section details -->
## Od źródeł do listy pracy

Na wejściu `semcod/fixop` (`bf01e4e2c543a4596859b9e01ffae581159a8750`
z lokalnymi raportami) zweryfikowano 20 plików manifestu.
Mimo `REFACTOR[0]` w TOON bezpośrednia analiza 35 plików dała 91 funkcji,
9 klas, 15 sygnałów `god_function` i dwa dotyczące wspólnych zapisów.
reDUP wykrył dwie grupy podobieństw, Prefact z Ruff wskazał 196 problemów.
Te ostatnie dane służą do oceny ryzyka.

Adapter wykorzystuje bibliotekę Projana 0.3.0, code2llm 0.5.183,
reDUP 0.4.49 i Prefact 0.1.69. Liczy wspólne zapisy dla co najmniej
pięciu rozpoznanych funkcji w pliku. Wybór przypadkowej funkcji przez
code2llm zmieniał wcześniej wynik między przebiegami. Dziesięć pomiarów
repozytorium Projana po korekcie dało zgodne wyniki.

Po przekazaniu dziewięciu plików testowych siedem funkcji wymagało
podziału, cztery nie miały dopasowanego testu, a cztery dały plan.
Dopasowanie sprawdza import i wywołanie. Samo dopasowanie nie potwierdza
pokrycia wykonaniem.

<!-- docs:section validation -->
## Co wykazało ponowne mierzenie

| Funkcja | CC przed → po oraz CC pomocnika | Pary przypadków | Wynik |
| --- | --- | ---: | --- |
| `scan_deploy_dir` | 6 → 2 oraz 5 | 108 | Jeden sygnał mniej |
| `check_port` | 7 → 4 oraz 4 | 288 | Obie funkcje oznaczone |
| `check_containers_running` | 7 → 3 oraz 5 | 252 | Nowe ostrzeżenie o wspólnych zapisach |
| `classify_error` | 10 → 7 oraz 5 | 2093 | Problem przeszedł do pomocnika, doszły dwa sygnały `data_clump` |

Dla każdej pary wersji w kontenerach bez sieci przeszły te same 102 testy.
Dodatkowe przypadki dały zgodne wyniki. Polecenia zdalne symulowano.
Po pierwszym wydzieleniu w kopii liczba wskazań spadła z 15 do 14,
a planów z czterech do trzech. GitEv odrzucił stary wybór dla kolejnej
funkcji. Wycofanie zmiany przywróciło pierwotną listę.

GitEv przeszedł 674 testy oraz 10 podtestów. Koru w zadaniu 520 wskazał
te same dwa badane zakresy. W dwóch wersjach Willmana wynik `clarify`
zatrzymał zadania zależne w próbnych kolejkach.

<!-- docs:section risks -->
## Jak włączyć odświeżanie

Po zmianie źródeł wywołuj `gitev.projan.refresh` albo wysyłaj wiersz
`refresh` do `python -m gitev.projan --stream`. Przykład znajduje się
w `semcod/gitev/PROJAN.md` w rewizji źródłowej. Błąd skanu zachowuje ostatni
poprawny stan. Zmiana zawartości wymaga ponownego pomiaru całego zakresu.
Właściciel projektu powinien ocenić czytelność, zgodność i efekty uboczne
przed zastosowaniem zmiany. Pilotaż nie uruchamiał modelu ani wdrożenia.
