// Dumps the Brute's body in left-palm space (= shield prefab root space) for every clip of a set. Edit mode, scratch project only.
// Env: X2B bundle dir (read-only), X2FIT out dir, X2SET, X2BODIES (;-list), X2STEP frames per second.
using System; using System.IO; using System.Linq; using System.Collections.Generic; using System.Globalization; using System.Text.RegularExpressions; using System.Text;
using UnityEngine; using UnityEditor; using RootMotion.FinalIK; using Xenonauts.GroundCombat.Scripts; using Xenonauts.GroundCombat.Systems.Animation;
public static class Fit {
  const string R = "assets/assets/xenonauts/prefab/groundcombat/"; static readonly List<AssetBundle> bs = new List<AssetBundle>();
  static GameObject Load(string p) { foreach (var b in bs) if (b.Contains(R + p + ".prefab")) return b.LoadAsset<GameObject>(R + p + ".prefab"); throw new Exception("not found " + p); }
  static AnimationClip Ref(CombatantAnimations s, string i) { return i == null || i == "null" ? null : s._objectReferences[int.Parse(i)] as AnimationClip; }
  public static void Run() { try { Go(); } catch (Exception e) { Debug.Log("[FIT] EXC " + e); EditorApplication.Exit(1); } }
  static void Go() {
    foreach (var f in Directory.GetFiles(Environment.GetEnvironmentVariable("X2B")).Where(f => !f.EndsWith(".manifest"))) { var n = Path.GetFileName(f);
      if (n.StartsWith("generated_") && Regex.IsMatch(n, "prefab_ground|model_ground|material_|shader|animat|texture_ground|texture_common")) { var b = AssetBundle.LoadFromFile(f); if (b) bs.Add(b); } }
    string od = Environment.GetEnvironmentVariable("X2FIT"); float fps = float.Parse(Environment.GetEnvironmentVariable("X2STEP") ?? "10", CultureInfo.InvariantCulture);
    var cs = Load("animation/weapon_override/animations^" + Environment.GetEnvironmentVariable("X2SET")).GetComponent<CombatantAnimations>();
    var clips = new List<KeyValuePair<string, AnimationClip>>();
    for (int i = 0; i < cs._serializedStateKeys.Count; i++) { var v = cs._serializedStateValues[i] ?? "";
      if (cs._serializedStateKeys[i] == "_clipOverrides") foreach (Match m in Regex.Matches(v, "\"Key\":(null|\\d+),\"Value\":(null|\\d+)")) { var k = Ref(cs, m.Groups[1].Value); var c = Ref(cs, m.Groups[2].Value); if (c) clips.Add(new KeyValuePair<string, AnimationClip>(k ? k.name : c.name, c)); }
      else { var m = Regex.Match(v, "\"target\":(\\d+)"); if (m.Success) { var c = Ref(cs, m.Groups[1].Value); if (c) clips.Add(new KeyValuePair<string, AnimationClip>("t:" + cs._serializedStateKeys[i], c)); } } }
    foreach (var body in Environment.GetEnvironmentVariable("X2BODIES").Split(';')) One(body, clips, od, fps);
    Debug.Log("[FIT] DONE");
  }
  static void One(string body, List<KeyValuePair<string, AnimationClip>> clips, string od, float fps) {
    var go = UnityEngine.Object.Instantiate(Load("actor/combatant/" + body), Vector3.zero, Quaternion.identity); var hd = go.GetComponent<HumanoidDataBehaviour>(); var lp = hd.leftPalm.transform; var rp = hd.rightPalm.transform;
    var an = go.GetComponent<Animator>(); an.cullingMode = AnimatorCullingMode.AlwaysAnimate; an.applyRootMotion = false; var ctl = an.runtimeAnimatorController; var keys = ctl.animationClips.Distinct().ToArray();
    var g = UnityEngine.Object.Instantiate(Load("item/weapon/alien_plasma_pistol")); g.transform.SetParent(rp); g.transform.localScale = Vector3.one; g.transform.localPosition = Vector3.zero; g.transform.localRotation = Quaternion.identity; var mz = g.GetComponent<WeaponDataBehaviour>().GetMuzzle();
    var sm = go.GetComponentsInChildren<SkinnedMeshRenderer>().Where(r => r.enabled && r.sharedMesh && !r.name.Contains("dropshadow")).ToArray(); var st = go.GetComponentsInChildren<MeshRenderer>().Where(r => r.enabled && !r.transform.IsChildOf(g.transform)).Select(r => r.name).ToArray();
    Debug.Log("[FIT] " + body + " skinned=" + string.Join(",", sm.Select(s => s.name + ":" + s.sharedMesh.vertexCount + ":read=" + s.sharedMesh.isReadable)) + " static=" + string.Join(",", st) + " palmScale=" + lp.lossyScale.ToString("F4") + " clips=" + clips.Count);
    var gm = new List<Vector3>(); try { foreach (var r in g.GetComponentsInChildren<MeshFilter>()) { var m0 = rp.worldToLocalMatrix * r.transform.localToWorldMatrix; foreach (var v in r.sharedMesh.vertices) gm.Add(m0.MultiplyPoint3x4(v)); } } catch (Exception e) { Debug.Log("[FIT] pistol mesh: " + e.Message); }
    File.WriteAllText(Path.Combine(od, "pistol.txt"), string.Join("\n", gm.Select(v => string.Format(CultureInfo.InvariantCulture, "{0:R} {1:R} {2:R}", v.x, v.y, v.z)))); Debug.Log("[FIT] pistol verts " + gm.Count);
    string stem = Path.Combine(od, body.Split('/').Last().Split('^')[0]); var hdr = new List<string>(); var tmp = new Mesh(); bool tri = false;
    using (var bw = new BinaryWriter(File.Create(stem + ".verts"))) {
      Action<string, float> snap = (name, t) => { int n = 0; var w2p = lp.worldToLocalMatrix;
        var idx = new List<int>(); foreach (var s in sm) { s.BakeMesh(tmp, true); var m = w2p * s.transform.localToWorldMatrix; var vs = tmp.vertices; if (!tri) { foreach (var q in tmp.triangles) idx.Add(q + n); }
          foreach (var v in vs) { var p = m.MultiplyPoint3x4(v); bw.Write(p.x); bw.Write(p.y); bw.Write(p.z); } n += vs.Length; }
        if (!tri) { File.WriteAllText(stem + ".tris", string.Join(" ", idx)); File.WriteAllText(stem + ".parts", string.Join("\n", sm.Select(s => s.name + " " + s.sharedMesh.vertexCount))); tri = true; }
        var l = lp.localToWorldMatrix; var rl = w2p * rp.localToWorldMatrix; hdr.Add(name + "|" + t.ToString("F3", CultureInfo.InvariantCulture) + "|" + n + "|" + string.Join(" ", Enumerable.Range(0, 16).Select(i => l[i / 4, i % 4].ToString("R", CultureInfo.InvariantCulture))) + "|" + string.Join(" ", Enumerable.Range(0, 16).Select(i => rl[i / 4, i % 4].ToString("R", CultureInfo.InvariantCulture)))); };
      var seen = new HashSet<AnimationClip>();
      foreach (var kv in clips) { if (!seen.Add(kv.Value)) continue; var c = kv.Value; int N = Mathf.Max(2, Mathf.CeilToInt(c.length * fps));
        var oc = new AnimatorOverrideController(ctl); foreach (var k in keys.Where(k => k.name == "idle1")) oc[k] = c; an.runtimeAnimatorController = oc;
        for (int i = 0; i <= N; i++) { an.Rebind(); an.Update(0); an.Update(c.length * Mathf.Min(.995f, i / (float)N)); snap(kv.Key, i / (float)N); }
        if (Regex.IsMatch(kv.Key, "aim|shoot")) { var aim = go.GetComponent<AimIK>(); var look = go.GetComponent<LookAtIK>(); string msg = ""; if (!aim.solver.IsValid(ref msg)) { Debug.Log("[FIT] no aim ik: " + msg); continue; }
          foreach (var y in new[] { -2.2f, 1f, 4f }) { an.Rebind(); an.Update(0); an.Update(c.length * .5f); aim.solver.Initiate(go.transform); look.solver.Initiate(go.transform); var t = new Vector3(0, y, 6);
            for (int i = 0; i < 12; i++) { an.Update(0f); aim.solver.IKPositionWeight = 1; aim.solver.transform = mz; look.solver.IKPosition = aim.solver.IKPosition = t; look.solver.IKPositionWeight = 1; aim.solver.Update(); look.solver.Update(); }
            snap(kv.Key + "+ik" + y.ToString("F0", CultureInfo.InvariantCulture), .5f); } }
      }
    }
    File.WriteAllText(stem + ".frames", string.Join("\n", hdr)); Debug.Log("[FIT] " + body + " frames=" + hdr.Count); UnityEngine.Object.DestroyImmediate(go);
  }
}
