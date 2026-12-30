# Spielpläne

Alle zwölf Spielpläne zum Anschauen und Drucken: `spielplaene.pdf` (13 Seiten A4: Übersicht, dann eine Seite pro Plan). Dieselbe Liste für den Browser: `spielplaene.html`. Nach einer Änderung an `spielplaene.json` baut `python3 plan.py liste` die HTML-Datei neu; im Browser öffnen und als PDF drucken. Die gleichen Pläne als Daten: `spielplaene.json`.

| Herren / Damen | Felder | Einzelne Sätze bis | Finale |
|---|---|---|---|
| 9 / 9 | 3 | 20 | 18:00 |
| 10 / 9 | 4 | 20 | 18:00 |
| 9 / 10 | 4 | 20 | 18:00 |
| 10 / 10 | 4 | 20 | 18:00 |
| 8 / 9 | 3 | 20 | 18:00 |
| 9 / 8 | 3 | 20 | 18:00 |
| 8 / 8 | 3 | 20 | 17:10 |
| 8 / 10 | 3 | 20 | 18:00 |
| 10 / 8 | 3 | 20 | 18:00 |
| 10 / 9, Ersatz ohne Feld 4 | 3 | 15 | 17:45 |
| 9 / 10, Ersatz ohne Feld 4 | 3 | 20 | 17:45 |
| 10 / 10, Ersatz ohne Feld 4 | 3 | 15 | 18:00 |

Halbfinale, Spiel um Platz 3 und Finale gehen immer auf zwei Gewinnsätze bis 15, alle anderen Spiele auf einen Satz. Beginn ist immer 10:00. Im Ordner eines Turniers lässt sich mit `python3 tool/plan.py` einer davon einstellen, mit `python3 tool/plan.py vorschau` entstehen die Seiten für alle Pläne. Beides liest `spielplaene.json`.
