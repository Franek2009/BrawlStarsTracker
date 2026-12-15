# Rozpoznanie danych

[Portal oficjalny](https://developer.brawlstars.com/#/documentation) wymaga JS. Schemat roboczy opiera się na [BrawlStats](https://brawlstats.readthedocs.io/en/latest/api.html), dokumentacji biblioteki, która może być opóźniona względem gry. Żadnego pola nie potwierdzono na koncie.

- GET /v1/players/{tag} — tag, nazwa, ikona, klub, puchary i rekord, XP, liczniki zwycięstw, lista postaci z mocą, rank, pucharami, gadżetami, gwiezdnymi mocami i sprzętem. Rank wyświetlamy jako surowe pole bez interpretacji ligi.
- /players/{tag}/battlelog — czas, event, mapa, tryb, type, wynik, czas trwania, zmiana pucharów, drużyny i wyróżniony gracz. Type nie ustala ligi. Obliczamy składy, wspólną grę i skuteczność. Historia wymaga kolejnych próbek.
- /brawlers — katalog i dostępne gadżety oraz gwiezdne moce. /brawlers/{id} ma podobny zakres, nie powielamy zapytań. [Katalog pomocniczy](https://www.brawl-peek.com/fr/skins/16000072) wskazuje Pearl 16000072. Sprawdzić w oficjalnym katalogu przy pierwszym użyciu.
- /clubs/{tag} i /members rozszerzają profil klubu o opis i członków, zbędne do historii przynależności i zwiększają zakres danych osób trzecich. /events/rotation dotyczy bieżącej rotacji, nie pozwala odtworzyć rozegranych map. Nie pobieramy tych zasobów.
- Do weryfikacji ręcznej — pola rankedRank, highestRankedRank, hyperCharges, battleId, players, rank w Showdown oraz kills, deaths, damage, healing uczestnika. Są hipotezami adaptera, mogą nigdy nie wystąpić. Brak wiarygodnej podstawy dla pełnej historii, premade, klas i rzadkości, skórek oraz dat resetu.
