#!/usr/bin/env python3
"""Quality-gate hooks for the xenonauts-mods workspace. One script, dispatched by event:

  guard        PreToolUse  (Write|Edit|MultiEdit|Bash|PowerShell)  block edits to the game install
                           and to reference/vanilla (read-only ground truth)
  validate     PostToolUse (Write|Edit|MultiEdit)  run x2 validate on the touched mod; errors → Claude
  session      SessionStart  short status: game/vanilla version drift, mod sync state
  prompt       UserPromptSubmit  failure cue in the user's message → remind to run /learn after fixing
  stop         Stop  block ending the turn while a mod is invalid or its deployed copy is stale
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2])
X2 = [sys.executable, str(ROOT / "tools" / "x2.py")]
PROTECTED = r"(steamapps[\\/]+common[\\/]+xenonauts2|reference[\\/]+vanilla)"
GAME_RX = r"steamapps[\\/]+common[\\/]+xenonauts2"
VANILLA_RX = r"reference[\\/]+vanilla"
# Verbs that modify whatever protected path appears anywhere in the command.
DESTRUCTIVE = r"(\brm\b|\bmv\b|\bdel\b|\brmdir\b|remove-item|move-item|rename-item|set-content|out-file|" \
              r"add-content|clear-content|\bsed\s+-i|\bunzip\b|expand-archive|extractall)"
# Copy/redirect/tee are only bad when the protected path is the DESTINATION.
DEST_WRITE = [
    r"(?<![0-9&])>>?\s*[\"']?[^\s|;&]*" + PROTECTED,                 # > file
    r"\btee\b(\s+-a)?\s+[\"']?[^\s|;&]*" + PROTECTED,                  # tee file
    r"\b(cp|copy-item|robocopy|xcopy)\b[^|;&]*\s[\"']?[^\s|;&]*" + PROTECTED + r"[^\s|;&]*[\"']?\s*($|[|;&])",  # last arg
]


def read_input():
    try:
        return json.loads(sys.stdin.buffer.read().decode("utf-8-sig") or "{}")
    except Exception:
        return {}


def x2(*args, timeout=60):
    r = subprocess.run(X2 + list(args), capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=timeout, cwd=ROOT)
    return r.returncode, (r.stdout + r.stderr).strip()


def mod_of(path: str):
    try:
        rel = Path(path).resolve().relative_to(ROOT / "mods")
    except Exception:
        return None
    return rel.parts[0] if len(rel.parts) > 1 and not rel.parts[0].startswith(("_", ".")) else None


def guard(d):
    tool, ti = d.get("tool_name", ""), d.get("tool_input", {}) or {}
    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        p = (ti.get("file_path") or ti.get("notebook_path") or "").replace("\\", "/")
        if re.search(GAME_RX, p, re.I):
            return block("Editing the game install is blocked. Mods go in mods/<name>/ and are deployed with "
                         "`python tools/x2.py deploy <name>`. (Only `x2.py logging` touches the install.)")
        if re.search(VANILLA_RX, p, re.I):
            return block("reference/vanilla is read-only ground truth. Copy what you need into mods/<name>/.")
    elif tool in ("Bash", "PowerShell"):
        c = ti.get("command", "")
        if tool == "Bash" and hanging_grep(c):
            return block("This grep gets its file from an unquoted variable: when that is empty, grep waits for the keyboard forever "
                         "and blocks your report. Quote it (\"$f\") or end the grep with </dev/null.")
        if "x2.py" in c:
            return 0
        hits = re.search(PROTECTED, c, re.I)
        if hits and (re.search(DESTRUCTIVE, c, re.I) or any(re.search(p, c, re.I) for p in DEST_WRITE)):
            return block("This command looks like it writes to the game install or reference/vanilla. "
                         "Use tools/x2.py (deploy/undeploy/vanilla/logging) instead.")
    return 0


def hanging_grep(c):
    """grep PATTERN $f with an empty $f reads stdin and never ends (happened twice, docs/lessons.md 2026-12-22)."""
    c = re.sub(r"\"(?:\\.|[^\"\\])*\"|'[^']*'", "Q", c)  # quoted text cannot hide a missing file
    for m in re.finditer(r"(?:^|&&|\|\||[;\n(])\s*(?:grep|rg)\b([^|;&\n)]*)", c):
        if re.search(r"\s\$\{?\w+", m.group(1)) and "<" not in m.group(1):
            return True
    return False


def block(msg):
    print(msg, file=sys.stderr)
    return 2


def sync_agents():
    subprocess.run([sys.executable, str(ROOT / "tools" / "sync_agents.py")], capture_output=True, timeout=30, cwd=ROOT)


def validate(d):
    ti = d.get("tool_input", {}) or {}
    if Path(ti.get("file_path", "")).name in ("CLAUDE.md", "AGENTS.md"):
        sync_agents()  # editors that save by rename break the CLAUDE.md <-> AGENTS.md hard link
        return 0
    mod = mod_of(ti.get("file_path", ""))
    if not mod or not (ROOT / "mods" / mod / "manifest.json").exists():
        return 0
    rc, out = x2("validate", mod, "--quiet")
    if rc != 0:
        print(f"x2 validate {mod} failed — fix before moving on:\n{out}", file=sys.stderr)
        return 2
    return 0


def session(d):
    sync_agents()
    rc, out = x2("status", timeout=30)
    lines = out.splitlines()
    msg = ["[xenonauts-mods] " + (lines[0] if lines else "status unavailable")]
    msg += [l for l in lines[1:] if l.strip()][:15]
    print("\n".join(msg))
    return 0


FAIL_RX = re.compile(
    r"(doesn'?t work|didn'?t work|not working|does not work|broke|broken|crash|error|bug|wrong|failed|fails|"
    r"missing in game|not showing|no effect|nem működik|nem jó|hiba|rossz|elromlott|összeomlik|nem jelenik)", re.I)


MACHINE_MSG_RX = re.compile(r"<agent-message|<task-notification|Subagent hand-back|SYSTEM NOTIFICATION|"
                            r"<side-sessions-event|<ci-monitor-event", re.I)


def prompt(d):
    p = d.get("prompt", "")
    if MACHINE_MSG_RX.search(p):  # subagent reports / app events are not user failure reports
        return 0
    if FAIL_RX.search(p):
        print("[learn-loop] The user is reporting a failure. Diagnose with the debug-mod playbook; once fixed, "
              "run the `learn` skill so the playbook that let this through gets corrected.")
    return 0


def stop(d):
    if d.get("stop_hook_active"):
        return 0
    mods_dir = ROOT / "mods"
    if not mods_dir.exists() or not any(p.is_dir() and not p.name.startswith(("_", ".")) for p in mods_dir.iterdir()):
        return 0
    rc, out = x2("status", timeout=60)
    problems = [l.strip() for l in out.splitlines() if "INVALID" in l or "STALE" in l]
    if problems:
        print("Quality gate: before finishing, fix invalid mods (`python tools/x2.py validate <name>`) and deploy "
              "stale ones (`python tools/x2.py deploy <name>`) — or tell the user why not:\n  " + "\n  ".join(problems),
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    ev = sys.argv[1] if len(sys.argv) > 1 else ""
    fn = {"guard": guard, "validate": validate, "session": session, "prompt": prompt, "stop": stop}.get(ev)
    if not fn:
        sys.exit(0)
    try:
        sys.exit(fn(read_input()))
    except SystemExit:
        raise
    except Exception as e:  # a broken hook must never wedge the session
        print(f"[hooks.py {ev}] internal error: {e}", file=sys.stderr)
        sys.exit(0)
