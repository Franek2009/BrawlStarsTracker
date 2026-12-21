# BST

- bst/__main__.py wybiera tryb. client.py pobiera dane, model.py normalizuje profile i perspektywy, history.py obsługuje SQLite, migrację i eksport. demo.py generuje fikcyjne profile.
- paths.py kontroluje ścieżki i adres docelowy. publish.py odpowiada za publikację prywatną. release.py sprawdza wydanie, przygotowuje stronę i oferuje lokalny podgląd eksportu z interfejsem zatwierdzonego commita. access.py sprawdza anonimowe przekierowania. deploy/ zawiera jednostki systemd użytkownika.
- docs/ zawiera aplikację. index.html ładuje app.js z routingiem hash, DOM i SVG. stats.js oblicza metryki, style.css zawiera motywy, art.json listę opcjonalnych obrazów, data.json syntetyczne dane v2.
- tests/test_offline.py obejmuje kolektor i lokalny Git, test_deployment.py prawa i jednostki, test_multiplayer.py migrację i zmiany składu, test_release.py bramki wydania, stats.mjs metryki, browser.mjs interfejs Firefox BiDi.
- README.md, DATA.md, OPERATIONS.md i MIGRATION.md opisują obsługę i ograniczenia.
