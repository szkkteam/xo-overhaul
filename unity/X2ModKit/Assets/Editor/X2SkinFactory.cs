// Builds a "skin prefab" for a new body on a VANILLA skeleton (tier D+, batchmode-callable). First run 2026-12-21:
// Harridan on the Psyon officer skeleton (art/xo_enemies/harridan).
//
// Why: the vanilla combatant prefab (game scripts, FinalIK, Animator, Avatar) cannot be rebuilt in our project, so the
// test route keeps the live vanilla actor and only swaps its SkinnedMeshRenderers at runtime (code mod). This tool
// makes the meshes for that: it loads the vanilla prefab from the game bundles, copies its Skeleton hierarchy
// (names + default local TRS = the bind pose [V]) into a new prefab, and rebinds every skinned mesh of an imported
// FBX onto that copy BY BONE NAME, recomputing bind poses = bone.worldToLocal (mesh in prefab-root space). So the FBX
// armature's own bone orientations do not matter, only vertex positions, weights and bone names.
// Optional -x2Scale s divides the geometry by s (model authored on the skeleton x s; the actor root is scaled x s
// at runtime instead, so the body keeps its authored size).
//
//   Unity.exe -batchmode -nographics -quit -projectPath unity/X2ModKit -buildTarget StandaloneWindows64 \
//     -executeMethod X2SkinFactory.FromArgs -x2BundleDir "<game>/Xenonauts2_Data/StreamingAssets/..../windows" \
//     -x2Bundles "generated_model_groundcombat_1;generated_prefab_groundcombat" \
//     -x2Vanilla assets/assets/xenonauts/prefab/groundcombat/actor/combatant/psyon/default/psyon_armour_heavy_purple^default^default.prefab \
//     -x2Model Assets/Assets/xenonauts/model/groundcombat/actor/combatant/psyon/xo_harridan_skin.fbx \
//     -x2Tex Assets/Assets/xenonauts/texture/groundcombat/actor/combatant/psyon/xo_harridan   (stem: _color/_ao.png)
//     -x2Prefab Assets/Assets/xenonauts/prefab/groundcombat/actor/combatant/psyon/xo_harridan_skin.prefab \
//     [-x2Scale 1.30] [-x2Report <json>] -logFile unity/X2ModKit/Logs/skin_<mod>.log
//
// Log lines "[X2SkinFactory]": vanilla bind-pose check, per-mesh bone mapping (missing bones are an ERROR),
// bounds (feet at y 0, +Z forward), per-bone weight-centroid distance to its joint and L/R side check.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

public static class X2SkinFactory
{
    static string Arg(string name, string fallback = null)
    {
        var args = Environment.GetCommandLineArgs();
        var i = Array.IndexOf(args, name);
        return i >= 0 && i + 1 < args.Length ? args[i + 1] : fallback;
    }

    static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
    static string V(Vector3 v) => string.Format(Inv, "({0:0.###},{1:0.###},{2:0.###})", v.x, v.y, v.z);
    static void Log(string s) => Debug.Log("[X2SkinFactory] " + s);

    static Transform CopyTree(Transform src, Transform parent)
    {
        var go = new GameObject(src.name) { layer = src.gameObject.layer };
        var t = go.transform;
        t.SetParent(parent, false);
        t.localPosition = src.localPosition; t.localRotation = src.localRotation; t.localScale = src.localScale;
        foreach (Transform c in src) CopyTree(c, t);
        return t;
    }

    static Texture2D Tex(string path, bool linear)
    {
        if (!File.Exists(path)) return null;
        AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
        if (AssetImporter.GetAtPath(path) is TextureImporter ti)
        {
            ti.sRGBTexture = !linear; ti.mipmapEnabled = true; ti.maxTextureSize = 2048;
            ti.textureCompression = TextureImporterCompression.Compressed;
            ti.SaveAndReimport();
        }
        return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
    }

    static void EnsureFolder(string path)
    {
        var parts = path.Split('/');
        for (var i = 1; i < parts.Length; i++)
        {
            var p = string.Join("/", parts.Take(i + 1));
            if (!AssetDatabase.IsValidFolder(p)) AssetDatabase.CreateFolder(string.Join("/", parts.Take(i)), parts[i]);
        }
    }

    public static void FromArgs()
    {
        var dir = Arg("-x2BundleDir");
        var bundleNames = Arg("-x2Bundles", "generated_model_groundcombat_1;generated_prefab_groundcombat").Split(';');
        var vanillaPath = Arg("-x2Vanilla").ToLowerInvariant();
        var modelPath = Arg("-x2Model");
        var texStem = Arg("-x2Tex");
        var prefabPath = Arg("-x2Prefab");
        var scale = float.Parse(Arg("-x2Scale", "1"), Inv);
        var reportPath = Arg("-x2Report");
        var errors = 0;
        var report = new StringBuilder("{");

        // ---- importer: skinned, no avatar, no animation, no materials
        var mi = (ModelImporter)AssetImporter.GetAtPath(modelPath) ?? throw new Exception("not a model: " + modelPath);
        mi.animationType = ModelImporterAnimationType.Generic;
        mi.avatarSetup = ModelImporterAvatarSetup.NoAvatar;
        mi.importAnimation = false;
        mi.materialImportMode = ModelImporterMaterialImportMode.None;
        mi.importBlendShapes = false;
        mi.importNormals = ModelImporterNormals.Import;
        mi.importTangents = ModelImporterTangents.CalculateMikk;
        mi.skinWeights = ModelImporterSkinWeights.Standard;
        mi.isReadable = true;
        mi.SaveAndReimport();

        var bundles = new List<AssetBundle>();
        GameObject vanilla = null, model = null, root = null;
        try
        {
            foreach (var b in bundleNames)
            {
                var ab = AssetBundle.LoadFromFile(Path.Combine(dir, b)) ?? throw new Exception("cannot load bundle " + b);
                bundles.Add(ab);
            }
            var vpf = bundles.Select(ab => ab.LoadAsset<GameObject>(vanillaPath)).FirstOrDefault(o => o != null)
                      ?? throw new Exception("vanilla prefab not found: " + vanillaPath);
            vanilla = (GameObject)UnityEngine.Object.Instantiate(vpf);
            vanilla.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
            var vSkel = vanilla.transform.Find("Skeleton") ?? throw new Exception("vanilla prefab has no Skeleton child");

            // ---- proof that the prefab default pose is the bind pose (vanilla bindpose == bone.worldToLocal * smr.localToWorld)
            var vNames = vSkel.GetComponentsInChildren<Transform>(true).Select(t => t.name).ToList();
            float worstBind = 0; var vanillaSkinBones = new HashSet<string>();
            foreach (var smr in vanilla.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                if (smr.sharedMesh == null) continue;
                var bp = smr.sharedMesh.bindposes;
                for (var k = 0; k < smr.bones.Length && k < bp.Length; k++)
                {
                    if (smr.bones[k] == null) continue;
                    vanillaSkinBones.Add(smr.bones[k].name);
                    var m = smr.bones[k].worldToLocalMatrix * smr.transform.localToWorldMatrix;
                    for (var e = 0; e < 16; e++) worstBind = Math.Max(worstBind, Math.Abs(m[e] - bp[k][e]));
                }
            }
            Log($"vanilla {vanillaPath}: {vNames.Count} skeleton transforms, {vanillaSkinBones.Count} skinning bones, " +
                $"max |bindpose - (bone.worldToLocal*smr.localToWorld)| = {worstBind:0.######} (≈0 → default pose is the bind pose)");

            // ---- new prefab root with a copy of the vanilla skeleton
            root = new GameObject(Path.GetFileNameWithoutExtension(prefabPath)) { layer = vanilla.layer };
            var skel = CopyTree(vSkel, root.transform);
            var byName = new Dictionary<string, Transform>();
            foreach (var t in skel.GetComponentsInChildren<Transform>(true)) if (!byName.ContainsKey(t.name)) byName[t.name] = t;

            // ---- material (the Psyon uses Standard (Specular setup))
            var matPath = prefabPath.Replace("/prefab/", "/material/").Replace(".prefab", ".mat");
            EnsureFolder(Path.GetDirectoryName(matPath).Replace('\\', '/'));
            var mat = new Material(Shader.Find("Standard (Specular setup)"));
            var col = Tex(texStem + "_color.png", false); var ao = Tex(texStem + "_ao.png", true);
            if (col == null) { Debug.LogError("[X2SkinFactory] missing " + texStem + "_color.png"); errors++; }
            mat.SetTexture("_MainTex", col);
            if (ao != null) { mat.SetTexture("_OcclusionMap", ao); mat.SetFloat("_OcclusionStrength", 1f); }
            mat.SetColor("_SpecColor", new Color(0.16f, 0.16f, 0.16f));
            mat.SetFloat("_Glossiness", 0.35f);
            AssetDatabase.CreateAsset(mat, matPath);

            // ---- rebind every skinned mesh of the model
            var meshDir = Path.GetDirectoryName(modelPath).Replace('\\', '/') + "/" + Path.GetFileNameWithoutExtension(prefabPath) + "_meshes";
            EnsureFolder(meshDir);
            var mpf = AssetDatabase.LoadAssetAtPath<GameObject>(modelPath);
            model = (GameObject)UnityEngine.Object.Instantiate(mpf);
            model.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
            model.transform.localScale = Vector3.one;
            var S = Matrix4x4.Scale(Vector3.one / scale);
            var usedBones = new HashSet<string>(); var missing = new HashSet<string>(); var unweightedExtra = new HashSet<string>();
            var centroid = new Dictionary<string, Vector3>(); var cw = new Dictionary<string, float>();
            var all = new Bounds(); var first = true; var totalTris = 0;
            report.Append("\"meshes\":[");
            var smrs = model.GetComponentsInChildren<SkinnedMeshRenderer>(true).OrderBy(s => s.name).ToList();
            foreach (var src in smrs)
            {
                var sm = src.sharedMesh;
                var M = S * src.transform.localToWorldMatrix;
                var mirror = M.determinant < 0;
                var N = M.inverse.transpose;
                var mesh = new Mesh { name = "xo_" + src.name };
                var verts = sm.vertices.Select(v => M.MultiplyPoint3x4(v)).ToArray();
                mesh.vertices = verts;
                mesh.normals = sm.normals.Select(n => N.MultiplyVector(n).normalized).ToArray();
                if (sm.tangents.Length == verts.Length)
                    mesh.tangents = sm.tangents.Select(t => { var d = M.MultiplyVector(new Vector3(t.x, t.y, t.z)).normalized; return new Vector4(d.x, d.y, d.z, mirror ? -t.w : t.w); }).ToArray();
                mesh.uv = sm.uv;
                mesh.subMeshCount = sm.subMeshCount;
                for (var s = 0; s < sm.subMeshCount; s++)
                {
                    var tri = sm.GetTriangles(s);
                    if (mirror) for (var i = 0; i < tri.Length; i += 3) { var x = tri[i + 1]; tri[i + 1] = tri[i + 2]; tri[i + 2] = x; }
                    mesh.SetTriangles(tri, s);
                    totalTris += tri.Length / 3;
                }
                // bones by name onto the vanilla copy
                var bw = sm.boneWeights;
                var weighted = new HashSet<int>();
                foreach (var w in bw)
                {
                    if (w.weight0 > 0) weighted.Add(w.boneIndex0); if (w.weight1 > 0) weighted.Add(w.boneIndex1);
                    if (w.weight2 > 0) weighted.Add(w.boneIndex2); if (w.weight3 > 0) weighted.Add(w.boneIndex3);
                }
                var bones = new Transform[src.bones.Length];
                for (var k = 0; k < src.bones.Length; k++)
                {
                    var n = src.bones[k] != null ? src.bones[k].name : "<null>";
                    if (byName.TryGetValue(n, out var t)) bones[k] = t;
                    else
                    {
                        // FBX bones with no weight in this mesh (e.g. dummy_rifle of the preview prop) are harmless
                        if (weighted.Contains(k)) missing.Add(n); else unweightedExtra.Add(n);
                        bones[k] = byName["Bip001 Pelvis"];
                    }
                }
                mesh.boneWeights = bw;
                mesh.bindposes = bones.Select(b => b.worldToLocalMatrix).ToArray();   // mesh space = prefab root space
                mesh.RecalculateBounds();
                for (var i = 0; i < bw.Length; i++)
                {
                    void Acc(int bi, float w)
                    {
                        if (w <= 0) return;
                        var n = bones[bi].name; usedBones.Add(n);
                        if (w < 0.5f) return;
                        centroid[n] = (centroid.TryGetValue(n, out var c) ? c : Vector3.zero) + verts[i];
                        cw[n] = (cw.TryGetValue(n, out var q) ? q : 0) + 1;
                    }
                    Acc(bw[i].boneIndex0, bw[i].weight0); Acc(bw[i].boneIndex1, bw[i].weight1);
                    Acc(bw[i].boneIndex2, bw[i].weight2); Acc(bw[i].boneIndex3, bw[i].weight3);
                }
                if (first) { all = mesh.bounds; first = false; } else all.Encapsulate(mesh.bounds);
                AssetDatabase.CreateAsset(mesh, meshDir + "/" + mesh.name + ".asset");

                var go = new GameObject("XO_" + src.name) { layer = root.layer };
                go.transform.SetParent(root.transform, false);
                var smr = go.AddComponent<SkinnedMeshRenderer>();
                smr.sharedMesh = mesh; smr.bones = bones; smr.rootBone = byName["Bip001 Pelvis"];
                smr.sharedMaterial = mat; smr.updateWhenOffscreen = true;
                smr.quality = SkinQuality.Bone4;
                Log($"mesh {src.name}: {verts.Length} verts, {sm.triangles.Length / 3} tris, {src.bones.Length} bones, mirror={mirror}, bounds {V(mesh.bounds.min)}..{V(mesh.bounds.max)}");
                report.Append(smrs.IndexOf(src) > 0 ? "," : "").Append("{\"name\":\"").Append(src.name).Append("\",\"bones\":[")
                      .Append(string.Join(",", src.bones.Select(b => "\"" + (b != null ? b.name : "<null>") + "\""))).Append("]}");
            }
            report.Append("]");
            Log($"total {smrs.Count} meshes, {totalTris} tris; bounds {V(all.min)}..{V(all.max)} size {V(all.size)} " +
                $"(x{scale} at runtime → height {all.max.y * scale:0.###} m)");

            // ---- name check (1:1 against the vanilla skeleton) and joint check
            Log($"bones used by weights: {usedBones.Count}; all found in vanilla skeleton: {missing.Count == 0}" +
                (unweightedExtra.Count > 0 ? "; unweighted FBX-only bones (ignored, bound to Pelvis): " + string.Join(", ", unweightedExtra) : ""));
            if (missing.Count > 0) { Debug.LogError("[X2SkinFactory] MISSING bones (not in vanilla skeleton): " + string.Join(", ", missing)); errors++; }
            var notVanillaSkin = usedBones.Where(n => !vanillaSkinBones.Contains(n)).ToList();
            Log("bones we weight that vanilla meshes do not: " + (notVanillaSkin.Count == 0 ? "none" : string.Join(", ", notVanillaSkin)));
            float worstJoint = 0; var sideErr = new List<string>();
            foreach (var n in centroid.Keys.OrderBy(x => x))
            {
                var c = centroid[n] / cw[n]; var j = byName[n].position; var d = Vector3.Distance(c, j);
                worstJoint = Math.Max(worstJoint, d);
                var side = n.Contains(" L ") ? 1 : n.Contains(" R ") ? -1 : 0;   // Psyon L side = +X in prefab space [V dump: L Clavicle z+ → world +x]
                if (side != 0 && Math.Sign(c.x) != Math.Sign(j.x)) sideErr.Add(n);
            }
            Log($"weight centroids: max distance to own joint {worstJoint:0.###} m over {centroid.Count} bones; L/R side mismatches: " + (sideErr.Count == 0 ? "none" : string.Join(", ", sideErr)));
            if (sideErr.Count > 0) { Debug.LogError("[X2SkinFactory] mirrored skin: " + string.Join(", ", sideErr)); errors++; }
            report.Append(",\"vanilla_prefab\":\"").Append(vanillaPath).Append("\",\"vanilla_skeleton\":[")
                  .Append(string.Join(",", vNames.Select(n => "\"" + n + "\""))).Append("],\"missing\":[")
                  .Append(string.Join(",", missing.Select(n => "\"" + n + "\""))).Append("],\"used_bones\":[")
                  .Append(string.Join(",", usedBones.OrderBy(x => x).Select(n => "\"" + n + "\""))).Append("]")
                  .Append(string.Format(Inv, ",\"bind_check\":{0},\"scale\":{1},\"height_m\":{2},\"max_centroid_joint_m\":{3},\"tris\":{4}}}",
                          worstBind, scale, all.max.y * scale, worstJoint, totalTris));

            EnsureFolder(Path.GetDirectoryName(prefabPath).Replace('\\', '/'));
            PrefabUtility.SaveAsPrefabAsset(root, prefabPath);
            AssetDatabase.SaveAssets();
            Log("saved " + prefabPath + (errors > 0 ? $" WITH {errors} ERROR(S)" : " OK"));
            if (!string.IsNullOrEmpty(reportPath)) File.WriteAllText(reportPath, report.ToString());
        }
        finally
        {
            if (vanilla) UnityEngine.Object.DestroyImmediate(vanilla);
            if (model) UnityEngine.Object.DestroyImmediate(model);
            if (root) UnityEngine.Object.DestroyImmediate(root);
            foreach (var ab in bundles) ab.Unload(true);
        }
        if (errors > 0 && Application.isBatchMode) EditorApplication.Exit(1);
    }
}
