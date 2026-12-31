#!/usr/bin/env python3
"""xo_crews: scale enemy crews and place new enemies (stdlib only).

  python tools/xo_crews.py table MOD [REGEX]  vanilla vs new per file and difficulty gate; writes nothing
  python tools/xo_crews.py write MOD [REGEX]  write the patches (REGEX only filters the printed table)
  python tools/xo_crews.py roles MOD          write the role loadouts (ROLES) and their throwables; run `write` after it
  python tools/xo_crews.py check MOD          apply the patches on disk to vanilla in memory and verify them;
                                              also: every unit of a patched file has an actor
                                              and a loadout with existing items and fitting ammo of the gun's
                                              damage type, and its damage per
                                              turn stays in the band of BANDS around balance/crew_baseline.json
  python tools/xo_crews.py early MOD          totals per difficulty for the missions of January to June

  python tools/xo_crews.py power MOD BASE     damage per turn of every crew that differs between the two mods, per gate,
                                              and next to it the rise of the player's reference squad (SQUADS)
  python tools/xo_crews.py phases MOD         crew : squad ratio of every mission type and phase (MISSIONS, RATIO)
  python tools/xo_crews.py expect MOD REGEX   units of every matching crew file on Soldier difficulty (gate Normal), as the
                                              argument of the harness check `crew?` (docs/live-tests.md)

MOD = folder under mods/ (xo_overhaul = the installed release, _xo_next = the working copy).
Rule: docs/design/slice-1-spec.md, section "Crews". Input: reference/vanilla/data/common/template_producers
and balance/enemies.csv (new-enemy rows; `file` is relative to template_producers, `slice` is the first slice
with the row, `until` the last one, empty = still in use; to change a shipped row, close it and add a new one). Output: one .patch per file under mods/MOD/data/common/template_producers. This tool owns that
folder: `write` also removes patches there that the rule no longer produces.

Rows with additive = swap turn every vanilla entry of `replaces` (species.rank) in the file into species.rank of
the row, with its default loadout; quantity, gate and target stay the entry's own (leave those columns empty).
Rows with additive = arm give vanilla entries another loadout: those with the row's gate and target whose unit and
present loadout are `replaces` (species.rank:last part of the loadout name, `default` if the entry names none).
Rows with additive = one turn `quantity` single units into species.rank of the row with its loadout, after all other rows:
donors are the units that then have the row's gate and target and are `replaces` (written as for arm). Heads per gate and
target stay the same. The entry with the most units gives first; an entry that has only one left is changed in place.

Roles (grenadier, flash, smoke, mixed) have no rows in enemies.csv: role_rows() derives them as `one` rows
from the finished crew, in the crews of ROLE_CREWS only and only in a mod that has the role items (`roles MOD`), so frozen copies stay as
they are. Earlier crews keep what they carry: "early" ends for a species when its line begins to bring grenades in vanilla.

A gate reads "this setting or harder", so gates add up: Increased = Reduced + Normal + Increased.
Each gate's eligible total becomes ceil(multiplier * total). Every entry gets the floor of its share;
the units left over go to General entries first, then by largest remainder, then by file order.
New enemies: rows with additive = yes come on top of the scaled crew. Rows with additive = no REPLACE scaled
units: the gate keeps its total, and each new unit takes one unit that scaling added (General entries first,
largest gain first; only units named in `replaces`, as species.rank, if that column is filled). No entry drops below its vanilla quantity; a gate without enough added units is an error.
All `test` ops come first: the game drops the rest of a patch at the first failed test, so a patch
applies completely or not at all.
"""
import csv
import json
import re
import sys
from collections import Counter
from functools import lru_cache
from fractions import Fraction
from pathlib import Path
from statistics import median

from xo_officers import on_chance, requests
from xo_power import hits_per_turn, hurt, reach, value

ROOT = Path(__file__).resolve().parent.parent
SLICE = 9  # the crew table is complete: every copy of the overhaul stands at the last slice
VANILLA = ROOT / "reference" / "vanilla"
REL = "data/common/template_producers"
SRC = VANILLA / REL
MOD = OUT = MAX_SLICE = None  # set by use()
ENEMIES = ROOT / "balance" / "enemies.csv"

CREW_MULT = Fraction(7, 4)
REINFORCEMENT_MULT = Fraction(3, 2)
# Every vanilla reinforcement entry targets Spawn/Spawn1-3/Spawner1-4, which the spec lists under "never
# scale". True (shipped in slice 1) lifts that one exclusion, only in files named *reinforcements*; with
# False, REINFORCEMENT_MULT has nothing to act on.
SCALE_REINFORCEMENT_SPAWNS = True

SCALE_TARGETS = {"General", "Defender", "Patroller", "CommanderGuard", "Defend", "Level2_Defender", "Level2_Patroller"}
SPAWN_TARGET = re.compile(r"Spawn(er)?\d*")
NEVER_SPECIES = {"human", "spawner", "eternal", "mentarch"}
NEVER_RANKS = {"commander", "leader", "archon", "vip", "sentrygun"}
NEVER_FILES = re.compile(r"mission_crews/abduction_tube_civilian|components/(xenonaut_soldier|friendly_vip\^journalist"
                         r"|enemy_vip.*|cleaner_vip|extractitem_cleanerfacility)")
COMMAND_RANKS = {"commander", "leader", "archon", "vip"}
COMMAND_TARGETS = {"Commander", "CommanderNoncom", "VIP"}
# Units with the item in their loadout, all gates of a file together: the first pattern that matches the file counts, else none.
# A crew file does not know the date, so only files whose mission starts on day 130 (or 241) or later may have one (or two).
BEACON, BEACONS = "alien_beacon", (
    (re.compile(r"/crew_(cruiser|harvester|battleship|terror\^tier_[567])\^(psyon|sebillian|wraith)"), 2),
    (re.compile(r"/crew_(observer|abductor|terror\^tier_[0134])\^(psyon|sebillian|wraith)|/abduction_tier4_(psyon|sebillian|wraith)"), 1))
CLOUDS, CLOUD_CREWS = ("alien_grenade_acid", "alien_grenade_blood", "alien_grenade_smoke"), (
    (re.compile(r"/crew_(abductor|cruiser|harvester|battleship|terror\^tier_[3-7])\^(psyon|sebillian|wraith)|/abduction_tier4_(psyon|sebillian|wraith)"), 1),)
ONE_PER_CREW = ("xo_chieftain", "xo_praetor", "general")  # part of the loadout name (general = Psion Master); all gates of a file together may place at most one
# Spawn points inside each UFO, fewest of its interiors (each holds one unit); counted in
# template/groundcombat/blueprints/common/ufos/exports/ufo_*. General units start outside or on any free point.
POINTS = {"scout": {"Commander": 7, "Noncombatant": 2, "Patroller": 7},
          "destroyer": {"Commander": 3, "Defender": 8, "Noncombatant": 4, "Patroller": 9},
          "observer": {"Commander": 4, "Defender": 11, "Noncombatant": 17, "Patroller": 16},
          "abductor": {"Commander": 11, "Defender": 6, "Noncombatant": 3, "Patroller": 9, "Level2_Defender": 9,
                       "Level2_Noncombatant": 7, "Level2_Patroller": 9},
          "cruiser": {"Commander": 5, "Defender": 10, "Noncombatant": 11, "Patroller": 11},
          # Defender, Commander* and the Level2 types are missing in one of its two interiors (then: any free point)
          "harvester": {"Commander": 10, "CommanderGuard": 10, "CommanderNoncom": 9, "Defender": 47, "Noncombatant": 24,
                        "Patroller": 16, "Level2_Defender": 26, "Level2_Noncombatant": 25, "Level2_Patroller": 9},
          "battleship": {"Commander": 9, "CommanderGuard": 25, "Defender": 70, "Patroller": 8}}  # no General, no Noncombatant
POWER = {"tiles": 15, "armour": 20}  # `power` and `check` up to slice 4: the target; the measure itself is tools/xo_power.py
# From slice 5 on crews shoot at what the squad wears that day: ((armour, penetration reduction, share), ...). An alien gun
# keeps max(0, penetration - reduction), as SingleTargetDamage does. At armour 20 a Dark gun would look hardly better than
# a Fusion gun; against these suits it does about twice the damage.
SUITS = {"tactical, Warden": ((6, 0, 1), (14, 5, 2)),
         "Warden, Guardian": ((14, 5, 1), (20, 10, 2)),
         "Guardian v2, Direwolf, Colossus": ((25, 12, 3), (24, 12, 2), (50, 20, 1)),
         "Alphawolf, Ripper, Colossus v2": ((30, 20, 4), (40, 20, 1), (80, 20, 1)),
         "Sentinel, Vanguard, Warder, 4 Devastators, 2 Droids MK3": ((30, 20, 6), (34, 20, 6), (40, 30, 6), (95, 60, 4), (32, 0, 2)),
         "Warder, Paragon, 4 Devastators, 2 Droids MK3": ((40, 30, 9), (48, 40, 9), (95, 60, 4), (32, 0, 2))}
SUIT_NAMES = list(SUITS)
BASE = ROOT / "balance" / "crew_baseline.json"  # damage per turn of every crew as it was before the last slice, {file: one number per gate}: `check` measures against it
BAND = (-0.05, 0.15)  # allowed change of a crew's damage per turn against BASE
LATE = {4: re.compile(r"/(crew_cruiser|crew_harvester|crew_alien_base(?=\^(large|medium)\^)|crew_terror\^tier_[45])\^")}  # the crews
# that must keep up with SQUADS. Small bases are not among them: they come from day 149, before Rail and Sonic (Cruisers
# start on day 241), so the player's rise is not there yet; they only get one interesting gun and a narrow band.
SMALL = re.compile(r"/crew_alien_base\^(small|supply\^small)\^")
FINALE = re.compile(r"/(crew_battleship|crew_terror\^tier_[67])\^|/uoo_(bridge|dataraid)\.|/uoobridge_reinforcements|/reinforcements_uoo_bridge|/endgame_")
PHASE3 = re.compile(r"/(crew_terror\^tier_[013]\^|crew_(observer|abductor)\^|crew_alien_base\^small\^|abduction_tier4)")  # raised to keep pace
# Slice 6: a Lance carrier hurts machines and does less to soldiers, so every crew may lose a little; a Goliath or a Walker
# raises its crew. The drone crew of a base is small: one Goliath for one drone moves it a lot, the base as a whole little.
DRONES = re.compile(r"/crew_alien_base\^(medium|large)\^tertiary\^cyberdrone")
GIANTS = re.compile(r"/crew_(abductor|cruiser|harvester|battleship)\^|/crew_terror\^tier_[4-7]\^|/abduction_tier5|/crew_alien_base\^(medium|large)\^primary|/uoo_bridge\.|/endgame_crew")
BANDS = {4: [(SMALL, (0, 0.12)), (LATE[4], (0, 0.30))], 5: [(FINALE, (0, 0.35)), (PHASE3, (0, 0.50))],
         6: [(DRONES, (0, 0.80)), (GIANTS, (-0.08, 0.30)), (re.compile("."), (-0.08, 0.15))],
         8: [(re.compile("."), (-0.10, 0.10))],
         9: [(re.compile(r"/crew_terror\^tier_[67]\^"), (0, 0.10)),
             (re.compile(r"/crew_abductor\^sebillian\."), (-0.01, 0)),  # its Chieftain on every setting, for the easiest one
             (re.compile("."), (0, 0))]}  # crews with a band of their own; the first match counts
NO_CEILING = {3: {"mission_crews/ufos/crew_observer^mantid.json"}}  # the floor still applies. `power` ignores melee and
# the live biter every biter hit spawns, which is most of this crew's damage
SQUADS = {4: ((20, ("mag", "pulse"), 3), (24, ("rail", "sonic"), 1))}  # before, after: seats, weapon branches, MK
SQUAD_LEAD = 0.10  # the LATE crews must rise, in the median, to within this of the squad, and not above it
SQUAD_CLASSES = ("rifle", "smg", "shotgun", "sniper", "heavy", "minigun", "cannon")  # equal shares, better branch of each
SOLDIER = {"accuracy": 65, "time_units": 60}
# Rises hide where the two sides stand, so from slice 5 on the ratio decides: a crew's damage per turn : the squad's, median
# of all variants and settings of a phase. The squad of a mission has the guns in hand (opening day + 15 per MK) and the
# seats of the day the mission first appears. A base = primary + secondary + tertiary crew (vanilla sends all three).
MISSIONS = (  # phase, name, day, files (a base: its size)
    ("1", "month 1-3 raids", 23, r"/crew_(rescue_soldiers|cleaner_ambush|dataraid_month2|eliminatevip_month2|extractvip)"),
    ("2", "Scout, first", 45, r"/crew_scout_phase1\^"), ("2", "eliminate VIP", 67, r"/crew_eliminatevip_month3"),
    ("2", "Destroyer, first", 73, r"/crew_destroyer_phase1\^"), ("2", "abduction, doomsday", 80, r"/abduction_doomsday"),
    ("2", "Destroyer", 92, r"/crew_destroyer\^"), ("2", "Scout", 92, r"/crew_scout\^"), ("2", "abduction 2", 123, r"/abduction_tier2"),
    ("3", "terror 0", 130, r"/crew_terror\^tier_0\^"), ("3", "terror 1", 145, r"/crew_terror\^tier_1\^"),
    ("3", "Observer", 145, r"/crew_observer\^(?!mantid)"),  # its Mantid crew bites; the measure does not see that
    ("3", "small base", 149, "small"), ("3", "Abductor", 194, r"/crew_abductor\^"), ("3", "terror 3", 207, r"/crew_terror\^tier_3\^"),
    ("3", "abduction 4", 215, r"/abduction_tier4"),
    ("4", "terror 4", 207, r"/crew_terror\^tier_4\^"), ("4", "Cruiser", 241, r"/crew_cruiser\^"), ("4", "terror 5", 257, r"/crew_terror\^tier_5\^"),
    ("4", "Harvester", 274, r"/crew_harvester\^"), ("4", "medium base", 281, "medium"), ("4", "large base", 330, "large"),
    ("5", "Battleship", 300, r"/crew_battleship\^"), ("5", "terror 6", 328, r"/crew_terror\^tier_6\^"), ("5", "terror 7", 386, r"/crew_terror\^tier_7\^"),
    ("endgame", "part 1", 320, r"/endgame_crew\."), ("endgame", "part 2", 320, r"/endgame_crew_part2"),
    ("bridge", "UOO bridge, without waves", 290, r"/uoo_bridge\."))
PHASE_SUITS = {"1": 0, "2": 1, "3": 2, "4": 3, "5": 4, "bridge": 4, "endgame": 5}
IN_HAND = (("ballistic", "v1", 0), ("division", 1, 22), ("laser", "v1", 60), ("division", 2, 75), ("laser", "v2", 75), ("pulse", 1, 145),
           ("pulse", 2, 160), ("mag", 1, 160), ("division", 3, 175), ("laser", 3, 175), ("mag", 2, 175), ("pulse", 3, 190), ("mag", 3, 190),
           ("rail", 1, 209), ("rail", 2, 224), ("sonic", 1, 230), ("sonic", 2, 245), ("sonic", 3, 260), ("antimatter", 1, 289),
           ("rail", 3, 302), ("antimatter", 2, 304), ("antimatter", 3, 319))
SEATS = ((0, 16), (130, 20), (215, 24))  # from day; the UOO teleporter always takes 20
# Machines of slice 6 (balance/hulls.csv): each takes a seat of the squad from the day of the ship that first meets it.
HULLS = ((73, ("xo_tank_hunter",) * 2), (194, ("xo_tank_scimitar",) * 2 + ("xo_mech_spiritwolf",) * 2),
         (241, ("xo_tank_siege",) * 2 + ("xo_mech_timberwolf",) * 2), (320, ("xo_tank_siege",) * 2 + ("xo_mech_ursa",) * 2))
SPREAD = 0.10  # from slice 6 on: the ratios of all judged phases stay this close to each other
RATIO = {"3": ("2", 0.90, None), "4": ("3", 1.0, 1.10), "5": ("3", 1.0, 1.10), "endgame": ("3", 1.0, 1.10)}  # phase: lowest and highest share of
# another phase's ratio. The bridge is not judged: its four waves come on top.
BROOD = 3  # Broodlings a dead Brood Mother leaves. 0 = fallback, if that fails in game: she leaves none and the rows with
BROOD_ROWS = "xo_broodling_beside"  # this id come into use, two Broodlings for each Mother; then run `write`
MOTHER = "template/groundcombat/actor/combatant/reaper/default/elite/default.json"
GATES = ["Reduced", "Normal", "Increased", "Excessive"]
ALWAYS = "Always"  # entries without a difficulty gate
EARLY = [("1 Jan   ATLAS base reclaim", "mission_crews/cleaner/atlas_base_reclaim.json"),
         ("8 Jan   Secton abduction", "mission_crews/abduction/abduction_sectons.json"),
         ("15 Jan  rescue soldiers", "mission_crews/cleaner/crew_rescue_soldiers.json"),
         ("24 Jan  Cleaner ambush", "mission_crews/cleaner/crew_cleaner_ambush_month1.json"),
         ("24 Jan  or data raid", "mission_crews/cleaner/crew_dataraid_month1.json"),
         ("1 Feb   second abduction", "mission_crews/abduction/abduction_second.json"),
         ("8 Feb   eliminate VIP", "mission_crews/cleaner/crew_eliminatevip_month1.json"),
         ("8 Feb   or extract VIP", "mission_crews/cleaner/crew_extractvip_month1.json"),
         ("15 Feb  Scout (sectons)", "mission_crews/ufos/crew_scout_phase1^psyon.json"),
         ("15 Feb  or Scout (mantids)", "mission_crews/ufos/crew_scout_phase1^mantid.json"),
         ("14 Mar  1st Destroyer (psy)", "mission_crews/ufos/crew_destroyer_phase1^psyon.json"),
         ("14 Mar  1st Destroyer (seb)", "mission_crews/ufos/crew_destroyer_phase1^sebillian.json"),
         ("2 Apr   Destroyer (psyon)", "mission_crews/ufos/crew_destroyer^psyon.json"),
         ("2 Apr   Destroyer (sebill.)", "mission_crews/ufos/crew_destroyer^sebillian.json"),
         ("2 Apr   Destroyer (wraith)", "mission_crews/ufos/crew_destroyer^wraith.json"),
         ("3 May   abd. tier2 (sebill.)", "mission_crews/abduction/abduction_tier2_sebillian.json")]


def use(mod):
    global MOD, OUT, MAX_SLICE
    MOD, MAX_SLICE = ROOT / "mods" / mod, SLICE
    OUT = MOD / REL


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def optional(v):
    """False | {"&v": x} | {"Value": x, "IsSet": bool} -> x or None."""
    if isinstance(v, dict):
        if "&v" in v:
            return v["&v"]
        return v["Value"] if v.get("IsSet") else None
    return v or None


def id_map(node, out=None):
    out = {} if out is None else out
    for v in (node.values() if isinstance(node, dict) else node if isinstance(node, list) else ()):
        id_map(v, out)
    if isinstance(node, dict) and "$id" in node:
        out[node["$id"]] = node
    return out


def entries(doc):
    """One dict per crew entry. Raises on any layout this tool was not written for."""
    ids, out = id_map(doc), []
    deref = lambda n: ids[n["$ref"]] if "$ref" in n else n
    for i, item in enumerate(doc["asset"]["value"]):
        v = item["Value"]
        if v["$t"] == "153":
            gate, unit, path = ALWAYS, v, f"/value/{i}/Value"
        else:
            ((cond, wrap),) = v["value"]
            (pq,) = cond["prerequisites"]
            setting = deref(pq["DifficultySetting"])
            key = setting["Key"]  # a plain path string, or an object holding one
            key = key if isinstance(key, str) else deref(key)["$content"]
            if (v["$t"], cond["$t"], cond["Operator"], pq["$t"], pq["Quantifier"]) != (
                    "154", "ADelegatePq", "All", "DiffSettingPq", "OrHarder") \
                    or not key.endswith("/enemy_quantity"):
                raise ValueError(f"entry {i}: unknown gate layout")
            gate, unit, path = deref(setting["Value"])["$content"], wrap["Value"], f"/value/{i}/Value/value/0/1/Value"
        q = unit["quantity"]
        if gate not in GATES + [ALWAYS] or set(q) != {"_min", "_val", "_max"} or len(set(q.values())) != 1 \
                or q["_val"] != int(q["_val"]):
            raise ValueError(f"entry {i}: unknown gate or quantity {gate} {q}")
        out.append({"i": i, "gate": gate, "path": path, "unit": unit, "q": int(q["_val"]), "species": unit["species"],
                    "rank": unit["rank"], "target": optional(unit["spawnRegionTarget"]),
                    "role": optional(unit["squadCombatRole"]), "actor": optional(unit["actorDataRef"])})
    return out


def is_reinforcement(rel):
    return "reinforcements" in rel.rsplit("/", 1)[-1]


def multiplier(rel):
    return REINFORCEMENT_MULT if is_reinforcement(rel) else CREW_MULT


def eligible(rel, e):
    target_ok = e["target"] in SCALE_TARGETS or (
        SCALE_REINFORCEMENT_SPAWNS and is_reinforcement(rel) and SPAWN_TARGET.fullmatch(e["target"] or ""))
    return bool(target_ok and not NEVER_FILES.match(rel) and e["species"] not in NEVER_SPECIES
                and e["rank"] not in NEVER_RANKS and not e["actor"] and e["q"] > 0 and e["role"] != "parent")


def is_command(e):
    return e["rank"] in COMMAND_RANKS or e["species"] == "mentarch" or e["target"] in COMMAND_TARGETS


def scaled(rel, es):
    """{entry index: new quantity} for every eligible entry."""
    new, mult = {}, multiplier(rel)
    for gate in GATES + [ALWAYS]:
        group = [e for e in es if e["gate"] == gate and eligible(rel, e)]
        if not group:
            continue
        old = sum(e["q"] for e in group)
        total = -(-old * mult // 1)
        share = {e["i"]: Fraction(e["q"] * total, old) for e in group}
        new.update({i: int(s) for i, s in share.items()})
        order = sorted(group, key=lambda e: (e["target"] != "General", -(share[e["i"]] % 1), e["i"]))
        for e in order[:total - sum(int(s) for s in share.values())]:
            new[e["i"]] += 1
    return new


def replaces(r):
    return r["additive"] == "no"


def is_swap(r):
    return r["additive"] == "swap"


def swapped(rel, es, rows):
    """{entry index: (species, rank)} of the entries that a swap row turns into another unit."""
    out = {}
    for r in filter(is_swap, rows):
        hits = [e["i"] for e in es if f"{e['species']}.{e['rank']}" == r["replaces"]]
        if not hits:
            raise ValueError(f"{rel}: swap row {r['id']} finds no {r['replaces']}")
        out.update({i: (r["species"], r["rank"]) for i in hits})
    return out


def is_arm(r):
    return r["additive"] == "arm"


def tail(ref):
    return re.search(r"([^^\"]+)\.json", json.dumps(ref)).group(1) if ref else "default"


def loadout_tail(e):
    return tail(optional(e["unit"]["loadout"]))


def is_one(r):
    return r["additive"] == "one"


def is_role(r):
    return r["id"].startswith("xo_role_")


def ones(rel, es, new, swap, arm, rows):
    """Carry out the `one` rows on the finished crew: changes new, swap and arm in place, returns the rows of the added
    entries (copies). An entry is changed in place only if nothing else in the file refers to its loadout."""
    added = [dict(r) for r in rows if not (is_swap(r) or is_arm(r) or is_one(r))]
    for r in filter(is_one, rows):
        load_name = r["loadout"] or default_loadout(r)
        for _ in range(int(r["quantity"])):
            pool = []
            for e in es:
                name = arm[e["i"]].split("^")[-1] if e["i"] in arm else "default" if e["i"] in swap else loadout_tail(e)
                n = new.get(e["i"], e["q"])
                fixed = e["i"] not in arm and '"$id"' in json.dumps(e["unit"]["loadout"])
                if (e["gate"], e["target"], f"{e['species']}.{e['rank']}:{name}") == (r["gate"], r["target"], r["replaces"]) \
                        and not e["actor"] and n > (1 if fixed else 0):
                    pool.append((-n, 0, e["i"], e))
            for k, a in enumerate(added):
                name = (a["loadout"] or default_loadout(a)).split("^")[-1]
                if (a["gate"], a["target"], f"{a['species']}.{a['rank']}:{name}") == (r["gate"], r["target"], r["replaces"]) \
                        and not a.get("new"):
                    pool.append((-int(a["quantity"]), 1, k, a))
            if not pool:
                raise ValueError(f"{rel} {r['gate']}: one row {r['id']} finds no {r['replaces']} at {r['target']}")
            n, kind, i, donor = min(pool, key=lambda p: p[:3])
            if kind == 0 and n == -1 and donor["unit"]["group"] == r["group"]:
                swap[i], arm[i] = (r["species"], r["rank"]), load_name
                donor.update(species=r["species"], rank=r["rank"])
                continue
            if kind == 0:
                new[i] = -n - 1
            elif n == -1:
                added.remove(donor)
            else:
                donor["quantity"] = str(-n - 1)
            keep = {"unit": donor["unit"]} if is_role(r) and kind == 0 else {}  # a role changes the loadout, not his orders or his squad
            added.append({**r, "quantity": "1", "loadout": load_name, "new": True, **keep})
    return added


def armed(rel, es, rows):
    """{entry index: loadout name} of the entries that an arm row equips anew (before any row changed them)."""
    out = {}
    for r in filter(is_arm, rows):
        hits = [e["i"] for e in es if (e["gate"], e["target"]) == (r["gate"], r["target"]) and not e["actor"]
                and f"{e['species']}.{e['rank']}:{loadout_tail(e)}" == r["replaces"]]
        if not hits or set(hits) & set(out) or '"$id"' in json.dumps([es[i]["unit"]["loadout"] for i in hits]):
            raise ValueError(f"{rel} {r['gate']}: arm row {r['id']} finds no free {r['replaces']}")
        out.update({i: r["loadout"] for i in hits})
    return out


def make_room(rel, es, new, rows):
    """Take one scaled-up unit out of `new` for every unit that a replacing row brings in."""
    for r in filter(replaces, rows):
        for _ in range(int(r["quantity"])):
            donors = [e for e in es if e["gate"] == r["gate"] and e["rank"] != "officer" and new.get(e["i"], 0) > e["q"]
                      and r["replaces"] in ("", f"{e['species']}.{e['rank']}")]
            if not donors:
                raise ValueError(f"{rel} {r['gate']}: scaling adds no unit that {r['id']} can replace")
            new[min(donors, key=lambda e: (e["target"] != "General", e["q"] - new[e["i"]], e["i"]))["i"]] -= 1


def default_loadout(e):
    return f"{e['species']}^{e.get('group') or e['unit']['group']}^{e['rank']}^default"


def enemy_rows():
    rows = {}
    with open(ENEMIES, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if not int(r["slice"]) <= MAX_SLICE <= int(r["until"] or MAX_SLICE):
                continue
            if r["additive"] not in ("yes", "no", "swap", "arm", "one"):
                sys.exit(f"enemies.csv {r['id']}: additive must be yes, no, swap, arm or one")
            if r["id"] == BROOD_ROWS and BROOD:
                continue
            if (r["gate"] not in GATES and not is_swap(r) and not (is_arm(r) and r["gate"] == ALWAYS)) or not (SRC / r["file"]).exists():
                sys.exit(f"enemies.csv {r['id']}: unknown gate '{r['gate']}' or file '{r['file']}'")
            for rel in (f"template/groundcombat/actor/combatant/{r['species']}/{r['group']}/{r['rank']}/default.json",
                        f"template/strategy/loadout/combatant/{r['loadout'] or default_loadout(r)}.json"):
                if not (MOD / rel).exists() and not (VANILLA / rel).exists():
                    sys.exit(f"enemies.csv {r['id']}: missing {rel} (the game aborts or skips such a unit)")
            rows.setdefault(r["file"], []).append(r)
    if has_roles():
        for rel in filter(ROLE_CREWS.search, ("/" + f for f in vanilla_files())):
            rel = rel[1:]
            more = role_rows(rel, rows.get(rel, []))
            if more:
                rows[rel] = rows.get(rel, []) + more
    return rows


# ---------------------------------------------------------------- roles
ROLE_MARK = "template/strategy/item/weapon/alien_grenade_flash.json"  # a mod with this file has roles
# Day of a file = first timeline wave that draws it. Left as they are: every crew before day 92 (Sebillians of day 73 and 80 have
# vanilla's 30 % poison grenade and nothing more), and the Destroyers of day 92 and the abduction of day 123 whose Wraith or Psyon line throws nothing.
ROLE_CREWS = re.compile(
    r"/crew_(destroyer|scout)\^sebillian\."                 # day 92
    r"|/abduction_tier2_(sebillian|wraith)\."               # day 123
    r"|/crew_terror\^|/abduction_tier[345]_|/crew_alien_base\^|/crew_(observer|abductor|abductor_flightcrew|cruiser|harvester|battleship)\^"  # day 130 on
    r"|/reinforcements_uoo_|/uoo_|/uoobridge_|/endgame_"
    r"|/reinforcements_cleaner_3wave\.")                    # the only Cleaners with the plasma rifle; no vanilla mission names this file
ROLE_LINE = {(s, r) for s in ("sebillian", "wraith", "psyon") for r in ("soldier", "warrior", "elite", "praetorian")} | {("cleaner", "elite")}
ROLE_NOT = re.compile(r"lance|sniper|xo_(beacon|acid|blood|smoke|role)_|melee|shield")  # specialists keep to their trade
ROLES = (("grenadier", Fraction(1, 10)), ("flash", Fraction(1, 20)), ("smoke", Fraction(1, 20)), ("mixed", Fraction(1, 20)))  # of all heads
ROLE_HEADS = 40              # heads above this bring no further roles
ROLE_MOST = Fraction(1, 2)   # of the line (ROLE_LINE without ROLE_NOT) at most
SECOND = 0.5                 # chance of the second throwable, and of each of the three of a mixed man
ROLE_ITEMS = {  # id: (GC parent, name, what it changes)
    "alien_grenade_role_plasma": ("item/weapon/alien_grenade", "Alien Plasma Grenade", {}),
    "alien_grenade_role_fusion": ("item/weapon/alien_grenade_advanced", "Alien Fusion Grenade", {}),
    "alien_grenade_role_poison": ("item/weapon/alien_grenade_poisongas", "Alien Poison Grenade", {}),
    "alien_grenade_role_smoke": ("item/weapon/alien_grenade_smoke", "Alien Smoke Grenade", {}),
    "alien_grenade_flash": ("masters/item/alien_grenade", "Alien Flash Grenade", {"flash": True}),
    "xo_role_human_flash": ("item/weapon/grenade_flashbang", "Flashbang Grenade", {}),
    "xo_role_human_smoke": ("item/weapon/grenade_smoke", "Smoke Grenade", {"worth": 25.0}),  # vanilla's is worth 0 to the AI: never thrown
}
HUMAN_FRAG = "grenade_frag_local"  # vanilla: a frag grenade that leaves nothing behind


def has_roles():
    return (MOD / ROLE_MARK).exists()


def role_items():
    """{path: document}: the throwables of the roles. Nothing is recovered from them and they have no price, so they are no income."""
    tref = lambda c: {"$content": c, "$t": "ar_Template"}
    wrap = lambda name, parent, parts: {"version": "0.1.0", "asset": {"Parent": tref(parent), "Name": name, "_components": parts, "$t": "4"}, "$t": "15"}
    out = {}
    for n, (i, (parent, name, more)) in enumerate(ROLE_ITEMS.items()):
        plain = [{"$content": [], "$t": "LocalizableGUID"}, {"$content": name, "$t": "Name"}]
        parts = plain + [{"$content": [{"Elements": []}], "$t": "RecoveredItems"}]
        if more.get("flash"):  # numbers of vanilla's grenade_flashbang, looks of an alien grenade, its own flash on the blast (WeaponID)
            human = {c["$t"]: c for c in load(VANILLA / "template/groundcombat/item/weapon/grenade_flashbang.json")["asset"]["_components"]}
            body = {c["$t"]: c for c in load(VANILLA / "template/groundcombat/item/weapon/alien_grenade_poisongas.json")["asset"]["_components"]}
            parts += [human[k] for k in ("Damage", "DamageVector", "SuppressionDamage", "WeaponID", "TooltipReference", "GCItemMeta")]
            parts += [body["Prototype"], body["Portrait"], {"$content": "An alien grenade that does no harm but suppresses everyone near the blast.", "$t": "Description"}]
        if "worth" in more:
            vector = json.loads(json.dumps(next(c for c in load(VANILLA / f"template/groundcombat/{parent}.json")["asset"]["_components"] if c["$t"] == "DamageVector")))
            for s in vector["SpawnOnExplosion"]:
                s["AIWorth"] = more["worth"]
            parts.append(vector)
        out[f"template/groundcombat/item/weapon/{i}.json"] = wrap(i, f"GC-::-{parent}.json", parts)
        out[f"template/strategy/item/weapon/{i}.json"] = wrap(i, "ST-::-masters/items/grenade.json", plain + [
            {"$content": 103.0 + n / 10, "$t": "SortOrder"}, {"$content": "ExcludeFromArmory,ExcludeFromBaseStoresSell,ExcludeFromBaseStoresTransfer", "$t": "SItemMeta"},
            {"$content": 0.0, "$t": "SellPrice"}])  # the default of an item is 10,000
    return out


def role_kit(species, rank, role, text):
    """[(item, chance)]: what a role adds to the belt of the loadout `text`. The first of the three pure roles is always there."""
    if species == "cleaner":
        grenade, flash, smoke = HUMAN_FRAG, "xo_role_human_flash", "xo_role_human_smoke"
    else:
        late = re.search(r"item/weapon/alien_(fusion|mass|dark|ion)", text)
        grenade = "alien_grenade_role_" + ("poison" if (species, rank) == ("sebillian", "soldier") else "fusion" if late else "plasma")
        flash, smoke = "alien_grenade_flash", "alien_grenade_role_smoke"
    if role == "mixed":
        return [(grenade, SECOND), (flash, SECOND), (smoke, SECOND)]
    item = {"grenadier": grenade, "flash": flash, "smoke": smoke}[role]
    return [(item, 1), (item, SECOND)]


def role_loadout(name):
    """The line loadout behind `species^group^rank^xo_role_<role>_<base>` with the role's throwables in free belt cells; all else stays."""
    head, last = name.rsplit("^", 1)
    role, base = re.fullmatch(r"xo_role_([a-z]+)_(.+)", last).groups()
    rel = f"template/strategy/loadout/combatant/{head}^{base}.json"
    doc = load(next(m / rel for m in (MOD, VANILLA) if (m / rel).exists()))
    species, _, rank = head.split("^")
    makers = re.findall(r'"(?:82|Xenonauts\.Common\.Components\.Item\.CreateItemRequestStrategy)", "\$valueid": "([^"]+)"\}', json.dumps(doc))  # both spellings of vanilla
    slots = [s["Value"] for c in doc["asset"]["_components"] for link in c.get("ManyLinkTemplates", {}).values() for s in link]
    belt = [s for s in slots if "slot_belt" in s["Parent"]["$content"]]
    links = [link for s in belt for c in s["_components"] for link in c.get("ManyLinkTemplates", {}).values()]
    if len(makers) != 1 or len(links) != 1:
        raise ValueError(f"{name}: the base loadout is built differently than expected")
    part = lambda item, kind: next((c for c in item["Value"]["_components"] if c["$t"] == kind), {})
    used = {tuple(part(i, "Position")["$content"]) for i in links[0]}
    free = [[float(x), 0.0, 0.0] for x in range(5) if (float(x), 0.0, 0.0) not in used]  # the belt's first row has five cells
    kit = role_kit(species, rank, role, json.dumps(doc))
    kind = next(c for i in links[0] for c in i["Value"]["_components"] if c["$t"] == "ItemID")
    for (item, chance), cell in zip(kit, free, strict=False):
        request = {"$t": "ItemRequest", "$valuereference": makers[0]} if chance == 1 else {
            "Chance": chance, "Strategy": {"$ref": makers[0]}, "$t": "ItemRequest", "$valuetype": "Xenonauts.Common.Components.Item.ChanceItemRequestStrategy"}
        links[0].append({"Value": {"_components": [
            {**kind, "$content": f"ST-::-item/weapon/{item}.json"}, request, {"$content": "Pending", "$t": "ItemRequestStatus"},
            {"_min": 0.0, "_val": 1.0, "_max": float("inf"), "$t": "Quantity"}, {"$content": cell, "$t": "Position"},
            {"$content": [1.0, 0.0, 0.0, 0.0], "$t": "Rotation"}]}, "$t": "0"})
    if len(free) < len(kit):
        raise ValueError(f"{name}: {len(kit)} throwables, {len(free)} free belt cells")
    doc["asset"]["Name"] = name
    return doc


def name_of(e):
    """Loadout name of an entry"""
    named = re.search(r'combatant/([^"]+)\.json', json.dumps(optional(e["unit"]["loadout"])))
    return named.group(1) if named else default_loadout(e)


def donors(es):
    """{gate: {(target, species, group, rank, tail): units a `one` row may take}}"""
    out = {}
    for e in es:
        tail_ = name_of(e).split("^")[-1]
        n = e["q"] - ('"$id"' in json.dumps(e["unit"]["loadout"]))
        if n > 0 and not e["actor"] and e["target"] and in_line(e, tail_):
            pool = out.setdefault(e["gate"], Counter())
            pool[e["target"], e["species"], e["unit"]["group"], e["rank"], tail_] += n
    return out


def role_row(rel, gate, key, role):
    target, species, group, rank, base = key
    return {"id": f"xo_role_{role}", "slice": "9", "until": "", "additive": "one", "replaces": f"{species}.{rank}:{base}", "file": rel, "gate": gate,
            "species": species, "group": group, "rank": rank, "quantity": "1", "target": target, "loadout": f"{species}^{group}^{rank}^xo_role_{role}_{base}", "note": ""}


def in_line(e, tail_):
    return (e["species"], e["rank"]) in ROLE_LINE and not ROLE_NOT.search(tail_)


def crew(rel, rows):
    doc = load(SRC / rel)
    patch = build(rel, doc, rows)
    return entries(apply(doc, patch) if patch else doc)


def role_rows(rel, rows):
    """`one` rows for the four roles of a crew, on top of `rows`. The guns stay: BANDS allows slice 9 no change of the damage per turn."""
    out = []
    es = crew(rel, rows)
    pools, heads, line, given, taken = donors(es), 0, 0, Counter(), Counter()
    for gate in [ALWAYS] + GATES:
        heads += sum(e["q"] for e in es if e["gate"] == gate)
        line += sum(e["q"] for e in es if e["gate"] == gate and in_line(e, name_of(e).split("^")[-1]))
        while +pools.get(gate, Counter()) and sum(given.values()) + 1 <= line * ROLE_MOST:
            short = [(role, share) for role, share in ROLES if given[role] < int(min(heads, ROLE_HEADS) * share + Fraction(1, 2))]
            if not short:
                break
            # a short line gives grenadier, flash, smoke, grenadier, mixed in this order
            role = min(short, key=lambda r: (given[r[0]] + (1 if r[0] == "mixed" else Fraction(1, 2))) / r[1])[0]
            pool = pools[gate]
            key = max((k for k in pool if pool[k] > 0), key=lambda k: (Fraction(pool[k], taken[k[1:]] + 1), k[0] == "General", k))
            pool[key] -= 1
            taken[key[1:]] += 1
            given[role] += 1
            out.append(role_row(rel, gate, key, role))
    return out


def role_files():
    """{path: document} of everything `roles` writes"""
    out = role_items()
    names = {r["loadout"] for rows in enemy_rows().values() for r in rows if "^xo_role_" in r["loadout"]}
    return {**out, **{f"template/strategy/loadout/combatant/{n}.json": role_loadout(n) for n in sorted(names)}}


def dump(doc):
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def roles():
    (MOD / ROLE_MARK).parent.mkdir(parents=True, exist_ok=True)
    (MOD / ROLE_MARK).write_text(dump(role_items()[ROLE_MARK]), encoding="utf-8", newline="\n")  # enemy_rows() looks for it
    files = role_files()
    for rel, doc in files.items():
        (MOD / rel).write_text(dump(doc), encoding="utf-8", newline="\n")
    stale = [p for p in (MOD / "template/strategy/loadout/combatant").glob("*^xo_role_*.json") if p.relative_to(MOD).as_posix() not in files]
    for p in stale:
        p.unlink()
    print(f"wrote {len(files)} files, removed {len(stale)} stale; now: python tools/xo_crews.py write {MOD.name}")


def orders(es):
    """How many units have which rank, place, orders and squad: everything of an entry but quantity and loadout"""
    out = Counter()
    for e in es:
        rest = {k: optional(v) if isinstance(v, (dict, bool)) else v for k, v in e["unit"].items() if k not in ("quantity", "loadout")}
        out[e["gate"], json.dumps(rest, sort_keys=True)] += e["q"]
    return +out


def role_faults():
    """Files of the roles that `roles` would write differently, and throwables that would pay."""
    if not has_roles():
        return
    files = role_files()
    for rel, doc in files.items():
        if not (MOD / rel).exists() or (MOD / rel).read_text(encoding="utf-8") != dump(doc):
            yield f"{rel}: not what `roles {MOD.name}` writes"
    for p in (MOD / "template/strategy/loadout/combatant").glob("*^xo_role_*.json"):
        if p.relative_to(MOD).as_posix() not in files:
            yield f"{p.stem}: no crew uses it"
    for rel, rows in enemy_rows().items():
        if any(map(is_role, rows)) and orders(crew(rel, rows)) != orders(crew(rel, [r for r in rows if not is_role(r)])):
            yield f"{rel}: a role changed more than a loadout"
    for i in [*ROLE_ITEMS, HUMAN_FRAG]:
        gc, st = template(f"groundcombat/item/weapon/{i}.json"), template(f"strategy/item/weapon/{i}.json")
        if any(t["Elements"] for t in gc["RecoveredItems"]["$content"]) or "Sellable" in st["SItemMeta"]["$content"].split(","):
            yield f"{i}: is recovered or sells"


def mother(fix=False):
    """The Brood Mother's template leaves BROOD Broodlings; fix=True makes it so. Returns whether it already did."""
    path = MOD / MOTHER
    if not path.exists():
        return True
    doc = load(path)
    effect = next(c for c in doc["asset"]["_components"] if c["$t"] == "EnvironmentEffect")["$content"][0]
    (spawn,) = effect["Handler"][0]["Damage"]["spawnInExplosion"]
    want = {"Chance": 100, "Quantity": {"&v": BROOD}} if BROOD else {"Chance": 0, "Quantity": False}
    same = all(spawn[k] == v for k, v in want.items())
    if fix and not same:
        spawn.update(want)
        path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8", newline="\n")
    return same


def loadout_ref(name):
    return {"&v": {"Value": {"value": {"$content": f"ST-::-loadout/combatant/{name}.json", "$t": "ar_Template"}, "$t": "152"}, "$t": "1"}}


def new_entry(r):
    """Same shape as a vanilla gated entry, with every reference written out (no $id/$ref)."""
    n = float(r["quantity"])
    unit = {"species": r["species"], "ethnicity": "default", "group": r["group"], "gender": "default", "rank": r["rank"],
            "combatantMeta": "FullRecover,NoExperienceGain,NoMedalGain", "actorDataRef": False,
            "quantity": {"_min": n, "_val": n, "_max": n}, "aiArchetype": False, "aiTactics": False,
            "spawnRegionTarget": {"&v": r["target"]},
            "loadout": loadout_ref(r["loadout"]),
            "squadGuids": False, "squadSpawnStrategy": False, "squadCombatRole": False, "backerList": False,
            "backerChance": 0, "randomizePortrait": False, "recoverable": False, "$t": "153"}
    if "unit" in r:
        unit = {**r["unit"], "quantity": unit["quantity"], "loadout": unit["loadout"]}
    if r["gate"] == ALWAYS:
        return {"Value": unit, "$t": "1"}
    gate = {"Operator": "All", "Number": 0, "selector": {"$t": "DiffConfigSe"},
            "prerequisites": [{"DifficultySetting": {"Key": {"$content": "NL-::-difficulty/setting/enemy_quantity"},
                                                     "Value": {"$content": r["gate"], "$t": "EnemyQuantity"}},
                               "Quantifier": "OrHarder", "Variant": "Unlocks", "$t": "DiffSettingPq"}],
            "Variant": "Unlocks", "$t": "ADelegatePq"}
    return {"Value": {"value": [[gate, {"Value": unit, "$t": "1"}]], "$t": "154"}, "$t": "1"}


def build(rel, doc, rows):
    tests, edits = [], []
    es = entries(doc)
    new, swap, arm = scaled(rel, es), swapped(rel, es, rows), armed(rel, es, rows)
    for i, (species, rank) in swap.items():
        es[i].update(species=species, rank=rank)
    make_room(rel, es, new, rows)
    added = ones(rel, es, new, swap, arm, rows)
    for e in es:
        if new.get(e["i"], e["q"]) == e["q"] and e["i"] not in swap and e["i"] not in arm:
            continue
        tests += [{"op": "test", "path": f"{e['path']}/{k}", "value": e["unit"][k]} for k in ("species", "rank", "quantity")]
        edits += [{"op": "replace", "path": f"{e['path']}/{k}", "value": e[k]} for k in ("species", "rank") if e["i"] in swap]
        edits += [{"op": "replace", "path": f"{e['path']}/loadout", "value": loadout_ref(arm[e["i"]])}] if e["i"] in arm else []
        edits += [{"op": "replace", "path": f"{e['path']}/quantity/{k}", "value": float(new.get(e["i"], e["q"]))}
                  for k in ("_min", "_val", "_max")]
    edits += [{"op": "add", "path": "/value/-", "value": new_entry(r)} for r in added]
    return {"$version": 1, "target": f"{REL}/{rel}", "operations": tests + edits} if edits else None


def apply(doc, patch):
    """The ops this tool writes, with the game's semantics, but strict: anything skipped in game raises here."""
    root = json.loads(json.dumps(doc))
    for op in patch["operations"]:
        *parents, last = op["path"].strip("/").split("/")
        node = root["asset"]
        for part in parents:
            node = node[int(part)] if isinstance(node, list) else node[part]
        if op["op"] == "add" and last == "-" and isinstance(node, list):
            node.append(op["value"])
        elif op["op"] == "test" and node[last] == op["value"]:
            pass
        elif op["op"] == "replace" and last in node:
            node[last] = op["value"]
        else:
            raise ValueError(f"op failed: {op['op']} {op['path']}")
    return root


def ref_order(node, seen=None, out=None):
    """All $id/$ref tokens in document order; raises on a reused id or a $ref before its $id."""
    seen, out = (set() if seen is None else seen), ([] if out is None else out)
    if isinstance(node, dict):
        for kind in ("$id", "$ref"):
            if kind in node:
                if (node[kind] in seen) != (kind == "$ref"):
                    raise ValueError(f"broken {kind} {node[kind]}")
                seen.add(node[kind])
                out.append((kind, node[kind]))
    for v in (node.values() if isinstance(node, dict) else node if isinstance(node, list) else ()):
        ref_order(v, seen, out)
    return out


def sums(es, cond=lambda e: True):
    return {g: sum(e["q"] for e in es if e["gate"] == g and cond(e)) for g in GATES + [ALWAYS]}


def has(rel):
    return any((m / "template" / rel).exists() for m in (MOD, VANILLA))


def unresolved(es):
    """Units the game cannot make: without a loadout it logs and skips them, with one but no actor template the
    mission start throws (CombatantProducer.Produce, StrategyToGCMissionStartParameters.SetupCombatant)."""
    bad = []
    for e in es:
        if e["actor"]:
            continue
        ref = optional(e["unit"]["loadout"])
        named = re.search(r'combatant/([^"]+)\.json', json.dumps(ref)) if ref else None
        for rel in (f"groundcombat/actor/combatant/{e['species']}/{e['unit']['group']}/{e['rank']}/default.json",
                    f"strategy/loadout/combatant/{named.group(1) if named else default_loadout(e)}.json"):
            if not has(rel):
                bad.append(f"{e['gate']} {e['q']} x {e['species']}.{e['rank']}: no {rel}")
        if named and (MOD / f"template/strategy/loadout/combatant/{named.group(1)}.json").exists():
            bad += [f"{named.group(1)}: {i}" for i in loadout_problems(named.group(1))]
    return sorted(set(bad))


def loadout_problems(name):
    """Items of one of our loadouts that do not exist, and guns without fitting ammo in it."""
    text = (MOD / f"template/strategy/loadout/combatant/{name}.json").read_text(encoding="utf-8-sig")
    items = set(re.findall(r"ST-::-(item/\w+/\w+)\.json", text))
    bad = [f"no {side}/{i}.json" for i in items for side in ("strategy", "groundcombat")
           if not has(f"{side}/{i}.json")]
    if bad:
        return bad
    data = {i: template(f"groundcombat/{i}.json") for i in items}
    kind = lambda t: t.get("DamageType", {}).get("$content")
    for i, t in data.items():
        fits = t.get("CompatibleAmmo", {}).get("$content") or []
        ammo = [a for a in data.values() if a.get("AmmoStandard", {}).get("$content") in fits]
        if fits and not ammo:
            bad.append(f"no ammo for {i}")
        # the clip decides the resistance (FirearmConflict.DamageType), the gun's own type is only its label
        bad += [f"{i} is {kind(t)}, its clip {kind(a)}" for a in ammo if kind(a) != kind(t) and MAX_SLICE > 3]
    return bad


def left_to_chance():
    """Items of our own in our loadouts that a roll of the dice may leave out. Only vanilla's grenades may hang on a chance, and the
    throwables of a role: there the dice make two crews differ. A grenadier, flash or smoke man still has one of his own for certain."""
    for p in sorted((MOD / "template/strategy/loadout").rglob("*.json")):
        doc = load(p)
        dice, role = on_chance(doc), re.search(r"\^xo_role_([a-z]+)_", p.stem)
        ours = {f"item/weapon/{i}.json" for i in ROLE_ITEMS}
        for item in dice:
            if not (VANILLA / "template/groundcombat" / item).exists() and not (role and item in ours):
                yield f"{p.stem}: {item} hangs on a chance, the unit may come without it"
        if role and role.group(1) != "mixed":
            kit = {f"item/weapon/{i}.json" for i, c in role_kit(*p.stem.split("^")[0:3:2], role.group(1), json.dumps(doc)) if c == 1}
            if not kit or any([i for i, _ in requests(doc)].count(k) <= dice.count(k) for k in kit):
                yield f"{p.stem}: nothing of his role is certain"


def tally(doc, key=lambda e: (e["gate"], e["target"], f"{e['species']}.{e['rank']}:{loadout_tail(e)}")):
    out = Counter()
    for e in entries(doc):
        out[key(e)] += e["q"]
    return +out


def problems(rel, old_doc, new_doc, rows):
    """Verify a patched file against the spec without using scaled()."""
    if any(map(is_one, rows)):  # first what these rows changed, then the crew without them by the rules below
        others = [r for r in rows if not is_one(r)]
        patch = build(rel, old_doc, others)
        base = apply(old_doc, patch) if patch else old_doc
        want = tally(base)
        for r in filter(is_one, rows):
            n, name = int(r["quantity"]), (r["loadout"] or default_loadout(r)).split("^")[-1]
            want[r["gate"], r["target"], r["replaces"]] -= n
            want[r["gate"], r["target"], f"{r['species']}.{r['rank']}:{name}"] += n
        bad = [] if tally(new_doc) == +want and min(want.values()) >= 0 else ["the single units of the `one` rows do not match enemies.csv"]
        bad += [] if ref_order(old_doc) == ref_order(new_doc) else ["$id/$ref changed"]
        return bad + problems(rel, old_doc, base, others)
    bad, old, new = [], entries(old_doc), entries(new_doc)
    if ref_order(old_doc) != ref_order(new_doc):
        bad.append("$id/$ref changed")
    swap, arm = swapped(rel, old, rows), armed(rel, old, rows)
    rows = [r for r in rows if not is_swap(r) and not is_arm(r)]
    for i in arm:
        if new[i]["unit"]["loadout"] != loadout_ref(arm[i]):
            bad.append(f"entry {i} does not carry {arm[i]}")
    for i in swap:
        if (new[i]["species"], new[i]["rank"]) != swap[i]:
            bad.append(f"entry {i} is not swapped to {swap[i]}")
    blank = json.loads(json.dumps(new_doc))
    del blank["asset"]["value"][len(old):]
    for a, b in zip(old, entries(blank)):
        if b["q"] < a["q"] or (b["q"] != a["q"] and not eligible(rel, a)):
            bad.append(f"entry {a['i']}: {a['q']} -> {b['q']} not allowed")
        b["unit"]["quantity"] = dict(a["unit"]["quantity"])
        if a["i"] in arm:
            b["unit"]["loadout"] = a["unit"]["loadout"]
        if a["i"] in swap:
            b["unit"].update(species=a["unit"]["species"], rank=a["unit"]["rank"])
    if blank != old_doc:
        bad.append("something other than quantities, swapped units and new loadouts changed")
    was = sums(old, lambda e: eligible(rel, e))
    now = {g: sum(b["q"] for a, b in zip(old, new) if a["gate"] == g and eligible(rel, a)) for g in was}
    m = multiplier(rel)
    for r in rows:
        now[r["gate"]] += int(r["quantity"]) if replaces(r) else 0
    for g in was:
        if not (now[g] * m.denominator >= was[g] * m.numerator > (now[g] - 1) * m.denominator or now[g] == was[g] == 0):
            bad.append(f"gate {g}: {was[g]} -> {now[g]}, want ceil(x{float(m)})")
    if sums(old, is_command) != sums(new, is_command):
        bad.append("commander count changed")
    added = new_doc["asset"]["value"][len(old):]
    if any(s in json.dumps(added) for s in ('"$ref"', '"$id"')):
        bad.append("added entry uses $id/$ref")
    if [(e["gate"], e["species"], e["rank"], e["q"], e["target"]) for e in new[len(old):]] != \
            [(r["gate"], r["species"], r["rank"], int(r["quantity"]), r["target"]) for r in rows]:
        bad.append("new-enemy entries do not match enemies.csv")
    ufo = re.search(r"crew_([a-z]+)[^/]*$", rel)
    points = POINTS.get(ufo.group(1), {}) if ufo and "flightcrew" not in rel else {}
    for target in {r["target"] for r in rows} - {"General"} if points else ():
        n = sum(e["q"] for e in new if e["target"] == target)
        if n > points.get(target, 0) and not any(r["target"] == target and r["until"] for r in rows):
            bad.append(f"{n} units want {target}, the UFO has {points.get(target, 0)} points")
    for name in ONE_PER_CREW:
        if sum(int(e["Value"]["value"][0][1]["Value"]["quantity"]["_val"]) for e in added if f"^{name}^" in json.dumps(e)) > 1:
            bad.append(f"more than one {name}")
    return bad


def carried(e):
    """Items in the loadout of an entry."""
    ref = optional(e["unit"]["loadout"])
    named = re.search(r'combatant/([^"]+)\.json', json.dumps(ref)) if ref else None
    rel = f"template/strategy/loadout/combatant/{named.group(1) if named else default_loadout(e)}.json"
    path = next((m / rel for m in (MOD, VANILLA) if (m / rel).exists()), None)
    return set(re.findall(r"ST-::-item/\w+/(\w+)\.json", path.read_text(encoding="utf-8-sig"))) if path else set()


def special(rel, es):
    """Beacons and alien clouds: at most as many per crew as its day allows, exactly as many on every setting once slice 8 is in."""
    bad, units = [], [(e["gate"], e["q"], carried(e)) for e in es if e["species"] != "human"]
    for name, items, crews in (("beacon", {BEACON}, BEACONS), ("cloud", set(CLOUDS), CLOUD_CREWS)):
        most = next((n for pattern, n in crews if pattern.search("/" + rel)), 0)
        least = most if MAX_SLICE >= 8 else 0
        have = sum(q for _, q, i in units if i & items)
        low = sum(q for g, q, i in units if i & items and g in (GATES[0], ALWAYS))
        if have > most or low < least:
            bad.append(f"{have} units with a {name} ({low} on every setting), the crew must have {least}-{most}")
    if any(BEACON in i and i & set(CLOUDS) for _, _, i in units):
        bad.append("one unit has a beacon and a cloud")
    return bad


def vanilla_files():
    return sorted(p.relative_to(SRC).as_posix() for p in SRC.rglob("*.json"))


def patch_path(rel):
    return OUT / (rel[:-len(".json")] + ".patch")


def table(pattern=""):
    rows = enemy_rows()
    print(f"{'file':62} {'gate':9} {'vanilla':>7} {'new':>4} {'added':>5} {'cmd before/after':>17}")
    for rel in vanilla_files():
        old_doc = load(SRC / rel)
        patch = build(rel, old_doc, rows.get(rel, []))
        if not patch or not re.search(pattern, rel):
            continue
        old, new = entries(old_doc), entries(apply(old_doc, patch))
        a, b, ca, cb, add = sums(old), sums(new), sums(old, is_command), sums(new, is_command), sums(new[len(old):])
        for g in a:
            if a[g] or b[g]:
                print(f"{rel[:-5]:62} {g:9} {a[g]:7} {b[g]:4} {add[g] or '':>5} {ca[g]:>10} / {cb[g]}")


def write():
    rows, keep = enemy_rows(), set()
    for rel in vanilla_files():
        patch = build(rel, load(SRC / rel), rows.get(rel, []))
        if patch:
            p = patch_path(rel)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(patch, indent=1) + "\n", encoding="utf-8", newline="\n")
            keep.add(p)
    stale = [p for p in OUT.rglob("*.patch") if p not in keep]
    for p in stale:
        p.unlink()
    mother(fix=True)
    print(f"wrote {len(keep)} patches, removed {len(stale)} stale")


def check():
    rows, bad, n, cmd = enemy_rows(), 0, 0, [0, 0]
    files = vanilla_files()
    for rel in files:
        old_doc, p = load(SRC / rel), patch_path(rel)
        try:
            new_doc = old_doc
            if p.exists():
                n += 1
                patch = load(p)
                if patch["target"] != f"{REL}/{rel}":
                    raise ValueError(f"wrong target {patch['target']}")
                new_doc = apply(old_doc, patch)
            issues = problems(rel, old_doc, new_doc, rows.get(rel, []))
            if p.exists():
                issues += unresolved(entries(new_doc)) + special(rel, entries(new_doc))
            cmd[0] += sum(sums(entries(old_doc), is_command).values())
            cmd[1] += sum(sums(entries(new_doc), is_command).values())
        except (ValueError, KeyError, IndexError) as ex:
            issues = [repr(ex)]
        for i in issues:
            bad += 1
            print(f"FAIL {rel}: {i}")
    for p in OUT.rglob("*.patch"):
        if p not in {patch_path(r) for r in files}:
            bad += 1
            print(f"FAIL {p}: no such vanilla file")
    if not mother():
        bad += 1
        print(f"FAIL {MOTHER}: does not leave {BROOD} Broodlings; run write")
    for i in [*drift(), *left_to_chance(), *role_faults()]:
        bad += 1
        print(f"FAIL {i}")
    print(f"checked {len(files)} vanilla files, {n} patched: {bad} problems; commanders {cmd[0]} before, {cmd[1]} after")
    return 1 if bad else 0


def patched(asset, patch):
    """The add, replace and remove ops of a template patch; `<Type>` selects the component of that type."""
    asset = json.loads(json.dumps(asset))
    for op in patch["operations"]:
        if op["op"] == "test":
            continue
        *parents, last = op["path"].strip("/").split("/")
        node = asset
        for part in parents:
            if part.startswith("<"):
                node = next(c for c in node if c.get("$t") == part[1:-1])
            else:
                node = node[int(part)] if isinstance(node, list) else node[part]
        if op["op"] == "add" and last == "-":
            node.append(op["value"])
        elif op["op"] in ("add", "replace") and isinstance(node, dict):
            node[last] = op["value"]
        elif op["op"] == "remove":
            del node[int(last) if isinstance(node, list) else last]
        else:
            raise ValueError(f"{patch['target']}: {op['op']} {op['path']} is not supported here")
    return asset


def template(rel):
    return resolved(MOD.name, rel)


@lru_cache(None)
def resolved(mod, rel):
    """{component type: component} of a template of MOD or vanilla, parents first, MOD's patches applied."""
    path = next(p for p in (MOD / "template" / rel, VANILLA / "template" / rel) if p.exists())
    asset, out = load(path)["asset"], {}
    patch = MOD / "template" / rel.replace(".json", ".patch")
    if patch.exists():
        asset = patched(asset, load(patch))
    parent = asset["Parent"]["$content"] if asset.get("Parent") else ""
    if parent and not parent.endswith("-::-default.json"):
        scope, name = parent.split("-::-")
        folder = {"GC": "groundcombat", "ST": "strategy"}.get(scope, "common")
        out = template(f"{folder}/{name}" + ("" if name.endswith(".json") else ".json"))
    return {**out, **{c.get("$t", c.get("$type")): c for c in asset["_components"]}}


@lru_cache(None)
def magazine(mod, item):
    """(ammo standard, shots) of an ammo item"""
    ammo = template(f"groundcombat/item/ammo/{item}.json") if has(f"groundcombat/item/ammo/{item}.json") else {}
    return (ammo["AmmoStandard"].get("$content"), int(value(ammo, "Shots"))) if "AmmoStandard" in ammo else (None, 0)


@lru_cache(None)
def shooter(mod, item, acc, tu, clips=()):
    """(hits per turn, damage, penetration, factor of the distance) of one gun: best fire modes with reloads, standing still,
    no cover, POWER's distance. clips = ammo items to choose from; without a fitting one the gun never runs dry."""
    try:
        gun = template(f"groundcombat/item/weapon/{item}.json")
    except StopIteration:
        MISSING.add(item)
        return 0, 0, 0, 1
    fits = gun.get("CompatibleAmmo", {}).get("$content") or []
    clip = max((shots for std, shots in (magazine(mod, c) for c in clips or [f"{item}_clip"]) if std in fits), default=9999)
    return (hits_per_turn(gun, clip, acc, tu, POWER["tiles"]), value(gun, "Damage"), value(gun, "ArmourPenetration"),
            reach(gun, POWER["tiles"])[0])


@lru_cache(None)
def pain(damage, pen, far, worn):
    return sum(n * hurt(damage, max(0, pen - red), a, far) for a, red, n in worn) / sum(n for *_, n in worn)


def gun_power(item, acc, tu, clips=(), worn=None):
    """Expected damage per turn with one gun against `worn` (see SUITS), default POWER's armour."""
    hits, damage, pen, far = shooter(MOD.name, item, acc, tu, tuple(clips))
    return hits * pain(damage, pen, far, worn or ((POWER["armour"], 0, 1),))


@lru_cache(None)
def loadout_guns(mod, species, group, rank, name):
    """((gun, accuracy, TU, clips), ...) of a loadout"""
    path = next((p for p in (m / f"template/strategy/loadout/combatant/{name}.json" for m in (MOD, VANILLA)) if p.exists()), None)
    if path is None:
        return ()  # the game logs it and leaves the unit unarmed
    actor = template(f"groundcombat/actor/combatant/{species}/{group}/{rank}/default.json")
    acc, tu = (actor[k]["_val"] if k in actor else 0 for k in ("Accuracy", "TimeUnits"))
    text = path.read_text(encoding="utf-8-sig")
    clips = tuple(sorted(set(re.findall(r"item/ammo/(\w+)", text))))
    return tuple((g, acc, tu, clips) for g in re.findall(r"item/weapon/(\w+)", text))


def loadout_power(species, group, rank, name, worn=None):
    return max([gun_power(*g, worn) for g in loadout_guns(MOD.name, species, group, rank, name)] + [0])


def unit_power(e, worn=None):
    ref = optional(e["unit"]["loadout"])
    name = re.search(r"combatant/([^\"]+)\.json", json.dumps(ref)).group(1) if ref else \
        f"{e['species']}^{e['unit']['group']}^{e['rank']}^default"
    return loadout_power(e["species"], e["unit"]["group"], e["rank"], name, worn)


MISSING = set()


def suits_for(rel):
    """What the crews of the slice being checked shoot at; None = POWER's armour (slices 1 to 4)."""
    if MAX_SLICE < 5:
        return None
    if "/endgame_" in rel:
        return SUITS[SUIT_NAMES[5]]
    phase_of = next((p for p, _, _, pat in MISSIONS if re.search(files_of(pat), rel)), "5")
    return SUITS[SUIT_NAMES[PHASE_SUITS[phase_of]]]


def files_of(pattern):
    return pattern if pattern.startswith("/") else rf"/crew_alien_base\^{pattern}\^"


def crew_power(mod, suits=None, only=None):
    """{file: damage per turn at each difficulty}, from the patches on disk; mod None = vanilla."""
    suits = suits or suits_for
    worn = {rel: suits(rel) for rel in vanilla_files() if not only or only.search(rel)}
    current = MOD.name
    use(mod or "xo_overhaul")
    out = {}
    for rel in worn:
        doc = load(SRC / rel)
        es = entries(apply(doc, load(patch_path(rel))) if mod and patch_path(rel).exists() else doc)
        out[rel] = [sum(e["q"] * unit_power(e, worn[rel]) for e in es if e["gate"] in GATES[:i + 1] + [ALWAYS]) for i in range(len(GATES))]
    use(current)
    return out


def band(rel):
    low, high = next((b for pattern, b in BANDS.get(MAX_SLICE, ()) if pattern.search(rel)), BAND)
    return low, None if rel in NO_CEILING.get(MAX_SLICE, ()) else high


def drift():
    """Crews whose damage per turn leaves their band around BASE."""
    base, new, bad = load(BASE), crew_power(MOD.name), []
    for rel in new:
        low, high = band(rel)
        bad += [f"{rel} {g}: damage per turn {a:.0f} -> {b:.0f} ({100 * (b / a - 1) if a else 100:+.1f}%)"
                for g, a, b in zip(GATES, base[rel], new[rel])
                if b < a * (1 + low) - 1e-6 or (high is not None and b > a * (1 + high) + 1e-6)]
    both = rises(base, new)
    if both and not 0 <= both[1] - both[0] <= SQUAD_LEAD:
        bad.append("reference squad {1:+.1%}, late crews in the median {0:+.1%}: ".format(*both)
                   + ("the player falls behind" if both[1] < both[0] else "the crews fall behind"))
    if MAX_SLICE >= 5:
        now = {p: median(v) for p, v in ratios()[0].items()}
        judged = {p: v for p, v in now.items() if p != "bridge"}
        if MAX_SLICE >= 6 and max(judged.values()) - min(judged.values()) > SPREAD:
            bad.append("crew : squad ratios lie more than " + f"{SPREAD} apart: " + ", ".join(f"{p} {v:.3f}" for p, v in judged.items()))
        for p, (ref, low, high) in (RATIO if MAX_SLICE < 6 else {}).items():
            if now[p] < now[ref] * low or (high and now[p] > now[ref] * high):
                bad.append(f"phase {p}: crew : squad {now[p]:.3f}, phase {ref} has {now[ref]:.3f}, allowed x{low} to x{high}")
    return bad


def player_gun(branch, mk, cls):
    if str(mk)[0] != "v":
        return f"xo_{branch}_{cls}_mk{mk}"
    return f"{branch}_{ {'heavy': 'lmg', 'sniper': 'sniper_rifle'}.get(cls, cls)}" + ("_v2" if mk == "v2" else "")


@lru_cache(None)
def magazines(mod):
    return tuple(sorted({f.stem for m in (VANILLA, MOD) for f in (m / "template/groundcombat/item/ammo").glob("*.json")}))


def squad_on(day, guns):
    """Mean damage per turn of one seat with the best of `guns` in every class, against the aliens' armour of the day."""
    with open(ROOT / "balance/worn.csv", encoding="utf-8-sig", newline="") as f:
        rows = [(int(r["day"]), float(r["armour"]), float(r["share"])) for r in csv.DictReader(f)]
    last = max(d for d, *_ in rows if d <= day)
    worn = tuple((a, 0, s) for d, a, s in rows if d == last)
    best = [max(gun_power(player_gun(b, mk, c), SOLDIER["accuracy"], SOLDIER["time_units"], magazines(MOD.name), worn) for b, mk in guns)
            for c in SQUAD_CLASSES]
    return sum(best) / len(best)


def hulls_on(day):
    """(machines, their damage per turn) in the squad of that day, each with its best gun; none before slice 6"""
    names = next((h for d, h in reversed(HULLS) if d <= day), ()) if MAX_SLICE >= 6 else ()
    if not names:
        return 0, 0.0
    import xo_hulls as h  # it imports this file
    row = {r["id"]: r for r in h.hulls()}
    return len(names), sum(max(h.per_turn(g, *h.seat(row[n]), h.mix_of(day)) for g in h.guns_of(row[n])) for n in names)


def ratios():
    """({phase: ratios of all its missions, variants and settings}, [(phase, mission, day, squad, mean ratio per setting)])"""
    out, lines, seats = {}, [], lambda d: next(n for day, n in reversed(SEATS) if d >= day)
    pattern = re.compile("|".join(files_of(p) for *_, p in MISSIONS))
    suits = lambda rel: SUITS[SUIT_NAMES[PHASE_SUITS[next(p for p, _, _, f in MISSIONS if re.search(files_of(f), rel))]]]
    crews = crew_power(MOD.name, suits, pattern)
    for p, name, day, f in MISSIONS:
        rows = [r for rel, r in crews.items() if re.search(files_of(f), rel)]
        if not f.startswith("/"):
            part = {k: [r for rel, r in crews.items() if f"^{f}^{k}^" in rel] for k in ("primary", "secondary", "tertiary")}
            rest = [sum(sum(r[i] for r in part[k]) / len(part[k]) for k in ("secondary", "tertiary")) for i in range(len(GATES))]
            rows = [[a + b for a, b in zip(r, rest)] for r in part["primary"]]
        machines, extra = hulls_on(day)
        squad = extra + ((20 if p == "bridge" else seats(day)) - machines) * squad_on(day, tuple((b, mk) for b, mk, d in IN_HAND if d <= day and
                                                                       has(f"groundcombat/item/weapon/{player_gun(b, mk, 'rifle')}.json")))
        out.setdefault(p, []).extend(v / squad for r in rows for v in r)
        lines.append((p, name, day, squad, [sum(r[i] for r in rows) / len(rows) / squad for i in range(len(GATES))], median(v / squad for r in rows for v in r)))
    return out, lines


def phases():
    now, lines = ratios()
    print("crew : squad, damage per turn against each other's armour of the day" + f"\n{'phase, mission':36}{'day':>4}{'squad':>7}"
          + "".join(f"{g:>10}" for g in GATES) + f"{'median':>9}")
    for p, name, day, squad, mean, mid in lines:
        print(f"{p + '  ' + name:36}{day:4}{squad:7.0f}" + "".join(f"{v:10.2f}" for v in mean) + f"{mid:9.3f}")
    for p, v in now.items():
        ref = RATIO.get(p, ("2",))[0]
        print(f"phase {p:8} ratio {median(v):.3f}   x{median(v) / median(now[ref]):.2f} of phase {ref}")


def squad_power(seats, branches, mk):
    """Damage per turn of the player's reference squad: every class with its better branch."""
    best = [max(gun_power(f"xo_{b}_{c}_mk{mk}", SOLDIER["accuracy"], SOLDIER["time_units"]) for b in branches) for c in SQUAD_CLASSES]
    return seats * sum(best) / len(best)


def rises(old, new):
    """(median rise of the crews in a wide band, rise of the reference squad); None without SQUADS or its guns."""
    if MAX_SLICE not in SQUADS:
        return None
    wide = [b / a - 1 for rel in new if LATE[MAX_SLICE].search(rel) for a, b in zip(old[rel], new[rel]) if a]
    MISSING.clear()
    before, after = (squad_power(*q) for q in SQUADS[MAX_SLICE])
    return None if any(g.startswith("xo_") for g in MISSING) else (median(wide), after / before - 1)


def power(base):
    old, new = crew_power(base), crew_power(MOD.name)
    lost = sorted(MISSING)
    print(f"expected damage per turn at {POWER['tiles']} tiles against "
          + (f"{POWER['armour']} armour" if MAX_SLICE < 5 else "the squad's suits (SUITS)") + f", {base} -> {MOD.name}")
    print(f"{'crew':46}" + "".join(f"{g:>22}" for g in GATES))
    changes = [0]
    for rel in new:
        if old[rel] != new[rel]:
            changes += [b / a - 1 for a, b in zip(old[rel], new[rel]) if a]
            print(f"{rel[14:-5]:46}" + "".join(f"{f'{a:.0f} -> {b:.0f} ({100 * (b / a - 1) if a else 0:+.0f}%)':>22}"
                                               for a, b in zip(old[rel], new[rel])))
    print(f"changes from {100 * min(changes):+.1f}% to {100 * max(changes):+.1f}%" + (f"; guns not found: {lost}" if lost else ""))
    if MAX_SLICE in SQUADS:
        both = rises(old, new)
        print("late crews, median {:+.1f}% | reference squad {:+.1f}%".format(*(100 * r for r in both)) if both else
              f"reference squad: guns not found: {sorted(MISSING)}")


def early():
    print(f"{'mission':28}" + "".join(f"{g:>16}" for g in GATES) + "   (vanilla -> ours, new enemies in brackets)")
    for name, rel in EARLY:
        old_doc = load(SRC / rel)
        old, new = entries(old_doc), entries(apply(old_doc, load(patch_path(rel))))
        a, b, add, line = sums(old), sums(new), sums(new[len(old):]), f"{name:28}"
        for i in range(len(GATES)):
            upto = [ALWAYS] + GATES[:i + 1]
            x, y, w = (sum(d[g] for g in upto) for d in (a, b, add))
            line += f"{f'{x} -> {y}' + (f' ({w})' if w else ''):>16}"
        print(line)


def expect(pattern):
    for rel in vanilla_files():
        if not re.search(pattern, rel):
            continue
        doc, count = load(SRC / rel), {}
        for e in entries(apply(doc, load(patch_path(rel))) if patch_path(rel).exists() else doc):
            if e["gate"] in (ALWAYS, "Reduced", "Normal"):
                key = f"{e['species']}.{e['rank']}"
                count[key] = count.get(key, 0) + e["q"]
        print(f"{sum(count.values()):3} {rel}\n    \"" + ",".join(f"{k}={n}" for k, n in sorted(count.items())) + '"')


if __name__ == "__main__":
    cmd, mod, *rest = sys.argv[1:] + [""] * (3 - len(sys.argv))
    if cmd not in ("table", "write", "check", "early", "power", "phases", "expect", "roles") or not mod or not (ROOT / "mods" / mod).is_dir() or len(rest) > 1 \
            or (cmd == "power" and (not rest or not (ROOT / "mods" / rest[0]).is_dir())) or (cmd == "expect" and not rest):
        sys.exit(__doc__)
    use(mod)
    if cmd == "roles":
        sys.exit(roles())
    if cmd == "write":
        write()
    if cmd in ("table", "write"):
        table(*rest)
    elif cmd == "power":
        power(*rest)
    elif cmd == "early":
        early()
    elif cmd == "phases":
        phases()
    elif cmd == "expect":
        expect(*rest)
    else:
        sys.exit(check())
