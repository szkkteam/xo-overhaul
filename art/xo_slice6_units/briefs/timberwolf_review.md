# Codex (gpt-6.3-astra): one look-and-improve pass on the Timberwolf bolt-on armour

Read `art/xo_slice6_units/briefs/timberwolf_model.md` (the original brief; same rules and files). Write only inside
`art/xo_slice6_units/`. Do not run Unity. Attached: `renders/timberwolf_armour.png`, the real game body and clips rendered in
Unity (rows with armour and bare). Your script `armour/timberwolf.py` works and fits. Now make it convince the player who said
"the mechs are slim robots, not war machines". Judge the picture honestly and improve what is weakest. What we see:
- the legs gained mass but the middle did not: thin waist and spine between chest box and thighs (hip/pelvis armour, side skirts,
  abdominal plate on `hips_EX`/`spine_EX`);
- arms stayed stick thin (forearm guards on the `lower_arm` bones, upper arm plates), measured against gun and aim;
- feet are small claws under heavy legs (foot covers on `L_foot_EX`/`L_toe_EX`; they must not sink into the floor in the walk);
- the chest plate reads as a box floating in front of the neck; the shoulders as two equal boxes. Give them shape (angled
  glacis, layered plates, a V), wider rather than taller, without covering the head;
- panel detail that survives at 130 px: a few large forms, not many small ones.
Keep the good parts. Budget 6000 triangles. Check with rigfit and the preview after each change (cuts for arms, hands, gun at
most 3 cm in idle, aim, shoot, walk). Final paint with `src/paint_armour.py timberwolf` (TONE there matches the Unity light,
leave it). Final message at most 100 words: what changed, triangles, worst cuts.
