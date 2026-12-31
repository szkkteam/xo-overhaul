# Chieftain look (red power armour + helmet)

**Route: runtime repair of the vanilla prefab, no bundle.** ArmorID stays `large_powerarmor_helmet`
(`actor/combatant/brute/default/large_powerarmor_helmet^default^default.prefab`, in vanilla, used by no armour).

Why not our own prefab copy: a bundle cannot reference vanilla's `basic` AnimatorController, and the game's weapon animation sets are keyed by the *clip objects* of that controller. A copy has other clip objects, so nothing would match and the body would stand in a T-pose. Fixing that needs code anyway, plus about ten stubbed scripts and a copy of the game's mesh and textures. The repair is about ten fields.

## What the C# engineer adds to XoOverhaul.dll

1. Copy `art/xo_enemies/brute/src/BruteIkRepair.cs` (compiles against the game DLLs) into `src/Enemies/`.
2. Harmony **prefix on `Xenonauts.GroundCombat.Scripts.HumanIkControl.OnEnable`** (declared, non-public) calling `BruteIkRepair.Repair(__instance)` in a try/catch with `Overhaul.ErrorOnce`. Prefix, not postfix: `OnEnable` switches the IK components off, and FinalIK initiates their solvers at that moment.
3. Own `IModule` (`bruteik`) in `Overhaul.Factories`. No other gate is needed: it acts only when the palm offset is null, AimIK has no bones and the Bip001 bones exist (the two vanilla power-armour brutes), and only once per body.
4. Set the armour's ArmorID to `large_powerarmor_helmet`. Do this together with step 1–3: without the repair the unit drops its IK and may hang a shot.

## Fields

Paths from the prefab root. `S1` = `Bip001/Bip001 Pelvis/Bip001 Spine/Bip001 Spine1`; no `Skeleton/` level here, unlike `large_light`.
`LA` = `S1/Bip001 L Clavicle/Bip001 L UpperArm`, `RA` = `S1/Bip001 R Clavicle/Bip001 R UpperArm`.

| Component | Field | Broken | Repaired (= `large_light`) |
|---|---|---|---|
| HumanIkControl | `LeftHandPalmOffset` | null | `LA/Bip001 L Forearm/Bip001 L Hand/LeftPalm` |
| AimIK | `solver.bones` | empty | `Bip001 Spine` 0.5, `Bip001 Spine1` 0.7, `RA` 0.9, `RA/Bip001 R Forearm/Bip001 R Hand` 1.0 |
| LookAtIK | `solver.head.transform` | null | `S1/Bip001 Neck/Bip001 Head` |
| LookAtIK | `solver.headWeight` / `bodyWeight` | 0.5 / 0.5 | 0.75 / 0 |
| FullBodyBipedIK | `references.leftForearm` / `leftHand` | L Hand / LeftPalm | `LA/Bip001 L Forearm` / `…/Bip001 L Hand` |
| FullBodyBipedIK | `references.rightForearm` / `rightHand` | R Hand / RightPalm | `RA/Bip001 R Forearm` / `…/Bip001 R Hand` |
| FullBodyBipedIK | `solver.effectors[5]` position / rotation weight | 0 / 0 | 1 / 1 |
| FullBodyBipedIK | `solver.chain[1].bendConstraint` goal / weight | null / 0 | new child `IKTarget:OutwardArm` of `S1`, pos (0, 0.01, 0.5), rot (0.5, -0.5, -0.5, -0.5) / 0.3 |
| all three | `fixTransforms` | true | false |
| FullBodyBipedIK | last step | | `SetReferences(references, solver.rootNode)` rebuilds chains, effectors and limb mappings |

Left alone: `HumanoidDataBehaviour.head` is null, as on the vanilla small Sebillians.

## Data

- `mods/_xo_next/data/groundcombat/enums/armor_identifiers.patch` appends `large_powerarmor_helmet`; vanilla's list lacks it and its validator rejects unknown values.
- Corpse portraits: `texture/groundcombat/ui/item/corpse/brute^default^large_powerarmor_helmet^{dead,stunned}^default^default.png` (225x300).

## Evidence

Unity 2022.3.62f2 with the vanilla bundles and the game's decompiled FinalIK. `HumanIkControl` itself was a stand-in that copies its enable/start/late-update order. Sources: `art/xo_enemies/brute/src/unity_tests/` (scratch project, not part of the kit).

| Play mode, alien LMG, target up and to the side | IK control | Muzzle off target | Left palm off grip |
|---|---|---|---|
| `large_light` (healthy vanilla) | on | 0.03° | 0.00 cm |
| `large_powerarmor_helmet` as shipped | switched itself off | 24.98° | 11.30 cm |
| `large_powerarmor_helmet` repaired | on | 0.03° | 0.00 cm |

- The aim, idle, run, shoot and death clips move the body. Three alien LMGs (magnetic, plasma, fusion) reach the grip. Melee has no clips for this family, so no melee Chieftain.
- Images: `art/xo_enemies/brute/renders/chieftain_ik_check.png` (rows: healthy, shipped, repaired), `chieftain_portrait_vs_vanilla.png`.
- Rebuild portraits: `unity_tests/Portrait.cs` (`X2CLIPS=lowcov_hitreact@0.5`, `X2YAW=140`, `X2SIZE=2048`), then `python art/xo_enemies/brute/src/portrait.py <render.png> <out folder>`.

## Only the game can show [?]

- The Harmony prefix fires for the spawned Chieftain, and he aims up and down with the left hand on the gun.
- The enum patch is applied before the armour template is checked (no `armor_identifiers` error in the log).
- The portrait appears on his corpse and when he is stunned.
