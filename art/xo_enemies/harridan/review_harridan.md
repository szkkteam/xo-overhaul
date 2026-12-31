# Harridan · v1 → v2 art review

[Before and after](renders/harridan_review_before_after.png) · [Fixed views](renders/harridan_v2_views.png) · [Turntable](renders/harridan_v2_turntable.png) · [Front fit](renders/v2/harridan_fit_front.png) · [Side fit](renders/v2/harridan_fit_side.png)

## V1 critique, ranked by visible impact

The egg, diamond, jaw hoses, V aerials and white-over-indigo silhouette already identify the flying sniper. The Psyon supplies the bind pose and finish target. The X1 analysis art, autopsy and blue soldier sprites govern the design. Keep the existing stance, glove proportions and compact twin thrusters.

1. **Suit anatomy and continuity.** The rear view shows a round seat between two straight thigh tubes. V1 already sweeps each limb through its joint, but it caps the limbs against a separate torso. Heavy cuffs, greave rims and round kneecaps create apparent breaks at the bends. The Psyon has a more continuous waist, thigh taper and calf sweep. Resolve the suit junctions first, preserve the joint centres and soften the transitions under the armour.
2. **Paint and value hierarchy.** The shell looks grey in the fixed camera and the cloth is nearly uniform. Compared with the Psyon atlas, the recesses have little colour contrast, the edges have little wear and highlights contribute too little to the forms. Increase separation between pale enamel, recessed cool trim and woven indigo. Keep wear small enough to preserve a clean silhouette.
3. **Chest and shoulders.** The side view shows a blunt bucket and the front view a broad horizontal change of slope. The large round caps crowd the neck. The analysis art suggests an arched lower lip, a raised sternum and close egg-shaped shoulders. Preserve the dark seal and carry the cyan line across the upper silhouette.
4. **Boot silhouette.** A wide toe, thick outsole and stacked ankle bands read as trainers, especially in profile. The autopsy suggests a long, tapered instep. Keep clearance for all three splayed toe chains while thinning the sole and reducing the knee and ankle bulk.
5. **Face at tactical distance.** The four red points lose area to the bevels and disappear into the rims under foreshortening. Increase the dome diameter by about a quarter, keep the brass and add a compact painted catchlight. Preserve the single temple sensor and orange hose loops.
6. **Aerials and bracers.** The V reads well head-on. The single midshaft break and very thin upper section lose definition at oblique angles. Use two machined joints per rod. Slim the wrist end so the glove and guard have distinct silhouettes.

## Changes and visual checks

- **Form study.** Rebuilt the suit as one closed surface from neck to wrists and ankles. The two leg openings meet along a six-edge crotch seam. Both sleeves weld into openings cut in the torso. Waist, seat, upper arm, thigh, knee and calf have individual contours. The continuous skin removes the old buried limb caps. The belt and clasp stay separate.
- **Armour study.** Resculpted the breastplate with a central ridge, scalloped lip and higher arm cutouts. Pulled the pauldrons inward. Replaced the stacked ankle and wrist rings with slimmer transitions. Tapered the shin, reduced the kneecap and thinned the outsole from about 24 to 12 mm. Each aerial has two raised ferrules and a cyan tip. The glass diameter at the rim grew from 49 to 61 mm (+24.5%). The dome projects 30 mm instead of 23 mm.
- **Paint study.** Baked 40-sample Cycles CPU occlusion. Layered cool shadows over #eceef0 enamel with fine chips, scored edges, recessed panel lines and lower-leg dust. Added oblique cloth folds, stitching, shaped indigo panels, shoulder piping and bright lens reflections. The 3/4 view showed a round toe and the front view hid the shoulder piping. The final pass extended the pointed toe, lightened the instep and moved the trim forward.
- **Final read.** In the fixed tactical view the four red lenses, helmet rail, V and white forearms remain distinct. The front and rear matte views show a continuous waist-to-thigh transition. The side fit shows a smaller shoulder and more pronounced calf taper than v1. The rods align in exact profile, as expected from the symmetric mounting. The helmet crown is 1.703 m above the floor.

## Geometry and fit

| Module | v1 triangles | v2 triangles |
| --- | ---: | ---: |
| Body | 4,672 | 5,228 |
| Helmet | 3,216 | 3,360 |
| ChestShell | 2,328 | 3,008 |
| ArmsArmor | 2,680 | 2,552 |
| LegsArmor | 1,988 | 2,488 |
| BackArmor | 2,444 | 2,732 |
| **Total** | **17,328** | **19,368** |

The extra 2,040 triangles go chiefly to the suit, shell, boots and ferrules. ChestShell, LegsArmor and BackArmor exceed their individual guides. The total leaves 632 triangles under the 20,000 ceiling. Overall X × Y × Z measures 1.148 × 0.632 × 2.019 m including antennas. The floor is Z = 0.

All 58 Psyon ×1.30 target points are inside or on the assigned volumes, with maximum outside distance 0 mm against the 30 mm tolerance. The test measures containment. Joint centres and animated clearance still need a rig check. Bone lengths are unchanged. The optional length changes and rigid assignments are in [harridan.json](harridan.json).

**Topology lesson.** A closed two-manifold mesh can still intersect itself. In the first welded study the sloping front thigh rows folded back through the pelvic rim. Raising the front saddle and spacing those rows below the rim removed the intersections. The [builder](src/harridan_v2.py) checks for disconnected islands in a named part, nonmanifold edges, inconsistent winding, degenerate triangles, within-part intersections between disjoint triangles, and UV chart clearance before export. The shoulder seals, pack, visor hardware and plates retain attachment overlap with neighbouring parts. These checks do not certify every inter-part clearance or buried surface.

The shared UV layout uses 181 charts with 10 px between rectangles, 700 px/m nominal density, 1.23× on the egg and 1.92× on lenses. [Colour](textures/harridan_color.png) and [AO](textures/harridan_ao.png) are 2048 × 2048 RGB PNGs. Colour already includes occlusion. Avoid multiplying the full AO a second time.

## Files and remaining work

Built headlessly with Blender 5.3.1. Reopening [harridan.blend](harridan.blend) and reimporting [harridan.fbx](harridan.fbx) confirmed the six mesh names, six material names, one UV layer per mesh, floor origins and triangle counts. The Blend resolves all six Base Color inputs to the same external atlas. The FBX uses the project exporter’s stripped texture paths. Assign the colour map from the textures folder on import if needed. The fixed-camera [render folder](renders/v2/) contains 12 main views, eight turntable frames and two fit views.

The Psyon still has richer sculpted transitions and more irregular hand-painted wear. The suit folds are subtle at tactical scale, and the armour edges remain deliberately crisp. The boot forefoot retains width around the splayed toes. This is an unrigged look model. Check deep knee bends, the shoulder under the collar, the raised weapon pose, toe flexion and pack clearance after skinning. Unity and in-game appearance remain untested.
