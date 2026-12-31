#!/bin/sh
# Prefab + own bundle (run from the repo root, no other Unity running)
U="C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor/Unity.exe"; A=Assets/Assets/xenonauts; G=groundcombat/item/weapon; L=unity/X2ModKit/Logs
tasklist | grep -qi "^unity.exe" && { echo "Unity is running, stop"; exit 1; }
"$U" -batchmode -nographics -quit -projectPath unity/X2ModKit -buildTarget StandaloneWindows64 -executeMethod X2ShieldFactory.FromArgs -x2Model $A/model/$G/alien/shield/xo_brute_shield.fbx -x2Prefab $A/prefab/$G/xo_brute_shield.prefab -x2Tex $A/texture/$G/alien/shield/xo_brute_shield -x2TexDamaged $A/texture/$G/alien/shield/xo_brute_shield_damaged -x2Emission ${1:-1.2} -logFile $L/prefab_xo_brute_shield.log; echo prefab $?
grep -nE "error CS|Exception|X2ShieldFactory\]" $L/prefab_xo_brute_shield.log | cut -c1-260 | head
tasklist | grep -qi "^unity.exe" && { echo "Unity is running, stop"; exit 1; }
"$U" -batchmode -nographics -quit -projectPath unity/X2ModKit -buildTarget StandaloneWindows64 -executeMethod X2BundleBuilder.Build -x2Mod xo_brute_shield -x2Out ${2:-../../mods/_xo_next/assetbundle/windows} -x2Include "prefab/.*/xo_brute_shield\.prefab$" -logFile $L/build_xo_brute_shield.log; echo bundle $?
grep -nE "error|Exception|X2BundleBuilder\]" $L/build_xo_brute_shield.log | cut -c1-260 | head
