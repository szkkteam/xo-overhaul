#!/usr/bin/env python3
"""xo_airsim: a copy of the game's air-combat AUTO-RESOLVE, to test balance/air_*.csv (tools/xo_air.py writes them into the mod).

  python tools/xo_airsim.py calib          vanilla planes against vanilla waves, day by day
  python tools/xo_airsim.py gates          the gates of slice-7-spec.md B (exit 1 when one fails)
  python tools/xo_airsim.py matrix [DAY]   every plane pair against every wave class (win %, share of health lost)
  python tools/xo_airsim.py dominance      is one plane simply better than another?
  python tools/xo_airsim.py wings [all]    classes (or all patched definitions) of air_wings.csv against squads of 3, 4 and 5: win % / health lost %,
                                  the same squad one weapon tier behind, other difficulty levels
  python tools/xo_airsim.py pace           seconds from a plane's first hit to its loss: vanilla's waves against ours
  python tools/xo_airsim.py fight "xo_air_corsair:cannon*2+missile*2,xo_air_lancer" "cruiser,interceptor" 241

Follows AirCombat/ACSimulator.cs, ACDamage.cs (simulation), AirCombatSimulationController.cs and the arc test in
ACAIWeaponBehaviour.cs [V code]: one line, UFOs at 0, interceptors at 12, 0.1 s ticks, interceptors shoot first, ONE weapon
per aircraft and tick in hardpoint order, no misses, an evading target takes damage and armour wear times the weapon's roll
modifier (0 = cannot be targeted), two runs (leader first, escorts first), the WORSE one counts.

LEFT OUT because the auto-resolve itself leaves it out: turning, dodging, projectile flight, missiles being shot down, minimum
range, afterburner. So turn speed, point defence against missiles and mines as an obstacle CANNOT be judged here.
LEFT OUT although it matters: the fight the player flies by hand; difficulty balancing (off in all four vanilla
configurations); damage or missing fuel from an earlier fight; pilots. Fuel use in the fight is 0 in vanilla data.
Assumed [?]: XRange.Random is even over min..max; hardpoints are visited in template order; plating counts as full armour.
"""
import csv, itertools, random, sys
from functools import lru_cache
from pathlib import Path

BALANCE = Path(__file__).resolve().parent.parent / "balance"
import xo_crews  # noqa: E402  (read only: resolves Parent chains)

xo_crews.use("_xo_next")
sys.stdout.reconfigure(encoding="utf-8")
DT, DEPLOY, RUNS = 0.1, 12.0, 40
LAG = 20  # days from the first day of the evidence to the weapon on the wing (research and workshop) [?]
QUIET = 300  # ticks without any damage = nobody can hurt anybody. The game runs on until 20 s of REAL time, then the UFO escapes
PLATE = {1: 6, 2: 12, 3: 18, 4: 24}  # armor_tierN, 3 power each [V]


def table(name):
    with open(BALANCE / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


@lru_cache(None)
def weapons():
    out = {}
    for r in table("air_weapons.csv"):
        n = lambda k: float(r[k] or 0)
        out[r["id"]] = dict(id=r["id"], lo=n("dmg_min"), hi=n("dmg_max"), ad=n("armour_wear"), ap=n("penetration"), rng=n("range"),
                            arc=n("arc"), reload=n("reload"), ammo=int(n("ammo")), shots=int(n("shots")), mode=r["attack_mode"],
                            roll=n("roll_modifier"), power=n("power"), full=r["width"] == "Full", day=n("day"), rear=False, side=False)
    return out


@lru_cache(None)
def planes():
    return {r["id"]: r for r in table("air_aircraft.csv")}


HARD = {"recruit": 0.75, "soldier": 1.0, "veteran": 1.25, "commander": 1.5}  # ac_enemy_weapon_damage: damage and armour wear [V]
OVERRIDE = {}  # id -> changed fields, for tuning


def esc():
    return {r["id"]: r for r in table("air_escorts.csv")} if (BALANCE / "air_escorts.csv").exists() else {}


@lru_cache(None)
def escorts():
    return esc()


@lru_cache(None)
def big_ufos():
    return {r["id"]: float(r["armour"]) for r in table("air_ufos.csv")}


def ufo(name, level="soldier"):
    """A UFO with its armour from ufos.csv, or an escort variant of escorts.csv: same UFO type and body, other health, plating and guns."""
    r = dict(escorts().get(name) or {}, **OVERRIDE.get(name, {}))
    d = dict(vanilla_ufo(r["base"] if r else name))
    d["armour"] = big_ufos().get(name, d["armour"])
    if r:
        d.update(name=name, hp=float(r["hp"]), armour=float(r["armour"]))
        guns = [weapons()[g] for g in r["guns"].split("+")]
        d["guns"] = [dict(g, **{k: float(v) for k, v in OVERRIDE.get(g["id"], {}).items()}) for g in guns]
    m = HARD[level]
    if m != 1:
        d["guns"] = [dict(g, lo=g["lo"] * m, hi=g["hi"] * m, ad=g["ad"] * m) for g in d["guns"]]
    return d


@lru_cache(None)
def vanilla_ufo(name):
    t = xo_crews.template(f"strategy/aircraft/profiles/alien/{name}.json")
    import json, re
    guns = []
    for part in t["InventoryTemplate"]["Value"]["_components"]:
        for s in part.get("ManyLinkTemplates", {}).get("Xenonauts.Common.Components.Item.InventorySlotsLink", []):
            c = {q["$t"]: q for q in s["Value"]["_components"]}
            hit = re.findall(r"aircraft_equipment/(\w+)\.json", json.dumps(c.get("TemplateRelationships", {})))
            if hit and hit[0] in weapons():
                w = c["Rotation"]["$content"][0]  # cos(half the turn of the hardpoint)
                guns.append(dict(weapons()[hit[0]], rear=abs(w) < 0.1, side=0.1 <= abs(w) < 0.9))
    return dict(name=name, hp=t["HitPoints"]["_val"], armour=t["ACArmor"]["_val"], v=t["ACSpeed"]["_val"],
                roll=t["ACManeuverPermitted"]["$content"], guns=guns)


BEHIND = 0  # weapon tiers the squad lags behind its day


def tier(day, kind="cannon"):
    return max(1, -BEHIND + max([int(w[-1]) for w, d in weapons().items() if w.startswith(kind + "_tier") and w[-1].isdigit() and d["day"] + LAG <= day] or [1]))


def load_of(text, day):
    """'cannon*2+missile*2+plate' -> weapon ids of the day's tier; a full id is taken as written."""
    guns, plates = [], 0
    for part in filter(None, text.split("+")):
        name, _, n = part.partition("*")
        n = int(n or 1)
        if name == "plate":
            plates += n
        else:
            guns += [name if name in weapons() else f"{name}_tier{tier(day, name)}"] * n
    return guns, plates


def plate_tier(day):  # abstract_ufo_hull_plating / advanced_alloys / alloys_ultradense: first days of the evidence [V tree]
    return 1 + sum(day >= d + LAG for d in (73, 194, 274))


def plane(spec, day, strict=True):
    name, _, load = spec.partition(":")
    r = planes()[name]
    guns, plates = load_of(load or r["signature_load"], day)
    w = [weapons()[g] for g in guns]
    if strict:
        pair, single, half = (int(r[k]) for k in ("slots_pair", "slots_single", "slots_half"))
        full = sum(x["full"] for x in w)
        on_pairs = min(full, pair) if not single else max(0, full - single)
        room = half + 2 * (pair - on_pairs) + single - (full - on_pairs)
        assert full <= pair + single and len(w) - full <= room, f"{spec}: does not fit the hardpoints"
        power = sum(x["power"] for x in w) + 3 * plates
        assert power <= float(r["power"]), f"{spec}: {power:g} power, has {r['power']}"
        assert plates <= int(r["slots_equipment"]), f"{spec}: too many plates"
        assert sum(x["id"].startswith(("torpedo", "xo_air_singularity")) for x in w) <= int(r["torpedo_max"] or 9), f"{spec}: too many torpedoes"
    return dict(name=name, hp=float(r["hp"]), armour=float(r["armour"]) + plates * PLATE[plate_tier(day)], v=float(r["combat_speed"]),
                roll=r["evasive_roll"] == "yes", guns=w)


class Craft:
    __slots__ = ("d", "hp", "ar", "z", "face", "guns", "on", "fled", "target", "leader")

    def __init__(self, d, z, face, leader):
        self.d, self.hp, self.ar, self.z, self.face, self.leader = d, d["hp"], d["armour"], z, face, leader
        self.guns = [[w, w["ammo"], 0.0] for w in d["guns"]]
        self.on, self.fled, self.target = True, False, None


def hit(w, t, rnd):
    dmg, wear = rnd.uniform(w["lo"], w["hi"]), w["ad"]
    if t.d["roll"]:
        dmg, wear = dmg * w["roll"], wear * w["roll"]
    stop = max(0.0, t.ar - max(0.0, w["ap"]))
    t.ar -= min(t.ar, wear)
    t.hp = max(0.0, t.hp - max(0.0, dmg - stop))


def shoot(a, foes, rnd):
    for g in a.guns:
        w = g[0]
        if g[2] > 1e-6 or g[1] < w["shots"] or w["side"]:  # a hardpoint turned 75 degrees never bears on one line
            continue
        see = []
        for t in foes:
            d = t.z - a.z
            if not t.on or abs(d) > w["rng"] or (t.d["roll"] and w["roll"] == 0):
                continue
            ahead = d * a.face > 0 or d == 0
            if w["arc"] >= 180 or ahead != w["rear"]:
                see.append(t)
        if not see:
            continue
        if w["mode"] == "TargetEnemy":
            see = [t for t in see if t is a.target]
        elif w["mode"] == "TargetOrClosestEnemy":
            see = [a.target] if a.target in see else [min(see, key=lambda t: abs(t.z - a.z))]
        elif w["mode"] == "RandomEnemy":
            see = [rnd.choice(see)]
        if not see:
            continue
        for t in see:
            g[2] = w["reload"]
            i = 0
            while i < min(w["shots"], g[1]):
                g[1] -= 1
                hit(w, t, rnd)
                i += 1
        return  # one weapon per aircraft and tick


def simulate(ours, theirs, mode, rnd, watch=None, clock=None):
    us = [Craft(d, DEPLOY, -1, i == 0) for i, d in enumerate(ours)]
    them = [Craft(d, 0.0, 1, i == 0) for i, d in enumerate(theirs)]
    met, last, quiet, tick = False, None, 0, -1
    while quiet < QUIET:
        tick += 1
        if clock:
            clock(tick)
        for u in them:
            if u.on:
                near = [i for i in us if i.on]
                u.target = min(near, key=lambda i: abs(i.z - u.z)) if near else None
        for i in us:
            if i.on and (i.target is None or not i.target.on):
                live = [u for u in them if u.on]
                first = [u for u in live if u.leader == (mode == "leader")]
                i.target = (first or live or [None])[0]
        for i in us:
            if i.on and not any(g[1] >= g[0]["shots"] for g in i.guns):
                i.on, i.fled = False, True
        cu = sum(i.z for i in us if i.on) / len(us)  # lost craft still count in the divisor: the centre drifts to 0
        ct = sum(u.z for u in them if u.on) / len(them)
        for side, centre in ((them, cu), (us, ct)):
            for a in side:
                if a.on:
                    step = a.face * a.d["v"] * DT
                    a.z += step if abs(a.z + step - centre) <= abs(a.z - centre) else -step
        for a in us + them:
            for g in a.guns:
                g[2] = max(0.0, g[2] - DT)
        for a in us:
            if a.on:
                shoot(a, them, rnd)
        for a in them:
            if a.on:
                shoot(a, us, rnd)
        for a in us + them:
            if a.on and a.hp <= 0:
                a.on = False
        now = sum(a.hp + a.ar for a in us + them)
        quiet, last = quiet + 1 if now == last else 0, now
        if watch is not None and not met and (not any(i.on for i in us) or min(i.z for i in us if i.on) <= max([u.z for u in them if u.on] or [99])):
            met = True  # the lines cross: end of the first pass
            watch.append(([i.hp for i in us], [u.hp for u in them]))
        if not any(u.on for u in them):
            return "win", tick * DT, us, them
        if not any(i.on for i in us):
            return ("win" if not them[0].on else "loss"), tick * DT, us, them
    return "escape", tick * DT, us, them


def resolve(ours, theirs, rnd):
    """Both target modes; the comparer takes the losing run if there is one, else the run with the smaller health loss."""
    runs = [simulate(ours, theirs, m, rnd) for m in ("leader", "escorts")]
    loss = lambda r: sum(i.d["hp"] + i.d["armour"] - i.hp - i.ar for i in r[2])
    return min(runs, key=lambda r: (r[0] == "win", loss(r)))


def rate(squad, wave, day, runs=RUNS, seed=7, level="soldier"):
    rnd = random.Random(seed)
    ours, theirs = [plane(s, day) for s in squad], [ufo(u, level) for u in wave]
    win = lost = dead = esc = secs = 0
    for _ in range(runs):
        r = resolve(ours, theirs, rnd)
        win += r[0] == "win"
        esc += r[0] == "escape"
        dead += sum(i.hp <= 0 for i in r[2])
        lost += sum(1 - i.hp / i.d["hp"] for i in r[2]) / len(ours)
        secs += r[1]
    return dict(win=100 * win / runs, esc=100 * esc / runs, lost=100 * lost / runs, dead=dead / runs, secs=secs / runs)


def first_pass(squad, wave, day, runs=RUNS):
    rnd, ours, theirs, out = random.Random(7), [plane(s, day) for s in squad], [ufo(u) for u in wave], []
    for _ in range(runs):
        simulate(ours, theirs, "escorts", rnd, out)
    kills = sum(h <= 0 for o in out for h in o[1]) / len(out)
    alive = sum(h > 0 for o in out for h in o[0]) / len(out)
    return kills, alive, sum(sum(o[0]) for o in out) / len(out), sum(o[1][0] for o in out) / len(out)


def show(r):
    return f"win {r['win']:3.0f} %  lost {r['dead']:.1f} planes, {r['lost']:3.0f} % health, {r['secs']:4.1f} s" + (f"  stalemate {r['esc']:.0f} %" if r["esc"] else "")


def loads(name, day, extra=()):
    """Every legal load of a plane on a day (day's tier), full racks only."""
    r = planes()[name]
    if not int(r["slots_pair"]) + int(r["slots_single"]) + int(r["slots_half"]):
        return []
    names = ["cannon", "missile", "torpedo"] + [w for w in ("weapon_lance_1", "weapon_lance_2", "weapon_lance_3", "xo_air_salvo", "xo_air_focus", "xo_air_pointdefence", "xo_air_mines") if weapons()[w]["day"] + LAG <= day]
    out = []
    for n in range(1, 7):
        for combo in itertools.combinations_with_replacement(names, n):
            for p in range(int(r["slots_equipment"]) + 1):
                s = f"{name}:" + "+".join(list(combo) + ["plate"] * p)
                try:
                    plane(s, day)
                    out.append(s)
                except AssertionError:
                    pass
    # only loads that cannot take one more item
    key = lambda s: sorted(s.split(":")[1].split("+"))
    have = {tuple(key(s)) for s in out}
    more = names + ["plate"]
    return [s for s in out if not any(tuple(sorted(key(s) + [m])) in have for m in more)]


CALIB = [(45, "interceptor_tier1", 1, ["scout"]), (45, "interceptor_tier1", 2, ["scout"]), (73, "interceptor_tier1", 1, ["destroyer"]),
         (73, "interceptor_tier1", 2, ["destroyer"]), (92, "interceptor_tier1", 2, ["fighter"]), (111, "interceptor_tier1", 2, ["fighter", "fighter", "fighter"]),
         (111, "interceptor_tier2", 1, ["destroyer"]), (111, "interceptor_tier2", 2, ["destroyer", "fighter"]), (145, "interceptor_tier2", 2, ["observer", "fighter"]),
         (145, "interceptor_tier2", 2, ["fighter", "fighter", "fighter"]), (170, "interceptor_tier2", 2, ["bomber", "defender"]),
         (194, "interceptor_tier2", 3, ["abductor", "defender", "defender"]), (207, "interceptor_tier2", 3, ["interceptor", "interceptor"]),
         (241, "interceptor_tier2", 2, ["cruiser"]), (241, "interceptor_tier3", 2, ["cruiser"]), (241, "interceptor_tier3", 3, ["cruiser", "interceptor", "interceptor"]),
         (274, "interceptor_tier3", 3, ["harvester", "interceptor", "interceptor"]), (300, "interceptor_tier3", 3, ["battleship", "interceptor", "interceptor"])]


def calib():
    for day, p, n, wave in CALIB:
        best = {}
        for s in loads(p, day):
            r = rate([s] * n, wave, day, 5)
            best[s] = r
        a = sorted(best, key=lambda s: (-best[s]["win"], best[s]["lost"]))
        name = planes()[p]["name"]
        print(f"day {day:3} {n} {name:8} vs {'+'.join(wave):36} standard: {show(rate([p] * n, wave, day))}")
        print(f"{'':12}{sum(best[s]['win'] >= 50 for s in a):3} of {len(a):3} loads win; best {a[0].split(':')[1]:28} {show(best[a[0]])}")


COR, CON, LAN, MER, Z1, AW = (f"xo_air_{x}" for x in ("corsair", "contrail", "lancer", "merlin", "z1", "awacs"))
BEAT, LOSE = 90, 10  # percent of wins that count as "beats" and "loses to"
MINES = 15  # points more wins that mines may give to the best load


def gates():
    bad = 0

    def line(what, ok, text):
        nonlocal bad
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {what:58} {text}")

    cruiser = ["cruiser", "xo_interceptor_3", "xo_defender_3"]
    for what, squad, wave, day, test in (
            ("Lancer pair loses to two Fighters", [LAN] * 2, ["xo_fighter_2"] * 2, 190, "lose"),
            ("Lancer pair beats a lone Destroyer", [LAN] * 2, ["destroyer"], 190, "beat"),
            ("Lancer pair beats a lone Cruiser", [LAN] * 2, ["cruiser"], 241, "beat"),
            ("Corsair pair beats two Fighters", [COR] * 2, ["xo_fighter_2"] * 2, 150, "beat"),
            ("Corsair pair loses to Harvester + 2 Interceptors", [COR] * 2, ["harvester"] + ["xo_interceptor_3"] * 2, 241, "lose"),
            ("Corsair pair loses 30 % health to an escorted Cruiser", [COR] * 2, cruiser, 241, "hurt"),
            ("2 Corsairs + 1 Lancer beat an escorted Cruiser", [COR, COR, LAN], cruiser, 241, "beat"),
            ("2 Corsairs + 1 Merlin beat an escorted Cruiser", [COR, COR, MER], cruiser, 257, "beat"),
            ("3 Corsairs lose to an escorted Cruiser", [COR] * 3, cruiser, 257, "lose"),
            ("3 Geminis beat an escorted Harvester", ["interceptor_tier3"] * 3, ["harvester"] + ["xo_interceptor_4"] * 2, 334, "beat")):
        r = rate(squad, wave, day)
        line(what, {"beat": r["win"] >= BEAT, "lose": r["win"] <= LOSE, "hurt": r["lost"] >= 30}[test], show(r))
    hp = [ufo("cruiser")["hp"]]
    k = first_pass([LAN + ":torpedo*2"], ["cruiser"], 241)
    line("two torpedoes take a third of a Cruiser", 0.28 <= 1 - k[3] / hp[0] <= 0.45, f"{100 * (1 - k[3] / hp[0]):.0f} %")
    hv = ufo("harvester")["hp"]
    for day in (241, 300):
        k = first_pass([MER + ":torpedo*4"], ["harvester"], day)
        line(f"one Merlin sortie cripples a Harvester (day {day})", 1 - k[3] / hv >= 0.5, f"{100 * (1 - k[3] / hv):.0f} % of its health")
    per = {}
    for p in (p for p, r in planes().items() if r["price"] and p not in (AW, LAN, MER)):
        r = rate([p] * 3, ["xo_interceptor_4"] * 3, 304, 20)
        if r["win"] >= BEAT:
            per[p] = 3 * float(planes()[p]["price"]) / 1e6 * r["lost"] / 100
    line("Contrail: cheapest win of 3 against 3 Interceptors", min(per, key=per.get) == CON, "$M of plane lost: " + ", ".join(f"{planes()[p]['name']} {v:.1f}" for p, v in sorted(per.items(), key=lambda x: x[1])) + "; the others lose the fight")
    T = lambda p, load: load / float(planes()[p]["price"]) * 1e6
    line("torpedoes per $M: Lancer > Angel H4, Phantom H4; Merlin > Gemini", T(LAN, 4) > max(T("xo_interceptor_tier1_hp4", 2), T("xo_interceptor_tier2_hp4", 4)) and T(MER, 6) > T("xo_interceptor_tier3_hp4", 4),
         f"Lancer {T(LAN, 4):.1f}, Merlin {T(MER, 6):.1f}, Phantom H4 {T('xo_interceptor_tier2_hp4', 4):.1f}, Gemini H4 {T('xo_interceptor_tier3_hp4', 4):.1f}, Angel H4 {T('xo_interceptor_tier1_hp4', 2):.1f} (two at most)")
    P = lambda i, k: float(planes()[i][k])
    turns = [float(r["turn"]) for r in planes().values()]
    line("turn: Corsair > Fighter 60, Contrail > Interceptor 100", P(COR, "turn") > 60 and P(CON, "turn") > 100, "not visible in the auto-resolve")
    line("Merlin has the slowest turn", P(MER, "turn") == min(turns), f"{min(turns):g}")
    line("Z-1 outruns every UFO on the map, half a Phantom's health", P(Z1, "map_speed") > 300 and P(Z1, "hp") <= 75, "fastest UFO: Interceptor 300")
    for day, p, _, cls in PACE:
        t = life([p] * 5, [cls] + late_wing(day, cls), day)[0]
        line(f"day {day}: five {planes()[p]['name']}s live {LIVE:g} s against a {cls}'s wing", t is None or t >= LIVE, "none lost" if t is None else f"{t:.1f} s after the first hit")
    for day, wave, n, r in against_ours((3, 4, 5)):
        hard = n == 3 and wave[0] == "battleship"       # the one wing three planes may lose to (coordinator)
        need = 50 if hard else BEAT
        if r["win"] < need or (n == 3 and day in KEY and wave[0] in KEY[day]):
            line(f"day {day}: {n} {r['plane']}s against {wave[0].replace('xo_', '')} + {len(wave) - 1}", r["win"] >= need, show(r) + (" (may be lost)" if hard else ""))
    r = rate(["interceptor_tier1"] * 3, ["xo_fighter_2"] * 3, 137, 20)
    line("day 137: 3 Angels beat three Fighters", r["win"] >= BEAT, show(r))
    mines(line)
    worst = min(((life(["interceptor_tier2" if d < 214 else "interceptor_tier3"] * 5, w, d, 15)[0] or 99, d, w) for d, w in every_wave()))
    line(f"every wing and hunter group: {LIVE:g} s as well", worst[0] >= LIVE, f"shortest {worst[0]:.1f} s, day {worst[1]}, {'+'.join(worst[2])}")
    return bad


def best_load(p, n, wave, day, mines):
    """(result, load) of the best load for n planes of one type, with or without mines: one run for every load, RUNS for the four best."""
    score = lambda s, runs: (lambda r: (r["win"], -r["lost"]))(rate([s] * n, wave, day, runs))
    few = sorted((s for s in loads(p, day) if ("xo_air_mines" in s) == mines), key=lambda s: score(s, 1), reverse=True)[:4]
    top = max(few, key=lambda s: score(s, RUNS))
    return rate([top] * n, wave, day), top.split(":")[1]


def mines(line):
    """Mines hit the leader while the squad is told to attack its escort. They must not win by themselves what the planes cannot win."""
    wing = {r["leader"]: [r["leader"], *r["wing_b"].split("+")] for r in table("air_wings.csv") if r["kind"] == "class" and r["wing_b"]}
    for p, n, wave, day in ((COR, 2, ["cruiser", "xo_interceptor_3", "xo_defender_3"], 241), (COR, 2, ["harvester"] + ["xo_interceptor_3"] * 2, 241),
                            (LAN, 4, wing["abductor"], 241), (LAN, 4, wing["cruiser"], 241), (MER, 4, wing["harvester"], 304)):
        (a, _), (b, load) = (best_load(p, n, wave, day, m) for m in (False, True))
        line(f"mines: {n} {planes()[p]['name']}s against {wave[0]} + {len(wave) - 1}, day {day}", b["win"] <= a["win"] + MINES, f"best load wins {a['win']:.0f} % without, {b['win']:.0f} % with ({load})")
    rack = {}
    for w in ("xo_air_mines", "missile_tier2"):
        gun, t = dict(weapons()[w], roll=1.0), Craft(ufo("xo_fighter_2"), 0, 1, False)
        for _ in range(gun["ammo"]):
            hit(dict(gun, lo=(gun["lo"] + gun["hi"]) / 2, hi=(gun["lo"] + gun["hi"]) / 2), t, random.Random(7))
        rack[w] = t.d["hp"] - t.hp
    line("mines: a rack hurts a Fighter more than the missiles of its day", rack["xo_air_mines"] > rack["missile_tier2"], f"{rack['xo_air_mines']:.0f} against {rack['missile_tier2']:.0f}, if all hit")


WAVES = ["xo_fighter_2,xo_fighter_2", "destroyer", "bomber", "abductor", "xo_interceptor_3,xo_interceptor_3",
         "cruiser", "cruiser,xo_interceptor_3,xo_defender_3", "harvester", "harvester,xo_interceptor_4,xo_interceptor_4"]


def matrix(day):
    ps = [p for p, r in planes().items() if int(r["day"]) <= day and p not in (AW, "interceptor_tier0")]
    print(f"day {day}, pairs with their signature load: win % / health lost %")
    print(f"{'':12}" + "".join(f"{w.replace('xo_', '').replace('interceptor', 'int').replace('fighter', 'ftr').replace('defender', 'def'):>22.21}" for w in WAVES))
    for p in ps:
        res = [rate([p] * 2, w.split(","), day, 15) for w in WAVES]
        print(f"{planes()[p]['name']:12}" + "".join(f"{r['win']:15.0f} /{r['lost']:4.0f} " for r in res))


STATS = ("hp", "armour", "combat_speed", "turn", "map_speed", "power", "slots_equipment", "radar")


def dominance():
    """A is simply better than B: no later, no dearer, no worse in any figure."""
    bad = 0
    ps = [r for r in planes().values() if r["status"] != "alternative"]
    slots = lambda r: 2 * int(r["slots_pair"]) + int(r["slots_single"]) + int(r["slots_half"])  # most half-width weapons
    full = lambda r: int(r["slots_pair"]) + int(r["slots_single"])
    for a, b in itertools.permutations(ps, 2):
        if "start" in (a["line"], b["line"]) or int(a["day"]) > int(b["day"]) or int(a["price"]) > int(b["price"]):
            continue
        worse = [k for k in STATS if float(a[k]) < float(b[k])]
        worse += ["map_fuel_use"] if float(a["map_fuel_use"]) > float(b["map_fuel_use"]) else []
        worse += ["expense"] if int(a["expense"]) > int(b["expense"]) else []
        worse += ["hardpoints"] if slots(a) < slots(b) or full(a) < full(b) else []
        worse += ["evasive_roll"] if a["evasive_roll"] < b["evasive_roll"] else []
        if not worse:
            bad += 1
        if "slice 7" in (a["status"], b["status"]) and len(worse) <= 3:
            print(f"{'FAIL' if not worse else 'thin'} {a['name']:10} is no later and no dearer than {b['name']:10}; worse only in: {', '.join(worse) or 'NOTHING'}")
    return bad


def squads(day, n, lead="cruiser"):
    """The vanilla squad of the day and the new mix: torpedo planes only against big UFOs."""
    old = max((p for p in planes() if planes()[p]["status"] == "vanilla" and int(planes()[p]["day"]) + LAG <= day), key=lambda p: int(planes()[p]["day"]))
    gun, tor = CON if day >= 294 else COR, (MER if day >= 257 else LAN) if day >= 190 and lead in ("bomber", "abductor", "cruiser", "harvester", "battleship") else CON if day >= 294 else COR
    return ([old] * n, ([gun, gun, tor] + ([gun, tor] if n == 5 else [gun] if n == 4 else [])) if day >= 150 else [old] * n)


def wings(every=False):
    """Win %, health lost, planes shot down; the same squad one weapon tier behind; the other difficulty levels."""
    global BEHIND
    bad = 0
    for r in table("air_wings.csv"):
        day = int(r["day"] or 0)
        if r["kind"] != ("definition" if every else "class") or (every and (day < 137 or r["action"] == "none" or "|" in r["wing_b"])):
            continue
        for opt, n in (("wing_b", 3), ("wing_b", 4), ("wing_b", 5)):
            lead = r["leader_new"] or r["leader"]
            wave = [lead] + r[opt].split("+")
            for squad in squads(day, n, r["leader"]):
                now = rate(squad, wave, day, 15)
                ok = now["win"] >= BEAT and (n < 5 or now["lost"] <= 40)
                bad += not ok
                BEHIND = 1
                old = rate(squad, wave, day, 9)
                BEHIND = 0
                more = "" if every else "  | " + ", ".join(f"{l[:3]} {x['win']:.0f}/{x['lost']:.0f}" for l in ("recruit", "veteran", "commander") for x in [rate(squad, wave, day, 9, level=l)])
                name = (r["definition"].split("^")[-1] if every else lead)[:28]
                print(f"{'ok ' if ok else '   '} {name:12} {day} {n}v{len(wave)} {planes()[squad[0]]['name'][:7]:7} win {now['win']:3.0f} lost {now['lost']:3.0f} % ({now['dead']:.1f} down) | tier behind {old['win']:3.0f}/{old['lost']:3.0f}{more}")
    return bad


PACE = (    # day, plane of that day, vanilla's largest wave, UFO class of air_wings.csv
    (150, "interceptor_tier2", ["destroyer", "fighter", "fighter"], "destroyer"),
    (222, "interceptor_tier3", ["bomber", "fighter", "fighter"], "bomber"),
    (274, "interceptor_tier3", ["cruiser", "fighter", "fighter"], "cruiser"),
    (304, "interceptor_tier3", ["cruiser", "interceptor", "interceptor"], "cruiser"),
    (334, "interceptor_tier3", ["harvester", "defender", "defender"], "harvester"),
    (349, "interceptor_tier3", ["battleship", "interceptor", "interceptor"], "battleship"),
)


LIVE = 4.0      # seconds a plane that flies straight must have left after its first hit (coordinator's rule; vanilla's live test: 2.3 to 3.9)


def life(squad, wave, day, runs=30):
    """(middle time from a plane's first hit to its loss or None, planes lost, length of the fight) when nobody rolls or turns away.
    Checked against the live test of 2026-12-22 with vanilla's numbers: 2.9 s here, 2.3 to 3.9 s in the game."""
    global hit
    plain, clock = hit, {}

    def noted(w, t, rnd):
        plain(w, t, rnd)
        clock.setdefault(id(t), [t, clock["tick"], None])
        if t.hp <= 0 and clock[id(t)][2] is None:
            clock[id(t)][2] = clock["tick"]

    ours, theirs = [dict(plane(s, day), roll=False) for s in squad], [ufo(u) for u in wave]
    lives, secs, rnd = [], 0, random.Random(7)
    hit = noted
    try:
        for _ in range(runs):
            clock.clear()
            r = simulate(ours, theirs, "leader", rnd, None, lambda n: clock.__setitem__("tick", n))
            mine = {id(c) for c in r[2]}
            lives += [(v[2] - v[1]) * DT for k, v in clock.items() if k in mine and v[2] is not None]
            secs += r[1]
    finally:
        hit = plain
    lives.sort()
    return (lives[len(lives) // 2] if lives else None), len(lives) / runs, secs / runs


def every_wave():
    """(day, wave) of every mission the tables change or add, each once"""
    seen = {}
    for r in table("air_wings.csv"):
        if r["kind"] != "class" and r["action"].startswith(("patch", "new")):
            for wing in r["wing_b"].split("|"):
                seen.setdefault(tuple([r["leader_new"] or r["leader"]] + wing.split("+")), int(r["day"] or 334))
    return [(d, list(w)) for w, d in seen.items()]


KEY = {137: ("xo_fighter_2",), 145: ("destroyer",), 150: ("xo_fighter_2",), 241: ("cruiser", "abductor", "xo_interceptor_3"), 257: ("cruiser",), 304: ("cruiser", "bomber"),
       320: ("battleship",), 334: ("harvester",)}      # lines printed even when they pass; every other mission is tested too and printed when it fails


def against_ours(counts):
    """vanilla's plane of the day with its usual load, in every number, against every wing we SHIP (wing_b). Pairing three planes only with
    the small wings (wing_a, which no player meets) once hid that they lost to every Destroyer from day 145 to 213."""
    for d, w in sorted(every_wave()):
        p = "interceptor_tier2" if d < 214 else "interceptor_tier3"
        for n in counts:
            yield d, w, n, dict(rate([p] * n, w, d, 20), plane=planes()[p]["name"])


def late_wing(day, cls):
    """our largest wing of that class on that day: the class row, for the later Cruisers their own mission"""
    if day >= 304 and cls == "cruiser":
        return next(r for r in table("air_wings.csv") if r["definition"] == "ufo/ufo^ground_attack_cruiser_escorts")["wing_b"].split("+")
    return next(r for r in table("air_wings.csv") if r["kind"] == "class" and r["leader"] == cls)["wing_b"].split("+")


def pace():
    """`same guns` = our wing with vanilla's escorts, so what is left is the number of aircraft."""
    steps = escorts()
    tell = lambda x: f"{'none lost' if x[0] is None else f'{x[0]:4.1f} s'} ({x[1]:.1f} down, fight {x[2]:4.1f} s)"  # noqa: E731
    for day, p, old, cls in PACE:
        now = late_wing(day, cls)
        for n, wave, what in ((3, old, "vanilla 3 against 3"), (3, [cls] + [steps[e]["base"] for e in now], "same guns, our numbers"), (3, [cls] + now, "ours"), (5, [cls] + now, "ours, five of us")):
            health = f", auto-resolve costs {rate([p] * n, wave, day, 15)['lost']:.0f} % health" if n == 5 else ""
            print(f"day {day} {n} {planes()[p]['name']:8} vs {cls:10} {what:24} {tell(life([p] * n, wave, day))}{health}")


if __name__ == "__main__":
    cmd, rest = (sys.argv[1] if len(sys.argv) > 1 else "gates"), sys.argv[2:]
    if cmd == "calib":
        calib()
    elif cmd == "gates":
        sys.exit(1 if gates() else 0)
    elif cmd == "matrix":
        matrix(int(rest[0]) if rest else 241)
    elif cmd == "dominance":
        sys.exit(1 if dominance() else 0)
    elif cmd == "wings":
        print(wings(rest[:1] == ["all"]), "rows lost, or won by five at more than 40 % health")
    elif cmd == "pace":
        pace()
    elif cmd == "fight":  # squad, wave, day
        print(show(rate(rest[0].split(","), rest[1].split(","), int(rest[2]) if len(rest) > 2 else 241)))
    else:
        sys.exit(__doc__)
