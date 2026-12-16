---
{
  "schema": "wellmanifest.docs/document/v1",
  "id": "slm-repair-pilot",
  "kind": "analysis",
  "version": 1,
  "title": "Naprawa literówek i dobór wskazówek dla małych modeli w GitEv",
  "status": "draft",
  "owner": "semcod/gitev",
  "scope": "repository",
  "created": "2026-12-16",
  "updated": "2026-12-16",
  "review_after": "2027-03-16",
  "source_revision": "48108ad0c3e4a335bfdec9df93c8de29a5ed2088",
  "affected_repositories": ["semcod/gitev"],
  "evidence": [
    "https://github.com/semcod/gitev/pull/50",
    "repo://semcod/gitev/docs/assets/slm-repair/observations.json",
    "repo://semcod/gitev/semcod/gitev/tests/test_bounded_repair.py",
    "repo://semcod/gitev/semcod/gitev/tests/test_slm_hints.py",
    "https://github.com/wellmanifest/slm/blob/a11e956a1f469d445040c804de51e98bc37a1c93/docs/analysis/slm-field-trials.json"
  ]
}
---

# Naprawa literówek i dobór wskazówek dla małych modeli w GitEv

<!-- docs:section question -->
## Kiedy można przyjąć propozycję modelu?

Po przygotowaniu środowiska GitEv odtworzył za pierwszym razem dwa z trzech
plików z literówką. Trzeci wymagał powtórzenia. W osobnym doświadczeniu
automatyczne wskazówki pomogły rozwiązać trzy z pięciu nowych zadań.
W obu doświadczeniach o wyniku decydowały kontrole poza modelem.

<!-- docs:section scope -->
## Zakres

Badaliśmy poprawki w kopiach `code2flow/validation.py` oraz generowanie
pojedynczych funkcji Pythona. W pierwszej próbie pracowały lokalne D1 2B
i Qwen3.5 4B. W drugiej porównaliśmy polecenia dla tego samego Qwena.
[Zmiana CLI](https://github.com/semcod/gitev/pull/50) ogranicza dopuszczalny
zakres poprawki. Późniejszy [PR dotyczący widoku zmian](https://github.com/semcod/gitev/pull/51)
oddziela repozytorium projektu od otaczającego je katalogu Git.
Nie zmienia wyniku pomiarów modelu.

<!-- docs:section method -->
## Jak sprawdzaliśmy zmiany

1. W osobnych sesjach Docker zmieniliśmy po jednym słowie. Wcześniejszy
   brak dostępu do kopii zatrzymał program przed wywołaniem modeli.
   Te uruchomienia opisują środowisko i nie wchodzą do mianownika.
2. Po każdej próbie porównaliśmy oryginał, plik z literówką i końcowy plik
   kandydata. Sprawdziliśmy też zawartość plików projektu kontrolnego.
   Sukces wymagał zgodności bajt w bajt z oryginałem i zaliczonych prób
   programu. GitEv nie przyznał uprawnienia do publikacji.
3. Dla każdej nowej funkcji porównaliśmy przykłady z tymi samymi przykładami
   i automatycznym doborem wskazówek. Testy oceniające pozostały poza
   poleceniem. Parametry Qwena obejmowały temperaturę 0, ziarno 42,
   kontekst 4096 i limit 320 tokenów odpowiedzi.
4. Pierwszą odpowiedź zachowaliśmy także po niepowodzeniu. Dopiero potem
   dla dwóch błędów dodaliśmy kategorię błędu, a w osobnym doświadczeniu
   konkretne operacje i typy.

<!-- docs:section evidence -->
## Jak sprawdzić wyniki

[Obserwacje JSON](../assets/slm-repair/observations.json) zawierają skróty
trzech stanów pliku, rozstrzygnięcia dla funkcji, identyfikatory wersji
i skróty odpowiedzi. Porównaliśmy 24 lokalne odpowiedzi z zapisanymi
skrótami SHA-256. Dziesięć pochodzi ze strojenia, dziesięć z porównania
parami, a cztery z ponowień i diagnostyki. Ostatnie 14 można zestawić z
[opublikowanymi danymi WellManifest SLM](https://github.com/wellmanifest/slm/blob/a11e956a1f469d445040c804de51e98bc37a1c93/docs/analysis/slm-field-trials.json).
Skróty umożliwiają sprawdzenie posiadanej kopii odpowiedzi. Pliki publiczne
nie zawierają prywatnych sesji.

W katalogu głównym GitEv odtworzysz zliczenie pierwszych odpowiedzi
i uruchomisz kontrole programu w przygotowanym środowisku testowym.

```sh
python3 - <<'PY'
import json
from pathlib import Path

data = json.loads(Path("docs/assets/slm-repair/observations.json").read_text())
for arm in ("examples", "auto"):
    rows = [r for r in data["paired"] if r["arm"] == arm]
    assert len({r["symbol"] for r in rows}) == len(rows) == 5
    print(arm, sum(r["result"] == "passed" for r in rows), "/", len(rows))
for row in data["cli"]:
    expected = "mutation" if row["reason"] == "timeout" else "original"
    assert row["candidate"] == row[expected] and row["control_unchanged"]
PY
make check
```

<!-- docs:section facts -->
## Wyniki

| Literówka | Pierwsza próba | Ponowienie |
| --- | --- | --- |
| `flowchrt` zamiast `flowchart` | Odtworzono plik | Zbędne |
| `Missng` zamiast `Missing` | Odtworzono plik | Zbędne |
| `foud` zamiast `found` | Limit czasu, bez zapisu | Odtworzono plik |

W trzeciej próbie po przerwaniu kandydat nadal miał skrót pliku z literówką.
Ponowienie rozpoczęło się od identycznej mutacji. Ostatecznie trzy z trzech
plików zgadzały się z oryginałem. Projekt kontrolny pozostał bez zmian
we wszystkich czterech przebiegach.

| Nowa funkcja | Same przykłady | Z automatycznym doborem wskazówek |
| --- | --- | --- |
| `build_number` | Błąd testu | Sukces |
| `page_rows` | Błąd testu | Błąd testu |
| `tag_map` | Odrzucono zakres | Odrzucono zakres, brak wskazówki |
| `shell_arguments` | Urwana odpowiedź | Sukces |
| `fold_unique` | Błąd testu | Sukces |
| **Razem** | **0/5** | **3/5** |

Ponowienie z kategorią błędu dało 0/2. Po sprecyzowaniu operacji
i typów obie funkcje przeszły testy. Dla `page_rows` pomogło wskazanie,
że pobieranie stron kończy dopiero pusta porcja. Dla `tag_map` rozwiązaniem
było użycie `parse_qs` z zachowaniem pustych pól oraz obsługą plusa
jako spacji. Import poza dozwoloną funkcją naruszał zakres.

<!-- docs:section hypotheses -->
## Co warto sprawdzić

Jawny warunek zatrzymania oraz sygnatura znanej funkcji bibliotecznej
mogą być skuteczniejsze od ogólnej nazwy błędu. Dobór wskazówki też
może zawieść. Dla `tag_map` selektor nie znalazł pasującej operacji.

<!-- docs:section limitations -->
## Ograniczenia

Wynik 9/10 na zadaniach do strojenia zawiera przypadki znane podczas prac.
Pozostała nieudana walidacja `ticket_id`. Wyniku nie łączymy z pięcioma
nowymi funkcjami. Diagnostyka 2/2 korzystała z wiedzy o konkretnych
błędach i nie podnosi wyniku 3/5. Trzy celowe literówki w tym samym pliku
nie wystarczą do oceny samodzielnych zmian w wielu modułach.

<!-- docs:section recommendations -->
## Następna próba

Przed pierwszym wywołaniem zamroź nowy zbiór i sprawdziany. Porównaj
osobno wpływ sygnatury, warunku zakończenia i diagnostyki. Dla literówek
włącz `--word-only` i odrzuć odpowiedź niepełną lub niejednoznaczną.
Po jednej kontrolowanej poprawce przekaż dalszy błąd do oceny człowieka.
Zachowaj oddzielnie wyniki pierwszej próby, ponowienia i testu po integracji.
