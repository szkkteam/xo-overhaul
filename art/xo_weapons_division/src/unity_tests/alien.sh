#!/bin/bash
# alien.sh <jobs file> <out dir> : poses on alien bodies; X2B from the caller, X2XB = own bundle
S=C:/Users/szkkt/AppData/Local/Temp/claude/s/729889883433/scratchpad; mkdir -p $2; bash $S/unity_free.sh || { echo "FAILED: Unity busy"; exit 1; }
X2OUT=$2 X2JOBS=$1 "C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor/Unity.exe" -batchmode -quit -projectPath $S/u -buildTarget StandaloneWindows64 -executeMethod Check4.Run -logFile $S/alien.log || { echo "FAILED exit $?"; grep -E "error CS|EXC" $S/alien.log | head; exit 1; }
grep -hE "\[CHECK\]" $S/alien.log | grep -E "FAIL|EXC|DONE" | cut -c1-300 | head; grep -hE "\[CHECK\].*_l .*gripErr" $S/alien.log | sed 's/\[CHECK\] //; s/ikvalid.*palmOffset=[A-Za-z]* //' | cut -c1-230
