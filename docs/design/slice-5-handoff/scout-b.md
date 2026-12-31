# Scout B: slice 5 section J, items 4-7 (2026-12-22)

Read only; nothing run in game. `D/` = `reference/decompiled/Assembly-CSharp/`, `V/` = `reference/vanilla/template/groundcombat/`.
Tags: **[V]** vanilla data · **[V code]** decompiled code or our code · **[?]** inferred.

## 4. Ranks and MindControl

- No behaviour found for `alpha`, `elite`, `general`. No C# call to `Rank.Alpha/Elite/General()` outside `D/Artitas/DataLoadedEnums.cs`. AI rank tests are Civilian/Soldier for humans only (`D/Xenonauts.GroundCombat.Systems.AI/GCAISystem.cs:685-692`); commander morale bonus lists human ranks only (`D/Xenonauts.GroundCombat/GroundCombatConstants.cs:1951ff`). Corpse/loot comes from `RecoveredBody` on the actor. [V code]
- Rank does name things: loadout and crew keys `<species>^default^<rank>`, lifesigns label `Rank.Localize` and known-crew (species, rank) (`D/Xenonauts.Strategy.UI.Components/LifeSignsRowController.cs:31`). [V code] A new rank may show as unknown until registered [?].
- Our code keys on rank: Praetor = `brute` + `general` (`mods/_xo_next/NOTES.md`). `psyon` + `general` does not collide. [V code]
- AI uses any castable attack-layer ability, species-independent (`D/Xenonauts.GroundCombat.AI.Layers/AttackLayer.cs:341`, `D/.../GroundCombatEntityExtensions.cs:571-596`). Needs: [V code]
  - BOTH abilities: `MindControlAttack` (108) queues an `AbilityEvent` with the literal name `MindControl` (107) (`D/Xenonauts.GroundCombat.Abilities/MindControlAttackAbility.cs:137`);
  - `PsionicStrength` > 0 (`:64`), `DamageEquivalance` > 0 and `ImportanceScale` > 0 (`PsionicConflict.cs:141-149`: AI worth = DamageEquivalance x target bonus x scale). Vanilla leader: 500, LineOfSight360, 1 cast per round (`V/actor/combatant/psyon/default/leader/default.json`) [V].
  - A child of that actor inherits all of it. Mesmerize (106) is morale/TU damage, not mind control.
- A **pinned** psyon can still cast: cost 0 TU, CastPrecondition has no suppression test; the AI even logs it (`D/Xenonauts.Combat.Data.AI.Behaviors/CombatantAttackAIBehavior.cs:407`). [V code]

## 5. EnvironmentEffect, spawn on death, Symbiote

- Death trigger + actor spawn works by types: `LifeStatusEnvironmentEffectTrigger` (`$t 134`, Mask `Dead`) + `SpawnActorEnvironmentEffect` (`$t 137`). Trigger fires on `CombatantLifecycleEvent` from `DeathAct.cs:66` (gibbed too); the Servitor already uses it for its blast [V]. The exact pair is not in vanilla data as far as seen: play test [?].
  - Unconscious gives no brood (Mask `Dead`).
  - Actor needs `EnvironmentEffect`, `EnvironmentEffectState` Active and `GameLogic` containing `EnvironmentEffect` (copy the set from `V/masters/actor/combatant/drone/servitor.json`). [V]
- Controller: `Controller` if set, else the source's controller/owner (`SpawnActorEnvironmentEffect.cs:173-190`). Set `"alien"`, as `V/blueprints/common/common/simple/effect/environmental/weapon_effects/biter.json` does. AI weights are set up for it. [V code]
- Count: one handler = one unit. `AllowMultiSpawn` = one per **footprint tile of the source** (not neighbours, `:70`). For three: three handlers, `SpawnStyles: ["SpawnAsOccupant","TriggerSpawnAnim"]` (picks a free walkable tile, own or adjacent). Without SpawnStyles the unit goes on the corpse tile. Stacking of three in one frame: [?].
- Victory check is at `TurnBeginObjectiveCheck` (`EliminatePlayerGCObjective.cs:29`), spawn is `QueueTask`: brood exists before the check. [V code]
- **Symbiote = `biter`. No crew file lists it** (grep of template_producers) [V]; it comes from the biter launcher/gas blasts. Its master kills it after **3 round ends** (`Countdown 3` + `KillEnvironmentEffect`, `V/masters/actor/combatant/biter/biter.json`) [V]. So a Broodling child, and the spec fallback "two Broodlings stand beside her", dies by itself after 3 rounds unless the child replaces `EnvironmentEffect` (empty list [?]). Other traits to override: 20 HP, chemical resistance 100. [V]

## 6. Servitor, Auto Heal, EMP

- Weapon: `alien_servitor_cannon` "Alien Burst Cannon", 20 energy, 10-shot burst, 999-shot integrated cell, no reaction fire. Heavy: 32 damage, AP 6. [V `V/item/weapon/`]
- Master already **explodes on death: 40 kinetic, radius 2**, nonDestructive (`V/masters/actor/combatant/drone/servitor.json`) [V]. The Scuttler must replace `EnvironmentEffect`, or it keeps the kinetic blast.
- `Auto Heal`: passive; when a **friendly** unit (not itself) with meta `Healable` loses HP, survives conscious, and is within 5 tiles in sight (360), it heals 50 % of that damage, rounded up (`D/Xenonauts.GroundCombat.Abilities/AutoHealAbility.cs:45-115`). Organic aliens have `Healable` (`V/masters/actor/combatant/alien.json`; Brute, Psyon included through it); the Servitor's own meta does not list it. [V] The Scuttler inherits Auto Heal: a `Scuttler next to the Psion Master` keeps healing him. Clear `GCAbilityDefinitions` if unwanted.
- EMP: `empDamage` is added to **HP** damage only if the target is `EMPVulnerable`, after armour, ignoring resistances (`SingleTargetDamage.cs:228-231`). It is **not stun**. [V code] Spec check 4 "death stuns a droid" is wrong: it takes HP off.
- `direct: 0, stun: 0` blast is safe for soldiers. Explosion strength is then `max(direct, 1)` = 1 (`SingleTargetDamage.cs:57-60`), as vanilla's electroshock grenade (Damage 0, EMPDamage 45) [V]. Consequence: any structure in the line absorbs it, so cover and bodies shield what is behind them [V code, ?].
- Also `EMPVulnerable`: Servitors, cyberdrones, sentry gun, all Androns (`docs/modding-format.md:146`): Scuttler bursts hit the aliens' machines and Andronx, and can chain between Scuttlers. [V]

## 7. Mind control

- Duration: `VALUE_MIND_CONTROL_ROUNDS_ACTIVE` = 1 (`GroundCombatConstants.cs:1544`); ability variable = rounds+1 = 2 (`MindControlAbility.cs:61`); counted down at `TurnEnd/Begin` of the **caster's** side (`:111-118`). Death/stun of caster or victim ends it already (`:88-108`); caster death in the victim's turn also refills TU if not suppressed. [V code]
- `EndMindcontrol(state, effect, status)` public static (`:121`) only relinks controller and strips AI parts; it does not end the ability. To release: `state.Stop()` (its OnFinish calls it), found by `AbilitySystem.GetAbilityActiveOnSource("MindControl", master)`. Our `src/Medals/AbilitySystem.cs:114-139` (Snap Out Of It) already does this. [V code]
- Suppressed: `unit.Has<SuppressedGroup>()` or `Suppression() >= Bravery()`; set in private `SuppressionSystem.JoinLeaveSuppressedState` (`D/Xenonauts.GroundCombat/SuppressionSystem.cs:103-113`). Our Praetor and medals modules prefix it and may skip it: use a **postfix** that reads `Has<SuppressedGroup>()`. Stun/death need no hook. [V code]

**Feasible: yes, small (module `psion`), master = psyon + general:**
1. Prefix `MindControlAbility.EndOfTurnMindControlCountdown` (private static, `AccessTools`): if `state.Source` is a master, `__result = false; return false`.
2. Postfix `JoinLeaveSuppressedState`: pinned master with a running `MindControl` -> `World.QueueTask`: `EndMindcontrol`, `Stop()`, and as vanilla does on caster death, `TimeUnitsToMaximum()` if it is the victim's turn and he is not suppressed.
3. Postfix public `Common.RPG.Ability.CanCast`: for `MindControlAttack` with a master as source, false while pinned or while `GetAbilityActiveOnSource("MindControl")` is set. Without this he takes one more soldier every turn (vanilla limit is per round only), and can cast while pinned.
- **Saving:** vanilla serialises the running ability (`Serialize = true`, `MindControlAbility.cs` Create); all three patches are stateless, so nothing of ours is in the save. Module off mid-mission: vanilla countdown resumes. [V code; load not tested]
- **Conflict in the spec (E, last fight):** Master + Praetor in the Eternal guard. A conscious Praetor makes aliens within 8 tiles unpinnable (`NOTES.md`, Praetor), so "pinned" cannot free the soldier there. Use a second non-Praetor guard or accept and announce it.
- Side effect [V code/?]: a held soldier counts for the alien player, not yours (objectives read `Controlling()`); if he is your last conscious one, or you evacuate while he is held, expect loss/MIA. Vanilla has the same for one turn only.

## Not checked
In-game behaviour of 134+137, three-unit spawn placement, empty `EnvironmentEffect` override, save/load with a held soldier.
