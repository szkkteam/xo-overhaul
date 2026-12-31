// Creates game-ready prefabs from imported models (batchmode-callable). First real run 2026-12-21 (Division Rifle,
// Division Rifle MK-1). Structure copied from the vanilla dump (python tools/art/unity_extract.py prefab
// "human_ballistic_rifle.prefab$"), see docs/art-pipeline.md "Measured vanilla".
//
// Weapon (default kind) — replicates human_ballistic_rifle / human_laser_rifle:
//   <prefab name>            WeaponDataBehaviour(muzzle, leftHandHandler) + GroundItemDataBehaviour (game-script stubs,
//                            Assets/GameStubs/), layer 0. The game parents this root to the soldier's palm with
//                            localPosition 0 / localScale 1 (AActorDataBehaviour.HoldWeapon) → root origin = grip.
//     model                  localScale 0.66 (vanilla: every human rifle)
//       <fbx mesh objects>   MeshFilter + MeshRenderer, material = Standard (_MainTex/_OcclusionMap/_BumpMap/_MetallicGlossMap)
//       muzzle               from the FBX empty "muzzle", localRotation = (0,0,180) like vanilla
//       left_handler         from the FBX empty "left_handler"
//   Vanilla also has a 2nd material "draw_increment_stencil" (shader xenonauts/DrawHidden/IncStencil — see-through-wall
//   silhouette). That shader lives only in the game bundles; we skip it ([?] effect: no silhouette behind walls).
//
//   Unity.exe -batchmode -nographics -quit -projectPath unity/X2ModKit -executeMethod X2PrefabFactory.FromArgs \
//     -x2Model Assets/Assets/xenonauts/model/groundcombat/item/weapon/human/<family>/<name>.fbx \
//     -x2Prefab Assets/Assets/xenonauts/prefab/groundcombat/item/weapon/human_<name>.prefab \
//     [-x2Tex Assets/Assets/xenonauts/texture/groundcombat/item/weapon/human/<family>/human_<name>]  (stem: _basecolor/_ao/_normal/_metallic/_emissive.png)
//     [-x2Kind weapon|item] [-x2Layer 0] [-x2ModelScale 0.66] [-x2Glossiness 0.3] [-x2Emission 1.5]
// The log prints mesh bounds and socket positions in prefab-root space: check muzzle at +Z, up = +Y, length ≈ 0.66 × model length.
using System;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Xenonauts.GroundCombat.Scripts;

public static class X2PrefabFactory
{
    static string Arg(string name, string fallback = null)
    {
        var args = Environment.GetCommandLineArgs();
        var i = Array.IndexOf(args, name);
        return i >= 0 && i + 1 < args.Length ? args[i + 1] : fallback;
    }

    static float F(string name, string fallback) => float.Parse(Arg(name, fallback), CultureInfo.InvariantCulture);

    public static void FromArgs() =>
        MakePrefab(Arg("-x2Model"), Arg("-x2Prefab"), Arg("-x2Tex"), Arg("-x2Kind", "weapon"),
                   int.Parse(Arg("-x2Layer", "0")), F("-x2ModelScale", "0.66"), F("-x2Glossiness", "0.3"));

    // Many weapons in one Unity run: -x2Jobs <text file>, one "model|prefab|texture stem" per line (# = comment).
    // Several prefabs may share one model (texture variants).
    public static void FromJobs()
    {
        foreach (var line in File.ReadAllLines(Arg("-x2Jobs")).Select(l => l.Trim()).Where(l => l.Length > 0 && !l.StartsWith("#")))
        {
            var j = line.Split('|');
            MakePrefab(j[0], j[1], j[2], "weapon", 0, F("-x2ModelScale", "0.66"), F("-x2Glossiness", "0.3"));
        }
    }

    static Texture2D Tex(string stem, string suffix, bool normal = false, bool linear = false)
    {
        if (string.IsNullOrEmpty(stem)) return null;
        var p = stem + suffix + ".png";
        if (!File.Exists(p)) return null;
        AssetDatabase.ImportAsset(p, ImportAssetOptions.ForceSynchronousImport);
        if (AssetImporter.GetAtPath(p) is TextureImporter ti)
        {
            var dirty = false;
            if (normal && ti.textureType != TextureImporterType.NormalMap) { ti.textureType = TextureImporterType.NormalMap; dirty = true; }
            if (linear && ti.sRGBTexture) { ti.sRGBTexture = false; dirty = true; }
            if (ti.mipmapEnabled != true) { ti.mipmapEnabled = true; dirty = true; }
            if (dirty) ti.SaveAndReimport();
        }
        return AssetDatabase.LoadAssetAtPath<Texture2D>(p);
    }

    static Material MakeMaterial(string prefabPath, string texStem, float gloss)
    {
        // Standard (metallic workflow) like the newer vanilla weapons (laser/plasma); vanilla metallic maps are R=0, smoothness in A
        var mat = new Material(Shader.Find("Standard"));
        mat.SetFloat("_Metallic", 0f);
        mat.SetFloat("_Glossiness", gloss);
        var albedo = Tex(texStem, "_basecolor"); if (albedo) mat.SetTexture("_MainTex", albedo);
        var ao = Tex(texStem, "_ao", linear: true); if (ao) mat.SetTexture("_OcclusionMap", ao);
        var nrm = Tex(texStem, "_normal", normal: true);
        if (nrm) { mat.SetTexture("_BumpMap", nrm); mat.EnableKeyword("_NORMALMAP"); }
        var mg = Tex(texStem, "_metallic", linear: true);
        if (mg) { mat.SetTexture("_MetallicGlossMap", mg); mat.EnableKeyword("_METALLICGLOSSMAP"); }
        var em = Tex(texStem, "_emissive");
        if (em)
        {
            mat.SetTexture("_EmissionMap", em); mat.SetColor("_EmissionColor", Color.white * F("-x2Emission", "1.5"));
            mat.EnableKeyword("_EMISSION"); mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
        }
        if (!albedo) Debug.LogWarning($"[X2PrefabFactory] no albedo at {texStem}_basecolor.png");
        var matPath = Path.ChangeExtension(prefabPath.Replace("/prefab/", "/material/"), ".mat");
        Directory.CreateDirectory(Path.GetDirectoryName(matPath));
        AssetDatabase.DeleteAsset(matPath);
        AssetDatabase.CreateAsset(mat, matPath);
        return mat;
    }

    static void ConfigureModelImporter(string modelPath)
    {
        AssetDatabase.ImportAsset(modelPath, ImportAssetOptions.ForceSynchronousImport);
        if (!(AssetImporter.GetAtPath(modelPath) is ModelImporter mi)) throw new Exception($"{modelPath} is not a model");
        mi.globalScale = 1f;
        mi.useFileScale = true;              // Blender FBX (FBX_SCALE_ALL, apply_unit_scale) → 1 unit = 1 m
        mi.bakeAxisConversion = false;
        mi.materialImportMode = ModelImporterMaterialImportMode.None; // our own material is assigned below
        mi.importAnimation = false;
        mi.animationType = ModelImporterAnimationType.None;
        mi.importBlendShapes = false;
        mi.importCameras = false;
        mi.importLights = false;
        mi.importVisibility = false;
        mi.importNormals = ModelImporterNormals.Import;   // keep the weighted/custom normals from Blender
        mi.importTangents = ModelImporterTangents.CalculateMikk;
        mi.isReadable = false;
        mi.meshCompression = ModelImporterMeshCompression.Off;
        mi.SaveAndReimport();
    }

    static string V(Vector3 v) => string.Format(CultureInfo.InvariantCulture, "({0:0.###},{1:0.###},{2:0.###})", v.x, v.y, v.z);

    public static void MakePrefab(string modelPath, string prefabPath, string texStem, string kind, int layer, float modelScale, float gloss = 0.3f)
    {
        ConfigureModelImporter(modelPath);
        var model = AssetDatabase.LoadAssetAtPath<GameObject>(modelPath) ?? throw new Exception($"no model at {modelPath}");
        var mat = MakeMaterial(prefabPath, texStem, gloss);

        var root = new GameObject(Path.GetFileNameWithoutExtension(prefabPath));
        var modelGo = new GameObject("model");
        modelGo.transform.SetParent(root.transform, false);
        modelGo.transform.localScale = Vector3.one * modelScale;

        var inst = (GameObject)UnityEngine.Object.Instantiate(model);
        inst.transform.position = Vector3.zero; inst.transform.rotation = Quaternion.identity; inst.transform.localScale = Vector3.one;
        foreach (var r in inst.GetComponentsInChildren<Renderer>(true)) r.sharedMaterials = new[] { mat };
        // flatten: FBX root's children go directly under "model" (vanilla: model/<mesh>, model/muzzle, model/left_handler)
        var kids = Enumerable.Range(0, inst.transform.childCount).Select(i => inst.transform.GetChild(i)).ToList();
        foreach (var k in kids) k.SetParent(modelGo.transform, false);
        UnityEngine.Object.DestroyImmediate(inst);

        Transform Find(string n) => modelGo.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == n);
        var muzzle = Find("muzzle");
        var left = Find("left_handler");
        if (muzzle) { muzzle.SetParent(modelGo.transform, true); muzzle.localRotation = Quaternion.Euler(0, 0, 180); muzzle.localScale = Vector3.one; }
        if (left) { left.SetParent(modelGo.transform, true); left.localRotation = Quaternion.identity; left.localScale = Vector3.one; }

        if (kind == "weapon")
        {
            if (!muzzle || !left) Debug.LogWarning("[X2PrefabFactory] FBX lacks muzzle/left_handler empties (proc_weapon.py sockets)");
            var w = root.AddComponent<WeaponDataBehaviour>();
            w.muzzle = muzzle;
            w.leftHandHandler = left ? left.gameObject : null;
        }
        root.AddComponent<GroundItemDataBehaviour>();
        foreach (var t in root.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = layer;

        // report geometry in prefab-root space (what the soldier's palm sees)
        var report = new System.Text.StringBuilder();
        var all = new Bounds(); var first = true; var tris = 0;
        foreach (var mf in root.GetComponentsInChildren<MeshFilter>(true))
        {
            var m = mf.sharedMesh; if (!m) continue;
            tris += m.triangles.Length / 3;
            var b = m.bounds; var tr = mf.transform;
            foreach (var c in new[] { b.min, b.max, new Vector3(b.min.x, b.min.y, b.max.z), new Vector3(b.max.x, b.max.y, b.min.z) })
            {
                var p = root.transform.InverseTransformPoint(tr.TransformPoint(c));
                if (first) { all = new Bounds(p, Vector3.zero); first = false; } else all.Encapsulate(p);
            }
            report.Append($"\n  mesh {mf.name}: localPos={V(tr.localPosition)} localRot={V(tr.localEulerAngles)} localScale={V(tr.localScale)} meshBounds={V(b.min)}..{V(b.max)}");
        }
        if (muzzle) report.Append($"\n  muzzle(root space)={V(root.transform.InverseTransformPoint(muzzle.position))} forward={V(root.transform.InverseTransformDirection(muzzle.forward))}");
        if (left) report.Append($"\n  left_handler(root space)={V(root.transform.InverseTransformPoint(left.position))}");

        bool hasMuzzle = muzzle, hasLeft = left;
        Directory.CreateDirectory(Path.GetDirectoryName(prefabPath));
        PrefabUtility.SaveAsPrefabAsset(root, prefabPath);
        UnityEngine.Object.DestroyImmediate(root);
        AssetDatabase.SaveAssets();
        Debug.Log($"[X2PrefabFactory] {prefabPath} kind={kind} muzzle={hasMuzzle} left_handler={hasLeft} tris={tris} " +
                  $"bounds(root space)={V(all.min)}..{V(all.max)} size={V(all.size)}{report}");
    }
}
