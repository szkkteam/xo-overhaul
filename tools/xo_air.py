#!/usr/bin/env python3
"""xo_air: builds the aircraft and the enemy air of slice 7 from balance/air_*.csv. Nothing it writes is edited by hand.

  python tools/xo_air.py gen <mod> [--dry-run] [--three]     --three = wings of three at most (column wing_a), should the module `wings` fail in the game
  python tools/xo_air.py check [mod]      every row of the crash table "What each new aircraft needs" (docs/design/slice-7-handoff/code.md)
  python tools/xo_air.py verify <mod>     are the files in the mod what `gen` would write now?

Per row of air_aircraft.csv with status `slice 7`: profile, type enum value and engineering project (build, finish, cancel).
Enemy air: guns (rows `alien` with status `slice 7` in air_weapons.csv), escort profiles and producers (air_escorts.csv), patches on the mission
definitions, two new hunter missions and their place in the invasion timeline (air_wings.csv), UFO plating (air_ufos.csv), and the rule that
keeps torpedoes off two hardpoints of the Angel H4 (`torpedo_max`).
The numbers are tested with tools/xo_airsim.py (`gates`), a copy of the game's auto-resolve.
Pictures: ours when the files lie in the mod, else those of the vanilla parent; run `gen` again after pictures are installed.
A type's enum value IS its shown name: a mod cannot add language rows (docs/modding-format.md).
"""
import argparse
import copy
import functools
import json
import re
import sys

import x2
import xo_crews
import xo_gen as x

PROFILES = "template/strategy/aircraft/profiles/xenonaut"
ENUM = "data/common/enums/xenonaut_aircraft_types.json"
ICONS = "data/strategy/enums/geoscape_icon_identifiers.json"
EQUIPMENT_IDS = "data/strategy/enums/aircraft_equipment_identifiers.json"
EQ = "ST-::-item/aircraft_equipment/"
SLOTS = "Xenonauts.Common.Components.Item.InventorySlotsLink"
HELD = "Xenonauts.Common.Components.Item.InventoryLink"
REGEN_PER_DAY = 144     # the game repairs every 10 minutes
ENGINE = "engine_gemini"    # changes nothing and no project replaces it; Phantom's engine project would set our planes to Phantom's speed
NO_ROLL = "afterburner_xo_noroll"     # afterburner and retreat, but no evasive roll
ABILITIES = {"75": "Afterburner", "78": "Retreat", "76": "Maneuver"}      # $t of the definitions
REACTOR = "armor_passiveregen"  # the Plasma Reactor project replaces only xo_reactor_hp4 (H4 planes)
NEEDS_BATTLE_ICON = 11  # health pictures ^000 .. ^100
# Where the weapons sit on the hangar picture (nose right, share of width and height), in slot order: full slots first, then half slots.
# Copied from art/xo_slice7_air/pivots.json (share of the 1536 x 864 picture from the lower left; the left one of a pair first); `check` compares.
PIVOTS = {
    "xo_air_corsair": [(0.5253, 0.7732), (0.5253, 0.2314), (0.5141, 0.8474), (0.5141, 0.1572)],
    "xo_air_contrail": [(0.5729, 0.6205), (0.5729, 0.3842), (0.636, 0.5023), (0.4792, 0.3024)],
    "xo_air_lancer": [(0.5546, 0.6111), (0.5546, 0.3935), (0.5363, 0.6923), (0.5363, 0.3123), (0.3303, 0.2413)],
    "xo_air_merlin": [(0.5478, 0.5896), (0.5478, 0.415), (0.5364, 0.6548), (0.5364, 0.3498), (0.5249, 0.7201), (0.5249, 0.2846), (0.3481, 0.2054)],
    "xo_air_z1": [(0.5454, 0.3566), (0.532, 0.6481)],
    "xo_air_awacs": [],
}
SORT = {"xo_air_corsair": 428.5, "xo_air_lancer": 428.4, "xo_air_merlin": 428.3, "xo_air_contrail": 428.2, "xo_air_z1": 428.1, "xo_air_awacs": 428.0}
TEXT = {    # what it is good and bad at; numbers come from the table
    "xo_air_corsair": "A dogfighter that turns inside alien fighters. It has no armour of its own, so big ships shoot it to pieces.",
    "xo_air_lancer": "A missile hunter for big ships. It turns slowly and two alien fighters kill it, so send dogfighters along.",
    "xo_air_merlin": "A heavy bomber for the largest ships. It turns more slowly than any other fighter of ours and needs an escort.",
    "xo_air_contrail": "Our best dogfighter. It turns quicker than anything else we fly and carries three guns.",
    "xo_air_z1": "A prototype that catches anything on the world map, which nothing else we fly can do until the Gemini. It has half the Health of a Phantom and carries only one gun and one missile.",
    "xo_air_awacs": "A flying radar that sees three times as far as an interceptor. It has no weapons and cannot evade, so keep it away from every fight.",
}


UFOS = "template/strategy/aircraft/profiles/alien"
MISSIONS = "data/strategy/mission_definitions"
PRODUCERS = "data/strategy/template_producers"
TIMELINE = "template/strategy/timeline/starting_pool/timeline_invasion.json"
CAMPAIGN = ("template/strategy/timeline/timeline_phase5_pre_endless.json", "template/strategy/timeline/endless_war_pool/endless_war.json")  # after the invasion
FROM_DAY = 137          # nothing the player meets before this day changes
PLACES = 5              # aircraft per side that src/BigWings can place, key and show
VANILLA_PLACES = 3
HUNTERS = {     # new hunter mission -> vanilla mission it is a copy of, days of the timeline waves that draw it
    "xo_hunters_150": ("air_superiority^fighter_escorts", 150, 214),
    "xo_hunters_241": ("air_superiority^interceptor_escorts", 241, 303),
}
TORPEDO_FREE = {"xo_interceptor_tier1_hp4": (4, 5)}     # slots that refuse torpedoes: hardpoints 3 and 4


def planes(every=False):
    rows = [r for r in x.read_csv("air_aircraft.csv") if every or r["status"] == "slice 7"]
    for r in rows:
        if r["status"] == "slice 7" and (r["id"] not in TEXT or r["id"] not in PIVOTS or r["id"] not in SORT):
            raise SystemExit(f"xo_air: {r['id']}: TEXT, PIVOTS or SORT entry missing in this tool")
    return rows


def expand(load):
    """'cannon_tier1*2+armor_tier1' -> the item ids"""
    out = []
    for part in filter(None, load.split("+")):
        name, _, n = part.partition("*")
        out += [name] * int(n or 1)
    return out


def num(v):
    return float(v)


# ---------------------------------------------------------------- slots, copied from vanilla's own so that no field is forgotten
@functools.lru_cache(None)
def vanilla_slots(plane):
    a = x.load(x.VANILLA / PROFILES / f"{plane}.json")["asset"]
    inv = next(c for c in a["_components"] if c["$t"] == "InventoryTemplate")
    return next(c for c in inv["Value"]["_components"] if "ManyLinkTemplates" in c)["ManyLinkTemplates"][SLOTS]


def request(item, first):
    link = {"$t": "ItemRequest", "$valuetypekey": "82", "$valueid": "-95"} if first else {"$t": "ItemRequest", "$valuereference": "-95"}
    return {"Value": {"_components": [
        x.comp("ComposableFormatter", "{$ID} ItemRequest: {ItemID}"), {"$content": f"{EQ}{item}.json", "$t": "ItemID", "$valuetypekey": "ar_Template"}, link,
        x.comp("ItemRequestStatus", "Pending"), {"_min": 0.0, "_val": 1.0, "_max": float("inf"), "$t": "Quantity"}]}, "$t": "0"}


def slot(like, n, item, first, width=None, pivot=None):
    """A vanilla slot (profile, index) with our item; `width` makes it a single weapon slot without a partner."""
    drop = {"TemplateRelationships", "SerializedLinkID", "SerializedLinkTargeting", "InventorySlotAddPrerequisites", "PaperDollPivot"}
    comps = [copy.deepcopy(c) for c in vanilla_slots(like)[n]["Value"]["_components"] if c["$t"] not in drop]
    if item:
        comps.append({"OneLinkTemplates": {}, "ManyLinkTemplates": {HELD: [request(item, first)]}, "ShallowReferenceTemplates": {}, "ListTemplates": {},
                      "$t": "TemplateRelationships"})
    if width:
        comps.append(x.comp("InventorySlotAddPrerequisites", [{"Width": width, "Variant": "Cost,Unlocks,All", "$t": "PairedSlotAircraftEquipmentWidthPq"}]))
    if pivot:
        comps.append({"x": pivot[0], "y": pivot[1], "$t": "PaperDollPivot"})
    return {"Value": {"_components": comps}, "$t": "0"}


def many(values):
    return {"OneLinkTemplates": {}, "ManyLinkTemplates": {SLOTS: values}, "ShallowReferenceTemplates": {}, "ListTemplates": {}, "$t": "TemplateRelationships"}


def bare(s):
    """The same slot without its content, as vanilla's second list has it."""
    drop = {"TemplateRelationships", "SerializedLinkID", "SerializedLinkTargeting", "InventorySlotAddPrerequisites", "PaperDollPivot"}
    return {"Value": {"_components": [copy.deepcopy(c) for c in s["Value"]["_components"] if c["$t"] not in drop]}, "$t": "0"}


def slots_of(r):
    load = expand(r["delivered_with"])
    plates = [i for i in load if i.startswith("armor_")]
    guns = [i for i in load if i not in plates]
    full = [i for i in guns if width_of(i) == "Full"]
    half = [i for i in guns if width_of(i) == "Half"]
    singles, halves, equipment = int(r["slots_single"]), int(r["slots_half"]), int(r["slots_equipment"])
    if len(full) > singles or len(half) > halves or len(plates) > equipment:
        raise SystemExit(f"xo_air: {r['id']}: delivered_with does not fit its slots")
    first = [True]

    def one(*a, **k):
        s = slot(a[0], a[1], a[2], first[0], **k)
        first[0] = first[0] and not a[2]
        return s
    pivots = iter(PIVOTS[r["id"]])
    out = [slot("interceptor_tier3", n, None, False) for n in (0, 1)]       # crew, cargo
    out += [one("interceptor_tier1", 4, (full[i:i + 1] or ["empty_slot"])[0], width="Full", pivot=next(pivots)) for i in range(singles)]
    out += [one("interceptor_tier1", 4, (half[i:i + 1] or ["empty_slot"])[0], width="Half", pivot=next(pivots)) for i in range(halves)]
    out += [one("interceptor_tier3", 6, (plates[i:i + 1] or ["empty_slot"])[0]) for i in range(equipment)]
    # every plane needs the hidden slot: its item carries Afterburner, Retreat and Maneuver, and the fight asks each plane for all three
    out.append(one("interceptor_tier3", 8, NO_ROLL if r["evasive_roll"] != "yes" else "afterburner_evasiveroll_" + ("gemini" if r["parent"] == "interceptor_tier3" else "phantom")))
    return out + [one("interceptor_tier3", 9, ENGINE), one("interceptor_tier3", 10, REACTOR)]


@functools.lru_cache(None)
def width_of(item):
    return equipment(item)["ACEquipmentTileWidth"]["$content"]


@functools.lru_cache(None)
def equipment(item):
    return xo_crews.template(f"strategy/item/aircraft_equipment/{item}.json")


# ---------------------------------------------------------------- build
class Build:
    def __init__(self, mod, three=False):
        self.three = three
        self.mod, self.out, self.pictures = mod, {}, []

    def have(self, rel):
        return (self.mod / "texture/strategy" / rel).exists()

    def picture(self, rel, instead):
        if self.have(rel):
            return "ST-::-" + rel
        self.pictures.append(f"texture/strategy/{rel}")
        return "ST-::-" + instead

    def profile(self, r):
        stem, parent = r["stem"], r["parent"]
        # the hangar set and the battle set are taken over only as a whole: half of a set would mix two planes
        hangar = [f"ui/aircraft/building/{k}/{{}}_hangar_{d}{e}.png" for k, e in (("normal", ""), ("cons", "_cons")) for d in "hv"] + \
                 ["ui/aircraft/portrait/normal/{}.png", "ui/aircraft/portrait/cons/{}_constr.png"]
        battle = ["ui/aircombat/combatants/ac_combatant_{}.png"] + [f"ui/aircombat/aircraft/ac_combatant_{{}}^{n:03d}.png" for n in range(0, 101, 10)]
        use = {}
        for group in (hangar, battle):
            missing = [p.format(stem) for p in group if not self.have(p.format(stem))]
            self.pictures += [f"texture/strategy/{m}" for m in missing]
            for p in group:
                use[p] = "ST-::-" + p.format(parent if missing else stem)
            if group is battle and missing:     # the Falcon borrows the Angel's icon
                use[battle[0]] = xo_crews.template(f"strategy/aircraft/profiles/xenonaut/{parent}.json")["ACUIPortrait"]["$content"]
        look = lambda k: [{"Horizontal": {"$content": use[hangar[0 if k else 2]], "$t": "ar_Sprite"},  # noqa: E731
                           "Vertical": {"$content": use[hangar[1 if k else 3]], "$t": "ar_Sprite"}, "$t": "BuildingSprite"},
                          x.comp("Portrait", use[hangar[4 if k else 5]])]
        wear = lambda k: {"UnderConstruction": [{"Template": {"Value": {"_components": look(k)}, "$t": "0"}, "$t": "ApplyTemplateEffect"}]}  # noqa: E731
        name = "XENONAUT_" + re.sub(r"\W", "", r["type"]).upper()
        most = lambda col, t: {"_min": 0.0, "_val": num(r[col]), "_max": num(r[col]), "$t": t}  # noqa: E731
        slots = slots_of(r)
        self.out[f"{PROFILES}/{r['id']}.json"] = x.doc(f"ST-::-aircraft/profiles/xenonaut/{parent}.json", r["id"], [
            x.comp("XenonautAircraftType", r["type"]), x.comp("LocalizableGUID", []), {name: 0, "$t": "KeyedCounter"},
            x.comp("NameFormatter", f"{{XenonautAircraftType}}-{{{name}}}"),
            most("hp", "HitPoints"), x.comp("HitPointRegenerate", num(r["repair_per_day"]) / REGEN_PER_DAY), most("armour", "ACArmor"),
            {"_min": num(r["combat_speed_min"]), "_val": num(r["combat_speed"]), "_max": num(r["combat_speed"]), "$t": "ACSpeed"},
            x.comp("ACAcceleration", num(r["combat_acceleration"])), {"_min": 0.0, "_val": 0.0, "_max": num(r["turn"]), "$t": "ACTurnSpeed"},
            x.comp("ACTurnAcceleration", 1000.0), x.comp("ACManeuverPermitted", r["evasive_roll"] == "yes"),
            most("map_speed", "Speed"), x.comp("FuelConsumptionRate", num(r["map_fuel_use"])),
            {"DetectionRange": num(r["radar"]), "TrackingOffset": 0.0, "Mask": "Ground,Air", "IsActive": False, "$t": "DetectionS",
             "$valuetype": "Xenonauts.Strategy.Components.Radar.ProximityDetectionStrategy"},
            {"_min": num(r["power"]), "_val": num(r["power"]), "_max": num(r["power"]), "$t": "PowerGeneration"},
            {"_min": 0.0, "_val": capacity(r), "_max": capacity(r), "$t": "EquipmentCapacity"},
            x.comp("Expense", num(r["expense"])), x.comp("SellPrice", num(r["sell"])), x.comp("RushReplaceCost", num(r["rush_replace"])),
            *look(True), x.comp("ACUIPortrait", use[battle[0]]),
            {"TriggerEffects": {}, "EntryEffects": wear(False), "ExitEffects": wear(True), "Prerequisites": {}, "State": "Start", "$t": "AircraftFSM"},
            {"Value": {"_components": [many(slots)]}, "$t": "InventoryTemplate", "$valuetypekey": "0"}, many([bare(s) for s in slots])])

    def project(self, r):
        pid, parent = r["id"], f"ST-::-masters/projects/engineering/{r['build']}.json"
        player = {"Player": "xenonauts", "$t": "PlayerSe"}
        base = {"Target": None, "$t": "MyGeoBaseSe"}
        cost = lambda sel, pq: {"Operator": "All", "Number": 0, "selector": sel, "prerequisites": pq, "Variant": "Cost", "$t": "ADelegatePq"}  # noqa: E731
        hangar = {"Operator": "AtLeast", "Number": 1, "selector": {"ManyComponent": "Xenonauts.Strategy.Components.BuildingsLink", "$t": "ManyEntitySe"},
                  "prerequisite": {"Variant": "Cost", "$t": "HasEmptyHangarPq"}, "Variant": "Cost", "$t": "AManyDelegatePq"}
        start = {"Arg0Selector": {"Selectors": [
            {"OneComponent": "Xenonauts.Strategy.Components.ContainingProjectQueueComponent", "$t": "OneEntitySe"},
            {"OneComponent": "Xenonauts.Strategy.Components.ProjectQueueOwnerLink", "$t": "OneEntitySe"}], "$t": "PipelineSe"},
            "Arg1Selector": {"$t": "IdentitySe"}, "Effect": {"AircraftType": r["type"], "$t": "StartBuildAircraftEffect"}, "$t": "BinaryArgsDelegateEffect"}
        arms = [f"{r[c]} {w} weapon slot{'s' if r[c] != '1' else ''}" for c, w in (("slots_single", "full"), ("slots_half", "half")) if r[c] != "0"]
        text = (f"Produces one {r['name']} (requires an empty Hangar). {TEXT[pid]} It has "
                + " and ".join(filter(None, [", ".join([f"{r['hp']} Health", *arms[:-1]]), *arms[-1:]])) + "." + f" Upkeep: ${num(r['expense']):,.0f} a month.")
        self.out[f"template/strategy/projects/engineering/{pid}.json"] = x.doc(parent, pid, [
            x.comp("LocalizableGUID", []), x.comp("Name", f"{r['name']} Aircraft" if pid == "xo_air_awacs" else f"{r['name']} Interceptor"), x.comp("Description", text),
            x.comp("MaxStackSize", 1.0), x.comp("Portrait", self.picture(f"ui/engineering/{pid}.png", f"ui/engineering/{r['parent']}.png")),
            x.comp("Prerequisites", [
                {"Project": x.tref(f"ST-::-projects/research/{r['research']}.json"), "Status": "Finished", "Variant": "Unlocks", "$t": "ProjectPq"},
                cost(player, [{"value": num(r["price"]), "Variant": "Cost", "$t": "CashPq"}]),
                {"Prerequisite": cost(base, [hangar]), "FailMessage": "An empty hangar is required to construct an aircraft", "DisplayMessage": None,
                 "Variant": "Cost", "$t": "CustomMessagePq"},
                cost(base, x.items_pq(r["items"]))]),
            x.comp("ProjectMeta", "Repeatable,Cancellable,CompleteNotification,AvailableNotification"),
            {"TriggerEffects": {}, "EntryEffects": {"Finished": [{"$t": "FinishBuildAircraftEffect"}], "InProgress": [start],
                                                    "Cancelled": [{"$t": "CancelBuildAircraftEffect"}]},
             "ExitEffects": {}, "Prerequisites": {}, "State": "Setup", "$t": "ProjectFSM"},
            x.comp("SortCategoriesReference", [x.tref("ST-::-sort_categories/project/engineering/aircraft.json")]), x.comp("SortOrder", SORT[pid]),
            {"$content": "NL-::-ui/tooltip/item/weapon/tooltip_none.prefab", "$t": "TooltipReference", "$valuetypekey": "ar_GameObject"}])

    def types(self):
        known = x.load(x.VANILLA / ENUM)["asset"]["$content"] if "asset" in x.load(x.VANILLA / ENUM) else x.load(x.VANILLA / ENUM)["$content"]
        new = [r["type"] for r in planes() if r["type"] not in known]
        self.out["patches/xo_air_aircraft_types.patch"] = x.patch(ENUM, [{"op": "add", "path": "/$content/-", "value": t} for t in new])

    def no_roll(self):
        """vanilla's afterburner whose Maneuver allows nothing: the buttons hide themselves instead of throwing"""
        d = copy.deepcopy(x.load(x.VANILLA / "template/strategy/item/aircraft_equipment/afterburner_evasiveroll_phantom.json"))
        d["asset"]["Name"] = NO_ROLL
        next(a for c in d["asset"]["_components"] if c["$t"] == "ACAbilityDefinitions" for a in c["$content"] if a["$t"] == "76")["AllowedManeuvers"] = "None"
        self.out[f"template/strategy/item/aircraft_equipment/{NO_ROLL}.json"] = d

    def run(self):
        self.types()
        self.no_roll()
        for r in planes():
            self.profile(r)
            self.project(r)
        Enemy(self, self.three).run()
        self.pictures = sorted(set(self.pictures))
        return self


# ---------------------------------------------------------------- enemy air
def guns():
    return [r for r in x.read_csv("air_weapons.csv") if r["side"] == "alien" and r["status"] == "slice 7"]


def escorts():
    return x.read_csv("air_escorts.csv")


def wings(kind="definition"):
    return [r for r in x.read_csv("air_wings.csv") if r["kind"] == kind]


def triple(r, *cols):
    return dict(zip(("_min", "_val", "_max"), (num(r[c]) for c in cols)))


def producer(kind, lead=False):
    return f"{kind}^default.json" if kind == "mimic" else f"{kind}^psyon.json" if lead else f"{kind}^escort^psyon.json"


def kind_of(ref):
    """'Xenonauts.GameScreens.Strategy-::-fighter^escort^psyon.json' -> fighter"""
    return ref["$content"].split("-::-")[-1].split("^")[0].removesuffix(".json")


def squads(asset):
    """(path, list of producers) of every squadron a mission definition can send"""
    def walk(o, path):
        if isinstance(o, dict):
            for k, v in o.items():
                yield from walk(v, path + (k,))
        elif isinstance(o, list):
            if o and all(isinstance(e, dict) and e.get("$t") == "ar_ITemplateProducer" for e in o):
                yield path, o
            else:
                for i, v in enumerate(o):
                    yield from walk(v, path + (i,))
    return list(walk(asset.get("Participants"), ("Participants",)))


def wing_for(r, column, now):
    """the escorts the table gives this squadron; a definition with several wings names them in the same order in every column, split by |"""
    before = [sorted(filter(None, w.split("+"))) for w in r["vanilla"].split("|")]
    if sorted(now) not in before:
        raise SystemExit(f"xo_air: {r['definition']}: vanilla sends {now}, air_wings.csv says {r['vanilla'] or 'nobody'}")
    return list(filter(None, r[column].split("|")[before.index(sorted(now))].split("+")))


def pointer(path):
    return "/" + "/".join(str(p).replace("~", "~0").replace("/", "~1") for p in path)


def wave_day(text):
    """first day of the campaign on which a wave of the timeline can start"""
    import datetime
    m = re.search(r"Wave \d+: (\d\d)/(\d\d)/(\d{4})", text)
    return (datetime.date(int(m[3]), int(m[2]), int(m[1])) - datetime.date(2020, 1, 1)).days if m else None


def draws(asset):
    """(day, path, table) of every weighted table of missions in the invasion timeline; the table is a list of [weight, effect]"""
    base = next(i for i, c in enumerate(asset["_components"]) if c["$t"] == "Timeline")
    for n, wave in enumerate(asset["_components"][base]["$content"]):
        day = wave_day(json.dumps(wave))

        def walk(o, path):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k == "Elements" and v and isinstance(v[0], list) and "CreateMissionEffect" in json.dumps(v):
                        yield path + (k,), v
                    else:
                        yield from walk(v, path + (k,))
            elif isinstance(o, list):
                for i, v in enumerate(o):
                    yield from walk(v, path + (i,))
        for path, table in walk(wave, ("_components", "<Timeline>", "$content", n)):
            yield day, path, table


def mission(entry):
    ref = entry[1].get("DefinitionRef", {}).get("$content", "") if isinstance(entry[1], dict) else ""
    return ref.split("-::-")[-1].removesuffix(".json")


def is_hunt(entry):
    return mission(entry).startswith("air_superiority/")


class Enemy:
    """Adds the enemy's files to a Build."""
    def __init__(self, build, three):
        self.out, self.mod, self.column = build.out, build.mod, "wing_a" if three else "wing_b"

    def gun(self, r):
        self.out[f"template/strategy/item/aircraft_equipment/{r['id']}.json"] = x.doc(f"{EQ}{r['built_from']}.json", r["id"], [
            x.comp("LocalizableGUID", []), x.comp("Name", r["name"]), {**triple(r, "dmg_min", "dmg_mid", "dmg_max"), "$t": "ACWeaponDamage"},
            {**triple(r, *["armour_wear"] * 3), "$t": "ArmourDestruction"}, {**triple(r, *["penetration"] * 3), "$t": "ArmourPenetration"},
            {**triple(r, *["penetration"] * 3), "$t": "ACArmorPenetration"}, x.comp("ACWeaponReloadTime", num(r["reload"])), x.comp("ACWeaponRange", num(r["range"]))])

    def escort(self, r):
        a = x.load(x.VANILLA / UFOS / f"{r['base']}.json")["asset"]
        inv = copy.deepcopy(next(c for c in a["_components"] if c["$t"] == "InventoryTemplate"))
        for g in r["guns"].split("+"):
            row = next((w for w in guns() if w["id"] == g), None)
            if row:
                inv = swap(inv, f"{EQ}{row['built_from']}.json", f"{EQ}{g}.json", r["id"])
        for item in ("alloys", "alenium"):      # all escorts' cargo lies at the leader's site: bigger wings may not flood the stores
            for c in find_items(inv, item):
                c["_val"] = num(r[item])
        self.out[f"{UFOS}/{r['id']}.json"] = x.doc(f"ST-::-aircraft/profiles/alien/{r['base']}.json", r["id"], [
            {"_min": 0.0, "_val": num(r["hp"]), "_max": num(r["hp"]), "$t": "HitPoints"}, {"_min": 0.0, "_val": num(r["armour"]), "_max": num(r["armour"]), "$t": "ACArmor"}, inv])
        for lead in (False, True):
            d = copy.deepcopy(x.load(x.VANILLA / PRODUCERS / producer(r["base"], lead)))
            d["asset"]["templateRef"]["$content"] = f"Xenonauts.GameScreens.Strategy-::-aircraft/profiles/alien/{r['id']}.json"
            self.out[f"{PRODUCERS}/{producer(r['id'], lead)}"] = d

    def refs(self, r, squad, column):
        new = wing_for(r, column, [kind_of(p) for p in squad[1:]])
        like = squad[0]["$content"].split("-::-")[0]
        ref = lambda name: {"$content": f"{like}-::-{name}", "$t": "ar_ITemplateProducer"}  # noqa: E731
        return ([ref(producer(r["leader_new"], True))] if r["leader_new"] else [squad[0]]) + [ref(producer(k)) for k in new]

    def definition(self, r):
        rel = f"{MISSIONS}/{r['definition']}.json"
        if not r["action"].startswith("patch"):
            return
        tests, ops = [], []
        for path, squad in squads(x.load(x.VANILLA / rel)["asset"]):
            new = self.refs(r, squad, self.column)
            if new != squad:
                tests.append({"op": "test", "path": pointer(path), "value": squad})
                ops.append({"op": "replace", "path": pointer(path), "value": new})
        if ops:
            self.out[rel.replace(".json", ".patch")] = x.patch(rel, tests + ops)

    def hunters(self):
        new = {r["definition"]: r for r in wings("hunter_new")}
        if set(new) != set(HUNTERS):
            raise SystemExit("xo_air: air_wings.csv and HUNTERS name different new missions")
        for name, (like, *_) in HUNTERS.items():
            d = copy.deepcopy(x.load(x.VANILLA / f"{MISSIONS}/air_superiority/{like}.json"))
            r = new[name]
            for _, squad in squads(d["asset"]):
                ref = lambda n: {"$content": f"ST-::-{n}", "$t": "ar_ITemplateProducer"}  # noqa: E731
                squad[:] = [ref(producer(r["leader"], True))] + [ref(producer(k)) for k in r[self.column].split("+")]
            self.out[f"{MISSIONS}/air_superiority/{name}.json"] = d
        tests, ops = [], []
        for day, path, table in draws(x.load(x.VANILLA / TIMELINE)["asset"]):
            name = next((n for n, (_, a, b) in HUNTERS.items() if day is not None and a <= day <= b), None)
            old = [i for i, e in enumerate(table) if is_hunt(e)]
            if not name or not old:
                continue
            # the new hunters take their share from the other hunters, so no wave brings fewer UFOs that can be shot down over land
            for i in old:
                tests += [{"op": "test", "path": pointer(path + (i, 1, "DefinitionRef", "$content")), "value": table[i][1]["DefinitionRef"]["$content"]},
                          {"op": "test", "path": pointer(path + (i, 0)), "value": table[i][0]}]
                ops.append({"op": "replace", "path": pointer(path + (i, 0)), "value": round(table[i][0] * len(old) / (len(old) + 1), 4)})
            effect = copy.deepcopy(table[old[0]][1])
            effect["DefinitionRef"]["$content"] = f"ST-::-air_superiority/{name}"
            ops.append({"op": "add", "path": pointer(path + ("-",)), "value": [round(sum(table[i][0] for i in old) / (len(old) + 1), 4), effect]})
        self.out[TIMELINE.replace(".json", ".patch")] = x.patch(TIMELINE, tests + ops)

    def plating(self):
        for r in x.read_csv("air_ufos.csv"):
            if r["armour"] != r["armour_vanilla"]:
                rel, at = f"{UFOS}/{r['id']}.json", "/_components/<ACArmor>"
                self.out[rel.replace(".json", ".patch")] = x.patch(rel, [{"op": "test", "path": f"{at}/_max", "value": num(r["armour_vanilla"])}] + [
                    {"op": "replace", "path": f"{at}/{k}", "value": num(r["armour"])} for k in ("_val", "_max")])

    def torpedoes(self):
        for plane, slots in TORPEDO_FREE.items():
            rel = f"{PROFILES}/{plane}.json"
            d = copy.deepcopy(x.load(self.mod / rel))
            inv = next(c for c in d["asset"]["_components"] if c["$t"] == "InventoryTemplate")
            every = inv["Value"]["_components"][0]["ManyLinkTemplates"][SLOTS]
            for n in slots:
                rule = next(c for c in every[n]["Value"]["_components"] if c["$t"] == "InventorySlotAddPrerequisites")
                rule["$content"] = [p for p in rule["$content"] if p["$t"] == "PairedSlotAircraftEquipmentWidthPq"] + [no_torpedo()]
            self.out[rel] = d

    def run(self):
        for r in guns():
            self.gun(r)
        for r in escorts():
            self.escort(r)
        for r in wings():
            self.definition(r)
        self.hunters()
        self.plating()
        self.torpedoes()


def torpedo_ids():
    return sorted({equipment(f.stem)["AircraftEquipmentID"]["$content"] for f in (x.VANILLA / "template/strategy/item/aircraft_equipment").glob("torpedo_tier*.json")})


def no_torpedo():
    kind = "Cost,Unlocks,All"       # as the width rule beside it
    return {"Forward": "Slotable", "Delegate": {"Operator": "None", "Number": 0, "Children": [
        {"Target": "Xenonauts.Strategy.Components.AircraftEquipmentIdentifierComponent", "Compare": "Is", "Value": x.comp("AircraftEquipmentID", t),
         "UseInventoryType": False, "Variant": kind, "$t": "DLEPq"} for t in torpedo_ids()], "Variant": kind, "$t": "LogicPq"},
        "Variant": kind, "$t": "ForwardInventorySlotPq"}


def swap(node, old, new, who):
    text = json.dumps(node)
    if text.count(f'"{old}"') != 1:
        raise SystemExit(f"xo_air: {who}: {old} is not exactly once in its vanilla profile")
    return json.loads(text.replace(f'"{old}"', f'"{new}"'))


def find_items(node, item):
    """the Quantity components of the requests for this item"""
    if isinstance(node, dict):
        comps = node.get("_components")
        if isinstance(comps, list) and any(c.get("$content") == f"ST-::-item/{item}.json" for c in comps):
            yield from (c for c in comps if c["$t"] == "Quantity")
        node = list(node.values())
    if isinstance(node, list):
        for v in node:
            yield from find_items(v, item)


def capacity(r):
    return 2.0 * int(r["slots_pair"]) + 2.0 * int(r["slots_single"]) + int(r["slots_half"])


# ---------------------------------------------------------------- check: reads the files in the mod, not the tables alone
class Check:
    def __init__(self, mod):
        self.mod, self.bad, self.open = mod, [], []

    def values(self, target):
        """an enum with every patch of the mod on it"""
        d = x.load(x.VANILLA / target)
        out = list(d["asset"]["$content"])
        for p in sorted((self.mod / "patches").glob("*.patch")):
            t = x.load(p)
            if t.get("target") == target:
                out += [o["value"] for o in t["operations"] if o["op"] == "add"]
        return out

    def asset(self, ref):
        code, rest = ref.split("-::-", 1)
        rel = x2.ref_to_relpath(code, rest, "." + rest.rsplit(".", 1)[1])
        return rel in x2.core_assets() or (self.mod / rel).exists()

    def template(self, ref):
        rel = f"template/{x.SCREEN[ref[:2]]}/{ref.split('-::-', 1)[1]}"
        return (self.mod / rel).exists() or (x.VANILLA / rel).exists()

    def fail(self, who, what):
        self.bad.append(f"{who}: {what}")

    def need(self, ok, who, what):
        if not ok:
            self.fail(who, what)
        return ok

    def plane(self, r, types, icons, owners, shown):
        pid, bad = r["id"], functools.partial(self.fail, r["id"])
        path = self.mod / PROFILES / f"{pid}.json"
        if not path.exists():
            return bad("profile missing")
        own = {c["$t"]: c for c in x.load(path)["asset"]["_components"]}
        t = xo_crews.template(f"strategy/aircraft/profiles/xenonaut/{pid}.json")
        kind = t["XenonautAircraftType"]["$content"]
        self.need(kind == r["type"], pid, f"type {kind}, table {r['type']}")
        self.need(types.count(kind) == 1, pid, f"type {kind} stands {types.count(kind)} times in the enum (game crash while loading)")
        self.need(owners.get(kind) == [pid], pid, f"type {kind} belongs to {owners.get(kind)}: the game takes the first")
        self.need(kind == r["name"] or kind.lower() in shown, pid, f"the game would show '{kind}', not '{r['name']}'")
        icon = t["GeoscapeIconID"]["$content"]
        self.need(icon in icons, pid, f"map icon {icon} not in the enum")
        for k in ("normal", "inverted"):
            ref = f"ST-::-ui/geoscape/ufo_icons/{icon.lower().replace(' ', '_')}^{k}.png"
            self.need(self.asset(ref), pid, f"map icon picture {ref} missing (crash on the map)")
        # these four are linked to each other by reference in the vanilla parent: they must be written out
        for c in ("BuildingSprite", "Portrait", "ACUIPortrait", "AircraftFSM", "InventoryTemplate", "TemplateRelationships", "KeyedCounter", "NameFormatter", "LocalizableGUID"):
            self.need(c in own and "$valuereference" not in own[c], pid, f"{c} is not written out in the profile")
        if "BuildingSprite" not in own or "AircraftFSM" not in own or "Portrait" not in own or "ACUIPortrait" not in own:
            return
        fsm = own["AircraftFSM"]
        sets = [("normal", [own["BuildingSprite"], own["Portrait"]])]
        for phase, k in (("EntryEffects", "cons"), ("ExitEffects", "normal")):
            effects = fsm[phase].get("UnderConstruction") or [{}]
            sets.append((k, effects[0].get("Template", {}).get("Value", {}).get("_components", [])))
        for k, comps in sets:
            by = {c["$t"]: c for c in comps}
            if not self.need({"BuildingSprite", "Portrait"} <= set(by), pid, f"{k}: base picture or portrait missing (crash in windows with cards)"):
                continue
            for ref in (by["BuildingSprite"].get("Horizontal", {}).get("$content"), by["BuildingSprite"].get("Vertical", {}).get("$content"), by["Portrait"]["$content"]):
                self.need(ref and f"/{k}/" in ref and self.asset(ref), pid, f"{k} picture {ref} missing or of the wrong state")
        battle = own["ACUIPortrait"]["$content"]
        self.need(self.asset(battle), pid, f"battle icon {battle} missing (crash in fight and launch window)")
        stem = battle.rsplit("/", 1)[1][:-4]
        lost = [n for n in range(0, 101, 10) if not self.asset(f"ST-::-ui/aircombat/aircraft/{stem}^{n:03d}.png")]
        self.need(not lost, pid, f"health pictures {lost} of {stem} missing")
        self.need("Prototype" in t and self.asset(t["Prototype"]["value"]), pid, "Prototype missing (crash on the map and in the fight)")
        # vanilla's own strike team prefabs of aircraft are not in the game's bundles: only the same value as the parent's is known to work
        up = xo_crews.template(f"strategy/aircraft/profiles/xenonaut/{r['parent']}.json")
        self.need(t.get("StrikeTeamUIPrototype") == up["StrikeTeamUIPrototype"], pid, "StrikeTeamUIPrototype is not the vanilla parent's")
        self.slots(r, own)
        self.numbers(r, t)
        self.project(r)
        ours = f"ac_combatant_{r['stem']}"
        looks = self.mod / "assembly/common/planes.json"
        known = json.loads(looks.read_text(encoding="utf-8-sig"))["planes"] if looks.exists() else {}
        if stem != ours:
            self.open.append(f"{pid}: vanilla pictures stand in")
        elif ours not in known:
            self.open.append(f"{pid}: planes.json has no entry {ours}, in the fight it looks like its vanilla parent")

    def slots(self, r, own):
        pid = r["id"]
        full = own["InventoryTemplate"]["Value"]["_components"][0]["ManyLinkTemplates"][SLOTS]
        empty = own["TemplateRelationships"]["ManyLinkTemplates"][SLOTS]
        kinds = lambda s: [{c["$t"]: c for c in q["Value"]["_components"]}.get("HardpointType", {}).get("$content", "-") for q in s]  # noqa: E731
        self.need(kinds(full) == kinds(empty), pid, "the two slot lists differ")
        self.need(json.dumps(full).count('"$valueid"') == 1 and json.dumps(full).find('"$valueid"') < (json.dumps(full) + '"$valuereference"').find('"$valuereference"'),
                  pid, "item requests: the first must define the shared link, the others refer to it")
        width, guns, power, seen, places = {"Full": 0, "Half": 0}, [], 0.0, [], []
        for q in full:
            c = {k["$t"]: k for k in q["Value"]["_components"]}
            items = re.findall(r"aircraft_equipment/(\w+)\.json", json.dumps(c.get("TemplateRelationships", {})))
            kind = c.get("HardpointType", {}).get("$content")
            for i in items:
                if not self.need(self.template(f"{EQ}{i}.json"), pid, f"item {i} does not exist"):
                    continue
                e = equipment(i)
                seen.append(i)
                self.need(kind in e["HardpointType"]["$content"].split(","), pid, f"{i} does not fit a {kind} slot")
                power += float(e.get("PowerUsage", {}).get("_val", 0))
                self.need(e.get("AircraftEquipmentID", {}).get("$content") in self.values(EQUIPMENT_IDS), pid, f"{i} has no known AircraftEquipmentID")
                if kind == "Weapon" and i != "empty_slot":
                    guns.append(i)
                    self.need("ACUIPortrait" in e and self.asset(e["ACUIPortrait"]["$content"]), pid, f"weapon {i} has no battle card (crash in launch window)")
            if kind == "Weapon":
                rule = c.get("InventorySlotAddPrerequisites", {}).get("$content", [{}])[0]
                if self.need(rule.get("Width") in width and "SerializedLinkTargeting" not in c, pid, "a weapon slot has no width rule or still has a partner"):
                    width[rule["Width"]] += 1
                    self.need(all(i == "empty_slot" or rule["Width"] == "Full" or equipment(i)["ACEquipmentTileWidth"]["$content"] == "Half" for i in items),
                              pid, f"{items} too wide for its slot")
                self.need("PaperDollPivot" in c, pid, "a weapon slot has no place on the hangar picture")
                places.append([c.get("PaperDollPivot", {}).get(k) for k in "xy"])
        drawn = json.loads((x2.ROOT / "art/xo_slice7_air/pivots.json").read_text(encoding="utf-8"))
        self.need(places == drawn[pid.removeprefix("xo_air_")], pid, f"weapon places {places} are not those of the artist's sheet")
        self.need(width == {"Full": int(r["slots_single"]), "Half": int(r["slots_half"])}, pid, f"weapon slots {width}, table differs")
        self.need(kinds(full).count("Equipment") == int(r["slots_equipment"]), pid, "equipment slots differ from the table")
        self.need(power <= float(r["power"]), pid, f"delivered loadout needs {power:g} power, has {r['power']}")
        self.need(sorted(i for i in seen if i != "empty_slot" and not i.startswith(("afterburner", "engine_")) and i != REACTOR) == sorted(expand(r["delivered_with"])),
                  pid, "delivered items differ from the table")
        self.need({ENGINE, REACTOR} <= set(seen), pid, "engine or armour repair missing")
        able = {a["$t"]: a for i in seen for a in equipment(i).get("ACAbilityDefinitions", {}).get("$content", [])}
        lost = [n for t, n in ABILITIES.items() if t not in able]
        self.need(not lost, pid, f"no item brings {', '.join(lost)} (crash when the fight opens)")
        self.need((able.get("76", {}).get("AllowedManeuvers", "None") != "None") == (r["evasive_roll"] == "yes"), pid, "evasive roll differs from the table")

    def numbers(self, r, t):
        self.need(t["ACManeuverPermitted"]["$content"] == (r["evasive_roll"] == "yes"), r["id"], "ACManeuverPermitted differs from the table")
        for c, k, col, factor in (("HitPoints", "_max", "hp", 1), ("ACArmor", "_max", "armour", 1), ("ACSpeed", "_max", "combat_speed", 1), ("ACTurnSpeed", "_max", "turn", 1),
                                  ("Speed", "_max", "map_speed", 1), ("PowerGeneration", "_max", "power", 1), ("FuelConsumptionRate", "$content", "map_fuel_use", 1),
                                  ("DetectionS", "DetectionRange", "radar", 1), ("Expense", "$content", "expense", 1), ("HitPointRegenerate", "$content", "repair_per_day", REGEN_PER_DAY)):
            self.need(abs(float(t[c][k]) * factor - float(r[col])) < 1e-3, r["id"], f"{c} {float(t[c][k]) * factor:g}, table {r[col]}")

    def project(self, r):
        pid = r["id"]
        path = self.mod / f"template/strategy/projects/engineering/{pid}.json"
        if not self.need(path.exists(), pid, "engineering project missing"):
            return
        c = {k["$t"]: k for k in x.load(path)["asset"]["_components"]}
        effects, gates = c.get("ProjectFSM", {}).get("EntryEffects", {}), json.dumps(c.get("Prerequisites", {}))
        self.need([e["Effect"].get("AircraftType") for e in effects.get("InProgress", []) if e.get("Effect", {}).get("$t") == "StartBuildAircraftEffect"] == [r["type"]],
                  pid, "the project does not start one plane of its type (crash of the aircraft screen)")
        for state, effect in (("Finished", "FinishBuildAircraftEffect"), ("Cancelled", "CancelBuildAircraftEffect")):
            self.need([e.get("$t") for e in effects.get(state, [])] == [effect], pid, f"the project has no {effect}")
        for word in ("HasEmptyHangarPq", "CashPq", "ItemsPq", "ProjectPq"):
            self.need(word in gates, pid, f"the project lacks {word}")
        self.need("Stackable" not in c.get("ProjectMeta", {}).get("$content", "Stackable"), pid, "the project may not be stacked: one hangar, one plane")
        self.need(self.asset(c["Portrait"]["$content"]), pid, "project picture missing")
        if not c["Portrait"]["$content"].endswith(f"/{pid}.png"):
            self.open.append(f"{pid}: the project still shows vanilla's {c['Portrait']['$content'].rsplit('/', 1)[1]}")
        self.need(c.get("Name", {}).get("$content") and c.get("Description", {}).get("$content") and c.get("LocalizableGUID", {}).get("$content") == [], pid,
                  "project without name, text or switched off translation")
        if not self.template(f"ST-::-projects/research/{r['research']}.json"):
            self.open.append(f"{pid}: research {r['research']} is not generated yet")

    def run(self):
        types, icons = self.values(ENUM), self.values(ICONS)
        owners = {}
        for folder in {p.name: p for p in (*(x.VANILLA / PROFILES).glob("*.json"), *(self.mod / PROFILES).glob("*.json"))}.values():
            t = xo_crews.template(f"strategy/aircraft/profiles/xenonaut/{folder.name}")
            owners.setdefault(t["XenonautAircraftType"]["$content"], []).append(folder.stem)
        shown = {m.lower() for m in re.findall(r"xenonaut_aircraft_types::([^,\"]+)", english())}
        for t in types:
            self.need(types.count(t) == 1, "enum", f"{t} stands twice")
        for r in planes():
            self.plane(r, types, icons, owners, shown)
        for r in x.read_csv("air_weapons.csv"):     # our own weapons are written by hand; xo_airsim takes the mode from the table
            if r["status"] == "slice 7":
                mode = equipment(r["id"])["ACAttackMode"]["$content"]
                self.need(mode == r["attack_mode"], r["id"], f"ACAttackMode {mode} differs from the table")
        return self


# ---------------------------------------------------------------- check of the enemy side, on vanilla files with our patches applied
class CheckEnemy(Check):
    def patched(self, rel):
        """the asset of a file as the game sees it: ours or vanilla's, with our patch"""
        own = (self.mod / rel).exists()
        doc = [copy.deepcopy(x.load((self.mod if own else x.VANILLA) / rel)["asset"])]
        patch = self.mod / rel.replace(".json", ".patch")
        if patch.exists():
            log = {}
            x2.patch_run(x.load(patch)["operations"], doc, "xo_air", log)
            for why in filter(None, log.values()):
                self.fail(rel, f"patch does not apply: {why[:160]}")
        return doc[0]

    def exists(self, rel):
        return (self.mod / rel).exists() or (x.VANILLA / rel).exists()

    def guns(self):
        for r in guns():
            rel = f"template/strategy/item/aircraft_equipment/{r['id']}.json"
            if not self.need((self.mod / rel).exists(), r["id"], "gun missing"):
                continue
            e = equipment(r["id"])
            for c, cols in (("ACWeaponDamage", ("dmg_min", "dmg_mid", "dmg_max")), ("ArmourDestruction", ["armour_wear"] * 3), ("ArmourPenetration", ["penetration"] * 3),
                            ("ACAmmo", (None, "ammo", "ammo"))):
                have = [e.get(c, {}).get(k) for k in ("_min", "_val", "_max")]
                self.need(all(col is None or h == num(r[col]) for h, col in zip(have, cols)), r["id"], f"{c} {have} differs from the table")
            for c, col in (("ACWeaponReloadTime", "reload"), ("ACWeaponRange", "range"), ("ACWeaponArc", "arc"), ("ACMinWeaponRange", "range_min")):
                self.need(num(e[c]["$content"]) == num(r[col]), r["id"], f"{c} {e[c]['$content']} differs from the table")
            self.need(json.dumps(e["ProjectileReference"]).count(f"projectiles/{r['projectile']}.json") == 1, r["id"], "other projectile than in the table")
            self.need(self.asset(e["ACUIPortrait"]["$content"]), r["id"], "no battle card (crash in the interception window)")

    def escorts(self):
        steps = {}
        for r in escorts():
            eid = r["id"]
            if not self.need((self.mod / UFOS / f"{eid}.json").exists(), eid, "profile missing"):
                continue
            t, base = (xo_crews.template(f"strategy/aircraft/profiles/alien/{n}.json") for n in (eid, r["base"]))
            self.need(t["HitPoints"]["_max"] == num(r["hp"]) and t["ACArmor"]["_max"] == num(r["armour"]), eid, "Health or plating differs from the table")
            for c in ("UFOType", "ACSpeed", "ACTurnSpeed", "GeoscapeIconID", "ACUIPortrait", "Prototype", "AircraftMeta"):
                self.need(t.get(c) == base.get(c), eid, f"{c} is not {r['base']}'s (the type list of a running campaign is fixed)")
            have = re.findall(r"aircraft_equipment/(ufo_\w+|xo_ufo_\w+)\.json", json.dumps(t["InventoryTemplate"]))
            have = sorted(i for i in have if "passiveregen" not in i)
            self.need(have == sorted(r["guns"].split("+")), eid, f"guns {have}, table {r['guns']}")
            for g in have:
                self.need(self.template(f"{EQ}{g}.json"), eid, f"gun {g} does not exist")
            for item in ("alloys", "alenium"):
                now, was = ([c["_val"] for c in find_items(q["InventoryTemplate"], item)] for q in (t, base))
                self.need(now == [num(r[item])] and now[0] <= was[0] / 2, eid, f"carries {now} {item}, vanilla {was}: more than half")
            self.need(len(list(find_items(t["InventoryTemplate"], f"datacore_{r['base']}"))) == 1, eid, "datacore lost")
            for lead in (False, True):
                rel = f"{PRODUCERS}/{producer(eid, lead)}"
                self.need((self.mod / rel).exists() and f"profiles/alien/{eid}.json" in (self.mod / rel).read_text(encoding="utf-8"), eid,
                          f"producer {producer(eid, lead)} missing or wrong")
            steps.setdefault(r["base"], []).append((int(r["from_day"]), int(r["until_day"])))
        for base, spans in steps.items():
            spans.sort()
            self.need(all(a[1] + 1 == b[0] for a, b in zip(spans, spans[1:])), base, f"steps {spans} leave a gap or overlap")
        self.need(min((s[0][0] for s in steps.values()), default=0) >= FROM_DAY, "escorts", f"a step starts before day {FROM_DAY}")

    def wings(self, column):
        invasion = x.load(x.VANILLA / TIMELINE)["asset"]
        first = {}
        for wave in next(c for c in invasion["_components"] if c["$t"] == "Timeline")["$content"]:
            text = json.dumps(wave)
            for ref in set(re.findall(r'"DefinitionRef": \{"\$content": "ST-::-([^"]+)"', text)):
                key = ref.removesuffix(".json")
                first[key] = min(first.get(key, 9999), wave_day(text) or 0)
        later = "".join((x.VANILLA / f).read_text(encoding="utf-8-sig") for f in CAMPAIGN)
        steps, rows = {r["id"]: r for r in escorts()}, {r["definition"]: r for r in wings()}
        every = {p.relative_to(root / MISSIONS).as_posix().removesuffix(".json") for root in (x.VANILLA, self.mod) for p in (root / MISSIONS).rglob("*.json")}
        plated = {r["id"] for r in x.read_csv("air_ufos.csv") if r["armour"] != r["armour_vanilla"]}
        largest = 0
        for name in sorted(every):
            rel = f"{MISSIONS}/{name}.json"
            raw = x.VANILLA / rel
            if not isinstance(x.load(raw if raw.exists() else self.mod / rel).get("asset"), dict):
                continue
            now = squads(self.patched(rel))
            was = squads(x.load(raw)["asset"]) if raw.exists() else None
            changed = was is None or now != was
            day = first.get(name, 9999)
            if was is not None and any(kind_of(p) in plated for _, q in was for p in q):
                self.need(day >= FROM_DAY, name, f"a UFO with new plating flies from day {day}, before {FROM_DAY}")
            for _, q in now:
                largest = max(largest, len(q))
                self.need(len(q) <= PLACES, name, f"{len(q)} aircraft in one squadron, the code has {PLACES} places")
                for p in q:
                    self.need(self.exists(f"{PRODUCERS}/{p['$content'].split('-::-')[-1]}"), name, f"producer {p['$content']} does not exist")
                    self.need("dropship" not in p["$content"], name, "a dropship in an alien squadron")
            r = rows.get(name)
            if not changed:
                self.need(not r or not r["action"].startswith("patch") or r[column] == r["vanilla"] and not r["leader_new"], name, "patch missing: still vanilla's wing")
                continue
            if was is None:
                continue        # new hunters: see hunters()
            if not self.need(r and r["action"].startswith("patch"), name, "changed, but air_wings.csv does not say so"):
                continue
            if day < 9999:
                self.need(day >= FROM_DAY, name, f"changed, but flies from day {day}")
            else:
                self.need(name in later, name, "changed, but no timeline draws it")
                day = 304       # only drawn after the invasion phases
            if not self.need(len(was) == len(now), name, "a squadron is lost"):
                continue
            for (_, a), (_, b) in zip(was, now):
                self.need(sorted(map(kind_of, b[1:])) == sorted(wing_for(r, column, [kind_of(p) for p in a[1:]])), name, f"escorts {[kind_of(p) for p in b[1:]]}, table {r[column]}")
                self.need(b[0] == a[0] if not r["leader_new"] else kind_of(b[0]) == r["leader_new"] and steps[r["leader_new"]]["base"] == kind_of(a[0]), name, "wrong leader")
                for p in b:
                    if kind_of(p) in steps:
                        self.need(int(steps[kind_of(p)]["from_day"]) <= day, name, f"{kind_of(p)} already on day {day}")
        self.places(largest)
        extra = [p.relative_to(self.mod / MISSIONS).as_posix() for p in (self.mod / MISSIONS).rglob("*.patch")]
        self.need(all(e.removesuffix(".patch") in rows for e in extra), "missions", "patches the table does not know")

    def places(self, largest):
        """More than three on one side throws in vanilla. The module `wings` makes the places and cannot be switched off; `bigwings` is only about our side."""
        src = self.mod / "src/Overhaul.cs"
        code = src.read_text(encoding="utf-8-sig") if src.exists() else ""
        self.need(largest <= VANILLA_PLACES or re.search(r'\("wings",[^\n]*WingsModule\(\),\s*"[^"]+"', code), "wings",
                  f"wings of {largest}, but the code has no module `wings` that refuses to be switched off (use --three)")

    def hunters(self, column):
        new = {r["definition"]: r for r in wings("hunter_new")}
        types = {x.load(p)["asset"]["$t"] for p in (x.VANILLA / MISSIONS / "air_superiority").glob("*.json")}
        for name, r in new.items():
            rel = f"{MISSIONS}/air_superiority/{name}.json"
            if not self.need((self.mod / rel).exists(), name, "hunter mission missing"):
                continue
            a = self.patched(rel)
            # only this kind of mission hunts, and its code skips every squadron with a dropship in it (AirSuperiorityMission.IsValidTarget)
            self.need({a["$t"]} == types and a["MissionType"] == "Air Superiority", name, "not an air superiority mission: its prey is not known")
            for _, q in squads(a):
                self.need([kind_of(p) for p in q] == [r["leader"]] + r[column].split("+"), name, f"flies as {[kind_of(p) for p in q]}")
        was, now = (list(draws(a)) for a in (x.load(x.VANILLA / TIMELINE)["asset"], self.patched(TIMELINE)))
        self.need([w[:2] for w in was] == [n[:2] for n in now], "timeline", "tables lost or moved")
        seen = dict.fromkeys(new, 0)
        for (day, _, a), (_, _, b) in zip(was, now):
            where = f"timeline day {day}"
            want = next((n for n, (_, lo, hi) in HUNTERS.items() if lo <= (day or 0) <= hi), None) if any(map(is_hunt, a)) else None
            got = [mission(e).split("/")[-1] for e in b if mission(e).split("/")[-1] in new]
            self.need(got == ([want] if want else []), where, f"new hunters {got}, expected {want}")
            for g in got:
                seen[g] += 1
            self.need([e for e in a if not is_hunt(e)] == [e for e in b if not is_hunt(e)], where, "another mission of this wave changed")
            self.need(abs(sum(e[0] for e in a if is_hunt(e)) - sum(e[0] for e in b if is_hunt(e))) < 0.01, where, "hunters together became more or less likely")
            self.need((day or 0) >= FROM_DAY or a == b, where, "changed too early")
        for name, n in seen.items():
            self.need(n, name, "no wave of the timeline draws it")

    def ufos(self):
        table = {r["id"]: r for r in x.read_csv("air_ufos.csv")}
        for f in sorted((x.VANILLA / UFOS).glob("*.json")):
            rel, r = f"{UFOS}/{f.name}", table.get(f.stem)
            old, now = (next((c for c in a["_components"] if c["$t"] == "ACArmor"), {}) for a in (x.load(f)["asset"], self.patched(rel)))
            if r:
                self.need(old.get("_max") == num(r["armour_vanilla"]), f.stem, f"vanilla plating is {old.get('_max')} now, table {r['armour_vanilla']}")
            want = num(r["armour"]) if r else old.get("_max")
            self.need(now.get("_max") == want and now.get("_val") == (want if r else old.get("_val")), f.stem, f"plating {now.get('_max')}, expected {want}")
            self.need(not (self.mod / rel).exists(), f.stem, "a copy instead of a patch")

    def dropships(self):
        """Hunters skip a squadron by the DropshipID of its members: dropships must keep one, our planes may not have one."""
        found = 0
        for name in sorted({p.stem for root in (x.VANILLA, self.mod) for p in (root / PROFILES).glob("*.json")}):
            t = xo_crews.template(f"strategy/aircraft/profiles/xenonaut/{name}.json")
            ship = t.get("DropshipID", {}).get("$content", "None") != "None"
            found += ship
            self.need(ship == name.startswith("dropship"), name, "a dropship the hunters would chase" if not ship else "counts as a dropship")
        self.need(found, "dropships", "no profile with a DropshipID found")

    def torpedoes(self):
        for r in planes(every=True):
            if not r["torpedo_max"]:
                continue
            inv = next(c for c in x.load(self.mod / PROFILES / f"{r['id']}.json")["asset"]["_components"] if c["$t"] == "InventoryTemplate")
            free = 0
            for q in inv["Value"]["_components"][0]["ManyLinkTemplates"][SLOTS]:
                c = {k["$t"]: k for k in q["Value"]["_components"]}
                if c.get("HardpointType", {}).get("$content") != "Weapon":
                    continue
                rules = c["InventorySlotAddPrerequisites"]["$content"]
                bans = {k["Value"]["$content"] for p in rules if p["$t"] == "ForwardInventorySlotPq" and p["Forward"] == "Slotable" and p["Delegate"]["Operator"] == "None"
                        for k in p["Delegate"]["Children"]}
                free += not set(torpedo_ids()) <= bans
                self.need(any(p["$t"] == "PairedSlotAircraftEquipmentWidthPq" for p in rules), r["id"], "width rule lost")
            self.need(free == int(r["torpedo_max"]), r["id"], f"{free} hardpoints take torpedoes, table {r['torpedo_max']}")

    def run(self, three=False):
        super().run()
        column = "wing_a" if three else "wing_b"
        self.guns()
        self.escorts()
        self.wings(column)
        self.hunters(column)
        self.ufos()
        self.dropships()
        self.torpedoes()
        return self


@functools.lru_cache(None)
def english():
    return "\n".join(line for f in (x.VANILLA / "data/common/localization/locales").rglob("*.csv")
                     for line in f.open(encoding="utf-8-sig", errors="replace") if "xenonaut_aircraft_types::" in line)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="xo_air", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("gen", "check", "verify"))
    p.add_argument("mod", nargs="?", default="_xo_next")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--three", action="store_true", help="wings of three at most (column wing_a)")
    a = p.parse_args()
    mod = x.ensure_mod(a.mod)
    if a.cmd == "gen" and a.mod != "_xo_next" and not a.mod.startswith("_gen"):
        raise SystemExit("xo_air: only mods/_xo_next is worked on; the other copies are frozen or live")
    xo_crews.use(a.mod)
    if a.cmd == "check":
        c = CheckEnemy(mod).run(a.three)
        print("\n".join([f"OPEN {o}" for o in c.open] + [f"FAIL {b}" for b in c.bad]))
        print(f"xo_air: {len(c.bad)} faults, {len(c.open)} open, {len(planes())} planes, {len(escorts())} escorts, {sum(r['action'].startswith('patch') for r in wings())} wings")
        return bool(c.bad)
    b = Build(mod, a.three).run()
    if a.cmd == "verify":
        stale = [rel for rel, d in b.out.items() if not (mod / rel).exists() or (mod / rel).read_text(encoding="utf-8") != x.dump(d)]
        print("\n".join(f"STALE {s}" for s in stale) or f"ok: {len(b.out)} files are what gen writes")
        return bool(stale)
    for t in b.pictures:
        print(f"PICTURE missing: {t}")
    if not a.dry_run:
        for rel, d in b.out.items():
            (mod / rel).parent.mkdir(parents=True, exist_ok=True)
            (mod / rel).write_text(x.dump(d), encoding="utf-8", newline="\n")
    print(f"{'would write' if a.dry_run else 'wrote'} {len(b.out)} files, {len(b.pictures)} pictures missing")
    return 0


if __name__ == "__main__":
    sys.exit(main())
