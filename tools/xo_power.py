"""xo_power: the one measure of a gun, shared by xo_gen.py (balance of our guns) and xo_crews.py (bands of the crews).

Expected damage per turn of one shooter over TURNS turns: best mix of fire modes, standing still, target in the open.
A cast needs all its rounds in the clip (FirearmAbility), a reload costs its TU and fills the clip; the fight starts with a
full clip. A built-in magazine (GCItemMeta `Integrated`: turrets, droid and mech guns) cannot be changed in the field, because its
owner carries no spare clips: it has to last. Damage spreads evenly over 50-150 %, armour is not worn down, every hit loses (armour - penetration).

A gun is {component type: component} as in the resolved template, so both tools can pass theirs. Hits and damage per hit are
independent, so damage = hits_per_turn(...) * hurt(...): whoever solves for damage needs the slow half only once.
"""
from functools import lru_cache

TURNS = 5


def value(gun, kind):
    return gun[kind]["_val"] if kind in gun else 0


def reach(gun, tiles):
    """(factor beyond LongRange on hit chance and damage, flat bonus inside ShortRange in per cent)"""
    far = 1 - min(1, max(0, round(tiles - value(gun, "LongRange"))) * value(gun, "LongRangeBonus"))
    return far, max(0, value(gun, "ShortRange") - (tiles - 1)) * value(gun, "ShortRangeBonus") * 100


def hurt(damage, penetration, armour, far=1.0):
    """Mean damage of one hit."""
    armour = max(0, armour - penetration)
    return sum(max(0, damage * (0.5 + i / 100) * far - armour) for i in range(101)) / 101


def casts(gun, acc, tu, tiles):
    """((TU, rounds, expected hits), ...) of every fire mode."""
    far, near = reach(gun, tiles)
    out, keep = [], 1 - value(gun, "Recoil")
    for mode in gun.get("GCAbilityDefinitions", {}).get("$content", []):
        cost = mode.get("AbsoluteCostTimeUnits") or mode.get("PercentageCostTimeUnits", 0) * tu / 100
        if "Shots" in mode and cost:
            hits = sum(min(100, max(0, (acc * mode["Accuracy"] / 100 * keep ** i + near) * far)) / 100 for i in range(mode["Shots"]))
            out.append((cost, mode["Shots"], hits * value(gun, "Pellets")))
    return tuple(out)


@lru_cache(None)
def sustained(modes, tu, clip, reload_tu, turns=TURNS):
    """Mean yield per turn of the best play; modes = (TU, rounds, yield)."""
    if turns > 1 and clip >= turns * max((int(tu // cost) * rounds for cost, rounds, _ in modes), default=0) * 2:
        return sustained(modes, tu, clip, reload_tu, 1)         # this clip cannot run dry: every turn is the same
    @lru_cache(None)
    def go(turn, left, ammo):
        if turn == turns:
            return 0
        best = go(turn + 1, tu, ammo)
        for cost, rounds, gain in modes:
            if cost <= left and rounds <= ammo:
                best = max(best, gain + go(turn, left - cost, ammo - rounds))
        return max(best, go(turn, left - reload_tu, clip)) if ammo < clip and 0 < reload_tu <= left else best
    return go(0, tu, clip) / turns


def hits_per_turn(gun, clip, acc, tu, tiles):
    return sustained(casts(gun, acc, tu, tiles), tu, clip, 0 if built_in(gun) else value(gun, "ReloadCost"))


def built_in(gun):
    return "Integrated" in str(gun.get("GCItemMeta", {}).get("$content", ""))


def damage_per_turn(gun, clip, acc, tu, tiles, armour):
    return hits_per_turn(gun, clip, acc, tu, tiles) * hurt(value(gun, "Damage"), value(gun, "ArmourPenetration"), armour, reach(gun, tiles)[0])
