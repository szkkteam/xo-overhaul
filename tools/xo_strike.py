#!/usr/bin/env python3
"""xo_strike: gates for fire support and clouds (slice 8). Data: balance/strikes.csv, balance/clouds.csv.

  python tools/xo_strike.py gates [--v]   the gates of docs/design/slice-8-spec.md, section C, and the fixtures that must fail (exit 1)
  python tools/xo_strike.py table [--md]  every strike and cloud with its results

Gates: `share`  what a squad brings to one mission against five turns of its guns (tools/xo_power.py): 15 % if the crew leaves the
marked tiles, 35 % if it stays · `lance` dead soldiers per beacon · `hull` one strike on a big machine · `steps` a man pinned
to half his TU gets out of the whole zone, and every tile that can be hit is in it · `walls` who breaks them · `smoke` a dense screen is thick, gone after two turns, and better
than vanilla's free grenade in the first two rounds · `price` two artillery strikes against half a MK1 rifle. Every gate has a fixture: a shipped row made too
strong. A gate that lets its fixture pass is broken, and so is the run.

Both players are checked on every day a mission type opens: `big` has the seats of the day, the newest guns and the suits of the
phase; `small` has 16 seats, no gun of the newest tier and the suits of the phase before. No machines in either squad: their guns
would hide a strike that is too strong. Crews: the working copy and the installed release, every variant, Soldier difficulty.

Geometry and damage as in the game (all in reference/decompiled/Assembly-CSharp):
  a blast of explosionRange r reaches tiles up to r tiles away (FlatExplosion, straight line); the centre takes all, a tile at distance d
  0.5 + 0.5 * (1 - (2 * floor(d) + 1) / (2 * r)) (ExplosionSlot.NormDamage). So `area` 3 = 29 tiles, `blast` 0.5 = one tile,
  1.5 = 3 x 3, 2 = 13 tiles. No spread of 50-150 % (damage location "everywhere"), then SingleTargetDamage: resistance, armour minus
  penetration, EMP on top. The armour wears after each hit.
"""
import collections
import csv
import functools
import json
import math
import random
import re
import sys
from pathlib import Path

import xo_crews as c
import xo_hulls as h
from xo_machines import BIG

# ---------------------------------------------------------------- assumptions: the only place to change after a scout answer
ONCE_PER_BLAST = True       # scouts.md 3: a 3 x 3 machine takes a blast once, at 25 to 100 % by the side it lands on; here always at its best tile
WALL_HP = 25                # scouts.md B: a shell that breaks a wall hits a tile the zone (a blast of strength 1) did not reach
WALL_KEEPS = {"kinetic": 0.25, "shock": 0.34, "chemical": 0.34, "thermal": 2}    # share of the damage a wall takes (masters/blueprints/simple/simple.json); others in full
MARKED = "zone"             # what both sides see and the AI leaves: "zone" = every tile a blast of this strike can reach, "shells" = only the
                            # tiles shells fall on. With "shells" the crew steps into the next blast and `share` fails: see scouts.md B
STUCK = 0.2                 # share of a crew that cannot leave its tile: stunned, boxed in, machines in a doorway
CLUSTER, CLUSTER_R = 5, 3   # enemies within so many tiles of the spot we mark
TEAM, TEAM_R = 4, 3         # soldiers stand in fours, each four within so many tiles
ON_A_MAN = True             # the officer throws at a soldier's own tile, the one with most others around him; False = at any tile
PINNED_TU = 50 / 2          # the slowest recruit (balance/soldiers.csv, xo_min), suppressed at the start of his turn (SuppressionSystem.cs:95)
GET_UP = 4 + 2              # standing up from the crouch suppression forces, and one turn by 90 degrees
STEP = (3, 4)               # TU straight, diagonal (GroundCombatConstants)
HP = (40, 55, 70)           # soldiers, lowest, usual, highest (balance/soldiers.csv, xo)
GROUND = {"open": lambda i, j: True, "wall": lambda i, j: i <= 0, "alley": lambda i, j: abs(i) <= 1}     # tiles there are; what a wall hides is not hit (scouts.md 2)
ONE_OF = ("xo_marker_strafe", "xo_marker_bomb")     # AirSupportModule.HandOut: one airstrike per mission, however many planes
CLOUD_TURNS = 4             # turns a unit that stays spends in a cloud; it thins out by itself
AIM = 90 * 1.8              # best aimed shot in the game: accuracy 90, Scoped Shot of the Antimatter Sniper Rifle MK3

# ---------------------------------------------------------------- limits (spec, section C)
LEAVES, STAYS = 0.15, 0.35
LANCE = {"small": 2, "big": 1}                  # dead soldiers of one beacon, in nine of ten cases
HULL, GREAT = 1 / 3, ("xo_tank_siege", "xo_mech_ursa", "xo_apc_mastiff")
THICK, SCREEN_TURNS = 15, 2                     # per cent; turns
RIFLES = ("xo_pulse_rifle_mk1", "xo_mag_rifle_mk1")
RUNS = 1500
TIERS = {"ballistic": 1, "division": 1, "laser": 2, "pulse": 3, "mag": 3, "rail": 4, "sonic": 4, "antimatter": 5}
CREWS = ("_xo_next", "xo_overhaul")

FIXTURES = (    # gate, row, changes: each must be rejected by its gate
    ("share", "xo_marker_artillery", {"shells": 20}), ("lance", "alien_beacon", {"blast": 2, "damage": 250}),
    ("hull", "xo_marker_artillery", {"shells": 20, "damage": 160, "penetration": 60}),
    ("steps", "xo_marker_artillery", {"area": 7, "zone": 8}), ("steps", "xo_marker_battery", {"zone": 4}),
    ("walls", "alien_beacon", {"type": "thermal"}), ("smoke", "xo_smoke_dense", {"dissipate": 5}),
    ("smoke", "xo_smoke_dense", {"radius": 2, "accuracy": 30}),
    ("price", "xo_marker_artillery", {"cost": 5000}))

TEXT = {"id", "name", "side", "shape", "type", "walls", "items", "notes", "built_from"}


def read(name):
    with open(c.ROOT / "balance" / name, encoding="utf-8-sig", newline="") as f:
        return {r["id"]: {k: v if k in TEXT else float(v or 0) for k, v in r.items()} for r in csv.DictReader(f)}


# ---------------------------------------------------------------- geometry
@functools.lru_cache(None)
def disc(r):
    n = math.ceil(r)
    return tuple((i, j) for i in range(-n, n + 1) for j in range(-n, n + 1) if i * i + j * j <= r * r + 1e-9)


@functools.lru_cache(None)
def falloff(r):
    """{offset: share of the damage}"""
    return {(i, j): 1.0 if (i, j) == (0, 0) else max(0.0, 1 - (2 * math.floor(math.hypot(i, j)) + 1) / (4 * r)) for i, j in disc(r)}


def area(row, ground):
    tiles = [(0, j) for j in range(-(int(row["area"]) // 2), int(row["area"]) // 2 + 1)] if row["shape"] == "line" else disc(row["area"])
    return [t for t in tiles if GROUND[ground](*t)]


def reach(row, ground):
    """Every tile a shell of this strike can hurt"""
    return {(i + a, j + b) for i, j in area(row, ground) for a, b in falloff(row["blast"]) if GROUND[ground](i + a, j + b)}


def zone(row, ground):
    """The marked tiles: a blast of range `zone`, for a line the line itself"""
    return {t for t in disc(row["zone"]) if GROUND[ground](*t)} if row["shape"] == "disc" else reach(row, ground)


def shells(row, tiles, rng):
    return rng.sample(tiles, min(len(tiles), int(row["shells"])))


def hits_on(tile, fallen, fall):
    return tuple(sorted((fall[d] for d in ((tile[0] - i, tile[1] - j) for i, j in fallen) if d in fall), reverse=True))


WAYS = sorted((max(abs(i), abs(j)) * STEP[0] + min(abs(i), abs(j)) * (STEP[1] - STEP[0]), i, j) for i, j in disc(9))   # every ground is convex: no detours
RINGS = sorted((max(abs(i), abs(j)), i, j) for i, j in disc(9))


def near(tile, bad, ground):
    """(nearest tile that is not in `bad`, TU to get there)"""
    return next(((tile[0] + i, tile[1] + j), tu) for tu, i, j in WAYS
                if (tile[0] + i, tile[1] + j) not in bad and GROUND[ground](tile[0] + i, tile[1] + j))


@functools.lru_cache(None)
def spread(key, stays):
    """{ground: {hits: share of the enemies near the marker}}"""
    row, out = dict(key), {}
    fall = falloff(row["blast"])
    for ground in GROUND:
        rng, tiles, count, all_of_it = random.Random(8), area(row, ground), collections.Counter(), zone(row, ground)
        stand = [t for t in disc(CLUSTER_R) if GROUND[ground](*t)]
        for _ in range(RUNS):
            fallen = shells(row, tiles, rng)
            bad = set(fallen) if MARKED == "shells" else all_of_it
            for t in rng.sample(stand, CLUSTER):
                if not stays and rng.random() >= STUCK:
                    t = near(t, bad, ground)[0]
                count[hits_on(t, fallen, fall)] += 1
        out[ground] = {k: n / RUNS / CLUSTER for k, n in count.items() if k}
    return out


def harm(row, hits, t):
    """HP a target (xo_hulls.Target) loses to these hits, not capped by its health"""
    keep, pen = 1 - min(100, t.resist.get(row["type"], 0)) / 100, max(0, row["penetration"] - t.reduction)
    done, armour = 0.0, t.armour
    for s in hits:
        done += max(0, round(round(row["damage"] * s) * keep) - max(0, armour - pen)) + (row["emp"] * s if t.emp else 0)
        armour = max(0, armour - round(row["armour"] * s))
    return done


@functools.lru_cache(None)
def on_one(key, stays, t):
    """HP one enemy near the marker loses, per ground"""
    row = dict(key)
    return tuple(sum(p * harm(row, hits, t) for hits, p in table.items()) for table in spread(key, stays).values())


def mark(row, crew, stays):
    """HP one strike takes from a crew: CLUSTER of its members, on the ground that is worst for them"""
    size, key = sum(crew.values()), tuple(row.items())      # a crew smaller than CLUSTER is all there
    each = [(n / size, on_one(key, stays, t)) for t, n in crew.items()]
    return min(CLUSTER, size) * max(sum(n * v[g] for n, v in each) for g in range(len(GROUND)))


def gas(row, crew, stays):
    """The same for a cloud: it hits on arrival, every step inside and at the end of every turn; a tile of it goes with `dissipate`"""
    size, out = sum(crew.values()), 0.0
    left = [(1 - row["dissipate"] / 100) ** n for n in range(CLOUD_TURNS)]
    enters, ends = (1, sum(left)) if stays else (1 + 2 * (1 - STUCK), STUCK * sum(left))
    for t, n in crew.items():
        keep = 1 - min(100, t.resist.get(row["type"], 0)) / 100
        for times, k in ((enters, "enter"), (ends, "end")):
            out += n / size * times * (row[f"{k}_direct"] * keep + (row[f"{k}_emp"] if t.emp else 0))     # the gas master pierces every armour
    inside = min(CLUSTER, size) * min(1, len(disc(row["radius"])) / len(disc(CLUSTER_R)))
    return inside * out


# ---------------------------------------------------------------- crews and squads
@functools.lru_cache(None)
def body(mod, key):
    t = h.enemy.__wrapped__(*key)
    return t and h.Target(t[0].hp, t[0].armour, t[0].reduction, Fixed(t[0].resist), t[0].emp)


class Fixed(dict):
    def __hash__(self):
        return hash(tuple(sorted(self.items())))


@functools.lru_cache(None)
def crews():
    """[(mod, phase, mission, day, file, {Target: number})]"""
    out, first = [], min(r["first_day"] for r in read("strikes.csv").values())
    for mod in CREWS:
        c.use(mod)
        for phase, name, day, pattern in c.MISSIONS:
            if day < first:
                continue
            found = []
            for rel in (r for r in c.vanilla_files() if re.search(c.files_of(pattern), r)):
                p, crew = c.patch_path(rel), collections.Counter()
                for e in c.entries(c.apply(c.load(c.SRC / rel), c.load(p)) if p.exists() else c.load(c.SRC / rel)):
                    if e["gate"] in ("Reduced", "Normal", c.ALWAYS) and e["q"]:
                        ref, group = c.optional(e["unit"]["loadout"]), e["unit"]["group"]
                        load = re.search(r'combatant/([^"]+)\.json', json.dumps(ref)).group(1) if ref else f"{e['species']}^{group}^{e['rank']}^default"
                        t = body(mod, (e["species"], group, e["rank"], load))
                        if t and t.hp:
                            crew[t] += e["q"]
                found.append((rel, crew))
            if pattern[0] != "/":       # a base sends three crews at once
                part = [[crew for rel, crew in found if f"^{k}^" in rel] for k in ("primary", "secondary", "tertiary")]
                found = [(f"{pattern} base {i}", sum(three, collections.Counter())) for i, three in enumerate(zip(*part))]
            out += [(mod, phase, name, day, rel, crew) for rel, crew in found if crew]
    c.use("_xo_next")
    return out


@functools.lru_cache(None)
def squads(day):
    """{"big" or "small": (seats, damage of its guns in five turns)}"""
    guns = [(b, mk) for b, mk, d in c.IN_HAND if d <= day]
    top = max(TIERS[b] for b, _ in guns)
    old = tuple(g for g in guns if TIERS[g[0]] < top)
    seats = next(n for d, n in reversed(c.SEATS) if d <= day)
    return {"big": (seats, seats * 5 * c.squad_on(day, tuple(guns))), "small": (16, 16 * 5 * c.squad_on(day, old))}


def suits(day):
    phase = [c.PHASE_SUITS[p] for p, _, d, _ in c.MISSIONS if d <= day and p != "bridge"]
    import xo_money as money        # it imports this file
    return {"big": money.worn("strong", day, max(phase)), "small": c.SUITS[c.SUIT_NAMES[max(phase) - 1]]}


# ---------------------------------------------------------------- results
def shares(strikes, clouds):
    """[(share, stays, who, day, mission, mod, {id: HP})], everything a squad can bring that day thrown at one crew"""
    out, done = [], {}
    for mod, _, name, day, _, crew in crews():
        for stays in (False, True):
            key = (frozenset(crew.items()), stays)
            if key not in done:
                done[key] = {**{i: r["per_mission"] * mark(r, crew, stays) for i, r in strikes.items() if r["side"] == "ours"},
                             **{i: r["per_mission"] * gas(r, crew, stays) for i, r in clouds.items() if r["side"] != "alien"}}
            hp = {i: v for i, v in done[key].items() if (strikes.get(i) or clouds[i])["first_day"] <= day}
            spare = min(hp.get(i, 0) for i in ONE_OF)      # the fighter on station gives one marker, bombs before guns
            out += [((sum(hp.values()) - spare) / guns, stays, who, day, name, mod, hp) for who, (_, guns) in squads(day).items()]
    return out


@functools.lru_cache(None)
def caught(key, teams, moves):
    """[(hits on every soldier in the pattern)] of RUNS beacons, each on the best tile of all fours"""
    row = dict(key)
    fall, stand, pattern, rng, out = falloff(row["blast"]), disc(TEAM_R), zone(row, "open"), random.Random(8), []
    for _ in range(RUNS):
        best = (0, None, None)
        for _ in range(teams):
            men = rng.sample(stand, TEAM)
            count = collections.Counter((m[0] - i, m[1] - j) for m in men for i, j in pattern)
            spot, n = max(((s, count[s]) for s in (men if ON_A_MAN else count)), key=lambda v: v[1])
            if n > best[0]:
                best = n, men, spot
        _, men, spot = best
        fallen = [(spot[0] + i, spot[1] + j) for i, j in area(row, "open")]
        if moves:
            men = [near(m, {(spot[0] + i, spot[1] + j) for i, j in pattern}, "open")[0] for m in men]
        out.append([v for v in (hits_on(m, fallen, fall) for m in men) if v])
    return out


@functools.lru_cache(None)
def toll(key, day, moves):
    out, row = {}, dict(key)
    for who, seats in (("small", 16), ("big", squads(day)["big"][0])):
        suit, rng = suits(day)[who], random.Random(9)
        bodies, weights = [h.Target(1, a, red, Fixed(), False) for a, red, _ in suit], [n for *_, n in suit]
        kills = sorted(sum(rng.triangular(HP[0], HP[2], HP[1]) <= harm(row, v, rng.choices(bodies, weights)[0]) for v in men)
                       for men in caught(key, seats // TEAM, moves))
        out[who] = sum(kills) / RUNS, kills[int(RUNS * 0.9)]
    return out


def dead(row, day, moves=False):
    """{squad: (mean, nine of ten cases)} soldiers one beacon kills when nobody moves; `moves`: everybody leaves the marked tiles"""
    return toll(tuple(row.items()), day, moves)


def on_hull(row, hull):
    """(mean, worst) share of its health a machine loses to one strike marked on its centre"""
    big, t = hull["rank"] in BIG, h.shell(hull)
    tiles, fall, rng, out = disc(1.5) if big else ((0, 0),), falloff(row["blast"]), random.Random(8), []
    for _ in range(RUNS // 3):
        fallen = shells(row, area(row, "open"), rng)
        each = [[s for m in tiles for s in hits_on(m, [f], fall)] for f in fallen]
        hits = [max(e) for e in each if e] if ONCE_PER_BLAST else [s for e in each for s in e]
        out.append(harm(row, sorted(hits, reverse=True), t) / t.hp)
    return sum(out) / len(out), max(out)


def way_out(row):
    """(most steps, most TU) from any tile of the zone to the nearest tile no blast of this strike can reach, on the worst ground"""
    steps, tu = 0, 0
    for ground in GROUND:
        hit = zone(row, ground)
        for m in hit:
            steps = max(steps, next(n for n, i, j in RINGS if (m[0] + i, m[1] + j) not in hit and GROUND[ground](m[0] + i, m[1] + j)))
            tu = max(tu, near(m, hit, ground)[1])
    return steps, tu


def screen(row, tiles=None):
    """[mean chance in per cent of the best aimed shot] in the turn it is thrown and the turns after: through the middle, or through `tiles` tiles"""
    n = tiles or 2 * int(row["radius"]) + 1
    out = []
    for turn in range(SCREEN_TURNS + 2):
        p = (1 - row["dissipate"] / 100) ** turn
        out.append(sum(math.comb(n, k) * p ** k * (1 - p) ** (n - k) * min(100, AIM * max(0, 1 - k * row["accuracy"] / 100)) for k in range(n + 1)))
    return out


@functools.lru_cache(None)
def free_smoke():
    """Vanilla's smoke grenade, which every soldier has from the first day"""
    gc = c.ROOT / "reference/vanilla/template/groundcombat"
    text = [json.dumps(c.load(gc / f)) for f in ("item/weapon/grenade_smoke.json", "blueprints/common/common/simple/effect/environmental/smoke_heavy_1x1.json",
                                                 "masters/blueprints/simple/effect/gas.json")]
    find = lambda pattern, t: float(re.search(pattern, t).group(1))  # noqa: E731
    return {"radius": find(r'"Range": ([\d.]+)', text[0]), "accuracy": find(r'"\$content": ([\d.]+), "\$t": "AccuracyReduction"', text[1]),
            "dissipate": find(r'"ChanceToDissipate": ([\d.]+)', text[2])}


def lines_of(row):
    """The three lines of fire: through the whole screen, at a man in its middle, at a man three tiles inside; first two rounds"""
    r = int(row["radius"])
    return [v for n in (2 * r + 1, r + 1, 3) for v in screen(row, n)[:2]]


# ---------------------------------------------------------------- gates
def gate_share(s, k):
    out = []
    for stays, limit in ((False, LEAVES), (True, STAYS)):
        for who in ("big", "small"):
            top = max((r for r in shares(s, k) if r[1] == stays and r[2] == who), key=lambda r: r[0])
            out.append((top[0] <= limit, f"{who} squad, crew {'stays' if stays else 'leaves'}: {top[0]:.1%} of its guns at most (day {top[3]}, {top[4]}, "
                        f"{top[5]}); limit {limit:.0%}"))
    return out


def gate_lance(s, k):
    row, out = s["alien_beacon"], []
    days = sorted({d for *_, d, _ in c.MISSIONS if d >= row["first_day"]})
    for who, limit in LANCE.items():
        day, (mean, most) = max(((d, dead(row, d)[who]) for d in days), key=lambda v: v[1][::-1])
        out.append((most <= limit, f"{who} squad stays: {most} dead in nine of ten cases, {mean:.2f} on average (worst day {day}); limit {limit}"))
        moved = max(dead(row, d, True)[who][0] for d in days)
        out.append((moved == 0, f"{who} squad moves: {moved:g} dead"))
    return out


def gate_hull(s, k):
    return [(worst <= HULL, f"{row['id']} on {r['name']}: {mean:.0%} on average, {worst:.0%} at worst; limit {HULL:.0%}")
            for row in s.values() for r in h.hulls() if r["id"] in GREAT for mean, worst in (on_hull(row, r),)]


def gate_steps(s, k):
    out = []
    for r in s.values():
        steps, tu = way_out(r)
        out.append((tu <= (PINNED_TU - GET_UP) * r["delay"], f"{r['id']}: {steps} steps, {tu:g} TU from the worst tile out of the zone; a man pinned every turn "
                    f"has {(PINNED_TU - GET_UP) * r['delay']:g} for walking until it lands"))
        blind = {g: reach(r, g) - zone(r, g) for g in GROUND}
        out.append((not any(blind.values()), f"{r['id']}: {max(map(len, blind.values()))} tiles that can be hit are not marked"))
    return out


def gate_walls(s, k):
    """A shell breaks a wall only if the table says so: then the warning module has to mark the tiles behind it"""
    out = []
    for r in s.values():
        hit = r["damage"] * WALL_KEEPS.get(r["type"], 1)
        out.append(((hit >= WALL_HP) == (r["walls"] == "yes"), f"{r['id']}: {hit:.0f} of the {WALL_HP} HP of a wall, table says it {'breaks' if r['walls'] == 'yes' else 'stands'}"))
    return out


def gate_smoke(s, k):
    out = []
    for r in (r for r in k.values() if r["accuracy"] >= 20):
        v = screen(r)
        out.append((v[0] < THICK and v[SCREEN_TURNS] >= THICK, f"{r['id']}: best aimed shot {' / '.join(f'{p:.0f}' for p in v)} % in the turn of the throw and after; "
                    f"under {THICK} at first, {THICK} or more after {SCREEN_TURNS} turns"))
        ours, free = lines_of(r), lines_of(free_smoke())
        show = lambda v: " / ".join(f"{p:.0f}" for p in v)  # noqa: E731
        out.append((all(a <= b for a, b in zip(ours, free)) and sum(ours) <= 0.75 * sum(free), f"{r['id']}: first two rounds through the screen, at its middle, three tiles "
                    f"inside: {show(ours)} %; the free grenade {show(free)}; never worse, and at least a quarter better in all"))
    return out


def gate_price(s, k):
    import xo_gen as x
    guns = x.by_key(x.read_csv("weapons.csv"), "id")
    half, two = sum(float(guns[g]["cost"]) for g in RIFLES) / len(RIFLES) / 2, 2 * s["xo_marker_artillery"]["cost"]
    return [(0.75 <= two / half <= 1.25, f"two artillery markers cost {two:,.0f}, half a MK1 rifle {half:,.0f}: x {two / half:.2f}; 0.75 to 1.25")]


GATES = {"share": gate_share, "lance": gate_lance, "hull": gate_hull, "steps": gate_steps, "walls": gate_walls, "smoke": gate_smoke, "price": gate_price}


def gates():
    s, k, bad = read("strikes.csv"), read("clouds.csv"), 0
    for name, gate in GATES.items():
        for ok, text in gate(s, k):
            bad += not ok
            print(f"{'ok   ' if ok else 'ERROR'} {name}: {text}")
    for name, item, changes in FIXTURES:
        a, b = ({i: {**r, **changes} if i == item else r for i, r in t.items()} for t in (s, k))
        caught = [text for ok, text in GATES[name](a, b) if not ok]
        bad += not caught
        what = ", ".join(f"{f} {v}" for f, v in changes.items())
        print(f"{'ok   ' if caught else 'ERROR'} fixture {name}: {item} with {what} is {'rejected: ' + caught[0] if caught else 'NOT rejected'}")
    print(f"{bad} errors")
    return bad


def tables(md):
    s, k = read("strikes.csv"), read("clouds.csv")
    every = shares(s, k)
    out = []
    for i, r in {**s, **k}.items():
        if r["side"] == "alien":
            continue
        part = lambda stays: max((v[6][i] / squads(v[3])[v[2]][1] / r["per_mission"] for v in every if v[1] == stays and i in v[6]), default=0)  # noqa: E731
        steps = "{} / {:g}".format(*way_out(r)) if i in s else "-"
        out.append([i, f"{r['first_day']:g}", f"{r['per_mission']:g}", f"{part(False):.1%}", f"{part(True):.1%}", steps,
                    " / ".join(f"{on_hull(r, m)[1]:.0%}" for m in h.hulls() if m["id"] in GREAT) if i in s else "-"])
    h.table(["Id", "From day", "Per mission", "One, crew leaves", "One, crew stays", "Way out, steps / TU of walking", "Siege / URSA / Mastiff at worst"], out, md)
    row, out = s["alien_beacon"], []
    for day in (130, 145, 194, 241, 274, 300, 386):
        d = dead(row, day)
        out.append([day, *(f"{d[w][0]:.2f} / {d[w][1]}" for w in ("small", "big"))])
    print()
    h.table(["Day", "Lance on 16, older kit: dead, mean / nine of ten", "on the big squad, best kit"], out, md)
    print("\nLance on a machine: " + ", ".join(f"{m['name']} {on_hull(row, m)[1]:.0%}" for m in h.hulls()))


if __name__ == "__main__":
    if sys.argv[1:2] == ["gates"]:
        sys.exit(1 if gates() else 0)
    if sys.argv[1:2] == ["table"]:
        sys.exit(tables("--md" in sys.argv))
    sys.exit(__doc__)
