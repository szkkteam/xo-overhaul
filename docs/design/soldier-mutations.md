# xo_mutations: alien gene therapy for soldiers (design draft, 2026-12-21)

User ask: "add mutations to soldiers like in XCOM, where they can upgrade their DNA to get some alien traits."
Pillars: P8 soldier progression (with `xo_skills`) and P7 (every alien you autopsy becomes something you can steal).
Technique: **code mod**, with the effects as data (`Modifiers`, resistances, flags, abilities) wherever the engine allows.

## How it plays
1. **Autopsy unlocks a gene line.** Each alien family's autopsy unlocks one *Genome* research project (e.g. "Sebillian Genome").
2. **Genome research unlocks two mutations per body site.** There are 5 sites: **Brain, Eyes, Skin, Chest, Legs**. A soldier can carry one mutation per site, so at most 5.
3. **Applying a mutation is surgery.** It costs credits plus **alien corpses** of that species, and takes **N days in the medical bay** (like an injury). The soldier can't fight during that time, which is a real decision when you're fielding 16–24.
4. **Every mutation has a drawback.** This keeps them from being free upgrades. The drawback is small but visible, and some get worse if you stack many (see *Rejection*).
5. **Rejection (optional, toggle):** each mutation after the second gives −5 max Bravery and a small chance of a negative quirk. "Alien-touched" soldiers get a scar-style label on the roster.

## Mutation list (derived from vanilla alien mechanics, `docs/overhaul-mechanics.md`)

| Site | Mutation | Source alien | Effect | Drawback |
|---|---|---|---|---|
| Skin | **Reptile Hide** | Sebillian | +15% kinetic resistance | −2 Reflexes |
| Skin | **Phase Membrane** | Wraith | Cloaking Field once per mission (wraith ability 94) | −10 HP max |
| Chest | **Regenerative Tissue** | Sebillian/Brute | regenerate 3 HP per turn (ability 118) | stays in the medical bay 50% longer after injuries |
| Chest | **Chitin Lungs** | Mantid | immune to gas and chemical damage (resistance 100) | −10 Strength |
| Brain | **Psionic Dampener** | Psyon | `PsionicInvulnerable` (immune to mesmerize and mind control) | −5 Accuracy |
| Brain | **Hive Instinct** | Psyon/Secton | +20 Bravery; allies within 3 tiles get +10 | panics if the squad leader dies |
| Eyes | **Compound Eyes** | Mantid | +3 sight range, +5 accuracy at long range | −15% accuracy at night (light-sensitive) |
| Eyes | **Echo Sense** | Cyberdrone (bio-adapted) | sees moving aliens within 6 tiles through walls (acoustic scanners 91) | none, but costs the most |
| Legs | **Sprinter Tendons** | Reaper | −15% TU cost to move | +25% damage from falls and explosions |
| Legs | **Leaper** | Brute | vault obstacles and climb at no extra TU | heavier tread: alien hearing +2 tiles |

Late-game lines (Phase 2 content): **Eternal Genome**, which grants MindControl-resistance and a weak *Mesmerize* active; and **Andron cybernetics**, a parallel *augment* track (metal, not DNA) for players who don't want to mutate. These are mutually exclusive per site with gene mods.

## Interplay
- With `xo_skills`: mutations are a sideways layer and don't replace skills. A Recon with Compound Eyes plus Keen Eyes becomes a dedicated spotter.
- With the economy: corpses become a resource you plan missions around (stun vs kill, recover bodies).
- With enemies: new `xo_enemies_*` variants each add a genome line when autopsied. That keeps pillar 7 and pillar 8 growing together.

## Feasibility
Decompile verdicts (2026-12-21, `docs/code-hooks.md` §3): stat and resistance mutations can be baked once into the strategy soldier (like medals; they persist and are copied into every mission). Abilities and `GCCombatantMeta` flags go into the soldier's GC template via a postfix on `CreateCombatantBasedOnStrategyCombatantData`. Downtime = a code-made `InjuryDefinition` with `Duration` [?].

| Need | Data? | Notes / code hook |
|---|---|---|
| stat effects (HP, Bravery, Strength, Accuracy, Reflexes, TU) | **yes, via the `Modifiers` component** (Target/Type/DeltaValue; Additive, Replace, Multiplication) used by armour modules, e.g. `groundcombat/item/weapon/module_accuracy_tier1.json` | proven on items, not on soldiers |
| resistances, flags (`PsionicInvulnerable`), sight range | maybe, on an item/attachment | test on an equipped item first |
| alien abilities on a soldier (regen 118, cloak 94, scanners 91) | ? | soldiers have empty `GCAbilityDefinitions`; granting at mission start probably needs code |
| permanent, soldier-bound (not on armour) | no | code: store per soldier in the save, apply at mission start (the Impactful Medals `get_Modifiers` technique) |
| surgery: cost + corpses + days off | partly (engineering project costs, corpse items) | recovery time and the surgery UI need code; fallback is a research/engineering project per mutation plus a "gene kit" item |
| UI: choose soldier + site | no | code; fallback is an implant item equipped in an `armour_slots: Modules`-style slot |

**Cheapest data-only prototype (Phase 0 probe):** one "gene kit" item with a `Modifiers` component, equipped like an armour module. If it applies its stats in combat, the effect side is proven. Then code makes it permanent and soldier-bound.

**MVP order:** (1) stat-only mutations as soldier-bound modifiers via code plus Genome research in data; (2) resistances and flags; (3) granted alien abilities; (4) surgery downtime and site UI; (5) rejection and the augment track.
