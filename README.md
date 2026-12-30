# Turnier-Programm

Spielplan, Ergebnisse und Anzeige für ein eintägiges Turnier mit jeweils 8, 9 oder 10 Herren- und Damenteams auf 3 oder 4 Feldern.

Hier liegt das Programm für alle Turniere. Jedes Turnier hat ein eigenes Repository mit seinen Teams, dem Spielplan und den Ergebnissen, z. B. [streampipes/ulrichsberg](https://github.com/streampipes/ulrichsberg). Dieses Programm steckt dort als Submodul im Ordner `tool/`. Alle Befehle und Dateinamen in dieser Anleitung gelten **im Ordner des Turniers**.

- `dist/monitor.html`: Anzeige für den Monitor in der Halle
- `dist/index.html`: Seite für das Handy, auch über GitHub Pages erreichbar
- `dist/druck.html`: zum Ausdrucken: Spielplan, ein Spielzettel pro Spiel und einige leere, QR-Codes (ein Aushang pro Feld, einer für den Eingang, sechs kleine zum Ausschneiden).
- `dist/hilfe.html`: zum Nachschauen am Notebook: Spickzettel für die Turnierleitung, Hilfe bei Verspätung, Spielplan mit Pfeilen (wer zweimal hintereinander dran ist, Pausen pro Team, verlegbare Spiele)

Alle Dateien werden **nur auf dem Turnier-Laptop** geändert, nie auf GitHub.

## Einrichten

1. **Python** 3.10 oder neuer installieren: <https://www.python.org/downloads/>. Unter Windows im Installer „Add python.exe to PATH“ ankreuzen.
2. **Git** installieren: unter Windows von <https://git-scm.com/download/win> (Voreinstellungen passen), am Mac im Terminal `xcode-select --install`.
3. **Name für Git** festlegen. Name und E-Mail sind im öffentlichen Repository sichtbar. GitHub bietet unter *Settings → Emails* eine anonyme `noreply`-Adresse an.
   ```
   git config --global user.name "Turnierleitung"
   git config --global user.email "DEINE-NOREPLY-ADRESSE"
   ```
4. **Bei GitHub anmelden.** Das Skript fragt nie nach einem Passwort, die Anmeldung muss deshalb vorher einmal klappen.
   - Windows: Beim ersten `git push` öffnet sich der Browser zur Anmeldung.
   - Mac: am einfachsten GitHub CLI von <https://cli.github.com> installieren, `gh auth login` ausführen und die Frage nach der Git-Anmeldung mit Ja beantworten.
5. **Turnier auf den Laptop holen**, der Ordner `tool/` kommt dabei mit:
   ```
   git clone --recurse-submodules https://github.com/streampipes/NAME.git
   ```
   Ist `tool/` leer, im Ordner des Turniers `git submodule update --init` ausführen.

## Neues Turnier anlegen

`template/` enthält ein leeres Turnier mit dem Plan für 9 / 9.

1. Auf GitHub unter `streampipes` ein Repository anlegen: öffentlich und leer, ohne README. Der Name steht später in der Adresse der Seite.
2. Am Mac im Terminal (unter Windows in der Git Bash), `NAME` ersetzen:
   ```
   git init -b main NAME
   cd NAME
   git submodule add https://github.com/streampipes/tournament-tool.git tool
   cp -R tool/template/. .
   git remote add origin https://github.com/streampipes/NAME.git
   ```
3. **Pages** auf GitHub einschalten: *Settings → Pages → Source: GitHub Actions*.
4. Titel und Datum in `data/site.json` eintragen, `NAME` in `README.md` ersetzen.
5. **QR-Code** zur Adresse der Seite (`https://streampipes.github.io/NAME/`) erzeugen und als `qr.svg` speichern, z. B. mit `pip install segno` und `segno --scale 8 --no-size --light white --output qr.svg "https://streampipes.github.io/NAME/"`. Ohne ihn steht auf den Aushängen „QR-Code fehlt“.
6. Hochladen: `git add .`, `git commit -m "Start"`, `git push -u origin main`.
7. Spielplan auswählen und Teams eintragen, siehe unten.

### Neue Version des Programms übernehmen

Jedes Turnier bleibt auf der Version, mit der es angelegt wurde, bis man sie wechselt. Alte Turniere ändern sich also nie von selbst. Im Ordner des Turniers:

```
git submodule update --remote tool
python3 tool/build.py
git commit -m "Neue Version des Programms" tool
git push
```

Nicht am Turniertag. Auf anderen Laptops danach `git pull --recurse-submodules`.

## Spielplan auswählen

In `tool/varianten/` liegen zwölf fertige Spielpläne, einer für jede Kombination aus 8, 9 oder 10 Herren- und Damenteams. 10 / 9, 9 / 10 und 10 / 10 brauchen 4 Felder und liegen auch als Ersatz ohne Feld 4 bereit. Alle anderen kommen mit 3 Feldern aus. Im Ersatz gehen einzelne Sätze bei 10 / 9 und 10 / 10 nur bis 15 statt bis 20. Bei 9 / 10 bleibt es bei 20, obwohl die Runden nur 20 Minuten dauern: Das geht sich aus, wenn die Spiele früher beginnen, sobald das Feld frei ist. Liegt man zu Mittag mehr als 15 Minuten zurück, die restlichen Sätze auf 15 kürzen (siehe „Kürzer spielen bei Zeitnot“).

```
python3 tool/plan.py             Spielplan auswählen
python3 tool/plan.py vorschau    alle Spielpläne ansehen, ohne etwas zu ändern
```

(Windows: `py tool/plan.py`.) Die Vorschau liegt danach in `dist/plaene/index.html`, mit Handy-, Monitor-, Druck- und Hilfeseite für jeden Plan. Sie wird nicht veröffentlicht.

Beim Wechseln werden `schedule.json`, `settings.json`, `delays.json` und `lots.json` beider Bewerbe neu geschrieben, Änderungen von Hand gehen dort verloren. Die Namen der Teams, die dabei bleiben, bleiben erhalten. Fällt ein Team weg und kommt später doch wieder dazu, muss sein Name neu eingetragen werden. Kommt ein zehntes Team dazu, heißt es zuerst z. B. „Herren 10“ und steht als `A5` in `teams.json`. Bei 9 Teams fällt `A5` wieder weg, bei 8 Teams auch `B5`. Sobald Ergebnisse eingetragen sind, lässt sich der Plan nicht mehr wechseln. Veröffentlicht wird der neue Plan erst durch das Eingabe-Skript oder einen Push.

Bei 10 Teams gibt es statt der unteren Gruppe zwei Kreuzspiele (A4 – B5 und B4 – A5): Die Sieger spielen um Platz 7, die Verlierer um Platz 9.

Bei 8 Teams gibt es zwei Vierergruppen und kein Viertelfinale. Die ersten zwei jeder Gruppe spielen das Halbfinale (A1 – B2 und B1 – A2), die letzten zwei die Kreuzspiele (A3 – B4 und B3 – A4). Die Sieger der Kreuzspiele spielen um Platz 5, die Verlierer um Platz 7. Jedes Team hat genau 5 Spiele.

### Ein Team kommt nicht

**Vor dem ersten Ergebnis** auf den kleineren Plan wechseln:

1. `data/men/teams.json` (Herren) oder `data/women/teams.json` (Damen) öffnen. Von 10 auf 9 Teams fällt `A5` weg, von 9 auf 8 `B5`, von 10 auf 8 beide. Steht dort ein anderes Team als das fehlende, die beiden Namen tauschen. Speichern und schließen.
2. Im Ordner des Turniers ein Terminal öffnen, `python3 tool/plan.py` (Windows: `py tool/plan.py`) starten und den kleineren Plan wählen.
3. Gleich danach im Eingabe-Skript `p` eingeben, noch vor dem nächsten Ergebnis. Bis dahin zeigt es den alten Plan. Läuft es nicht, einfach starten.
4. `dist/druck.html` im Browser neu laden und drucken. Die alten Spielzettel wegwerfen.
5. Allen Bescheid geben: Gruppen, Gegner und Zeiten können sich geändert haben.

**Nach dem ersten Ergebnis** lässt sich der Plan nicht mehr wechseln. Die Spiele des Teams mit `forfeit` werten und sein Schiedsgericht ersetzen, siehe „Ergebnis korrigieren, Wertung“.

**Weniger als 8 Teams in einem Bewerb:** Dafür gibt es keinen eigenen Plan. Den Plan für 8 nehmen, die Spiele der fehlenden Teams mit `forfeit` werten und ihr Schiedsgericht ersetzen.

## Vor dem Turnier

Für Herren (`data/men/`) und Damen (`data/women/`) gibt es jeweils eigene Dateien:

| Datei | Inhalt |
|---|---|
| `teams.json` | Teamnamen in Gruppe A und B, jeweils mit fester Kennung (`A1`, `B3`). Nur Teamnamen, keine Personen. Optional mit Kurzname, siehe unten. |
| `settings.json` | Beginn, Felder, Sätze (`best_of`), Punkte und geplante Minuten pro Phase, Pausen. `finals` gilt für Halbfinale, Spiel um Platz 3 und Finale, `lower` für untere Gruppe, Kreuzspiele, Platz 7 und 9, `knockout` für Viertelfinale und Platz 5. |
| `schedule.json` | Spielplan, eine Zeile pro Spiel |
| `delays.json` | Minuten pro Feld: Verspätung, oder mit Minus früherer Beginn |
| `lots.json` | Reihenfolge nach einem Losentscheid |

In `data/site.json` steht bei `court_notes` ein Hinweis zu einem Feld, der auf den Seiten daneben erscheint, z. B. `{"3": "andere Halle"}`. Mit `"date": "2027-06-19"` (Tag des Turniers) steht vor diesem Tag bei keinem Spiel „Aktuell“.

Alles in `data/` und `results/` wird öffentlich hochgeladen. Dort keine anderen Dateien ablegen, z. B. Kontaktlisten.

Passt ein langer Teamname nicht in die Spielliste am Monitor (dort steht dann „…“), statt des Namens einen Kurznamen dazuschreiben. Er wird überall verwendet, wo wenig Platz ist (Spielliste am Monitor, Turnierbaum, gedruckter Spielplan), sonst der volle Name:

```json
"A": {
  "A1": {"name": "Sportunion Aigen-Schlägl", "short": "SU Aigen"},
  "A2": "Block Party"
}
```

Spielplan und Ergebnisse beziehen sich nur auf die Kennung. Namen lassen sich jederzeit ändern, die Reihenfolge der Zeilen ist egal. Kennungen nach dem ersten Ergebnis nicht mehr vertauschen.

Nach jeder Änderung `python3 tool/build.py` (Windows: `py tool/build.py`) starten. Das Skript meldet Tippfehler mit Datei und Zeile und warnt, wenn ein Team doppelt eingeteilt ist.

Ein ganzes Turnier mit erfundenen Ergebnissen lässt sich in einer Kopie ausprobieren. Der Ordner darf noch nicht existieren, die Zahl begrenzt die Spiele pro Bewerb. Dahinter kann ein Plan aus `tool/varianten/spielplaene.json` stehen, z. B. `10-herren-10-damen`:

```
python3 tool/tests/simulate.py ../probe 17
```

## Am Turniertag

1. `start-windows.bat` oder `start-mac.command` doppelklicken und das Fenster offen lassen. Blockiert der Mac den ersten Start, ihn unter *Systemeinstellungen → Datenschutz & Sicherheit* erlauben.
2. `dist/monitor.html` am Monitor im Browser öffnen, Vollbild mit F11 (Mac: Ctrl+Cmd+F). Die Seite lädt sich alle 15 Sekunden neu und zeigt immer die laufende Phase. Mit den Knöpfen oben lässt sich eine andere ansehen, z. B. die Tabellen der Gruppenphase. Ein zweiter Klick auf denselben Knopf führt zurück zur laufenden Phase.
3. Nach jedem Spiel die Feldnummer eingeben, dann das Ergebnis Satz für Satz, z. B. `20:15`. Leere Eingabe bricht ab.

**Ohne Internet** geht alles weiter: Ergebnisse werden lokal gespeichert, der Monitor bleibt aktuell. Hochgeladen wird beim nächsten Speichern, beim nächsten Start oder mit `p`.

**Nach Änderungen von Hand** im Skript `p` eingeben. Fehlerhafte Dateien werden gemeldet und nicht veröffentlicht.

### Ausdrucken

Am Vortag `dist/druck.html` öffnen und drucken (A4). Die Seite enthält genau das, was gedruckt wird: Spielplan, Spielzettel und QR-Codes. Die Spielzettel sind nach Feld sortiert, darin zuerst die Gruppenphase, dann die Finalrunde. Jeder dieser Stapel beginnt auf einer neuen Seite; in der Finalrunde kommen zuerst die Spiele mit einem Satz, dann die mit zwei Gewinnsätzen. Für nur einen Teil davon im Druckfenster die Seiten auswählen. Spickzettel, Hilfe bei Verspätung und Plan mit Pfeilen stehen in `dist/hilfe.html`. In den Spielzetteln der Finalrunde sind die Teams noch leer und werden von Hand eingetragen. Oder nach der Gruppenphase neu drucken. Die leeren Spielzettel (6 für einen Satz, 2 für zwei Gewinnsätze) sind Ersatz für verlorene oder verschriebene.

### Verspätung und früherer Beginn

Ist ein Spiel früher aus, darf das nächste auf dem Feld gleich beginnen, sobald beide Teams und das Schiedsgericht da sind. Die Zeiten auf den Seiten verschieben sich nicht von selbst. Dazu im Skript `v` eingeben, dann das Feld und die Minuten:

- `15`: das Feld ist 15 Minuten hinter dem Plan
- `-10`: das Feld ist 10 Minuten vor dem Plan
- `0`: wieder im Plan

Der Wert ersetzt den vorigen und gilt für die nächsten Spiele auf dem Feld:

- **Verspätung:** Freie Runden, die Pause und der Umbau holen sie auf. Bei 15 Minuten Verspätung beginnen die Spiele nach einer freien Runde von 21 Minuten wieder nach Plan.
- **Früher:** Der Vorsprung bleibt, auch nach freien Runden, Pause und Umbau.

Nach dem letzten Spiel vor der freien Zeit trägt das Skript den Rest selbst als neuen Wert ein. Müsste ein Team wegen einer Verspätung auf zwei Feldern zugleich sein, erscheint eine Warnung. Dann warten oder ein Spiel verschieben.

 Liegt ein Feld mindestens 10 Minuten anders als eingetragen, schlägt das Skript nach dem Speichern eines Ergebnisses einen Wert vor.

Gespeichert wird in `data/men/delays.json` und `data/women/delays.json`, z. B. `{ "court1": 0, "court2": -10 }`. Bei Feld 2, das beide nutzen, trägt das Skript den Wert in beiden Dateien ein. Bleibt zu wenig Zeit für den Umbau, erscheint eine Warnung.

Ist ein Feld später oder früher dran, steht das auf den Seiten bei den betroffenen Spielen, z. B. „5 Min. später“. Hat jemand am Handy ein Team ausgewählt, steht auch die geplante Zeit dabei. „Aktuell“ und „Jetzt“ erscheinen erst 5 Minuten vor der erwarteten Zeit.

Was sonst noch hilft, steht auf dem Blatt „Was tun bei Verspätung?“ in `dist/hilfe.html`: freie Zeiten pro Feld, Spiele, die sich auf ein anderes Feld verlegen lassen, und wie man kürzer spielt. Es wird für den eingestellten Spielplan berechnet.

### Umbau von Feld 2

Bei 9 / 9 wird Feld 2 zweimal umgebaut: in der Gruppenphase auf Damen (`data/women/settings.json`) und in der Finalrunde zurück auf Herren (`data/men/settings.json`). Bei den anderen Plänen ist es ähnlich, die Zeiten stehen auf dem Spickzettel in `dist/hilfe.html`. Der Umbau steht bei `breaks`, mit `"court": 2`. Er dauert höchstens 10 Minuten. Der Rest der freien Runde holt Verspätung auf: Bei 9 / 9 und 20 Minuten Verspätung in der Gruppenphase beginnen die Spiele nach dem Umbau nur 5 Minuten später. Sobald das letzte Spiel vor dem Umbau eingetragen ist, trägt das Skript den Rest als neuen Wert ein. (Wird dieses Ergebnis von Hand in die Datei geschrieben, den Wert mit `v` selbst anpassen.) So eine Pause wird nur angezeigt und verschiebt keine Spiele. Im Spielplan muss dafür auf diesem Feld eine Runde frei sein.

### Lange Runden

Herren und Damen spielen in gemeinsamen Runden. Die Runden mit einem Halbfinale (bei 9 / 9: 16 und 18) dauern für beide 45 Minuten, auch wenn ein Bewerb dort nur kurze Spiele hat. Das steht in beiden `settings.json` bei `slot_minutes`. Hat ein Bewerb in einer Runde gar kein Spiel (Damen 4, Herren 10), dauert sie für ihn so lange wie dort angegeben, sonst so lange wie seine Spiele davor. Auch ein Spiel um Platz 3 muss in einer langen Runde liegen (Damen 18, Herren 20). Wird die Dauer der Halbfinale geändert, auch diese Werte anpassen.

### Spiel verschieben

In `schedule.json` in der Zeile des Spiels `slot` (Reihenfolge) und `court` (Feld) ändern. Nummer, Paarung und Ergebnis bleiben, die Zeiten werden neu berechnet. Das Schiedsgericht steht in derselben Zeile bei `referee`.

Teams werden so angegeben: `team A1` (Kennung in `teams.json`), `rank A1` (Erster der Gruppe A), `winner M17`, `loser M17`. Beim Schiedsgericht geht auch ein Team aus dem anderen Bewerb, mit `men` oder `women` davor: `women rank A3`, `men loser M17`.

### Kürzer spielen bei Zeitnot

In `settings.json` bei der Phase `points` oder `best_of` ändern (Halbfinale, Spiel um Platz 3 und Finale: `finals`), dann `p` eingeben. Das gilt für alle noch offenen Spiele. Schon eingetragene Ergebnisse behalten ihre Regeln. Ergebnisse von Hand vorher mit `p` übernehmen.

Am besten zwischen Gruppenphase und Finalrunde umstellen, in beiden `settings.json`: `lower` gilt für die unteren Spiele (untere Gruppe, Kreuzspiele, Platz 7 und 9), `knockout` für Viertelfinale und Platz 5. Mit `"points": 15` nimmt das Skript bei diesen Spielen gleich Ergebnisse bis 15 an. In welcher Reihenfolge man kürzt und was es bringt, steht auf dem Blatt „Was tun bei Verspätung?“ in `dist/hilfe.html`. Auf schon gedruckten Spielzetteln steht dann noch „bis 20“: Den Teams und dem Schiedsgericht ansagen, dass nur bis 15 gespielt wird.

### Ergebnis korrigieren, Wertung

Dateien vor jeder Änderung neu öffnen und danach schließen: Ein altes Fenster überschreibt sonst Ergebnisse, die inzwischen eingetragen wurden.

Diese Fälle werden direkt in den Dateien eingetragen: `results/men/` oder `results/women/`, je nach Phase `group.json`, `lower.json` oder `knockout.json`. Pro Spiel eine Zeile, zwischen den Zeilen ein Komma:

```json
{
  "M01": {"sets": [[20, 15]]},
  "M02": {"forfeit": true, "winner": 2}
}
```

- **Korrektur:** die Punkte bei `sets` ändern. Zeile löschen = Spiel ist wieder offen.
- **Nicht angetreten oder aufgegeben:** `forfeit`. Das Ergebnis (z. B. 0:20) wird automatisch gesetzt.
- `winner` ist 1 für das erste und 2 für das zweite Team laut Spielplan.
- `teams`, `best_of` und `points` ergänzt das Skript selbst, auch bei Einträgen von Hand: wer tatsächlich gespielt hat und nach welchen Regeln. Nicht ändern.

Beginnt eine Warnung mit **ACHTUNG**, hat eine Korrektur die Paarung eines schon gespielten Spiels verändert. Das eingetragene Ergebnis zählt sonst für die neue Paarung. So wird es berichtigt:

1. In der Ergebnisdatei die Zeile des Spiels aus der Warnung löschen (auf die Kommas achten) und speichern.
2. Im Skript `p` eingeben. Das Spiel ist wieder offen, mit den richtigen Teams.
3. Das Spiel mit den richtigen Teams spielen und wie gewohnt eintragen. Betrifft die Warnung mehrere Spiele, mit dem frühesten beginnen.

Fällt ein Team ganz aus, seine offenen Spiele mit `forfeit` werten. **Es bleibt aber als Schiedsgericht eingeteilt, auch in der Finalrunde bis zum Finale, und das Skript warnt nicht davor.** Deshalb am Handy das Team auswählen: Dort stehen alle Spiele, die es pfeifen soll. Bei jedem davon in `schedule.json` bei `referee` ein anderes Team eintragen, das gerade frei ist, z. B. `"team B3"`. Nach der Gruppenphase und nach jedem weiteren gewerteten Spiel des Teams noch einmal nachsehen.

### Gleichstand

Reihung: Siege, Balldifferenz, direktes Duell, Los. Muss gelost werden, erscheint eine Warnung, und die betroffenen Plätze bleiben offen. Dann alle gleichauf liegenden Teams in der gelosten Reihenfolge in `lots.json` eintragen:

```json
{ "A": ["Herren 3", "Herren 1"], "B": [], "lower": [] }
```

## Für Entwickler

Alles hier gilt im Ordner dieses Repositorys. Liegt es als `tool/` in einem Turnier, arbeiten die Skripte mit diesem Turnier, sonst mit dem leeren in `template/`.

- `tournament.py`: Regeln und Berechnung, `build.py`: Seiten bauen, `input.py`: Eingabe, `plan.py`: Spielplan wechseln und Vorschau, `catchup.py`: Hilfe bei Verspätung, `arrows.py`: Spielplan mit Pfeilen, `overview.py`: Liste aller Spielpläne (`varianten/spielplaene.pdf`)
- `template/`: Ausgangspunkt für ein neues Turnier
- `spec.md`: Beschreibung des Programms (Englisch)
- Tests: `python3 -m unittest discover tests`. In einem Turnier prüfen sie auch dessen Spielplan.
- Nach Änderungen an `templates/` das CSS mit der [Tailwind Standalone CLI](https://github.com/tailwindlabs/tailwindcss/releases) neu erzeugen: `tailwindcss -i templates/style.css -o assets/style.css --minify`
