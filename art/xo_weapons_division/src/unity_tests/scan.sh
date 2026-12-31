#!/bin/bash
# scan.sh <grip|clip> <guns;> [csv] ; X2B comes from the caller. Tests the bundle in C:/workspace/xenonauts-mods/art/xo_weapons_division/bundle
S=C:/Users/szkkt/AppData/Local/Temp/claude/s/729889883433/scratchpad; U="C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor/Unity.exe"
[ -n "$X2MOD" ] || for i in $(seq 1 600); do [ -s C:/workspace/xenonauts-mods/art/xo_weapons_division/bundle/xo_overhaul_assets.manifest ] && break; sleep 3; done
export X2MOD="${X2MOD:-C:/workspace/xenonauts-mods/art/xo_weapons_division/bundle/xo_overhaul_assets}" X2GUNS="$2"; bash $S/unity_free.sh || { echo "FAILED: Unity busy"; exit 1; }
if [ $1 = grip ]; then export X2OUT=$S/gripc X2POSES="aim"; "$U" -batchmode -quit -projectPath $S/u -buildTarget StandaloneWindows64 -executeMethod Grip.Run -logFile $S/grip.log || { echo "FAILED grip"; exit 1; }
 grep -oE "human_\w+ aim |muzzle off.*|EXC.*" $S/grip.log | paste - -
else unset X2SHOTS; export X2OUT=$S/clip X2CSV=$S/clip/$3 X2N=4 X2BODY="tactical2_extra_armour^default^male;stealthsuit^default^female;guardian_extra_armour^default^male" X2CLIPS="idle1;run_start;runLtoR;runRtoL;run_endL;run_endR;lowcov_crouch;lowcov_idle;lowcov_idle2;lowcov_idle3;lowcov_stand;lowcov_startshoot;lowcov_aim;lowcov_shoot;lowcov_endshoot;shoot"
 python $S/dumpmesh.py $S/clip/mesh "$X2MOD" "human_xo_nothing" >/dev/null; rm -f $X2CSV
 "$U" -batchmode -quit -projectPath $S/u -buildTarget StandaloneWindows64 -executeMethod Clip.Run -logFile $S/clip.log || { echo "FAILED clip"; tail -20 $S/clip.log; exit 1; }
 grep -E "CONTROL FAILED|EXC" $S/clip.log | head; python $S/clipsum.py $X2CSV; fi
