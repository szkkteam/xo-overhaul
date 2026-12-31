# xo_inventory — dependency map (not deployed)

Experiment 1 (2026-12-21): Pouches | Vest | Backpack on ONE loadout screen, kit layout by armour. Design: `docs/design/inventory.md`. Hooks: `docs/code-hooks.md` §2.

## Data it owns (moved here from xo_probe 2026-12-21, so no two mods patch the same values)
| File | Vanilla value → ours | Used by |
|---|---|---|
| `template/groundcombat/masters/loadout/combatant/structure/slot_belt.patch` | Belt `BoardParams [1,5,5,1,1]` → `[1,5,8,1,1]` (max kit board; the per-armour mask uses part of it) | `structure/humanoid.json` → `humanoid_xenonaut.json` / `humanoid_create.json` → every humanoid loadout (soldiers, also humanoid aliens and locals — they get no mask, see "fallback") |
| `template/groundcombat/masters/loadout/combatant/structure/slot_backpack.patch` | Backpack `[0,0,0,1,1]` → `[1,5,5,1,1]` (max backpack board) | same chain |

Board width must stay **5**: both loadout prefabs lay the cells out with a `GridLayoutGroup` (FixedColumnCount 5, cell 56 px) in a 280 px column. The code sets `constraintCount` = board width anyway, but a wider board would overflow the column.

## Armour templates the layout file names (vanilla, both screens share the relative path)
| Layout | Armours (`item/armour/human/xenonaut/…`) | Weight |
|---|---|---|
| light | `tactical`, `tactical_tutorial`, `stealthsuit` | 6–8 |
| medium | `combat` (Defender), `guardian`, `guardian_v2`, `warden`, `exosuit` (Vanguard), `hazard` | 6–16 |
| heavy | `colossus`, `colossus_v2` | 60 |
| fallback (vanilla, no mask) | everything else: aliens, locals, civilians, `mechanical/*` (vehicles), modded armour | — |
| noArmour (vanilla, no mask) | slot owner without armour — also covers GC setup, where items may be placed before the armour | — |

Armour key = `ItemRequestSystem.Util.GetItemReference(armourItem).GetAssetDescriptor().GetRelativePath()` (works for items and pending item requests, strategy and GC).

## Item sizes that shape the layouts (vanilla masters, `[x, floors, z]`)
primary weapon 5×2 · secondary / medikit / protective secondary 3×2 · armour 5×5 · inventory module 2×2 (Belt only) · briefcase 4×3 · ammo, grenade, generic item 1×1.
So: a 5-wide block carries a spare rifle; a 3-wide block a pistol/medikit; 2×2 pouches take modules, grenades, mags.

## Code (`src/` → `assembly/common/XoInventory.dll`)
| Hook | Why | Both worlds? |
|---|---|---|
| postfix `InventorySystem.CanAddTargetToSlotStepTest` (protected static) | the one board placement test: drag/drop (`CanAddOrSwap`/`TryAddOrSwap` → `CanAddToSlot(pos)`), `TryFitInInventory` auto-fit, `GCInventorySystem.AutoSort`. Rejects disabled cells and footprints spanning two blocks | yes |
| postfix `StrategyInventorySystem.OnSlotChanged` | armour added → re-check Belt/Backpack items against the new mask; misfits are moved to the first valid cell, else returned to base stores (`RemoveFromSlot` + `ReturnItemToInventory`, the vanilla `ValidateSlotableInSlot` path) | strategy |
| postfix `ArmoryInventorySlotWithBoardController.OnCreate` / `GCInventorySlotWithBoardController.OnCreate` | attach `XoBoardView` (tile dim/tint/labels, hide empty trailing rows, slot title, lazy re-validation in the Armory) and activate the prefab's dormant `backpack_row` | yes |
| `XoFitView` on the list that holds `belt_row` + `backpack_row` (Armory `loadout/container`, GC `inventory_slots_container`) | 1.1.0 fit, see below | yes |

Prefab facts (UnityPy dump 2026-12-21): `soldier_editor_element` → `loadout` (`ArmoryLoadoutController`, dict already maps Primary, Secondary, Belt, **Backpack**, Armour) → `container` (VerticalLayoutGroup, padding top 185, spacing 40) → `loadout_profile`, **`backpack_row` (inactive)**, `belt_row`, `attachments`. GC `inventory_panel_element` → `master_container` (centred, ContentSizeFitter) → `upper_row` → `actor_loadout` (`GCLoadoutController`, dict has **Backpack**) → … → `primary_row`, `secondary_row`, `belt_row`, **`backpack_row` (inactive)**. So the backpack view exists in both screens; only its row is switched off.

## Fit (1.1.0, made loop-free in 1.1.1)
- 1.1.1: 1.1.0 measured `master_container height − list height` and read rects every 0.25 s, while it was itself changing `actor_loadout.minHeight`, the row scale and the panel scale. The values chased each other, and the stacked/side mode probably flipped too, so the GC panel kept resizing. Now the fit runs on dirty events only (BoardView decorate, `OnEnable`), 2 frames later, max 4/s. Inputs are only the panel root (1080, never modified), the unscaled preferred heights of the master rows other than `upper_row`, the other list rows, and the kit/pack rows. Outputs (scale, minHeight = computed list height, column width, panel scale) are never read back. A change is applied only if the mode changes or the scale moves more than 2 %.
- Bug in 1.0.0: in GC, `actor_loadout` has `LayoutElement minHeight 604` and its child `inventory_container` is centre-anchored with a ContentSizeFitter. The content grew past 604 and `upper_row` didn't, so the Ground panel (`lower_row`) overlapped the backpack.
- Now: the list's VerticalLayoutGroup gets `childScaleWidth/Height = true`, and `belt_row` + `backpack_row` get `localScale s`. In GC, `actor_loadout.minHeight` = `inventory_container` height (honest layout, Ground goes below).
- `room` = Armory: `loadout` rect height; GC: panel root height × 0.95 − (master_container height − list height). `base` = padding + other rows + spacing. `s = (room − base)/(kit + pack)`, clamped to ≤ 1. If s < `minScale` (0.55): side-by-side (wrapper `xo_kit_pack_row` with a HorizontalLayoutGroup, the column `LayoutElement` widened to s·(kitW+packW)+12), `s = (room − base)/max(kit, pack)`. GC last resort: `master_container` scaled to 0.97 × the screen. Logged as `fit …`.

Not touched: carry-over to GC (`EquipLoadoutFrom` copies `slotAddress`, `GroundCombatInitialization.InstantiateItem` places items at those addresses without a check — same board dims on both screens, so positions survive), TU costs, HUD quick items (still Belt only).
