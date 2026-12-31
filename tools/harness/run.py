#!/usr/bin/env python3
"""Unattended Xenonauts 2 test run in an ISOLATED profile (never the user's saves/settings).

  python tools/harness/run.py --mod _xo_next --script smoke.txt [--mod xo_devtools] [--script "tac_*.txt"] [--profile me] [--dry]

Copies ONLY the mods named with --mod (plus xo_autotest, which runs the scripts) into tools/harness/xo_<profile>, starts the game windowed
with -gameSaveFolder pointing there and runs ALL scripts in that one game start. A script that crashes or hangs the game is named, and the
game is started again for the scripts that are left. Prints the [xo] lines, exceptions and a table; JSON in tools/harness/results/.
One game at a time, shared with the sister project xenonauts-scp: both runners queue in the same lock folder (env XO_LOCKS). A game somebody
else started (the user playing) is waited for, never killed. Queue + run can take hours, so start it as a background command.
--dry prepares the profile and prints what would be started: no queue, no game, no registry.
Every run, dry or not, first checks that each step, command and check of the scripts exists in the DLLs of the mods it uses (no such name = no start).
Exit code: 0 = every script passed, 1 = failures or a crash, 2 = hang/timeout. Display PlayerPrefs are restored afterwards,
also when this runner is stopped (a helper process waits for its end and closes its game); --restore does only that.
"""
import argparse, ctypes, fnmatch, glob, json, os, re, shutil, subprocess, sys, time
import msvcrt, winreg
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
GAME = Path(os.environ.get("X2_GAME", "C:/Steam/steamapps/common/Xenonauts2"))
REG = r"HKCU\Software\Goldhawk Interactive\Xenonauts 2"
sys.path.insert(0, str(ROOT / "tools"))
import x2  # noqa: E402  the same "workspace only" lists as deploy
import xo_hookcheck  # noqa: E402
SKIP = x2.WORKSPACE_ONLY | x2.WORKSPACE_ONLY_DIRS | {"AGENTS.md"}
LOCKS = Path(os.environ.get("XO_LOCKS", "C:/workspace/xenonauts-scp/tools/harness/locks"))  # shared with that project: only lock files go in there
RUNNER = "xo_autotest"
BACKUP = HERE / "backup" / "playerprefs.reg"  # the user's display settings, taken before any test run
DIRTY = HERE / "display_dirty.json"  # exists while the registry may hold test values
NOISE = re.compile("SyntheticException|static ContentManager reference has not been set")  # same list as Watch.Noise in the mod
LONG_BATCH = 45 * 60  # agreed with the other project: longer batches are split


# The game is built single-instance: a second Xenonauts2.exe only shows "Another instance is already running" and hangs
# (seen 2026-12-22, whatever -gameSaveFolder says). So one slot, shared by all agents and shells.
SLOTS = 1


def other_game():
    """A Xenonauts2.exe we did not start (the user playing, or an orphan). Never killed, only waited for."""
    pids, n = (ctypes.c_ulong * 8192)(), ctypes.c_ulong()  # not tasklist: it can hang for minutes on a loaded machine
    ctypes.windll.psapi.EnumProcesses(pids, ctypes.sizeof(pids), ctypes.byref(n))
    return any(pid and game_alive(pid) for pid in pids[:n.value // 4])


def game_alive(pid):
    """Is this pid a running Xenonauts2.exe? (never os.kill(pid, 0): on Windows that kills)"""
    k = ctypes.windll.kernel32
    k.OpenProcess.restype = ctypes.c_void_p
    h = ctypes.c_void_p(k.OpenProcess(0x1000, False, int(pid)))
    if not h:
        return False
    try:
        code, buf, n = ctypes.c_ulong(), ctypes.create_unicode_buffer(1024), ctypes.c_ulong(1024)
        k.GetExitCodeProcess(h, ctypes.byref(code))
        k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n))
        return code.value == 259 and buf.value.lower().endswith("xenonauts2.exe")
    finally:
        k.CloseHandle(h)


class Lock:
    """One file in LOCKS, same format as the runner of xenonauts-scp. The OS lock dies with the runner, so there are no stale locks to clean;
    the file also holds the game's pid, so a game that outlived a killed runner still counts as busy."""

    def __init__(self, name):
        LOCKS.mkdir(parents=True, exist_ok=True)
        self.path, self.f = LOCKS / name, None

    def take(self):
        f = open(self.path, "a+b")
        try:
            f.seek(4096)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            f.close()
            return False
        f.seek(0)
        pid = f.read(64).strip()
        if pid.isdigit() and game_alive(pid):
            self._unlock(f)
            return False
        self.f = f
        self.note("")
        return True

    def note(self, pid):
        self.f.seek(0)
        self.f.truncate()
        self.f.write(str(pid).encode())
        self.f.flush()

    @staticmethod
    def _unlock(f):
        f.seek(4096)
        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        f.close()

    def free(self):
        if self.f:
            self.note("")
            self._unlock(self.f)
            self.f = None


def wait_for(names, what, turn=lambda: True):
    t0, said = time.time(), 0
    while True:
        for n in names if turn() else ():
            lk = Lock(n)
            if lk.take():
                if said:
                    print(f"== waited {time.time()-t0:.0f}s for {what}", flush=True)
                return lk
        if time.time() - said > 60:
            print(f"== waiting for {what} ...", flush=True)
            said = time.time()
        time.sleep(2)


def quiet(minutes=0.0):
    """Hours in which the other project has the game in a row: runs/quiet.txt, one line "2026-12-23 21:00 2026-12-23 23:45" each. Is a run of so many minutes in the way? Read anew
    every time, so deleting the line opens a gap at once. A broken line counts as quiet: rather wait than take somebody's hours."""
    f = HERE / "runs" / "quiet.txt"
    now = time.time()
    for line in f.read_text(encoding="utf-8-sig").splitlines() if f.exists() else ():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        try:
            d = line.split()
            begin, end = (time.mktime(time.strptime(" ".join(x), "%Y-%m-%d %H:%M")) for x in (d[:2], d[2:4]))
        except (ValueError, IndexError):
            return line
        if now < end and now + 60 * minutes > begin:
            return line
    return None


QUIET_EXIT = 75  # nothing was started because of the quiet hours; runs/pop.py puts the line back into the queue


SIZE = (1600, 900)  # --size


def prepare(profile: Path, mods, keep_saves, dll=None, on=""):
    (profile / "Settings").mkdir(parents=True, exist_ok=True)
    md = profile / "Mods"
    shutil.rmtree(md, ignore_errors=True)
    md.mkdir(parents=True)
    if not keep_saves:
        shutil.rmtree(profile / "Saves", ignore_errors=True)
    packs = []
    for m in mods:
        src = ROOT / "mods" / m
        dst = md / m
        shutil.copytree(src, dst, ignore=lambda d, names: [n for n in names if Path(d) == src and n in SKIP])
        if dll and (src / "src").is_dir() and any((src / "src").glob("*.csproj")) and list((src / "src").glob("*.csproj"))[0].stem == dll.stem:
            out = dst / "assembly" / "common"
            shutil.rmtree(out, ignore_errors=True)
            out.mkdir(parents=True)
            for f in (dll, dll.with_suffix(".pdb")):
                if f.exists():
                    shutil.copy2(f, out / f.name)
        switches = dst / "assembly" / "common" / "modules.json"
        if on and switches.exists():  # only in this run's copy
            d = json.loads(switches.read_text(encoding="utf-8-sig"))
            for k in on.split(","):
                if k not in d:
                    sys.exit(f"--on: {m} has no switch {k}")
                d[k] = True
            switches.write_text(json.dumps(d, indent=1), encoding="utf-8")
            print(f"switches on in the copy of {m}: {on}")
        uid = json.loads((src / "manifest.json").read_text(encoding="utf-8-sig"))["asset"]["UID"]
        packs.append({"UID": uid, "Path": dst.as_posix(), "Enabled": True})
    packs.append({"UID": "7409d306-8813-4ae2-b2e2-8e94d4dc39f1", "Path": "xenonauts", "Enabled": True})
    (profile / "Settings" / "contentpacks.json").write_text(json.dumps({"Packs": packs}), encoding="utf-8")
    for name, patch in (("display.json", {"FullscreenMode": 0,  # game enum: 0 Windowed
                                           "DisplayWidth": SIZE[0], "DisplayHeight": SIZE[1], "Vsync": 0,
                                          "TargetFrameRate": 120, "GraphicsQuality": 1, "MSAA": 0, "ShadowQuality": 0,
                                          # keys missing from the file load as 0, and Gamma 0 paints the whole 3D view black
                                          "Gamma": 1.0, "SSAA": 1.0, "Brightness": 0.0, "Contrast": 0.0, "ContrastRedChannel": 0.5,
                                          "ContrastGreenChannel": 0.5, "ContrastBlueChannel": 0.5}),
                        ("general.json", {"AllowAnalytics": False, "SkipWelcome": True, "PlayedTutorial": True,
                                          "LockMouseToWindow": False, "DeveloperMode": True, "DisableEdgeScrolling": True,
                                          "AutoStartGroundCombat": True, "AutoResolveOverwatch": True,  # else every reaction shot waits for a click
                                          "StartingSoldiers": "",  # missing = null, and the game's own settings screen dies of it (live 2026-12-24)
                                          "LastSeenVersion": "7.29.0"})):
        p = profile / "Settings" / name
        d = json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else {}
        d.update(patch)
        p.write_text(json.dumps(d, indent=1), encoding="utf-8")


def locked(path):
    """Is somebody holding this lock file? Looks only, never writes: the file may belong to the other project."""
    try:
        with open(path, "rb") as f:
            f.seek(4096)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            f.seek(4096)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        return False
    except FileNotFoundError:
        return False
    except OSError:
        return True


class Ticket:
    """First come, first served: a locked file named by arrival time. A ticket whose runner died is unlocked and does not count."""

    def __init__(self):
        self.lock = Lock(f"ticket_{time.time_ns()}.lock")
        self.lock.take()

    def my_turn(self):
        return not any(f < self.lock.path and locked(f) for f in LOCKS.glob("ticket_*.lock"))

    def done(self):
        self.lock.free()
        try:
            self.lock.path.unlink(missing_ok=True)
        except OSError:
            pass


def expand(patterns):
    """--script values: files or globs, relative to the current folder or the repo root. Order kept, duplicates dropped."""
    out = []
    for pat in patterns:
        hits = sorted(glob.glob(pat)) or sorted(glob.glob(str(ROOT / pat))) or sorted(glob.glob(str(HERE / "scripts" / pat)))
        if not hits:
            sys.exit(f"--script: nothing matches {pat}")
        for h in hits:
            h = Path(h).resolve()
            if h not in out:
                out.append(h)
    names = [h.stem for h in out]
    if len(set(names)) != len(names):
        sys.exit("--script: two scripts have the same file name")
    return out


def mod_dlls(m, dll):
    """The DLLs this run would load for mod m (--dll replaces those of the mod it belongs to)."""
    src = ROOT / "mods" / m
    if dll and any(p.stem == dll.stem for p in (src / "src").glob("*.csproj")):
        return [dll]
    return sorted((src / "assembly").rglob("*.dll"))


def unknown_names(scripts, mods, dll):
    """Lines whose step, `cmd` or `assert` name is no text constant in any DLL of the run. Every name is registered as one, so a missing
    constant means a missing command. (The other way round is not proven: it says nothing about arguments.)"""
    own = b"".join(d.read_bytes() for d in mod_dlls(RUNNER, dll))
    every = own + b"".join(d.read_bytes() for m in mods if m != RUNNER for d in mod_dlls(m, dll))

    def has(blob, name):  # .NET keeps texts as length + UTF-16
        return len(name) < 60 and bytes([2 * len(name) + 1]) + name.encode("utf-16-le") in blob
    out = []
    # classes of the overhaul that the test DLL asks for by name (live 2026-12-24 02:04: a wrong namespace came out only in the mission)
    for name in sorted({m[0].decode("utf-16-le") for m in re.finditer(rb"X\0o\0O\0v\0e\0r\0h\0a\0u\0l\0(?:[A-Za-z0-9_.]\0)+", own)}) if any(m.startswith("_xo_") or m == "xo_overhaul" for m in mods) else []:
        space, _, kind = name.rpartition(".")
        if not all(x.encode() + b"\0" in every for x in (space, kind)):  # the end only: the compiler lets a name share the tail of a longer one
            print(f"== WARNING: the test DLL asks for a class {name} that this overhaul does not have: commands that use it will fail", flush=True)  # no refusal, the other commands work
    for f in scripts:
        for i, line in enumerate(f.read_text(encoding="utf-8-sig").splitlines(), 1):
            w = line.split("#")[0].split()
            if not w or w[0] == "quit":
                continue
            if w[0] in ("must", "need"):  # must|need <step>: check the prefix and the step behind it
                pre, w = w[0], w[1:]
                if not has(own, pre):
                    out.append(f"{f.name}:{i}: no step '{pre}' (this xo_autotest DLL is too old)")
                if not w or w[0] in ("must", "need", "section", "quit"):
                    out.append(f"{f.name}:{i}: '{pre}' needs a step behind it")
                    continue
            step = w[0]
            if not has(own, step):
                out.append(f"{f.name}:{i}: no step '{step}'")
            elif step in ("cmd", "assert", "until"):  # until <seconds> <check>
                at = 2 if step == "until" else 1
                name = (w[at] if len(w) > at else "").lstrip("!")
                if not name or not has(every, name) or step != "cmd" and not name.endswith("?"):
                    out.append(f"{f.name}:{i}: no {'command' if step == 'cmd' else 'check'} '{name}'")
    return out


def no_world(scripts):
    """Steps that need a campaign or a mission while the game is still in the main menu: no line "# needs: strategy" and no newgame or load before them (live 2026-12-24 00:27)."""
    out = []
    for f in scripts:
        text = f.read_text(encoding="utf-8-sig")
        if re.search(r"^\s*#\s*needs:\s*strategy\b", text, re.M):
            continue
        for i, line in enumerate(text.splitlines(), 1):
            w = [x for x in line.split("#")[0].split() if x not in ("must", "need")]
            if w and w[0] in ("load", "newgame"):
                break
            if w and w[0] in ("cmd", "mission", "days", "endturn", "win", "save"):
                out.append(f"{f.name}:{i}: '{' '.join(w[:3])}' in the main menu: add the line '# needs: strategy' at the top, or load first")
                break
    return out


def unknown_items(scripts, mods):
    """Lines that name a weapon, magazine or armour that neither a mod of this run nor the base game has: a wrong name in the first script costs the whole batch."""
    files, where = {}, {}
    for root in [ROOT / "reference" / "vanilla", *(ROOT / "mods" / m for m in reversed(mods))]:
        for f in root.glob("**/template/groundcombat/item/**/*.json*"):
            rel = f.as_posix().split("template/groundcombat/", 1)[1].split(".json")[0]
            files.setdefault(rel.split("/")[1], set()).add(rel)
            if f.suffix == ".json":
                where[rel] = f

    def ammo(rel):
        """Magazines a weapon takes, from the first file of its Parent chain that names any."""
        for _ in range(12):
            f = where.get(rel)
            if not f:
                return []
            asset = json.loads(f.read_text(encoding="utf-8-sig"))["asset"]
            for c in asset.get("_components", []):
                if c.get("$t") == "CompatibleAmmo" and c.get("$content"):
                    return c["$content"]
            rel = (asset.get("Parent") or {}).get("$content", "").split("-::-")[-1].split(".json")[0]
        return []

    def known(folder, name):
        return any(x.rsplit("/", 1)[-1].lower() == name.lower() or re.search(name, x + ".json", re.I) for x in files.get(folder, ()))
    out = []
    for f in scripts:
        for i, line in enumerate(f.read_text(encoding="utf-8-sig").splitlines(), 1):
            w = [x for x in line.split("#")[0].split() if x not in ("must", "need")]
            if len(w) < 4 or w[0] != "cmd":
                continue
            ask = [("ammo", x[5:]) for x in w if x.startswith("clip=")]
            if w[1] == "arm":
                ask.append(("weapon", w[3]))
                takes = ammo("item/weapon/" + w[3]) if not any(x.startswith("clip=") for x in w) else []
                if takes:  # no weapon comes loaded (live 2026-12-24 02:01)
                    out.append(f"{f.name}:{i}: arm {w[3]} needs clip=<ammo>, it takes {', '.join(map(str, takes))}")
            elif w[1] == "wear":
                ask.append(("armour", w[3]))
            elif w[1] == "dress" and len(w) > 4:
                ask.append(("armour" if w[3] == "armour" else "weapon", w[4]))
            out += [f"{f.name}:{i}: no {folder} item matches '{name}'" for folder, name in ask if not known(folder, name)]
    return out


def read_log(log):
    return log.read_text(encoding="utf-8", errors="replace").splitlines() if log.exists() else []


def batch_state(lines):
    """(finished {name: result}, running name or None, aborted name or None) from the [xo] BATCH lines."""
    done, running, aborted = {}, None, None
    for l in lines:
        m = re.search(r"\[xo\] BATCH (BEGIN|END|ABORT) name=(\S+)(.*)", l)
        if not m:
            continue
        kind, name, rest = m.groups()
        if kind == "BEGIN":
            running = name
        elif kind == "ABORT":
            running, aborted = None, name
        else:
            f = re.search(r"pass=(\d+) fail=(\d+) warn=(\d+) sec=(\d+) first=(.*)", rest)
            done[name] = {"status": "FAIL" if int(f[2]) else "PASS", "pass": int(f[1]), "fail": int(f[2]), "warn": int(f[3]),
                          "seconds": int(f[4]), "first_failure": f[5].strip()}
            running = None
    return done, running, aborted


def partial(lines, name, status):
    """What a script that took the game down had done until then."""
    start = max((i for i, l in enumerate(lines) if f"[xo] BATCH BEGIN name={name}" in l), default=0)
    own = [l[l.index("[xo]"):].strip() for l in lines[start:] if "[xo]" in l]
    fails = [l for l in own if l.startswith("[xo] TEST FAIL")]
    step = next((l.split("TEST INFO ")[1] for l in reversed(own) if "TEST INFO STEP " in l), "before its first step")
    first = f"game {status} at {step}" + (f"; earlier: {fails[0][15:]}" if fails else "")
    return {"pass": sum(l.startswith("[xo] TEST PASS") for l in own), "fail": len(fails) + 1,
            "warn": sum(l.startswith("[xo] TEST WARN") for l in own), "first_failure": first}


def command(profile, log, extra):
    return [str(GAME / "Xenonauts2.exe"), f"-gameSaveFolder={profile.as_posix()}", "-screen-fullscreen", "0",
            "-screen-width", str(SIZE[0]), "-screen-height", str(SIZE[1]), "-logFile", str(log)] + extra


GATE = False  # --gate: any failure of the first script stops the batch


def broken_setup(lines, first):
    """The first script of a batch failed and one of its harness or mod commands threw: the scripts after it would only fail the same way."""
    done = batch_state(lines)[0].get(first)
    return bool(done and done["fail"]) and (GATE or any(re.search(r"\[xo\] COMMAND '.*' FAIL ", l) for l in lines[:next(i for i, l in enumerate(lines) if f"[xo] BATCH END name={first} " in l)]))


def end_game(p):
    """Our own game only, by its process. A runner that fails must not leave it open: every later run would wait for it."""
    for how in (p.kill, lambda: subprocess.run(["taskkill", "/F", "/PID", str(p.pid)], capture_output=True)):
        if p.poll() is not None:
            return
        try:
            how()
            p.wait(60)
        except (OSError, subprocess.TimeoutExpired):
            pass
    if p.poll() is None:
        print(f"== WARNING: our game {p.pid} does not end", flush=True)


def play(a, profile, scripts, log, env, slot, prof_lock, first=None):
    """One game start. Returns why it ended: exit | FATAL | TIMEOUT | STALL | SETUP (first = script to judge the batch by)."""
    log.unlink(missing_ok=True)
    env = dict(env)
    if scripts:
        env["XO_AUTOTEST"] = ";".join(str(s) for s in scripts)
    cmd = command(profile, log, a.arg)
    time.sleep(6)  # the exe refuses to start (message box, no log) while the game before it is still closing
    p = subprocess.Popen(cmd, cwd=str(GAME), env=env)
    try:
        slot.note(p.pid)
        mark_dirty(p.pid)
        prof_lock.note(p.pid)
        size, last_t, mark, mark_t, off, buf = -1, time.time(), None, time.time(), 0, ""
        status = "exit"
        while p.poll() is None:
            time.sleep(2)
            n = log.stat().st_size if log.exists() else 0
            if n != size and log.exists():  # a slow start has no log yet
                size, last_t = n, time.time()
                with open(log, "rb") as f:
                    f.seek(off)
                    new = f.read()
                off += len(new)
                buf += new.decode("utf-8", "replace")
                marks = re.findall(r"\[xo\] BATCH (?:BEGIN|END) name=\S+", buf)
                if re.search(r"An exception occurred during (Late|Fixed)?Update[\(\[]", buf):  # the game shows its crash dialog and never goes on
                    status = "FATAL"
                buf = buf[-400:]
                if marks and marks[-1] != mark:  # the clock restarts with every script
                    mark, mark_t = marks[-1], time.time()
                    if first and len(scripts) > 1 and any(m.endswith(f" END name={first}") for m in marks) and broken_setup(read_log(log), first):  # the next BEGIN may come in the same read
                        status = "SETUP"
            # the mod ends a script at --timeout itself; this is the backstop (plus getting to the menu and a new campaign)
            if status == "SETUP":
                pass
            elif status == "FATAL":
                time.sleep(3)
            elif time.time() - mark_t > a.timeout + (420 if scripts else 0):
                status = "TIMEOUT"
            elif time.time() - last_t > a.stall:
                status = "STALL"
            elif quiet() and quiet(-5):  # five minutes into the hours of the other project: end our own game
                status = "TIMEOUT"
            if status != "exit":
                end_game(p)
                break
    finally:
        end_game(p)
    slot.note("")
    prof_lock.note("")
    return status


def problems(lines):
    """Exceptions, dropped patches and modules that report a failure: unique lines with their count, own test lines left out."""
    out = {}
    for l in lines:
        l = l.strip()
        if NOISE.search(l) or re.match(r"at |\[xo\] (TEST|BATCH|CHECK|HELP|UNIT|BOARD|MOVE) ", l):
            continue
        if re.search(r"\w*Exception\b(?!Report)|Harmony patch failed|STRICT|FATAL|FAIL|\[JsonPatch\]|Error in patch|\[xo\w*\].*(not found|could not|failed|switched off|is off)", l):
            key = re.sub(r"\d+", "#", l)[:200]
            out.setdefault(key, [l[:300], 0])[1] += 1
    return [{"line": a, "count": n} for a, n in out.values()]


def display_diff():
    """Values of the backup that the registry does not hold: [(name, registry, backup)]."""
    out = []
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG.split("\\", 1)[1]) as k:
        for name, want in re.findall(r'^"(.+)"=dword:([0-9a-f]{8})', BACKUP.read_text(encoding="utf-16"), re.M):
            try:
                have = winreg.QueryValueEx(k, name)[0]
            except FileNotFoundError:
                have = None
            if have != int(want, 16):
                out.append((name, have, int(want, 16)))
    return out


def restore_display():
    """The user's display settings (width, height, window mode, quality). Copied from the other project's backup, which was taken before any
    test run: exporting the registry now could pick up test values."""
    r = subprocess.run(["reg", "import", str(BACKUP)], capture_output=True, text=True)
    bad = display_diff()
    if r.returncode or bad:
        print(f"== WARNING: display settings not restored: {r.stderr.strip()} {bad}", flush=True)
        return False
    DIRTY.unlink(missing_ok=True)
    print("== display settings restored, checked against the backup", flush=True)
    return True


def mark_dirty(game=0):
    """From here on the registry may hold test values. The file goes away with a proven restore, else --guard or the next start does it."""
    tmp = DIRTY.with_suffix(".new")
    tmp.write_text(json.dumps({"runner": os.getpid(), "game": game}))
    os.replace(tmp, DIRTY)


def start_guard():
    """A helper that outlives this runner: if the runner is stopped, `finally` never runs. Started through a process that ends at once, so it is
    no child of ours and a stop of the whole process tree does not take it along."""
    cmd = [sys.executable, str(Path(__file__).resolve()), "--guard", str(os.getpid())]
    code = ("import subprocess,sys\nfor f in (0x01000208, 0x00000208):\n  try:\n    subprocess.Popen(sys.argv[1:], creationflags=f, close_fds=True, "
            "stdin=-3, stdout=-3, stderr=-3); break\n  except OSError: pass")  # detached, own group, first try outside our job too
    subprocess.run([sys.executable, "-c", code, *cmd], cwd=str(HERE), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def guard(runner):
    k = ctypes.windll.kernel32
    k.OpenProcess.restype = ctypes.c_void_p
    h = k.OpenProcess(0x00100000, False, runner)  # SYNCHRONIZE
    if h:
        k.WaitForSingleObject(ctypes.c_void_p(h), 0xFFFFFFFF)
    try:
        d = json.loads(DIRTY.read_text())
    except (OSError, ValueError):
        return  # the runner did it itself
    if d["runner"] != runner:
        return
    if d["game"] and game_alive(d["game"]):  # the game this runner started, never another one
        subprocess.run(["taskkill", "/F", "/PID", str(d["game"])], capture_output=True)
        time.sleep(3)
    ok = restore_display()
    with open(HERE / "guard.log", "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} runner {runner} was stopped, game {d['game']}: display settings {'restored' if ok else 'NOT restored'}\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", action="append", default=[], help="folder under mods/, frozen copies too (_xo_slice16a); repeat for several, first = highest priority")
    ap.add_argument("--script", action="append", default=[], help="script file or quoted glob; repeat it to run several in one game start")
    ap.add_argument("--timeout", type=int, default=900, help="seconds PER SCRIPT")
    ap.add_argument("--minutes", type=float, default=25, help="expected length of the whole run: it does not start when it would reach into the hours of runs/quiet.txt (exit 75, its ticket is given back)")
    ap.add_argument("--stall", type=int, default=150, help="kill if the log is silent this long (s)")
    ap.add_argument("--profile", default="main", help="folder tools/harness/xo_<profile>")
    ap.add_argument("--dll", help="test build to use instead of the assembly/common of the mod whose csproj has the same name")
    ap.add_argument("--on", default="", help="tactics,aispeed,fastturns: switch these modules on in modules.json of this run's copy, as a release would ship them")
    ap.add_argument("--keep-saves", action="store_true")
    ap.add_argument("--before", action="append", default=[], metavar="MOD:SCRIPT", help="first play this script with this mod in the same profile and the same turn (an old campaign for the load test), then the batch with its saves; repeatable")
    ap.add_argument("--gate", action="store_true", help="the first script must pass, else the batch stops there (smoke before a row of missions)")
    ap.add_argument("--go-on", action="store_true", help="go on with the batch even when a command threw in its first script")
    ap.add_argument("--dry", action="store_true", help="prepare the profile, print what would start, stop there")
    ap.add_argument("--lines", type=int, default=120)
    ap.add_argument("--size", default="1600x900", help="window of the game, e.g. 1440x900 for 16:10")
    ap.add_argument("--arg", action="append", default=[])
    ap.add_argument("--restore", action="store_true", help="put the user's display settings back (after a stopped run) and check them; nothing else")
    ap.add_argument("--guard", type=int, help=argparse.SUPPRESS)
    a = ap.parse_args()
    global SIZE
    SIZE = tuple(int(x) for x in a.size.split("x"))
    globals()["GATE"] = a.gate
    if a.guard:
        return guard(a.guard)
    if a.restore:
        if other_game():
            sys.exit("a game is open and would overwrite them when it closes: run this again afterwards")
        sys.exit(0 if restore_display() else 1)
    scripts = expand(a.script)
    if not a.profile.startswith("xo_"):  # profile locks lie in the same folder as those of the other project
        a.profile = "xo_" + a.profile
    if not re.fullmatch(r"xo_[a-z0-9_]+", a.profile):
        sys.exit("--profile: lower case letters, digits and _ only")
    profile = HERE / a.profile
    dll = Path(a.dll).resolve() if a.dll else None
    if dll and not dll.exists():
        sys.exit(f"--dll not found: {dll}")
    mods = list(dict.fromkeys(a.mod))
    if scripts and RUNNER not in mods:
        mods.insert(0, RUNNER)  # first = loaded first, so it also hears what goes wrong while the others load
    uids = {}
    for m in mods:
        mf = ROOT / "mods" / m / "manifest.json"
        if not mf.exists():
            sys.exit(f"--mod: no mods/{m}/manifest.json")
        uid = json.loads(mf.read_text(encoding="utf-8-sig"))["asset"]["UID"]
        if uid in uids:
            sys.exit(f"--mod: {m} and {uids[uid]} have the same UID, the game would load only one of them")
        uids[uid] = m
    if scripts and not list((ROOT / "mods" / RUNNER / "assembly").rglob("*.dll")):
        sys.exit(f"mods/{RUNNER} has no DLL, build it first")
    texts = {f: Path(f).read_bytes() for f in scripts}
    missing = no_world(scripts[:1]) + unknown_names(scripts, mods, dll) + unknown_items(scripts, mods)  # a later script of a batch may go on in the world of the one before
    if missing:
        print("\n".join(missing[:40]) + (f"\n... and {len(missing)-40} more" if len(missing) > 40 else ""))
        sys.exit(f"{len(missing)} line(s) use a name that {', '.join(mods)} do not offer: wrong --mod, an old DLL, or a typing mistake")
    before = []  # (mods, script) of game starts that only leave their saves behind
    for x in a.before:
        m, _, name = x.partition(":")
        if not (ROOT / "mods" / m / "manifest.json").exists():
            sys.exit(f"--before: no mods/{m}/manifest.json")
        f = expand([name])[0]
        gone = no_world([f]) + unknown_names([f], [RUNNER, m], dll) + unknown_items([f], [RUNNER, m])
        if gone:
            sys.exit("--before " + x + "\n" + "\n".join(gone[:40]))
        texts[f] = Path(f).read_bytes()
        before.append(([RUNNER, m], f))
    if before and not scripts:
        sys.exit("--before needs a --script that uses the saves")
    old = [ms[1] for ms, _ in before]
    bad = [m for m in dict.fromkeys(mods + old) if mod_dlls(m, dll) and not xo_hookcheck.check(ROOT / "mods" / m, mod_dlls(m, dll))]
    if bad:
        sys.exit(f"hooks of {', '.join(bad)} do not fit the game, nothing started (python tools/xo_hookcheck.py <mod> -v)")
    worst = (len(scripts) + len(before)) * a.timeout
    if worst > LONG_BATCH:
        print(f"== WARNING: {len(scripts)} script(s) x {a.timeout}s = up to {worst//60} min. The other project waits meanwhile: keep a batch under "
              f"{LONG_BATCH//60} min (split it, or a smaller --timeout)", flush=True)

    shots = HERE / "shots" / a.profile
    home = profile / "_home"  # log4net writes output.log below %USERPROFILE%: keep it out of the user's own log folder
    env = dict(os.environ, SteamAppId="538030", SteamGameId="538030", XO_SHOTS=str(shots), XO_TIMEOUT=str(a.timeout), USERPROFILE=str(home))
    env.pop("XO_AUTOTEST", None)
    # profile first, then a slot: a run waiting for its profile must not block a slot
    prof_lock = wait_for([f"profile_{a.profile}.lock"], f"profile '{a.profile}'")
    # the game reads each script only when its turn comes: it gets the text that was checked above, not what somebody has written since
    frozen = profile / "_scripts"
    frozen.mkdir(parents=True, exist_ok=True)
    for f, text in texts.items():
        (frozen / f.name).write_bytes(text)
    scripts = [frozen / f.name for f in scripts]
    before = [(ms, frozen / f.name) for ms, f in before]
    if a.dry:
        try:
            for ms, f in before:
                print(f"before   {f.name} with {ms[1]}")
            prepare(profile, mods, a.keep_saves, dll, a.on)
        finally:
            prof_lock.free()
        queue = [f.name for f in sorted(LOCKS.glob("ticket_*.lock")) if locked(f)]
        print(f"== DRY RUN, nothing started\nprofile  {profile}\npacks    {(profile / 'Settings' / 'contentpacks.json').read_text()}\n"
              f"files    " + ", ".join(f"{m}: {sum(f.is_file() for f in (profile / 'Mods' / m).rglob('*'))}" for m in mods) +
              f"\ncommand  {' '.join(command(profile, HERE / f'player_{a.profile}.log', a.arg))}\nenv      "
              + " ".join(f"{k}={env[k]}" for k in ("XO_SHOTS", "XO_TIMEOUT", "USERPROFILE")) + f" XO_AUTOTEST={';'.join(map(str, scripts))}\n"
              f"locks    {LOCKS}: slot {'busy' if locked(LOCKS / 'slot_0.lock') else 'free'}, {len(queue)} waiting, game open: {other_game()}")
        return
    pause = HERE / "PAUSED"  # the user stopped live tests; only the user lifts it (then delete the file). --dry still works
    if pause.exists():
        prof_lock.free()
        sys.exit("LIVE TESTS ARE PAUSED, nothing started: " + pause.read_text(encoding="utf-8").strip())
    if not BACKUP.exists():
        prof_lock.free()
        sys.exit(f"missing {BACKUP}: see docs/tools.md, Test harness, 'Display settings'")
    def stop_if_quiet():
        if quiet(a.minutes):
            print(f"== QUIET HOURS {quiet(a.minutes)}: a run of {a.minutes:.0f} min does not fit before them, nothing started", flush=True)
            sys.exit(QUIET_EXIT)
        return True

    stop_if_quiet()
    ticket = Ticket()
    try:
        slot = wait_for([f"slot_{i}.lock" for i in range(SLOTS)], f"a free game slot (max {SLOTS})", lambda: stop_if_quiet() and ticket.my_turn())
    finally:
        ticket.done()
    results, left, start, logs, status, t0 = {}, list(scripts), 0, [], "exit", time.time()
    try:
        said = False
        while other_game():
            if not said:
                print("== the game is already open (started by someone else), waiting for it to close ...", flush=True)
                said = True
            if quiet(a.minutes):  # not through the finally below: it would write the display settings of a user who is playing
                print("== QUIET HOURS, nothing started, slot given back", flush=True)
                os._exit(QUIET_EXIT)
            time.sleep(5)
        shots.mkdir(parents=True, exist_ok=True)
        if DIRTY.exists():  # neither the run before nor its helper got to it
            restore_display()
        mark_dirty()
        start_guard()
        t0 = time.time()
        for n, (ms, f) in enumerate(before, 1):
            prepare(profile, ms, a.keep_saves or n > 1, dll)
            home.mkdir(exist_ok=True)
            log = HERE / f"player_{a.profile}_before{n}.log"
            print(f"== starting the game ({time.strftime('%H:%M:%S')}) for the saves of {f.stem}, mods: {', '.join(ms)}", flush=True)
            status = play(a, profile, [f], log, env, slot, prof_lock)
            done, running, _ = batch_state(read_log(log))
            results.update({k: dict(v, log=log.name) for k, v in done.items()})
            if f.stem not in results:
                results[f.stem] = {"status": "CRASH", "seconds": 0, "log": log.name, **partial(read_log(log), f.stem, status)}
        while True:
            start += 1
            prepare(profile, mods, a.keep_saves or bool(before), dll, a.on)
            home.mkdir(exist_ok=True)
            log = HERE / (f"player_{a.profile}.log" if start == 1 else f"player_{a.profile}_start{start}.log")
            logs.append(log)
            print(f"== starting the game ({time.strftime('%H:%M:%S')}), mods: {', '.join(mods)}", flush=True)
            status = play(a, profile, left, log, env, slot, prof_lock, scripts[0].stem if scripts and start == 1 and not a.go_on else None)
            if not scripts:
                break
            done, running, aborted = batch_state(read_log(log))
            for r in done.values():
                r["log"] = log.name
            results.update(done)
            if running and status != "SETUP":  # it began and never ended: it took the game down
                results[running] = {"status": {"exit": "CRASH", "FATAL": "CRASH", "STALL": "HANG", "TIMEOUT": "TIMEOUT"}[status], "seconds": 0, "log": log.name, **partial(read_log(log), running, status)}
            n_left = len(left)
            left = [s for s in left if s.stem not in results]
            if not left:
                break
            if status == "SETUP" or a.gate and results.get(scripts[0].stem, {}).get("status") != "PASS":
                status = "SETUP"
                print(f"== {scripts[0].stem} {'failed' if a.gate else 'had a command that threw'} and is the first script: batch stopped, slot given back" + ("" if a.gate else ". Fix it first, or --go-on"), flush=True)
                break
            if quiet(5):
                print("== QUIET HOURS: no further game start, the other project has the game now", flush=True)
                break
            if len(left) == n_left and start >= 2:  # two starts without progress: the build itself is broken
                break
            print(f"== game ended ({status}{', script ' + running if running else ''}{', stuck before ' + aborted if aborted else ''}), "
                  f"starting it again for {len(left)} script(s)", flush=True)
    finally:
        restore_display()  # while we still hold the slot, so nobody starts in between
        slot.free()
        prof_lock.free()
    for s in left:
        results[s.stem] = {"status": "NOT RUN", "pass": 0, "fail": 1, "warn": 0, "seconds": 0, "first_failure": f"the game never got to it ({status})" if status != "SETUP" else f"batch stopped after {scripts[0].stem}", "log": logs[-1].name}

    lines = [l for log in logs for l in read_log(log)]
    keep = [l for l in lines if re.search(r"\[xo|Exception(?!Report)|STRICT|FATAL|Error in patch|Harmony patch failed", l) and not NOISE.search(l)]
    print(f"== {status} after {time.time()-t0:.0f}s, {start} game start(s), log {logs[-1]}")
    for l in keep[-a.lines:]:
        print(l[:320])
    bad_lines = problems(lines)
    if bad_lines:
        print("\n== problems reported by the game or a mod (times, line)")
        for p in bad_lines[:40]:
            print(f"{p['count']:>5}  {p['line']}")
    fails = [l for l in keep if "FAIL" in l]
    if not scripts:
        print(f"== {len(fails)} FAIL line(s)")
        sys.exit(2 if status != "exit" else 1 if fails else 0)
    order = [f.stem for _, f in before] + [s.stem for s in scripts]
    print(f"\n{'script':<24} {'result':<8} {'pass':>4} {'fail':>4} {'warn':>4} {'sec':>5}  first failure")
    for n in order:
        r = results[n]
        print(f"{n:<24} {r['status']:<8} {r['pass']:>4} {r['fail']:>4} {r['warn']:>4} {r['seconds']:>5}  {r['first_failure'][:150]}")
    out = HERE / "results" / f"{time.strftime('%Y%m%d_%H%M%S')}_{a.profile}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"profile": a.profile, "mods": mods, "dll": str(dll or "assembly/common"), "seconds": round(time.time() - t0), "game_starts": start,
                               "logs": [l.name for l in logs], "scripts": [dict(name=n, **results[n]) for n in order], "problems": bad_lines}, indent=1), encoding="utf-8")
    bad = [n for n in order if results[n]["status"] != "PASS"]
    print(f"== {len(order)-len(bad)}/{len(order)} scripts passed, results in {out}")
    # FAIL lines outside any script (boot, patches) also fail the run
    sys.exit(2 if any(results[n]["status"] in ("HANG", "TIMEOUT", "NOT RUN") for n in bad) else 1 if bad or fails else 0)


if __name__ == "__main__":
    main()
