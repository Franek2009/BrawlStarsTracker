# BST · Brawl Stars Tracker

Nieoficjalna dwujęzyczna aplikacja do śledzenia postępów graczy Brawl Stars. Publiczna strona prezentuje tylko dane syntetyczne.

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

Zaloguj się do [portalu deweloperskiego Supercell](https://developer.brawlstars.com/), przejdź do zarządzania kluczami i utwórz klucz dla swojego kolektora. W formularzu dozwolonych IP podaj publiczny adres wyjściowy połączenia, z którego działa kolektor. Sprawdź aktualne wymagania adresacji w zalogowanym formularzu. Publiczna dokumentacja dostępna podczas przeglądu nie pozwalała potwierdzić dokładnych limitów pól ani formatów adresów. Przy dynamicznym IP aktualizacja uprawnień lub nowy klucz może być konieczny po zmianie adresu. Wspólny klucz ujawniałby uprawnienia wszystkim odbiorcom, ułatwiał nadużycia i powodował współdzielenie limitów.

W [players.example.json](players.example.json) znajdują się celowo nieprodukcyjne identyfikatory. Utwórz prywatny plik players.json opisany w [OPERATIONS.md](OPERATIONS.md), wpisując własne tagi. Dodawanie i usuwanie graczy polega na zmianie tablicy players. Pierwsze uruchomienie wykonaj ręcznie, bez publikatora. Przed włączeniem hostingu wybierz wariant w MIGRATION.md i sprawdź zgody na udostępnianie danych.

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
