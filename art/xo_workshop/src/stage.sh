#!/bin/sh
# sh art/xo_workshop/src/stage.sh <scene file>: unity/Stage.cs in a scratch project (tmp/u) -> tmp/shots/*.png at twice the size.
# The game is not started; its bundles are only read.
cd "$(dirname "$0")/../../.." || exit 1
R=$(pwd -W); A="$R/art/xo_workshop"; U="$A/tmp/u"
tasklist | grep -qi "^unity.exe" && { echo "another Unity is running"; exit 3; }
mkdir -p "$U/Assets/Editor" "$U/Packages" "$A/tmp/shots"
[ -d "$U/ProjectSettings" ] || cp -r unity/X2ModKit/ProjectSettings "$U/"
[ -f "$U/Packages/manifest.json" ] || sed -e '/gltfast/d' -e 's/"com.unity.modules.physics": "1.0.0",/&\n    "com.unity.modules.particlesystem": "1.0.0",/' unity/X2ModKit/Packages/manifest.json > "$U/Packages/manifest.json"
cp "$A/src/unity/Stage.cs" "$U/Assets/Editor/"; cp "$A/src/unity/Stubs.cs" unity/X2ModKit/Assets/GameStubs/WeaponDataBehaviour.cs "$U/Assets/"
X2B="C:/Steam/steamapps/common/Xenonauts2/Assets/Assets/xenonauts/assetbundle/windows" XOB="$R/mods/_xo_next/assetbundle/windows" XOT="$R/mods/_xo_next/texture/groundcombat" X2JOBS="$1" X2OUT="$A/tmp/shots" \
  "C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor/Unity.exe" -batchmode -quit -projectPath "$U" -buildTarget StandaloneWindows64 -executeMethod Stage.Run -logFile "$A/tmp/stage.log"
echo "exit $?"
grep -hE "^\[STAGE\]|error CS|Aborting" "$A/tmp/stage.log" | sort -u | cut -c1-420
