#!/bin/sh
# sh build.sh <empty folder for a throw-away Unity project> [mod folder] [bundle name]
# Tries the clip player on Mastiff and URSA and builds their bundle: by default mods/_xo_next with xo_machines_assets.
# The prefabs go where its machines.json looks for them. About two minutes.
P="$1"; [ -n "$P" ] || { echo "usage: build.sh <project folder> [mod folder] [bundle name]"; exit 1; }
HERE="$(cd "$(dirname "$0")" && pwd -W)"; REPO="${REPO:-$HERE/../../..}"; MOD="${2:-$REPO/mods/_xo_next}"; NAME="${3:-xo_machines_assets}"; CODE="$REPO/mods/_xo_next/src/Machines"
tasklist | grep -qi "^unity.exe" && { echo "another Unity is running, try later"; exit 3; }
mkdir -p "$P/Assets/Editor" "$P/Packages"
cp "$HERE/BigBundle.cs" "$CODE/ClipBody.cs" "$CODE/TurretRules.cs" "$P/Assets/Editor/"
echo '{"dependencies":{"com.unity.modules.animation":"1.0.0","com.unity.modules.director":"1.0.0","com.unity.modules.assetbundle":"1.0.0","com.unity.modules.imageconversion":"1.0.0"}}' > "$P/Packages/manifest.json"
python "$HERE/plan.py" "$MOD/assembly/common/machines.json" "$P" || exit 1
FOLDER="$(python -c 'import json,sys;print(json.load(open(sys.argv[1],encoding="utf-8"))["models"]["mastiff"]["prefab"].rsplit("/",1)[0])' "$MOD/assembly/common/machines.json")"
BIG_NAME="$NAME" BIG_FOLDER="$FOLDER" BIG_ART="$REPO/art/xo_big_machines" BIG_OUT="$MOD/assetbundle/windows" "C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor/Unity.exe" -batchmode -nographics -quit -projectPath "$P" -buildTarget StandaloneWindows64 -executeMethod BigBundle.Run -logFile "$P/run.log"
echo "exit $?"; grep -hE "^\[BIG\]|error CS" "$P/run.log" | cut -c1-260
