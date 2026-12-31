"""xo_balance: the whole campaign for a strong and a weak player at eight checkpoints (slice-9-spec.md E). It has no rules of its own about
guns, crews or planes: it asks xo_ladder, xo_crews, xo_power, xo_hulls, xo_strike, xo_airsim, xo_tree and xo_money, and judges eight gates.

  python tools/xo_balance.py               all parts, writes docs/design/slice-9-handoff/balance-table.md (exit 1 when a gate is broken)
  python tools/xo_balance.py <part> ...    only these: guns crews machines strikes air lab money (prints, writes nothing)
  python tools/xo_balance.py baseline      keeps today's duel table as the one gate 3 compares with

At most half of the cores (JOBS). Each part ends with its fixtures: a wrong number that the gate has to stop.
Numbers of other files are changed in memory only, inside the helper process that needs it.
"""
import concurrent.futures
import contextlib
import difflib
import functools
import io
import os
import random
import re
import sys
import time
import types
from pathlib import Path
from statistics import mean, median

sys.path.insert(0, str(Path(__file__).resolve().parent))
import xo_airsim as air  # noqa: E402
import xo_crews as c  # noqa: E402
import xo_gen as x  # noqa: E402
import xo_hulls as h  # noqa: E402
import xo_ladder as ladder  # noqa: E402
import xo_money as money  # noqa: E402
import xo_strike as strike  # noqa: E402
import xo_tree as tree  # noqa: E402

c.use("_xo_next")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/design/slice-9-handoff/balance-table.md"
DUEL = ROOT / "docs/design/slice-9-handoff/duel-baseline.txt"
DAYS, NAMES, WHO = money.CHECKPOINTS, money.NAMES, ("strong", "weak")
JOBS = max(1, min(8, (os.cpu_count() or 2) // 2))
PARTS = ("guns", "crews", "machines", "strikes", "air", "lab", "money")
CREW_UNDER = 10         # points a phase's median crew may fall behind the strong squad, against the phase before
CREW_OVER = 1.5         # x the weak squad's damage per turn: no crew may do more on Normal; the hardest setting is only shown
WIN = 90                # per cent of the fights = beaten
OPEN = {"strong": (13, 21), "weak": (99, 27)}     # open projects, mean and worst (amendment 8; 27 accepted by the coordinator on 2026-12-22)
LAB = {"strong": 1.0, "weak": 0.8}
SEEDS = 100
WINGS = {30: (["scout"],), 73: (["destroyer"],), 130: (["destroyer"],)}     # before the first escort of ours: UFOs alone
WAVE_TO = {30: 30, 73: 73, 130: 130, 194: 194, 241: 241, 274: 274, 300: 304, 320: 999}   # waves of the checkpoint: after the one before, up to here
UFOS = ("destroyer", "observer", "bomber", "abductor", "cruiser", "harvester", "battleship")


def cell(ok, text):
    return ok, text


def at(day):
    """the checkpoint whose turn it is on that day"""
    return next((d for d in DAYS if day <= WAVE_TO[d]), DAYS[-1])


# ---------------------------------------------------------------- 1 guns
def easier(old, new):
    """Is anything but the damage better on the gun as built: magazine, TU of a mode, reload, weight?"""
    val = lambda s, k: x.val(x.fair_gun(s[3])[0].get(k) or 0, 0)  # noqa: E731
    return new[4].clip > old[4].clip or any(b[1] < a[1] for a, b in zip(old[4].modes, new[4].modes)) or any(val(new, k) < val(old, k) for k in ("ReloadCost", "Weight"))


def gun_faults(rows, handling, notes=None):
    """[(day, text)] broken rules of the ladder, and MK steps whose handling gain is not named or not on the gun"""
    out = []
    for cls in c.SQUAD_CLASSES:
        steps = ladder.ladder(rows, cls)
        for i, (step, (_, _, _, bad)) in enumerate(zip(steps, ladder.judge(steps))):
            b, mk, day, _, g = step
            out += [(day, f"{cls} {b} {mk}: {t}") for t in bad]
            old = next((s for s in reversed(steps[:i]) if s[0] == b), None)
            if old and mk[0] != "v":
                names = (handling.get(b) or "").split(";")
                name = names[int(mk) - 1] if len(names) >= int(mk) else ""
                felt = mean(n / o for n, o in zip(g.hits, old[4].hits))
                if name in ("", "-"):
                    out.append((day, f"{cls} {b} {mk}: no handling gain named ({felt:.2f} x the hits of the MK before)"))
                elif not easier(old, step) and felt <= 1.001:
                    out.append((day, f"{cls} {b} {mk}: `{name}` is named, but magazine, TU, reload and accuracy are those of the MK before"))
                elif not easier(old, step) and notes is not None:
                    notes.append(f"{cls} {b} {mk}: `{name}` is named, what it has is better accuracy ({felt:.2f} x the hits)")
                elif felt <= 1.001 and notes is not None:
                    notes.append(f"{cls} {b} {mk}: `{name}` is on the gun, but no soldier of xo_ladder's crowd hits more often in five turns")
    return out


def part_guns(_=None):
    rows, handling = ladder.read_rows(), {r["branch"]: r["mk_handling"] for r in x.read_csv("branches.csv")}
    notes = []
    faults = gun_faults(rows, handling, notes)
    who_day = {}
    for who in WHO:
        for day in DAYS:
            mine = money.hand(who, day)
            hit = [t for d, t in faults if any(t.startswith(f"{k} {b} {mk}:") for k, (b, mk) in mine.items())]
            top = max(sorted(set(mine.values())), key=lambda g: list(mine.values()).count(g))
            who_day[who, day] = cell(not hit, f"{top[0]} {top[1]}" + (f" ({len(hit)} without gain)" if hit else ""))
    key = ("rail", "rifle", "2")
    bent = {**rows, key: {**rows[key], "damage": str(float(rows[("rail", "rifle", "1")]["damage"]) * 1.4)}}
    new = lambda *a: {t for _, t in gun_faults(*a)} - {t for _, t in faults}  # noqa: E731  by text, not by number: a wrong value can also end a fault
    fix = [("Rail Rifle MK2 with 1.4 x the damage of MK1", any(t.startswith("rifle rail 2:") and "handling" not in t for t in new(bent, handling))),
           ("no handling gain named for the Rail line", any(" rail " in t and "no handling gain named" in t for t in new(rows, {**handling, "rail": ""})))]
    return {"gate": 1, "cells": who_day, "notes": notes, "faults": [f"day {d}: {t}" for d, t in faults], "fix": fix}


# ---------------------------------------------------------------- 2 crews
@functools.lru_cache(None)
def machine_power(names, day, singular):
    """`singular`: singularity guns he has the cores for; the other URSAs take their next best gun"""
    row, out = {r["id"]: r for r in h.hulls()}, 0.0
    for n in names:
        guns = [g for g in h.guns_of(row[n]) if g != h.LAST or singular > 0]
        singular -= h.LAST in guns
        out += max(h.per_turn(g, *h.seat(row[n]), h.mix_of(day)) for g in guns)
    return out


def squad(who, day, seats):
    names = money.machines(who, day)
    return machine_power(names, day, money.last_tier(who, day).get(h.LAST, 0)) + (seats - len(names)) * c.squad_on(day, money.guns_in_hand(who, day))


def crews_against(who):
    """[(phase, mission, day, [[ratio per setting] per crew])] with his suits, seats, guns and machines"""
    pattern, out = re.compile("|".join(c.files_of(p) for *_, p in c.MISSIONS)), []
    suits = lambda rel: next(money.worn(who, d, max(0, c.PHASE_SUITS[p] - (who == "weak"))) for p, _, d, f in c.MISSIONS if re.search(c.files_of(f), rel))  # noqa: E731
    crews = c.crew_power(c.MOD.name, suits, pattern)
    for p, name, day, f in c.MISSIONS:
        rows = [r for rel, r in crews.items() if re.search(c.files_of(f), rel)]
        if not f.startswith("/"):       # a base: its three crews, as in xo_crews.ratios
            part = {k: [r for rel, r in crews.items() if f"^{f}^{k}^" in rel] for k in ("primary", "secondary", "tertiary")}
            rest = [sum(mean(r[i] for r in part[k]) for k in ("secondary", "tertiary")) for i in range(len(c.GATES))]
            rows = [[a + b for a, b in zip(r, rest)] for r in part["primary"]]
        s = squad(who, day, 20 if p == "bridge" else money.seats(day))
        out.append((p, name, day, [[v / s for v in r] for r in rows]))
    return out


def judge_crews(strong, weak):
    """({(who, checkpoint): cell}, [notes], [faults])"""
    med = {}
    for p in ("1", "2", "3", "4", "5", "endgame"):
        med[p] = median(v for q, _, _, rows in strong if q == p for r in rows for v in r)
    cells, notes, faults, rise, last = {}, [], [], {}, None
    for p, m in med.items():
        rise[p] = 100 * (m / med[last] - 1) if last else 0.0
        notes.append(f"phase {p}: the median crew does {m:.2f} x the strong squad's damage" + (f", {rise[p]:+.0f} points against the phase before" if last else ""))
        if rise[p] < -CREW_UNDER:
            faults.append(f"strong, phase {p}: crews fall {-rise[p]:.0f} points behind the squad, {CREW_UNDER} allowed")
        last = p
    for day in DAYS:
        p = "endgame" if day == 320 else max(q for q, _, d, _ in c.MISSIONS if q.isdigit() and (d <= day or q == "1"))
        cells["strong", day] = cell(rise[p] >= -CREW_UNDER, f"{med[p]:.2f} x ({rise[p]:+.0f})")
        near = [rows for _, _, d, rows in weak if (at(d) if d != 320 else 320) == day] or [rows for _, _, d, rows in weak if d <= day][-1:]
        normal, hardest = max(r[1] for rows in near for r in rows), max(v for rows in near for r in rows for v in r)
        cells["weak", day] = cell(normal <= CREW_OVER, f"{normal:.2f} x (hardest {hardest:.2f})")
    for _, name, d, rows in weak:
        top = max(r[1] for r in rows)
        if top > CREW_OVER:
            faults.append(f"weak, day {d}, {name}: {top:.2f} x his squad's damage on Normal, {CREW_OVER} allowed")
    tops = sorted(((max(v for r in rows for v in r), median(v for r in rows for v in r), name, d) for _, name, d, rows in weak), reverse=True)[:4]
    notes.append("weak player, worst crews at the hardest setting: " + "; ".join(f"{n}, day {d}: {t:.2f} x (its median {m:.2f})" for t, m, n, d in tops))
    return cells, notes, faults


def quiet(fn, *a):
    """(what it returned, what it printed)"""
    text = io.StringIO()
    with contextlib.redirect_stdout(text):
        got = fn(*a)
    return got, text.getvalue()


def part_crews(what):
    if what == "check":
        return quiet(c.check)
    return crews_against(what)


def join_crews(got):
    bad, text = got["check"]
    strong, weak = got["strong"], got["weak"]
    cells, notes, faults = judge_crews(strong, weak)
    faults += [t for t in text.splitlines() if t.startswith("FAIL")]
    behind = [(p, n, d, [[v * (0.7 if p == "4" else 1) for v in r] for r in rows]) for p, n, d, rows in strong]
    huge = [(p, n, d, [[v * (4 if n == "Cruiser" else 1) for v in r] for r in rows]) for p, n, d, rows in weak]
    now = set(judge_crews(strong, weak)[2])     # by text, not by number: a weaker phase 4 can also end a fault of phase 5
    fix = [("the crews of phase 4 are 30 points behind", any("phase 4:" in t for t in set(judge_crews(behind, weak)[2]) - now)),
           ("the Cruiser's crew does 4 x its damage", any(", Cruiser:" in t for t in set(judge_crews(strong, huge)[2]) - now))]
    return {"gate": 2, "cells": cells, "notes": notes, "faults": faults, "fix": fix}


# ---------------------------------------------------------------- 3 machines
def duel():
    return quiet(h.cmd_duel, "", False)[1]


def moved(old, new):
    """changed, new (+) and lost (-) lines; not by position, so that one new enemy does not shift all the others"""
    a, b = ([" ".join(t.split()) for t in text.splitlines()] for text in (old, new))
    return [t for t in difflib.ndiff(a, b, None, None) if t[0] in "+-"]


def part_machines(what):
    if what == "duel":
        return duel()
    real = h.hulls
    h.hulls = lambda: [{**r, "hp": str(round(int(r["hp"]) * 1.4))} if r["id"] == "xo_tank_siege" else r for r in real()]
    try:
        return duel()
    finally:
        h.hulls = real      # this helper process goes on with other parts


def join_machines(got):
    if not DUEL.exists():
        return {"gate": 3, "cells": {}, "faults": ["no baseline: python tools/xo_balance.py baseline"], "fix": []}
    base = DUEL.read_text(encoding="utf-8")
    diff = moved(base, got["duel"])
    names = {r["id"]: r["name"] for r in h.hulls()}
    cells = {}
    for who in WHO:
        for day in DAYS:
            mine = list(dict.fromkeys(money.machines(who, day)))
            cells[who, day] = cell(not diff, ", ".join(names[m].split()[0] for m in mine) or "none")
    return {"gate": 3, "cells": cells, "faults": [f"duel table changed: {t}" for t in diff[:20]] + ([f"duel table: {len(diff)} changed lines in all"] if len(diff) > 20 else []), "notes": [f"{len(base.splitlines())} lines, compared with {DUEL.name}"],
            "fix": [("the Siege tank gets 1.4 x its health", bool(moved(got["duel"], got["fixture"])))]}


# ---------------------------------------------------------------- 4 strikes
def part_strikes(what):
    s, k = strike.read("strikes.csv"), strike.read("clouds.csv")
    kind, i = what
    if kind == "gate":
        return [(ok, f"{i}: {t}") for ok, t in strike.GATES[i](s, k)]
    if kind == "days":
        return {(who, day): max(r[0] for r in strike.shares(s, k) if r[1] and r[2] == name and at(r[3]) == day) if any(at(r[3]) == day for r in strike.shares(s, k)) else None
                for who, name in (("strong", "big"), ("weak", "small")) for day in DAYS}
    name, item, changes = strike.FIXTURES[i]
    a, b = ({n: {**r, **changes} if n == item else r for n, r in t.items()} for t in (s, k))
    return f"{name}: {item} with " + ", ".join(f"{f} {v}" for f, v in changes.items()), any(
        was and not ok for (was, _), (ok, _) in zip(strike.GATES[name](s, k), strike.GATES[name](a, b), strict=True))     # a line that held and falls


def join_strikes(got):
    lines = [t for (kind, _), v in got.items() if kind == "gate" for t in v]
    bad = [t for ok, t in lines if not ok]
    hit = {"strong": not [t for t in bad if "small squad" not in t], "weak": not [t for t in bad if "big squad" not in t]}
    share = got["days", 0]
    return {"gate": 4, "cells": {k: cell(hit[k[0]], "none yet" if v is None else f"{v:.0%} of a crew") for k, v in share.items()}, "faults": bad,
            "notes": [t for _, t in lines if t.startswith(("share", "lance"))], "fix": [v for (kind, _), v in got.items() if kind == "fix"]}


# ---------------------------------------------------------------- 5 air
@functools.lru_cache(None)
def waves():
    """[(checkpoint, day, wave)]: every escorted UFO of the tables, and lone UFOs before them"""
    out = [(cp, cp, w) for cp, ws in WINGS.items() for w in ws]
    out += [(at(day), day, w) for day, w in air.every_wave() if w[0] in UFOS]
    out += [(at(day), day, [u, *air.late_wing(day, u)]) for day, u in ((304, "cruiser"), (334, "harvester"))]
    return sorted(out, key=lambda w: (w[1], w[2])) if len(out) == len({(d, *w) for _, d, w in out}) else sorted({(d, *w): (cp, d, w) for cp, d, w in out}.values(), key=lambda w: (w[1], w[2]))


def part_air(job):
    kind, day, wave = job
    if kind == "fixture":       # three planes against twice the escorts
        return air.rate(air.squads(day, 3)[0], [wave[0], *wave[1:] * 2], day)
    if kind == "behind":
        air.BEHIND = 1
        try:
            return air.rate(air.squads(day, 3)[0], list(wave), day)
        finally:
            air.BEHIND = 0
    team = {"weak": air.squads(day, 3)[0], "line": air.squads(day, 3, wave[0])[1], "four": air.squads(day, 4)[0], "strong": air.squads(day, 5, wave[0])[1]}[kind]
    return air.rate(team, list(wave), day)


def beaten(r):
    return r["win"] >= WIN and round(r["dead"]) <= 1


def join_air(got):
    cells, notes, faults = {}, [], []
    tell = lambda r: f"{r['win']:.0f} % won, {r['dead']:.1f} lost"  # noqa: E731
    for cp in DAYS:
        mine = [(d, w) for p, d, w in waves() if p == cp]
        big = lambda w: w[0] in ("harvester", "battleship")  # noqa: E731
        for who in WHO:
            rs = [(got["four" if who == "weak" and big(w) else who, d, tuple(w)], d, w) for d, w in mine]
            worst = min(rs, key=lambda r: (beaten(r[0]), r[0]["win"], -r[0]["dead"]), default=None)
            limit = lambda r, w: r["win"] >= WIN and round(r["dead"]) <= (2 if who == "weak" and big(w) else 1)  # noqa: E731
            bad = [(r, d, w) for r, d, w in rs if not limit(r, w)]
            faults += [f"{who}, day {d}, {w[0]} + {len(w) - 1}: {tell(r)}" for r, d, w in bad]
            cells[who, cp] = cell(not bad, f"{worst[2][0]} {worst[0]['win']:.0f} %, {worst[0]['dead']:.1f} lost" + (" (four planes)" if who == "weak" and big(worst[2]) else "")
                                  if worst else "no new UFO")
        for d, w in mine:
            key = d, tuple(w)
            notes.append(f"day {d}, {w[0]} + {len(w) - 1}: weak {tell(got['weak', *key])}; the same with weapons a tier behind {tell(got['behind', *key])}; "
                         f"three of the hunter mix {tell(got['line', *key])}; four vanilla planes {tell(got['four', *key])}; strong {tell(got['strong', *key])}")
    _, *cruiser = next(k for k in got if k[0] == "fixture")
    f, usual = got["fixture", *cruiser], got["weak", *cruiser]      # the same three planes must win against the usual escorts
    return {"gate": 5, "cells": cells, "notes": notes, "faults": faults, "fix": [("three planes against a Cruiser with twice its escorts", beaten(usual) and not beaten(f))]}


# ---------------------------------------------------------------- 6 lab
def part_lab(job):
    """runs of xo_tree.simulate with a share of the lab: [(open counts, headline techs done)]; `aim`: the player always takes a project on
    the way to a headline tech when one is open, instead of any"""
    who, seeds, kind = job
    t, real, dice, way = tree.Tree(), tree.lab_rate, tree.random, set()
    if kind == "broken":      # a headline tech asks for a condition nobody can meet
        t.formula[tree.HEADLINES["first mech"]] = ("false",)
    if kind == "aim":
        todo = list(tree.HEADLINES.values())
        while todo:
            k = todo.pop()
            if k in t.formula and k not in way:
                way.add(k)
                todo += t.refs(k)

        class Aim(random.Random):
            def choice(self, seq):
                return super().choice([k for k in seq if k in way] or seq)
        tree.random = types.SimpleNamespace(Random=Aim)
    tree.lab_rate = lambda day, bonus=0.0: LAB[who] * real(day, bonus)
    try:
        ids, want = tree.campaign_ids(t, 9), {**tree.HEADLINES, **tree.ALSO_SHOWN}
        out = [tree.simulate(t, ids, s) for s in seeds]
        zero = [n for n, i in want.items() if t.points[i] <= 0]
        return [(o, {n for n, i in want.items() if i in done}, spent) for spent, o, done in out], zero
    finally:
        tree.lab_rate, tree.random = real, dice


def lab_faults(runs, zero, who):
    out = [f"{who}: {n} costs 0 points" for n in zero]
    for n in tree.HEADLINES:
        got = mean(n in done for _, done, _ in runs)
        if got < tree.HEADLINE_REACH:
            out.append(f"{who}: {n} reached by day 360 in {got:.0%} of the runs, {tree.HEADLINE_REACH:.0%} wanted")
    over = [(d, m, w) for d in sorted(runs[0][0]) for m, w in [(mean(o[d] for o, *_ in runs), max(o[d] for o, *_ in runs))] if round(m) > OPEN[who][0] or w > OPEN[who][1]]
    if over:
        out.append(f"{who}: too many open projects on {len(over)} of {len(runs[0][0])} days looked at, {over[0][0]} to {over[-1][0]}: up to {max(m for _, m, _ in over):.1f} on average "
                   f"and {max(w for *_, w in over)} at worst; {OPEN[who][1]} at worst allowed")
    return out


def join_lab(got):
    cells, notes, faults = {}, [], []
    for who in WHO:
        runs = [r for k, v in got.items() if k[0] == who and k[2] == ("aim" if who == "weak" else "any") for r in v[0]]
        bad = lab_faults(runs, [], who)
        faults += bad
        reach = {n: mean(n in d for _, d, _ in runs) for n in (*tree.HEADLINES, *tree.ALSO_SHOWN)}
        notes.append(f"{who}, reached by day 360: " + ", ".join(f"{n} {v:.0%}" for n, v in reach.items()))
        for day in DAYS:
            m, w = mean(o[day // 10 * 10] for o, *_ in runs), max(o[day // 10 * 10] for o, *_ in runs)
            cells[who, day] = cell(round(m) <= OPEN[who][0] and w <= OPEN[who][1], f"{m:.0f} / {w} open")
    loose = [r for k, v in got.items() if k[0] == "weak" and k[2] == "any" for r in v[0]]
    notes.append("weak, who takes any open project (only shown): " + ", ".join(f"{n} {mean(n in d for _, d, _ in loose):.0%}" for n in tree.HEADLINES)
                 + f"; {max(max(o.values()) for o, *_ in loose)} open projects at worst")
    runs, _ = got["weak", 0, "broken"]
    return {"gate": 6, "cells": cells, "notes": notes, "faults": faults,
            "fix": [("the first mech asks for something nobody can get", any("first mech" in t for t in lab_faults(runs, [], "weak")) and not any("first mech" in t for t in faults)),
                    ("a headline tech at 0 points", bool(lab_faults(runs, ["first mech"], "weak")) and any("0 points" in t for t in lab_faults(runs, ["first mech"], "weak")))]}


# ---------------------------------------------------------------- 7 money
def part_money(_=None):
    cells, faults = {}, []
    judged = {(who, day): (ok, t) for ok, who, day, t in money.gate()}
    lefts = {"strong": [(d, v) for d, *_, v in money.account("strong")], "weak": money.leaner()}
    for who in WHO:
        for day, left in lefts[who]:
            ok, t = judged.get((who, day), (True, ""))
            cells[who, day] = cell(ok, f"{left / 1e6:+.1f}M")
            if not ok:
                faults.append(f"{who}, day {NAMES.get(day, day)}: {t}")
    faults += [f"average, day {NAMES.get(d, d)}: {t}" for (who, d), (ok, t) in judged.items() if who == "mid" and not ok]
    held = money.core_faults()
    faults += [t for ok, t in held if not ok]
    row = lambda v: ", ".join(f"{NAMES.get(d, d)}: {m / 1e6:+.1f}" for d, m in v)  # noqa: E731
    notes = [f"day {NAMES.get(d, d)}, {who}: {t}" for (who, d), (_, t) in judged.items() if who == "strong"]
    notes += [t for ok, t in held if ok]
    notes += ["average player, who decides the gate, day's kit for all seats, $M left: " + row(money.leaner("mid")),
              "average player, buys every step instead of skipping: " + row([(d, v) for d, *_, v in money.account("mid")]),
              "the weak player is only shown, he fails nothing (amendment 14)"]
    notes += ["weak, buys every step instead of skipping, $M left: " + row([(d, v) for d, *_, v in money.account("weak")]), "prices: " + ("balance/prices.csv" if money.SHIPPED.exists() else "without the curve of slice-9-handoff/prices.csv, which is not applied yet; with it: python tools/xo_prices.py propose")]
    return {"gate": 7, "cells": cells, "notes": notes, "faults": faults, "fix": money.fixtures()}


# ---------------------------------------------------------------- run
def jobs(part):
    """({key: argument}, function, join or None)"""
    if part == "guns":
        return {0: None}, part_guns, None
    if part == "money":
        return {0: None}, part_money, None
    if part == "crews":
        return {k: k for k in ("strong", "weak", "check")}, part_crews, join_crews
    if part == "machines":
        return {k: k for k in ("duel", "fixture")}, part_machines, join_machines
    if part == "strikes":
        keys = [("days", 0)] + [("gate", g) for g in strike.GATES] + [("fix", i) for i in range(len(strike.FIXTURES))]
        return {k: k for k in keys}, part_strikes, join_strikes
    if part == "air":
        keys = [(k, d, tuple(w)) for _, d, w in waves() for k in ("weak", "strong", "behind", "line", "four")]
        cruiser = next((d, tuple(w)) for _, d, w in waves() if w[0] == "cruiser")
        return {k: k for k in [("fixture", *cruiser), *keys]}, part_air, join_air
    keys = [(who, i, "any") for who in WHO for i in range(4)] + [("weak", i, "aim") for i in range(4)] + [("weak", 0, "broken")]
    return {k: (k[0], tuple(range(k[1], SEEDS, 4)) if k[2] != "broken" else tuple(range(20)), k[2]) for k in keys}, part_lab, join_lab


def timed(fn, arg):
    t = time.time()
    return fn(arg), time.time() - t


def run(parts):
    out = {}
    with concurrent.futures.ProcessPoolExecutor(JOBS) as pool:
        going = {p: (jobs(p), {k: pool.submit(timed, jobs(p)[1], a) for k, a in jobs(p)[0].items()}) for p in parts}
        for p, ((_, _, join), futures) in going.items():
            got = {k: f.result() for k, f in futures.items()}
            plain = {k: v for k, (v, _) in got.items()}
            out[p] = join(plain) if join else plain[0]
            out[p]["secs"] = sum(s for _, s in got.values())
            out[p]["longest"] = max(s for _, s in got.values())
    return out


def report(res):
    lines = ["# The campaign for two players: made by `python tools/xo_balance.py`, do not edit", "",
             "`!` = the gate is broken there. What the cells mean, readings and proposals: `balance.md`.", ""]
    names = {"guns": "1 Guns (in hand)", "crews": "2 Crews", "machines": "3 Machines", "strikes": "4 Strikes", "air": "5 Air", "lab": "6 Lab", "money": "7 Money left"}
    for who in WHO:
        lines += [f"## {who.capitalize()} player", "", "| Day | " + " | ".join(names[p] for p in res) + " |", "|---" * (len(res) + 1) + "|"]
        for day in DAYS:
            row = [res[p]["cells"].get((who, day), (False, "?")) for p in res]
            lines.append(f"| {NAMES.get(day, day)} | " + " | ".join(t if ok else f"**! {t}**" for ok, t in row) + " |")
        lines.append("")
    lines += ["## Gates", ""]
    for p, r in res.items():
        lines += [f"### {names[p]}: " + (f"{len(r['faults'])} broken" if r["faults"] else "holds"), ""]
        lines += [f"- ERROR {t}" for t in r["faults"]] + [f"- {t}" for t in r.get("notes", [])]
        lines += [f"- {'ok' if ok else 'ERROR NOT CAUGHT'}, fixture (gate 8): {t}" for t, ok in r["fix"]] + [""]
    return "\n".join(lines)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    if args == ["baseline"]:
        DUEL.write_text(duel(), encoding="utf-8", newline="\n")
        return 0
    if set(args) - set(PARTS):
        print(__doc__)
        return 2
    start, res = time.time(), run(args or PARTS)
    text = report(res)
    if not args:
        OUT.write_text(text, encoding="utf-8", newline="\n")
    print(text)
    for p, r in res.items():
        print(f"{p}: {r['secs']:.0f} s of work, longest piece {r['longest']:.0f} s")
    print(f"{time.time() - start:.0f} s with {JOBS} processes")
    return 1 if any(r["faults"] or not r["fix"] or not all(ok for _, ok in r["fix"]) for r in res.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
