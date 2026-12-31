#!/bin/sh
# Scratch project (decompiled FinalIK + stubs, never in the kit): measure and render the built bundle on the Brute. $1 = bundle file
P=C:/Users/szkkt/AppData/Local/Temp/claude/s/729889883433/scratchpad/pfc; D=C:/workspace/xenonauts-mods/art/xo_enemies/brute/shield/tmp; U="C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor/Unity.exe"
tasklist | grep -qi "^unity.exe" && { echo "Unity is running, stop"; exit 1; }
X2XB="$1" X2ITEM=assets/assets/xenonauts/prefab/groundcombat/item/weapon/xo_brute_shield.prefab X2OUTF=$D/item.txt "$U" -batchmode -quit -projectPath $P/u -buildTarget StandaloneWindows64 -executeMethod DumpItem.Run -logFile $P/item.log; echo item $?; grep -E "\[ITEM\]|error CS" $P/item.log | head
X2XB="$1" X2OUT=$D/shots X2JOBS=$D/jobs_new.txt "$U" -batchmode -quit -projectPath $P/u -buildTarget StandaloneWindows64 -executeMethod Check.Run -logFile $P/unity.log; echo render $?; grep -E "FAIL|error CS|DONE|badMats=[1-9]" $P/unity.log | cut -c1-300 | head
