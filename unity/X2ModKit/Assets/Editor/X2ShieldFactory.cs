// Off-hand shield prefab with the structure and grip of vanilla human_shield_combat (dumped 2026-12-22) plus an optional
// damaged look. The game parents the root to the holder's LEFT palm with localPosition 0 / scale 1.
//   <name>             WeaponDataBehaviour(muzzle, left_hand) + GroundItemDataBehaviour + DestructibilityDataBehaviour
//     left_hand, muzzle   (0.03,0.015,0)
//     model               rot 90° about X
//       shield_body       vanilla offset and tilt; the model is authored in this space (Blender -Y = front, Z = up, X mirrored)
//         undamaged       FBX objects shield_undamaged + grip
//         damaged         FBX objects shield_damaged + grip (inactive until the first hit point is lost)
//   Unity.exe -batchmode -nographics -quit -projectPath unity/X2ModKit -executeMethod X2ShieldFactory.FromArgs \
//     -x2Model <fbx> -x2Prefab <prefab> -x2Tex <stem> [-x2TexDamaged <stem>] [-x2Emission 1.5] -logFile …
//   Texture stems: _basecolor, _emission, _metallic (A = smoothness), _ao, _normal (.png, all but basecolor optional).
using System; using System.Collections.Generic; using System.Globalization; using System.IO; using System.Linq;
using Common.Scripts; using UnityEditor; using UnityEngine; using Xenonauts.GroundCombat.Scripts;

public static class X2ShieldFactory
{
    static string Arg(string n, string d = null) { var a = Environment.GetCommandLineArgs(); var i = Array.IndexOf(a, n); return i >= 0 && i + 1 < a.Length ? a[i + 1] : d; }

    static Texture2D Tex(string stem, string suffix, bool normal, bool linear)
    {
        var p = stem + suffix + ".png"; if (!File.Exists(p)) return null;
        AssetDatabase.ImportAsset(p, ImportAssetOptions.ForceSynchronousImport); var ti = (TextureImporter)AssetImporter.GetAtPath(p);
        ti.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default; if (!normal) ti.sRGBTexture = !linear; ti.mipmapEnabled = true; ti.maxTextureSize = 1024; ti.SaveAndReimport();
        return AssetDatabase.LoadAssetAtPath<Texture2D>(p);
    }

    static Material Mat(string path, string stem, float emission)
    {
        var m = new Material(Shader.Find("Standard")); m.SetFloat("_Metallic", 0f); m.SetFloat("_Glossiness", .4f);
        var t = Tex(stem, "_basecolor", false, false) ?? throw new Exception($"no {stem}_basecolor.png"); m.SetTexture("_MainTex", t);
        if (t = Tex(stem, "_ao", false, true)) m.SetTexture("_OcclusionMap", t);
        if (t = Tex(stem, "_normal", true, false)) { m.SetTexture("_BumpMap", t); m.EnableKeyword("_NORMALMAP"); }
        if (t = Tex(stem, "_metallic", false, true)) { m.SetTexture("_MetallicGlossMap", t); m.EnableKeyword("_METALLICGLOSSMAP"); }
        if (t = Tex(stem, "_emission", false, false)) { m.SetTexture("_EmissionMap", t); m.SetColor("_EmissionColor", Color.white * emission); m.EnableKeyword("_EMISSION"); m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None; }
        Directory.CreateDirectory(Path.GetDirectoryName(path)); AssetDatabase.DeleteAsset(path); AssetDatabase.CreateAsset(m, path); return m;
    }

    public static void FromArgs()
    {
        string model = Arg("-x2Model"), prefab = Arg("-x2Prefab"), tex = Arg("-x2Tex"), texD = Arg("-x2TexDamaged"); float em = float.Parse(Arg("-x2Emission", "1.5"), CultureInfo.InvariantCulture);
        AssetDatabase.ImportAsset(model, ImportAssetOptions.ForceSynchronousImport); var mi = (ModelImporter)AssetImporter.GetAtPath(model);
        mi.globalScale = 1f; mi.useFileScale = true; mi.bakeAxisConversion = false; mi.materialImportMode = ModelImporterMaterialImportMode.None; mi.importAnimation = false; mi.animationType = ModelImporterAnimationType.None;
        mi.importBlendShapes = mi.importCameras = mi.importLights = mi.importVisibility = false; mi.importNormals = ModelImporterNormals.Import; mi.importTangents = ModelImporterTangents.CalculateMikk; mi.isReadable = true; mi.SaveAndReimport();
        var src = AssetDatabase.LoadAssetAtPath<GameObject>(model); var mp = Path.ChangeExtension(prefab.Replace("/prefab/", "/material/"), null);
        var mat = Mat(mp + ".mat", tex, em); var matD = texD == null ? null : Mat(mp + "_damaged.mat", texD, em);

        var root = new GameObject(Path.GetFileNameWithoutExtension(prefab));
        Transform T(string n, Transform p, Vector3 pos, Quaternion rot) { var t = new GameObject(n).transform; t.SetParent(p, false); t.localPosition = pos; t.localRotation = rot; return t; }
        var left = T("left_hand", root.transform, new Vector3(.03f, .015f, 0), Quaternion.identity); var muzzle = T("muzzle", root.transform, new Vector3(.03f, .015f, 0), Quaternion.identity);
        var body = T("shield_body", T("model", root.transform, Vector3.zero, new Quaternion(.7071068f, 0, 0, .7071068f)), new Vector3(-.127f, .03f, .022f), new Quaternion(-.0132f, -.0802f, -.0251f, .996f).normalized);
        GameObject Group(string n, Material m, string shield)
        {
            var g = T(n, body, Vector3.zero, Quaternion.identity).gameObject;
            foreach (var f in src.GetComponentsInChildren<MeshFilter>(true).Where(f => f.name.StartsWith(shield) || f.name.StartsWith("grip")))
            {
                var o = T(f.name, g.transform, f.transform.position, f.transform.rotation).gameObject; o.transform.localScale = f.transform.lossyScale;
                o.AddComponent<MeshFilter>().sharedMesh = f.sharedMesh; o.AddComponent<MeshRenderer>().sharedMaterial = f.name.StartsWith("grip") ? mat : m;
            }
            if (g.transform.childCount < 1) throw new Exception("no mesh for " + n); return g;
        }
        var und = Group("undamaged", mat, "shield_undamaged"); var w = root.AddComponent<WeaponDataBehaviour>(); w.muzzle = muzzle; w.leftHandHandler = left.gameObject;
        var gi = root.AddComponent<GroundItemDataBehaviour>(); gi.groundPositionRotation = new Vector3(1.664f, 0, 8.9f); gi.groundPositionOffset = new Vector3(0, .09f, 0); gi.objectMaxDistanceFromTileCenter = 25;
        if (matD)
        {
            var dmg = Group("damaged", matD, "shield_damaged"); dmg.SetActive(false); var d = root.AddComponent<DestructibilityDataBehaviour>();
            d.Undamaged.Enable.Add(new WeightedGameObjectEntry { Target = und }); d.Damaged.Enable.Add(new WeightedGameObjectEntry { Target = dmg }); d.Destroyed.Enable.Add(new WeightedGameObjectEntry { Target = dmg });
        }
        foreach (var f in root.GetComponentsInChildren<MeshFilter>(true)) { var b = f.sharedMesh.bounds; Debug.Log($"[X2ShieldFactory] {f.transform.parent.name}/{f.name} tris={f.sharedMesh.triangles.Length / 3} shield space {b.min:F3}..{b.max:F3} rot={f.transform.localEulerAngles} scale={f.transform.localScale}"); }
        Directory.CreateDirectory(Path.GetDirectoryName(prefab)); PrefabUtility.SaveAsPrefabAsset(root, prefab); UnityEngine.Object.DestroyImmediate(root); AssetDatabase.SaveAssets(); Debug.Log("[X2ShieldFactory] saved " + prefab);
    }
}
