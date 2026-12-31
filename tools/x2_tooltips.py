"""What the tooltips of a mod say, worked out from the files. `x2.py validate` calls faults(); python tools/x2_tooltips.py <mod>|vanilla lists all.

Where the text comes from (StrategyTooltips.cs, ItemTranslationUtil.cs, CommonItemController.cs; 7.29):
  project   its own TooltipReference; else that of the first item it makes; else of the first item it upgrades to; else its bare name
  item      TooltipReference of its ground-combat twin (same path), else its own, else its bare name
  building  its own TooltipReference, else its bare name; the text is scriban_context.tooltip_description
The prefab then shows Name and Description of that same template. masters/items/default.json hands down tooltip_placeholder.prefab,
which only says "Placeholder"; tooltip_none.prefab shows nothing (all research, and projects without an item); tooltip_concept.prefab
shows any Name and Description."""
import csv, re, sys

NONE, PLACEHOLDER = "tooltip_none", "tooltip_placeholder"
SCOPE = {"GC": "groundcombat", "ST": "strategy", "NL": "common"}
KINDS = (("project", "template/strategy/projects/"), ("building", "template/strategy/construction/building/"),
         ("item", "template/strategy/item/"), ("gc", "template/groundcombat/item/"), ("concept", "template/common/tooltips/"))


class Book:
    """Templates of a mod over vanilla, Parents first, patches applied. docs = {path in lower case: [patched assets]} from check_patches."""

    def __init__(self, x2, mod=None, docs=None):
        self.x2, self.mod, self.docs, self.done, self._words = x2, mod, docs or {}, {}, None

    def asset(self, rel, own=True):
        have = own and self.mod is not None and (self.mod / rel).is_file()
        path = self.mod / rel if have else self.x2.VANILLA / rel
        doc = self.docs.get(rel.lower())
        if isinstance(doc, list) and doc:       # holders of [the mod's own file, vanilla's], as far as they exist
            return (doc[0] if own else doc[-1])[0]
        return self.x2.load_json(path).get("asset") if path.is_file() else None

    def parts(self, rel, own=True):
        key = (rel, own)
        if key not in self.done:
            self.done[key] = {}
            asset = self.asset(rel, own)
            if asset is None:
                self.done[key] = None
                return None
            up = asset.get("Parent")
            up = (up.get("$content") if isinstance(up, dict) else up) or ""
            out = {}
            if "-::-" in up:
                pack, scope, rest = ([""] + re.split(r"-:-|-::-", up))[-3:]
                above = f"template/{SCOPE.get(scope, 'strategy')}/{rest.removesuffix('.json')}.json"
                out = dict(self.parts(above, not (pack and above == rel)) or {})
            for c in asset.get("_components") or []:
                out[c.get("$t")] = c
            self.done[key] = out
        return self.done[key]

    @property
    def words(self):
        if self._words is None:
            self._words = {}
            for root in (self.x2.VANILLA, self.mod):
                p = root / "data/common/localization/locales/en-US.csv" if root else None
                if p and p.is_file():
                    rows = csv.reader(p.read_text(encoding="utf-8-sig").lstrip("\ufeff").splitlines(keepends=True))
                    self._words.update((r[0], r[3] or r[2]) for r in rows if len(r) > 3)
        return self._words

    def text(self, parts, kind):
        """What the player reads: the translation of an inherited id wins over the text in the file."""
        for loc in (parts.get("LocalizableGUID") or {}).get("$content") or []:
            if str(loc.get("TargetComponent", "")).endswith(f".{kind}Component") and loc.get("Request") != "Ignore" and self.words.get(loc.get("GUID")):
                return self.words[loc["GUID"]]
        return (parts.get(kind) or {}).get("$content") or ""


def prefab(parts):
    ref = (parts or {}).get("TooltipReference")
    return (ref.get("$content") or "").rsplit("/", 1)[-1].removesuffix(".prefab") if ref else None


def made(parts, kind):
    """Items (paths under template/strategy) in the effects of a project."""
    out = []

    def walk(o):
        if isinstance(o, dict):
            if o.get("$t") == kind:
                ref = o.get("Item" if kind == "DeltaItemEffect" else "To")
                out.append("template/strategy/" + ref["$content"].split("-::-")[-1].removesuffix(".json") + ".json") if isinstance(ref, dict) and ref.get("$content") else None
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(parts.get("ProjectFSM"))
    return out


def shown(book, rel, kind):
    """(prefab or None for the bare name, path of the template it is filled from, name, text)"""
    parts = book.parts(rel) or {}
    look, src = prefab(parts), rel
    if kind == "project" and look is None:
        for item in made(parts, "DeltaItemEffect") + made(parts, "UpgradeItemsEffect"):
            if item.startswith("template/strategy/item/") and book.parts(item):
                return shown(book, item, "item")
    if kind == "item":
        twin = rel.replace("template/strategy/", "template/groundcombat/")
        there = book.parts(twin)
        if there and prefab(there):
            look, src, parts = prefab(there), twin, there
    if look == "tooltip_building":
        text = ((parts.get("ScribanContext") or {}).get("tooltip_description") or {}).get("$content") or ""
    else:
        text = book.text(parts, "Description")
    return look, src, book.text(parts, "Name"), text


def fault(book, rel, kind):
    look, src, name, text = shown(book, rel, kind)
    if look == PLACEHOLDER:
        return "only says Placeholder"
    if look == NONE:
        return None
    for what, t in (("name", name), ("text", text)):
        if re.search(r"placeholder|\bTODO\b|lorem ipsum", t, re.I) or re.fullmatch(r"[\w^-]*[_/][\w/^.-]+", t.strip()):
            return f"shows '{t[:60]}' as its {what}"
    if not name.strip():
        return "has no name"
    if text.strip():
        return None
    if look is None:
        return "shows only the bare name"
    if look in ("tooltip_concept", "tooltip_building"):
        return "has a name but no text"
    # the others also show numbers (vanilla's alien guns have no text either), but a text that exists must not get lost
    for other in (src.replace("/strategy/", "/groundcombat/"), src.replace("/groundcombat/", "/strategy/")):
        if other != src and book.text(book.parts(other) or {}, "Description").strip():
            return f"has no text, but {other} has one that nobody sees (its TooltipReference is missing)"
    return None


def hovered(book, rel, kind):
    """Does a screen show this tooltip? The stores have none and the armoury hides ExcludeFromArmory; what a project makes counts there."""
    if kind == "item":
        return "ExcludeFromArmory" not in str((book.parts(rel).get("SItemMeta") or {}).get("$content"))
    return kind != "gc" or prefab(book.parts(rel)) is not None


def faults(x2, mod, docs):
    """Errors for x2.py validate: tooltips of this mod without a real text. A vanilla file it only patches counts when vanilla's was better."""
    book, plain, out = Book(x2, mod, docs), Book(x2), []
    for kind, folder in KINDS:
        for p in sorted((mod / folder).rglob("*")) if (mod / folder).is_dir() else ():
            if p.suffix not in (".json", ".patch"):
                continue
            file = p.relative_to(mod).as_posix()
            rel = file.removesuffix(p.suffix) + ".json"
            if not book.parts(rel) or not hovered(book, rel, kind):
                continue
            why = fault(book, rel, kind)
            if why and not (plain.parts(rel) and fault(plain, rel, kind) == why):
                out.append(f"{file}: its tooltip {why}")
    return out


def main(name):
    import x2
    mod = None if name == "vanilla" else x2.resolve_mod(name)
    root, count = mod or x2.VANILLA, {}
    docs = x2.check_patches(mod, [(f.relative_to(mod).as_posix(), x2.load_json(f)) for f in x2.deploy_files(mod) if f.suffix == ".patch"], [], []) if mod else {}
    book = Book(x2, mod, docs)
    for kind, folder in KINDS:
        for p in sorted((root / folder).rglob("*")):
            rel = p.relative_to(root).as_posix().removesuffix(p.suffix) + ".json"
            if p.suffix in (".json", ".patch") and book.parts(rel):
                why = fault(book, rel, kind)
                note = why or ("shows nothing" if shown(book, rel, kind)[0] == NONE else "ok")
                note += "" if not why or hovered(book, rel, kind) else " (no screen shows it)"
                count.setdefault((kind, note), []).append(rel[len(folder):-5])
    for (kind, note), files in count.items():
        print(f"{kind}: {len(files)} {note}" + ("" if note in ("ok", "shows nothing") else ": " + ", ".join(files)))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
