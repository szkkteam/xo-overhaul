#!/usr/bin/env python3
"""x2 — Xenonauts 2 mod workspace helper (stdlib only).

  python tools/x2.py paths                 show resolved game/profile/log paths + versions
  python tools/x2.py status                every mod: version, valid?, deployed/in-sync, enabled?
  python tools/x2.py new <name> [--title T] [--desc D]   scaffold mods/<name>
  python tools/x2.py validate [<name>|--all] [--quiet]   static checks (exit 1 on errors)
  python tools/x2.py deploy <name>|--all    validate, then mirror into the game's Mods folder
  python tools/x2.py undeploy <name>        remove the deployed copy from the game's Mods folder
  python tools/x2.py enable|disable <name>...   tick/untick mods in Settings/contentpacks.json
                                            (game must be closed; backup kept as contentpacks.json.bak)
  python tools/x2.py find <regex> [--in SUBPATH] [--files] [--max N]   search vanilla data
  python tools/x2.py show <vanilla-relpath|template-name> [--brief|--raw]  pretty-print a vanilla file
                                            (--brief: Name, Parent, one line per component)
  python tools/x2.py asset <regex> [--max N]   search the core bundle asset index (art/prefab/audio paths)
  python tools/x2.py log [--all] [--max N]  mod-relevant lines from the newest game log
  python tools/x2.py vanilla [--force]      (re)extract moddable_content.zip into reference/vanilla
  python tools/x2.py logging <error|warn|info>   set game log level (edits game install; backup kept)

Env overrides: X2_GAME (install dir), X2_PROFILE (profile dir with Mods/ Settings/ Logs/).
"""
import argparse
import copy
import hashlib
import json
import os
import re
import shutil
import sys
import uuid
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODS = ROOT / "mods"
VANILLA = ROOT / "reference" / "vanilla"
HOME = Path(os.environ.get("USERPROFILE") or Path.home())

# Files kept in the workspace only, never deployed to the game.
WORKSPACE_ONLY = {"README.md", "CLAUDE.md", "NOTES.md", ".deploy.json", ".xo_gen.json", ".xo_tree.json", ".xo_fire.json", ".xo_pages.json", ".xo_prices.json"}  # .xo_*.json: generator manifests
# Top-level folders kept in the workspace only. `src/` holds C# sources + obj/ build output: the game
# loads EVERY *.dll under a mod folder recursively, so obj/*.dll deployed = the code loaded twice.
WORKSPACE_ONLY_DIRS = {"src"}
# Top-level folders a mod may contain (mirrors base pack layout).
MOD_TOP_DIRS = {"template", "data", "parameters", "text", "patches", "assembly", "ink",
                "texture", "audio", "prefab", "ui", "font", "map", "assetbundle"}
PATCH_OPS = {"add", "remove", "replace", "move", "copy", "test", "merge", "sequence", "conditional"}

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


# ---------------------------------------------------------------- paths
def game_dir() -> Path:
    if os.environ.get("X2_GAME"):
        return Path(os.environ["X2_GAME"])
    for c in [Path("C:/Steam/steamapps/common/Xenonauts2"),
              Path("C:/Program Files (x86)/Steam/steamapps/common/Xenonauts2")]:
        if c.exists():
            return c
    return Path("C:/Steam/steamapps/common/Xenonauts2")


def core_dir() -> Path:
    return game_dir() / "Assets" / "Assets" / "xenonauts"


def profile_dir() -> Path:
    """The game logs '[PROFILE] Profile & Save path selected: <dir>' in Player.log; trust that."""
    if os.environ.get("X2_PROFILE"):
        return Path(os.environ["X2_PROFILE"])
    locallow = HOME / "AppData" / "LocalLow" / "Goldhawk Interactive" / "Xenonauts 2"
    for log in (locallow / "Player.log", locallow / "Player-prev.log"):
        try:
            with open(log, encoding="utf-8", errors="replace") as f:
                for i, line in enumerate(f):
                    m = re.search(r"Profile & Save path selected:\s*(.+?)\s*$", line)
                    if m:
                        return Path(m.group(1))
                    if i > 5000:
                        break
        except OSError:
            pass
    # Since 7.29 the game migrates the profile from Documents to LocalLow once (it writes Mods/.migration and
    # Logs/.migration there) and from then on loads mods, settings and logs ONLY from LocalLow. Player.log no
    # longer prints the "Profile & Save path selected" line, so detect the migration marker.
    if (locallow / "Mods" / ".migration").exists() or (locallow / "Settings" / "contentpacks.json").exists():
        return locallow
    docs = HOME / "Documents" / "My Games" / "Xenonauts 2"
    return docs if docs.exists() else locallow


def game_version() -> str:
    try:
        return json.loads((game_dir() / "versioning.json").read_text(encoding="utf-8-sig"))["VERSION"]
    except Exception:
        return "?"


def vanilla_version() -> str:
    p = VANILLA / ".version"
    return p.read_text().strip() if p.exists() else "missing"


def load_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def mods_json() -> dict:
    """Legacy (pre-7.29) Settings/mods.json. Only read once by the game, to migrate into contentpacks.json."""
    p = profile_dir() / "Settings" / "mods.json"
    try:
        return load_json(p)
    except Exception:
        return {}


def contentpacks_path() -> Path:
    return profile_dir() / "Settings" / "contentpacks.json"


def contentpacks() -> dict:
    """7.29+ enable state: {"Packs": [{"UID", "Path", "Enabled"}]} (ContentPackSettings, decompiled).
    At boot the game reconciles entries by UID (fixing a wrong Path), adds missing packs (mods disabled),
    then applies Enabled. List order = load order (mods first, core last)."""
    try:
        return load_json(contentpacks_path())
    except Exception:
        return {}


def manifest_of(mod: Path) -> dict:
    try:
        return load_json(mod / "manifest.json").get("asset", {})
    except Exception:
        return {}


def mod_dirs():
    return sorted(p for p in MODS.iterdir() if p.is_dir() and not p.name.startswith(("_", "."))) if MODS.exists() else []


def resolve_mod(name: str) -> Path:
    p = MODS / name
    if not p.is_dir():
        sys.exit(f"no such mod: mods/{name}  (have: {', '.join(m.name for m in mod_dirs()) or 'none'})")
    return p


def deploy_files(mod: Path):
    for f in sorted(mod.rglob("*")):
        if (f.is_file() and f.name not in WORKSPACE_ONLY and "__pycache__" not in f.parts
                and f.relative_to(mod).parts[0] not in WORKSPACE_ONLY_DIRS):
            yield f


def tree_hash(files, base: Path) -> str:
    h = hashlib.sha1()
    for f in files:
        h.update(str(f.relative_to(base)).replace("\\", "/").encode())
        h.update(f.read_bytes())
    return h.hexdigest()


# ---------------------------------------------------------------- core asset index (art in bundles)
# A template reference "GC-::-ui/item/weapon/x.png" resolves to "<type>/<screen>/ui/item/weapon/x.png"
# (type by extension, screen by code) — verified for 99.4% of vanilla references.
ASSET_TYPE = {".png": "texture", ".jpg": "texture", ".tga": "texture", ".prefab": "prefab", ".ogg": "audio",
              ".wav": "audio", ".mat": "material", ".fbx": "model", ".anim": "animation", ".controller": "animator"}
SCREENS = {"GC": "groundcombat", "ST": "strategy", "NL": "common", "MM": "mainmenu", "AC": "aircombat"}
REF_RX = re.compile(r'"(?:[\w$]+-:-)?([A-Z]{2})-::-([^"]+?(\.(?:png|jpg|tga|prefab|ogg|wav|mat|fbx|anim|controller)))"')
ASSET_INDEX = ROOT / "reference" / "asset-index.tsv"
_asset_cache = None


def bundle_dir() -> Path:
    return core_dir() / "assetbundle" / "windows"


def build_asset_index():
    rows = []
    for m in sorted(bundle_dir().glob("*.manifest")):
        for line in m.read_text(encoding="utf-8", errors="replace").splitlines():
            s = line.strip()
            if s.lower().startswith("- assets/assets/xenonauts/"):
                rows.append(f"{s[2:].strip().lower()[len('assets/assets/xenonauts/'):]}\t{m.stem}")
    ASSET_INDEX.parent.mkdir(parents=True, exist_ok=True)
    ASSET_INDEX.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return len(rows)


def core_assets() -> dict:
    global _asset_cache
    if _asset_cache is None:
        if not ASSET_INDEX.exists() and bundle_dir().exists():
            build_asset_index()
        _asset_cache = {}
        if ASSET_INDEX.exists():
            for line in ASSET_INDEX.read_text(encoding="utf-8").splitlines():
                p, _, b = line.partition("\t")
                _asset_cache[p] = b
    return _asset_cache


def mod_bundle_assets(mod: Path) -> set:
    """Asset paths (relative to the pack root, like core_assets) inside a mod's own bundles, read from the Unity
    .manifest sidecars X2BundleBuilder ships next to each bundle (the game skips *.manifest when scanning)."""
    out = set()
    for m in sorted((mod / "assetbundle").rglob("*.manifest")) if (mod / "assetbundle").exists() else []:
        for line in m.read_text(encoding="utf-8", errors="replace").splitlines():
            s = line.strip().lower()
            if s.startswith("- assets/assets/xenonauts/"):
                out.add(s[2:].strip()[len("assets/assets/xenonauts/"):])
    return out


def ref_to_relpath(screen_code: str, rest: str, ext: str) -> str:
    return f"{ASSET_TYPE.get(ext.lower(), '?')}/{SCREENS.get(screen_code, screen_code.lower())}/{rest}".lower()


def cmd_asset(a):
    idx = core_assets()
    rx = re.compile(a.regex, re.I)
    hits = [(p, b) for p, b in idx.items() if rx.search(p)]
    for p, b in hits[: a.max]:
        print(f"{p}    [{b}]")
    print(f"{len(hits)} matches" + (f" (showing {a.max})" if len(hits) > a.max else ""))
    return 0


# ---------------------------------------------------------------- validate
TEMPLATE_REF_RX = re.compile(r'"(?:\$next-:-|[\w-]+-:-)?(GC|ST)-::-([^"*{}]+\.json)"')


PRODUCER_REF_RX = re.compile(r'"(ST|NL|Xenonauts\.GameScreens\.Strategy|null\.null)-::-([^"]+)"\s*,\s*"\$t"\s*:\s*"ar_ITemplateProducer"')


def missing_template_refs(mod: Path, txt: str) -> list:
    """Template references that exist neither in vanilla nor in this mod (the game fails on them, often silently)."""
    if not VANILLA.exists():
        return []
    out = set()
    # the same "ST-::-x.json", but with the type ITemplateProducer: a squadron or crew file under data/, not a template
    for sc, rest in PRODUCER_REF_RX.findall(txt):
        rp = f"data/{'strategy' if sc.startswith(('ST', 'Xeno')) else 'common'}/template_producers/{rest.removesuffix('.json')}.json"
        if not (VANILLA / rp).exists() and not (mod / rp).exists():
            out.add(f"{sc}-::-{rest} ({rp})")
    for sc, rest in TEMPLATE_REF_RX.findall(PRODUCER_REF_RX.sub("", txt)):
        rp = f"template/{'groundcombat' if sc == 'GC' else 'strategy'}/{rest}"
        if not (VANILLA / rp).exists() and not (mod / rp).exists():
            out.add(f"{sc}-::-{rest}")
    return sorted(out)


def slotless_armour(mod: Path, txt: str) -> list:
    """A loadout with its own slots but no second weapon slot, and an armour whose add effect touches that slot: the game crashes when the
    player changes the armour in the armoury (InventorySlotSelector.GetOrException). Live 2026-12-23: URSA."""
    if "InventorySlotsLink" not in txt or "slot_secondary" in txt or '"Secondary"' in txt:
        return []
    if any(b"InventorySlotSelector" in d.read_bytes() for d in mod.glob("assembly/**/*.dll")):  # the mod guards the selector itself (overhaul, code 1.14.1)
        return []
    out = []
    for first in sorted(set(re.findall(r"ST-::-(item/armour/[\w/^-]+)", txt))):
        rel, seen = first, set()
        while rel and rel not in seen:
            seen.add(rel)
            p = next((r / f"template/strategy/{rel}.json" for r in (mod, VANILLA) if (r / f"template/strategy/{rel}.json").exists()), None)
            if p is None:
                break
            t = p.read_text(encoding="utf-8-sig")
            if "InventorySlotAddEffects" in t:  # the nearest one wins, an empty one is the cure
                if '"Secondary"' in t:
                    out.append(f"no slot_secondary, but '{first}' inherits an add effect on it from '{rel}': changing the armour in the "
                               f"armoury crashes the game. Give the loadout the slot, or the armour an empty InventorySlotAddEffects")
                break
            m = re.search(r'"Parent":\s*\{[^{}]*"\$content":\s*"ST-::-([^"]+)"', t)
            rel = m.group(1).removesuffix(".json") if m else None
    return out


# ---------------------------------------------------------------- patches applied in memory
# Mirrors the game's code (Common.Content.Patching + ContentPackState.IndexFileSystemPatches + JsonPatchProcessor, 7.29):
#   order    patches of one mod run sorted by their own lower-case path (ordinal), one after the other on the same document
#   missing  a path that does not exist, or a selector with 0 or 2+ matches: only that op is skipped, the next one runs
#   test     a failed `test` drops the rest of its own list: of the whole patch, or only of that sequence / branch
#   globs    `*` = \w* (no ^ - . or /), `**` = \S*
#   both     if the mod ships its own file at a vanilla path, the patch meets both files; one hit is enough
PATCH_EXCLUDED = {"manifest.json", "contentpacks.json", "distributions.json"}
# Components whose $content is a flag set ([Flags] enums and DataFlags types): `add` unites, `remove` with a value subtracts.
FLAG_COMPONENTS = set("""ACWeaponMeta AIArchetype AITactics AircraftEquipmentMeta AircraftMeta AircraftSlots AnomalySeverity
    ArmourSlots Biome BlueprintT BodySize CampaignState CombatantMeta CombatantSlots ContainerSlots Cover DivisionType
    DropshipID FirearmSlots FloorOffset FloorSubOffset GCCombatantMeta GCItemMeta GCModuleMeta GameLogic HardpointType
    HiringPoolMeta InventorySlotMeta ItemRequestStatus Layer LifeStatus MapMetaT Meta MissionState ParcelMetaT Pathing
    PickingMeta Playable Players ProjectMeta RulesOfEngagement SCombatantMeta SItemMeta Sight SortCategoryMeta SpawnTarget
    StrikeTeamMeta SubBiome SupporterMeta Switcher TimeOfDay TimelineMeta TrainingProgram UFOMissionType UFOType Weather
    XenopediaMeta""".split())
PREDICATES = {"all", "any", "not", "equals", "exists", "pack"}
CORE_UID = "7409d306-8813-4ae2-b2e2-8e94d4dc39f1"
_vanilla_text, _vanilla_paths = {}, None


class PatchFail(Exception):
    """The game skips this op."""


class PatchAmbiguous(PatchFail):
    """A selector matches two or more elements."""


class PatchUnsupported(Exception):
    """Outcome not known offline."""


def patch_quote(v, n=120):
    t = json.dumps(v, ensure_ascii=False)
    return t if len(t) <= n else t[:n - 3] + "..."


def patch_equal(a, b):
    """JsonEquals.AreEqual: numbers by value, everything else by type and content (Python's True == 1 must not count)."""
    num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    if num(a) and num(b):
        return a == b
    if type(a) is not type(b):
        return False
    if isinstance(a, list):
        return len(a) == len(b) and all(map(patch_equal, a, b))
    if isinstance(a, dict):
        return len(a) == len(b) and all(k in b and patch_equal(v, b[k]) for k, v in a.items())
    return a == b


def patch_pointer(path):
    if not isinstance(path, str) or (path and path[0] != "/"):
        raise PatchFail(f"invalid path {path!r} (must start with '/')")
    return [t.replace("~1", "/").replace("~0", "~") for t in path.split("/")[1:]]


def patch_index(arr, tok):
    """Index of an existing list element (number or <selector>); None = no such element."""
    if tok.isascii() and tok.isdigit() and (tok == "0" or tok[0] != "0"):
        return int(tok) if int(tok) < len(arr) else None
    if len(tok) < 3 or tok[0] != "<" or tok[-1] != ">":
        return None
    key, eq, want = tok[1:-1].partition("=")
    if eq and not key:
        return None
    keys, want = ([key], want) if eq else (["$t", "$type"], key)
    hit = [i for i, c in enumerate(arr) if isinstance(c, dict)
           and any(isinstance(c.get(k), str) and c[k] == want for k in keys)]
    if len(hit) > 1:
        raise PatchAmbiguous(f"selector {tok} matches {len(hit)} elements, must be exactly one")
    return hit[0] if hit else None


def patch_key(node, tok, at):
    """Key of an existing child; PatchFail names what is there instead."""
    if isinstance(node, dict):
        if tok in node:
            return tok
        have = f"keys there: {', '.join(list(node)[:12])}"
    elif isinstance(node, list):
        i = patch_index(node, tok)
        if i is not None:
            return i
        kinds = [str(c["$t"]) for c in node if isinstance(c, dict) and "$t" in c]
        have = f"{len(node)} elements" + (f": {', '.join(kinds[:12])}{' ...' if len(kinds) > 12 else ''}" if kinds else "")
    else:
        have = f"found {patch_quote(node, 60)}, which has no children"
    raise PatchFail(f"'{tok}' does not exist in '{at or '/'}' ({have})")


def patch_walk(holder, toks):
    """(container, last token) of a pointer. holder = one-item list with the document, so that '' can be replaced too."""
    node, at = holder[0], ""
    for t in toks[:-1]:
        node = node[patch_key(node, t, at)]
        at += "/" + t
    return node, toks[-1], at


def patch_get(holder, toks):
    if not toks:
        return holder[0]
    node, tok, at = patch_walk(holder, toks)
    return node[patch_key(node, tok, at)]


def patch_flags(node):
    """Current flag text if node is a flag-set component, else None."""
    if not isinstance(node, dict):
        return None
    key = node["$t"] if isinstance(node.get("$t"), str) else node.get("$type")
    cur = node.get("$content", "")
    return cur if isinstance(key, str) and key in FLAG_COMPONENTS and isinstance(cur, str) else None


def flag_join(have, change, union):
    a, b = ({t.strip() for t in x.split(",") if t.strip()} for x in (have, change))
    return ",".join(sorted(a | b if union else a - b))


def patch_add(holder, toks, value):
    if not toks:
        holder[0] = value
        return
    node, tok, at = patch_walk(holder, toks)
    if isinstance(node, dict):
        node[tok] = value
    elif isinstance(node, list):
        after, base = tok[-1:] == "-", tok[:-1] if tok[-1:] in ("-", "+") else tok
        if not tok:
            i = None
        elif not base:
            i = len(node) if after else 0
        elif base == str(len(node)) and not after:
            i = len(node)
        else:
            i = patch_index(node, base)
            i = i + 1 if i is not None and after else i
        if i is None:
            patch_key(node, base, at)      # raises with the details
            raise PatchFail(f"'{tok}' is no insert position in '{at}'")
        node.insert(i, value)
    else:
        raise PatchFail(f"'{at}' is neither an object nor a list")


def patch_merge(target, change):
    if not isinstance(change, dict):
        return copy.deepcopy(change)
    target = target if isinstance(target, dict) else {}
    flags = patch_flags(target)
    for k, v in change.items():
        if v is None:
            target.pop(k, None)
        elif flags is not None and k == "$content" and isinstance(v, str):
            target[k] = flag_join(flags, v, True)
        else:
            target[k] = patch_merge(target.get(k), v)
    return target


def patch_when(when, holder, uid):
    (kind, arg), = when.items()
    if kind == "all":
        return all(patch_when(w, holder, uid) for w in arg)
    if kind == "any":
        return any(patch_when(w, holder, uid) for w in arg)
    if kind == "not":
        return not patch_when(arg, holder, uid)
    if kind == "pack":
        want = [arg] if isinstance(arg, str) else arg
        if any(u in (uid, CORE_UID) for u in want):
            return True
        raise PatchUnsupported(f"predicate 'pack' depends on which other mods are enabled ({', '.join(want)})")
    toks = patch_pointer(arg if kind == "exists" else arg.get("path"))
    try:
        found = patch_get(holder, toks)
    except PatchAmbiguous:      # the game skips the whole op instead of answering "no"
        raise
    except PatchFail:
        return False
    return True if kind == "exists" else patch_equal(found, arg["value"])


def patch_op(op, holder, uid, where, log):
    o, value = op["op"], op.get("value")
    if o == "conditional":
        branch = "pass" if patch_when(op["when"], holder, uid) else "fail"
        ops = op.get(branch) or []
        patch_run(ops if isinstance(ops, list) else [ops], holder, uid, log, f"{where}.{branch}.")
        return
    toks = patch_pointer(op.get("path", "" if o == "sequence" else None))
    if o == "sequence":
        sub = [patch_get(holder, toks)]
        patch_run(value or [], sub, uid, log, f"{where}.value.")
        if toks:
            node, tok, at = patch_walk(holder, toks)
            node[patch_key(node, tok, at)] = sub[0]
        else:
            holder[0] = sub[0]
    elif o == "test":
        found = patch_get(holder, toks)
        if not patch_equal(found, value):
            raise PatchFail(f"expected {patch_quote(value)}, found {patch_quote(found)}")
    elif o == "merge":
        merged = patch_merge(patch_get(holder, toks), value)
        if toks:
            node, tok, at = patch_walk(holder, toks)
            node[patch_key(node, tok, at)] = merged
        else:
            holder[0] = merged
    elif o in ("copy", "move"):
        src = patch_pointer(op["from"])
        if o == "move" and len(src) < len(toks) and toks[:len(src)] == src:
            raise PatchFail(f"'from' ({op['from']}) is a parent of 'path'")
        got = copy.deepcopy(patch_get(holder, src))
        if o == "move":
            if not src:
                raise PatchFail("cannot move the whole document")
            node, tok, at = patch_walk(holder, src)
            del node[patch_key(node, tok, at)]
        patch_add(holder, toks, got)
    else:
        if toks and toks[-1] == "$content" and isinstance(value, str) and o in ("add", "remove"):
            node = patch_walk(holder, toks)[0]
            flags = patch_flags(node)
            if flags is not None:
                node["$content"] = flag_join(flags, value, o == "add")
                return
        if o == "add":
            patch_add(holder, toks, copy.deepcopy(value))
        elif not toks:
            if o == "remove":
                raise PatchFail("cannot remove the whole document")
            holder[0] = copy.deepcopy(value)
        else:
            node, tok, at = patch_walk(holder, toks)
            k = patch_key(node, tok, at)
            if o == "remove":
                del node[k]
            else:
                node[k] = copy.deepcopy(value)


def patch_run(ops, holder, uid, log, prefix=""):
    """Apply a list like JsonPatchService.ApplyOperations. log[op id] = "" (applied) or the reason it was not."""
    for i, op in enumerate(ops):
        where = f"{prefix}{i}"
        try:
            patch_op(op, holder, uid, where, log)
            log[where] = ""
        except PatchFail as e:
            what = f"{op['op']} {op.get('path', '')}".strip()
            if op["op"] in ("copy", "move"):
                what += f" from {op['from']}"
            log[where] = f"{what}: {e}"
            if op["op"] == "test":
                left = len(ops) - i - 1
                if left:
                    log[where] += f"; the game drops the {left} op(s) after it"
                return


def patch_shape(ops, prefix="", depth=0):
    """(errors, warnings) about the structure of an operation list; any error = do not try to apply it."""
    errs, warns, wrote = [], [], False
    if not isinstance(ops, list) or (not ops and not prefix):
        return [f"{prefix or 'operations'} must be a non-empty list"], []
    if depth > 32:
        return [f"op[{prefix}] is nested deeper than 32 levels, the game rejects the file"], []
    for i, op in enumerate(ops):
        where, o = f"{prefix}{i}", op.get("op") if isinstance(op, dict) else None
        if o not in PATCH_OPS:
            errs.append(f"op[{where}] unknown op '{o}'")
            continue
        if o not in ("sequence", "conditional") and not isinstance(op.get("path"), str):
            errs.append(f"op[{where}] '{o}' has no 'path'")
        if o in ("add", "replace", "test", "merge") and "value" not in op:
            errs.append(f"op[{where}] '{o}' has no 'value'")
        if o in ("copy", "move") and not isinstance(op.get("from"), str):
            errs.append(f"op[{where}] '{o}' has no 'from'")
        subs = []
        if o == "sequence":
            subs = [("value", op.get("value", []))]
        elif o == "conditional":
            errs += patch_when_shape(op.get("when"), where)
            subs = [(k, op[k] if isinstance(op[k], list) else [op[k]]) for k in ("pass", "fail") if k in op]
        for k, sub in subs:
            e, w = patch_shape(sub, f"{where}.{k}.", depth + 1)
            errs, warns = errs + e, warns + w
        if o == "test" and wrote:
            warns.append(where)
        wrote = wrote or (patch_writes(op) if not errs else o != "test")
    return errs, warns


def patch_writes(op):
    subs = {"sequence": ["value"], "conditional": ["pass", "fail"]}.get(op["op"])
    if subs is None:
        return op["op"] != "test"
    return any(patch_writes(x) for k in subs for x in (op.get(k) if isinstance(op.get(k), list) else [op[k]] if k in op else []))


def patch_when_shape(when, where):
    if not isinstance(when, dict) or len(when) != 1:
        return [f"op[{where}] 'when' must be an object with exactly one predicate"]
    (kind, arg), = when.items()
    if kind not in PREDICATES:
        return [f"op[{where}] unknown predicate '{kind}'"]
    if kind in ("all", "any"):
        if not isinstance(arg, list):
            return [f"op[{where}] predicate '{kind}' needs a list"]
        return [e for w in arg for e in patch_when_shape(w, where)]
    if kind == "not":
        return patch_when_shape(arg, where)
    ok = {"equals": isinstance(arg, dict) and isinstance(arg.get("path"), str) and "value" in arg,
          "exists": isinstance(arg, str),
          "pack": isinstance(arg, str) or isinstance(arg, list) and all(isinstance(x, str) for x in arg)}[kind]
    return [] if ok else [f"op[{where}] predicate '{kind}' has a wrong value"]


def patch_doc(p: Path, vanilla: bool):
    """[document, key of the patch root in a one-item holder]: the `asset` of a versioned file, else the whole file."""
    if vanilla:
        key = str(p)
        if key not in _vanilla_text:
            _vanilla_text[key] = p.read_text(encoding="utf-8-sig")
        doc = json.loads(_vanilla_text[key])
    else:
        doc = load_json(p)
    if isinstance(doc, dict) and "asset" in doc and (
            doc.get("$t") == "15" or str(doc.get("$type", "")).endswith("VersionedAsset")
            or set(doc) - {"$serializer-key"} == {"asset", "version"}):
        return [doc["asset"]]
    return [doc]


def patch_glob(target: str):
    out = "".join({"**": r"\S*", "*": r"\w*"}.get(t) or re.escape(t) for t in re.findall(r"\*\*|[\s\S]", target))
    return re.compile(out, re.I)


def vanilla_paths():
    global _vanilla_paths
    if _vanilla_paths is None:
        _vanilla_paths = [f"{Path(d).relative_to(VANILLA).as_posix()}/{n}".removeprefix("./")
                          for d, _, names in os.walk(VANILLA) for n in names]
    return _vanilla_paths


def check_patches(mod: Path, patches: list, errs: list, warns: list):
    """patches = [(rel path, parsed file)] of one mod. Applies all of them in memory in the game's order.
    Returns the patched documents: {path in lower case: [holder of the mod's own file, holder of vanilla's]}."""
    if not VANILLA.exists():
        return {}
    uid, own_files, docs, touched = manifest_of(mod).get("UID", ""), None, {}, {}
    for rel, doc in sorted(patches, key=lambda x: x[0].lower()):
        targets = doc["target"] if isinstance(doc["target"], list) else [doc["target"]]
        for raw in targets:
            t = raw.replace("\\", "/").strip().strip("/")
            glob = "*" in t
            if glob:
                if own_files is None:
                    own_files = [f.relative_to(mod).as_posix() for f in deploy_files(mod)]
                rx = patch_glob(t)
                files = sorted({f.lower(): f for f in vanilla_paths() + own_files if rx.fullmatch(f)}.values())
            else:
                files = [t]
            files = [f for f in files if not f.lower().endswith((".patch", ".removed", ".meta"))
                     and f.rsplit("/", 1)[-1].lower() not in PATCH_EXCLUDED]
            hits, fails = 0, {}
            for f in files:
                key = f.lower()
                if key not in docs:
                    src = [(p, van) for p, van in ((mod / f, False), (VANILLA / f, True)) if p.is_file()]
                    src = src or [(m / f, False) for m in mod_dirs() if m != mod and (m / f).is_file()][:1]
                    try:
                        docs[key] = [patch_doc(p, van) for p, van in src]
                    except ValueError:
                        docs[key] = None       # not JSON (csv, ink ...)
                if docs[key] is None:
                    if not glob:
                        warns.append(f"{rel}: target '{f}' is not JSON; the game patches JSON files only")
                    continue
                if docs[key] == "unknown":
                    hits += 1
                    warns.append(f"{rel}: not checked on '{f}', an earlier patch of it could not be checked")
                    continue
                if not docs[key]:
                    continue
                hits += 1
                logs = []
                try:
                    for holder in docs[key]:
                        logs.append({})
                        patch_run(doc["operations"], holder, uid, logs[-1])
                except PatchUnsupported as e:
                    warns.append(f"{rel}: not fully checked on '{f}': {e}")
                    docs[key] = "unknown"
                    continue
                before = touched.get(key, [])
                for where in {w: 0 for log in logs for w in log}:
                    if any(log.get(where) == "" for log in logs):
                        continue
                    why = next(log[where] for log in logs if log.get(where))
                    why += f" (after {', '.join(before)})" if before else ""
                    fails.setdefault(where, []).append((f, why))
                if any(why == "" for log in logs for why in log.values()):
                    touched[key] = before + [rel]
            if not hits and not any(docs.get(f.lower(), 0) is None for f in files):
                if t.rsplit("/", 1)[-1].lower() in PATCH_EXCLUDED:
                    errs.append(f"{rel}: target '{t}' is a file the game never patches")
                else:
                    errs.append(f"{rel}: target '{t}' " + ("matches no file ('*' stands for letters, digits and _ only; use "
                                "'**' for more)" if glob else "exists neither in vanilla nor in a mod; the patch does nothing"))
            for where, bad in fails.items():
                f, why = bad[0]
                if glob and len(bad) < hits:
                    warns.append(f"{rel}: op[{where}] not applied to {len(bad)} of the {hits} files of '{t}', e.g. '{f}': {why}")
                else:
                    errs.append(f"{rel}: op[{where}] {why}" + (f" [target '{f}'" + (f" and {len(bad) - 1} more" if len(bad) > 1
                                else "") + "]" if glob or len(targets) > 1 else ""))
    return docs


def validate_mod(mod: Path, all_uids: dict) -> tuple[list, list]:
    errs, warns, patches = [], [], []
    man_p = mod / "manifest.json"
    if not re.fullmatch(r"[a-z0-9_]+", mod.name):
        warns.append(f"folder name '{mod.name}' should be lowercase_with_underscores")
    if not man_p.exists():
        errs.append("manifest.json missing")
    else:
        try:
            man = load_json(man_p)
            a = man.get("asset", {})
            for k in ("Name", "UID", "Version", "Description", "Author"):
                if not a.get(k):
                    errs.append(f"manifest.asset.{k} missing/empty")
            uid = a.get("UID", "")
            if uid and not re.fullmatch(r"[0-9a-fA-F-]{36}", uid):
                errs.append(f"manifest UID '{uid}' is not a UUID")
            if uid:
                other = all_uids.get(uid.lower())
                if other and other != mod.name and not mod.name.startswith("_"):  # _name = staging copy
                    errs.append(f"UID collides with mods/{other}")
                if uid.lower() == "7409d306-8813-4ae2-b2e2-8e94d4dc39f1":
                    errs.append("UID is the core game's UID")
        except Exception as e:
            errs.append(f"manifest.json invalid JSON: {e}")

    for f in deploy_files(mod):
        rel = f.relative_to(mod).as_posix()
        if rel in ("manifest.json", "preview.png") or rel.endswith(".meta"):  # preview.png: the picture of the Workshop page
            continue
        top = rel.split("/", 1)[0]
        if "/" not in rel:
            warns.append(f"{rel}: stray file in mod root (deployed to game)")
        elif top not in MOD_TOP_DIRS:
            warns.append(f"{rel}: top folder '{top}' is not a known pack folder")
        if f.suffix.lower() == ".dll" and not rel.startswith("assembly/"):
            errs.append(f"{rel}: DLL outside assembly/ (the game loads every *.dll in the mod folder)")
        if rel != rel.lower() and top in ("template", "data", "parameters"):
            warns.append(f"{rel}: uppercase in path (paths are case-sensitive; vanilla is lowercase)")
        if f.suffix in (".json", ".patch") and top in ("template", "patches", "data", "parameters"):
            txt = f.read_text(encoding="utf-8-sig", errors="replace")
            for sc, rest, ext in REF_RX.findall(txt):
                rp = ref_to_relpath(sc, rest, ext)
                if (rp not in core_assets() and not (mod / rp).exists() and rp not in mod_bundle_assets(mod)
                        and not any((m / rp).exists() or rp in mod_bundle_assets(m) for m in mod_dirs())):
                    warns.append(f"{rel}: asset '{sc}-::-{rest}' not found in core bundles or as loose file '{rp}' "
                                 f"(new art → add it under the mod, or build a bundle)")
            for ref in missing_template_refs(mod, txt):
                errs.append(f"{rel}: template '{ref}' does not exist in vanilla or in this mod")
        if f.suffix == ".json":
            try:
                doc = load_json(f)
            except Exception as e:
                errs.append(f"{rel}: invalid JSON: {e}")
                continue
            if top == "template":
                asset = doc.get("asset") if isinstance(doc, dict) else None
                if not isinstance(asset, dict):
                    errs.append(f"{rel}: template has no 'asset' object")
                    continue
                # 47% of vanilla templates have Name != filename, so this is only a hint for NEW templates.
                if asset.get("Name") and asset["Name"] != f.stem and not (VANILLA / rel).exists():
                    warns.append(f"{rel}: asset.Name '{asset['Name']}' != filename '{f.stem}' (allowed, but keep them "
                                 f"equal for new templates unless copying a vanilla pattern)")
                parent = asset.get("Parent")
                pc = parent.get("$content", "") if isinstance(parent, dict) else (parent or "")
                own = rel.split("/", 2)[2] if rel.count("/") >= 2 else rel  # strip template/<screen>/
                if rel.startswith("template/strategy/loadout/"):
                    warns += [f"{rel}: {w}" for w in slotless_armour(mod, txt)]
                if pc and pc.endswith(own) and "$next-:-" not in pc and "xenonauts-:-" not in pc:
                    errs.append(f"{rel}: Parent points at its own path without '$next-:-' (circular)")
                if (VANILLA / rel).exists() and not pc.startswith("$next-:-") and "xenonauts-:-" not in pc:
                    warns.append(f"{rel}: whole-file override of vanilla without $next parent — "
                                 f"prefer a .patch or Parent '$next-:-…' (compat with other mods)")
        elif f.suffix == ".patch":
            try:
                doc = load_json(f)
            except Exception as e:
                errs.append(f"{rel}: invalid JSON: {e}")
                continue
            if "target" not in doc or "operations" not in doc:
                errs.append(f"{rel}: patch needs 'target' and 'operations'")
                continue
            if top == "assetbundle":
                errs.append(f"{rel}: patches cannot live under assetbundle/")
            targets = doc["target"] if isinstance(doc["target"], list) else [doc["target"]]
            if not targets or not all(isinstance(t, str) and t.strip() for t in targets):
                errs.append(f"{rel}: target must be a path or a list of paths")
                continue
            if top != "patches" and len(targets) == 1 and isinstance(targets[0], str) and "*" not in targets[0]:
                expect = re.sub(r"\.json$", ".patch", targets[0])
                if expect != rel:
                    warns.append(f"{rel}: single-target patch usually sits at '{expect}'")
            if doc.get("$version", 1) != 1:
                errs.append(f"{rel}: $version {doc['$version']!r} is not supported, the game skips the file")
                continue
            bad, late = patch_shape(doc["operations"])
            errs += [f"{rel}: {e}" for e in bad]
            if late:
                warns.append(f"{rel}: 'test' after a write (op {', '.join(late[:8])}{' ...' if len(late) > 8 else ''}): if it "
                             f"fails, the ops before it stay applied. Put tests first")
            if not bad and top != "assetbundle":
                patches.append((rel, doc))
        elif f.suffix == ".csv":
            head = f.read_text(encoding="utf-8-sig", errors="replace").splitlines()[:1]
            if head and "," not in head[0]:
                warns.append(f"{rel}: csv header has no commas")
    docs = check_patches(mod, patches, errs, warns)
    if VANILLA.exists():
        import x2_tooltips
        try:
            errs += x2_tooltips.faults(sys.modules[__name__], mod, docs)
        except (ValueError, KeyError, TypeError, AttributeError) as e:      # a broken template is reported above
            warns.append(f"tooltips not checked: {type(e).__name__}: {e}")
    return errs, warns


def all_uid_map():
    out = {}
    for m in mod_dirs():
        uid = manifest_of(m).get("UID", "")
        if uid and uid.lower() not in out:
            out[uid.lower()] = m.name
    return out


def cmd_validate(a):
    targets = mod_dirs() if (a.all or not a.name) else [resolve_mod(a.name)]
    uids = all_uid_map()
    bad = 0
    for m in targets:
        errs, warns = validate_mod(m, uids)
        if errs:
            bad += 1
        if errs or warns or not a.quiet:
            print(f"[{'FAIL' if errs else 'ok'}] mods/{m.name}  ({len(errs)} errors, {len(warns)} warnings)")
            for e in errs:
                print(f"   ERROR {e}")
            for w in warns:
                print(f"   warn  {w}")
    if not targets and not a.quiet:
        print("no mods yet")
    return 1 if bad else 0


# ---------------------------------------------------------------- new / deploy / status
def cmd_new(a):
    name = a.name
    if not re.fullmatch(r"[a-z0-9_]+", name):
        sys.exit("mod name must be lowercase_with_underscores")
    d = MODS / name
    if d.exists():
        sys.exit(f"mods/{name} already exists")
    (d / "template").mkdir(parents=True)
    title = a.title or name.replace("_", " ").title()
    # Same shape as the core pack's own manifest.json ($t "14" = ContentPackManifest, "15" = VersionedAsset).
    manifest = {
        "version": "0.0.4",
        "asset": {
            "Name": title,
            "UID": str(uuid.uuid4()),
            "Description": a.desc or title,
            "Author": "szkkteam",
            "Website": "",
            "Tags": ["Mod"],
            "Version": "1.0.0",
            "$t": "14",
        },
        "$t": "15",
    }
    (d / "manifest.json").write_text(json.dumps(manifest, indent="\t") + "\n", encoding="utf-8")
    (d / "README.md").write_text(
        f"# {title}\n\n"
        f"**Status:** draft · **Game version:** {game_version()} · **Mod version:** 1.0.0\n\n"
        "## What it does (player-facing)\n\n- \n\n"
        "## Files\n\n| File | Kind | Change |\n|---|---|---|\n\n"
        "## How to test in game\n\n1. Main Menu → Mods → tick this mod → Apply Changes.\n2. \n\n"
        "## Changelog\n\n- 1.0.0 — initial\n", encoding="utf-8")
    print(f"created mods/{name}  (UID {manifest['asset']['UID']})")
    return 0


def deployed_dir(name: str) -> Path:
    return profile_dir() / "Mods" / name


def removed_templates(dest: Path, mod: Path) -> list:
    """New templates (not patches) that the installed copy has and the source no longer has. Saves refer to them by path."""
    root = dest / "template"
    if not root.exists():
        return []
    return sorted(r for r in (f.relative_to(dest).as_posix() for f in root.rglob("*.json"))
                  if not (mod / r).exists() and not (VANILLA / r).exists())


def cmd_deploy(a):
    targets = mod_dirs() if a.all else [resolve_mod(a.name)]
    uids = all_uid_map()
    rc = 0
    for m in targets:
        errs, warns = validate_mod(m, uids)
        if errs:
            print(f"[skip] mods/{m.name}: {len(errs)} validation errors — run: python tools/x2.py validate {m.name}")
            rc = 1
            continue
        dest = deployed_dir(m.name)
        files = list(deploy_files(m))
        gone = removed_templates(dest, m)
        if gone and is_enabled(m) and not a.allow_removal:
            print(f"[skip] mods/{m.name}: {len(gone)} template(s) of the installed version are gone or renamed, e.g. {gone[0]}\n"
                  f"   A save that uses them can no longer be loaded. Put them back (hide them with BlockPq instead), or, if no "
                  f"campaign uses this mod: deploy {m.name} --allow-removal")
            rc = 1
            continue
        if dest.exists():
            shutil.rmtree(dest)
        for f in files:
            out = dest / f.relative_to(m)
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, out)
        (m / ".deploy.json").write_text(json.dumps(
            {"hash": tree_hash(files, m), "game_version": game_version(), "dest": str(dest)}, indent=1))
        en = is_enabled(m)
        print(f"[deployed] {m.name} → {dest}  ({len(files)} files, {len(warns)} warnings)"
              + ("" if en else "\n   NOT ENABLED yet: python tools/x2.py enable " + m.name + "  (game closed), or in game Main Menu → Mods → tick → Apply Changes"))
    return rc


def cmd_undeploy(a):
    dest = deployed_dir(a.name)
    if dest.exists():
        shutil.rmtree(dest)
        print(f"removed {dest}")
    else:
        print(f"not deployed: {dest}")
    (MODS / a.name / ".deploy.json").unlink(missing_ok=True)
    return 0


def is_enabled(m: Path) -> bool:
    uid = manifest_of(m).get("UID", "").lower()
    packs = contentpacks().get("Packs")
    if isinstance(packs, list):
        return any(isinstance(p, dict) and str(p.get("UID", "")).lower() == uid and p.get("Enabled") for p in packs)
    entries = json.dumps(mods_json().get("Mods", [])).lower()  # legacy file (before the first 7.29 boot)
    return bool(entries and ((uid and uid in entries) or m.name.lower() in entries))


def game_running() -> bool:
    try:
        import subprocess
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Xenonauts2.exe"], capture_output=True, text=True).stdout
        return "Xenonauts2.exe" in out
    except Exception:
        return False


def cmd_enable(a):
    """Write Enabled for each mod into Settings/contentpacks.json (same format the game writes:
    UTF-8 BOM, 4-space pretty JSON, CRLF). The game must be closed or it overwrites the file on exit."""
    if game_running():
        sys.exit("Xenonauts 2 is running — close it first (it rewrites contentpacks.json).")
    on = a.cmd == "enable"
    path = contentpacks_path()
    doc = contentpacks() if path.exists() else {}
    if path.exists() and not isinstance(doc.get("Packs"), list):
        sys.exit(f"{path} has no Packs list — not touching it")
    packs = doc.setdefault("Packs", [])
    bak = path.with_name(path.name + ".bak")
    if path.exists() and not bak.exists():
        shutil.copy2(path, bak)
    legacy = path.with_name("mods.json")
    if legacy.exists() and not legacy.with_name("mods.json.bak").exists():
        shutil.copy2(legacy, legacy.with_name("mods.json.bak"))
    for name in a.names:
        m = resolve_mod(name)
        uid = manifest_of(m).get("UID", "")
        if not uid:
            sys.exit(f"mods/{name}: manifest has no UID")
        if on and not deployed_dir(name).exists():
            print(f"  ! {name} is not deployed yet — run: python tools/x2.py deploy {name}")
        hit = [p for p in packs if isinstance(p, dict) and str(p.get("UID", "")).lower() == uid.lower()]
        if hit:
            for p in hit:
                p["Enabled"] = on
        elif on:
            # Path = what ContentPackPath.FromManifest gives (forward slashes); reconciled by UID anyway.
            entry = {"UID": uid, "Path": deployed_dir(name).as_posix(), "Enabled": True}
            # The core pack is written either as an install path or (7.29 LocalLow profile) as just "xenonauts".
            core = next((i for i, p in enumerate(packs) if isinstance(p, dict)
                         and (str(p.get("Path", "")).strip("/").lower() == "xenonauts"
                              or "steamapps/common/xenonauts2" in str(p.get("Path", "")).lower())), len(packs))
            packs.insert(core, entry)  # mods load before the core pack
        print(f"{'enabled ' if on else 'disabled'} {name}  ({uid})")
    txt = json.dumps(doc, indent=4, ensure_ascii=False).replace("\n", "\r\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\xef\xbb\xbf" + txt.encode("utf-8"))
    print(f"wrote {path}" + (f" (backup {bak.name})" if bak.exists() else ""))
    return 0


def sync_state(m: Path) -> str:
    stamp = m / ".deploy.json"
    if not deployed_dir(m.name).exists():
        return "not deployed"
    if not stamp.exists():
        return "deployed (unknown)"
    if json.loads(stamp.read_text()).get("hash") != tree_hash(list(deploy_files(m)), m):
        return "STALE (source changed)"
    return "in sync"


def cmd_status(a):
    print(f"game {game_version()} · vanilla ref {vanilla_version()} · profile {profile_dir()}")
    if game_version() != vanilla_version():
        print("  ! vanilla reference differs from installed game — run: python tools/x2.py vanilla --force")
    uids = all_uid_map()
    ms = mod_dirs()
    if not ms:
        print("no mods yet (python tools/x2.py new <name>)")
    for m in ms:
        errs, warns = validate_mod(m, uids)
        man = manifest_of(m)
        print(f"- {m.name:28} v{man.get('Version', '?'):8} "
              f"{'INVALID' if errs else 'valid':8} {sync_state(m):24} {'enabled' if is_enabled(m) else 'not enabled'}")
    extra = [p.name for p in (profile_dir() / "Mods").glob("*") if p.is_dir() and not (MODS / p.name).exists()]
    if extra:
        print(f"  game Mods folder also has (not ours): {', '.join(extra)}")
    return 0


# ---------------------------------------------------------------- reference search
def need_vanilla():
    if not VANILLA.exists():
        sys.exit("reference/vanilla missing — run: python tools/x2.py vanilla")


def cmd_find(a):
    need_vanilla()
    rx = re.compile(a.regex, re.I)
    base = VANILLA / a.within if a.within else VANILLA
    n = 0
    seen_files = set()
    for f in sorted(base.rglob("*")):
        if not f.is_file() or f.name == ".version":
            continue
        rel = f.relative_to(VANILLA).as_posix()
        if a.files:
            if rx.search(rel):
                print(rel); n += 1
        else:
            try:
                for i, line in enumerate(f.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
                    if rx.search(line):
                        print(f"{rel}:{i}: {line.strip()[:160]}"); n += 1; seen_files.add(rel)
                        if n >= a.max:
                            break
            except OSError:
                pass
        if n >= a.max:
            print(f"... stopped at --max {a.max}")
            break
    if n == 0:
        print("no matches")
    return 0


def cmd_show(a):
    need_vanilla()
    p = VANILLA / a.what
    if not p.is_file():
        hits = [f for f in VANILLA.rglob(a.what if a.what.endswith(".json") else a.what + ".json") if f.is_file()]
        if len(hits) != 1:
            print("\n".join(h.relative_to(VANILLA).as_posix() for h in hits[:30]) or "not found")
            return 1
        p = hits[0]
    print(f"# {p.relative_to(VANILLA).as_posix()}")
    txt = p.read_text(encoding="utf-8-sig", errors="replace")
    if p.suffix != ".json" or a.raw:
        print(txt); return 0
    doc = json.loads(txt)
    if not a.brief:
        print(json.dumps(doc, indent=1, ensure_ascii=False)); return 0
    asset = doc.get("asset", {})
    par = asset.get("Parent")
    print(f"Name: {asset.get('Name')}   Parent: {par.get('$content') if isinstance(par, dict) else par}")
    comps = asset.get("_components", [])
    if isinstance(comps, dict):
        comps = comps.get("$content", [])
    for c in comps if isinstance(comps, list) else []:
        if isinstance(c, dict):
            vals = {k: v for k, v in c.items() if k != "$t"}
            s = json.dumps(vals, ensure_ascii=False)
            print(f"  <{c.get('$t')}> {s[:150]}{'…' if len(s) > 150 else ''}")
    return 0


def cmd_vanilla(a):
    z = core_dir() / "moddable_content.zip"
    if VANILLA.exists() and not a.force:
        print(f"reference/vanilla exists ({vanilla_version()}); use --force to re-extract")
        return 0
    if VANILLA.exists():
        shutil.rmtree(VANILLA)
    with zipfile.ZipFile(z) as zf:
        zf.extractall(VANILLA)
        n = len(zf.namelist())
    (VANILLA / ".version").write_text(game_version())
    print(f"extracted {n} files from {z} (game {game_version()}); asset index: {build_asset_index()} bundled assets")
    return 0


# ---------------------------------------------------------------- logs
LOG_RX = re.compile(r"\[(ERROR|WARN|FATAL)\]|\[Mod\]|\[JsonPatch\]|exception|fsResult|ContentRuntimeException|"
                    r"produced the following errors|harmony|could not|failed to|not found", re.I)


def log_candidates():
    prof = profile_dir()
    ll = HOME / "AppData" / "LocalLow" / "Goldhawk Interactive" / "Xenonauts 2"
    c = [prof / "Logs" / "output.log", ll / "Logs" / "output.log", ll / "Player.log"]
    return [p for p in c if p.exists()]


def cmd_log(a):
    logs = sorted(log_candidates(), key=lambda p: p.stat().st_mtime, reverse=True)
    if not logs:
        print("no logs found"); return 1
    for lp in (logs if a.all else logs[:2]):
        lines = lp.read_text(encoding="utf-8", errors="replace").splitlines()
        # restrict to the last game session: last line mentioning game start
        start = 0
        for i in range(len(lines) - 1, -1, -1):
            if "Profile & Save path selected" in lines[i] or "Initialize engine version" in lines[i]:
                start = i; break
        hits = []
        for i in range(start, len(lines)):
            if LOG_RX.search(lines[i]):
                nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
                hits.append(f"{i + 1}: {lines[i].strip()[:220]}" + (f"\n      {nxt[:220]}" if nxt and not LOG_RX.search(nxt) else ""))
        uniq = list(dict.fromkeys(hits))
        print(f"== {lp}  (modified {__import__('datetime').datetime.fromtimestamp(lp.stat().st_mtime):%Y-%m-%d %H:%M}, "
              f"{len(uniq)} relevant lines since session start)")
        for h in uniq[-a.max:]:
            print(h)
    return 0


def cmd_logging(a):
    cfg = game_dir() / "Assets" / "Configuration" / "log4net.xml"
    txt = cfg.read_text(encoding="utf-8-sig")
    bak = cfg.with_suffix(".xml.orig")
    if not bak.exists():
        shutil.copy2(cfg, bak)
    new, n = re.subn(r'(<root>\s*<level value=")[A-Z]+(")', rf"\g<1>{a.level.upper()}\g<2>", txt, count=1)
    if not n:
        sys.exit("could not find <root><level value=…> in log4net.xml")
    # Each appender has its own <threshold> (vanilla: ERROR), which filters again after the root level.
    # Lower it for the file log and Unity's Player.log only. The AnalyticsLogAppender stays at ERROR on
    # purpose, so our debug warnings are never sent to the developer's analytics.
    lvl = a.level.upper()
    for app in ("RollingFileAppender", "UnityLogAppender"):
        thr = "ERROR" if lvl in ("ERROR", "FATAL", "OFF") else lvl
        new, k = re.subn(rf'(<appender name="{app}"[^>]*>\s*<threshold value=")[A-Z]+(")', rf"\g<1>{thr}\g<2>", new, count=1)
        if not k:
            print(f"  ! no <threshold> found for {app} — left as is")
    cfg.write_text(new, encoding="utf-8")
    print(f"log level → {lvl} (root + file/Unity appender thresholds; analytics stays ERROR) in {cfg} "
          f"(original kept at {bak.name}; Steam 'verify files' restores it)")
    return 0


def cmd_paths(a):
    prof = profile_dir()
    print(f"workspace      {ROOT}")
    print(f"game install   {game_dir()}  (version {game_version()})")
    print(f"core pack      {core_dir()}")
    print(f"profile        {prof}")
    print(f"game Mods      {prof / 'Mods'}")
    print(f"contentpacks   {contentpacks_path()}  → {json.dumps(contentpacks())}")
    print(f"mods.json      {prof / 'Settings' / 'mods.json'}  (legacy, migrated once)  → {json.dumps(mods_json())}")
    print(f"logs           {', '.join(str(p) for p in log_candidates()) or 'none'}")
    print(f"vanilla ref    {VANILLA}  (version {vanilla_version()})")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("paths").set_defaults(fn=cmd_paths)
    sp.add_parser("status").set_defaults(fn=cmd_status)
    p = sp.add_parser("new"); p.add_argument("name"); p.add_argument("--title"); p.add_argument("--desc"); p.set_defaults(fn=cmd_new)
    p = sp.add_parser("validate"); p.add_argument("name", nargs="?"); p.add_argument("--all", action="store_true")
    p.add_argument("--quiet", action="store_true"); p.set_defaults(fn=cmd_validate)
    p = sp.add_parser("deploy"); p.add_argument("name", nargs="?"); p.add_argument("--all", action="store_true")
    p.add_argument("--allow-removal", action="store_true", help="deploy even if shipped templates disappeared (breaks saves that use them)")
    p.set_defaults(fn=cmd_deploy)
    p = sp.add_parser("undeploy"); p.add_argument("name"); p.set_defaults(fn=cmd_undeploy)
    for c in ("enable", "disable"):
        p = sp.add_parser(c); p.add_argument("names", nargs="+"); p.set_defaults(fn=cmd_enable)
    p = sp.add_parser("find"); p.add_argument("regex"); p.add_argument("--in", dest="within")
    p.add_argument("--files", action="store_true"); p.add_argument("--max", type=int, default=40); p.set_defaults(fn=cmd_find)
    p = sp.add_parser("show"); p.add_argument("what"); p.add_argument("--brief", action="store_true")
    p.add_argument("--raw", action="store_true"); p.set_defaults(fn=cmd_show)
    p = sp.add_parser("asset"); p.add_argument("regex"); p.add_argument("--max", type=int, default=40)
    p.set_defaults(fn=cmd_asset)
    p = sp.add_parser("log"); p.add_argument("--all", action="store_true"); p.add_argument("--max", type=int, default=60); p.set_defaults(fn=cmd_log)
    p = sp.add_parser("vanilla"); p.add_argument("--force", action="store_true"); p.set_defaults(fn=cmd_vanilla)
    p = sp.add_parser("logging"); p.add_argument("level", choices=["error", "warn", "info", "debug"]); p.set_defaults(fn=cmd_logging)
    a = ap.parse_args()
    if a.cmd == "deploy" and not (a.all or a.name):
        ap.error("deploy needs <name> or --all")
    sys.exit(a.fn(a) or 0)


if __name__ == "__main__":
    main()
