"""xo_lasttier: the Singularity Torpedo of slice 9, from its row in balance/air_weapons.csv; its price is in balance/prices.csv. Also the patches of
vanilla's singularity core and of the Battleship that carries it: how many cores lie in one is CARGO below. Nothing it writes is edited by hand.

  python tools/xo_lasttier.py gen <mod> [--dry]     item and engineering project (upgrades every torpedo, for all bases)
  python tools/xo_lasttier.py check <mod>           are the files in the mod what `gen` would write, and does all they name exist?

The singularity mech gun comes from xo_gen.py, the URSA plate from xo_machines.py. Rows: docs/design/slice-9-handoff/last-tier.csv, order: items.md there.
Pictures: ours when the file lies in the mod, else those of the Heavy Fusion Torpedo; run `gen` again after pictures are installed.
"""
import json
import re
import sys

import xo_gen as x

ID, OLD = "xo_air_singularity", "torpedo_tier4"
OLD_PROJECT = "xo_air_torpedo_tier4"
HOURS, SORT, SPREAD = 350, 483, 5         # man-hours, place after tier 4 (482), armour figures vary by 5 like every torpedo of vanilla
EQ = "ST-::-item/aircraft_equipment/"
CORE = "template/strategy/item/alien_singularity_core.json"
SHIP = "template/strategy/aircraft/profiles/alien/battleship.json"
CARGO = 6           # singularity cores in every Battleship (vanilla 1); after a change: gen <mod>, xo_balance.py, validate, deploy


def picture(mod, rel, instead):
    return f"ST-::-{rel if (mod / 'texture/strategy' / rel).exists() else instead}"


def build(mod):
    r = x.by_key(x.read_csv("air_weapons.csv"), "id")[ID]
    old = x.by_key(x.read_csv("air_weapons.csv"), "id")[OLD]
    cost = x.by_key(x.read_csv("prices.csv"), "id")[ID]
    lo, mid, hi, wear, pen = (float(r[k]) for k in ("dmg_min", "dmg_mid", "dmg_max", "armour_wear", "penetration"))
    around = lambda v, t: {"_min": v - SPREAD, "_val": v, "_max": v + SPREAD, "$t": t}
    same = [k for k in ("width", "power", "range", "range_min", "arc", "reload", "ammo", "shots", "attack_mode", "targets", "roll_modifier", "projectile") if r[k] != old[k]]
    if same:
        raise SystemExit(f"xo_lasttier: {ID} differs from {OLD} in {', '.join(same)}: this tool takes those from {OLD}")
    item = x.doc(f"{EQ}{OLD}.json", ID, [x.comp("LocalizableGUID", []), x.comp("Name", r["name"]), x.comp(
        "Description", f"The heaviest torpedo we have. It does {lo:.0f} to {hi:.0f} damage and takes {wear:.0f} armour off what it hits. "
                       "It is slow, so an aircraft that can evade flies out of its way."),
        {"_min": lo, "_val": mid, "_max": hi, "$t": "ACWeaponDamage"}, around(wear, "ArmourDestruction"), around(pen, "ArmourPenetration"),
        x.comp("AircraftEquipmentID", OLD),       # only the hangar picture and the slot rule of the Angel H4 read it
        x.comp("Portrait", picture(mod, f"ui/aircraft_weapons/{ID}.png", "ui/aircraft_weapons/torpedo_tier4.png")),
        x.comp("ACUIPortrait", picture(mod, f"ui/aircombat/weapons/{ID}.png", "ui/aircombat/weapons/xo_torpedo_tier4.png"))])
    player = {"Player": "xenonauts", "$t": "PlayerSe"}
    done = lambda ref, variant: {"Project": x.tref(ref), "Status": "Finished", "Variant": variant, "$t": "ProjectPq"}
    parent = "ST-::-masters/projects/engineering/engineering_duration4.json"
    project = x.doc(parent, ID, [x.comp("LocalizableGUID", []), {"_min": 0.0, "_val": 0.0, "_max": float(HOURS), "$t": "ProgressPoints"},
        x.comp("Name", "Singularity Torpedoes"),
        x.comp("Description", f"Upgrades every torpedo on our interceptors to a Singularity Torpedo, for all bases. Each one does {lo:.0f} to {hi:.0f} damage "
                              f"instead of {old['dmg_min']} to {old['dmg_max']}."),
        x.comp("Portrait", picture(mod, f"ui/engineering/{ID}.png", f"ui/engineering/{OLD_PROJECT}.png")),
        x.comp("Prerequisites", [done(f"ST-::-projects/research/{r['research']}.json", "Unlocks"), done(f"ST-::-projects/engineering/{OLD_PROJECT}.json", "Cost"),
            {"Operator": "All", "Number": 0, "selector": player, "prerequisites": [{"value": float(cost["new_cash"]), "Variant": "Cost", "$t": "CashPq"}], "Variant": "Cost", "$t": "ADelegatePq"},
            {"Operator": "All", "Number": 0, "selector": {"Target": None, "$t": "MyGeoBaseSe"}, "prerequisites": x.items_pq(cost["new_items"]), "Variant": "Cost", "$t": "ADelegatePq"}]),
        {"TriggerEffects": {}, "EntryEffects": {"Finished": [{"selector": player, "effects": [
            {"From": x.tref(f"{EQ}torpedo_tier{n}.json"), "To": x.tref(f"{EQ}{ID}.json"), "$t": "UpgradeItemsEffect"} for n in (4, 3, 2, 1)], "$t": "ADelegateEffect"}]},
         "ExitEffects": {}, "Prerequisites": {}, "State": "Setup", "$t": "ProjectFSM"},
        x.comp("SortCategoriesReference", [x.tref("ST-::-sort_categories/project/engineering/aircraft_equipment.json")]), x.comp("SortOrder", float(SORT)),
        x.comp("ProjectMeta", "Cancellable,CompleteNotification,AvailableNotification")])
    return {f"template/strategy/item/aircraft_equipment/{ID}.json": item, f"template/strategy/projects/engineering/{ID}.json": project,
            CORE.replace(".json", ".patch"): core(), SHIP.replace(".json", ".patch"): cargo()}


def cargo():
    """more cores in the hold of a Battleship; it is filled when the ship is made, so ships already on the map keep what they have"""
    with open(x.VANILLA / SHIP, encoding="utf-8-sig") as f:
        parts = json.load(f)["asset"]["_components"]
    slot, links = "Xenonauts.Common.Components.Item.InventorySlotsLink", "Xenonauts.Common.Components.Item.InventoryLink"
    at = lambda node, kind: next((c for c in node if c["$t"] == kind), {})  # noqa: E731
    slots = at(at(parts, "InventoryTemplate")["Value"]["_components"], "TemplateRelationships")["ManyLinkTemplates"][slot]
    place = [(i, j) for i, s in enumerate(slots) for j, thing in enumerate(at(s["Value"]["_components"], "TemplateRelationships").get("ManyLinkTemplates", {}).get(links, []))
             if at(thing["Value"]["_components"], "ItemID")["$content"].endswith("/alien_singularity_core.json")]
    if len(place) != 1:
        raise SystemExit(f"xo_lasttier: {len(place)} places with a singularity core in the Battleship, one expected")
    i, j = place[0]
    path = (f"/_components/<InventoryTemplate>/Value/_components/<TemplateRelationships>/ManyLinkTemplates/{slot}/{i}"
            f"/Value/_components/<TemplateRelationships>/ManyLinkTemplates/{links}/{j}/Value/_components/")
    return x.patch(SHIP, [{"op": "test", "path": path + "<ItemID>/$content", "value": "ST-::-item/alien_singularity_core.json"},
                          {"op": "test", "path": path + "<Quantity>/_val", "value": 1.0},
                          {"op": "replace", "path": path + "<Quantity>/_val", "value": float(CARGO)}])


def core():
    """vanilla's core is junk to the shop: one click on "select junk" offers every one of them. Its name stays translated (LocalizableGUID)"""
    text = ("The heart of a Battleship. Every AntiMatter MK4 weapon, the Paragon Armour and each of our singularity projects use one up, "
            "so do not sell it without need.")
    return x.patch(CORE, [{"op": "test", "path": "/Parent/$content", "value": "ST-::-masters/items/alien_component_sellable.json"},
                          {"op": "add", "path": "/_components/-", "value": x.comp("Description", text)},
                          {"op": "add", "path": "/_components/-", "value": x.comp("SItemMeta", "ExcludeFromArmory,Transferable,Sellable")}])


def missing(mod, out):
    """everything the files name that is neither in the mod, nor in vanilla, nor among the files themselves"""
    bad = []
    for rel, d in out.items():
        for ref in sorted(set(re.findall(r'"(ST-::-[^"]+)"', json.dumps(d)))):
            path = ref.split("-::-")[1]
            here = f"template/strategy/{path}" if path.endswith(".json") else f"texture/strategy/{path}"
            if not (here in out or (mod / here).exists() or (x.VANILLA / here).exists()) and path.endswith((".json", ".png")):
                if path.endswith(".png") and "/xo_" not in path:
                    continue        # vanilla pictures lie in the game's bundles, not in reference/
                bad.append(f"{rel.rsplit('/', 1)[1]}: {ref} does not exist")
    return bad


def main(cmd, name, dry=False):
    mod = x.ensure_mod(name)
    out = build(mod)
    bad = missing(mod, out)
    if cmd == "check":
        bad += [f"{rel} is not what `gen` would write" for rel, d in out.items() if not (mod / rel).exists() or (mod / rel).read_text(encoding="utf-8") != x.dump(d)]
    for b in bad:
        print("ERROR" if cmd == "check" else "WARN", b)
    if cmd == "gen" and not dry:
        for rel, d in out.items():
            (mod / rel).parent.mkdir(parents=True, exist_ok=True)
            (mod / rel).write_text(x.dump(d), encoding="utf-8", newline="\n")
    print(f"{len(out)} files {'checked' if cmd == 'check' else 'would be written' if dry else 'written'}, {len(bad)} open points")
    return 1 if bad and cmd == "check" else 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--dry"]
    if len(args) != 2 or args[0] not in ("gen", "check"):
        sys.exit(__doc__)
    sys.exit(main(*args, dry="--dry" in sys.argv))
