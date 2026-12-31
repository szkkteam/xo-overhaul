// Writes the triangles of a built item prefab in prefab-root space (one line per triangle: group/object x y z x y z x y z).
// Env: X2XB bundle file, X2ITEM asset path, X2OUTF text file.
using System; using System.IO; using System.Linq; using System.Text; using System.Globalization; using UnityEngine; using UnityEditor;
public static class DumpItem {
  public static void Run() { try {
    var b = AssetBundle.LoadFromFile(Environment.GetEnvironmentVariable("X2XB")); var g = UnityEngine.Object.Instantiate(b.LoadAsset<GameObject>(Environment.GetEnvironmentVariable("X2ITEM"))); var sb = new StringBuilder();
    foreach (var c in g.GetComponents<MonoBehaviour>()) Debug.Log("[ITEM] script " + (c ? c.GetType().FullName : "MISSING"));
    foreach (var f in g.GetComponentsInChildren<MeshFilter>(true)) { var m = g.transform.worldToLocalMatrix * f.transform.localToWorldMatrix; var v = f.sharedMesh.vertices; var t = f.sharedMesh.triangles; var r = f.GetComponent<Renderer>().sharedMaterial;
      Debug.Log("[ITEM] " + f.transform.parent.name + "/" + f.name + " active=" + f.gameObject.activeInHierarchy + " tris=" + t.Length / 3 + " shader=" + r.shader.name + " kw=" + string.Join(",", r.shaderKeywords));
      for (int i = 0; i < t.Length; i += 3) sb.AppendLine(f.transform.parent.name + "/" + f.name + " " + string.Join(" ", new[] { t[i], t[i + 1], t[i + 2] }.Select(k => { var p = m.MultiplyPoint3x4(v[k]); return string.Format(CultureInfo.InvariantCulture, "{0:R} {1:R} {2:R}", p.x, p.y, p.z); }))); }
    File.WriteAllText(Environment.GetEnvironmentVariable("X2OUTF"), sb.ToString()); Debug.Log("[ITEM] DONE");
  } catch (Exception e) { Debug.Log("[ITEM] EXC " + e); EditorApplication.Exit(1); } }
}
