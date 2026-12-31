# xo_inventory — load-bearing gear (design, 2026-12-21)

User goals: fully customisable gear (pouches, vest, backpack), the player decides what goes where, and TU cost depends on position (vest, belt and pouches quick; backpack slow). It is a code mod (decided). Pillars P5 and P4.

## Facts (probe, [G])
- Grids are data. Belt `BoardParams` 5×8 shows in the loadout screen.
- The backpack slot exists on every soldier, but the UI has no panel for it. The loadout UI only shows slots registered in the prefab-filled `CommonLoadoutController.inventorySlotControllers` (`docs/code-hooks.md`).
- Move costs come from `InventoryMovementS` (data, source→target matrix, TU) through `CalculateCostOfMove` (code hook).

## UI: experiment first: one screen (user, 2026-12-21)
Try **Pouches + Vest + Backpack on one screen**, with the kit layout depending on armour type (light/heavy), e.g. pouches 2×2 or 2×3 and different vest sizes. The kit board is the Belt board cut into blocks by a per-armour layout mask (disabled cells form the gaps; items may not span blocks). The backpack is a second grid view on the same screen. **If it doesn't fit or the game can't handle it, fall back to the tab design below** (same layout data).

### Built: experiment 1 (`mods/xo_inventory` 1.0.0 → 1.1.0, 2026-12-21)
- **The backpack panel already exists** in both prefabs: `soldier_editor_element` → `loadout/container/backpack_row` and GC `inventory_panel_element` → `…/inventory_slots_container/backpack_row`. Both are **inactive**, and the loadout dictionaries already map `Backpack` to them. So nothing is cloned: the mod switches the row on. This is more robust than cloning.
- Kit = Belt board `[1,5,8]`, backpack `[1,5,5]` (data patches, max sizes). **Width stays 5**: the cells are laid out by a `GridLayoutGroup` (FixedColumnCount 5, 56 px) in a 280 px column.
- A mask per armour (`assembly/common/kit_layouts.json`, read by the DLL, live-reloaded) cuts both boards into blocks. Placement rule: every footprint cell must be in **one** block. Fully disabled trailing rows are hidden, so light armour shows a short kit. Disabled cells are dark, blocks are tinted by kind (vest blue, pouch orange, pack green) with a small label, and the slot titles read `Kit · Light` / `Backpack · Light`.
- When the armour changes (and when a soldier is opened in the Armory), misfit items move to the first valid cell (kit, then backpack). Otherwise they return to the base stores.
- Fit (1.1.0, after the in-game GC overlap of the backpack and Ground panels): **scale kit + backpack rows together to the free height** of the loadout list (the other rows keep their size; the Armory spacing is 40 → 20). In GC, the loadout's fixed 604 px min height now follows its content, so the Ground panel moves down instead of overlapping. **Below 0.55 the backpack goes beside the kit** (the column widens). GC last resort: the whole panel scales to the screen. Empty trailing rows are hidden on both grids. Rules and formulas: `docs/design/inventory-code.md` §Fit. 1.1.1: the fit is event-driven and analytic (fixed references, never measures its own output); every block has a 2 px frame.
- **[G] 2026-12-21 (1.1.0):** Armory with Colossus: Backpack·Heavy 5×4 above Kit·Heavy, and everything fits. GC: the panel kept resizing (feedback loop, fixed in 1.1.1, untested). Adjacent pouches were hard to tell apart (frames added in 1.1.1).
- **[G] 2026-12-21 (1.0.0):** the light layout, tints and dark gaps show; disabled cells refuse items; items keep their positions into the mission; the backpack shows in both screens. GC bug: the backpack overlapped the Ground panel (fixed in 1.1.0, untested). Colossus untested (get it with F10 `item colossus`).
- Not in it: TU costs, HUD quick items (still Belt only), carrier items, tabs.

### Layout file format (`kit_layouts.json`, serves the tab UI too: one tab per board, blocks inside)
```
boards:   { kit: {slot: Belt, width, rows, title}, backpack: {slot: Backpack, …} }   # informational + titles; real size = slot_*.patch
layouts:  { <id>: { label, kit: [block…], backpack: [block…] } }                      # a board missing from a layout stays vanilla
block:    { id, kind: vest|pouch|pack|<any>, x (column 0..w-1), y (row from top), w, h, label }
armour:   [ { match: [<armour template path without .json>…], layout: <id> } … ]     # ordered, first match wins; exact, path-suffix, or prefix if it ends with "/"
noArmour: "<id>" | ""   fallback: "<id>" | ""                                          # "" = vanilla grid (no mask)
ui:       { fitToScreen, minScale, armorySpacing, hideEmptyTrailingRows, showLabels, colors: { disabled, disabledOutline, label, <kind>, <kind>Outline: [r,g,b,a] } }
```
The armour key is the template's relative path, the same on both screens (`item/armour/human/xenonaut/colossus`). The log prints every key it sees (`armour seen: …`).

## Fallback UI: tabs (user proposal, agreed 2026-12-21)
- **One grid view with a tab bar: `Vest | Backpack`** (later `Vest | Pouches | Backpack`, or one tab per equipped carrier). Clicking a tab re-targets the existing Belt board controller (`ArmoryInventorySlotWithBoardController`) to that slot. We do not clone a second grid into a fixed prefab layout. This fits small resolutions and is less fragile across game updates.
- **Drag between tabs:** dropping an item on a tab header moves it into that container's first free space. Hovering a tab while dragging switches to it.
- **Always visible summary** under the tabs: `Vest 18/40 · Pack 12/16 · 31 kg`, so the hidden tab's contents and the weight stay in view.
- Same component in both places: the strategy Armory (`ArmoryLoadoutController`) and the ground-combat inventory (`GCLoadoutController`, `InventoryPanelElement`).

## TU rules (first pass; numbers live in `balance/`)
| Action | Strategy (loadout) | Ground combat |
|---|---|---|
| switch tab | free | Vest/Pouches free; **opening the Backpack costs TU** (taking the pack off), once per turn |
| move vest/pouch → hands | — | cheap (e.g. 4 TU) |
| move backpack → hands | — | expensive (e.g. 12 TU, plus the open cost) |
| reload from vest/pouch | — | the weapon's `ReloadCost` |
| reload from backpack | — | `ReloadCost` + 10 (vanilla already charges +10) |
| grenade/medikit use | — | cheaper from a chest pouch (skills *Quick Pin* and *Triage* stack) |
Quick reload and HUD quick items stay **vest/belt only** (vanilla behaviour, now a feature: "the backpack must be unpacked").

## Customisation (phase 2 of the mod)
- **Carriers are items:** vests, chest rigs and backpacks of different sizes. Equipping one sets the board size of its slot through armour `InventorySlotAddEffects` + `BoardParams` ([?], test first). Heavier carriers cost weight and Strength.
- **Pouch zones inside the vest:** rectangles of addresses (chest row, belt row, leg pouches). Each has its own draw cost (code: `CalculateCostOfMove`, `ReloadWeaponAct`).
- Skills and mutations modify these costs (`docs/design/soldier-skills.md`: Belt-Fed, Quick Pin, Bandolier, Pack Mule, Quickdraw).

## Build order
1. Tab bar plus backpack tab in the Armory (re-targeting the Belt controller). Prove it in game.
2. The same in ground combat, plus the open-backpack TU cost.
3. Position-based move and reload costs (`CalculateCostOfMove`, `ReloadWeaponAct`).
4. Carrier items that change board sizes, and pouch zones.
5. The summary line and drag-onto-tab.

## [G] Experiment result (2026-12-21)
The one-screen layout **works**. Armory and ground combat both show Kit·Light (vest + P1/P2 pouches, tinted, dark gaps) and the Backpack grid. Disabled cells refuse items, and items keep their places from loadout into the mission. Open: Colossus/heavy layout not tested yet (not available early; use F10 `item`). In ground combat the backpack overlaps the Ground panel, so a fit-to-space fix is in progress. **Decision: keep the one-screen design; tabs stay only as a fallback.**

## [G] 1.1.1 result (2026-12-21)
Heavy layout (Colossus) confirmed on **both screens**. Armory: backpack 5×4 above kit (vest 5×3 + P1/P2/P3). Ground combat: kit above backpack, Ground panel pushed down, **no resize loop**. The 2 px block frames separate P1/P2/P3 clearly. The vanilla "Total item move cost / Available TU" box in GC is the natural place to show position-based TU costs. **Layout phase done; next is TU rules by position.**

**Status:** position-based TU rules are parked in `docs/backlog.md` (backlog #1), not being built yet.
