"""xo_hulls: the machines of slice 6, their guns, and the duels against the aliens. Data: balance/hulls.csv, hull_plates.csv.

  python tools/xo_hulls.py guns             damage per turn of every turret, droid gun and mech gun (magazine counted)
  python tools/xo_hulls.py hulls            every hull with its guns, against a machinegunner of the day; price rule
  python tools/xo_hulls.py lance            turns the Lance needs for every hull, plain and with plates
  python tools/xo_hulls.py duel [HULL]      every hull against every enemy that can meet it around its first day
  python tools/xo_hulls.py giants           every hull against the Goliath and the Walker (front shell not counted)
  python tools/xo_hulls.py check            the targets of docs/design/slice-6-spec.md as rules (ERROR lines, exit 1)
  --md for docs/design/slice-6-handoff/tables.md

The measure is tools/xo_power.py: 15 tiles, target in the open. A duel follows SingleTargetDamage: resistance, then armour minus
penetration, then EMP on top (machines only, no resistance, no armour); every hit wears the armour down. Both sides fire their
mean damage every turn; the result is the turn (with a fraction) in which the target falls. Facing is off: front armour.
"""
import collections
import csv
import functools
import json
import re
import sys

import xo_crews as c
import xo_gen as x
import xo_ladder
import xo_power

c.use("_xo_next")
TILES = 15
GUNNER = (60, 65)           # (TU, accuracy) of the soldier a machine is compared with
SQUAD_KIT = 60000           # armour and sidearm of that soldier, for the price rule
LAST = "xo_mech_gun_singularity"      # slice 9: with this gun in weapons.csv the price rule counts hand guns at slice 9's prices
CURVE = ("balance/prices.csv", "docs/design/slice-9-handoff/prices.csv")      # the applied table, else the draft
PRICE_RULE = 2              # coordinator's decision for slice 6 (spec: 3): firepower costs at least this many times a soldier's
MACHINE = {"drone", "servitor", "andron", "mechanical", "mentarch"}      # EMPVulnerable is read from the actor; this is only for texts


# ---------------------------------------------------------------- guns
@functools.lru_cache(None)
def built():
    """{gun: components} of the variant rows of weapons.csv, so that a table can be judged before anything is generated"""
    return {w["id"]: w for w in x.read_csv("weapons.csv") if w["source"] == "variant" and w["branch"] in ("mech", "alien") and w["class"] != "alien_item"}


@functools.lru_cache(None)
def gun(item):
    """(components, magazine) of a gun; the magazine is the largest clip made for it"""
    if item in built():
        comps, row = x.gen_comps(built()[item]), built()[item]
        clip = x.by_key(x.read_csv("ammo.csv"), "id").get(row["ammo"])
        if clip:
            return comps, int(clip["shots"])
    else:
        comps = c.template(f"groundcombat/item/weapon/{item}.json")
    fits = comps.get("CompatibleAmmo", {}).get("$content") or []
    own = [n for std, n in (c.magazine("_xo_next", i) for i in (item, f"{item}_clip")) if std in fits]
    shots = own or [n for std, n in (c.magazine("_xo_next", i) for i in c.magazines("_xo_next")) if std in fits]
    return comps, max(shots, default=9999)


@functools.lru_cache(None)
def hits(item, tu, acc):
    comps, clip = gun(item)
    return xo_power.hits_per_turn(comps, clip, acc, tu, TILES)


def per_turn(item, tu, acc, mix):
    """damage per turn against ((armour, share), ...)"""
    comps, _ = gun(item)
    far = xo_power.reach(comps, TILES)[0]
    d, p = xo_power.value(comps, "Damage"), xo_power.value(comps, "ArmourPenetration")
    return hits(item, tu, acc) * sum(s * xo_power.hurt(d, p, a, far) for a, s in mix) / sum(s for _, s in mix)


def first_turn(item, tu, acc):
    comps, _ = gun(item)
    return salvo(item, tu, acc)[0] * xo_power.hurt(xo_power.value(comps, "Damage"), 0, 0, xo_power.reach(comps, TILES)[0])


class Target:
    def __init__(self, hp, armour, reduction, resist, emp):
        self.hp, self.armour, self.reduction, self.resist, self.emp = hp, armour, reduction, resist, emp


@functools.lru_cache(None)
def salvo(item, tu, acc):
    """hits after 1, 2, ... turns of the best play for exactly that long: a turret with six rockets shows here, not in the mean"""
    comps, clip = gun(item)
    reload_tu = 0 if xo_power.built_in(comps) else xo_power.value(comps, "ReloadCost")
    modes = xo_power.casts(comps, acc, tu, TILES)
    return tuple(n * xo_power.sustained(modes, tu, clip, reload_tu, n) for n in range(1, LONG + 1))


LONG = 8                    # turns counted one by one; a gun that still fires goes on at the pace of the last ones


def turns(item, tu, acc, target, guns=1):
    """turns until `target` falls under `guns` of these shooters; inf when the magazine or the damage does not suffice"""
    comps, _ = gun(item)
    v = lambda k: xo_power.value(comps, k)  # noqa: E731
    far, total = xo_power.reach(comps, TILES)[0], [0.0, *(h * guns for h in salvo(item, tu, acc))]
    keep = 1 - min(100, target.resist.get(damage_type(item), 0)) / 100
    hp, armour, n, pen = target.hp, target.armour, 0.0, max(0, v("ArmourPenetration") - target.reduction)
    while n < 3000:
        harm = xo_power.hurt(v("Damage") * keep, pen, armour, far) + (v("EMPDamage") * far if target.emp else 0)
        if harm >= hp:
            n += hp / harm
            break
        hp, armour, n = hp - harm, max(0, armour - v("ArmourDestruction")), n + 1
        if harm < 0.05 and armour == 0:
            return float("inf")
    for i in range(1, len(total)):
        if total[i] >= n:
            return i - 1 + (n - total[i - 1]) / (total[i] - total[i - 1])
    pace = (total[-1] - total[4]) / (LONG - 4)
    return LONG + (n - total[-1]) / pace if pace > 1e-6 and not xo_power.built_in(comps) else float("inf")


@functools.lru_cache(None)
def damage_type(item):
    """the clip decides (FirearmConflict.DamageType)"""
    if item in built():
        clip = x.by_key(x.read_csv("ammo.csv"), "id").get(built()[item]["ammo"])
        if clip:
            return clip["damage_type"]
    comps, _ = gun(item)
    fits = comps.get("CompatibleAmmo", {}).get("$content") or []
    for i in (item, f"{item}_clip", *c.magazines("_xo_next")):
        if c.magazine("_xo_next", i)[0] in fits:
            return c.template(f"groundcombat/item/ammo/{i}.json").get("DamageType", comps["DamageType"])["$content"]
    return comps["DamageType"]["$content"]


# ---------------------------------------------------------------- hulls
def hulls():
    return x.read_csv("hulls.csv")


def plates():
    """the Composite Plates; a plate with a research of its own is a later step (slice 9)"""
    return x.by_key([p for p in x.read_csv("hull_plates.csv") if not p.get("research")], "hull")


def shell(row, plate=None):
    p = plate or row
    return Target(int(row["hp"]), int(p["armour"]), int(p["pen_reduction"]),
                  {k: int(p[k]) for k in ("kinetic", "energy", "thermal", "shock", "chemical")}, True)


def seat(row):
    return int(row["tu"]), int(row["accuracy"])


@functools.lru_cache(None)
def curve():
    """{gun: new price} from slice 9 on; empty for slices 2 to 8, which are judged at their own prices (weapons.csv)"""
    applied, draft = x.BALANCE / CURVE[0].split("/")[1], x.ROOT / CURVE[1]
    if not applied.exists() and LAST not in built():
        return {}
    with open(applied if applied.exists() else draft, encoding="utf-8", newline="") as f:
        return {r["id"]: float(r["new_cash"]) for r in csv.DictReader(f) if r["class"] != "sale price only"}


@functools.lru_cache(None)
def gunner(day):
    """(gun, damage per turn, cash) of the best hand machinegun in hand that day (IN_HAND: opening day + 15 per MK)"""
    rows, best = xo_ladder.read_rows(), []
    for b, mk, first in c.IN_HAND:
        w = first <= day and xo_ladder.gun_row(rows, b, str(mk), "heavy")
        if w:
            comps, clip = x.fair_gun(w)
            best.append((sum(s * xo_power.damage_per_turn(comps, clip, GUNNER[1], GUNNER[0], TILES, a) for a, s in mix_of(day)), w["id"], curve().get(w["id"], xo_ladder.cost(w))))
    top = max(best)
    return top[1], top[0], top[2]


def mix_of(day):
    return xo_ladder.worn(max(d for _, _, d in xo_ladder.STEPS if d <= day))


# ---------------------------------------------------------------- enemies
@functools.lru_cache(None)
def enemy(species, group, rank, loadout):
    """(Target, ((gun, TU, accuracy), ...)) or None without an actor"""
    try:
        a = c.template(f"groundcombat/actor/combatant/{species}/{group}/{rank}/default.json")
    except StopIteration:
        return None
    path = next((p for p in (m / f"template/strategy/loadout/combatant/{loadout}.json" for m in (c.MOD, c.VANILLA)) if p.exists()), None)
    text = path.read_text(encoding="utf-8-sig") if path else ""
    suit = re.search(r'ST-::-item/armour/([^"]+?)(?:\.json)?"', text)
    worn = c.template(f"groundcombat/item/armour/{suit.group(1)}.json") if suit else {}
    v = xo_power.value
    skin = lambda t: {k: r.get("_val", 0) for k, r in t.get("Resistances", {}).items() if isinstance(r, dict)}  # noqa: E731
    own, armour = skin(a), skin(worn)
    t = Target(v(a, "HitPoints"), v(worn, "HitPoints"), v(worn, "ArmourPenetrationReduction"),
               {k: own.get(k, 0) + armour.get(k, 0) for k in own | armour}, "EMPVulnerable" in a["GCCombatantMeta"]["$content"])
    return t, tuple((g, v(a, "TimeUnits"), v(a, "Accuracy")) for g in dict.fromkeys(re.findall(r"item/weapon/(\w+)", text))
                    if c.has(f"groundcombat/item/weapon/{g}.json") and "GCAbilityDefinitions" in gun(g)[0]
                    and hits(g, v(a, "TimeUnits"), v(a, "Accuracy")))


BEFORE, AFTER = 45, 15      # mission types that opened up to so many days before, or after, the first day of a hull


def meets(day):
    """{(species, group, rank, loadout): most of them in one crew} of the missions around `day`"""
    out = collections.Counter()
    for _, _, d, pattern in c.MISSIONS:
        if day - BEFORE <= d <= day + AFTER:
            for rel in (r for r in c.vanilla_files() if re.search(c.files_of(pattern), r)):
                p, crew = c.patch_path(rel), collections.Counter()
                for e in c.entries(c.apply(c.load(c.SRC / rel), c.load(p)) if p.exists() else c.load(c.SRC / rel)):
                    if e["gate"] in ("Reduced", "Normal", c.ALWAYS) and e["q"]:
                        ref, group = c.optional(e["unit"]["loadout"]), e["unit"]["group"]
                        name = re.search(r'combatant/([^"]+)\.json', json.dumps(ref)).group(1) if ref else f"{e['species']}^{group}^{e['rank']}^default"
                        crew[e["species"], group, e["rank"], name] += e["q"]
                for k, q in crew.items():
                    out[k] = max(out[k], q)
    return out


# ---------------------------------------------------------------- tables
def table(head, rows, md):
    rows = [[str(v) for v in r] for r in rows]
    if md:
        print("| " + " | ".join(head) + " |\n|" + "---|" * len(head))
        print("\n".join("| " + " | ".join(r) + " |" for r in rows))
        return
    wide = [max(len(r[i]) for r in [head, *rows]) for i in range(len(head))]
    for r in [head, *rows]:
        print("  ".join(v.ljust(n) for v, n in zip(r, wide)).rstrip())


def show(t):
    return "never" if t == float("inf") or t > 99 else f"{t:.1f}"


def cmd_guns(md):
    out = []
    names = sorted(f.stem for m in (c.VANILLA, c.MOD) for f in (m / "template/groundcombat/item/weapon").glob("*.json")
                   if re.match(r"(xo_)?vehicle_(cannon|lmg|rocket|smg)_|xo_droid_", f.stem))
    for item in names + [k for k, w in built().items() if w["branch"] == "mech"]:
        comps, clip = gun(item)
        tu, acc = (85, 60) if item.startswith("xo_mech") else (62, 65) if item.startswith("xo_droid") else (80, 50)
        best = max(m["Shots"] * (tu // (m["AbsoluteCostTimeUnits"] or m["PercentageCostTimeUnits"] * tu / 100))
                   for m in comps["GCAbilityDefinitions"]["$content"] if "Shots" in m)
        out.append([item, f"{xo_power.value(comps, 'Damage'):g} / {xo_power.value(comps, 'ArmourPenetration'):g}",
                    f"{xo_power.value(comps, 'EMPDamage'):g}", damage_type(item), clip, f"{clip / best:.1f}", f"{tu}/{acc}",
                    " / ".join(f"{per_turn(item, tu, acc, ((a, 1),)):.0f}" for a in (0, 20, 40, 60)), f"{first_turn(item, tu, acc):.0f}"])
    table(["Gun", "Damage / pen.", "EMP", "Type", "Magazine", "Turns until empty", "TU / accuracy", "Per turn at armour 0 / 20 / 40 / 60",
           "First turn, armour 0"], out, md)


def guns_of(row):
    return [g for g in row["guns"].split(";") if g]


def cash(item):
    w = built().get(item) or next((w for w in x.read_csv("weapons.csv") if w["id"] == item and w["cost"]), None)
    return curve().get(item, float(w["cost"]) if w and w["cost"] else 0.0)


def hull_rows():
    """[(row, day, gunner's gun, his damage, [(gun, damage, x gunner, dollars per damage against his)])]"""
    out = []
    for r in hulls():
        day = int(r["first_day"])
        name, dmg, price = gunner(day)
        lines = []
        for g in guns_of(r):
            d = per_turn(g, *seat(r), mix_of(day))
            lines.append((g, d, d / dmg, (dmg / (price + SQUAD_KIT)) / (d / (float(r["cash"]) + cash(g)))))
        out.append((r, day, name, dmg, lines))
    return out


def cmd_hulls(md):
    table(["Hull", "Day", "HP", "TU", "Gun", "Per turn", "x machinegunner", "Damage per dollar, x below him"],
          [[r["id"], day, r["hp"], r["tu"], g, f"{d:.0f}", f"{k:.2f}", f"{p:.1f}"] for r, day, _, _, lines in hull_rows() for g, d, k, p in lines], md)
    print("\nmachinegunner: " + "; ".join(f"day {day}: {n} {d:.0f}" for day, n, d in sorted({(day, n, round(d)) for _, day, n, d, _ in hull_rows()})))


LANCER = (("warrior of a Destroyer", 60, 50), ("elite of a Cruiser", 65, 62))


def lance(row, plate=None, guns=1, who=0):
    return turns("alien_lance", *LANCER[who][1:], shell(row, plate), guns)


def cmd_lance(md):
    pl = plates()
    table(["Hull", "HP / armour", "1 Lance, warrior", "2 Lances, elite", "with composite plates: 1, warrior", "2, elite"],
          [[r["id"], f"{r['hp']} / {r['armour']}", show(lance(r)), show(lance(r, None, 2, 1)),
            show(lance(r, pl[r["id"]])), show(lance(r, pl[r["id"]], 2, 1))] for r in hulls()], md)


# The enemies' two machine killers, read from their actors and loadouts like every other enemy of `duel`.
GIANTS = {"Goliath": ("drone", "default", "gundrone_heavy", "drone^default^gundrone_heavy^default"),
          "Walker": ("andron", "default", "sniper", "andron^default^sniper^default")}


def harm_done(item, tu, acc, t, guns, after):
    """HP `guns` of these shooters take off `t` in `after` turns, armour wear counted: a hit that does nothing still wears the plate"""
    comps, _ = gun(item)
    v = lambda k: xo_power.value(comps, k)  # noqa: E731
    far, n = xo_power.reach(comps, TILES)[0], salvo(item, tu, acc)[after - 1] * guns
    keep, pen = 1 - min(100, t.resist.get(damage_type(item), 0)) / 100, max(0, v("ArmourPenetration") - t.reduction)
    done, armour = 0.0, t.armour
    while n > 1e-9:
        part = min(1, n)
        done += part * (xo_power.hurt(v("Damage") * keep, pen, armour, far) + (v("EMPDamage") * far if t.emp else 0))
        armour, n = max(0, armour - part * v("ArmourDestruction")), n - part
    return min(done, t.hp)


def cmd_giants(md):
    out = []
    for r in hulls():
        for name, key in GIANTS.items():
            t, arms = enemy(*key)
            win = min((turns(g, *seat(r), t), g) for g in guns_of(r))
            loss = min((turns(g, tu, acc, shell(r)), g) for g, tu, acc in arms)
            best = lambda n, k: f"{max(harm_done(g, *seat(r), t, n, k) for g in guns_of(r)) / t.hp:.0%}"  # noqa: E731
            out.append([r["id"], name, show(win[0]), win[1], best(1, 1), best(2, 1), best(2, 2), show(loss[0]), loss[1]])
    table(["Hull", "Enemy", "falls after", "to", "HP lost to 1 hull, turn 1", "to 2, turn 1", "to 2, turns 1-2", "kills the hull after", "with"], out, md)


def cmd_duel(pick, md):
    for r in hulls():
        if pick and pick not in r["id"]:
            continue
        day, rows = int(r["first_day"]), []
        for (sp, group, rank, load), n in sorted(meets(day).items()):
            foe = enemy(sp, group, rank, load)
            if not foe or not foe[0].hp:
                continue
            t, arms = foe
            win = min(((turns(g, *seat(r), t), g) for g in guns_of(r)), default=(float("inf"), ""))
            loss = min(((turns(g, tu, acc, shell(r)), g) for g, tu, acc in arms), default=(float("inf"), "-"))
            rows.append([f"{sp}.{rank}" + ("" if load.endswith("default") else " " + load.split("^")[-1]), n, f"{t.hp:g} / {t.armour:g}",
                         show(win[0]), win[1], show(loss[0]), loss[1]])
        rows.sort(key=lambda v: float(v[5]) if v[5] != "never" else 1e9)
        print(f"\n{'### ' if md else ''}{r['name']}, day {day}\n")
        table(["Enemy", "Most in a crew", "HP / armour", "falls after", "to", "kills the hull alone after", "with"], rows, md)


STEPS = (("mag",), ("gauss", "rail"), ("pulse", "ion"))      # mech guns: each step at most x1.25 over the best of the one before


def last_step(mix):
    """LAST, on the URSA alone: x the strongest other gun she can carry against this mix"""
    ursa = x.by_key(hulls(), "id")["xo_mech_ursa"]
    return per_turn(LAST, *seat(ursa), mix) / max(per_turn(g, *seat(ursa), mix) for g in guns_of(ursa) if g != LAST)


def is_open(row):
    return row["status"].startswith("OPEN")


def open_rows():
    """goals of undecided hulls: shown by `check`, not counted as errors"""
    return [f"{r['id']} ({r['status']}): {max(k for _, _, k, _ in lines):.2f} x a machinegunner, goal {r['gunner_x']}"
            for r, _, _, _, lines in hull_rows() if is_open(r)]


def problems():
    bad = []
    say = lambda ok, text: ok or bad.append(text)  # noqa: E731
    for kind in ("gun", "cannon"):
        for old, new in zip(STEPS, STEPS[1:]):
            for mix, where in ((mix_of(215), "on the mix of day 215"), (((0, 1),), "at armour 0"), (((20, 1),), "at armour 20")):
                top = max(per_turn(f"xo_mech_{kind}_{b}", 85, 60, mix) for b in old)
                ks = {b: per_turn(f"xo_mech_{kind}_{b}", 85, 60, mix) / top for b in new}
                say(max(ks.values()) <= x.FAIR_STEP + x.FAIR_SLACK, f"mech {kind}: {max(ks, key=ks.get)} is {max(ks.values()):.2f} x the step before {where}")
                say(max(ks.values()) >= 1 or where == "at armour 20", f"mech {kind}: no gun of {new} beats the step before {where}")
    if LAST in built():
        for mix, where, low, high in ((((0, 1),), "at armour 0", 1, x.FAIR_STEP), (((20, 1),), "at armour 20", 1, x.FAIR_STEP), (((30, 1),), "at armour 30", 1, x.FAIR_STEP),
                                      (mix_of(300), "on the mix of day 300", 1.10, 1.20), (((40, 1),), "at armour 40", 1.15, 9), (((60, 1),), "at armour 60", 1.15, 9)):
            say(low <= last_step(mix) <= high, f"{LAST}: {last_step(mix):.2f} x the strongest other gun of the URSA {where}, allowed {low:g} to {high:g}")
    for r, day, name, dmg, lines in hull_rows():
        best = max(k for _, _, k, _ in lines)
        if r["gunner_x"] and not is_open(r):
            say(abs(best / float(r["gunner_x"]) - 1) <= 0.10, f"{r['id']}: {best:.2f} x a machinegunner of day {day}, goal {r['gunner_x']}")
        for g, _, _, p in lines:
            say(p >= PRICE_RULE, f"{r['id']} with {g}: damage per dollar only {p:.1f} x below a machinegunner")
        if r["lance_turns"]:
            t = lance(r, None, *(1, 0) if day < 194 else (2, 1))
            low = float(r["lance_turns"])
            say(low <= t < low + 1, f"{r['id']}: falls after {t:.1f} turns under Lances, goal between {low:g} and {low + 1:g}")
    return bad


def main():
    args, md = [a for a in sys.argv[1:] if not a.startswith("--")], "--md" in sys.argv
    cmd = args[0] if args else ""
    if cmd == "guns":
        cmd_guns(md)
    elif cmd == "hulls":
        cmd_hulls(md)
    elif cmd == "lance":
        cmd_lance(md)
    elif cmd == "giants":
        cmd_giants(md)
    elif cmd == "duel":
        cmd_duel(args[1] if len(args) > 1 else "", md)
    elif cmd == "check":
        bad = problems()
        print("\n".join("ERROR " + b for b in bad) or "all rules hold")
        print("\n".join("open  " + o for o in open_rows()))
        sys.exit(1 if bad else 0)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
