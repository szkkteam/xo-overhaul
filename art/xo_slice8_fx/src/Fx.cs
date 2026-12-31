// Effect prefabs on real ground tiles through the battle camera (30 degrees, yaw 45, ortho 7.5 on 1080 px) and the game's own fog/light filter.
// Env X2B game bundles (read-only), X2OUT, X2JOBS, X2VIEWS. Lines:  info|prefab   shot|name|time|w|h|item;item..   item = prefab@x,y,z[@yaw]
// Each shot writes name_day.png (no filter) and one picture per view "name,r,g,b,d|n" (r,g,b = the game's screen texture; d/n = day or night camera values)
using System; using System.IO; using System.Linq; using System.Collections.Generic; using System.Globalization; using System.Text.RegularExpressions;
using UnityEngine; using UnityEditor;
public static class Fx {
  const string R = "assets/assets/xenonauts/prefab/groundcombat/";
  static readonly List<AssetBundle> bs = new List<AssetBundle>(); static Shader fow; static readonly List<GameObject> junk = new List<GameObject>(); static string O = Environment.GetEnvironmentVariable("X2OUT");
  static float F(string s) { return float.Parse(s, CultureInfo.InvariantCulture); }
  static void L(string s) { Debug.Log("[FX] " + s); }
  // own:<r,g,b hex>:<height>  = two crossed upright quads + a flat square frame, additive, no script, no particles
  static GameObject Own(string p) { var a = p.Split(':'); Color c; ColorUtility.TryParseHtmlString("#" + a[1], out c); float h = F(a[2]); var g = new GameObject("own"); var sh = Shader.Find("Legacy Shaders/Particles/Additive");
    var col = new Texture2D(32, 64, TextureFormat.RGBA32, false); col.wrapMode = TextureWrapMode.Clamp; for (int x = 0; x < 32; x++) for (int y = 0; y < 64; y++) { float u = Mathf.Abs((x + .5f) / 16f - 1), v = y / 63f; float e = Mathf.Clamp01(1 - u); float k = (.45f * Mathf.SmoothStep(0, 1, e * 1.6f) + .55f * Mathf.Exp(-u * u * 14)) * Mathf.Pow(1 - v, 1.3f) * Mathf.SmoothStep(0, 1, v / .07f) * .6f; col.SetPixel(x, y, new Color(1, 1, 1, k)); } col.Apply();
    var fr = new Texture2D(64, 64, TextureFormat.RGBA32, false); fr.wrapMode = TextureWrapMode.Clamp; for (int x = 0; x < 64; x++) for (int y = 0; y < 64; y++) { float d = Mathf.Min(Mathf.Min(x, 63 - x), Mathf.Min(y, 63 - y)); float cx = x - 31.5f, cy = y - 31.5f, rr = Mathf.Sqrt(cx * cx + cy * cy); bool ring = h == 0, arc = Mathf.Repeat(Mathf.Atan2(cy, cx) / (2 * Mathf.PI) * 4 + .125f, 1) > .25f;
      fr.SetPixel(x, y, new Color(1, 1, 1, ring ? (rr > 23 && rr < 29 && arc ? 1 : rr < 6 ? 1 : rr < 23 ? .22f : 0) : d < 2 ? 0 : d < 7 ? 1 : .28f)); } fr.Apply();
    Action<Texture2D, Vector3, Quaternion, Vector3, float> q = (tx, pos, rot, sc, k) => { var o = GameObject.CreatePrimitive(PrimitiveType.Quad); o.transform.SetParent(g.transform); o.transform.localPosition = pos; o.transform.localRotation = rot; o.transform.localScale = sc; var m = new Material(sh); m.mainTexture = tx; m.SetColor("_TintColor", new Color(c.r * .5f, c.g * .5f, c.b * .5f, k)); m.renderQueue = 3100; o.GetComponent<Renderer>().sharedMaterial = m; };
    if (h > 0) foreach (var y in new[] { 45f, 135f }) { q(col, new Vector3(0, h / 2, 0), Quaternion.Euler(0, y, 0), new Vector3(.9f, h, 1), .5f); q(col, new Vector3(0, h / 2, 0), Quaternion.Euler(0, y + 180, 0), new Vector3(.9f, h, 1), .5f); }
    q(fr, new Vector3(0, .03f, 0), Quaternion.Euler(90, 0, 0), Vector3.one * .96f, .5f); return g; }
  static GameObject Load(string p) { if (p.StartsWith("own:")) { var o = Own(p); o.transform.position = new Vector3(0, -500, 0); junk.Add(o); return o; } foreach (var b in bs) if (b.Contains(R + p + ".prefab")) return b.LoadAsset<GameObject>(R + p + ".prefab"); throw new Exception("not found " + p); }
  public static void Run() { try { Go(); } catch (Exception e) { L("EXC " + e); EditorApplication.Exit(1); } }
  static void Go() {
    foreach (var f in Directory.GetFiles(Environment.GetEnvironmentVariable("X2B")).Where(f => !f.EndsWith(".manifest"))) { var n = Path.GetFileName(f);
      if (n.StartsWith("generated_") && Regex.IsMatch(n, "prefab_ground|model_ground|material_|shader|animat|texture_ground|texture_common")) { var b = AssetBundle.LoadFromFile(f); if (b) bs.Add(b); } }
    var xb = Environment.GetEnvironmentVariable("X2XB"); if (!string.IsNullOrEmpty(xb)) { var b0 = AssetBundle.LoadFromFile(xb); if (!b0) throw new Exception("own bundle"); bs.Add(b0); foreach (var a in b0.GetAllAssetNames()) L("OWN " + a); }
    foreach (var b in bs) foreach (var a in b.GetAllAssetNames()) if (a.EndsWith("fow/shroud_and_fow.shader")) fow = b.LoadAsset<Shader>(a);
    L("fow shader " + (fow ? fow.name + " supported=" + fow.isSupported : "none"));
    RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Trilight; RenderSettings.ambientEquatorColor = RenderSettings.ambientGroundColor = new Color(.8745f, .8745f, .8745f); RenderSettings.ambientSkyColor = new Color(.976f, .98f, .984f);
    var sun = new GameObject("sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = 1f; sun.transform.rotation = Quaternion.Euler(50, 20, 0);
    foreach (var l in File.ReadAllLines(Environment.GetEnvironmentVariable("X2JOBS")).Where(x => x.Contains("|"))) { var j = l.Trim().Split('|'); try { if (j[0] == "info") Info(j[1]); else Shot(j); } catch (Exception e) { L("FAIL " + l.Substring(0, Math.Min(80, l.Length)) + " " + e.Message); } }
    L("DONE");
  }
  static string PathOf(Transform t, Transform r) { return t == r ? "." : (t.parent == r ? "" : PathOf(t.parent, r) + "/") + t.name; }
  static void Info(string p) {
    var g = UnityEngine.Object.Instantiate(Load(p)); g.transform.position = Vector3.zero; L("INFO " + p);
    foreach (var s in g.GetComponentsInChildren<ParticleSystem>(true)) { var m = s.main; var r = s.GetComponent<ParticleSystemRenderer>(); var mt = r.sharedMaterial; var c = m.startColor;
      L("  PS " + PathOf(s.transform, g.transform) + (s.gameObject.activeInHierarchy ? "" : " [inactive]") + " loop=" + m.loop + " dur=" + m.duration.ToString("F1") + " life=" + m.startLifetime.constantMin.ToString("F1") + "-" + m.startLifetime.constantMax.ToString("F1") + " size=" + m.startSize.constantMin.ToString("F2") + "-" + m.startSize.constantMax.ToString("F2") + " rate=" + s.emission.rateOverTime.constantMax + " col=" + c.mode + ":" + c.colorMin + "/" + c.colorMax + (s.colorOverLifetime.enabled && s.colorOverLifetime.color.gradient != null ? " colLife=" + s.colorOverLifetime.color.gradient.Evaluate(.4f) : "") + " stop=" + m.stopAction + " mat=" + (mt ? mt.name + "<" + mt.shader.name + ">" + (mt.HasProperty("_TintColor") ? mt.GetColor("_TintColor").ToString() : "") : "none") + " on=" + r.enabled); }
    foreach (var l in g.GetComponentsInChildren<Light>(true)) L("  LIGHT " + PathOf(l.transform, g.transform) + " " + l.type + " range=" + l.range + " int=" + l.intensity + " col=" + l.color + " on=" + (l.enabled && l.gameObject.activeInHierarchy));
    var ps = g.GetComponentsInChildren<ParticleSystem>(); var roots = Roots(g);
    foreach (var t in new[] { .5f, 1f, 2f, 5f, 10f, 30f, 60f }) { foreach (var s in roots) s.Simulate(t, true, true); Bounds b = new Bounds(); bool has = false; foreach (var s in ps) if (s.particleCount > 0) { var rb = s.GetComponent<Renderer>().bounds; if (!has) { b = rb; has = true; } else b.Encapsulate(rb); }
      L("  t=" + t + " particles=" + ps.Sum(s => s.particleCount) + (has ? " min=" + b.min.ToString("F2") + " max=" + b.max.ToString("F2") : "")); }
    UnityEngine.Object.DestroyImmediate(g);
  }
  static List<ParticleSystem> Roots(GameObject g) { return g.GetComponentsInChildren<ParticleSystem>().Where(s => !s.transform.parent || !s.transform.parent.GetComponentInParent<ParticleSystem>()).ToList(); }
  static void Shot(string[] j) {
    float t = F(j[2]); int W = int.Parse(j[3]), H = int.Parse(j[4]); var gs = new List<GameObject>(); int seed = 1;
    foreach (var it in j[5].Split(';')) { var q = it.Split('@'); var c = q[1].Split(',');
      var g = UnityEngine.Object.Instantiate(Load(q[0]), new Vector3(F(c[0]), F(c[1]), F(c[2])), Quaternion.Euler(0, q.Length > 2 ? F(q[2]) : 0, 0)); gs.Add(g);
      foreach (var s in g.GetComponentsInChildren<ParticleSystem>()) { s.Stop(false, ParticleSystemStopBehavior.StopEmittingAndClear); s.useAutoRandomSeed = false; s.randomSeed = (uint)(seed++ * 7919); }
      foreach (var s in Roots(g)) s.Simulate(t, true, true);
      foreach (var r in g.GetComponentsInChildren<Renderer>(true)) if (r.sharedMaterial && r.sharedMaterial.HasProperty("_Run")) { if (!r.sharedMaterial.shader.isSupported) L("UNSUPPORTED " + r.sharedMaterial.shader.name); r.sharedMaterial.SetFloat("_Run", 0); r.sharedMaterial.SetFloat("_T", t); }
      var an = g.GetComponent<Animator>(); if (an && an.runtimeAnimatorController) { var k = an.runtimeAnimatorController.animationClips.FirstOrDefault(x => x.name == "idle1"); if (q.Length > 3) { k = an.runtimeAnimatorController.animationClips.FirstOrDefault(x => x.name.ToLower() == q[3].TrimEnd('0')); if (!k) L("NOCLIP " + q[3] + " of " + string.Join(" ", an.runtimeAnimatorController.animationClips.Select(x => x.name).Distinct().Where(x => { var y = x.ToLower(); return y.Contains("dea") || y.Contains("unc") || y.Contains("die") || y.Contains("drop") || y.Contains("lying"); }))); }
        if (k) k.SampleAnimation(g, q.Length > 3 ? k.length : .3f); if (q.Length > 3) foreach (var r in g.GetComponentsInChildren<Renderer>(true)) if (r.gameObject.layer == 9) r.gameObject.layer = q[3].EndsWith("0") ? 0 : 8; }   // a fourth part = clip of a fallen body, on the Corpse layer as in the game
      if (q[0].Contains("field_")) foreach (var x in g.GetComponentsInChildren<Transform>(true)) if (x.parent && x.parent.name == "Undamaged") x.gameObject.SetActive(true);   // the game picks the plants at random
      var eth = g.transform.Find("Ethnicities"); if (eth) foreach (Transform x in eth) if (!x.GetComponent<Renderer>()) x.gameObject.SetActive(x.name == "default"); }
    var cg = new GameObject("cam"); var cam = cg.AddComponent<Camera>(); cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = Color.black; cam.orthographic = true; cam.orthographicSize = F(Environment.GetEnvironmentVariable("X2ZOOM") ?? "7.5") * H / 1080f; { var cl = (Environment.GetEnvironmentVariable("X2CLIP") ?? "0.1,200").Split(','); cam.nearClipPlane = F(cl[0]); cam.farClipPlane = F(cl[1]); } cam.cullingMask = ~(1 << 15); cam.depthTextureMode = DepthTextureMode.Depth;
    cam.transform.rotation = Quaternion.Euler(30, 45, 0); cam.transform.position = new Vector3(0, .6f, 0) - cam.transform.forward * 60;
    var rt = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB); rt.antiAliasing = 4; cam.targetTexture = rt; { var fg = new Texture2D(1, 1, TextureFormat.RGB24, false, true); fg.SetPixel(0, 0, new Color(0, Environment.GetEnvironmentVariable("X2FOG") == "1" ? 1 : 0, 1)); fg.Apply(); Shader.SetGlobalTexture("_GCShroudFowLight", fg); } cam.Render();
    Save(rt, Path.Combine(O, j[1] + "_day.png"));
    if (fow && j.Length > 6 && j[6] != "") { var tx = new Texture2D(W, H, TextureFormat.RGB24, false, true); tx.filterMode = FilterMode.Point; var px = new Color[W * H]; var ls = j[6].Split(';').Select(q => q.Split(',').Select(F).ToArray()).ToArray();
      for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { var ray = cam.ViewportPointToRay(new Vector3((x + .5f) / W, (y + .5f) / H, 0)); var gp = ray.origin - ray.direction * (ray.origin.y / ray.direction.y); float lx = Mathf.Round(gp.x), lz = Mathf.Round(gp.z), s = 0; foreach (var q in ls) { float ds = Mathf.Sqrt((lx - q[0]) * (lx - q[0]) + (lz - q[1]) * (lz - q[1])); if (ds <= q[2]) s = Mathf.Max(s, q.Length > 3 ? 1 : 1 - ds / q[2]); } px[y * W + x] = new Color(0, 0, s, 1); }
      tx.SetPixels(px); tx.Apply(); Filt(rt, j[1] + "_night", tx, true); }
    if (fow) { if (j[1] == "probe") for (int i = 0; i < 8; i++) Filt(rt, j[1] + "_" + i, new Color(i & 1, (i >> 1) & 1, (i >> 2) & 1, 1), false);
      else foreach (var v in Environment.GetEnvironmentVariable("X2VIEWS").Split(' ')) { var a = v.Split(','); Filt(rt, j[1] + "_" + a[0], new Color(F(a[1]), F(a[2]), F(a[3]), 1), a[4] == "n"); } }
    cam.targetTexture = null; UnityEngine.Object.DestroyImmediate(cg); foreach (var g in gs) UnityEngine.Object.DestroyImmediate(g); foreach (var o in junk) UnityEngine.Object.DestroyImmediate(o); junk.Clear(); L("SHOT " + j[1]);
  }
  static void Filt(RenderTexture src, string n, Color c, bool night) { var tx = new Texture2D(4, 4, TextureFormat.RGB24, false, true); tx.SetPixels(Enumerable.Repeat(c, 16).ToArray()); tx.Apply(); Filt(src, n, tx, night); }
  static void Filt(RenderTexture src, string n, Texture tx, bool night) {
    var m = new Material(fow);
    m.SetTexture("_GCShroudFowLight", tx); m.SetColor("_ShroudColor", new Color(0, 0, 0, 1)); m.SetColor("_FogColor", new Color(0, 0, 0, night ? .725f : .302f)); m.SetColor("_LightMinimumColor", new Color(0, 0, 0, night ? .725f : 1)); m.SetColor("_LightMaximumColor", new Color(0, 0, 0, night ? .235f : 0)); m.SetInt("_LightSteps", night ? 20 : 10);
    var d = new RenderTexture(src.width, src.height, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB); Graphics.Blit(src, d, m); Save(d, Path.Combine(O, n + ".png")); UnityEngine.Object.DestroyImmediate(d);
  }
  static void Save(RenderTexture rt, string f) { RenderTexture.active = rt; var t = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0); t.Apply(); File.WriteAllBytes(f, t.EncodeToPNG()); RenderTexture.active = null; UnityEngine.Object.DestroyImmediate(t); }
}
