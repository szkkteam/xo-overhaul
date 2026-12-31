#!/usr/bin/env python3
"""xo_tree — balance/tech_tree.csv -> checked research tree and research project templates (stdlib only).

  python tools/xo_tree.py check [-v] [--build N]          validate the whole tree (exit 1 on any ERROR); slices up to N
                                                          (default BUILD_SLICE) may not have empty or planned rewards
  python tools/xo_tree.py needs <mod> --slice N           items that must exist in the mod before `gen` can pass
  python tools/xo_tree.py gen <mod> --slice N [--clean] [--dry-run] [--exclude REGEX] [--partial]
                                                          write the research projects of slices 1..N into mods/<mod>/;
                                                          --partial skips projects whose reward is not built yet, and
                                                          everything that needs them, and says which
  python tools/xo_tree.py verify <mod> --slice N          compare the mod's research files with the table, byte for byte
  python tools/xo_tree.py apply <changes.csv> --step N [--write]   prepared changes into the table; `check --with <changes.csv>::N` tries them
  python tools/xo_tree.py pages <folder> [--check] | --selftest    Xenopedia pages (tools/xo_pages.py); into a mod: gen --pages
  python tools/xo_tree.py show <project>                  gates, routes, first day and the text formula of one project
  python tools/xo_tree.py dates [REGEX]                   first campaign day each item can be owned (from vanilla data)
  python tools/xo_tree.py lab [--runs N]                  lab capacity model and simulated campaigns

Design: docs/design/tech-tree.md. Columns of balance/tech_tree.csv:
  id, slice, trunk, proof (mk1 mk2 mk3 = weapon/armour tier steps; support = one-off tech; source = interrogation,
  autopsy or genome, the thing other gates ask for), rank (officer|leader: what a source counts as), name, description,
  master (vanilla duration master: sort order and shared components), points (ProgressPoints; overrides the master),
  evidence, expert (groups separated by ';' = all needed, alternatives inside a group by '|' = any of them),
  science (';' = all needed), alt_routes ('||' between complete alternative gates, '&' inside one), grants, xd_source, notes.
  Gate tokens: `item/...` = the item was owned at least once; a bare id = that research project is finished (ours or
  vanilla); `~item/...@N` = an item that slice N adds, so it can turn up from that slice's phase on.
  A row whose notes start with HOLD is never generated.
  later = `<slice>: column=value && column+=value`: a change to a shipped row that starts with that slice.
  hide_when = engineering ids (`;` all, `|` any): the project hides once they are finished, for guns that get superseded.
  points 0 = instant: finishes by itself when its gates open; needs an *_autocomplete master.
  Grant tokens (';'): weapon:<glob in weapons.csv> · build:<item> its engineering project opens · stock:<item> unlimited supply · item:<item>:<n> per base ·
  damage:<species>:<x> · training:<x> · op:<n> · funding:<n per region> · research:<x> · code:<module that asks for this project> · planned:<text> (only in slices after the one being built).
"""
import argparse
import csv
import fnmatch
import functools
import glob
import json
import os
import random
import re
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VANILLA = ROOT / "reference" / "vanilla"
MODS = ROOT / "mods"
BALANCE = ROOT / "balance"
XD_RESEARCH = ROOT / "docs/xdivision/csv/X-Division_0.99_Beta_researches__Sheet1.csv"
SHIPPING_MOD = "xo_overhaul"
WORK_MOD = "_xo_next"      # staging copy of the slice being built
# enemies.csv id -> body name where the two differ
ENEMY_BODIES = {"brute": ["sebillian_large"], "xo_andron_gunner": ["xo_andron_warrior"], "andron_elite_ion": ["xo_andron_elite"], "andron_elite_mass": ["xo_andron_elite"], "secton_warden": [],
                "xo_field_officer": ["item/weapon/alien_beacon"], "alien_cloud": [],  # slice 8; his body is the vanilla officer's
                **{f"alien_dark_{g}": ["item/weapon/alien_dark_weapon"] for g in ("rifle", "lmg", "pistol")}}  # an item path: what this carrier drops
# study -> the enemy it describes, where its gate names a vanilla body or several enemies; other studies name their own `~item/corpse/...`
STUDY_OF = {"xo_dis_andron_frame": "item/corpse/corpse_andron", "xo_autopsy_secton_warden": "item/corpse/corpse_secton",
            "xo_dis_goliath": "item/corpse/corpse_xo_goliath"}
# never written; `verify` proves the table still builds it, apart from the fixes made after its freeze
BUILD_SLICE = 9  # the slice being built now: everything up to it needs a real reward and an existing item
# Mean number of open projects allowed with slices 1..N loaded: N -> (days, limit). slice-2-spec.md F, slice-3-spec.md H
OPEN_RULES = {2: ((60, 90, 120, 150), 10), 3: ((60, 90, 120, 150, 180, 210, 240), 11.6)}
# slice-4-spec.md section B: lab points per proof type from slice 4 on, reach of the headline techs, open projects, chain
CAPS_FROM, CAPS = 4, {"source": 0, "support": 6000, "mk1": 9000, "mk2": 0, "mk3": 9000}
HEADLINE_REACH = 0.9
HEADLINES = {"droid MK1": "xo_droid_mk1", "first mech": "xo_mech_spiritwolf", "mech guns": "xo_mech_guns_mag",
             "second fighter line": "xo_air_corsair", "artillery": "xo_fs_artillery", "AntiMatter MK1": "xo_antimatter_tech"}
# slice-9-spec.md, amendment 10: from slice 9 on the player sees which projects lead to a headline tech
WAY_FROM, WAY_SORT = 9, 5.0  # sort order in the research list; vanilla's own go from 20 to 150, low = top
ALSO_SHOWN = {"URSA": "xo_mech_ursa", "Siege tank": "xo_tank_siege", "Contrail": "xo_air_contrail",
              "AntiMatter MK3": "xo_antimatter_tech_ultimate", "airstrike": "xo_fs_airstrike"}
WHOLE_OPEN, MAX_CHAIN = {60: 7, 150: 10, 360: 15}, 10  # up to that day: mean number of open projects, whole tree
# mean per day from the spec's own table (slice-5-spec.md B); a 60-run mean is off by up to 1 either way
OPEN_TABLE, OPEN_NOISE = {5: {250: 11.7, 270: 9.6, 290: 8.7, 300: 8.8, 320: 7.9}, 6: {250: 13}, 7: {230: 11.7, 250: 12.7, 270: 10.0, 290: 9.9},
                          8: {200: 9.7, 230: 11.8, 240: 11.9, 250: 13.1, 270: 10.9, 300: 11.5}}, 1.0  # slice-8-spec.md G
# slice-5-spec.md B puts AntiMatter MK4 behind MK3, slice-7-spec.md F puts point defence behind the Lancer; nothing depends on either
CHAIN_MORE = {"xo_antimatter_tech_ancient": 11, "xo_air_antimissile": 11}
OPEN_DEFAULT = ((60, 90, 120, 150, 180, 210, 240, 270, 300, 330), 15)
# slice-5-spec.md B, slice-6-spec.md B: no project with lab time has its first day in this window, because the list is
# full there: slice -> (from, to). One loot item is enough evidence where the phase itself gives it to everybody.
# In slice 5 this holds for instant projects too: nothing of it opens before the first Harvester.
CLOSED_DAYS = {5: (0, 273), 7: (215, 273), 8: (215, 273), 9: (215, 273)}
LOOT_GATES = {"item/datacore_harvester", "item/alloys_ultradense", "item/weapon/alien_dark_weapon", "item/corpse/corpse_xo_goliath"}
GEN_MANIFEST = ".xo_tree.json"
RESEARCH = "template/strategy/projects/research"
TRUNKS = {"materials", "energy", "machines", "biology", "intelligence", "warfare"}
PROOFS = {"mk1", "mk2", "mk3", "support", "source"}
NEVER = 9999
START = date(2020, 1, 1)
SLICES = range(1, 10)
# First day a slice's own new items can turn up, and the last day its evidence must be obtainable by. Days come from the
# phase projects (phase2 = day 87, phase3 = 180, phase4 = 250) and timeline_invasion.json; the end (360) is a guess [?].
ENTRY = {1: 0, 2: 87, 3: 145, 4: 241, 5: 274, 6: 92, 7: 92, 8: 92, 9: 250}
LIMIT = {1: 87, 2: 180, 3: 250, 4: 310, 5: 360, 6: 360, 7: 360, 8: 360, 9: 360}
END_DAY = 360
FIGHTERS = {"mimic", "fighter", "bomber", "interceptor", "defender"}
LEADER_FROM_SLICE = 4  # the first capturable alien leader shows up on day 215, so MK3 gates of slices 1-3 use officers
# Items that no crew, loadout or UFO profile of the timeline yields; day and reason.
MANUAL_DAYS = {
    "item/weapon/alien_dark_weapon": (274, "Dark gun carrier in every Harvester crew (slice-5-spec.md D)"),
    "item/corpse/corpse_xo_goliath": (194, "Goliath, first in Abductors (slice-6-spec.md A)"),
    "item/weapon/alien_lance_weapon": (73, "Lance carriers from the first Destroyer on (slice-6-spec.md A)"),
    "item/corpse/corpse_xo_walker": (241, "Walker, first in Cruisers (slice-6-spec.md A)"),
    "item/corpse/corpse_xo_andron_elite": (257, "vanilla Andron Elite, first in crew_terror^tier_5^wraith"),
    "item/weapon/alien_beacon": (130, "field officer, first in terror 0 (slice-8-spec.md 10)"),
    "item/token_atlas_base": (0, "ATLAS base reclaim, first mission"),
    "item/objective_cleaner_data": (23, "Cleaner data raid"),
    "item/objective_cleaner_supplies": (31, "Cleaner supply truck [?]"),
    "item/token_cleaner_base": (109, "mission_cleaner_base project opens 19 April"),
    "item/datacore_alienbase": (149, "alien_base^small, 29 May"),
    "item/alien_surgicaltable": (149, "alien base furniture [?]"),
    "item/alien_signal_beacon": (149, "alien base furniture [?]"),
    "item/token_uoo_raid": (262, "plot_uoo_2 needs phase 4 (day 250) plus its lab time [?]"),
    "item/objective_data_crystal": (262, "UOO data raid [?]"),
    "item/token_uoo_bridge": (290, "UOO bridge mission, timer on day 284 [?]"),
    "item/corpse/corpse_eternal": (290, "UOO bridge crew [?]"),
    "item/corpse/captured_eternal": (290, "UOO bridge crew [?]"),
    "item/alien_singularity_core": (300, "Battleship, after phase 5 [?]"),
    "item/datacore_battleship": (300, "timeline_phase5_pre_endless [?]"),
    "item/corpse/captured_psyon_leader": (310, "only the Psyon Archon gives it: large alien bases [?]"),
    "item/corpse/corpse_sebillian_large": (87, "no vanilla crew has a Brute; slice 2 adds one"),
    "item/corpse/captured_sebillian_large": (87, "no vanilla crew has a Brute; slice 2 adds one"),
}
# One-off story missions: lost or skipped, their loot never comes again [?]. Every other item of MANUAL_DAYS has no last day. (The
# first mission, ATLAS base, cannot be missed: losing it ends the game, game_overs/atlas_reclaim^defeat.)
ONE_OFF = {"item/objective_cleaner_data", "item/objective_cleaner_supplies", "item/objective_data_crystal",
           "item/corpse/corpse_eternal", "item/corpse/captured_eternal"}
FEW = 4
# Accepted by the coordinator or waiting for his word: project -> why it may close for good
MAY_CLOSE = {}
# Crew files the invasion timeline does not name (plot, phase 5, endgame): start of the file name -> first day [?]
MANUAL_CREWS = {"uoo_dataraid": 262, "reinforcements_uoo_dataraid": 262, "uoo_bridge": 290, "uoobridge_": 290,
                "reinforcements_uoo_bridge": 290, "crew_battleship^": 300, "endgame_": 320}
# Lab model [?]: scientists at work per stretch (start: 5 [V]) and the output bonus from regional supporters (+5% each [V]).
# (until day, scientists, points per scientist: 1.0 plain lab / 1.5 Quantum Laboratory [V], multiplier)
LAB_MODEL = [(30, 5, 1.0, 1.0), (60, 10, 1.0, 1.0), (120, 15, 1.0, 1.05), (180, 20, 1.0, 1.10), (260, 20, 1.5, 1.15),
             (NEVER, 25, 1.5, 1.20)]


# ================================================================ small io helpers
def load(p: Path):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def read_csv(p: Path):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def comps(asset):
    return {c["$t"]: c for c in asset["_components"] if "$t" in c}


@functools.lru_cache(None)
def inherited(ref: str, comp_type: str):
    """First component of that type along the vanilla Parent chain (`ST-::-path`), or None."""
    while ref:
        code, rel = ref.split("-::-", 1)
        base = VANILLA / "template" / {"ST": "strategy", "GC": "groundcombat", "NL": "common"}[code]
        p = base / (rel if rel.endswith(".json") else rel + ".json")
        if not p.exists():
            return None
        a = load(p)["asset"]
        c = comps(a).get(comp_type)
        if c is not None:
            return c
        ref = (a.get("Parent") or {}).get("$content")
    return None


def item_token(ref: str) -> str:
    return re.sub(r"\.json$", "", ref.split("-::-", 1)[1])


# ================================================================ gate formulas
# ('item', token) ('proj', id) ('day', n) ('and'|'or', [..]) ('true',) ('false', why)
def f_and(xs):
    xs = [x for x in xs if x[0] != "true"]
    return ("true",) if not xs else xs[0] if len(xs) == 1 else ("and", xs)


def f_or(xs):
    return ("true",) if not xs else xs[0] if len(xs) == 1 else ("or", xs)


def parse_pq(x):
    """Vanilla prerequisite JSON -> formula. Cost entries and things we do not model count as true."""
    t = x.get("$t") if isinstance(x, dict) else None
    if t in ("LogicPq", "ADelegatePq"):
        kids = [parse_pq(k) for k in (x.get("Children") if t == "LogicPq" else x.get("prerequisites")) or []]
        op = x.get("Operator")
        return f_and(kids) if op == "All" else f_or(kids) if op == "Any" else ("true",)
    if t == "ProjectPq":
        return ("proj", x["Project"]["$content"].split("/")[-1].removesuffix(".json"))
    if t == "AggregateItemsPq":
        return ("item", item_token(x["Item"]["$content"]))
    if t == "GeoscapeDateTimeRangePq":
        return ("day", (date.fromisoformat(x["Min"][:10]) - START).days)
    if t == "BlockPq":
        return ("false", "BlockPq")
    return ("true",)


@functools.lru_cache(None)
def vanilla_projects():
    """id -> {formula, points, folder} for research, phases and the loose plot projects."""
    out = {}
    base = VANILLA / "template/strategy/projects"
    for folder in ("phases", "", "research"):
        for p in sorted((base / folder).glob("*.json")):
            a = load(p)["asset"]
            pq = comps(a).get("Prerequisites", {}).get("$content", [])
            pts = 0.0
            if folder == "research":
                pts = inherited(f"ST-::-projects/research/{p.name}", "ProgressPoints")["_max"]
            out[p.stem] = {"formula": f_and([parse_pq(x) for x in pq]), "points": pts, "folder": folder}
    return out


def split(s, sep):
    return [x.strip() for x in (s or "").split(sep) if x.strip()]


def parse_token(tok):
    m = re.fullmatch(r"~(item/[a-z0-9_/]+)@(\d)", tok)
    if m:
        return ("item", m.group(1))
    return ("item", tok) if tok.startswith("item/") else ("proj", tok)


def groups(cell):
    return [split(g, "|") for g in split(cell, ";")]


def main_gate(r):
    """List of any-of groups, all needed; science entries are groups of one."""
    return groups(r["evidence"]) + groups(r["expert"]) + [[t] for t in split(r["science"], ";")]


def alt_gates(r):
    return [[split(g, "|") for g in split(alt, "&")] for alt in split(r["alt_routes"], "||")]


def row_formula(r):
    routes = [f_and([f_or([parse_token(t) for t in g]) for g in gate]) for gate in [main_gate(r)] + alt_gates(r)]
    return f_or(routes)


def tokens(r):
    return [t for gate in [main_gate(r)] + alt_gates(r) for g in gate for t in g]


WITH = "XO_TREE_WITH"


def change_rows(table, path, steps):
    """Prepared changes (step, id, column, value, why) of these steps on the raw table; column `-` removes the row."""
    by = {r["id"]: r for r in table}
    for c in read_csv(path):
        if c["step"] not in steps:
            continue
        if c["id"] not in by or (c["column"] != "-" and c["column"] not in by[c["id"]]):
            raise SystemExit(f"xo_tree: {path}: no {c['id']} / {c['column']} in the table")
        if c["column"] == "-":
            table.remove(by.pop(c["id"]))
        else:
            by[c["id"]][c["column"]] = c["value"]
    return table


def cmd_apply(a):
    table = read_csv(BALANCE / "tech_tree.csv")
    before = {r["id"]: dict(r) for r in table}
    columns = list(table[0])
    change_rows(table, a.changes, a.step.split(","))
    after = {r["id"]: r for r in table}
    diff = [(i, k) for i in before for k in columns if i in after and before[i][k] != after[i][k]] + [(i, "-") for i in before if i not in after]
    print(f"{'changed' if a.write else 'would change'} {len(diff)} cells or rows: " + ", ".join(f"{i}.{k}" for i, k in diff))
    if a.write:
        with open(BALANCE / "tech_tree.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, columns, lineterminator="\n")
            w.writeheader()
            w.writerows(table)
    return 0


def rows(build=9):
    """The table as slice `build` sees it: a shipped row can carry a change that starts with a later slice."""
    out = read_csv(BALANCE / "tech_tree.csv")
    if os.environ.get(WITH):  # check/pages --with: the table as it will be after `apply`
        path, _, steps = os.environ[WITH].rpartition("::")
        change_rows(out, path, steps.split(","))
    for r in out:
        n, _, changes = r["later"].partition(":")
        for c in changes.split(" && ") if n and int(n) <= build else ():
            key, _, val = c.strip().partition("=")
            if key.rstrip("+") not in r:
                raise SystemExit(f"xo_tree: {r['id']}: later: no column '{key}'")
            r[key.rstrip("+")] = ";".join(x for x in (r[key[:-1]], val) if x) if key.endswith("+") else val
        r["slice"], r["points"] = int(r["slice"]), int(r["points"])
    return out


# ================================================================ first day an item can be owned
def item_days():
    return item_walk()[0]


@functools.lru_cache(None)
def item_walk():
    """(first, last). first: token -> (day, source). last: token -> last day on which it can still be had, NEVER for what nobody can
    miss: the endless war or a base goes on giving it, or it lies on the ground (body, weapon, datacore) after FEW or more waves. What
    is left can be missed for good: captives (they must be taken alive), one-off story loot and things of a few waves. Follows timeline waves -> mission definitions -> UFO and crew files -> bodies, weapons and
    UFO salvage. The timeline picks one of several species at random, so a day is the earliest possible, not a promise."""
    text = functools.lru_cache(None)(lambda p: Path(p).read_text(encoding="utf-8-sig"))
    index = defaultdict(list)
    for r in ("data/strategy/template_producers", "data/common/template_producers", "data/strategy/mission_definitions"):
        for f in glob.glob(str(VANILLA / r / "**/*.json"), recursive=True):
            index[Path(f).relative_to(VANILLA / r).as_posix()[:-5]].append(f)

    @functools.lru_cache(None)
    def closure(f):
        seen, stack = set(), [f]
        while stack:
            x = stack.pop()
            if x not in seen:
                seen.add(x)
                for ref in set(re.findall(r'-::-([^"]+)"', text(x))):
                    stack += index.get(ref.removesuffix(".json"), [])
        return sorted(seen)

    @functools.lru_cache(None)
    def crew(f):
        out = set()
        for part in text(f).split('"species":')[1:]:
            sp, rk = re.match(r'"([^"]+)"', part), re.search(r'"rank":"([^"]+)"', part)
            q, lo = re.search(r'"quantity":\{[^}]*"_max":([\d.]+)', part), re.search(r'loadout/combatant/([^".]+)', part)
            if sp and rk and not (q and float(q.group(1)) == 0):
                default = f"{sp.group(1)}^default^{rk.group(1)}^default"
                out.add((sp.group(1), rk.group(1), lo.group(1) if lo else default))
        return out

    @functools.lru_cache(None)
    def salvage(gc_item):
        c = inherited(f"GC-::-{gc_item}.json", "RecoveredItems")
        return re.findall(r"ST-::-(item/[a-z0-9_/]+)", json.dumps(c)) if c else []

    @functools.lru_cache(None)
    def yields(species, rank, loadout):
        out = []
        actor = f"GC-::-actor/combatant/{species}/default/{rank}/default.json"
        body = inherited(actor, "RecoveredBody")
        for b in re.findall(r"GC-::-(item/corpse/[a-z0-9_]+)", json.dumps(body)) if body else []:
            out += salvage(b)
        lo = VANILLA / f"template/strategy/loadout/combatant/{loadout}.json"
        if lo.exists():
            for w in set(re.findall(r"-::-(item/weapon/[a-z0-9_]+)", text(lo))):
                out += salvage(w)
        return out

    def ship_of(f):
        parts = Path(f).parts
        return re.sub(r"_(phase1|early)$", "", Path(f).stem.split("^")[0]) if parts[-3:-1] == ("strategy", "template_producers") else ""

    days, waves_of = {}, defaultdict(set)

    def seen(token, day, src):
        waves_of[token].add(day)
        if token not in days or day < days[token][0]:
            days[token] = (day, src)

    tl = text(VANILLA / "template/strategy/timeline/starting_pool/timeline_invasion.json")
    waves = [(m.start(), m.group(1)) for m in re.finditer(r'"Name":"(Wave [^"]*)"', tl)]
    after = [m for f in ("timeline_phase5_pre_endless", "endless_war_pool/endless_war")
             for m in re.findall(r'"ST-::-([a-z_]+/[a-z_]+\^[^"]+)"', text(VANILLA / f"template/strategy/timeline/{f}.json"))]
    for i, (pos, name) in enumerate(waves):
        end = waves[i + 1][0] if i + 1 < len(waves) else len(tl)
        d, m, y = map(int, re.search(r"(\d+)/(\d+)/(\d+)", name).groups())
        day = (date(y, m, d) - START).days
        # fighter-class craft fall as datacores only: they have no crash site mission, so their crews never reach the ground
        for mission in re.findall(r'"DefinitionRef":\{"\$content":"ST-::-([^"]+)"', tl[pos:end]):
            mission = mission.removesuffix(".json")
            for f in index.get(mission, []):
                airborne = {x for x in closure(f) if ship_of(x) in FIGHTERS}
                for x in closure(f):
                    where = f"{mission.split('/')[-1]}"
                    ship = ship_of(x)
                    if ship:
                        prof = VANILLA / f"template/strategy/aircraft/profiles/alien/{ship}.json"
                        if prof.exists():
                            for it in re.findall(r"ST-::-(item/[a-z0-9_]+)\.json", text(prof)):
                                seen(it, day, where)
                    for sp, rk, lo in crew(x) if x not in airborne else ():
                        for it in yields(sp, rk, lo):
                            seen(it, day, f"{where} ({sp} {rk})")
    # our own enemies: first mission that uses one of the crew files they are written into (balance/enemies.csv)
    first_crew, crew_days = {}, defaultdict(set)
    for i, (pos, name) in enumerate(waves):
        end = waves[i + 1][0] if i + 1 < len(waves) else len(tl)
        d, m, y = map(int, re.search(r"(\d+)/(\d+)/(\d+)", name).groups())
        for mission in re.findall(r'"DefinitionRef":\{"\$content":"ST-::-([^"]+)"', tl[pos:end]):
            for f in index.get(mission.removesuffix(".json"), []):
                for x in closure(f):
                    first_crew.setdefault(Path(x).name, ((date(y, m, d) - START).days, mission.split("/")[-1].removesuffix(".json")))
                    crew_days[Path(x).name].add((date(y, m, d) - START).days)
    endless = {x for mission in after for f in index.get(mission.removesuffix(".json"), []) for x in closure(f)}
    for x in endless:
        crew_days[Path(x).name].add(NEVER)
    for r in read_csv(BALANCE / "enemies.csv"):
        name = r["file"].split("/")[-1]
        hit = first_crew.get(name) or next(((d, name.removesuffix(".json")) for k, d in MANUAL_CREWS.items() if name.startswith(k)), None)
        for body in ENEMY_BODIES.get(r["id"], [r["id"]]) if hit else ():
            for token in [body] if body.startswith("item/") else [f"item/corpse/{kind}_{body}" for kind in ("corpse", "captured")]:
                seen(token, hit[0], f"{hit[1]} ({r['id']}, enemies.csv)")
                waves_of[token] |= crew_days[name]
    for token, v in MANUAL_DAYS.items():
        if token not in days:
            days[token] = v
            waves_of[token] = {v[0] if token in ONE_OFF else NEVER}
    for x in endless:  # what the endless war brings has no last day
        prof = VANILLA / f"template/strategy/aircraft/profiles/alien/{ship_of(x)}.json"
        got = re.findall(r"ST-::-(item/[a-z0-9_]+)\.json", text(prof)) if ship_of(x) and prof.exists() else []
        if ship_of(x) not in FIGHTERS:
            got += [it for sp, rk, lo in crew(x) for it in yields(sp, rk, lo)]
        for it in got:
            waves_of[it].add(NEVER)
    for f in index.get("alien_base/alien_base^cleaner_base", []):  # the last Cleaners: their base, a mission of its own from day 109 on
        for it in {it for x in closure(f) for sp, rk, lo in crew(x) for it in yields(sp, rk, lo)}:
            waves_of[it].add(MANUAL_DAYS["item/token_cleaner_base"][0])
    lost = lambda t: "/captured_" in t or t in ONE_OFF or len(waves_of[t]) < FEW
    return days, {t: max(d) if lost(t) and max(d) < END_DAY else NEVER for t, d in waves_of.items()}


# ================================================================ graph
class Tree:
    def __init__(self, build=9):
        self.rows = rows(build)
        self.by_id = {r["id"]: r for r in self.rows}
        self.vanilla = vanilla_projects()
        self.days = dict(item_days())
        for r in self.rows:
            for t in tokens(r):
                m = re.fullmatch(r"~(item/[a-z0-9_/]+)@(\d)", t)
                if m:
                    self.days.setdefault(m.group(1), (ENTRY[int(m.group(2))], f"added by slice {m.group(2)}"))
        self.formula = {k: v["formula"] for k, v in self.vanilla.items()} | {r["id"]: row_formula(r) for r in self.rows}
        self.points = {k: v["points"] for k, v in self.vanilla.items()} | {r["id"]: r["points"] for r in self.rows}
        self.first = self._fixpoint(self._day)
        self.depth = self._fixpoint(self._depth)
        self.last = item_walk()[1]
        self.closes = self._fixpoint(self._closes, 0)

    def _closes(self, k, val):
        """Last day on which somebody who holds none of the proofs yet can still get them all; NEVER = no last day."""
        def ev(f):
            return {"true": lambda: NEVER, "false": lambda: 0, "day": lambda: NEVER,
                    "item": lambda: self.last.get(f[1], NEVER if f[1] in self.days else 0), "proj": lambda: val.get(f[1], 0),
                    "and": lambda: min(map(ev, f[1])), "or": lambda: max(map(ev, f[1]))}[f[0]]()
        return ev(self.formula[k])

    def lost_with(self, k):
        """The any-of groups that close project k, as text."""
        day = lambda f: self.last.get(f[1], NEVER) if f[0] == "item" else self.closes.get(f[1], 0) if f[0] == "proj" else \
            (min if f[0] == "and" else max)(map(day, f[1])) if f[0] in ("and", "or") else NEVER
        text = lambda f: f[1].split("/")[-1] if f[0] in ("item", "proj") else "|".join(map(text, f[1])) if f[0] == "or" else "(...)"
        f = self.formula[k]
        return [text(g) for g in (f[1] if f[0] == "and" else [f]) if day(g) < END_DAY]

    def _fixpoint(self, fn, start=NEVER):
        val = {k: start for k in self.formula}
        while True:
            new = {k: fn(k, val) for k in self.formula}
            if new == val:
                return val
            val = new

    def _day(self, k, val):
        def ev(f):
            return {"true": lambda: 0, "false": lambda: NEVER, "day": lambda: f[1],
                    "item": lambda: self.days.get(f[1], (NEVER,))[0], "proj": lambda: val.get(f[1], NEVER),
                    "and": lambda: max(map(ev, f[1])), "or": lambda: min(map(ev, f[1]))}[f[0]]()
        return ev(self.formula[k])

    def _depth(self, k, val):
        """Projects on the longest chain that no route avoids (this one included)."""
        def ev(f):
            return {"true": lambda: 0, "false": lambda: NEVER, "day": lambda: 0,
                    "item": lambda: 0 if self.days.get(f[1], (NEVER,))[0] < NEVER else NEVER,
                    "proj": lambda: val.get(f[1], NEVER),
                    "and": lambda: max(map(ev, f[1])), "or": lambda: min(map(ev, f[1]))}[f[0]]()
        # only projects that take lab time count, instant ones are no step for the player
        return min(NEVER, ev(self.formula[k]) + (self.points[k] > 0))

    def chain(self, k):
        out = [k]
        while True:
            def pick(f):
                if f[0] == "proj":
                    return (self.depth.get(f[1], NEVER), f[1])
                if f[0] in ("and", "or"):
                    return (max if f[0] == "and" else min)(map(pick, f[1]), key=lambda x: x[0])
                return (0, None)
            _, k = pick(self.formula[k])
            if k is None:
                return out[::-1]
            out.append(k)

    def refs(self, k):
        out = []

        def walk(f):
            if f[0] == "proj":
                out.append(f[1])
            elif f[0] in ("and", "or"):
                for x in f[1]:
                    walk(x)
        walk(self.formula[k])
        return out

    def cycle(self):
        state, path = {}, []

        def visit(k):
            state[k] = 1
            path.append(k)
            for n in self.refs(k):
                if state.get(n) == 1:
                    return path[path.index(n):] + [n]
                if n in self.formula and n not in state:
                    c = visit(n)
                    if c:
                        return c
            path.pop()
            state[k] = 2
        for k in self.formula:
            if k not in state:
                c = visit(k)
                if c:
                    return c
        return None

    def token_day(self, tok):
        kind, v = parse_token(tok)
        return self.days.get(v, (NEVER,))[0] if kind == "item" else self.first.get(v, NEVER)

    def routes(self, group, limit):
        """How many different ways lead through an any-of group by `limit`. A project counts as the ways through its own
        narrowest gate, so a single link to a project that two different captures can open is still two routes."""
        n = 0
        for t in group:
            if self.token_day(t) > limit:
                continue
            kind, v = parse_token(t)
            r = self.by_id.get(v) if kind == "proj" else None
            inner = [g for g in groups(r["evidence"]) + groups(r["expert"])] if r else []
            n += max(1, min((self.routes(g, limit) for g in inner), default=1))
        return n


# ================================================================ check
def item_known(token):
    rel = f"template/strategy/{token}.json"
    return any((base / rel).exists() for base in (VANILLA, MODS / SHIPPING_MOD, MODS / WORK_MOD))


def balance_items():
    return {f"item/weapon/{w['id']}" for w in read_csv(BALANCE / "weapons.csv")} | \
           {f"item/ammo/{a['id']}" for a in read_csv(BALANCE / "ammo.csv")}


GRANT_ARGS = {"code": 1, "weapon": 1, "stock": 1, "item": 2, "damage": 2, "training": 1, "op": 1, "funding": 1, "research": 1,
              "build": 1, "planned": 1, "opens": 1}     # opens:a+b = no reward of its own, the page names the projects it is groundwork for


def rank_of(tree, tok):
    kind, v = parse_token(tok)
    if kind == "proj":
        r = tree.by_id.get(v)
        return {"officer": 1, "leader": 2}.get(r["rank"] if r else "", 0)
    if re.search(r"captured_\w*leader$|captured_eternal$|captured_commander$", v):
        return 1 if "cleaner" in v or "commander" in v else 2
    return 1 if re.search(r"captured_\w*officer$", v) else 0


def lab_rate(day, bonus=0.0):
    """Points per day. ActionCurve of research_queue.json: 100 per hour at 0 research points, +5 per point, 600 at 100."""
    for until, sci, per, mult in LAB_MODEL:
        if day < until:
            return min(600.0, 100.0 + 5.0 * sci * per) * (mult + bonus) * 24


def capacity(until, start=0):
    return sum(lab_rate(d) for d in range(start, until))


def simulate(tree, ids, seed, end=END_DAY):
    """One campaign: the lab always works on a random open project; every item turns up 0-30 days after its first day, and
    one species family in three stays away (the timeline draws species at random). Returns points done and open counts."""
    rng = random.Random(seed)
    away = rng.choice(["psyon", "sebillian", "wraith"])
    days = {}
    for t, (d, _) in tree.days.items():
        late = random.Random(f"{seed} {t}").randint(0, 30) if d > 0 else 0  # own dice: a new item must not re-roll all others
        days[t] = d + late + (60 if away in t else 0)
    done, open_counts, spent = set(), {}, 0.0
    # research: grants add to the same multiplier as the Scientist supporters in LAB_MODEL
    boost = {r["id"]: sum(float(g.split(":")[1]) for g in split(r["grants"], ";") if g.startswith("research:")) for r in tree.rows}
    day, current, left = 0, None, 0.0

    def ok(f):
        kind = f[0]
        if kind == "and":
            return all(ok(x) for x in f[1])
        if kind == "or":
            return any(ok(x) for x in f[1])
        if kind == "proj":
            return f[1] in done
        if kind == "item":
            return day >= days.get(f[1], NEVER)
        return day >= f[1] if kind == "day" else kind == "true"

    # days on which a condition can turn true without a project being finished
    events = {0} | set(days.values()) | {int(d) for d in re.findall(r"\('day', (\d+)\)", repr([tree.formula[k] for k in ids]))}
    order = {k: n for n, k in enumerate(ids)}
    waiting, unlocked = list(ids), []

    def refresh():
        """Conditions only ever become true, so an unlocked project is never asked again. Instant ones finish at once."""
        while True:
            now = [k for k in waiting if ok(tree.formula[k])]
            if not now:
                return
            waiting[:] = [k for k in waiting if k not in set(now)]
            done.update(k for k in now if tree.points[k] == 0)
            unlocked.extend(k for k in now if tree.points[k] > 0)
            unlocked.sort(key=order.get)

    while day < end:
        if day in events:
            refresh()
        budget = lab_rate(day, sum(boost.get(k, 0.0) for k in done))
        while budget > 0:
            if current is None:
                if not unlocked:
                    break
                current = rng.choice(unlocked)
                left = tree.points[current]
            use = min(budget, left)
            budget, left, spent = budget - use, left - use, spent + use
            if left <= 0:
                done.add(current)
                unlocked.remove(current)
                current = None
                refresh()
        if day % 10 == 0:
            open_counts[day] = len(unlocked)
        day += 1
    return spent, open_counts, done


def _runs(job):
    tree, ids, seeds, end = job
    return [simulate(tree, ids, s, end) for s in seeds]


def simulate_all(tree, ids, seeds, end=END_DAY):
    """The same runs as one after the other, in the same order, but spread over the processor cores. A script that imports this module and
    changes it gets them one after the other: the helper processes would load the unchanged module (and start that script again)."""
    seeds = list(seeds)
    n = min(12, (os.cpu_count() or 2) - 1, len(seeds) // 5)
    main_file = getattr(sys.modules["__main__"], "__file__", None)
    if n < 2 or not main_file or Path(main_file).resolve() != Path(__file__).resolve():
        return _runs((tree, ids, seeds, end))
    parts = [seeds[i::n] for i in range(n)]
    with ProcessPoolExecutor(n) as pool:
        got = list(pool.map(_runs, [(tree, ids, p, end) for p in parts]))
    by_seed = {s: r for p, g in zip(parts, got) for s, r in zip(p, g)}
    return [by_seed[s] for s in seeds]


def campaign_ids(tree, upto):
    ids = [k for k, v in tree.vanilla.items()]
    return ids + [r["id"] for r in tree.rows if r["slice"] <= upto]


def reward_hides(r):
    """The engineering projects that hide every reward of this row: a set of any-of groups that all have to be true, empty
    when some reward always stays. None = the engineering side does not exist yet."""
    if any(g.partition(":")[0] not in ("weapon", "build") for g in split(r["grants"], ";")):
        return set()
    out, texts = set(), [t for t in engineering_texts(MODS / WORK_MOD) if f"projects/research/{r['id']}.json" in t]
    for t in texts:
        none = [x for x in comps(json.loads(t)["asset"])["Prerequisites"]["$content"] if x.get("Operator") == "None"]
        if not none:
            return set()
        out.add(frozenset(re.findall(r"projects/engineering/([a-z0-9_]+)", json.dumps(none))))
    return out if texts else None


def check(verbose=False, build=BUILD_SLICE):
    err, warn, info = [], [], []
    tree = Tree()
    known_items, species = balance_items(), set(load(VANILLA / "data/common/enums/species.json")["asset"]["$content"])
    weapons = read_csv(BALANCE / "weapons.csv")
    xd = {r["Name"].replace("Researches.", "") for r in read_csv(XD_RESEARCH)} if XD_RESEARCH.exists() else set()
    opened_by, kinds = defaultdict(set), defaultdict(lambda: defaultdict(int))
    for r in tree.rows:
        for k in tree.refs(r["id"]):
            opened_by[k].add(r["id"])
    ids = [r["id"] for r in tree.rows]
    for i in {i for i in ids if ids.count(i) > 1}:
        err.append(f"{i}: duplicate id")
    # the final table, plus the shipped rows as they are generated now where a later slice changes them
    now = Tree(build)
    for r in tree.rows + [r for r in now.rows if r != tree.by_id.get(r["id"])]:
        i, limit = r["id"], LIMIT.get(r["slice"], 0)
        if not re.fullmatch(r"xo_[a-z0-9_]+", i) or i in tree.vanilla:
            err.append(f"{i}: id must be xo_* and must not be a vanilla project")
        if r["trunk"] not in TRUNKS or r["proof"] not in PROOFS or r["slice"] not in SLICES:
            err.append(f"{i}: unknown trunk, proof or slice")
        if not (VANILLA / f"template/strategy/masters/projects/research/{r['master']}.json").exists():
            err.append(f"{i}: duration master {r['master']} does not exist")
        if r["points"] < 0 or (r["points"] == 0) != r["master"].endswith("_autocomplete"):
            err.append(f"{i}: 0 points needs an *_autocomplete master, and that master needs 0 points")
        if r["slice"] >= CAPS_FROM and r["points"] > CAPS.get(r["proof"], 0):
            err.append(f"{i}: {r['points']} lab points, the cap for {r['proof']} is {CAPS.get(r['proof'], 0)}")
        if not r["name"] or not 2 <= len(re.findall(r"[.!?](?=\s|$)", r["description"])) <= 3:
            err.append(f"{i}: needs a name and a description of 2-3 sentences")
        for x in split(r["xd_source"], ";"):
            if xd and x not in xd:
                err.append(f"{i}: xd_source {x} is not an X-Division research project")
        # references
        for t in tokens(r):
            kind, v = parse_token(t)
            if kind == "proj":
                if v not in tree.formula:
                    err.append(f"{i}: unknown project {v}")
                elif v in tree.by_id and tree.by_id[v]["slice"] > r["slice"]:
                    err.append(f"{i}: slice {r['slice']} needs {v} of slice {tree.by_id[v]['slice']}")
            elif t.startswith("~"):
                n = int(t[-1])
                if r["slice"] == 1:
                    err.append(f"{i}: slice 1 may not use the planned item {t}")
                if n > r["slice"]:
                    err.append(f"{i}: {t} comes later than slice {r['slice']}")
            elif not item_known(v) and v not in known_items:
                err.append(f"{i}: item {v} does not exist")
            elif v not in tree.days:
                err.append(f"{i}: no vanilla mission, crew or UFO gives {v}")
        # evidence in time, two routes
        for col in ("evidence", "expert"):
            for g in groups(r[col]):
                n = tree.routes(g, limit)
                if n == 0:
                    err.append(f"{i}: {col} {'|'.join(g)} not obtainable by day {limit} (slice {r['slice']})")
                elif n < 2 and r["proof"] != "source" and not LOOT_GATES & {parse_token(t)[1] for t in g}:
                    err.append(f"{i}: {col} {'|'.join(g)} has only one route by day {limit}")
                elif n < 2 and r["proof"] == "source":
                    users = [u for u in tree.by_id.values() if any(i in x for x in groups(u["evidence"]) + groups(u["expert"]))]
                    for u in users:
                        if any(x == [i] for x in groups(u["evidence"]) + groups(u["expert"])):
                            err.append(f"{u['id']}: its gate accepts only {i}, which has one route")
        # three proofs
        ev, ex, sc = groups(r["evidence"]), groups(r["expert"]), split(r["science"], ";")
        if not ev and r["proof"] != "source":
            err.append(f"{i}: no evidence")
        if r["proof"] in ("mk1", "mk2", "mk3") and not sc:
            err.append(f"{i}: tier step without science")
        need = {"mk2": 1, "mk3": 2 if r["slice"] >= LEADER_FROM_SLICE else 1}.get(r["proof"], 0)
        if need and not any(all(rank_of(tree, t) >= need for t in g) for g in ex):
            err.append(f"{i}: {r['proof']} needs an expert gate of {'leaders' if need == 2 else 'officers'} only")
        # grants
        real, groundwork = 0, False
        for g in split(r["grants"], ";"):
            kind, _, rest = g.partition(":")
            args = [rest] if kind == "planned" else rest.split(":")
            if GRANT_ARGS.get(kind) != len(args) or not all(args):
                err.append(f"{i}: bad grant '{g}'")
                continue
            if kind == "opens":
                if bad := [p for p in args[0].split("+") if p not in opened_by[i]]:
                    err.append(f"{i}: grant {g}: it does not open {', '.join(bad)}")
                elif len(args[0].split("+")) > 1:
                    groundwork = True
                continue
            if kind == "planned":
                if r["slice"] <= build and not on_hold(r):
                    err.append(f"{i}: slice {r['slice']} may not promise planned content: {rest}")
                continue
            if kind == "build" and not re.fullmatch(r"(item|aircraft/profiles|actor/combatant)/[a-z0-9_/]+", args[0]):
                err.append(f"{i}: grant {g}: not an item, aircraft or actor path")
            if kind == "weapon":
                hit = [w for w in weapons if fnmatch.fnmatch(w["id"], args[0])]
                if not hit:
                    err.append(f"{i}: grant {g} matches no row of weapons.csv")
                for w in hit:
                    if w["research"] != i:
                        err.append(f"{i}: {w['id']} is unlocked by {w['research']} in weapons.csv")
            if kind in ("stock", "item") and not item_known(args[0]) and args[0] not in known_items:
                err.append(f"{i}: grant {g}: no such item")
            if kind == "research" and "Repeatable" in str(inherited(f"ST-::-masters/projects/research/{r['master']}.json", "ProjectMeta")):
                err.append(f"{i}: grant {g}: finishing a repeatable project again would add the bonus twice")
            if kind == "code" and not any(i in p.read_text(encoding="utf-8-sig") for p in [*(MODS / WORK_MOD / "src").rglob("*.cs"), *(MODS / WORK_MOD / "assembly" / "common").glob("*.json")]):
                warn.append(f"{i}: its reward is code (module {args[0]}), and no file in mods/{WORK_MOD}/src or assembly/common names the project yet")
            if kind == "damage" and args[0] not in species:
                err.append(f"{i}: grant {g}: no such species")
            real += 1
        promised = any(g.startswith("planned:") for g in split(r["grants"], ";"))
        if r is tree.by_id.get(i):
            kinds[r["slice"]]["real" if real else "planned" if promised else "opens"] += 1
        if not real and not groundwork and r["slice"] <= build and not on_hold(r):
            err.append(f"{i}: empty project in slice {r['slice']}: it has no reward that exists")
        elif not real and not promised and not on_hold(r) and len(opened_by[i]) < 2:
            err.append(f"{i}: dead project: grants nothing and opens {len(opened_by[i])} other project(s)")
        if tree.first[i] >= NEVER:
            err.append(f"{i}: unreachable")
        elif tree.first[i] > limit:
            err.append(f"{i}: opens on day {tree.first[i]} at the earliest, after day {limit} (slice {r['slice']})")
        lo, hi = CLOSED_DAYS.get(r["slice"], (NEVER, 0))
        if (r["points"] or r["slice"] == 5) and lo <= tree.first[i] <= hi:
            err.append(f"{i}: opens on day {tree.first[i]}; slice {r['slice']} may open nothing on days {lo}-{hi}")
        # nobody may lose a project for good because he missed one capture or one mission (a study of that captive itself may close)
        if tree.closes[i] < END_DAY and r["proof"] != "source":
            msg = f"{i}: closes for good after day {tree.closes[i]} for whoever missed {' + '.join(tree.lost_with(i))}"
            (info if i in MAY_CLOSE else err).append(msg + (f" ({MAY_CLOSE[i]})" if i in MAY_CLOSE else ""))
        # a study may not describe an enemy nobody can have met yet
        own = [parse_token(t)[1] for t in tokens(r) if re.match(r"~item/corpse/", t)] if r["proof"] == "source" else []
        own = [STUDY_OF[i]] if i in STUDY_OF else own
        met = max((tree.days[t][0] for t in own if t in tree.days), default=0)
        if tree.first[i] < met:
            err.append(
                f"{i}: opens on day {tree.first[i]}, but its enemy first appears on day {met}")
        # a project whose guns are superseded must hide with them, and nothing else may wait for it
        hides = reward_hides(r)
        if hides is not None and hides != {frozenset(g) for g in groups(r["hide_when"])}:
            err.append(f"{i}: hide_when must be " + (";".join("|".join(sorted(g)) for g in sorted(hides, key=sorted)) or "empty"))
        for t in tokens(r):
            if tree.by_id.get(t, {}).get("hide_when") and not r["hide_when"]:
                err.append(f"{i}: needs {t}, which can hide for good")
    c = tree.cycle()
    if c:
        err.append("cycle: " + " -> ".join(c))
    # every weapon row that names one of our projects must have it
    for w in weapons:
        if w["research"].startswith("xo_") and w["research"] not in tree.by_id:
            err.append(f"weapons.csv {w['id']}: research {w['research']} is not in the tree")
    # vanilla story untouched: no vanilla project may ask for one of ours, in data or in any patch we ship
    for k in tree.vanilla:
        for n in tree.refs(k):
            if n in tree.by_id:
                err.append(f"vanilla project {k} depends on {n}")
    for p in [q for m in (SHIPPING_MOD, WORK_MOD) for q in sorted((MODS / m / "template/strategy/projects").rglob("*"))]:
        stem = p.name.split(".")[0]
        if p.is_file() and "research" in p.parts + ("phases",) and stem in tree.vanilla and \
                any(i in p.read_text(encoding="utf-8", errors="replace") for i in ids):
            err.append(f"{p.relative_to(ROOT)}: changes vanilla project {stem} to depend on our tree")

    # ---- report
    print(f"tech tree: {len(tree.rows)} new projects on top of {sum(v['folder'] == 'research' for v in tree.vanilla.values())} vanilla research projects")
    vtotal = sum(v["points"] for v in tree.vanilla.values())
    vdead = [k for k, v in tree.vanilla.items() if v["folder"] == "research" and tree.first[k] >= NEVER]
    vopen = sum(v["points"] for k, v in tree.vanilla.items() if k not in vdead)
    print(f"{'slice':>5} {'new':>4} {'real':>5} {'planned':>8} {'lab points':>11} {'days':>6} {'% of vanilla':>13} {'coverage by day ' + str(END_DAY):>24}")
    total, cap = vopen, capacity(END_DAY)
    for s in SLICES:
        rs = [r for r in tree.rows if r["slice"] == s]
        pts = sum(r["points"] for r in rs)
        total += pts
        mid = lab_rate((ENTRY[s] + LIMIT[s]) // 2)
        print(f"{s:>5} {len(rs):>4} {kinds[s]['real']:>5} {len(rs) - kinds[s]['real']:>8} {pts:>11,} {pts / mid:>6.0f} {pts / vtotal:>12.0%} {min(1, cap / total):>24.0%}")
    ours = sum(r["points"] for r in tree.rows)
    print(f"real = at least one reward with a real id; planned = only promises, an error up to slice {build}")
    print(f"vanilla total {vtotal:,.0f} points ({vopen:,.0f} without {len(vdead)} projects that never open: {', '.join(sorted(vdead)) or '-'})")
    print(f"our total {ours:,} points; whole tree {vopen + ours:,.0f}; lab capacity to day {END_DAY} {cap:,.0f} [?] "
          f"= {cap / (vopen + ours):.0%} of the tree")
    deepest = max(tree.rows, key=lambda r: tree.depth[r["id"]] if tree.depth[r["id"]] < NEVER else 0)["id"]
    vbest = max((k for k in tree.vanilla if tree.depth[k] < NEVER), key=lambda k: tree.depth[k])
    print(f"longest chain no route avoids: {tree.depth[deepest]} ({' > '.join(tree.chain(deepest))}); vanilla: {tree.depth[vbest]} ({vbest})")
    routes = sum(1 for r in tree.rows if any(len(g) > 1 for g in main_gate(r)) or r["alt_routes"])
    print(f"projects with a choice of route: {routes}; tier steps: " +
          ", ".join(f"{p} {sum(r['proof'] == p for r in tree.rows)}" for p in ("mk1", "mk2", "mk3", "support", "source")))
    for i in ids:
        if CHAIN_MORE.get(i, MAX_CHAIN) < tree.depth[i] < NEVER:
            err.append(f"{i}: a chain may have {CHAIN_MORE.get(i, MAX_CHAIN)} projects with lab time; it has {tree.depth[i]}")
    if not c:
        mean = report_open(now, build)
        for d, m in mean.items():
            if m > OPEN_RULES.get(build, OPEN_DEFAULT)[1]:
                err.append(f"slices 1-{build}: {m:.1f} open projects on day {d}, the limit is a mean of {OPEN_RULES.get(build, OPEN_DEFAULT)[1]}")
            if m > OPEN_TABLE.get(build, {}).get(d, NEVER) + OPEN_NOISE:
                err.append(f"slices 1-{build}: {m:.1f} open projects on day {d}, the spec's table allows {OPEN_TABLE[build][d]}")
        over, reach = report_sim(tree, 100)
        err += over
        for name, k in HEADLINES.items():
            if k in ids and reach.get(k, 0) < HEADLINE_REACH:
                err.append(f"{name} ({k}) is reached in only {reach.get(k, 0):.0%} of campaigns, the rule is {HEADLINE_REACH:.0%}")
    if verbose:
        for r in tree.rows:
            print(f"  s{r['slice']} {r['id']:<30} day {tree.first[r['id']]:>3} depth {tree.depth[r['id']]:>2} opens {len(opened_by[r['id']]):>2}")
    for kind, lst in (("INFO", info), ("WARN", warn), ("ERROR", err)):
        for m in lst:
            print(f"{kind} {m}")
    print(f"{len(err)} errors, {len(warn)} warnings")
    return 1 if err else 0


def report_open(tree, upto, runs=200):
    """Mean and worst number of open projects with slices 1..upto loaded, instant ones not counted."""
    ids, days = campaign_ids(tree, upto), sorted({*OPEN_RULES.get(upto, OPEN_DEFAULT)[0], *OPEN_TABLE.get(upto, {})})
    res = [r[1] for r in simulate_all(tree, ids, range(runs), max(days) + 1)]
    print(f"open projects with slices 1-{upto}, {runs} runs, mean / worst [?]: " + ", ".join(
        f"day {d}: {sum(r[d] for r in res) / runs:.1f} / {max(r[d] for r in res)}" for d in days))
    return {d: sum(r[d] for r in res) / runs for d in days}


def report_sim(tree, runs):
    """Prints coverage, open projects and reach rates; returns (broken limits, {project: share of campaigns that finish it})."""
    ids = campaign_ids(tree, max(SLICES))
    whole = sum(tree.points[k] for k in ids if tree.first[k] < NEVER)
    res = simulate_all(tree, ids, range(runs))
    cover = [r[0] / whole for r in res]
    mean = {d: sum(r[1][d] for r in res) / runs for d in res[0][1]}
    print(f"{runs} simulated campaigns (random choice, random species) [?]: {min(cover):.0%}-{max(cover):.0%} of the lab points "
          f"finished by day {END_DAY}; open projects, mean / worst: " +
          ", ".join(f"day {d}: {mean[d]:.0f} / {max(r[1][d] for r in res)}" for d in (10, 30, 60, 90, 150, 200, 250, 300, 350)))
    reach = {k: sum(k in r[2] for r in res) / runs for k in ids}
    for title, group in ((f"reached by day {END_DAY}, at least {HEADLINE_REACH:.0%} wanted", HEADLINES), ("also", ALSO_SHOWN)):
        print(f"  {title}: " + ", ".join(f"{n} {reach.get(k, 0):.0%}" for n, k in group.items()))
    over, start = [], 0
    for until, limit in WHOLE_OPEN.items():
        bad = [d for d in mean if start < d <= until and mean[d] > limit]
        if bad:
            over.append(f"whole tree: up to {max(mean[d] for d in bad):.1f} open projects on days {bad[0]}-{bad[-1]}, the limit is a mean of {limit}")
        start = until
    return over, reach


# ================================================================ generate
def tref(ref):
    return {"$content": ref, "$t": "ar_Template"}


def comp(t, content):
    return {"$content": content, "$t": t}


def stores():
    return comp("MainBaseSlots", "Stores")


def geobases():
    return {"Group": "Xenonauts.Strategy.Components.GeoBaseGroup", "$t": "GEntitySe"}


def player():
    return {"Player": "xenonauts", "$t": "PlayerSe"}


def project_pq(pid, folder="research"):
    return {"Project": tref(f"ST-::-projects/{folder}/{pid}.json"), "Status": "Finished", "Variant": "Unlocks",
            "$t": "ProjectPq"}


def item_pq(token):
    # Quantity 0 = "a stack of it exists": stacks stay at 0 after sale or use, so evidence is never lost again [V code]
    return {"Selector": geobases(), "Quantity": 0, "Item": tref(f"ST-::-{token}.json"), "Consumes": False,
            "SlotType": stores(), "Variant": "Unlocks", "$t": "AggregateItemsPq"}


def logic(op, kids):
    return {"Operator": op, "Number": 0, "Children": kids, "Variant": "Unlocks", "$t": "LogicPq"}


def group_pq(group):
    items = [parse_token(t)[1] for t in group if parse_token(t)[0] == "item"]
    projects = [parse_token(t)[1] for t in group if parse_token(t)[0] == "proj"]
    kids = []
    if items:
        kids.append({"Operator": "Any", "Number": 0, "selector": player(), "prerequisites": [item_pq(t) for t in items],
                     "Variant": "Unlocks", "$t": "ADelegatePq"})
    kids += [project_pq(p) for p in projects]
    return kids[0] if len(kids) == 1 else logic("Any", kids)


def hide_pq(cell):
    """Hides the project (and re-locks it, [V code] ProjectSystem.UnlockProjects) once every any-of group is finished."""
    kids = [logic("Any", [project_pq(p, "engineering") for p in g]) for g in groups(cell)]
    return [logic("None", [logic("All", kids)])] if kids else []


def build_prerequisites(gates):
    """gates = [main, alt1, ...], each a list of any-of groups that are all needed."""
    if len(gates) == 1:
        return [group_pq(g) for g in gates[0]]
    return [logic("Any", [logic("All", [group_pq(g) for g in gate]) for gate in gates])]


def delta_range(component, value):
    return {"ComponentType": component, "OperationType": "Additive", "Minimum": 0.0, "MinimumRounding": "None",
            "Value": value, "ValueRounding": "None", "Maximum": 0.0, "MaximumRounding": "None", "$t": "DeltaRangeEffect"}


def stock_effects(items):
    if not items:
        return []
    inf = float("inf")
    return [{"selector": geobases(), "effects": [
        {"Quantity": inf, "Rounding": "None", "Item": tref(f"ST-::-{t}.json"), "SlotType": stores(), "$t": "DeltaItemEffect"}
        for t in items], "$t": "AManyDelegateEffect"},
        {"selector": {"Tag": "Xenonauts.Common.CampaignTag", "$t": "TaggedEntitySe"}, "effects": [
            {"Quantity": inf, "Item": tref(f"ST-::-{t}.json"), "SlotType": stores(), "$t": "AddItemToGeoBaseRequisitionEffect"}
            for t in items], "$t": "ADelegateEffect"}]


def grant_effects(r, ammo):
    stock = sorted(f"item/ammo/{a['id']}" for a in ammo if a["research"] == r["id"] and a["source"] != "vanilla")
    on_player, other = [], []
    for g in split(r["grants"], ";"):
        kind, _, rest = g.partition(":")
        a = rest.split(":")
        if kind == "stock":
            stock.append(a[0])
        elif kind == "item":
            other.append({"selector": geobases(), "effects": [
                {"Quantity": float(a[1]), "Rounding": "None", "Item": tref(f"ST-::-{a[0]}.json"), "SlotType": stores(),
                 "$t": "DeltaItemEffect"}], "$t": "AManyDelegateEffect"})
        elif kind == "damage":
            x = float(a[1])
            on_player.append({"Species": a[0], "Minimum": x, "Maximum": x, "Value": x, "$t": "DeltaSpeciesDamageModifiersEffect"})
        elif kind == "training":
            on_player.append(delta_range("Xenonauts.Strategy.Components.TrainingPointProduction", float(a[0])))
        elif kind == "op":
            on_player.append(delta_range("Strategy.Components.Ranges.OperationPoints", float(a[0])))
        elif kind == "funding":
            other.append({"selector": {"Targets": ["NorthAmerica", "WesternEurope", "Africa", "LatinAmerica", "SovietUnion",
                                                   "AsiaPacific"], "IncludeLostRegions": False, "$t": "RegionsSe"},
                          "effects": [delta_range("Xenonauts.Strategy.Components.FlatRelationsFunding", float(a[0]))],
                          "$t": "AManyDelegateEffect"})
        elif kind == "research":
            other.append({"selector": {"Target": tref("NL-::-global_variables/research_point_generation_multiplier.json"),
                                       "$t": "GlobalVariableEntitySe"},
                          "effects": [{"SourceSelector": {"$t": "IdentitySe"}, "TargetSelector": {"$t": "IdentitySe"},
                                       "UniqueKeyOverride": False,
                                       "Modifier": {"ComponentType": "Artitas.Components.FloatComponent",
                                                    "OperationType": "Additive", "Value": float(a[0]), "Precedence": 0,
                                                    "UniqueKey": False, "$t": "32"}, "$t": "EntityModifierEffect"}],
                          "$t": "ADelegateEffect"})
    if on_player:
        other.insert(0, {"selector": player(), "effects": on_player, "$t": "ADelegateEffect"})
    return stock_effects(stock) + other


def build_project(r, gates, ammo):
    parent = f"ST-::-masters/projects/research/{r['master']}.json"
    finished = grant_effects(r, ammo)
    fsm = {"TriggerEffects": {}, "EntryEffects": {"Finished": finished} if finished else {}, "ExitEffects": {},
           "Prerequisites": {}, "State": "Setup", "$t": "ProjectFSM"}
    c = [comp("Name", r["name"]), comp("Description", r["description"]),
         {"_min": 0.0, "_val": 0.0, "_max": float(r["points"]), "$t": "ProgressPoints"},
         comp("Prerequisites", build_prerequisites(gates) + hide_pq(r["hide_when"])), fsm]
    if inherited(parent, "LocalizableGUID"):  # an inherited translation would replace our plain text
        c.insert(0, comp("LocalizableGUID", []))
    return {"version": "0.1.0", "asset": {"Parent": tref(parent), "Name": r["id"], "_components": c, "$t": "4"}, "$t": "15"}


def usable_gates(r, exists, without=(), early=False):
    """Gates with only the items that exist now and the projects not in `without`; a route whose group runs empty is
    dropped. Also returns what was left out."""
    left_out, gates = [], []
    for gate in [main_gate(r)] + alt_gates(r):
        kept = []
        for g in gate:
            ok = [t for t in g if (parse_token(t)[1] not in without if parse_token(t)[0] == "proj" else exists(parse_token(t)[1]))]
            left_out += [t for t in g if t not in ok]
            kept.append(ok)
        if early:  # --early: written before the project it depends on; the need itself is left out until that exists
            kept = [g for g in kept if g]
        if all(kept) and kept:
            gates.append(kept)
    return gates, left_out


def required_items(sel, mod):
    """[(item, both, why, present)]: what the research of these rows refers to and vanilla does not have. Bodies, weapons,
    clips and armour need a ground-combat template as well as the strategy one."""
    need, ammo = {}, read_csv(BALANCE / "ammo.csv")
    weapons = read_csv(BALANCE / "weapons.csv")
    for r in sel:
        for t in tokens(r):
            if parse_token(t)[0] == "item":
                need.setdefault(parse_token(t)[1], f"gate of {r['id']}")
        for g in split(r["grants"], ";"):
            kind, _, rest = g.partition(":")
            if kind in ("stock", "item", "build"):
                need.setdefault(rest.split(":")[0], f"{kind} grant of {r['id']}")
            if kind == "weapon" and not any(fnmatch.fnmatch(w["id"], rest) for w in weapons):
                need.setdefault(f"item/weapon/{rest}", f"weapon grant without a row in weapons.csv, of {r['id']}")
            for w in weapons if kind == "weapon" else ():
                if fnmatch.fnmatch(w["id"], rest):
                    need.setdefault(f"item/weapon/{w['id']}", f"weapon grant of {r['id']}")
        for c in ammo:
            if c["research"] == r["id"] and c["source"] != "vanilla":
                need.setdefault(f"item/ammo/{c['id']}", f"clip supply of {r['id']}")
    out = []
    for item, why in sorted(need.items()):
        sides = ["strategy"]
        if (VANILLA / f"template/strategy/{item}.json").exists():
            continue
        # soldiers use it or it lies on the ground: both sides. Captured alien guns (alien_x_weapon) and mutation serums (xo_serum_x) are stock only.
        if re.match(r"item/(corpse|weapon|ammo|armour)/", item) and not re.search(r"/alien_\w+_weapon$", item):
            sides.append("groundcombat")
        out.append((item, why, [s for s in sides if not (mod / f"template/{s}/{item}.json").exists()]))
    return out


@functools.lru_cache(None)
def engineering_texts(mod):
    return [p.read_text(encoding="utf-8-sig") for p in (mod / "template/strategy/projects/engineering").glob("*.json")]


def makes(text, item, mod):
    """Items and actors are named by path; aircraft by the type name in their profile (StartBuildAircraftEffect)."""
    if not item.startswith("aircraft/"):
        return f"{item}.json" in text
    built, profile = re.findall(r'"AircraftType":\s*"([^"]+)"', text), mod / f"template/strategy/{item}.json"
    return profile.exists() and any(f'"{b}"' in profile.read_text(encoding="utf-8-sig") for b in built)


def missing_projects(sel, mod):
    """weapon: and build: grants give nothing by themselves: an engineering project must ask for the research."""
    weapons, out = read_csv(BALANCE / "weapons.csv"), []
    for r in sel:
        for g in split(r["grants"], ";"):
            kind, _, rest = g.partition(":")
            items = [rest] if kind == "build" else [f"item/weapon/{w['id']}" for w in weapons if fnmatch.fnmatch(w["id"], rest)] \
                if kind == "weapon" else []
            out += [(i, r["id"]) for i in items if not any(
                f"projects/research/{r['id']}.json" in t and makes(t, i, mod) for t in engineering_texts(mod))]
    return out


def on_hold(r):
    return r["notes"].startswith("HOLD")


def cmd_needs(a):
    mod = MODS / a.mod
    sel = [r for r in rows(a.slice) if r["slice"] <= a.slice and not on_hold(r)]
    lst = required_items(sel, mod)
    for item, why, missing in lst:
        print(f"{'ok     ' if not missing else 'MISSING'} {item:<52} {why}{' (' + ', '.join(missing) + ')' if missing else ''}")
    eng = missing_projects(sel, mod)
    for item, rid in eng:
        print(f"MISSING engineering project that makes {item} and asks for {rid}")
    n = sum(1 for x in lst if x[2])
    print(f"{n} of {len(lst)} items and {len(eng)} engineering projects missing in mods/{a.mod}")
    return 1 if n or eng else 0


def plan(mod, sel, partial=False, scratch=False, log=print, early=None):
    """(files {path: template}, skipped {id: why}, problems). Nothing is written here."""
    ammo = read_csv(BALANCE / "ammo.csv")
    in_mod = {p.relative_to(mod / "template/strategy").with_suffix("").as_posix()
              for p in (mod / "template/strategy/item").rglob("*.json")}
    there = lambda t: (VANILLA / f"template/strategy/{t}.json").exists() or t in in_mod
    skipped = {r["id"]: "on hold: " + r["notes"][4:].strip(" :") for r in sel if on_hold(r)}
    sel = [r for r in sel if not on_hold(r)]
    problems = 0
    for r in sel:
        gaps = [f"{item} ({', '.join(m)}) missing: {why}" for item, why, m in required_items([r], mod) if m] + \
               [f"no engineering project makes {item} and asks for {rid}" for item, rid in missing_projects([r], mod)]
        reward = [g for g in gaps if ": gate of " not in g]
        if partial and not reward and all(g.startswith("planned:") for g in split(r["grants"], ";")) and r["grants"]:
            reward = ["only planned rewards: " + r["grants"]]
        if partial and reward:
            skipped[r["id"]] = "; ".join(reward)
        for g in gaps if not partial else ():
            log(f"{'WARN' if scratch else 'ERROR'} {r['id']}: {g}")
            problems += not scratch
    out = {}
    # a skipped project must not be named anywhere: drop it from any-of groups, skip what cannot do without it
    while True:
        gates = {r["id"]: usable_gates(r, there, set(skipped), bool(early and re.fullmatch(early, r["id"]))) for r in sel if r["id"] not in skipped}
        dead = {i for i, (g, _) in gates.items() if not g}
        if not dead:
            break
        for i in dead:
            need = sorted(set(gates[i][1]))
            skipped[i] = "needs " + ", ".join(need)
            if not partial:
                log(f"ERROR {i}: no usable route left, project skipped: {skipped[i]}")
                problems += 1
    for r in sel:
        if r["id"] in skipped:
            continue
        g, left_out = gates[r["id"]]
        if left_out:
            log(f"WARN {r['id']}: route left out for now: {', '.join(sorted(set(left_out)))}")
        for x in split(r["grants"], ";"):
            if x.startswith("planned:"):
                log(f"WARN {r['id']}: grants only planned content: {x[8:]}")
        d = out[f"{RESEARCH}/{r['id']}.json"] = build_project(r, g, ammo)
        # read back: the prerequisites must mean the same as the table row
        want = f_or([f_and([f_or([parse_token(t) for t in grp]) for grp in gate]) for gate in g])
        if not same_formula(want, f_and([parse_pq(x) for x in comps(d["asset"])["Prerequisites"]["$content"]])):
            log(f"ERROR {r['id']}: generated prerequisites do not match the table")
            problems += 1
    return out, skipped, problems


def the_way(tree):
    """Every project with lab time on any route to a headline tech, and these techs themselves."""
    way = set()
    for goal in HEADLINES.values():
        seen, todo = {goal}, [goal]
        while todo:
            for k in tree.refs(todo.pop()):
                if k in tree.formula and k not in seen:
                    seen.add(k)
                    todo.append(k)
        way |= {k for k in seen if tree.points[k] > 0}
    return way


# Said on a vanilla research project of the first days, which has only a translated text (no Description of its own): project -> (its text, ours after it)
VANILLA_MORE = {"cleaner_2": ("Interrogation of The General may help explain why he betrayed our organisation.",
                              "Take the next Cleaner leader or alien officer alive as well: Stun Batons are in the stores. Better weapons and armour need what such a prisoner knows.")}


def show_rewards(out, mod, table):
    """Says in the research list what the project itself gives (the player, 2026-12-25: "why the research if no unlocks?").
    Same source as the Xenopedia page, other words: there the work is done, here the player still decides."""
    import xo_pages as pages
    src, weapons, ammo = pages.Source([mod]), read_csv(BALANCE / "weapons.csv"), read_csv(BALANCE / "ammo.csv")
    for r in table:
        d = out.get(f"{RESEARCH}/{r['id']}.json")
        if not d:
            continue
        say = []
        for line in pages.reward_lines(r, src, weapons, ammo)[0]:
            kind, _, what = line.partition(": ")
            if what == "the ammunition for these weapons":
                continue
            say.append(f"You can then build: {what}" if kind == "Unlocks" else f"You get: {what}, unlimited supply" if kind == "Unlimited supply" else
                       f"You get: {what} for every base" if kind == "Delivered to every base" else line)
        if say:
            comps(d["asset"])["Description"]["$content"] += "\n\n" + "\n".join(say)
    return out


def show_way(out, tree):
    """Projects on the way to a headline tech stand at the top of the research list. No line says what they lead to: the player
    took that for the reward (2026-12-25)."""
    for k in sorted(the_way(tree)):
        if k in tree.by_id:
            d = out.get(f"{RESEARCH}/{k}.json")
            if d:
                d["asset"]["_components"].insert(-1, comp("SortOrder", WAY_SORT))
            continue
        if tree.vanilla[k]["folder"] != "research":
            continue
        c = comps(load(VANILLA / RESEARCH / f"{k}.json")["asset"])
        ops = []
        if k in VANILLA_MORE:
            if c.get("Description"):
                raise SystemExit(f"xo_tree: vanilla's {k} has a text of its own now: look at VANILLA_MORE")
            ops.append({"op": "add", "path": "/_components/-", "value": comp("Description", "\n\n".join(VANILLA_MORE[k]))})
            for n, g in enumerate((c.get("LocalizableGUID") or {}).get("$content", [])):
                if g["TargetComponent"].endswith(".DescriptionComponent"):  # its translation would replace the text
                    ops += [{"op": "test", "path": f"/_components/<LocalizableGUID>/$content/{n}/GUID", "value": g["GUID"]},
                            {"op": "remove", "path": f"/_components/<LocalizableGUID>/$content/{n}"}]
        ops.append({"op": "replace", "path": "/_components/<SortOrder>/$content", "value": WAY_SORT} if "SortOrder" in c else
                   {"op": "add", "path": "/_components/-", "value": comp("SortOrder", WAY_SORT)})
        ops.sort(key=lambda o: o["op"] != "test")  # a failed test must stop the patch before it writes
        out[f"{RESEARCH}/{k}.patch"] = {"$version": 1, "target": f"{RESEARCH}/{k}.json", "operations": ops}
    return out


def as_text(d):
    return json.dumps(d, indent=1, ensure_ascii=False) + "\n"


def mod_dir(name):
    mod = (MODS / name).resolve()
    if mod.parent != MODS.resolve() or not re.fullmatch(r"[a-z0-9_]+", name):
        raise SystemExit(f"xo_tree: '{name}' is not a mod folder name")
    if not (mod / "manifest.json").exists():
        raise SystemExit(f"xo_tree: mods/{name}/manifest.json missing — create it with `python tools/x2.py new {name}`")
    return mod


def without_texts(raw):
    """A research file or patch with its name, text and translation taken out: what is left decides how the game plays."""
    try:
        d = json.loads(raw)
    except ValueError:
        return raw
    if "operations" in d:
        said = ("Name", "Description")
        return [o for o in d["operations"] if not any(s in o["path"] for s in ("<Name>", "<Description>", "<LocalizableGUID>"))
                and not (isinstance(o.get("value"), dict) and o["value"].get("$t") in said)]
    d["asset"]["_components"] = [c for c in d["asset"]["_components"] if c["$t"] not in ("Name", "Description")]
    return d


def cmd_verify(a):
    mod = mod_dir(a.mod)
    out, _, problems = plan(mod, [r for r in rows(a.slice) if r["slice"] <= a.slice])
    if a.slice >= WAY_FROM:
        show_way(show_rewards(out, mod, rows(a.slice)), Tree(a.slice))
    differ = [rel for rel, d in out.items() if not (mod / rel).exists() or (mod / rel).read_bytes() != as_text(d).encode("utf-8")]
    extra = [p.name for p in (mod / RESEARCH).glob("xo_*.json") if f"{RESEARCH}/{p.name}" not in out]
    fixed, frozen = {}, a.mod != WORK_MOD
    if frozen:     # texts may be corrected after a freeze, gates and rewards may not
        for rel in differ:
            if (mod / rel).exists() and without_texts((mod / rel).read_text(encoding="utf-8")) == without_texts(as_text(out[rel])):
                fixed.setdefault(Path(rel).stem, "only its text")
    meant = [rel for rel in differ if Path(rel).stem in fixed]
    for rel in differ:
        print(f"INTENDED {Path(rel).stem}: {fixed[Path(rel).stem]}, fixed after the freeze" if rel in meant else f"DIFFERS {rel}")
    print(f"mods/{a.mod}: {len(out) - len(differ)} of {len(out)} research files of slices 1-{a.slice} identical to the table"
          + (f"; not in these slices: {', '.join(sorted(extra))}" if extra else ""))
    return 1 if len(differ) > len(meant) or problems else 0


def cmd_gen(a):
    mod = mod_dir(a.mod)
    if a.mod != WORK_MOD and not a.mod.startswith("_gen") and not a.dry_run:
        raise SystemExit(f"xo_tree: only mods/{WORK_MOD} is worked on, mods/{a.mod} is a frozen or released copy")
    sel = [r for r in rows(a.slice) if r["slice"] <= a.slice and not (a.exclude and re.search(a.exclude, r["id"]))]
    # only the generator's own scratch mods (_gen*) may have gaps
    out, skipped, problems = plan(mod, sel, a.partial, a.mod.startswith("_gen"), early=a.early if a.partial else None)
    if a.slice >= WAY_FROM:
        show_way(show_rewards(out, mod, rows(a.slice)), Tree(a.slice))
        mine = load(mod / GEN_MANIFEST).get("files", []) if (mod / GEN_MANIFEST).exists() else []
        for rel in (r for r in out if r.endswith(".patch") and (mod / r).exists() and r not in mine):
            print(f"ERROR {rel}: somebody else already patches this project")
            problems += 1
    if problems and not a.mod.startswith("_gen"):
        print(f"{problems} problem(s): nothing written")
        return 1
    for i, why in skipped.items():
        print(f"SKIP {i}: {why}")
    gm = mod / GEN_MANIFEST
    prev = load(gm).get("files", []) if gm.exists() else []
    stale = sorted(set(prev) - set(out))
    for rel in stale:
        print(("delete " if a.clean else "stale (use --clean) ") + f"mods/{a.mod}/{rel}")
    print(f"{'would write' if a.dry_run else 'writing'} {len(out)} research project(s) to mods/{a.mod}/{RESEARCH}/, {len(skipped)} skipped")
    if not a.dry_run:
        for rel, d in sorted(out.items()):
            p = mod / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(as_text(d), encoding="utf-8", newline="\n")
        for rel in stale if a.clean else []:
            if (mod / rel).exists():
                (mod / rel).unlink()
        keep = sorted(set(out) | (set() if a.clean else set(prev)))
        gm.write_text(json.dumps({"generator": "tools/xo_tree.py", "files": keep}, indent=1) + "\n", encoding="utf-8", newline="\n")
    if a.pages:  # Xenopedia; own module and own list of files, nothing above knows about it
        import xo_pages
        only = {r["id"] for r in rows(a.slice) if a.pages == "all" or str(r["slice"]) == a.pages}
        ids = {Path(rel).stem for rel in out} & only
        pages, pictures, gaps = xo_pages.plan(rows(a.slice), ids, [mod])
        for g in gaps:
            print(f"ERROR page {g}")
        texts = xo_pages.vanilla_texts() if a.pages == "all" and a.slice >= WAY_FROM else {}
        print(f"{'would write' if a.dry_run or gaps else 'writing'} {len(pages)} Xenopedia page(s), {len(pictures)} picture(s) and {len(texts)} corrected vanilla text(s)")
        if gaps:
            return 1
        if not a.dry_run:
            xo_pages.write(mod, pages | texts, pictures)
            problems += xo_pages.report(xo_pages.gate(mod, ids if a.pages != "all" else xo_pages.research_ids(mod), [mod]))
    return 1 if problems else 0


def same_formula(a, b):
    """Equal truth value for every combination of their atoms (up to 12 atoms, else 4,000 random ones)."""
    atoms = set()

    def walk(f):
        if f[0] in ("item", "proj"):
            atoms.add(f)
        elif f[0] in ("and", "or"):
            for x in f[1]:
                walk(x)
    walk(a)
    walk(b)
    atoms = sorted(atoms)

    def ev(f, on):
        return f in on if f[0] in ("item", "proj") else f[0] == "true" if f[0] in ("true", "false") else \
            (all if f[0] == "and" else any)(ev(x, on) for x in f[1])
    rng = random.Random(1)
    n = len(atoms)
    masks = range(2 ** n) if n <= 12 else (rng.getrandbits(n) for _ in range(4000))
    return all(ev(a, s) == ev(b, s) for s in ({x for i, x in enumerate(atoms) if m >> i & 1} for m in masks))


# ================================================================ show
def text_formula(f):
    if f[0] in ("item", "proj"):
        return f[1].replace("item/corpse/", "").replace("item/", "")
    if f[0] in ("and", "or"):
        return "(" + (" and " if f[0] == "and" else " or ").join(map(text_formula, f[1])) + ")"
    return f"day {f[1]}" if f[0] == "day" else f[0]


def cmd_show(a):
    t = Tree()
    if a.project not in t.formula:
        raise SystemExit(f"xo_tree: no project {a.project}")
    print(a.project, "-", text_formula(t.formula[a.project]))
    print(f"first day {t.first[a.project]}, depth {t.depth[a.project]}, {t.points[a.project]:,.0f} points")
    print("chain:", " > ".join(t.chain(a.project)))
    print("opens:", ", ".join(sorted(k for k in t.formula if a.project in t.refs(k))) or "-")
    if a.project in t.by_id:
        print("grants:", t.by_id[a.project]["grants"] or "-")
    return 0


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="xo_tree", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("check"); s.add_argument("-v", "--verbose", action="store_true")
    s.add_argument("--build", type=int, default=BUILD_SLICE)
    s.add_argument("--with", dest="laid_over", metavar="CSV::STEPS", help="as if these prepared changes were applied, e.g. changes.csv::8")
    s = sub.add_parser("apply", help="prepared changes into the table (without --write: only say what would change)")
    s.add_argument("changes"); s.add_argument("--step", required=True); s.add_argument("--write", action="store_true")
    s = sub.add_parser("needs"); s.add_argument("mod"); s.add_argument("--slice", type=int, required=True)
    s = sub.add_parser("gen"); s.add_argument("mod"); s.add_argument("--slice", type=int, required=True)
    s.add_argument("--clean", action="store_true"); s.add_argument("--dry-run", action="store_true"); s.add_argument("--exclude")
    s.add_argument("--partial", action="store_true")
    s.add_argument("--early", metavar="REGEX", help="with --partial: write these projects although one they need is held back")
    s.add_argument("--pages", nargs="?", const="all", metavar="N", help="also write the Xenopedia pages (tools/xo_pages.py); N = only those of slice N")
    s = sub.add_parser("pages", help="Xenopedia pages into a scratch folder, or their gate (tools/xo_pages.py)")
    s.add_argument("out", nargs="?"); s.add_argument("--slice", type=int, default=BUILD_SLICE); s.add_argument("--mod", default=WORK_MOD)
    s.add_argument("--also", default="", help="more mods whose items may be named"); s.add_argument("--check", action="store_true")
    s.add_argument("--selftest", action="store_true"); s.add_argument("--with", dest="laid_over", metavar="CSV::STEPS")
    s = sub.add_parser("verify"); s.add_argument("mod"); s.add_argument("--slice", type=int, required=True)
    s = sub.add_parser("show"); s.add_argument("project")
    s = sub.add_parser("dates"); s.add_argument("regex", nargs="?", default="")
    s = sub.add_parser("lab"); s.add_argument("--runs", type=int, default=200)
    s = sub.add_parser("open", help="mean / worst number of open projects per day with slices 1..N")
    s.add_argument("--slice", type=int, default=BUILD_SLICE); s.add_argument("--runs", type=int, default=300)
    s.add_argument("--days", default="150,180,210,230,240,250,260,270,290,300,320")
    a = p.parse_args()
    if getattr(a, "laid_over", None):
        os.environ[WITH] = a.laid_over
    if a.cmd == "apply":
        return cmd_apply(a)
    if a.cmd == "open":
        t, days = Tree(), [int(d) for d in a.days.split(",")]
        res = [r[1] for r in simulate_all(t, campaign_ids(t, a.slice), range(a.runs), max(days) + 1)]
        print(f"slices 1-{a.slice}, {a.runs} runs [?]: " + ", ".join(f"day {d}: {sum(r[d] for r in res) / a.runs:.1f} / {max(r[d] for r in res)}" for d in days))
        return 0
    if a.cmd == "check":
        return check(a.verbose, a.build)
    if a.cmd == "needs":
        return cmd_needs(a)
    if a.cmd == "pages":
        import xo_pages
        return xo_pages.cmd(a)
    if a.cmd == "verify":
        return cmd_verify(a)
    if a.cmd == "gen":
        return cmd_gen(a)
    if a.cmd == "show":
        return cmd_show(a)
    if a.cmd == "dates":
        for k, (d, src) in sorted(item_days().items(), key=lambda x: (x[1][0], x[0])):
            if re.search(a.regex, k):
                print(f"{d:>4}  {k:<48} {src}")
        return 0
    for d in (30, 87, 180, 250, 300, 360, 420):
        print(f"day {d}: {lab_rate(d - 1):,.0f} points/day, {capacity(d):,.0f} in total")
    report_sim(Tree(), a.runs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
