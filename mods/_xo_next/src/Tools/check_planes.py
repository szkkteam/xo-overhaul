"""Every aircraft of assembly/common/planes.json: 24 pictures of the right size, profile without a borrowed picture, one point per weapon slot.
python mods/_xo_next/src/Tools/check_planes.py [art folder]     exit 1 = something is missing. With the art folder: the mod holds exactly the finished pictures."""
import filecmp, json, re, sys
from pathlib import Path
from PIL import Image

MOD = Path(__file__).resolve().parents[2]
TEX = MOD / "texture/strategy"
SIZES = {"ui/aircombat/combatants/ac_combatant_{}.png": (72, 72)}
SIZES |= {f"ui/aircombat/aircraft/ac_combatant_{{}}^{h:03}.png": (180, 180) for h in range(0, 101, 10)}
SIZES |= {f"ui/aircraft/portrait/{f}.png": (1536, 864) for f in ("normal/{}", "cons/{}_constr")}
SIZES |= {f"ui/aircraft/equipment/{f}.png": (1536, 864) for f in ("engine_tier1^{}^default", "engine_tier2^{}^default", "fuel_tanks^{}^default", "armor_tier1^{}^engine_tier1", "armor_tier1^{}^engine_tier2")}
SIZES |= {f"ui/aircraft/building/{f}.png": s for f, s in {"normal/{}_hangar_h": (284, 142), "normal/{}_hangar_v": (142, 284), "cons/{}_hangar_h_cons": (284, 142), "cons/{}_hangar_v_cons": (142, 284)}.items()}
# drawing of the vanilla prefab the plane flies with (wide, long, world units) and the scale of its points; read from the bundle
PREFABS = {"interceptor_tier0": (0.342, 0.499, 0.5), "interceptor_tier2": (0.425, 0.548, 0.6), "interceptor_tier3": (0.443, 0.499, 0.5)}
SIZES["aircombat/actor/xenonaut/{}.png"] = None


def comps(profile):
    return {c["$t"]: c for c in profile["asset"]["_components"]}


def weapon_slots(c):
    links = c["InventoryTemplate"]["Value"]["_components"][0]["ManyLinkTemplates"]["Xenonauts.Common.Components.Item.InventorySlotsLink"]
    slots = [{x["$t"]: x.get("$content") for x in s["Value"]["_components"]} for s in links]
    hard = [s for s in slots if s["InventorySlotType"][0]["$content"] == "Hardpoint"]   # the game counts all of them, in this order
    guns = [i for i, s in enumerate(hard) if s.get("HardpointType") == "Weapon"]
    return guns


bad = 0
for icon, look in json.loads((MOD / "assembly/common/planes.json").read_text("utf-8"))["planes"].items():
    stem = icon.removeprefix("ac_combatant_"); name = stem.removeprefix("xo_"); err = []
    want = {k.format(stem): v for k, v in SIZES.items()}
    have = {p.relative_to(TEX).as_posix() for p in TEX.rglob("*.png") if re.search(rf"(^|[_^]){stem}([_^.]|$)", p.name)}
    err += [f"missing {w}" for w in sorted(set(want) - have)] + [f"unknown {h}" for h in sorted(have - set(want))]
    for rel in sorted(have & set(want)):
        im = Image.open(TEX / rel)
        if want[rel] and im.size != want[rel]: err.append(f"{rel} is {im.size}, not {want[rel]}")
        if im.mode != "RGBA" or ("/cons/" not in rel and "hangar_" not in rel and im.getchannel("A").getextrema()[0] != 0): err.append(f"{rel} has no transparency")
        if len(sys.argv) > 1:
            twins = [p for p in Path(sys.argv[1], name).rglob(Path(rel).name) if "tmp" not in p.parts]
            if not any(filecmp.cmp(p, TEX / rel, shallow=False) for p in twins): err.append(f"{rel} is not the finished picture ({len(twins)} of that name in the art folder)")
    if look["sprite"] != f"aircombat/actor/xenonaut/{stem}.png": err.append("sprite " + look["sprite"])
    text = (MOD / f"template/strategy/aircraft/profiles/xenonaut/xo_air_{name}.json").read_text("utf-8-sig"); c = comps(json.loads(text))
    err += [f"the profile borrows {r}" for r in sorted(set(re.findall(r"ST-::-(ui/air[^\"]+\.png)", text))) if stem not in r]
    if not re.search(rf"/{icon}\.png", json.dumps(c.get("ACUIPortrait", {}))): err.append("the profile's battle icon is another one, so the entry is never used")
    guns = weapon_slots(c); points = look["hardpoints"]
    if guns != list(range(len(points))): err.append(f"weapon slots {guns}, but {len(points)} points")
    for (x, y), (u, v) in zip(points, points[1:]):
        if x > 0 and abs(x + u) < 0.001 and y == v: err.append(f"pair at {x}: the right one stands first")
    size = Image.open(TEX / look["sprite"]).size; long = look["width"] * size[1] / size[0]
    wide0, long0, scale = PREFABS[re.search(r"/(\w+)\.json", json.loads(text)["asset"]["Parent"]["$content"])[1]]
    if abs(look["collider"][0] * wide0 / look["width"] - 1) > 0.05 or abs(look["collider"][1] * long0 / long - 1) > 0.05:
        err.append(f"the hit shape {look['collider']} does not fit, should be [{look['width'] / wide0:.2f}, {long / long0:.2f}]")
    far = [p for p in points if abs(p[0]) * scale > look["width"] / 2 or abs(p[1]) * scale > long / 2 + 0.03]   # a muzzle may stick out a little
    if far: err.append(f"points outside the plane: {far}")
    print(f"{stem}: {len(have)} pictures, {look['width']:.3f} x {long:.3f}, {len(points)} points: " + ("ok" if not err else "\n   " + "\n   ".join(err)))
    bad += len(err)
sys.exit(bool(bad))
