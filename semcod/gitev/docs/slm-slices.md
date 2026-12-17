# Małe zadania dla modeli kodujących w GitEv

Moduł `gitev.slm` przygotowuje krótkie polecenia o zmianę kodu Python i składa odpowiedzi w osobnym katalogu do testów. Wybór modelu, uruchomienie testów, decyzja o zapisie i publikacja pozostają po stronie operatora lub kontrolera. Samo planowanie w `gitev.slm` odbywa się lokalnie bez wywołań modelu.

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

## Automatyczne wskazówki z wzorców

Opcja `--reference` wskazuje dodatkowy plik Python z rozwiązaniami, które można przeanalizować. Można ją powtarzać. Wybierz wcześniej sprawdzone implementacje z tego samego projektu i podaj tylko pliki potrzebne do zadania. GitEv nie importuje tych plików. Nie kopiuje ich do katalogów testowych. Zmiana choćby jednego z nich unieważnia plan.

```bash
python -m gitev.slm plan --root . --out "$RUN/plan" \
  --target src/log_attributes.py 'Preserve shell quoting in log attributes.' \
  --reference src/legacy_log.py --test tests/test_log.py --examples
```

Dla funkcji o zbliżonych nazwach lub opisach moduł analizuje AST i przekazuje wyłącznie nazwy rozpoznanych operacji oraz krótkie wskazówki ze stałego słownika. Wzorzec może np. podpowiedzieć zastosowanie `shlex.split`, a porównanie dwóch wyników testów może wykazać, że otaczające spacje wpływają na wynik. `--examples` nadal wymaga zaufanych, zanonimizowanych testów. Wzorce nie przenoszą komentarzy, tekstów literałów ani dowolnych instrukcji z pliku referencyjnego. Sprzeczne remisy, zbyt mały budżet lub zmiana pojedynczych instrukcji powodują pominięcie wskazówki. Pominięcie nie rozszerza zakresu.

Szczegóły decyzji są w `job["guidance"]`. Adres `uri` wiąże funkcję referencyjną z jej plikiem, skrótem i wierszami. W Pythonie `plan(..., references=[...], records=records, environment=environment)` może uwzględnić zaufany eksport doświadczeń URIBus w formacie `gitev.experience/v1`. W polu `problem` zapisz identyfikator z metadanych wskazówki, w `strategy` jej pełny adres URI. GitEv wykorzystuje istniejący mechanizm `experience.rank`. Korzysta z pozytywnych obserwacji w danym środowisku i pomija strategię z co najmniej tyloma porażkami co sukcesami. Zmiana pliku wzorca zmienia jego adres. Za autentyczność dostarczonych obserwacji odpowiada kontroler. Moduł nie przeszukuje historii automatycznie.

### Przekazanie do Koru

Poza Koru wywołanie `job, messages = gitev.slm.verified_request(root, bundle, pin, urn)` sprawdza aktualność wejść przed przekazaniem jednego żądania. Dla każdej próby używaj skrótu zwróconego przez zaufane wywołanie `plan`. Sam skrót odczytany z niezaufanego katalogu nie potwierdza jego pochodzenia.

Adapter Koru z ticket-511 wiąże korzeń z zapisanym przebiegiem naprawy. Wymaga wersji GitEv z funkcją `verified_request`.

```python
from koru.repair_runs.gitev_slm import prepare_slice

item = prepare_slice(store, run.id, bundle=bundle, pin=receipt["pin"], urn=job["urn"])
messages = item.messages
reply_name = item.request_id + ".txt"
```

Do bazy trafiają identyfikatory, skróty, rozmiar i liczby przypadków. Treść wiadomości pozostaje w pamięci na potrzeby jednej próby. Przed kolejnym żądaniem adapter ponownie sprawdza wejścia, także po restarcie magazynu SQLite. Operator odpowiada za powiązanie właściwego planu z przebiegiem, wybór modelu, egzekwowanie uprawnień, uruchomienie testów w izolacji oraz przegląd wyniku.

### Porównanie wskazówek

[Raport z żądaniami, testami i odpowiedziami](slm-hints.report.json) zawiera dwie serie syntetyczne. Użyto tej samej wersji Qwen3.5 4B Q4_K_M przez lokalny OQLLM, temperatury 0, ziarna 42, kontekstu 4096 i limitu 320 tokenów na funkcję. Kolejność wariantów zmieniała się przy kolejnych funkcjach. Wynik wymagał pełnej odpowiedzi, przyjęcia przez kontrolę zakresu i przejścia testu w izolacji Willbench. Model widział proste przykłady. Zestawy oceniające były oddzielne.

| Seria i wariant | Wynik | Tokeny wejścia | Czas łączny |
| --- | ---: | ---: | ---: |
| Pierwsza, same przykłady | 1/5 | 800 | 7,41 s |
| Pierwsza, początkowe rozpoznanie operacji | 2/5 | 868 | 7,77 s |
| Pierwsza, końcowe wskazówki automatyczne | 3/5 | 972 | 8,70 s |
| Pierwsza, przygotowane wskazówki ręczne i przykłady | 4/5 | 1063 | 5,71 s |
| Nowe zadania, same przykłady | 1/5 | 736 | 9,79 s |
| Nowe zadania, wskazówki automatyczne | 4/5 | 885 | 3,90 s |

Pierwsza seria posłużyła do dostrojenia opisu operacji, rozpoznania ograniczeń na podstawie testów i podania pierwszych wierszy funkcji przy imporcie. W raporcie pozostają obie próby pośrednie. Końcowa wersja nadal nie poradziła sobie z identyfikatorem i porcjowaniem iteratora. W drugiej serii zastosowano zamrożony zestaw reguł. Model poprawnie obsłużył CSV, zliczanie słów, kodowanie segmentu URL i JSON. Parser parametrów URL nadal gubił powtórzone klucze i puste wartości. Kontrola zakresu tych błędów nie wychwyci, dlatego potrzebne są testy zachowania.

Wzorce były specjalnie przygotowanymi, analogicznymi funkcjami o pokrewnych nazwach. Pomiar obejmuje po jednej próbie na kombinację, bez rozgrzewki, planowania i testów w czasie generacji. Skrócenie czasu drugiej serii zależało m.in. od jednej uciętej odpowiedzi w wariancie bazowym. Wynik nie określa oczekiwanej skuteczności w całym repozytorium. Przed zastosowaniem na większą skalę oceń na własnych zadaniach odsetek zmian zaakceptowanych po pełnym zestawie testów.

## Korekta po nieudanym teście

Do poprawki jednej literówki w kopii kandydującej użyj osobnego polecenia
`gitev-orchestrate`. Wymaga ono przygotowanej sesji `gitev-sandbox`,
aktualnego rejestru URIOps oraz obrazu Dockera przypiętego skrótem.
Poniższy przykład zakłada lokalne OQLLM na porcie 11434. Kontroler przekazuje
modelowi treść wybranego pliku i końcówki diagnostyki z nieudanych prób
wybranej strony. Przed uruchomieniem sprawdź, czy mogą trafić do modelu.

```bash
gitev-orchestrate --out "$SESSION" --side source --file validation.py \
  --registry "$REGISTRY/current.json" --root "$REPOS" --image "$IMAGE" \
  --model qwen3.5:4b --port 11434 --budget 2 --word-only --apply
```

D1 może zatrzymać próbę lub wskazać podany model. Budżet 2 obejmuje jedną
decyzję i jedną propozycję. Bez `--apply` orkiestrator zatrzymuje się przed
generowaniem. Do obejrzenia samej propozycji służy `gitev-patch --word-only`
bez `--apply`. Ten wariant zwraca fragmenty kodu na standardowe wyjście.

Opcja `--word-only` ogranicza `old` i `new` do 1–64 znaków słowa w rozumieniu
wyrażenia regularnego Pythona `\w`. Obejmuje litery, cyfry i podkreślenie.
Stary ciąg musi wystąpić dokładnie raz jako całe słowo i nigdzie indziej,
również wewnątrz dłuższego słowa. To ograniczenie tekstowe. Zmiana jednego
słowa nadal może zmienić logikę programu. Przepisanie importów za pomocą
`--old` i `--new` wymaga osobnego uruchomienia bez tej opcji.

GitEv sprawdza zamknięty schemat odpowiedzi, SHA-256, składnię Pythona
i kompletność strumienia. Odrzucona propozycja daje `proposal_rejected`
i kod wyjścia 2. Przy `incomplete_generation` sprawdź czas oczekiwania
i obciążenie hosta. Przy `word_scope_exceeded` sprawdź granice edycji.
Zniknięcie testu po edycji powoduje wycofanie zmiany. Wynik `probes_passed`
dotyczy tylko skonfigurowanych prób. Publikacja pozostaje zablokowana.

## Wskazówki z przykładów

Przy włączonych przykładach i wzorcach GitEv uwzględnia typ wyniku.
Dla listy list proponuje zbieranie porcji w pętli nawet wtedy, gdy wzorzec
używa generatora. Dla słownika list oraz jawnego wymogu zachowania pustych
wartości przypomina o `keep_blank_values=True`. Podaje też pełny import
`urllib.parse`. Każdy z tych warunków wymaga niezależnego testu poza promptem.

### Cyfry ASCII

Wskazówkę o cyfrach ASCII GitEv dodaje tylko wtedy, gdy cel wymaga cyfr ASCII,
a przykłady zawierają parę różniącą się wyłącznie cyframi, np. `AL-4` przyjęte
i `AL-４` odrzucone. Sama różnica liter lub wielkości znaków nie wystarcza.
Gdy wynik jest liczbą całkowitą z jedynego pola cyfr, model dostaje gotowy
wzorzec `re.fullmatch(r'X([0-9]+)Y', s, flags=re.ASCII)` z `int(m.group(1))`.
Podgląd analizuje AST bez uruchamiania propozycji i bez kompilowania wzorca.
Zgłasza `missing-capture-group`, gdy kod wywołuje `group(1)` na dopasowaniu
bez grupy, oraz `unicode-digit-escape` przy `\d` bez flagi ASCII.
Ostrzeżenia trafiają do pola `warnings` i niczego nie blokują. O wyniku
decydują testy.

[Pomiary](slm-ascii.report.json) na zamrożonych zestawach: pierwszy wariant
dał remis 4/8, wariant pokazujący tylko `([0-9]+)` pogorszył wynik do 2/8
i został odrzucony. Ostateczny wariant na 12 nowych zadaniach osiągnął 8/12
wobec 4/12 na main (5 wygranych, 1 przegrana). Kierunek jest dodatni, ale
próba jest mała (test znaków p=0,22). Ostrzeżenie `missing-capture-group`
objęło wszystkie 4 nieudane propozycje i żadnej udanej.

### Kiedy GitEv doprecyzuje operację

Przy wzorcu z jednym iteratorem i pętlą z `islice` oraz widocznym wyniku
w postaci listy list GitEv wskazuje miejsce importu i warunek zakończenia.
Zbieraj porcje aż do pierwszej pustej listy. Krótka porcja nadal zawiera
dane. W testach sprawdź pusty iterator, niepełną grupę, dokładną wielokrotność
rozmiaru i niedozwolony rozmiar.

Dla zapytania URL GitEv rozpoznaje w AST wywołanie
`parse_qs(urlsplit(...).query)`, także przy aliasach importów. Może użyć go
do rozstrzygnięcia remisu wśród najwyżej ocenionych wzorców, gdy cel zawiera
słowa `URL` i `query`, a podane przykłady pełnych adresów potwierdzają wynik
i kolejność kluczy. Przynajmniej jeden wynik musi być niepusty. Żądanie
sortowania lub dalsza sprzeczność wzorców wyklucza takie rozstrzygnięcie.
Podaj jawnie `keep blank values`, jeśli puste pola mają pozostać w wyniku.

[Zestawy prób i skróty odpowiedzi](slm-transfer.report.json) rozdzielają
porównanie doboru wskazówek od wpływu dodatkowego zdania o imporcie.
Pole `checks` w każdym zadaniu listy `frozen.tasks` opisuje sprawdziany oceniające.
Do polecenia modelu trafia wyłącznie jawny przykład z pola `example`.

## Normalizacja odpowiedzi

Małe modele często otaczają kod blokiem Markdown mimo zakazu w poleceniu. Zdarza się
też, że metodę klasy zwracają od kolumny zero. `preview` usuwa dokładnie jeden
otaczający blok ```` ``` ```` i wcina metodę do kolumny oryginału. Nie wcina kodu
z wielowierszowym literałem tekstowym. Każdą taką zmianę zapisuje w polu `warnings`
jako `markdown-fence-stripped` albo `method-reindented`. Wynik nadal przechodzi pełną
kontrolę składni, AST, sygnatury i zakresu. Błąd odpowiedzi podaje URN wycinka,
aby kontroler wiedział, którą próbę ponowić.

## Pilotaż na semcod/swop

16 grudnia 2026 r. GitEv naprawiał w `semcod/swop` dwa rzeczywiste błędy
widoczne przy zainstalowanym `doql` 0.1.3. `graph_builder` czytał strony
wyłącznie jako słowniki. `DoqlBridge._build_spec` gubił sekcje, których importer
`doql` nie modeluje. Przed zmianą 6 z 192 testów nie przechodziło.

`qwen3.5:4b` poprawił oba wycinki `graph_builder` w pierwszej próbie. Wycinek
mostu wymagał trzech prób i eskalacji do `qwen3:8b`. Mały model raz po raz
traktował obiekt `doql` jak słownik, a w trzeciej próbie zgubił ścieżkę bez
`doql`. Testy tego nie wykryły. Po eskalacji przeszło 192 z 192 testów,
a ścieżka bez `doql` działała. Cztery z sześciu odpowiedzi odrzucił ścisły
podgląd z powodu formatu, nie treści. Po normalizacji zostały przyjęte i sprawdzone.

GitEv nie wybrał wtedy żadnego testu dla prywatnych funkcji wywoływanych przez
publiczne API. Od ticket-058 bierze testy publicznych funkcji, które je wywołują,
i zapisuje je w `via`. Od ticket-061 `plan --optional doql` dodaje do `checks`
przebieg z zablokowanym pakietem. Ten przebieg odrzuca ukrytą regresję
(22 testy nie przechodzą) i przepuszcza przyjętą odpowiedź.
[Pełne dane pilotażu](slm-pilot-swop.report.json) zawierają cele, skróty
odpowiedzi i wynik każdej próby.

## Tryb ekstrakcji

Podział długiej funkcji wymaga nowych funkcji pomocniczych. W trybie `function`
odpowiedź musi być jedną funkcją, więc taki podział był odrzucany. Flaga
`plan --extract` pozwala dopisać nowe prywatne funkcje pomocnicze przed celem.
Flaga trafia do zadania i polecenia, więc zmienia ich identyfikator.

Docelowa funkcja musi być ostatnia i zachować sygnaturę oraz dekoratory.
Wcześniej wolno umieścić tylko nowe funkcje o nazwie zaczynającej się od `_`,
bez dekoratorów i bez `__`. Nazwa nie może zasłaniać istniejącej definicji,
przypisania ani importu. Importy, klasy i inny kod modułu są odrzucane.
Dla metody pomocnicze stają się metodami tej samej klasy.

## Pilotaż na semcod/diagit

Cel to `parse_process_uri` (82 wiersze, fala B). `qwen3.5:4b` od razu podzielił
funkcję na pomocnicze, co tryb `function` odrzucił. W trybie `--extract` podgląd
przyjął obie odpowiedzi. `stage` zbudował pełną kopię bez ręcznego kopiowania.
Pełny zestaw testów odrzucił oba warianty: 7 testów dla `qwen3.5:4b`
i 3 testy dla `qwen3:8b`. Żaden błędny wariant nie przeszedł, więc wynik
to eskalacja do człowieka.

Lokalna bramka modeli przerywała 408-sekundową odpowiedź `qwen3:8b` po 180 s.
Od ticket-063 `run` pobiera odpowiedź strumieniowo i zapisuje błąd przy zadaniu.
Cele dłuższe niż około 60 wierszy dziel na mniejsze kroki ekstrakcji.
[Pełne dane pilotażu](slm-pilot-diagit.report.json) zawierają skróty odpowiedzi
i wynik każdej próby.

## Ekstrakcja deterministyczna

`python -m gitev.slm extract --target 'plik.py#Lx-Ly' _nazwa --out KATALOG`
przenosi zakres pełnych instrukcji z ciała funkcji do nowej prywatnej funkcji
pomocniczej. Model nie bierze w tym udziału. Pomocnik trafia przed definicję
najwyższego poziomu, która zawiera funkcję. Kilka celów w jednym pliku daje
pomocników w kolejności bloków.

Argumentami pomocnika są lokalne nazwy funkcji, które blok czyta i które są
na pewno przypisane przed blokiem. Wynikami są nazwy przypisane w bloku
i używane po nim, zanim zostaną ponownie przypisane. Nazwa przypisana tylko
w bloku zostaje zmienną lokalną pomocnika. `return` w bloku zmienia się w `return True, wartość`. Wywołanie
zwraca wartość, gdy flaga jest ustawiona. Gałąź `if`, która kończy się `return`
lub `raise`, nie przerywa pewnego przypisania w pozostałych gałęziach.

Narzędzie odmawia, gdy nie umie dowieść równoważności. Dotyczy to generatorów,
`await`, `global`, `nonlocal`, `del`, operatora `:=`, `locals()`, `super()`,
nazw prywatnych klasy, docstringu i zmiennej przypisanej tylko na części ścieżek.
Po zmianie ciało pomocnika musi mieć to samo AST co blok po zamianie `return`.
`stage --extraction KATALOG` sprawdza skrót źródła i buduje pełną kopię do testów.
Poza repozytorium Git `stage` kopiuje też pliki z kropką, takie jak `.github/`
i `.dockerignore`. Pomija tylko artefakty narzędzi i własne katalogi GitEv.
Wcześniej gubił te pliki, przez co testy przepływów `planfile` nie przechodziły.

Na `diagit` `parse_process_uri` skrócił się z 82 do 23 wierszy przez pięciu
pomocników, po jednym na rodzinę adresów. Na `planfile` `_update_local_ticket`
skrócił się z 96 do 27 wierszy przez czterech pomocników. Wyniki testów zawiera
[raport](slm-extract-blocks.report.json).

### Typy w pomocnikach

Argument, który jest parametrem funkcji, dostaje adnotację tego parametru.
`*args` i `**kwargs` dostają typy kontenerów. Pomocnik bez wyniku i bez `return`
dostaje `-> None`. Pozostałe argumenty i wynik pole `untyped` w paragonie
wymienia z nazwy, bo zmiennych lokalnych nie da się otypować bez analizy typów.

Przy dostarczaniu do `diagit` (PR semcod/diagit#120) ścisły `mypy` odrzucił
pomocniki bez typów. Typy uzupełnił człowiek. Wzór `found, value` zamienił
na `Process | None`, bo każde `return` w tych blokach tworzy komunikat.
W bibliotekach z `mypy --strict` traktuj wynik `extract` jako szkic analizy
wejść i wyjść, a nie gotową zmianę.
