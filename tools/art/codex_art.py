#!/usr/bin/env python3
"""Run a brief through `codex exec` with safe non-interactive flags (cwd = repo root).

  python tools/art/codex_art.py <brief.md> [--model gpt-6.3-astra] [--image ref.png ...] [--out art/<mod>/briefs/<name>.result.md]

Sandbox: workspace-write (writes only inside the repo). Codex output is not streamed;
the last message goes to --out. Exit code = codex's exit code.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BIN = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/OpenAI/Codex/bin/codex.exe"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("brief", type=Path)
    ap.add_argument("--model", default="gpt-6.3-astra")
    ap.add_argument("--image", "-i", action="extend", nargs="+", default=[], help="reference images (several per flag, or repeat the flag)")
    ap.add_argument("--out", type=Path, help="file for codex's last message (default: <brief>.result.md)")
    a = ap.parse_args()

    codex = shutil.which("codex") or (str(DEFAULT_BIN) if DEFAULT_BIN.exists() else None)
    if not codex:
        print("codex not found", file=sys.stderr)
        return 127
    missing = [p for p in [a.brief, *map(Path, a.image)] if not Path(p).is_file()]
    if missing:
        print("not found: " + ", ".join(map(str, missing)), file=sys.stderr)
        return 2
    brief = a.brief.resolve()
    out = (a.out or brief.with_suffix(".result.md")).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)

    cmd = [codex, "exec", "-m", a.model, "-C", str(ROOT), "--sandbox", "workspace-write",
           "--skip-git-repo-check", "--color", "never", "-o", str(out)]
    for img in a.image:
        cmd += ["-i", str(Path(img).resolve())]
    cmd.append("-")  # prompt from stdin
    with open(brief, "rb") as f:
        r = subprocess.run(cmd, stdin=f, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=ROOT)
    print(f"codex exit {r.returncode}; last message: {out}")
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
