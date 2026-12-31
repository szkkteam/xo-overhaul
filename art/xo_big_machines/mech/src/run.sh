#!/bin/sh
# sh run.sh <jobs file> <log name>: unity/Check6.cs in our own copy of the scratch project (tmp/pfc; decompiled FinalIK and
# stubs, never the kit). X2B (game bundles, only read) comes from the caller; X2XB = our built weapon bundle. Waits for
# another Unity to end.
A=C:/workspace/xenonauts-mods/art/xo_big_machines/mech; D=$A/tmp
i=0; while tasklist | grep -qi "^unity.exe"; do i=$((i+1)); [ $i -gt 54 ] && { echo "Unity still busy"; exit 3; }; sleep 10; done
cp $A/src/unity/Check6.cs $D/pfc/Assets/Editor/
X2XB=C:/workspace/xenonauts-mods/mods/_xo_next/assetbundle/windows/xo_overhaul_assets X2OUT=$D/shots X2TEX=$D/geo X2JOBS=$1 "C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor/Unity.exe" -batchmode -quit -projectPath $D/pfc -buildTarget StandaloneWindows64 -executeMethod Check6.Run -logFile $D/$2.log
echo exit $?
grep -hE "\[CHECK\]|error CS" $D/$2.log > $D/$2.log.txt; grep -E "FAIL|error CS|EXC|DONE" $D/$2.log.txt | cut -c1-300 | head
