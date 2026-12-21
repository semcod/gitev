---
{
  "schema": "wellmanifest.docs/document/v2",
  "id": "koru-willman-pilot",
  "kind": "analysis",
  "version": 1,
  "title": "GitEv, Koru i Willman w kolejnych zadaniach refaktoryzacji",
  "status": "proposed",
  "owner": "semcod/gitev",
  "scope": "repository",
  "updated": "2026-12-20",
  "source_revision": "f3a7a45562f8192c1c94d833f2d2fb9c2ca025b9",
  "priority": "P2",
  "evidence": [
    "repo://heyasa/willman/tests/test_gitev_preview.py",
    "repo://heyasa/willman/tests/test_gitev_dispatch.py",
    "repo://heyasa/willman/tests/test_gitev_verify.py",
    "receipt:sha256:c87fe91bcddd87b39cb072028a7b3b35bcf409cee7fee9a7d0c7fdc9c33f674a",
    "receipt:sha256:1a05ea844162ba429a80666c2ef94a7663d242ca302bfa60cde3098bb66d4e9e",
    "receipt:sha256:a40413dca7f4ba99496d3ac7367d15fcb2ea428a8465702a9d5654f2050973fc",
    "receipt:sha256:7cea9b401671a05c350234305c16f7b9ff9ff4eb46a5ab9ea3cb0e31cdac6b62",
    "receipt:sha256:ee1ef92825333a2476d1070811047e1a590d7654aa7d865eb95e9b442b50af72",
    "receipt:sha256:0b23dab7151648ac3ff5694a77a19b7bd5234d1e18b00d02c010ef0891696024",
    "receipt:sha256:2e5d6f1baccb8ff4a7c0e32b10e1496bff949ec285aed652a746cd27cb3000b7"
  ]
}
---

# GitEv, Koru i Willman w kolejnych zadaniach refaktoryzacji

<!-- docs:section summary -->
## Wynik

W trzech kolejnych cyklach Willman przygotował dwa podglądy do przeglądu,
po czym pominął oba zadania. Żaden cykl nie zmienił źródeł ani nie zamknął
zadania. [Instrukcja uruchomienia](../INFORMATION/KORU_WILLMAN.md) dotyczy
lokalnych gałęzi pilotażu.

<!-- docs:section details -->
## Kiedy powstaje propozycja

Willman rozpoznaje ścisły szablon wpisów zdrowia kodu. Koru wybiera
jedną funkcję z zatwierdzonego pliku i ponownie sprawdza dane przed żądaniem.
GitEv sprawdza strukturę zmiany. Testy i porównania w Dockerze działają bez sieci.

Przegląd lokalny objął 125 ścieżek sprintów w katalogach semcod i paxlet-com.
Dwie ścieżki były aliasami. W pozostałych 123 sprintach było 411 wpisów
i zero otwartych zadań pasujących do warunków wstępnych GitEv.

W 15 projektach Willman ocenił 155 wpisów z raportów
przy limicie 20 na projekt. Pokazał do dwóch plików na projekt i dziesięciu
funkcji na plik. W 25 plikach z 14 projektów było 136 funkcji mieszczących
się osobno w limicie 60 linii i 4096 bajtów komunikatów.
GitEv przeanalizował 351 plików testowych. Dopasowanie po nazwach lub
wywołaniach znalazł dla 40 funkcji w 13 plikach z 9 projektów.
Samo dopasowanie nie potwierdza pokrycia.

Na odizolowanej kopii `semcod/pactfix` z rewizji `aa93277` trzy istniejące
testy Markdown przeszły, lecz żaden nie wywołał `_split_bash_comment`
ani `_brace_unbraced_bash_vars` z `server.py`. Po dodaniu wyłącznie w kopii
dwóch testów z 12 przypadkami dla komentarzy, cudzysłowów i zmiennych
wszystkie pięć testów przeszło. Koru zweryfikował dwa osobne fragmenty
o rozmiarach 1160 i 1864 bajtów. Była to lokalna próba planowania.
Projekt i jego kolejka pozostały bez zmian. Nie wysłano kodu do modelu.

<!-- docs:section validation -->
## Dowody i ograniczenia pomiaru

Końcowe rewizje lokalne obejmowały Koru `d5dfbf56a71c0cc870128f464a8f1fa20dc179ef`
i Willmana `7837480627f8eec617af588095ff714fe7535700`.
Do `api.oqllm.com` wysłano wyłącznie funkcje syntetyczne. Model
`deepseek/deepseek-v4.1-flash-1214` zgłosił łącznie 275 tokenów wejścia i 34 wyjścia.
Konfiguracja wskazywała OpenRouter. Brakuje niezależnego potwierdzenia
dostawcy dla konkretnych wywołań.

| Cykl | Wynik | Testy przed i po | Porównania |
| --- | --- | --- | --- |
| 1 | `positive` uproszczone do `x > 0` | 3 i 3 | 4/4 |
| 2 | `nonempty` uproszczone do `bool(xs)` | 3 i 3 | 4/4 |
| 3 | obie próby pominięte | bez powtórki | bez zapytania |

Kolejka pominęła wdrożenie, dokumentację, naprawę i TypeScript.
Po wzmocnieniu kontroli wywołań odtworzono zapisane odpowiedzi offline.
Celowo wprowadzona odpowiedź zwracająca `1` zamiast `True` przeszła trzy
testy jednostkowe. Porównanie wykryło regresję. Ponowna próba i kolejne
zadanie dostały stałą wskazówkę o zachowaniu typów. Osobny test wykazał,
że wskazówka przechodzi między katalogami zadań tego samego projektu
i nie trafia do innych projektów. Test wywołujący funkcję
o tej samej nazwie z innego modułu został odrzucony. Rozszerzone zestawy objęły
342 testy i 24 podtesty Willmana, 325 testów Koru oraz 169 testów GitEv. Wszystkie przeszły.

<!-- docs:section risks -->
## Co dalej

Najpierw wybierz samodzielną funkcję z wiarygodnymi testami i przypadkami
granicznymi. Podgląd obejmuje tylko wskazany plik i wybrane testy.
Zależności pakietu mogą zatrzymać wykonanie. Dwa przykłady nie pozwalają
oszacować skuteczności na dużych projektach.

Przy naprawach błędów i migracjach warto wykorzystać izolację, kontrolę
wejść, wznowienie oraz pamięć rodzajów regresji. Oczekiwaną zmianę zachowania
trzeba opisać osobnym testem akceptacyjnym. Obecny router omija takie zadania.
W osobnym CLI `gitev.slm run` zaobserwowano kod 0 przy błędzie HTTP 502
we wpisie zadania. Lokalny wpis `PLF-009` opisuje potrzebną poprawkę.
