"""Play a tournament with made-up results in a separate copy of the tournament.

    python tests/simulate.py FOLDER [MATCHES [PLAN]]

FOLDER must not exist yet. MATCHES limits the number of matches per
competition (default: all). PLAN is a schedule from varianten/spielplaene.json,
like 10-herren-10-damen (default: the one in data/). Nothing in the real project is changed.
"""

import random
import shutil
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))

from build import ROOT, build, use_utf8  # noqa: E402
from plan import read_plans, write_plan  # noqa: E402
from tournament import COMPETITIONS, is_decided, load, read_json, results_path, write_results  # noqa: E402


def copy_project(folder, empty_results=True):
    """The tournament with the code in tool/, as in a real tournament repository."""
    shutil.copytree(ROOT, folder, ignore=shutil.ignore_patterns(".git", ".gitmodules", "dist", "tool"))
    shutil.copytree(CODE, folder / "tool", ignore=shutil.ignore_patterns(".git", "template", "__pycache__"))
    if empty_results:
        for key in COMPETITIONS:
            for phase in ("group", "lower", "knockout"):
                write_results(results_path(folder, key, phase), {})


def use_sample_data(folder):
    """Replace data/ with fixed sample data, so that tests do not depend on the real schedule."""
    shutil.rmtree(folder / "data")
    shutil.copytree(CODE / "tests" / "sample" / "data", folder / "data")


def random_sets(rng, best_of, target):
    sets = []
    while not is_decided(sets, best_of):
        low = rng.randrange(0, target + 3)
        high = target if low <= target - 2 else low + 2
        sets.append([high, low] if rng.random() < 0.5 else [low, high])
    return sets


def play(folder, key, matches, seed=1):
    """Enter results in schedule order, reloading after each one as the real tools do."""
    rng = random.Random(f"{key}{seed}")
    for _ in range(matches):
        competition = load(folder, key)
        match = next((m for m in competition.view if not m["played"]), None)
        if match is None:
            break
        teams = [match["team1"]["id"], match["team2"]["id"]]
        assert None not in teams, f"{match['id']}: teams are not known in schedule order"
        rules = competition.rules_for(match)
        path = results_path(folder, key, match["phase"])
        results = read_json(path, folder)
        results[match["id"]] = {"sets": random_sets(rng, rules["best_of"], rules["points"]),
                                **competition.record(match["id"])}
        write_results(path, results)
    return load(folder, key)


def main():
    use_utf8()
    plans = read_plans()
    if len(sys.argv) not in (2, 3, 4) or len(sys.argv) == 4 and sys.argv[3] not in plans:
        sys.exit(f"{__doc__}\nPLAN: {', '.join(plans)}")
    folder = Path(sys.argv[1]).resolve()
    matches = int(sys.argv[2]) if len(sys.argv) > 2 else 99
    copy_project(folder)
    if len(sys.argv) == 4:
        write_plan(plans[sys.argv[3]], folder)
    for key in COMPETITIONS:
        competition = play(folder, key, matches)
        print(f"{competition.name}: " + ", ".join(
            f"{r['place']}. {r['name'] or 'offen'}" for r in competition.ranking))
    for warning in build(folder):
        print(f"Warnung: {warning}")
    print(f"Seiten: {folder / 'dist'}")


if __name__ == "__main__":
    main()
