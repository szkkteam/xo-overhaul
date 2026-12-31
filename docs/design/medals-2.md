# Medals, second round (approved by the user 2026-12-30, built in `mods/_xo_next`, code 1.23.0; live tests passed; released as 2.5.0 on 2026-12-31 from `_xo_slice15b`, with Steady Hands at no recoil at all)

Researched by Fable, checked against the game code and the user's save. State before: `mods/xo_overhaul/assembly/common/medals.json` (2.4.0). Test scripts: `s16_choice`, `s16_abilities`, `s16_abilities_old`, `s16_kit` (`tools/harness/scripts/`).

**Evidence (save of 2026-12-30, 2.4.0, seventh mission):** Golden Star 9 holders: Executioner 9, Quickdraw 0. Crimson Heart 7: Run For Your Life 5, Second Wind 1, Too Angry to Die 1. Crux Solaris 4: In the Zone 3, Untouchable 1, Lone Wolf 0. No other medal yet. Read with `python tools/x2_soldiers.py <save>`.

**Facts:**
- Accuracy points are multiplied by the fire mode (`FirearmConflict.ComputeModifiedAim`): +10 = about +3.8 on a rifle snap, +2 to 3.5 per bullet of a burst, +6.8 shotgun, +21 scoped, still, crouched sniper.
- Defence is taken off the chance itself, not multiplied (`ProjectileConflict.CalcHitChance`: modifiedAim - defence): 10 Defence is worth 3 to 5 times as much as 10 Accuracy.
- Alien Bravery 45 to 85; pinned when suppression >= Bravery, back to 0 at their turn. `Entity.DeltaSuppression` exists.
- Gallantry Citation: half of the squad dead before recovery (8 of 16). Guardian Angel with 3 patients is reachable: one soldier of the save has 3 in this mission.

| Medal | Points (as today) | Options |
|---|---|---|
| Golden Star | +2 Acc, +1 Ref | Executioner +15 Acc (as today) / NEW Steady Hands: bursts lose no accuracy to recoil (was 40% less: too weak, see `docs/live-tests.md`) / NEW On Guard: reaction fire, Reflexes count 25% higher, +10 Acc |
| Crimson Heart | +3 HP | Run For Your Life (as today) / Second Wind 100% (was 50) / Too Angry to Die |
| Crux Solaris | +3 Acc | In the Zone 15 TU (as today) / Untouchable 20 / NEW Make an Example: a kill gives enemies within 4 tiles of the victim 30 suppression |
| Award for Bravery | +2 Ref, +1 Acc | Close and Personal +15 (was 10) within 6 / NEW Hold the Line: +15 Acc while not moved this turn |
| Award for Courage | +2 Bra, +1 TU | Steel Nerves: 50% less Morale loss from everything / Shake It Off |
| Distinguished Service | +1 TU, +2 Str | Quick Pin 30% (was 20) / NEW Lock and Load: every reload from vest or pouch at half (absorbs Belt-Fed) |
| Guardian Angel | +1 TU, +2 Bra | On Your Feet / Field Medic |
| Award for Valor | +1 Str, +2 HP | Will to Survive / NEW Tactical Sense: 2 Defence per enemy seen, up to 10 / NEW Keep Their Heads Down: +30% suppression from own shots |
| Clear Mind | +3 Bra | Snap Out Of It / Cold Blood +5 up to +15 (was 20) |
| Gallantry | +3 Bra, condition: a quarter of the squad down (was half) | Unbroken / Last Stand |

Dropped: Quickdraw, High Ground, Pack Mule, Leap, Old Hand, Lone Wolf; Belt-Fed goes into Lock and Load. Caps: ability Accuracy +25 per shot, ability Defence 25.
Everyone who chose in 2.4.0 gets one free new choice per medal, at home, never inside a mission. Ids stay.

**Changed against Fable's draft:** Executioner stays 15 and In the Zone 15 (it wanted 10 and 12: on snaps and bursts Accuracy is worth little); Run For Your Life not limited to the wounded (the user's idea and most chosen); Tactical Sense 2/10 instead of 4/16 (Defence counts fully); Guardian Angel stays at 3 patients.
**Hooks:** Steady Hands postfix `CalculateRecoilModifierForBurst`; On Guard `OverwatchSystem.GetInitiative` + `Aim` while `IsOverwatchActive` (that the reaction shot passes `Aim` then: not traced); Make an Example in the death handler; Hold the Line `HasOrWillAttackerMove`; Keep Their Heads Down `WeaponSuppressionDamage` + fly-by; Lock and Load `Costs.Reload`; Gallantry postfix on `Apply`.
