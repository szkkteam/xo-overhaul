#!/bin/sh
# sh unity.sh: unity/UrsaCheck.cs in our own scratch project (tmp/pfc), X2B from the caller.
# stubs, never the kit). X2B (game bundles, only read) comes from the caller; X2XB = our built weapon bundle. Waits for
# another Unity to end.
A=C:/workspace/xenonauts-mods/art/xo_big_machines/mech; D=$A/tmp
i=0; while tasklist | grep -qi "^unity.exe"; do i=$((i+1)); [ $i -gt 54 ] && { echo "Unity still busy"; exit 3; }; sleep 10; done
cp $A/src/unity/UrsaCheck.cs $D/pfc/Assets/Editor/
URSA=$A "C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor/Unity.exe" -batchmode -quit -projectPath $D/pfc -buildTarget StandaloneWindows64 -executeMethod UrsaCheck.Run -logFile $D/ursa.log
echo exit $?
grep -hE "\[CHECK\]|error CS" $D/ursa.log | cut -c1-300
