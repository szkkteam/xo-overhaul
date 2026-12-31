#!/usr/bin/env python3
"""Keep Codex and Claude reading the same instructions.

- Every CLAUDE.md gets a sibling AGENTS.md that is a HARD LINK to it (same file on disk). Windows here has no
  symlink privilege (Developer Mode off), and editors that save by write-then-rename break hard links, so this
  script re-links: if the two differ, the newer one wins and becomes the content of both.
- Directory junctions (no privilege needed) expose Claude's playbooks/agents to Codex:
    .codex/skills  -> .claude/skills      .agents/skills -> .claude/skills      .codex/agents -> .claude/agents
Run: python tools/sync_agents.py [--check]   (also run automatically by the SessionStart/PostToolUse hooks)
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = ("reference", "Library", "node_modules", ".git", "Temp")
JUNCTIONS = {".codex/skills": ".claude/skills", ".agents/skills": ".claude/skills", ".codex/agents": ".claude/agents"}


def same_file(a: Path, b: Path) -> bool:
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def link_pair(claude: Path, check: bool) -> str:
    agents = claude.with_name("AGENTS.md")
    if agents.exists() and same_file(claude, agents):
        return ""
    if check:
        return f"unlinked: {agents.relative_to(ROOT)}"
    src = claude
    if agents.exists() and agents.read_bytes() != claude.read_bytes() and agents.stat().st_mtime > claude.stat().st_mtime:
        src = agents  # Codex edited AGENTS.md more recently — keep its version
        claude.write_bytes(agents.read_bytes())
    if agents.exists():
        agents.unlink()
    try:
        os.link(claude, agents)
        return f"linked {agents.relative_to(ROOT)}" + (" (took AGENTS.md edits)" if src is not claude else "")
    except OSError as e:  # e.g. different volume — fall back to a copy
        agents.write_bytes(claude.read_bytes())
        return f"copied {agents.relative_to(ROOT)} ({e})"


def ensure_junction(link: str, target: str, check: bool) -> str:
    lp, tp = ROOT / link, ROOT / target
    if lp.exists() and same_file(lp, tp):
        return ""
    if check:
        return f"missing junction: {link}"
    if lp.exists() or lp.is_symlink():
        try:
            os.rmdir(lp)  # removes an empty dir or a junction without touching its target
        except OSError:
            return f"ERROR: {link} exists and is not an empty dir/junction — fix by hand"
    lp.parent.mkdir(parents=True, exist_ok=True)
    import _winapi
    _winapi.CreateJunction(str(tp), str(lp))
    return f"junction {link} -> {target}"


def main():
    check = "--check" in sys.argv
    out = []
    for c in sorted(ROOT.rglob("CLAUDE.md")):
        parts = c.relative_to(ROOT).parts
        if any(p in SKIP for p in parts[:-1]) and not (parts[0] == "reference" and len(parts) == 2):
            continue
        r = link_pair(c, check)
        if r:
            out.append(r)
    for link, target in JUNCTIONS.items():
        r = ensure_junction(link, target, check)
        if r:
            out.append(r)
    print("\n".join(out) if out else "agents sync: ok")
    return 1 if check and out else 0


if __name__ == "__main__":
    sys.exit(main())
