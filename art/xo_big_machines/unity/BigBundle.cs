// Makes the two prefabs of the test from the FBX files in art/xo_big_machines/, tries ClipBody on them the way a mission
// would use it, and builds the bundle. Run by build.sh in a throw-away project. Env: BIG_ART, BIG_OUT, BIG_NAME (of the
// bundle), BIG_FOLDER (of the prefabs, as machines.json has it).
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;
using XoOverhaul.BigMachines;

public static class BigBundle
{
    static readonly string Name = Environment.GetEnvironmentVariable("BIG_NAME"), Prefabs = "Assets/Assets/xenonauts/prefab/groundcombat/" + Environment.GetEnvironmentVariable("BIG_FOLDER") + "/";
    const string Models = "Assets/Models/";
    static int bad;
    static void L(string s) => Debug.Log("[BIG] " + s);
    static void Must(bool yes, string text) { if (!yes) bad++; L((yes ? "ok    " : "WRONG ") + text); }

    public static void Run()
    {
        try
        {
            string art = Environment.GetEnvironmentVariable("BIG_ART");
            Directory.CreateDirectory(Prefabs); Directory.CreateDirectory(Models);
            Make(art + "/apc", "mastiff"); Make(art + "/mech", "ursa");
            Try("ursa", 1.25f); Try("ursa", 3.0f); Try("mastiff", 2f);
            string o = Environment.GetEnvironmentVariable("BIG_OUT");
            Directory.CreateDirectory(o); Directory.CreateDirectory("Build");
            var made = BuildPipeline.BuildAssetBundles("Build", new[] { new AssetBundleBuild { assetBundleName = Name, assetNames = new[] { Prefabs + "mastiff.prefab", Prefabs + "ursa.prefab" } } },
                BuildAssetBundleOptions.ChunkBasedCompression | BuildAssetBundleOptions.StrictMode, BuildTarget.StandaloneWindows64);
            Must(made != null, "bundle built");
            foreach (string f in new[] { Name, Name + ".manifest" }) File.Copy("Build/" + f, o + "/" + f, true);
            L("DONE, wrong: " + bad);
            EditorApplication.Exit(bad == 0 ? 0 : 2);
        }
        catch (Exception e) { L("EXC " + e); EditorApplication.Exit(1); }
    }

    static Texture2D Tex(string from, string name, bool linear)
    {
        string to = Models + name + ".png";
        File.Copy(from + name + ".png", to, true);
        AssetDatabase.ImportAsset(to);
        var i = (TextureImporter)AssetImporter.GetAtPath(to);
        i.sRGBTexture = !linear; i.mipmapEnabled = true; i.maxTextureSize = 2048;
        i.SaveAndReimport();
        return AssetDatabase.LoadAssetAtPath<Texture2D>(to);
    }

    static void Make(string from, string name)
    {
        string fbx = Models + name + ".fbx";
        File.Copy(from + "/export/" + name + ".fbx", fbx, true);
        AssetDatabase.ImportAsset(fbx);
        var i = (ModelImporter)AssetImporter.GetAtPath(fbx);
        i.animationType = ModelImporterAnimationType.Generic; i.importAnimation = true; i.materialImportMode = ModelImporterMaterialImportMode.None;
        i.animationCompression = ModelImporterAnimationCompression.Off;
        i.SaveAndReimport();
        string t = from + "/textures/";
        var mat = new Material(Shader.Find("Standard"));
        mat.mainTexture = Tex(t, name + "_basecolor", false);
        mat.EnableKeyword("_METALLICGLOSSMAP"); mat.SetTexture("_MetallicGlossMap", Tex(t, name + "_metallic", true)); mat.SetFloat("_GlossMapScale", .8f);
        mat.SetTexture("_OcclusionMap", Tex(t, name + "_ao", true)); mat.SetFloat("_OcclusionStrength", .6f);
        mat.EnableKeyword("_EMISSION"); mat.SetTexture("_EmissionMap", Tex(t, name + "_emissive", false)); mat.SetColor("_EmissionColor", Color.white);
        mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
        AssetDatabase.CreateAsset(mat, Models + name + ".mat");
        var box = AnimatorController.CreateAnimatorControllerAtPath(Models + name + ".controller");
        var clips = AssetDatabase.LoadAllAssetsAtPath(fbx).OfType<AnimationClip>().Where(c => !c.name.StartsWith("__")).ToList();
        foreach (var c in clips) box.AddMotion(c);
        L(name + " clips: " + string.Join(", ", clips.Select(c => c.name + " " + c.length.ToString("0.00"))));
        var go = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(fbx));
        foreach (var r in go.GetComponentsInChildren<Renderer>()) r.sharedMaterials = Enumerable.Repeat(mat, r.sharedMaterials.Length).ToArray();
        var a = go.GetComponent<Animator>();
        if (a == null) a = go.AddComponent<Animator>();
        a.runtimeAnimatorController = box; a.applyRootMotion = false; a.cullingMode = AnimatorCullingMode.AlwaysAnimate;
        PrefabUtility.SaveAsPrefabAsset(go, Prefabs + name + ".prefab");
        UnityEngine.Object.DestroyImmediate(go);
        AssetDatabase.SaveAssets();
    }

    // The plans are written by build.sh from machines.json, one "key=value" per line.
    static ClipPlan Plan(string name, out Dictionary<string, string> all)
    {
        all = File.ReadAllLines("plan_" + name + ".txt").Where(l => l.Contains('=')).ToDictionary(l => l.Substring(0, l.IndexOf('=')), l => l.Substring(l.IndexOf('=') + 1));
        var p = new ClipPlan();
        float F(string s) => float.Parse(s, System.Globalization.CultureInfo.InvariantCulture);
        foreach (var kv in all)
        {
            if (kv.Key.StartsWith("clip.")) p.Clips[kv.Key.Substring(5)] = kv.Value;
            if (kv.Key.StartsWith("door.")) { var v = kv.Value.Split(','); p.Doors[kv.Key.Substring(5)] = new ClipPlan.Door { Clip = v[0], Parts = v.Skip(1).ToArray() }; }
            if (kv.Key.StartsWith("shot.")) { var v = kv.Value.Split(','); p.Shots[kv.Key.Substring(5)] = new ClipPlan.Shot { Clip = v[0], From = F(v[1]), To = F(v[2]), Aim = F(v[3]), AimTo = F(v[4]), Burst = v[5] == "1" }; }
        }
        p.Stride = F(all["stride"]); p.WalkFrom = F(all["walkFrom"]); p.TurnDegrees = F(all["turnDegrees"]); p.TurnEase = all["turnEase"] == "1"; p.TurnLead = F(all["turnLead"]);
        p.Feet = all["feet"].Split(',').Where(x => x != "").ToArray();
        return p;
    }

    // A door opens on its own layer: nothing else on the body moves for it, whatever clip runs below.
    static void Doors(string name, Dictionary<string, string> all, ClipPlan plan, ClipBody body, Transform unit, Transform[] parts, Action<float> walk, Action<float> stand)
    {
        Transform Part(string n) => parts.First(x => x.name == n);
        float F(string k) => float.Parse(all[k], System.Globalization.CultureInfo.InvariantCulture);
        float Off(Transform t, Quaternion r, Vector3 p) => Mathf.Max(Quaternion.Angle(t.localRotation, r), (t.localPosition - p).magnitude * 100);
        foreach (var d in plan.Doors)
        {
            var mine = d.Value.Parts.Select(Part).ToArray();
            var others = parts.Where(t => !mine.Contains(t) && t.name != unit.name && !mine.Any(m => t.IsChildOf(m))).ToArray();
            var shutR = mine.Select(t => t.localRotation).ToArray(); var shutP = mine.Select(t => t.localPosition).ToArray();
            body.Door(d.Key, true); stand(2);
            var open = mine.Select((t, i) => Off(t, shutR[i], shutP[i])).ToArray();
            Must(body.DoorOpen(d.Key) == 1 && open.All(x => x > 20), $"{d.Key} open while he stands: " + string.Join(", ", mine.Select((t, i) => $"{t.name} {open[i]:0} degrees or cm")));
            walk(3);
            Must(body.Playing == "walk" && mine.Select((t, i) => Off(t, shutR[i], shutP[i])).Zip(open, (a, b) => Mathf.Abs(a - b)).All(x => x < 2), $"{d.Key} stays open while he drives, plays {body.Playing}");
            float before = body.Phase; var wheel = parts.First(x => x.name == "wheel_FL").localRotation; walk(0.5f);
            Must(Quaternion.Angle(wheel, parts.First(x => x.name == "wheel_FL").localRotation) > 5, "the wheels still turn with it open");
            stand(0.3f); body.Fire("main"); stand(0.1f); Must(body.Playing == "fire_main", "and he can fire: " + body.Playing); stand(2);
            body.Door(d.Key, false, 5); stand(0.4f);
            Must(body.DoorOpen(d.Key) == 0 && mine.Select((t, i) => Off(t, shutR[i], shutP[i])).All(x => x < 1), $"{d.Key} shut within 0.4 s in a hurry");
        }
        // the clips themselves must not lower the gun or turn it towards the hatch
        var turret = Part(all["torso"]); var mount = Part(all["pitch"].Split(',')[0]); float low = -90, side = 0; var hull = turret.parent;
        stand(1); Quaternion t0 = turret.localRotation; Vector3 gunRest = mount.InverseTransformDirection(unit.forward), upRest = hull.InverseTransformDirection(unit.up);
        void Look() { low = Mathf.Max(low, -Mathf.Asin(Mathf.Clamp(Vector3.Dot(mount.TransformDirection(gunRest), hull.TransformDirection(upRest)), -1, 1)) * Mathf.Rad2Deg); side = Mathf.Max(side, Quaternion.Angle(turret.localRotation, t0)); }
        foreach (string gun in plan.Shots.Keys) { body.Fire(gun); for (int n = 0; n < 60; n++) { stand(1 / 60f); Look(); } stand(2); }
        for (int n = 0; n < 60; n++) { walk(0.05f); Look(); }
        stand(1);
        Must(low < 0.3f && side < 3, $"the clips themselves lower the gun by at most {low:0.0} and turn the turret by {side:0.0} degrees");
        var r = new TurretRules { Down = F("pitchDown"), DownRear = F("pitchDownRear"), RearFrom = F("rearFrom"), HatchFrom = F("hatchFrom") };
        Must(Mathf.Approximately(r.Lowest(0), 3) && Mathf.Approximately(r.Lowest(90), 1) && Mathf.Approximately(r.Lowest(-150), 1) && Mathf.Approximately(r.Lowest(270), 1), $"gun may go down {r.Lowest(0)} in front, {r.Lowest(-85):0.0} at 85, {r.Lowest(180)} behind");
        int wrong = 0;
        for (int from = -138; from <= 138; from += 3) for (int to = -180; to < 180; to += 5) for (float step = 1; step < 90; step *= 3)
        {
            float yaw = from; for (int n = 0; n < 400; n++) { yaw = r.Step(yaw, to, step, false); if (r.Behind(yaw)) { wrong++; break; } }
            if (!r.PassesBehind(from, to) && Mathf.Abs(Mathf.DeltaAngle(yaw, to)) > 0.1f) wrong++;
            for (int n = 0; n < 400; n++) yaw = r.Step(yaw, to, step, true);
            if (Mathf.Abs(Mathf.DeltaAngle(yaw, to)) > 0.1f) wrong++;
        }
        Must(wrong == 0, "the gun never enters the place of the open hatch and gets everywhere once it is shut, wrong: " + wrong);
    }

    static void Try(string name, float speed)
    {
        L($"--- {name} at {speed} tiles per second");
        var plan = Plan(name, out var all);
        var unit = new GameObject("unit").transform;
        unit.SetPositionAndRotation(new Vector3(5, 0, 3), Quaternion.Euler(0, 90, 0));
        var go = UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(Prefabs + name + ".prefab"), unit, false);
        var a = go.GetComponent<Animator>();
        var bounds = new Bounds(unit.position, Vector3.zero); foreach (var r in go.GetComponentsInChildren<Renderer>()) bounds.Encapsulate(r.bounds);
        L("size " + bounds.size.ToString("F2") + " foot of the model at y " + bounds.min.y.ToString("F2"));
        var parts = go.GetComponentsInChildren<Transform>(true);
        foreach (string k in new[] { "torso", "pitch", "main", "mg", "feet" })
            foreach (string n in all[k].Split(',').Where(x => x != "")) { var t = parts.FirstOrDefault(x => x.name == n); Must(t != null, $"{k} = {n} " + (t == null ? "" : "at " + unit.InverseTransformPoint(t.position).ToString("F2") + " looks " + unit.InverseTransformDirection(t.forward).ToString("F1"))); }
        L("wheels: " + (all["wheels"] == "" ? "none" : string.Join(" ", parts.Where(x => x.name.StartsWith(all["wheels"])).Select(x => x.name))));
        var body = new ClipBody(a, a.runtimeAnimatorController.animationClips, plan, unit);
        Must(body.Missing.Count == 0, "missing: " + string.Join(", ", body.Missing));
        const float dt = 1 / 60f;
        Vector3 Foot(int n) => plan.Feet.Length > n ? unit.InverseTransformPoint(parts.First(x => x.name == plan.Feet[n]).position) : Vector3.zero;
        void Stand(float s) { for (float t = 0; t < s; t += dt) body.Step(dt, 0, 0); }
        void Walk(float units) { for (float d = 0; d < units - 0.0001f; d += speed * dt) { float by = Mathf.Min(speed * dt, units - d); unit.position += unit.forward * by; body.Step(dt, by, 0); } }
        float worst = 0;
        void Turn(float degrees)
        {
            var was = new Vector3[2]; var low = new float[2]; for (int n = 0; n < 2; n++) low[n] = Foot(n).y;
            float rate = degrees > 0 ? 50 : -50, slid = 0, seen = 0;
            for (float d = 0; d < Mathf.Abs(degrees) - 0.001f; d += Mathf.Abs(rate) * dt)
            {
                float by = Mathf.Sign(degrees) * Mathf.Min(Mathf.Abs(rate) * dt, Mathf.Abs(degrees) - d);
                unit.Rotate(0, by, 0); body.Step(dt, 0, by); seen += dt;
                for (int n = 0; n < plan.Feet.Length; n++)
                {
                    var at = unit.TransformPoint(Foot(n)); bool down = Foot(n).y < low[n] + 0.02f;
                    if (down && was[n] != Vector3.zero && seen > 0.3f) slid += new Vector2(at.x - was[n].x, at.z - was[n].z).magnitude;
                    was[n] = down ? at : Vector3.zero;
                }
            }
            worst = slid; L($"turn {degrees}: played {body.Playing}, feet on the ground moved {slid:0.00} units");
        }
        Stand(1); Must(body.Playing == "idle", "stands: " + body.Playing + " feet " + Foot(0).ToString("F2") + Foot(1).ToString("F2"));
        body.ResetWatch(); Walk(6);
        Must(body.Playing == "walk", "walks: " + body.Playing);
        if (plan.Feet.Length > 0) Must(body.Ground > 3 && body.Slid / body.Ground < 0.1f, $"feet slid {body.Slid:0.000} on {body.Ground:0.00} units");
        Stand(1); Must(body.Playing == "idle", "stands again: " + body.Playing);
        Turn(90); Must(body.Playing.StartsWith("turn"), "turns right"); Stand(1); Turn(-90); if (plan.Feet.Length > 0) Must(worst < 0.6f, "turns left without sliding much"); Stand(1);
        foreach (string gun in plan.Shots.Keys)
        {
            body.Aim(gun); Stand(0.7f); bool braced = body.Playing == "fire_" + gun;
            for (int s = 0; s < 5; s++) { body.Fire(gun); Stand(0.12f); }
            Must(body.Playing == "fire_" + gun, gun + " fires: " + body.Playing + (braced ? ", braced before" : ", not braced")); Stand(2.5f); Must(body.Playing == "idle", gun + " done: " + body.Playing);
        }
        if (plan.Doors.Count > 0) Doors(name, all, plan, body, unit, parts, Walk, Stand);
        if (body.Has("stomp")) { body.Stomp(); Walk(1); Must(body.Playing == "walk", "no stomp while he walks"); Stand(0.4f); Must(body.Playing == "stomp", "stomps when he stands: " + body.Playing); Stand(3.5f); Must(body.Playing == "idle", "stomp done"); }
        var trunk = parts.First(x => x.name == (name == "ursa" ? "hips" : "hull")); Vector3 stood = unit.InverseTransformPoint(trunk.position); Quaternion level = trunk.rotation;
        body.Die(false); Stand(plan.Clips.Count > 0 ? 5 : 0); Must(body.Playing == "death" && body.AtEnd, "dead: " + body.Playing + " at its end " + body.AtEnd);
        L($"the hull went from {stood.ToString("F2")} to {unit.InverseTransformPoint(trunk.position).ToString("F2")} and tilted {Quaternion.Angle(level, trunk.rotation):0} degrees");
        body.Dispose();
        UnityEngine.Object.DestroyImmediate(unit.gameObject);
    }
}
