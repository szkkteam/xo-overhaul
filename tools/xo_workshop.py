"""Puts the Steam Workshop page into the mod: the text, the tags, the credits, the author and the page's number. The game's own "Upload To Steam" button
sends exactly what stands in manifest.json (and preview.png), at every update again, so nothing is edited on the Steam page itself.

  python tools/xo_workshop.py [--public]    writes WORKSHOP_PAGE.txt into mods/_xo_next/manifest.json, then checks; without --public the page is private
  python tools/xo_workshop.py --check       only checks
"""
import json, re, struct, sys

import x2

MOD = x2.MODS / "_xo_next"
PAGE = x2.ROOT / "WORKSHOP_PAGE.txt"
ID, AUTHOR = "3867559234", "szkkteam"  # the page Steam made on 2027-01-01
TAGS = ["Mod", "Overhaul", "Gameplay", "Balance", "Ground Combat", "Weapon", "Armour", "Units", "Aircraft", "Technology", "Items"]  # free words; these are the ones other mods use


def faults(mod):
    a, bad = x2.manifest_of(mod), []
    if len(a.get("Description", "").encode("utf-8")) >= 8000:
        bad.append("description: Steam takes less than 8000 bytes")
    if re.search(r"\[/?(b|i|u|h\d|list|olist|\*|url|img)\b[^\]]*\]|\[\*\]|\*\*|^#+ |\]\(", a.get("Description", ""), re.M):
        bad.append("description: plain text only (the user, 2027-01-01), no [b], [h2], ** or #")
    if a.get("WorkshopID") != ID or a.get("Source") != "SteamWorkshop":
        bad.append(f"WorkshopID is not {ID}: the upload would make a second page")
    if a.get("Visibility") not in ("Private", "FriendsOnly", "Public"):
        bad.append("Visibility is not Private, FriendsOnly or Public")
    pic = mod / "preview.png"
    data = pic.read_bytes() if pic.exists() else b""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        bad.append("preview.png is missing or no PNG: the game crashes in the middle of the upload")
    elif len(data) > 1048576:
        bad.append(f"preview.png has {len(data)} bytes, 1048576 are allowed")
    elif len(set(struct.unpack(">II", data[16:24]))) != 1:
        bad.append("preview.png is not square")
    return bad


def main():
    if "--check" not in sys.argv:
        path = MOD / "manifest.json"
        man = x2.load_json(path)
        text = PAGE.read_text(encoding="utf-8").strip()
        a = man["asset"]
        new = {"Source": "SteamWorkshop", "WorkshopID": ID, "Description": text, "Author": AUTHOR, "Tags": TAGS,
               "Visibility": "Public" if "--public" in sys.argv else "Private",
               "Credits": text.split("\nCREDITS\n")[1].strip()}
        kind = a.pop("$t")
        a.update(new)
        a["$t"] = kind
        path.write_text(json.dumps(man, indent="\t", ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        print(f"manifest.json: {len(text.encode('utf-8'))} bytes of text, {a['Visibility']}, page {ID}")
    bad = faults(MOD)
    sys.exit("\n".join("FAULT " + b for b in bad) if bad else print("ok: ready for the Workshop"))


if __name__ == "__main__":
    main()
