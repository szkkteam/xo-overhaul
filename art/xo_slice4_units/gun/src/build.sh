#!/bin/sh
# Prefab + own bundle of the twin gun (from the repo root; only when no other Unity runs)
U="C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor/Unity.exe"; A=Assets/Assets/xenonauts; G=groundcombat/item/weapon; L=unity/X2ModKit/Logs; N=xo_gundrone_twin
busy() { tasklist | grep -qi "^unity.exe" && { echo "Unity is running, stop"; exit 3; }; }
busy; "$U" -batchmode -nographics -quit -projectPath unity/X2ModKit -buildTarget StandaloneWindows64 -executeMethod X2PrefabFactory.FromArgs -x2Model $A/model/$G/alien/gundrone/$N.fbx -x2Prefab $A/prefab/$G/$N.prefab -x2Tex $A/texture/$G/alien/gundrone/$N -x2ModelScale 1 -x2Emission ${1:-1.3} -logFile $L/prefab_$N.log; echo prefab $?
grep -nE "error CS|Exception|X2PrefabFactory\]" -A4 $L/prefab_$N.log | cut -c1-260 | head -14
busy; "$U" -batchmode -nographics -quit -projectPath unity/X2ModKit -buildTarget StandaloneWindows64 -executeMethod X2BundleBuilder.Build -x2Mod xo_gundrone_twin -x2Out ../../mods/_xo_next/assetbundle/windows -x2Include "prefab/.*/$N\.prefab$" -logFile $L/build_$N.log; echo bundle $?
grep -nE "error|Exception|X2BundleBuilder\]" $L/build_$N.log | cut -c1-260 | head
