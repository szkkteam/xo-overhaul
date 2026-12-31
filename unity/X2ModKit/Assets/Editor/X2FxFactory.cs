// Builds the strike marks (slice 8): one small per-tile prefab each plus a wrapper that carries the game's SimplePrefabFootprintVisualization,
// because a blast creates ONE entity at its centre and only the footprint knows the tiles. -executeMethod X2FxFactory.Strike
using System; using System.IO; using UnityEditor; using UnityEngine; using Xenonauts.GroundCombat.Scripts;
public static class X2FxFactory {
  const string X = "Assets/Assets/xenonauts/", T = X + "texture/groundcombat/effects/xo_strike/", P = X + "prefab/groundcombat/effects/xo_strike/", M = X + "material/groundcombat/effects/xo_strike/", G = X + "model/groundcombat/effects/xo_strike/";
  public static void Strike() {
    foreach (var d in new[] { P, M, G }) Directory.CreateDirectory(d); AssetDatabase.Refresh();
    foreach (var f in Directory.GetFiles(T, "*.png")) { var i = (TextureImporter)AssetImporter.GetAtPath(f.Replace('\\', '/')); i.alphaIsTransparency = true; i.mipmapEnabled = true; i.wrapMode = TextureWrapMode.Clamp; i.filterMode = FilterMode.Trilinear; i.anisoLevel = 4; i.textureCompression = TextureImporterCompression.Uncompressed; i.SaveAndReimport(); }
    var flat = Quad("xo_strike_tile", new Vector3(-.5f, .035f, -.5f), Vector3.right, Vector3.forward, new Bounds(new Vector3(0, .035f, 0), new Vector3(1, .02f, 1)));
    var col = Quad("xo_strike_column", new Vector3(-.5f, 0, 0), Vector3.right, Vector3.up, new Bounds(new Vector3(0, .75f, 0), new Vector3(1.5f, 1.5f, 1.5f)));   // the shader turns it, the bounds hold every angle
    var zm = Mat("xo_strike_zone", "XO/StrikeFlat", 2990, 0); zm.SetFloat("_Fog", 1);
    Make("xo_strike_zone", (flat, zm)); Bodies("xo_strike_zone", 8f);   // the widest zone has a radius of 6 tiles; every ring lies in a zone
    var rm = Mat("xo_strike_ring", "XO/StrikeFlat", 3000, .18f); rm.SetFloat("_Fog", 1); Make("xo_strike_ring", (flat, rm));
    Make("xo_strike_column", (flat, Mat("xo_strike_frame", "XO/StrikeFlat", 3000, .15f)), (col, Mat("xo_strike_column", "XO/StrikeColumn", 3010, .3f)));
    Bodies("xo_strike_column", 3f);
    Make("xo_strike_lance", (flat, Mat("xo_strike_lance", "XO/StrikeFlat", 3005, .18f)));
    AssetDatabase.SaveAssets(); Debug.Log("[X2FxFactory] done");
  }
  // One projector per zone, straight down, seeing only layer 8 (Corpse: the fallen) and 9 (Combatant). It costs nothing where nobody is.
  static void Bodies(string n, float half) {
    var f = M + "xo_strike_bodies.mat"; var m = AssetDatabase.LoadAssetAtPath<Material>(f); if (!m) { m = new Material(Shader.Find("XO/StrikeBodies")); AssetDatabase.CreateAsset(m, f); } m.renderQueue = 2960; EditorUtility.SetDirty(m);
    var g = PrefabUtility.LoadPrefabContents(P + n + ".prefab"); var c = new GameObject("bodies"); c.transform.SetParent(g.transform, false); c.transform.localPosition = new Vector3(0, 5, 0); c.transform.localRotation = Quaternion.Euler(90, 0, 0);
    var p = c.AddComponent<Projector>(); p.orthographic = true; p.orthographicSize = half; p.aspectRatio = 1; p.nearClipPlane = 4.2f; p.farClipPlane = 5.05f; p.ignoreLayers = ~((1 << 8) | (1 << 9)); p.material = m;
    PrefabUtility.SaveAsPrefabAsset(g, P + n + ".prefab"); PrefabUtility.UnloadPrefabContents(g);
  }
  static Mesh Quad(string n, Vector3 o, Vector3 u, Vector3 v, Bounds b) {
    var f = G + n + ".asset"; var m = AssetDatabase.LoadAssetAtPath<Mesh>(f); bool nw = !m; if (nw) m = new Mesh(); m.Clear(); m.name = n; m.vertices = new[] { o, o + v, o + u + v, o + u }; m.uv = new[] { Vector2.zero, Vector2.up, Vector2.one, Vector2.right }; m.triangles = new[] { 0, 1, 2, 0, 2, 3 }; m.bounds = b;
    if (nw) AssetDatabase.CreateAsset(m, f); EditorUtility.SetDirty(m); return m;
  }
  static Material Mat(string n, string sh, int q, float pulse) {
    var f = M + n + ".mat"; var s = Shader.Find(sh); if (!s) throw new Exception("shader " + sh); var m = AssetDatabase.LoadAssetAtPath<Material>(f); if (!m) { m = new Material(s); AssetDatabase.CreateAsset(m, f); }
    m.shader = s; m.mainTexture = AssetDatabase.LoadAssetAtPath<Texture2D>(T + n + ".png"); if (!m.mainTexture) throw new Exception("texture " + n); m.renderQueue = q; m.enableInstancing = true; m.SetFloat("_Pulse", pulse); m.SetFloat("_Speed", .4f); m.SetFloat("_Run", 1); m.SetFloat("_T", 0); foreach (var k in new[] { "_Low", "_Through", "_Body", "_Fog" }) { int pi = s.FindPropertyIndex(k); if (pi >= 0) m.SetFloat(k, s.GetPropertyDefaultFloatValue(pi)); } EditorUtility.SetDirty(m); return m;
  }
  static void Make(string n, params (Mesh, Material)[] parts) {
    var g = new GameObject(n + "_1x1"); for (int i = 0; i < parts.Length; i++) { var o = i == 0 ? g : new GameObject("part" + i); if (i > 0) o.transform.SetParent(g.transform, false); o.AddComponent<MeshFilter>().sharedMesh = parts[i].Item1; var r = o.AddComponent<MeshRenderer>(); r.sharedMaterial = parts[i].Item2; r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; r.receiveShadows = false; r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off; r.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off; }
    var tile = PrefabUtility.SaveAsPrefabAsset(g, P + n + "_1x1.prefab"); UnityEngine.Object.DestroyImmediate(g);
    var w = new GameObject(n); w.AddComponent<SimplePrefabFootprintVisualization>().prefabGo = tile; PrefabUtility.SaveAsPrefabAsset(w, P + n + ".prefab"); UnityEngine.Object.DestroyImmediate(w); Debug.Log("[X2FxFactory] " + P + n + ".prefab");
  }
}
