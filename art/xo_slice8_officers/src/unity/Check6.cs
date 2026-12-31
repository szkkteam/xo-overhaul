// Renders body + weapon + pose with the clips the game itself would pick, and measures them. Edit mode, needs graphics.
// The game's bundles are opened read-only (AssetBundle.LoadFromFile). All output goes to X2OUT.
// Job list (env X2JOBS), one per line: out|body prefab|main weapon or -|off-hand weapon or -|animation set or - (raw controller)|pose|yaw|flags
using System; using System.IO; using System.Linq; using System.Collections.Generic; using System.Globalization; using System.Text.RegularExpressions;
using UnityEngine; using UnityEditor; using RootMotion.FinalIK; using Xenonauts.GroundCombat.Scripts; using Xenonauts.GroundCombat.Systems.Animation;
public static class Check6 {
  const string R = "assets/assets/xenonauts/prefab/groundcombat/";
  static readonly List<AssetBundle> bs = new List<AssetBundle>();
  static void L(string s) { Debug.Log("[CHECK] " + s); }
  static GameObject Load(string p) { foreach (var b in bs) if (b.Contains(R + p + ".prefab")) return b.LoadAsset<GameObject>(R + p + ".prefab"); throw new Exception("not found " + p); }
  static AnimationClip Ref(CombatantAnimations s, string i) { return i == null || i == "null" ? null : s._objectReferences[int.Parse(i)] as AnimationClip; }
  // CombatantAnimations.FindOverrideClip: own pairs first, then Parent
  static AnimationClip Find(CombatantAnimations s, AnimationClip key) {
    for (; s; s = s.Parent) {
      int i = s._serializedStateKeys.IndexOf("_clipOverrides"); if (i < 0) continue;
      foreach (Match m in Regex.Matches(s._serializedStateValues[i] ?? "", "\"Key\":(null|\\d+),\"Value\":(null|\\d+)"))
        if (Ref(s, m.Groups[1].Value) == key) { var v = Ref(s, m.Groups[2].Value); if (v) return v; }
    }
    return null;
  }
  static AnimationClip Target(CombatantAnimations s, string field) {
    for (; s; s = s.Parent) {
      int i = s._serializedStateKeys.IndexOf(field); if (i < 0) continue;
      var m = Regex.Match(s._serializedStateValues[i] ?? "", "\"target\":(\\d+)");
      if (m.Success) { var v = Ref(s, m.Groups[1].Value); if (v) return v; }
    }
    return null;
  }
  public static void Run() { try { Go(); } catch (Exception e) { L("EXC " + e); EditorApplication.Exit(1); } }
  static void Go() {
    foreach (var f in Directory.GetFiles(Environment.GetEnvironmentVariable("X2B")).Where(f => !f.EndsWith(".manifest"))) {
      var n = Path.GetFileName(f);
      if (n.StartsWith("generated_") && Regex.IsMatch(n, "prefab_ground|model_ground|material_|shader|animat|texture_ground|texture_common")) { var b = AssetBundle.LoadFromFile(f); if (b) bs.Add(b); }
    }
    var xb = Environment.GetEnvironmentVariable("X2XB"); if (!string.IsNullOrEmpty(xb) && File.Exists(xb)) bs.Add(AssetBundle.LoadFromFile(xb));
    RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight = new Color(.55f, .55f, .6f);
    var lg = new GameObject("l").AddComponent<Light>(); lg.type = LightType.Directional; lg.intensity = 1.3f; lg.shadows = LightShadows.Soft;
    var floor = GameObject.CreatePrimitive(PrimitiveType.Plane); floor.transform.localScale = Vector3.one * 3; var fm = new Material(Shader.Find("Standard")); fm.color = new Color(.16f, .17f, .18f); fm.SetFloat("_Glossiness", 0); floor.GetComponent<Renderer>().sharedMaterial = fm;
    var l2 = new GameObject("l2").AddComponent<Light>(); l2.type = LightType.Directional; l2.intensity = .5f;
    foreach (var line in File.ReadAllLines(Environment.GetEnvironmentVariable("X2JOBS")).Where(x => x.Contains("|"))) {
      var j = line.Trim().Split('|'); float yaw = float.Parse(j[6], CultureInfo.InvariantCulture);
      bool nt = line.Contains(" night"); lg.intensity = nt ? .28f : 1.3f; l2.intensity = nt ? .1f : .5f; RenderSettings.ambientLight = nt ? new Color(.10f, .12f, .18f) : new Color(.55f, .55f, .6f); lg.transform.rotation = Quaternion.Euler(40, yaw + 30, 0); l2.transform.rotation = Quaternion.Euler(20, yaw - 60, 0);
      try { One(j[0], j[1], j[2], j[3], j[4], j[5], yaw, j.Length > 7 ? j[7] : ""); } catch (Exception e) { L("FAIL " + j[0] + " " + e); foreach (var h in UnityEngine.Object.FindObjectsOfType<HumanoidDataBehaviour>()) UnityEngine.Object.DestroyImmediate(h.gameObject); foreach (var h in UnityEngine.Object.FindObjectsOfType<MechanicalDataBehaviour>()) UnityEngine.Object.DestroyImmediate(h.gameObject); }
    }
    L("DONE");
  }
  static GameObject Hold(string w, Transform palm) {   // AActorDataBehaviour.HoldWeapon
    var g = UnityEngine.Object.Instantiate(Load("item/weapon/" + w)); g.transform.SetParent(palm); g.transform.localScale = Vector3.one; g.transform.localPosition = Vector3.zero; g.transform.localRotation = Quaternion.identity; return g;
  }
  static void One(string outp, string body, string main, string off, string set, string pose, float yaw, string flags) {
    var go = UnityEngine.Object.Instantiate(Load("actor/combatant/" + body), Vector3.zero, Quaternion.identity);
    if (flags.Contains("rep")) L(outp + " repair=" + XoOverhaul.Enemies.BruteIkRepair.Repair(go.GetComponent<HumanIkControl>()));
    var hd = go.GetComponent<HumanoidDataBehaviour>(); var md = go.GetComponent<MechanicalDataBehaviour>(); var lp = hd ? hd.leftPalm : md.leftPalm; var rp = hd ? hd.rightPalm : md.rightPalm;
    var eth = go.transform.Find("Ethnicities"); if (eth) foreach (Transform c in eth) if (!c.GetComponent<Renderer>()) c.gameObject.SetActive(c.name == "default");
    var trs = go.GetComponentsInChildren<Transform>(true).Where(t => Regex.IsMatch(t.name, "Bip|_EX|arm|spine", RegexOptions.IgnoreCase)).ToArray(); var rest = trs.Select(t => t.localRotation).ToArray();
    // clips exactly as AnimatorSystem / CombatantAnimations would assign them
    var an = go.GetComponent<Animator>(); an.cullingMode = AnimatorCullingMode.AlwaysAnimate; an.applyRootMotion = false;
    var ctl = an.runtimeAnimatorController; var keys = ctl.animationClips.Distinct().ToArray();
    CombatantAnimations cs = set == "-" ? null : Load("animation/weapon_override/animations^" + set).GetComponent<CombatantAnimations>();
    var p = pose.Split('@'); float at = p.Length > 1 ? float.Parse(p[1], CultureInfo.InvariantCulture) : .5f; AnimationClip clip = null; string src = "";
    if (p[0].StartsWith("t:")) { clip = cs ? Target(cs, p[0].Substring(2)) : null; src = clip ? "set" : "NONE"; }
    else foreach (var k in keys.Where(k => k.name == p[0])) { var o = cs ? Find(cs, k) : null; if (o) { clip = o; src = "set"; break; } if (!clip) { clip = k; src = "CONTROLLER-DEFAULT"; } }
    var oc = new AnimatorOverrideController(ctl); if (clip) foreach (var k in keys.Where(k => k.name == "idle1")) oc[k] = clip;
    an.runtimeAnimatorController = oc; an.Rebind(); an.Update(0); if (clip) an.Update(clip.length * at);
    GameObject w = main != "-" ? Hold(main, rp.transform) : null, o2 = off != "-" ? Hold(off, lp.transform) : null; var wd = w ? w.GetComponent<WeaponDataBehaviour>() : null; if (o2 && flags.Contains("keepoff")) { }
    foreach (Match sm in Regex.Matches(flags, @"show=(\w+)")) foreach (var r in go.GetComponentsInChildren<Renderer>(true)) if (r.name.Trim() == sm.Groups[1].Value) { r.enabled = true; for (var t = r.transform; t && t != go.transform; t = t.parent) t.gameObject.SetActive(true); }
    foreach (Match tw in Regex.Matches(flags, @"twin=(\w+)@([-\d.]+),([-\d.]+),([-\d.]+),([\d.]+)")) foreach (var sx in new[] { -1f, 1f }) { var F = System.Globalization.CultureInfo.InvariantCulture; Func<int, float> f = i => float.Parse(tw.Groups[i].Value, F);
      var g = Hold(tw.Groups[1].Value, wd ? w.transform : go.transform); g.transform.localScale = Vector3.one * f(5); g.transform.localPosition = new Vector3(sx * f(2), f(3), f(4)); var gw = g.GetComponent<WeaponDataBehaviour>(); if (gw && gw.GetMuzzle()) L("TWIN " + outp + " muzzleInPalm=" + (wd ? w.transform : go.transform).InverseTransformPoint(gw.GetMuzzle().position).ToString("F3") + " inBody=" + go.transform.InverseTransformPoint(gw.GetMuzzle().position).ToString("F3")); }
    foreach (Match tm in Regex.Matches(flags, @"tex=([^:]+):([^:]+):([^ ]+)")) Swap(go, tm);
    var bk = Regex.Match(flags, @"bake=(\w+)"); if (bk.Success) Bake(go, bk.Groups[1].Value);
    if (flags.Contains("mats")) { Mats(go, body); if (w) Mats(w, main); if (o2) Mats(o2, off); }
    if (flags.Contains("mounts")) foreach (var t in go.GetComponentsInChildren<Transform>(true)) if (Regex.IsMatch(t.name, "palm|barrel|gunRotate.*(EX)$|gunFocus.*(ROOT|END)_EX|^head$|MainBody|Turret", RegexOptions.IgnoreCase)) L("MOUNT " + outp + " " + t.name + " pos=" + go.transform.InverseTransformPoint(t.position).ToString("F3") + " fwd=" + go.transform.InverseTransformDirection(t.forward).ToString("F2") + " up=" + go.transform.InverseTransformDirection(t.up).ToString("F2"));
    if (flags.Contains("mounts") && wd && wd.GetMuzzle()) L("MOUNT " + outp + " WEAPON-MUZZLE pos=" + go.transform.InverseTransformPoint(wd.GetMuzzle().position).ToString("F3") + " fwd=" + go.transform.InverseTransformDirection(wd.GetMuzzle().forward).ToString("F2"));
    if (flags.Contains("noweapon") && w) w.SetActive(false);
    var sm2 = Regex.Match(flags, @"scale=([\d.]+)"); if (sm2.Success) { float k = float.Parse(sm2.Groups[1].Value, CultureInfo.InvariantCulture); go.transform.localScale = Vector3.one * k;
      if (!flags.Contains("gunbig")) { if (w) w.transform.localScale = Vector3.one / k; if (o2) o2.transform.localScale = Vector3.one / k; } }      // SkinBinder.HoldScale: held items keep their size
    float mv = trs.Length == 0 ? 0 : trs.Select((t, i) => Quaternion.Angle(t.localRotation, rest[i])).Average(); int moved = trs.Where((t, i) => Quaternion.Angle(t.localRotation, rest[i]) > 1).Count();
    string ik = "";
    if (wd && hd && pose.Contains("aim")) {
      var aim = go.GetComponent<AimIK>(); var look = go.GetComponent<LookAtIK>(); var fb = go.GetComponent<FullBodyBipedIK>(); var hc = go.GetComponent<HumanIkControl>(); var mz = wd.GetMuzzle(); var t = new Vector3(0, 1f, 6);
      string m1 = "", m2 = "", m3 = ""; ik = " ikvalid=" + aim.solver.IsValid(ref m1) + "/" + look.solver.IsValid(ref m2) + "/" + fb.solver.IsValid(ref m3) + m1 + m2 + m3 + " palmOffset=" + (hc && hc.LeftHandPalmOffset);
      aim.solver.Initiate(go.transform); look.solver.Initiate(go.transform); fb.solver.Initiate(go.transform);
      var lh = wd.leftHandHandler ? wd.leftHandHandler.transform : null; bool grip = lh && !o2;   // SwitchItemAct: no left-hand grip while an off-hand item is held
      float a0 = Vector3.Angle(mz.forward, t - mz.position), d0 = grip ? Vector3.Distance(lp.transform.position, lh.position) : 0;
      for (int i = 0; i < (flags.Contains("it1") ? 1 : 12); i++) {
        an.Update(0f); aim.solver.IKPositionWeight = look.solver.IKPositionWeight = fb.solver.IKPositionWeight = 1; aim.solver.transform = mz; look.solver.IKPosition = aim.solver.IKPosition = t; aim.solver.Update(); look.solver.Update();
        if (grip && hc && hc.LeftHandPalmOffset) { Align(lh, hc.LeftHandPalmOffset.transform, fb.solver.leftHandEffector); fb.solver.Update(); }
      }
      ik += " muzzleErr=" + a0.ToString("F1") + ">" + Vector3.Angle(mz.forward, t - mz.position).ToString("F1") + "deg gripErrCm=" + (grip ? (d0 * 100).ToString("F1") + ">" + (Vector3.Distance(lp.transform.position, lh.position) * 100).ToString("F1") : "n/a");
    }
    if (md && wd && wd.GetMuzzle() && pose.Contains("aim")) {
      var aim = go.GetComponent<AimIK>(); string m = ""; ik = " aimvalid=" + aim.solver.IsValid(ref m) + m; var mz = wd.GetMuzzle();
      ik += " muzzle=" + go.transform.InverseTransformPoint(mz.position).ToString("F2") + " fwdErr=" + Vector3.Angle(mz.forward, go.transform.forward).ToString("F1") + " palm=" + go.transform.InverseTransformPoint(rp.transform.position).ToString("F2");
    }
    if (flags.Contains("glow")) foreach (var t in go.GetComponentsInChildren<Transform>(true)) if (t.name == "jetpack_glow") { t.gameObject.SetActive(true); foreach (var ps in t.GetComponentsInChildren<ParticleSystem>(true)) ps.Simulate(.6f, true, true); }
    foreach (var r in go.GetComponentsInChildren<Renderer>()) if (r.name.Contains("dropshadow")) r.enabled = false;
    foreach (var s in go.GetComponentsInChildren<SkinnedMeshRenderer>()) s.updateWhenOffscreen = true;
    var vis = go.GetComponentsInChildren<Renderer>().Where(r => r.enabled && !(r is ParticleSystemRenderer)).ToArray(); int bad = vis.Sum(r => r.sharedMaterials.Count(m => !m || !m.shader || m.shader.name.Contains("Error")));
    Bounds bd = vis[0].bounds; foreach (var r in vis) bd.Encapsulate(r.bounds);
    L(outp + " clip=" + (clip ? clip.name + "(" + clip.length.ToString("F2") + "s," + src + ")" : "none") + " meanRot=" + mv.ToString("F1") + " bonesMoved=" + moved + "/" + trs.Length + ik + " size=" + bd.size.ToString("F2") + " weaponRenderers=" + (w ? w.GetComponentsInChildren<Renderer>().Length : 0) + " badMats=" + bad);
    if (flags.Contains("dmg") && o2) foreach (var t in o2.GetComponentsInChildren<Transform>(true)) { if (t.name == "undamaged") t.gameObject.SetActive(false); if (t.name == "damaged") t.gameObject.SetActive(true); }
    foreach (Match ar in Regex.Matches(flags, @"armour=([^ ]+)\+([^ ]+)")) Armour(go, ar.Groups[1].Value.Replace("%", ":"), ar.Groups[2].Value.Replace("%", ":"));
    var rg = Regex.Match(flags, @"rig=(\w+)"); if (rg.Success) Rig(go, w, rg.Groups[1].Value);
    L(outp + " SOLID " + Solid(go, w, o2));
    GameObject man = null;
    if (flags.Contains("soldier")) { man = Soldier(); man.transform.position = Quaternion.Euler(0, yaw, 0) * Vector3.right * 1.35f; }
    var steps = new List<GameObject>();
    if (flags.Contains("stairs")) {   // schematic flight under the walking pose: the clip is the flat walk, as in the game
      const float rise = .2f, run = .25f;
      for (int i = -3; i <= 3; i++) { var c = GameObject.CreatePrimitive(PrimitiveType.Cube); float top = rise * (i + 3); c.transform.localScale = new Vector3(.9f, top + .02f, run); c.transform.position = new Vector3(0, top / 2 - .01f, i * run); var mt = new Material(Shader.Find("Standard")); mt.color = new Color(.25f, .23f, .21f); mt.SetFloat("_Glossiness", 0); c.GetComponent<Renderer>().sharedMaterial = mt; steps.Add(c); }
      go.transform.position += new Vector3(0, rise * 3, 0); }
    if (flags.Contains("game")) { GameShot(outp, go, yaw); UnityEngine.Object.DestroyImmediate(go); return; }
    var pm = Regex.Match(flags, @"pitch=(\d+)"); pitch = pm.Success ? float.Parse(pm.Groups[1].Value) : 12f;
    lift = flags.Contains("stairs") ? .5f : 0; Shot(Path.Combine(Environment.GetEnvironmentVariable("X2OUT"), outp + ".png"), yaw, man); UnityEngine.Object.DestroyImmediate(go); if (man) UnityEngine.Object.DestroyImmediate(man); foreach (var c in steps) UnityEngine.Object.DestroyImmediate(c);
  }
  // The battle camera (30 degrees, yaw 45, orthographic 7.5 on 1080 px), the game's ambient light, grass or snow tiles and the
  // game's fog and light filter. X2VIEWS = name,r,g,b,d|n ... (as art/xo_slice8_fx/src/Fx.cs, whose camera and filter this is)
  static Shader fow;
  static void GameShot(string outp, GameObject go, float yaw) {
    if (!fow) foreach (var b in bs) foreach (var a in b.GetAllAssetNames()) if (a.EndsWith("fow/shroud_and_fow.shader")) fow = b.LoadAsset<Shader>(a);
    var O = Environment.GetEnvironmentVariable("X2OUT"); int W = 220, H = 260;
    var old = UnityEngine.Object.FindObjectsOfType<Light>(); foreach (var l in old) l.enabled = false;
    var floorObj = GameObject.Find("Plane"); if (floorObj) floorObj.GetComponent<Renderer>().enabled = false;
    var am = RenderSettings.ambientMode; var al = RenderSettings.ambientLight;
    RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Trilight; RenderSettings.ambientEquatorColor = RenderSettings.ambientGroundColor = new Color(.8745f, .8745f, .8745f); RenderSettings.ambientSkyColor = new Color(.976f, .98f, .984f);
    var sun = new GameObject("sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = 1f; sun.transform.rotation = Quaternion.Euler(50, 20, 0);
    go.transform.rotation = Quaternion.Euler(0, yaw, 0);
    foreach (var ground in new[] { "farm_grass", "snow" }) {
      var tiles = new List<GameObject>(); var path = ground == "snow" ? Environment.GetEnvironmentVariable("X2SNOW") : "environment/farm/common/simple/floor/farm_grass";
      if (!string.IsNullOrEmpty(path)) for (int x = -4; x <= 4; x++) for (int z = -4; z <= 4; z++) tiles.Add(UnityEngine.Object.Instantiate(Load(path), new Vector3(x, 0, z), Quaternion.identity));
      else continue;
      var cg = new GameObject("gcam"); var cam = cg.AddComponent<Camera>(); cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = Color.black; cam.orthographic = true; cam.orthographicSize = 7.5f * H / 1080f; cam.nearClipPlane = .1f; cam.farClipPlane = 200; cam.depthTextureMode = DepthTextureMode.Depth;
      cam.transform.rotation = Quaternion.Euler(30, 45, 0); cam.transform.position = new Vector3(0, .65f, 0) - cam.transform.forward * 60;
      var rt = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB); rt.antiAliasing = 4; cam.targetTexture = rt; cam.Render();
      var name = outp + "_" + ground; SaveRT(rt, Path.Combine(O, name + "_day.png"));
      foreach (var v in (Environment.GetEnvironmentVariable("X2VIEWS") ?? "").Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries)) {
        var a = v.Split(','); var F = CultureInfo.InvariantCulture; bool night = a[4] == "n";
        var tx = new Texture2D(4, 4, TextureFormat.RGB24, false, true); tx.SetPixels(Enumerable.Repeat(new Color(float.Parse(a[1], F), float.Parse(a[2], F), float.Parse(a[3], F), 1), 16).ToArray()); tx.Apply(); var m = new Material(fow);
        m.SetTexture("_GCShroudFowLight", tx); m.SetColor("_ShroudColor", new Color(0, 0, 0, 1)); m.SetColor("_FogColor", new Color(0, 0, 0, night ? .725f : .302f)); m.SetColor("_LightMinimumColor", new Color(0, 0, 0, night ? .725f : 1)); m.SetColor("_LightMaximumColor", new Color(0, 0, 0, night ? .235f : 0)); m.SetInt("_LightSteps", night ? 20 : 10);
        var d = new RenderTexture(W, H, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB); Graphics.Blit(rt, d, m); SaveRT(d, Path.Combine(O, name + "_" + a[0] + ".png")); UnityEngine.Object.DestroyImmediate(d); }
      cam.targetTexture = null; UnityEngine.Object.DestroyImmediate(cg); UnityEngine.Object.DestroyImmediate(rt); foreach (var t in tiles) UnityEngine.Object.DestroyImmediate(t);
    }
    UnityEngine.Object.DestroyImmediate(sun.gameObject); foreach (var l in old) if (l) l.enabled = true; if (floorObj) floorObj.GetComponent<Renderer>().enabled = true;
    RenderSettings.ambientMode = am; RenderSettings.ambientLight = al;
  }
  static void SaveRT(RenderTexture rt, string f) { RenderTexture.active = rt; var t = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0); t.Apply(); File.WriteAllBytes(f, t.EncodeToPNG()); RenderTexture.active = null; UnityEngine.Object.DestroyImmediate(t); }
  static void Align(Transform tgt, Transform off, IKEffector eff) {
    Quaternion q = Quaternion.identity; Vector3 v = Vector3.zero; var t = off; while (t != null && t != eff.bone) { v = t.localPosition + t.localRotation * v; q = t.localRotation * q; t = t.parent; }
    var q2 = tgt.rotation * Quaternion.Inverse(q); eff.target = null; eff.position = tgt.position - q2 * v; eff.rotation = q2;
  }
  static float pitch = 12f, lift; static string cols = Environment.GetEnvironmentVariable("X2TEX");
  static void Swap(GameObject go, Match m) { foreach (var r in go.GetComponentsInChildren<Renderer>(true)) { var ms = r.sharedMaterials; for (int i = 0; i < ms.Length; i++) if (ms[i] && ms[i].name.Replace("(Clone)", "") == m.Groups[1].Value) {
      var t = new Texture2D(2, 2, TextureFormat.RGBA32, true); t.LoadImage(File.ReadAllBytes(Path.Combine(cols, m.Groups[3].Value.Replace("%", ":") + ".png"))); ms[i] = new Material(ms[i]) { name = ms[i].name }; ms[i].SetTexture(m.Groups[2].Value, t); } r.sharedMaterials = ms; } }
  // Posed meshes in body space (Unity axes) as OBJ: one group per renderer, usemtl = material name.
  static void Bake(GameObject go, string name) { var sb = new System.Text.StringBuilder(); int off = 1; var F = System.Globalization.CultureInfo.InvariantCulture; var M = go.transform.worldToLocalMatrix;
    foreach (var r in go.GetComponentsInChildren<Renderer>()) { if (!r.enabled || r is ParticleSystemRenderer) continue; Mesh m = null; Matrix4x4 x = M * r.transform.localToWorldMatrix; var sk = r as SkinnedMeshRenderer;
      if (sk) { m = new Mesh(); sk.BakeMesh(m, true); } else { var mf = r.GetComponent<MeshFilter>(); if (mf) m = mf.sharedMesh; } if (!m) continue; if (!m.isReadable) { L("BAKE skip unreadable " + r.name + " mat=" + x.ToString("F4").Replace("\n", " ").Replace("\t", ",")); continue; }
      sb.Append("g " + r.name.Trim().Replace(' ', '_') + "\n"); var v = m.vertices; var n = m.normals; var u = m.uv;
      foreach (var p in v) { var q = x.MultiplyPoint3x4(p); sb.AppendFormat(F, "v {0:F5} {1:F5} {2:F5}\n", q.x, q.y, q.z); } foreach (var p in u) sb.AppendFormat(F, "vt {0:F6} {1:F6}\n", p.x, p.y); foreach (var p in n) { var q = x.MultiplyVector(p).normalized; sb.AppendFormat(F, "vn {0:F4} {1:F4} {2:F4}\n", q.x, q.y, q.z); }
      for (int s = 0; s < m.subMeshCount; s++) { sb.Append("usemtl " + (r.sharedMaterials[Math.Min(s, r.sharedMaterials.Length - 1)] ? r.sharedMaterials[Math.Min(s, r.sharedMaterials.Length - 1)].name : "none") + "\n"); var t = m.GetTriangles(s); for (int i = 0; i < t.Length; i += 3) sb.AppendFormat("f {0}/{0}/{0} {1}/{1}/{1} {2}/{2}/{2}\n", t[i] + off, t[i + 1] + off, t[i + 2] + off); }
      off += v.Length; } File.WriteAllText(Path.Combine(cols, name + ".obj"), sb.ToString()); L("BAKE " + name + " verts=" + (off - 1)); }
  static void Tex(Texture t, string f) { if (!t || File.Exists(f)) return; var rt = RenderTexture.GetTemporary(t.width, t.height, 0, RenderTextureFormat.ARGB32, f.Contains("_MainTex") || f.Contains("_Emission") || f.Contains("_SpecGloss") ? RenderTextureReadWrite.sRGB : RenderTextureReadWrite.Linear); Graphics.Blit(t, rt); RenderTexture.active = rt; var o = new Texture2D(t.width, t.height, TextureFormat.RGBA32, false); o.ReadPixels(new Rect(0, 0, t.width, t.height), 0, 0); o.Apply(); File.WriteAllBytes(f, o.EncodeToPNG()); RenderTexture.active = null; RenderTexture.ReleaseTemporary(rt); }
  static void Mats(GameObject g, string who) { foreach (var r in g.GetComponentsInChildren<Renderer>(true)) foreach (var m in r.sharedMaterials) if (m && !m.name.Contains("dropshadow")) {
      L("MAT " + who + " " + r.name + (r.enabled && r.gameObject.activeInHierarchy ? "" : " [hidden]") + " mat=" + m.name + " shader=" + m.shader.name + " kw=" + string.Join(",", m.shaderKeywords) + " col=" + (m.HasProperty("_Color") ? m.color.ToString("F2") : "") + " emis=" + (m.HasProperty("_EmissionColor") ? m.GetColor("_EmissionColor").ToString("F2") : "") + " tex=" + string.Join(";", m.GetTexturePropertyNames().Where(p => m.GetTexture(p)).Select(p => p + "=" + m.GetTexture(p).name + ":" + m.GetTexture(p).width)));
      if (cols != null) foreach (var p in new[] { "_MainTex", "_EmissionMap", "_BumpMap", "_OcclusionMap", "_MetallicGlossMap" }) if (m.HasProperty(p) && m.GetTexture(p)) Tex(m.GetTexture(p), Path.Combine(cols, "van_" + m.name + p + ".png")); } }
  // Bolt-on parts: an OBJ already in bone-local space, one object <bone>__<label> per part, hung under that bone at identity.
  static void Armour(GameObject go, string obj, string tex) {
    var F = CultureInfo.InvariantCulture; var V = new List<Vector3>(); var T = new List<Vector2>(); var objs = new Dictionary<string, List<string[]>>(); string cur = null;
    foreach (var l in File.ReadAllLines(obj)) { var s = l.Split(' '); if (s[0] == "v") V.Add(new Vector3(float.Parse(s[1], F), float.Parse(s[2], F), float.Parse(s[3], F))); else if (s[0] == "vt") T.Add(new Vector2(float.Parse(s[1], F), float.Parse(s[2], F))); else if (s[0] == "o") { cur = s[1]; objs[cur] = new List<string[]>(); } else if (s[0] == "f") objs[cur].Add(new[] { s[1], s[2], s[3] }); }
    Func<string, Texture2D> Read = f => { var t = new Texture2D(2, 2, TextureFormat.RGBA32, true); t.LoadImage(File.ReadAllBytes(f)); return t; };
    // the body's own material with our two maps: same metal, same light as the paint on the body
    var body = go.GetComponentsInChildren<SkinnedMeshRenderer>().SelectMany(r => r.sharedMaterials).First(m => m && !m.name.Contains("dropshadow"));
    var mat = new Material(body) { name = "xo_armour" }; mat.mainTexture = Read(tex + ".png"); mat.SetTexture("_BumpMap", null); mat.DisableKeyword("_NORMALMAP"); mat.SetTexture("_OcclusionMap", null);
    mat.EnableKeyword("_EMISSION"); mat.SetTexture("_EmissionMap", Read(tex + "_em.png")); mat.SetColor("_EmissionColor", Color.white);
    var bones = go.GetComponentsInChildren<SkinnedMeshRenderer>().SelectMany(r => r.bones).Where(b => b).GroupBy(b => b.name).ToDictionary(g => g.Key, g => g.First());
    foreach (var o in objs) { var verts = new List<Vector3>(); var uvs = new List<Vector2>(); var tris = new List<int>();
      foreach (var f in o.Value) foreach (var c in f) { var i = c.Split('/'); tris.Add(verts.Count); verts.Add(V[int.Parse(i[0]) - 1]); uvs.Add(T[int.Parse(i[1]) - 1]); }
      var m = new Mesh(); m.SetVertices(verts); m.SetUVs(0, uvs); m.SetTriangles(tris, 0); m.RecalculateNormals(); m.RecalculateTangents();
      var p = new GameObject("armour_" + o.Key); p.transform.SetParent(bones[o.Key.Split(new[] { "__" }, StringSplitOptions.None)[0]], false); p.AddComponent<MeshFilter>().sharedMesh = m; p.AddComponent<MeshRenderer>().sharedMaterial = mat; }
  }
  // bone and held-gun matrices of the pose, relative to the unit's root (Unity axes)
  static void Rig(GameObject go, GameObject w, string name) {
    var F = CultureInfo.InvariantCulture; var M = go.transform.worldToLocalMatrix; var rows = new List<string>();
    Func<Matrix4x4, string> S = m => "[" + string.Join(",", Enumerable.Range(0, 16).Select(i => m[i / 4, i % 4].ToString("F6", F))) + "]";
    foreach (var sk in go.GetComponentsInChildren<SkinnedMeshRenderer>()) foreach (var b in sk.bones) if (b) rows.Add("\"" + b.name + "\":" + S(M * b.localToWorldMatrix));
    var guns = new List<string>();
    if (w) foreach (var r in w.GetComponentsInChildren<Renderer>()) { var mf = r.GetComponent<MeshFilter>(); var sk = r as SkinnedMeshRenderer; var mesh = mf ? mf.sharedMesh : sk ? sk.sharedMesh : null; if (mesh && r.enabled) guns.Add("{\"mesh\":\"" + mesh.name + "\",\"verts\":" + mesh.vertexCount + ",\"m\":" + S(M * r.transform.localToWorldMatrix) + "}"); }
    File.WriteAllText(Path.Combine(cols, name + ".json"), "{\"bones\":{" + string.Join(",", rows.Distinct()) + "},\"gun\":[" + string.Join(",", guns) + "]}"); L("RIG " + name); }
  // lowest and highest point and the width of the body without what it holds (baked, so the pose counts)
  static string Solid(GameObject go, GameObject w, GameObject o2) {
    var lo = Vector3.one * 99; var hi = -lo;
    foreach (var r in go.GetComponentsInChildren<Renderer>()) { if (!r.enabled || r is ParticleSystemRenderer || (w && r.transform.IsChildOf(w.transform)) || (o2 && r.transform.IsChildOf(o2.transform))) continue;
      var sk = r as SkinnedMeshRenderer; Mesh m = null; if (sk) { m = new Mesh(); sk.BakeMesh(m, true); } else { var mf = r.GetComponent<MeshFilter>(); if (mf) m = mf.sharedMesh; }
      if (!m) continue; if (!m.isReadable) { lo = Vector3.Min(lo, r.bounds.min); hi = Vector3.Max(hi, r.bounds.max); continue; }
      foreach (var v in m.vertices) { var q = r.transform.TransformPoint(v); lo = Vector3.Min(lo, q); hi = Vector3.Max(hi, q); } }
    return "ymin=" + lo.y.ToString("F3") + " ymax=" + hi.y.ToString("F3") + " x=" + (hi.x - lo.x).ToString("F2") + " z=" + (hi.z - lo.z).ToString("F2");
  }
  static GameObject Soldier() {
    var go = UnityEngine.Object.Instantiate(Load("actor/combatant/human/xenonaut/guardian^default^male"));
    var eth = go.transform.Find("Ethnicities"); if (eth) foreach (Transform c in eth) if (!c.GetComponent<Renderer>()) c.gameObject.SetActive(c.name == "default");
    var an = go.GetComponent<Animator>(); an.cullingMode = AnimatorCullingMode.AlwaysAnimate; an.applyRootMotion = false;
    var keys = an.runtimeAnimatorController.animationClips.Distinct().ToArray(); var cs = Load("animation/weapon_override/animations^human^2h^rifle^default").GetComponent<CombatantAnimations>();
    var oc = new AnimatorOverrideController(an.runtimeAnimatorController); var k0 = keys.First(k => k.name == "idle1"); var clip = Find(cs, k0) ?? k0; oc[k0] = clip;
    an.runtimeAnimatorController = oc; an.Rebind(); an.Update(0); an.Update(clip.length * .5f);
    Hold("human_ballistic_rifle", go.GetComponent<HumanoidDataBehaviour>().rightPalm.transform);
    foreach (var r in go.GetComponentsInChildren<Renderer>()) if (r.name.Contains("dropshadow")) r.enabled = false;
    foreach (var s in go.GetComponentsInChildren<SkinnedMeshRenderer>()) s.updateWhenOffscreen = true;
    return go;
  }
  static void Shot(string f, float yaw, bool pair) {
    var cg = new GameObject("cam"); var cam = cg.AddComponent<Camera>(); cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.32f, .34f, .38f); cam.fieldOfView = 22; cam.nearClipPlane = .01f;
    var c = new Vector3(0, .78f + lift, 0) + (pair ? Quaternion.Euler(0, yaw, 0) * Vector3.right * .55f : Vector3.zero);      // one distance for every unit: sizes compare
    var d = Quaternion.Euler(pitch, yaw, 0) * Vector3.forward; cam.transform.position = c - d * 7.4f; cam.transform.LookAt(c);
    var rt = new RenderTexture(720, 720, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB); rt.antiAliasing = 4; cam.targetTexture = rt; cam.Render(); RenderTexture.active = rt;
    var t = new Texture2D(720, 720, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, 720, 720), 0, 0); t.Apply(); File.WriteAllBytes(f, t.EncodeToPNG());
    RenderTexture.active = null; cam.targetTexture = null; UnityEngine.Object.DestroyImmediate(cg); UnityEngine.Object.DestroyImmediate(rt); UnityEngine.Object.DestroyImmediate(t);
  }
}
