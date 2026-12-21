# BST na Arch Linuxie • systemd użytkownika i Fish

Dla instalacji v1 wykonaj najpierw [próbę na kopii](MIGRATION.md). Poniższe czynności wykonuje właściciel w swojej sesji graficznej lub terminalu, bez administratora, poza sesją Codexa. Wszystkie bloki zakładają Fish 4 i zwykłe katalogi bez dowiązań (wyjątkiem jest jawne dowiązanie current). Wykonuj kolejne etapy po sprawdzeniu powodzenia poprzednich. Pierwsze uruchomienie nie wymaga GitHuba.

## Granice ochrony

- Ten sam UID uruchamia dwie osobne usługi. Tylko kolektor otrzymuje `LoadCredential=bst:%h/.config/bst/api-token`. Python sprawdza właściciela, typ i tryb źródła, a treść pobiera wyłącznie z pliku bst w CREDENTIALS_DIRECTORY. Prawa są sprawdzane przy starcie Pythona, już po przygotowaniu poświadczenia przez menedżera.
- Katalog konfiguracji i stan mają 0700, plik klucza i nowo utworzone pliki stanu 0600. To ogranicza innych użytkowników. **Każdy proces o tym samym UID poza piaskownicą może potencjalnie odczytać klucz, podmienić kod, jednostki i konfigurację publikacji.** Kopia wydania chroni przed przypadkowym wykonaniem zmian w workspace. Nie jest granicą zaufania wobec innego procesu użytkownika. Nie udostępniaj sesji niezaufanym programom. Po podejrzeniu wycieku unieważnij klucz w portalu.
- Kolektor działa z zatwierdzonego ~/.local/lib/bst/current, z Pythonem -ISB i bez importowania pakietów z workspace. Jego zapisy trwałe ograniczono do ~/.local/share/bst. Ukryto katalog SSH i kopię publikacyjną oraz usunięto zmienną agenta SSH. Publikator importuje to samo wydanie, pracuje w dedykowanym repozytorium i nie dostaje poświadczenia API. Ma przesłonięte ścieżki klucza, bazy i ostatniego prywatnego pakietu. To częściowa ochrona procesów usług, a nie izolacja całego konta.
- Weryfikacja offline na Arch, systemd 262.2, wykazała obsługę seccomp, aktywny kontroler memory w poddrzewie użytkownika i możliwość utworzenia nieuprzywilejowanych przestrzeni nazw użytkownika i montowań. Sprawdzono lokalne strony podręcznika [systemd.exec](https://man.archlinux.org/man/systemd.exec.5.en) i [systemd.timer](https://man.archlinux.org/man/systemd.timer.5.en), parser jednostek i analizę statyczną. Nie przeprowadzono startu usług ani sprawdzenia rzeczywistych montowań lub dostarczenia sekretu.
- UMask, LimitCORE, NoNewPrivileges i limity czasu mają zastosowanie do usług użytkownika. RestrictAddressFamilies wymaga seccomp i wspieranej architektury. MemoryMax wymaga delegowanego kontrolera pamięci. PrivateUsers, PrivateTmp, PrivateDevices, ProtectSystem=strict, ProtectHome=read-only i listy dozwolonych lub ukrytych ścieżek korzystają z przestrzeni nazw. Dom pozostaje czytelny poza ukrytymi ścieżkami. ProtectHome=yes odciąłby też wydanie i dane. Nie zakładamy dostępności systemowej polityki urządzeń BPF. W razie błędu NAMESPACE sprawdź konfigurację hosta, nie usuwaj zabezpieczeń w ciemno.

## 1. Sprawdzenie i zatwierdzenie wersji

Przejdź do katalogu projektu. Wymagane są Python 3.11+, tzdata, Git, systemd i standardowe narzędzia Arch. notify-send z libnotify obsługuje opcjonalne powiadomienia graficzne. Brak demona powiadomień nie blokuje zapisu w dzienniku.

```fish
cd ~/Projects/Python/BrawlStarsTracker
git status --short --branch
set bst_rev (git rev-parse --verify HEAD)
git log -1 --oneline $bst_rev
git ls-tree -r $bst_rev -- bst deploy
python -B -m unittest -v
env SYSTEMD_UNIT_PATH="$PWD/deploy:/usr/lib/systemd/user" systemd-analyze --user --man=no verify deploy/bst*
env SYSTEMD_UNIT_PATH="$PWD/deploy:/usr/lib/systemd/user" systemd-analyze --user --offline=yes security deploy/bst-sync.service deploy/bst-publish.service
systemd-analyze calendar '*-*-* 00,08,10,12,14,16,18,20,22:00:00 Europe/Warsaw'
```

Sprawdź kod dokładnie tej rewizji, w tym obsługę poświadczeń i publikacji. Testy dotyczą katalogu roboczego, więc wydawaj z czystego drzewa. Przy pierwszym wdrożeniu upewnij się, że nie istnieją wcześniejsze jednostki BST, nadpisania ani plik private-url.

## 2. Instalacja zatwierdzonej kopii i jednostek

Pozostań w tym samym Fish z ustawionym bst_rev. Funkcja pobiera pliki wyłącznie z lokalnego commita. Przy aktualizacji najpierw zatrzymaj timer, poczekaj na zakończenie usług i wykonaj kopię stanu według sekcji 6. Funkcja zastępuje wymienione jednostki BST. Nie włącza timera ani publikacji.

```fish
function bst_install_release --argument-names rev
    test (count $argv) -eq 1; or return 1
    set -l base "$HOME/.local/lib/bst"
    set -l units "$HOME/.config/systemd/user"
    set -l state "$HOME/.local/share/bst"
    set -l cfg "$HOME/.config/bst"
    for path in "$cfg" "$state" "$base"
        test ! -L "$path"; or return 1
    end
    test ! -e "$cfg/private-url"; or return 1
    install -d -m 0700 "$base/releases" "$cfg" "$state"; or return 1
    mkdir -p "$units"; or return 1
    set -l dst (mktemp -d "$base/releases/$rev.XXXXXXXX"); or return 1
    git archive --format=tar --output="$dst/source.tar" "$rev" -- bst deploy; or return 1
    tar -xf "$dst/source.tar" -C "$dst"; or return 1
    rm -- "$dst/source.tar"; or return 1
    env SYSTEMD_UNIT_PATH="$dst/deploy:/usr/lib/systemd/user" systemd-analyze --user --man=no verify "$dst"/deploy/bst*; or return 1
    for name in bst-sync.service bst-sync.timer bst-publish.service bst-alert@.service
        install -m 0600 "$dst/deploy/$name" "$units/$name"; or return 1
    end
    ln -s "$dst" "$dst/activate"; or return 1
    mv -Tf "$dst/activate" "$base/current"; or return 1
    systemctl --user daemon-reload; or return 1
    readlink "$base/current"
end
bst_install_release $bst_rev
```

Przed zmianą istniejącej instalacji skopiuj także cztery jednostki BST i ścieżkę poprzedniego wydania do prywatnej kopii. Jeśli funkcja przerwie się, nie uruchamiaj usług do czasu sprawdzenia i ponownej instalacji spójnego wydania. Nie instaluj drop-inów ze środowiska roboczego. Sprawdź, czy `readlink` wskazuje na zaakceptowaną rewizję.

## 3. Klucz właściciela

Utwórz klucz w [portalu Supercell](https://developer.brawlstars.com/) dla właściwego publicznego IP. W zaufanej konsoli bez nagrywania uruchom osobny Fish przez `fish --private --no-config`. Wklej poniższy blok, a następnie wywołaj funkcję osobną komendą. Wartość wprowadź wyłącznie w ukrytym monicie. Funkcja nie zastępuje istniejącego pliku. Zmienna jest lokalna, nieeksportowana, a printf jest wbudowany w Fish.

```fish
function bst_write_token
    set -l file "$HOME/.config/bst/api-token"
    test ! -e "$file"; and test ! -L "$file"; or return 1
    umask 077
    read --silent --local --prompt-str 'Klucz BST: ' bst_secret; or return 1
    test -n "$bst_secret"; or return 1
    builtin printf '%s' "$bst_secret" >? "$file"; or return 1
    set -e bst_secret
    chmod 0600 "$file"
end
```

```fish
bst_write_token
```

Sprawdź wyłącznie metadane. Zamknij prywatną powłokę.

```fish
stat -c '%a %U %n' ~/.config/bst ~/.config/bst/api-token ~/.local/share/bst
exit
```

Oczekiwane tryby to 700, 600, 700. Po rotacji unieważnij stary klucz, bezpiecznie wycofaj poprzedni plik i powtórz krok 3. Nie przechowuj kopii tokena w projekcie lub kopii historii.

### Lista graczy

Dla nowej instalacji skopiuj szablon i zamień fikcyjne identyfikatory w lokalnym edytorze na rzeczywiste tagi. Nie używaj tego polecenia do nadpisywania konfiguracji.

```fish
test ! -e ~/.config/bst/players.json
and install -m 0600 players.example.json ~/.config/bst/players.json
```

Dla istniejącej bazy użyj players.json z migracji. Tablica players musi zawierać co najmniej jeden unikalny tag z # i wielkimi literami. Dodawaj i usuwaj elementy w pliku poza repozytorium. Zachowuj tryb 0600. Zmiany wczytują się przy następnym wywołaniu. Prywatną kopię pliku można wersjonować w prywatnym repozytorium. Wersja lokalna jest źródłem listy dla kolektora. Synchronizuj ją ręcznie po zatwierdzeniu zmian, bez kopiowania całego katalogu konfiguracji.

## 4. Pierwsze pobranie z rzeczywistego API bez publikacji

Ten etap rozpoczyna ruch sieciowy. Nie uruchamiaj go w sesji Codexa. Brak pliku private-url wyłącza publikację. Zacznij od ręcznego pobrania z wyłączonym timerem.

```fish
test ! -e ~/.config/bst/private-url; and systemctl --user start bst-sync.service
systemctl --user show bst-sync.service -p Result -p ExecMainStatus
systemctl --user status bst-sync.service bst-publish.service --no-pager
journalctl --user -u bst-sync.service -n 20 --no-pager
```

Oczekuj Result=success i ExecMainStatus=0. Zakończony oneshot może być inactive, a publikator pominięty przez warunek. Zweryfikuj czas pobrania i schemat z zaakceptowanej kopii bez przekazywania klucza.

```fish
function bst_local_check --argument-names action
    contains -- "$action" validate export preview; or return 1
    set -l state "$HOME/.local/share/bst"
    set -l args validate "$state/data.json"
    set -l module bst
    set -l release (realpath -e "$HOME/.local/lib/bst/current"); or return 1
    if test "$action" = export
        set args export --root "$state"
    else if test "$action" = preview
        set module bst.release
        set -l rev (string split -m 1 . (basename "$release"))[1]
        set args preview --approved "$rev"
    end
    /usr/bin/python -ISB -c "import sys,runpy;sys.path.append(sys.argv.pop(1));runpy.run_module(sys.argv.pop(1),run_name='__main__')" "$release" "$module" $args
end
cat ~/.local/share/bst/checked
bst_local_check validate
```

Prywatnie porównaj latest-private.json z data.json. Sprawdź zgodność wszystkich tagów, kompletność katalogu, nazwę PEARL dla 16000072, strukturę dat, typy wyposażenia, jednostki czasu, znaczenie Ranked, tagi drużyn, wyniki, Star Player, Showdown i brak obcych identyfikatorów w eksporcie. Nie udostępniaj surowego pakietu. Pierwszy zapis może zawierać wcześniejsze realne mecze z okna API. Po kolejnym pobraniu sprawdź deduplikację i stabilność eksportu. Jeśli API różni się od adaptera, popraw kod na syntetycznej próbce, ponów testy i wdrożenie.

### Lokalny podgląd wyników

Po udanym `bst_local_check validate` możesz obejrzeć swoje statystyki bez hostingu. Z głównego katalogu projektu uruchom zatwierdzoną kopię programu w tej samej sesji Fish co powyżej. Po ponownym otwarciu terminala wystarczy ponownie zdefiniować funkcję z kroku 4. Podgląd wczytuje interfejs z zatwierdzonego lokalnego commita ustalonego na podstawie ścieżki zainstalowanego wydania. Nie modyfikuje demo ani plików repozytorium.

```fish
bst_local_check preview
```

Otwórz [lokalny pulpit](http://127.0.0.1:8765/). Zakończ podgląd przez Ctrl+C. Odświeżenie pokazuje ostatni eksport, a nowe dane pobiera tylko usługa synchronizacji. **Inne procesy i użytkownicy na tym samym komputerze mogą połączyć się z portem podglądu.** Korzystaj z niego na zaufanym komputerze, bez tunelowania i przekierowania portów. Nigdy nie wystawiaj przez HTTP całego katalogu stanu lub konfiguracji. Przycisk JSON pobiera kopię historii do katalogu pobierania przeglądarki.

## 5. Codzienna synchronizacja i powiadomienia

Po udanym odbiorze wykonaj

```fish
systemctl --user enable --now bst-sync.timer
systemctl --user list-timers bst-sync.timer --no-pager
systemctl --user show bst-sync.timer -p NextElapseUSecRealtime -p LastTriggerUSec
loginctl show-user (id -u) -p Linger
```

Harmonogram to 00:00, 08:00, 10:00, 12:00, 14:00, 16:00, 18:00, 20:00 i 22:00 Europe/Warsaw z uwzględnieniem DST i tolerancją AccuracySec=1min. Timer działa tylko przy aktywnym menedżerze użytkownika. Przy Linger=no po pełnym wylogowaniu może on się zakończyć. Persistent=true nadrabia pojedynczym wywołaniem pominięty termin po ponownym uruchomieniu timera, np. przy logowaniu. Nie odtwarza brakujących pomiarów ani nie wybudza komputera. Instrukcja nie zmienia ustawień logowania.

Pierwsza aktywacja może od razu zainicjować nadrobienie. Brak odpowiednika network-online.target w lokalnym menedżerze użytkownika. Błędy trafiają do dziennika użytkownika i wyzwalają bst-alert@, który próbuje wysłać lokalne powiadomienie przez notify-send, jeśli działa sesja graficzna. Po naprawie ponów ręcznie synchronizację poleceniem z kroku 4 albo zaczekaj do kolejnego dnia.

## 6. Obsługa awarii i aktualizacje

- HTTP 400/404 — sprawdź tag i kontrakt. 401/403 — ważność klucza i IP. 429 i 5xx — do trzech prób z opóźnieniem. Retry-After powyżej minuty kończy pracę bez wcześniejszego ponowienia. Błędy sieci mają limit trzech prób i timeout operacji 12 s. Odpowiedź do 8 MiB. Jedynym hostem jest api.brawlstars.com z weryfikacją TLS, bez podążania za przekierowaniami.
- Brak katalogu, błędy uwierzytelnienia i brak jakiegokolwiek poprawnego profilu zatrzymują aktualizację. Przy częściowej awarii zapisujemy poprawne odczyty i informację o brakach. 429 po wyczerpaniu prób zatrzymuje dalsze zapytania w tej serii. Log zawiera klasę błędu albo status HTTP. Przy awarii zapisu po transakcji baza może być nowsza od eksportu. Blokada flock zwalnia się po zamknięciu procesu. Błąd CREDENTIALS wymaga sprawdzenia ścieżki, właściciela, praw dostępu i wersji systemd.
- Przed aktualizacją wyłącz publikację według sekcji 7, jeśli była skonfigurowana. Zatrzymaj timer i sprawdź, czy obie usługi zakończyły pracę. Nie przerywaj trwającej synchronizacji lub wysyłki.

```fish
systemctl --user disable --now bst-sync.timer
systemctl --user show bst-sync.service bst-publish.service -p ActiveState -p SubState
readlink ~/.local/lib/bst/current
```

Po zakończeniu usług i bez równoległych operacji ręcznych zapisz poprzednią ścieżkę wydania oraz kopię spójnej bazy i eksportu (jeśli już istnieją).

```fish
set bst_backup (mktemp -d "$HOME/.local/share/bst-backup.XXXXXXXX")
and cp -p ~/.local/share/bst/history.sqlite ~/.local/share/bst/data.json ~/.config/bst/players.json "$bst_backup/"
and echo "$bst_backup"
```

Przy uszkodzeniu zachowaj istniejący stan do diagnostyki. Odtwórz zgodną bazę z kopii do pustego katalogu stanu 0700, z trybem pliku 0600. Użyj funkcji z kroku 4 w tej samej sesji Fish (albo ponownie wczytaj definicję).

```fish
bst_local_check export
and bst_local_check validate
```

Eksport nie odtwarza ostatniego prywatnego pakietu ani czasu checked. Nie cofaj samoczynnie historii Git. Przy aktualizacji powtórz kroki 1 i 2 z nową rewizją, pomiń tworzenie klucza, wykonaj odbiór ręczny i włącz timer. W razie problemu analogicznie zainstaluj wcześniej zatwierdzoną rewizję zgodną z bazą. Nie kasuj historii przy zmianie wersji.

Monitoruj wolne miejsce. Pełny JSON ma limit 64 MiB i jest wczytywany do pamięci. Przy aktywnym kontrolerze MemoryMax=768M może zostać osiągnięty wcześniej. Przed osiągnięciem limitów trzeba podzielić eksport na okresy i przetestować urządzenia docelowe.

## 7. Publikacja do prywatnego repozytorium

Najpierw wykonaj procedurę z [MIGRATION.md](MIGRATION.md). Wybierz dokładnie jeden tryb. GitHub Pages wymaga świadomej zgody na stronę dostępną publicznie oraz pliku pages-approved. Opcjonalny Cloudflare wymaga zweryfikowanego Access i pliku access-verified. Tryb probe blokuje automatyczną publikację rzeczywistych danych. Wysyłka jest domyślnie wyłączona. Stare ustawienie github-url nie aktywuje wersji v2. Nie włączaj obydwu publikatorów równolegle. Wyłączenie starego publikatora wymaga osobnego uzgodnionego przełączenia.

- Użyj dedykowanej kopii prywatnego repozytorium w ~/.local/share/bst-publish/repo z rzeczywistym katalogiem .git i czystą gałęzią main. Ustaw dedykowany klucz SSH z dostępem tylko do prywatnego repozytorium, sprawdź known_hosts oraz brak reguł przekierowujących URL i dodatkowych hooków. Nie zmieniaj globalnej tożsamości Git. Publikator nie inicjalizuje repozytoriów ani nie aktualizuje kodu.
- Wymagany jest dodatkowy, osobny token GitHub ograniczony do metadanych jednego repozytorium, bez prawa zapisu. Jako właściciel powtórz krok 3 w prywatnym Fish z nazwą funkcji bst_write_visibility i ścieżką visibility-token zamiast api-token. Plik 0600 otrzymuje przez LoadCredential wyłącznie publikator. Zawartość nigdy nie trafia do Git. Przed wysyłką usługa wymaga jednoznacznego potwierdzenia prywatności oraz zgodności właściciela, nazwy i liczbowego ID w metadanych GitHub. Brak potwierdzenia blokuje wysyłkę. Zmiana widoczności już po kontroli pozostaje zagrożeniem, dlatego ogranicz role administratorów.
- W private-url zapisz dokładny adres SSH zatwierdzonego repozytorium, z zachowaniem wielkości liter. Nazwa nie wymaga specjalnej końcówki. Ustal liczbowe pole `id` przez [metadane repozytorium](https://docs.github.com/en/rest/repos/repos#get-a-repository) i porównaj je z ID zapisanym przy zatwierdzeniu celu. Przekierowania i niezgodne ID blokują wysyłkę. Po zmianie nazwy wstrzymaj publikację, potwierdź tożsamość repozytorium i ponownie zatwierdź nowy adres.
- Dla GitHub Pages obowiązuje format pages-approved z sekcji C w MIGRATION.md. Tylko dla Cloudflare po zakończeniu testów Access umieść w ~/.config/bst/access-verified (0600) JSON w formacie `{"url":"git@github.com:OWNER/INSTANCE.git","repository_id":123456}`. Wstaw rzeczywiste ID prywatnego repozytorium i adres zgodny z private-url. Poprzedni format zawierający sam adres jest odrzucany. Plik potwierdza testy właściciela i nie wykrywa późniejszej zmiany reguł Cloudflare. Przed aktywacją upewnij się, że HEAD odpowiada zaakceptowanej podstawie po stronie prywatnej i odpowiedni plik eksportu jest śledzony (docs/data.json dla GitHub Pages, data.json dla Cloudflare). Zastąp OWNER i INSTANCE. Wykonaj tylko po autoryzacji.

```fish
cd ~/.local/share/bst-publish/repo
and test (git branch --show-current) = main
and test -z "$(git status --porcelain --untracked-files=all)"
and test ! -e .git/bst-pending
and git rev-parse --verify HEAD >? .git/bst-approved
and begin
    umask 077
    builtin printf '%s\n' 'git@github.com:OWNER/INSTANCE.git' >? ~/.config/bst/private-url
end
```

Wyłączenie kolejnych publikacji bez usuwania potwierdzenia

```fish
mv -n ~/.config/bst/private-url ~/.config/bst/private-url.disabled
and test ! -e ~/.config/bst/private-url
```

Jeśli cel istnieje, ręcznie rozwiąż konflikt. Nie przerwie to rozpoczętej wysyłki. Po zmianie polityki lub domeny wycofaj też access-verified i powtórz testy. Po otrzymaniu ponownej zgody przywróć private-url z kopii.

Publikator dopuszcza tylko właściwy dla danego trybu plik eksportu, sprawdza poprawność schematu, stan Git i kotwicę. Nie tworzy commita dla identycznych bajtów. Przy błędzie zachowuje lokalny commit i .git/bst-pending. Nie zmieniaj wtedy celu. Po naprawie ponów bez pobierania danych

```fish
systemctl --user start bst-publish.service
journalctl --user -u bst-publish.service -n 20 --no-pager
```

Konflikt, nieoczekiwany HEAD, przerwanie między commitem a zapisem znacznika lub brudne drzewo wymagają interwencji. Zachowaj kopię i uzgodnij historię ręcznie. Bez wymuszania wysyłki i resetów. Po zmianach kodu na main przygotuj zgodną kopię i ponownie zatwierdź podstawę. Nie usuwaj oczekujących zmian w ciemno. Do czasu naprawy lokalne zbieranie może działać oddzielnie.
