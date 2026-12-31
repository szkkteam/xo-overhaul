// Static check for a skin bundle built by X2SkinFactory (batchmode). Does what the runtime swap does, but in the Editor:
// loads the game bundles + the MOD bundle, instantiates the vanilla prefab (root scaled by -x2Scale), rebinds every
// SkinnedMeshRenderer of the skin prefab onto the vanilla instance's bones BY NAME, then samples vanilla clips on the
// vanilla instance and bakes both meshes: min/max Y (floor) and the helmet-to-Head drift per pose.
//
//   Unity.exe -batchmode -nographics -quit -projectPath unity/X2ModKit -buildTarget StandaloneWindows64 \
//     -executeMethod X2SkinCheck.FromArgs -x2BundleDir <game bundle dir> \
//     -x2Bundles "generated_model_groundcombat_1;generated_prefab_groundcombat" -x2ModBundle mods/<mod>/assetbundle/windows/<mod>_assets \
//     -x2Vanilla <vanilla prefab path> -x2Skin <skin prefab path> -x2Clips "<fbx>;<fbx>" [-x2ClipRx "^(idle1|aim|death)$"] [-x2Scale 1.3] \
//     -logFile unity/X2ModKit/Logs/skincheck_<mod>.log
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

public static class X2SkinCheck
{
    static string Arg(string name, string fallback = null)
    {
        var args = Environment.GetCommandLineArgs();
        var i = Array.IndexOf(args, name);
        return i >= 0 && i + 1 < args.Length ? args[i + 1] : fallback;
    }

    static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
    static void Log(string s) => Debug.Log("[X2SkinCheck] " + s);

    static (float min, float max, Vector3 c) Bake(IEnumerable<SkinnedMeshRenderer> smrs, string centroidOf = null)
    {
        float mn = float.MaxValue, mx = float.MinValue; var c = Vector3.zero; var n = 0;
        foreach (var smr in smrs)
        {
            // explicit linear blend skinning, = GPU: world = sum w_i * (bone_i.localToWorld * bindpose_i) * v
            var mesh = smr.sharedMesh; if (mesh == null || !mesh.isReadable) continue; var bp = mesh.bindposes; var bw = mesh.boneWeights; var vs = mesh.vertices;
            var K = smr.bones.Select((t, i) => t.localToWorldMatrix * bp[i]).ToArray();
            for (var i = 0; i < vs.Length; i++)
            {
                var b = bw[i];
                var w = K[b.boneIndex0].MultiplyPoint3x4(vs[i]) * b.weight0 + K[b.boneIndex1].MultiplyPoint3x4(vs[i]) * b.weight1
                      + K[b.boneIndex2].MultiplyPoint3x4(vs[i]) * b.weight2 + K[b.boneIndex3].MultiplyPoint3x4(vs[i]) * b.weight3;
                mn = Math.Min(mn, w.y); mx = Math.Max(mx, w.y);
                if (centroidOf != null && smr.name.Contains(centroidOf)) { c += w; n++; }
            }
        }
        return (mn, mx, n > 0 ? c / n : Vector3.zero);
    }

    public static void FromArgs()
    {
        var dir = Arg("-x2BundleDir");
        var names = Arg("-x2Bundles", "generated_model_groundcombat_1;generated_prefab_groundcombat").Split(';');
        var modBundle = Arg("-x2ModBundle");
        var vanillaPath = Arg("-x2Vanilla").ToLowerInvariant();
        var skinPath = Arg("-x2Skin").ToLowerInvariant();
        var clipSrc = Arg("-x2Clips", "").ToLowerInvariant().Split(new[] { ';' }, StringSplitOptions.RemoveEmptyEntries);
        var clipRx = new Regex(Arg("-x2ClipRx", "^(idle1|aim|shoot|runLtoR|hitreact|death)$"), RegexOptions.IgnoreCase);
        var scale = float.Parse(Arg("-x2Scale", "1"), Inv);
        var bundles = new List<AssetBundle>();
        var errors = 0;
        try
        {
            foreach (var b in names) bundles.Add(AssetBundle.LoadFromFile(Path.Combine(dir, b)) ?? throw new Exception("cannot load " + b));
            var mod = AssetBundle.LoadFromFile(modBundle) ?? throw new Exception("cannot load mod bundle " + modBundle);
            bundles.Add(mod);
            Log("mod bundle loaded: " + modBundle + " assets: " + string.Join(", ", mod.GetAllAssetNames()));
            T Load<T>(string p) where T : UnityEngine.Object => bundles.Select(ab => ab.LoadAsset<T>(p)).FirstOrDefault(o => o != null);

            var vanilla = (GameObject)UnityEngine.Object.Instantiate(Load<GameObject>(vanillaPath) ?? throw new Exception("no " + vanillaPath));
            var skinPf = mod.LoadAsset<GameObject>(skinPath) ?? throw new Exception("skin prefab not in mod bundle: " + skinPath);
            var skin = (GameObject)UnityEngine.Object.Instantiate(skinPf);
            vanilla.transform.localScale = Vector3.one * scale;
            var vanillaSmrs = vanilla.GetComponentsInChildren<SkinnedMeshRenderer>(true).Where(s => s.gameObject.activeInHierarchy).ToList();
            var bones = new Dictionary<string, Transform>();
            foreach (var t in vanilla.transform.Find("Skeleton").GetComponentsInChildren<Transform>(true)) if (!bones.ContainsKey(t.name)) bones[t.name] = t;

            int mapped = 0, missing = 0; var missingNames = new HashSet<string>();
            var ours = new List<SkinnedMeshRenderer>();
            foreach (var smr in skin.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                var nb = new Transform[smr.bones.Length];
                for (var k = 0; k < nb.Length; k++)
                {
                    var n = smr.bones[k] != null ? smr.bones[k].name : "";
                    if (bones.TryGetValue(n, out var t)) { nb[k] = t; mapped++; } else { missing++; missingNames.Add(n); nb[k] = bones["Bip001 Pelvis"]; }
                }
                smr.transform.SetParent(vanilla.transform, false);
                smr.bones = nb; smr.rootBone = bones["Bip001 Pelvis"];
                ours.Add(smr);
            }
            Log($"rebind: {ours.Count} SMRs, {mapped} bone slots mapped by name, {missing} unmapped" + (missing > 0 ? " (" + string.Join(", ", missingNames) + ")" : ""));
            var shader = ours.Select(s => s.sharedMaterial ? s.sharedMaterial.shader.name : "<none>").Distinct();
            Log("our shader(s): " + string.Join(", ", shader) + "; vanilla: " + string.Join(", ", vanillaSmrs.Select(s => s.sharedMaterial ? s.sharedMaterial.shader.name : "<none>").Distinct()));

            var head = bones["Bip001 Head"];
            void Report(string label)
            {
                var o = Bake(ours, "Helmet"); var v = Bake(vanillaSmrs);
                var hl = head.InverseTransformPoint(o.c);
                Log(string.Format(Inv, "{0,-22} ours y {1:0.000}..{2:0.000}  vanilla y {3:0.000}..{4:0.000}  helmet centroid in Head space {5:0.000},{6:0.000},{7:0.000}",
                    label, o.min, o.max, v.min, v.max, hl.x, hl.y, hl.z));
            }
            Report("bind pose");
            foreach (var src in clipSrc)
            {
                var clips = bundles.SelectMany(ab => ab.LoadAssetWithSubAssets<AnimationClip>(src)).Where(c => clipRx.IsMatch(c.name)).ToList();
                foreach (var clip in clips)
                    foreach (var f in new[] { 0f, 0.5f, 1f })
                    {
                        vanilla.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
                        clip.SampleAnimation(vanilla, clip.length * f);
                        vanilla.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
                        Report($"{clip.name}@{f:0.0}");
                    }
            }
            if (missing > 0) errors++;
        }
        finally { foreach (var ab in bundles) ab.Unload(true); }
        Log(errors == 0 ? "OK" : "FAILED");
        if (errors > 0 && Application.isBatchMode) EditorApplication.Exit(1);
    }
}
