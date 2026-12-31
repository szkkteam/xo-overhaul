#!/bin/sh
# sh src/check.sh: export/mastiff.fbx + textures in Unity (scratch project, never the kit) -> tmp/shots/m_*.png, tmp/check.log.txt. X2B = game bundles, only read. Waits up to ~15 min for another Unity.
P=C:/Users/szkkt/AppData/Local/Temp/claude/s/729889883433/scratchpad/pfc; A=C:/workspace/xenonauts-mods/art/xo_big_machines/apc
i=0; while tasklist | grep -qi "^unity.exe"; do i=$((i+1)); [ $i -gt 100 ] && { echo "Unity still busy"; exit 3; }; sleep 5; done
cp $A/src/unity/MastiffCheck.cs $P/u/Assets/Editor/; MASTIFF=$A "C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor/Unity.exe" -batchmode -quit -projectPath $P/u -buildTarget StandaloneWindows64 -executeMethod MastiffCheck.Run -logFile $P/mcheck.log; echo exit $?
grep -hE "\[CHECK\]|error CS" $P/mcheck.log > $A/tmp/check.log.txt; cat $A/tmp/check.log.txt | cut -c1-260
