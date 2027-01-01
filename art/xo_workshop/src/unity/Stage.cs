// Pictures for the Steam page: scenes of the game's own map pieces and our shipped units, seen by the battle camera. Edit mode, needs graphics.
// Bundles are only read (X2B = the game's, XOB = ours, XOT = our texture/groundcombat). X2JOBS = scene file, X2OUT = folder. Lines:
//   X                                          empty stage
//   P|prefab|x|y|z|yaw[|scale]                 a map piece, path under prefab/groundcombat/environment/ ;  F|prefab|x0|z0|x1|z1  the same piece on every tile of a field
//   A|body|gun|off hand|animation set|clip@0..1|x|z|yaw|flags     flags: tex=material:property:file  scale=1.2  hide=renderer  face=name  y=0.3  list
//   B|ursa or mastiff|clip@seconds|x|z|yaw
//   T|x0|z0|x1|z1|r,g,b|alpha                  coloured tiles on the ground with an outline
//   L|sun yaw|sun pitch|sun|ambient            C|yaw|pitch|height in tiles|x|y|z      S|name|w|h
using System; using System.IO; using System.Linq; using System.Collections.Generic; using System.Globalization; using System.Text.RegularExpressions;
using UnityEngine; using UnityEditor; using Xenonauts.GroundCombat.Scripts; using Xenonauts.GroundCombat.Systems.Animation;
public static class Stage {
  const string R = "assets/assets/xenonauts/prefab/groundcombat/"; static readonly List<AssetBundle> bs = new List<AssetBundle>(); static Transform root; static Light sun, fill; static Camera cam;
  static float N(string s) { return float.Parse(s, CultureInfo.InvariantCulture); }
  static void L(string s) { Debug.Log("[STAGE] " + s); }
  static string Env(string k) { return Environment.GetEnvironmentVariable(k); }
  static GameObject Load(string p) { foreach (var b in bs) if (b.Contains(R + p + ".prefab")) return b.LoadAsset<GameObject>(R + p + ".prefab"); throw new Exception("not found " + p); }
  static AnimationClip Ref(CombatantAnimations s, string i) { return i == null || i == "null" ? null : s._objectReferences[int.Parse(i)] as AnimationClip; }
  // the game's rule: own pairs first, then Parent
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
  static void Open(string dir, string rx) { foreach (var f in Directory.GetFiles(dir).Where(f => !f.EndsWith(".manifest") && Regex.IsMatch(Path.GetFileName(f), rx))) { var b = AssetBundle.LoadFromFile(f); if (b) bs.Add(b); } }
  static void Go() {
    Open(Env("X2B"), "^generated_.*(prefab_ground|model_ground|material_|shader|animat|texture_ground|texture_common)"); Open(Env("XOB"), "^xo_");
    QualitySettings.shadows = ShadowQuality.All; QualitySettings.shadowResolution = ShadowResolution.VeryHigh; QualitySettings.shadowDistance = 90; QualitySettings.shadowCascades = 0; QualitySettings.shadowProjection = ShadowProjection.StableFit;
    QualitySettings.anisotropicFiltering = AnisotropicFiltering.ForceEnable; QualitySettings.skinWeights = SkinWeights.FourBones; QualitySettings.pixelLightCount = 4; QualitySettings.lodBias = 50;
    RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
    sun = new GameObject("sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.shadows = LightShadows.Soft; sun.shadowStrength = .72f; sun.shadowBias = .02f; sun.shadowNormalBias = .1f;
    fill = new GameObject("fill").AddComponent<Light>(); fill.type = LightType.Directional; fill.color = new Color(.8f, .88f, 1); SetLight(20, 48, 1.15f, .5f);
    cam = new GameObject("cam").AddComponent<Camera>(); cam.orthographic = true; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.24f, .24f, .27f); cam.nearClipPlane = .1f; cam.farClipPlane = 120; cam.allowHDR = false;
    Clear(); int n = 0;
    foreach (var raw in File.ReadAllLines(Env("X2JOBS"))) {
      var l = raw.Trim(); n++; if (l == "" || l[0] == '#') continue; var j = l.Split('|');
      try {
        switch (j[0]) {
          case "X": Clear(); break;
          case "P": Piece(j[1], new Vector3(N(j[2]), N(j[3]), N(j[4])), N(j[5]), j.Length > 6 ? N(j[6]) : 1); break;
          case "F": for (float x = N(j[2]); x <= N(j[4]); x++) for (float z = N(j[3]); z <= N(j[5]); z++) Piece(j[1], new Vector3(x, 0, z), 0, 1); break;
          case "A": Actor(j); break;
          case "B": Big(j); break;
          case "T": Tiles(j); break;
          case "L": SetLight(N(j[1]), N(j[2]), N(j[3]), N(j[4])); break;
          case "C": { var q = Quaternion.Euler(N(j[2]), N(j[1]), 0); cam.orthographicSize = N(j[3]) / 2; cam.transform.rotation = q; cam.transform.position = new Vector3(N(j[4]), N(j[5]), N(j[6])) - q * Vector3.forward * 45; break; }
          case "S": Shot(j[1], int.Parse(j[2]), int.Parse(j[3])); break;
          default: throw new Exception("unknown line");
        }
      } catch (Exception e) { L("FAIL line " + n + " " + l + " :: " + e.Message + " " + (e.StackTrace ?? "").Split('\n')[0]); }
    }
    L("DONE");
  }
  static void Clear() { if (root) UnityEngine.Object.DestroyImmediate(root.gameObject); root = new GameObject("root").transform; }
  static void SetLight(float yaw, float pitch, float i, float a) {
    sun.transform.rotation = Quaternion.Euler(pitch, yaw, 0); sun.intensity = i; sun.color = new Color(1, .97f, .91f);
    fill.transform.rotation = Quaternion.Euler(25, yaw + 150, 0); fill.intensity = i * .22f; RenderSettings.ambientLight = new Color(.94f, .97f, 1.06f) * a;
  }
  static void Tidy(GameObject g) {
    foreach (var r in g.GetComponentsInChildren<Renderer>(true)) { if (Regex.IsMatch(r.name, "dropshadow|drop_shadow", RegexOptions.IgnoreCase)) r.enabled = false; var sk = r as SkinnedMeshRenderer; if (sk) sk.updateWhenOffscreen = true; }
    int bad = g.GetComponentsInChildren<Renderer>().Where(r => r.enabled && !(r is ParticleSystemRenderer)).Sum(r => r.sharedMaterials.Count(m => !m || !m.shader || m.shader.name.Contains("Error")));
    if (bad > 0) L("BADMAT " + g.name + " " + bad);
  }
  static void Piece(string p, Vector3 at, float yaw, float k) { var g = UnityEngine.Object.Instantiate(Load("environment/" + p), at, Quaternion.Euler(0, yaw, 0), root); g.transform.localScale = Vector3.one * k; Tidy(g); }
  static GameObject Hold(string w, Transform palm) {
    var g = UnityEngine.Object.Instantiate(Load("item/weapon/" + w)); g.transform.SetParent(palm); g.transform.localScale = Vector3.one; g.transform.localPosition = Vector3.zero; g.transform.localRotation = Quaternion.identity;
    foreach (var t in g.GetComponentsInChildren<Transform>(true)) if (t.name == "damaged") t.gameObject.SetActive(false);
    return g;
  }
  static void Actor(string[] j) {
    var go = UnityEngine.Object.Instantiate(Load("actor/combatant/" + j[1]), Vector3.zero, Quaternion.identity, root); var fl = j.Length > 9 ? j[9] : "";
    var hd = go.GetComponent<HumanoidDataBehaviour>(); var md = go.GetComponent<MechanicalDataBehaviour>(); var lp = hd ? hd.leftPalm : md ? md.leftPalm : null; var rp = hd ? hd.rightPalm : md ? md.rightPalm : null;
    var fm = Regex.Match(fl, @"face=(\w+)"); var eth = go.transform.Find("Ethnicities");
    if (eth) foreach (Transform c in eth) if (!c.GetComponent<Renderer>()) c.gameObject.SetActive(c.name == (fm.Success ? fm.Groups[1].Value : "default"));
    var an = go.GetComponent<Animator>(); an.cullingMode = AnimatorCullingMode.AlwaysAnimate; an.applyRootMotion = false;
    var ctl = an.runtimeAnimatorController; var keys = ctl.animationClips.Distinct().ToArray(); var cs = j[4] == "-" ? null : Load("animation/weapon_override/animations^" + j[4]).GetComponent<CombatantAnimations>();
    var p = j[5].Split('@'); float at = p.Length > 1 ? N(p[1]) : .5f; AnimationClip clip = null;
    if (p[0].StartsWith("t:")) clip = cs ? Target(cs, p[0].Substring(2)) : null;
    else foreach (var k in keys.Where(k => k.name == p[0])) { var o = cs ? Find(cs, k) : null; if (o) { clip = o; break; } if (!clip) clip = k; }
    if (!clip) L("NOCLIP " + j[1] + " " + j[5] + " has " + string.Join(",", keys.Select(k => k.name)));
    var oc = new AnimatorOverrideController(ctl); if (clip) foreach (var k in keys.Where(k => k.name == "idle1")) oc[k] = clip;
    an.runtimeAnimatorController = oc; an.Rebind(); an.Update(0); if (clip) an.Update(clip.length * at); an.enabled = false;
    var w = j[2] != "-" && rp ? Hold(j[2], rp.transform) : null; var o2 = j[3] != "-" && lp ? Hold(j[3], lp.transform) : null;
    foreach (Match m in Regex.Matches(fl, @"tex=([^:]+):([^:]+):([^ ]+)")) Swap(go, m.Groups[1].Value, m.Groups[2].Value, m.Groups[3].Value);
    foreach (Match m in Regex.Matches(fl, @"hide=([^ ]+)")) foreach (var r in go.GetComponentsInChildren<Renderer>(true)) if (r.name.Trim() == m.Groups[1].Value) r.enabled = false;
    var sc = Regex.Match(fl, @"scale=([\d.]+)");
    if (sc.Success) { float k = N(sc.Groups[1].Value); go.transform.localScale = Vector3.one * k; if (!fl.Contains("gunbig")) { if (w) w.transform.localScale = Vector3.one / k; if (o2) o2.transform.localScale = Vector3.one / k; } }
    if (fl.Contains("list")) L("PARTS " + j[1] + " " + string.Join(" ; ", go.GetComponentsInChildren<Renderer>(true).Select(r => r.name + (r.enabled && r.gameObject.activeInHierarchy ? "" : "(off)") + "=" + string.Join(",", r.sharedMaterials.Select(m => m ? m.name : "-")))));
    Tidy(go); var ym = Regex.Match(fl, @"(^| )y=([-\d.]+)"); go.transform.SetPositionAndRotation(new Vector3(N(j[6]), ym.Success ? N(ym.Groups[2].Value) : 0, N(j[7])), Quaternion.Euler(0, N(j[8]), 0));
  }
  static readonly Dictionary<string, Texture2D> tx = new Dictionary<string, Texture2D>();
  static void Swap(GameObject go, string mat, string prop, string file) {
    Texture2D t; if (!tx.TryGetValue(file, out t) || !t) { t = new Texture2D(2, 2, TextureFormat.RGBA32, true); t.LoadImage(File.ReadAllBytes(Path.Combine(Env("XOT"), file + ".png"))); t.anisoLevel = 8; tx[file] = t; }
    int n = 0;
    foreach (var r in go.GetComponentsInChildren<Renderer>(true)) { var ms = r.sharedMaterials; for (int i = 0; i < ms.Length; i++) if (ms[i] && ms[i].name.Replace("(Clone)", "") == mat) { ms[i] = new Material(ms[i]) { name = ms[i].name }; ms[i].SetTexture(prop, t); n++; } r.sharedMaterials = ms; }
    if (n == 0) L("NOSWAP " + go.name + " " + mat);
  }
  static void Big(string[] j) {
    var go = UnityEngine.Object.Instantiate(Load("actor/combatant/mechanical/xo_machines/" + j[1]), Vector3.zero, Quaternion.identity, root); var an = go.GetComponentInChildren<Animator>(); var cl = an.runtimeAnimatorController.animationClips;
    var p = j[2].Split('@'); var c = cl.FirstOrDefault(x => x.name == p[0] || x.name.EndsWith("|" + p[0])); if (!c) L("NOCLIP " + j[1] + " has " + string.Join(",", cl.Select(x => x.name))); else c.SampleAnimation(an.gameObject, N(p[1]));
    an.enabled = false; Tidy(go); var h = new GameObject("at").transform; h.SetParent(root); go.transform.SetParent(h, true); h.SetPositionAndRotation(new Vector3(N(j[3]), 0, N(j[4])), Quaternion.Euler(0, N(j[5]), 0));   // the model root has a rotation of its own
  }
  static void Quad(float x0, float z0, float x1, float z1, float y, Color col) {
    var g = new GameObject("tile"); g.transform.SetParent(root); var m = new Mesh { vertices = new[] { new Vector3(x0, y, z0), new Vector3(x0, y, z1), new Vector3(x1, y, z1), new Vector3(x1, y, z0) }, triangles = new[] { 0, 1, 2, 0, 2, 3 } }; m.colors = new[] { col, col, col, col };
    g.AddComponent<MeshFilter>().sharedMesh = m; var r = g.AddComponent<MeshRenderer>(); r.sharedMaterial = new Material(Shader.Find("Sprites/Default")) { renderQueue = 2460 }; r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
  }
  static void Tiles(string[] j) {
    var c = j[5].Split(',').Select(N).ToArray(); float a = N(j[6]), e = .035f, o = .47f, y = .025f; var f = new Color(c[0], c[1], c[2], a); var l = new Color(c[0], c[1], c[2], Mathf.Min(1, a * 3.2f));
    for (float x = N(j[1]); x <= N(j[3]); x++) for (float z = N(j[2]); z <= N(j[4]); z++) { Quad(x - o, z - o, x + o, z + o, y, f); Quad(x - o, z - o, x + o, z - o + e, y + .004f, l); Quad(x - o, z + o - e, x + o, z + o, y + .004f, l); Quad(x - o, z - o, x - o + e, z + o, y + .004f, l); Quad(x + o - e, z - o, x + o, z + o, y + .004f, l); }
  }
  static void Shot(string name, int w, int h) {
    var rt = new RenderTexture(w * 2, h * 2, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB); rt.antiAliasing = 8; cam.targetTexture = rt; cam.Render(); RenderTexture.active = rt;
    var t = new Texture2D(w * 2, h * 2, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, w * 2, h * 2), 0, 0); t.Apply(); File.WriteAllBytes(Path.Combine(Env("X2OUT"), name + ".png"), t.EncodeToPNG());
    RenderTexture.active = null; cam.targetTexture = null; UnityEngine.Object.DestroyImmediate(rt); UnityEngine.Object.DestroyImmediate(t); L("SHOT " + name);
  }
}
