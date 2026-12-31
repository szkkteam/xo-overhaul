# X-Division: what we took from it

**X-Division** is the big Xenonauts 1 overhaul (by Drages and team; "Charons Changes, Psi, Sounds" by Charon). It was the design source of XO Overhaul: weapon branches with MK1 to MK3, armour lines, vehicles and mechs, alien ranks, the research chain with three proofs. The port is finished (slices 1 to 9, `slice-plan.md`).

- **Data we use:** `docs/xdivision/csv/` (tables of the 0.99 beta) and `docs/xdivision/summary.md` (readable overview). `tools/xo_gen.py` and `tools/xo_tree.py` read the CSVs. The original files are not in this repository: https://github.com/X-Division/X-Division, newer 1.00 with art: https://www.nexusmods.com/xenonauts/mods/8.
- **Licence:** none is stated. Never publish derived content without the authors' permission.

## Carry-over rules
- **Port the design, not the files:** branches and tiers, stat *ratios* rescaled to X2 values, shape of the research chain, names and descriptions (rewritten where needed).
- **Art:** X1 sprites are 2D reference only. X2 needs icons, retextured vanilla models or new models (`docs/art-pipeline.md`).
