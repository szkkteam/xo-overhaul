"""Solver of `xo_ladder.py tune`: hit (damage), tu (fire rate x class TU) and mag (magazine) of the guns up to day 145.

Order per class: Division -> vanilla Laser (damage column of the firefight rows) and Laser MK3 -> Pulse -> MAG, each against the
guns the player already has. A MK gets one handling gain (bigger magazine or fewer TU) that is worth at least FELT on its own.
"""
import functools
import math

import xo_gen as x
import xo_power
from xo_ladder import CHEAP, CROWD, FAIR_STEP, JUMP, WHO, Gun, gun_row, hurt, mean, read_rows, thick, tiles, worn  # noqa: F401

RATES = {"division": (1.0,), "pulse": (0.8, 0.84, 0.76, 0.72, 0.68), "mag": (1.0, 1.04, 0.96, 1.08, 0.92, 0.88)}
LEAST = 1.05       # a MK step on the armour of the day, for both FAIR soldiers
STEP_AIM = {"division": 1.13, "pulse": 1.10, "mag": 1.12}
KEEP = {"minigun": 25, "cannon": 67}      # Division MK1 damage of slices 1 to 4 where no vanilla gun is there to measure against
LASER_CLIP = {"pistol": 8, "rifle": 15, "shotgun": 4, "sniper": 5, "heavy": 45}      # vanilla laser magazines of slices 1 to 4
FIRST_AIM = {"division": 1.22, "pulse": 1.14, "mag": 1.20}


@functools.lru_cache(None)
def pain(d, pen, far, armour):
    if isinstance(armour, tuple):
        return sum(s * hurt(d, pen, a, far) for a, s in armour)
    return hurt(d, pen, armour, far)


class Shot:
    """a candidate: hits of the crowd, damage, penetration"""

    def __init__(self, hits, d, pen, far, **how):
        self.hits, self.d, self.pen, self.far, self.how = hits, d, pen, far, how

    def at(self, armour):
        p = pain(self.d, self.pen, self.far, armour)
        return [h * p for h in self.hits]


def of_gun(g):
    return Shot(g.hits, g.dmg, g.pen, g.far, clip=g.clip)


def ratio(a, others, armour):
    """per soldier: a / the best of the others"""
    return [v / max(o) for v, *o in zip(a.at(armour), *(b.at(armour) for b in others))]


def off(r, low, high):
    return sum(max(0, low - r[k], r[k] - high) for k in WHO)


def sizes(clip):
    out = {clip}
    for f in (1.2, 1.35, 1.5, 1.75, 2.0):
        n = clip * f
        out.add(int(round(n / 10) * 10 if n >= 60 else round(n / 5) * 5 if n >= 20 else max(clip + 1, round(n))))
    return sorted(n for n in out if n >= clip)


def spread(states, n):
    """the n best chains whose MK1 or MK2 differ"""
    out = {}
    for cost, path in states:
        out.setdefault((path[0].d, path[0].how["tu"], path[1].d), (cost, path))
    return list(out.values())[:n]


def solve(rows, c, classes, branches, chains=8):
    cls, dist, laser = classes[c], tiles(c), c in ("pistol", "rifle", "shotgun", "sniper", "heavy")
    mix = {d: worn(d) for d in (7, 45, 130, 145)}

    @functools.lru_cache(None)
    def build(b, mk, tu):
        w = rows[b, c, mk] | {"tu": str(tu) if b != "laser" else "", "hit": "50", "mag": ""}
        out, ammo, _ = x.scale_row(w, cls, branches[b], x.num(rows[b, "rifle", mk]["xd_dmg"]))
        return x.gen_comps(w | out | {"damage": 50, "suppression": 1, "cost": 1, "sort_order": 1}), ammo and ammo["shots"], out["armour_pen"]

    @functools.lru_cache(None)
    def hits(b, mk, tu, clip):
        return [xo_power.hits_per_turn(build(b, mk, tu)[0], clip, acc, t, dist) for t, acc in CROWD]

    def chain(b, first, keep):
        """beam over the three MKs; first(shot) -> cost of a MK1"""
        states = []
        for tu in RATES[b]:
            g, clip, pen = build(b, "1", tu)
            far, lo = xo_power.reach(g, dist)[0], 1
            if b == "division" and cls.get("floor_peer"):       # it replaces the vanilla v2 line
                lo = math.ceil(x.peer_stats(f"{cls['vanilla_peer']}_v2")["damage"] * 1.05 - 1e-9)
            base = int(cls["clip"])         # a new branch may start between the class's magazine and X-Division's
            for n in sorted({clip, base, x.rnd((clip + base) / 2)}) if b == "division" else sizes(clip)[:4] if b == "mag" else (clip,):
                for d in range(max(lo, 15), 130):
                    s = Shot(hits(b, "1", tu, n), d, pen, far, tu=tu, clip=n)
                    states.append((first(s) + 0.6 * abs(tu - RATES[b][0]) + 0.1 * abs(math.log2(n / clip)), (s,)))
        states = sorted(states, key=lambda s: s[0])[:keep * 3]
        for mk in ("2", "3"):
            nxt, day = [], 145 if b == "mag" or mk == "3" and b == "pulse" else 130 if b == "pulse" or mk == "3" else 45
            for cost0, path in states:
                q = path[-1]
                tu0, clip0 = q.how["tu"], q.how["clip"]
                moves = [(tu0, n) for n in sizes(clip0)] + [(round(tu0 * f, 2), clip0) for f in (0.96, 0.92, 0.88, 0.84)]
                for tu, clip in moves:
                    g, _, pen = build(b, mk, tu)
                    if clip < max(m["Shots"] for m in x.val(g["GCAbilityDefinitions"])):
                        continue
                    h = hits(b, mk, tu, clip)
                    felt = mean([a / v for a, v in zip(h, q.hits)])
                    if felt > 1.24:
                        continue
                    price = 8 * max(0, x.FELT - felt) + 0.05 * math.log2(clip / clip0) + (0.02 if mk == "2" and tu != tu0 else 0) + \
                        (0.03 if mk == "3" and tu == tu0 else 0)
                    more = [a / v for a, v in zip(h, q.hits)]
                    arms = (0, thick(day), mix[day])
                    was = [pain(q.d, q.pen, q.far, a) for a in arms]
                    for d in range(q.d + 1, int(q.d * 1.22) + 2):
                        up = [pain(d, pen, q.far, a) / v for a, v in zip(arms, was)]
                        miss = sum(100 * max(0, 1 - more[k] * u, more[k] * u - FAIR_STEP + 0.005) for k in WHO for u in up)
                        if miss > 25:
                            continue
                        x3 = [m * up[2] for m in more]
                        nxt.append((cost0 + price + miss + sum(50 * max(0, LEAST - x3[k]) + 0.5 * abs(x3[k] - STEP_AIM[b]) for k in WHO)
                                    + abs(mean(x3) - STEP_AIM[b]) + abs(mean(more) * up[0] - STEP_AIM[b]),
                                    path + (Shot(h, d, pen, q.far, tu=tu, clip=clip),)))
            states, few = [], {}
            for s in sorted(nxt, key=lambda s: s[0]):       # different first and last guns, or the beam is one family
                k = (s[1][0].d, s[1][0].how["tu"], s[1][-1].d)
                if few.setdefault(k, 0) < 2 and len(states) < keep:
                    few[k] += 1
                    states.append(s)
        return states

    line = lambda g, n: [xo_power.hits_per_turn(g, n, acc, t, dist) for t, acc in CROWD]  # noqa: E731
    van = lambda b, mk: of_gun(Gun(*x.fair_gun(gun_row(rows, b, mk, c)), dist))  # noqa: E731
    old = [van("ballistic", "v1")] if gun_row(rows, "ballistic", "v1", c) else []

    def first_division(s):
        if not old:                     # minigun, cannon: no gun before them; keep the damage they have
            return 0.4 * abs(s.d - KEEP[c])
        r = ratio(s, old, mix[7])
        return 100 * off(r, 1.05, JUMP) + 100 * off(ratio(s, old, 0), 1.05, JUMP) + abs(mean(r) - FIRST_AIM["division"])
    best = None
    for cost_d, (d1, d2, d3) in spread(chain("division", first_division, 40), chains):
        have, cost, las = old + [d1], cost_d, {}
        before = old + [d1, d2]
        if laser:
            l0, l0b, most = van("laser", "v1"), van("laser", "v2"), None
            comps, was = [x.fair_gun(gun_row(rows, "laser", mk, c))[0] for mk in ("v1", "v2")], x.peer_stats(f"laser_{x.LINE_STEM[c]}")["damage"]
            now = LASER_CLIP[c]
            for n in sorted({now, x.rnd(now * 1.33), x.rnd(now * 1.67), now * 2}):
                h1 = line(comps[0], n)
                hit = next(d for d in range(20, 120) if min(ratio(Shot(h1, d, l0.pen, l0.far), have, 0)[k] for k in WHO) >= 0.995)
                price = max(0, hit / was - 1) + 0.12 * math.log2(n / now)
                if most is None or price < most[0]:
                    most = (price, n, hit, h1, line(comps[1], n))
            _, lclip, hit, h1, h2 = most
            l0, l0b, hit2 = Shot(h1, hit, l0.pen, l0.far, clip=lclip), Shot(h2, 0, l0b.pen, l0b.far, clip=lclip), x.rnd(hit * 1.15)
            l1, l2 = Shot(l0.hits, hit, l0.pen, l0.far, clip=l0.how["clip"]), Shot(l0b.hits, hit2, l0b.pen, l0b.far, clip=l0b.how["clip"])
            before += [l1, l2]
            g, _, pen = build("laser", "3", 1.0)
            h, far, opts = hits("laser", "3", 1.0, l0b.how["clip"]), xo_power.reach(g, dist)[0], []
            for d in range(hit2 - 3, hit2 + 15):
                s = Shot(h, d, l0b.pen, far)
                opts.append((sum(100 * off(ratio(s, [l2], a), 1.0, FAIR_STEP - 0.005) for a in (0, thick(130), mix[130])) + abs(mean(ratio(s, [l2], 0)) - 1.15)
                             + 100 * off(ratio(s, before, 0), 1.0, JUMP) + (0 if d > hit2 else 0.1), d, s))
            o = min(opts, key=lambda o: o[0])
            cost, las, l3 = cost + o[0], {"v1": hit, "v2": hit2, "3": o[1], "clip": lclip}, o[2]
        cost += 100 * off(ratio(d3, before, mix[130]), 1.0, JUMP)
        tier1 = before + [d3] + ([l3] if laser else [])

        def first_pulse(s):
            r = ratio(s, tier1, 0)
            return 100 * off(r, x.FAIR_MK1[0], x.FAIR_MK1[1]) + 30 * off(ratio(s, tier1, mix[130]), 0.93, JUMP) + abs(mean(r) - FIRST_AIM["pulse"])
        for cost_p, pulse in spread(chain("pulse", first_pulse, 30), 4):
            def first_mag(s, pulse=pulse):
                r = ratio(s, tier1, 20)
                return 100 * off(r, x.FAIR_MK1[0], JUMP) + 100 * off(ratio(s, pulse[:2], 20), 1.0, 9) + abs(mean(r) - FIRST_AIM["mag"]) + \
                    100 * off(ratio(s, tier1 + list(pulse[:2]), mix[145]), 0, JUMP) + 2 * max(0, 1 - mean(ratio(s, pulse[:2], mix[145])))
            for cm, m in chain("mag", first_mag, 30):
                cost_m = cm + 100 * off(ratio(pulse[2], [m[2]], 0), 1.0, 9) + 100 * off(ratio(m[2], [pulse[2]], 20), 1.0, 9)
                total = cost + cost_p + cost_m
                if best is None or total < best[0]:
                    best = (total, (cost_d, cost - cost_d, cost_p, cost_m), {"division": (d1, d2, d3), "pulse": pulse, "mag": m}, las)
    return best


def tune(classes, write):
    weapons = x.read_csv("weapons.csv")
    rows = {(w["branch"], w["class"], w["mk"]): w for w in weapons if w["source"] == "xdivision"}
    ammo = x.read_csv("ammo.csv")
    cl, br = x.by_key(x.read_csv("classes.csv"), "class"), x.by_key(x.read_csv("branches.csv"), "branch")
    for c in classes:
        cost, parts, sol, las = solve(rows, c, cl, br)
        print(f"{c}: cost {cost:.2f} (" + " ".join(f"{p:.2f}" for p in parts) + ")")
        for b, guns in sol.items():
            print(f"   {b:9}" + "   ".join(f"MK{i} hit {g.d} tu {g.how['tu']} mag {g.how['clip']}" for i, g in enumerate(guns, 1)))
            for i, g in enumerate(guns, 1):
                rows[b, c, str(i)].update(hit=str(g.d), tu=str(g.how["tu"]), mag=str(g.how["clip"]))
        if las:
            print(f"   laser    {las}")
            rows["laser", c, "3"]["hit"] = str(las["3"])
            stem = f"laser_{x.LINE_STEM[c]}"
            for mk, wid in (("v1", stem), ("v2", stem + "_v2")):
                w = next((r for r in weapons if r["source"] == "firefight" and r["id"] == wid), None)
                if not w:
                    v1 = next(i for i, r in enumerate(weapons) if r["source"] == "firefight" and r["id"] == stem)
                    w = dict.fromkeys(weapons[v1], "") | {k: weapons[v1][k] for k in ("source", "owner", "branch", "tier", "class")} | {"id": wid}
                    weapons.insert(v1 + 1, w)
                w["damage"] = str(las[mk]) if las[mk] != x.peer_stats(wid)["damage"] else ""
                w["notes"] = w["notes"] or "ladder pass: damage only, so that Laser is no step back from Division"
            a = next((r for r in ammo if r["source"] == "firefight" and r["id"] == stem), None)
            if not a:
                at = max(i for i, r in enumerate(ammo) if r["source"] == "firefight" and r["branch"] == "laser")
                a = dict.fromkeys(ammo[at], "") | {k: ammo[at][k] for k in ("source", "owner", "branch", "notes")} | {"id": stem}
                ammo.insert(at + 1, a)
            a["shots"] = str(las["clip"])
    if write:
        x.write_csv("ammo.csv", ammo, x.header_of("ammo.csv"))
        x.write_csv("weapons.csv", weapons, x.header_of("weapons.csv"))
        print("written; now `xo_gen.py scale --write`")
