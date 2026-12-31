# Slice 6 facts from the code (scout, 2026-12-22)

Questions 1, 4, 5, 7, 8 of `slice-6-spec.md`, plus a) ranks, b) repair and upkeep, c) two-handed vehicle guns. Data side: `scout-data.md`.
Paths: `C/` = `reference/decompiled/Assembly-CSharp/`, `T/` = `reference/vanilla/template/`. "Prefab" = read from the bundle `generated_prefab_groundcombat`. Nothing here was built or seen in game; lines marked GAME only the game can show.

## Changes to the spec
1. **Vaulting mechs (C, D, E): change.** Rules allow it, but the Andron has no clip for vaulting over cover and none for ladders. He would slide over. Give Spiritwolf, Timberwolf and Walker stairs, doors and steps up/down only, or accept sliding after a look in game.
2. **Scale (C): needs code.** Today `scale` works only for `mesh` looks. Held items stay at vanilla size, which is wrong for turrets and for the Goliath's shell: add a switch per look (`scaleHeld`).
3. **`facing` (F1): keep.** One clean hook. The origin of a blast needs its own rule (see 5). No forecast and no AI know about it.
4. **Repair (D): change.** Vehicles come home fully repaired. "Repair time rises with the hull" and "faster repair" as workshop reward have nothing to act on: cut them.
5. **Scimitar (D): keep.** LMG and smoke launcher can both be carried; only one is in hand at a time.
6. **Wreck cover (F2): possible by data, unproven.** Vanilla has no example of a blocking prop spawned on death. Leave it first on the cut list.
7. **Mechs need `Interact`** in their flags, or they open no manual doors. The master does not have it.

## 1. Scale without a mesh swap: NO today, small change
- `mods/_xo_next/src/Looks/LooksConfig.cs:80` reads `scale` only in the `mesh` loop. `LooksModule.Dress` calls `HoldScale` only through `PutOnSkin` -> `SkinBinder.Bind` (`SkinBinder.cs:65`); the texture route (`Repaint`) never does. A `body` look without textures leaves `Dress` before that.
- Needed: read `scale` in `AddBody`, do not leave early when it is not 1, call `HoldScale` after `Repaint`.
- **Root:** `C/Common.Scripts/EntityTransformController.cs:13` writes the root scale again whenever the unit moves; our `LookView.LateUpdate` puts it back. This works for any body.
- **Held gun:** `LookView.Hold` shrinks every child of a palm that has a `WeaponDataBehaviour`, so it stays at vanilla size. Turrets and the drone shell are such items too (`C/Common.Boards.System/SwitchItemAct.cs`, `EquipMainhand`, `EquipOffhand`). For Hunter, Siege and Goliath they must follow the body: pass no `heldItem` test.
- **Collider: follows** (it sits on the root). Capsule radius / height: Andron 0.30 / 1.40, power-armour Brute 0.28 / 1.46, MARS 0.34 / 0.80, heavy Cyberdrone 0.18 / 1.30 [prefab]. It is used for the mouse (`C/Common.Picking/Raycast.cs:29`), so a big unit is easier to click and can cover the tile behind it.
- **Hits: do not follow.** Chance comes from the board, `StoppingChance` and `BodySize` (`C/Xenonauts.GroundCombat/InterveningUnitFinder.cs:41`, `InterveningCoverFinder.cs:59`).
- **Selection frame: does not follow.** It is an object of its own, placed on the tile (`C/Xenonauts.GroundCombat.UI.Fragments/SelectionFrameFragment.cs:599, 875`).
- GAME: feet, overlap with neighbours, height of the health bar.

## 4. What `vehicle.json` expects
- Body: nothing about a turret. The gun hangs on the palm of whatever prefab the ArmorID gives.
- Set these in every own actor (`T/groundcombat/actor/combatant/mechanical/xenonaut/mars/default.json` does): `Rank` (master: `mars`), `BodyID` group `xenonaut`, **`RecoveredBody`** (the master has none: no wreck, only a warning, `C/Xenonauts.GroundCombat.Systems/GCInventorySystem.cs`, `CreateBodyItemFromStatus`), and the flags.
- Master flags: `Move,Turn,VaultDescending,Crushing,EMPVulnerable,PsionicInvulnerable,InvisibleInventory`. `InjuryImmune` is only in the MARS actor.
- `StoppingChance` 50 (soldiers 25): a machine blocks more shots at units behind it.
- **Falling:** species `mechanical` has no fall animation (`C/Xenonauts.GroundCombat.Animation.Acts/FallingAct.cs:106`); he drops in his idle pose.
- **IK repair: YES**, it runs under a `mechanical` key. `BruteIkRepair.Repair` tests components and bone names, never species or key. With the switch `bruteik` off only the Chieftain gets a safe body (`BruteIkModule.cs`, `Fallback`): add the Enforcer there.

## 5. Armour, attacker and facing: YES, both known
- Armour is read in `C/Xenonauts.GroundCombat.Abilities/SingleTargetDamage.cs:191` and used in `HandleInterveningArmourDamage` (private). Bullets, melee, throws and blasts all end there.
- Vanilla already compares facing and shot direction for shields (`TryAndHitShield`, same file).
- **Hook:** prefix on `HandleInterveningArmourDamage`, only when `armour` is `target.Wearing().Value` (it also runs for the shield) and the target is `EMPVulnerable`. With H = armour, P = penetration after reduction, f = 0.75 or 0.5: add `max(0, H-P) - max(0, f*H-P)` to `direct` and `stun` when they are above 0. The result equals armour x f, and nothing is written to the armour.
- **Direction:** the hook has `conflict` but no report. For shots and melee use `conflict.AttackerAddress`. In a direct rocket hit the blast centre is the target's own tile: the direction is zero, and `Vector3.Angle` then gives 0 = front. Use the attacker's place there too.
- Fire, mines and death blasts have the effect itself as attacker (`C/Xenonauts.GroundCombat.Systems/DamageEnvironmentEffect.cs`): full armour when the direction is zero.
- EMP is added after armour: `facing` does not change it.
- **Forecast:** the shot window shows hit chance only, no damage (`C/Xenonauts.GroundCombat.UI/GCShotInfoFragment.cs`). Nothing to adjust, but the player gets no warning before the shot.
- **AI: not the same path.** `GetAIDamageScore` (`SingleTargetDamage.cs:360`) uses raw damage without armour or facing. Aliens will not look for flanks.

## 7. What a destroyed vehicle leaves
- The tile becomes free: `Pathing.None`, no `StoppingChance` (`C/Xenonauts.GroundCombat.Animation.Acts/DeathAct.cs:234ff`). The body stays as a picture, the wreck lies as an item in the ground container.
- **Data route to a blocking wreck:** `EnvironmentEffect` on the actor, trigger `LifeStatus` `Dead`, handler damage with an explosion and `spawnInExplosion`. The heavy Cyberdrone and heavy Servitor do this (`T/groundcombat/actor/combatant/drone/default/cyberdrone_heavy/default.json`), with smoke at chance 0.
- The death state is set before the event (`DeathAct.cs:58, 66`), so the tile is free for the prop. Cover masters are `Impassable` (`T/groundcombat/masters/blueprints/simple/cover/cover.json`).
- `ExplosionDamage` always works with at least 1 damage; use `nonDestructive`.
- `destroyed_mars.prefab` is an effect that lives 10 seconds, not a prop. `destroyed_mars_ares.prefab` was not opened.
- GAME: whether the prop appears, blocks, and survives a save.

## 8. Can a `mechanical` actor vault, climb, use doors, stairs, teleporters
| Way | Rules | Proof |
|---|---|---|
| Vault, climb | yes, by flag only | `C/Xenonauts.GroundCombat.Systems/PathingSystem.cs:206ff` |
| Manual doors | only with `Interact` | same, `canStaticInteract` |
| Automatic doors, stairs, teleporters | yes, no flag, no species test | same; `TeleporterSystem.cs:46` |
| Dropping one floor (`JumpDown`) | yes, no flag asked | same |

- No species test in pathing or movement. Vanilla Androns have no vault or climb flags (`T/groundcombat/masters/actor/combatant/andron/andron.json`).
- **Clips** [prefab `animations^<family>^2h^...`]:
  | Set | over cover | step up / down | ladder |
  |---|---|---|---|
  | `andron` (default), `andron_guard` lmg | **none** | one shared clip | **none** |
  | `sebillian_brute` lmg, rifle (Enforcer) | yes | yes | yes |
  | `human` rifle | yes | yes | none in this set |
- A missing clip does not crash: the game makes an empty one and moves the unit in a straight line (`C/Common.Boards.System/MoveAnimationAct.cs:70`). `docs/art-pipeline.md` says vaulting comes from the controller `basic`; movement does not use that.
- So the Enforcer may climb and vault. GAME: how the sliding Andron looks.

## a) Ranks `sniper` and `gundrone_heavy`: free
- `Rank.Sniper()` exists (`C/Xenonauts.Common.Components.Combatant/Rank.cs:176`); no caller found. `gundrone_heavy` does not occur in the code.
- The AI tests only `civilian` and `soldier`, and `soldier` only for humans (`C/Xenonauts.GroundCombat.Systems.AI/GCAISystem.cs:685`). A rank without an entry gets rating 1 (`C/Xenonauts/XenonautsConstants.cs:1003`).
- Searched: Strategy, GroundCombat, Combat, Common and UI folders of the game code; not the third-party ones.

## b) Repair and upkeep
- **No repair time.** When a strike team returns, every member with `FullRecover` is healed completely (`C/Xenonauts.Strategy.Systems/StrikeTeamSystem.cs:473`). Mechanical actors get that flag by default (`C/Xenonauts.Strategy.Factories/StrategyArchetypes.cs:1103`), and no vanilla actor file overrides it. The armoury also shows them at full health (`C/Xenonauts.Strategy.UI/StrategyUILogic.cs:513`).
- Without the flag they would heal like soldiers: 1.5 to 2.5 HP a day, one rate for the whole base (`StrategyActorHealthSystem.cs:61, 138`). A 480 HP Enforcer would need most of a year. Do not remove the flag.
- `RepairSystem` serves things with `Repairable` and `HitPointRegenerate`, in vanilla aircraft.
- Full health = `HitPoints` of the ST actor when it is generated (`C/Common.Systems/ActorGenerationSystem.cs:127`); the 60 `UnmodifiedHitPoints` in the master do not matter.
- **`Expense` is monthly:** `C/Xenonauts.Strategy.Systems/FundingSystem.cs:44`. Per hull by data. Vehicles have no difficulty multiplier of their own (`BasicExpenseModel`).

## c) `TwoHanded` vehicle guns: do NOT block the second slot
- `Primary` and `Secondary` are two slots of size 1; the rules on the vehicle guns ask for species or rank, not hands (`T/groundcombat/masters/item/weapon/weapon_secondary_vehicle.json`). No hands test found in the slot code.
- `Hands` decides only what is held: `C/Common.Boards.System/EquipSet.cs:90` clears both hands for a `TwoHanded` item. So LMG and smoke launcher are both carried, and the tank switches between them.
- A `TwoHanded` LMG also hides an `OffHand` gun (`vehicle_smg_*`): MARS with ballistic LMG shows both, with Gauss, Laser or Plasma LMG only one. The table's "secondary visible" is therefore wrong for the Scimitar with those guns.
- GAME: whether switching costs TU.
