"""xo_money: what a campaign can afford. The income model of docs/design/slice-6-handoff/scout-income.md as a script (Normal = Soldier).

  python tools/xo_money.py table          income, running costs and purchases of the three players at the eight checkpoints
  python tools/xo_money.py buys           what each of them buys at which checkpoint
  python tools/xo_money.py lean           the weak and the average player's money when they skip every step but that day's
  python tools/xo_money.py scout          our income and running costs beside the scout's table (exit 1 when one lies outside +-20 %)
  python tools/xo_money.py gate           spec 9 E gate 7, and its fixtures that must fail (exit 1)

Three players, slice-9-spec.md E and amendment 14: `strong` = high column, the day's best kit, wing of five, four machines; `mid`, the average
one, = mid column, the day's best kit, four vanilla planes, two machines; `weak` = low column, one tier behind, three vanilla planes, one machine.
All fill every seat and buy their kit only at a checkpoint, for all seats at once. The gate judges mid and strong; weak is only shown.

Read from data: start money, funding with what phase 2b adds on day 89 (the scout did not know of it, so `scout` leaves it out), sale value of every alien of a crew (corpse and gun), wages, prices of guns, suits, planes, hulls.
Assumed (the scout's guesses, ASSUMED below): panic, supporters, missions flown, UFOs shot down, how much of it all is sold, staff, bases.
They decide the result, so read it as +-50 %, not as a forecast. Old kit is sold when better kit replaces it. Left out: Operation Points, training, modules.
"""
import csv
import datetime
import functools
import json
import math
import re
import sys
from pathlib import Path
from statistics import mean

import xo_crews as c
import xo_gen as x
import xo_ladder
import xo_strike

c.use("_xo_next")
sys.stdout.reconfigure(encoding="utf-8")
CHECKPOINTS = (30, 73, 130, 194, 241, 274, 300, 320)       # 320 = the last mission can start
LAST_DAY, NAMES = 320, {320: "endgame"}
MARKS = (0, 90, 150, 240, 300, 360)     # the assumptions stand at these days, straight lines between them
SCOUT = {   # scout-income.md, $M so far on days 90, 150, 240, 300: low, mid, high
    "income": ((10, 16, 26, 37), (13, 22, 41, 64), (16, 30, 58, 93)), "running": ((3.4, 6.4, 13, 17), (4.2, 8, 16, 22), (4.8, 9.2, 18, 25))}
ASSUMED = {     # low, mid, high; lists follow MARKS and are totals so far unless said otherwise
    "panic": (65, 50, 35),
    "supporters": ((0, 0, 0, 0, 0, 0), (0, .9, 2.6, 6.5, 9.6, 12.8), (0, 2.1, 5.1, 11.5, 16.1, 20.7)),      # $M: funding council, delegations
    "missions": ((0, 8, 13, 22, 29, 36), (0, 10, 17, 28, 38, 48), (0, 13, 22, 38, 52, 66)),
    "sold": (0.43, 0.57, 0.67),         # share of the full price of corpses and guns: prices fall with every sale, some is kept for research
    "ships": (0, 1.03, 2.79, 7.38, 16.94, 26.5),       # $M at full price in the UFOs shot down
    "ships_sold": (0.28, 0.55, 0.94),
    "bounty": ((0, 0, .2, .6, 1.3, 2.0), (0, 0, .25, 1.1, 2.6, 4.1), (0, 0, .5, 2, 4, 6)),
    "other": (0, .2, .4, .5, .6, .7),
    "staff": (20, 20, 27, 36, 44, 46),  # scientists and engineers on that day, mid
    "staff_share": (0.80, 1.0, 1.15),   # low = the lab at 80 %
    "buildings": (.35, .45, .55, .80, .95, 1.0),       # $M a month on that day, mid
    "bases": (0, .8, 2.0, 4.5, 6.0, 7.0),              # $M so far for bases, labs, workshops, radars, mid
    "bases_share": (0.60, 1.0, 1.30),
    "roster": 1.4,                      # soldiers on the payroll per seat
    "dead": (2.0, 1.5, 1.0),            # soldiers lost per mission
    "kit_lost": 0.25,                   # seats of kit that go with each of them
    "swap": 1.10,                       # a gun is changed for a newer one only when that does this much more damage per turn
    "markers": (1, 1, 2),               # artillery markers per mission from their first day on
}
COLUMN = {"weak": 0, "mid": 1, "strong": 2}
SHIPS = {130: (500_000, "aircraft_dropship_tier2"), 215: (1_000_000, "aircraft_dropship_tier3")}  # second and third dropship (scout-income.md)
# SUITS of xo_crews by id: (armour.csv id or droid, share). Checked against its numbers in `suit_kit`.
KITS = (("tactical", 1), ("warden", 2)), (("warden", 1), ("guardian", 2)), (("guardian_v2", 3), ("xo_direwolf", 2), ("colossus", 1)), \
       (("xo_alphawolf", 4), ("xo_ripper", 1), ("colossus_v2", 1)), \
       (("xo_sentinel", 6), ("exosuit", 6), ("xo_warder", 6), ("xo_devastator", 4), ("droid", 2)), \
       (("xo_warder", 9), ("xo_paragon", 9), ("xo_devastator", 4), ("droid", 2))
BETTER = {"guardian_v2": ("guardian", 250_000, "item/alloys:25;item/alenium:50"), "colossus_v2": ("colossus", 500_000, "item/alloys:100")}   # one project upgrades every suit in the stores
SHIPPED = x.BALANCE / "prices.csv"
NEW = {}                                # id -> (cash, sale price, items): prices to try out, see use_prices
MORE = 0.0                              # $ of extra funding a month from phase 3 (day 180) on, to try out; the shipped number is FUNDING in xo_prices.py
RICH = 1.0                              # x all income but the start money, to see how much hangs on the guesses
CORE = "item/alien_singularity_core"
PHASE5 = 288                            # day the UOO bridge is won, which starts phase 5: our lab model needs 280 to 290 for plot_uoo_3 [?]
WAVE = 12                               # days between two waves of the endless war (vanilla: 10 to 14)
URSA = "xo_mech_ursa"
DROID = 240_000                         # Combat Droid MK3
OLD_PLANE = {"interceptor_tier1": 500_000, "interceptor_tier2": 750_000, "interceptor_tier3": 1_200_000}
MACHINES = {    # from day: hulls in the squad (spec 9 E: strong 4 from day 150, weak 1 from day 194; later ones as in xo_crews.HULLS)
    "strong": ((150, ("xo_tank_scimitar",) * 2 + ("xo_mech_spiritwolf",) * 2), (241, ("xo_tank_siege",) * 2 + ("xo_mech_timberwolf",) * 2),
               (320, ("xo_tank_siege",) * 2 + ("xo_mech_ursa",) * 2)),
    "mid": ((150, ("xo_tank_scimitar", "xo_mech_spiritwolf")), (241, ("xo_tank_siege", "xo_mech_timberwolf")), (320, ("xo_tank_siege", "xo_mech_ursa"))),
    "weak": ((194, ("xo_tank_scimitar",)),)}


# ---------------------------------------------------------------- small helpers
def paid():
    """$ of extra funding a month that the mod pays (the patch that xo_prices.py makes from FUNDING)"""
    path = c.MOD / "template/strategy/projects/phases/phase3.patch"
    text = path.read_text(encoding="utf-8-sig") if path.exists() else ""
    return sum(float(v) * 6 for v in re.findall(r'Components\.FlatRelationsFunding",[^}]*?"Value": ([\d.]+)', text))


def use_prices(table=None, rich=1.0, more=None):
    """Reckon with the rows of a price table (id, new_cash, new_sell, new_items; a path or a list), `rich` x the income and `more` $ of extra
    funding a month from day 180 on; without arguments back to the shipped ones"""
    global RICH, MORE
    if table is None and SHIPPED.exists():      # `xo_prices.py apply` has run: these are the prices in the mod
        table = SHIPPED
    if isinstance(table, (str, Path)):
        with open(table, encoding="utf-8", newline="") as f:
            table = list(csv.DictReader(f))
    NEW.clear()
    NEW.update({r["id"]: (float(r["new_cash"]), float(r["new_sell"]), r["new_items"]) for r in table or ()})
    RICH, MORE = rich, paid() if more is None else more
    for f in (gun_price, buys, account, whole_list, running):      # all that depends on prices or income
        f.cache_clear()


def between(row, day):
    """value of a list of ASSUMED on a day"""
    for (a, u), (b, v) in zip(zip(MARKS, row), zip(MARKS[1:], row[1:])):
        if day <= b:
            return u + (v - u) * (day - a) / (b - a)
    return row[-1]


def of(name, who):
    row = ASSUMED[name]
    return row[COLUMN[who]]


def sums(ref, kinds):
    """every number of these component types below a json node"""
    out = []

    def walk(o):
        if isinstance(o, dict):
            if o.get("$t") in kinds and "_val" in o:
                out.append((o["$t"], o["_val"]))
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(ref)
    return out


def price_of_items(items, who):
    """What the material of a build would have brought in the shop, at the share of the full price this player gets"""
    out = 0.0
    for i, n in (p.rsplit(":", 1) for p in items.split(";") if p):
        out += int(n) * sell(i)
    return out * of("sold", who)


@functools.lru_cache(None)
def sell(item):
    try:
        return float(c.template(f"strategy/{item}.json").get("SellPrice", {}).get("$content", 0))
    except StopIteration:
        return 0.0


# ---------------------------------------------------------------- income
@functools.lru_cache(None)
def funding():
    """(start money, flat funding, funding per point of calm) on Soldier"""
    config = (c.VANILLA / "template/common/difficulty/config/soldier.json").read_text(encoding="utf-8-sig")
    level = lambda k: float(re.search(rf'setting/{k}\.json","Value":\{{"\$content":([\d.]+)', config).group(1))  # noqa: E731
    start = next(v for t, v in sums(c.load(c.VANILLA / "template/common/difficulty/setting/starting_funds.json"), {"Cash"}))
    regions = [s for f in sorted((c.VANILLA / "template/strategy/geo_region").glob("*.json")) for s in sums(c.load(f), {"FlatRelationsFunding", "VariableRelationsFunding"})]
    total = lambda k: sum(v for t, v in regions if t == k)  # noqa: E731
    return start * level("starting_funds"), total("FlatRelationsFunding") * level("regional_relations_funding"), total("VariableRelationsFunding")


START = datetime.date(2020, 1, 1)       # day 0: phase 4 starts on 2020-09-07 = day 250


@functools.lru_cache(None)
def council():
    """(day, flat funding, funding per point of calm) that vanilla's phase 2b adds for everybody, by date and without any research"""
    text = (c.VANILLA / "template/strategy/projects/phases/phase2b.json").read_text(encoding="utf-8-sig")
    regions = len(re.search(r'"Targets":\[([^\]]*)\]', text).group(1).split(","))
    add = lambda k: regions * float(re.search(rf'Components\.{k}","OperationType":"Additive"[^}}]*?"Value":([\d.]+)', text).group(1))  # noqa: E731
    day = (datetime.date.fromisoformat(re.search(r'"Min":"(\d{4}-\d\d-\d\d)', text).group(1)) - START).days
    return day, add("FlatRelationsFunding"), add("VariableRelationsFunding")


def payments(day, since=180):
    """months paid out between two days: the funding comes on the first of each month"""
    dates = (START + datetime.timedelta(d) for d in range(since + 1, day + 1))
    return sum(d.day == 1 for d in dates)


@functools.lru_cache(None)
def loot(rel):
    """Sale value of what the RecoveredItems of a gun or a corpse give"""
    out = 0.0
    try:
        found = c.template(rel).get("RecoveredItems", {}).get("$content") or []
    except StopIteration:
        return out
    for e in found:
        for chance, i in e["Elements"]:
            v = i["Value"]
            n = next((q["_val"] for q in v.get("_components", []) if q["$t"] == "Quantity"), 1)
            out += chance * n * sell(v["Parent"]["$content"].split("-::-")[1].removesuffix(".json"))
    return out


@functools.lru_cache(None)
def crew_worth():
    """[(day, $ a won mission brings at full price: corpses and guns, mean of its variants)] on Normal"""
    out = []
    for _, _, day, pattern in c.MISSIONS:
        each = []
        for rel in (r for r in c.vanilla_files() if re.search(c.files_of(pattern), r)):
            doc, p, total = c.load(c.SRC / rel), c.patch_path(rel), 0.0
            for e in c.entries(c.apply(doc, c.load(p)) if p.exists() else doc):
                if e["gate"] in ("Reduced", "Normal", c.ALWAYS) and e["q"]:
                    group = e["unit"]["group"]
                    try:
                        body = c.template(f"groundcombat/actor/combatant/{e['species']}/{group}/{e['rank']}/default.json").get("RecoveredBody", {}).get("Dead")
                    except StopIteration:
                        continue
                    ref = c.optional(e["unit"]["loadout"])
                    name = re.search(r'combatant/([^"]+)\.json', json.dumps(ref)).group(1) if ref else f"{e['species']}^{group}^{e['rank']}^default"
                    guns = c.loadout_guns(c.MOD.name, e["species"], group, e["rank"], name)
                    total += e["q"] * ((loot("groundcombat/" + body["$content"].split("-::-")[1]) if body else 0) + sum(loot(f"groundcombat/item/weapon/{g[0]}.json") for g in guns))
            each.append(total)
        out.append((day, mean(each) * (1 if pattern[0] == "/" else 3)))     # a base sends three crews
    return out


@functools.lru_cache(None)
def mission_worth(day):
    """mean of the mission types that opened in the 75 days before"""
    near = [v for d, v in crew_worth() if day - 75 <= d <= day] or [min(crew_worth())[1]]
    return mean(near)


@functools.lru_cache(None)
def battleships(day):
    """Battleships that have come by then: vanilla's phase 5 timeline by its offsets, then the endless war, one and a half a wave"""
    text = (c.VANILLA / "template/strategy/timeline/timeline_phase5_pre_endless.json").read_text(encoding="utf-8-sig")
    steps = re.findall(r'"Offset":\s*"(\d+)\.(\d+):|(ufo\^ground_attack_battleship|endless_war)', text)
    at, days, endless = 0, [], None
    for d, hour, what in steps:
        if d:
            at = PHASE5 + int(d) + int(hour) / 24
        elif what != "endless_war":
            days.append(at)
        else:
            endless = endless or at
    if len(days) != 5 or not endless:
        raise SystemExit("xo_money: the phase 5 timeline is not the one this was written for (5 Battleships, then the endless war)")
    return sum(d <= day for d in days) + (1.5 * (1 + (day - endless) // WAVE) if day >= endless else 0)


@functools.lru_cache(None)
def cargo():
    """singularity cores in one Battleship, as the mod has them (CARGO in xo_lasttier.py)"""
    text = json.dumps(c.template("strategy/aircraft/profiles/alien/battleship.json")["InventoryTemplate"])
    return float(re.search(r'alien_singularity_core\.json"[^\]]*?"_val": ([\d.]+)[^}]*"\$t": "Quantity"', text).group(1))


def cores(who, day, each=None):
    """singularity cores he has had by then, on average. The core that stands in the Battleship's hall as a prop is not counted: it may be
    shot, and nobody has seen it pay in the game yet"""
    return battleships(day) * of("ships_sold", who) * (cargo() if each is None else each)


def income(who, day):
    """{source: $ so far}"""
    start, flat, calm = funding()
    since, flat2, calm2 = council()
    flown = of("missions", who)
    salvage = sum((between(flown, d + 1) - between(flown, d)) * mission_worth(d + 1) for d in range(day)) * of("sold", who)
    return {"start": start, "extra": MORE * payments(day),
            "phase 2b": RICH * (flat2 + calm2 * (100 - of("panic", who))) * max(0, day - since) / 30, "funding": RICH * ((flat + calm * (100 - of("panic", who))) * day / 30 + between(of("supporters", who), day) * 1e6), "aliens sold": RICH * salvage,
            "UFOs": RICH * (between(ASSUMED["ships"], day) * of("ships_sold", who) + between(of("bounty", who), day) + between(ASSUMED["other"], day)) * 1e6,
            # `ships` knows one core per Battleship; the kit is charged for every core in it, so those found on top of that are paid back. Spare ones count nothing
            "cores": max(0.0, min(sum(last_tier(who, day).values()), cores(who, day)) - cores(who, day, 1)) * price_of_items(CORE + ":1", who)}


# ---------------------------------------------------------------- what the players own
def seats(day):
    return next(n for d, n in reversed(c.SEATS) if d <= day)


def phase(day):
    return max(c.PHASE_SUITS[p] for p, _, d, _ in c.MISSIONS if (d <= day or d == 23) and p != "bridge")


def suit_no(who, day):
    """index into xo_crews.SUITS: the suits of the phase, the weak player those of the phase before"""
    return max(0, phase(day) - (who == "weak"))


def guns_in_hand(who, day):
    """the lines and MKs he can have; the weak player none of the newest tier"""
    have = [(b, mk) for b, mk, d in c.IN_HAND if d <= day]
    top = max(xo_strike.TIERS[b] for b, _ in have)
    return tuple(have if who != "weak" else [g for g in have if xo_strike.TIERS[g[0]] < top] or [c.IN_HAND[0][:2]])


@functools.lru_cache(None)
def hand(who, day):
    """{class: (branch, MK)} in his squad: the best he can have at the last checkpoint, if it is worth the change"""
    past = [d for d in CHECKPOINTS if d <= day] or [CHECKPOINTS[0]]
    old, power = hand(who, past[-2]) if len(past) > 1 else {}, gun_powers(guns_in_hand(who, past[-1]), past[-1])
    out = {}
    for k in c.SQUAD_CLASSES:
        best = max(power, key=lambda g: power[g][k])
        out[k] = old[k] if k in old and (old[k] not in power or power[best][k] < ASSUMED["swap"] * power[old[k]][k]) else best
    return out


@functools.lru_cache(None)
def gun_powers(guns, day):
    """{(branch, MK): {class: damage per turn against the armour of the day}}"""
    rows = [r for r in x.read_csv("worn.csv")]
    last = max(int(r["day"]) for r in rows if int(r["day"]) <= day)
    worn = tuple((float(r["armour"]), 0, float(r["share"])) for r in rows if int(r["day"]) == last)
    clips = c.magazines(c.MOD.name)
    return {g: {k: c.gun_power(c.player_gun(*g, k), c.SOLDIER["accuracy"], c.SOLDIER["time_units"], clips, worn) for k in c.SQUAD_CLASSES} for g in guns}


@functools.lru_cache(None)
def gun_rows():
    return xo_ladder.read_rows()


@functools.lru_cache(None)
def table_of(name):
    return x.by_key(x.read_csv(name), "id")


@functools.lru_cache(None)
def gun_price(cls, branch, mk, who):
    w = xo_ladder.gun_row(gun_rows(), branch, str(mk), cls)
    if not w:
        return 0.0
    cash, items = NEW[w["id"]][::2] if w["id"] in NEW else (xo_ladder.cost(w), gun_items(w, branch))
    return cash + price_of_items(items, who)


def gun_items(w, branch):
    """material of one gun, cores included"""
    items = w.get("eng_items") if w["source"] == "xdivision" else x.peer_stats(w["id"]).get("eng_items")
    return (items or "") + (f";{core_items()[branch]}:{w['cores']}" if float(w.get("cores") or 0) else "")


@functools.lru_cache(None)
def core_items():
    return {r["branch"]: r["core_item"] for r in x.read_csv("branches.csv")}


@functools.lru_cache(None)
def suits():
    return x.by_key(x.read_csv("armour.csv"), "id")


def suit_kit(no):
    """{suit: share of the seats}"""
    kit, numbers = KITS[no], c.SUITS[c.SUIT_NAMES[no]]
    for (i, n), (hp, red, share) in zip(kit, numbers, strict=True):
        if n != share or i != "droid" and (float(suits()[i]["hp"]), float(suits()[i]["armour_pen_reduction"] or 0)) != (hp, red):
            raise SystemExit(f"xo_money: KITS no longer fits xo_crews.SUITS: {i}")
    return {i: n / sum(n for _, n in kit) for i, n in kit}


def suit_price(i, who):
    if i == "droid":
        return DROID
    cash, items = NEW[i][::2] if i in NEW else (float(suits()[i]["cost"] or 0), suits()[i]["eng_items"])
    return cash + price_of_items(items, who)


def planes(who, day):
    """{plane: number}: five with a hunter line, or three of vanilla's planes; with xo_airsim's own delay between research and wing"""
    import xo_airsim as a
    if day < 30:
        return {}
    if who != "strong":
        mine = a.squads(day, 4 if who == "mid" else 3)[0]
    else:
        mine = a.squads(day, 5)[1]
    return {p: mine.count(p) for p in dict.fromkeys(mine)}


@functools.lru_cache(None)
def project_items(project):
    """material of an engineering project, read from its template (air_aircraft.csv leaves it out for vanilla's planes)"""
    out = []

    def walk(o):
        if isinstance(o, dict):
            if o.get("$t") == "ItemsPq" and o.get("Consumes"):
                out.append(f"{o['Item']['$content'].split('-::-')[1][:-5]}:{o['Quantity']:g}")
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    try:
        walk(c.template(f"strategy/projects/engineering/{project}.json").get("Prerequisites"))
    except StopIteration:
        pass
    return ";".join(out)


def machines(who, day):
    return next((h for d, h in reversed(MACHINES[who]) if d <= day), ())


def last_tier(who, day, each=None):
    """{what takes a singularity core: number}, never more than he has cores that day: the gun of each URSA first (the crew gate counts it),
    then his Paragons, the plates of each URSA, the torpedo, and MK4 guns with the rest. `each`: with so many cores in a Battleship"""
    ursas, men = machines(who, day).count(URSA), seats(day) - len(machines(who, day))
    if who == "weak" or day < LAST_DAY:
        return {}
    wish = (("xo_mech_gun_singularity", ursas), ("xo_paragon", men * suit_kit(suit_no(who, day)).get("xo_paragon", 0)), ("xo_ursa_plate_full", ursas),
            ("xo_air_singularity", 1), ("mk4", men))
    left, out = cores(who, day, each), {}
    for i, n in wish:
        out[i] = min(n, left) if i == "xo_paragon" else min(n, int(left + 1e-9))
        left -= out[i]
    return out


def worn(who, day, no=None, each=None):
    """the row of xo_crews.SUITS he wears that day; Paragons he has no cores for are Warders"""
    row = c.SUITS[c.SUIT_NAMES[suit_no(who, day) if no is None else no]]
    kit = [i for i, _ in KITS[suit_no(who, day) if no is None else no]]
    if "xo_paragon" not in kit:
        return row
    n, paragon = {i: share for i, (*_, share) in zip(kit, row, strict=True)}, last_tier(who, day, each).get("xo_paragon", 0)
    have = min(n["xo_paragon"], paragon * sum(n.values()) / (seats(day) - len(machines(who, day))))
    n["xo_warder"], n["xo_paragon"] = n["xo_warder"] + n["xo_paragon"] - have, have
    return tuple((hp, red, n[i]) for i, (hp, red, _) in zip(kit, row) if n[i])


def core_faults(each=None):
    """[(ok, text)]: who uses how many of his cores on the first day of the last tier, and whether the squad that xo_crews.py measures its
    crews against (its suits and its URSAs, for all seats) could be built by the strong player"""
    out = []
    for who, name in (("mid", "average"), ("strong", "strong")):
        have, use = cores(who, LAST_DAY, each), last_tier(who, LAST_DAY, each)
        wish = (seats(LAST_DAY) - len(machines(who, LAST_DAY))) * suit_kit(suit_no(who, LAST_DAY))["xo_paragon"]
        out.append((sum(use.values()) <= have + 1e-9, f"cores on day {LAST_DAY}, {name}: {have:.1f} from {battleships(LAST_DAY):g} Battleships, "
                    f"{use['xo_mech_gun_singularity']} URSA guns, {use['xo_paragon']:.1f} of {wish:.1f} Paragons, {use['xo_ursa_plate_full']} URSA plates, "
                    f"{use['xo_air_singularity']} torpedo project, {use['mk4']} left for MK4 guns (no gate counts those guns)"))
    kit, row = KITS[c.PHASE_SUITS["endgame"]], c.HULLS[-1][1]
    need, have = dict(kit)["xo_paragon"] * seats(LAST_DAY) / sum(n for _, n in kit) + row.count(URSA), cores("strong", LAST_DAY, each)
    return out + [(need <= have, f"the endgame squad of xo_crews.py takes {need:g} cores, the strong player has {have:.1f}")]


def owned(who, day):
    """{(kind, thing): number} on that day"""
    guns, n = hand(who, day), seats(day) - len(machines(who, day))
    out = {("gun", k, *g): n / len(guns) for k, g in guns.items()}
    last, kit = last_tier(who, day), {i: n * share for i, share in suit_kit(suit_no(who, day)).items()}
    if "xo_paragon" in kit:
        less = kit["xo_paragon"] - last.get("xo_paragon", 0)
        kit["xo_warder"], kit["xo_paragon"] = kit["xo_warder"] + less, kit["xo_paragon"] - less
    out |= {("suit", i): v for i, v in kit.items() if v}
    out |= {("last", i): v for i, v in last.items() if v and i not in ("xo_paragon", "mk4")}
    out |= {("plane", p): v for p, v in planes(who, day).items()}
    for h in machines(who, day):
        out[("hull", h)] = out.get(("hull", h), 0) + 1
    return out


def price(thing, who):
    kind, *what = thing
    if kind == "gun":
        return gun_price(*what, who)
    if kind == "suit":
        return suit_price(what[0], who)
    if kind == "last":
        return NEW[what[0]][0] + price_of_items(NEW[what[0]][2], who)
    if kind == "plane":
        row = table_of("air_aircraft.csv")[what[0]]
        return float(row["price"] or 0) + price_of_items(row["items"] or project_items(f"aircraft_{what[0]}" if row["status"] == "vanilla" else what[0]), who)
    h, p = table_of("hulls.csv")[what[0]], x.by_key([r for r in x.read_csv("hull_plates.csv") if not r.get("research")], "hull")[what[0]]
    return float(h["cash"]) + price_of_items(h["items"], who) + (what[1:] == ("plates",)) * (float(p["cash"]) + price_of_items(p["items"], who))


def worth(thing):
    """Sale price of one old gun, suit, plane or hull"""
    kind, *what = thing
    if kind == "gun":
        w = xo_ladder.gun_row(gun_rows(), what[1], str(what[2]), what[0])
        if not w or not price(thing, "mid"):
            return 0.0
        return NEW[w["id"]][1] if w["id"] in NEW else sell(f"item/weapon/{w['id']}")
    if kind == "suit":
        return 0.0 if what[0] in ("droid", "tactical") else NEW[what[0]][1] if what[0] in NEW else sell(f"item/armour/human/xenonaut/{what[0]}")
    if kind == "plane":
        return float(table_of("air_aircraft.csv")[what[0]]["sell"])
    return NEW[what[0]][1] if what[0] in NEW else float(table_of("hulls.csv")[what[0]]["sell"])


def takings(thing, n):
    """What `n` of them bring at once: every gun sold takes an eighth off the price of the next, down to 40 % (TradingSystem.CalculateUnitSellPrice)"""
    full, step = worth(thing), 0.125 if thing[0] == "gun" else 0.0
    return sum(full * max(0.4, 1 - step * i) * min(1, n - i) for i in range(math.ceil(n - 1e-9)))


@functools.lru_cache(None)
def buys(who):
    """{checkpoint: [(thing, number, $)]}; what the new kit replaces is sold, a sale is a negative sum"""
    have, out = {}, {}
    for day in CHECKPOINTS:
        got, now = [], owned(who, day)
        for thing in [t for t in have if t[0] in ("gun", "suit", "plane", "hull") and have[t] > now.get(t, 0) + 1e-9]:
            if any(thing[1:] == (old,) and ("suit", new) in now for new, (old, *_) in BETTER.items()):
                continue                    # the upgrade project turns the old suits into the new ones
            left = now.get(thing, 0)
            if takings(thing, have[thing] - left):
                got.append((("sold", *thing), have[thing] - left, -takings(thing, have[thing] - left)))
            have[thing] = left
        for thing, n in now.items():
            old, extra, items = BETTER.get(thing[-1], (None, 0, "")) if thing[0] == "suit" else (None, 0, "")
            if old:
                if not have.get(thing):
                    got.append((("project", thing[-1]), 1, extra + price_of_items(items, who)))
                need = max(0, n - max(have.get(thing, 0), have.get(("suit", old), 0)))
            else:
                need = max(0, n - have.get(thing, 0))
            if need > 1e-9 and price(thing, who):
                got.append((thing, need, need * price(thing, who)))
            have[thing] = max(have.get(thing, 0), n)
        for d, (cash, project) in SHIPS.items():
            if d <= day and not have.get(("dropship", d)):
                got.append((("dropship", d), 1, cash + price_of_items(project_items(project), who)))
                have[("dropship", d)] = 1
        out[day] = got
    return out


def seat_price(who, day):
    own = owned(who, day)
    return sum(n * price(t, who) for t, n in own.items() if t[0] in ("gun", "suit")) / sum(n for t, n in own.items() if t[0] == "suit")


@functools.lru_cache(None)
def monthly():
    """{who draws money: $ a month} from the templates"""
    wage = lambda f: float(c.template(f"strategy/{f}.json")["Expense"]["$content"])  # noqa: E731
    return {"soldier": wage("masters/actor/combatant/human/xenonauts/soldier_master"), "staff": wage("masters/actor/combatant/human/xenonauts/scientist_master"),
            "hire": float(c.template("strategy/masters/actor/combatant/human/xenonauts/soldier_master.json")["Cash"]["_val"]),
            **{f"dropship{i}": wage(f"aircraft/profiles/xenonaut/dropship_tier{i}") for i in (1, 2, 3)}}


@functools.lru_cache(None)
def fleet_cost(side, day):
    """$ a month for the planes and machines of that day"""
    planes_csv, hulls_csv = table_of("air_aircraft.csv"), table_of("hulls.csv")
    return sum(float(planes_csv[p]["expense"]) * n for p, n in planes(side, day).items()) + sum(float(hulls_csv[h]["upkeep"]) for h in machines(side, day))


@functools.lru_cache(None)
def running(who, day):
    """{cost: $ so far}: wages and upkeep by the day; the dead and the markers by the mission"""
    m, col = monthly(), COLUMN[who]
    marker, seat = next(r for r in x.read_csv("strikes.csv") if r["id"] == "xo_marker_artillery"), functools.lru_cache(None)(seat_price)
    flown, out = of("missions", who), dict.fromkeys(("wages and buildings", "planes and machines", "losses", "markers"), 0.0)
    for d in range(day):
        share = ASSUMED["staff_share"][col]
        out["wages and buildings"] += (seats(d) * ASSUMED["roster"] * m["soldier"] + between(ASSUMED["staff"], d) * share * m["staff"]
                                       + between(ASSUMED["buildings"], d) * share * 1e6 + m[f"dropship{1 + (d >= 130) + (d >= 215)}"]) / 30
        out["planes and machines"] += fleet_cost(who, d) / 30
        trips = between(flown, d + 1) - between(flown, d)
        last = max((p for p in CHECKPOINTS if p <= d), default=CHECKPOINTS[0])
        out["losses"] += trips * of("dead", who) * (m["hire"] + ASSUMED["kit_lost"] * seat(who, last))
        if d >= int(marker["first_day"]):
            out["markers"] += trips * of("markers", who) * float(marker["cost"])
    return out


@functools.lru_cache(None)
def account(who):
    """[(day, income so far, running costs so far, bases so far, bought so far, left)]"""
    out, spent = [], 0.0
    for day in CHECKPOINTS:
        spent += sum(cash for *_, cash in buys(who)[day])
        i, r = sum(income(who, day).values()), sum(running(who, day).values())
        b = between(ASSUMED["bases"], day) * ASSUMED["bases_share"][COLUMN[who]] * 1e6
        out.append((day, i, r, b, spent, i - r - b - spent))
    return out


# ---------------------------------------------------------------- the list of the strong player
@functools.lru_cache(None)
def whole_list(day):
    """[(what, $)] he does not own on that day but could buy: the last MK of every other gun line for all seats, the other suits of his
    phase for all seats, two of every hull with plates, five of every armed plane"""
    out, own = [], {t for d in CHECKPOINTS if d <= day for t in owned("strong", d)}
    last = {b: mk for b, mk, d in c.IN_HAND if d <= day}
    n = seats(day)
    for b, mk in last.items():
        if b != "ballistic":
            got = [k for k in c.SQUAD_CLASSES if gun_price(k, b, mk, "strong") and ("gun", k, b, mk) not in own]
            out.append((f"{b} {mk} guns", sum(gun_price(k, b, mk, "strong") for k in got) * n / len(c.SQUAD_CLASSES)))
    for i, s in suits().items():
        if s["cost"] and s["first_day"] and int(s["first_day"]) + 15 <= day:
            have = max((v for d in CHECKPOINTS if d <= day for t, v in owned("strong", d).items() if t == ("suit", i)), default=0)
            out.append((f"{s['name']}, all seats", max(0, n - have) * suit_price(i, "strong")))
    for h in x.read_csv("hulls.csv"):
        if int(h["first_day"]) + 15 <= day:
            have = max((v for d in CHECKPOINTS if d <= day for t, v in owned("strong", d).items() if t == ("hull", h["id"])), default=0)
            out.append((f"two of {h['name']} with plates", 2 * price(("hull", h["id"], "plates"), "strong") - have * price(("hull", h["id"]), "strong")))
    for p in x.read_csv("air_aircraft.csv"):
        if p["price"] and int(p["day"]) + 20 <= day:
            have = max((v for d in CHECKPOINTS if d <= day for t, v in owned("strong", d).items() if t == ("plane", p["id"])), default=0)
            out.append((f"five of {p['name']}", max(0, 5 - have) * price(("plane", p["id"]), "strong")))
    return [(k, v) for k, v in out if v > 0]


# ---------------------------------------------------------------- gate 7
def judge(weak, mid, strong, wishes):
    """[(ok, player, day, text)] as amendments 9 and 14 of slice-9-spec.md read the gate: the average player decides, the weak one is only
    shown. weak, mid = leaner(), strong = account(), wishes = {day: $ of the whole list}"""
    out = [(True, "weak", day, f"{left / 1e6:+.1f}M left after that day's kit, three planes and his machine (only shown)") for day, left in weak]
    out += [(left >= 0, "mid", day, f"{left / 1e6:+.1f}M left after that day's kit for all seats, four planes and two machines") for day, left in mid]
    for day, *_, left in strong:
        rest, last = wishes[day] - max(0, left), day == max(d for d in CHECKPOINTS if d < 300)
        out.append((left >= 0 and (rest > 0 or not last), "strong", day, f"{left / 1e6:+.1f}M left, the rest of the list costs {wishes[day] / 1e6:.1f}M"
                    + ("" if rest > 0 or day >= 300 else "; NOTE: he can buy all there is")))
    return out


def leaner(who="weak"):
    """[(day, left)] when he skips every step but the kit he needs that day: the kindest reading, for somebody who does not buy every MK"""
    out = []
    for day, i, r, b, *_ in account(who):
        ships = sum(v + price_of_items(project_items(p), who) for d, (v, p) in SHIPS.items() if d <= day)
        out.append((day, i - r - b - ships - sum(n * price(t, who) for t, n in owned(who, day).items())))
    return out


def fixtures():
    """[(name, right)]: the first ones must be caught, by a gate that passes the same players in good order; the last one must pass"""
    weak = mid = [(d, 1e6) for d in CHECKPOINTS]
    strong, wishes = [(d, 0, 0, 0, 0, 5e6) for d in CHECKPOINTS], dict.fromkeys(CHECKPOINTS, 50e6)
    fine = lambda w=weak, m=mid, s=strong, l=wishes: all(ok for ok, *_ in judge(w, m, s, l))  # noqa: E731
    return [("the average player goes $100,000 under zero on one day", fine() and not fine(m=[(d, -1e5 if d == 241 else v) for d, v in mid])),
            ("the strong player goes under zero on one day", not fine(s=[(*r[:5], -1.0 if r[0] == 194 else 5e6) for r in strong])),
            ("the strong player can buy the whole list on day 274", not fine(l={**wishes, 274: 4e6})),
            ("one core in a Battleship: the endgame squad of xo_crews.py cannot be built", all(ok for ok, _ in core_faults()) and not core_faults(1)[-1][0]),
            ("one core in a Battleship: no player has more Paragons than cores", all(last_tier(w, LAST_DAY, 1)["xo_paragon"] <= cores(w, LAST_DAY, 1) for w in ("mid", "strong"))),
            ("a gate that fails for the weak player's -5M", fine(w=[(d, -5e6) for d in CHECKPOINTS]))]


def gate():
    return judge(leaner(), leaner("mid"), account("strong"), {d: sum(v for _, v in whole_list(d)) for d in CHECKPOINTS})


# ---------------------------------------------------------------- commands
def cmd_table():
    for who in COLUMN:
        print(f"\n{who}, $M so far\n{'day':>8}{'income':>9}{'running':>9}{'bases':>8}{'bought':>8}{'left':>8}   at this checkpoint")
        for day, i, r, b, s, left in account(who):
            kinds = {}
            for t, _, cash in buys(who)[day]:
                kinds[t[0]] = kinds.get(t[0], 0) + cash
            print(f"{NAMES.get(day, day):>8}" + f"{i / 1e6:9.1f}{r / 1e6:9.1f}{b / 1e6:8.1f}{s / 1e6:8.1f}{left / 1e6:8.1f}   "
                  + ", ".join(f"{k} {v / 1e6:.1f}" for k, v in kinds.items()))


def cmd_lean():
    for who in ("weak", "mid"):
        print(f"{who}, $M left when he only ever bought the kit of that day: " + ", ".join(f"{NAMES.get(d, d)}: {v / 1e6:+.1f}" for d, v in leaner(who)))


def cmd_buys():
    for who in COLUMN:
        for day in CHECKPOINTS:
            print(f"\n{who}, day {day}: " + (", ".join(f"{n:.3g} {' '.join(map(str, t[1:]))} ({cash / 1e6:.2f}M)" for t, n, cash in buys(who)[day]) or "nothing new"))


def cmd_scout():
    bad = 0
    for what in ("income", "running"):
        for who, col in COLUMN.items():
            for day, theirs in zip((90, 150, 240, 300), SCOUT[what][col]):
                if what == "income":
                    ours = sum(v for k, v in income(who, day).items() if k != "phase 2b") / 1e6     # the scout did not know of it
                else:
                    ours = sum(v for k, v in running(who, day).items() if k in ("wages and buildings", "planes and machines")) / 1e6
                ok = abs(ours / theirs - 1) <= 0.20
                bad += not ok
                print(f"{'ok   ' if ok else 'ERROR'} {what:8} {who:7} day {day}: {ours:5.1f} here, {theirs:5.1f} in the scout's table ({ours / theirs - 1:+.0%})")
    return bad


def cmd_gate():
    bad = 0
    for ok, who, day, text in gate():
        bad += not ok
        print(f"{'ok   ' if ok else 'ERROR'} {who:7} {NAMES.get(day, day)}: {text}")
    for ok, text in core_faults():
        bad += not ok
        print(f"{'ok   ' if ok else 'ERROR'} {text}")
    for name, caught in fixtures():
        bad += not caught
        print(f"{'ok   ' if caught else 'ERROR'} fixture: {name}: {'rejected' if caught else 'NOT rejected'}")
    return bad


use_prices()
if __name__ == "__main__":
    todo = {"table": cmd_table, "buys": cmd_buys, "lean": cmd_lean, "scout": cmd_scout, "gate": cmd_gate}.get(sys.argv[1] if len(sys.argv) > 1 else "")
    sys.exit(__doc__ if not todo else 1 if todo() else 0)
