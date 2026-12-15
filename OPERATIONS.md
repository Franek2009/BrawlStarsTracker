# Instrukcja właściciela • Arch Linux

Poniższe czynności są przeznaczone do ręcznego wdrożenia po przeglądzie. Nie uruchamiaj usługi z katalogu roboczego. Nie konfiguruj publikacji podczas pierwszych prób.

## Separacja i wydanie

1. Użyj odrębnych kont systemowych bez logowania bst-sync i bst-publish oraz wspólnej grupy bst-read. Prywatny HOME wydawcy to /var/lib/bst-publish. Konto Codexa nie może mieć dostępu do tych kont, grupy, ich sesji, agentów SSH, kopii zapasowych, katalogów zapisu ani praw administracyjnych. Użytkownik z prawem zmiany jednostki, plików wydania lub przejęcia UID może przejąć sekret. Samo chmod 600, zmienne procesu czy LoadCredential nie chronią przed wszystkimi procesami tego samego UID ani rootem. Jeśli sesja ma uprawnienia administracyjne, przenieś wykonanie na osobny host/VM bez współdzielonych katalogów i poświadczeń.
2. Przejrzyj przypięty lokalny commit, w tym testy i jednostki. Przygotuj archiwum jako zwykły użytkownik, np. `git archive --format=tar HEAD bst deploy > .bst-release.tar`. Przenieś do prywatnego katalogu administratora, sprawdź sumę, zawartość, brak dowiązań i zgodność z zaakceptowanym commitem przed rozpakowaniem. Nie wykonuj jako root skryptów z workspace. Wydanie musi zawierać /opt/bst/releases/ID/bst/*.py. Ustaw własność root:root, katalogi 0755, pliki 0644. Administrator przełącza dowiązanie /opt/bst/current na zatwierdzony katalog. Python startuje z -ISB i dodaje tylko tę zaufaną ścieżkę do standardowych. Prywatny katalog konfiguracyjny /etc/bst ma należeć do root, z prawem przejścia dla bst-read (0710, root:bst-read).
3. Przygotuj /var/lib/bst jako bst-sync:bst-read, tryb 0710. Nie dawaj grupie prawa zapisu. Plik data.json ma 0640, reszta jest prywatna dla kolektora (umask 0077). Nie twórz dowiązań w katalogu stanu. /var/lib/bst-publish ma być 0700 i należeć wyłącznie do wydawcy. Nie umieszczaj tam klucza API.
4. Uzyskaj własny klucz w [portalu Supercell](https://developer.brawlstars.com/) i dopasuj do dozwolonego publicznego IP. Poza sesją Codexa w zaufanej konsoli administratora utwórz nowy /etc/bst/api-key jako root:root 0600, bez kopii edytora. Możesz użyć poniższego przykładu w Bash wyłącznie przy pierwszym utworzeniu. Wklej sekret w ukrytym monicie. Nie używaj śledzenia powłoki ani zapisu ekranu.

```bash
( set +x
  umask 077
  set -C
  IFS= read -rs -p 'BST API key: ' bst_value &&
    test -n "$bst_value" &&
    builtin printf '%s' "$bst_value" > /etc/bst/api-key
)
```

[LoadCredential](https://man.archlinux.org/man/systemd.exec.5.en) udostępnia kopię pod nazwą bst w CREDENTIALS_DIRECTORY tylko usłudze kolektora. Klucz nie jest argumentem ani zmienną środowiskową. Proces korzysta z dokładnie jednego hosta api.brawlstars.com i TLS z weryfikacją. http.client nie podąża za przekierowaniami. Po podejrzeniu wycieku unieważnij klucz w portalu i utwórz nowy. Nie przesyłaj klucza ani plików prywatnych do zgłoszeń.

## Pierwsze uruchomienie bez publikacji

Administrator kopiuje cztery zatwierdzone pliki deploy/bst* do /etc/systemd/system jako root:root 0644. Upewnij się, że nie istnieje /etc/bst/github-url. Brak pliku blokuje publikator. Zostaw timer wyłączony. Wykonaj ręcznie

```sh
systemd-analyze verify /etc/systemd/system/bst*
systemctl daemon-reload
systemctl start bst-sync.service
systemctl status bst-sync.service bst-publish.service
journalctl -u bst-sync.service -n 20 --no-pager
```

Usługa oneshot po sukcesie może być inactive. Sprawdź Result oraz ExecMainStatus przez systemctl show. Jedynie na zaufanym hoście jako operator z prawem odczytu sprawdź czas /var/lib/bst/checked. Walidację uruchom z zatwierdzonego wydania bez przekazywania klucza

```sh
/usr/bin/python -ISB -c "import sys,runpy;sys.path.append('/opt/bst/current');runpy.run_module('bst',run_name='__main__')" validate /var/lib/bst/data.json
```

Prywatnie porównaj latest-private.json z data.json. Sprawdź tagi w ustalonej kolejności, kompletność katalogu, nazwę PEARL dla 16000072, strukturę dat, typy ekwipunku, jednostki czasu, znaczenie Ranked, tagi drużyn, wyniki, Star Player, Showdown i brak obcych identyfikatorów w eksporcie. Jeśli API różni się od adaptera, popraw kod na syntetycznej próbce, ponów testy i wdrożenie. Nie publikuj surowych próbek. Pierwsze pobranie tworzy jedną parę profili i może zawierać wcześniejsze realne mecze z okna API. Po kolejnym pobraniu sprawdź deduplikację i stabilność eksportu. Podgląd lokalny wykonaj w prywatnej kopii docs z samym zatwierdzonym data.json.

## Timer i błędy

W zwykłej sesji właściciela porównaj godzinę przez `systemctl --user show crdr-cards.timer -p TimersCalendar --value`. Podczas przygotowania odczytano 18:00. W razie potrzeby zmień tylko OnCalendar w bst-sync.timer, pozostaw Europe/Warsaw. Po ręcznej weryfikacji administrator może wykonać

```sh
systemd-analyze calendar '*-*-* 18:00:00 Europe/Warsaw'
systemctl enable --now bst-sync.timer
systemctl list-timers bst-sync.timer
```

[Persistent](https://man.archlinux.org/man/systemd.timer.5.en) umożliwia pojedyncze nadrobienie pominiętego terminu po włączeniu, bez odtwarzania historii wyłączonego komputera. Lokalna godzina uwzględnia DST. network-online nie gwarantuje Internetu. Błąd trafia do dziennika i uruchamia lokalny wall dla zalogowanych terminali, bez gwarancji powiadomienia graficznego. Po naprawie ponów systemctl start bst-sync.service albo zaczekaj do kolejnego dnia.

- HTTP 400/404 — sprawdź ręcznie tag i kontrakt. 401/403 — ważność klucza i IP. 429 i 5xx — do trzech prób z opóźnieniem, Retry-After powyżej minuty kończy pracę bez wcześniejszego ponowienia. Błędy sieci mają limit trzech prób i timeout operacji 12 s. Odpowiedź do 8 MiB. Brak automatycznego obchodzenia limitów.
- Błędna odpowiedź lub brak części pakietu zatrzymuje aktualizację. Log zawiera klasę błędu albo status HTTP. Przy awarii zapisu po transakcji baza może być nowsza od eksportu. Wtedy jako bst-sync z zatwierdzonego wydania użyj polecenia walidacji powyżej, zamieniając końcówkę po cudzysłowie na `export --root /var/lib/bst`. Eksport nie odtwarza prywatnego ostatniego pakietu. Blokada flock zwalnia się po zamknięciu procesu.
- Przed aktualizacją zatrzymaj timer, poczekaj na zakończenie usług, wykonaj prywatną kopię spójnej bazy history.sqlite i eksportu. Zabezpiecz kopie jak dane prywatne. Nie archiwizuj bez potrzeby kolejnych surowych odpowiedzi. Przy uszkodzeniu zachowaj stan do diagnostyki, odtwórz ostatnią zgodną bazę z kopii, sprawdź prawa, wykonaj export i validate. Nie cofaj samoczynnie historii Git. Wdrażaj kolejne wersje w nowym katalogu, przełącz current, zaktualizuj zatwierdzone jednostki, wykonaj daemon-reload i test ręczny przed ponownym włączeniem timera.
- Monitoruj rozmiar i wolne miejsce. Pełny JSON ma limit 64 MiB i jest wczytywany do pamięci. Usługa ma MemoryMax=768M i może osiągnąć ten limit wcześniej. Przed osiągnięciem limitów trzeba podzielić eksport na okresy i przetestować urządzenia docelowe. Nie ma automatycznego kasowania historii.

## Publikacja dopiero po odrębnej autoryzacji

1. Po zgodzie obu osób na jawność danych i przeglądzie polityki fanowskiej właściciel sam tworzy repozytorium i publikuje zaakceptowaną gałąź main. W ustawieniach Pages wybierz publikację z gałęzi main i folderu /docs. Zweryfikuj ścieżkę podkatalogu, prawidłowe oznaczenie demo i brak prywatnych plików w całej historii. Nie są potrzebne Actions do pobierania danych.
2. Jako bst-publish przygotuj niezależną, zaufaną kopię w /var/lib/bst-publish/repo z czystym main równym zaakceptowanemu zdalnemu main. Nie współdziel .git z edytorem. Zweryfikuj tożsamość dla tego UID, konfigurację Git, brak przekierowań URL, dodatkowych filtrów i niestandardowych mechanizmów uwierzytelniania. Użyj dedykowanego klucza SSH ograniczonego do jednego repozytorium i sprawdzonego known_hosts w prywatnym HOME wydawcy. Zapis do repozytorium przyznaje szersze prawa niż zapis jednego pliku. Allowlista ogranicza kod, nie uprawnienia przejętego konta.
3. Po sprawdzeniu zgodności lokalnego i opublikowanego HEAD, braku operacji w toku i braku bst-pending wykonaj w dedykowanej kopii jako wydawca `git rev-parse HEAD > .git/bst-approved`. Ta kotwica poświadcza ręcznie zaakceptowaną podstawę. Administrator aktywuje wysyłkę przez utworzenie /etc/bst/github-url (root:bst-read 0640) zawierającego jeden adres w formacie `git@github.com:OWNER/REPO.git`. Usunięcie pliku wyłącza kolejne publikacje. Nie zmieniaj celu z oczekującym commitem.
4. Po udanym sync systemd wywołuje bst-publish.service. Publikator sprawdza blokadę, stan Git, schemat, flagę demo i treść. Commit obejmuje wyłącznie śledzony docs/data.json. Niezmienione dane nie powodują commita. Przy błędzie wysyłki zachowuje lokalny commit i .git/bst-pending. Po usunięciu przyczyny ponów `systemctl start bst-publish.service` bez ponownego API. Sprawdź journalctl -u bst-publish.service. Stan oczekujący wysyłany jest najpierw, także po utracie potwierdzenia poprzedniej próby.
5. Konflikt, nieoczekiwany HEAD, przerwanie między commitem a zapisem znacznika lub brudne drzewo wymagają interwencji. Wyłącz publikację, zachowaj kopię, porównaj różnice i uzgodnij historię ręcznie. Bez wymuszania wysyłki i resetów. Po zmianach kodu na main również przygotuj zgodną kopię i ponownie zatwierdź podstawę. Nie usuwaj oczekujących zmian w ciemno. Do czasu naprawy lokalne zbieranie może działać oddzielnie.
