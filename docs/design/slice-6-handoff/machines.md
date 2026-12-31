# From the machines agent (slice 6): Hunter, Scimitar, Siege, Spiritwolf, Timberwolf

Generator: `python tools/xo_machines.py gen _xo_next` (tables `balance/hulls.csv`, `hull_plates.csv`; rows with status `final`). **Edit the table or the tool, never the files.** `list` shows what is held back and which pictures are missing. The two 3x3 machines (Mastiff, URSA) come from the same tables; what is special about them stands in `big-machines.md`, "From the machines agent".

## Ids
| Hull | ST actor = project = research | Rank | Armour item = ArmorID | Plates | Wreck (GC / ST) |
|---|---|---|---|---|---|
| Hunter | `xo_tank_hunter` | `xo_tank` | `xo_hunter` | `xo_hunter_composite` | `corpse_xo_tank_hunter` / `wreckage_xo_tank_hunter` |
| Scimitar | `xo_tank_scimitar` | `xo_tank` | `xo_scimitar` | `xo_scimitar_composite` | same pattern |
| Siege | `xo_tank_siege` | `xo_tank` | `xo_siege` | `xo_siege_composite` | same pattern |
| Spiritwolf | `xo_mech_spiritwolf` | `xo_mech` | `xo_spiritwolf` | `xo_spiritwolf_composite` | same pattern |
| Timberwolf | `xo_mech_timberwolf` | `xo_mech` | `xo_timberwolf` | `xo_timberwolf_composite` | same pattern |

- GC actors: `actor/combatant/mechanical/xenonaut/xo_tank/default` (with `Crushing`) and `.../xo_mech/default` (with `Interact`, no vault, no climb). One per rank; Health, Time Units, rank and wreck come from the ST actor, so **every hull has its own wreck**.
- Armour paths: `item/armour/mechanical/xenonaut/<id>`. Plates are children of the hull's armour and have **no ArmorID of their own**: same body, same paint. A hull only accepts its own armour (rule: rank, and Health between the middle values to its neighbours).
- Loadout profile `loadout_profiles/<actor id>`, loadout `mechanical^xenonaut^default^<actor id>`.
- Projects per hull: `<id>` (build), `<id>_wreckage` (rebuild), `<id>_workshop` (half the cash of the rebuild; asks for `xo_field_workshop`, which hides `_wreckage`), and the plates (ask for `xo_vehicle_plates` **and** the hull's research).

## Turrets, prices (after the content review)
- **Hunter and Siege get no turret from their projects.** They take `vehicle_rocket_standard` and `vehicle_cannon_ballistic`, which every base has without limit from day 1; a finished upgrade changes stores and loadout together. Reason: an upgrade cancels every order in work that delivers the item it replaces. The generator now refuses to write such a project.
- Checked by calculation, not in game: in all 466 orders in which the eight cannon and rocket upgrades can be finished, a new hull asks for the turret and ammunition that lie in the stores, also when an old save gets the loadout only afterwards (CatchUp).
- **Prices:** Hunter $250,000 (upkeep $5,000), Scimitar $350,000, Siege $500,000. Per dollar against a M.A.R.S. with the plates of the hull's first day (root of damage x staying power, 1.00 = equal, upgrades already paid): Spiritwolf 1.00, Scimitar 0.92, Hunter 0.91, Siege 0.91 (0.65 at $700,000), Timberwolf 0.74. The Timberwolf cannot be much cheaper: the rule "firepower costs twice a soldier's" stands at 2.1.

If projects are ever held back again (`list` shows it): `xo_machines.py gen _xo_next --ahead ".*"`, `xo_tree.py gen _xo_next --slice 6` (never `--partial --clean`), `xo_machines.py gen _xo_next`.

## For the others
- **Code (`looks.json`) — needed before anyone plays:** the five ArmorIDs have no body of their own. Each needs a `body` entry with `base`: `mars_steel` for all five; bodies and scales as in section C of the spec. What the game shows without the entry was not tested.
- **Art:** pictures are used as soon as they lie in the mod; run `gen` again after installing them. Until then portraits and project pictures are vanilla ones or the droid's. Names it looks for, under `mods/_xo_next/texture/`:
  - `strategy/ui/engineering/`: `<actor id>.png`, `<actor id>_wreckage.png`, `xo_<hull>_composite_project.png`
  - `groundcombat/ui/item/armor/xo_<hull>_composite.png` (item icon)
  - `strategy/ui/portraits/character/xo_<hull>^head.png`, `strategy/ui/paperdoll/armour/xo_<hull>^default^armour.png`
  - `groundcombat/ui/item/corpse/mechanical^xenonaut^xo_<hull>^<dead|stunned>^default^default.png`

  The drafts in `art/xo_slice6_icons/icons` use the same file names. `python tools/xo_machines.py list _xo_next` shows what is still missing.
- **Tree:** ids and rewards match your page. Your texts agree with mine; the standard rocket magazine holds six.
- **Weapons:** `balance/README.md` still says the actors are built from `hulls.csv` by hand.

## Choices that are not in the table
Wreck sells for 10 % of the price (as vanilla's MARS) · rebuilds cost cash and the wreck, no materials · man-hours of the table = `ProgressPoints` · the Field Workshop halves the cash, not the hours (amendment 5) · the Hunter comes without a second weapon; the free submachine gun turret of the base fits.
