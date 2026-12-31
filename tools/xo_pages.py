#!/usr/bin/env python3
"""Xenopedia pages for our research, made from balance/tech_tree.csv (slice-9-spec.md D). Used through tools/xo_tree.py:

  python tools/xo_tree.py pages <out folder> --slice N [--mod _xo_next] [--also mod,mod]  write pages and pictures there
  python tools/xo_tree.py pages <folder> --check [--mod _xo_next]                         only the gate
  python tools/xo_tree.py pages --selftest                                                broken pages the gate must catch
  python tools/xo_tree.py gen <mod> --slice N --pages                                     research and pages into a mod

A page is template/common/xenopedia_entries/<project id>.json. The page names the project, never the other way round
(docs/design/slice-9-handoff/scouts.md 1). Text = the row's description and one line per reward, taken from the names in
the mod. Pages have their own list of files (.xo_pages.json), so `gen` without --pages neither writes nor deletes them.

Pictures: the frame is 750x876 and stretches whatever it gets; all of it is visible (seen in
game, about 617x721 px at 1600x900). An icon is therefore set on a
canvas of that shape (texture/strategy/ui/research/xo_page_<id>.png). Rows without a picture of ours use a vanilla
picture that already has the shape (VANILLA_PICTURE).
"""
from __future__ import annotations

import fnmatch
import functools
import json
import re
import shutil
import tempfile
from pathlib import Path

import x2
import xo_tree as x

PAGES = "template/common/xenopedia_entries"
PICTURES = "texture/strategy/ui/research"
MANIFEST = ".xo_pages.json"
SCREEN = {"ST": "strategy", "GC": "groundcombat", "NL": "common"}
FRAME = (750, 876)          # size on the screen; vanilla's files are 1500x1750
BOX, MAX_ZOOM = (640, 560), 3.0
SORT_FROM = 200             # vanilla pages end at 150: ours follow in the order of the table

# Rows whose reward and evidence have no picture of ours. Names from texture/strategy/ui/research/research_<name>.png.
VANILLA_PICTURE = {
    "xo_cleaner_arsenal": "autopsy_cleaner_soldier", "xo_perimeter_study": "cleaner_base",
    "xo_int_cleaner_command": "interrogation_cleaner_leader", "xo_salvage_protocol": "alienalloys",
    "xo_autopsy_secton_warden": "autopsy_psyon_small", "xo_flight_computers": "ufo_mimic",
    "xo_int_officer_psyon": "interrogation_psyon", "xo_int_officer_sebillian": "interrogation_sebillian",
    "xo_int_officer_wraith": "interrogation_wraith", "xo_alenium_handling": "alenium",
    "xo_dis_andron_frame": "autopsy_andron", "xo_black_market": "cleaner_operations", "xo_field_webbing": "armour_tactical",
    "xo_dis_swarm_drone": "autopsy_cyberdrone", "xo_suppression_study": "weapon_ballistics",
    "xo_signal_intercept": "waveform_analysis", "xo_chieftain_study": "autopsy_sebillian_brute",
    "xo_alenium_charges": "missiles_alenium", "xo_alloy_fabrication": "nanofabrication",
    "xo_alien_reactor": "building_aleniumgenerator", "xo_stun_gas": "weapon_stun",
    "xo_gene_therapy": "abstract_tissue_regeneration", "xo_ballistics_lab": "weapon_accelerated",
    "xo_terror_afteraction": "operation_endgame", "xo_int_leader_sebillian": "interrogation_sebillian",
    "xo_int_leader_wraith": "interrogation_wraith", "xo_int_leader_psyon": "interrogation_psyon",
    "xo_fusion_reactor": "ufo_cruiser", "xo_hack_navigation": "ufo_observer", "xo_hack_armoury": "weapon_alienfusionrifle",
    "xo_hack_command": "alien_electronics", "xo_surgery_suite": "abstract_biosurvey_array",
    "xo_lance_study": "weapon_alienplasmarifle", "xo_air_awacs": "interceptor_tier1", "xo_air_contrail": "interceptor_tier4",
    "xo_air_lancer": "interceptor_tier2", "xo_air_merlin": "interceptor_tier2", "xo_air_prototype": "ufo_fighter",
    "xo_fs_artillery": "orbital_bombardment", "xo_fs_heavy_battery": "orbital_bombardment",
    "xo_fs_airstrike": "missiles_basic", "xo_liaison": "briefing", "xo_smoke_ladder": "weapon_stun",
    "xo_chem_gas": "weapon_stun", "xo_emp_cloud": "weapon_electroshock", "xo_rally_doctrine": "briefing",
    "xo_int_praetor_overmind": "interrogation_eternal", "xo_singularity_weapons": "ufo_singularity_core",
    "xo_andronx_command": "autopsy_andron", "xo_mech_ursa_full": "vehicle_mars",
}
# Rows that show the picture of another row's page, or an icon of ours that is no reward.
SAME_AS = {"xo_andronx_command": "xo_dis_andronx"}
ICON = {"xo_lance_study": "GC-::-ui/item/weapon/alien_lance.png"}
# Vanilla texts that our changes make false: template -> [(old words, new words)]. `gen --pages` writes them as patches; an old text that is
# gone after a game update stops the generator. The translation of the text goes, so other languages read it in English.
VANILLA_TEXT = {
    "xenopedia_entries/xenopedia_cleaner_2": [
        ("we must be prepared to fight them directly if we wish to learn more about our alien enemies.",
         "we must be prepared to fight them directly if we wish to learn more about our alien enemies. A living officer is worth more to us than ten dead ones: have your men carry Stun Batons, and bring the next Cleaner leader or alien officer back alive.")],
    "xenopedia_entries/xenopedia_dropship_tier1": [
        ("It is therefore only capable of carrying eight soldiers", "It is therefore only capable of carrying sixteen soldiers"),
        ("Should it prove necessary, one suspects the flight tolerances have sufficient wiggle room to permit swapping out one of these soldiers for a small tactical support vehicle - however, attempting to carry a second vehicle would be highly inadvisable.",
         "Any of these seats can be given to a combat vehicle instead of a soldier, and there is no limit on their number. Should you wish to fill the entire hold with armour, Commander, the Skyhawk will carry it.")],
    "xenopedia_entries/xenopedia_dropship_tier2": [
        ("a larger squad of ten combatants (including up to two vehicles)", "a larger squad of twenty combatants (any number of which may be vehicles)")],
    "xenopedia_entries/xenopedia_dropship_tier3": [
        ("An enlarged squad of twelve soldiers can be carried within the spacious troop compartment, including up to three armoured vehicles.",
         "An enlarged squad of twenty-four can be carried within the spacious troop compartment, and any number of them may be armoured vehicles.")],
    "xenopedia_entries/xenopedia_operation_endgame": [("translocating sixteen soldiers", "translocating twenty-four soldiers")],
    "tooltips/features/dropship_vehicle_limit": [
        ("A dropship cannot carry more vehicles than its Vehicle Limit due to the greater weight of a vehicle compared to a soldier (more advanced dropships are capable of carrying more vehicles).",
         "A dropship can carry a vehicle in every seat, so its Vehicle Limit is the same as its number of seats (more advanced dropships have more seats).")],
    "tooltips/concepts/tu": [
        ("Although movement uses fixed TU costs while most attack actions use %-based TU costs, meaning soldiers with higher TUs are more mobile and versatile than those with lower TUs. However, they cannot fire more shots per turn.",
         "Both movement and firing a gun use fixed TU costs, meaning soldiers with higher TUs can move farther and fire more shots per turn than those with lower TUs.")],
    "tooltips/concepts/tu_strategy": [
        ("Attacks generally have %-based TU costs, so soldiers with higher TU have greater mobility and utility but cannot perform more attacks.",
         "Firing a gun has a fixed TU cost, so soldiers with higher TU can move farther and perform more attacks.")],
    "tooltips/concepts/mind_control": [
        ("They will be returned to player control at the end of the next alien turn.",
         "They will be returned to player control at the end of the next alien turn, unless a Psion Master holds them: he does not let go until he is suppressed, stunned or dead.")],
    "tooltips/features/alien_psionic_mindcontrol": [
        ("Mind Control will wear off at the end of the following alien turn, but soldiers can also be freed by killing the alien responsible.",
         "Mind Control will wear off at the end of the following alien turn, but soldiers can also be freed by killing the alien responsible. A Psion Master does not let go until he is suppressed, stunned or dead.")],
    "tooltips/buttons/topbar_launchaircraft": [("squadrons of up to three aircraft", "squadrons of up to five aircraft")],
    "tooltips/concepts/ac_hardpoints": [
        ("Each interceptor only has sufficient hardpoints to carry a maximum of four weapons, with larger types of weapon (e.g. Cannons) filling two hardpoints.",
         "The number and type of hardpoints decide how many weapons an interceptor can carry. On the Angel, Phantom and Gemini larger types of weapon (e.g. Cannons) fill two hardpoints; the H4 versions and our later aircraft have a separate hardpoint for each weapon.")],
}
CATEGORY = {"xo_ballistics_lab": "xenonaut_weapons", "xo_alloy_hardening": "xenonaut_armour",
            "xo_field_webbing": "xenonaut_armour", "xo_lance_study": "alien_equipment", "xo_andronx_command": "alien_lifeforms"}
SPECIES = {"cleaner": "Cleaners", "secton": "Sectons", "psyon": "Psyons", "sebillian": "Sebillians", "brute": "Brutes",
           "wraith": "Wraiths", "andron": "Androns", "drone": "drones", "reaper": "Reapers", "mantid": "Mantids"}
CODE = {"Mutations": "Serums: a soldier keeps 70% of his health, and each part of the body can take a second mutation",
        "airsupport": "One strafing or bombing run in every mission with a squadron of ours on patrol over the site (not the Falcon or the AWACS)",
        "locals": "More and better armed local soldiers at terror sites"}


# ================================================================ reading names and pictures
class Source:
    """The templates and pictures of one or more mods, on top of vanilla."""

    def __init__(self, mods):
        self.mods = [Path(m) for m in mods]
        self.engineering = []
        for m in self.mods:
            for p in sorted((m / "template/strategy/projects/engineering").glob("*.json")):
                t = p.read_text(encoding="utf-8-sig")
                self.engineering.append((m, t, x.comps(json.loads(t)["asset"])))

    def component(self, code, rel, kind):
        while True:
            name = rel if rel.endswith(".json") else rel + ".json"
            p = next((q for q in (b / "template" / SCREEN[code] / name for b in (*self.mods, x.VANILLA)) if q.exists()), None)
            if not p:
                return None
            a = x.load(p)["asset"]
            c = x.comps(a).get(kind)
            if c is not None:
                return c
            ref = (a.get("Parent") or {}).get("$content") or ""
            if "-::-" not in ref or ref.startswith("$next"):
                return None
            code, rel = ref.split("-::-", 1)

    def name(self, item):
        for code in ("ST", "GC"):
            for p in (m / "template" / SCREEN[code] / f"{item}.patch" for m in self.mods):  # a vanilla item we renamed
                for op in x.load(p)["operations"] if p.exists() else ():
                    if op["op"] in ("add", "replace") and op["path"] == "/_components/<Name>/$content":
                        return op["value"]
            c = self.component(code, item, "Name")
            if c and c.get("$content"):
                return c["$content"]
        return None

    def own_file(self, ref):
        """The PNG behind a picture reference if one of our mods ships it."""
        if not ref or "-::-" not in ref:
            return None
        code, rel = ref.split("-::-", 1)
        return next((q for q in (m / "texture" / SCREEN[code] / rel for m in self.mods) if q.exists()), None)

    def item_picture(self, item):
        for code in ("ST", "GC"):
            f = self.own_file((self.component(code, item, "Portrait") or {}).get("$content"))
            if f:
                return f
        return None

    def projects(self, rid, item):
        """Engineering projects that ask for research `rid` and make `item`: [(name, picture reference)]."""
        return [(c["Name"]["$content"], (c.get("Portrait") or {}).get("$content")) for m, t, c in self.engineering
                if f"projects/research/{rid}.json" in t and x.makes(t, item, m)]


def reward_items(r, weapons):
    """[(grant kind, [items])] of the grants that let the player build something."""
    out = []
    for g in x.split(r["grants"], ";"):
        kind, _, rest = g.partition(":")
        if kind == "weapon":
            out.append((kind, [f"item/weapon/{w['id']}" for w in weapons if fnmatch.fnmatch(w["id"], rest)]))
        elif kind == "build":
            out.append((kind, [rest]))
    return out


# ================================================================ text
def join(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def short_list(names):
    """'MAG Rifle MK1', 'MAG Pistol MK1' -> 'MAG Rifle and Pistol MK1'. Words shared by all are said once."""
    names = list(dict.fromkeys(re.sub(r" \(\d+\)$", "", n) for n in names))
    again = ("(Rebuild)", "(Workshop)")
    if any(not n.endswith(again) for n in names):
        names = [n for n in names if not n.endswith(again)]  # the wreck version of the machine is no reward of its own
    elif any(n.endswith("(Workshop)") for n in names):
        names = [n for n in names if n.endswith("(Workshop)")]
    if len(names) > 1 and all(n.endswith(" H4 Interceptor") for n in names):
        return join(sorted(n[:-12] for n in names)) + " Interceptors"
    if all(n.startswith("Serum: ") for n in names):
        return ("the serums " if len(names) > 1 else "the serum ") + join(sorted(n[7:] for n in names))
    tag = re.search(r" (\([^)]+\))$", names[0])
    tag = tag.group(1) if tag and len(names) > 1 and all(n.endswith(" " + tag.group(1)) for n in names) else ""
    words = [(n[:-len(tag) - 1] if tag else n).split() for n in names]
    a = b = 0
    if len(words) > 2:
        room = min(map(len, words)) - 1
        while a < room and len({tuple(w[:a + 1]) for w in words}) == 1:
            a += 1
        while b < room - a and len({tuple(w[len(w) - b - 1:]) for w in words}) == 1:
            b += 1
    mid = sorted(" ".join(w[a:len(w) - b]) for w in words)
    return " ".join([*words[0][:a], join(mid), *words[0][len(words[0]) - b:], tag]).strip()


def percent(v):
    return f"{float(v) * 100:g}%"


def reward_lines(r, src, weapons, ammo):
    """(lines, gaps): one line per reward; a gap is a reward whose name or project is not in the mod."""
    lines, gaps, builds, guns = [], [], [], set()
    for kind, items in reward_items(r, weapons):
        names = [n for i in items for n, _ in src.projects(r["id"], i)]
        gaps += [f"{r['id']}: no project in the mod makes {i}" for i in items if not src.projects(r["id"], i)]
        if kind == "weapon" and names:
            lines.append(f"Unlocks: {short_list(names)}")
            guns |= set(names)
        elif kind == "build":
            builds += [n for n in names if n not in guns]  # a part is "made" by every gun that uses it
    if builds:
        lines.append(f"Unlocks: {short_list(builds)}")
    clips = [a for a in ammo if a["research"] == r["id"] and a["source"] != "vanilla"]
    if clips:
        lines.append("Unlimited supply: the ammunition for these weapons")
    for g in x.split(r["grants"], ";"):
        kind, _, rest = g.partition(":")
        v = rest.split(":")
        if kind in ("stock", "item"):
            name = src.name(v[0])
            if not name:
                gaps.append(f"{r['id']}: {v[0]} has no name")
            else:
                lines.append(f"Unlimited supply: {name}" if kind == "stock" else f"Delivered to every base: {v[1]} {name}")
        elif kind == "damage":
            lines.append(f"Damage against {SPECIES[v[0]]}: +{percent(v[1])}")
        elif kind == "training":
            lines.append("Training: our soldiers improve faster")
        elif kind == "op":
            lines.append(f"Operation Points: +{v[0]}")
        elif kind == "funding":
            lines.append(f"Funding: +${int(v[0]):,} from every region we hold")
        elif kind == "research":
            lines.append(f"Research speed: +{percent(v[0])}")
        elif kind == "code":
            lines.append(CODE[v[0]])
        elif kind == "opens":
            lines.append("Groundwork for: " + join([src.component("ST", f"projects/research/{i}", "Name")["$content"] for i in rest.split("+")]))
        elif kind == "planned":
            gaps.append(f"{r['id']}: only planned: {rest}")
    return lines, gaps


def category(r):
    if r["id"] in CATEGORY:
        return CATEGORY[r["id"]]
    if re.match(r"xo_(int|autopsy|dis|genome)_", r["id"]) or (r["proof"] == "source" and r["id"].endswith("_study")):
        return "alien_lifeforms"
    for g in x.split(r["grants"], ";"):
        kind, _, v = g.partition(":")
        if kind not in ("build", "weapon", "stock"):
            continue
        if v.startswith("aircraft/"):
            return "xenonaut_aircraft"
        if v.startswith("item/aircraft_equipment/"):
            return "xenonaut_aircraft_equipment"
        if re.search(r"mechanical|vehicle_|xo_mech_|xo_droid", v):
            return "xenonaut_vehicles"
        if v.startswith("item/armour/human"):
            return "xenonaut_armour"
        if kind == "weapon" or re.match(r"item/(weapon|ammo)/", v):
            return "xenonaut_weapons"
    return "alien_technology" if r["trunk"] in ("materials", "energy", "machines", "biology") else "lore"


# ================================================================ pictures
def own_picture(r, src, weapons):
    """The best picture we ship for this row: its body for a study, else what it unlocks."""
    bodies = [src.item_picture(x.parse_token(t)[1]) for t in x.tokens(r) if "/corpse/" in t] if r["proof"] == "source" else []
    rewards = []
    for kind, items in reward_items(r, weapons):
        order = sorted(items, key=lambda i: (not re.search(r"_rifle_", i), i)) if kind == "weapon" else items
        for i in order:
            if i.startswith("aircraft/"):
                rewards.append(src.own_file((src.component("ST", i, "Portrait") or {}).get("$content")))
            rewards += [src.own_file(ref) for name, ref in src.projects(r["id"], i) if "(Rebuild)" not in name]
    return next((f for f in bodies + rewards if f), None)


def compose(icon):
    """The icon on a plain dark ground of the frame's shape."""
    from PIL import Image
    w, h = FRAME
    ramp = Image.linear_gradient("L").resize(FRAME)
    out = Image.composite(Image.new("RGB", FRAME, (92, 93, 104)), Image.new("RGB", FRAME, (55, 56, 65)), ramp).convert("RGBA")
    with Image.open(icon) as im:
        im = im.convert("RGBA")
    im = im.crop(im.getbbox())
    if im.width > w and im.getextrema()[3][0] == 255:  # a painting without transparency fills the frame
        k = max(w / im.width, h / im.height)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    else:
        k = min(BOX[0] / im.width, BOX[1] / im.height, MAX_ZOOM)
        im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    layer = Image.new("RGBA", FRAME)
    layer.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return Image.alpha_composite(out, layer).convert("RGB")


# ================================================================ pages
def build_page(r, order, text, picture):
    c = [x.comp("LocalizableGUID", []),  # the master has translations that would replace our text
         x.comp("Name", r["name"]), x.comp("Description", text), x.comp("Portrait", picture),
         x.comp("Prerequisites", [x.project_pq(r["id"])]), x.comp("SortOrder", float(order)),
         {"$content": f"NL-::-xenopedia_entries/categories/category_{category(r)}.json", "$t": "XenopediaParent", "$valuetypekey": "ar_Template"}]
    return {"version": "0.1.0", "asset": {"Parent": x.tref("NL-::-masters/xenopedia_entry/xenopedia.json"), "Name": r["id"],
                                          "_components": c, "$t": "4"}, "$t": "15"}


def vanilla_texts():
    """{path: patch} for VANILLA_TEXT."""
    out = {}
    for name, words in VANILLA_TEXT.items():
        rel = f"template/common/{name}"
        c = x.comps(x.load(x.VANILLA / f"{rel}.json")["asset"])
        old = new = c["Description"]["$content"]
        for a, b in words:
            if new.count(a) != 1:
                raise SystemExit(f"xo_pages: {name}: vanilla no longer says '{a[:60]}'")
            new = new.replace(a, b)
        test, change = [{"op": "test", "path": "/_components/<Description>/$content", "value": old}], []
        for n, g in enumerate((c.get("LocalizableGUID") or {}).get("$content", [])):
            if g["TargetComponent"].endswith(".DescriptionComponent"):
                test.append({"op": "test", "path": f"/_components/<LocalizableGUID>/$content/{n}/GUID", "value": g["GUID"]})
                change.append({"op": "remove", "path": f"/_components/<LocalizableGUID>/$content/{n}"})
        change.append({"op": "replace", "path": "/_components/<Description>/$content", "value": new})
        out[f"{rel}.patch"] = {"$version": 1, "target": f"{rel}.json", "operations": test + change}
    return out


def plan(rows, research, mods):
    """(pages {path: template}, pictures {path: file to copy or icon to compose}, gaps). `research` = ids that exist."""
    src, weapons, ammo = Source(mods), x.read_csv(x.BALANCE / "weapons.csv"), x.read_csv(x.BALANCE / "ammo.csv")
    pages, pictures, gaps = {}, {}, []
    for n, r in enumerate(rows):
        if r["id"] not in research:
            continue
        lines, missing = reward_lines(r, src, weapons, ammo)
        gaps += missing
        # a picture painted for this project, then a vanilla one where the table above wants it, then the icon
        ready = next((q for q in (m / PICTURES / f"{r['id']}.png" for m in src.mods) if q.exists()), None)
        icon = None if ready else src.own_file(ICON[r["id"]]) if r["id"] in ICON else own_picture(r, src, weapons)
        same = SAME_AS.get(r["id"])
        if same in research and not ready:
            painted = any((m / PICTURES / f"{same}.png").exists() for m in src.mods)
            ref = f"ST-::-ui/research/{same if painted else 'xo_page_' + same[3:]}.png"
        elif ready:
            ref = f"ST-::-ui/research/{r['id']}.png"
        elif icon:
            ref = f"ST-::-ui/research/xo_page_{r['id'][3:]}.png"
            pictures[f"{PICTURES}/xo_page_{r['id'][3:]}.png"] = icon
        elif r["id"] in VANILLA_PICTURE:
            ref = f"ST-::-ui/research/research_{VANILLA_PICTURE[r['id']]}.png"
        else:
            gaps.append(f"{r['id']}: no picture of ours and no entry in VANILLA_PICTURE")
            ref = "ST-::-ui/research/placeholder.png"
        text = "\n\n".join([r["description"], "\n".join(lines)] if lines else [r["description"]])
        pages[f"{PAGES}/{r['id']}.json"] = build_page(r, SORT_FROM + n, text, ref)
    return pages, pictures, gaps


def write(out, pages, pictures, clean=True):
    out, made = Path(out), sorted([*pages, *pictures])
    gm = out / MANIFEST
    old = x.load(gm)["files"] if gm.exists() else []
    for rel, d in pages.items():
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        (out / rel).write_text(x.as_text(d), encoding="utf-8", newline="\n")
    for rel, icon in pictures.items():
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        compose(icon).save(out / rel, optimize=True)
    for rel in set(old) - set(made) if clean else ():
        (out / rel).unlink(missing_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    gm.write_text(json.dumps({"generator": "tools/xo_pages.py", "files": made}, indent=1) + "\n", encoding="utf-8", newline="\n")


# ================================================================ gate
@functools.lru_cache(None)
def core_pictures():
    return {p.lower() for p in x2.core_assets()}


def gate(folder, research, mods):
    """Problems of the pages in `folder`. `research` = ids of the xo_* research files; pictures may also lie in `mods`."""
    from PIL import Image
    bad, named, folder = [], {}, Path(folder)
    for p in sorted((folder / PAGES).glob("xo_*.json")):
        c, i = x.comps(x.load(p)["asset"]), p.stem
        pq = (c.get("Prerequisites") or {}).get("$content") or []
        if len(pq) != 1 or pq[0].get("$t") != "ProjectPq" or pq[0].get("Status") != "Finished" or pq[0].get("Variant") != "Unlocks":
            bad.append(f"{i}: must wait for exactly one finished project")
            continue
        project = pq[0]["Project"]["$content"].split("/")[-1].removesuffix(".json")
        if project not in research:
            bad.append(f"{i}: its project {project} does not exist")
        if project in named:
            bad.append(f"{i}: {named[project]} is already the page of {project}")
        named[project] = i
        ref = (c.get("Portrait") or {}).get("$content") or ""
        rel = "texture/strategy/" + ref.split("-::-", 1)[-1]
        f = next((q for q in (b / rel for b in (folder, *mods)) if q.exists()), None)
        if not ref.startswith("ST-::-") or not f and rel.lower() not in core_pictures():
            bad.append(f"{i}: picture {ref or 'missing'} does not exist")
        elif rel.endswith("/placeholder.png"):
            bad.append(f"{i}: has only the placeholder picture")
        elif f:
            with Image.open(f) as im:
                if abs(im.width / im.height - FRAME[0] / FRAME[1]) > 0.01:
                    bad.append(f"{i}: picture {f.name} is {im.width}x{im.height} and would be stretched to {FRAME[0]}x{FRAME[1]}")
        parent = (c.get("XenopediaParent") or {}).get("$content", "")
        if not (x.VANILLA / "template/common" / parent.split("-::-", 1)[-1]).is_file():  # the game looks it up with Single()
            bad.append(f"{i}: parent page {parent or 'missing'} does not exist, loading a save would fail")
        if (c.get("LocalizableGUID") or {"$content": 1})["$content"]:
            bad.append(f"{i}: the master's translation would replace the text")
        text = (c.get("Description") or {}).get("$content", "")
        body, _, rewards = text.partition("\n\n")
        if not (c.get("Name") or {}).get("$content") or len(re.findall(r"[.!?](?=\s|$)", body)) < 2:
            bad.append(f"{i}: needs a title and at least two sentences")
        if not rewards:
            bad.append(f"{i}: says no reward")
        if "{{" in text or re.search(r"\b(slice|build|version|mod)\s*\d|xo_|item/", text):
            bad.append(f"{i}: text names a file, a version or a script")
    bad += [f"{r}: research without a page" for r in sorted(set(research) - set(named))]
    return bad


def research_ids(mod):
    return {p.stem for p in (Path(mod) / x.RESEARCH).glob("xo_*.json")}


def selftest():
    """One good page, then one fault at a time. Every fault must be reported, and the good page must pass."""
    good = {"id": "xo_salvage_protocol", "name": "Test", "proof": "support", "trunk": "materials", "grants": "", "evidence": ""}

    def page(**change):
        d = build_page(good, 200, "One sentence. And another.\n\nUnlocks: a thing", "ST-::-ui/research/research_alienalloys.png")
        for c in d["asset"]["_components"]:
            if c["$t"] in change:
                c["$content"] = change[c["$t"]]
        return d

    from PIL import Image
    here, two = {good["id"]}, {good["id"], "xo_fixture_without_page"}
    cases = [("good page", page(), here, None), ("project without a page", page(), two, "xo_fixture_without_page: research without a page"),
             ("page without a project", page(), set(), "does not exist"),
             ("picture that is not there", page(Portrait="ST-::-ui/research/nope.png"), here, "picture"),
             ("picture of the wrong shape", page(Portrait="ST-::-ui/research/wide.png"), here, "stretched"),
             ("placeholder", page(Portrait="ST-::-ui/research/placeholder.png"), here, "placeholder"),
             ("parent page that is not there", page(XenopediaParent="NL-::-xenopedia_entries/categories/nope.json"), here, "parent page"),
             ("translation left in", page(LocalizableGUID=[{"GUID": "x"}]), here, "translation"),
             ("one sentence", page(Description="One sentence.\n\nUnlocks: a thing"), here, "two sentences"),
             ("no reward", page(Description="One sentence. And another."), here, "no reward"),
             ("no prerequisite", page(Prerequisites=[]), here, "finished project")]
    missed = 0
    for name, d, ids, want in cases:
        with tempfile.TemporaryDirectory() as t:
            write(t, {f"{PAGES}/{good['id']}.json": d}, {})
            (Path(t) / PICTURES).mkdir(parents=True)
            Image.new("RGB", (560, 224)).save(Path(t) / PICTURES / "wide.png")
            bad = gate(t, ids, [])
        ok = not bad if want is None else any(want in b for b in bad)
        missed += not ok
        print(f"{'ok    ' if ok else 'MISSED'} {name}: {'; '.join(bad) or 'passes'}")
    print(f"{len(cases)} fixtures, missed: {missed}")
    return 1 if missed else 0


def report(bad):
    for b in bad:
        print(f"ERROR page {b}")
    return 1 if bad else 0


def cmd(a):
    if a.selftest:
        return selftest()
    if not a.out:
        raise SystemExit("xo_tree pages: name a folder, or use --selftest")
    out, mods = Path(a.out).resolve(), [x.mod_dir(m) for m in [a.mod, *x.split(a.also, ",")]]
    if a.check:
        return report(gate(out, research_ids(mods[0]), mods)) or print(f"{len(research_ids(mods[0]))} projects, every one with a page") or 0
    if x.MODS.resolve() in out.parents:
        raise SystemExit("xo_tree pages: writes to a scratch folder; for a mod use `gen <mod> --slice N --pages`")
    table = x.rows(a.slice)
    ids = {r["id"] for r in table if r["slice"] <= a.slice and not x.on_hold(r)}
    pages, pictures, gaps = plan(table, ids, mods)
    write(out, pages, pictures)
    for g in gaps:
        print(f"WARN {g}")
    size = sum((out / p).stat().st_size for p in pictures)
    print(f"{len(pages)} pages, {len(pictures)} pictures ({size / 1e6:.1f} MB) in {out}")
    return report(gate(out, ids, mods))
