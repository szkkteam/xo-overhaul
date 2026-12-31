#!/bin/bash
# chain.sh <jobfile name> <emission> : prefabs -> bundle into C:/workspace/xenonauts-mods/art/xo_weapons_division/bundle; stops at the first failure
S=C:/Users/szkkt/AppData/Local/Temp/claude/s/729889883433/scratchpad; U="C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor/Unity.exe"; K=C:/workspace/xenonauts-mods/unity/X2ModKit
die(){ echo "FAILED: $1"; exit 1; }
RX="${RX:-human_xo_(division_(rifle_mk[123]|minigun|cannon|heavy)|mag_rifle|pulse_rifle)}"
bash $S/unity_free.sh || die "Unity busy"
"$U" -batchmode -nographics -quit -projectPath $K -buildTarget StandaloneWindows64 -executeMethod X2PrefabFactory.FromJobs -x2Jobs $K/Logs/$1 -x2Emission $2 -x2Glossiness ${GLOSS:-0.3} -logFile $K/Logs/prefab_guns.log || die prefab
rm -f C:/workspace/xenonauts-mods/art/xo_weapons_division/bundle/xo_overhaul_assets C:/workspace/xenonauts-mods/art/xo_weapons_division/bundle/xo_overhaul_assets.manifest; bash $S/unity_free.sh || die "Unity busy"
"$U" -batchmode -nographics -quit -projectPath $K -buildTarget StandaloneWindows64 -executeMethod X2BundleBuilder.Build -x2Mod xo_overhaul -x2Out C:/workspace/xenonauts-mods/art/xo_weapons_division/bundle -x2Include "$RX" -logFile $K/Logs/build_xo_next.log || die bundle
ls -la C:/workspace/xenonauts-mods/art/xo_weapons_division/bundle
