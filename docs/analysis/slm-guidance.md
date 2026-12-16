---
{
  "schema": "wellmanifest.docs/document/v1",
  "id": "slm-guidance",
  "kind": "analysis",
  "version": 1,
  "title": "Kiedy wskazówka GitEv pomaga małemu modelowi poprawić funkcję?",
  "status": "draft",
  "owner": "semcod/gitev",
  "scope": "repository",
  "created": "2026-12-16",
  "updated": "2026-12-16",
  "review_after": "2027-03-16",
  "source_revision": "083c2bb29bac6758e03034c58804874f4b2e2545",
  "affected_repositories": ["semcod/gitev"],
  "evidence": [
    "https://github.com/semcod/gitev/pull/53",
    "repo://semcod/gitev/semcod/gitev/docs/slm-transfer.report.json",
    "repo://semcod/gitev/docs/assets/slm-guidance/attempts.json",
    "repo://semcod/gitev/docs/assets/slm-guidance/observations.jsonl",
    "https://github.com/wellmanifest/slm/blob/a11e956a1f469d445040c804de51e98bc37a1c93/.governance/slm.policy"
  ]
}
---

# Kiedy wskazówka GitEv pomaga małemu modelowi poprawić funkcję?

<!-- docs:section question -->
## Czy udało się zautomatyzować poprzednie poprawki?

W pierwszym porównaniu liczba poprawnych odpowiedzi wzrosła z **2/6 do 5/6**.
Cały przyrost dotyczył odczytu parametrów URL. Dla iteratorów oba warianty
uzyskały 2/3. Dopiero w drugim porównaniu, na czterech innych zadaniach,
dodatkowe zdanie o imporcie zwiększyło wynik z **2/4 do 4/4**.

<!-- docs:section scope -->
## Zakres

Punktem wyjścia były dwa błędy z [pilotażu napraw](slm-repair-pilot.md).
Sprawdzaliśmy generowanie pojedynczych funkcji Pythona w GitEv.
[PR #53](https://github.com/semcod/gitev/pull/53) zmienia dobór podpowiedzi.
Żadna z wygenerowanych funkcji nie trafiła do kodu produktu.

<!-- docs:section method -->
## Jak rozdzieliliśmy wpływ zmian

1. Przed każdą serią zapisaliśmy zadania, przykłady, wzorce, sprawdziany
   i parametry modelu oraz obliczyliśmy skrót zestawu. Każde zadanie miało
   dwie wersje polecenia. Zmienialiśmy kolejność wersji po każdym zadaniu.
2. Lokalny Qwen3.5 4B w Ollama pracował z temperaturą 0, ziarnem 42,
   kontekstem 4096 i limitem 320 tokenów odpowiedzi. Każda próba miała
   osobny kontekst. Model widział po jednym przykładzie. Dodatkowe testy
   pozostały poza poleceniem.
3. W serii `transfer` porównaliśmy dotychczasowe podpowiedzi z wersją
   opisującą zakończenie pętli oraz sposób dekodowania zapytania URL.
   GitEv szuka w drzewie składniowym wzorca `parse_qs(urlsplit(...).query)`.
   Przy remisie sprawdza zgodność z wynikami widocznych przykładów,
   w tym z kolejnością kluczy. Pomija sprzeczne dopasowania.
4. W serii `import` punktem odniesienia była ulepszona wersja z pierwszej
   serii. Jedyną różnicą w czterech parach było dodatkowe zdanie
   „First put import itertools inside the function.” Obie wersje pokazywały
   już początkowe linie funkcji wraz z importem.
5. Sprawdziliśmy zakres zmian przez `preview`. W odrębnych środowiskach
   Willbench z izolacją Bubblewrap sprawdziliśmy wersję początkową,
   przyjęte do testu propozycje oraz połączone funkcje. Sukces pierwszej
   próby wymagał kompletnej odpowiedzi, właściwego zakresu i zaliczenia
   przykładu oraz dodatkowych sprawdzianów.

<!-- docs:section facts -->
## Wyniki pierwszych odpowiedzi

| Seria i zadania | Wersja bazowa | Po zmianie | Co wykryła kontrola |
| --- | ---: | ---: | --- |
| `transfer`, trzy adresy URL | 0/3 | 3/3 | Dwie odpowiedzi zawierały znaczniki Markdown. Trzecia sortowała klucze. |
| `transfer`, trzy iteratory | 2/3 | 2/3 | W obu wersjach `bundle_lines` pomijała import. |
| `import`, cztery nowe iteratory | 2/4 | 4/4 | Wersja bazowa pomijała import w `segment_feed` i `bundle_buffer`. |

W pierwszej serii jedno ponowienie `bundle_lines` z informacją o błędzie
testu zwróciło identyczną odpowiedź. Po dodaniu przez agenta jednego
lokalnego importu wszystkie sześć funkcji przeszło test po połączeniu.
W drugiej serii wszystkie cztery funkcje przeszły ten test bez poprawek.

Osobno powtórzyliśmy dwa znane zadania po pierwszej zmianie wskazówek.
`tag_map` przeszła test. W `page_rows` pętla była poprawna, ale zabrakło
importu. Po dodaniu go przez agenta test przeszedł. Te dwie obserwacje
oraz ponowienie `bundle_lines` nie zmieniają wyników pierwszych odpowiedzi.

<!-- docs:section evidence -->
## Jak sprawdzić wynik

[Zestawy i pomiary](../../semcod/gitev/docs/slm-transfer.report.json)
zawierają dane obu serii, identyfikatory wersji, skróty wiadomości i odpowiedzi.
[Łańcuch 23 zdarzeń](../assets/slm-guidance/observations.jsonl) powstał
po doświadczeniu z lokalnych zapisów odpowiedzi. Czas zdarzenia odpowiada
zapisaniu odpowiedzi na dysku. `inputHash` wskazuje skrót wiadomości.
Zdarzenia mają tryb `PLAN` i opisują obserwacje z testów. Publiczny zapis
pomija surowe odpowiedzi.

[Oceny 20 pierwszych prób](../assets/slm-guidance/attempts.json) stosują
[12 reguł Policy DSL](https://github.com/wellmanifest/slm/blob/a11e956a1f469d445040c804de51e98bc37a1c93/.governance/slm.policy).
Ocenę przeprowadziliśmy po doświadczeniu z marginesem 512 tokenów.
Tylko cztery propozycje z drugiej serii osiągnęły stan `REVIEW`.
Pozostałe 16 otrzymało `BLOCKED`. Dla całego zestawu wymagamy ponownej
weryfikacji dokładnie tych odpowiedzi po ich połączeniu. Poprawka agenta
zmienia zestaw, więc nie spełnia tej reguły dla pierwotnych odpowiedzi.
Dla odrzuconych odpowiedzi bez wykonania nie potwierdziliśmy izolacji
wykonania. Żadna ocena nie udziela zgody na publikację.

Poniższy skrypt uruchomiony w katalogu GitEv sprawdza skróty zestawów
i liczy pierwsze odpowiedzi bez uruchamiania modelu.

```python
import hashlib
import json
from pathlib import Path

data = json.loads(Path("semcod/gitev/docs/slm-transfer.report.json").read_bytes())
for series in data["series"]:
    raw = json.dumps(series["frozen"], sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    assert hashlib.sha256(raw.encode()).hexdigest() == series["frozen_sha256"]
    names = {task["name"] for task in series["frozen"]["tasks"]}
    for arm in series["frozen"]["arms"]:
        rows = [r for r in series["runs"] if r["arm"] == arm]
        assert len(rows) == len(names) and {r["name"] for r in rows} == names
        print(series["id"], arm, sum(r["result"] == "passed" for r in rows), "/", len(rows))
```

[Manifest WellManifest Report](slm-guidance.report.json) wiąże analizę
z dowodami. Skróty odpowiedzi pozwalają sprawdzić posiadane kopie.
Bez nich z publicznych danych można odtworzyć zliczenia i oceny reguł.

<!-- docs:section hypotheses -->
## Jak interpretować zmianę

Powtórzenie importu w opisie algorytmu mogło ułatwić modelowi zachowanie
zależności. Sam warunek końca pętli nie dał wzrostu liczby zaliczonych
testów. W zadaniach URL zmieniliśmy jednocześnie dobór wzorca i treść
wskazówki, więc wynik nie rozstrzyga o wkładzie każdego z tych elementów.

<!-- docs:section limitations -->
## Ograniczenia

Dziesięć funkcji syntetycznych pochodzi z dwóch bliskich rodzin problemów.
W drugiej serii wykorzystaliśmy wiedzę o błędach z pierwszej oraz te same
sprawdziany brzegowe dla iteratorów. Porównania mają różne punkty odniesienia.
Jedno ziarno i jeden model nie wystarczają do oceny powtarzalności ani
samodzielności przy zmianach wielomodułowych.

<!-- docs:section recommendations -->
## Co dalej

Przed kolejnym eksperymentem wybierz funkcje z innego projektu i osobne
sprawdziany. Zmierz niezależnie rozstrzyganie remisów i podanie sygnatury.
Zachowaj kontrolę importów, kolejności kluczy i wyniku po integracji.
Po powtórzeniu identycznej błędnej odpowiedzi przerwij próbę i przekaż
przypadek do przeglądu.
