# unity/

`X2ModKit/` — Unity **2022.3.62f2** project used only to build mod AssetBundles (prefabs, models, materials, textures for tier C/D art). Driven in batchmode by agents; open in the Editor only to debug.

- `Assets/Editor/X2BundleBuilder.cs` — `-executeMethod X2BundleBuilder.Build -x2Mod <mod> -x2Include <regex>` → `mods/<mod>/assetbundle/windows/<mod>_assets` + `.manifest` (pack root is always `xenonauts` [V code]).
- `Assets/Editor/X2PrefabFactory.cs` — FBX → vanilla-shaped weapon prefab (+ Standard material, importer settings, bounds/socket log).
- `Assets/Editor/X2AnimDump.cs` — loads the **game's** bundles in the Editor and samples vanilla AnimationClips (Generic or Humanoid) into JSON: rest pose + per-frame local TRS. Used for the Harridan preview (2026-12-21); `blender-game-model` §9.
- `Assets/Editor/X2SkinFactory.cs` — skinned FBX → "skin prefab" on a **copy of a vanilla skeleton** loaded from the game bundles (bones rebound by name, bind poses recomputed, optional ÷scale). `Assets/Editor/X2SkinCheck.cs` — loads the mod bundle + game bundles, rebinds onto a live vanilla instance, samples vanilla clips, reports floor/rigidity. First used for the Harridan (`art-creature` §7).
- `Assets/Editor/X2FxFactory.cs` — effects on ground tiles: `Strike` builds the slice 8 strike marks (per-tile wrapper + quad, own shaders `XO/StrikeFlat`, `XO/StrikeColumn`); see `art/xo_slice8_fx/README.md`.
- `Assets/GameStubs/` — stubs of game MonoBehaviours (namespace/class/fields copied from vanilla type trees) so prefabs reference the game's scripts; no logic.
- Content goes under `Assets/Assets/xenonauts/<type>/<screen>/…`, mirroring game paths, with new names (`human_xo_…`) so nothing shadows vanilla. Current content: the Harridan skin (`…/psyon/xo_harridan_skin*`, enemy on hold), xo_brute_shield (own bundle), and the `_xo_next` weapon bundle `xo_overhaul_assets`: Division rifle, machinegun (`heavy`), minigun and cannon, MAG and Pulse rifles, Rail, Sonic and AntiMatter rifles and heavies, Alien Dark rifle and LMG (40 prefabs; Dark guns built with `-x2Glossiness 0.05`, everything with `-x2Emission 1.0` except minigun and cannon 1.5). Rebuild that one with `-x2Mod xo_overhaul -x2Out <abs>/mods/_xo_next/assetbundle/windows -x2Include "(human_xo_(division_(rifle_mk[123]|minigun|cannon|heavy)|(mag|pulse|rail|sonic|antimatter)_rifle|(rail|sonic|antimatter)_heavy)|alien_xo_dark)"`; extend the regex when adding guns, or the old ones drop out.
- `Library/ Temp/ Logs/ Build/ UserSettings/` are generated (git-ignored). First open/build generates the rest of `ProjectSettings/`.

Playbook: `.claude/skills/art-bundle/SKILL.md`.
