---
name: unity-cli
description: Driving Unity 2022.3.62f2 from the command line for this repo — locating/installing the editor, the one-time human licence step, batchmode flags, first project open, X2PrefabFactory/X2BundleBuilder entry points, reading logs, common failures. Use before any Unity run (art-bundle, art-model, art-retexture).
---

# Unity from the command line

Status 2026-12-21: installed and licensed; prefab and bundle builds verified in batchmode (~1 min each) and proven in the game.

## Facts (verified)
- Game engine = **2022.3.62f2** (revision `7670c08855a9`); `unity/X2ModKit/ProjectSettings/ProjectVersion.txt` pins the same. Never use another version (bundles must match).
- Project: `unity/X2ModKit` (Packages: modules + `com.unity.cloud.gltfast` 6.8.0 → first open needs network). Editor scripts: `Assets/Editor/X2BundleBuilder.cs`, `X2PrefabFactory.cs`; game-script stubs `Assets/GameStubs/` (namespace `Xenonauts.GroundCombat.Scripts`, compiled into Assembly-CSharp so prefabs reference the game's classes).

## 1. Locate / install (human first)
- Hub default: `"C:/Program Files/Unity Hub/Unity Hub.exe"`; editor default: `"C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor/Unity.exe"`. Check: `ls "C:/Program Files/Unity/Hub/Editor"`. Record the real path in `docs/art-pipeline.md` (setup checklist) once known.
- **Human-only, once:** install Hub (interactive installer — silent winget did nothing here), sign in, Preferences → Licenses → *Add* → *Get a free personal licence*. Agents cannot do this.
- Editor install via Hub CLI [?]: `"C:/Program Files/Unity Hub/Unity Hub.exe" -- --headless install --version 2022.3.62f2 --changeset 7670c08855a9` (Windows Mono build support is part of the Windows editor; no extra module needed). List: `… -- --headless editors -i`. Needs admin rights → usually the user runs it or installs from the Hub UI ("Install Editor → Archive → 2022.3.62f2").

## 2. Batchmode (Git Bash, repo root)
```
U="C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor/Unity.exe"
"$U" -batchmode -nographics -quit -projectPath unity/X2ModKit -buildTarget StandaloneWindows64 \
     -executeMethod <Class.Method> [custom -x2… args] -logFile unity/X2ModKit/Logs/<step>.log
```
- `-quit` exits after the method; an exception in the method → non-zero exit + `Aborting batchmode due to failure` in the log.
- Only one Unity instance per project (close the Editor GUI first, else "It looks like another Unity instance is running with this project open").
- Run long steps with `run_in_background`; first open imports packages + builds `Library/` (several minutes).

## 3. First open (once)
`"$U" -batchmode -nographics -quit -projectPath unity/X2ModKit -buildTarget StandaloneWindows64 -logFile unity/X2ModKit/Logs/first_open.log` → must end with `Exiting batchmode successfully now!` and no `error CS`. Generates the remaining `ProjectSettings/*` (commit those) and `Library/` (ignored).

## 4. Our entry points (verified 2026-12-21)
- Prefab: `-executeMethod X2PrefabFactory.FromArgs -x2Model Assets/Assets/xenonauts/model/groundcombat/item/weapon/human/<family>/human_<family>_<name>.fbx -x2Prefab Assets/Assets/xenonauts/prefab/groundcombat/item/weapon/human_xo_<item>.prefab -x2Tex Assets/Assets/xenonauts/texture/groundcombat/item/weapon/human/<family>/human_xo_<item>` (copy the FBX and PNGs into the project first; the stem picks up `_basecolor/_ao/_normal/_metallic.png`; `-x2Kind item` for non-weapons; `-x2ModelScale 0.66` and `-x2Glossiness 0.3` are the defaults). The factory configures the FBX importer itself. Log line: `[X2PrefabFactory] … muzzle=True left_handler=True tris=… bounds(root space)=…`, plus mesh, muzzle and left_handler positions. Check that the muzzle is at +Z with forward (0,0,1) and the length is about 0.66 × the model length.
- Bundle: `-executeMethod X2BundleBuilder.Build -x2Mod <mod> -x2Include "<regex>"` writes `mods/<mod>/assetbundle/windows/<mod>_assets` plus `.manifest`. The pack root is always `xenonauts` [V code]. Log: `[X2BundleBuilder] <mod>: N assets → …`. Then `art-bundle` steps 4–6.
- Anim dump (verified 2026-12-21): `-executeMethod X2AnimDump.FromArgs -x2BundleDir <game assetbundle/windows dir> -x2Bundles "generated_model_groundcombat_1;generated_prefab_groundcombat" -x2Rig <fbx asset path> -x2Clips "<fbx>;<fbx>" [-x2Prefab <prefab>] -x2Out <json>`. The Editor loads the game's 2022.3 bundles directly (about 30 s); log lines start with `[X2AnimDump] clip …`. Details: `blender-game-model` §9.
- Add `-buildTarget StandaloneWindows64` to every call, so the editor doesn't switch platforms.
## 5. Read the log
`grep -nE "error|Exception|Aborting|X2PrefabFactory|X2BundleBuilder|Exiting batchmode" unity/X2ModKit/Logs/<step>.log | tail -40` (logs are long — use a `scout` for anything more).

## 6. Common failures
| Log says | Fix |
|---|---|
| `No valid Unity Editor license found` / licensing client errors | user opens Hub, signs in, re-adds the Personal licence |
| `This project was last opened with a different version` / upgrade prompt | wrong `Unity.exe` — use 2022.3.62f2 only |
| `error CS…` in `Assets/Editor` or `Assets/GameStubs` | fix the script (batchmode won't run `-executeMethod` while scripts don't compile) |
| `executeMethod class 'X2…' could not be found` | compile errors above, or a typo in Class.Method |
| prefab shows `missing script` in game / `[ContentPackState]` errors | stub namespace/class/field names differ from the game's — re-dump with `unity_extract.py prefab` and compare |
| package resolution errors on first open | network needed for `com.unity.cloud.gltfast`; retry online |

## Verified on this machine (2026-12-21)
- Editor: `C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor/Unity.exe` (`-version` prints 2022.3.62f2).
- Hub is the Microsoft Store (MSIX) build: `C:/Users/szkkt/AppData/Local/Microsoft/WindowsApps/unityhub.exe`. It **does not support `--headless install`**. To install another editor, use Unity's official installer: `https://download.unity3d.com/download_unity/<changeset>/Windows64EditorInstaller/UnitySetup64-<version>.exe`, then `/S /D=C:\Program Files\Unity\Hub\Editor\<version>` (needs UAC).
- The licence comes from the user's Hub sign-in. A batchmode open of `unity/X2ModKit` resolved the entitlements, compiled the Editor scripts and exited 0 (`Exiting batchmode successfully now!`). The log line "Access token is unavailable" is harmless.

