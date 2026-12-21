# BST · Brawl Stars Tracker

Nieoficjalna dwujęzyczna aplikacja do śledzenia postępów graczy Brawl Stars. Publiczna strona prezentuje tylko dane syntetyczne.

| Co chcesz zrobić? | Od czego zacząć |
|---|---|
| Obejrzeć demo | [Uruchom stronę offline](#start-offline). Nie potrzebujesz konta dewelopera ani klucza. |
| Śledzić swoje konto lub grupę znajomych | [Skonfiguruj własny klucz i tagi](#własny-klucz-i-lista-graczy). Dane zbiera kolektor na Twoim komputerze. |
| Obejrzeć wyniki bez publikacji | Po pierwszym pobraniu wykonaj [lokalny podgląd](OPERATIONS.md#lokalny-podgląd-wyników). |

**Nigdy nie wklejaj klucza do strony, adresu URL, zgłoszenia błędu ani pliku w repozytorium.** Publiczne demo nie przyjmuje kluczy i nie pobiera statystyk odwiedzających. Wspólny klucz umożliwiłby innym korzystanie z uprawnień właściciela, nadużycia i wyczerpanie limitów zapytań.

## Demo i własna instancja

Publiczne demo GitHub Pages korzysta wyłącznie z generatora Pixel, Vega i Orbit. Adres po uruchomieniu czystego wydania to `https://<właściciel>.github.io/<repozytorium>/`. Ta instrukcja nie potwierdza stanu wdrożenia. Źródła i demonstracja należą do publicznego projektu. Prywatne dane i lista graczy pozostają w oddzielnej instancji. Przed przeniesieniem istniejącej instalacji przeczytaj [procedurę migracji i weryfikacji publikacji](MIGRATION.md).

**GitHub Pages może udostępniać publicznie stronę z prywatnego repozytorium.** W takim wdrożeniu każdy może pobrać cały eksport, także bez logowania. Znacznik noindex ogranicza indeksowanie i nie chroni dostępu. Domyślny tryb probe udostępnia tylko syntetyczny przykład. Zgoda na publikację statystyk musi być osobna i obejmować wszystkich graczy.

## Start offline

W katalogu projektu na Arch Linuxie z Pythonem 3.11+ i bazą stref czasowych uruchom

```sh
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Otwórz [pulpit](http://127.0.0.1:8000/) lub [Pearl](http://127.0.0.1:8000/#pearl). Zakończ serwer przez Ctrl+C. Użyj współczesnej przeglądarki z modułami JS, Map.groupBy i Intl. Nie otwieraj przez file://. Serwuj wyłącznie docs. Żadna funkcja strony nie wymaga tokena, serwera aplikacji ani CDN.

- Pulpit pokazuje przewagę, zmiany, rekordy, liczniki, sprzęt, klub i rozkład mocy. Pojedynek zestawia różnice, tempo, przewagi na postaciach i skuteczność wyborów.
- Kolekcja ma widok kafelków i tabeli, wyszukiwanie, progi, sortowanie oraz szczegóły. Historia ma zakresy, poprzednie okno, suwak, tekstową tabelę i eksport pełnego JSON.
- Bitwy i wspólna gra obejmują dziennik, filtry, mapy, tryby, serię, sesje, składy, przeciwników i próby. Przełącz perspektywę gracza, aby zobaczyć jego wyniki. Pearl łączy historię, lokalny cel i te same analizy z filtrem postaci.
- Wybierz dowolne konto i rywala nad tytułem. Widok 1 vs 1 oblicza prowadzenia, remisy, deficyty i przejęcia. Przy jednym koncie widoki wymagające pary podpowiadają dodanie rywala.
- Planer obsługuje cele każdej postaci, priorytety, własny próg mocy, szacowanie dostępności ulepszenia przy podanym koszcie i ręcznie wpisanych zasobach. Ranked prezentuje wyłącznie znane pola i zarejestrowane zmiany.
- PL/EN i motyw systemowy, jasny lub ciemny. Ustawienia i cel są przechowywane przez localStorage w danej przeglądarce. Tryb demo ma osobny cel.

## Przepływ danych

Kolektor Python korzysta wyłącznie z biblioteki standardowej. Każda synchronizacja odczytuje katalog oraz profil i dziennik dla każdego aktywnego tagu. Po walidacji transakcja SQLite zapisuje zmiany i deduplikuje mecze. SQLite pozwala sprawdzić klucze i odtworzyć eksport bez ponownego pobrania. Po ponownej walidacji wyjścia oddzielna usługa publikatora tego samego użytkownika może przenieść wyłącznie data.json do dedykowanej prywatnej kopii Git. Obie instancje mogą korzystać z GitHub Pages z osobnych repozytoriów. Frontend używa HTML, CSS, ES modules i wykresów SVG. Cloudflare Pages z Access pozostaje opcjonalnym wariantem. [Mapa kodu](docs/CODEBASE_MAP.md) · [Źródła, metodologia, schemat](DATA.md) · [Instalacja, bezpieczeństwo i odzyskiwanie](OPERATIONS.md).

## Wdrożenie użytkownika

[Kompletna instrukcja Fish](OPERATIONS.md) opisuje zatwierdzenie wydania, prywatny plik ~/.config/bst/api-token (0600), stan ~/.local/share/bst i timer systemd --user o 00:00 oraz co dwie godziny od 08:00 do 22:00 Europe/Warsaw. Usługi nie wymagają dodatkowych kont ani administratora. Procesy tego samego UID mogą odczytać sekret i zmienić wydanie. Publikacja jest domyślnie wyłączona.

### Własny klucz i lista graczy

1. **Przygotuj komputer.** W lokalnej kopii Git przejrzyj wybraną wersję i wykonaj kroki 1–2 z [instrukcji instalacji dla Arch Linux i Fish](OPERATIONS.md). Zainstalujesz zatwierdzoną kopię kolektora i jednostki systemd użytkownika. Do lokalnego używania BST nie potrzebujesz własnego repozytorium na GitHubie.
2. **Uzyskaj klucz.** Zarejestruj się lub zaloguj w [portalu deweloperskim Brawl Stars](https://developer.brawlstars.com/). W ustawieniach konta przejdź do zarządzania kluczami, wybierz utworzenie klucza i nadaj mu rozpoznawalną nazwę, np. `BST dom`. W formularzu dozwolonych IP wpisz publiczny adres wyjściowy sieci kolektora. Adres lokalny komputera i adres strony Pages się do tego nie nadają. Sprawdź wymagany format i limity w zalogowanym formularzu. Przy zmiennym IP po zmianie adresu może być potrzebna aktualizacja uprawnień lub nowy klucz.
3. **Zapisz sam klucz**, bez prefiksu `Bearer`, w ukrytym monicie funkcji `bst_write_token` z [kroku 3](OPERATIONS.md#3-klucz-właściciela). Użyj prywatnej sesji Fish. Po wklejeniu wyczyść schowek i ewentualną historię schowka. Kolektor sam dodaje nagłówek autoryzacji. Gdy podejrzewasz ujawnienie klucza, unieważnij go w portalu i utwórz nowy.
4. **Dodaj graczy.** Wykonaj [kopiowanie szablonu](OPERATIONS.md#lista-graczy). W `~/.config/bst/players.json` zastąp wszystkie przykłady własnymi tagami z profili w grze, razem ze znakiem `#`. Wystarczy jeden gracz. W tablicy `players` możesz dopisywać kolejne tagi i usuwać je. Kolektor wczyta zmiany przy następnym pomiarze. Zostaw [szablon projektu](players.example.json) bez zmian.
5. **Pobierz i obejrzyj dane.** Wykonaj krok 4 w [instrukcji operatora](OPERATIONS.md). Po sprawdzeniu wyniku otwórz lokalny podgląd. Sprawdź wybrane konto, czas ostatniej synchronizacji i ewentualne braki. Pierwszy pomiar rozpoczyna historię. Część wykresów i zmian pojawi się po kolejnych pomiarach.
6. **Włącz automatyczne pobieranie** według kroku 5. Prywatne korzystanie kończy się tutaj. Nie ustawiaj publikatora, jeśli chcesz oglądać wyniki tylko na własnym komputerze. Hosting wymaga oddzielnej [decyzji i konfiguracji](MIGRATION.md).

## Polecenia lokalne

```sh
python -m bst dry-run
python -m bst validate docs/data.json
python -m bst demo
```

Dry-run opisuje przepływ bez uruchamiania sieci, bazy i Git. Demo można odtworzyć deterministycznie w pamięci, bez plików stanu. Polecenie odmówi zastąpienia danych produkcyjnych. W osobnej kopii developerskiej bez docs/data.json można ponownie wygenerować demonstrację. 46 par pomiarów obejmuje 49 dni, dwie przerwy, zmianę klubu, reset, nowe postacie i zduplikowane mecze. Wszystkie konta są fikcyjne. Demo zawiera różne daty rozpoczęcia oraz zmianę nazwy.

Aby przetestować import pakietu JSON w prywatnym katalogu, wykonaj

```sh
mkdir -p -m 700 .bst-import
python -c 'from bst.demo import fixture; import json; print(json.dumps(fixture(1)))' > .bst-import/input.json
python -m bst import .bst-import/input.json
python -m bst export --root .bst-import
python -m bst validate .bst-import/data.json
```

Pakiet zawiera obiekt catalog z items oraz tablice profiles i logs w zgodnej kolejności dowolnej liczby profili. Każdy log zawiera items. Import przyjmuje czas lokalnego przetworzenia w UTC. Zawsze oznacza zbiór jako demonstracyjny i nie może pisać do historii live. Nie serwuj całego katalogu importu. Do podglądu skopiuj wyłącznie wynik data.json do osobnej kopii docs. Tryb sync z prawdziwym kluczem opisano tylko w instrukcji operatora.

## Testy offline

```sh
python -m unittest -v
node tests/stats.mjs
node tests/browser.mjs
systemd-analyze --user --man=no verify deploy/bst*
```

Testowano Python 3.14, Node 26 i Firefox 162. Dla JS użyj Node 24+ z WebSocket. Test Git wymaga skonfigurowanej lokalnej tożsamości. Testy tworzą tymczasowe repozytoria, nie wymagają zdalnego dostępu. Firefox działa headless z nowym profilem i serwerem loopback pod /bst/. Zrzuty są w ignorowanym artifacts/. Test czyta syntetyczny generator niezależnie od aktualnej zawartości Pages. Przy ręcznym odbiorze sprawdź też powiększenie, nawigację Tab, tekstową tabelę pod wykresem, ograniczenie ruchu oraz docelową przeglądarkę telefonu.

## Zasoby i prawa

Własny kod i dokumentacja mają [licencję MIT](LICENSE). Znaki, postacie i grafiki gry należą do ich właścicieli i nie są objęte licencją projektu. This material is unofficial and is not endorsed by Supercell. See [Supercell’s Fan Content Policy](https://supercell.com/en/fan-content-policy/).

Używamy autorskich emblematów zastępczych SVG. Polityka dopuszcza określone niekomercyjne projekty fanowskie i ogranicza m.in. modyfikacje zasobów oraz nazwy domen. [Fan Kit](https://creators.supercell.com/en/features/fankit) i [BrawlAPI](https://brawlapi.com/) nie dały podstawy do potwierdzenia swobodnej redystrybucji plików źródłowych w repozytorium. Przed użyciem uzyskaj prawo do konkretnego formatu, hostingu i dystrybucji. Zachowaj źródło, warunki i wymagane oznaczenia. Dla dozwolonego pliku umieść np. docs/art/b16000072.webp oraz wpis "b16000072" w tablicy docs/art.json. Prefiks p oznacza icon.id profilu. Używane są tylko lokalne pliki z listy, lazy loading, cache HTTP przeglądarki i powrót do SVG po błędzie. Nie mapuj fikcyjnych ID demo na rzeczywiste grafiki.
