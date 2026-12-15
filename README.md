# BST · Brawl Stars Tracker

Nieoficjalna, dwujęzyczna strona do śledzenia dwóch kont i ich wspólnych rozgrywek. Kontrabasista (#2JPR092LYJ) i Gingger (#2JL0CCJVCJ) mają stałe miejsca w danych, nawet po zmianie nazwy. **Wersja w repo zawiera wyłącznie statystyki syntetyczne.** Kolektor wymaga ręcznego odbioru z oficjalnym API przed produkcją.

## Start offline

W katalogu projektu na Arch Linuxie z Pythonem 3.11+ i bazą stref czasowych uruchom

```sh
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Otwórz [pulpit](http://127.0.0.1:8000/) lub [Pearl](http://127.0.0.1:8000/#pearl). Zakończ serwer przez Ctrl+C. Użyj współczesnej przeglądarki z modułami JS, Map.groupBy i Intl. Nie otwieraj przez file://. Serwuj wyłącznie docs. Żadna funkcja strony nie wymaga tokena, serwera aplikacji ani CDN.

- Pulpit pokazuje przewagę, zmiany, rekordy, liczniki, sprzęt, klub i rozkład mocy. Pojedynek zestawia różnice, tempo, przewagi na postaciach i skuteczność wyborów.
- Kolekcja ma widok kafelków i tabeli, wyszukiwanie, progi, sortowanie oraz szczegóły. Historia ma zakresy, poprzednie okno, suwak, tekstową tabelę i eksport pełnego JSON.
- Bitwy i wspólna gra obejmują dziennik, filtry, mapy, tryby, serię, sesje, składy, przeciwników i próby. Przełącz perspektywę gracza, aby zobaczyć jego wyniki. Pearl łączy historię, lokalny cel i te same analizy z filtrem postaci.
- PL/EN i motyw systemowy, jasny lub ciemny. Ustawienia i cel są przechowywane przez localStorage w danej przeglądarce. Tryb demo ma osobny cel.

## Przepływ danych

Kolektor Python korzysta wyłącznie z biblioteki standardowej. Pięć odczytów HTTPS tworzy wspólny pakiet. Po walidacji transakcja SQLite zapisuje zmiany i deduplikuje mecze. SQLite pozwala sprawdzić klucze i odtworzyć eksport bez ponownego pobrania. Po ponownej walidacji wyjścia oddzielna usługa publikatora tego samego użytkownika może przenieść wyłącznie docs/data.json do dedykowanej kopii Git. GitHub Pages obsługuje zwykły HTML, CSS, ES modules i wykresy SVG. [Mapa kodu](docs/CODEBASE_MAP.md) · [Źródła, metodologia, schemat](DATA.md) · [Instalacja, bezpieczeństwo i odzyskiwanie](OPERATIONS.md).

## Wdrożenie użytkownika

[Kompletna instrukcja Fish](OPERATIONS.md) opisuje zatwierdzenie wydania, prywatny plik ~/.config/bst/api-token (0600), stan ~/.local/share/bst i timer systemd --user o 18:00 Europe/Warsaw. Usługi nie wymagają dodatkowych kont ani administratora. Procesy tego samego UID mogą odczytać sekret i zmienić wydanie. Publikacja jest domyślnie wyłączona.

## Polecenia lokalne

```sh
python -m bst dry-run
python -m bst validate docs/data.json
python -m bst demo
```

Dry-run opisuje przepływ bez uruchamiania sieci, bazy i Git. Demo można odtworzyć deterministycznie w pamięci, bez plików stanu. Polecenie odmówi zastąpienia danych produkcyjnych. W osobnej kopii developerskiej bez docs/data.json można ponownie wygenerować demonstrację. 46 par pomiarów obejmuje 49 dni, dwie przerwy, zmianę klubu, reset, nowe postacie i zduplikowane mecze. Identyfikatory inne niż monitorowane tagi i ID Pearl mogą być fikcyjne.

Aby przetestować import pakietu JSON w prywatnym katalogu, wykonaj

```sh
mkdir -p -m 700 .bst-import
python -c 'from bst.demo import fixture; import json; print(json.dumps(fixture(1)))' > .bst-import/input.json
python -m bst import .bst-import/input.json
python -m bst export --root .bst-import
python -m bst validate .bst-import/data.json
```

Pakiet zawiera obiekt catalog z items oraz tablice profiles i logs w kolejności obu tagów. Każdy log zawiera items. Import przyjmuje czas lokalnego przetworzenia w UTC. Zawsze oznacza zbiór jako demonstracyjny i nie może pisać do historii live. Nie serwuj całego katalogu importu. Do podglądu skopiuj wyłącznie wynik data.json do osobnej kopii docs. Tryb sync z prawdziwym kluczem opisano tylko w instrukcji operatora.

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
