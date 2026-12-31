"""xo_machines: builds the player machines of slice 6 from balance/hulls.csv and hull_plates.csv. Nothing it writes is edited by hand.

  python tools/xo_machines.py gen <mod> [--dry-run] [--ahead REGEX]
  python tools/xo_machines.py list <mod>        what is held back, and which pictures are still vanilla ones

Two hulls are 3x3 tiles big (BIG). The slot rules of the mech guns are in xo_gen.build_mech.
Per hull with status `final`: strategy actor, armour, composite plates, wreck (GC + ST), loadout, loadout profile and the engineering
projects: build, rebuild from the wreck, cheaper rebuild of the Field Workshop, plates. Per rank one ground combat actor.
A project whose research or cost item does not exist yet is held back (not written, or deleted) and listed; run `gen` again when it is
there. The tree generator waits for the project and this one for the research: `--ahead xo_tank_siege` writes the projects of that
research first, then run `xo_tree.py gen`, then this again without the flag.
Pictures: ours when the file lies in the mod, else a vanilla one; run `gen` again after pictures are installed.
"""
import argparse
import json
import re
import sys

import xo_gen as x

INF = float("inf")
ROLLS = "Move,Turn,Crushing,EMPVulnerable,PsionicInvulnerable,InvisibleInventory,InjuryImmune"
RANKS = {   # GC flags: MARS has Crushing; mechs open doors (Interact); nobody vaults or climbs (spec, amendments 4 and 11)
    "xo_tank": ("Tank", ROLLS),
    "xo_mech": ("Mech", ROLLS.replace("Crushing", "Interact")),
    "xo_tank_big": ("Carrier", ROLLS),
    "xo_mech_big": ("Assault Mech", ROLLS),
}
# The 3x3 machines (amendment 13). The size is a component of the ground combat actor; the game finds that actor by rank and does not copy
# the size from the strategy actor, so they have ranks of their own. The code (src/Machines) knows a big machine by this size alone.
BIG = {"xo_tank_big", "xo_mech_big"}
FOOTPRINT = {"tiles": [-2, 0, -2, 5, 1, 5], "$t": "FootprintProfile"}
SLOT_MASTERS = {    # the turrets' two masters: the slot rule of vanilla names mars and ares, ours come on top
    "template/groundcombat/masters/item/weapon/weapon_primary_vehicle_marsares": "xo_tank",
    "template/groundcombat/masters/item/weapon/weapon_secondary_vehicle_marsareas": "xo_tank",
}
WRECK_SELL = 0.1        # of the price, as vanilla's MARS ($250,000 -> $25,000)
WORKSHOP = "xo_field_workshop"
WORKSHOP_CASH = 0.5     # of rebuild_cash; the hours stay (amendment 5: nothing gets repaired faster)
PLATES = "xo_vehicle_plates"
MASTER = "engineering_duration5"        # only the frame: every project has its own ProgressPoints (man-hours of the table)
SECONDARY = {"vehicle_smokelauncher", "vehicle_smg_ballistic"}   # modules that go into the second slot
MODULE = {"vehicle_lmg_ballistic": "a Ballistic Heavy Machinegun", "vehicle_smokelauncher": "a Smoke Launcher", "xo_mech_gun_mag": "a MAG Mech Gun",
          "vehicle_rocket_standard": "your current rocket launcher", "vehicle_cannon_ballistic": "your current cannon",
          "vehicle_smg_ballistic": "autorifle", "xo_mech_cannon_rail": "a Rail Mech Cannon"}
# Turrets every base has without limit from day 1 (GeoBaseSystem.cs:355) and that upgrade projects replace in stores and loadouts. A finished
# upgrade cancels every order in work that delivers the item it replaces (UpgradeItemsEffect.cs:48-74), so no project may deliver one of them.
STOCKED = {"vehicle_rocket_standard", "vehicle_cannon_ballistic", "vehicle_smg_ballistic"}
TEXT = {    # what it is good and bad at; the numbers come from the table
    "xo_tank_hunter": "It is fast enough to reach a flank and fire in the same turn, but its armour is thin.",
    "xo_tank_scimitar": "It pins groups with the machinegun and covers our soldiers with smoke.",
    "xo_tank_siege": "Its armour is heavier than that of any other tank of its day and it breaks through walls, but it is slow.",
    "xo_mech_spiritwolf": "It walks through doors like a soldier, but it cannot climb a ladder or jump over anything.",
    "xo_mech_timberwolf": "It is tougher and aims much better than the Spiritwolf. It walks through doors, but it cannot climb a ladder or jump over anything.",
    "xo_mech_ursa": "It beats a Goliath on its own. It stands on 3x3 tiles, so it is too big for doors and stairs, but it breaks through thin walls. "
                    "It needs one free seat in the dropship.",
    "xo_apc_mastiff": "Six soldiers can ride inside, but cannot see or shoot there. Getting in costs 10 Time Units. "
                      "It needs one free seat, its riders keep theirs. It stands on 3x3 tiles: too big for doors, but it breaks thin walls. "
                      "If it is destroyed, its riders are wounded.",
}
# The same for the two rebuild projects, whose text is longer by the wreck: he had this machine already, so only what matters at the launch.
TEXT_AGAIN = {
    "xo_apc_mastiff": "Six soldiers can ride inside, but cannot see or shoot there. It needs one free seat and stands on 3x3 tiles, too big for doors "
                      "and stairs. If it is destroyed, its riders are wounded.",
}
TEXT_MOST = 420     # letters an engineering text may have


def fixed(v, t):
    return {"_min": float(v), "_val": float(v), "_max": float(v), "$t": t}


def upto(v, t, mx=None):
    return x.rng(v, float(v) if mx is None else mx) | {"$t": t}


def short(h):
    return h["id"].split("_", 2)[2]                     # xo_tank_hunter -> hunter


def armour_id(h):
    return f"xo_{short(h)}"


def hulls():
    out = [h for h in x.read_csv("hulls.csv") if h["status"] == "final"]
    for h in out:
        if h["rank"] not in RANKS or h["id"] not in TEXT or [m for m in h["delivered_with"].split(";") if m not in MODULE]:
            raise SystemExit(f"xo_machines: {h['id']}: rank, TEXT or MODULE entry missing in this tool")
    return out


# ---------------------------------------------------------------- pieces
def fits(h, every):
    """Slot rule of a hull's armour: its rank, and Health on this side of the middle between it and the next hull of that rank, so
    that no Hunter wears Siege plates and a small change of the table does not undress a tank in a running campaign."""
    hp = float(h["hp"])
    others = [float(o["hp"]) for o in every if o["rank"] == h["rank"] and o["id"] != h["id"]]
    pq = [{"Species": {"Value": "mechanical", "IsSet": True}, "Group": {"Value": None, "IsSet": False}, "Ethnicity": {"Value": None, "IsSet": False},
           "Gender": {"Value": None, "IsSet": False}, "Variant": "Unlocks", "$t": "BodyIDPq"},
          {"Target": x.comp("Rank", h["rank"]), "Variant": "Unlocks", "$t": "ComponentPq"}]
    for op, near in (("GreaterThan", max((o for o in others if o < hp), default=None)), ("LessThan", min((o for o in others if o > hp), default=None))):
        if near is not None:
            pq.append({"ComponentType": "Common.Components.UnmodifiedHitPoints", "RangeFieldType": "Maximum", "Value": (hp + near) / 2,
                       "ComparisonOperatorType": op, "Variant": "Unlocks", "$t": "RangeComparisonOperatorPq"})
    if hp in others:
        raise SystemExit(f"xo_machines: {h['id']}: two hulls of rank {h['rank']} with the same Health cannot be told apart")
    return x.comp("InventorySlotAddPrerequisites", [{"Prerequisite": {"Forward": "Slot", "Delegate": {
        "Operator": "All", "Number": 0, "selector": {"OneComponent": "Xenonauts.Common.Components.Item.InventorySlotOwnerLink", "$t": "OneEntitySe"},
        "prerequisites": pq, "Variant": "Unlocks", "$t": "ADelegatePq"}, "Variant": "Unlocks", "$t": "ForwardInventorySlotPq"},
        "Variant": "Unlocks", "$t": "IgnoreInTestWrapperPq"}])


def shell(row):
    """Health, resistances and penetration reduction of one armour row, and the same in words."""
    res = {k: {"_min": 0.0, "_val": float(v), "_max": 100.0} for k, v in
           (("kinetic", row["kinetic"]), ("shock", row["shock"]), ("chemical", row["chemical"]), ("default", 0), ("thermal", row["thermal"]), ("gas", 100),
            ("psionic", 100), ("suppression", 100), ("alien_atmosphere", 100), ("energy", row["energy"]))}
    comps = [upto(row["armour"], "HitPoints"), res | {"$t": "Resistances"}]
    if float(row["pen_reduction"]):
        comps.append(upto(row["pen_reduction"], "ArmourPenetrationReduction", 100.0))
    text = (f"It turns aside {row['kinetic']}% of kinetic damage and {row['energy']}% of energy damage" +
            (f", and {row['thermal']}% of thermal damage such as rockets and fire. EMP still does full damage." if float(row["thermal"]) else
             ". Rockets, fire and EMP still do full damage."))
    return comps, text


def item_request(ref, first, inside=None):
    link = {"$t": "ItemRequest", "$valuetype": "Xenonauts.Common.Components.Item.GeoBaseItemRequestStrategy", "$valueid": "-18"} if first else \
        {"$t": "ItemRequest", "$valuereference": "-18"}
    asset = "Common.Content.AssetReference`1[[Artitas.Template, Assembly-CSharp, Version=0.0.0.0, Culture=neutral, PublicKeyToken=null]]"
    return {"Value": {"_components": ([inside] if inside else []) + [{"$content": ref, "$t": "ItemID", "$valuetype": asset}, link,
            x.comp("ItemRequestStatus", "Pending"), {"_min": 0.0, "_val": 1.0, "_max": INF, "$t": "Quantity"}]}, "$t": "0"}


def links(kind, values):
    return {"OneLinkTemplates": {}, "ManyLinkTemplates": {f"Xenonauts.Common.Components.Item.{kind}": values}, "ShallowReferenceTemplates": {},
            "ListTemplates": {}, "$t": "TemplateRelationships"}


def slot(name, request):
    return {"Value": {"Parent": x.tref(f"GC-::-masters/loadout/combatant/structure/slot_{name}"), "_components": [links("InventoryLink", [request])]}, "$t": "0"}


def loaded(ammo):
    """The magazine inside a gun, in the form of vanilla's MARS loadout."""
    s = {"Value": {"_components": [
        x.comp("ComposableFormatter", "{$ID} InventorySlot - {InventorySlotType} [{InventorySlotOwner}]"),
        x.comp("InventorySlotMeta", "CanApplyModifiers,WillApplyModifiers"), {"_min": 0.0, "_val": 1.0, "_max": 1.0, "$t": "InventorySlotSize"},
        x.comp("InventorySlotType", [x.comp("FirearmSlots", "Ammo")]), links("InventoryLink", [item_request(ammo, False)])]}, "$t": "0"}
    return {"Value": {"_components": [links("InventorySlotsLink", [s])]}, "$t": "InventoryTemplate",
            "$valuetype": "Artitas.Core.Utils.Reference`1[[Artitas.Template, Assembly-CSharp, Version=0.0.0.0, Culture=neutral, PublicKeyToken=null]]"}


class Build:
    def __init__(self, mod, ahead=None):
        self.mod, self.ahead, self.out, self.held, self.pictures = mod, ahead, {}, {}, []
        self.replaced = self.upgraded()

    def exists(self, ref):
        rel = f"template/{x.SCREEN[ref[:2]]}/{ref.split('-::-', 1)[1]}"
        return rel in self.out or (self.mod / rel).exists() or (x.VANILLA / rel).exists()

    def picture(self, ref, instead):
        code, rest = ref.split("-::-", 1)
        if (self.mod / f"texture/{x.SCREEN[code]}/{rest}").exists():
            return ref
        self.pictures.append(f"texture/{x.SCREEN[code]}/{rest}")
        return instead

    def put(self, rel, parent, name, comps):
        self.out[f"template/{rel}.json"] = x.doc(parent, name, comps)

    def default_ammo(self, gun):
        ref = f"ST-::-item/weapon/{gun}.json"
        path = self.mod / f"template/strategy/item/weapon/{gun}.json"
        own = {c["$t"]: c for c in x.load(path)["asset"]["_components"]} if path.exists() else x.resolve(ref)
        return own["DefaultAmmo"]["$content"]

    def upgraded(self):
        """every item an upgrade project replaces, in vanilla, in the mod and in its patches"""
        out = set()
        for base in (x.VANILLA, self.mod):
            for f in (*(base / "template/strategy/projects").rglob("*.json"), *(base / "template/strategy/projects").rglob("*.patch"), *(base / "patches").glob("*.patch")):
                t = f.read_text(encoding="utf-8-sig")
                if "UpgradeItemsEffect" in t:
                    out |= set(re.findall(r'"From"\s*:\s*\{\s*"\$content"\s*:\s*"([^"]+)"', t))
        return out

    def project(self, pid, name, text, picture, cash, hours, gates, items, wreck, done, order, first, without=None):
        """`wreck` is taken from the base and shows the project only while one is owned; `without` = a research that hides it."""
        parent = f"ST-::-masters/projects/engineering/{MASTER}.json"
        player = {"Player": "xenonauts", "$t": "PlayerSe"}
        pq = [{"Operator": "All", "Number": 0, "selector": player, "prerequisites": [{"value": float(cash), "Variant": "Cost", "$t": "CashPq"}],
               "Variant": "Cost", "$t": "ADelegatePq"}]
        research = lambda r: {"Project": x.tref(f"ST-::-projects/research/{r}.json"), "Status": "Finished", "Variant": "Unlocks", "$t": "ProjectPq"}
        pq += [research(g) for g in gates]
        if without and self.exists(f"ST-::-projects/research/{without}.json"):
            pq.append({"Operator": "None", "Number": 0, "Children": [research(without)], "Variant": "Unlocks", "$t": "LogicPq"})
        if wreck:
            items = f"{wreck}:1" + (f";{items}" if items else "")
            pq.append({"Operator": "All", "Number": 0, "selector": player, "prerequisites": [
                {"Selector": {"Group": "Xenonauts.Strategy.Components.GeoBaseGroup", "$t": "GEntitySe"}, "Quantity": 1, "Item": x.tref(f"ST-::-{wreck}.json"),
                 "Consumes": True, "SlotType": x.stores(), "Variant": "Unlocks", "$t": "AggregateItemsPq"}], "Variant": "Unlocks", "$t": "ADelegatePq"})
        pq.append({"Operator": "All", "Number": 0, "selector": {"Target": None, "$t": "MyGeoBaseSe"}, "prerequisites": x.items_pq(items),
                   "Variant": "Cost", "$t": "ADelegatePq"})
        rel = f"template/strategy/projects/engineering/{pid}.json"
        cancels = self.replaced & set(re.findall(r'"Item": \{"\$content": "([^"]+)"', json.dumps(done)))
        if cancels:
            raise SystemExit(f"xo_machines: {pid} delivers {', '.join(sorted(cancels))}: an upgrade project would cancel it while it is in work")
        missing = [f"research {g}" for g in gates if not self.exists(f"ST-::-projects/research/{g}.json")] + \
                  [i.rsplit(":", 1)[0] for i in items.split(";") if not self.exists(f"ST-::-{i.rsplit(':', 1)[0]}.json")]
        if missing and not (self.ahead and any(re.fullmatch(self.ahead, m.split(" ")[-1]) for m in missing)):
            self.held[rel] = missing
            return
        self.out[rel] = x.doc(parent, pid, x.no_loc(parent) + [
            {"_min": 0.0, "_val": 0.0, "_max": float(hours), "$t": "ProgressPoints"}, x.comp("Name", name), x.comp("Description", text),
            x.comp("Portrait", picture), x.comp("Prerequisites", pq),
            {"TriggerEffects": {}, "EntryEffects": {"Finished": done}, "ExitEffects": {}, "Prerequisites": {}, "State": "Setup", "$t": "ProjectFSM"},
            x.comp("SortCategoriesReference", [x.tref("ST-::-sort_categories/project/engineering/vehicles.json")]), x.comp("SortOrder", float(order)),
            x.comp("ProjectMeta", "Repeatable,Stackable,Cancellable,CompleteNotification" + (",AvailableNotification" if first else "")), x.says_text()])

    # ------------------------------------------------------------ one hull
    def armour(self, h, every):
        aid, name = armour_id(h), h["name"].split()[0]
        comps, words = shell(h)
        self.put(f"groundcombat/item/armour/mechanical/xenonaut/{aid}", "GC-::-masters/item/armour/armour_mechanical.json", aid, [
            x.comp("LocalizableGUID", []), x.comp("Name", f"{name} Hull Armour"), x.comp("Description", f"The standard armour of the {name}. {words}"),
            *comps, x.recovered(f"ST-::-item/armour/mechanical/xenonaut/{aid}.json"), x.comp("ArmorID", aid),
            x.comp("Portrait", "GC-::-ui/item/armor/basic.png"), fits(h, every), x.says_text()])      # the plates inherit it
        return {aid: f"{name} Hull Armour"}

    def plates(self, p, h, order):
        aid, name = armour_id(h), h["name"].split()[0]
        comps, words = shell(p)
        self.put(f"groundcombat/item/armour/mechanical/xenonaut/{p['id']}", f"GC-::-item/armour/mechanical/xenonaut/{aid}.json", p["id"], [
            x.comp("Name", p["name"]), x.comp("Description", f"Bolt-on plates for the {name}, worn instead of its standard armour. {words}"),
            *comps, x.recovered(f"ST-::-item/armour/mechanical/xenonaut/{p['id']}.json"),
            x.comp("Portrait", self.picture(f"GC-::-ui/item/armor/{p['id']}.png", "GC-::-ui/item/armor/basic.png"))])
        self.project(p["id"], p["name"], f"Produces one set of {p['name'].split(' ', 1)[1]} for one {name}. It raises the armour from {h['armour']} to {p['armour']}. {words}",
                     self.picture(f"ST-::-ui/engineering/{p['id']}_project.png", self.engineering(h)), p["cash"], p["man_hours"], [p.get("research") or PLATES, h["research"]], p["items"], None,
                     [give([f"item/armour/mechanical/xenonaut/{p['id']}"])], order, True)
        return {p["id"]: p["name"]}

    def engineering(self, h):
        return self.picture(f"ST-::-ui/engineering/{h['id']}.png", "ST-::-ui/engineering/" + ("vehicle_mars.png" if h["kind"] == "tank" else "xo_droid_mk1.png"))

    def hull(self, h, n):
        hid, aid, name, first = h["id"], armour_id(h), h["name"], h["name"].split()[0]
        wreck, corpse = f"wreckage_{hid}", f"corpse_{hid}"
        loadout = f"mechanical^xenonaut^default^{hid}"
        cash = float(h["cash"])
        guns = h["delivered_with"].split(";")
        ammo = [self.default_ammo(g) for g in guns]
        body = {"Dead": x.tref(f"GC-::-item/corpse/{corpse}.json"), "Unconscious": x.tref(f"GC-::-item/corpse/{corpse}.json"), "$t": "RecoveredBody"}
        head = x.comp("PortraitLayers", [self.picture(f"ST-::-ui/portraits/character/{aid}^head.png", "ST-::-ui/portraits/character/" +
                                                     ("mars^head.png" if h["kind"] == "tank" else "xo_droid^head.png"))])
        for state in ("dead", "stunned"):
            self.picture(f"GC-::-ui/item/corpse/mechanical^xenonaut^{aid}^{state}^default^default.png", "")
        self.picture(f"ST-::-ui/paperdoll/armour/{aid}^default^armour.png", "")
        # strategy actor: Health, Time Units, rank and wreck are copied from here into the mission
        self.put(f"strategy/actor/combatant/mechanical/xenonauts/{hid}", "ST-::-masters/actor/combatant/mechanical/xenonauts/mechanical.json", hid, [
            x.comp("LocalizableGUID", []), x.comp("Rank", h["rank"]),
            {"$content": f"GC-::-item/armour/mechanical/xenonaut/{aid}.json", "$t": "DefaultArmour", "$valuetypekey": "ar_Template"},
            {"Target": f"ST-::-loadout_profiles/{hid}.json", "$t": "DefaultLoadoutProfile", "$valuetype": "Xenonauts.Strategy.Components.ReferencedDefaultLoadoutProfileStrategy"},
            {aid.upper(): 0, "$t": "KeyedCounter"}, x.comp("NameFormatter", f"{first}-{{{aid.upper()}}}"), head, body,
            fixed(h["accuracy"], "Accuracy"), fixed(100, "Bravery"), fixed(h["hp"], "HitPoints"), fixed(h["reflexes"], "Reflexes"),
            fixed(h["strength"], "Strength"), fixed(h["tu"], "TimeUnits"), x.comp("Expense", float(h["upkeep"])), x.comp("SellPrice", float(h["sell"])),
            x.comp("SortOrder", 2092.0 - n), x.comp("SItemMeta", "Transferable,Sellable,Unique")])
        # loadout and profile
        inventory = [slot("armor", item_request(f"ST-::-item/armour/mechanical/xenonaut/{aid}.json", True))]
        inventory += [slot("secondary" if g in SECONDARY else "primary", item_request(f"ST-::-item/weapon/{g}.json", False, loaded(a))) for g, a in zip(guns, ammo)]
        self.put(f"strategy/loadout/combatant/{loadout}", "GC-::-masters/loadout/combatant/mechanical_xenonaut", loadout, [links("InventorySlotsLink", inventory)])
        self.put(f"strategy/loadout_profiles/{hid}", "ST-::-masters/loadout_profiles/mechanical.json", hid, [
            x.comp("LocalizableGUID", []), x.comp("Name", name), x.comp("Portrait", "ST-::-loadout_profile/none.png"),
            {"$content": f"ST-::-loadout/combatant/{loadout}.json", "$t": "InventoryTemplate", "$valuetypekey": "ar_Template"}])
        # wreck
        self.put(f"groundcombat/item/corpse/{corpse}", "GC-::-masters/item/corpse.json", corpse, [
            x.comp("LocalizableGUID", []), x.comp("Name", f"{first} Wreck"), x.recovered(f"ST-::-item/{wreck}.json"), upto(100, "Weight")])
        self.put(f"strategy/item/{wreck}", "ST-::-masters/items/default.json", wreck, [
            x.comp("LocalizableGUID", []), x.comp("Name", f"{first} Wreck"), x.comp("SellPrice", cash * WRECK_SELL), x.comp("SortOrder", 2104.0 + n),
            x.comp("SItemMeta", "ExcludeFromArmory,Transferable,Sellable"), fixed(1, "Weight")])
        # projects: the kit first, then the actor, because the new machine takes its loadout from the stores
        new = [(g, a) for g, a in zip(guns, ammo) if g not in STOCKED]
        done = [give([f"item/armour/mechanical/xenonaut/{aid}"] + [f"item/weapon/{g}" for g, _ in new]),
                *(unlimited([a for _, a in new]) if new else ()), recruit(hid)]
        kit = " and ".join(MODULE[g] for g in guns)
        words, more = ((f"It has {h['hp']} Health and {h['tu']} Time Units and comes with {kit}. {t} EMP hurts it badly. "
                        f"Upkeep: ${float(h['upkeep']):,.0f} a month.") for t in (TEXT[hid], TEXT_AGAIN.get(hid, TEXT[hid])))
        art = self.engineering(h)
        burnt = self.picture(f"ST-::-ui/engineering/{hid}_wreckage.png", art)
        shop = self.picture(f"ST-::-ui/engineering/{hid}_workshop.png", burnt)
        self.project(hid, name, f"Produces one {name}. {words}", art, cash, h["man_hours"], [h["research"]], h["items"], None, done, 284 + n, True)
        again = f"Rebuilds one {name} from a recovered {first} Wreck. {more}"
        if (n_most := max(len(again) + 38, len(f"Produces one {name}. {words}"))) > TEXT_MOST:
            raise SystemExit(f"xo_machines: {hid}: a text of {n_most} letters, {TEXT_MOST} may be")
        self.project(f"{hid}_wreckage", f"{name} (Rebuild)", again, burnt, h["rebuild_cash"], h["rebuild_hours"], [h["research"]], "", f"item/{wreck}", done,
                     284.3 + n, False, without=WORKSHOP)
        self.project(f"{hid}_workshop", f"{name} (Workshop)", again + " The Field Workshop halves the price.", shop,
                     float(h["rebuild_cash"]) * WORKSHOP_CASH, h["rebuild_hours"], [h["research"], WORKSHOP], "", f"item/{wreck}", done, 284.4 + n, False)

    def run(self):
        every = hulls()
        plates = {h["id"]: [p for p in x.read_csv("hull_plates.csv") if p["hull"] == h["id"]] for h in every}
        for file, target, ids in (("ranks", "data/common/enums/ranks.json", list(RANKS)),
                                  ("armor_identifiers", "data/groundcombat/enums/armor_identifiers.json", [armour_id(h) for h in every])):
            self.out[f"patches/xo_machine_{file}.patch"] = x.patch(target, [{"op": "add", "path": "/$content/-", "value": i} for i in ids])
        for master, like in SLOT_MASTERS.items():
            pq = "/_components/<InventorySlotAddPrerequisites>/$content/0/Prerequisite/Delegate/prerequisites"
            self.out[f"{master}.patch"] = x.patch(f"{master}.json", [{"op": "test", "path": f"{pq}/1/Value/$content", "value": "ares"}] + [
                {"op": "add", "path": f"{pq}/-", "value": x.rank_pq(r)} for r in RANKS if r.startswith(like)])
        for rank, (label, flags) in RANKS.items():
            h = next(h for h in every if h["rank"] == rank)     # values and wreck of the first hull; the strategy actor replaces them
            wreck = x.tref(f"GC-::-item/corpse/corpse_{h['id']}.json")
            self.put(f"groundcombat/actor/combatant/mechanical/xenonaut/{rank}/default", "GC-::-masters/actor/combatant/mechanical/xenonaut/vehicle.json", "default", [
                x.comp("LocalizableGUID", []), x.comp("Name", label), x.comp("Rank", rank),
                {"species": "mechanical", "group": "xenonaut", "ethnicity": "default", "gender": "default", "$t": "BodyID"}, x.comp("GCCombatantMeta", flags),
                upto(h["accuracy"], "Accuracy", x.FMAX), upto(100, "Bravery", x.FMAX), upto(h["hp"], "HitPoints"), upto(h["strength"], "Strength"),
                upto(h["tu"], "TimeUnits"),
                x.comp("PortraitLayers", ["ST-::-ui/portraits/character/" + ("mars^head.png" if rank.startswith("xo_tank") else "xo_droid^head.png")]),
                x.comp("IgnoredValidators", ["Common.Validation.TemplateValidators.PrototypeComponentValidator"]),
                {"Dead": wreck, "Unconscious": wreck, "$t": "RecoveredBody"}] + ([FOOTPRINT] if rank in BIG else []))
        for n, h in enumerate(every):
            names = self.armour(h, every)
            for p in plates[h["id"]]:            # a plate with a research of its own comes later than the Composite Plates
                names |= self.plates(p, h, 290 + n + (0.5 if p.get("research") else 0))
            for i, label in names.items():
                self.put(f"strategy/item/armour/mechanical/xenonaut/{i}", "ST-::-masters/items/armour/xenonaut.json", i, [
                    x.comp("LocalizableGUID", []), x.comp("Name", label), x.comp("SItemMeta", "ExcludeFromBaseStoresSell,Transferable"),
                    # Vanilla's armour master unlocks the second slot; on a machine without one the game closes (live, 2026-12-23).
                    *([] if SECONDARY & set(h["delivered_with"].split(";")) else [x.comp("InventorySlotAddEffects", [])])])
            self.hull(h, n)
        self.pictures = sorted(set(self.pictures))
        return self


def give(items):
    return {"selector": {"Target": None, "$t": "MyGeoBaseSe"}, "effects": [
        {"Quantity": 1.0, "Rounding": "None", "Item": x.tref(f"ST-::-{i}.json"), "SlotType": x.stores(), "$t": "DeltaItemEffect"} for i in items],
        "$t": "ADelegateEffect"}


def unlimited(ammo):
    return [{"selector": {"Group": "Xenonauts.Strategy.Components.GeoBaseGroup", "$t": "GEntitySe"}, "effects": [
        {"Quantity": INF, "Rounding": "None", "Item": x.tref(a), "SlotType": x.stores(), "$t": "DeltaItemEffect"} for a in ammo], "$t": "AManyDelegateEffect"},
        {"selector": {"Tag": "Xenonauts.Common.CampaignTag", "$t": "TaggedEntitySe"}, "effects": [
            {"Quantity": INF, "Item": x.tref(a), "SlotType": x.stores(), "$t": "AddItemToGeoBaseRequisitionEffect"} for a in ammo], "$t": "ADelegateEffect"}]


def recruit(hid):
    return {"Arg0Selector": {"Player": "xenonauts", "$t": "PlayerSe"}, "Arg1Selector": {"Target": None, "$t": "MyGeoBaseSe"}, "Effect": {
        "Quantity": {"_min": 1.0, "_val": 1.0, "_max": 1.0}, "TemplateRef": x.tref(f"ST-::-actor/combatant/mechanical/xenonauts/{hid}.json"),
        "IgnoreCost": True, "Delayed": False, "Randomize": True, "$t": "GenerateAndRecruitActorEffect"}, "$t": "BinaryArgsDelegateEffect"}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="xo_machines", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("gen", "list"))
    p.add_argument("mod")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--ahead", metavar="REGEX", help="write projects although this research (or item path) does not exist yet")
    a = p.parse_args()
    mod = x.ensure_mod(a.mod)
    if a.mod != "_xo_next" and not a.mod.startswith("_gen"):
        raise SystemExit("xo_machines: only mods/_xo_next is worked on; the other copies are frozen or live")
    b = Build(mod, a.ahead).run()
    x.reprice(mod, b.out)       # slice 9, only in a mod with the price curve
    for rel, why in b.held.items():
        print(f"HELD {rel.rsplit('/', 1)[1]}: missing {', '.join(why)}")
    for t in b.pictures:
        print(f"PICTURE missing: {t}")
    if a.cmd == "gen" and not a.dry_run:
        for rel, d in b.out.items():
            (mod / rel).parent.mkdir(parents=True, exist_ok=True)
            (mod / rel).write_text(x.dump(d), encoding="utf-8", newline="\n")
        for rel in b.held:
            (mod / rel).unlink(missing_ok=True)
    print(f"{'wrote' if a.cmd == 'gen' and not a.dry_run else 'would write'} {len(b.out)} files, {len(b.held)} projects held back, {len(b.pictures)} pictures missing")


if __name__ == "__main__":
    main()
