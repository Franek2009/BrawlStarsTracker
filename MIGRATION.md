# Oddzielenie źródeł od prywatnej instancji

Wszystkie prace na repozytoriach zdalnych, zmiana widoczności, odłączenie starej strony i przełączenie usług wymagają uprzedniej akceptacji właściciela. Nie używaj opcji fork, mirror ani force push. Przeniesienie repozytorium do prywatnych nie usuwa już pobranych kopii, cache, forków ani informacji dostępnych z poprzednich wdrożeń. Jeżeli w historii kiedykolwiek znalazł się sekret, właściciel musi go unieważnić przed migracją.

## A. Kopia i odwracalna migracja

Pracuj na zaufanym hoście. Ogranicz dostęp do kopii do właściciela. Zabezpiecz stan SQLite, pliki jednostek, ścieżkę poprzedniego wydania, listę graczy i niesekretne ustawienia prywatne. Nie kopiuj katalogu z kluczami do repozytorium. Pełne archiwum Git przechowuj prywatnie, poza nowym publicznym projektem, również na niezależnym nośniku.

```fish
umask 077
set backup (mktemp -d "$HOME/.local/share/bst-copy.XXXXXXXX")
git bundle create "$backup/legacy.bundle" --all
and git bundle verify "$backup/legacy.bundle"
python -B -m bst migrate "$backup/v2" --root ~/.local/share/bst
and python -B -m bst validate "$backup/v2/data.json"
```

Polecenie migrate, przeznaczone dla baz BST v1 i v2, otwiera źródło tylko do odczytu. Tworzy nowy katalog, kopiuje SQLite przez backup API, sprawdza integralność, przypisuje dawne numery do tagów i eksportuje listę graczy i dane. Zachowuje źródło. Gdy docelowy katalog istnieje, wybierz nową nazwę. Przy przerwaniu nie używaj niekompletnego celu. Porównaj liczbę próbek, profile, liczbę gier i daty. Nie umieszczaj plików history.sqlite, checked ani latest-private.json w repozytorium. Baza pozostaje prywatnym archiwum lokalnym.

## B. Czyste wydanie

1. Odłóż w prywatnym miejscu poprzednią historię i wersję roboczą. Utrzymuj istniejący kolektor do chwili gotowości zastępstwa. Przejrzyj cały dozwolony zestaw plików z bst/release.py. Zweryfikuj, że wszystkie nicki, tagi i statystyki należą do fikcyjnego generatora. Skontroluj ręcznie również dokumentację, obrazy, dane autora i treść komunikatu nowego commita. Skany wzorców nie rozpoznają każdego sekretu.
2. Przygotuj nowy katalog przez poniższe polecenia. Wstaw odcisk po przeglądzie. Narzędzie porównuje dokładne bajty demo z generatorem, sprawdza szablon, wzorce tagów i niektórych kluczy, odrzuca dowiązania i kopiuje wyłącznie dozwolone pliki. Nigdy nie przenosi .git. Nie akceptuj automatycznie odcisku z nieprzejrzanej kopii.

```fish
python -B -m bst.release review
python -B -m bst.release snapshot --approved ODCISK --out ../bst-clean
```

3. Dopiero po akceptacji utwórz zupełnie nowe lokalne repozytorium w czystym katalogu, nowy pierwszy commit na main z zatwierdzonymi danymi autora i neutralnym opisem. Właściciel prowadzi prywatny rejestr zatwierdzeń JSON poza repozytorium. Każdy klucz to pełny identyfikator przejrzanego commita, wartość to zaakceptowany odcisk plików tej rewizji z review. Pierwszy wpis dotyczy wyłącznie nowego korzenia. Nigdy nie dopisuj dawnej historii do rejestru. Narzędzie wymaga pełnej historii, bez tagów i dodatkowych referencji do niezatwierdzonych commitów. Uruchom w czystym repozytorium przed każdą publikacją.

```fish
python -B -m bst.release audit --ledger ~/.config/bst/reviewed.json --out ../bst-public-artifact
```

4. Audit sprawdza wszystkie osiągalne commity Git, stan drzewa, pliki i wynikowy katalog HTML. Użyj pustego nowego celu lub sprawdź ponownie ten sam artefakt. Przy różnicach przerwij. Rejestr jest granicą zaufania. Ogranicz publikację do uprawnionego opiekuna i sprawdzonej wersji narzędzia. Ręczne wypchnięcie danych z pominięciem procedury omija kontrole lokalne. Nie używaj prywatnego publikatora do publikacji demo.
5. Przy przełączeniu wyłącz poprzednią publikację danych. Właściciel zmienia widoczność dawnego repozytorium na prywatną oraz nazwę na wybraną nazwę instancji inną niż PROJECT. Zachowuje ID repozytorium do weryfikacji po zmianie nazwy. Nazwa instancji będzie widoczna w adresie Pages po publikacji. Wycofuje poprzednią stronę, sprawdza odziedziczone uprawnienia, aplikacje i dostęp do starych URL. Tworzy niezależne, puste publiczne repozytorium PROJECT i umieszcza w nim tylko sprawdzoną gałąź z nowego katalogu. GitHub Pages korzysta z main i /docs. Zweryfikuj anonimowo znacznik demo, dokładną zawartość data.json i cały artefakt. Nie ustawiaj publicznego remote w starym katalogu.
6. W prywatnym repozytorium zachowaj dotychczasowe commity na gałęzi archiwalnej, bez nadpisywania referencji. Nowa gałąź operacyjna main ma zawierać tylko konfigurację, eksport i przypięty kod. Jeśli dawny main jest zajęty, najpierw zmień jego nazwę na archiwalną po odrębnej akceptacji. Nie podłączaj archiwalnych gałęzi do hostingu.

## C. GitHub Pages w odrębnym repozytorium

GitHub Pages z prywatnego repozytorium wymaga odpowiedniego planu. [GitHub opisuje źródło publikacji i dostępność strony](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site). Przy typowym koncie osobistym Pro strona jest **publiczna**. Plik data.json można zapisać i skopiować. Meta robots noindex, nofollow, noarchive jedynie prosi roboty o ograniczenie indeksowania. Nie ogranicza dostępu i nie czyści wcześniejszych kopii. Obie strony użytkownika GitHub Pages na wspólnym hoście mają ten sam origin. Nie umieszczaj sekretów w localStorage.

1. Przed zmianą nazw wstrzymaj starszy publikator. Sprawdź anonimowo stary adres. Jeżeli udostępnia dane, wycofaj poprzednie wdrożenie przez Settings → Pages → Unpublish site. Sprawdź też automatyzacje i skonfigurowane źródło Pages, aby kolejne commity nie opublikowały dawnej gałęzi. Wykonaj kopię A. [Ponowne użycie nazwy](https://docs.github.com/en/repositories/creating-and-managing-repositories/renaming-a-repository) może wyłączyć przekierowania. Nie polegaj na nich, zweryfikuj ID i adresy repozytoriów po migracji.
2. Wykonaj kroki B. W publicznym repozytorium wybierz Settings → Pages → Deploy from a branch → main → /docs. Sprawdź syntetyczny eksport przez porównanie jego bajtów z zatwierdzonym demo. W prywatnym repozytorium zachowaj historię na legacy-archive. Wybierz na główną odrębną gałąź main z podmodułem source wskazującym publiczny commit. Nie ustawiaj archiwum jako źródła Pages.
3. W prywatnym main przechowuj private.json z polami `{"mode":"probe","release":"PEŁNY_SHA"}` i przypnij dokładnie ten sam commit w gitlink source. Upewnij się, że podmoduł jest zainicjalizowany, przejrzany i czysty. Przygotuj najpierw commit samej konfiguracji. W katalogu głównym prywatnego repozytorium użyj poniższej funkcji z Fish. Tryb probe bezwarunkowo korzysta z generatora. Polecenie wymaga nowego katalogu docelowego. Jeżeli docs już istnieje, przygotuj wynik w innym pustym miejscu poza kopią Git, porównaj i przenieś tylko zatwierdzone pliki.

```fish
function bst_instance_release
    /usr/bin/python -ISB -c "import sys,runpy;sys.path.append('source');runpy.run_module('bst.release',run_name='__main__')" $argv
end
bst_instance_release pages --out docs
```

4. Sprawdź dokładnie zawartość docs i zatwierdź wyłącznie .nojekyll, HTML, CSS, JS, publiczną listę grafik art.json i data.json. Sprawdź commit przez `bst_instance_release audit-pages`. Jest to generowany rezultat przypiętego kodu. Nie edytuj go ręcznie. Przy każdej aktualizacji zmieniaj SHA i gitlink, a następnie odtwarzaj cały artefakt z tego wydania. Nie nadpisuj ustawień i danych przy aktualizacji. Włącz Pages z prywatnego main i /docs dopiero po weryfikacji. Nie publikuj katalogu głównego. Na obu hostach sprawdź, czy private.json, players.json, .gitmodules i history.sqlite zwracają 404. Na stronie instancji sprawdź także obecność noindex w źródle HTML.
5. Pozostań w trybie probe do czasu **odrębnego potwierdzenia publikacji**. Zakres obejmuje dostęp każdego użytkownika Internetu do pełnego eksportu i przyszłych aktualizacji. Obejmuje to tożsamość graczy, historię nazw, klubów, wyposażenia, pucharów, statystyk, czasów aktywności, składów postaci i wyników gier. Użyj wyłącznie kont z potwierdzoną zgodą. Udostępnienie kolejnego tagu wymaga nowego potwierdzenia.
6. Wyłącznie po potwierdzeniu ustaw mode na pages w prywatnym private.json, dodaj prywatny players.json poza docs i zatwierdź tę konfigurację. W ~/.config/bst/pages-approved (0600) umieść JSON z polami scope równym public-pages-v1, url równym dokładnemu adresowi SSH z private-url, repository_id równym liczbowemu ID prywatnego repozytorium oraz players równym zatwierdzonej tablicy tagów z players.json. Nie dodawaj tego pliku do Git. Samo przygotowanie kodu nie nadaje zgody. Zachowaj kopię starego artefaktu. Z czystego drzewa prywatnego uruchom w Fish

```fish
set bst_temp (mktemp -d)
and bst_instance_release pages --data ~/.local/share/bst/data.json --out "$bst_temp/docs"
and diff -qr docs "$bst_temp/docs"
```

Przy tej samej wersji kodu powinien zmienić się wyłącznie data.json. Polecenie diff sygnalizuje różnice kodem 1. Po kontroli właściciel kopiuje nowy eksport do docs/data.json, tworzy lokalny commit i wykonuje `bst_instance_release audit-pages`. Audyt odrzuca m.in. niezgodność plików z podmodułem, inny zestaw graczy, niezatwierdzony format i dodatkowe pliki. Przed wysyłką zweryfikuj nazwę, ID, prywatność repozytorium i docelową gałąź. Kontrole lokalne nie zastępują ograniczenia uprawnień użytkowników repozytorium.
7. Skonfiguruj publikator według OPERATIONS.md. Kolejne automatyczne commity tego trybu zmieniają wyłącznie docs/data.json. Publiczne źródło aktualizuje tylko opiekun po audycie wydania. Do wycofania publikacji wstrzymaj publikator, wycofaj witrynę w Pages, usuń autoryzację poza repozytorium i przywróć syntetyczny artefakt z mode=probe. Przywrócenie syntetycznych bajtów nie usuwa istniejących kopii danych.

## D. Opcjonalna przyszła migracja do Cloudflare

Ta ścieżka nie jest wymagana dla GitHub Pages. Jeżeli aktywacja wymaga podania danych płatniczych, odłóż konfigurację. Przy migracji wycofaj publiczne Pages rzeczywistej instancji, przenieś dane z docs/data.json do katalogu głównego prywatnej gałęzi jako data.json poza publikowanym katalogiem i rozdziel uprawnienia. Pozostaw kod aplikacji w podmodule. Dla testu syntetycznego wybierz probe, dla wdrożenia po odbiorze Access wybierz private. Nie przekazuj zgody pages-approved jako dowodu konfiguracji Access.


Dla zachowania ciągłości podczas zmiany nazw przygotuj projekt Pages z wyłącznie syntetycznym wdrożeniem przed wyłączeniem starej strony. Jeżeli wymagane jest wcześniejsze przeniesienie repozytorium, zachowaj poprzedni kolektor i dostęp lokalny podczas weryfikacji. Nie udostępniaj rzeczywistych danych w niezabezpieczonym środowisku testowym.

- W prywatnym repozytorium source jest submodułem wskazującym na zaakceptowany publiczny commit. .gitmodules ma zawierać publiczny adres bez poświadczeń. Plik private.json ma dokładnie postać `{"mode":"probe","release":"PEŁNY_40_ZNAKOWY_SHA"}`. Przypnij identyczny SHA w gitlink source. Na etapie probe nie dodawaj prawdziwych danych. Nie przechowuj plików wykonywalnych kolektora w drugiej kopii. W pierwszej kolejności przetestuj budowę lokalnie w czystym prywatnym repozytorium z zainicjalizowanym submodułem.
- W [Cloudflare Zero Trust Free](https://www.cloudflare.com/plans/zero-trust-services/) sprawdź limit użytkowników i wybierz wyłącznie bezpłatną opcję. Dostępny plan jest kierowany do niewielkich zespołów do 50 osób. [Limity Pages](https://developers.cloudflare.com/pages/platform/limits/) to m.in. 500 buildów miesięcznie i 25 MiB na plik. Dziewięć synchronizacji dziennie daje maksymalnie 279 planowych wywołań miesięcznie, dodatkowe buildy i próby liczą się osobno. Przy wymaganiu płatności przerwij konfigurację.
- W Pages użyj [integracji Git](https://developers.cloudflare.com/pages/configuration/git-integration/) z dostępem tylko do prywatnego repozytorium, produkcyjną gałęzią main i wyłączonymi automatycznymi buildami pozostałych gałęzi. Ustaw katalog wyjściowy dist. Komenda budowania poniżej wymaga Python 3.11+ i pobranego submodułu. Jeśli platforma nie zainicjalizowała source, skonfiguruj inicjalizację publicznego submodułu przed buildem. Nie uruchamiaj kodu z niezweryfikowanej gałęzi. Nie ustawiaj w Pages klucza API, poświadczeń publikatora ani zmiennej BST_ACCESS_VERIFIED podczas próby.

```sh
python -ISB -c "import sys,runpy;sys.path.append('source');runpy.run_module('bst.release',run_name='__main__')" build --out dist
```

- Użyj wbudowanego adresu pages.dev. Włącz Access dla projektu Pages. **Domyślnie chronione są jedynie podglądy** według [dokumentacji Pages](https://developers.cloudflare.com/pages/configuration/preview-deployments/). Zgodnie z [procedurą dla pages.dev](https://developers.cloudflare.com/pages/platform/known-issues/) w Access → Applications zmień publiczny hostname utworzonej aplikacji, usuwając gwiazdkę subdomeny i zapisz. Wróć do Pages i ponownie włącz politykę Access. Mają istnieć dwie aplikacje, jedna dla PROJECT.pages.dev, druga dla *.PROJECT.pages.dev. Żadna nie może mieć ograniczenia do podścieżki. Usuń dodatkowe niezabezpieczone domeny.
- W obu aplikacjach użyj [One-time PIN](https://developers.cloudflare.com/cloudflare-one/integrations/identity-providers/one-time-pin/) i jednej reguły Allow z listą konkretnych e-maili lub wspólną grupą z taką listą. Wycofaj reguły obejmujące całą organizację, Everyone, Bypass i inne niezamierzone wyjątki. Dodawaj osoby do grupy w Access. Dla [czasu sesji](https://developers.cloudflare.com/cloudflare-one/access-controls/access-settings/session-management/) ustaw np. 24 h dla sesji globalnej i aplikacji, bez dłuższego nadpisania polityki. Jeśli potrzebna jest długa sesja, ogranicz łączną możliwość odnowienia tokenów do 30 dni, uwzględniając SSO.
- Przetestuj produkcję, każdy hash wdrożenia i alias gałęzi. Dla publicznie dostępnych hostów wymagaj przekierowania do właściwego Access na /, /index.html, /data.json, /app.js, /stats.js, /style.css, /art.json i istniejących częściach danych. Pomocnicza kontrola anonimowa działa z katalogu zatwierdzonego projektu publicznego. Podaj same etykiety, także wszystkie rzeczywiste skróty i aliasy zamiast przykładów. Kontrola odrzuca odpowiedź 200, błędny tenant lub nieoczekiwane przekierowanie. Nigdy nie pobiera plików po zalogowaniu.

```fish
python -B -m bst.access PROJECT TEAM HASH ALIAS
```

- W świeżym profilu prywatnym bez ciasteczek sprawdź też bezpośrednie URL i niedozwolony adres. Następnie właściciel loguje się kodem na dozwolony adres i sprawdza te same ścieżki, działanie strony i syntetyczną zawartość. Sprawdź ponownie po wylogowaniu i wygaśnięciu sesji. Zapisz datę, host i wynik bez kodów, ciasteczek i tokenów. Brak zaliczonego testu blokuje kolejne kroki.
- Dopiero po odbiorze ustaw BST_ACCESS_VERIFIED=yes wyłącznie w produkcji. Zmień tryb na private oraz dodaj zatwierdzony prywatny data.json i players.json. Weryfikuj, że CF_PAGES_BRANCH=main i gitlink nadal jest zgodny. Build odrzuca dane demonstracyjne w trybie prywatnym i tworzy w dist tylko statyczne zasoby, eksport i regułę Cache-Control private, no-store. To dodatkowe zabezpieczenie. Autoryzację egzekwuje Access. Przetestuj ponownie wszystkie domeny po wdrożeniu i po każdej zmianie polityki. W razie niepowodzenia wycofaj deployment, zablokuj dostęp, zatrzymaj publikację i zbadaj incydent.

## E. Przełączenie i powrót

Po zatwierdzeniu i udanej próbie zatrzymaj timer na czas przełączenia, poczekaj na zakończenie usług, wykonaj świeżą kopię A i zachowaj poprzednią bazę oraz wydanie. Nigdy nie cofaj aktualnego archiwum do wcześniejszej próbki testowej. Wdróż zatwierdzoną kopię [według instrukcji Fish](OPERATIONS.md). Użyj bieżącego pliku players.json lub sprawdzonej listy z migracji. Pierwszy eksport v2 działa również bezpośrednio na zgodnej bazie v1 po zabezpieczeniu kopii. Sprawdź stan i wykonaj ręczną synchronizację bez publikacji. Potem włącz nowy timer i publikator. Publikacja na prywatny main uruchamia skonfigurowaną budowę strony. Przy powrocie do trybu testowego zatrzymaj publikator danych.

Aktualizacja źródła polega na zmianie tylko gitlink source i release w private.json po sprawdzeniu nowego commita. Zachowaj pliki danych i konfigurację, przetestuj build, ponów zatwierdzenie podstawy publikatora. W razie błędu zrób nowy commit przywracający poprzednie przypięcie. Przywracaj wyłącznie sprawdzony i chroniony deployment. Dla lokalnego powrotu do v1 zachowaj wszystkie nowsze pomiary v2 oddzielnie. Przywróć starą kopię SQLite, poprzedni symlink wydania, jednostki i konfigurację, przeładuj systemd użytkownika. Nie uruchamiaj kolektora v1 na zmienionej bazie wieloosobowej. Nie włączaj ponownie wysyłki prywatnych danych do publicznego celu.
