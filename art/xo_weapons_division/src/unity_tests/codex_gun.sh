#!/bin/bash
# codex_gun.sh <key> <model|review> <img>... ; exit code is Codex's own
set -o pipefail
cd C:/workspace/xenonauts-mods; R=art/xo_weapons_division; k=$1; s=$2; shift 2; a=(); for i in "$@"; do [ -f "$i" ] || { echo "missing $i"; exit 3; }; a+=(-i "$i"); done
python tools/art/codex_art.py $R/briefs/${k}_$s.md "${a[@]}" --out $R/briefs/${k}_${s}_result.md 2>&1 | tail -8
