#!/usr/bin/env python3
"""xo_gen — balance table -> generated Xenonauts 2 templates (stdlib only, v0).

The balance table in balance/*.csv is the single source of truth for numbers (docs/master-plan.md §3,
column reference and formulas: balance/README.md). Generated files are never hand-edited: change the CSV,
regenerate.

  python tools/xo_gen.py peer <vanilla-weapon> [...]     resolved stats of a vanilla weapon (Parent chain merged)
  python tools/xo_gen.py vanilla-rows <regex> [--tier T --mk M --branch B]
                                                         weapons.csv rows (source=vanilla) for matching vanilla weapons
  python tools/xo_gen.py scale [--write] [--ids REGEX]   recompute derived columns of source=xdivision rows in
                                                         weapons.csv + ammo.csv from their xd_* inputs, classes.csv and
                                                         branches.csv; columns listed in a row's `overrides` are kept;
                                                         prints a ladder check (sidegrade warnings); --write saves
  python tools/xo_gen.py weapons <mod> [--ids REGEX] [--branch B] [--dry-run] [--clean]
                                                         generate per row: GC + ST weapon, GC + ST clip, engineering
                                                         project; plus the branch research projects that unlock them
  python tools/xo_gen.py firefight <mod> [--dry-run]     .patch files for vanilla weapons and clips from the source=firefight
                                                         rows of weapons.csv + ammo.csv (flat TU, automatic modes,
                                                         suppression, magazines, AI ImportanceScale)
  python tools/xo_gen.py firefight-table [--range N] [--all]
                                                         before/after: TU per mode, shots, expected hits and damage per turn

Rules: writes only inside mods/<mod>/ (refuses anything else; the mod must exist: `x2.py new`); output is
deterministic (fixed component order, no timestamps or UUIDs); reads reference/vanilla read-only to copy vanilla
shapes (fire sounds, prefabs, silhouettes). Every generated file is listed in mods/<mod>/.xo_gen.json (not
deployed); --clean deletes files of the previous run that this run no longer writes.
"""
import argparse
import csv
import collections
import functools
import io
import json
import math
import re
import sys
from pathlib import Path

import xo_power

ROOT = Path(__file__).resolve().parent.parent
MODS = ROOT / "mods"
VANILLA = ROOT / "reference" / "vanilla"
BALANCE = ROOT / "balance"
SCREEN = {"GC": "groundcombat", "ST": "strategy", "NL": "common", "MM": "mainmenu"}
SCREEN_CODE = {v: k for k, v in SCREEN.items()}
FMAX = 3.402823e+38
TU_REF = 0.52  # Absolute Shots' 52-TU reference soldier: flat TU = round(percentage x 0.52)
GEN_MANIFEST = ".xo_gen.json"
BURST_CAP = 40          # balance/README decision 5: no burst fires more shots than this until long bursts are tested
FF_TU_REF = {"alien": 60}   # firefight rows: TU pool behind a 'N%' cost, per branch; every other branch = 52
FF_TU_REF_DEFAULT = 52
# Suppression cells with `turn`: the maximum per turn of one gun (per-bullet value x most shots per turn) is this factor
# x vanilla. Change a factor, then run `scale --write`, `firefight <mod>` and `weapons <mod> ... --clean` again.
SUPPRESSION_TURN_FACTOR = {"default": 1.0, "smg": 1.25, "alien_rifle": 1.25,
                           "vehicle_lmg": 1.25}   # vehicle_lmg: x the vanilla human LMG of the same tech, on a MARS
# Weapon cores (branches.csv core_item). `weapons` writes the items and strip projects as soon as a selected row costs cores.
# strip: project id -> (alien weapon consumed, how many, gate, name, description)
# gate: ';' = all needed; a research id = finished, `item/...` = owned at least once
ENG_TIME_FACTOR = 0.5   # squads are 2x vanilla, engineers are not: our line weapons take half the time of their duration master
# Vanilla engineering projects that build ONE piece of personal soldier gear: same factor, one patch each (`weapons` writes
# them). Not here: one-time unlocks and upgrades for the whole squad (modules, grenades, medikit, shields, *_upgrade*),
# the ballistic v2 weapons (hidden by branches.csv `hides`), vehicles, aircraft, base items.
HALF_TIME = [f"weapon_{line}_{c}{v}" for line in ("laser", "gauss", "plasma") for c in ("pistol", "shotgun", "rifle", "sniper", "lmg")
             for v in ("", "_v2")] + ["weapon_electroshock_pistol", "weapon_electroshock_rifle", "weapon_stun_gun"] + [
    f"armour_soldier_{a}" for a in ("warden", "guardian", "guardian_v2", "stealthsuit", "colossus", "colossus_v2", "sentinel")]
STRIP_POINTS = 20       # man-hours per core: 4 hours with the 5 starting engineers; a MK2 rifle takes 165
CORES = {
    "item/xo_core_ballistic": {
        "name": "Accelerator Core", "sort": 92.0, "sell": 20000.0, "fallback": "resource_alloys", "strip": {
            "xo_strip_magnetic": ("item/weapon/alien_magnetic_weapon", 2, "xo_division_tech", "Accelerator Core",
                "Takes two Alien Magnetic Weapons apart and rebuilds the working coils into one Accelerator Core. "
                "Every MK2 and MK3 Division and MAG weapon needs these cores, so think twice before selling captured guns."),
            "xo_strip_plasma_ballistic": ("item/weapon/alien_plasma_weapon", 2, "xo_division_tech;item/weapon/alien_plasma_weapon",
                "Accelerator Core (Plasma Weapons)",
                "Takes the bolt accelerators out of two Alien Plasma Weapons and rebuilds them into one Accelerator Core. "
                "Every MK2 and MK3 Division and MAG weapon needs these cores, and the enemy soon stops carrying magnetic weapons."),
            "xo_strip_matergy": ("item/weapon/alien_matergy_weapon", 2, "xo_division_tech;item/weapon/alien_matergy_weapon",
                "Accelerator Core (Matergy Weapons)",
                "Takes two Alien Matergy Weapons apart and rebuilds their coils into one Accelerator Core. "
                "Every MK2 and MK3 Division and MAG weapon needs these cores.")}, "strip4": {
            "xo_strip_mass": ("item/weapon/alien_mass_weapon", 1, "xo_division_tech;item/weapon/alien_mass_weapon",
                "Accelerator Core (Mass Weapons)",
                "Takes one Alien Mass Weapon apart. Its coils are strong enough to give a whole Accelerator Core. "
                "Every MK2 and MK3 Division and MAG weapon needs these cores.")}},
    "item/xo_core_energy": {
        "name": "Emitter Core", "sort": 93.0, "sell": 40000.0, "fallback": "resource_alenium", "strip": {
            "xo_strip_plasma": ("item/weapon/alien_plasma_weapon", 2, "xo_division_tech;item/weapon/alien_plasma_weapon", "Emitter Core",
                "Takes two Alien Plasma Weapons apart and saves the focusing chambers as one Emitter Core. "
                "Every MK3 laser weapon and every MK2 and MK3 Pulse weapon needs these cores."),
            "xo_strip_wave": ("item/weapon/alien_wave_weapon", 2, "xo_division_tech;item/weapon/alien_wave_weapon",
                "Emitter Core (Wave Weapons)",
                "Takes two Alien Wave Weapons apart and saves their emitters as one Emitter Core. "
                "Every MK3 laser weapon and every MK2 and MK3 Pulse weapon needs these cores.")}, "strip4": {
            "xo_strip_ion": ("item/weapon/alien_ion_weapon", 1, "xo_division_tech;item/weapon/alien_ion_weapon",
                "Emitter Core (Ion Weapons)",
                "Takes one Alien Ion Weapon apart. Its emitter is strong enough to give a whole Emitter Core. "
                "Every MK3 laser weapon and every MK2 and MK3 Pulse weapon needs these cores.")}},
}
CORE_USERS_4 = (("Division and MAG weapon needs", "Division, MAG and Rail weapon and every MK3 Gauss weapon needs"),
                ("MK2 and MK3 Pulse weapon needs", "MK2 and MK3 Pulse and Sonic weapon needs"))
CORE_USERS_5 = (("Every MK3 laser weapon and", "Every MK3 laser and Fusion weapon and"),)
# Branches with branches.csv `base` continue the look and physics of a vanilla line (`gauss`, `laser`): class -> stem of that
# line. The SMG has no counterpart: ballistic SMG as Parent, line properties (LINE_COMPS) and clip art from the line's rifle.
LINE_STEM = {"pistol": "pistol", "shotgun": "shotgun", "rifle": "rifle", "sniper": "sniper", "heavy": "lmg", "minigun": "lmg",
             "cannon": "lmg"}
LINE_SMG_LOOK = "shotgun"         # shortest long gun of both lines
LINE_CLIP = {"smg": "rifle", "minigun": "lmg", "cannon": "sniper"}      # class -> clip whose picture and model it borrows
LINE_COMPS = ("ArmourDestruction", "WeaponID", "FireSounds", "AttributeGameLogicFunction")
# Class goals (branches.csv `beats` = branch:mk:factor): expected damage per turn against ARMOUR_REF armour, average recruit,
# one clip. Pistol and shotgun cannot hit anything at 15 tiles (their long range ends at 10 and 9), so they are measured at 8.
ARMOUR_REF = 20
ARMOUR_HEAVY = 40
SLICE_DEFAULT = 3         # `weapons` without --slice writes what slice 3 shipped; csv rows with a higher `slice` stay tables
GOAL_RANGE = {"pistol": 8, "shotgun": 8}
GOAL_RANGE_DEFAULT = 15
AI_CROSSOVER = 15       # tiles: inside this range the AI prefers bursts, beyond it the best single shot
AI_ACCURACY = 50        # shooter accuracy assumed for that crossover

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


# ================================================================ vanilla access
@functools.lru_cache(maxsize=None)
def ref_path(ref: str) -> Path:
    """'GC-::-item/weapon/x.json' (also '$next-:-' / 'xenonauts-:-' forms) -> reference/vanilla/template/... path."""
    ref = re.sub(r"^(\$next-:-|xenonauts-:-)", "", ref)
    code, rest = ref.split("-::-", 1)
    return VANILLA / "template" / SCREEN[code] / rest


@functools.lru_cache(maxsize=None)
def load(p: Path):      # shared object: never change what it returns
    return json.loads(p.read_text(encoding="utf-8-sig"))  # json accepts bare Infinity


_RESOLVED = {}


def resolve(ref: str, overlay=None) -> dict:
    """Merged components of a template and its Parents (a fresh dict; the components are shared, never change them)."""
    key = (ref, id(overlay))
    if overlay is not None and overlay is not _OVERLAY.get(1):
        return _resolve(ref, overlay)
    if key not in _RESOLVED:
        _RESOLVED[key] = _resolve(ref, overlay)
    return dict(_RESOLVED[key])


_OVERLAY = {}       # 1 -> the finished firefight overlay (ff_overlay); only that one may be cached


def _resolve(ref: str, overlay=None) -> dict:
    """Merged component map {$t: component} along the Parent chain; child components replace parent ones.
    overlay {template ref: {$t: component}} = what our patches put into those files (used for before/after)."""
    chain, seen = [], set()
    while ref and ref not in seen:
        seen.add(ref)
        p = ref_path(ref)
        if not p.exists():
            raise KeyError(f"template not found: {ref}")
        a = load(p)["asset"]
        chain.append(a | {"__overlay__": (overlay or {}).get(ref, {})})
        par = a.get("Parent")
        ref = par.get("$content") if isinstance(par, dict) else par
    comps = {}
    for a in reversed(chain):
        for c in a.get("_components", []):
            if "$t" in c:
                comps[c["$t"]] = c
        comps.update(a["__overlay__"])
    comps["__name__"] = chain[0].get("Name")
    comps["__parent__"] = (chain[0].get("Parent") or {}).get("$content")
    return comps


def val(c, default=None):
    if c is None:
        return default
    for k in ("_val", "$content", "value"):
        if k in c:
            return c[k]
    return default


_AMMO_BY_STANDARD = None


def ammo_by_standard() -> dict:
    global _AMMO_BY_STANDARD
    if _AMMO_BY_STANDARD is None:
        _AMMO_BY_STANDARD = {}
        for f in sorted((VANILLA / "template/groundcombat/item/ammo").glob("*.json")):
            try:
                a = resolve(f"GC-::-item/ammo/{f.stem}.json")
            except KeyError:
                continue
            _AMMO_BY_STANDARD.setdefault(val(a.get("AmmoStandard")), f.stem)
    return _AMMO_BY_STANDARD


_ENG = None


def find_engineering(item: str):
    global _ENG
    if _ENG is None:
        _ENG = {}
        rx = re.compile(r'"Item":\{"\$content":"ST-::-item/weapon/([a-z0-9_]+)\.json"[^}]*\},"SlotType"[^}]*\},'
                        r'"\$t":"DeltaItemEffect"')
        for f in sorted((VANILLA / "template/strategy/projects/engineering").glob("*.json")):
            for m in rx.finditer(f.read_text(encoding="utf-8-sig")):
                _ENG.setdefault(m.group(1), f.stem)
    return _ENG.get(item)


def modes_to_str(abilities) -> str:
    parts = []
    for ab in abilities:
        if ab.get("$t") != "114":
            continue
        tu = f"{ab['PercentageCostTimeUnits']:g}%" if ab.get("PercentageCostTimeUnits") else f"{ab['AbsoluteCostTimeUnits']}"
        parts.append(f"{ab['FireMode']}:{ab['Shots']}:{ab['Accuracy']}:{tu}:{ab.get('Name', '')}")
    return ";".join(parts)


def parse_modes(s: str):
    """'snap:1:38:24%:Snap Shot;?burst5:5:36:70%:Burst Fire' -> list of dicts.
    FireMode:Shots:Accuracy:TU[:Name]; TU 'N%' = percentage, 'N' = flat (AbsoluteCostTimeUnits).
    Leading '?' (classes.csv only) = mode exists only if the X-Div row has a burst."""
    out = []
    for part in filter(None, (p.strip() for p in (s or "").split(";"))):
        f = part.split(":")
        opt = f[0].startswith("?")
        tu = f[3]
        out.append({"fire": f[0].lstrip("?"), "shots": int(f[1]), "acc": int(float(f[2])),
                    "pct": float(tu[:-1]) if tu.endswith("%") else 0.0,
                    "abs": 0 if tu.endswith("%") else int(float(tu)),
                    "name": f[4] if len(f) > 4 else "", "optional": opt})
    return out


def peer_stats(name: str) -> dict:
    g = resolve(f"GC-::-item/weapon/{name}.json")
    out = {"id": name, "parent": g["__parent__"], "display": val(g.get("Name")),
           "damage": val(g.get("Damage")), "armour_pen": val(g.get("ArmourPenetration"), 0.0),
           "suppression": val(g.get("SuppressionDamage")), "reload_tu": val(g.get("ReloadCost")),
           "weight": val(g.get("Weight")), "short_range_bonus": val(g.get("ShortRangeBonus")),
           "damage_type": val(g.get("DamageType"), "kinetic"), "weapon_id": val(g.get("WeaponID")),
           "prefab": val(g.get("Prototype")), "icon": val(g.get("Portrait")), "silhouette": val(g.get("Silhouette")),
           "anim": val(g.get("ItemAnimationSetID")), "hands": val(g.get("Hands")),
           "compatible_ammo": val(g.get("CompatibleAmmo"), []),
           "modes": modes_to_str(val(g.get("GCAbilityDefinitions"), []))}
    out["ammo_file"] = next((ammo_by_standard()[s] for s in out["compatible_ammo"] if s in ammo_by_standard()), None)
    if out["ammo_file"]:
        a = resolve(f"GC-::-item/ammo/{out['ammo_file']}.json")
        out["clip"], out["clip_weight"] = val(a.get("Shots")), val(a.get("Weight"))
    if (VANILLA / f"template/strategy/item/weapon/{name}.json").exists():
        s = resolve(f"ST-::-item/weapon/{name}.json")
        out["st_parent"] = s["__parent__"]
        out["sell_price"], out["sort_order"] = val(s.get("SellPrice")), val(s.get("SortOrder"))
    eng = find_engineering(name)
    if eng:
        e = resolve(f"ST-::-projects/engineering/{eng}.json")
        out["eng_project"], out["eng_master"] = eng, e["__parent__"]
        cash, items, unlock = 0.0, [], []
        for p in val(e.get("Prerequisites"), []):
            for q in p.get("prerequisites", []):
                if q.get("$t") == "CashPq":
                    cash += q["value"]
                if q.get("$t") == "ItemsPq":
                    items.append(f"{q['Item']['$content'][6:-5]}:{q['Quantity']}")
            if p.get("$t") == "ProjectPq":
                unlock.append(p["Project"]["$content"].split("/")[-1][:-5])
        out["cost"], out["eng_items"], out["research"] = cash, ";".join(items), ";".join(unlock)
    return out


# ================================================================ balance tables
def read_csv(name: str):
    p = BALANCE / name
    with open(p, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    return rows


def write_csv(name: str, rows, header):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=header, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({k: r.get(k, "") for k in header})
    (BALANCE / name).write_text(buf.getvalue(), encoding="utf-8", newline="")


def header_of(name: str):
    with open(BALANCE / name, encoding="utf-8", newline="") as f:
        return next(csv.reader(f))


def num(s, default=None):
    if s is None or str(s).strip() == "":
        return default
    x = float(s)
    return int(x) if x.is_integer() else x


def by_key(rows, key):
    return {r[key]: r for r in rows}


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


def rnd(x):
    """Round half up (Python's round() is banker's rounding; we want 12.5 -> 13 reproducibly)."""
    return int(x + 0.5) if x >= 0 else -int(-x + 0.5)


def per_mk(s, mk):
    """'37;42;48' -> value for MK mk (1-based)."""
    vals = [v.strip() for v in str(s).split(";")]
    return num(vals[min(mk, len(vals)) - 1])


# ================================================================ scale (X1 -> X2)
DERIVED = ["parent", "look", "ammo", "name", "damage", "armour_pen", "suppression", "reload_tu", "weight", "modes", "recoil",
           "cost", "eng_items", "cores", "eng_master", "research", "sort_order"]
AMMO_DERIVED = ["name", "parent", "shots", "weight", "damage_type", "research"]


def scale_row(w, cls, br, rifle_xd):
    """Derived columns for one source=xdivision weapon row. rifle_xd = X-Div damage of the branch rifle at this MK."""
    mk = int(w["mk"])
    xd_dmg, xd_acc = num(w["xd_dmg"]), num(w["xd_acc"])
    xd_ap, xd_bap, xd_bshots, xd_clip = num(w["xd_ap"]), num(w["xd_burst_ap"]), num(w["xd_burst_shots"]), num(w["xd_clip"])
    out, notes = {}, []
    peer = cls["vanilla_peer"]
    if br.get("line"):
        return scale_line_row(w, cls, br)
    base = line_stem(br, w["class"])
    out["parent"] = base or peer
    look = (base or f"{br['base']}_{LINE_SMG_LOOK}") if br.get("base") else peer + br["look_suffix"] if (VANILLA / f"template/groundcombat/item/weapon/{peer}{br['look_suffix']}.json").exists() else peer
    out["look"] = look
    cells = br["cells"].split(";") if br.get("cells") else None        # one clip per class for several MKs (AntiMatter)
    out["ammo"] = f"xo_{w['branch']}_{cells[mk - 1]}_{w['class']}" if cells else f"{w['id']}_clip"
    out["name"] = f"{br['display']} {cls['display']} MK{mk}"

    # damage = branch rifle damage[mk] x class ratio x clamp(relative X-Div ratio, 0.8, 1.3), floor: 95 % of the
    # vanilla class line scaled by the branch ladder (no T1 weapon below its T0 MK1 class peer)
    rel = (xd_dmg / rifle_xd) / num(cls["xd_b_dmg_ratio"]) if xd_dmg else 1.0
    rifle_dmg = per_mk(br["rifle_damage"], mk)
    dmg = rifle_dmg * num(cls["damage_ratio"]) * clamp(rel, 0.8, 1.3)
    floor = 0
    if cls.get("floor_peer"):
        floor = peer_stats(cls["floor_peer"])["damage"] * rifle_dmg / 34.0 * 0.95
    # a branch that replaces the vanilla v2 line (Division, README decision 1): at least 5 % above the class's v2 weapon
    v2 = f"{peer}_v2"
    if br.get("hides") and cls.get("floor_peer") and ref_path(ff_ref("weapon", v2)).exists():
        floor = max(floor, math.ceil(peer_stats(v2)["damage"] * 1.05 * rifle_dmg / per_mk(br["rifle_damage"], 1) - 1e-9))
    if floor > dmg:
        notes.append(f"damage floor {rnd(floor)} > formula {rnd(dmg)}")
    out["damage"] = rnd(max(dmg, floor))      # branches with `beats`: replaced below, once the fire modes are known
    out["armour_pen"] = rnd(per_mk(br["armour_pen"], mk) + num(cls["armour_pen_bonus"], 0))
    out["suppression"] = None      # set below: `turn` needs the fire modes
    out["reload_tu"] = rnd(num(cls["reload_tu"]) * float(w.get("rel") or 1))
    out["weight"] = rnd(num(cls["weight"]) * float(per_mk(br.get("mk_weight") or "1", mk)))
    core = bool(cells) and cells[mk - 1] == "core"
    if core:            # the core weighs nothing on its own, so cores that replace spare cells in a backpack do no harm
        out["weight"] += rnd(num(cls["clip_weight"]))
    out["recoil"] = cls.get("recoil", "")

    # fire modes; branches with `beats` keep the MK1 accuracy and burst length, a MK there adds damage, penetration and clip
    own_burst = xd_bshots
    if br.get("beats") and mk > 1:
        first = next(r for r in read_csv("weapons.csv") if r["source"] == w["source"] and r["mk"] == "1"
                     and (r["branch"], r["class"]) == (w["branch"], w["class"]))
        xd_acc, xd_bshots = num(first["xd_acc"]), num(first["xd_burst_shots"])
    acc_delta = clamp((xd_acc - num(cls["xd_b_acc"])) * 0.5, -15, 20) if xd_acc is not None else 0
    ap_single = clamp(xd_ap / num(cls["xd_b_ap"]), 0.75, 1.35) if xd_ap and num(cls["xd_b_ap"]) else 1.0
    ap_burst = clamp(xd_bap / num(cls["xd_b_burst_ap"]), 0.75, 1.35) if xd_bap and num(cls["xd_b_burst_ap"]) else 1.0
    shot_mult = clamp(xd_bshots / num(cls["xd_b_burst_shots"]), 0.5, 3) if xd_bshots and num(cls["xd_b_burst_shots"]) else 1.0
    if br.get("tu_mult"):                     # fixed fire rate of the branch: X-Div's cheaper MK2/MK3 shots would add up to 3x damage
        ap_single = ap_burst = num(w.get("tu")) or num(br["tu_mult"])
    clip = rnd(num(cls["clip"]) * (clamp(xd_clip / num(cls["xd_b_clip"]), 0.5, 3) if xd_clip else 1.0))
    if w.get("mag"):
        clip = int(w["mag"])
    modes = []
    for m in parse_modes(cls["modes"]):
        if m["optional"] and not (xd_bshots or own_burst):
            continue
        burst = m["shots"] > 1
        shots = min(clip, BURST_CAP, max(2, rnd(m["shots"] * shot_mult))) if burst else 1
        tu = rnd(m["pct"] * TU_REF * (ap_burst if burst else ap_single))
        acc = rnd(m["acc"] + acc_delta)
        modes.append([m["fire"], shots, acc, tu, m["name"]])
    # after clamping, a shorter burst stays at most 3/4 of the next longer one (else two modes would be the same mode)
    for short, long in zip(reversed(modes[:-1]), reversed(modes[1:])):
        if short[1] > 1 and short[1] > long[1] * 0.75:
            short[1] = max(2, int(long[1] * 0.75))
    out["modes"] = ";".join(":".join(map(str, m)) for m in modes)
    sup = num(cls["suppression"]) if cls["suppression"] != "turn" else (
        turn_factor(w["class"]) * vanilla_turn(peer, "soldier")
        / max_shots([{"tu": m[3], "shots": m[1]} for m in modes], FF_SHOOTERS["soldier"][0], clip))
    out["suppression"] = rnd(sup * num(br["suppression_mult"]))
    if br.get("base"):
        tu_shots = max_shots([{"tu": m[3], "shots": m[1]} for m in modes], FF_SHOOTERS["soldier"][0], clip)
        out["suppression"] = min(out["suppression"], int(line_turn(br, w["class"], peer) / tu_shots + 1e-9))
    pins_as_before(w, out, [{"tu": m[3], "shots": m[1]} for m in modes], clip)
    out.update(economy(w, cls, br))
    if br.get("beats"):
        if w.get("hit"):
            out["damage"] = num(w["hit"])
            notes = [f"`tune`: fire rate {w['tu']} x class TU, damage and magazine"]
        else:
            notes = [goal_damage(w | out, cls, br, clip, out)]
    if cells and cells[mk - 1] in cells[:mk - 1]:       # shares the clip of an earlier MK
        return out, None, notes
    ammo = {"id": out["ammo"], "source": w["source"], "owner": w["owner"], "branch": w["branch"], "tier": w["tier"],
            "mk": w["mk"], "class": w["class"], "weapon": w["id"],
            "name": clip_name(br, cls, mk, cells),
            "parent": line_clip(br, w["class"]) or cls["ammo_peer"], "shots": clip, "weight": 0 if core else num(cls["clip_weight"]),
            "damage_type": br["damage_type"], "research": out["research"]}
    return out, ammo, notes


def clip_name(br, cls, mk, cells) -> str:
    if cells:
        return f"{br['display']} {cls['display']} {cells[mk - 1].capitalize()}"
    beam = br["display"] in ("Pulse", "Sonic", "Fusion") and cls["clip_noun"] in ("Belt", "Shell Box")
    return f"{br['display']} {cls['display']} MK{mk} {'Cell' if beam else cls['clip_noun']}"


def line_stem(br, cls):
    """Vanilla weapon of the branch's `base` line for this class (gauss_rifle ...); None = no `base` or no such weapon."""
    return f"{br['base']}_{LINE_STEM[cls]}" if br.get("base") and cls in LINE_STEM else None


def line_clip(br, cls):
    if not br.get("base"):
        return None
    std = f"{br['base']}_{LINE_CLIP.get(cls) or LINE_STEM[cls]}"
    return ammo_by_standard()[std]


def line_turn(br, cls, peer) -> float:
    key = (br["base"], cls, peer)
    if key not in _LINE_TURN:
        _LINE_TURN[key] = _line_turn(br, cls, peer)
    return _LINE_TURN[key]


_LINE_TURN = {}


def _line_turn(br, cls, peer) -> float:
    """Vanilla maximum suppression per turn of the class in the branch's line. No such weapon: the ballistic class peer x
    what the line's rifle has over the ballistic rifle."""
    if cls in ("cannon", "minigun"):
        return vanilla_turn(line_stem(br, "heavy"), "soldier")
    if line_stem(br, cls):
        return vanilla_turn(line_stem(br, cls), "soldier")
    return vanilla_turn(peer, "soldier") * vanilla_turn(f"{br['base']}_rifle", "soldier") / vanilla_turn("ballistic_rifle", "soldier")


PIN_TUS = range(50, 71)      # soldiers for whom suppression per turn must not drop from one MK to the next
MK_PINS = {}        # (branch, class) -> suppression per turn of the previous MK at PIN_TUS


def pins_as_before(w, out, modes, clip, v2=None):
    """A MK that fits one more burst into the turn would get a smaller value per bullet, and pin worse at every TU where the
    burst still does not fit. So raise the value until no soldier of PIN_TUS pins less than with the MK before."""
    key, shots = (w["branch"], w["class"]), [max_shots(modes, tu, clip) for tu in PIN_TUS]
    old = suppression_turns(*fair_gun(v2_row(w["branch"], w["class"]))) if v2 else MK_PINS.get(key) if int(w["mk"]) > 1 else None
    if old and "suppression" not in (w.get("overrides") or "").split(";"):
        out["suppression"] = max(out["suppression"], *(math.ceil(o / n - 1e-9) for o, n in zip(old, shots) if n))
    value = num(w["suppression"]) if "suppression" in (w.get("overrides") or "").split(";") else out["suppression"]
    MK_PINS[key] = [value * n for n in shots]


def suppression_turns(g, clip) -> list:
    return [val(g["SuppressionDamage"]) * max_shots(ff_modes(g, tu), tu, clip) for tu in PIN_TUS]


SCALED = {}         # rows and clips `scale` has already recomputed in this run: goals read them before the csv on disk
MK_DAMAGE = {}      # (branch, class) -> damage of the previous MK; `scale` meets the rows in MK order


def goals_of(spec, cls) -> list:
    """`branch:mk:factor` list -> [(row, factor)] that exist for the class. `;` = the first that exists, `+` = all of them.
    mk 0 / v2 = the vanilla v1 / v2 weapon of the line `branch`."""
    out = []
    for part in re.split(r"[;+]", spec):
        b, m, f = part.split(":")
        if m in ("0", "v2"):
            stem = f"{b}_{LINE_STEM[cls]}" + ("_v2" if m == "v2" else "") if cls in LINE_STEM and cls not in ("minigun", "cannon") else None
            row = {"id": stem, "source": "vanilla", "class": cls} if stem else None
        else:
            row = next((r for r in read_csv("weapons.csv") if r["branch"] == b and r["mk"] == m and r["class"] == cls
                        and r["source"] == "xdivision"), None)
        if row:
            out.append((SCALED.get(row["id"], row), float(f)))
            if ";" in spec:
                break
    return out


def goal_damage(w, cls, br, clip, out) -> str:
    """Lowest damage per hit that reaches, times mk_gain[mk]: every `beats` goal at ARMOUR_REF and every `beats_heavy` goal at
    ARMOUR_HEAVY (branches.csv); and at least 1 above the MK before. The csv's rifle_damage only feeds the formula damage
    that this replaces."""
    mk, key = int(w["mk"]), (w["branch"], w["class"])
    dist, g, gain = GOAL_RANGE.get(w["class"], GOAL_RANGE_DEFAULT), gen_comps(w), per_mk(br["mk_gain"], mk)
    result = lambda d, arm: turn_result(g | {"Damage": rng(d)}, clip, dist=dist, armour=arm)["armoured"]  # noqa: E731
    need = {}       # armour -> (damage per turn, factor, id) of the hardest goal
    for col, arm in (("beats", ARMOUR_REF), ("beats_heavy", ARMOUR_HEAVY)):
        if br.get(col) and goals_of(br[col], w["class"]):
            need[arm] = max((row_turn(r, arm)["armoured"] * f * gain, f * gain, r["id"]) for r, f in goals_of(br[col], w["class"]))
    dmg = MK_DAMAGE.get(key, 0) + 1 if mk > 1 else 1
    while any(result(dmg, arm) < n[0] for arm, n in need.items()):
        dmg += 1
    MK_DAMAGE[key] = out["damage"] = dmg
    return "; ".join(f"armour {arm}: {result(dmg, arm) / n[0] * n[1]:.2f} x {n[2]} (goal {n[1]:.2f})" for arm, n in need.items())


def scale_line_row(w, cls, br):
    """A MK step on top of a vanilla weapon line (branches.csv `line`, e.g. laser): parent = the line's _v2 weapon, clip =
    the line's own clip, everything but damage, accuracy and cost as that weapon is after the firefight patches."""
    mk = int(w["mk"])
    base = f"{br['line']}_{cls['vanilla_peer'].split('_', 1)[1]}"
    v2 = f"{base}_v2"
    g = resolve(ff_ref("weapon", v2), ff_overlay())
    # the line's own class ratio: v2 damage x branch ladder step (= rifle_damage[mk] x class ratio of the line)
    out = {"parent": v2, "look": v2, "ammo": val(g["CompatibleAmmo"])[0], "name": f"{br['display']} {cls['display']} MK{mk}",
           "damage": rnd(val(g["Damage"]) * per_mk(br["rifle_damage"], mk) / per_mk(br["rifle_damage"], 2)),
           "armour_pen": rnd(val(g.get("ArmourPenetration"), 0.0) + per_mk(br["armour_pen"], mk)),
           "suppression": rnd(val(g["SuppressionDamage"])), "reload_tu": rnd(val(g["ReloadCost"])),
           "weight": rnd(val(g["Weight"])), "recoil": val(g.get("Recoil"), "") if cls["auto"] == "1" else ""}
    delta = clamp((num(w["xd_acc"]) - num(cls["xd_b_acc"])) * 0.5, -15, 20) if w["xd_acc"] else 0
    if w.get("hit"):
        out["damage"] = num(w["hit"])
    out["modes"] = ";".join(f"{m['fire']}:{m['shots']}:{rnd(m['acc'] + delta)}:{m['abs'] or rnd(m['pct'] * TU_REF)}:{m['name']}"
                            for m in parse_modes(modes_to_str(val(g["GCAbilityDefinitions"]))))
    if not w.get("mag"):
        out.update(economy(w, cls, br))
        return out, None, []
    # own, bigger clip (`tune`) = the handling gain of this MK
    clips = {c: n for c, n in ff_clips(g, ff_overlay()).items() if c.startswith(br["line"])}
    clip = int(w["mag"])
    top = line_turn(br | {"base": br["line"]}, w["class"], cls["vanilla_peer"])
    out["suppression"] = min(out["suppression"], int(top / max_shots([{"tu": m["abs"], "shots": m["shots"]} for m in parse_modes(out["modes"])],
                                                                     FF_SHOOTERS["soldier"][0], clip) + 1e-9))
    pins_as_before(w, out, [{"tu": m["abs"], "shots": m["shots"]} for m in parse_modes(out["modes"])], clip, v2)
    out["ammo"] = f"{w['id']}_clip"
    out.update(economy(w, cls, br))
    ammo = {"id": out["ammo"], "source": w["source"], "owner": w["owner"], "branch": w["branch"], "tier": w["tier"], "mk": w["mk"],
            "class": w["class"], "weapon": w["id"], "name": clip_name(br, cls, mk, None),
            "parent": next(c for c in sorted(clips) if not c.endswith("_v2")), "shots": clip, "weight": num(cls["clip_weight"]),
            "damage_type": br["damage_type"], "research": out["research"]}
    return out, ammo, [f"`tune`: damage, magazine {min(clips.values())} -> {clip}"]


def economy(w, cls, br):
    mk, out = int(w["mk"]), {}
    cost = num(cls["cost_peer"]) * num(br["cost_mult"]) * per_mk(br["mk_cost_mult"], mk)
    out["cost"] = rnd(cost / 500) * 500
    alloys = num(cls["alloys"]) + 2 * (mk - 1)
    items = [f"item/alloys:{alloys}"]
    alen = per_mk(br["alenium"], mk)
    if alen:
        items.append(f"item/alenium:{alen}")
    extra = (br.get("extra") or "").split(";")          # one more item per MK
    items += [extra[mk - 1]] if len(extra) >= mk and extra[mk - 1] else []
    out["eng_items"] = ";".join(items)
    out["cores"] = per_mk(br["cores"], mk)
    out["eng_master"] = f"engineering_duration{per_mk(br['eng_duration'], mk)}"
    out["research"] = br[f"research_mk{mk}"]
    out["sort_order"] = num(br["sort_base"]) - 10 * mk + num(cls["sort_offset"])
    return out


def cmd_scale(a):
    weapons, ammo_rows = read_csv("weapons.csv"), read_csv("ammo.csv")
    classes, branches = by_key(read_csv("classes.csv"), "class"), by_key(read_csv("branches.csv"), "branch")
    ammo_by_id = by_key(ammo_rows, "id")
    rx = re.compile(a.ids) if a.ids else None
    rifle_xd = {(w["branch"], w["mk"]): num(w["xd_dmg"]) for w in weapons if w["class"] == "rifle" and w["xd_dmg"]}
    changed = 0
    for w in weapons:
        if w["source"] != "xdivision" or (rx and not rx.search(w["id"])):
            continue
        keep = set(filter(None, (w.get("overrides") or "").split(";")))
        der, ammo, notes = scale_row(w, classes[w["class"]], branches[w["branch"]], rifle_xd[(w["branch"], w["mk"])])
        for k, v in der.items():
            if k in keep:
                continue
            if str(w.get(k, "")) != str(v):
                changed += 1
            w[k] = v
        w["notes"] = "; ".join(notes)
        SCALED[w["id"]] = w
        if ammo is not None:
            SCALED[ammo["id"]] = ammo
        if ammo is not None and w.get("slice"):
            ammo["slice"] = w["slice"]
        if ammo is None:      # uses a vanilla clip
            continue
        old = ammo_by_id.get(ammo["id"])
        if old is None:
            ammo_rows.append(ammo)
            ammo_by_id[ammo["id"]] = ammo
            changed += 1
        else:
            akeep = set(filter(None, (old.get("overrides") or "").split(";")))
            for k, v in ammo.items():
                if k not in akeep:
                    if str(old.get(k, "")) != str(v):
                        changed += 1
                    old[k] = v
    ladder_check(weapons)
    broken = [] if rx else fair_check(weapons) + campaign_check(weapons) + pin_check(weapons)
    for line in broken:
        print("ERROR " + line)
    print(f"scale: {changed} cell(s) {'written' if a.write else 'would change (use --write)'}")
    if a.write:
        write_csv("weapons.csv", weapons, header_of("weapons.csv"))
        write_csv("ammo.csv", ammo_rows, header_of("ammo.csv"))
    return 1 if broken else 0


def campaign_check(weapons) -> list:
    """The rules of the whole campaign, every gun in the order the player gets it (tools/xo_ladder.py)."""
    sys.modules.setdefault("xo_gen", sys.modules[__name__])       # one module, also when this file is the script
    import xo_ladder
    return xo_ladder.check(weapons)


def pin_check(weapons) -> list:
    """Suppression per turn never drops from one MK to the next (vanilla lines: v1, v2, then our MK3)."""
    lines, bad = {}, []
    for w in weapons:
        if w["source"] == "xdivision" and w["damage"] and w["class"] in LINE_STEM | {"cannon": "", "minigun": ""}:
            old = [v2_row(w["branch"], w["class"])] if w["mk"] == "3" and ref_path(
                ff_ref("weapon", f"{w['branch']}_{LINE_STEM.get(w['class'])}_v2")).exists() and (w["branch"], w["class"]) not in lines else []
            lines.setdefault((w["branch"], w["class"]), [o | {"id": o["id"].removesuffix("_v2")} for o in old] + old).append(w)
    for guns in lines.values():
        turns = [suppression_turns(*fair_gun(w)) for w in sorted(guns, key=lambda w: w.get("mk") or "0")]
        for w, old, new in zip(guns[1:], turns, turns[1:]):
            low = [tu for tu, a, b in zip(PIN_TUS, old, new) if b < a - 1e-6]
            if low:
                bad.append(f"{w['id']}: less suppression per turn than the MK before at {low[0]} to {low[-1]} TU")
    return bad


def ladder_check(weapons):
    """Warn when a weapon has less damage than a same-class weapon on an earlier (tier, mk) step."""
    rows = [w for w in weapons if w.get("damage") and w.get("tier") not in ("", None)]
    # branches with `beats` are measured in damage per turn, not per hit: only their own MK steps have to rise
    goal = {b["branch"] for b in read_csv("branches.csv") if b.get("beats")}
    for w in rows:
        t, m = int(w["tier"]), int(w["mk"])
        for v in rows:
            if v["class"] == w["class"] and (v["branch"] == w["branch"] or not goal & {v["branch"], w["branch"]}) and (int(v["tier"]), int(v["mk"])) < (t, m) and num(v["damage"]) > num(w["damage"]) \
                    and "vanilla" != w["source"]:
                print(f"  ladder: {w['id']} (T{t} MK{m}) damage {w['damage']} < {v['id']} (T{v['tier']} MK{v['mk']}) {v['damage']}")
                break


def cmd_vanilla_rows(a):
    header = header_of("weapons.csv")
    rx = re.compile(a.regex)
    w = csv.DictWriter(sys.stdout, fieldnames=header, lineterminator="\n")
    for f in sorted((VANILLA / "template/groundcombat/item/weapon").glob("*.json")):
        if not rx.search(f.stem):
            continue
        s = peer_stats(f.stem)
        cls = {"pistol": "pistol", "smg": "smg", "rifle": "rifle", "shotgun": "shotgun", "sniper": "sniper",
               "lmg": "heavy"}.get(re.sub(r"^[a-z]+_([a-z]+).*", r"\1", f.stem), "")
        w.writerow({"id": f.stem, "source": "vanilla", "owner": "vanilla", "branch": f.stem.split("_")[0],
                    "tier": a.tier, "mk": 2 if f.stem.endswith("_v2") else 1, "class": cls, "name": s["display"],
                    "parent": (s["parent"] or "").split("/")[-1][:-5], "look": f.stem, "ammo": s.get("ammo_file", ""),
                    "damage": num(s["damage"]), "armour_pen": num(s["armour_pen"]),
                    "suppression": num(s["suppression"]), "reload_tu": num(s["reload_tu"]),
                    "weight": num(s["weight"]), "modes": s["modes"], "cost": num(s.get("cost")) or "",
                    "eng_items": s.get("eng_items", ""), "eng_master": (s.get("eng_master") or "").split("/")[-1][:-5],
                    "research": s.get("research", ""), "sort_order": num(s.get("sort_order")) or ""})
    return 0


# ================================================================ template builders
def tref(ref):
    return {"$content": ref, "$t": "ar_Template"}


def rng(v, mx=FMAX, mn=0.0):
    return {"_min": mn, "_val": float(v), "_max": mx}


def comp(t, content):
    return {"$content": content, "$t": t}


def stores():
    return {"$content": "Stores", "$t": "MainBaseSlots"}


def recovered(st_ref):
    return {"$content": [{"Elements": [[1.0, {"Value": {"Parent": tref(st_ref), "_components": [
        {"_min": 0.0, "_val": 1.0, "_max": float("inf"), "$t": "Quantity"}]}, "$t": "0"}]]}], "$t": "RecoveredItems"}


def no_loc(ref):
    """Empty LocalizableGUID when the Parent chain carries a translated one (it would replace our plain text)."""
    try:
        has = bool(val(resolve(ref).get("LocalizableGUID"), []))
    except KeyError:
        has = False
    return [comp("LocalizableGUID", [])] if has else []


def doc(parent, name, comps):
    return {"version": "0.1.0", "asset": {"Parent": tref(parent), "Name": name, "_components": comps, "$t": "4"}, "$t": "15"}


_MODE_NAMES = None


def mode_names() -> set:
    """Fire-mode names that have a translation. The weapon tooltip prints ability.localized_name, which is empty for
    any other name (GCAbilityDefinition.LocalizedName: GUID from the name, no fallback text)."""
    global _MODE_NAMES
    if _MODE_NAMES is None:
        with open(VANILLA / "data/common/localization/locales/en-US.csv", encoding="utf-8-sig", newline="") as f:
            _MODE_NAMES = {r[2] for r in csv.reader(f) if len(r) > 2 and r[1].endswith("/GCAbilityDefinitions/DisplayName")}
    return _MODE_NAMES


def recoil_of(comps, strength) -> float:
    """Recoil per shot after the weapon's Strength modifier (FirearmConflict.CalculateRecoilModifierForBurst)."""
    r = val(comps.get("Recoil"), 0.0)
    f = ((comps.get("AttributeGameLogicFunction") or {}).get("RecoilAttack") or {})
    f = f.get("&v") if isinstance(f, dict) else None
    if f and f["Transform"].get("Target", "").endswith(".Strength"):
        d = strength * f["Multiplier"]
        r += max(d, f["Cap"]) if f["Cap"] < 0 else min(d, f["Cap"])
    return clamp(r, 0.0, 1.0)


def burst_sum(n, recoil) -> float:
    """Expected hits of an n-shot burst in units of the first shot's hit chance: shot i has chance x (1-recoil)^i."""
    return sum((1 - recoil) ** i for i in range(n))


def flat_range(comps, dist) -> int:
    """Hit chance added by range (FirearmConflict.ComputeFlatRangeChance)."""
    return rnd(max(0.0, val(comps.get("ShortRange"), 0) - max(0, dist - 1)) * val(comps.get("ShortRangeBonus"), 0) * 100)


def recoil_comps(recoil) -> list:
    """Recoil component. The game subtracts 0.001 x Strength (max 0.1) and does not clamp at 0: below 0.1 a strong
    shooter would gain accuracy per shot. So lower values also take the lasers' halved Strength rule (max 0.05)."""
    if recoil is None:
        return []
    out = [{"_min": 0.0, "_val": float(recoil), "_max": 1.0, "$t": "Recoil"}]
    if recoil < 0.1:
        rule = json.loads(json.dumps(resolve(ff_ref("weapon", "laser_rifle"))["AttributeGameLogicFunction"]))
        rule["AccuracyAttack"] = False      # the lasers' accuracy bonus for poor shooters is not part of the recoil rule
        out.append(rule)
    return out


def check_recoil(name, comps):
    if val(comps.get("Recoil")) is not None and recoil_of(comps, 1000) <= 0 and recoil_cap(comps) + val(comps["Recoil"]) < -1e-9:
        raise SystemExit(f"xo_gen: {name}: Recoil {val(comps['Recoil'])} turns negative for strong shooters")


def recoil_cap(comps) -> float:
    f = ((comps.get("AttributeGameLogicFunction") or {}).get("RecoilAttack") or {})
    return f["&v"]["Cap"] if isinstance(f, dict) and f.get("&v") else 0.0


def importance(modes, comps):
    """AI weight per mode. The AI scores one cast as hit% x damage x Shots x ImportanceScale
    (FirearmConflict.ComputeBaseWorth) and ignores recoil. We set the weight so that a burst scores the same as the
    reference mode at AI_CROSSOVER tiles: closer the burst wins, further away the reference does. Reference = the most
    accurate single shot, or the shortest burst of a weapon that has only bursts. A burst that is as accurate as the
    single shot (rocket salvo) has no such range: it is weighed by TU cost instead. Never above 1."""
    singles = [m for m in modes if m["shots"] == 1]
    ref = max(singles, key=lambda m: m["acc"]) if singles else min(modes, key=lambda m: m["shots"])
    flat = flat_range(comps, AI_CROSSOVER)
    out = []
    for m in modes:
        if m is ref or m["shots"] == 1 or not m["abs"]:
            out.append(1.0)
        elif m["acc"] >= ref["acc"]:
            out.append(min(1.0, round(ref["abs"] / m["abs"], 2)))
        else:
            out.append(min(1.0, round((ref["acc"] * AI_ACCURACY / 100 + flat) * ref["shots"]
                                      / ((m["acc"] * AI_ACCURACY / 100 + flat) * m["shots"]), 2)))
    return out


def abilities(modes, peer_abilities, comps):
    """Full GCAbilityDefinitions list. Shape (Trajectory, ShotsDelay, Tooltip ...) copied from the peer's ability of the
    same FireMode, else from the peer's first multi-shot / first ability. comps = the weapon's resolved components."""
    by_fire = {ab["FireMode"]: ab for ab in peer_abilities if ab.get("$t") == "114"}
    multi = next((ab for ab in peer_abilities if ab.get("$t") == "114" and ab["Shots"] > 1), None)
    first = next(ab for ab in peer_abilities if ab.get("$t") == "114")
    out = []
    parsed = parse_modes(modes)
    names = [m["name"] for m in parsed]
    if len(set(names)) != len(names):
        raise SystemExit(f"xo_gen: two fire modes share a name, the game would drop one (abilities are keyed by name): {modes}")
    if set(names) - mode_names():
        raise SystemExit(f"xo_gen: fire-mode name without translation (blank in the weapon tooltip): {sorted(set(names) - mode_names())}")
    for m, weight in zip(parsed, importance(parsed, comps)):
        base = by_fire.get(m["fire"]) or (multi if m["shots"] > 1 and multi else first)
        ab = json.loads(json.dumps(base))
        ab["FireMode"] = m["fire"]
        ab["Shots"] = m["shots"]
        if m["shots"] > 1:
            ab["ShotsDelay"] = (multi or base).get("ShotsDelay", 0.05)
            ab["Crosshair"] = "GC-::-ui/crosshairs/crosshair_" + (m["fire"] if m["fire"] == "burst" else m["fire"] + ".prefab")
        elif m["fire"] in ("snap", "normal", "aimed", "scoped") and m["fire"] not in by_fire:
            ab["Crosshair"] = f"GC-::-ui/crosshairs/crosshair_{m['fire']}"
        ab["Name"] = m["name"] or ab.get("Name", "")
        ab["Accuracy"] = m["acc"]
        ab["AbsoluteCostTimeUnits"] = m["abs"]
        ab["PercentageCostTimeUnits"] = m["pct"]
        ab["ImportanceScale"] = weight
        out.append({k: ab[k] for k in ab if k != "$t"} | {"$t": "114"})
    return {"$content": out, "$t": "GCAbilityDefinitions"}


def sealed(w) -> bool:
    """Gun with a sealed core (branches.csv `cells`): 999 shots, neither reload nor another clip."""
    return w["ammo"].startswith(f"xo_{w['branch']}_core_")


def build_weapon(w, cls, br):
    wid, look = w["id"], w["look"]
    gparent = f"GC-::-item/weapon/{w['parent']}.json"
    peer = resolve(gparent)
    lk = resolve(f"GC-::-item/weapon/{look}.json")
    desc = f"{br['blurb']} {cls.get('blurb_' + w['branch']) or cls['blurb']}".strip()
    desc += f" {w['blurb']}" if w.get("blurb") else ""      # the handling gain of this MK
    if sealed(w):
        desc += " Its sealed core never runs dry: it needs no reload, no cells and no spare cores."
    icon = w.get("icon") or ""
    prototype = dict(lk["Prototype"])
    if w.get("prototype"):
        prototype["value"] = f"GC-::-item/weapon/{w['prototype']}.prefab"
    recoil = recoil_comps(num(w.get("recoil")))
    if br.get("line"):        # the line already has the halved Strength rule together with its accuracy bonus: keep both
        recoil = [c for c in recoil if c["$t"] == "Recoil"]
    check_recoil(w["id"], peer | {c["$t"]: c for c in recoil})
    if len(parse_modes(w["modes"])) > 4:
        raise SystemExit(f"xo_gen: {w['id']}: more than 4 fire modes")
    g = no_loc(gparent) + [
        comp("Name", w["name"]),
        comp("Description", desc),
        rng(w["damage"]) | {"$t": "Damage"},
        rng(w["armour_pen"], 100.0) | {"$t": "ArmourPenetration"},
        rng(w["suppression"]) | {"$t": "SuppressionDamage"},
        rng(w["reload_tu"]) | {"$t": "ReloadCost"},
        rng(w["weight"], float(w["weight"])) | {"$t": "Weight"},
        comp("CompatibleAmmo", [w["ammo"]]),
        abilities(w["modes"], val(peer.get("GCAbilityDefinitions"), []), peer),
        *recoil,
        comp("Portrait", icon or val(lk.get("Portrait"))),
        comp("Silhouette", icon.replace(".png", "_mask.png") or val(lk.get("Silhouette"))),
        prototype,
        dict(lk["FireSounds"]),
        recovered(f"ST-::-item/weapon/{wid}.json"),
    ]
    if br["damage_type"] != val(peer.get("DamageType"), "kinetic"):
        g.append(comp("DamageType", br["damage_type"]))
    if sealed(w):
        g.append(comp("GCItemMeta", "HideAmmoSlot"))
    if br.get("base"):
        if not line_stem(br, w["class"]):         # Parent is the ballistic peer: take the line's physics from its rifle
            rifle = resolve(ff_ref("weapon", f"{br['base']}_rifle"))
            own = [t for t in LINE_COMPS if t in rifle and (t != "AttributeGameLogicFunction" or br["base"] == "laser")]
            g = [c for c in g if c["$t"] not in own] + [dict(rifle[t]) for t in own]
        elif br["base"] == "laser":               # keep the line's own rule: halved Strength effect plus accuracy bonus
            g = [c for c in g if c["$t"] != "AttributeGameLogicFunction"]
    if br.get("line") and not br["blurb"]:        # the vanilla text of the line describes class and laser properties already
        g = [c for c in g if c["$t"] != "Description"]
    sp = peer_stats(re.sub(r"_v2$", "", w["parent"])).get("st_parent") or "ST-::-masters/items/weapon_primary.json"
    sell = rnd(num(w["cost"]) * 1.6 / 1000) * 1000
    s = no_loc(sp) + [
        comp("Name", w["name"]),
        comp("SortOrder", float(w["sort_order"])),
        comp("SellPrice", float(sell)),
        comp("SellPriceTransactionDelta", float(rnd(sell / 8))),
        {"$content": f"ST-::-item/ammo/{w['ammo']}.json", "$valuetypekey": "ar_Template", "$t": "DefaultAmmo"},
    ]
    return {f"template/groundcombat/item/weapon/{wid}.json": doc(gparent, wid, g),
            f"template/strategy/item/weapon/{wid}.json": doc(sp, wid, s)}


def build_ammo(am, br):
    aid = am["id"]
    gparent = f"GC-::-item/ammo/{am['parent']}.json"
    peer = resolve(gparent)
    g = no_loc(gparent) + [
        comp("Name", am["name"]),
        comp("AmmoStandard", aid),
        {"_min": 0.0, "_val": float(am["shots"]), "_max": float(am["shots"]), "$t": "Shots"},
        {"_min": 0.0, "_val": float(am["weight"]), "_max": float(am["weight"]), "$t": "Weight"},
        recovered(f"ST-::-item/ammo/{aid}.json"),
    ]
    if am["damage_type"] != val(peer.get("DamageType"), "kinetic"):
        g.append(comp("DamageType", am["damage_type"]))
    if am.get("icon"):
        g.append(comp("Portrait", am["icon"]))
    sp = "ST-::-masters/items/ammo/ammo.json"
    s = no_loc(sp) + [comp("Name", am["name"])]
    return {f"template/groundcombat/item/ammo/{aid}.json": doc(gparent, aid, g),
            f"template/strategy/item/ammo/{aid}.json": doc(sp, aid, s)}


def items_pq(spec):
    out = []
    for part in filter(None, spec.split(";")):
        item, q = part.rsplit(":", 1)
        out.append({"Quantity": int(float(q)), "Item": tref(f"ST-::-{item}.json"), "Consumes": True,
                    "SlotType": stores(), "Variant": "Cost", "$t": "ItemsPq"})
    return out


def eng_time(resolved):
    """ProgressPoints component with ENG_TIME_FACTOR applied, rounded to 5 man-hours."""
    return {"_min": 0.0, "_val": 0.0, "_max": float(rnd(resolved["ProgressPoints"]["_max"] * ENG_TIME_FACTOR / 5) * 5),
            "$t": "ProgressPoints"}


def half_time(pid):
    """Patch: half the engineering time of one vanilla project. The time comes from the shared duration master, so the
    project gets its own ProgressPoints component; the test on Parent catches a changed master after a game update."""
    ref = f"ST-::-projects/engineering/{pid}.json"
    e, own, rel = resolve(ref), own_comps(ref), f"template/strategy/projects/engineering/{pid}"
    if "ProgressPoints" in own or "Repeatable" not in val(e["ProjectMeta"]).split(","):
        raise SystemExit(f"xo_gen: {pid}: expected a repeatable project without ProgressPoints of its own")
    return {f"{rel}.patch": {"$version": 1, "target": f"{rel}.json", "operations": [
        {"op": "test", "path": "/Parent/$content", "value": e["__parent__"]},
        {"op": "add", "path": "/_components/-", "value": eng_time(e)}]}}


def build_engineering(w, br, core_ok):
    pid = w["id"]
    parent = f"ST-::-masters/projects/engineering/{w['eng_master']}.json"
    items = items_pq(w["eng_items"])
    cores = num(w.get("cores"), 0)
    if cores and core_ok:
        items += items_pq(f"{br['core_item']}:{cores}")
    prereq = [
        {"Operator": "All", "Number": 0, "selector": {"Player": "xenonauts", "$t": "PlayerSe"},
         "prerequisites": [{"value": float(w["cost"]), "Variant": "Cost", "$t": "CashPq"}], "Variant": "Cost",
         "$t": "ADelegatePq"},
        {"Project": tref(f"ST-::-projects/research/{w['research']}.json"), "Status": "Finished", "Variant": "Unlocks",
         "$t": "ProjectPq"},
    ]
    if items:
        prereq.append({"Operator": "All", "Number": 0, "selector": {"Target": None, "$t": "MyGeoBaseSe"},
                       "prerequisites": items, "Variant": "Cost", "$t": "ADelegatePq"})
    fsm = {"TriggerEffects": {}, "EntryEffects": {"Finished": [
        {"selector": {"Target": None, "$t": "MyGeoBaseSe"}, "effects": [
            {"Quantity": 1.0, "Rounding": "None", "Item": tref(f"ST-::-item/weapon/{w['id']}.json"),
             "SlotType": stores(), "$t": "DeltaItemEffect"}], "$t": "ADelegateEffect"}]},
        "ExitEffects": {}, "Prerequisites": {}, "State": "Setup", "$t": "ProjectFSM"}
    gc = resolve(f"GC-::-item/weapon/{w['look']}.json")
    c = no_loc(parent) + [
        comp("Name", w["name"]),
        comp("Description", f"Produces one {w['name']} for our soldiers to use on the battlefield." +
             (f" {br['blurb']}" if br.get("line") and br["blurb"] else "") + (f" {w['blurb']}" if w.get("blurb") else "")),       # what the price buys, where the player pays it
        comp("Portrait", w.get("icon") or val(gc.get("Portrait"))),
        comp("Prerequisites", prereq),
        eng_time(resolve(parent)),
        fsm,
        comp("SortCategoriesReference", [tref("ST-::-sort_categories/project/engineering/soldier_weapons.json")]),
        comp("SortOrder", float(w["sort_order"]) - 1300.0),
    ]
    return {f"template/strategy/projects/engineering/{pid}.json": doc(parent, pid, c)}


# ================================================================ variants (weapons.csv source=variant)
# Not a class x MK step but one changed copy of a vanilla weapon. branch `alien`: class alien_item = the captured item the
# strategy screen stores, every other class = a gun in alien hands (loadout twin in strategy) that is recovered as `recovers`. branch `vehicle`: gun and
# clip in both screens plus the one-time engineering project that replaces the older turrets (`upgrades`).
def loot(spec):
    """'item/x;item/alloys' -> RecoveredItems, one certain piece of each."""
    out = [recovered(f"ST-::-{i}.json")["$content"][0] for i in spec.split(";")]
    return {"$content": out, "$t": "RecoveredItems"}


def build_variant(w) -> dict:
    wid = w["id"]
    if w["branch"] == "kit":
        return build_kit(w)
    if w["branch"] == "mech":
        return build_mech(w)
    if w["class"] == "alien_item":
        sp = f"ST-::-item/weapon/{w['parent']}.json"
        own = own_comps(sp)
        meta = ",".join(t for t in val(own["SItemMeta"]).split(",") if t != "Junk")      # Junk sells itself after a mission
        sp = own_parent(sp)
        return {f"template/strategy/item/weapon/{wid}.json": doc(sp, wid, no_loc(sp) + [
            comp("Name", w["name"]), comp("SellPrice", float(w["cost"])), comp("SortOrder", float(w["sort_order"])),
            comp("SItemMeta", meta), dict(own["TooltipReference"])])}
    gparent = f"GC-::-item/weapon/{w['parent']}.json"
    peer = resolve(gparent, ff_overlay())
    g = no_loc(gparent) + [comp("Name", w["name"]), rng(w["damage"]) | {"$t": "Damage"}]
    if w["blurb"]:
        g.append(comp("Description", w["blurb"]))
    for col, typ, mx in (("armour_pen", "ArmourPenetration", 100.0), ("armour_destruction", "ArmourDestruction", 100.0),
                         ("emp", "EMPDamage", FMAX), ("suppression", "SuppressionDamage", FMAX)):
        if w[col]:
            g.append(rng(w[col], mx) | {"$t": typ})
    if w["modes"]:
        g.append(abilities(w["modes"], val(peer["GCAbilityDefinitions"]), peer))
    if w.get("icon"):
        g.append(comp("Portrait", w["icon"]))
        if w["class"] != "vehicle_lmg":          # vanilla has no mask for this gun
            g.append(comp("Silhouette", w["icon"].replace(".png", "_mask.png")))
    if w.get("prototype"):
        g.append(dict(peer["Prototype"]) | {"value": f"GC-::-item/weapon/{w['prototype']}.prefab"})
    if wid in OWN_TURRETS:
        g.append(turret_pictures(wid))
    out = {}
    if w["branch"] == "alien":
        g.append(loot(w["recovers"]))
        clip = by_key(read_csv("ammo.csv"), "id").get(w["ammo"]) if w.get("ammo") else None
        if clip:            # the damage type of a shot is the clip's, not the gun's (FirearmConflict.DamageType)
            out |= build_alien_clip(clip)
            g += [comp("DamageType", clip["damage_type"]), comp("CompatibleAmmo", [clip["id"]])]
        sref = f"ST-::-item/weapon/{w['parent']}.json"      # crew loadouts are strategy data: they name this twin
        sp, own = own_parent(sref), own_comps(sref)
        out[f"template/strategy/item/weapon/{wid}.json"] = doc(sp, wid, no_loc(sp) + [comp("Name", w["name"])] + [
            ({"$content": f"ST-::-item/ammo/{clip['id']}.json", "$valuetypekey": "ar_Template", "$t": "DefaultAmmo"}
             if clip and t == "DefaultAmmo" else dict(own[t])) for t in ("DefaultAmmo", "SellPrice", "Weight") if t in own])
    else:
        g.append(loot(f"item/weapon/{wid}"))
        kind = [comp("DamageType", w["damage_type"])] if w.get("damage_type") else []      # the clip's type counts for the shot
        g += kind
        single = w["class"] == "vehicle_lmg"       # one gun per build, like the Plasma Heavy Machinegun
        sp = own_parent(f"ST-::-item/weapon/{w['parent']}.json")
        out[f"template/strategy/item/weapon/{wid}.json"] = doc(sp, wid, no_loc(sp) + [
            comp("Name", w["name"]),
            {"$content": f"ST-::-item/ammo/{wid}.json", "$valuetypekey": "ar_Template", "$t": "DefaultAmmo"},
            comp("IgnoredValidators", ["Common.Validation.TemplateValidators.TemplateParentValidator"])] +
            ([comp("SItemMeta", "ExcludeFromBaseStoresSell,ShowAmmoInArmory,Transferable")] if single else []))
        ap, sap = f"GC-::-item/ammo/{w['parent']}.json", "ST-::-masters/items/ammo/ammo.json"
        out[f"template/groundcombat/item/ammo/{wid}.json"] = doc(ap, wid, no_loc(ap) + [
            comp("Name", ammo_name(w)), loot(f"item/ammo/{wid}")] + kind)
        out[f"template/strategy/item/ammo/{wid}.json"] = doc(sap, wid, no_loc(sap) + [
            comp("Name", ammo_name(w)), dict(own_comps(f"ST-::-item/ammo/{w['parent']}.json")["Weight"])])
        out |= build_project(wid, f"{w['name']} (Vehicles)", f"Produces one {w['name']}. {w['blurb']}", w["icon"], w, w["research"].split(";"),
                             [(f"item/weapon/{wid}", 1)], "vehicles", f"item/ammo/{wid}") if single else \
            build_upgrade(w, w.get("icon") or val(peer["Portrait"]))
    out[f"template/groundcombat/item/weapon/{wid}.json"] = doc(gparent, wid, g)
    return out


def rank_pq(rank) -> dict:
    return {"Target": "Xenonauts.Common.Components.Combatant.Rank", "Compare": "Is", "Value": comp("Rank", rank),
            "UseInventoryType": False, "Variant": "Unlocks", "$t": "DLEPq"}


def rank_rule(*ranks) -> dict:
    """Slot rule: only a unit of one of these ranks can carry the item, as on the droid's guns."""
    return comp("InventorySlotAddPrerequisites", [{"Prerequisite": {"Forward": "Slot", "Delegate": {
        "Operator": "Any" if len(ranks) > 1 else "All", "Number": 0, "selector": {
            "OneComponent": "Xenonauts.Common.Components.Item.InventorySlotOwnerLink", "$t": "OneEntitySe"},
        "prerequisites": [rank_pq(r) for r in ranks], "Variant": "Unlocks", "$t": "ADelegatePq"},
        "Variant": "Unlocks", "$t": "ForwardInventorySlotPq"}, "Variant": "Unlocks", "$t": "IgnoreInTestWrapperPq"}])


URSA_ONLY = {"xo_mech_gun_singularity": "xo_mech_ursa_full"}     # fits the 3x3 mech alone; the build also asks for this research


def build_mech(w) -> dict:
    """Mech gun: child of a hand gun (picture, model, sounds), carried only by mechs (xo_mech, and the 3x3 xo_mech_big), with a built-in magazine of its own
    that nobody can change in the field. One gun per build; its ammunition is unlimited afterwards, as for the droid's guns."""
    wid, clip = w["id"], by_key(read_csv("ammo.csv"), "id")[w["ammo"]]
    gref = f"GC-::-item/weapon/{w['parent']}.json"
    peer = resolve(gref, ff_overlay()) if ref_path(gref).exists() else gen_comps(by_key(read_csv("weapons.csv"), "id")[w["parent"]])
    g = [comp("LocalizableGUID", []), comp("Name", w["name"]), comp("Description", w["blurb"]), rng(w["damage"]) | {"$t": "Damage"},
         rng(w["armour_pen"], 100.0) | {"$t": "ArmourPenetration"}, rng(w["suppression"]) | {"$t": "SuppressionDamage"},
         rng(w["armour_destruction"], 100.0) | {"$t": "ArmourDestruction"}, rng(0) | {"$t": "Weight"},
         abilities(w["modes"], val(peer["GCAbilityDefinitions"]), peer), comp("DamageType", clip["damage_type"]),
         comp("CompatibleAmmo", [clip["id"]]), comp("GCItemMeta", "Reloadable,Integrated,HideAmmoSlot"),
         rank_rule(*(("xo_mech_big",) if wid in URSA_ONLY else ("xo_mech", "xo_mech_big"))),
         comp("Portrait", w["icon"]), comp("Silhouette", w["icon"].replace(".png", "_mask.png")), loot(f"item/weapon/{wid}")]
    if w["emp"]:
        g.append(rng(w["emp"]) | {"$t": "EMPDamage"})
    aref, sap, sp = f"GC-::-item/ammo/{clip['parent']}.json", "ST-::-masters/items/ammo/ammo.json", "ST-::-masters/items/weapon_primary.json"
    n = float(clip["shots"])
    return {f"template/groundcombat/item/weapon/{wid}.json": doc(gref, wid, g),
            f"template/strategy/item/weapon/{wid}.json": doc(sp, wid, no_loc(sp) + [
                comp("Name", w["name"]), {"$content": f"ST-::-item/ammo/{clip['id']}.json", "$valuetypekey": "ar_Template", "$t": "DefaultAmmo"},
                comp("SItemMeta", "ExcludeFromBaseStoresSell,ShowAmmoInArmory,Transferable"), comp("SortOrder", float(w["sort_order"]) - 260)]),
            f"template/groundcombat/item/ammo/{clip['id']}.json": doc(aref, clip["id"], [
                comp("LocalizableGUID", []), comp("Name", clip["name"]), comp("AmmoStandard", clip["id"]), comp("DamageType", clip["damage_type"]),
                {"_min": 0.0, "_val": n, "_max": n, "$t": "Shots"}, {"_min": 0.0, "_val": 1.0, "_max": 1.0, "$t": "Weight"},
                comp("Portrait", clip["icon"]), loot(f"item/ammo/{clip['id']}")]),
            f"template/strategy/item/ammo/{clip['id']}.json": doc(sap, clip["id"], no_loc(sap) + [comp("Name", clip["name"])])} | \
        build_project(wid, w["name"], f"Produces one {w['name']} for {'an URSA' if wid in URSA_ONLY else 'a mech of any model'}, with ammunition. {w['blurb']}", w["icon"], w,
                      w["research"].split(";") + ([URSA_ONLY[wid]] if wid in URSA_ONLY else []), [(f"item/weapon/{wid}", 1)], "vehicles", f"item/ammo/{clip['id']}")


def build_alien_clip(c) -> dict:
    """Clip in alien hands: ground-combat copy of `parent` plus the strategy twin that loadouts name."""
    gref, sref = f"GC-::-item/ammo/{c['parent']}.json", f"ST-::-item/ammo/{c['parent']}.json"
    sp, own = own_parent(sref), own_comps(sref)
    g = [comp("Name", c["name"]), comp("AmmoStandard", c["id"]), comp("DamageType", c["damage_type"]),
         {"_min": 0.0, "_val": float(c["shots"]), "_max": float(c["shots"]), "$t": "Shots"}]
    if c.get("icon"):
        g.append(comp("Portrait", c["icon"]))
    return {f"template/groundcombat/item/ammo/{c['id']}.json": doc(gref, c["id"], no_loc(gref) + g),
            f"template/strategy/item/ammo/{c['id']}.json": doc(sp, c["id"], no_loc(sp) + [
                comp("Name", c["name"]), dict(own["SellPrice"])])}


# ---------------------------------------------------------------- kit (weapons.csv branch=kit): HEVY rounds, grenades and
# vehicle guns that vanilla has but never grants. `project` = the engineering project, `fire` = chance of fire per tile.
FIRE = "GC-::-blueprints/common/common/simple/effect/environmental/fire_spreading_1x1.json"
KIT_BUILD = 3             # pieces per build, like xo_grenade_stungas
STOCKED = "ExcludeFromBaseStoresSell,Transferable"      # counted item (every piece is built), cannot be sold


def patch(rel, ops) -> dict:
    return {"$version": 1, "target": rel, "operations": ops}


def set_ops(ref, comps) -> list:
    """Patch operations that give the vanilla file `ref` these components, whether it has its own or inherits them.
    A translated text would win over ours, so Name and Description switch the localisation off."""
    own, ops = own_comps(ref), []
    if any(c["$t"] in ("Name", "Description") for c in comps) and "LocalizableGUID" in own:
        ops.append({"op": "replace", "path": "/_components/<LocalizableGUID>/$content", "value": []})
    for c in comps:
        if c["$t"] not in own:
            ops.append({"op": "add", "path": "/_components/-", "value": c})
            continue
        key = "_val" if "_val" in c else "$content"
        path = f"/_components/<{c['$t']}>/{key}"
        ops += [{"op": "test", "path": path, "value": own[c["$t"]][key]}, {"op": "replace", "path": path, "value": c[key]}]
    return sorted(ops, key=lambda o: o["op"] != "test")      # tests first: a failed one must leave the file untouched


def set_patch(ref, comps, stem=None) -> dict:
    """{file: patch}. `stem` puts it into patches/ because the `firefight` command owns the .patch beside the template."""
    rel = f"template/{SCREEN[ref[:2]]}/{ref.split('-::-', 1)[1]}"
    return {f"patches/{stem}.patch" if stem else re.sub(r"\.json$", ".patch", rel): patch(rel, set_ops(ref, comps))}


def build_project(pid, name, text, portrait, w, gates, give, category, ammo=None) -> dict:
    """Repeatable engineering project: `give` = [(item, count)] into the base; `ammo` = its clip becomes unlimited."""
    parent = f"ST-::-masters/projects/engineering/{w['eng_master']}.json"
    prereq = [{"Operator": "All", "Number": 0, "selector": {"Player": "xenonauts", "$t": "PlayerSe"},
               "prerequisites": [{"value": float(w["cost"]), "Variant": "Cost", "$t": "CashPq"}], "Variant": "Cost",
               "$t": "ADelegatePq"}]
    prereq += [{"Project": tref(f"ST-::-projects/research/{g}.json"), "Status": "Finished", "Variant": "Unlocks",
                "$t": "ProjectPq"} for g in gates]
    if w["eng_items"]:
        prereq.append({"Operator": "All", "Number": 0, "selector": {"Target": None, "$t": "MyGeoBaseSe"},
                       "prerequisites": items_pq(w["eng_items"]), "Variant": "Cost", "$t": "ADelegatePq"})
    done = [{"selector": {"Target": None, "$t": "MyGeoBaseSe"}, "effects": [
        {"Quantity": float(n), "Rounding": "None", "Item": tref(f"ST-::-{i}.json"), "SlotType": stores(), "$t": "DeltaItemEffect"}
        for i, n in give], "$t": "ADelegateEffect"}]
    if ammo:
        ref = tref(f"ST-::-{ammo}.json")
        done += [{"selector": {"Group": "Xenonauts.Strategy.Components.GeoBaseGroup", "$t": "GEntitySe"}, "effects": [
            {"Quantity": float("inf"), "Rounding": "None", "Item": ref, "SlotType": stores(), "$t": "DeltaItemEffect"}],
            "$t": "AManyDelegateEffect"},
            {"selector": {"Tag": "Xenonauts.Common.CampaignTag", "$t": "TaggedEntitySe"}, "effects": [
                {"Quantity": float("inf"), "Item": ref, "SlotType": stores(), "$t": "AddItemToGeoBaseRequisitionEffect"}],
             "$t": "ADelegateEffect"}]
    return {f"template/strategy/projects/engineering/{pid}.json": doc(parent, pid, no_loc(parent) + [
        eng_time(resolve(parent)), comp("Name", name), comp("Description", text), comp("Portrait", portrait),
        comp("Prerequisites", prereq),
        {"TriggerEffects": {}, "EntryEffects": {"Finished": done}, "ExitEffects": {}, "Prerequisites": {}, "State": "Setup",
         "$t": "ProjectFSM"},
        comp("SortCategoriesReference", [tref(f"ST-::-sort_categories/project/engineering/{category}.json")]),
        comp("SortOrder", float(w["sort_order"]))])}


def fire_vector(ref, chance) -> dict:
    v = json.loads(json.dumps(resolve(ref)["DamageVector"]))
    v["SpawnOnExplosion"] = [{"Chance": int(chance), "Quantity": False, "Template": tref(FIRE), "SpawnStyles": False, "AIWorth": 0.0}]
    return v


def ammo_name(w):
    """As vanilla writes it: 'Laser Cannon Ammo (Vehicle)'."""
    name, tag, _ = w["name"].partition(" (Vehicle)")
    return f"{name} Ammo{tag}"


# In a project the blurb of the item follows "Produces three ...": there it speaks of several.
KIT_MANY = (("Bursts into", "Each bursts into"), ("Sets most", "They set most"))
KIT_BLOCKED = {"xo_hevy_smoke"}     # every new campaign owns these without limit (GeoBaseSystem.CreatePrototypeGeoBase); the id stays for saves


def build_kit(w) -> dict:
    kind, icon = w["class"], w["icon"]
    wid = w["id"] if kind in ("round", "grenade") else w["parent"]       # a vanilla item is named by `parent`, ids stay unique
    text = {"vehicle_lmg": f"Produces one {w['name']}. ", "grenade": f"Produces three {w['name']}s. "}.get(
        kind, f"Produces three magazines of {w['name']}. ")
    if kind in ("round", "grenade"):                     # new item, child of a vanilla one
        folder = "ammo" if kind == "round" else "weapon"
        gref, sref = f"GC-::-item/{folder}/{w['parent']}.json", f"ST-::-item/{folder}/{w['parent']}.json"
        look, sp = icon or val(resolve(gref)["Portrait"]), own_parent(sref)
        g = [comp("Name", w["name"]), comp("Description", w["blurb"]), comp("Portrait", look),
             comp("DamageType", w["damage_type"]), fire_vector(gref, w["fire"]), loot(f"item/{folder}/{wid}")]
        g.append(rng(w["damage"]) | {"$t": "DamageModifier" if kind == "round" else "Damage"})
        out = {f"template/groundcombat/item/{folder}/{wid}.json": doc(gref, wid, no_loc(gref) + g),
               f"template/strategy/item/{folder}/{wid}.json": doc(sp, wid, no_loc(sp) + [
                   comp("Name", w["name"]), comp("SortOrder", float(own_comps(sref)["SortOrder"]["$content"]) + 0.5),
                   comp("SItemMeta", STOCKED)] + [dict(own_comps(sref)[t]) for t in ("Weight",) if t in own_comps(sref)])}
    elif kind == "round_vanilla":
        folder, gref, sref = "ammo", f"GC-::-item/ammo/{wid}.json", f"ST-::-item/ammo/{wid}.json"
        look, g = icon or val(resolve(gref)["Portrait"]), []
        if w["blurb"]:
            g.append(comp("Description", w["blurb"]))
        if w["blurb"] and w["name"] != val(resolve(gref)["Name"]):
            g.append(comp("Name", w["name"]))
        if icon:
            g.append(comp("Portrait", icon))
        if w["armour_destruction"]:
            v = float(w["armour_destruction"])
            g.append({"_min": 0.0, "_val": v, "_max": v, "$t": "ArmourDestructionModifier"})
        s = [comp("SItemMeta", STOCKED)]
        if w["blurb"]:
            s.append(comp("SortOrder", 1000.5))          # vanilla: same 1000 as tier 1 to 3
        out = set_patch(sref, s) | (set_patch(gref, g) if g else {})
    else:                                                # vehicle_lmg, vehicle_rocket
        gref, sref = f"GC-::-item/weapon/{wid}.json", f"ST-::-item/weapon/{wid}.json"
        look, g = icon or val(resolve(gref)["Portrait"]), [comp("Description", w["blurb"])]
        named = w["name"] != val(resolve(gref)["Name"])
        if named:
            g.insert(0, comp("Name", w["name"]))
        if icon:
            g.append(comp("Portrait", icon))
        if w["damage"]:
            g.append(rng(w["damage"]) | {"$t": "Damage"})
        if kind == "vehicle_lmg":                        # the same three vanilla slips as on its laser and gauss siblings
            g += [comp("Hands", "MainHand"), comp("DisableReactionFire", False)]
        out = set_patch(gref, g, w["project"])
        if named:
            out |= set_patch(sref, [comp("Name", w["name"])])
            for scr in ("GC", "ST"):
                out |= set_patch(f"{scr}-::-item/ammo/{wid}.json", [comp("Name", ammo_name(w))])
        if kind == "vehicle_rocket":
            return out | build_rocket_upgrade(w, look)
        out |= set_patch(sref, ([comp("Name", w["name"])] if named else []) +     # one patch per file, or the name is lost
                         [comp("SItemMeta", "ExcludeFromBaseStoresSell,ShowAmmoInArmory,Transferable")])
        return out | build_project(w["project"], f"{w['name']} (Vehicles)", text + w["blurb"], look, w, w["research"].split(";"),
                                   [(f"item/weapon/{wid}", 1)], "vehicles", f"item/ammo/{wid}")
    pretty = f"{w['name']}{'s' if kind == 'grenade' else ''} ({KIT_BUILD})"
    first = w["blurb"].split(". ")[0].rstrip(".") + "." if w["blurb"] else "They are used up when fired."
    for one, many in KIT_MANY:
        first = many + first[len(one):] if first.startswith(one) else first
    made = build_project(w["project"], pretty, text + first, look, w, w["research"].split(";"),
                         [(f"item/{folder}/{wid}", KIT_BUILD)], "soldier_equipment")
    if w["project"] in KIT_BLOCKED:
        for d in made.values():
            for c in d["asset"]["_components"]:
                if c["$t"] == "Prerequisites":
                    c["$content"] = [{"Variant": "Unlocks", "$t": "BlockPq"} if q["$t"] == "ProjectPq" else q for q in c["$content"]]
    return out | made


def build_rocket_upgrade(w, icon) -> dict:
    """One-time project: every older rocket turret and its rockets become this one, after vanilla's last rocket project."""
    old = "vehicle_weapon_rockets_plasma"
    model = resolve(f"ST-::-projects/engineering/{old}.json")
    out = build_project(w["project"], f"{w['name'].replace(' Turret', 's')} (Vehicles)", w["blurb"], icon, w,
                        w["research"].split(";"), [], "vehicles")
    comps = next(iter(out.values()))["asset"]["_components"]
    comps[:] = [c for c in comps if c["$t"] not in ("ProjectFSM", "SortCategoriesReference")]
    next(c for c in comps if c["$t"] == "Prerequisites")["$content"].append(
        {"Project": tref(f"ST-::-projects/engineering/{old}.json"), "Status": "Finished", "Variant": "Cost", "$t": "ProjectPq"})
    effects = [upgrade(k, o, w["parent"]) for k in ("weapon", "ammo") for o in w["upgrades"].split(";")]
    comps += [comp("ProjectMeta", val(model["ProjectMeta"])), dict(model["SortCategoriesReference"]),
              {"TriggerEffects": {}, "EntryEffects": {"Finished": [{"selector": {"Player": "xenonauts", "$t": "PlayerSe"},
               "effects": effects, "$t": "ADelegateEffect"}]}, "ExitEffects": {}, "Prerequisites": {}, "State": "Setup",
               "$t": "ProjectFSM"}]
    return out


def own_parent(ref) -> str:
    """The Parent a vanilla file names itself."""
    return resolve(ref)["__parent__"]


def upgrade(kind, old, new):
    return {"From": tref(f"ST-::-item/{kind}/{old}.json"), "To": tref(f"ST-::-item/{kind}/{new}.json"), "$t": "UpgradeItemsEffect"}


def upgrade_ammo(old):
    """vehicle_smg_accelerated has no clip of its own."""
    return old.startswith("xo_") or ref_path(f"ST-::-item/ammo/{old}.json").exists()


def build_upgrade(w, icon) -> dict:
    """One-time project like vanilla's vehicle_weapon_<gun>_gauss: turns every older gun and clip (`upgrades`) into this one.
    Closed once a project of `superseded` is finished. Those vanilla projects are patched to replace this gun as well:
    their own lists only name vanilla guns, so a MAG gun would stay a MAG gun for the rest of the campaign."""
    slot = "cannon" if "cannon" in w["parent"] else "smg"
    model = resolve(f"ST-::-projects/engineering/vehicle_weapon_{slot}_gauss.json")
    wid, later = w["id"], list(filter(None, w["superseded"].split(";")))
    pq = lambda pid, kind, variant: {"Project": tref(f"ST-::-projects/{kind}/{pid}.json"), "Status": "Finished",  # noqa: E731
                                     "Variant": variant, "$t": "ProjectPq"}
    delegate = lambda sel, qs: {"Operator": "All", "Number": 0, "selector": sel, "prerequisites": qs,  # noqa: E731
                                "Variant": "Cost", "$t": "ADelegatePq"}
    prereq = [pq("vehicle_mars", "research", "Unlocks"), pq(w["research"], "research", "Unlocks"),
              delegate({"Player": "xenonauts", "$t": "PlayerSe"},
                       [{"value": float(w["cost"]), "Variant": "Cost", "$t": "CashPq"}]),
              delegate({"Target": None, "$t": "MyGeoBaseSe"}, items_pq(w["eng_items"])),
              *([{"Operator": "None", "Number": 0, "Children": [pq(p, "engineering", "Unlocks") for p in later],
                  "Variant": "Unlocks", "$t": "LogicPq"}] if later else []),
              pq(f"vehicle_weapon_{slot}_laser", "engineering", "Cost")]
    olds = w["upgrades"].split(";")
    effects = [upgrade("weapon", o, wid) for o in olds] + [upgrade("ammo", o, wid) for o in olds if upgrade_ammo(o)]
    fsm = {"TriggerEffects": {}, "EntryEffects": {"Finished": [
        {"selector": {"Player": "xenonauts", "$t": "PlayerSe"}, "effects": effects, "$t": "ADelegateEffect"}]},
        "ExitEffects": {}, "Prerequisites": {}, "State": "Setup", "$t": "ProjectFSM"}
    parent = f"ST-::-masters/projects/engineering/{w['eng_master']}.json"
    out = {f"template/strategy/projects/engineering/{wid}.json": doc(parent, wid, no_loc(parent) + [
        comp("Name", w["name"].replace(" (Vehicle)", " (Vehicles)")),
        comp("Description", f"Unlocks the {w['name'].replace(' (Vehicle)', '')} for our vehicles. It replaces every older "
                            f"{'cannon' if slot == 'cannon' else 'autorifle'} we own."),
        comp("Portrait", icon), comp("Prerequisites", prereq), comp("ProjectMeta", val(model["ProjectMeta"])),
        eng_time(resolve(parent)), fsm, dict(model["SortCategoriesReference"]), comp("SortOrder", float(w["sort_order"]))])}
    for pid in later:
        if pid.startswith("xo_"):
            continue
        rel = f"template/strategy/projects/engineering/{pid}"
        eff = own_comps(f"ST-::-projects/engineering/{pid}.json")["ProjectFSM"]["EntryEffects"]["Finished"][0]["effects"]
        to = eff[0]["To"]["$content"]
        path = "/_components/<ProjectFSM>/EntryEffects/Finished/0/effects"
        new = to.rsplit("/", 1)[1][:-5]
        out[f"{rel}.patch"] = {"$version": 1, "target": f"{rel}.json", "operations": [
            {"op": "test", "path": f"{path}/0/To/$content", "value": to}] + [
            {"op": "add", "path": f"{path}/-", "value": upgrade(kind, wid, new)} for kind in ("weapon", "ammo")]}
    for pid in filter(None, (w.get("closes") or "").split(";")):      # older vanilla upgrades would only cost money after this one
        rel = f"template/strategy/projects/engineering/{pid}"
        cash = own_comps(f"ST-::-projects/engineering/{pid}.json")["Prerequisites"]["$content"][2]["prerequisites"][0]["value"]
        out[f"{rel}.patch"] = {"$version": 1, "target": f"{rel}.json", "operations": [
            {"op": "test", "path": "/_components/<Prerequisites>/$content/2/prerequisites/0/value", "value": cash},
            {"op": "add", "path": "/_components/<Prerequisites>/$content/-", "value": {
                "Operator": "None", "Number": 0, "Children": [pq(wid, "engineering", "Unlocks")], "Variant": "Unlocks", "$t": "LogicPq"}}]}
    return out


# Paperdoll pictures of the turrets on our tanks (slice 6): vanilla's show the olive top of the MARS. gun -> (vanilla's picture, ours)
TANK_SKINS = ("xo_hunter", "xo_scimitar", "xo_siege")
TURRET_LAYERS = {"vehicle_cannon_ballistic": ("vehicle_cannon", "vehicle_cannon"),
                 "vehicle_cannon_gauss": ("vehicle_cannon_gauss", "vehicle_cannon_gauss"),
                 "vehicle_cannon_laser": ("vehicle_cannon_laser", "vehicle_cannon_laser"),
                 "vehicle_cannon_plasma": ("vehicle_cannon_fusion", "vehicle_cannon_plasma"),
                 "vehicle_lmg_ballistic": ("vehicle_lmg", "vehicle_lmg"),
                 "vehicle_rocket_standard": ("vehicle_rockets", "vehicle_rockets")}


OWN_TURRETS = ("xo_vehicle_cannon_mag", "xo_vehicle_cannon_rail")      # pictures: art/xo_slice7_air/common/tier4.py turrets


def turret_pictures(wid) -> dict:
    """Paperdoll of a gun with turret pictures of its own: one per tank of ours, then vanilla's hull."""
    pic = "ST-::-ui/paperdoll/armour/{}^weapon.png".format
    return {"Portrait": [], "Paperdoll": [{"Filename": None, "armor": k or "default", "modules": [], "gender": "default",
                                          "images": [pic(f"{wid}_{k}" if k else wid)]} for k in (*TANK_SKINS, "")],
            "$t": "PortraitAndPaperdollLayers"}


def turret_layers() -> dict:
    """{file: patch}: one paperdoll entry per tank before vanilla's `default` (the first that fits wins). In patches/, because
    `firefight` owns the .patch beside the template."""
    out, at = {}, "/_components/<PortraitAndPaperdollLayers>/Paperdoll"
    pic = "ST-::-ui/paperdoll/armour/{}^weapon.png".format
    for gun, (old, new) in TURRET_LAYERS.items():
        ops = [{"op": "test", "path": f"{at}/0/armor", "value": "default"}, {"op": "test", "path": f"{at}/0/images/0", "value": pic(old)}]
        ops += [{"op": "add", "path": f"{at}/{i}", "value": {"Filename": None, "armor": k, "modules": [], "gender": "default",
                                                             "images": [pic(f"{new}_{k}")]}} for i, k in enumerate(TANK_SKINS)]
        out[f"patches/xo_turret_{gun}.patch"] = patch(f"template/groundcombat/item/weapon/{gun}.json", ops)
    return out


def merge_outputs(outputs, more):
    """outputs |= more; two patches of one file (MAG and Pulse autorifle, same later project) become one list."""
    for rel, d in more.items():
        if rel in outputs and rel.endswith(".patch"):
            ops = outputs[rel]["operations"] + [o for o in d["operations"] if o not in outputs[rel]["operations"]]
            d = d | {"operations": sorted(ops, key=lambda o: o["op"] != "test")}
        outputs[rel] = d


def owned_pq(item):
    """The item was in our stores at least once (vanilla research pattern: AggregateItemsPq with Quantity 0)."""
    return {"Operator": "All", "Number": 0, "selector": {"Player": "xenonauts", "$t": "PlayerSe"}, "prerequisites": [
        {"Selector": {"Group": "Xenonauts.Strategy.Components.GeoBaseGroup", "$t": "GEntitySe"}, "Quantity": 0,
         "Item": tref(f"ST-::-{item}.json"), "Consumes": False, "SlotType": stores(), "Variant": "Unlocks",
         "$t": "AggregateItemsPq"}], "Variant": "Unlocks", "$t": "ADelegatePq"}


def unjunk(item):
    """Patch: no Junk flag on a vanilla item, so neither auto-sell after a mission nor Select Junk in the stores takes it.
    Sellable stays: it can still be sold by hand."""
    meta = own_comps(f"ST-::-{item}.json")["SItemMeta"]["$content"]
    keep = ",".join(f for f in meta.split(",") if f != "Junk")
    if keep == meta or "Sellable" not in keep.split(","):
        raise SystemExit(f"xo_gen: {item}: unexpected SItemMeta {meta}")
    rel, path = f"template/strategy/{item}", "/_components/<SItemMeta>/$content"
    return {f"{rel}.patch": {"$version": 1, "target": f"{rel}.json", "operations": [
        {"op": "test", "path": path, "value": meta}, {"op": "replace", "path": path, "value": keep}]}}


def says_text():
    """TooltipReference that shows the Name and Description of its own template. A project without one shows the item it makes, and most
    strategy items inherit a tooltip that only says "Placeholder" (x2_tooltips.py)."""
    return {"$content": "NL-::-ui/tooltip/concept/tooltip_concept.prefab", "$valuetypekey": "ar_GameObject", "$t": "TooltipReference"}


def build_core(core, mod, upto=SLICE_DEFAULT):
    """Strategy item (resources such as alloys have no ground-combat twin either) and its repeatable strip projects."""
    c, cid = CORES[core], core.split("/")[-1]
    sp = "ST-::-masters/items/default.json"
    out = {f"template/strategy/{core}.json": doc(sp, cid, no_loc(sp) + [
        comp("Name", c["name"]), comp("SellPrice", c["sell"]), comp("SellPriceTransactionDelta", 500.0),   # = the two weapons
        comp("SortOrder", c["sort"]),
        comp("SItemMeta", "ExcludeFromArmory,Transferable,Sellable"),      # not Junk: never auto-sold
        {"_min": 0.1, "_val": 0.1, "_max": 0.1, "$t": "Weight"}])}
    own = (mod / f"texture/strategy/ui/engineering/{cid}.png").exists()
    for n, (pid, (item, count, gate, name, text)) in enumerate((c["strip"] | (c["strip4"] if upto >= 4 else {})).items()):
        if upto >= 4:                # the later guns need the same cores
            for a, b in CORE_USERS_4 + (CORE_USERS_5 if upto >= 5 else ()):
                text = text.replace(a, b)
        single = upto >= 4 and (mod / f"texture/strategy/ui/engineering/{pid}.png").exists()     # the captured gun with its core
        if ref_path(f"ST-::-{item}.json").exists():      # our own captured items never carry the Junk flag
            out.update(unjunk(item))
        parent = "ST-::-masters/projects/engineering/engineering_duration0.json"
        out[f"template/strategy/projects/engineering/{pid}.json"] = doc(parent, pid, no_loc(parent) + [
            comp("Name", name), comp("Description", text),
            comp("Portrait", f"ST-::-ui/engineering/{pid if single else cid if own else c['fallback']}.png"),
            {"_min": 0.0, "_val": 0.0, "_max": float(STRIP_POINTS), "$t": "ProgressPoints"},
            comp("Prerequisites", [owned_pq(g) if g.startswith("item/") else
                                   {"Project": tref(f"ST-::-projects/research/{g}.json"), "Status": "Finished",
                                    "Variant": "Unlocks", "$t": "ProjectPq"} for g in gate.split(";")] + [
                {"Operator": "All", "Number": 0, "selector": {"Target": None, "$t": "MyGeoBaseSe"},
                 "prerequisites": items_pq(f"{item}:{count}"), "Variant": "Cost", "$t": "ADelegatePq"}]),
            {"TriggerEffects": {}, "EntryEffects": {"Finished": [
                {"selector": {"Target": None, "$t": "MyGeoBaseSe"}, "effects": [
                    {"Quantity": 1.0, "Rounding": "None", "Item": tref(f"ST-::-{core}.json"), "SlotType": stores(),
                     "$t": "DeltaItemEffect"}], "$t": "ADelegateEffect"}]},
             "ExitEffects": {}, "Prerequisites": {}, "State": "Setup", "$t": "ProjectFSM"},
            comp("SortCategoriesReference", [tref("ST-::-sort_categories/project/engineering/resources.json")]),
            comp("SortOrder", 500.0 + c["sort"] - 90 + n / 10),
            says_text()])
    return out


def hide_project(pid):
    """Patch that swaps the research gate of a vanilla engineering project for BlockPq (vanilla's own 'Always Blocked'
    prerequisite), so it is never offered."""
    rel = f"template/strategy/projects/engineering/{pid}.json"
    own = own_comps(f"ST-::-projects/engineering/{pid}.json")
    gates = [i for i, q in enumerate(own["Prerequisites"]["$content"]) if q["$t"] == "ProjectPq"]
    if len(gates) != 1:
        raise SystemExit(f"xo_gen: {pid}: expected one ProjectPq, found {len(gates)}")
    path = f"/_components/<Prerequisites>/$content/{gates[0]}"
    ref = own["Prerequisites"]["$content"][gates[0]]["Project"]["$content"]
    return {re.sub(r"\.json$", ".patch", rel): {"$version": 1, "target": rel, "operations": [
        {"op": "test", "path": f"{path}/Project/$content", "value": ref},
        {"op": "replace", "path": path, "value": {"Variant": "Unlocks", "$t": "BlockPq"}}]}}


def build_research(r, ammo_ids):
    rid = r["id"]
    parent = f"ST-::-masters/projects/research/{r['master']}.json"
    prereq = [{"Project": tref(f"ST-::-projects/research/{p}.json"), "Status": "Finished", "Variant": "Unlocks",
               "$t": "ProjectPq"} for p in filter(None, r["prereqs"].split(";"))]
    finished = []
    if ammo_ids:  # same two effects vanilla weapon research uses for infinite ammo (bases + requisition)
        finished.append({"selector": {"Group": "Xenonauts.Strategy.Components.GeoBaseGroup", "$t": "GEntitySe"},
                         "effects": [{"Quantity": float("inf"), "Rounding": "None",
                                      "Item": tref(f"ST-::-item/ammo/{a}.json"), "SlotType": stores(),
                                      "$t": "DeltaItemEffect"} for a in ammo_ids], "$t": "AManyDelegateEffect"})
        finished.append({"selector": {"Tag": "Xenonauts.Common.CampaignTag", "$t": "TaggedEntitySe"},
                         "effects": [{"Quantity": float("inf"), "Item": tref(f"ST-::-item/ammo/{a}.json"),
                                      "SlotType": stores(), "$t": "AddItemToGeoBaseRequisitionEffect"}
                                     for a in ammo_ids], "$t": "ADelegateEffect"})
    fsm = {"TriggerEffects": {}, "EntryEffects": {"Finished": finished} if finished else {}, "ExitEffects": {},
           "Prerequisites": {}, "State": "Setup", "$t": "ProjectFSM"}
    c = no_loc(parent) + [comp("Name", r["name"]), comp("Description", r["description"]), comp("Prerequisites", prereq), fsm]
    if r.get("points"):
        c.append({"_min": 0.0, "_val": 0.0, "_max": float(r["points"]), "$t": "ProgressPoints"})
    return {f"template/strategy/projects/research/{rid}.json": doc(parent, rid, c)}


# ================================================================ generate
def ensure_mod(name: str) -> Path:
    mod = (MODS / name).resolve()
    if mod.parent != MODS.resolve() or not re.fullmatch(r"[a-z0-9_]+", name):
        raise SystemExit(f"xo_gen: '{name}' is not a mod folder name")
    if not (mod / "manifest.json").exists():
        raise SystemExit(f"xo_gen: mods/{name}/manifest.json missing — create it with `python tools/x2.py new {name}`")
    return mod


def ref_exists(ref: str, outputs: dict, mod: Path) -> bool:
    code, rest = re.sub(r"^(\$next-:-|xenonauts-:-)", "", ref).split("-::-", 1)
    rel = f"template/{SCREEN[code]}/{rest}"
    return rel in outputs or (VANILLA / rel).exists() or any((m / rel).exists() for m in MODS.iterdir() if m.is_dir())


def dump(d) -> str:
    return json.dumps(d, indent=1, ensure_ascii=False) + "\n"


# ================================================================ price curve (slice 9; written by tools/xo_prices.py apply)
PRICED = ".xo_prices.json"      # only a mod with this file has the curve of balance/prices.csv: {"files": {path: [row id, project | product]}}
PRICE_OP = re.compile(r"/(value|Quantity)$|/<SellPrice(TransactionDelta)?>/")


def price_ops(comps, row, kind):
    """[(path, old value, new value)] that bring the components of a project or a sold thing to the prices of a table row; old None = the
    component is inherited and has to be added"""
    out, where = [], {c["$t"]: c for c in comps}

    def want(path, now, old, new):
        if now not in (float(old), float(new)):
            raise SystemExit(f"xo_gen: {row['id']} {path}: {now:g}, the price table knows {old} and {new}: make the table again (xo_prices.py propose)")
        if now != float(new):
            out.append((path, now, float(new)))

    if kind == "product":
        now = where.get("SellPrice")
        if now or row["old_sell"] != row["new_sell"]:
            if now:
                want("/_components/<SellPrice>/$content", now["$content"], row["old_sell"], row["new_sell"])
            else:
                out.append(("SellPrice", None, float(row["new_sell"])))
        if row["class"] != "sale price only" and row["class"] != "suit" or row["line"] == "gun":      # a gun loses an eighth with every piece sold
            step, now = float(rnd(float(row["new_sell"]) / 8)), where.get("SellPriceTransactionDelta")
            if row["old_sell"] != row["new_sell"] and (not now or now["$content"] != step):
                out.append(("/_components/<SellPriceTransactionDelta>/$content", now["$content"], step) if now else ("SellPriceTransactionDelta", None, step))
        return out
    old, new = ({k: float(n) for k, n in (p.rsplit(":", 1) for p in row[c].split(";") if p)} for c in ("old_items", "new_items"))
    seen = set()

    def walk(o, path):
        if isinstance(o, dict):
            if o.get("$t") == "CashPq":
                want(f"{path}/value", o["value"], row["old_cash"], row["new_cash"])
                seen.add("cash")
            elif o.get("$t") == "ItemsPq" and o.get("Consumes"):
                item = o["Item"]["$content"].split("-::-")[1].removesuffix(".json")
                if item not in old:
                    raise SystemExit(f"xo_gen: {row['id']} needs {item}, which the price table does not know")
                want(f"{path}/Quantity", o["Quantity"], old[item], new[item])
                seen.add(item)
            for k, v in o.items():
                walk(v, f"{path}/{k}")
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f"{path}/{i}")
    walk(where["Prerequisites"]["$content"], "/_components/<Prerequisites>/$content")
    if seen != {"cash", *old}:
        raise SystemExit(f"xo_gen: {row['id']}: cost {sorted(seen)} instead of {sorted({'cash', *old})}")
    return out


def priced(rel, doc, row, kind):
    """The file `rel` (a .json of ours, or the .patch of a vanilla one, None = there is none yet) with the prices of the row. Running it twice
    changes nothing. None = no file needed"""
    doc = json.loads(json.dumps(doc)) if doc else None
    if rel.endswith(".json"):
        comps = doc["asset"]["_components"]
        for path, _, new in price_ops(comps, row, kind):
            node = comps
            if not path.startswith("/"):
                comps.append(comp(path, new))
                continue
            *parents, last = path.split("/")[2:]
            for part in parents:
                node = next(c for c in node if c["$t"] == part[1:-1]) if part[0] == "<" else node[int(part)] if isinstance(node, list) else node[part]
            node[last] = type(node[last])(new)
        return doc
    target = rel.removesuffix(".patch") + ".json"
    asset = json.loads((VANILLA / target).read_text(encoding="utf-8-sig"))["asset"]
    mine = lambda o: PRICE_OP.search(o["path"]) or isinstance(o.get("value"), dict) and str(o["value"].get("$t")).startswith("SellPrice")  # noqa: E731
    others, tests, ops = [o for o in (doc or {}).get("operations", []) if not mine(o)], [], []
    for path, old, new in price_ops(asset["_components"], row, kind):
        if old is None:
            tests.append({"op": "test", "path": "/Parent/$content", "value": asset["Parent"]["$content"]})
            ops.append({"op": "add", "path": "/_components/-", "value": comp(path, new)})
        else:
            new = int(new) if path.endswith("Quantity") else new
            tests.append({"op": "test", "path": path, "value": old})
            ops.append({"op": "replace", "path": path, "value": new})
    first = [o for o in others if o["op"] == "test"]
    tests = [t for i, t in enumerate(tests) if t not in first and t not in tests[:i]]
    ops = first + tests + [o for o in others if o["op"] != "test"] + ops
    return {**(doc or {"$version": 1, "target": target}), "operations": ops} if ops else None


def reprice(mod, outputs):
    """In a mod with the price curve: everything made here gets its prices, so that a later run cannot bring the old ones back"""
    if not (mod / PRICED).exists():
        return []
    rows, files, warns = by_key(read_csv("prices.csv"), "id"), json.loads((mod / PRICED).read_text(encoding="utf-8"))["files"], []
    for rel, (rid, kind) in files.items():
        if rel in outputs:
            if rid not in rows:
                raise SystemExit(f"xo_gen: {rid} has the price curve but no row in balance/prices.csv any more")
            outputs[rel] = priced(rel, outputs[rel], rows[rid], kind)
    for rel in sorted(set(outputs) - set(files)):       # a gun newer than the table: never dearer in the shop than half of its cash cost
        project = outputs.get(f"template/strategy/projects/engineering/{rel.split('/')[-1]}")
        if rel.startswith("template/strategy/item/weapon/") and rel.endswith(".json") and project:
            cash = re.search(r'"value": ([\d.]+), "Variant": "Cost", "\$t": "CashPq"', json.dumps(project))
            for c in outputs[rel]["asset"]["_components"]:
                if cash and c["$t"] == "SellPrice" and c["$content"] > float(cash.group(1)) / 2:
                    c["$content"] = float(cash.group(1)) // 2000 * 1000
                    warns.append(f"{rel}: not in balance/prices.csv, sells for half of its cash cost")
    return warns


def cmd_weapons(a):
    mod = ensure_mod(a.mod)
    weapons = [w for w in read_csv("weapons.csv") if w["source"] == "xdivision"]
    ammo = by_key(read_csv("ammo.csv"), "id")
    classes, branches = by_key(read_csv("classes.csv"), "class"), by_key(read_csv("branches.csv"), "branch")
    research = read_csv("research.csv")
    rx = re.compile(a.ids) if a.ids else None
    cut = lambda w: int(w.get("slice") or SLICE_DEFAULT) <= a.slice  # noqa: E731
    sel = [w for w in weapons if cut(w) and (not rx or rx.search(w["id"])) and (not a.branch or w["branch"] in a.branch.split(","))
           and (not a.mk or int(w["mk"]) <= a.mk)]
    variants = [w for w in read_csv("weapons.csv") if w["source"] == "variant" and cut(w) and (not rx or rx.search(w["id"]))
                and (not a.branch or w["branch"] in a.branch.split(","))]
    if not sel and not variants:
        raise SystemExit("xo_gen: no source=xdivision or source=variant rows match")
    outputs, warns = {}, []
    for core in sorted({branches[w["branch"]]["core_item"] for w in sel if num(w.get("cores"), 0)} & set(CORES)):
        outputs.update(build_core(core, mod, a.slice))
    for w in sel:
        br, cls = branches[w["branch"]], classes[w["class"]]
        am = ammo.get(w["ammo"])
        own_clip = am is not None and am["source"] == "xdivision"
        if not own_clip and not br.get("line"):
            raise SystemExit(f"xo_gen: {w['id']}: ammo '{w['ammo']}' not in ammo.csv (run `xo_gen.py scale --write`)")
        core_ok = bool(br.get("core_item")) and ref_exists(f"ST-::-{br['core_item']}.json", outputs, mod)
        if num(w.get("cores"), 0) and not core_ok:
            warns.append(f"{w['id']}: core item '{br.get('core_item')}' does not exist yet — core cost skipped")
        outputs.update(build_weapon(w, cls, br))
        if own_clip:
            outputs.update(build_ammo(am, br))
        outputs.update(build_engineering(w, br, core_ok))
    for w in variants:
        merge_outputs(outputs, build_variant(w))
    if a.slice >= 6 and any(w["branch"] == "vehicle" for w in variants):
        outputs.update(turret_layers())
    for branch in sorted({w["branch"] for w in sel}):   # the vanilla line this branch replaces
        for pid in filter(None, (branches[branch].get("hides") or "").split(";")):
            outputs.update(hide_project(pid))
    for pid in HALF_TIME:
        if f"template/strategy/projects/engineering/{pid}.patch" in outputs:
            raise SystemExit(f"xo_gen: {pid} is hidden and half-timed: take it off HALF_TIME")
        outputs.update(half_time(pid))
    needed = sorted({r for w in sel + variants for r in w["research"].split(";") if r})
    tree = BALANCE / "tech_tree.csv"      # research owned by tools/xo_tree.py is only referenced here
    owned = {r["id"] for r in read_csv("tech_tree.csv")} if tree.exists() else set()
    research = [] if a.no_research else [r for r in research if r["id"] not in owned]
    by_rid = by_key(research, "id")
    for rid in needed:  # also pull in the research chain (prereqs that are ours, not vanilla)
        stack = [rid]
        while stack:
            r = by_rid.get(stack.pop())
            if r is None:
                continue
            ammo_ids = sorted(w["ammo"] for w in sel if w["research"] == r["id"] and not branches[w["branch"]].get("line"))
            outputs.update(build_research(r, ammo_ids))
            stack += [p for p in r["prereqs"].split(";") if p in by_rid]
    warns += reprice(mod, outputs)      # slice 9, only in a mod with the price curve
    # self-check: every template reference resolves (vanilla, this output, or another mod)
    broken = {}
    for rel, d in outputs.items():
        for ref in sorted(set(re.findall(r'"((?:GC|ST)-::-[^"]+\.json)"', dump(d)))):
            if not ref_exists(ref, outputs, mod):
                broken.setdefault(ref, []).append(rel)
    warns += [f"unresolved template ref {ref} in {len(rels)} file(s), first {rels[0]}" for ref, rels in sorted(broken.items())]
    prev = []
    gm = mod / GEN_MANIFEST
    if gm.exists():
        prev = json.loads(gm.read_text(encoding="utf-8")).get("files", [])
    stale = sorted(set(prev) - set(outputs))
    for rel in sorted(outputs):
        print(("would write " if a.dry_run else "write ") + f"mods/{a.mod}/{rel}")
    for rel in stale:
        print(("would delete " if (a.dry_run and a.clean) else "delete " if a.clean else "stale (use --clean) ") + f"mods/{a.mod}/{rel}")
    for wmsg in warns:
        print("WARN " + wmsg)
    if a.dry_run:
        return 0
    for rel, d in sorted(outputs.items()):
        p = (mod / rel).resolve()
        if mod not in p.parents:
            raise SystemExit(f"xo_gen: refusing to write outside mods/{a.mod}: {rel}")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(dump(d), encoding="utf-8", newline="\n")
    if a.clean:
        for rel in stale:
            p = (mod / rel).resolve()
            if mod in p.parents and p.exists():
                p.unlink()
    keep = sorted(set(outputs) | (set() if a.clean else set(prev)))
    gm.write_text(json.dumps({"generator": "tools/xo_gen.py v0", "files": keep}, indent=1) + "\n", encoding="utf-8",
                  newline="\n")
    print(f"{len(outputs)} file(s) written to mods/{a.mod}/")
    return 0


# ================================================================ firefight (patches for vanilla weapons and clips)
FF_FOLDER = {"weapon": "item/weapon", "master": "masters/item/weapon", "ammo": "item/ammo"}


def ff_ref(kind, stem):
    return f"GC-::-{FF_FOLDER[kind]}/{stem}.json"


def ff_number(cell, vanilla):
    """'x1.5' -> vanilla x 1.5 (half up), '30' -> 30, '' -> None (leave alone)."""
    cell = str(cell or "").strip()
    if not cell:
        return None
    return rnd((vanilla or 0) * float(cell[1:])) if cell.startswith("x") else num(cell)


def ff_kind(w):
    return "master" if w["id"].startswith("weapon_") else "weapon"


def flat_modes(cell, branch):
    """Mode list with every 'N%' cost turned into flat TU of the branch's reference pool."""
    ref = FF_TU_REF.get(branch, FF_TU_REF_DEFAULT)
    return ";".join(f"{m['fire']}:{m['shots']}:{m['acc']}:{rnd(m['pct'] * ref / 100) if m['pct'] else m['abs']}:{m['name']}"
                    for m in parse_modes(cell))


def own_comps(ref):
    return {c["$t"]: c for c in load(ref_path(ref))["asset"].get("_components", []) if "$t" in c}


@functools.lru_cache(maxsize=1)
def ff_overlay():
    """{template ref: {$t: component}} for every source=firefight row of weapons.csv and ammo.csv."""
    overlay = {}
    for a in (r for r in read_csv("ammo.csv") if r["source"] == "firefight"):
        ref = ff_ref("ammo", a["id"])
        shots = ff_number(a["shots"], val(resolve(ref).get("Shots")))
        overlay[ref] = {"Shots": {"_min": 0.0, "_val": float(shots), "_max": float(shots), "$t": "Shots"}}
    for w in (r for r in read_csv("weapons.csv") if r["source"] == "firefight"):
        ref = ff_ref(ff_kind(w), w["id"])
        g, comps = resolve(ref), {}
        if w["modes"] == "vanilla":       # pin: keep what the file inherits today although we patch its parent
            comps["GCAbilityDefinitions"] = json.loads(json.dumps(g["GCAbilityDefinitions"]))
        elif w["modes"]:
            comps["GCAbilityDefinitions"] = abilities(flat_modes(w["modes"], w["branch"]), val(g["GCAbilityDefinitions"]), g)
        for c in recoil_comps(num(w.get("recoil"))):
            if c["$t"] == "Recoil" or "AttributeGameLogicFunction" not in own_comps(ref):
                comps[c["$t"]] = c
        check_recoil(w["id"], g | comps)
        sup = None if w["suppression"] == "turn" else ff_number(w["suppression"], val(g.get("SuppressionDamage"), 0.0))
        if sup is not None:
            comps["SuppressionDamage"] = rng(sup) | {"$t": "SuppressionDamage"}
        for col, t in (("damage", "Damage"), ("armour_pen", "ArmourPenetration")):
            v = ff_number(w[col], val(g.get(t), 0.0))
            if v is not None:
                comps[t] = g.get(t, rng(v) | {"$t": t}) | {"_val": float(v)}
        overlay[ref] = comps
    for w in (r for r in read_csv("weapons.csv") if r["source"] == "firefight" and r["suppression"] == "turn"):
        sup = turn_suppression(w, overlay)          # needs the final modes and clips, so after everything else
        if sup != val(resolve(ff_ref(ff_kind(w), w["id"])).get("SuppressionDamage"), 0.0):
            overlay[ff_ref(ff_kind(w), w["id"])]["SuppressionDamage"] = rng(sup) | {"$t": "SuppressionDamage"}
    ff_texts(overlay)
    _OVERLAY[1] = overlay
    return overlay


def ff_texts(overlay):
    """`blurb` of a firefight row (`\\n` = new line) replaces vanilla's Description. The translation of that text (second
    entry of LocalizableGUID) goes, also on every heir of the weapon that shows the same text: _v2, gauss and plasma machineguns."""
    texts = {ff_ref(ff_kind(w), w["id"]): w["blurb"] for w in read_csv("weapons.csv") if w["source"] == "firefight" and w["blurb"]}
    entry = lambda ref: next((e["GUID"] for e in val(own_comps(ref).get("LocalizableGUID"), [])  # noqa: E731
                              if e["TargetComponent"].endswith("DescriptionComponent")), None)
    guids = {entry(ref) for ref in texts} - {None}
    for ref, text in texts.items():
        overlay[ref]["Description"] = comp("Description", text.replace("\\n", "\n"))
    for _, ref in ff_weapons() if guids else ():
        if entry(ref) in guids:
            left = [e for e in own_comps(ref)["LocalizableGUID"]["$content"] if e["GUID"] != entry(ref)]
            overlay.setdefault(ref, {})["LocalizableGUID"] = comp("LocalizableGUID", left)


def turn_factor(key):
    return SUPPRESSION_TURN_FACTOR.get(key, SUPPRESSION_TURN_FACTOR["default"])


def max_shots(modes, tu, clip) -> int:
    """Most shots one unit can fire in a turn from one full clip."""
    return max([m["shots"] + max_shots(modes, tu - m["tu"], clip - m["shots"])
                for m in modes if m["tu"] <= tu and m["shots"] <= clip], default=0)


def ff_shots(ref, who, overlay=None) -> int:
    g, tu = resolve(ref, overlay), FF_SHOOTERS[who][0]
    return max_shots(ff_modes(g, tu), tu, min(ff_clips(g, overlay or {}).values(), default=999))


@functools.lru_cache(maxsize=None)
def vanilla_turn(stem, who, kind="weapon") -> float:
    """Vanilla maximum suppression per turn: value x most shots."""
    ref = ff_ref(kind, stem)
    return val(resolve(ref).get("SuppressionDamage"), 0.0) * ff_shots(ref, who)


def turn_suppression(w, overlay) -> int:
    """Per-bullet value of a `turn` cell. The unit with the most shots counts, so no user of the gun exceeds the factor."""
    ref, stem = ff_ref(ff_kind(w), w["id"]), re.sub(r"^weapon_(primary|secondary)_", "", w["id"])
    who = ["soldier" if u == "human" else u for u in ff_who(stem)]
    top = max(who, key=lambda u: ff_shots(ref, u, overlay))
    before, shots = vanilla_turn(w["id"], top, ff_kind(w)), ff_shots(ref, top, overlay)
    if stem.startswith("vehicle_lmg_"):
        goal = turn_factor("vehicle_lmg") * vanilla_turn(stem.removeprefix("vehicle_lmg_") + "_lmg", "human")
        sup = rnd(goal / ff_shots(ref, "mars", overlay))
        return min(sup, int(before / shots)) if before else sup      # never above the vanilla total
    return rnd(turn_factor("alien_rifle" if stem == "alien_rifle" else w["class"]) * before / shots)


def ff_patch(ref, comps):
    """One .patch: `test` ops on the vanilla values we rely on, then replace (component in the file) or add (inherited).
    All tests come first: a failed test only stops the operations after it, so a late one would leave a half-applied patch."""
    own = own_comps(ref)
    tests, ops = [], []
    for t, c in comps.items():
        path = f"/_components/<{t}>"
        if t not in own:
            ops.append({"op": "add", "path": "/_components/-", "value": c})
        elif t == "GCAbilityDefinitions":
            for i, ab in enumerate(own[t]["$content"]):
                for k in ("Shots", "Accuracy", "PercentageCostTimeUnits"):
                    tests.append({"op": "test", "path": f"{path}/$content/{i}/{k}", "value": ab[k]})
            ops.append({"op": "replace", "path": f"{path}/$content", "value": c["$content"]})
        elif t == "Description":
            ops.append({"op": "replace", "path": f"{path}/$content", "value": c["$content"]})
        elif t == "LocalizableGUID":
            for i, e in reversed(list(enumerate(own[t]["$content"]))):
                if e not in c["$content"]:
                    tests.append({"op": "test", "path": f"{path}/$content/{i}/GUID", "value": e["GUID"]})
                    ops.append({"op": "remove", "path": f"{path}/$content/{i}"})
        else:
            tests.append({"op": "test", "path": f"{path}/_val", "value": own[t]["_val"]})
            ops.append({"op": "replace", "path": f"{path}/_val", "value": c["_val"]})
            if t == "Shots":
                ops.append({"op": "replace", "path": f"{path}/_max", "value": c["_max"]})
    return {"$version": 1, "target": ref_path(ref).relative_to(VANILLA).as_posix(), "operations": tests + ops}


def ff_weapons():
    """Every playable vanilla weapon template (ai_test excluded) that has fire modes."""
    for f in sorted((VANILLA / "template/groundcombat/item/weapon").glob("*.json")):
        ref = ff_ref("weapon", f.stem)
        if modes_to_str(val(resolve(ref).get("GCAbilityDefinitions"), [])):
            yield f.stem, ref


def ff_clips(comps, overlay, sentry=False):
    """Clip sizes (after overlay) of every clip whose AmmoStandard fits the weapon: {clip id: shots}."""
    out = {}
    for f in sorted((VANILLA / "template/groundcombat/item/ammo").glob("*.json")):
        a = resolve(ff_ref("ammo", f.stem), overlay)
        if val(a.get("AmmoStandard")) in (val(comps.get("CompatibleAmmo")) or []):
            out[f.stem] = int(val(a.get("Shots")))
    return out


def ff_check(overlay):
    """Problems: burst larger than the smallest fitting clip or than the cap, more modes than the HUD bar holds."""
    bad = []
    for stem, ref in ff_weapons():
        g = resolve(ref, overlay)
        modes = [a for a in val(g["GCAbilityDefinitions"]) if a.get("$t") == "114"]
        clips = ff_clips(g, overlay)
        top = max(a["Shots"] for a in modes)
        if clips and top > min(clips.values()):
            bad.append(f"{stem}: burst of {top} > clip {min(clips, key=clips.get)} ({min(clips.values())})")
        if top > BURST_CAP:
            bad.append(f"{stem}: burst of {top} > cap {BURST_CAP}")
        if len(modes) > 4:
            bad.append(f"{stem}: {len(modes)} fire modes + reload do not fit one row of the ability bar (5 columns)")
    return bad


def cmd_firefight(a):
    mod = ensure_mod(a.mod)
    overlay = ff_overlay()
    outputs = {}
    for ref, comps in overlay.items():
        p = ff_patch(ref, comps)
        if not p["operations"]:
            continue
        outputs[re.sub(r"\.json$", ".patch", p["target"])] = p
    for rel, p in sorted(outputs.items()):
        f = (mod / rel).resolve()
        if mod not in f.parents:
            raise SystemExit(f"xo_gen: refusing to write outside mods/{a.mod}: {rel}")
        text = dump(p)
        state = "same" if f.exists() and f.read_text(encoding="utf-8") == text else "write"
        print(("would " if a.dry_run and state == "write" else "") + f"{state} mods/{a.mod}/{rel}")
        if not a.dry_run and state == "write":
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text, encoding="utf-8", newline="\n")
    for folder in FF_FOLDER.values():
        for f in sorted((mod / "template/groundcombat" / folder).glob("*.patch")):
            if f.relative_to(mod).as_posix() not in outputs:
                print(f"WARN {f.relative_to(mod).as_posix()}: not generated from the firefight rows (stale or hand-made)")
    for msg in ff_check(overlay):
        print("WARN " + msg)
    print(f"{len(outputs)} patch(es) for mods/{a.mod}/")
    return 0


# ---------------------------------------------------------------- firefight before/after table
FF_SHOOTERS = {  # name: (TU, Accuracy, Strength) — vanilla actor templates; human = average recruit at 52 TU;
    #               soldier = the trained one of FAIR: suppression per bullet is worked out from the shots he has in a turn
    "human": (52, 50, 50), "soldier": (60, 65, 50), "cleaner": (50, 45, 50), "psyon/andron": (55, 54, 60), "secton/wraith": (60, 54, 45),
    "sebillian/brute": (65, 50, 60), "mantid": (75, 54, 45), "mars": (80, 50, 100), "ares": (90, 55, 100)}


def ff_modes(comps, tu):
    """Modes the game really builds: abilities are a dictionary keyed by Name, so of two equal names the last wins."""
    out = {}
    for ab in val(comps.get("GCAbilityDefinitions"), []):
        if ab.get("$t") == "114":
            cost = ab["AbsoluteCostTimeUnits"] + ab["PercentageCostTimeUnits"] * tu / 100
            out[ab["Name"]] = {"name": ab["Name"], "shots": ab["Shots"], "acc": ab["Accuracy"], "is": ab["ImportanceScale"],
                               "tu": int(-(-round(cost, 4) // 1))}
    return list(out.values())


def ff_hits(m, comps, acc, strength, dist):
    """Expected hits per cast on a standing target in the open (ProjectileConflict.CalcHitChance, no cover/defence)."""
    f = ((comps.get("AttributeGameLogicFunction") or {}).get("AccuracyAttack") or {})
    f = f.get("&v") if isinstance(f, dict) else None
    if f and "Constant" in f and f.get("Comparison") == "Less" and acc < f["Constant"]:
        acc += min((f["Constant"] - acc) * f["Multiplier"], f["Cap"])
    far = 1 - clamp(rnd(max(0, dist - val(comps.get("LongRange"), 99))) * val(comps.get("LongRangeBonus"), 0), 0, 1)
    p = clamp((acc * m["acc"] / 100 + flat_range(comps, dist)) * far, 0, 100) / 100
    return p * burst_sum(m["shots"], recoil_of(comps, strength)) * val(comps.get("Pellets"), 1) * far


def ff_turn(modes, comps, shooter, dist, clip):
    """Best mix of casts for one turn: (expected damage, casts by mode, shots). One clip, no reload."""
    tu, acc, strength = FF_SHOOTERS[shooter]
    dmg = max(val(comps.get("Damage"), 0), val(comps.get("StunDamage"), 0))
    best = (0.0, {}, 0)

    def go(i, tu_left, ammo, total, casts, shots):
        nonlocal best
        if total > best[0] + 1e-9:
            best = (total, dict(casts), shots)
        if i == len(modes):
            return
        m = modes[i]
        gain = ff_hits(m, comps, acc, strength, dist) * dmg
        for n in range(0, min(tu_left // m["tu"], ammo // m["shots"]) + 1):
            go(i + 1, tu_left - n * m["tu"], ammo - n * m["shots"], total + n * gain,
               {**casts, m["name"]: n} if n else casts, shots + n * m["shots"])
    go(0, tu, clip, 0.0, {}, 0)
    return best


def armoured(hits, dmg, pen, destr, armour) -> float:
    """Damage of `hits` expected hits in a row on one target (SingleTargetDamage.HandleInterveningArmourDamage): each hit
    loses (armour left - penetration), then the armour itself loses ArmourDestruction."""
    total, k = 0.0, 0
    while hits > 1e-9:
        total += min(hits, 1) * max(0.0, dmg - max(0.0, max(0.0, armour - destr * k) - pen))
        hits, k = hits - 1, k + 1
    return total


def gen_comps(w):
    """Resolved components of a generated weapons.csv row, on top of its Parent as our firefight patches leave it."""
    if w["source"] == "variant":
        out = build_variant(w)
    else:
        cls = by_key(read_csv("classes.csv"), "class")[w["class"]]
        out = build_weapon(w, cls, by_key(read_csv("branches.csv"), "branch")[w["branch"]])
    d = out[f"template/groundcombat/item/weapon/{w['id']}.json"]["asset"]
    ref = d["Parent"]["$content"]
    peer = resolve(ref, ff_overlay()) if ref_path(ref).exists() else gen_comps(by_key(read_csv("weapons.csv"), "id")[Path(ref).stem])
    return peer | {c["$t"]: c for c in d["_components"]}


def turn_result(g, clip, who="human", dist=GOAL_RANGE_DEFAULT, armour=ARMOUR_REF) -> dict:
    """Best turn of one shooter with weapon components g: damage without and with armour, suppression at most possible shots."""
    tu = FF_SHOOTERS[who][0]
    modes = ff_modes(g, tu)
    free, casts, _ = ff_turn(modes, g, who, dist, clip)
    dmg = val(g.get("Damage"), 0) or 1
    return {"free": free, "casts": casts, "armoured": armoured(free / dmg, dmg, val(g.get("ArmourPenetration"), 0),
            val(g.get("ArmourDestruction"), 0), armour), "supp": val(g.get("SuppressionDamage"), 0) * max_shots(modes, tu, clip)}


# ---------------------------------------------------------------- balance rules and `tune` (slice 4 branches)
# The measure is tools/xo_power.py, shared with xo_crews.py: five turns, real magazine, reloads paid in TU.
FAIR = ((50, 50), (60, 65))           # (TU, Accuracy): fresh and trained soldier; every rule must hold for both
FAIR_ARMOUR = (0, 20, 40)
FOLLOWS = {"rail": (20, 40), "sonic": (0,)}      # branch -> armour it is built for
FAIR_DEEP = 2.40          # upper limit of an MK1 at 40 armour: small MAG bullets (SMG, minigun) lose half their damage there
FOLLOWED = ("mag", "pulse")           # MK1 is measured against the better MK3 of these two at that armour: where MAG beats
#                                       Pulse even without armour (pistol, sniper, heavy), 1.25 x Pulse would lose to Rail
LIKE = {"rail": "mag", "sonic": "pulse"}      # never less damage per hit than the MK3 of the same family
FAIR_MK1, FAIR_STEP, FAIR_SLACK = (1.10, 1.25), 1.25, 0.01
FELT = 1.03               # a handling gain (magazine, TU) alone must be worth this much, mean over the soldiers of `tune`
PLATE = 60                # armour AntiMatter MK1 is built for: at least 1.10 x Rail MK3 there, but no more than Sonic MK3 up to 20
# (gun, rule) -> lower limit where the usual one cannot be reached. Sniper and cannon have 10 more penetration: 20 armour hardly
# hurts Sonic there, 60 armour hardly hurts Rail. Sonic MK1 must not lose to Rail MK2 (on sale before it), so Rail MK1 and MK2 are
# a little behind Sonic at 20 armour; and 1.10 x Rail MK3 at 60 armour would put AntiMatter MK1 above Sonic MK3 at 20.
FAIR_KNOWN = {(f"xo_rail_{c}_mk{mk}", "Sonic of this MK"): 0.95 for c in ("sniper", "cannon") for mk in (1, 2)} | {
    ("xo_antimatter_sniper_mk1", "Rail MK3"): 1.08, ("xo_antimatter_cannon_mk1", "Rail MK3"): 1.07}


def fair_range(w) -> int:
    return GOAL_RANGE.get(w["class"], GOAL_RANGE_DEFAULT)


def fair_gun(w) -> tuple:
    """(components, magazine) of a weapons.csv row or of {"id", "source": "vanilla", "class"}."""
    g = resolve(ff_ref("weapon", w["id"]), ff_overlay()) if w["source"] == "vanilla" else gen_comps(w)
    return g, row_clip(w, g)


def fair(w, shooter, armour, gun=None) -> float:
    g, clip = gun or fair_gun(w)
    return xo_power.damage_per_turn(g, clip, shooter[1], shooter[0], fair_range(w), armour)


def v2_row(branch, cls) -> dict:
    return {"id": f"{branch}_{LINE_STEM[cls]}_v2", "source": "vanilla", "class": cls}


def fair_check(weapons) -> list:
    """Broken balance rules of the guns from slice 4 on. The guns before them: campaign_check."""
    rows = {(w["branch"], w["class"], w["mk"]): w for w in weapons if w["source"] == "xdivision" and w["damage"]}
    bad, guns, cache = [], {}, {}

    def p(key, who, arm):
        if key not in guns:
            guns[key] = fair_gun(rows.get(key) or v2_row(key[0], key[1]))
        if (key, who, arm) not in cache:
            cache[key, who, arm] = fair(rows.get(key) or v2_row(key[0], key[1]), who, arm, guns[key])
        return cache[key, who, arm]

    def supp(key, who):
        g, clip = guns.get(key) or fair_gun(rows[key])
        return val(g["SuppressionDamage"]) * max_shots(ff_modes(g, who[0]), who[0], clip)

    def rule(name, a, b, who, arm, low, high):
        x = p(a, who, arm) / max(max(p(k, who, arm) for k in b), 1e-9)
        low = FAIR_KNOWN.get((rows[a]["id"], name), low)
        if not low - FAIR_SLACK <= x <= high + FAIR_SLACK:
            bad.append(f"{rows[a]['id']}: {x:.2f} x {name}, allowed {low:.2f} to {high:.2f} "
                       f"(armour {arm}, {who[0]} TU, accuracy {who[1]})")
    top = float("inf")
    for (b, c, mk), w in rows.items():
        new = (w.get("slice") or "0") >= "4"
        if not new:
            continue
        for who in FAIR:
            if b in FOLLOWS and mk == "1":
                for arm in FOLLOWS[b]:
                    rule("the best MK3 before it", (b, c, mk), [(f, c, "3") for f in FOLLOWED], who, arm,
                         FAIR_MK1[0], FAIR_DEEP if arm == 40 else FAIR_MK1[1])
            elif b == "antimatter" and mk == "1":
                rule("Rail MK3", (b, c, mk), [("rail", c, "3")], who, PLATE, FAIR_MK1[0], float("inf"))
                for arm in (0, 20):
                    rule("Sonic MK3", (b, c, mk), [("sonic", c, "3")], who, arm, 0, 1.0)
            elif mk != "1":
                for arm in FAIR_ARMOUR:
                    rule("the MK before", (b, c, mk), [(b, c, str(int(mk) - 1))], who, arm, 1.0, FAIR_STEP)
            if b == "sonic" and mk == "3" and ("plasma", c, "3") in rows:       # Fusion opens 59 days later at half the price: Sonic keeps the unarmoured half of the enemies
                rule("Fusion MK3", (b, c, mk), [("plasma", c, "3")], who, 0, 1.0, top)
            if b == "sonic" and ("rail", c, mk) in rows:
                for arm in (0, 5):
                    rule("Rail of this MK", (b, c, mk), [("rail", c, mk)], who, arm, 1.0, top)
                for arm in (20, 40):
                    rule("Sonic of this MK", ("rail", c, mk), [(b, c, mk)], who, arm, 1.0, top)
                if supp((b, c, mk), who) <= supp(("rail", c, mk), who):
                    bad.append(f"{w['id']}: no more suppression per turn than Rail ({who[0]} TU)")
    return bad


CLIP_STEPS = (1, 1.15, 1.25, 1.35, 1.5, 1.75, 2, 2.5, 3, 4)


CELL_RELOAD = 0.6         # AntiMatter MK2: reload TU x this


def tune_cells(rows, c, cls, br, crowd, who):
    """AntiMatter: MK1-3 share a cell, MK4 has the sealed core. Gains: MK2 reload (and weight), MK3 TU, MK4 no reload.
    With penetration 90 the damage per hit is the damage itself at every armour of the rules, so a MK is hits x damage."""
    mine = [rows["antimatter", c, str(mk)] for mk in (1, 2, 3, 4)]
    dist, lo = GOAL_RANGE.get(c, GOAL_RANGE_DEFAULT), FAIR_KNOWN.get((mine[0]["id"], "Rail MK3"), FAIR_MK1[0])
    mean = lambda x: sum(x) / len(x)  # noqa: E731
    rail, sonic = fair_gun(rows["rail", c, "3"]), fair_gun(rows["sonic", c, "3"])
    floor = [fair(rows["rail", c, "3"], s, PLATE, rail) for s in crowd]
    roof = [min(fair(rows["sonic", c, "3"], s, arm, sonic) for arm in (0, 20)) for s in crowd]
    mix = [(int(r["armour"]), float(r["share"])) for r in read_csv("worn.csv") if r["day"] == "290"]
    late = [max(sum(q * fair(rows[b, c, "3"], s, arm, g) for arm, q in mix) for b, g in (("rail", rail), ("sonic", sonic))) for s in crowd]
    guns, best = {}, None
    for t in range(104, 151, 2):
        out, _, _ = scale_row(mine[0] | {"tu": str(t / 100), "hit": "50", "mag": "", "rel": ""}, cls, br, num(rows["antimatter", "rifle", "1"]["xd_dmg"]))
        guns.setdefault(out["modes"], (t / 100, gen_comps(mine[0] | out | {"damage": 50, "suppression": 1, "cost": 1, "sort_order": 1})))
    guns = dict(guns.values())
    long = {t: max(m["Shots"] for m in val(g["GCAbilityDefinitions"])) for t, g in guns.items()}

    @functools.lru_cache(None)
    def hits(t, clip, rel):
        g = guns[t] | {"ReloadCost": rng(rnd(num(cls["reload_tu"]) * rel)) | {"$t": "ReloadCost"}}
        return [xo_power.hits_per_turn(g, clip, acc, tu, dist) for tu, acc in crowd]

    def step(h, old, d):
        """(cost, damage) of the damage that makes the step about 1.15"""
        r, out = [x / y for x, y in zip(h, old)], []
        for n in range(d + 1, int(d * 1.25) + 2):
            x = [v * n / d for v in r]
            out.append((sum(100 * max(0, 1 - x[i], x[i] - FAIR_STEP) + 20 * max(0, 1.05 - x[i]) for i in who) + abs(mean(x) - 1.15) + 20 * max(0, FELT - mean(r)) +
                        2 * max(0, max(x) - FAIR_STEP), n))
        return min(out)
    for t in guns:
        for f in (0.33, 0.45, 0.6, 0.75):
            clip = max(rnd(num(cls["clip"]) * f), long[t], 2)
            h = hits(t, clip, 1)
            for d in range(max(20, int(0.95 * lo * min(y / x for x, y in zip(h, floor)))), 400):
                p = [x * d for x in h]
                r = [x / y for x, y in zip(p, floor)]
                if r[who[0]] < lo * 0.95 or r[who[1]] < lo * 0.95:
                    continue
                miss = [max(0, lo - r[i]) + max(0, p[i] / roof[i] - 1) for i in who]
                cost = 100 * sum(miss) + 3 * (max(r) - min(r)) + 4 * abs(mean([p[i] / roof[i] for i in who]) - 0.97) + abs(t - num(br["tu_mult"]))
                if best and cost > best[0]:
                    if min(p[i] / roof[i] for i in who) > 1.1:
                        break
                    continue
                c2, d2 = step(hits(t, clip, CELL_RELOAD), h, d)
                for t3 in guns:
                    if t - t3 < 0.05 or cost + c2 > (best[0] if best else 1e9):
                        continue
                    h3 = hits(t3, clip, CELL_RELOAD)
                    c3, d3 = step(h3, hits(t, clip, CELL_RELOAD), d2)
                    c4, d4 = step(hits(t3, 999, 1), h3, d3)
                    c4 += 100 * sum(max(0, 1.05 - hits(t3, 999, 1)[i] * d4 / late[i]) for i in who)      # the last gun beats them all
                    if best is None or cost + c2 + c3 + c4 < best[0]:
                        best = (cost + c2 + c3 + c4, clip, (t, t, t3, t3), (d, d2, d3, d4), max(miss))
    cost, clip, ts, ds, miss = best
    for w, t, d, mag, rel in zip(mine, ts, ds, (clip, clip, clip, 999), ("", CELL_RELOAD, CELL_RELOAD, CELL_RELOAD)):
        w.update(tu=str(t), hit=str(d), mag=str(mag), rel=str(rel))
    print(f"antimatter {c:8} cost {cost:.2f} (MK1 misses {miss:.2f}) cell {clip} tu {ts} hit {ds}")


DEBUG = 0


def cmd_tune(a):
    """Solve `tu` (fire rate x class TU), `mag` (magazine) and `hit` (damage) of the FOLLOWS branches per class, all MKs together,
    so that every rule of fair_check holds and the gain hardly depends on the soldier's exact TU. A magazine that costs
    reloads grows before the damage does. MK3 rows on top of a vanilla v2 weapon get magazine and damage."""
    weapons = read_csv("weapons.csv")
    classes, branches = by_key(read_csv("classes.csv"), "class"), by_key(read_csv("branches.csv"), "branch")
    rows = {(w["branch"], w["class"], w["mk"]): w for w in weapons if w["source"] == "xdivision"}
    crowd = [(tu, 50 + 1.5 * (tu - 50)) for tu in range(50, 61, 2)]      # from one FAIR soldier to the other
    who = [crowd.index(f) for f in FAIR]
    armours = (0, 5, 20, 40)
    built = {b: [armours.index(x) for x in arm] for b, arm in FOLLOWS.items()}
    hurt = functools.lru_cache(None)(xo_power.hurt)
    mean = lambda x: sum(x) / len(x)  # noqa: E731
    spread = lambda x: mean([(v / mean(x) - 1) ** 2 for v in x]) ** 0.5  # noqa: E731

    def base_gun(w, tu):
        """components of MK1 at fire rate `tu`, its modes, X-Division's magazine, and whether it fires too seldom to suppress"""
        out, ammo, _ = scale_row(w | {"tu": str(tu), "hit": "50", "mag": ""}, classes[w["class"]], branches[w["branch"]],
                                 num(rows[w["branch"], "rifle", w["mk"]]["xd_dmg"]))
        g = gen_comps(w | out | {"damage": 50, "suppression": 1, "cost": 1, "sort_order": 1})
        tus = FAIR[0][0], FF_SHOOTERS["soldier"][0]     # suppression per turn is capped at the second
        most = [max_shots(ff_modes(g, t), t, 999) for t in tus]
        like = max_shots(ff_modes(gen_comps(rows[LIKE[w["branch"]], w["class"], "3"]), tus[0]), tus[0], 999)
        return g, out["modes"], ammo["shots"], most[0] < 0.75 * max(most[1], like)

    todo = set(a.branch.split(","))
    for c in classes if set(FOLLOWS) & todo else ():
        if a.classes and c not in a.classes.split(","):
            continue
        dist = GOAL_RANGE.get(c, GOAL_RANGE_DEFAULT)
        old = [fair_gun(rows[f, c, "3"]) for f in FOLLOWED]
        ref = [[max(fair(rows[f, c, "3"], s, arm, gun) for f, gun in zip(FOLLOWED, old)) for arm in armours] for s in crowd]
        rates, hits = {}, {}
        for b in FOLLOWS:
            seen = {}
            for t in range(60 if b == "sonic" else 80, 125, 2):
                g, modes, clip, weak = base_gun(rows[b, c, "1"], t / 100)
                if not (weak and b == "sonic"):
                    seen.setdefault(modes, (t / 100, g, clip))
            rates[b] = {t: (g, clip) for t, g, clip in seen.values()}

        def yields(b, t, clip):
            if (b, t, clip) not in hits:
                hits[b, t, clip] = [xo_power.hits_per_turn(rates[b][t][0], clip, acc, tu, dist) for tu, acc in crowd]
            return hits[b, t, clip]

        found, banned = None, set()
        for _ in range(8):       # a pair of MK1 fire rates can look good and leave MK3 without a legal step: then bar it and retry
            beam = [(0.0, {b: None for b in FOLLOWS}, [])]
            for mk in (1, 2, 3):
                nxt, memo = [], {}
                for cost, prev, path in beam:
                    cand = {}
                    for b in FOLLOWS:
                        q = prev[b]
                        key = (b, q and (q["t"], q["clip"], q["d"]))
                        if key in memo:
                            cand[b] = memo[key]
                            continue
                        pen = per_mk(branches[b]["armour_pen"], mk) + num(classes[c]["armour_pen_bonus"], 0)
                        want, opts = branches[b]["mk_handling"].split(";")[mk - 1], []
                        for t, (g, xclip) in rates[b].items():
                            if mk > 1 and (q["t"] - t < 0.05 if want == "tu" else t != q["t"]):
                                continue
                            far = xo_power.reach(g, dist)[0]
                            longest = max(m["Shots"] for m in val(g["GCAbilityDefinitions"]))
                            start = xclip if mk == 1 else q["clip"]
                            sizes = [start] if want == "tu" else sorted({max(rnd(start * f), start + (f > 1)) for f in CLIP_STEPS})
                            for clip in sizes:
                                if clip < longest or (want == "clip" and clip == start):
                                    continue
                                h = yields(b, t, clip)
                                felt = mean([x / y for x, y in zip(h, q["h"])]) if mk > 1 else 9
                                base, arms = (q["p"], range(len(armours))) if mk > 1 else (ref, built[b])
                                low, high = (1.04, FAIR_STEP) if mk > 1 else FAIR_MK1
                                mid = 1.15 if mk > 1 else mean(FAIR_MK1)
                                fixed = 0.12 * math.log2(clip / start) + 20 * max(0, FELT - felt) + \
                                    (0.8 * abs(t - num(branches[b]["tu_mult"])) if mk == 1 else 0)
                                for d in range(int(num(rows[LIKE[b], c, "3"]["damage"])), 260) if mk == 1 else range(q["d"] + 1, int(q["d"] * 1.2) + 2):
                                    pain = [hurt(d, pen, arm, far) for arm in armours]
                                    off = soft = 0
                                    for i in who:
                                        for k in arms:
                                            x = h[i] * pain[k] / max(base[i][k], 1e-9)
                                            deep = mk == 1 and armours[k] == 40
                                            off += max(0, low - x, x - (FAIR_DEEP if deep else high))
                                            soft += max(0, x - high) if deep else 0
                                    if off > a.slack:
                                        continue
                                    k = 0 if mk > 1 else built[b][0]
                                    line = [y * pain[k] / max(z[k], 1e-9) for y, z in zip(h, base)]
                                    opts.append((100 * off + 0.5 * soft + spread(line) + 0.3 * abs(mean(line) - mid) + fixed,
                                                 {"t": t, "clip": clip, "d": d, "h": h, "p": [[y * x for x in pain] for y in h]}))
                        opts.sort(key=lambda o: o[0])
                        few = collections.Counter()          # a few damages of every fire rate and magazine, so later MKs keep a choice
                        cand[b] = memo[key] = [o for o in opts if few.update([o[1]["t"], (o[1]["t"], o[1]["clip"])]) or
                                               few[o[1]["t"], o[1]["clip"]] <= a.width // 40 and few[o[1]["t"]] <= a.width // 13][:a.width]
                    if DEBUG and len(path) == mk - 1 and cost == beam[0][0]:
                        print("dbg", mk, {b: (len(v), v[0][0] if v else None, prev[b] and (prev[b]["t"], prev[b]["clip"], prev[b]["d"])) for b, v in cand.items()})
                    for s1, r1 in cand["rail"]:
                        for s2, r2 in cand["sonic"]:
                            if (r1["t"], r2["t"]) in banned and mk == 1:
                                continue
                            tie = 0.95 if mk == 1 and c in ("sniper", "cannon") else 1.01        # FAIR_KNOWN
                            off = sum(max(0, tie - (r2["p"][i][k] / r1["p"][i][k] if armours[k] < 10 else r1["p"][i][k] / r2["p"][i][k]))
                                      for i in who for k in range(len(armours)))
                            if mk == 1:
                                off += sum(max(0, 1.08 - r2["p"][i][0] / r1["p"][i][0]) for i in who)     # Rail MK2 comes in between
                            if mk == 2:         # Rail MK2 is on sale before Sonic MK1: no step back at 0 armour
                                off += 2 * sum(max(0, 1 - prev["sonic"]["p"][i][0] / r1["p"][i][0]) for i in who)
                            if mk == 3 and c in ("sniper", "cannon"):      # room for AntiMatter MK1 between Rail MK3 at 60 and Sonic MK3 at 20
                                off += 0.05 * sum(max(0, 0.98 - r2["p"][i][2] / r1["p"][i][2]) for i in who)
                            nxt.append((cost + s1 + s2 + 100 * off, {"rail": r1, "sonic": r2}, path + [(r1, r2)]))
                if not nxt:
                    break
                few, beam = collections.Counter(), []    # keep the beam wide: few states per pair of fire rates (and magazines)
                for o in sorted(nxt, key=lambda o: o[0]):
                    rate = tuple(r["t"] for r in o[1].values())
                    size = rate + tuple(r["clip"] for r in o[1].values())
                    if few[rate] < max(4, a.beam // 25) and few[size] < max(2, a.beam // 100) and len(beam) < a.beam:
                        few.update([rate, size])
                        beam.append(o)
            if nxt and (found is None or beam[0][0] < found[0][0]):
                found = beam
            if not nxt or found[0][0] < 1.5:
                break
            banned.add(tuple(r["t"] for r in beam[0][2][0]))
        beam = found
        if not beam:
            print(f"  {c}: nothing within --slack {a.slack} at MK{mk}")
            continue
        print(f"{c:8} cost {beam[0][0]:.2f}  " + "  ".join(f"MK{i + 1} " + " ".join(f"{b} tu {r['t']} mag {r['clip']} hit {r['d']}" for b, r in zip(FOLLOWS, step))
                                                          for i, step in enumerate(beam[0][2])))
        for i, step in enumerate(beam[0][2]):       # what still misses a rule by more than the slack is printed by `scale`
            for b, r in zip(FOLLOWS, step):
                rows[b, c, str(i + 1)].update(tu=str(r["t"]), hit=str(r["d"]), mag=str(r["clip"]))
    for (b, c, mk), w in rows.items():       # MK3 on top of a vanilla v2 weapon
        if b not in todo or not (branches[b].get("line") and w.get("slice")) or (a.classes and c not in a.classes.split(",")):
            continue
        old, best = v2_row(b, c), None
        base = fair_gun(old)
        was = {(s, x): fair(old, s, x, base) for s in FAIR for x in FAIR_ARMOUR}
        out, _, _ = scale_row(w | {"hit": "", "mag": ""}, classes[c], branches[b], None)
        for f in CLIP_STEPS:                  # f = 1: a better accuracy can be the handling gain alone
            clip = max(rnd(base[1] * f), base[1] + (f > 1))
            for d in range(int(val(base[0]["Damage"])) + 1, int(val(base[0]["Damage"]) * 1.25)):
                g = gen_comps(w | out | {"damage": d, "cost": 1, "sort_order": 1})
                x = [fair(w, s, arm, (g, clip)) / was[s, arm] for s, arm in was]
                alone = mean([xo_power.hits_per_turn(g, clip, s[1], s[0], dist_) / xo_power.hits_per_turn(base[0], base[1], s[1], s[0], dist_)
                              for s in FAIR for dist_ in (fair_range(w),)])
                score = 100 * sum(max(0, 1 - y, y - FAIR_STEP) for y in x) + abs(mean(x) - 1.17) + 20 * max(0, FELT - alone) + 0.05 * math.log2(f)
                if best is None or score < best[0]:
                    best = (score, clip, d)
        print(f"{w['id']}: cost {best[0]:.2f} mag {best[1]} hit {best[2]}")
        w.update(mag=str(best[1]), hit=str(best[2]))
    if "antimatter" in todo:
        for c in classes:
            if not a.classes or c in a.classes.split(","):
                tune_cells(rows, c, classes[c], branches["antimatter"], crowd, who)
    if a.write:
        write_csv("weapons.csv", weapons, header_of("weapons.csv"))
        print("written; now run `scale --write`")
    return 0


def row_clip(w, g) -> int:
    own = SCALED.get(w.get("ammo")) or by_key([a for a in read_csv("ammo.csv") if a["source"] == "xdivision"], "id").get(w.get("ammo"))
    return int(own["shots"]) if own else min(ff_clips(g, ff_overlay()).values(), default=999)


def row_turn(w, armour=ARMOUR_REF) -> dict:
    """turn_result of a weapons.csv row (or a vanilla weapon id) at its class range."""
    g = resolve(ff_ref("weapon", w["id"]), ff_overlay()) if w["source"] == "vanilla" else gen_comps(w)
    dist = GOAL_RANGE.get(w["class"], GOAL_RANGE_DEFAULT)
    return turn_result(g, row_clip(w, g), dist=dist, armour=armour)


def ff_who(stem):
    if stem.startswith("vehicle"):
        return ["mars", "ares"]
    if stem == "ballistic_rifle_cleanermag":
        return ["cleaner"]
    if stem.startswith("alien"):
        return ["sebillian/brute"] if "lmg" in stem else ["psyon/andron", "secton/wraith", "sebillian/brute", "mantid"]
    return ["human"]


def cmd_ours_table(a):
    """Our own weapons next to the vanilla lines of their class."""
    rows, armour = read_csv("weapons.csv"), a.armour
    human = lambda w: w["source"] == "xdivision"  # noqa: E731
    print(f"One average recruit, target standing in the open with {armour} armour, one clip. Cost = cash of the project. "
          f"Last two columns = tools/xo_power.py, the measure for balance: five turns with reloads, 50 TU / 50 accuracy and 60 / 65.")
    for cls in by_key(read_csv("classes.csv"), "class"):
        dist = a.range or GOAL_RANGE.get(cls, GOAL_RANGE_DEFAULT)
        print(f"\n{cls}, {dist} tiles   {'damage/pen':>11} {'no armour':>10} {'armour ' + str(armour):>10} {'suppression':>12} {'cost':>8} "
              f"{'50 TU':>8} {'60 TU':>8}")
        van = [f"{b}_{LINE_STEM.get(cls, 'smg')}" for b in ("ballistic", "laser", "gauss", "plasma")] if cls not in ("minigun", "cannon") else []
        for w in [{"id": n + v, "source": "vanilla", "class": cls} for n in van for v in ("", "_v2")
                  if ref_path(ff_ref("weapon", n + v)).exists()] + [w for w in rows if human(w) and w["class"] == cls]:
            g = gen_comps(w) if human(w) else resolve(ff_ref("weapon", w["id"]), ff_overlay())
            t = turn_result(g, row_clip(w, g), dist=dist, armour=armour)
            print(f"  {w['id']:26} {val(g['Damage']):>6g}/{val(g.get('ArmourPenetration'), 0):<4g} {t['free']:>10.0f} "
                  f"{t['armoured']:>10.0f} {t['supp']:>12.0f} {w.get('cost', ''):>8} "
                  + " ".join(
                      f"{xo_power.damage_per_turn(g, row_clip(w, g), acc, tu, dist, armour):>8.0f}" for tu, acc in FAIR))
    print("\nvariants and their vanilla neighbours, 15 tiles")
    near = {"alien": ["alien_magnetic_rifle", "alien_plasma_rifle", "alien_fusion_rifle", "alien_magnetic_lmg", "alien_plasma_lmg",
                      "alien_plasma_pistol", "alien_fusion_pistol"],
            "vehicle": [f"vehicle_{s}_{b}" for s in ("cannon", "smg") for b in ("laser", "gauss", "plasma")]}
    for br, names in near.items():
        for w in [{"id": n, "source": "vanilla"} for n in names] + [w for w in rows if w["source"] == "variant" and w["branch"] == br and w["class"] != "alien_item"]:
            g = gen_comps(w) if w["source"] == "variant" else resolve(ff_ref("weapon", w["id"]), ff_overlay())
            who = "mars" if br == "vehicle" else ff_who(w["id"])[0]
            t = turn_result(g, row_clip(w, g), who, a.range or GOAL_RANGE_DEFAULT, armour)
            print(f"  {w['id']:26} {val(g['Damage']):>6g}/{val(g.get('ArmourPenetration'), 0):<4g} {t['free']:>10.0f} "
                  f"{t['armoured']:>10.0f} {t['supp']:>12.0f}   {who}")
    broken = fair_check(rows) + campaign_check(rows)
    print(f"\nxo_power (50 TU / 50 accuracy and 60 / 65, armour 0/20/40): {len(broken)} broken rule(s)")
    for line in broken:
        print("ERROR " + line)
    return 1 if broken else 0


def cmd_firefight_table(a):
    if a.ours:
        return cmd_ours_table(a)
    a.range = a.range or 10
    overlay = ff_overlay()
    short = lambda modes: "  ".join(f"{m['name']} x{m['shots']} {m['acc']}% {m['tu']}TU w{m['is']:g}" for m in modes)  # noqa: E731
    print(f"Target standing in the open at {a.range} tiles, no armour; best mix per turn from one full clip.")
    print("w = AI ImportanceScale. Supp = SuppressionDamage x shots per turn. !! = more than double vanilla damage per turn.")
    for stem, ref in ff_weapons():
        old, new = resolve(ref), resolve(ref, overlay)
        c0, c1 = ff_clips(old, {}), ff_clips(new, overlay)
        changed = [old.get("GCAbilityDefinitions"), old.get("SuppressionDamage"), c0] != \
                  [new.get("GCAbilityDefinitions"), new.get("SuppressionDamage"), c1]
        if (not changed or stem.endswith(("_v2", "_local", "_soviet"))) and not a.all:
            continue
        clip0, clip1 = (next(iter(c.values()), 999) if c else 999 for c in (c0, c1))
        s0, s1 = val(old.get("SuppressionDamage"), 0), val(new.get("SuppressionDamage"), 0)
        print(f"\n{stem}  damage {val(old.get('Damage'))} -> {val(new.get('Damage'))}  clip {clip0} -> {clip1}  suppression {s0:g} -> {s1:g}")
        for who in ff_who(stem):
            tu = FF_SHOOTERS[who][0]
            m0, m1 = ff_modes(old, tu), ff_modes(new, tu)
            t0, t1 = ff_turn(m0, old, who, a.range, clip0), ff_turn(m1, new, who, a.range, clip1)
            ratio = t1[0] / t0[0] if t0[0] else 0
            mix = lambda t: " + ".join(f"{n}x {k}" for k, n in t[1].items())  # noqa: E731
            if who == ff_who(stem)[0]:
                print(f"   before {short(m0)}\n   after  {short(m1)}")
            print(f"   {who} {tu}TU: damage/turn {t0[0]:.0f} -> {t1[0]:.0f} ({ratio:.2f}x{' !!' if ratio > 2 else ''})  "
                  f"shots {t0[2]} -> {t1[2]}  supp {s0 * t0[2]:.0f} -> {s1 * t1[2]:.0f}  [{mix(t0)}] -> [{mix(t1)}]")
    for msg in ff_check(overlay):
        print("WARN " + msg)
    return 0


def main():
    p = argparse.ArgumentParser(prog="xo_gen", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("peer"); s.add_argument("names", nargs="+")
    s = sub.add_parser("vanilla-rows"); s.add_argument("regex"); s.add_argument("--tier", default="0")
    s = sub.add_parser("scale"); s.add_argument("--write", action="store_true"); s.add_argument("--ids")
    s = sub.add_parser("tune"); s.add_argument("--write", action="store_true"); s.add_argument("--classes")
    s.add_argument("--slack", type=float, default=0.6, help="how far one gain may miss its band")
    s.add_argument("--width", type=int, default=400); s.add_argument("--beam", type=int, default=400)
    s.add_argument("--branch", default="rail,sonic,gauss,plasma,antimatter")
    s = sub.add_parser("weapons"); s.add_argument("mod"); s.add_argument("--ids"); s.add_argument("--branch")
    s.add_argument("--dry-run", action="store_true"); s.add_argument("--clean", action="store_true")
    s.add_argument("--slice", type=int, default=SLICE_DEFAULT, help="rows up to this slice (csv column `slice`, empty = 3)")
    s.add_argument("--mk", type=int, help="only MK1..MK<n>"); s.add_argument("--no-research", action="store_true")
    s = sub.add_parser("firefight"); s.add_argument("mod"); s.add_argument("--dry-run", action="store_true")
    s = sub.add_parser("firefight-table"); s.add_argument("--range", type=int, help="default 10; --ours: 15, pistol and shotgun 8")
    s.add_argument("--ours", action="store_true", help="generated weapons beside the vanilla lines, with --armour")
    s.add_argument("--armour", type=int, default=ARMOUR_REF)
    s.add_argument("--all", action="store_true")
    a = p.parse_args()
    if a.cmd == "peer":
        for n in a.names:
            print(json.dumps(peer_stats(n), indent=1, ensure_ascii=False))
        return 0
    return {"vanilla-rows": cmd_vanilla_rows, "scale": cmd_scale, "tune": cmd_tune, "weapons": cmd_weapons,
            "firefight": cmd_firefight, "firefight-table": cmd_firefight_table}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
