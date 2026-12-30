"""List all ready schedules on paper: one page to compare them, then one page each (texts in German).

    python3 plan.py liste        writes varianten/spielplaene.html, to print or save as a PDF
"""

import json
import shutil
import tempfile
from html import escape
from pathlib import Path

from tournament import COMPETITIONS, PHASES, clock, load_all, results_path, write_results, write_text

STYLE = """
@page { size: A4 portrait; margin: 10mm; }
* { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { margin: 0; font: 9pt/1.35 system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif; color: #0f172a; }
section { width: 189mm; margin: 0 auto; break-after: page; }
section:last-child { break-after: auto; }
h1 { font-size: 19pt; line-height: 1.15; margin: 0; }
h2 { font-size: 12pt; margin: 7mm 0 2mm; }
p { margin: 0; }
ul { margin: 0; padding-left: 5mm; }
li { margin-bottom: 1mm; }
a { color: inherit; }
.sub { color: #475569; margin-top: 1mm; }
.facts { display: flex; gap: 2mm; margin: 3mm 0; }
.facts div { flex: 1; border: 1px solid #cbd5e1; border-radius: 1.5mm; padding: 1mm 2mm; font-weight: 700; }
.facts span { display: block; font-size: 7pt; font-weight: 400; color: #475569; }
table { width: 100%; border-collapse: collapse; }
.list th, .list td { border-bottom: 1px solid #cbd5e1; padding: 2mm 1.5mm; text-align: left; vertical-align: top; }
.list th { font-size: 8pt; color: #475569; border-bottom: 1.5px solid #0f172a; vertical-align: bottom; }
.list td:first-child { font-weight: 700; font-size: 10.5pt; white-space: nowrap; }
.list small { font-weight: 400; font-size: 8pt; color: #475569; display: block; }
.grid { table-layout: fixed; font-size: 8pt; line-height: 1.2; }
.grid th { text-align: left; padding: 1mm 1.5mm; font-size: 9pt; }
.grid td { border: 1px solid #94a3b8; padding: .7mm 1.5mm; height: 9.5mm; vertical-align: middle; }
.grid tr { break-inside: avoid; }
.grid .time { width: 12mm; font-weight: 700; font-variant-numeric: tabular-nums; padding-inline: 1mm; }
.grid .men { background: #e0f2fe; border-left: 1.2mm solid #0369a1; }
.grid .women { background: #fce7f3; border-left: 1.2mm solid #be185d; }
.grid .free { color: #94a3b8; text-align: center; }
.grid .change { background: #e2e8f0; text-align: center; }
.grid .pause td { height: 5.5mm; background: #334155; color: white; font-weight: 700; }
.grid .more { display: flex; justify-content: space-between; gap: 1mm; white-space: nowrap; }
.grid .more i { font-style: normal; font-weight: 400; color: #475569; }
.legend { margin-top: 2mm; font-size: 8pt; color: #475569; }
.key { display: inline-block; width: 3mm; height: 3mm; vertical-align: -.3mm; margin-right: 1mm; }
.key.men { background: #0369a1; } .key.women { background: #be185d; }
@media screen { body { background: #e2e8f0; } section { background: white; padding: 10mm; width: 210mm; margin: 6mm auto; } }
"""

SHORT = (("Viertelfinale", "VF"), ("Halbfinale", "HF"), ("Kreuzspiel", "KS"), ("Verlierer", "Verl."),
         ("Gruppe ", ""))


def load_plan(plan, root):
    """The competitions of a plan, with A1 to B5 instead of team names."""
    from plan import write_plan
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder)
        shutil.copytree(Path(root) / "data", copy / "data")
        for key in COMPETITIONS:
            for phase in PHASES:
                write_results(results_path(copy, key, phase), {})
        write_plan(plan, copy)
        for key in COMPETITIONS:
            path = copy / "data" / key / "teams.json"
            teams = json.loads(path.read_text(encoding="utf-8"))
            write_text(path, json.dumps({g: {tid: tid for tid in ids} for g, ids in teams.items()}))
        return load_all(copy)


def short(team):
    if team["id"]:
        return team["id"]
    name = team["name"]
    for long, abbreviation in SHORT:
        name = name.replace(long, abbreviation)
    return escape(name)


def match_cell(competition, m, narrow):
    """With four columns the referee gets a line of its own."""
    title, referee = escape(m["title"].replace("Spiel um ", "")), f'SR {short(m["referee"])}'
    first, last = (title, f"<div>{referee}</div>") if narrow else (f"{title} · {referee}", "")
    return (f'<td class="{competition.key}"><b>{short(m["team1"])} – {short(m["team2"])}</b><div class="more">'
            f'<span>{first}</span><i>{m["id"]}</i></div>{last}</td>')


def grid(competitions, plan):
    courts = sorted({court for c in competitions for court in c.courts})
    matches = {(m["court"], m["slot"]): (c, m) for c in competitions for m in c.view}
    start = {slot: time for c in competitions for slot, time in c.slot_start.items()}
    changes = {(b["court"], b["after_slot"] + 1): b for key in COMPETITIONS for b in conversions_of(plan, key)}
    rows = []
    for slot in range(1, plan["slots"] + 1):
        if slot == plan["group_slots"] + 1:
            rows.append(f'<tr class="pause"><td colspan="{len(courts) + 1}">Pause ({plan["break"]} Minuten), '
                        "danach Finalrunde</td></tr>")
        cells = []
        for court in courts:
            if (court, slot) in matches:
                cells.append(match_cell(*matches[court, slot], len(courts) > 3))
            elif (court, slot) in changes:
                change = changes[court, slot]
                cells.append(f'<td class="change">{escape(change["name"])} ({change["minutes"]}&nbsp;Min.)</td>')
            else:
                later = any(k == court and s > slot for k, s in matches)
                cells.append(f'<td class="free">{"frei" if later else "–"}</td>')
        rows.append(f'<tr><td class="time">{clock(start[slot])}</td>{"".join(cells)}</tr>')
    head = "".join(f"<th>Feld {court}</th>" for court in courts)
    return f'<table class="grid"><tr><th class="time">ca.</th>{head}</tr>{"".join(rows)}</table>'


def conversions_of(plan, key):
    from plan import conversions
    return conversions(plan, key)


def facts(competitions, plan):
    finals = [m for c in competitions for m in c.view if m["round"] == "F"]
    return {"Beginn": plan["start"],
            "Gruppenphase": f'{plan["group_slots"]} × {plan["minutes"]["group"]} Min.',
            "Einzelne Sätze": f'bis {plan["points"]["single_set"]}',
            "Finalrunde ab": clock(min(m["planned"] for c in competitions for m in c.view if m["phase"] != "group")),
            "Finale": " / ".join(sorted({m["planned_time"] for m in finals})),
            "Ende ca.": clock(max(m["planned"] + c.rules_for(m)["minutes"] for c in competitions for m in c.view))}


def title(plan):
    from plan import team_ids
    men, women = (len(team_ids(plan, key)) for key in COMPETITIONS)
    return f"{men} Herren / {women} Damen", len({m["court"] for m in plan["matches"]})


def schedule_page(key, plan, competitions):
    name, courts = title(plan)
    crosses = [f"{COMPETITIONS[c.key]} Plätze {len(c.ranking) - 3}–{len(c.ranking)}" for c in competitions
               if any(m["round"] == "X1" for m in c.view)]
    boxes = "".join(f"<div><span>{label}</span>{value}</div>" for label, value in facts(competitions, plan).items())
    crossing = f" KS = Kreuzspiel ({', '.join(crosses)})." if crosses else ""
    quarter = " VF = Viertelfinale." if any(m["round"] == "QF1" for c in competitions for m in c.view) else ""
    backup = "Ersatzplan, falls es kein Feld 4 gibt" if key.startswith("ersatz-") else "Hauptplan"
    return (f'<section id="{key}"><h1>{name}, {courts} Felder</h1><p class="sub">{backup}</p>'
            f'<div class="facts">{boxes}</div>{grid(competitions, plan)}'
            '<p class="legend"><span class="key men"></span>Herren &nbsp; <span class="key women"></span>Damen &nbsp; '
            "A1 bis B5 = Teams der Gruppen A und B. 1. A = Erster der Gruppe A. SR = Schiedsgericht. "
            f"HF = Halbfinale.{quarter}{crossing}</p></section>")


def first_page(plans, loaded):
    rows = []
    for key, plan in plans.items():
        name, courts = title(plan)
        values = facts(loaded[key], plan)
        note = "<small>Ersatz ohne Feld 4</small>" if key.startswith("ersatz-") else ""
        cells = "".join(f"<td>{values[x]}</td>" for x in ("Gruppenphase", "Einzelne Sätze", "Finalrunde ab",
                                                         "Finale", "Ende ca."))
        rows.append(f'<tr><td><a href="#{key}">{name}</a>{note}</td><td>{courts}</td><td>{len(plan["matches"])}</td>'
                    f"{cells}<td>{len(rows) + 2}</td></tr>")
    return f"""<section><h1>Alle Spielpläne</h1>
<p class="sub">Volleyballturnier mit 8, 9 oder 10 Herren- und Damenteams. Welcher Plan gilt, hängt von der Zahl der Teams und von Feld 4 ab.</p>
<h2>Übersicht</h2>
<table class="list"><tr><th>Teams</th><th>Felder</th><th>Spiele</th><th>Gruppenphase</th><th>Einzelne Sätze</th><th>Finalrunde ab</th><th>Finale</th><th>Ende ca.</th><th>Seite</th></tr>{"".join(rows)}</table>
<h2>In allen Plänen gleich</h2>
<ul><li>Beginn ist um 10:00. Alle Zeiten sind ungefähr.</li>
<li>Die Herren spielen auf Feld 1 und 2, die Damen auf Feld 2 und 3, mit 4 Feldern auch auf Feld 4. Ausnahme ist 9 Herren / 10 Damen mit 4 Feldern: Damen auf Feld 1 und 2, Herren auf Feld 3 und 4, in der Finalrunde auf 3 und 2. Feld 2 wird im Lauf des Tages umgebaut.</li>
<li>Feld 4 gibt es nur in der Gruppenphase.</li>
<li>Herren pfeifen bei den Herren, Damen bei den Damen.</li>
<li>Halbfinale, Spiel um Platz 3 und Finale: zwei Gewinnsätze bis 15, 45 Minuten eingeplant. Alle anderen Spiele: ein Satz.</li>
<li>Freie Runden und Pausen holen Verspätungen auf.</li></ul>
<h2>So geht es nach der Gruppenphase weiter</h2>
<ul><li><b>Gruppensieger (9 oder 10 Teams):</b> direkt ins Halbfinale.</li>
<li><b>Zweite und Dritte (9 oder 10 Teams):</b> Viertelfinale (2. A – 3. B und 2. B – 3. A). Die Verlierer spielen um Platz 5.</li>
<li><b>Bei 9 Teams:</b> 4. A, 4. B und 5. B spielen in der unteren Gruppe jeder gegen jeden um die Plätze 7 bis 9.</li>
<li><b>Bei 10 Teams:</b> Kreuzspiele 4. A – 5. B und 4. B – 5. A. Die Sieger spielen um Platz 7, die Verlierer um Platz 9.</li>
<li><b>Bei 8 Teams:</b> kein Viertelfinale. Halbfinale 1. A – 2. B und 1. B – 2. A, Kreuzspiele 3. A – 4. B und 3. B – 4. A. Die Sieger der Kreuzspiele spielen um Platz 5, die Verlierer um Platz 7.</li></ul></section>"""


def overview(plans, root):
    loaded = {key: load_plan(plan, root) for key, plan in plans.items()}
    pages = [first_page(plans, loaded)] + [schedule_page(key, plan, loaded[key]) for key, plan in plans.items()]
    return ('<!DOCTYPE html>\n<html lang="de">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f"<title>Alle Spielpläne</title>\n<style>{STYLE}</style>\n</head>\n<body>\n" + "\n".join(pages) + "\n</body>\n</html>\n")


def write_overview(plans, code, root):
    path = Path(code) / "varianten" / "spielplaene.html"
    write_text(path, overview(plans, root))
    return path
