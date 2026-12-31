#!/bin/sh
# sh bake.sh <copy of the scratch Unity project with Check5.cs>: droid MK3 and MK4 holding vanilla's plasma LMG -> tmp/geo.
# Needs X2B = folder of the game's bundles (only read). Waits up to 9 min for another Unity to end.
D=C:/workspace/xenonauts-mods/art/xo_slice5_icons/tmp
i=0; while tasklist | grep -qi "^unity.exe"; do i=$((i+1)); [ $i -gt 54 ] && { echo "Unity still busy"; exit 3; }; sleep 10; done
X2OUT=$D/shots X2TEX=$D/geo X2JOBS=$D/../src/droid_jobs.txt "C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor/Unity.exe" -batchmode -quit -projectPath "$1" -buildTarget StandaloneWindows64 -executeMethod Check5.Run -logFile $D/bake.log; echo exit $?
grep -hE "\[CHECK\]|error CS|Exception" $D/bake.log | cut -c1-260 | head -30; ls $D/geo
