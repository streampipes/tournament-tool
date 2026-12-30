"""Switch data/ of the tournament to one of the ready schedules in varianten/spielplaene.json, or preview them (texts in German).

    python3 plan.py              choose a schedule from a list
    python3 plan.py vorschau     build the pages of all schedules in dist/plaene/
    python3 plan.py liste        list all schedules in varianten/spielplaene.html, made for printing

Switching rewrites schedule.json, settings.json, delays.json and lots.json of both competitions.
Team names are kept; only the fifth team of each group is added or removed.
"""

import json
import shutil
import sys
import tempfile
from pathlib import Path

from build import CODE, PAGES, ROOT, build, use_utf8
from overview import write_overview
from tournament import (COMPETITIONS, PHASES, ROUNDS, DataError, read_json, results_path,
                        write_results, write_text)

CONVERSION_MINUTES = 10


def read_plans():
    return read_json(CODE / "varianten" / "spielplaene.json", CODE)


def team_ids(plan, key):
    return sorted({m[side].removeprefix("team ") for m in plan["matches"] if m["competition"] == key
                   for side in ("team1", "team2") if m[side].startswith("team ")})


def describe(key, plan):
    men, women = (len(team_ids(plan, competition)) for competition in COMPETITIONS)
    courts = len({m["court"] for m in plan["matches"]})
    return f"{men} Herren, {women} Damen, {courts} Felder" + (
        " (Ersatz ohne Feld 4)" if key.startswith("ersatz-") else "")


# --- From a plan to the files in data/ --------------------------------------

def schedule_rows(plan, key):
    """The rows of schedule.json, numbered in playing order. References to rounds become match IDs."""
    matches = sorted((m for m in plan["matches"] if m["competition"] == key),
                     key=lambda m: (m["slot"], m["court"]))
    ids = [f"{key[0].upper()}{number:02}" for number in range(1, len(matches) + 1)]
    by_round = {m["round"]: mid for mid, m in zip(ids, matches) if "round" in m}

    def reference(text):
        kind, target = text.split(" ")
        return f"{kind} {by_round[target]}" if kind in ("winner", "loser") else text

    rows = []
    for mid, m in zip(ids, matches):
        if "round" not in m:
            kind = {"phase": "group", "group": m["team1"].split(" ")[1][0]}
        elif m["round"] in ROUNDS:
            kind = {"phase": "knockout", "round": m["round"]}
        else:  # L1 to L3
            kind = {"phase": "lower"}
        rows.append({"id": mid, "slot": m["slot"], "court": m["court"], **kind,
                     **{side: reference(m[side]) for side in ("team1", "team2", "referee")}})
    return rows


def conversions(plan, key):
    """One for every change of a court to this competition, after the last match of the other one."""
    found = []
    for court in sorted({m["court"] for m in plan["matches"]}):
        matches = sorted((m for m in plan["matches"] if m["court"] == court), key=lambda m: m["slot"])
        found += [{"after_slot": before["slot"], "name": f"Umbau auf {COMPETITIONS[key]}feld",
                   "minutes": CONVERSION_MINUTES, "court": court}
                  for before, after in zip(matches, matches[1:])
                  if before["competition"] != key and after["competition"] == key]
    return found


def settings_for(plan, key):
    minutes, points = plan["minutes"], plan["points"]
    single = {"best_of": 1, "points": points["single_set"]}
    phases = {"group": {**single, "minutes": minutes["group"]},
              "lower": {**single, "minutes": minutes["final_round"]},
              "knockout": {**single, "minutes": minutes["final_round"]},
              "finals": {"best_of": 3, "points": points["best_of_3"], "minutes": minutes["long"]}}
    # The semifinal slots are long for both competitions. A slot of the final round in which only
    # the other competition plays would otherwise be as long as the slot before it.
    slots = {slot: minutes["long"] for slot in plan["long_slots"] if slot != plan["slots"]}
    used = {m["slot"] for m in plan["matches"] if m["competition"] == key}
    for slot in range(plan["group_slots"] + 1, plan["slots"]):
        if slot not in used:
            slots.setdefault(slot, minutes["final_round"])
    return {
        "start": plan["start"],
        "courts": sorted({m["court"] for m in plan["matches"] if m["competition"] == key}),
        "phases": phases,
        "slot_minutes": {str(slot): slots[slot] for slot in sorted(slots)},
        "breaks": [{"after_slot": plan["group_slots"], "name": "Pause", "minutes": plan["break"]},
                   *conversions(plan, key)],
    }


def adapt_teams(teams, plan, key):
    """Keep all names, but add or remove teams to match the plan. Returns (teams, removed names)."""
    def name(team):
        return team if isinstance(team, str) else team["name"]

    wanted = team_ids(plan, key)
    names = {name(team) for group in teams.values() for team in group.values()}
    removed = [name(team) for group in teams.values() for tid, team in group.items() if tid not in wanted]
    result = {group: {tid: team for tid, team in teams[group].items() if tid in wanted} for group in ("A", "B")}
    for tid in wanted:
        if tid not in result[tid[0]]:
            number = sum(map(len, result.values())) + 1
            while f"{COMPETITIONS[key]} {number}" in names:
                number += 1
            result[tid[0]][tid] = f"{COMPETITIONS[key]} {number}"
            names.add(result[tid[0]][tid])
    return result, removed


# --- Writing the files, one entry per line so that they are easy to edit ----

def lines(rows, indent="  "):
    return ",\n".join(indent + row for row in rows)


def one_line(value):
    """{"a": 1} -> { "a": 1 }"""
    return f"{{ {json.dumps(value, ensure_ascii=False)[1:-1]} }}" if value else "{}"


def settings_text(settings):
    width = max(map(len, settings["phases"])) + 3
    phases = [f'{json.dumps(name) + ":":<{width}} {one_line(rules)}' for name, rules in settings["phases"].items()]
    return (f'{{\n  "start": {json.dumps(settings["start"])},\n  "courts": {json.dumps(settings["courts"])},\n'
            f'  "phases": {{\n{lines(phases, "    ")}\n  }},\n'
            f'  "slot_minutes": {one_line(settings["slot_minutes"])},\n'
            f'  "breaks": [\n{lines(map(one_line, settings["breaks"]), "    ")}\n  ]\n}}\n')


def files_for(plan, root=ROOT):
    """All files of a plan as {path: text}, and the names of the teams that drop out."""
    files, removed = {}, []
    for key in COMPETITIONS:
        folder = Path(root) / "data" / key
        settings = settings_for(plan, key)
        teams, gone = adapt_teams(read_json(folder / "teams.json", Path(root)), plan, key)
        removed += gone
        rows = [json.dumps(row, ensure_ascii=False) for row in schedule_rows(plan, key)]
        files[folder / "teams.json"] = json.dumps(teams, ensure_ascii=False, indent=2) + "\n"
        files[folder / "schedule.json"] = f"[\n{lines(rows)}\n]\n"
        files[folder / "settings.json"] = settings_text(settings)
        files[folder / "delays.json"] = one_line({f"court{c}": 0 for c in settings["courts"]}) + "\n"
        files[folder / "lots.json"] = json.dumps({"A": [], "B": [], "lower": []}, indent=2) + "\n"
    return files, removed


def write_plan(plan, root=ROOT):
    for path, text in files_for(plan, root)[0].items():
        write_text(path, text)


def current_plan(plans, root=ROOT):
    """Key of the plan in data/, or None if the schedule or the settings were changed by hand."""
    def same(plan):
        return all(read_json(Path(root) / "data" / key / f"{name}.json", Path(root)) == wanted(plan, key)
                   for key in COMPETITIONS
                   for name, wanted in (("schedule", schedule_rows), ("settings", settings_for)))
    return next((key for key, plan in plans.items() if same(plan)), None)


def has_results(root=ROOT):
    return any(read_json(results_path(root, key, phase), Path(root)) for key in COMPETITIONS for phase in PHASES)


# --- Preview ----------------------------------------------------------------

def preview(plans, root=ROOT):
    """Build the pages of every plan without results, from a temporary copy. data/ is not changed."""
    root = Path(root)
    target = root / "dist" / "plaene"
    links = []
    for key, plan in plans.items():
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder)
            shutil.copytree(root / "data", copy / "data")
            shutil.copy(root / "qr.svg", copy)
            for competition in COMPETITIONS:
                for phase in PHASES:
                    write_results(results_path(copy, competition, phase), {})
            write_plan(plan, copy)
            for warning in build(copy):
                print(f"Warnung ({key}): {warning}")
            for page in PAGES:
                write_text(target / key / page, (copy / "dist" / page).read_text(encoding="utf-8"))
        links.append(f'<li class="rounded-xl bg-white px-3 py-2"><b>{describe(key, plan)}</b><br>' + " · ".join(
            f'<a class="underline" href="{key}/{page}.html">{name}</a>'
            for page, name in (("index", "Handy"), ("monitor", "Monitor"), ("druck", "Druck"), ("hilfe", "Hilfe"))) + "</li>")
    css = (CODE / "assets" / "style.css").read_text(encoding="utf-8")
    write_text(target / "index.html",
               '<!DOCTYPE html>\n<html lang="de">\n<head>\n<meta charset="utf-8">\n'
               '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
               f"<title>Alle Spielpläne</title>\n<style>{css}</style>\n</head>\n"
               '<body class="bg-slate-100 text-slate-900"><main class="mx-auto max-w-xl p-3">\n'
               '<h1 class="pb-2 text-2xl font-bold">Alle Spielpläne</h1>\n'
               '<ul class="flex flex-col gap-3">\n' + "\n".join(links) + "\n</ul></main></body>\n</html>\n")
    return target / "index.html"


# --- Menu -------------------------------------------------------------------

def choose(plans):
    if has_results():
        print("Es sind schon Ergebnisse eingetragen, der Spielplan wird deshalb nicht gewechselt.")
        print("Waren das nur Probeergebnisse, zuerst alle Dateien in results/ auf {} zurücksetzen.")
        return 1
    current = current_plan(plans)
    keys = list(plans)
    print("Spielpläne:")
    for number, key in enumerate(keys, 1):
        print(f"  {number}) {describe(key, plans[key])}{'   <- eingestellt' if key == current else ''}")
    if not current:
        print("Der eingestellte Spielplan oder die Einstellungen wurden von Hand geändert.")
    answer = input("Nummer (leer = nichts ändern): ").strip()
    if not answer:
        print("Nichts geändert.")
        return 0
    if answer not in map(str, range(1, len(keys) + 1)):
        print("Diese Nummer gibt es nicht. Nichts geändert.")
        return 1
    key = keys[int(answer) - 1]
    if key == current:
        print("Dieser Spielplan ist schon eingestellt.")
        return 0
    removed = files_for(plans[key])[1]
    if removed:
        print(f"Nicht mehr dabei: {', '.join(removed)}. Soll ein anderes Team wegfallen, hier abbrechen")
        print("und zuerst in teams.json die Namen tauschen.")
    if not current:
        print("Die Änderungen von Hand gehen dabei verloren.")
    if input(f"Wechseln auf {describe(key, plans[key])}? [j/n] ").strip().lower() not in ("j", "ja"):
        print("Nichts geändert.")
        return 0
    write_plan(plans[key])
    for warning in build():
        print(f"Warnung: {warning}")
    print("Gewechselt, die Seiten in dist/ sind neu gebaut. Bitte die Teamnamen in data/men/teams.json "
          "und data/women/teams.json prüfen.")
    print("Veröffentlicht wird beim nächsten Start des Eingabe-Skripts oder dort mit [p].")
    return 0


def main():
    use_utf8()
    try:
        plans = read_plans()
        if sys.argv[1:] == ["vorschau"]:
            print(f"Vorschau gebaut: {preview(plans)}")
            return 0
        if sys.argv[1:] == ["liste"]:
            print(f"Liste gebaut: {write_overview(plans, CODE, ROOT)}")
            return 0
        if sys.argv[1:]:
            print(__doc__)
            return 1
        return choose(plans)
    except DataError as error:
        print("Fehler in den Dateien:")
        for problem in error.problems:
            print(f"  - {problem}")
        return 1
    except (EOFError, KeyboardInterrupt):
        print("\nNichts geändert.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
