// Renders body + weapon + pose with the clips the game itself would pick, and measures them. Edit mode, needs graphics.
// The game's bundles are opened read-only (AssetBundle.LoadFromFile). All output goes to X2OUT.
// Job list (env X2JOBS), one per line: out|body prefab|main weapon or -|off-hand weapon or -|animation set or - (raw controller)|pose|yaw|flags
using System; using System.IO; using System.Linq; using System.Collections.Generic; using System.Globalization; using System.Text.RegularExpressions;
using UnityEngine; using UnityEditor; using RootMotion.FinalIK; using Xenonauts.GroundCombat.Scripts; using Xenonauts.GroundCombat.Systems.Animation;
public static class CheckApc {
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
    var lg = new GameObject("l").AddComponent<Light>(); lg.type = LightType.Directional; lg.intensity = 1.3f;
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
    if (flags.Contains("sit")) Sit(go);
    if (flags.Contains("stoop")) { Func<string, Transform> T = n => go.GetComponentsInChildren<Transform>(true).First(t => t.name == "Bip001 " + n); Aim(T("Spine"), T("Neck"), new Vector3(0, .42f, 1)); Aim(T("Neck"), T("Head"), new Vector3(0, .55f, 1)); }
    var bk = Regex.Match(flags, @"bake=(\w+)"); if (bk.Success) Bake(go, bk.Groups[1].Value);
    if (flags.Contains("mats")) { Mats(go, body); if (w) Mats(w, main); if (o2) Mats(o2, off); }
    if (flags.Contains("mounts")) foreach (var t in go.GetComponentsInChildren<Transform>(true)) if (Regex.IsMatch(t.name, "palm|barrel|gunRotate.*(EX)$|gunFocus.*(ROOT|END)_EX|^head$|MainBody|Turret", RegexOptions.IgnoreCase)) L("MOUNT " + outp + " " + t.name + " pos=" + go.transform.InverseTransformPoint(t.position).ToString("F3") + " fwd=" + go.transform.InverseTransformDirection(t.forward).ToString("F2") + " up=" + go.transform.InverseTransformDirection(t.up).ToString("F2"));
    if (flags.Contains("mounts") && wd && wd.GetMuzzle()) L("MOUNT " + outp + " WEAPON-MUZZLE pos=" + go.transform.InverseTransformPoint(wd.GetMuzzle().position).ToString("F3") + " fwd=" + go.transform.InverseTransformDirection(wd.GetMuzzle().forward).ToString("F2"));
    if (flags.Contains("noweapon") && w) w.SetActive(false);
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
    var pm = Regex.Match(flags, @"pitch=(\d+)"); pitch = pm.Success ? float.Parse(pm.Groups[1].Value) : 12f; var fm = Regex.Match(flags, @"fov=(\d+)"); fov = fm.Success ? float.Parse(fm.Groups[1].Value) : 22f;
    Shot(Path.Combine(Environment.GetEnvironmentVariable("X2OUT"), outp + ".png"), yaw, md); UnityEngine.Object.DestroyImmediate(go);
  }
  static void Align(Transform tgt, Transform off, IKEffector eff) {
    Quaternion q = Quaternion.identity; Vector3 v = Vector3.zero; var t = off; while (t != null && t != eff.bone) { v = t.localPosition + t.localRotation * v; q = t.localRotation * q; t = t.parent; }
    var q2 = tgt.rotation * Quaternion.Inverse(q); eff.target = null; eff.position = tgt.position - q2 * v; eff.rotation = q2;
  }
  static float pitch = 12f, fov = 22f; static string cols = Environment.GetEnvironmentVariable("X2TEX");
  static void Swap(GameObject go, Match m) { foreach (var r in go.GetComponentsInChildren<Renderer>(true)) { var ms = r.sharedMaterials; for (int i = 0; i < ms.Length; i++) if (ms[i] && ms[i].name.Replace("(Clone)", "") == m.Groups[1].Value) {
      var t = new Texture2D(2, 2, TextureFormat.RGBA32, true); t.LoadImage(File.ReadAllBytes(Path.Combine(cols, m.Groups[3].Value.Replace("%", ":") + ".png"))); ms[i] = new Material(ms[i]) { name = ms[i].name }; ms[i].SetTexture(m.Groups[2].Value, t); } r.sharedMaterials = ms; } }
  // Posed meshes in body space (Unity axes) as OBJ: one group per renderer, usemtl = material name.
  static void Aim(Transform bone, Transform tip, Vector3 dir) { bone.rotation = Quaternion.FromToRotation(tip.position - bone.position, dir) * bone.rotation; }
  static void Sit(GameObject go) { Func<string, Transform> T = n => go.GetComponentsInChildren<Transform>(true).First(t => t.name == "Bip001 " + n); Aim(T("Spine"), T("Neck"), new Vector3(0, 1, -.10f)); Aim(T("Neck"), T("Head"), new Vector3(0, 1, .15f));
    foreach (var s in new[] { "L", "R" }) { float x = s == "L" ? -1 : 1; var foot = T(s + " Foot"); var f0 = foot.rotation; Aim(T(s + " Thigh"), T(s + " Calf"), new Vector3(x * .14f, .48f, .88f)); Aim(T(s + " Calf"), foot, new Vector3(0, -1, .04f)); foot.rotation = f0; } }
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
  static void Shot(string f, float yaw, bool mech) {
    var cg = new GameObject("cam"); var cam = cg.AddComponent<Camera>(); cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.32f, .34f, .38f); cam.fieldOfView = fov; cam.nearClipPlane = .01f;
    var c = new Vector3(0, mech ? .5f : .68f, .08f); var d = Quaternion.Euler(pitch, yaw, 0) * Vector3.forward; cam.transform.position = c - d * (mech ? 6.2f : 5.4f); cam.transform.LookAt(c);
    var rt = new RenderTexture(720, 720, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB); rt.antiAliasing = 4; cam.targetTexture = rt; cam.Render(); RenderTexture.active = rt;
    var t = new Texture2D(720, 720, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, 720, 720), 0, 0); t.Apply(); File.WriteAllBytes(f, t.EncodeToPNG());
    RenderTexture.active = null; cam.targetTexture = null; UnityEngine.Object.DestroyImmediate(cg); UnityEngine.Object.DestroyImmediate(rt); UnityEngine.Object.DestroyImmediate(t);
  }
}
