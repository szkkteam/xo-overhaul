---
name: art-bundle
description: Playbook for building and shipping a mod's AssetBundle with Unity 2022.3.62f2 in batchmode, and verifying the game loads it. Use after any tier C/D art change.
---

# Build & ship a bundle

Worked example: `docs/art-pipeline.md` → "A weapon bundle step by step". The build line of the overhaul's weapon bundle: `unity/CLAUDE.md`; of the big machines: `art/xo_big_machines/unity/build.sh`.

1. Unity: `"C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor/Unity.exe"` (installed, licensed). Never another version. Close any open Editor on `unity/X2ModKit` first. Details: `unity-cli`.
2. Assets go under `unity/X2ModKit/Assets/Assets/xenonauts/<type>/<screen>/…`, mirroring game paths. **The pack root is always `xenonauts`, for mods too** [V code: `AssetDescriptorResolver` looks up `Assets/Assets/<core pack>/…` in every pack's bundles]. Use new names (`human_xo_<item>…`), because a mod asset at a vanilla path replaces the vanilla one. Several mods can share the folder; pick a mod's assets with `-x2Include <regex>`.
3. Build (~1 min):
   `"<Unity.exe>" -batchmode -nographics -quit -projectPath unity/X2ModKit -buildTarget StandaloneWindows64 -executeMethod X2BundleBuilder.Build -x2Mod <mod> -x2Include "<regex>" -logFile unity/X2ModKit/Logs/build_<mod>.log`
   The result is `mods/<mod>/assetbundle/windows/<mod>_assets` plus a `.manifest` sidecar. The game skips the sidecar; the validator reads it to resolve refs. Check: `grep -nE "error|Exception|X2BundleBuilder|Exiting batchmode" <log> | tail`.
   Several agents share Unity: **wait** until no `Unity.exe` runs before each step, and stop the chain when a step returns non-zero (21 = project open elsewhere). To change a bundle in use, build with `-x2Out <scratch>`, test that file, compare its asset list with the old manifest, then copy both files.
4. Inspect it: `python -c "import UnityPy; e=UnityPy.load('mods/<mod>/assetbundle/windows/<mod>_assets'); print(list(e.container)); [print(o.read().m_AssemblyName, o.read().m_Namespace, o.read().m_ClassName) for o in e.objects if o.type.name=='MonoScript']"`. You want `assets/assets/xenonauts/…` paths and `Assembly-CSharp Xenonauts.GroundCombat.Scripts …`.
5. Template ref: `GC-::-item/weapon/human_xo_<item>.prefab` ↔ `assets/assets/xenonauts/prefab/groundcombat/item/weapon/human_xo_<item>.prefab`. Then `python tools/x2.py validate <mod>` (0 warnings means the ref resolved against the bundle manifest), `deploy`, and `enable`.
6. Verify in game: the user starts the game. At INFO log level (`x2.py logging info`, user OK), `python tools/x2.py log` should show `[ContentPackState] CreateIndex('…<mod>'…) scan summary: … filesIndexed=1` and no `LoadFromFileAsync returned null`. Then run the in-game check from the README.
