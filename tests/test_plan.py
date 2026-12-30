"""Every schedule in varianten/spielplaene.json must work in the tool."""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from itertools import combinations
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "tests"))

from arrows import Sheet, arrow_sheets  # noqa: E402
from build import ROOT  # noqa: E402
from catchup import LATE, Phase, delay_help  # noqa: E402
from overview import overview  # noqa: E402
from plan import current_plan, preview, read_plans, write_plan  # noqa: E402
from simulate import copy_project, play  # noqa: E402
from tournament import COMPETITIONS, load, load_all, results_path  # noqa: E402

PLANS = read_plans()
FINALS = {"9-herren-9-damen": "18:00", "10-herren-9-damen": "18:00", "9-herren-10-damen": "18:00",
          "10-herren-10-damen": "18:00", "8-herren-9-damen": "18:00", "9-herren-8-damen": "18:00",
          "8-herren-8-damen": "17:10", "8-herren-10-damen": "18:00", "10-herren-8-damen": "18:00",
          "ersatz-10-herren-9-damen": "17:45",
          "ersatz-9-herren-10-damen": "17:45", "ersatz-10-herren-10-damen": "18:00"}


class Plans(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "copy"
        copy_project(self.root)
        for key in COMPETITIONS:  # placeholder names, so the tests don't depend on the real ones
            shutil.copy(CODE / "template/data" / key / "teams.json", self.root / "data" / key)

    def each(self):
        self.assertEqual(set(PLANS), set(FINALS))
        for key, plan in PLANS.items():
            with self.subTest(key):
                write_plan(plan, self.root)
                yield key, plan

    def test_matches_and_times(self):
        for key, plan in self.each():
            competitions = load_all(self.root)
            self.assertEqual(current_plan(PLANS, self.root), key)
            slots = {}
            for c in competitions:
                self.assertEqual(c.warnings, [])
                size = int(re.search(rf"(\d+)-{c.name.lower()}", key)[1])
                self.assertEqual((len(c.team_names), len(c.ranking)), (size, size))
                self.assertEqual(c.by_id[f"{c.key[0].upper()}{len(c.view)}"]["slot"], plan["slots"])
                self.assertEqual(next(m for m in c.view if m["round"] == "F")["time"], FINALS[key])
                for group, teams in c.groups.items():
                    played = sorted(tuple(sorted((m["team1"]["id"], m["team2"]["id"])))
                                    for m in c.view if m["title"] == f"Gruppe {group}")
                    self.assertEqual(played, sorted(combinations(sorted(teams), 2)))
                for m in c.view:
                    long = m["round"] in ("SF1", "SF2", "P3", "F")
                    # Most backups have shorter sets, because their slots are shorter.
                    single = 15 if key in ("ersatz-10-herren-9-damen", "ersatz-10-herren-10-damen") else 20
                    self.assertEqual((m["best_of"], m["points"]), (3, 15) if long else (1, single), m["id"])
                for m in c.view:  # both competitions share the slots
                    self.assertEqual(slots.setdefault(m["slot"], m["planned"]), m["planned"], m["id"])

    def test_random_tournaments_finish(self):
        for _, _ in self.each():
            for key in ("men", "women"):
                for seed in range(3):
                    c = play(self.root, key, 99, seed)
                    if not c.warnings:  # a rare unresolved tie is reported instead
                        self.assertEqual(c.stage, "finished")
                        self.assertEqual(sorted(r["id"] for r in c.ranking), sorted(c.team_names))
                    for phase in ("group", "lower", "knockout"):
                        results_path(self.root, key, phase).write_text("{}")

    def test_matches_that_can_move_when_a_court_is_late(self):
        found = {}
        for key, _ in self.each():
            competitions = load_all(self.root)
            help_sheet = delay_help(competitions)
            found[key] = [(m["id"], m["from"], m["to"]) for m in help_sheet["moves"]]
            self.assertEqual([c["court"] for c in help_sheet["courts"]],
                             sorted({court for c in competitions for court in c.courts}))
            for move in help_sheet["moves"]:
                path = self.root / "data" / move["key"] / "schedule.json"
                before = path.read_text(encoding="utf-8")
                rows = json.loads(before)
                row = next(r for r in rows if r["id"] == move["id"])
                row.update(court=move["to"], referee=move["reference"])
                path.write_text(json.dumps(rows), encoding="utf-8")
                # Everything is played up to the slot before, so that the delay starts with this match.
                delays = {}
                for name in ("men", "women"):
                    delays[name] = self.root / "data" / name / "delays.json"
                    courts = json.loads(delays[name].read_text())
                    delays[name].write_text(json.dumps({c: LATE * (c == f"court{move['from']}") for c in courts}))
                for c in load_all(self.root):
                    slots = {m["id"]: m["slot"] for m in c.view}
                    near = [w for w in c.warnings if any(
                        slots.get(mid) in (row["slot"], row["slot"] + 1) for mid in re.findall(r"[MW]\d\d", w)
                    ) and move["id"] in w]
                    self.assertEqual(near, [], move)
                    self.assertFalse(any("mehrfach" in w or "sind beide" in w for w in c.warnings), c.warnings)
                path.write_text(before, encoding="utf-8")
                for name in delays:
                    delays[name].write_text(json.dumps({c: 0 for c in json.loads(delays[name].read_text())}))
        self.assertEqual(found["9-herren-9-damen"],
                         [("M05", 1, 2), ("M08", 2, 1), ("W09", 2, 3), ("W14", 3, 2)])

    def test_schedule_with_arrows(self):
        for key, _ in self.each():
            competitions = load_all(self.root)
            moves = delay_help(competitions)["moves"]
            group = Sheet(competitions, True, moves)
            expected = set()
            for c in competitions:
                matches = [m for m in c.view if m["phase"] == "group"]
                for m, n in ((m, n) for m in matches for n in matches if n["slot"] == m["slot"] + 1):
                    for a in ("team1", "team2", "referee"):
                        for b in ("team1", "team2", "referee"):
                            if m[a]["id"] == n[b]["id"] and (a == "referee" or b != "referee"):
                                expected.add(((m["id"], a), (n["id"], b)))
            self.assertEqual({(a, b) for a, b, _, _ in group.arrows}, expected)
            sheets = "".join(arrow_sheets(competitions, moves))
            self.assertNotIn("…", sheets)
            for move in moves:
                self.assertIn(f'bei Verspätung → Feld {move["to"]}', sheets)
                self.assertIn(f'{move["id"]} von Feld {move["from"]}', sheets)

    def test_rounds_are_numbered_in_playing_order(self):
        def check(name):
            for c in load_all(self.root):
                order = sorted((m for m in c.view if m["round"]), key=lambda m: (m["slot"], m["court"]))
                for kind in ("QF", "SF", "X"):
                    rounds = [m["round"] for m in order if m["round"].startswith(kind)]
                    self.assertEqual(rounds, sorted(rounds), (name, c.key))
                lower = [row["name"] for row in c.tables["lower"]["rows"]] if "lower" in c.tables else []
                self.assertIn(lower, ([], ["4. Gruppe A", "4. Gruppe B", "5. Gruppe B"]))
                by_id = {m["id"]: m["round"] for m in order}
                for m in order:
                    before = [by_id[mid] for mid in m["follows"]]
                    self.assertEqual(before, sorted(before), (name, c.key, m["id"]))
                    if m["round"].startswith("SF"):  # the bracket needs the quarterfinal, except with 8 teams
                        self.assertEqual(len(before), 0 if len(c.team_names) == 8 else 1)

        for key, _ in self.each():
            check(key)
        for name in ("men", "women"):  # the schedule in use
            for file in ("schedule", "settings", "teams", "delays"):
                shutil.copy(ROOT / "data" / name / f"{file}.json", self.root / "data" / name)
        check("data")

    def test_the_printed_list_is_up_to_date(self):
        page = overview(PLANS, ROOT)
        self.assertEqual((CODE / "varianten" / "spielplaene.html").read_text(encoding="utf-8"), page)
        self.assertEqual(page.count("<section"), len(PLANS) + 1)
        self.assertEqual(page.count('<div class="more">'), sum(len(p["matches"]) for p in PLANS.values()))

    def test_places_7_to_10(self):
        write_plan(PLANS["10-herren-10-damen"], self.root)
        rows = json.loads((self.root / "data/men/schedule.json").read_text())
        group = {r["id"]: {"sets": [[20, 10]]} for r in rows if r["phase"] == "group"}
        results_path(self.root, "men", "group").write_text(json.dumps(group))
        c = load(self.root, "men")
        by_round = {m["round"]: m for m in c.view if m["round"]}
        pair = lambda name: {by_round[name]["team1"]["id"], by_round[name]["team2"]["id"]}
        self.assertEqual((pair("X1"), pair("X2")), ({"A4", "B5"}, {"B4", "A5"}))
        self.assertEqual(by_round["P7"]["team1"]["name"], "Sieger Kreuzspiel 1")
        won = {m["id"]: {"sets": [[15, 5]] * 2 if m["best_of"] == 3 else [[20, 10]]} for m in by_round.values()}
        results_path(self.root, "men", "knockout").write_text(json.dumps(won))
        c = load(self.root, "men")
        self.assertEqual([r["place"] for r in c.ranking], list(range(1, 11)))
        self.assertEqual([r["id"] for r in c.ranking[6:]], ["A4", "B4", "B5", "A5"])

    def test_8_teams_play_without_quarterfinals(self):
        write_plan(PLANS["8-herren-8-damen"], self.root)
        for key in ("men", "women"):
            rows = json.loads((self.root / f"data/{key}/schedule.json").read_text())
            group = {r["id"]: {"sets": [[20, 10]]} for r in rows if r["phase"] == "group"}
            results_path(self.root, key, "group").write_text(json.dumps(group))
            c = load(self.root, key)
            place = {f"{g}{row['place']}": row["id"] for g in "AB" for row in c.tables[g]["rows"]}
            by_round = {m["round"]: m for m in c.view if m["round"]}
            self.assertEqual(sorted(by_round), ["F", "P3", "P5", "P7", "SF1", "SF2", "X1", "X2"])
            pairs = lambda *names: {frozenset(by_round[n][s]["id"] for s in ("team1", "team2")) for n in names}
            seeds = lambda *names: {frozenset(place[p] for p in pair) for pair in names}
            self.assertEqual(pairs("SF1", "SF2"), seeds(("A1", "B2"), ("B1", "A2")))
            self.assertEqual(pairs("X1", "X2"), seeds(("A3", "B4"), ("B3", "A4")))
            won = {m["id"]: {"sets": [[15, 5]] * 2 if m["best_of"] == 3 else [[20, 10]]} for m in by_round.values()}
            results_path(self.root, key, "knockout").write_text(json.dumps(won))
            c = load(self.root, key)
            first = {n: (m["team1"]["id"], m["team2"]["id"]) for n, m in by_round.items()}
            expected = [first[name][side] for names in (("SF1", "SF2"), ("X1", "X2")) for side in (0, 1) for name in names]
            self.assertEqual([(r["place"], r["id"]) for r in c.ranking], list(enumerate(expected, 1)))

    def test_no_team_changes_the_court_without_a_free_slot(self):
        for _, _ in self.each():
            for c in load_all(self.root):
                for group in (True, False):
                    for duties in Phase(c, group).duties:  # every possible course of the final round
                        for team, slots in duties.items():
                            for slot, (court, _) in slots.items():
                                self.assertEqual(slots.get(slot + 1, (court,))[0], court, (c.key, team, slot))

    def test_final_round_duties_in_every_possible_course(self):
        for _, _ in self.each():
            for c in load_all(self.root):
                phase = Phase(c, False)
                for who in phase.outcomes:
                    jobs, referees = Counter(), Counter()
                    for m in phase.matches:
                        for side in ("team1", "team2", "referee"):
                            team = who.get(m[side], m[side])
                            jobs[team, m["slot"]] += 1
                            referees[team] += side == "referee"
                    self.assertEqual([job for job, number in jobs.items() if number > 1], [], c.key)
                    self.assertLessEqual(max(referees.values()), 2, c.key)

    def test_ties_and_forfeits_with_8_teams(self):
        write_plan(PLANS["8-herren-8-damen"], self.root)
        rows = json.loads((self.root / "data/men/schedule.json").read_text())
        # A1, A2 and A3 beat each other in a circle, A4 never shows up. In group B the lower number wins.
        circle = {("A1", "A2"), ("A2", "A3"), ("A3", "A1")}
        group = {}
        for r in rows:
            if r["phase"] != "group":
                continue
            pair = tuple(r[side].removeprefix("team ") for side in ("team1", "team2"))
            if "A4" in pair:
                group[r["id"]] = {"forfeit": True, "winner": 2 if pair[0] == "A4" else 1}
            else:
                first = pair in circle if pair[0][0] == "A" else pair[0] < pair[1]
                group[r["id"]] = {"sets": [[20, 10] if first else [10, 20]]}
        results_path(self.root, "men", "group").write_text(json.dumps(group))
        c = load(self.root, "men")
        self.assertTrue(any("Gleichstand" in w for w in c.warnings), c.warnings)
        pairs = lambda: {m["round"]: {m["team1"]["id"], m["team2"]["id"]} for m in c.view if m["round"]}
        self.assertIn(None, pairs()["SF1"] | pairs()["SF2"])
        self.assertTrue(any(pair == {"B3", "A4"} for pair in pairs().values()))
        names = json.loads((self.root / "data/men/teams.json").read_text())["A"]
        lots = {"A": [names[t] for t in ("A3", "A1", "A2")], "B": [], "lower": []}
        (self.root / "data/men/lots.json").write_text(json.dumps(lots))
        c = load(self.root, "men")
        self.assertEqual(c.warnings, [])
        found = {frozenset(pairs()[name]) for name in ("SF1", "SF2", "X1", "X2")}
        self.assertEqual(found, {frozenset(p) for p in (("A3", "B2"), ("B1", "A1"), ("A2", "B4"), ("B3", "A4"))})

    @unittest.skipUnless(shutil.which("osascript"), "needs the JavaScript engine of macOS")
    def test_bracket_on_the_pages(self):
        common = (CODE / "templates" / "common.js").read_text(encoding="utf-8")
        for key, size, quarterfinals, places in (("8-herren-8-damen", 8, False, (5, 7)),
                                                 ("9-herren-9-damen", 9, True, None),
                                                 ("10-herren-10-damen", 10, True, (7, 9))):
            write_plan(PLANS[key], self.root)
            data = json.dumps(load(self.root, "men").to_page())
            script = self.root / "bracket.js"
            script.write_text(f"{common}\nconst c = {data};\n"
                              "function run() { return bracket(c) + '|' + (hasCrosses(c) ? crosses(c) : ''); }",
                              encoding="utf-8")
            done = subprocess.run(["osascript", "-l", "JavaScript", str(script)], capture_output=True,
                                  text=True, encoding="utf-8", timeout=30)
            self.assertEqual((done.returncode, done.stderr), (0, ""))
            tree, crosses = done.stdout.split("|")
            self.assertEqual("Viertelfinale" in tree, quarterfinals, size)
            self.assertEqual(tree.count("bracket-name"), 10 if quarterfinals else 6, size)
            self.assertEqual(re.findall(r"Spiel um Platz (\d+)", crosses), [str(p) for p in places or ()], size)
            self.assertEqual(crosses.count("bracket-name"), 8 if places else 0, size)

    def test_new_teams_are_numbered_in_order(self):
        path = self.root / "data/men/teams.json"
        write_plan(PLANS["8-herren-8-damen"], self.root)
        path.write_text(json.dumps({g: {f"{g}{i}": f"Herren {i + 4 * (g == 'B')}" for i in range(1, 5)} for g in "AB"}))
        write_plan(PLANS["10-herren-10-damen"], self.root)
        teams = json.loads(path.read_text())
        self.assertEqual((teams["A"]["A5"], teams["B"]["B5"]), ("Herren 9", "Herren 10"))

    def test_a_missing_team_is_swapped_out_first(self):
        path = self.root / "data/men/teams.json"
        write_plan(PLANS["9-herren-9-damen"], self.root)
        teams = json.loads(path.read_text())
        teams["A"]["A3"], teams["B"]["B5"] = "Bleibt", "Fehlt"  # already swapped, as the README says
        path.write_text(json.dumps(teams))
        self.assertIn("Nicht mehr dabei: Fehlt.", self.run_menu("5", "j"))
        self.assertEqual(current_plan(PLANS, self.root), "8-herren-9-damen")
        after = json.loads(path.read_text())
        self.assertEqual(after["A"]["A3"], "Bleibt")
        self.assertNotIn("Fehlt", [*after["A"].values(), *after["B"].values()])

    def test_team_names_survive_a_change(self):
        path = self.root / "data/men/teams.json"
        write_plan(PLANS["9-herren-9-damen"], self.root)
        teams = json.loads(path.read_text())
        teams["A"]["A1"] = {"name": "Ein langer Name", "short": "Kurz"}
        teams["B"]["B5"] = "Herren 10"  # the name for a new team is taken
        path.write_text(json.dumps(teams))
        write_plan(PLANS["10-herren-9-damen"], self.root)
        more = json.loads(path.read_text())
        self.assertEqual(more["A"].pop("A5"), "Herren 11")
        self.assertEqual(more, teams)
        write_plan(PLANS["9-herren-9-damen"], self.root)
        self.assertEqual(json.loads(path.read_text()), teams)
        write_plan(PLANS["8-herren-9-damen"], self.root)
        self.assertEqual(teams["B"].pop("B5"), "Herren 10")
        self.assertEqual(json.loads(path.read_text()), teams)

    def test_preview_changes_nothing(self):
        before = {p: p.read_bytes() for p in (self.root / "data").rglob("*.json")}
        index = preview(PLANS, self.root).read_text(encoding="utf-8")
        for key in PLANS:
            for page in ("index", "monitor", "druck", "hilfe"):
                self.assertIn(f"{key}/{page}.html", index)
                self.assertTrue((self.root / "dist/plaene" / key / f"{page}.html").exists())
        self.assertEqual({p: p.read_bytes() for p in (self.root / "data").rglob("*.json")}, before)

    def run_menu(self, *answers):
        """Run the real script in the copy."""
        done = subprocess.run([sys.executable, "tool/plan.py"], cwd=self.root, input="\n".join(answers) + "\n",
                              capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(done.stderr, "")
        return done.stdout

    def test_menu(self):
        write_plan(PLANS["9-herren-9-damen"], self.root)
        self.assertIn("schon eingestellt", self.run_menu("1"))
        self.assertIn("Nichts geändert", self.run_menu("4", "n"))
        self.assertEqual(current_plan(PLANS, self.root), "9-herren-9-damen")
        self.assertIn("Gewechselt", self.run_menu("4", "j"))
        self.assertEqual(current_plan(PLANS, self.root), "10-herren-10-damen")
        self.assertTrue((self.root / "dist/index.html").exists())
        self.assertIn("Nicht mehr dabei: Herren 10, Damen 10", self.run_menu("1", "n"))
        results_path(self.root, "women", "group").write_text('{"W01": {"sets": [[20, 10]]}}')
        self.assertIn("schon Ergebnisse", self.run_menu("1", "j"))
        self.assertEqual(current_plan(PLANS, self.root), "10-herren-10-damen")


if __name__ == "__main__":
    unittest.main()
