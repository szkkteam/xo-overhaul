#!/usr/bin/env python3
"""xo_fire: builds the strikes and clouds of slice 8 from balance/strikes.csv and balance/clouds.csv, and checks the chain.

  python tools/xo_fire.py gen <mod> [--dry]   write the templates
  python tools/xo_fire.py check <mod>         every strike from the item to its last blast, every cloud; then broken chains that must be caught

A strike: item (blast 0.6, one tile) -> mark (countdown 1) -> shells (countdown `delay`, blast, gone). The zone blueprint is made here
and laid by the code (docs/design/slice-8-handoff/strikes.md). Why it is built like this: docs/design/slice-8-handoff/scouts.md, section B.
"""
import argparse
import copy
import json
import math
import sys
from pathlib import Path

from xo_gen import FMAX, VANILLA, comp, doc, no_loc, read_csv, recovered, resolve, rng, stores, tref

ROOT = Path(__file__).resolve().parents[1]
EFFECT = "blueprints/common/common/simple/effect/environmental/"
MINE = EFFECT + "strike/"
SMOKE_PRIORITY = 105        # the highest of vanilla's gases (poison)
MORALE = 36                 # the game never applies `morale`; only the AI reads it. Above 40 it thinks nobody may stop there (scouts.md B)
INF = float("inf")
PRE = "GC-::-effects/environmental/"
FX = "GC-::-effects/xo_strike/xo_strike_"          # art/xo_slice8_fx; all four draw per footprint tile, a plain prefab would lie on the blast's centre
LOOK = {"mark": PRE + "smoke.prefab", "zone": FX + "zone.prefab", "zone_alien": FX + "column.prefab", "shell": FX + "ring.prefab", "lance": FX + "lance.prefab"}
EXPLODE = "GC-::-sfx/weapon/explode/"

# id in strikes.csv -> stem of its blueprints, blast effect, research
STRIKES = {
    "xo_marker_artillery": ("artillery", "grenade_frag", "xo_fs_artillery"),
    "xo_marker_battery": ("battery", "rocket_plasma", "xo_fs_heavy_battery"),
    "xo_marker_strafe": ("strafe", "grenade_frag", None),
    "xo_marker_bomb": ("bomb", "grenade_fusion", None),
    "xo_vehicle_mortar": ("mortar", "grenade_launcher", "xo_fs_heavy_battery"),
    "alien_beacon": ("lance", "alien_grenade_advanced", None),
}
WORD = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}


# ---------------------------------------------------------------- pieces
def spawn(ref, chance=100, quantity=None, worth=0.0, air=False, slide=False):
    return {"Chance": chance, "Quantity": {"Value": quantity or 0, "IsSet": quantity is not None}, "Template": tref(f"GC-::-{ref}.json"),
            "SpawnStyles": {"Value": ["SpawnAsGas"] + (["CanSpawnOnImpassableWater", "CanSpawnInMidAir"] if air else []) + (["SearchNeighboursForSpace"] if slide else []), "IsSet": True}, "AIWorth": float(worth)}


def hurt(kind, **fields):
    d = {"damageType": kind, "direct": 0.0, "stun": 0.0, "morale": 0.0, "suppression": 0.0, "empDamage": 0.0, "armour": 0.0, "scale": 1.0,
         "damageLocation": {"Value": None, "IsSet": False}, "gibs": "Allow", "destroyedItemsOnDeath": False, "spawnOnImpact": None}
    return {**d, **{k: float(v) if not isinstance(v, (str, dict)) else v for k, v in fields.items()}}


def blast(radius, damage, prefab, spawns=()):
    return {"Target": "Effect", "Damage": {"explosion": None, "explosionRange": float(radius), "explosionForce": 500.0 if damage["direct"] else 0.0,
            "explosionPrefab": tref(EXPLODE + prefab + ".prefab") | {"$t": "ar_GameObject"} if prefab else {"descriptor": None, "$t": "ar_GameObject"},
            "damage": damage, "spawnInExplosion": list(spawns), "$t": "89"}, "Origin": None, "$t": "125"}


GONE = {"Target": "Effect", "$t": "126"}


def after(rounds, handlers):
    return {"Trigger": [{"IsModifiedByMissionTimersCampaignSetting": False, "StartOfTurn": False, "Countdown": int(rounds), "$t": "124"}], "Handler": handlers, "$t": "129"}


def inside(when, damage):
    return {"Trigger": [{"Trigger": when, "$t": "135"}], "Handler": [{"Target": "Target", "Damage": damage | {"$t": "90"}, "Origin": None, "$t": "125"}], "$t": "129"}


def look(prefab):
    return {"value": prefab, "addColliders": False, "dontInstantiate": False, "pool": False, "$t": "Prototype"}


def light(radius):
    return [{"_min": 0.0, "_val": 360.0, "_max": 360.0, "$t": "LightAngle"}, {"_min": 255.0, "_val": 255.0, "_max": 255.0, "$t": "LightIntensity"},
            {"_min": 2.0, "_val": float(radius), "_max": 64.0, "$t": "LightRange"}]


def bare(name, blocks, prefab, more=()):
    """An effect without Priority: smoke cannot erase it, it erases nothing, and it shares its tile (ExplosionDamage.SpawnExplosionEffects)."""
    return doc("GC-::-masters/blueprints/simple/minimal.json", name, [comp("EnvironmentEffect", blocks), {"Active": {"_components": []}, "Disabled": {"_components": []},
               "$t": "EnvironmentEffectState", "$state": "Active"}, comp("GameLogic", "EnvironmentEffect"), comp("Taxonomy", "simple/environment_effect"), look(prefab)] + list(more))


def fixed(t, v):
    return {"_min": float(v), "_val": float(v), "_max": float(v), "$t": t}


def vector(radius, spawns):
    return {"Range": float(radius), "Force": 500.0, "NonDestructive": True, "SpawnOnExplosion": spawns, "$t": "DamageVector",
            "$valuetype": "Xenonauts.GroundCombat.Components.DamageVectorComponent+ExplosionVector"}


# ---------------------------------------------------------------- strikes
def num(r, k):
    return float(r[k] or 0)


def zone_light(r):
    """Only the zone shines: a shell can be dropped on a blocked tile, the zone always exists. One tile beyond the edge, never under 3."""
    return max(3, (int(num(r, "shells")) // 2 if r["shape"] == "line" else num(r, "zone")) + 1)


def strike_files(r):
    stem, boom, _ = STRIKES[r["id"]]
    alien, delay, n = r["side"] == "alien", int(num(r, "delay")), int(num(r, "shells"))
    line, area, out = r["shape"] == "line", num(r, "area"), {}
    first = delay + 1 if alien else delay       # the beacon has no mark: its shell lies there from the throw on and counts that round end too
    pen = [fixed("ArmourPenetration", num(r, "penetration"))]
    dmg = hurt(r["type"], direct=num(r, "damage"), suppression=num(r, "suppression"), armour=num(r, "armour"), empDamage=num(r, "emp"))
    fall = [after(first, [blast(num(r, "blast"), dmg, boom), GONE])]
    out[f"xo_zone_{stem}"] = bare(f"xo_zone_{stem}", [inside("EndInside", hurt("default", morale=MORALE)), after(first, [GONE])],
                                  LOOK["zone_alien" if alien else "zone"], light(zone_light(r)))
    if alien:
        out["xo_shell_lance"] = bare("xo_shell_lance", fall, LOOK["lance"], pen)
        return out
    single = line or n == 1
    out[f"xo_shell_{stem}"] = bare(f"xo_shell_{stem}", fall, LOOK["shell"], pen + ([] if single else [comp("Priority", 1001.0)]))
    if line:            # the code lays zone and shells along the line at the end of the round
        out[f"xo_mark_{stem}"] = bare(f"xo_mark_{stem}", [after(1, [GONE])], LOOK["mark"])
        return out
    for k in range(2, n + 1):       # same shell, its own priority: one entity per shell, never two on one tile
        out[f"xo_shell_{stem}_{k}"] = doc(f"GC-::-{MINE}xo_shell_{stem}.json", f"xo_shell_{stem}_{k}", [comp("Priority", 1000.0 + k)])
    names = [f"xo_shell_{stem}"] + [f"xo_shell_{stem}_{k}" for k in range(2, n + 1)]
    # the first tile of a blast's list always gets a spawn: the dud takes it, so that every shell falls at random
    entries = [spawn(MINE + "xo_shell_none", quantity=1)] + [spawn(MINE + s, quantity=2) for s in names]
    out[f"xo_mark_{stem}"] = bare(f"xo_mark_{stem}", [after(1, [blast(area, hurt("kinetic"), None, entries), GONE])], LOOK["mark"])
    return out


def planes(kind):
    """Who flies this strike (balance/air_aircraft.csv); the H4 versions go under the name of the plain one."""
    names = [r["name"] for r in read_csv("air_aircraft.csv") if r["strike"] == kind and not r["id"].endswith("_hp4")]
    return ", ".join(n for n in dict.fromkeys(names))


def strike_text(r):
    n, per, late = int(num(r, "shells")), int(num(r, "per_mission")), int(num(r, "delay"))
    when = {1: "one round later", 2: "two rounds later"}[late]
    come = {"xo_marker_artillery": f"up to {WORD[n]} shells land in it, each about as strong as a grenade",
            "xo_marker_battery": f"up to {WORD[n]} heavy shells land in it and break walls and roofs",
            "xo_marker_strafe": f"a fighter fires along a line of {WORD[n]} tiles, from you through the marker. It pins what it does not kill",
            "xo_marker_bomb": f"up to {WORD[n]} bombs land in it",
            "xo_vehicle_mortar": f"up to {WORD[n]} shells land in it"}[r["id"]]
    head = {"xo_vehicle_mortar": "Fires a marker round in a high arc.", "xo_marker_strafe": "Throw it where the fighter should fire.",
            "xo_marker_bomb": "Throw it where the bombs should fall."}.get(r["id"], "Throw it where the shells should fall.")
    limit = {"xo_marker_artillery": f"It can fire {WORD[per]} strikes per mission.", "xo_marker_battery": "It can fire one strike per mission.",
             "xo_vehicle_mortar": f"It carries {WORD[per]} rounds per mission."}.get(r["id"], f"One pass per mission. One of these planes must be kept over the site: {planes('guns')}. Send it separately from the dropship."
             if r["id"] == "xo_marker_strafe" else f"One pass per mission. One of these planes must be kept over the site: {planes('bombs')}. Send it separately from the dropship.")
    return (f"{head} The danger zone lights up at the end of the round, and at the end of the round {when} {come}.\n\nAnybody in the zone can be hit, friend or foe. It is best for driving the enemy out of cover. "
            f"The strike comes even if the caller dies. Its kills count for nobody. {limit}").strip().replace("at the end of the round one round later", "one round later").replace("at the end of the round two rounds later", "two rounds later")


def in_shop(text):
    """The workshop panel cuts a text after 7 lines (python tools/xo_lines.py _xo_next): no blank line there."""
    return text.replace("\n\n", " ")


GRENADE = "GC-::-masters/item/grenade_gas.json"
SMALL = "ExcludeFromBaseStoresSell,Transferable"
GIVEN = "ExcludeFromArmory,ExcludeFromBaseStoresSell,ExcludeFromBaseStoresTransfer"


def hand_item(i, name, text, picture, vec, extra=(), model="grenade_smoke", wid="grenade_smoke", weight=None):
    return doc(GRENADE, i, no_loc(GRENADE) + [comp("Name", name), comp("Description", text), comp("Portrait", picture), rng(0) | {"$t": "Damage"}, rng(0) | {"$t": "StunDamage"}, comp("DamageType", "gas"), vec,
               look(f"GC-::-item/weapon/{model}.prefab") | {"dontInstantiate": True}, recovered(f"ST-::-item/weapon/{i}.json"), comp("WeaponID", wid),
               comp("GCItemMeta", "CannotBeActive,NonDestructiveExplosion"), comp("TooltipReference", "NL-::-ui/tooltip/item/weapon/tooltip_grenade_gas_smoke.prefab") | {"$valuetypekey": "ar_GameObject"}]
               + ([{"_min": 0.0, "_val": float(weight), "_max": float(weight), "$t": "Weight"}] if weight else []) + list(extra))


def st_item(parent, i, name, order, meta, extra=()):
    return doc(parent, i, no_loc(parent) + [comp("Name", name), comp("SortOrder", float(order)), comp("SItemMeta", meta)] + list(extra))


def junk(i):        # what vanilla's alien grenades leave behind: alloys and the thing itself
    a, b = recovered("ST-::-item/alloys.json")["$content"], recovered(f"ST-::-item/weapon/{i}.json")["$content"]
    return comp("RecoveredItems", a + b)


ALIEN = "GC-::-masters/item/alien_grenade.json"


def alien_item(i, name, picture, model, wid, vec, extra=()):
    return doc(ALIEN, i, no_loc(ALIEN) + [comp("Name", name), comp("Portrait", picture), rng(0) | {"$t": "Damage"}, vec, look(f"GC-::-item/weapon/{model}.prefab") | {"dontInstantiate": True}, junk(i), comp("WeaponID", wid),
               comp("GCItemMeta", "CannotBeActive,NonDestructiveExplosion")] + list(extra))


def beacon_text(r):
    """`delay` = turns of our own between the throw and the lance. Humans can neither hold nor throw it (masters/item/alien_grenade)."""
    n = int(num(r, "delay"))
    return (f"Calls an alien lance down on the marked tiles: they glow violet, and we have {'one turn' if n == 1 else f'{n} turns'} to leave them. "
            "We cannot use a captured one, but our scientists can learn from it how to build markers of our own.")


def beacon(text):
    """Cannot be used by the AI in rounds 1 and 2: its throw has no worth until the item itself has counted two round ends (enemies.md 2)."""
    throw = copy.deepcopy(resolve(ALIEN)["GCAbilityDefinitions"])
    asleep = copy.deepcopy(throw)
    asleep["$content"][0]["ImportanceScale"] = 0.0
    return alien_item("alien_beacon", "Lance Beacon", "GC-::-ui/item/weapon/alien_beacon.png", "alien_grenade_advanced", "alien_grenade_gas",
                      vector(0.6, [spawn(MINE + "xo_shell_lance", worth=100)]),
                      [comp("Description", text), asleep, comp("EnvironmentEffect", [after(2, [{"Target": throw, "$t": "123"}])]), {"Active": {"_components": []}, "Disabled": {"_components": []},
                       "$t": "EnvironmentEffectState", "$state": "Active"}, comp("GameLogic", "EnvironmentEffect"), {"_min": 0.0, "_val": 10.0, "_max": FMAX, "$t": "LongRange"}, {"_min": 0.0, "_val": 10.0, "_max": FMAX, "$t": "ShortRange"}])


# ---------------------------------------------------------------- engineering
def cash(c):
    return {"Operator": "All", "Number": 0, "selector": {"Player": "xenonauts", "$t": "PlayerSe"}, "prerequisites": [{"value": float(c), "Variant": "Cost", "$t": "CashPq"}], "Variant": "Cost", "$t": "ADelegatePq"}


def mats(items):
    return {"Operator": "All", "Number": 0, "selector": {"Target": None, "$t": "MyGeoBaseSe"}, "prerequisites": [
        {"Quantity": int(n), "Item": tref(f"ST-::-{i}.json"), "Consumes": True, "SlotType": stores(), "Variant": "Cost", "$t": "ItemsPq"} for i, n in items], "Variant": "Cost", "$t": "ADelegatePq"}


def gate(p):
    return {"Project": tref(f"ST-::-projects/research/{p}.json"), "Status": "Finished", "Variant": "Unlocks", "$t": "ProjectPq"}


def here(item, n):
    return {"selector": {"Target": None, "$t": "MyGeoBaseSe"}, "effects": [{"Quantity": float(n), "Rounding": "None", "Item": tref(f"ST-::-{item}.json"), "SlotType": stores(), "$t": "DeltaItemEffect"}], "$t": "ADelegateEffect"}


def everywhere(item):
    return [{"selector": {"Group": "Xenonauts.Strategy.Components.GeoBaseGroup", "$t": "GEntitySe"}, "effects": [
                {"Quantity": INF, "Rounding": "None", "Item": tref(f"ST-::-{item}.json"), "SlotType": stores(), "$t": "DeltaItemEffect"}], "$t": "AManyDelegateEffect"},
            {"selector": {"Tag": "Xenonauts.Common.CampaignTag", "$t": "TaggedEntitySe"}, "effects": [
                {"Quantity": INF, "Item": tref(f"ST-::-{item}.json"), "SlotType": stores(), "$t": "AddItemToGeoBaseRequisitionEffect"}], "$t": "ADelegateEffect"}]


def build(i, name, text, price, items, research, effects, hours, dur, cat, order, picture):
    need = [cash(price)] + [gate(research)] + ([mats(items)] if items else [])
    return doc(f"ST-::-masters/projects/engineering/engineering_duration{dur}.json", i, [comp("LocalizableGUID", []), {"_min": 0.0, "_val": 0.0, "_max": float(hours), "$t": "ProgressPoints"},
               comp("Name", name), comp("Description", text), comp("Portrait", picture), comp("Prerequisites", need),
               {"TriggerEffects": {}, "EntryEffects": {"Finished": effects}, "ExitEffects": {}, "Prerequisites": {}, "State": "Setup", "$t": "ProjectFSM"},
               comp("SortCategoriesReference", [tref(f"ST-::-sort_categories/project/engineering/{cat}.json")]), comp("SortOrder", float(order))])


def pairs(s):
    return [tuple(x.split(":")) for x in s.split(";") if x]


# ---------------------------------------------------------------- clouds
# id -> priority, prefab
CLOUD = {"xo_smoke_dense": (101, "smoke_heavy"), "xo_smoke_thermal": (102, "smoke_heavy"), "xo_cloud_emp": (103, "stungas"),
         "xo_cloud_chem": (106, "poison"), "alien_cloud_acid": (107, "poison"), "alien_cloud_blood": (108, "stungas")}
FIELDS = {"direct": "direct", "stun": "stun", "suppression": "suppression", "emp": "empDamage", "armour": "armour"}
RB = ("Common.FSM.Systems.PhaseStepReport`2[[Xenonauts.GroundCombat.GCPhases+RoundBegin, Assembly-CSharp, Version=0.0.0.0, Culture=neutral, PublicKeyToken=null],"
      "[Common.FSM.Systems.Steps+End, Assembly-CSharp, Version=0.0.0.0, Culture=neutral, PublicKeyToken=null]]")


def cloud_file(r):
    prio, prefab = CLOUD[r["id"]]
    blocks = []
    for when, pre in (("Enter,Move", "enter_"), ("EndInside", "end_")):
        f = {FIELDS[k]: num(r, pre + k) for k in FIELDS}
        if any(f.values()):
            # Without a location the game rolls one and with it x0.5 to x1.5 (SingleTargetDamage.Apply); the texts promise the plain numbers.
            exact = {"damageLocation": {"Value": "everywhere", "IsSet": True}}
            if f["direct"]:
                exact["gibs"] = "Disallow"
            blocks.append(inside(when, hurt(r["type"], **f, **exact)))
    blocks.append({"Trigger": [{"Triggers": [RB], "$t": "131"}], "Handler": [{"ChanceToDissipate": num(r, "dissipate"), "$t": "127"}], "$t": "129"})
    return doc("GC-::-masters/blueprints/simple/effect/gas.json", r["id"], [comp("AccuracyReduction", num(r, "accuracy")), comp("EnvironmentEffect", blocks), comp("Priority", float(prio)), look(PRE + prefab + ".prefab")])


# id, name, cloud, research, price, items, order, picture, text
THROWN = [
    ("xo_grenade_smoke_dense", "Dense Smoke Grenade", "xo_smoke_dense", "xo_smoke_ladder", 5000, "", 17.1),
    ("xo_grenade_smoke_thermal", "Thermal Smoke Grenade", "xo_smoke_thermal", "xo_smoke_ladder", 9000, "item/alenium:2", 17.2),
    ("xo_grenade_chem", "Chemical Grenade", "xo_cloud_chem", "xo_chem_gas", 12000, "item/alenium:3", 17.3),
]
HEVY = [
    ("xo_hevy_smoke_dense", "HEVY Dense Smoke Rounds", "xo_smoke_dense", "xo_smoke_ladder", 7000, "", 294.55),
    ("xo_hevy_emp", "HEVY EMP Rounds", "xo_cloud_emp", "xo_emp_cloud", 15000, "item/alenium:4;item/alien_electronics:2", 294.7),
]
ROCKETS = [
    ("xo_vehicle_rocket_emp", "EMP Rocket Turret", "xo_cloud_emp", "xo_emp_cloud", 90000, "item/alloys:8;item/alenium:10;item/alien_electronics:4", 12.1, 3),
    ("xo_vehicle_rocket_chem", "Chemical Rocket Turret", "xo_cloud_chem", "xo_chem_gas", 90000, "item/alloys:8;item/alenium:14", 12.2, 2),
]
ALIENS = [("alien_grenade_acid", "Alien Acid Grenade", "alien_cloud_acid", 35), ("alien_grenade_blood", "Alien Blood Gas Grenade", "alien_cloud_blood", 35),
          ("alien_grenade_smoke", "Alien Smoke Grenade", "xo_smoke_dense", 25)]


def cloud_text(r, head, tail="", lands=False):
    """Every number comes from the row, and so does what protects against it: resistance 100 to `gas` on every machine, filters give the same type.
    Smoke only lowers the chance to hit (ProjectileConflict: 1 - the sum over the tiles), nobody loses sight. `lands`: say that a fresh cloud hits once (Enter)."""
    n, i = lambda k: f"{num(r, k):g}", r["id"]
    acc = num(r, "accuracy")
    left = [max(0, 100 - acc * k) / 100 for k in (1, 2, 3)]
    shots = f"Targets stay visible, but shots hit less often: x{left[0]:g} through one tile, x{left[1]:g} through two, x{left[2]:g} through three." if acc >= 20 else ""
    both = lambda k: f"{n('enter_' + k)} {'when it lands on somebody and ' if lands else ''}for every tile walked through it and {n('end_' + k)} for ending the turn inside"
    filters = " Gas filters and rebreathers protect against it, and machines are immune." if r["type"] == "gas" else ""
    body = {
        "xo_smoke_dense": f"{shots} Unlike ordinary smoke, it does not stun our own men." if not num(r, "end_stun") else shots,
        "xo_smoke_thermal": f"{shots} It also puts to sleep whoever stays inside, friend or foe: Stun {both('stun')}.{filters}",
        "xo_cloud_chem": f"Damage: {both('direct')}. Armour does not stop it.{filters or ' Only protection against chemicals does.'} It does not tell friend from foe.",
        "xo_cloud_emp": f"It burns out machines, whatever their armour. Damage: {both('emp')}. Living things feel nothing. Our own vehicles and droids are machines too.",
        "alien_cloud_acid": f"It eats armour: {both('armour')}, besides a little damage to the wearer. Gas filters do not help.",
        "alien_cloud_blood": f"Whoever breathes it cowers. Suppression: {both('suppression')}.{filters}",
    }[i]
    return " ".join(x for x in (head, body, tail, "A new cloud replaces a weaker one.") if x)


def standard_name(i):
    return i.replace("xo_vehicle_", "xo_")


def vehicle_ammo(i, name, parent, shots, vec, text, standard):
    ref = f"GC-::-item/ammo/{parent}.json"
    return doc(ref, i, no_loc(ref) + [comp("Name", name + " Ammo"), comp("Description", text), comp("AmmoStandard", standard), fixed("DamageModifier", 0), vec, {"_min": 0.0, "_val": float(shots), "_max": float(shots), "$t": "Shots"}, recovered(f"ST-::-item/ammo/{i}.json")])


def files():
    out = {}
    gc, st = "template/groundcombat/", "template/strategy/"
    eng, wp, am = st + "projects/engineering/", "item/weapon/", "item/ammo/"
    pic = lambda p: f"GC-::-ui/item/weapon/{p}.png"
    mounted = lambda i: [comp("Portrait", pic("vehicle/" + i)), comp("Silhouette", pic(f"vehicle/{i}_mask"))]
    strikes, clouds = {r["id"]: r for r in read_csv("strikes.csv")}, {r["id"]: r for r in read_csv("clouds.csv")}
    assert set(strikes) == set(STRIKES), set(strikes) ^ set(STRIKES)
    assert set(clouds) == set(CLOUD), set(clouds) ^ set(CLOUD)
    dud = bare("xo_shell_none", [after(1, [GONE])], LOOK["zone"], [comp("Priority", 1100.0)])
    out[gc + MINE + "xo_shell_none.json"] = dud
    for i, r in strikes.items():
        for n, d in strike_files(r).items():
            out[gc + MINE + n + ".json"] = d
        stem, _, research = STRIKES[i]
        price, items = num(r, "cost"), pairs(r["items"] or "")
        if i == "alien_beacon":
            out[gc + wp + i + ".json"] = beacon(beacon_text(r))
            out[st + wp + i + ".json"] = st_item("ST-::-masters/items/grenade.json", i, r["name"], 103, "ExcludeFromArmory,Transferable,Sellable",
                                                      [comp("Description", beacon_text(r)), comp("SellPrice", 5000.0)])
            continue
        vec = vector(0.6, [spawn(MINE + f"xo_mark_{stem}", slide=True)])     # solid cover drops a mark (ExplosionDamage.cs:388): take the next free tile
        if i == "xo_vehicle_mortar":
            text, w = strike_text(r), "GC-::-item/weapon/vehicle_smokelauncher.json"
            shots = [m for m in copy.deepcopy(resolve(w)["GCAbilityDefinitions"]["$content"]) if m["FireMode"] == "aimed"]
            out[gc + wp + i + ".json"] = doc(w, i, no_loc(w) + [comp("Name", r["name"]), comp("Description", text), comp("CompatibleAmmo", ["xo_mortar"]), comp("Hands", "OffHand"), comp("GCAbilityDefinitions", shots),
                    rng(18) | {"$t": "LongRange"}, rng(0) | {"$t": "SuppressionDamage"}, recovered(f"ST-::-{wp}{i}.json")] + mounted(i))
            out[gc + am + i + ".json"] = vehicle_ammo(i, r["name"], "vehicle_smokelauncher", num(r, "per_mission"), vec, text, "xo_mortar")
            turret(out, st, i, r["name"], "ST-::-item/weapon/vehicle_smokelauncher.json", 20.1)
            out[eng + i + ".json"] = build(i, r["name"], "Produces one vehicle mortar with its rounds. It replaces the second weapon. " + in_shop(text), price, items, research,
                    [here(wp + i, 1)] + everywhere(am + i), 90, 2, "vehicles", 368.1, pic("vehicle/" + i))
            continue
        out[gc + wp + i + ".json"] = hand_item(i, r["name"], strike_text(r), pic(i), vec, weight=6 if i != "xo_marker_battery" else 10)
        order = {"artillery": 18.1, "battery": 18.2, "strafe": 18.3, "bomb": 18.4}[stem]
        out[st + wp + i + ".json"] = st_item("ST-::-masters/items/grenade.json", i, r["name"], order, SMALL if research else GIVEN)
        if research:
            out[eng + i + ".json"] = build(i, r["name"], "Produces one marker, used up when thrown. " + in_shop(strike_text(r)), price, items, research, [here(wp + i, 1)], 40, 0, "soldier_equipment", 280 + order, pic(i))
    for i, r in clouds.items():
        out[gc + EFFECT + i + ".json"] = cloud_file(r)
    cloud = lambda c, w=0.0: vector(num(clouds[c], "radius"), [spawn(EFFECT + c, worth=w, air=True)])
    # in a project the head follows "used up when ...", so it speaks of what was produced
    thrown = {"xo_smoke_dense": ". Black smoke, twice as thick as the ordinary kind.", "xo_smoke_thermal": ".", "xo_cloud_chem": " and leaves a burning cloud."}
    fired = {"xo_smoke_dense": " and lay dense smoke at a distance.", "xo_cloud_emp": " and leave a charged cloud."}
    for i, name, c, research, price, items, order in THROWN:
        text = cloud_text(clouds[c], {"xo_smoke_dense": "Black smoke, twice as thick as the ordinary kind.", "xo_smoke_thermal": "Warm smoke, as thick as dense smoke.", "xo_cloud_chem": "Leaves a burning cloud."}[c])
        out[gc + wp + i + ".json"] = hand_item(i, name, text, pic(i), cloud(c), wid="grenade_smoke" if "smoke" in i else "grenade_gas", model="grenade_smoke" if "smoke" in i else "grenade_gas")
        out[st + wp + i + ".json"] = st_item("ST-::-masters/items/grenade.json", i, name, order, SMALL)
        out[eng + i + ".json"] = build(i, name + "s (3)", f"Produces three {name}s. Each is used up when thrown" + thrown[c] + " " + cloud_text(clouds[c], "", lands=True), price, pairs(items), research, [here(wp + i, 3)], 30, 0, "soldier_equipment", 280 + order, pic(i))
    for i, name, c, research, price, items, order in HEVY:
        text = cloud_text(clouds[c], {"xo_smoke_dense": "Lays dense smoke at a distance.", "xo_cloud_emp": "Leaves a charged cloud."}[c])
        ref, pp = "GC-::-item/ammo/ballistic_grenadelauncher_smoke.json", f"GC-::-ui/item/ammo/{i}.png"
        out[gc + am + i + ".json"] = doc(ref, i, no_loc(ref) + [comp("Name", name), comp("Description", text), comp("Portrait", pp), cloud(c), recovered(f"ST-::-{am}{i}.json")])
        out[st + am + i + ".json"] = st_item("ST-::-masters/items/ammo/ammo_grenadelauncher.json", i, name, order + 706, SMALL, [{"_min": 1.0, "_val": 2.0, "_max": 2.0, "$t": "Weight"}])
        out[eng + i + ".json"] = build(i, name + " (3)", "Produces three magazines. They are used up when fired" + fired[c] + " " + cloud_text(clouds[c], "", lands=True), price, pairs(items), research, [here(am + i, 3)], 30, 0, "soldier_equipment", order, pp)
    for i, name, c, research, price, items, order, shots in ROCKETS:
        text = cloud_text(clouds[c], "Its rockets leave a cloud.", f"It holds {WORD[shots]} rockets per mission.")
        w, std = "GC-::-item/weapon/vehicle_rocket_standard.json", standard_name(i)
        # 26 time units, as the ordinary rocket turret has in the overhaul (vanilla: half of all)
        modes = [m | {"AbsoluteCostTimeUnits": 26, "PercentageCostTimeUnits": 0.0} for m in resolve(w)["GCAbilityDefinitions"]["$content"] if m["FireMode"] == "normal"]
        out[gc + wp + i + ".json"] = doc(w, i, no_loc(w) + [comp("Name", name), comp("Description", text), comp("CompatibleAmmo", [std]), comp("GCAbilityDefinitions", modes), rng(0) | {"$t": "Damage"},
                rng(0) | {"$t": "SuppressionDamage"}, {"_min": 0.0, "_val": 0.0, "_max": 100.0, "$t": "ArmourDestruction"}, recovered(f"ST-::-{wp}{i}.json")] + mounted(i))
        out[gc + am + i + ".json"] = vehicle_ammo(i, name, "vehicle_rocket_standard", shots, cloud(c), text, std)
        turret(out, st, i, name, "ST-::-item/weapon/vehicle_rocket_standard.json", order)
        out[eng + i + ".json"] = build(i, name, "Produces one turret for a vehicle, with its rockets. " + text, price, pairs(items), research, [here(wp + i, 1)] + everywhere(am + i), 90, 2, "vehicles", 368 + (order - 12) * 2, pic("vehicle/" + i))
    for i, name, c, worth in ALIENS:
        text = cloud_text(clouds[c], "An alien grenade that leaves a cloud.")
        out[gc + wp + i + ".json"] = alien_item(i, name, pic(i), "alien_grenade_gas", "alien_grenade_gas", cloud(c, worth), [comp("DamageType", "gas"), comp("Description", text)])
        out[st + wp + i + ".json"] = st_item("ST-::-masters/items/grenade.json", i, name, 102.1 + ALIENS.index((i, name, c, worth)) / 10, "ExcludeFromArmory,Transferable,Sellable,Junk", [comp("SellPrice", 5000.0)])
    out |= throws() | plasma_rounds()
    out["patches/xo_fire_ammo_standards.patch"] = {"$version": 1, "target": "data/groundcombat/enums/ammo_standards.json",
            "operations": [{"op": "add", "path": "/$content/-", "value": v} for v in ["xo_mortar"] + [standard_name(x[0]) for x in ROCKETS]]}
    return out


# A throw costs flat time units like every shot of ours: 51 % of our average recruit (60 TU), not of the 52 the guns use: with 27 he could throw twice a turn.
# The second throw comes at 62 TU.
# Aliens keep the 51 % of their own total, and so do the two grenades of the scripted tutorial (its rifles are pinned too).
THROW_TU, THROW_PCT, THROW_BASE = 31, 51.0, "masters/item/grenade"
PINNED = {"masters/item/alien_grenade": THROW_BASE, "item/weapon/grenade_smoke_tutorial": "item/weapon/grenade_smoke", "item/weapon/grenade_demolition_tutorial": "item/weapon/grenade_demolition"}


def throws():
    old = resolve(f"GC-::-{THROW_BASE}.json")["GCAbilityDefinitions"]
    assert [(a["$t"], a["AbsoluteCostTimeUnits"], a["PercentageCostTimeUnits"]) for a in old["$content"]] == [("101", 0, THROW_PCT)], "vanilla's throw has changed"
    at, rel = "/_components/<GCAbilityDefinitions>/$content/0/", lambda i, end: f"template/groundcombat/{i}{end}"
    out = {rel(THROW_BASE, ".patch"): {"$version": 1, "target": rel(THROW_BASE, ".json"), "operations": [
        {"op": "test", "path": at + "PercentageCostTimeUnits", "value": THROW_PCT}, {"op": "replace", "path": at + "PercentageCostTimeUnits", "value": 0.0},
        {"op": "replace", "path": at + "AbsoluteCostTimeUnits", "value": THROW_TU}]}}
    for i, up in PINNED.items():
        out[rel(i, ".patch")] = {"$version": 1, "target": rel(i, ".json"), "operations": [
            {"op": "test", "path": "/Parent/$content", "value": f"GC-::-{up}.json"}, {"op": "add", "path": "/_components/-", "value": copy.deepcopy(old)}]}
    return out


def plasma_rounds():
    """In combat vanilla calls tier 3 "HEVY Fusion Rounds", like tier 4; in the stores it is "HEVY Plasma Rounds". The wrong name's translation goes."""
    rel, at = "template/groundcombat/item/ammo/ballistic_grenadelauncher_tier3", "/_components/<LocalizableGUID>/$content/0"
    return {rel + ".patch": {"$version": 1, "target": rel + ".json", "operations": [
        {"op": "test", "path": at + "/GUID", "value": "1d56c711-6293-425e-8e6e-c83e051ce15c"}, {"op": "remove", "path": at},
        {"op": "replace", "path": "/_components/<Name>/$content", "value": "HEVY Plasma Rounds"}]}}


def throw_cost(w, ref):
    """(flat, percent) of the plain throw of an item as the game sees it, patches included; None = it has no such throw"""
    while ref:
        rel = "template/groundcombat/" + ref.split("-::-", 1)[1]
        d, p = w.raw(rel), w.raw(rel.removesuffix(".json") + ".patch")
        if d is None:
            return None
        own = [copy.deepcopy(c) for c in d["asset"]["_components"] if c["$t"] == "GCAbilityDefinitions"]
        for o in (p or {}).get("operations", []):
            if o["op"] == "add" and isinstance(o["value"], dict) and o["value"].get("$t") == "GCAbilityDefinitions":
                own = [o["value"]]
            elif o["op"] == "replace" and "/<GCAbilityDefinitions>/$content/0/" in o["path"]:
                own[0]["$content"][0][o["path"].rsplit("/", 1)[1]] = o["value"]
        if own:
            return next(((a["AbsoluteCostTimeUnits"], a["PercentageCostTimeUnits"]) for a in own[0]["$content"] if a["$t"] == "101"), None)
        ref = (d["asset"].get("Parent") or {}).get("$content")


def check_throws(w):
    """every grenade, marker and beacon. A mod whose list has no throw patch is older than the change"""
    listed = w.base / ".xo_fire.json"
    if not listed.exists() or f"template/groundcombat/{THROW_BASE}.patch" not in listed.read_text(encoding="utf-8"):
        return []
    errs, seen = [], 0
    for i in sorted({f.stem for b in (VANILLA, w.base) for f in (b / "template/groundcombat/item/weapon").glob("*.json")}):
        cost = throw_cost(w, f"GC-::-item/weapon/{i}.json")
        if cost:
            seen += 1
            want = (0, THROW_PCT) if i.startswith("alien_") or f"item/weapon/{i}" in PINNED else (THROW_TU, 0)
            if cost != want:
                errs.append(f"{i}: a throw costs {cost[0]} + {cost[1]:g} %, must be {want[0]} + {want[1]:g} %")
    return errs + ([] if seen > 25 else [f"only {seen} thrown items found"])


def turret(out, st, i, name, parent, order):
    out[st + f"item/weapon/{i}.json"] = st_item(parent, i, name, order, SMALL, [tref(f"ST-::-item/ammo/{i}.json") | {"$valuetypekey": "ar_Template", "$t": "DefaultAmmo"},
            comp("IgnoredValidators", ["Common.Validation.TemplateValidators.TemplateParentValidator"])])
    out[st + f"item/ammo/{i}.json"] = doc("ST-::-masters/items/ammo/ammo.json", i, no_loc("ST-::-masters/items/ammo/ammo.json") + [comp("Name", name + " Ammo"), {"_min": 1.0, "_val": 2.0, "_max": 2.0, "$t": "Weight"}])


def cmd_gen(a):
    base, out = ROOT / "mods" / a.mod, files()
    changed = [p for p, d in out.items() if not (base / p).exists() or json.loads((base / p).read_text(encoding="utf-8")) != d]
    listed = base / ".xo_fire.json"
    old = json.loads(listed.read_text(encoding="utf-8")) if listed.exists() else []
    gone = [p for p in old if p not in out and (base / p).exists()]
    if not a.dry:
        for p in changed:
            (base / p).parent.mkdir(parents=True, exist_ok=True)
            (base / p).write_text(json.dumps(out[p], indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        for p in gone:
            (base / p).unlink()
        listed.write_text(json.dumps(sorted(out), indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(out)} files, {len(changed)} changed, {len(gone)} no longer made{' (dry run)' if a.dry else ''}")
    return 0


# ---------------------------------------------------------------- the check: reads the files as they are, not what gen would write
class World:
    def __init__(self, mod, put=None):
        self.base, self.put = ROOT / "mods" / mod, dict(put or {})

    def raw(self, rel):
        if rel in self.put:
            return self.put[rel]
        for b in (self.base, VANILLA):
            if (b / rel).exists():
                return json.loads((b / rel).read_text(encoding="utf-8-sig"))

    def get(self, ref):
        """{$t: component} with parents, or None when a file of the chain is missing."""
        code, rest = ref.split("-::-", 1)
        d = self.raw("template/" + {"GC": "groundcombat", "ST": "strategy"}[code] + "/" + rest)
        if d is None:
            return None
        a, up = d["asset"], {}
        if a.get("Parent"):
            up = self.get(a["Parent"]["$content"])
            if up is None:
                return None
        return {**up, **{c["$t"]: c for c in a["_components"]}}


def blocks_of(c):
    count, blasts, danger, gone = [], [], [], False
    for b in c["EnvironmentEffect"]["$content"]:
        for t in b["Trigger"]:
            if t["$t"] == "124":
                count.append((t["Countdown"], t["StartOfTurn"], b["Handler"]))
        for h in b["Handler"]:
            if h["$t"] == "126" and count and b["Handler"] is count[-1][2]:
                gone = b["Handler"][-1] is h
            elif h["$t"] == "125" and h["Damage"]["$t"] == "89":
                blasts.append(h["Damage"])
            elif h["$t"] == "125" and b["Trigger"][0]["$t"] == "135":
                danger.append(h["Damage"])
    return count, blasts, danger, gone


def check_effect(w, ref, delay, errs, lit=0):
    c = w.get(ref)
    if c is None:
        errs.append(f"{ref}: file or parent missing")
        return None
    count, blasts, danger, gone = blocks_of(c)
    if len(count) != 1 or count[0][1]:
        errs.append(f"{ref}: needs exactly one countdown at round end, has {len(count)}")
    elif count[0][0] != delay:
        errs.append(f"{ref}: counts {count[0][0]} rounds, the table says {delay}")
    if not gone:
        errs.append(f"{ref}: does not remove itself at the end")
    shine = [c.get(k, {}).get("_val", 0) for k in ("LightRange", "LightIntensity", "LightAngle")]
    if lit and shine != [lit, 255, 360]:
        errs.append(f"{ref}: light {shine}, must be {[lit, 255, 360]} or the zone is dark at night")
    if not lit and any(shine):
        errs.append(f"{ref}: shines, only the zone may")
    prio = c.get("Priority", {}).get("$content")
    if prio is not None and prio <= SMOKE_PRIORITY:
        errs.append(f"{ref}: priority {prio}, a gas erases it")
    return c, blasts, danger, prio


def as_gas(e):
    s = e["SpawnStyles"]
    return bool(s) and "SpawnAsGas" in (s.get("Value") or [])


def check_strike(w, r):
    errs, stem = [], STRIKES[r["id"]][0]
    alien, delay, n = r["side"] == "alien", int(num(r, "delay")), int(num(r, "shells"))
    kind = "ammo" if r["id"] == "xo_vehicle_mortar" else "weapon"
    it = w.get(f"GC-::-item/{kind}/{r['id']}.json")
    if it is None:
        return [f"{r['id']}: item missing"]
    v = it["DamageVector"]
    if not 0.5 < v["Range"] < 1:
        errs.append(f"{r['id']}: blast {v['Range']}: must reach one tile only and still round to 1 for the AI")
    if len(v["SpawnOnExplosion"]) != 1 or v["SpawnOnExplosion"][0]["Chance"] != 100 or not as_gas(v["SpawnOnExplosion"][0]):
        return errs + [f"{r['id']}: must spawn exactly one thing, always, as gas"]
    if ("SearchNeighboursForSpace" in v["SpawnOnExplosion"][0]["SpawnStyles"]["Value"]) == alien:
        errs.append(f"{r['id']}: " + ("slides off its target" if alien else "lost when it lands on solid cover, needs SearchNeighboursForSpace"))
    first = v["SpawnOnExplosion"][0]["Template"]["$content"]

    def shell(ref, count):
        got = check_effect(w, ref, count, errs)
        if not got:
            return None
        c, blasts, _, prio = got
        if len(blasts) != 1:
            errs.append(f"{ref}: needs one blast, has {len(blasts)}")
            return prio
        b, d = blasts[0], blasts[0]["damage"]
        want = {"radius": (b["explosionRange"], num(r, "blast")), "damage": (d["direct"], num(r, "damage")), "type": (d["damageType"], r["type"]), "suppression": (d["suppression"], num(r, "suppression")),
                "armour": (d["armour"], num(r, "armour")), "penetration": (c.get("ArmourPenetration", {}).get("_val", 0), num(r, "penetration"))}
        errs.extend(f"{ref}: {k} {a}, the table says {t}" for k, (a, t) in want.items() if a != t)
        if not d["direct"] > 0:
            errs.append(f"{ref}: the chain does not end in damage")
        return prio

    if alien:
        if "Junk" in w.get(f"ST-::-item/weapon/{r['id']}.json")["SItemMeta"]["$content"]:
            errs.append(f"{r['id']}: is Junk, so it can be sold automatically before research uses it up")
        shell(first, delay + 1)
        if not v["SpawnOnExplosion"][0]["AIWorth"] > 0:
            errs.append(f"{r['id']}: worth nothing to the AI, it is never thrown")
        if it["GCAbilityDefinitions"]["$content"][0]["ImportanceScale"] != 0 or not any(h["$t"] == "123" for b in it["EnvironmentEffect"]["$content"] for h in b["Handler"]):
            errs.append(f"{r['id']}: does not arm itself, so it can be thrown in round 1")
    else:
        got = check_effect(w, first, 1, errs)
        if not got:
            return errs
        blasts = got[1]
        if r["shape"] == "line":
            shell(f"GC-::-{MINE}xo_shell_{stem}.json", delay)
        elif len(blasts) != 1 or blasts[0]["damage"]["direct"] or blasts[0]["explosionRange"] != num(r, "area"):
            errs.append(f"{first}: needs one harmless blast of radius {num(r, 'area')}")
        else:
            entries, prios = blasts[0]["spawnInExplosion"], []
            for e in entries:
                if not as_gas(e):
                    errs.append(f"{first}: {e['Template']['$content']} is not spawned as gas: no shell where somebody stands")
            c0 = w.get(entries[0]["Template"]["$content"])
            if c0 is None or blocks_of(c0)[1] or entries[0]["Quantity"].get("Value") != 1:
                errs.append(f"{first}: the first entry must be the dud, quantity 1")
            for e in entries[1:]:
                prios.append(shell(e["Template"]["$content"], delay))
                if e["Quantity"].get("Value") != 2 or not e["Quantity"].get("IsSet"):
                    errs.append(f"{first}: {e['Template']['$content']}: quantity must be 2 (the dud's tile and one of its own)")
            if len(entries) - 1 != n:
                errs.append(f"{first}: {len(entries) - 1} shells, the table says {n}")
            top = (c0 or {}).get("Priority", {}).get("$content", 0)
            if None in prios or len(set(prios)) != len(prios) or max(p or 0 for p in prios) >= top:
                errs.append(f"{first}: every shell needs a priority of its own, all below the dud's")
            if got[3] is not None:
                errs.append(f"{first}: a mark with a priority is erased by its own shells")
        text = it["Description"]["$content"]
        for need in ("even if the caller dies", "count for nobody", "per mission", "friend or foe", "can be hit", "out of cover") + (() if r["shape"] == "line" else (f"up to {WORD[n]}",)):
            if need not in text:
                errs.append(f"{r['id']}: the text does not say '{need}'")
    z = check_effect(w, f"GC-::-{MINE}xo_zone_{stem}.json", delay + (1 if alien else 0), errs, zone_light(r))
    if z:
        _, blasts, danger, prio = z
        if blasts or len(danger) != 1 or any(danger[0][k] for k in ("direct", "stun", "suppression", "empDamage", "armour")) or not 0 < danger[0]["morale"] <= 40:
            errs.append(f"xo_zone_{stem}: must hurt nobody and frighten the AI (morale above 0, at most 40)")
        if prio is not None:
            errs.append(f"xo_zone_{stem}: with a priority it would erase smoke and fight with the shells")
    return errs


def check_cloud(w, r):
    c = w.get(f"GC-::-{EFFECT}{r['id']}.json")
    if c is None:
        return [f"{r['id']}: missing"]
    errs, seen = [], {}
    for b in c["EnvironmentEffect"]["$content"]:
        t, h = b["Trigger"][0], b["Handler"][0]
        if t["$t"] == "135":
            seen[t["Trigger"]] = h["Damage"]
        elif h["$t"] == "127" and h["ChanceToDissipate"] != num(r, "dissipate"):
            errs.append(f"{r['id']}: thins out by {h['ChanceToDissipate']} %")
    if c["AccuracyReduction"]["$content"] != num(r, "accuracy"):
        errs.append(f"{r['id']}: accuracy {c['AccuracyReduction']['$content']}")
    for when, pre in (("Enter,Move", "enter_"), ("EndInside", "end_")):
        for k, f in FIELDS.items():
            if seen.get(when, {}).get(f, 0) != num(r, pre + k):
                errs.append(f"{r['id']}: {when} {f} {seen.get(when, {}).get(f, 0)}, the table says {num(r, pre + k)}")
    items = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((w.base / "template/groundcombat/item").rglob("*.json"))}
    items |= {Path(p).stem: d for p, d in w.put.items() if p.startswith("template/groundcombat/item/")}
    carriers = [k for k, d in items.items() if f"{EFFECT}{r['id']}.json" in json.dumps(d)]
    if not carriers:
        errs.append(f"{r['id']}: no item carries it")
    for p in carriers:
        v = [x for x in items[p]["asset"]["_components"] if x["$t"] == "DamageVector"][0]
        said = {x["$t"]: x for x in items[p]["asset"]["_components"]}.get("Description", {}).get("$content", "")
        words = ["replaces a weaker one"] + (["does not stun our own men"] if r["id"] == "xo_smoke_dense" else []) + (["filters", "machines are immune"] if r["id"] in ("xo_cloud_chem", "alien_cloud_blood") else [])
        errs.extend(f"{p}: the text does not say '{x}'" for x in words if x not in said)
        if v["Range"] != num(r, "radius") or (p.startswith("alien_") and not v["SpawnOnExplosion"][0]["AIWorth"] > 0):
            errs.append(f"{p}: radius {v['Range']}, the table says {num(r, 'radius')}, or no worth for the AI")
    return errs


def broken(mod, rows):
    """name -> (strike, change to the files); each must be caught."""
    m, a = "template/groundcombat/" + MINE, "xo_marker_artillery"

    def edit(rel, fn):
        def go(w):
            d = copy.deepcopy(w.raw(rel))
            fn({c["$t"]: c for c in d["asset"]["_components"]}, d["asset"])
            w.put[rel] = d
        return go

    def mark(fn):
        return edit(m + "xo_mark_artillery.json", lambda c, _: fn(c["EnvironmentEffect"]["$content"][0]["Handler"][0]["Damage"]["spawnInExplosion"]))

    drop = lambda t: lambda _, asset: asset.update(_components=[x for x in asset["_components"] if x["$t"] != t])
    return {
        "the mark names a shell that does not exist": (a, mark(lambda s: s[3].update(Template=tref(f"GC-::-{MINE}xo_shell_nowhere.json")))),
        "a shell without a countdown": (a, edit(m + "xo_shell_artillery.json", lambda c, _: c["EnvironmentEffect"]["$content"][0]["Trigger"].clear())),
        "all six shells in one entry": (a, mark(lambda s: s.__delitem__(slice(2, None)))),
        "a shell that misses whoever stands there": (a, mark(lambda s: s[2].update(SpawnStyles=False))),
        "smoke erases a shell": (a, edit(m + "xo_shell_artillery_3.json", lambda c, _: c["Priority"].update({"$content": 90.0}))),
        "a zone in the dark": (a, edit(m + "xo_zone_artillery.json", drop("LightRange"))),
        "a zone the AI does not see": (a, edit(m + "xo_zone_artillery.json", lambda c, _: c["EnvironmentEffect"]["$content"].pop(0))),
        "a marker lost on solid cover": ("xo_marker_battery", edit("template/groundcombat/item/weapon/xo_marker_battery.json", lambda c, _: c["DamageVector"]["SpawnOnExplosion"][0]["SpawnStyles"]["Value"].remove("SearchNeighboursForSpace"))),
        "the lance comes one round early": ("alien_beacon", edit(m + "xo_shell_lance.json", lambda c, _: c["EnvironmentEffect"]["$content"][0]["Trigger"][0].update(Countdown=1))),
    }


def cmd_check(a):
    rows, clouds = {r["id"]: r for r in read_csv("strikes.csv")}, read_csv("clouds.csv")
    errs = [e for r in rows.values() for e in check_strike(World(a.mod), r)] + [e for r in clouds for e in check_cloud(World(a.mod), r)] + check_throws(World(a.mod))
    for e in errs:
        print("ERROR", e)
    print(f"{len(rows)} strikes, {len(clouds)} clouds: {len(errs)} errors")
    missed = 0
    for name, (i, change) in broken(a.mod, rows).items():
        w = World(a.mod)
        change(w)
        got = [e for e in check_strike(w, rows[i]) if e not in errs]
        missed += not got
        print(("caught  " if got else "MISSED  ") + name + (f": {got[0]}" if got else ""))
    for name, rel in (("a grenade at 51 % again", f"template/groundcombat/{THROW_BASE}.patch"), ("aliens throw at our price", "template/groundcombat/masters/item/alien_grenade.patch")):
        w = World(a.mod)
        if check_throws(w) or not w.raw(rel):
            continue
        w.put[rel] = {"operations": []}
        got = [e for e in check_throws(w)]
        missed += not got
        print(("caught  " if got else "MISSED  ") + name + (f": {got[0]}" if got else ""))
    return 1 if errs or missed else 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    g = s.add_parser("gen")
    g.add_argument("mod")
    g.add_argument("--dry", action="store_true")
    s.add_parser("check").add_argument("mod")
    a = p.parse_args()
    return {"gen": cmd_gen, "check": cmd_check}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
