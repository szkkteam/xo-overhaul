#!/bin/bash
# builds the strike marks and their bundle into art/ (never into mods/)
S=C:/Users/szkkt/AppData/Local/Temp/claude/s/729889883433/scratchpad; R=C:/workspace/xenonauts-mods; U="C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor/Unity.exe"
bash "$(dirname "$0")/unity_free.sh" || { echo "FAILED: Unity busy"; exit 1; }
"$U" -batchmode -nographics -quit -projectPath "$R/unity/X2ModKit" -executeMethod X2FxFactory.Strike -logFile "$R/unity/X2ModKit/Logs/fx_factory.log" || { echo "FAILED factory"; grep -E "error CS|Exception|Shader error" "$R/unity/X2ModKit/Logs/fx_factory.log" | head; exit 1; }
bash "$(dirname "$0")/unity_free.sh" || { echo "FAILED: Unity busy"; exit 1; }
"$U" -batchmode -nographics -quit -projectPath "$R/unity/X2ModKit" -executeMethod X2BundleBuilder.Build -x2Mod xo_strike_fx -x2Out "$R/art/xo_slice8_fx/bundle" -x2Include "effects/xo_strike/" -logFile "$R/unity/X2ModKit/Logs/fx_bundle.log" || { echo "FAILED bundle"; grep -E "error|Exception" "$R/unity/X2ModKit/Logs/fx_bundle.log" | head; exit 1; }
grep -hiE "shader error|shader warning" "$R/unity/X2ModKit/Logs/fx_factory.log" "$R/unity/X2ModKit/Logs/fx_bundle.log" | sort -u | head; ls -la "$R/art/xo_slice8_fx/bundle"
