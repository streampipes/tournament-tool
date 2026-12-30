# Volleyball Tournament Tool: Specification

Read this first and propose a plan before writing code.

## 1. Goal

A small tool to organize a one-day volleyball tournament:

- Schedule and results are stored in a public GitHub repository, one per tournament.
- The current state is published with GitHub Pages.
- The same pages can be built locally as an offline backup.
- Results are entered with a guided terminal script on one on-site laptop (Windows or Mac).

Website and script texts are in **German**. Code and file names are in English.

## 2. Tournament

- 8, 9 or 10 men's and 8, 9 or 10 women's teams; the number differs per tournament. One ready schedule per case is kept in `varianten/`, `plan.py` switches between them. This section and section 3 describe 9 + 9 teams, the schedule in `template/`; the differences with 10 and 8 teams are listed below.
- 3 courts. Men on court 1, women on court 3. Court 2 starts with the men, is converted for the women during the group phase and back for the men during the final round (21 and 25 minutes available, at most 10 needed; the rest makes up for a delay).
- Two groups per competition: A (4 teams) and B (5 teams).
- Group winners go straight to the semifinals.
- 2nd and 3rd go to the quarterfinals: A2 vs B3 and B2 vs A3.
- Semifinals: A1 vs the winner of B2/A3, B1 vs the winner of A2/B3.
- Quarterfinals, semifinals and crossing matches are numbered in playing order (then by court), so number 1 never comes after number 2. Which pairing gets which number depends on the schedule.
- Final between the SF winners, 3rd place match between the SF losers, 5th place match between the QF losers.
- Lower group (places 7-9): A4, B4, B5, round robin. **No results carry over**, so B4 vs B5 is played again.
- The page shows the final ranking 1-9 per competition.
- **With 10 teams** in a competition, both groups have 5 teams. Instead of the lower group there are two crossing matches (X1, X2), A4 vs B5 and B4 vs A5. The winners play for 7th place (P7), the losers for 9th (P9), and the ranking goes to 10. They follow the rules of the lower group.
- **With 8 teams** in a competition, both groups have 4 teams and there are no quarterfinals. 1st and 2nd go to the semifinals (A1 vs B2, B1 vs A2), 3rd and 4th to the crossing matches (X1, X2: A3 vs B4, B3 vs A4). The winners of those play for 5th place (P5), the losers for 7th (P7). 20 matches, 5 per team.

### Sets

| Phase | Best of | Points per set |
|---|---|---|
| group | 1 | 20 |
| lower (lower group, crossing matches, places 7 and 9) | 1 | 20 |
| knockout (quarterfinals, 5th place) | 1 | 20 |
| finals (semifinals, 3rd place and final) | 3 | 15 |

- The three backup plans without court 4 have 20 minute slots, so their single sets go to 15. The exception is 9 men's and 10 women's teams, where they go to 20: early starts and the free slot make up for most of the longer sets.
- Best of and points must be configurable per phase.
- A set is won by at least 2 points, with no upper cap.
- Valid set: winner >= target, lead >= 2, and if winner > target, lead is exactly 2.
- In best of 3, the match ends once a team has won 2 sets. The third set uses the same target.
- Forfeit: loss with the maximum score (e.g. 0:20, or 0:15 0:15), marked on the page. Forfeits are entered in the results file. There are no shortened matches: a match is played to the end or forfeited. A team dropping out entirely is handled by editing the data files.

### Tie-breakers

1. Wins
2. Ball point difference
3. Direct duel
4. Drawing lots (manual override)

No configuration needed, but keep the order in one small function that is easy to change. With three or more teams still tied, the direct duel uses only the matches among them.

## 3. Schedule

26 matches per competition in 20 slots. Court 2 changes twice:

| Slot | Men court 1 | Court 2 | Women court 3 |
|---|---|---|---|
| 1-6 | Group phase, 5 free | Men: group phase, 3 free | Group phase, 4 free |
| 7 | Group phase | Conversion for the women | Group phase |
| 8-13 | Group phase, 10 free | Women: group phase, 12 free | Group phase, 9 free |
| 14 | QF1 | Women: lower group | QF1 |
| 15 | QF2 | Women: lower group | QF2 |
| 16 | SF1 | Women: SF1 | SF2 |
| 17 | Lower group | Conversion for the men | Lower group |
| 18 | Lower group | Men: SF2 | 3rd place |
| 19 | Lower group | Men: 5th place | 5th place |
| 20 | Final | Men: 3rd place | Final |

Play starts at 10:00, both finals start at 18:00. A slot takes 21 minutes in the group phase and 25 in the final round, slots 16, 18 and 20 take 45. The free slots make up for delays: no court has more than four group matches in a row.

The plans for 10 teams in one or both competitions, on 4 courts or as a backup on 3, and those with 8 teams, always on 3 courts, are kept in `varianten/spielplaene.json`. `plan.py` writes one of them to `data/`, as long as there are no results, or builds a preview of all of them in `dist/plaene/`.

- Court 4 is only available for the group phase and is closed afterwards. Both competitions may use it. With 9 men's and 10 women's teams, each group has a main court: women A on court 1, women B on 2, men A on 3, men B on 4. Men B also play in the first and the last slot on court 3, with four different teams and a referee from men A, so that both men's groups play there and nobody changes courts without a free slot in between. In the final round the women keep court 1 and the men court 3; court 2 is converted for the men.
- Both group phases end at the same time, and so do both final rounds. There is a 17 minute break in between.
- No team may be needed on another court (playing or refereeing) in the very next slot, so that a delay on one court does not spread to the others.
- A court may be used by both competitions. The pages and the input script then show who plays there first, and the build warns if there is less time between them than the conversion needs.
- Avoid back-to-back matches in the group phase where possible.
- Stable match IDs (e.g. M01-M26, W01-W26) and team IDs (A1, B3). Schedule and results refer only to these. Unknown teams are placeholders ("2nd Group A", "Winner QF1") resolved by the build.
- Matches can be moved between courts or reordered by editing the data files. IDs stay the same. No CLI support is needed for reordering. The build warns if a team plays or referees twice at the same time.
- **Referees:** every match has a referee team that is not playing in that slot. Men referee only men and women only women. It is shown as a placeholder until known. Can be overridden in the schedule file. Refereeing directly before an own match or twice in a row is avoided where possible. In the final round a team referees at most twice, or not at all if that makes the plan better, and never after a long wait following its last match.
- **Times:** a start time and a planned match length per phase, with separate values for the semifinals, 3rd place and the final. `slot_minutes` makes a slot longer when the other competition has a longer match in it. Show times as approximate.
- **Breaks:** can be scheduled with a name and duration (e.g. after the group phase). Later matches move accordingly. A break with a `court` (the conversion) is only shown and needs a free slot on that court.
- **Early start (default):** when a match ends early, the next one on that court may start right away. The times do not follow on their own: being early is entered like a delay, as a negative number.
- **Delays:** a small data file with minutes per court, positive for late and negative for early, set in the input script or by hand. It applies to the next matches on that court. Free time on the court (free slots, breaks, the rest of a conversion) makes up for a delay, but a court that is early stays early. After the last match before the free time, the input script stores what is left. The build warns if a delay makes a team overlap with its next duty on another court. The pages show on every match to come how much later or earlier it starts, but not on the one being played.

```json
{ "court1": 0, "court2": 15, "court3": 0, "court4": 5 }
```

## 4. Architecture

Two kinds of repositories. This one holds the program for all tournaments. Every tournament has its own repository with only its data, and this one as the submodule `tool/`, pinned to a version, so that an old tournament never changes on its own.

A tournament (`template/` is an empty one to start from):

```
data/        teams, schedule, settings, delays (edited by hand)
results/     raw results keyed by match ID, with the teams and rules they were played under
qr.svg       QR code of its page, for printing
start-*      double-click starters for the input script
tool/        this repository
dist/        the built pages, not committed
.github/workflows/pages.yml
```

This repository:

```
build.py     data + results -> dist/
input.py     guided result entry
tournament.py  rules and computation
catchup.py   what helps against a delay, for the help sheet
arrows.py    the schedule with arrows and a timeline per team
overview.py  printable list of all ready schedules (varianten/spielplaene.html and .pdf)
plan.py      switch to another schedule, preview all of them
varianten/   the ready schedules
templates/   the pages
assets/      compiled Tailwind CSS
template/    an empty tournament
```

The scripts work on the tournament around `tool/`, or on `template/` if there is none (`ROOT` in `build.py`).

- Python, standard library only.
- One `build.py` is used both by the GitHub Action (on push) and locally (after every save).
- Standings and pairings are always computed from raw results, never stored.
- `dist/` is not committed. The Pages source is "GitHub Actions".
- Styling: Tailwind standalone CLI (no Node). Commit the compiled CSS and embed it in the HTML. No CDN. Write class names out in full.
- Pages must work when opened from disk: embed the data at build time, do not `fetch()` local files.
- Files are only changed on the laptop (no editing on GitHub or elsewhere).
- No personal data in the repository, only team names. Start with placeholder names.

## 5. Input script

One script for both competitions. It lists the next unplayed match on each court (schedule order, not clock time):

```
Now playing:
  1) Court 1  M07  Men A     Team 1 vs Team 3
  2) Court 2  M08  Men B     Team 6 vs Team 8
  ...
[1-4] enter result   [o] other match   [v] court late or early
[p] publish changes  [q] quit
```

(Shown in English here; the real output is German.)

- Validate scores, explain errors and ask again.
- Ask best-of-3 matches set by set and stop when decided.
- Confirm before saving, then save, build locally, commit and push.
- Offline is not an error: save locally and retry the push later.
- On start and via "publish changes": rebuild, commit and push hand-edited data files.
- Show when a court is waiting for teams that are not known yet.
- After each result, compare the clock with the plan of that court, late or early. If the value entered is off by 10 minutes or more, suggest a new one. Nothing is changed automatically.
- Set how late or early a court is. A court used by both competitions is changed for both.
- If a correction changes pairings of matches already played, warn clearly.
- Provide double-click starters (`.bat` for Windows, `.command` for Mac).

## 6. Pages

All pages are built from the same data and show "last updated". Detailed layout will be worked out later, so start plain.

### `monitor.html` (one on-site desktop monitor)

- Three views: group phase, final round, final ranking. One column per court, court 2 with men and women in order of time and the conversions in between. Without a choice, the page shows the group phase until both competitions are through it, then the final round until both are finished.
- Buttons at the top select a view. It stays through reloads until the phase it shows becomes the current one or the button is clicked again.
- Large (only in the current phase): current match on every court, with referee and approximate time.
- Below it, every match of the phase on that court with time, score and referee (current match highlighted). The colour shows the competition (men blue, women pink). In the final round, knockout and lower matches are in the same list.
- Only four font sizes; the smallest is for the referees in the match list.
- Smaller: standings of the groups, in the order of the courts (each below its court if every group has its own); in the final round the knockout bracket and the lower group. The final ranking view shows the ranking, the bracket and the lower group.
- A match is "Als Nächstes" instead of "Aktuell" until five minutes before its expected time, and "Nach dem Umbau" while its court is being converted.
- No page header and no QR code (the code is printed); only a small "last updated" time.
- Long team names can have an optional short name in `teams.json` (`{"name": ..., "short": ...}`), used where space is tight (match list, bracket, printed schedule).
- Runs from the local file, full screen, 16:9, scales with window size (resolution unknown).
- No scrolling, and no clicking needed; reloads itself about every 15 seconds.

### `index.html` (mobile)

- Same look as the monitor. Tabs for men and women, below them tabs for the phases: group phase, final round, final ranking.
- The current phase is selected when the page opens and is followed until the visitor picks another one.
- Each phase shows the current match per court (only in the current phase), its standings and all its matches in order of their expected time, with court, score and referee.
- The final round also shows the knockout bracket.
- Team filter: when and where do I play or referee next? During the group phase also: what does each place lead to, and when?
- Without a connection the page keeps the last state and says so.
- Auto-refresh that keeps the selected tab and filter.

### `druck.html` (paper)

- A4. Only what is printed, without any controls: schedule, one score slip per match (sorted by court, then group phase and final round, each starting on a new page), a few empty slips (6 for one set, 2 for best of 3), the target score marked on each slip, a poster with the QR code for each court and the entrance, a page with six small codes to cut out.
- The printed QR code points to the fixed GitHub Pages URL.

### `hilfe.html` (help for the desk)

- For reading on the notebook: the schedule with arrows (two duties in a row, matches that can move when a court is late, a timeline with the breaks of every team), a help sheet for the desk, a sheet for delays (free time per court, matches that can move to another court without a team being needed in two places, ways to play shorter in the final round, in order and with the time saved; worked out for the schedule in use).

## 7. Defaults to confirm

These were proposed during planning and not explicitly confirmed:

- 3rd and 5th place matches, and the QF pairings.
- "Points" in the tie-breakers means ball point difference (not total points scored).
- Forfeit scoring and the final ranking display.

## 8. Done when

- A full tournament can be simulated with made-up results, from first match to final ranking.
- Tests cover score validation, standings with three-way ties, and filling of knockout placeholders.
- Result entry works without internet and syncs later.
- A short README explains setup on Windows and Mac (Git, Python, GitHub login, Pages) and match-day use.
- Dry run on the real laptop and monitor, including a push.
