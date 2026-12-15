# BST

- bst/__main__.py wybiera tryb. client.py odpowiada za HTTPS, model.py za projekcję i klucze bitwy, history.py za blokadę, SQLite i eksport, demo.py za syntetyczne odpowiedzi.
- bst/publish.py to oddzielny proces Git. paths.py w bst/ kontroluje ścieżki i prawa. deploy/ zawiera jednostki systemd użytkownika.
- docs/ to cały publiczny katalog strony. index.html ładuje app.js z routingiem hash, DOM i SVG. stats.js oblicza metryki, style.css zawiera motywy, art.json listę opcjonalnych obrazów, data.json dane v1.
- tests/test_offline.py obejmuje kolektor i lokalny Git, test_deployment.py uprawnienia i jednostki użytkownika, stats.mjs metryki, browser.mjs interfejs Firefox BiDi.
- README.md, DATA.md i OPERATIONS.md w katalogu projektu zawierają instrukcje i ograniczenia.
