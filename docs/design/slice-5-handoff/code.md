# From the C# engineer (slice 5, DLL 1.7.1)

Read from code and checked against the game's DLL offline; nothing seen in game.

**Done**
- **`psion`** (`assembly/common/psion.json`): `psyon` + `general`. Holds one soldier until he is pinned, stunned or dead. No second victim meanwhile, no cast while pinned. The Praetor has no effect on him.
- **`andronx`** (`andronx.json`): `andron` + `alpha`. +15 accuracy for other alien machines within 10 tiles, not for himself. When he falls, all alien machines on the map lose their next turn, once.
- **Mutations:** `eternal_flesh` = 10 Health at the **start** of every own turn while conscious, -10 % maximum Health (new key `hitPointsPercent`). It adds up with Regeneration, Paragon and Automed.
- **`looks.json`:** four suits with jetpacks, Droid MK3 and MK4, Psion Master, Andronx, Scuttler, Brood Mother, Broodling.
- **`kit_layouts.json`:** Devastator heavy; Sentinel, Warder, Paragon medium.

- **Held soldier at the end of a mission (1.7.1):** comes home with his gear and without a lasting wound penalty, also when an ordinary Psyon holds him.
- **Looks per gun (1.7.1):** see below.

**Looks per gun: for the 3D artist**
- Other textures on the vanilla mesh of a gun, in the hand and on the ground. Installed: `alien_mass_rifle`, `alien_mass_lmg`, `alien_ion_rifle`, `alien_ion_pistol` (list `gun` in `looks.json`; maps in `art-units.md`). If a file is missing, the gun looks like vanilla and the log has one line.
- Files go under `texture/groundcombat/item/weapon/alien/`, as PNG:

| Gun | Files | Size | Paint over (vanilla, `texture/groundcombat/item/weapon/`) | Glow is multiplied by |
|---|---|---|---|---|
| `alien_mass_rifle` | `mass/xo_alien_mass_rifle_clr.png`, `mass/xo_alien_mass_rifle_em.png` | 1024x1024 | `alien/fusion/alien_fusion_rifle_{clr,em}` | 4 |
| `alien_mass_lmg` | `mass/xo_alien_mass_lmg_clr.png`, `mass/xo_alien_mass_lmg_em.png` | 2048x2048 | `alien/fusion/alien_fusion_lmg_{clr,em}` | 2.5 |
| `alien_ion_rifle` | `ion/xo_alien_ion_rifle_clr.png`, `ion/xo_alien_ion_rifle_em.png` | 1024x1024 | `alien_plasma_rifle/alien_plasma_rifle_{diffuse_fusion,emit}` | 1.5, glowing part 0.9 |

- The UV layout is vanilla's. `em` is black where nothing glows; the multiplier is white, so the colour is all yours. Both files of a gun are needed, or it keeps the vanilla look.
- Normal maps stay vanilla: do not replace them with loose PNGs. `_SpecGlossMap` (colour, smoothness in alpha) works as a loose PNG: the game runs in gamma space, the loader keeps the alpha, and `alien_plasma_rifle` and `alien_pistol` have the keyword on. The two `_glow` materials do not use it.
- Another gun = one more entry: `{ "template": "item/weapon/<id>", "textures": { "<vanilla material>": { "_MainTex": "...", "_EmissionMap": "..." } } }`, paths from `texture/groundcombat/`. Tell me and I add it.
- No prefab in our bundle: our Unity project cannot point to a mesh in the game's bundles, so each gun would need a copy of mesh and prefab.

**Needed from others**
- **enemies:** no other Psyon with rank `general`, no other Andron with rank `alpha`. `mechanical` is also a machine for the Andronx, but only under alien control (sentry guns).
- **weapons (optional):** see the last point of the MK4 answer below.

**Textures and ids of the units:** checked. All templates, textures and corpse pictures named in `looks.json` are installed, and its keys match `enemies.md` and `art-units.md`. The augments are cut; there is no code for them.

**AntiMatter MK4 without `Reloadable`: works, no change needed** (read from code, not seen in game)
- The flag is only asked for reloading and for moving a clip that already sits in a gun. No step that puts the first clip in asks for it. MK4 takes the same path as MK1-3.
- **Equipped in the base, or by a saved loadout profile:** the game adds `DefaultAmmo` to every gun that has no clip.
- **Mission start:** the clip is made with the gun, for hands, belt and backpack alike. **Dropped or picked up:** the clip stays inside the gun. **After load:** gun, clip and their link are saved like any other.
- **999 shots:** the counter shows `999/999`, no reload button. The AI fires normally and refills its own clip anyway. Vanilla's `alien_servitor_cell` has 999 too.
- **Between missions:** the base does not store shots, so every mission starts with 999. Cores are free and endless in the store once `xo_antimatter_tech_ancient` is done.
- The clip cannot be taken out. If all 999 shots are gone, the gun is empty for the rest of the mission.
- **Side effect:** swapping an MK1-3 for an MK4 in the base also swaps the spare cells the soldier carries for spare cores. They have no use and weigh 2 to 12 each; the player can take them out. A lower `Weight` on the cores would soften that, but it also makes the loaded gun lighter.

**Texts may say:** the Psion Master takes a soldier again in his next turn if he was only pinned. Pinning frees, killing or stunning ends it.

**Running campaign from slices 1-4**
- Works without a new start. CatchUp adds new items, projects, Xenopedia pages and the droid loadout profiles at load; new enemies come with the next crews that are created.
- Soldiers with the Regeneration serum keep it. It now also works together with an Automed.
- A mission saved half-way with an older version: Regeneration heals twice until that mission ends.

**Switches** (`modules.json`): new `psion`, `andronx`. Off = vanilla behaviour, details in NOTES.
