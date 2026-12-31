# Big machines: APC with 6 soldiers, giant mech (scout, 2026-12-22)

Question: can a machine stand on several tiles, carry soldiers, turn a turret and bring its own skeleton? Read from code, templates and the MARS prefab. **Nothing was built or seen in game.** GAME = only the game can show it. [?] = my reading, not proven.
Paths: `C/` = `reference/decompiled/Assembly-CSharp/`, `T/` = `reference/vanilla/template/`.

## Verdicts

| Part | Verdict | Effort | Saves | Test that proves or kills it |
|---|---|---|---|---|
| A. Several tiles | **Works with limits:** 3x3, player's side only, straight moves only, outdoors | medium to large | low: the footprint is saved by vanilla | T1 (data only), then T2 |
| B. 6 soldiers inside | **Works with limits:** they ride hidden, do not see or shoot | medium | **medium:** a mission save with riders needs our DLL | T3 |
| C. Turret, two guns | **Works:** two weapons; separate turning needs a small code part | small (guns), medium (turning) | none | T4 |
| D. Own skeleton and clips | **Works as a "puppet"** on a hidden MARS. A complete own actor prefab: not realistic now | medium (puppet), large (prefab) | none | T5 |

**Correction:** `docs/design/slice-1-spec.md:44` says larger footprints "have no code behind them". Wrong. The board supports them for every unit; what is missing is mainly pathfinding.
**Order:** T1 costs one data line. Do it before any modelling: it decides A.

## A. Several tiles

### What the engine already has
- The size of a unit is data: `T/groundcombat/masters/actor/combatant/combatant.json` has `{"tiles":[0,0,0,1,1,1],"$t":"FootprintProfile"}` = x, floor, z, width, height, depth in **half tiles**. 3x3 centred = `[-2,0,-2,5,1,5]`. No vanilla unit uses more than one tile, so this is untested by the developers.
- `C/Common.Boards.System/BoardSystem.cs:320-400` turns the profile into tiles at every step and turn and enters the unit in all of them (`C/Common.Boards/Board.cs:291`). No exception for units. Big props use the same: the boreal fuel tank is `[-1,0,-1,9,1,5]`.
- `BodySize` only changes hit chances. The mouse collider sits on the prefab root. Neither blocks tiles.

| Works on all tiles | Works on the middle tile only |
|---|---|
| blocking tiles for others (`Pathing.Occupied`) | pathfinding (`C/Xenonauts.GroundCombat.Systems/PathingSystem.cs:206-449`) |
| being seen: one visible tile is enough (`SightSystem.cs:1014`) | own view, own line of fire, range |
| blocking shots, once per unit (`InterveningUnitFinder.cs:23`) | being shot at: AI aims at the middle; the player's click passes the hovered tile |
| blasts: **one hit per unit**, not one per tile (`ExplosionDamage.cs:132-138`) | melee, medikit, opening things (`MeleeConflict.cs:112`) |
| mouse picking, doors that stay open, load of a save | crushing (`DamageSystem.cs:397`), fire and gas underfoot, falling, teleporters |
| | claiming tiles while moving (`MoveAnimationAct.cs:865`), spawning, deployment, selection frame, path line |

### What must change for 3x3
1. **He blocks himself.** Only his middle tile is excepted, so with data alone he cannot take one step. Fix: take his tiles off the board during a search: prefix and finalizer on `PathPosition`, `PathAddress`, `Reachable`.
2. **Free space.** Wrap `blocked` in the search returned by `PositionContext` and `AddressContext`: every slot of the 3x3 at the new place must be free or crushable. Walls between tiles are half-tile slots inside the 3x3, so they are tested too. Do not patch `FindViablePositions`: it is generic.
3. **Straight moves only:** set `cardinalOnly` in the same two methods. The switch exists.
4. **Turning:** the profile is rotated and rounded, ragged at 45 degrees. For our unit always use the unrotated square (prefix on `CreateAndAttachFootprint`). This is why **3x3 is right and 2x2 or 2x3 is not:** those swing onto other tiles at each turn. The APC can still *look* 2x3 inside its 3x3.
5. **Map edge:** a footprint that sticks out counts as invalid and then blocks nothing. Point 2 covers it.
6. **Crushing:** listen to `MovingToReport` and apply the vanilla rule to the whole new row.
7. **Reach:** melee, medikit and boarding measure to the nearest of his tiles. Aliens otherwise cannot attack him in melee: all tiles beside his middle are his own.
8. **Claims:** another unit moving at the same moment could step into his path; add his tiles to the check.
9. **Spawn and deployment:** only the clicked or drawn tile is checked (`DeploymentFragment.cs:190`, `GroundCombatInitialization.cs:244`). A soldier can be placed inside him. Needs a check, or place him by code.
10. **Looks of the UI:** frame, halo and path line at 3x scale.

Left out on purpose: AI use of big units (its map layers read single tiles). Aliens get no 3x3 machine in this step. Stairs, jumping, teleporters: forbid by flags.

**Where he fits:** UFO doors are 1 to 2 tiles inside, 3 (`ufo_ext_door_3tile`) to 6 (Battleship) outside. Dropship floor: 18 tiles (Chinook), 15 (Dragonfly, Shrike, Skyhawk). He takes 9, so the squad must start inside him, or he starts beside the ship. Height: the default storey is 1.5 units (`C/Common.Boards/BoardParam.cs:46`); a mech of 2.5 x human height sticks through ceilings. Outdoor machine. GAME.

### Routes

| Route | Hooks | Risk | What the player notices |
|---|---|---|---|
| **a) real 3x3** | about 8 to 10 | medium: pathfinding is used everywhere, but every hook acts only on our unit | right: blocks, is hit and seen on 9 tiles, needs wide streets |
| b) one tile plus invisible blockers | more than a) | high: 8 extra entities to move, save, hide from AI and target choice | the same at best, with odd targets |
| c) big in looks only | 0 to 1 (scale exists for `mesh` looks) | none | soldiers stand inside him, he walks through houses |
| d) needs space only where he stops | a) without 2 and 6 | low to medium | right when standing, slides through walls while driving |

**Smallest that feels right: a) with the limits above.** d) saves little, because he blocks himself there too. c) is the fallback if T1 or T2 fails. Drop b).

## B. Soldiers inside

**Model in vanilla:** a carried body. `RemoveBodyActorFromBoardAndHide` (`C/Xenonauts.GroundCombat.Systems/GCInventorySystem.cs:150`) = `LeaveOnBoard()`, keep the `Address`, `Hide()`. Back on the map (:120-145) = new `Transformation`, `Show()`, `JoinOnBoard()`. Not usable: extraction (ends his mission), teleporters (never leave the map), our Caller (counts, not people), mind control (changes the owner).

- **Boarding:** a command on the selected soldier beside the APC, cost in TU. **Leaving:** a command on the APC, onto free tiles at the ramp. Our modules have no such button yet; a hotkey or the vanilla dialog (`ShowDialogCommand`, used by the skill choice) is enough for the test.
- **Who sits where:** a key on the soldier's and the APC's `History`, as `CallerStore` does. It is saved.

| Matter | What happens | Needed |
|---|---|---|
| Sight | he drops out, but his last view stays merged into the squad's (`SightSystem.cs:530`) | clear his field of view |
| TU | refilled each turn for every conscious unit (`GroundCombatLogicSystem.cs:443`) | set to 0 while inside |
| Commands | squad list keeps him, he can be selected | block orders with `IsMemberOfOnBoard` |
| Morale, stress, bleeding | keep running over the player's units | fine; bleeding should run on |
| Camera | goes to his `Address` | move the `Address` with the APC |
| Reaction fire | he joins overwatch with TU left (`OverwatchSystem.cs:123`) | solved by TU 0 |
| Load | vanilla restores hidden units **only if unconscious** (`GroundCombatPostDeSerializationSystem.cs:158-172`) | our own repair after loading |

- **APC destroyed:** listen to his death, put all riders on the nearest free tiles, with damage. If no tile is free they need a rule (suggestion: unconscious on the wreck).
- **Mission ends:** units with neither `Address` nor body item are skipped and never come home (`C/Xenonauts.Strategy/GCToStrategyMissionReturnParameters.cs:310`). So the `Address` must follow the APC: then riders are inside or outside the zone exactly as he is.
- **APC extracts:** mark every rider as extracted too, otherwise the mission does not end (`AbortMissionGCObjective.cs`).
- **Last free soldier rides:** no defeat. He is still controlled and conscious (`EliminatePlayerGCObjective.cs`).
- **Safest rule for the first version:** put everybody out before mission end and before extraction.
- **Strategy:** one unit = one seat; riders keep their own seats. The dropships allow 1, 2 or 3 vehicles by tier (`StrikeTeamMechanicalMembersLimit`). An APC that costs more seats needs new strategy code: leave it out. **Start inside: yes:** let them spawn normally and board by code at `GameBegin`.
- **Without the DLL:** a mission save with riders has conscious units off the map that nothing brings back. Strategy saves are not affected.

## C. Turret

- **MARS today:** the whole body turns towards the target in 45 degree steps and pays TU. Then `AimIK` swings only the gun socket (`right_palm`) on to the target; its other bone slot is empty. A bone `turret_CTRL_EX` carries the upper hull, but nothing turns it for aiming.
- **Two guns: take two weapons,** `Primary` main gun and `Secondary` machine gun. One is active at a time. Two fire modes on one weapon share ammo and damage, so they cannot be a cannon and a machine gun. For "one mount" build both barrels into the turret model and give the weapon prefabs only a `muzzle`.
- **Turret turns alone:** `ResolveConflictAct.cs:79` asks the fire mode for `FaceToUse` (default yes). Vanilla sets it for other abilities; fire modes have no data field for it, so add it by code when the ability is built. `TurnAct.CanTurnTo` must also say yes (`FirearmAbility.cs:94`). Then turn the turret bone ourselves. The view cone still follows the hull [?]. Useful for A too: he shoots without turning his footprint.
- **Model needs:** separate bones for hull, turret (yaw) and barrel (pitch), a socket that follows the barrel, `muzzle` at each barrel end.

## D. Own body with own skeleton

- **What an actor prefab carries (MARS):** `MechanicalDataBehaviour`, `MechanicalIkControl`, `CombatantAnimations`, `Animator`, `Rigidbody`, `CapsuleCollider`, `AimIK`, `BodyMapBehaviour`, `DestructibilityScript`, `EntityTransformController`, `EntityLifecycleController`; left and right palm, `UIAnchor`, groups `undamaged` and `destroyed`, drop shadow.
- **Why not a complete own prefab:**
  - Firing waits for animator states: raise weapon, aim, shoot, idle (`FirearmAbility.cs:260-275`). An own controller without exactly these states and their `CombatantStateTransitionListener` **hangs the shot**.
  - Weapon clips are matched by the clip objects of vanilla's controller, which our bundle cannot reference (`docs/art-pipeline.md`, controller trap).
  - About ten script stubs with FullInspector text data; `AimIK` lives in a second assembly (`Assembly-CSharp-firstpass`).
- **Harridan test:** our mesh is bound by bone name to a living vanilla skeleton, the vanilla renderers are hidden. No own bones, so no use for wheels or mech legs.
- **Puppet (recommended):** keep the vanilla MARS as invisible driver (rules, shots, waiting times, sockets). Hang our own model below it with **its own `Animator`, controller and clips**, all from our bundle. The trap does not apply: our controller knows only our clips. A small script plays idle, walk, turn, shoot and death from the unit's speed and events, turns wheels and turret, and moves the MARS palm to our barrel each frame so that shots start there.
  - APC clips: none needed, wheels and turret by script. **Do the APC first.**
  - Mech clips: idle, walk loop, turn, shoot, death. Feet slide if walk speed and tile speed differ. GAME.
  - Scale the child, never the root: the root scale is rewritten at every move (`EntityTransformController.cs`).
  - The puppet must follow show/hide, fog and destroyed state. Mouse collider: enlarge the MARS capsule.

## Tests in the game, in this order
1. **T1, data only:** a test mod gives the MARS actor `[-2,0,-2,5,1,5]`. Right if he cannot move at all, soldiers cannot enter the 8 tiles around him, he is seen and picked on each tile, and all this survives save and load. **If the 8 tiles stay free, route a) is dead.**
2. **T2, code:** points 1 to 4 of A. Drive through a street, past a corner, along the map edge, and beside walls, then turn on the spot. Kills it: he gets stuck, or the path preview stutters.
3. **T3:** board one soldier into a normal MARS, end the turn, save, load, drive, leave, end the mission. Then the same with the MARS destroyed. This does not need A.
4. **T4:** MARS with `FaceToUse` off fires to the side. Right if the shot leaves the barrel and the hull stays.
5. **T5:** a plain box with four wheels as puppet on a MARS: move, shoot, fog, destruction, load.

T1, T3, T4 and T5 are independent of each other and need no finished model.
