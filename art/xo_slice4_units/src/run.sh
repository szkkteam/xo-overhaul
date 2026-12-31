#!/bin/sh
# sh run.sh <jobs file> [log name]; X2B (game bundles, read-only) comes from the caller
P=C:/Users/szkkt/AppData/Local/Temp/claude/s/729889883433/scratchpad/pfc; D=C:/workspace/xenonauts-mods/art/xo_slice4_units/tmp
timeout 20 tasklist | grep -qi "^unity.exe" && { echo "Unity is running, stop"; exit 1; }
X2OUT=$D/shots X2TEX=$D/geo X2JOBS=$1 "C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor/Unity.exe" -batchmode -quit -projectPath $P/u -buildTarget StandaloneWindows64 -executeMethod Check5.Run -logFile $P/${2:-c4}.log; echo exit $?
grep -hE "\[CHECK\]|error CS" $P/${2:-c4}.log > $D/${2:-c4}.txt; grep -cE "FAIL" $D/${2:-c4}.txt; grep -E "FAIL|error CS|EXC|DONE" $D/${2:-c4}.txt | cut -c1-300 | head
