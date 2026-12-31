# Slice 8: item pictures (icons agent, 2026-12-22)

17 pictures and 3 masks, own 3D models in vanilla's paint, looked over once by gpt-6.3-astra. **In no mod yet and not seen in game.**
Sheet (game size, x3, quarter size, vanilla beside them): `art/xo_slice8_icons/renders/sheet.png`. Files: `art/xo_slice8_icons/icons/`.

Install when the coordinator opens a mod: `python art/xo_slice8_icons/src/install.py mods/<mod> [--dry]` (only `_xo_next` or `xo_striketest`; refuses to replace files of a frozen slice or of somebody else; `--list` prints file and target).

| Id = file name | Folder under `texture/groundcombat/ui/item/` | Size | Told apart by |
|---|---|---|---|
| `xo_marker_artillery` | `weapon/` | 112x112 | one stick, one shell on the plate |
| `xo_marker_battery` | `weapon/` | 112x112 | three sticks strapped together, three shells |
| `xo_marker_strafe` | `weapon/` | 112x112 | long bar laid diagonally, five lamps in a line |
| `xo_marker_bomb` | `weapon/` | 112x112 | bomb with box tail, nose down |
| `alien_beacon` | `weapon/` | 112x112 | diamond frame with four claws, violet column as in `for_user.png` |
| `xo_rally` | `weapon/` | 112x112 | brass whistle on a cord; also the picture of the order button (`RallyModule` takes the item's `Portrait`) |
| `xo_grenade_smoke_dense` | `weapon/` | 112x112 | wide black drum, two white bands |
| `xo_grenade_smoke_thermal` | `weapon/` | 112x112 | cooling discs, band in thermal colours |
| `xo_grenade_chem` | `weapon/` | 112x112 | flask of yellow fluid with warning plate |
| `alien_grenade_acid`, `alien_grenade_blood`, `alien_grenade_smoke` | `weapon/` | 112x112 | yellow sphere in red claws; dark red ampoule in ribs; black disc with an eye |
| `xo_hevy_smoke_dense`, `xo_hevy_emp` | `ammo/` | 112x224 | blunt black with white bands; copper winding with blue point |
| `xo_vehicle_mortar`, `xo_vehicle_rocket_emp`, `xo_vehicle_rocket_chem` | `weapon/vehicle/` | 560x224 | raised tube with four rounds; three blue noses in a coil box; two yellow noses, two bottles |
| the same three with `_mask` | `weapon/vehicle/` | 96x24 | white side view |

**For the strikes and clouds owner** (`tools/xo_fire.py`)
- `Portrait` = `GC-::-ui/item/<folder><id>.png`, in the ground-combat item and in the build.
- The three turrets have no `Portrait` and no `Silhouette` of their own now, so they inherit vanilla's. They need both: `Silhouette` = `GC-::-ui/item/weapon/vehicle/<id>_mask.png`.
- Grenades, flare and HEVY rounds have **no mask in vanilla**, so markers, beacon and whistle have none either (`strikes.md` asked for one).
- `xo_rally` has no item template yet; the size assumes one inventory cell.
