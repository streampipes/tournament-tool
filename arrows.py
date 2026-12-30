"""The schedule with arrows, for hilfe.html: who has two duties in a row, and a timeline for every team.

One sheet for the group phase and one for the final round, drawn as SVG for the schedule in use (texts in German).
"""

from html import escape

from catchup import SIDES, Phase
from tournament import clock, split_competition

WIDTH = 1040  # units of the drawing, scaled to the page
SHEET_WIDTH, DRAWING_HEIGHT = 277, 166  # millimetres
KINDS = {(False, False): "b2b", (True, False): "before", (True, True): "row"}  # (referee first, referee after)
COLOURS = {"b2b": "#ea580c", "before": "#7c3aed", "row": "#475569"}
SHORTER = (("Viertelfinale", "VF"), ("Halbfinale", "HF"), ("Kreuzspiel", "KS"), ("Verlierer", "Verl."), ("Spiel um ", ""))


def short(side):
    name = side["short"]
    if not side["id"]:
        for long, abbreviation in SHORTER:
            name = name.replace(long, abbreviation)
    return name


def text(x, y, kind, value, room=None, size=11, cut=True):
    """A text, made smaller and then, if allowed, cut off if it is wider than the room."""
    style = ""
    if room and len(value) * size * .6 > room:
        size = room / len(value) / .6
        if cut and size < 6.5:
            size = 6.5
            value = value[:int(room / size / .6) - 1].rstrip() + "…"
        style = f' style="font-size:{size:.1f}px"'
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{kind}"{style}>{escape(value)}</text>'


def box(x, y, width, height, kind, radius=5):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height}" rx="{radius}" class="{kind}"/>'


class Sheet:
    def __init__(self, competitions, group, moves):
        self.competitions, self.group = competitions, group
        self.phases = {c.key: Phase(c, group) for c in competitions}
        self.matches = [(c, m) for c in competitions for m in c.view if (m["phase"] == "group") == group]
        self.start = {slot: time for c in competitions for slot, time in c.slot_start.items()}
        first, last = (f(m["slot"] for _, m in self.matches) for f in (min, max))
        self.slots = list(range(first, last + 1))
        self.breaks = {b["after_slot"]: b for c in competitions for b in c.breaks if "court" not in b}
        self.conversions = {(b["court"], b["after_slot"] + 1): b for c in competitions for b in c.breaks if "court" in b}
        self.length = {}
        for slot in self.slots:
            rules = [c.rules_for(m)["minutes"] for c, m in self.matches if m["slot"] == slot]
            pause = self.breaks.get(slot, {"minutes": 0})["minutes"]
            self.length[slot] = self.start[slot + 1] - self.start[slot] - pause if slot + 1 in self.start else max(rules)
        ids = {(c.key, m["id"]): m for c, m in self.matches}
        self.moves = [(move, ids[move["key"], move["id"]]) for move in moves if (move["key"], move["id"]) in ids]
        self.arrows, self.ends = [], {}
        for c in competitions:
            self._follow(c)

    def _follow(self, competition):
        """Find everything a team does in two slots in a row, and its last duty."""
        phase = self.phases[competition.key]
        for m in phase.matches:
            for side in SIDES:
                teams = [who.get(m[side], m[side]) for who in phase.outcomes]
                last = [max(duties[team]) == m["slot"] for team, duties in zip(teams, phase.duties)]
                if any(last):
                    self.ends[m["id"], side] = "Ende" if all(last) else "evtl. Ende"
                for n in phase.matches:
                    for other in SIDES if n["slot"] == m["slot"] + 1 else ():
                        same = [team == who.get(n[other], n[other]) for team, who in zip(teams, phase.outcomes)]
                        kind = KINDS.get((side == "referee", other == "referee"))
                        if kind and any(same):
                            self.arrows.append(((m["id"], side), (n["id"], other), kind, all(same)))

    def schedule(self):
        courts = sorted({m["court"] for _, m in self.matches})
        left, gap = 60, 8
        width = (WIDTH - 4 - left - gap * (len(courts) - 1)) / len(courts)
        column = {court: left + i * (width + gap) for i, court in enumerate(courts)}
        top, pitch, height, inset = (26, 46, 28, 5) if self.group else (56, 53, 42, 18)
        row = {slot: top + i * pitch for i, slot in enumerate(self.slots)}
        chip = (width - 34) / 3
        offset = {"team1": 9, "team2": 19 + chip, "referee": 26 + 2 * chip}
        marks, places, out = {}, {}, []
        for a, b, kind, _ in self.arrows:
            for end in (a, b):
                if marks.get(end) != "b2b":
                    marks[end] = kind
        for court in courts:
            groups = sorted({(c.name, m["title"]) for c, m in self.matches if m["court"] == court})
            title = ""
            if self.group and len({name for name, _ in groups}) == 1:  # "Herren Gruppe A und B"
                title = f" · {groups[0][0]} {groups[0][1]}" + "".join(f" und {t.split(' ')[-1]}" for _, t in groups[1:])
            out.append(text(column[court] + width / 2, 17, "h", f"Feld {court}{title}"))
        pause = self.breaks.get(self.slots[0] - 1)
        if not self.group and pause:
            out += [box(left, 26, WIDTH - 4 - left, 18, "lunch"),
                    text((left + WIDTH - 4) / 2, 39, "f", f'{pause["name"]} ({pause["minutes"]} min)'),
                    text(28, 39, "h", clock(self.start[self.slots[0]] - pause["minutes"]))]
        by_place = {(m["court"], m["slot"]): (c, m) for c, m in self.matches}
        for slot in self.slots:
            y = row[slot]
            out.append(text(28, y + height / 2 + 4, "h", clock(self.start[slot])))
            for court in courts:
                x = column[court]
                if (court, slot) not in by_place:
                    out += self._empty(court, slot, x, y, width, height)
                    continue
                competition, m = by_place[court, slot]
                out.append(box(x, y, width, height, competition.key))
                if not self.group:
                    out += [text(x + width - 8, y + 13, "t", f'{competition.name}: {m["title"]}'),
                            text(x + 9, y + 13, "no", m["id"])]
                for side in SIDES:
                    end, cx, referee = (m["id"], side), x + offset[side], side == "referee"
                    places[end] = cx + chip / 2, y + inset
                    out += [box(cx, y + inset, chip, 18, f'chip {"refe" if referee else ""} {marks.get(end, "")}', 4),
                            text(cx + chip / 2, y + inset + 13, "r" if referee else "c",
                                 ("S: " if referee else "") + short(m[side]), chip - 4, 10 if referee else 11)]
                out.append(text(x + offset["team1"] + chip + 5, y + inset + 13, "c", "–"))
        for a, b, kind, sure in self.arrows:
            (x1, y1), (x2, y2) = places[a], places[b]
            y1, bend = y1 + 18, (y2 - y1 - 18) * .6
            out.append(f'<path d="M{x1:.1f} {y1}C{x1:.1f} {y1 + bend:.1f} {x2:.1f} {y2 - bend:.1f} {x2:.1f} {y2 - 7}" '
                       f'class="a {kind}" marker-end="url(#arrow-{kind})"/>')
            if not sure:
                out.append(text((x1 + x2) / 2 + 4, (y1 + y2) / 2 - 3, "ev", "evtl."))
        for end, label in self.ends.items() if not self.group else ():
            (x, y), size = places[end], 30 if label == "Ende" else 52
            out += [box(x - size / 2, y + 15, size, 10, "end"), text(x, y + 22.6, "e", label)]
        for move, m in self.moves:
            x, y = column[m["court"]], row[m["slot"]]
            label = f'bei Verspätung → Feld {move["to"]}'
            # In the final round the number is in the box already, and "Ende" may be below the teams.
            label, tx, ty, size = (f'{m["id"]}: {label}', x + 6, y + height - 3, 152) if self.group else (label, x + 34, y + 4, 122)
            out += [box(x, y, width, height, "moved"), box(tx, ty, size, 11, "tag"), text(tx + size / 2, ty + 8.4, "e", label)]
        return f'<svg viewBox="0 0 {WIDTH} {row[self.slots[-1]] + height + 10}">{"".join(out)}</svg>'

    def _empty(self, court, slot, x, y, width, height):
        moves = [(move, m) for move, m in self.moves if (move["to"], m["slot"]) == (court, slot)]
        middle, centre = x + width / 2, y + height / 2
        if moves:
            first = ", ".join(f'{m["id"]} von Feld {m["court"]}' for _, m in moves)
            if len(moves) > 1:
                second = "Schiedsgericht: siehe „Was tun bei Verspätung?“"
            else:
                (move, m), = moves
                second = f'S: {short(move["referee"])}' + (f' statt {short(m["referee"])}' if move["changed"] else "")
                second += ", falls noch aufgebaut" if move["closed"] else ""
            return [box(x, y, width, height, "free target"),
                    text(middle, centre - 2, "m", f"bei Verspätung: {first}", width - 8, 10),
                    text(middle, centre + 10, "m2", second, width - 8, 10)]
        change = self.conversions.get((court, slot))
        label = f'{change["name"]} ({change["minutes"]} min)' if change else "frei"
        return [box(x, y, width, height, "free"), text(middle, centre + 4, "f", label)]

    def _rows(self, competition):
        """[(name, reference)]: one line of the timeline each."""
        phase = self.phases[competition.key]
        if self.group:
            teams = sorted({team for duties in phase.duties for team in duties if not split_competition(team)[0]})
            return [(short(competition.side(team)), team) for team in teams]
        rounds = {m["round"]: m["id"] for m in phase.matches if m.get("round")}
        rows = ["rank A1", "rank B1"]
        for kind, instead in (("QF", ("rank A2", "rank B2")), ("X", ("rank A4", "rank B4", "rank B5"))):
            if f"{kind}1" in rounds:
                rows += [f"{end} {rounds[kind + number]}" for end in ("winner", "loser") for number in "12"]
            else:
                rows += instead
        return [(short({"id": None, "short": competition.label(r)}), r) for r in rows]

    def _gaps(self, duties):
        slots = sorted(duties)
        before = slots if self.group else [self.slots[0] - 1] + slots
        return [(a + 1, b - 1) for a, b in zip(before, before[1:]) if b - a > 1]

    def _minutes(self, gap):
        return sum(self.length[slot] for slot in range(gap[0], gap[1] + 1))

    def timeline(self):
        out, most, left = [], 0, 84
        width = (512 - left) / len(self.slots)
        first, last = self.slots[0], self.slots[-1]
        for i, c in enumerate(self.competitions):
            origin, phase, rows = i * 528, self.phases[c.key], self._rows(c)
            most = max(most, len(rows))
            at = {slot: origin + left + j * width for j, slot in enumerate(self.slots)}
            out.append(text(origin, 12, "th", c.name))
            out += [text(at[slot] + width / 2, 29, "h", clock(self.start[slot]), width - 1, 12, cut=False) for slot in self.slots]
            for j, (name, reference) in enumerate(rows):
                y = 36.5 + 27 * j

                def bar(a, b, kind, style, label):
                    return [box(at[a] + 1.5, y, (b - a + 1) * width - 3, 23, kind, 3),
                            text((at[a] + at[b] + width) / 2, y + 15.5, style, label,
                                 (b - a + 1) * width - 4, 9.5, cut=False)]

                out.append(text(origin, y + 15.5, "tn", name, left - 4, 11.5))
                # In the final round the duties depend on results: show the course with the longest break.
                courses = [duties.get(who.get(reference, reference), {})
                           for who, duties in zip(phase.outcomes, phase.duties)]
                duties = max(courses, key=lambda d: (max(map(self._minutes, self._gaps(d)), default=0),
                                                    sum(map(self._minutes, self._gaps(d)))))
                if not duties:
                    continue
                if self.group and min(duties) > first:
                    out += bar(first, min(duties) - 1, "done", "dt", "frei")
                if max(duties) < last:
                    out += bar(max(duties) + 1, last, "done", "dt", "fertig")
                for gap in self._gaps(duties):
                    minutes = self._minutes(gap)
                    level = 1 if minutes <= 45 else 2 if minutes < 95 else 3
                    out += bar(*gap, f"gap{level}", "gt2" if level == 1 else "gt", f"{minutes} min")
                previous = None
                for slot in sorted(duties):
                    court, plays = duties[slot]
                    change = " chg" if previous not in (None, court) else ""
                    out += bar(slot, slot, (f"tp {c.key}" if plays else "tr") + change, "pt" if plays else "rt",
                               f'{"Spiel" if plays else "Schiri"} {court}')
                    previous = court
        return f'<svg viewBox="0 0 {WIDTH} {36.5 + 27 * most}" class="tl">{"".join(out)}</svg>'

    def legend(self):
        def line(kind, label):
            return (f'<span><svg viewBox="0 0 34 12"><path d="M1 6H25" class="a {kind}" '
                    f'marker-end="url(#arrow-{kind})"/></svg>{label}</span>')

        used = {kind for _, _, kind, _ in self.arrows}
        parts = ["<span>S = Schiedsgericht</span>",
                 line("b2b", "zwei Spiele direkt hintereinander" + ("" if "b2b" in used else " (kommt hier nicht vor)"))]
        if "before" in used:
            parts.append(line("before", "Schiedsgericht direkt vor eigenem Spiel"))
        if "row" in used:
            parts.append(line("row", "zweimal hintereinander Schiedsgericht"))
        if self.moves:
            parts.append('<span><i class="k movek">M01</i>lässt sich bei Verspätung verlegen</span>')
        if not self.group:
            names = ["VF = Viertelfinale"] * any(m["round"] == "QF1" for _, m in self.matches) + ["HF = Halbfinale"]
            names += ["KS = Kreuzspiel"] * any(m["round"] == "X1" for _, m in self.matches)
            parts += ["<span>evtl. = hängt von Ergebnissen ab</span>", "<span>Ende = letzter Einsatz</span>",
                      f'<span>{", ".join(names)}</span>']
        course = "" if self.group else " Gezeigt wird der Verlauf mit der längsten Pause."
        return (f'<p class="l">{" ".join(parts)}</p><p class="l"><b>Zeitleiste:</b> eine Zeile pro Team, die Zahl ist das Feld. '
                '<i class="k chgk">Spiel 2</i> dicker Rand = Feldwechsel. <i class="k gapk">50 min</i> '
                f"Pause ohne Spiel und ohne Schiedsgericht, je länger, desto dunkler.{course}</p>")

    def html(self):
        drawings = self.schedule(), self.timeline()
        units = sum(float(d.split('viewBox="0 0 1040 ')[1].split('"')[0]) for d in drawings)
        width = min(SHEET_WIDTH, WIDTH * DRAWING_HEIGHT / units)
        return (f'<h1>{"Gruppenphase" if self.group else "Finalrunde"} mit Pfeilen</h1>{self.legend()}'
                f'<div class="drawing" style="width:{width:.0f}mm">{"".join(drawings)}</div>')


def arrow_sheets(competitions, moves):
    """HTML of the two sheets. moves: the matches that can go to another court, from catchup.delay_help."""
    markers = "".join(f'<marker id="arrow-{kind}" viewBox="0 0 10 10" refX="2" refY="5" markerWidth="5" markerHeight="5" '
                      f'orient="auto"><path d="M0 0L10 5L0 10z" fill="{colour}"/></marker>'
                      for kind, colour in COLOURS.items())
    sheets = [Sheet(competitions, group, moves).html() for group in (True, False)]
    return [f'<svg class="markers"><defs>{markers}</defs></svg>{sheets[0]}', sheets[1]]
