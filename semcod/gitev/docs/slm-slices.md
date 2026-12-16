# Małe zadania dla modeli kodujących w GitEv

Moduł `gitev.slm` przygotowuje krótkie polecenia o zmianę kodu Python i składa odpowiedzi w osobnym katalogu do testów. Wybór modelu, uruchomienie testów, decyzja o zapisie i publikacja pozostają po stronie operatora lub kontrolera. W tej wersji GitEv nie wysyła kodu do usługi modelowej.

## Co dał eksperyment

16 grudnia 2026 r. na RTX 4060 porównaliśmy pięć poprawek w jednym małym module. Badaliśmy identyfikator z cyframi ASCII, log z cudzysłowami, porcjowanie iteratora, deduplikację list oraz limit opóźnienia dla bardzo dużych wykładników. Kod początkowy oblał wszystkie pięć prób. OQLLM obsłużył lokalny `qwen3.5:4b` Q4_K_M z wyłączonym trybem rozumowania, temperaturą 0, ziarnem 42 i kontekstem 4096 tokenów. Łączny budżet odpowiedzi wynosił 1600 tokenów na wariant, czyli 320 przy osobnych wywołaniach.

| Treść żądania | Cały moduł, wynik | Czas | Osobne funkcje, wynik | Łączny czas |
| --- | ---: | ---: | ---: | ---: |
| Metadane JSON przed kodem | 0/5 | 8,21 s | 0/5 | 6,41 s |
| Kod i krótki cel | 1/5 | 11,18 s | 0/5 | 8,39 s |
| Cel i przykłady z testów | 1/5 | 7,45 s | 1/5 | 10,04 s |
| Cel, przykłady i wskazówki do algorytmu | 5/5 | 5,45 s | 4/5 | 7,72 s |

To jeden przebieg dla każdej kombinacji. Czasy obejmują odpowiedzi po rozgrzaniu, bez testów. Dla całego modułu mierzyliśmy zachowanie w Willbench. Dla wycinków wymagaliśmy też zgodności z dozwolonym zakresem. Przykładowo model poprawnie rozpoznał identyfikator, ale dodał globalny import. Ta odpowiedź nie weszła do złożonego kodu. W wariancie zbiorczym import na poziomie modułu mieścił się w zakresie edycji.

Przygotowałem wskazówki osobno dla każdego zadania. Zawierały istotną część rozwiązania, w tym wybór `shlex.split`, wzorzec wyrażenia regularnego i granicę dla przesunięcia bitowego. Koszt ich przygotowania jest poza pomiarem. Moduł może samodzielnie wybrać proste przykłady, nie wymyśla algorytmu. Na małym, spójnym pliku jedno doprecyzowane żądanie było najszybsze i zużyło 574 tokeny wejścia wobec 886 za pięć próśb. Dzielenie ułatwiło ograniczenie zmian i ponowienie pojedynczej próby.

Pierwsza zapisana uwaga o zakresie dała blok Markdown i ponownie import globalny. Dopiero przekazanie dokładnego pierwszego wiersza funkcji w `--retry URN scope` dało poprawną odpowiedź w 1,04 s. Cztery inne odpowiedzi zachowały identyfikatory. Po złożeniu Willbench potwierdził **5/5**. To dodatkowa próba poza limitem pierwszego przebiegu. Jednego wywołania podczas naprawy zapisu odpowiedzi nie dało się odtworzyć, więc pominięto je w punktacji.

[Surowe dane syntetyczne](slm-slices.report.json) zawierają żądania, odpowiedzi, sumy SHA-256, zestawy sprawdzające i kolejność pomiarów. Każdy zachowany wynik odtworzono w izolacji za pomocą [Willbench](https://github.com/dockuri/willbench/blob/3b5b4d86078d389a3c651ce80bac6880be1546e5/willbench/code_bench.py). Treść odpowiedzi traktuj jako niezaufaną. Użyj `execute_test` w środowisku z bubblewrap. Blok `tests` definiuje po jednej funkcji `run_tests(scope)` na zadanie. Dla pojedynczego wycinka najpierw sprawdź jego zakres. [Wcześniejszy pomiar kwantyzacji](https://github.com/uritime/urtlog/blob/main/docs/analysis/rtx4060-code-quantization-2026-12-16.md) zmieniał też budżet, format i liczbę poleceń, więc nie da się z niego wyizolować wpływu rozmiaru modelu.

## Plan, pojedyncza próba i złożenie zmian

Uruchamiaj z katalogu pakietu `semcod/gitev` w repozytorium lub z zainstalowanym pakietem. Przykład używa bieżącego katalogu jako korzenia wejść. Zmienna `RUN` wskazuje prywatny, nowy katalog serii w obszarze operacyjnym projektu. Do przekazania ścieżek z odstępami używaj tablic argumentów.

```bash
python -m gitev.slm plan --root . --out "$RUN/plan" \
  --target 'gitev/sandbox_transaction.py#L30-L60' 'Simplify the checks. Preserve all rejections and the order of authorization.' \
  --test tests/test_sandbox_transaction.py --test tests/test_recipe_e2e.py
```

1. Kontroler zapisuje `pin` ze standardowego wyjścia poza obszarem odpowiedzi. Każdy `--target` łączy osobny cel z konkretnym zakresem. Sama ścieżka wybiera wszystkie funkcje modułu i metody klas. Dla dużego refaktoru rozdziel pracę według zależności. Najpierw ustal kontrakty, potem zmieniaj ich implementacje, na końcu sprawdź wywołania i integrację.
2. `plan.json` zawiera zamknięty zbiór plików i skróty. Adres `gitev://source/gitev/sandbox_transaction.py?sha256=…#L30-L60` wskazuje ścieżkę względem korzenia i domknięty przedział numerowany od 1. Pełny adres z planu działa także jako wejście. `urn:gitev:slice:<sha256>` identyfikuje zakres w danej wersji pliku. Zmiana celu zmienia identyfikator żądania. Dla wielu repozytoriów kontroler wiąże plan z osobnym korzeniem i rewizją każdego repozytorium.
3. Dla każdego `jobs/<id>/messages.json` rozpocznij świeżą rozmowę. Do OQLLM przekaż wyłącznie tę tablicę jako `messages`. Ustal rolę `code` zgodnie z polityką operatora. Kontroler zapisuje tekst odpowiedzi w `$RUN/replies/<id>.txt`. Model nie podaje ścieżek, numerów wierszy, poleceń ani sum kontrolnych. `KEEP` oznacza zachowanie oryginału. Odpowiedź przerwaną przez limit odrzuć przed złożeniem.
4. Przekaż otrzymany wcześniej skrót jako `PIN`. Opcja `--only "$URN"` pozwala sprawdzić jeden wycinek przed skompletowaniem reszty. Każda próba wymaga nowego katalogu wyjścia.

```bash
python -m gitev.slm preview --root . --bundle "$RUN/plan" --pin "$PIN" \
  --replies "$RUN/replies" --out "$RUN/preview"
```

5. GitEv weryfikuje skróty, składnię, strukturę AST i zachowanie sygnatur, po czym zapisuje osobne `baseline/`, `candidate/` oraz `checks.json`. Poprawki do jednego pliku składa od końca. Katalogi zawierają pełne zmieniane pliki, dopasowane pliki testowe i jawne `--support` dla zależności Python. To ograniczenie zbioru danych. Izolację wykonania zapewnia osobny zatwierdzony proces testowy.
6. Kontroler porównuje te same przypadki przed i po zmianie. Jeśli trzeba ponowić próbę, ponownie wywołaj `plan` z tymi samymi argumentami wejściowymi, nowym `--out` i `--retry "$URN" scope`, `syntax` albo `test`. Zachowaj wyłącznie odpowiedzi o identycznym ID. Ustal limit prób i po jego wyczerpaniu skieruj problem do mocniejszego modelu lub człowieka.

## Dobór testów i ograniczenia

Podaj pliki testowe przez kolejne `--test`. `--coverage` akceptuje JSON z `coverage json --show-contexts` lub mapę `files → line_to_tests` z Testless. Użyj pomiaru dla tego samego źródła z tymi samymi względnymi ścieżkami. GitEv łączy trafienia w linie z odwołaniami AST do nazw i dopuszcza wyłącznie przypadki znalezione w zadeklarowanych plikach. Rozpoznaje E2E po członie `e2e` w nazwie, parametrów pytest nie zawęża. Brak danych, aliasy, wywołania dynamiczne, identyczne nazwy i zmiany publicznego API wymagają szerszej kontroli. Puste pole w `focused_argv` oznacza brak selekcji. Żaden wynik nie zwalnia z końcowych kontroli.

Dla `execute_granted` z wersji `d79bb66` sprawdziliśmy 134 pliki testowe. Trzy selektory jednostkowe i jeden E2E uruchomiły 14 przypadków w pełnym drzewie zaufanego repozytorium. Mediana z trzech prób wyniosła **2,94 s** z planowaniem wobec **13,38 s** dla całego pakietu GitEv. Pełna próba obejmowała 425 zaliczonych testów i 2 pominięte. To pomiar wcześniejszej informacji o błędzie dla jednej funkcji. E2E wymaga także kompilatora, URIOps i narzędzi systemowych. Dla takich testów użyj przygotowanego środowiska integracyjnego.

- Budżet domyślny wynosi 4096 bajtów serializowanych wiadomości i 60 wierszy kodu. `--bytes` i `--lines` nie zastępują tokenizera. Zostaw zapas na szablon i odpowiedź. Plik może mieć do 4 MB, wejścia łącznie 32 MB, plan do 512 żądań, odpowiedź do 8192 bajtów.
- Przekroczenie budżetu dzieli ciało funkcji na kompletne instrukcje. Niepodzielny blok wymaga mniejszego celu lub większego budżetu. Obsługiwany jest UTF-8 i kod Python. Zmiany globalnych importów, dekoratorów, sygnatur i publicznych interfejsów wymagają odrębnego planu.
- Włączaj `--examples` wyłącznie dla zaufanych, zanonimizowanych danych. Do wiadomości może trafić do trzech prostych asercji z literałami dla bezpośrednio importowanej funkcji. Nie podawaj tajemnic w źródłach, przykładach ani poleceniu. Nie wysyłaj całej rozmowy, pełnego logu, drzewa projektu ani wielu niezależnych decyzji w jednym bloku JSON.

## Integracja z Koru i narzędzia pomocnicze

| Projekt | Zastosowanie |
| --- | --- |
| [semcod/find](https://github.com/semcod/find) | W badaniu wyszukano narzędzia w indeksie 1279 projektów. Wybieraj kandydatów przed czytaniem treści plików. |
| [semcod/koru](https://github.com/semcod/koru) | W `repair_runs/context_broker.py` można rejestrować fakty o URN, wersji i statusie testów. Pilot jednoplikowy ma limit 12 000 bajtów i zbiera katalog testów. Adapter może pobrać gotowe `messages` z GitEv i zwracać wynik osobno dla każdego ID. |
| [semcod/code2llm](https://github.com/semcod/code2llm) i [semcod/code2flow](https://github.com/semcod/code2flow) | Graf wywołań pomaga dobrać bezpośrednich klientów i kolejność zmian. Do promptu wystarczą istotne warunki kontraktu. |
| [semcod/testless](https://github.com/semcod/testless) | Dostarcza mapę przypadków i wierszy obsługiwaną przez selektor. |
| [semcod/testwins](https://github.com/semcod/testwins) | Oddzielne scenariusze TestQL dla GUI i powłoki po zmianie interfejsu. |
| [dockuri/willbench](https://github.com/dockuri/willbench) | Izolowane uruchamianie syntetycznych odpowiedzi w tym eksperymencie. |

Sugerowany adapter Koru zachowuje zatwierdzone środowisko, reguły dostępu i porównanie przed zmianą i po niej. Po zmianie zależności odświeża plan. Zakresy z jednego pliku nie powinny równolegle zapisywać wspólnej kopii. Ten moduł nie zmienia domyślnego zachowania Koru ani ścieżki publikacji GitEv.
