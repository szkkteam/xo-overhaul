#!/bin/sh
# sh run.sh <jobs file> <log name>: Check5 (art/xo_slice4_units/src/Check5.cs) in the scratch project. X2B = game bundles (read-only), X2XB = one extra bundle. Waits up to 9 min for another Unity to end.
P=C:/Users/szkkt/AppData/Local/Temp/claude/s/729889883433/scratchpad/pfc; D=C:/workspace/xenonauts-mods/art/xo_slice5_units/tmp
i=0; while tasklist | grep -qi "^unity.exe"; do i=$((i+1)); [ $i -gt 54 ] && { echo "Unity still busy"; exit 3; }; sleep 10; done
X2OUT=$D/shots X2TEX=$D/geo X2JOBS=$1 "C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor/Unity.exe" -batchmode -quit -projectPath $P/u -buildTarget StandaloneWindows64 -executeMethod Check5.Run -logFile $P/$2.log; echo exit $?
grep -hE "\[CHECK\]|error CS" $P/$2.log > $D/$2.log.txt; grep -E "FAIL|error CS|EXC|DONE" $D/$2.log.txt | cut -c1-300 | head
