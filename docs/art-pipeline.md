# Art pipeline (agent-driven, no hand modelling)

Operators: Claude Code and Codex CLI (both read `AGENTS.md`/`CLAUDE.md` and this file). Everything below is scripts + APIs; the only human steps are installs, sign-ins and API keys.

## Facts (evidence tags as in `modding-format.md`)
- Engine: **Unity 2022.3.62f2**, Mono, D3D11, no URP/HDRP DLLs seen → built-in render pipeline [V].
- All core art lives in AssetBundles `<install>/Assets/Assets/xenonauts/assetbundle/windows/generated_<type>_<screen>[_N]` (UnityFS v8) with `.manifest` sidecars listing asset paths [V]. Index of all 36k core assets: `python tools/x2.py asset <regex>` (cached in `reference/asset-index.tsv`).
- Reference mapping: template ref `GC-::-ui/item/weapon/x.png` ↔ asset path `texture/groundcombat/ui/item/weapon/x.png`; type folder by extension (png→texture, prefab→prefab, ogg→audio, mat→material, fbx→model); screen GC/ST/NL/MM → groundcombat/strategy/common/mainmenu [V, 99.4% of vanilla refs]. The validator warns about unresolved art refs.
- **Loose PNGs work without Unity**: ship `mods/<mod>/texture/groundcombat/ui/item/weapon/<name>.png`, reference `GC-::-ui/item/weapon/<name>.png` (FileSystem fallback after bundles) [D]. Loose `.ogg` — unknown [?].
- **Prefabs, models, materials, animations need AssetBundles** built with exactly 2022.3.62f2, placed in `mods/<mod>/assetbundle/windows/` (any bundle name since 7.24, no loader DLL; `*.manifest`/`*.meta`/`*.removed`/`manifest.json` skipped, every other file there is loaded as a bundle) [D][V code].
- **In-bundle path prefix = `Assets/Assets/xenonauts/` for every mod** [V code, 7.29]: `AssetDescriptorResolver.InternalResolve` builds `bundleAssetPath = Combine(GetRelativeContentPackDirectory(CoreContentPackPath), "<type>/<screen>/<rest>")` = `Assets/Assets/xenonauts/…` for *all* packs; `ContentPackState.IndexLoadedBundle` indexes `bundle.GetAllAssetNames()` (full lowercase project paths) per pack, and `FindBundleForAsset` finds a custom-named bundle. So a mod asset lives in the Unity project at `Assets/Assets/xenonauts/prefab/groundcombat/item/weapon/human_x.prefab` and the template says `GC-::-item/weapon/human_x.prefab`. Mods are searched before the core pack, so a mod asset at a vanilla path overrides it [V code] → always give new assets new names (`human_xo_…`). Load check: `[ContentPackState] CreateIndex(...) scan summary` (INFO level only).
- **Game scripts on mod prefabs = stubs** [V bundle, G pending]: `Assets/GameStubs/*.cs` compile into the kit's `Assembly-CSharp`, so the bundle's MonoScripts read `Assembly-CSharp / Xenonauts.GroundCombat.Scripts / WeaponDataBehaviour|GroundItemDataBehaviour`, the same identity as vanilla (UnityPy dump), and the player binds them to the game's classes. Field names must match the decompiled class (`muzzle`, `leftHandHandler`, `ammoProgressBar`; `groundPositionRotation/Offset`, `objectMaxDistanceFromTileCenter`). Bundles carry type trees, so extra or missing fields are tolerated. A prefab variant of a vanilla prefab is not an option: the vanilla prefab, its custom shader and its materials are not in our project. Never put an `.asmdef` in `GameStubs/`.
- **Held weapon attach** [V code]: `AActorDataBehaviour.HoldWeapon` parents the prefab root to the palm with `localPosition 0`, `localScale 1`. So the root origin is the grip. `FirearmAbility` uses `WeaponDataBehaviour.muzzle.position/forward` (+Z) for the shot, and `SwitchItemAct` instantiates `item.Prototype()`.
- Held weapons: template exposes `Prototype` (prefab) + `ItemAnimationSetID` (rifle/pistol/shotgun…); pivot/grip orientation matters — a known pain point in other mods [D]. Vanilla robot units exist to reuse: `prefab/groundcombat/actor/combatant/mechanical/xenonaut/mars_*`, `…/drone/default/cyberdrone*`, `…/servitor/default/servitor*` [V].
- Official guidance: reuse an existing `Prototype` prefab unless you really add a model [D].

## Measured vanilla (UnityPy 1.25.4, `unity_extract.py`, 2026-12-21) [V]
**Units/scale.** Soldier mesh ≈1.25 u tall (capsule h 1.24). Weapon meshes are authored at ≈real metres (rifle 0.80–0.99 u long) and placed under a `model` child with **scale 0.66** → ≈0.53–0.65 u in game. Rule: author new weapons in real metres, keep `model` scale 0.66.

**Weapon axis/origin.** Unity **+Z = muzzle, +Y = up**, X = width (≈centred). **Origin on the pistol grip** (top of the grip, under the receiver; ballistic mesh Z −0.287…0.702 → ~29 % of the length from the butt). Blender equivalent: muzzle −Y, up +Z (FBX −Z fwd / Y up / bake space transform; UnityPy OBJ export negates X — verified in source).

**Weapon prefab** (`prefab/groundcombat/item/weapon/human_<name>.prefab`, layer 0):
```
human_<name>   WeaponDataBehaviour{muzzle:Transform, leftHandHandler:GameObject, ammoProgressBar:GameObject[]=[]}
               GroundItemDataBehaviour{groundPositionRotation=(0,0,90), groundPositionOffset=(0,0.01,0), objectMaxDistanceFromTileCenter=50}
  model        scale 0.66
    <mesh>     MeshFilter+MeshRenderer: [main material, draw_increment_stencil <xenonauts/DrawHidden/IncStencil>]
    muzzle     at the barrel tip (ballistic (0.026,0.10,0.70)), rot 180° about Z
    left_handler  foregrip (ballistic (0.005,0.07,0.32))
```
| vanilla asset | tris | mesh size w×h×len (u) | main material / shader | maps |
|---|---|---|---|---|
| human_ballistic_rifle | 4,501 (+ mag 200) | 0.07×0.22×0.99 | `xenonauts/environment_shader` (custom, not usable by us) | `_diffuse` 512² DXT1 only (normal/spec/ao 512 exist but unused) |
| human_laser_rifle | 5,572 (+6 decal quads, 512² decal set) | 0.13×0.21×0.82 | **Standard** | 1024² `_basecolor` DXT1, `_normal` DXT5, `_metallic` DXT5 (R=0 everywhere, A=smoothness ≤0.75), `_ambientOcclusion`, `_emissive` |
| human_plasma_rifle | 6,510 | 0.06×0.23×0.80 | **Standard** | same 1024² set |
| soldier (tactical2) | ≈18k (body 10.9k, head 6.4k, pack 0.8k), 51 bones | 1.25 tall | Standard (Specular setup) | body 2048² D+N; head 1024 D + 256 N |
| Psyon (psyon_armour_light_red) | ≈20k in 7 SkinnedMeshRenderers under `Variants` (PysonBody 6.5k/29 bones, PsyonArmor 7.9k/36, Helmet 1.9k, BackArmor 1.0k, ArmsArmor 1.2k, LegsArmor 1.2k, ThighArmor 0.6k; helmet/arms/thigh inactive in light armour) | 0.90×0.40×**1.31** tall (bind pose) | Standard (Specular setup) | 2048² DXT1 colour per material (+ N/AO/spec on body) |
| MARS tank (mars_steel) | ≈41.6k in 4 SkinnedMeshRenderers (base 16.4k/14 bones, armour 10.6k/1, turret 4.3k/1, tracks 10.3k/50) | 0.65×0.6×0.85 | Standard | per part 4096² albedo + 2048² AO, **no normal maps**; ARES variants share the prefab |

**Alien humanoid (Psyon) rig** [V]: 3ds Max Biped `Skeleton/Bip001/Bip001 Pelvis/…` (3 toes, thumb + 2 fingers, `LeftPalm`/`RightPalm` sockets, FinalIK FullBodyBipedIK/AimIK/LookAtIK, capsule r0.21 h1.2). The prefab's default Skeleton pose **is the bind pose**: joints computed from the dump overlay the mesh exactly (relaxed crouch, bent knees, arms forward). Pelvis 0.547, knee 0.31, head joint 1.04, head top 1.30. Mesh assembly: each OBJ is centred on its own pivot. Place it at `Variants (0,0.67,0)` + child pos, mapped Unity (x,y,z) → Blender (−x,−z,y). Tools: `art/xo_enemies/harridan/src/psyon_reference.py` (assemble/measure/render), `psyon_joints.py` (dump → joint JSON), `_char_render.py` (fixed character cameras), `make_sheets.py` (labelled sheets). First look model on this rig: Harridan (`art/xo_enemies/harridan/`, 19.4k tris, built on Psyon joints ×1.30) [V renders, not in game]. Scale risk [?]: a 1.30× prefab scale also scales held weapons, because `HoldWeapon` parents them with localScale 1 under the palm. Before rigging, decide between prefab scale and a dedicated taller rig.

**Psyon animation clips** [V, 2026-12-21] (route: `blender-game-model` §9 "Animating on a vanilla skeleton").
- **Where they live:** sub-assets of `model/groundcombat/actor/combatant/psyon/*.fbx` in `generated_model_groundcombat_1`. There are 218 Psyon clips, all 30 fps.
- **Two rigs.**
  - The officer fbxs match the `psyon_armour_*` prefab Skeleton: thighs under Pelvis, 3-segment toes, default pose identical to the prefab. Their clips are **Humanoid** (147 muscle curves, plus 16 generic curves on toe sub-joints; Avatar with 40 human bones).
  - The engineer fbxs are **Generic** on a different hierarchy (thighs under Spine, 1-segment toes). They hold the only `jet_up`/`jet_idle`/`jet_down` clips.
- **Officer clip names.**
  - `psyon_officer_rifle.fbx`: aim, startshoot, shoot, endshoot, idle1, idle2, lowcov_{crouch,idle,stand,aim,startshoot,shoot,endshoot}, run_start, runLtoR, runRtoL, run_endL/R.
  - `psyon_officer_rifle_vault.fbx`: death, hitreact, lowcov_hitreact, grenade_aim, grenade_throw, vault, climbup, jumpdown, jumpdown3m, ladder_3m, and the vault transitions.
  - There is no walk clip.
- **No root motion:** Bip001 is constant in every clip and the Pelvis carries the motion. Runs play in place; X2 moves units in code.
- **Vanilla toes dip into the floor:** the Toe1 chain curls up to 5 cm below the floor in run and crouch. A boot that is rigid on Foot gets pushed 8–12 cm under. Drive the toe box from Toe0 instead (see the Harridan rig).
- **Decoding:** UnityPy reads clip metadata (names, lengths, bindings, `m_TOS` paths) but not the streamed/dense curves. `X2AnimDump` (Unity batchmode) loads the game bundles directly: about 30 s, works for Generic and Humanoid.
- **Fit:** because the officer clips are Humanoid, a taller custom skeleton could retarget them through its own Avatar. Uniform prefab scale is the cheap route.
- **Worked example:** Harridan preview (`art/xo_enemies/harridan/rig/`, GIFs in `renders/anim/`).
- **Which prefab a Psyon officer uses** [V]: armour `item/armour/psyon_officer.json` has `ArmorID psyon_armour_heavy_purple`, so the prefab is `psyon_armour_heavy_purple^default^default.prefab` (all 7 SMRs active, same Skeleton as `light_red`). Its bindposes equal `bone.worldToLocal * smr.localToWorld` in the default pose to 2e-6 (X2SkinFactory log), which proves the default pose is the bind pose.
- **Skin on a vanilla skeleton, test route** [V static, 2026-12-21]: `X2SkinFactory` builds a prefab with a copy of the vanilla Skeleton plus SMRs rebound by bone name. `X2SkinCheck` rebinds it onto a live vanilla instance and samples clips. Harridan: 6 meshes, 19.4k tris, 342/342 bone slots mapped, 39 weighted bones all in vanilla. Helmet top 1.70 m at root ×1.30 (aerials 2.02 m). Feet −0.016 in idle/aim (vanilla −0.016), −0.037 in run. Death end pose: ours −0.39 vs vanilla −0.12 (the back armour sinks). Runtime facts: `art-creature` §7.
- **Measuring skinned meshes in the Editor:** use explicit LBS (`bone.localToWorld * bindpose`). `SkinnedMeshRenderer.BakeMesh` under a scaled parent gave false drift and a missing scale (2026-12-21).

Robot prefab (layer 9): MechanicalDataBehaviour, MechanicalIkControl, CombatantAnimations, Animator, Rigidbody, CapsuleCollider(r0.34 h0.8), FinalIK AimIK, BodyMap/Destructibility/Entity* scripts; `Skeleton/root_EX/...` bones (`*_EX`), `Common/damagestates/{undamaged,destroyed}` meshes, `dropshadow` plane (`xenonauts/dropshadow`), VFX particle systems. → new units = retexture (tier C) only.

**Paths/naming (vanilla wins):** model `model/groundcombat/item/weapon/human/<family>/human_<family>_<name>.fbx`, textures `texture/groundcombat/item/weapon/human/<family>/human_<name>_{basecolor,normal,metallic,ambientOcclusion,emissive}.png`, prefab `human_<name>.prefab`.

**Budgets for agent-made content** (vanilla is the ceiling, not the target): hand weapon ≤ 6.5k tris (procedural specs land at 0.3–2k — fine at game zoom), one 512² (simple) or 1024² (hero) texture set, 1 material + (vanilla) stencil; props ≤ 3k / 512²; robot/vehicle retexture only (4096² albedo + 2048² AO — keep the vanilla sizes when recolouring).

**Inventory icons** (`texture/groundcombat/ui/item/...`, RGBA PNG, transparent): **112 px per inventory cell** — rifle/shotgun/LMG 560×224 (5×2), pistol 336×224 (3×2), grenade 112×112; armour 290×206 or 206×206. Pure **side view, muzzle LEFT**, item fills ~95 % of the width, semi-realistic painted render, flat top light, thin dark outline, soft black halo (alpha ~31 at the edge, fading over ~25 px). `_mask` silhouettes: **24 px per cell high** (rifle 96×24, pistol 48×24), solid white on transparent, same side view. Source template `weapons_5x2.psd` exists. Contact sheet: `art/_reference/renders/vanilla_icons.png`.

## A weapon bundle step by step (Division Rifle, 2026-12-21)
Proven in the build [V] and seen in the game with the right icon [G].
1. Copy the FBX and textures into the kit at vanilla-style paths: `Assets/Assets/xenonauts/model/groundcombat/item/weapon/human/<family>/human_<family>_<name>.fbx`, `…/texture/groundcombat/item/weapon/human/<family>/human_<item>_basecolor.png`. The art source stays in `art/<mod>/`.
2. Prefab: `Unity.exe -batchmode -nographics -quit -projectPath unity/X2ModKit -buildTarget StandaloneWindows64 -executeMethod X2PrefabFactory.FromArgs -x2Model <fbx> -x2Prefab Assets/Assets/xenonauts/prefab/groundcombat/item/weapon/human_<item>.prefab -x2Tex <texture stem> -logFile unity/X2ModKit/Logs/prefab_<mod>.log` (~1 min). The log line `[X2PrefabFactory] …` prints bounds and sockets in root space. Division Rifle: size (0.045,0.193,0.666), muzzle (0,0.059,0.473) forward (0,0,1), left_handler (0.003,0.044,0.211). Vanilla ballistic: 0.65 long, muzzle z 0.46.
3. Bundle: `… -executeMethod X2BundleBuilder.Build -x2Mod <mod> -x2Include "<regex of this mod's asset paths>" -logFile unity/X2ModKit/Logs/build_<mod>.log` gives `mods/<mod>/assetbundle/windows/<mod>_assets` plus `.manifest` (~1 min, 424 KB). `x2.py validate` resolves template refs against that `.manifest`.
4. Check the bundle: `python -c "import UnityPy; e=UnityPy.load('<bundle>'); print(list(e.container))"`. You should see the lowercase `assets/assets/xenonauts/…` paths and MonoScripts with `Assembly-CSharp` and the right namespace.
5. Icon: `blender … --python tools/art/blender/icon_render.py -- --in <fbx> --tex <png> --out art/<mod>/renders/<item>_icon_raw.png`, then `python tools/art/icon.py finish <raw> mods/<mod>/texture/groundcombat/ui/item/weapon/<item>.png --size 560x224 --mask …_mask.png --mask-size 96x24`.

**Blender to Unity import** [V]: a Blender FBX exported with `_game.export_fbx` settings (−Z forward, Y up, bake_space_transform, FBX_SCALE_ALL) imports with identity transforms, scale 1 = 1 m, muzzle at +Z, up at +Y. No rotation fix is needed. `X2PrefabFactory` sets the importer itself: no materials, no animation, imported normals, Mikk tangents.
**Kit project settings:** `GraphicsSettings` fog and lightmap stripping are set to *custom, keep all*. The bundle-only project has no scenes, so automatic stripping could drop the fog variants the game's scenes use [?].
**Still [?] until the in-game check:** binding of stub scripts; the Standard shader copy inside the bundle renders with the game's lighting; the missing see-through-wall stencil material (silhouette behind walls); left hand placement.

## Several guns at once: xo_weapons_division (2026-12-22) — the worked example

Division minigun and cannon, MAG and Pulse rifle (12 prefabs). Measured in the Unity Editor with the game's soldier, clips and FinalIK; not yet seen in game.
- **LMG and heavy weapons use the rifle clips** (`human/new/xenonaut_rifle.fbx`) [V]: model heavy guns as shouldered rifles, not hip-carried.
- **Left hand:** put `left_handler` at Blender (0, −0.285, 0.05) model metres with identity rotation (as on the gauss rifle). Keep the box |X|<0.06, Y −0.38…−0.19, Z −0.05…+0.047 free of geometry. The vanilla `human_accelerated_lmg` handler is turned 180° about Y and twists the wrist: do not copy it.
- **Before Unity:** `art/xo_weapons_division/src/grip_views.py` shows the model with posed-hand guides (`art/_reference/hands/hands_{idle,aim}.obj`) and counts vertices in the hand box (want 0). Give it to the modeller.
- **In Unity:** `src/stage.py <project> <item>=<fbx stem>=<texture stem> …` copies files to game paths and writes `jobs.txt`; `-executeMethod X2PrefabFactory.FromJobs -x2Jobs <file> [-x2Emission 1.5]` builds all prefabs in one run. Marks that differ only in texture share one FBX. `<texture stem>_emissive.png` is picked up when it exists. Emission used: 1.5 for minigun and cannon, 1.0 for all others (pale ice-blue at 1.5 burns out to white). Pulse V1, built at 1.5 with a pale glow texture, washed out to near white in Unity; a dark violet base plus saturated emission fixed it.
- **Lights keep their colour only on black paint** (measured in Unity, 2026-12-22): the game adds diffuse and emission, so a violet rim over violet paint became pure white. Paint 9,8,13 under every light and keep the emission mid-bright (156,147,190; thin inner line 204,197,230) at `_EmissionColor` 1.0. `art/xo_weapons_division/src/rim_tone.py` corrects finished textures.
- **Battle distance check:** `src/unity_tests/battle.py` lays out the shots `near*`/`battle*` of `Grip.cs` (48 degrees, gun 90 px). A detail must be at least 10 mm wide to survive there. The real battle camera is flatter (30 degrees, 14 mm per pixel, see "Effects on the ground"): plan for 15 mm.
- **Alien guns** hang on the same prefab structure as ours and are carried by several bodies. `src/unity_tests/AlienPose.cs.txt` (from the slice 4 harness; adds `lh=y,z` = move the hand socket, `dump` = write the body triangles in gun space) with `alien_jobs.py`, `alien.sh`, `asheet.py` poses them on Sebillian, Wraith, Psyon and Andron. Measured: left hands need about 0.20 m along the gun (rifle socket Y -0.235: Y -0.34 to -0.14, one thumb to -0.37), so nothing may bulge there. Vanilla rifle socket is Y -0.319, LMG -0.218; both work on all four bodies.
- **Fusion guns use metallic, Plasma guns specular workflow:** a recolour of a Plasma gun also needs `_SpecGlossMap`, otherwise the old shell colour shines through (`src/alien_gun_tex.py`). Divide glow maps by the vanilla `_EmissionColor` (Fusion rifle 4.0, LMG 2.53, Plasma rifle 1.5, Plasma pistol 3.68).
- **Posed check:** `src/unity_tests/Grip.cs.txt` (scratch project with the decompiled FinalIK only, never the kit) poses the gun on a vanilla soldier and prints muzzle angle and palm distance; `gsheet.py` makes the sheet.
- **Which clips matter** [V code]: humans have **no reload animation** (the reload event drives only sound and UI; the controller's `Reloading` state is empty) and no walk (only `run_*`). Crouching is `lowcov_*`. Outside aiming the left-hand IK weight is 0, so the hand follows the clip and ignores `left_handler`.
- **Clipping scan:** `src/unity_tests/Clip.cs.txt` steps a gun through all clips on several bodies and writes the penetration depth per body part; `dumpmesh.py` exports the gun meshes first (bundle meshes are not CPU-readable) and `clipsum.py` prints the table. Judge against the vanilla gun in the same clips: vanilla itself sinks its stock 3-4.5 cm into the shoulder when firing crouched. Rifles with the butt at Blender Y +0.28 to +0.29 stay in the vanilla range; the cannon (butt Y +0.34, deep stock) reaches 6.4 cm.
- **Stock length decides the clipping** (measured with the scan): in crouched firing a butt at Blender Y +0.34 sinks 6.4 cm into the shoulder, at Y +0.275 only 3.9 cm (vanilla LMG 4.5, gauss rifle 3.8). Give the modeller **butt at Y +0.275 at most and no height limit**: a pad up to Z +0.14 costs nothing, a low one makes the stock hang. `src/shorten_stock.py <in.blend> <out.fbx> <from Y> <new butt Y>` shortens a finished gun without touching UVs, textures or sockets.
- **Second family set (Rail, Sonic):** `src/rail_sonic_brief.py` writes model and review briefs. Pose the first version in the engine *before* the review pass and put what you see into it: Rail's steel sank into the graphite, Sonic's upward steel lip burned out to a blank square, neither visible in Blender.

## Shields and switchable damaged looks (2026-12-22, xo_brute_shield) — the worked example

Built and measured outside the game; nothing seen in game yet.
- **Prefab:** `X2ShieldFactory.FromArgs` copies the vanilla `human_shield_combat` structure (grip, tilt, ground pose). Author the model in "shield space": Blender −Y = front, Z = up, X mirrored, origin = vanilla shield origin; the left palm is at plate (0.123, −0.023, −0.043) m.
- **Damaged look** [V code, bundle; in game ?]: stub `DestructibilityDataBehaviour` (namespace `Common.Scripts`) on the prefab root with `undamaged` and `damaged` child groups. The game switches when half of the maximum hit points is lost (`DamageStateComponent.IsUndamaged`). The root must have no Animator.
- **Own bundle in a mod that already has one:** `X2BundleBuilder.Build -x2Mod <bundle name> -x2Out <abs or relative mods/<mod>/assetbundle/windows> -x2Include …` writes `<bundle name>_assets` beside the others.
- **Fit check before modelling:** dump the body in palm space for all clips (`art/xo_enemies/brute/shield/src/unity/Fit.cs`, scratch project only), then `check_fit.py` counts vertices behind or in front of the plate. Give the modeller the checker and a "safe plane"; the first model already scored 0.
- **Materials:** metallic 0 in the map like vanilla, smoothness halved, metal darkened (`src/ship_textures.py`). Codex's metal with metallic and high smoothness turned pale lavender from above.
- `unity_extract.py` writes to `art/_reference/extracted/` or `--out`, and refuses `reference/` and the game folder (since 2026-12-22).

## Bodies checked for slice 4 (2026-12-22) — playback in a scratch project, not yet in game
- **Harness:** `art/xo_slice4_check/src/` (`unity/Check4.cs`, `jobs*.py`, `run.sh`, `sheets.py`): real clips, real IK, texture swap like `looks`, bone positions. Copy it for the next body check.
- **Power-armour Brutes** share one material, `brute_armoured` (`_MainTex`, `_BumpMap`, `_EmissionMap`, all 2048). Bare head and helmet differ only by `Helmet_low`, so a second unit needs its own maps.
- **Andron:** `andron_tier3` = mesh `andronWarrior_mesh`, material `andron_warrior_red`; the other tiers = `andronGuard_mesh`, `andron_guard_{green,aqua,blue_dark}`. Set `andron^2h^default^default` takes any two-handed gun. Cover, vault and death come from the controller `basic`. The hand LMG models fit; the MARS gun model does not (its box cuts the arm).
- **Cyberdrones:** the upper shell is the *shield item* (`alien_shield_cyberdrone[_heavy].prefab`), not the body. Without the item the drone is open on top; the body has the same mesh switched off (`upper_heavy_mesh`). The gun sits in `right_palm` (0, 0.80, 0.49), which is the eye. No own death clip.
- **Glow through `looks`:** only textures change, not `_EmissionColor`. The cyberdrone tint is green (0.54, 0.86, 0.29), so red or green glow works, blue or white does not. `cyberdrone_lower_emis` has no emission map; setting one works because `_EMISSION` is on.

- **Built for real (Praetor, droid, Gundrone):** `art/xo_slice4_units/src/`. `posmap.py` (3D position, UV island and part per texel), `paint.py`, one `build_<unit>.py` each, `finaljobs.py` + `run.sh` + `sheets.py` (last check reads the maps from the mod as `looks.json` lists them and the gun from the built bundle). [V] in Unity, not yet in game.
- **Judge colour in Unity, not in Blender** [V]: the game and our kit render in gamma space (`m_ActiveColorSpace` 0), Blender in linear. Paint that looks right in Blender comes out much lighter in Unity: ivory burned out to white, dark brown became tan. Tone against vanilla's white cyberdrone (albedo median 150-185, 95th percentile 231).
- **Gun on a drone** [V]: `X2PrefabFactory` with `-x2ModelScale 1`, model origin = right palm, only a `muzzle` empty and no `left_handler` (its warning is expected). `ItemAnimationSetID` `invisible` still shows the prefab: only `not_animated` hides it.

## Own vehicle on its own rig: Mastiff (2026-12-22) — the worked example, Unity only, not yet in game
Source `art/xo_big_machines/apc/` (order of the scripts in its `NOTES.md`).
- **Rigid machine = one skinned mesh** [V Unity]: every vertex on exactly one bone. All bones point up with roll 0 (`tail = head + Z`), exported with `primary_bone_axis='Y'`, `secondary_bone_axis='X'`, `bake_space_transform=False`: every bone arrives in Unity as X right, Y up, Z front, scale 1, and empties on bones too.
- **Clips:** one Blender action per clip, every bone keyed on every frame, `bake_anim_use_all_actions`, simplify 0. Unity names them `<rig>|<clip>`.
- **Check signs with numbers, not by thought:** print the box of each part before and after a clip. Ramp, hatch, door and "left" were all reversed in the first version. A second script turns the turret through 360 degrees against the hull (`turn_check.py`).
- **Edit-mode pictures of a posed skin** [V]: without `SkinnedMeshRenderer.forceMatrixRecalculationPerRender = true` every shot shows the first pose although the bones moved.
- **Removing buried triangles** (inside other solids; saved 4,000 of 23,500): test points every 2 cm. Ten points per triangle tore holes into big roof plates. A night picture shows such holes at once, because the lit cabin shines through.
- **Two boolean cut-outs never share a floor or roof plane:** the wall between them became one polygon joined by a zero-width line, and triangulation put a black triangle across the room. Offset one cut by 0.005 and shoot test rays through every room (`hole_check.py`).
- **Occlusion of moving parts** is baked per group (turret, doors, hull), otherwise the turret leaves a baked shadow on the roof.
- **Smart UV islands can fold onto themselves** (66 degrees, long connected shapes): stray patches of other colours on flat plates. `uv_check.py` counts overlapping texels; `atlas.py` cuts only those islands again at a flatter angle, down to 0.
- **New UVs need new paint and a new FBX:** never render while the atlas is being rebuilt.

## Own copies of vanilla bodies: controller trap (2026-12-21)

- **A prefab copy in our bundle cannot use vanilla weapon animations by itself** [V code]: `CombatantAnimations` override sets are keyed by the clip *objects* of vanilla's `basic` controller, and a mod bundle cannot reference that controller. Prefer a vanilla prefab plus a small runtime repair or mesh swap. Worked example: `docs/design/chieftain-look.md`.
- **A vanilla prefab that no template uses may be unfinished.** Diff its component values against a used sibling before planning around it (`large_powerarmor_helmet`: no aim bones, no palm offset, arm references shifted by one). Its ArmorID may also be missing in `data/groundcombat/enums/armor_identifiers.json`.
- **Test vanilla prefabs outside the game** [V]: a scratch Unity project loads the game's bundles read-only. Decompiled FinalIK under `Assets/Plugins/` (file-scoped namespaces converted to blocks) and same-name stubs under `Assets/` make the scripts bind, so IK can be measured in play mode. Never put the decompiled code in `unity/X2ModKit`.

## Effects on the ground (2026-12-22, xo_slice8_fx) — Unity only, not yet in game
- **Battle camera** [V]: orthographic, pitch 30 degrees, yaw 45, size 7.5 at the default zoom (4.5 / 6 / 7.5 / 9 / 11), so 13.9 mm per pixel at 1080 lines (`camera/combat_camera_day.prefab`, `camera_day.json`, `GroundCombatConstants.cs:1927`). One tile = 1 m.
- **Cloud prefabs are empty shells** [V]: `effects/environmental/*` carry only a script that places `sfx/smokeandfire/*1x1` on every tile. Render those, not the shell.
- **Fog and night dim the finished picture** [V]: emission does not help on a dark tile, and a Unity `Light` in a prefab does not light tiles. Give the blueprint `LightRange`, `LightIntensity`, `LightAngle`. Fogged tiles keep 0.37 of their brightness [G, measured], although the filter values alone give 0.70 [?].
- **One entity, many tiles** [V code]: a blast creates each spawned effect at its own centre; the tiles exist only in the footprint (`ExplosionDamage.cs:404-429`). Only a prefab with `SimplePrefabFootprintVisualization` (field `prefabGo`) is drawn on the tiles, so even an effect on ONE tile away from the centre needs it. `X2FxFactory.cs` builds wrapper + `_1x1` tile.
- **The light of an effect shines from the entity's address**, not from its tiles (`LightSystem.cs:388-396`): one light with a range over the whole area.
- **Additive colour turns white on snow.** Use alpha blending for a ground mark whose colour carries the meaning, and check grass and snow.
- **Check ground marks at the widest zoom too** [G]: camera size 11 gives 41 px per metre on a 900-line screen (normal 60). Corner marks with lines of 39 mm at 61 % opacity were almost gone there; 65 mm at 90 % with a dark edge hold in the Unity renders [?].
- **Marks over crops** [V bundle; Unity]: the game's path tiles lie on layer 16 at 0.075 m and carry a second material `DrawHidden/BlendWithSource` (`ZTest Greater`), which shines through everything, walls too. For a mark that walls must hide, use the second pass of `XO/StrikeFlat`: `AboveShroudFilter` on every battle camera switches `_CameraDepthTexture` on, and all opaque game shaders write to it (own ShadowCaster or fallback Diffuse). Works in the game [G].
- **Tell units from scenery in a shader** [V code; Unity; in game ?]: a shader cannot see layers, a Unity `Projector` can (`ignoreLayers`). Fallen units go to layer 8 (`UnconsciousAct`, `DeathAct`), living ones are on 9; a colourless projector writes stencil 42, the value the game itself uses for visible units.
- **Check loop and lifetime:** most `sfx/*` prefabs are one-shots (`teleport` is gone after 2 s). `art/xo_slice8_fx/src/Fx.cs` (scratch project) prints loop, size and particle count over 60 s (`info|prefab`) and renders any set of prefabs on real tiles with the game's own light filter (`shot|...`).

## Xenopedia page pictures (2026-12-23, art/xo_xenopedia) — installed, sharpness not yet seen in game

- **Size:** vanilla pages are 1500x1750 without transparency. The game shows the whole portrait picture, about 617x721 px on a 1600x900 screen [G, `art/xo_live/xenopedia_*.png`]; not only its upper square. A page made from an icon under about 400 px looks blurry.
- **Own page:** put `texture/strategy/ui/research/<research id>.png` (1500x1750) into the mod. `tools/xo_pages.py` then takes it as it is, and `gen --pages` never replaces it. `art/xo_xenopedia/src/install.py --write` copies the pictures and connects the pages without rewriting the research projects.
- **Units and armours:** `src/units.py`, `machines.py`, `armours.py` render the game's posed bodies with our textures, transparent, 2400 px. The baked OBJ files have reversed triangles: flip them, or the light comes from the wrong side and the paint looks dark and dull.
- **Drawn icons large:** `src/items.py` runs the old drawing code on a canvas of 8 px per icon px and sends every file to a scratch folder. No redraw needed.
- **Hangar:** `src/hangar.py` recovers the empty hangar of vanilla's vehicle pages from three of them (`hangar/`; the installer uses it for our machines, `--grey` for the plain ground).
- **Guns and aircraft on pages (2026-12-23):** `art/xo_xenopedia/src/guns.py` runs the icon drawing code and keeps the canvas before the reduction (3 px per icon px, a rifle is about 1500 wide); `planes.py` does the same for the slice 7 aircraft (3x). `pages.py` stacks two or three guns of the research. Never enlarge the 560x224 icon.
- **Size:** `install.py` writes painted parts in even colour values (error 1 of 255), a quarter smaller; 98 pages are about 90 MB.
- **Clips that do not interchange need their own picture:** `art/xo_release_ammo/src/ammo.py` (Division, AntiMatter Core, mech cannon, droid guns) and `install.py` there (icon column of `balance/ammo.csv` + templates through `xo_gen.build_ammo`/`build_mech`, only the picture may differ). Droid clips and droid rebuild projects have no table; their templates are hand-written.

## Tiers — always pick the cheapest that delivers
| Tier | What | Needs | Playbook |
|---|---|---|---|
| A reuse | new item uses a vanilla prefab/model/sounds; only stats/text differ | nothing | `add-content` |
| B 2D | new icon/portrait/silhouette PNG (loose) | Pillow (have) · optional image API key | `art-icon` |
| C retexture | recoloured/variant of a vanilla model (e.g. droid paint, armour tiers) — new textures + material + prefab variant | UnityPy (inspect/extract) · Unity 2022.3.62f2 | `art-retexture` |
| D new model | new prop/weapon mesh: procedural Blender script or text/image-to-3D API → Blender cleanup → Unity prefab → bundle | Blender · Unity · optional Meshy/Tripo key | `art-model` |
| D+ new body on a vanilla skeleton | new creature mesh skinned to a vanilla rig, vanilla clips | `art-creature` — preview proven (Harridan on Psyon ×1.30, GIFs) [V]; **test route** = runtime mesh swap (`art/xo_enemies/harridan/ingame`, `X2SkinFactory`/`X2SkinCheck`) built + static check [V], in game [?]; shipping route open (backlog #5) | art-engineer |
| E new skeleton | rig + own clip set | avoid; Humanoid vanilla clips can retarget to a taller rig if needed | (ask user first) |

All tiers start with `art-inspect` (learn the vanilla reference: sizes, prefab structure, textures) and end with `art-bundle` (C/D/E) + deploy + in-game check.

## Layout
```
art/<mod>/                 sources per mod: spec.json, prompts, generated raw files, renders/ (review images)
tools/art/icon.py          Pillow: fit/trim/pad icons to a vanilla reference, contact sheets, optional OpenAI gen
tools/art/unity_extract.py UnityPy: export vanilla textures/meshes, dump prefab hierarchy (needs `pip install UnityPy`)
tools/art/blender/*.py     headless Blender 5.3: proc_weapon.py (parametric spec → FBX + baked maps), normalize.py (clean any mesh → FBX),
                           icon_render.py (ortho side-view Cycles render for inventory icons → icon.py finish),
                           _game.py (normals/triangulate/UV/bake/FBX export), _render.py (iso/side/top previews, origin marker)
unity/X2ModKit/            Unity 2022.3.62f2 project: Assets/Editor/X2BundleBuilder.cs (batchmode bundle build → mods/<mod>/assetbundle/windows/),
                           Assets/Editor/X2PrefabFactory.cs (vanilla weapon structure), Assets/GameStubs/ (game-script stubs, fields from type trees)
art/_reference/renders/    vanilla contact sheets/renders (git-ignored, game-owned; regenerate via unity_extract.py + icon.py sheet)
art/_briefs/weapon.example.json  a complete parametric weapon spec to copy
reference/assets/          older extracts, read-only; new ones go to art/_reference/extracted/ (git-ignored, game-owned — never ship it)
```

## Setup checklist
| Item | Who | Status |
|---|---|---|
| Python Pillow, numpy | — | present |
| `pip install UnityPy` (bundle inspection/extraction) | done 2026-12-21: UnityPy 1.25.4 (user site) | ☑ |
| Blender (`winget install BlenderFoundation.Blender`) | done: Blender 5.3.1 at `C:/Program Files/Blender Foundation/Blender 5.3/blender.exe` (not on PATH) | ☑ |
| Unity Hub + Editor **2022.3.62f2** (`C:/Program Files/Unity/Hub/Editor/2022.3.62f2/Editor/Unity.exe`) | done 2026-12-21: Hub = Microsoft Store (MSIX) build, user signed in (Personal licence); the Store Hub rejects `--headless install`, so the editor came from Unity's official installer (`UnitySetup64-2022.3.62f2.exe /S /D=C:\Program Files\Unity\Hub\Editor\2022.3.62f2`, UAC). Batchmode open of `unity/X2ModKit` verified: licence entitlements resolved, scripts compiled, exit 0 | ☑ |
| Image generation | Codex CLI (`gpt-6.3-astra`, ChatGPT login) has `image_generation` enabled — `docs/codex.md`; or env `OPENAI_API_KEY` for `icon.py gen` | ☑ (Codex) |
| Meshy or Tripo API key → env `MESHY_API_KEY` / `TRIPO_API_KEY` (3D gen, optional, paid) | user | ☐ |

Licences: generated assets must be licence-clean for personal play (paid tiers of Meshy/Tripo; CC-BY models need credit in the mod README). Never ship extracted vanilla art as-is outside the game; using it as a base for a retexture inside a local mod is fine for personal play.

## RULE: Codex review pass on every generated model (user rule, 2026-12-21)
Every model that is generated (by Claude or Codex) gets **one more pass by Codex `gpt-6.3-astra`** before it is shown as done. Codex gets the model's renders, the vanilla reference renders and the spec/script; it looks at them, critiques the model against vanilla, then improves it once and re-renders. Template brief: `art/_briefs/codex_review_pass.md`; run `python tools/art/codex_art.py <brief> -i <our renders> -i <vanilla renders>`. Show the user the before/after comparison.

### Corpse and captive pictures
- When a unit dies or is stunned, the game replaces the `Portrait` of its corpse item [V code: `GCInventorySystem.CreateBodyItemFromStatus`, `BodyItemPortraitKey`]. It looks for `texture/groundcombat/ui/item/corpse/<species>^<group>^<ArmorID>^<dead|stunned>^<ethnicity>^<gender>.png`; every part must match exactly or be `default`. 225x300 (Andron 180x300).
- A `Portrait` in the corpse template is therefore overwritten whenever that search finds a file. An enemy with an ArmorID of its own only needs a file with the right name; an enemy that shares its ArmorID with a vanilla unit needs the field `corpse` in the Looks module's `looks.json` (matched by armour template path; no new code since 1.4.1). Overwriting the vanilla file name changes the vanilla unit too.
- Our names for shared bodies: ArmorID part = name of the armour template (`xo_wraith_stalker`, `xo_shieldbearer`), so a hook can swap that one part of the key. Script: `art/xo_enemies/corpses/src/corpses.py`.

## Aircraft
- [V] The air battle shows planes and UFOs as flat outline sprites, never as 3D models. An own aircraft model is only the source of pictures: battle drawing, icons, health pictures, hangar picture with layers, building pictures. List, sizes, prefab tree and risks: `docs/design/slice-7-handoff/art-models.md`.
- Vector sprites (`.svg` in the bundle) have no texture. `art/xo_slice7_air/corsair/src/vanilla_sprites.py` draws them from their vertex colours.
- Clay kit for aircraft: `art/xo_slice7_air/corsair/src/kit.py` (the vehicle kit plus `loft`, `oct8` body sections and faceted `wing`).
- **Painted top-down pictures without a texture atlas:** Blender renders raw layers once (material/part/height, normals, light, two kinds of shine; `art/xo_slice7_air/common/passes.py`), numpy paints on them in plane coordinates (`paint.py`: camouflage, panel lines, stencils, wear, open bays, plates). Paint changes take 1-2 minutes and no Blender. Light from the lower right, shadow to the upper left, as in vanilla's hangar pictures.
- **Hangar stacking** [V code]: weapon layers (400x120, placed by `PaperDollPivot`) lie under the plane's picture, engine, armour and tank layers (1536x864) above it. A missing layer is skipped without an error: after adding an equipment item or plane run `art/xo_slice7_air/common/coverage.py`.
- **Depth for flat-looking top views** (`depth()` in `paint.py`): rounding towards contours, dark where a place lies lower than its surroundings, cast shadow from the height layer, light edge on upper contours. The Blender light alone looked flat beside vanilla.
- Long renders run below normal priority with six threads: the user may be playing on the same PC.
