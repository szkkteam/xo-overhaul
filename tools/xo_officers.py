#!/usr/bin/env python3
"""xo_officers: field officers and alien cloud carriers of slice 8 (stdlib only). Steps: docs/design/slice-8-handoff/enemies.md, section 10.

  python tools/xo_officers.py write MOD   3 actors, 6 armour items, 18 loadouts, textures and looks entries into the mod
  python tools/xo_officers.py rows        append the prepared crew rows to balance/enemies.csv
  python tools/xo_officers.py check MOD   compare the mod with what write would make

MOD = folder below mods/, or a path (scratch copy). Both commands can be repeated without harm. The numbers of guns, bodies and
armour come from the mod or, where it has no such file, from vanilla: run write again when one of them changes.
"""
import csv
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VANILLA = ROOT / "reference/vanilla/template"
ART = ROOT / "art/xo_slice8_officers"
ROWS = ROOT / "docs/design/slice-8-handoff/enemies_rows.csv"
ENEMIES = ROOT / "balance/enemies.csv"
BEACON = "alien_beacon"
CLOUD = {"psyon": ("blood", "alien_grenade_blood"), "sebillian": ("acid", "alien_grenade_acid"), "wraith": ("smoke", "alien_grenade_smoke")}
GUNS = {"wave": ("warrior", "xo_wave_rifle"), "fusion": ("warrior", "fusion"), "mass": ("elite", "xo_mass_lmg")}  # loadout copied
SUITS = {"warrior": "", "elite": "_late"}  # strength of the armour -> end of our armour's id


def ref(path):
    return {"$content": path, "$t": "ar_Template"}


def named(name):
    return [{"$content": [], "$t": "LocalizableGUID"}, {"$content": name, "$t": "Name"}]


def template(name, parent, parts):
    doc = {"version": "0.1.0", "asset": {"Parent": ref(parent), "Name": name, "_components": parts, "$t": "4"}, "$t": "15"}
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def read(mod, rel):
    path = next((p for p in (mod / "template" / rel, VANILLA / rel) if p.exists()), None)
    if not path:
        sys.exit(f"missing: {rel}")
    return path.read_text(encoding="utf-8-sig")


def part(mod, rel, kind):
    return [c for c in json.loads(read(mod, rel))["asset"]["_components"] if c["$t"] == kind]


def requests(node):
    """(item path, components) of every item a loadout asks for."""
    for v in node.values() if isinstance(node, dict) else node if isinstance(node, list) else ():
        yield from requests(v)
    parts = node.get("_components") if isinstance(node, dict) else None
    for c in parts or ():
        if c.get("$t") == "ItemID":
            yield c["$content"].partition("-::-")[2], parts


def on_chance(node):
    """Items of a loadout that are left out by a roll of the dice (vanilla: 30 % for most Sebillian and Wraith grenades)."""
    return [i for i, parts in requests(node) if any(c.get("$t") == "ItemRequest" and "Chance" in c for c in parts)]


def loadout(mod, species, gun, name, item, armour=None):
    """The line soldier's loadout with `item` in place of his grenade, or of one spare magazine in the belt if he has none.
    His grenade may hang on a chance; `item` is always there: it gets the request inside the chance, as its neighbours have it."""
    rank, base = GUNS[gun]
    head, belt, tail = read(mod, f"strategy/loadout/combatant/{species}^default^{rank}^{base}.json").partition("slot_belt")
    tail, n = re.subn(r"item/weapon/alien_grenade\w*", f"item/weapon/{item}", tail, count=1)
    if not n:
        tail, n = re.subn(r"item/ammo/\w+", f"item/weapon/{item}", tail, count=1)
    if armour:
        head, m = re.subn(rf"item/armour/{species}_{rank}\b", f"item/armour/{armour}", head)
        n = n and m == 1
    if not n:
        sys.exit(f"{species} {gun}: no room for {item} or another armour than expected")
    doc = json.loads(head + belt + tail)
    doc["asset"]["Name"] = name
    path = f"item/weapon/{item}.json"
    for _, parts in (r for r in requests(doc) if r[0] == path):
        for k, c in enumerate(parts):
            if c.get("$t") == "ItemRequest" and "Chance" in c:
                number = c["Strategy"].get("$ref")
                if "$valueid" in c or f'"$valueid": "{number}"' not in json.dumps(doc):
                    sys.exit(f"{name}: the request of {item} is built differently than expected")
                parts[k] = {"$t": "ItemRequest", "$valuereference": number}
    if path in on_chance(doc):
        sys.exit(f"{name}: {item} still hangs on a chance")
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def templates(mod):
    out = {}
    for sp in CLOUD:
        for side in ("groundcombat", "strategy"):
            for item in (BEACON, CLOUD[sp][1]):
                read(mod, f"{side}/item/weapon/{item}.json")
        who, actor = f"{sp.capitalize()} Field Officer", f"groundcombat/actor/combatant/{sp}/default"
        out[f"{actor}/alpha/default.json"] = template("default", f"GC-::-actor/combatant/{sp}/default/warrior/default.json", named(who) + [
            {"$content": "alpha", "$t": "Rank"}, *part(mod, f"{actor}/officer/default.json", "RecoveredBody"),
            {"$content": ["Common.Validation.TemplateValidators.PrototypeComponentValidator"], "$t": "IgnoredValidators"}])
        for rank, end in SUITS.items():
            name = f"xo_field_officer_{sp}{end}"
            out[f"groundcombat/item/armour/{name}.json"] = template(name, f"GC-::-masters/item/armour/armour_alien_{sp}.json",
                named(f"{who} Armour") + part(mod, f"groundcombat/item/armour/{sp}_officer.json", "ArmorID")
                + part(mod, f"groundcombat/item/armour/{sp}_{rank}.json", "HitPoints")
                + [{"$content": "GC-::-ui/item/armor/placeholder.png", "$t": "Portrait"}])
            out[f"strategy/item/armour/{name}.json"] = template(name, "ST-::-masters/items/armour/enemy.json", named(f"{who} Armour"))
        for gun, (rank, _) in GUNS.items():
            for name, item, armour in ((f"{sp}^default^alpha^xo_beacon_{gun}", BEACON, f"xo_field_officer_{sp}{SUITS[rank]}"),
                                       (f"{sp}^default^{rank}^xo_{CLOUD[sp][0]}_{gun}", CLOUD[sp][1], None)):
                out[f"strategy/loadout/combatant/{name}.json"] = loadout(mod, sp, gun, name, item, armour)
    return {f"template/{k}": v for k, v in out.items()}


def looks(mod):
    """looks.json with our entries in place of older ones of the same armour."""
    doc, ours = (json.loads(p.read_text(encoding="utf-8-sig")) for p in (mod / "assembly/common/looks.json", ART / "looks_slice8.json"))
    names = {o["template"] for o in ours["material"]}
    doc["material"] = [o for o in doc["material"] if o["template"] not in names] + ours["material"]
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def textures():
    return {f"texture/groundcombat/actor/combatant/{p.parent.name}/xo_field_officer/{p.name}": p for p in sorted((ART / "textures").glob("*/*.png"))}


def main():
    cmd, *rest = sys.argv[1:] or [""]
    if cmd == "rows" and not rest:
        lines, head = (p.read_text(encoding="utf-8-sig").splitlines() for p in (ROWS, ENEMIES))
        if lines[0] != head[0]:
            sys.exit("the columns of the two files differ")
        ids = {r["id"] for r in csv.DictReader(lines)}
        if any(r["id"] in ids for r in csv.DictReader(head)):
            sys.exit("enemies.csv has rows with these ids already: nothing done")
        with open(ENEMIES, "a", encoding="utf-8", newline="") as f:
            f.write("\n".join(lines[1:]) + "\n")
        print(f"{len(lines) - 1} rows appended")
        return
    if cmd not in ("write", "check") or len(rest) != 1:
        sys.exit(__doc__)
    mod = ROOT / "mods" / rest[0]
    files, pictures = {**templates(mod), "assembly/common/looks.json": looks(mod)}, textures()
    wanted = {t for o in json.loads((ART / "looks_slice8.json").read_text(encoding="utf-8"))["material"] for m in o["textures"].values() for t in m.values()}
    if wanted != {k.removeprefix("texture/groundcombat/") for k in pictures}:
        sys.exit("the pictures in art/ and looks_slice8.json do not match")
    stale = [k for k, v in files.items() if not (mod / k).exists() or (mod / k).read_text(encoding="utf-8") != v]
    stale += [k for k, p in pictures.items() if not (mod / k).exists() or (mod / k).read_bytes() != p.read_bytes()]
    if cmd == "write":
        for k in stale:
            (mod / k).parent.mkdir(parents=True, exist_ok=True)
            if k in pictures:
                shutil.copyfile(pictures[k], mod / k)
            else:
                (mod / k).write_text(files[k], encoding="utf-8", newline="\n")
    print(f"{len(files) + len(pictures)} files, {len(stale)} {'written' if cmd == 'write' else 'differ'}")
    if cmd == "check":
        print(*stale, sep="\n", end="")
        sys.exit(bool(stale))


if __name__ == "__main__":
    main()
