"""What helps against a delay: free time per court, and matches that can move to a free court.

Worked out from the schedule for the help sheet in hilfe.html, so it fits every schedule.
"""

from itertools import product

from tournament import clock, conversion_minutes, court_schedule, split_competition

LATE = 25  # minutes a court is assumed to be late when looking for matches to move
SHORTEST = 10  # free time below this is not worth printing
SIDES = ("team1", "team2", "referee")


def free_times(competitions, court):
    """[{"time", "minutes"}]: when nothing is played on the court, without the time for a conversion."""
    schedule, found = court_schedule(competitions, court), []
    for (start, first, before), (following, second, after) in zip(schedule, schedule[1:]):
        end = start + first.rules_for(before)["minutes"]
        needed = conversion_minutes(second, after) if first is not second else 0
        if following - end - needed >= SHORTEST:
            found.append({"time": clock(end), "minutes": following - end - needed, "conversion": bool(needed)})
    return found


def matches_after_last_free_time(competitions, court):
    """How many matches follow each other at the end of the day without any free time."""
    schedule, count = court_schedule(competitions, court), 1
    for (start, first, before), (following, second, after) in reversed(list(zip(schedule, schedule[1:]))):
        needed = conversion_minutes(second, after) if first is not second else 0
        if following - start - first.rules_for(before)["minutes"] - needed >= SHORTEST:
            break
        count += 1
    return count


class Phase:
    """The duties of all teams in the group phase or the final round.

    In the final round the teams are not known yet. They are followed by their place in the
    group, through every possible outcome of the matches that decide who plays next.
    """

    def __init__(self, competition, group):
        self.matches = sorted((m for m in competition.matches.values() if (m["phase"] == "group") == group),
                              key=lambda m: m["slot"])
        needed = {m[side].split(" ")[1] for m in self.matches for side in SIDES
                  if m[side].startswith(("winner ", "loser "))}
        self.deciding = [m["id"] for m in self.matches if m["id"] in needed]
        self.outcomes = []  # one per possible course: {reference: team}
        self.duties = []  # one per possible course: {team: {slot: (court, plays)}}
        for winners in product((0, 1), repeat=len(self.deciding)):
            who, duties = {}, {}
            for m in self.matches:
                pair = [who.get(m["team1"], m["team1"]), who.get(m["team2"], m["team2"])]
                if m["id"] in self.deciding:
                    first = winners[self.deciding.index(m["id"])]
                    who[f"winner {m['id']}"], who[f"loser {m['id']}"] = pair[first], pair[1 - first]
                for team, plays in ((pair[0], True), (pair[1], True), (who.get(m["referee"], m["referee"]), False)):
                    duties.setdefault(team, {})[m["slot"]] = (m["court"], plays)
            self.outcomes.append(who)
            self.duties.append(duties)

    def candidates(self, slot):
        """References that are known before this slot."""
        fixed = {m[side] for m in self.matches for side in SIDES if m[side].startswith(("team ", "rank "))}
        return sorted(fixed) + [f"{kind} {m['id']}" for m in self.matches
                                if m["id"] in self.deciding and m["slot"] < slot for kind in ("winner", "loser")]

    def cost(self, reference, match, court, new=False):
        """How well a team can be on the other court instead, or None if it cannot.

        It must not come from the late court, and must not have to change to a third court right after.
        """
        slot, late, worst = match["slot"], match["court"], 0
        for who, duties in zip(self.outcomes, self.duties):
            mine = duties.get(who.get(reference, reference), {})
            if new and slot in mine:
                return None
            before, after = mine.get(slot - 1), mine.get(slot + 1)
            if before and before[0] != court or after and after[0] not in (court, late):
                return None
            row = 1
            while slot - row in mine:
                row += 1
            referees = sum(not plays for _, plays in mine.values())
            worst = max(worst, 10 * bool(after and after[1]) + 3 * bool(after) + 2 * row + 4 * referees)
        return worst


def moves(competitions):
    """Matches that can be played at the same time on another court, if their own court is late."""
    found = []
    taken = {(m["court"], m["slot"]) for c in competitions for m in c.matches.values()}
    for competition in competitions:
        for group in (True, False):
            phase = Phase(competition, group)
            for match in phase.matches:
                slot = match["slot"]
                if split_competition(match["referee"])[0] or (match["court"], slot + 1) not in taken:
                    continue  # without a match right after it, the court has free time anyway
                for court in competition.courts:
                    ready = ready_for(competitions, competition, court, slot)
                    if (court, slot) in taken or not ready or ready == "closed" and not group:
                        continue
                    if any(phase.cost(match[side], match, court) is None for side in ("team1", "team2")):
                        continue
                    referee = match["referee"]
                    if phase.cost(referee, match, court) is None:
                        costs = [(cost, r) for r in phase.candidates(slot)
                                 if (cost := phase.cost(r, match, court, new=True)) is not None]
                        if not costs:
                            continue
                        referee = min(costs)[1]
                    found.append({"key": competition.key, "id": match["id"], "time": clock(competition.slot_start[slot]),
                                  "from": match["court"], "to": court, "reference": referee,
                                  "referee": competition.side(referee), "changed": referee != match["referee"],
                                  "closed": ready == "closed",
                                  "minutes": competition.rules_for(match)["minutes"]})
    return sorted(found, key=lambda m: (m["time"], m["from"]))


def ready_for(competitions, competition, court, slot):
    """Is the court set up for this competition, before and after the free slot? "closed" if it is done for the day."""
    slots = [(m["slot"], c) for c in competitions for m in c.matches.values() if m["court"] == court]
    before = max((s for s in slots if s[0] < slot), key=lambda s: s[0], default=None)
    after = min((s for s in slots if s[0] > slot), key=lambda s: s[0], default=None)
    if before and before[1] is not competition or after and after[1] is not competition:
        return False
    return True if after else "closed"


def delay_help(competitions):
    courts = sorted({court for c in competitions for court in c.courts})
    return {"courts": [{"court": court, "free": free_times(competitions, court),
                        "tail": matches_after_last_free_time(competitions, court)} for court in courts],
            "moves": moves(competitions)}
