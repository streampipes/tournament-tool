"""Build the pages in dist/ from data/ and results/.

Used by the GitHub Action and, on the laptop, by input.py after every save.
"""

import json
import sys
import time
from datetime import date
from pathlib import Path

from arrows import arrow_sheets
from catchup import delay_help
from tournament import DataError, load_all, read_json, write_text

CODE = Path(__file__).resolve().parent
# The tournament: the folder around this one if this is its submodule tool/, otherwise the empty example.
ROOT = CODE.parent if (CODE.parent / "data" / "site.json").exists() else CODE / "template"
PAGES = ("monitor.html", "index.html", "druck.html", "hilfe.html")


def build(root=ROOT):
    """Write all pages and return the warnings. Raises DataError before writing anything."""
    root = Path(root)
    site = read_json(root / "data" / "site.json", root)
    if not isinstance(site, dict) or not isinstance(site.get("title"), str):
        raise DataError('data/site.json: "title" muss ein Text sein.')
    notes = site.get("court_notes", {})
    if not isinstance(notes, dict) or not all(
            key.isdigit() and isinstance(note, str) for key, note in notes.items()):
        raise DataError('data/site.json: "court_notes" muss so aussehen: {"4": "andere Halle"}.')
    try:
        day = site.get("date") and date.fromisoformat(site["date"]).isoformat()
    except (TypeError, ValueError):
        raise DataError('data/site.json: "date" muss so aussehen: "2027-06-19".')
    competitions = load_all(root)
    page = {
        "title": site["title"], "date": day, "court_notes": notes, "updated": int(time.time() * 1000),
        "competitions": [c.to_page() for c in competitions],
    }
    late = delay_help(competitions)
    with_help = {**page, "delay_help": late, "arrows": arrow_sheets(competitions, late["moves"])}
    # "<" is escaped so that no team name can end the script block.
    data, help_data = (json.dumps(p, ensure_ascii=False).replace("<", "\\u003c") for p in (page, with_help))
    css = (CODE / "assets" / "style.css").read_text(encoding="utf-8")
    common = (CODE / "templates" / "common.js").read_text(encoding="utf-8")
    qr = (root / "qr.svg").read_text(encoding="utf-8")
    for name in PAGES:
        html = (CODE / "templates" / name).read_text(encoding="utf-8")
        for marker, value in (("/*CSS*/", css), ("/*COMMON*/", common), ("<!--QR-->", qr),
                              ("/*DATA*/", help_data if name == "hilfe.html" else data)):
            html = html.replace(marker, value)
        write_text(root / "dist" / name, html)
    return [warning for c in competitions for warning in c.warnings]


def use_utf8():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")


def main():
    use_utf8()
    try:
        warnings = build()
    except DataError as error:
        print("Fehler in den Dateien, die Seiten wurden nicht neu gebaut:")
        for problem in error.problems:
            print(f"  - {problem}")
        return 1
    for warning in warnings:
        print(f"Warnung: {warning}")
    print("Seiten gebaut: " + ", ".join(f"dist/{name}" for name in PAGES))
    return 0


if __name__ == "__main__":
    sys.exit(main())
