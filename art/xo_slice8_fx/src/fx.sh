#!/bin/bash
# fx.sh <jobs> <out> ; X2B, X2VIEWS from the caller
S=C:/Users/szkkt/AppData/Local/Temp/claude/s/729889883433/scratchpad; mkdir -p "$2"; bash "$S/unity_free.sh" || { echo "FAILED: Unity busy"; exit 1; }
X2OUT="$2" X2JOBS="$1" "C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor/Unity.exe" -batchmode -quit -projectPath "$S/u" -buildTarget StandaloneWindows64 -executeMethod Fx.Run -logFile "$S/fx.log" || { echo "FAILED exit $?"; grep -E "error CS|EXC" "$S/fx.log" | head; exit 1; }
grep -hE "^\[FX\]" "$S/fx.log" | sed 's/^\[FX\] //'
