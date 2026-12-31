"""Put a frozen copy into the game as THE mod: an update of XO Overhaul. Without --go it only prints what it would do.

  python tools/xo_release.py _xo_slice16a --version 2.6.0        the plan, nothing is written
  python tools/xo_release.py _xo_slice16a --version 2.6.0 --go   do it; any fault on the way brings everything back by itself
  python tools/xo_release.py --undo                bring back the state before --go (also after a crash half way)

Only on the user's word (docs/design/slice-9-spec.md, amendment 1 and section H). Never touches Settings/, saves or mods that are not ours.
How it stays reversible: nothing old is deleted. Folders are renamed into mods/_xo_undo, and each step is written to journal.json there before
it happens; --undo and a fault run that list backwards. An update puts the undo folder of the release before it aside as _xo_undo_<version>;
its own --undo brings that folder back too, so a second --undo goes one release further. X2_PROFILE and X2_GAME work as in x2.py, the workspace is the one this file lies in.
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

import x2
import xo_workshop
from xo_freeze import checks

TITLE, LIVE = "XO Overhaul", "xo_overhaul"
OUT = ("xo_autotest",)  # leaves the game
MODS, GAME_MODS = x2.MODS, x2.profile_dir() / "Mods"
UNDO = MODS / "_xo_undo"
JOURNAL = UNDO / "journal.json"
LEFTOVER = re.compile(r"(^|/)(src|obj|bin|__pycache__)/|(^|[/_.^-])test|\.(bak|orig|tmp|log|out|cs|csproj|stackdump)$", re.I)
WORKSHOP = {"3698390282": "Stronger Soldier: OFF, its bonuses count twice", "3710938180": "Absolute Shots: OFF, old weapon abilities against our fire modes",
            "3701142758": "Impactful Medals: OFF, both add their bonus", "3731134005": "Aircraft Hardpoint: OFF, our planes inherit its power and slots",
            "3700922198": "Weapons, Aliens & Tech: OFF, a second set of weapons outside our balance", "3717526026": "Combat Droids: OFF, a second line of droids",
            "3699978983": "Better Loot: OFF, never compared", "3796497576": "Ballistics Overhaul: no clash, but our hit and balance tables no longer hold"}


class Fault(Exception):
    pass


# ---------------------------------------------------------------- small helpers
def game_running():
    try:
        r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Xenonauts2.exe"], capture_output=True, text=True, errors="replace", timeout=90, check=True)
    except (OSError, subprocess.SubprocessError) as e:
        raise Fault(f"cannot tell whether the game is running: {e}")
    return "xenonauts2.exe" in r.stdout.lower()


def game_closed():
    if game_running():
        raise Fault("Xenonauts 2 is running (a test run counts too): close it first")


def tree(folder, skip=(".deploy.json",)):
    """One hash over all names and contents of a folder."""
    return x2.tree_hash([f for f in sorted(folder.rglob("*")) if f.is_file() and f.name not in skip], folder)


def files_of(folder, files):
    return {f.relative_to(folder).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest() for f in files}


def same_manifest(a, b):
    """The game writes the manifest anew when Steam makes the page: other layout, empty fields, and the page's number."""
    a, b = ({k: v for k, v in x2.manifest_of(m).items() if v and k not in ("Source", "WorkshopID", "Visibility")} for m in (a, b))
    return a == b


def aside(version):
    return MODS / f"_xo_undo_{version}"


def insist(what, *args):
    """Windows holds a fresh folder for a moment now and then (virus scanner, indexer)."""
    for wait in (0.3, 1, 2, None):
        try:
            return what(*args)
        except PermissionError:
            if wait is None:
                raise
            time.sleep(wait)


def filled(path):
    """There, and not only the empty folders that another program would not let go of."""
    return path.is_file() or path.is_dir() and any(f.is_file() for f in path.rglob("*"))


def shift(a, b):
    """Renames a to b. An editor or Explorer that watches one folder inside blocks the rename of the whole: then its parts move one by one,
    and at most empty folders stay behind. Never overwrites a file."""
    if not filled(b):
        clear(b)
        if not b.exists():
            try:
                return insist(os.rename, a, b)
            except PermissionError:
                if not a.is_dir():
                    raise
    if not (a.is_dir() and b.is_dir() or not b.exists()):
        raise Fault(f"{b} is in the way")
    both = [f for f in a.rglob("*") if f.is_file() and (b / f.relative_to(a)).exists()] if b.exists() else []
    if both:
        raise Fault(f"{a} and {b} both hold {both[0].relative_to(a)}, nothing overwritten: look at them, then --undo again")
    b.mkdir(exist_ok=True)
    for part in sorted(a.iterdir()):
        shift(part, b / part.name)
    clear(a)


def clear(folder):
    """Takes empty folders away as far as Windows lets go of them."""
    if folder.is_dir():
        for d in sorted((d for d in folder.rglob("*") if d.is_dir()), reverse=True):
            try_rmdir(d)
        try_rmdir(folder)


def try_rmdir(d):
    try:
        d.rmdir()
    except OSError:
        pass


def erase(folder):
    for f in [f for f in folder.rglob("*") if not f.is_dir()]:
        insist(os.remove, f)
    clear(folder)


def write(path, data):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    insist(os.replace, tmp, path)


# ---------------------------------------------------------------- the journal: every change goes through these three
def note(j, *step):
    j["steps"].append([str(s) for s in step])
    save(j)


def save(j):
    write(JOURNAL, json.dumps(j, indent=1).encode())


def move(j, a, b):
    if filled(b):
        raise Fault(f"{b} is in the way")
    b.parent.mkdir(parents=True, exist_ok=True)
    note(j, "move", a, b)
    shift(a, b)


def make(j, folder, how):
    if filled(folder):
        raise Fault(f"{folder} is in the way")
    note(j, "make", folder)
    how()


def text(j, path, old, new):
    s = path.read_bytes().decode("utf-8")
    if s.count(old) != 1:
        raise Fault(f"{path}: '{old}' not found exactly once")
    note(j, "text", path, old, new)
    write(path, s.replace(old, new).encode("utf-8"))


def back():
    """Runs the journal backwards. May be repeated: a step that never happened or is already undone is passed over."""
    j = json.loads(JOURNAL.read_text(encoding="utf-8"))
    while j["steps"]:
        kind, a, *more = j["steps"][-1]
        a = Path(a)
        if kind == "move" and filled(Path(more[0])):
            shift(Path(more[0]), a)
        elif kind == "make" and filled(a):
            if j["made"].get(str(a), tree(a)) != tree(a):  # changed after the release, e.g. a switch in modules.json
                kept = MODS / f"_xo_changed_{time.strftime('%Y%m%d_%H%M%S')}_{'source' if a.parent == MODS else 'game'}"
                shift(a, kept)
                print(f"  {a} was changed after the release: kept as {kept}")
            else:
                erase(a)
        elif kind == "text":
            s = a.read_bytes().decode("utf-8")
            if s.count(more[1]) == 1:
                write(a, s.replace(more[1], more[0]).encode("utf-8"))
            elif s.count(more[0]) != 1:
                print(f"  LOOK: {a} was edited by hand, put '{more[0]}' back yourself")
        j["steps"].pop()
        save(j)
    wrong = [p for p, h in j["before"].items() if not Path(p).exists() or tree(Path(p), ()) != h]
    rest = [p for p in UNDO.rglob("*") if p.is_file() and p != JOURNAL]
    if wrong or rest:
        raise Fault("not as before: " + ", ".join(map(str, wrong + rest)))
    erase(UNDO)
    if j.get("earlier") and filled(Path(j["earlier"])):  # an older way back that was thrown away is no fault
        shift(Path(j["earlier"]), UNDO)
    print(f"  back: {len(j['before'])} folders have the same hash as before")


# ---------------------------------------------------------------- the release
def number(v):
    if not re.fullmatch(r"\d+\.\d+\.\d+", v or ""):
        raise Fault(f"'{v}' is no version like 2.1.0")
    return tuple(map(int, v.split(".")))


def plan(name, version):
    """Looks at everything first, writes nothing. Returns the steps [(what it does, function(journal))]."""
    src, live, game = MODS / name, MODS / LIVE, GAME_MODS / LIVE
    if not re.fullmatch(r"_xo_slice\w+", name) or not (src / "manifest.json").exists():
        raise Fault(f"mods/{name} is no frozen copy")
    number(version)
    update = filled(UNDO)
    if not (live / "manifest.json").exists():
        raise Fault(f"missing: {live}")
    if not (game / "manifest.json").exists():  # e.g. the old folder under Documents, which the game no longer reads
        raise Fault(f"{LIVE} is not installed in {GAME_MODS}: this is not the folder the game reads")
    now = x2.manifest_of(live).get("Version")
    if number(version) <= number(now):
        raise Fault(f"{now} is in place: an update needs a higher number, --version x.y.z")
    if update:
        if not JOURNAL.exists() or not json.loads(JOURNAL.read_text(encoding="utf-8")).get("made"):
            raise Fault("the last release stopped half way (mods/_xo_undo): --undo first")
        if filled(aside(now)):
            raise Fault(f"{aside(now)} is in the way")
        have, want = files_of(game, [f for f in game.rglob("*") if f.is_file()]), files_of(live, x2.deploy_files(live))
        if same_manifest(live, game):
            have["manifest.json"] = want["manifest.json"]
        if have != want:
            raise Fault(f"mods/{LIVE} and the installed copy differ: look at them first")
    page = x2.manifest_of(game).get("WorkshopID")
    if page and page != x2.manifest_of(src).get("WorkshopID"):
        raise Fault(f"the installed mod belongs to Workshop page {page}, {name} does not: put the number into tools/xo_workshop.py")
    if x2.manifest_of(src).get("WorkshopID") and xo_workshop.faults(src):
        raise Fault("Workshop: " + "; ".join(xo_workshop.faults(src)))
    files = [f.relative_to(src).as_posix() for f in x2.deploy_files(src)]
    odd = [f for f in files if LEFTOVER.search(f) or f.endswith(".dll") and f != "assembly/common/XoOverhaul.dll"]
    if odd:
        raise Fault(f"test leftovers in mods/{name}: {', '.join(odd[:5])}")
    gone = x2.removed_templates(game, src)
    if gone:
        raise Fault(f"{len(gone)} templates of the installed version are missing in {name}, old saves would break: {', '.join(gone[:3])}")
    leave = [m for m in (*OUT, LIVE) if (GAME_MODS / m).exists()]
    for m in leave:
        if x2.manifest_of(GAME_MODS / m).get("UID") != x2.manifest_of(MODS / m).get("UID"):
            raise Fault(f"{GAME_MODS / m} is not our {m} (other UID)")
    uid = x2.manifest_of(live)["UID"]

    def keep(j):
        move(j, live, UNDO / "source" / LIVE)

    def copy(j):
        make(j, live, lambda: shutil.copytree(src, live, dirs_exist_ok=True, ignore=lambda d, n: [f for f in n if f in ("__pycache__", ".deploy.json") or f in ("obj", "bin") and Path(d).name == "src"]))
        man = (live / "manifest.json").read_bytes().decode("utf-8")
        for key, value in (("Name", TITLE), ("UID", uid), ("Version", version)):
            man, n = re.subn(rf'("{key}": ")[^"]*"', lambda m: f'{m[1]}{value}"', man)
            if n != 1:
                raise Fault(f"manifest.json: {key} found {n} times")
        (live / "manifest.json").write_bytes(man.encode("utf-8"))

    def check(j):
        bad = checks(LIVE)
        if bad:
            raise Fault(f"{bad} of the offline checks failed")

    def takeout(j):
        game_closed()
        for m in leave:
            move(j, GAME_MODS / m, UNDO / "game" / m)
            if m != LIVE and (MODS / m / ".deploy.json").exists():
                move(j, MODS / m / ".deploy.json", UNDO / "stamps" / f"{m}.json")

    def deploy(j):
        def run():
            r = subprocess.run([sys.executable, str(x2.ROOT / "tools/x2.py"), "deploy", LIVE], cwd=x2.ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode or not game.exists():
                raise Fault("x2.py deploy: " + (r.stdout + r.stderr).strip()[-400:])
        make(j, game, run)

    def compare(j):
        want, have = files_of(live, x2.deploy_files(live)), files_of(game, [f for f in game.rglob("*") if f.is_file()])
        wrong = sorted(f for f in want.keys() | have.keys() if want.get(f) != have.get(f))
        if wrong or any(LEFTOVER.search(f) for f in have):
            raise Fault(f"{len(wrong)} files in the game differ from the source: {', '.join(wrong[:3])}")
        print(f"  {len(have)} files in the game, all with the hash of the source")

    old = f"mods/{LIVE} ({now})"
    return [(f"put {old} aside, --undo brings it back", keep),
            (f"copy mods/{name} ({x2.manifest_of(src).get('Version')}) to mods/{LIVE}: '{TITLE}' {version}, UID {uid}", copy),
            (f"validate and the other offline checks on mods/{LIVE}", check),
            (f"take out of the game's Mods folder: {', '.join(leave)}", takeout),
            (f"deploy mods/{LIVE}: {len(files)} files", deploy),
            ("compare every file in the game with the source by hash", compare)], [live, *(GAME_MODS / m for m in leave)]


def clicks():
    """What the user has to do in the Mods menu, and Workshop mods that do not go with ours. Only reads."""
    ours, packs = x2.manifest_of(MODS / LIVE).get("UID", "").lower(), {}
    for p in x2.contentpacks().get("Packs", []):
        packs[str(p.get("UID", "")).lower()] = p
    print("\nMods menu (Settings/contentpacks.json is only read; the user clicks):")
    print(f"  {TITLE}: " + ("is ticked already, stays ticked" if packs.get(ours, {}).get("Enabled") else "TICK it"))
    for m in sorted(p for p in GAME_MODS.iterdir() if p.is_dir() and p.name not in (*OUT, LIVE)):
        a = x2.manifest_of(m)
        print(f"  {a.get('Name', m.name)} ({m.name}): " + ("UNTICK it" if packs.get(a.get("UID", "").lower(), {}).get("Enabled") else "is not ticked, leave it"))
    shop = x2.game_dir().parents[1] / "workshop/content/538030"
    subscribed = sorted(p.name for p in shop.iterdir() if p.is_dir()) if shop.is_dir() else []
    print("Workshop mods subscribed: " + ("\n  ".join(["", *(f"{i} {WORKSHOP.get(i, 'unknown')}" for i in subscribed)]) or "none, so no clash"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("copy", nargs="?", help="frozen copy under mods/")
    ap.add_argument("--version", help="number of the release, higher than the installed one")
    ap.add_argument("--go", action="store_true")
    ap.add_argument("--undo", action="store_true")
    a = ap.parse_args()
    if a.undo == bool(a.copy) or a.undo and a.go or a.copy and not a.version:
        ap.error("name a frozen copy and its --version, or --undo alone")
    print(f"workspace  {x2.ROOT}\ngame Mods  {GAME_MODS}")
    if a.undo:
        if not JOURNAL.exists():
            raise Fault("nothing to undo (no mods/_xo_undo/journal.json)")
        game_closed()
        back()
        print("UNDONE: everything is as it was before the release")
        return
    steps, touched = plan(a.copy, a.version)
    if not a.go:
        print("\n".join(f"  {i}. {what}" for i, (what, _) in enumerate(steps, 1)) + ("\n  NOTE: the game is running, --go would refuse" if game_running() else ""))
        clicks()
        print("\nPLAN ONLY, nothing was written. --go does it.")
        return
    game_closed()
    before = {str(p): tree(p, ()) for p in touched}
    earlier = aside(x2.manifest_of(MODS / LIVE).get("Version")) if filled(UNDO) else None
    if earlier:
        try:
            shift(UNDO, earlier)
        except BaseException:
            shift(earlier, UNDO)
            raise
    UNDO.mkdir(exist_ok=True)
    j = {"copy": a.copy, "earlier": earlier and str(earlier), "steps": [], "made": {}, "before": before}
    save(j)
    try:
        for i, (what, do) in enumerate(steps, 1):
            print(f"{i}. {what}", flush=True)
            do(j)
        j["made"] = {s[1]: tree(Path(s[1])) for s in j["steps"] if s[0] == "make"}
        save(j)
    except BaseException as e:  # Ctrl+C too
        print(f"FAULT: {type(e).__name__}: {e}\nrolling back", flush=True)
        back()
        raise Fault("nothing was released, everything is as before")
    subprocess.run([sys.executable, str(x2.ROOT / "tools/xo_ids.py"), "--record", LIVE], cwd=x2.ROOT)  # saves may name these ids from now on
    clicks()
    print(f"\nRELEASED {TITLE} {a.version}. Back again: python tools/xo_release.py --undo")


if __name__ == "__main__":
    try:
        main()
    except Fault as e:
        sys.exit(f"STOPPED: {e}")
