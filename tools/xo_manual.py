#!/usr/bin/env python3
"""The Field Manual: a chapter of its own in the Xenopedia for rules and controls, open from the first day (no research behind it).

  python tools/xo_manual.py gen <mod>      writes template/common/xenopedia_entries/{categories/xo_category_manual,manual/xo_manual_*}.json and the pictures
  python tools/xo_manual.py check <mod>    the files say what this table and the numbers in assembly/common say; also part of xo_freeze.py

Why these places: `xo_pages.py` asks a project of every page directly in xenopedia_entries/, so these lie one folder deeper. The master
xenopedia_starting makes no announcement window; without a condition the game opens a page at the first step of the clock.
Pictures: art/xo_manual/*.png, 750x876, cut out of our own screenshots (tools/harness/shots, art/xo_live).
Old campaigns get the pages from CatchUp, quietly."""
import json, re, shutil, sys
from pathlib import Path

import x2
import xo_tree as x

ENTRIES, PICTURES, ART = "template/common/xenopedia_entries", "texture/strategy/ui/research", x2.ROOT / "art/xo_manual"
STAT = {"timeUnits": "Time Units", "hitPoints": "Health", "accuracy": "Accuracy", "strength": "Strength", "reflexes": "Reflexes", "bravery": "Bravery"}
MEDAL = {"AwardForBravery": "Award For Bravery", "AwardForCourage": "Award For Courage", "GoldenStar": "Golden Star", "AwardForValor": "Award For Valor",
         "DistinguishedServiceMedal": "Distinguished Service Medal", "CrimsonHeart": "Crimson Heart", "CruxSolaris": "Crux Solaris", "GallantryCitation": "Gallantry Citation"}


def data(mod, name):
    return json.loads((mod / f"assembly/common/{name}.json").read_text(encoding="utf-8-sig"))


def honours(mod):
    """[(name, entry)] of the eight medals and the two awards."""
    d = data(mod, "medals")
    return [(MEDAL[k], m) for k, m in d["medals"].items()] + [(m["name"], m) for m in d["awards"].values()], d["abilities"]


def medals(mod):
    lines = []
    for name, m in honours(mod)[0]:
        earned = m["earned"].format(**m).rstrip(".")
        earned = re.sub(r"^Granted for (the )?", "For ", earned) if earned.startswith("Granted") else f"For a soldier who {earned}"
        lines.append(f"<b>{name}</b>: " + ", ".join(f"+{v} {STAT[k]}" for k, v in m["stats"].items()) + f"\n{earned}.")
    return ("A medal gives its owner a few permanent points, and you choose one ability for it. The abilities are on the page Medal Abilities.\n\n"
            "<b>CHOOSING</b>\nOpen the page of the soldier and click the orange button on the portrait. It is there as long as a medal has no ability. The choice is final. "
            "After a mission or a load a note on the world map says when somebody can choose.\n\n" + "\n\n".join(lines)
            + "\n\nPoint at a medal to read what it offers, or at the portrait to see what the soldier has.")


def abilities(mod):
    all_, texts = honours(mod)
    return ("Each medal offers two or three abilities, and a soldier learns one of them. They work by themselves, in every mission from then on, as long as the soldier is awake and in his right mind. "
            "All of them together give at most +25 Accuracy on one shot and make a soldier at most 25 points harder to hit.\n\n"
            + "\n\n".join(f"<b>{name.upper()}</b>\n" + "\n".join(f"- {texts[o]['name']}: {texts[o]['text'].format(**texts[o])}" for o in m["options"]) for name, m in all_))


def machines(mod):
    f = data(mod, "facing")
    return f"""Where a machine is hit decides how much of its armour counts. This holds for every machine on both sides, from our M.A.R.S. to the alien drones.

- Front: all of its armour
- Side: {f['side']:.0%} of it
- Rear: {f['rear']:.0%} of it

Show the enemy your front, and send somebody round to the back of his machines. When armour was lost that way, SIDE or REAR floats over the machine. Fire, gas, mines and the blast of a dying machine always meet the full armour.

<b>SEATS</b>
Any seat of a dropship may hold a machine. Machines are repaired, not healed, and electroshock and EMP weapons hurt them badly. Tanks and mechs cannot climb.

<b>THE BIG ONES</b>
The Mastiff APC and the URSA mech stand on three by three tiles. They fit through no door and up no stairs, and they do not step diagonally, but they walk through thin walls and fences.

<b>RIDING IN THE MASTIFF</b>
It carries six soldiers. Select a soldier who stands right beside it and use the button with the green arrow (10 Time Units). To get out, select the Mastiff: the orange arrow lets everybody out, a portrait only that soldier. Who rode since the start of the turn has half of his Time Units after getting out, who got in this turn has none. If the Mastiff is destroyed, everybody inside is thrown out and loses 25 Health."""


PAGES = [
    ("squad", "Moving as a Squad", """Several soldiers can go with one order. It costs each of them exactly the Time Units he would pay alone.

<b>CHOOSING</b>
- Shift + click on soldiers or on their portraits adds them or takes them out again.
- G takes everybody within 8 tiles of the selected soldier. The key can be changed in the game's key settings.

<b>GOING</b>
- The first click on the ground shows a place for each of them, with the number of his portrait.
- Green ring: he gets there this turn.
- Orange corners and an arrow behind the number: only a part of the way this turn.
- Gold: the leader, who is the soldier you had selected.
- The second click on the same tile sends them, one after the other.
- Right click drops the plan. Esc drops the choice, or stops a squad that is on its way.

<b>THEY STOP BY THEMSELVES</b>
when a new alien comes into view, when somebody is shot at or hurt, when somebody panics or loses his mind to an alien, and when you open a menu or an inventory. Who has not left yet keeps his Time Units.

Groups of four to six are easiest to lead. Sixteen soldiers in one place are one good target."""),
    ("log", "Combat Log and Options", """<b>COMBAT LOG</b>
L, or the button at the bottom left, opens and closes a list of what happened in this mission: who shot at whom, what hit, how much damage it did and who fell. Our side is written in green, the enemy in red.

- A click on a line moves the camera there, in your own turn.
- What your soldiers did not see stays unknown.
- The log belongs to the mission. It is not kept in a saved game.

<b>OPTIONS</b>
Settings, Gameplay, at the very end under XO OVERHAUL. They count from the next mission on, unless it says otherwise.

- Squad size: how many may board a dropship, 1 to 2 times the normal seats. Counts at once; who sits already stays.
- Squad move, combat log: on or off. The log counts at once.
- Number of enemies: 1 to 2.5 times the normal game. Reinforcements follow. Commanders always come.
- Random extra: nobody, up to 20 % or up to 40 % more, by chance.
- Alien teamwork: off, light (small groups, two in the fight at a time) or full.
- Ambushes, rear attacks, groups that help others: on or off. The last one needs full teamwork.
- Quiet first round: no alien opens fire in round 1 and most start out of reach.
- Faster alien turns: what you cannot see runs at three times the speed.
- Mutations: switched off, no injections; points stay, sight and healing pause. From the next loading screen on.
- Mutation drawbacks: switched off, serums only do good. Counts for later injections.
- Medal abilities: switched off, they pause; medals, points and your choices stay."""),
    ("skills", "Medal Abilities", abilities),  # until code 1.21.0 the page of the tracks; its id is in old saves
    ("medals", "Medals", medals),
    ("kit", "Vest, Pouches and Backpack", """Where a thing is carried decides what it costs to get at it. The armour decides how much room there is.

<b>TIME UNITS TO TAKE OUT / TO PUT AWAY</b>
- Hands: 0 / 0
- Vest: 2 / 2
- Pouch: 3 / 2
- Backpack: 12 / 6
- Ground: 6 / 0
- Armour slot: 10 / 10

A move costs both: from the backpack into the hand it is 12, from the backpack into the vest 14. From hand to hand it is 4, and inside one grid it is free. Dropping something costs what taking it out costs.

<b>RELOADING</b>
costs the price of the weapon, and on top of it nothing from the vest, 2 from a pouch, 12 from the backpack and 6 from the ground. The reload button looks in the vest first, then in the pouches, never in the backpack.

<b>GRENADES AND MEDIKITS</b>
used from the buttons cost the same wherever they are in the vest or the pouches.

So: magazines into the vest, grenades into the pouches, and into the backpack what you need once in a mission."""),
    ("mutations", "Mutations", """After the gene research the workshop can build serums from the bodies of aliens. Each of them changes one soldier for good.

<b>HOW</b>
Open the soldier screen of the base that has the serum and click the portrait. You read the effect and the drawback first, and the serum is only used up when you say yes.

<b>RULES</b>
- There are five places in the body: brain, chest, skin, eyes and legs. Each takes one mutation.
- After an injection the soldier is at 45% Health and has to recover.
- With the Surgery Suite each place takes two, and he keeps 70%.
- From the third mutation on, each one also costs 5 Bravery.

Point at the portrait to see what a soldier carries. Machines cannot be changed."""),
    ("machines", "Machines and Facing", machines),
    ("strikes", "Strikes and Clouds", """<b>OUR STRIKES</b>
A soldier throws a marker, and the shells come down one round later, those of the Heavy Battery two rounds later. Rings and glowing tiles show where: exactly there, on friend and foe. Below ground and in orbit nobody can call a strike.

For an airstrike, send a squadron on patrol by clicking the mission site itself. It gives one marker to the soldiers down there.

<b>THEIR STRIKES</b>
From May on, violet field officers carry a Lance Beacon. From the third round on they throw it, and five tiles glow violet. You have one turn to leave them. Kill the officer first, and it never comes.

<b>CLOUDS</b>
- Smoke does not block the view, but shots through it hit less often. Dense and thermal smoke: through one tile 60% of the usual chance, through two 20%, through three nothing.
- Gas and acid hurt as soon as they land, and again every turn. Sealed suits stop gas, not acid.
- EMP hurts machines only, ours as well."""),
]


def build(mod):
    """{path: json} of the chapter and its pages."""
    def page(name, title, order, text, picture, parent, master):
        c = [x.comp("LocalizableGUID", []), x.comp("Name", title), x.comp("Description", text)]
        if picture:
            c.append(x.comp("Portrait", f"ST-::-ui/research/{name}.png"))
        c.append(x.comp("SortOrder", float(order)))
        if parent:
            c.append({"$content": f"NL-::-xenopedia_entries/categories/{parent}.json", "$t": "XenopediaParent", "$valuetypekey": "ar_Template"})
        return {"version": "0.1.0", "asset": {"Parent": x.tref(f"NL-::-masters/xenopedia_entry/{master}.json"), "Name": name, "_components": c, "$t": "4"}, "$t": "15"}

    out = {f"{ENTRIES}/categories/xo_category_manual.json": page("xo_category_manual", "Field Manual", 10, "", False, None, "xenopedia_category")}
    for n, (key, title, text) in enumerate(PAGES, 1):
        out[f"{ENTRIES}/manual/xo_manual_{key}.json"] = page(f"xo_manual_{key}", title, n, text(mod) if callable(text) else text, True, "xo_category_manual", "xenopedia_starting")
    return out


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ("gen", "check"):
        sys.exit(__doc__)
    mod = x2.MODS / sys.argv[2]
    if sys.argv[1] == "gen":
        for rel, o in build(mod).items():
            (mod / rel).parent.mkdir(parents=True, exist_ok=True)
            (mod / rel).write_text(json.dumps(o, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
        for key, *_ in PAGES:
            shutil.copy2(ART / f"{key}.png", mod / PICTURES / f"xo_manual_{key}.png")
    from PIL import Image
    bad, want = [], build(mod)
    for rel, o in want.items():
        if not (mod / rel).exists() or json.loads((mod / rel).read_text(encoding="utf-8-sig")) != o:
            bad.append(f"{rel} is not what the table says: gen")
    for p in (mod / ENTRIES / "manual").glob("*.json"):
        if p.relative_to(mod).as_posix() not in want:
            bad.append(f"{p.name} is no page of the manual")
    for key, title, _ in PAGES:
        f = mod / PICTURES / f"xo_manual_{key}.png"
        if not f.exists() or Image.open(f).size != (750, 876):
            bad.append(f"{f.name}: missing or not 750x876")
    print("\n".join(f"FAIL {b}" for b in bad) or f"ok: {len(PAGES)} pages of the Field Manual in {mod.name}")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
