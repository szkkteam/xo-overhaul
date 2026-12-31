// Dumps vanilla skeletons and AnimationClips straight from the game's AssetBundles (batchmode-callable).
// Why: vanilla clips are Mecanim streamed/dense clips; UnityPy reads their metadata but does not decode curves.
// The Editor (same 2022.3 as the game) loads the player bundles, and AnimationClip.SampleAnimation evaluates them exactly.
// Works for Generic clips and for Humanoid (muscle) clips: Humanoid clips are evaluated through the rig fbx's own Avatar,
// so pick the fbx whose Avatar and hierarchy match the prefab (Psyon: psyon_officer_* = Humanoid; psyon_engineer_* = Generic).
// First used 2026-12-21 for the Harridan preview (Psyon officer rig, art/xo_enemies/harridan/rig/).
//
//   Unity.exe -batchmode -nographics -quit -projectPath unity/X2ModKit -buildTarget StandaloneWindows64 \
//     -executeMethod X2AnimDump.FromArgs \
//     -x2BundleDir "C:/Steam/steamapps/common/Xenonauts2/<...>/StreamingAssets/..."   (dir with generated_model_groundcombat_1 …)
//     -x2Bundles "generated_model_groundcombat_1;generated_prefab_groundcombat"       (load order: dependencies first)
//     -x2Rig assets/assets/xenonauts/model/groundcombat/actor/combatant/psyon/psyon_officer_rifle.fbx   (sampled GameObject)
//     -x2Clips "<fbx asset path>;<fbx asset path>"   every AnimationClip sub-asset of these is sampled
//     [-x2ClipRx "^(idle1|death)$"] [-x2Prefab <prefab asset path>] [-x2Fps 30] -x2Out <file.json>
//
// Output JSON (Unity space, left-handed, metres): bones = rig transform paths (relative to rig root) with parent index;
// rest = rig default local TRS; prefab_rest = the prefab's skeleton default local TRS by bone name (if -x2Prefab);
// clips[] = {name, source, length, fps, loop, frames[f][bone] = [px,py,pz, qx,qy,qz,qw, sx,sy,sz] local}.
// The rig root's own transform is reset before every sample (root motion is ignored: X2 moves units by code).
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

public static class X2AnimDump
{
    static string Arg(string name, string fallback = null)
    {
        var args = Environment.GetCommandLineArgs();
        var i = Array.IndexOf(args, name);
        return i >= 0 && i + 1 < args.Length ? args[i + 1] : fallback;
    }

    static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
    static string N(float f) => Math.Round(f, 6).ToString("R", Inv);

    static void Trs(StringBuilder sb, Transform t)
    {
        var p = t.localPosition; var q = t.localRotation; var s = t.localScale;
        sb.Append('[').Append(N(p.x)).Append(',').Append(N(p.y)).Append(',').Append(N(p.z)).Append(',')
          .Append(N(q.x)).Append(',').Append(N(q.y)).Append(',').Append(N(q.z)).Append(',').Append(N(q.w)).Append(',')
          .Append(N(s.x)).Append(',').Append(N(s.y)).Append(',').Append(N(s.z)).Append(']');
    }

    static string Path(Transform t, Transform root)
    {
        var parts = new List<string>();
        for (var c = t; c != null && c != root; c = c.parent) parts.Add(c.name);
        parts.Reverse();
        return string.Join("/", parts);
    }

    static string Esc(string s) => s.Replace("\\", "\\\\").Replace("\"", "\\\"");

    public static void FromArgs()
    {
        var dir = Arg("-x2BundleDir");
        var bundleNames = Arg("-x2Bundles", "generated_model_groundcombat_1").Split(';');
        var rigPath = Arg("-x2Rig").ToLowerInvariant();
        var clipSources = Arg("-x2Clips", rigPath).ToLowerInvariant().Split(';');
        var clipRx = new Regex(Arg("-x2ClipRx", "."), RegexOptions.IgnoreCase);
        var prefabPath = Arg("-x2Prefab");
        var fps = float.Parse(Arg("-x2Fps", "30"), Inv);
        var outPath = Arg("-x2Out");

        var bundles = new List<AssetBundle>();
        try
        {
            foreach (var b in bundleNames)
            {
                var ab = AssetBundle.LoadFromFile(System.IO.Path.Combine(dir, b));
                if (ab == null) throw new Exception("cannot load bundle " + b);
                bundles.Add(ab);
                Debug.Log("[X2AnimDump] loaded " + b);
            }
            T Load<T>(string p) where T : UnityEngine.Object =>
                bundles.Select(ab => ab.LoadAsset<T>(p)).FirstOrDefault(o => o != null);

            var rigAsset = Load<GameObject>(rigPath) ?? throw new Exception("rig not found: " + rigPath);
            var rig = (GameObject)UnityEngine.Object.Instantiate(rigAsset);
            rig.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
            var bones = rig.GetComponentsInChildren<Transform>(true).Where(t => t != rig.transform).ToList();
            var index = bones.Select((t, i) => (t, i)).ToDictionary(x => x.t, x => x.i);

            var sb = new StringBuilder();
            sb.Append("{\"rig\":\"").Append(Esc(rigPath)).Append("\",\"axes\":\"Unity local TRS, left-handed, metres\",\"bones\":[");
            for (var i = 0; i < bones.Count; i++)
            {
                var par = bones[i].parent != null && index.ContainsKey(bones[i].parent) ? index[bones[i].parent] : -1;
                sb.Append(i > 0 ? "," : "").Append("{\"path\":\"").Append(Esc(Path(bones[i], rig.transform)))
                  .Append("\",\"name\":\"").Append(Esc(bones[i].name)).Append("\",\"parent\":").Append(par).Append('}');
            }
            sb.Append("],\"rest\":[");
            for (var i = 0; i < bones.Count; i++) { if (i > 0) sb.Append(','); Trs(sb, bones[i]); }
            sb.Append(']');

            if (!string.IsNullOrEmpty(prefabPath))
            {
                var pf = Load<GameObject>(prefabPath.ToLowerInvariant());
                if (pf == null) Debug.LogWarning("[X2AnimDump] prefab not found: " + prefabPath);
                else
                {
                    var inst = (GameObject)UnityEngine.Object.Instantiate(pf);
                    sb.Append(",\"prefab\":\"").Append(Esc(prefabPath)).Append("\",\"prefab_rest\":{");
                    var first = true;
                    foreach (var t in inst.GetComponentsInChildren<Transform>(true))
                    {
                        if (!t.name.StartsWith("Bip001") && !t.name.StartsWith("dummy") && t.name != "Skeleton") continue;
                        sb.Append(first ? "" : ",").Append('"').Append(Esc(t.name)).Append("\":");
                        Trs(sb, t); first = false;
                    }
                    sb.Append('}');
                    // skinning bind poses of the prefab meshes (bone name -> bindpose matrix row-major), first renderer wins
                    sb.Append(",\"prefab_bindposes\":{");
                    var seen = new HashSet<string>();
                    foreach (var smr in inst.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                    {
                        var bp = smr.sharedMesh != null ? smr.sharedMesh.bindposes : null;
                        if (bp == null) continue;
                        for (var k = 0; k < smr.bones.Length && k < bp.Length; k++)
                        {
                            if (smr.bones[k] == null || !seen.Add(smr.bones[k].name)) continue;
                            var m = bp[k];
                            sb.Append(seen.Count > 1 ? "," : "").Append('"').Append(Esc(smr.bones[k].name)).Append("\":[");
                            for (var r = 0; r < 4; r++) for (var c = 0; c < 4; c++) sb.Append(r + c > 0 ? "," : "").Append(N(m[r, c]));
                            sb.Append(']');
                        }
                    }
                    sb.Append('}');
                    UnityEngine.Object.DestroyImmediate(inst);
                }
            }

            sb.Append(",\"clips\":[");
            var nclip = 0;
            foreach (var src in clipSources)
            {
                var clips = bundles.SelectMany(ab => ab.LoadAssetWithSubAssets<AnimationClip>(src)).ToList();
                if (clips.Count == 0) Debug.LogWarning("[X2AnimDump] no clips in " + src);
                foreach (var clip in clips)
                {
                    if (!clipRx.IsMatch(clip.name) || clip.name.StartsWith("__preview__")) continue;
                    var frames = Math.Max(1, Mathf.RoundToInt(clip.length * fps) + 1);
                    sb.Append(nclip++ > 0 ? "," : "").Append("{\"name\":\"").Append(Esc(clip.name))
                      .Append("\",\"source\":\"").Append(Esc(src)).Append("\",\"length\":").Append(N(clip.length))
                      .Append(",\"fps\":").Append(N(fps)).Append(",\"clip_fps\":").Append(N(clip.frameRate))
                      .Append(",\"loop\":").Append(clip.isLooping ? "true" : "false")
                      .Append(",\"legacy\":").Append(clip.legacy ? "true" : "false").Append(",\"frames\":[");
                    for (var f = 0; f < frames; f++)
                    {
                        var time = Mathf.Min(f / fps, clip.length);
                        clip.SampleAnimation(rig, time);
                        rig.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
                        sb.Append(f > 0 ? "," : "").Append('[');
                        for (var i = 0; i < bones.Count; i++) { if (i > 0) sb.Append(','); Trs(sb, bones[i]); }
                        sb.Append(']');
                    }
                    sb.Append("]}");
                    Debug.Log($"[X2AnimDump] clip {clip.name} ({src.Split('/').Last()}) len={clip.length:0.###}s frames={frames} loop={clip.isLooping}");
                }
            }
            sb.Append("]}");
            Directory.CreateDirectory(System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(outPath)));
            File.WriteAllText(outPath, sb.ToString());
            Debug.Log($"[X2AnimDump] wrote {outPath}: {bones.Count} bones, {nclip} clips");
            UnityEngine.Object.DestroyImmediate(rig);
        }
        finally
        {
            foreach (var ab in bundles) ab.Unload(true);
        }
    }
}
