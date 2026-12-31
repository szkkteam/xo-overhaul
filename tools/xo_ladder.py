"""xo_ladder: every gun of the campaign in the order the player gets it, measured against the armour enemies wear that day.

  python tools/xo_ladder.py worn [--write]      armour of the crews per opening day (balance/worn.csv), read from the timeline
                                                and the crew files of mods/_xo_next (Reduced + Normal, every mission weighs the same)
  python tools/xo_ladder.py table [classes]     the ladder; ERROR lines = a step that breaks a rule. --md for tables.md
  python tools/xo_ladder.py tune [classes] [--write]   solve hit / tu / mag of Division, Laser (vanilla + MK3), Pulse and MAG

The measure is tools/xo_power.py. Rail, Sonic, Gauss MK3, Plasma MK3 and AntiMatter are solved by `xo_gen.py tune` afterwards.
"""
import collections
import functools
import glob
import json
import re
import sys
from datetime import date
from pathlib import Path

import xo_gen as x
import xo_power

# opening days (tools/xo_tree.py show); v1 = vanilla gun, v2 = its upgrade
STEPS = [("ballistic", "v1", 0), ("division", "1", 7), ("division", "2", 45), ("laser", "v1", 45), ("laser", "v2", 45),
         ("division", "3", 130), ("laser", "3", 130), ("pulse", "1", 130), ("pulse", "2", 130),
         ("mag", "1", 145), ("mag", "2", 145), ("mag", "3", 145), ("pulse", "3", 145),
         ("gauss", "v1", 194), ("gauss", "v2", 194), ("rail", "1", 194), ("rail", "2", 194),
         ("gauss", "3", 215), ("sonic", "1", 215), ("sonic", "2", 215), ("sonic", "3", 215), ("rail", "3", 257),
         ("plasma", "v1", 274), ("plasma", "v2", 274), ("plasma", "3", 274),
         ("antimatter", "1", 274), ("antimatter", "2", 274), ("antimatter", "3", 274), ("antimatter", "4", 290)]
CHEAP = {("gauss", "v1"), ("gauss", "v2"), ("gauss", "3"), ("plasma", "v1"), ("plasma", "v2"), ("plasma", "3")}
JOB = {"laser": 0, "rail": 20, "mag": 20, "pulse": 0, "sonic": 0, "antimatter": 60}      # armour a specialist is built for; others: the day's mix
SPAN = 45                   # days after the opening whose missions count
JUMP, SLACK, FAIR_STEP = 1.35, 0.01, x.FAIR_STEP
CROWD = [(tu, 50 + 1.5 * (tu - 50)) for tu in range(50, 61, 2)]
WHO = [CROWD.index(f) for f in x.FAIR]
mean = lambda v: sum(v) / len(v)  # noqa: E731


# ---------------------------------------------------------------- armour of the day
def crews_by_day():
    import xo_crews as c
    import xo_tree as t
    c.use("_xo_next")
    base = c.VANILLA
    text = functools.lru_cache(None)(lambda p: Path(p).read_text(encoding="utf-8-sig"))
    index = collections.defaultdict(list)
    for r in ("data/strategy/template_producers", "data/common/template_producers", "data/strategy/mission_definitions"):
        for f in glob.glob(str(base / r / "**/*.json"), recursive=True):
            index[Path(f).relative_to(base / r).as_posix()[:-5]].append(f)

    def closure(f):
        seen, stack = set(), [f]
        while stack:
            p = stack.pop()
            if p not in seen:
                seen.add(p)
                for ref in set(re.findall(r'-::-([^"]+)"', text(p))):
                    stack += index.get(ref.removesuffix(".json"), [])
        return seen

    @functools.lru_cache(None)
    def armour(species, group, rank, name):
        path = next((p for p in (m / f"template/strategy/loadout/combatant/{name}.json" for m in (c.MOD, base)) if p.exists()), None)
        it = re.search(r'ST-::-item/armour/([^"]+?)(?:\.json)?"', text(path)) if path else None
        return round(c.value(c.template(f"groundcombat/item/armour/{it.group(1)}.json"), "HitPoints")) if it else 0

    @functools.lru_cache(None)
    def shares(rel):
        doc, p, out = c.load(c.SRC / rel), c.patch_path(rel), collections.Counter()
        for e in c.entries(c.apply(doc, c.load(p)) if p.exists() else doc):
            if e["gate"] in ("Reduced", "Normal", c.ALWAYS) and e["q"]:
                ref, group = c.optional(e["unit"]["loadout"]), e["unit"]["group"]
                name = re.search(r'combatant/([^"]+)\.json', json.dumps(ref)).group(1) if ref else f"{e['species']}^{group}^{e['rank']}^default"
                out[armour(e["species"], group, e["rank"], name)] += e["q"]
        n = sum(out.values())
        return {a: q / n for a, q in out.items()} if n else {}

    out, tl = [], text(base / "template/strategy/timeline/starting_pool/timeline_invasion.json")
    waves = [(m.start(), m.group(1)) for m in re.finditer(r'"Name":"(Wave [^"]*)"', tl)]
    for i, (pos, name) in enumerate(waves):
        end = waves[i + 1][0] if i + 1 < len(waves) else len(tl)
        d, m, y = map(int, re.search(r"(\d+)/(\d+)/(\d+)", name).groups())
        for mission in re.findall(r'"DefinitionRef":\{"\$content":"ST-::-([^"]+)"', tl[pos:end]):
            files = {p for f in index.get(mission.removesuffix(".json"), []) for p in closure(f)}
            crews = [Path(p).relative_to(c.SRC).as_posix() for p in files if "/mission_crews/" in Path(p).as_posix()
                     and "common/template_producers" in Path(p).as_posix() and not any(k in Path(p).name for k in t.FIGHTERS)]
            mix = [s for s in map(shares, crews) if s]
            if mix:
                out.append(((date(y, m, d) - date(2020, 1, 1)).days, mix))
    for key, d in t.MANUAL_CREWS.items():
        mix = [s for s in (shares(f) for f in c.vanilla_files() if f.split("/")[-1].startswith(key)) if s]
        if mix:
            out.append((d, mix))
    return out


def cmd_worn(write):
    missions, rows = crews_by_day(), []
    for day in sorted({d for _, _, d in STEPS}):
        mix = collections.Counter()
        todo = [m for d, m in missions if day <= d <= day + SPAN]
        for m in todo:
            for s in m:
                for a, q in s.items():
                    mix[a] += q / len(m) / len(todo)
        print(f"day {day:3} to {day + SPAN:3}: {len(todo):3} missions, mean armour {sum(a * q for a, q in mix.items()):4.1f}  "
              + "  ".join(f"{a}: {100 * q:.0f} %" for a, q in sorted(mix.items()) if q >= 0.005))
        rows += [{"day": str(day), "armour": str(a), "share": f"{q:.3f}"} for a, q in sorted(mix.items()) if q >= 0.002]
    if write:
        x.write_csv("worn.csv", rows, ["day", "armour", "share"])


@functools.lru_cache(None)
def worn(day):
    rows = [(int(r["armour"]), float(r["share"])) for r in x.read_csv("worn.csv") if int(r["day"]) == day]
    return tuple((a, s / sum(s for _, s in rows)) for a, s in rows)


@functools.lru_cache(None)
def thick(day):
    """the heaviest armour that at least every twelfth enemy of the day wears"""
    return max(a for a, s in worn(day) if s >= 1 / 12)


# ---------------------------------------------------------------- guns
class Gun:
    """Hits per turn of the whole crowd once, damage at any armour from it."""

    def __init__(self, comps, clip, tiles):
        self.dmg, self.pen, self.clip = x.val(comps["Damage"]), x.val(comps.get("ArmourPenetration"), 0), clip
        self.far = xo_power.reach(comps, tiles)[0]
        self.hits = [xo_power.hits_per_turn(comps, clip, acc, tu, tiles) for tu, acc in CROWD]
        self.modes = [(m["Shots"], round(m.get("AbsoluteCostTimeUnits") or m.get("PercentageCostTimeUnits", 0) * x.TU_REF / 100))
                      for m in x.val(comps["GCAbilityDefinitions"]) if "Shots" in m]

    def at(self, armour, hits=None, dmg=None):
        """per soldier of the crowd; armour = number or a day's mix"""
        d = self.dmg if dmg is None else dmg
        pain = hurt(d, self.pen, armour, self.far) if not isinstance(armour, tuple) else \
            sum(s * hurt(d, self.pen, a, self.far) for a, s in armour)
        return [h * pain for h in self.hits]


hurt = functools.lru_cache(None)(xo_power.hurt)


def tiles(cls):
    return x.GOAL_RANGE.get(cls, x.GOAL_RANGE_DEFAULT)


def gun_row(rows, branch, mk, cls):
    if mk[0] == "v":
        if cls in ("minigun", "cannon") or cls == "smg" and branch != "ballistic":
            return None
        return {"id": f"{branch}_{x.LINE_STEM[cls] if cls != 'smg' else 'smg'}{'_v2' if mk == 'v2' else ''}", "source": "vanilla", "class": cls}
    w = rows.get((branch, cls, mk))
    return w if w and w["damage"] else None


def cost(w):
    if w["source"] == "xdivision":
        return float(w["cost"])
    try:
        return float(x.num(x.peer_stats(w["id"]).get("cost")) or 0)
    except (SystemExit, KeyError, TypeError):
        return 0.0


def name(branch, mk):
    title = {"mag": "MAG", "antimatter": "AntiMatter"}.get(branch, branch.capitalize())
    return f"{title} (vanilla)" if mk == "v1" else f"{title} v2 (vanilla)" if mk == "v2" else f"{title} MK{mk}"


def ladder(rows, cls):
    """[(branch, mk, day, row, Gun)] in the order of STEPS"""
    out = []
    for b, mk, day in STEPS:
        w = gun_row(rows, b, mk, cls)
        if w:
            out.append((b, mk, day, w, Gun(*x.fair_gun(w), tiles(cls))))
    return out


def judge(steps):
    """per step (value on the day's mix, x the best gun before it on the mix, x the best earlier gun at its job, broken rules)"""
    out = []
    for i, (b, mk, day, w, g) in enumerate(steps):
        mix = worn(day)
        own = g.at(mix)
        main = [s for s in steps[:i] if (s[0], s[1]) not in CHEAP]
        bad, best, rise, job = [], None, None, None
        if main:
            best = [max(v) for v in zip(*(s[4].at(mix) for s in main))]
            rise = [a / c for a, c in zip(own, best)]
            older = [s for s in main if s[2] < day] or main
            arm = JOB.get(b, mix)
            job = [a / max(v) for a, *v in zip(g.at(arm), *(s[4].at(arm) for s in older))]
            for k in WHO:
                who = f"{CROWD[k][0]} TU"
                if (b, mk) not in CHEAP:
                    if job[k] < 1 - SLACK:
                        bad.append(f"{job[k]:.2f} x what the player has{'' if arm is mix else f' at armour {arm}'} ({who})")
                    if rise[k] > JUMP + SLACK:
                        bad.append(f"jump of {rise[k]:.2f} x ({who})")
        prev = next((s for s in steps[:i] if s[0] == b and s[1] == {"2": "1", "3": "2", "4": "3", "v2": "v1"}.get(mk)), None) or \
            next((s for s in steps[:i] if s[0] == b and mk == "3" and s[1] == "v2"), None)
        if prev and mk[0] != "v":
            for arm in (0, thick(day), mix):
                for k in WHO:
                    r = g.at(arm)[k] / prev[4].at(arm)[k]
                    if not 1 - SLACK <= r <= x.FAIR_STEP + SLACK:
                        bad.append(f"MK step {r:.2f} x {'on the mix' if arm is mix else f'at armour {arm}'} ({CROWD[k][0]} TU)")
        out.append((own, rise, job, bad))
    return out


def cmd_table(classes, md):
    rows, broken = read_rows(), 0
    for c in classes:
        steps = ladder(rows, c)
        if md:
            print(f"\n### {x.by_key(x.read_csv('classes.csv'), 'class')[c]['display']}, {tiles(c)} tiles\n\n"
                  "| Day | Gun | Damage / pen. | Clip | Cash (k) | Per turn, armour of the day | x best so far | at 0 / 20 / 40 / 60 | Note |\n"
                  "|---|---|---|---|---|---|---|---|---|")
        else:
            print(f"\n{c}, {tiles(c)} tiles; per turn 50 TU / 60 TU")
        for (b, mk, day, w, g), (own, rise, job, bad) in zip(steps, judge(steps)):
            both = lambda v, f="{:.0f}": " / ".join(f.format(v[k]) for k in WHO)  # noqa: E731
            at = " · ".join(f"{g.at(a)[WHO[1]]:.0f}" for a in (0, 20, 40, 60))
            note = "cheap side line" if (b, mk) in CHEAP else f"built for armour {JOB[b]}+: {both(job, '{:.2f}')} x" if b in JOB and job else ""
            if md:
                print(f"| {day} | {name(b, mk)} | {g.dmg:g} / {g.pen:g} | {'-' if g.clip == 999 else g.clip} | {cost(w) / 1000:.0f} | {both(own)} | "
                      f"{both(rise, '{:.2f}') if rise else ''} | {at} | {note} |")
            else:
                print(f"  {day:3} {name(b, mk):20} {g.dmg:>4g}/{g.pen:<3g} clip {g.clip:<4} ${cost(w) / 1000:>4.0f}k  {both(own, '{:4.0f}')}  "
                      f"{both(rise, '{:.2f}') if rise else '':11}  {at:24} {note}  " + "; ".join("ERROR " + e for e in bad))
            broken += len(bad)
    print(f"\n{broken} broken rule(s)")
    return 1 if broken else 0


def read_rows(weapons=None):
    return {(w["branch"], w["class"], w["mk"]): w for w in weapons or x.read_csv("weapons.csv") if w["source"] == "xdivision"}


def check(weapons) -> list:
    """Broken rules of all classes, for `xo_gen.py scale`."""
    rows, out = read_rows(weapons), []
    for c in x.by_key(x.read_csv("classes.csv"), "class"):
        steps = ladder(rows, c)
        out += [f"{w['id']}: {e}" for (_, _, _, w, _), (*_, bad) in zip(steps, judge(steps)) for e in bad]
    return out


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    cmd, classes = args[0] if args else "", args[1].split(",") if len(args) > 1 else list(x.by_key(x.read_csv("classes.csv"), "class"))
    if cmd == "worn":
        cmd_worn("--write" in sys.argv)
    elif cmd == "table":
        sys.exit(cmd_table(classes, "--md" in sys.argv))
    elif cmd == "tune":
        import xo_ladder_tune
        xo_ladder_tune.tune(classes, "--write" in sys.argv)
    else:
        sys.exit(__doc__)
