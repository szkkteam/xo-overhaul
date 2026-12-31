"""Freeze mods/_xo_next as a test copy nobody edits.   python tools/xo_freeze.py _xo_slice16a 1.19.0
Sets the version, copies without src/obj and src/bin, runs every offline check side by side. After the release the copy may be deleted: git and mods/_xo_undo keep what is needed.
Exit code 1: the copy exists already, or a check failed. checks() is also used by xo_release.py."""
import re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parents[1]


def checks(name):
    """The twelve offline checks on mods/<name>, one line each. Returns how many failed. `ladder` tests the tables in balance/, not the copy; about 25 seconds."""
    todo = {"validate": f"x2.py validate {name}", "tree": f"xo_tree.py verify {name} --slice 9", "pages": f"xo_tree.py pages mods/{name} --check --mod {name}", "crews": f"xo_crews.py check {name}",
            "hooks": f"xo_hookcheck.py {name}", "prices": f"xo_prices.py verify {name}", "ids": f"xo_ids.py {name}", "fire": f"xo_fire.py check {name}", "air": f"xo_air.py verify {name}",
            "aircheck": f"xo_air.py check {name}", "ladder": "xo_airsim.py gates", "manual": f"xo_manual.py check {name}"}

    def run(kv):
        r = subprocess.run([sys.executable, *("tools/" + kv[1]).split()], cwd=R, capture_output=True, text=True, encoding="utf-8", errors="replace")
        return kv[0], r.returncode, ([l for l in (r.stdout + r.stderr).splitlines() if l.strip()] or ["-"])
    bad = 0
    with ThreadPoolExecutor(12) as ex:
        for k, code, out in ex.map(run, todo.items()):
            bad += code != 0; print(f"{'ok  ' if code == 0 else 'FAIL'} {k:9}{(out[0] if k == 'validate' else next((l for l in out if code and l.startswith('FAIL')), out[-1]))[:170]}")
    return bad


def main():
    name, version = sys.argv[1], sys.argv[2]
    src, dst = R / "mods/_xo_next", R / "mods" / name
    if dst.exists(): sys.exit(f"{dst} exists: a frozen copy is never written again")
    dll = src / "assembly/common/XoOverhaul.dll"
    newer = [p.name for p in (src / "src").rglob("*.cs") if not {"obj", "bin", "Tests"} & set(p.parts) and p.stat().st_mtime > dll.stat().st_mtime]
    if newer: sys.exit(f"the DLL is older than {', '.join(newer)}: build first")  # 2026-12-25: a failed build was frozen
    def sub(path, pattern, new):
        p = R / path; s = p.read_bytes().decode("utf-8"); s2, n = re.subn(pattern, new, s, count=1)
        if n != 1: sys.exit(f"{path}: no place for {name} found")
        return p, s2.encode("utf-8")
    edits = [sub("mods/_xo_next/manifest.json", r'("Version": ")[\d.]+"', rf'\g<1>{version}"')]
    for p, b in edits: p.write_bytes(b)
    shutil.copytree(src, dst, ignore=lambda d, n: [x for x in n if x in ("obj", "bin") and Path(d).name == "src"])
    sys.exit(1 if checks(name) else 0)


if __name__ == "__main__":
    main()
