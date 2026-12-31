// Colour and import check of the exported troop carrier: the FBX imported by Unity, Standard material with our maps, beside a
// vanilla soldier and the M.A.R.S. Env: X2B game bundles (only read), MASTIFF = art/xo_big_machines/apc.
using System; using System.Collections.Generic; using System.IO; using System.Linq; using System.Text.RegularExpressions;
using UnityEditor; using UnityEngine;
public static class MastiffCheck {
  static readonly List<AssetBundle> bs = new List<AssetBundle>();
  const string R = "assets/assets/xenonauts/prefab/groundcombat/";
  static void L(string s) { Debug.Log("[CHECK] " + s); }
  static GameObject Load(string p) { foreach (var b in bs) if (b.Contains(R + p + ".prefab")) return b.LoadAsset<GameObject>(R + p + ".prefab"); throw new Exception("not found " + p); }
  public static void Run() { try { Go(); } catch (Exception e) { L("EXC " + e); EditorApplication.Exit(1); } }
  static Texture2D Tex(string f, bool linear) { var t = new Texture2D(2, 2, TextureFormat.RGBA32, true, linear); t.LoadImage(File.ReadAllBytes(f)); return t; }
  static void Go() {
    var U = Environment.GetEnvironmentVariable("MASTIFF"); var outdir = U + "/tmp/shots"; Directory.CreateDirectory(outdir);
    foreach (var f in Directory.GetFiles(Environment.GetEnvironmentVariable("X2B")).Where(f => !f.EndsWith(".manifest"))) {
      var n = Path.GetFileName(f);
      if (n.StartsWith("generated_") && Regex.IsMatch(n, "prefab_ground|model_ground|material_|shader|animat|texture_ground|texture_common")) { var b = AssetBundle.LoadFromFile(f); if (b) bs.Add(b); }
    }
    Directory.CreateDirectory("Assets/Mastiff"); File.Copy(U + "/export/mastiff.fbx", "Assets/Mastiff/mastiff.fbx", true); AssetDatabase.Refresh();
    var imp = (ModelImporter)AssetImporter.GetAtPath("Assets/Mastiff/mastiff.fbx"); imp.animationType = ModelImporterAnimationType.Generic; imp.importAnimation = true; imp.animationCompression = ModelImporterAnimationCompression.Off; imp.SaveAndReimport();
    var clips = AssetDatabase.LoadAllAssetsAtPath("Assets/Mastiff/mastiff.fbx").OfType<AnimationClip>().Where(c => !c.name.StartsWith("__")).ToList();
    foreach (var c in clips) L("CLIP " + c.name + " " + c.length.ToString("F2") + "s");
    var mat = new Material(Shader.Find("Standard"));
    mat.mainTexture = Tex(U + "/textures/mastiff_basecolor.png", false);
    mat.EnableKeyword("_METALLICGLOSSMAP"); mat.SetTexture("_MetallicGlossMap", Tex(U + "/textures/mastiff_metallic.png", true)); mat.SetFloat("_GlossMapScale", .8f);
    mat.SetTexture("_OcclusionMap", Tex(U + "/textures/mastiff_ao.png", true)); mat.SetFloat("_OcclusionStrength", .6f);
    mat.EnableKeyword("_EMISSION"); mat.SetTexture("_EmissionMap", Tex(U + "/textures/mastiff_emissive.png", false)); mat.SetColor("_EmissionColor", Color.white);
    var go = UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Mastiff/mastiff.fbx"));
    foreach (var r in go.GetComponentsInChildren<Renderer>()) r.sharedMaterial = mat;
    var an = go.GetComponent<Animator>(); if (an) an.enabled = false;
    var bounds = new Bounds(Vector3.zero, Vector3.zero); foreach (var r in go.GetComponentsInChildren<Renderer>()) bounds.Encapsulate(r.bounds);
    L("BOUNDS min " + bounds.min.ToString("F2") + " max " + bounds.max.ToString("F2") + " renderers " + go.GetComponentsInChildren<Renderer>().Length);
    foreach (var t in go.GetComponentsInChildren<Transform>()) if (t.name.StartsWith("muzzle")) L("MUZZLE " + t.name + " " + t.position.ToString("F2"));
    var man = Soldier(); man.transform.position = new Vector3(2f, 0, 1f); man.transform.rotation = Quaternion.Euler(0, 150, 0);
    var mars = UnityEngine.Object.Instantiate(Load("actor/combatant/mechanical/xenonaut/mars_steel^default^default")); mars.transform.position = new Vector3(-2f, 0, 1f); mars.transform.rotation = Quaternion.Euler(0, 0, 0);
    RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight = new Color(.55f, .55f, .6f);
    var lg = new GameObject("l").AddComponent<Light>(); lg.type = LightType.Directional; lg.intensity = 1.3f; lg.shadows = LightShadows.Soft;
    var l2 = new GameObject("l2").AddComponent<Light>(); l2.type = LightType.Directional; l2.intensity = .5f;
    var floor = GameObject.CreatePrimitive(PrimitiveType.Plane); floor.transform.localScale = Vector3.one * 4; var fm = new Material(Shader.Find("Standard")); fm.color = new Color(.22f, .22f, .21f); fm.SetFloat("_Glossiness", 0); floor.GetComponent<Renderer>().sharedMaterial = fm;
    var lm = new Material(Shader.Find("Standard")); lm.color = new Color(.14f, .14f, .14f); lm.SetFloat("_Glossiness", 0);
    for (int i = -10; i <= 10; i++) foreach (var ax in new[] { 0, 1 }) { var q = GameObject.CreatePrimitive(PrimitiveType.Cube); q.transform.position = ax == 0 ? new Vector3(i + .5f, 0, 0) : new Vector3(0, 0, i + .5f); q.transform.localScale = ax == 0 ? new Vector3(.015f, .004f, 21) : new Vector3(21, .004f, .015f); q.GetComponent<Renderer>().sharedMaterial = lm; }
    Action<string, float, float, float, bool> Shot = (name, yaw, pitch, dist, night) => {
      lg.intensity = night ? .28f : 1.3f; l2.intensity = night ? .1f : .5f; RenderSettings.ambientLight = night ? new Color(.10f, .12f, .18f) : new Color(.55f, .55f, .6f);
      lg.transform.rotation = Quaternion.Euler(40, yaw + 30, 0); l2.transform.rotation = Quaternion.Euler(20, yaw - 60, 0);
      var cg = new GameObject("cam"); var cam = cg.AddComponent<Camera>(); cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = night ? new Color(.05f, .06f, .08f) : new Color(.32f, .34f, .38f); cam.fieldOfView = 22; cam.nearClipPlane = .1f;
      var c = new Vector3(0, .6f, 0); var d = Quaternion.Euler(pitch, yaw, 0) * Vector3.forward; cam.transform.position = c - d * dist; cam.transform.LookAt(c);
      var rt = new RenderTexture(900, 640, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB); rt.antiAliasing = 4; cam.targetTexture = rt; cam.Render(); RenderTexture.active = rt;
      var t = new Texture2D(900, 640, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, 900, 640), 0, 0); t.Apply(); File.WriteAllBytes(outdir + "/" + name + ".png", t.EncodeToPNG());
      RenderTexture.active = null; cam.targetTexture = null; UnityEngine.Object.DestroyImmediate(cg); };
    Func<string, Transform> B = n => go.GetComponentsInChildren<Transform>().First(t => t.name == n);
    Action<string, float> Pose = (clip, time) => { var c = clips.First(x => x.name.EndsWith("|" + clip) || x.name == clip); c.SampleAnimation(go, time); };
    var sk = go.GetComponentInChildren<SkinnedMeshRenderer>(); sk.forceMatrixRecalculationPerRender = true; sk.updateWhenOffscreen = true; /* edit mode: otherwise every shot shows the first pose */ L("MESH " + sk.sharedMesh.vertexCount + " vertices " + sk.sharedMesh.triangles.Length / 3 + " triangles, bones " + sk.bones.Length + ", weights per vertex max " + sk.sharedMesh.boneWeights.Max(w => (w.weight1 > .001f ? 2 : 1)));
    Pose("idle", 0); foreach (var n in new[] { "ramp", "rear_hatch", "side_door", "turret", "mount", "gun", "mg", "wheel_FL", "steer_FL" }) L("BONE " + n + " pos " + B(n).position.ToString("F3") + " forward " + B(n).forward.ToString("F2") + " up " + B(n).up.ToString("F2") + " scale " + B(n).lossyScale.ToString("F2"));
    foreach (var n in new[] { "muzzle_main", "muzzle_mg", "seat_1", "seat_2", "seat_driver", "exit_rear_1", "exit_side" }) L("SOCKET " + n + " parent " + B(n).parent.name + " pos " + B(n).position.ToString("F3") + " forward " + B(n).forward.ToString("F2"));
    Shot("m_front", 142, 18, 12, false); Shot("m_back", 322, 24, 12, false); Shot("m_game", 145, 48, 15, false); Shot("m_night", 145, 48, 15, true); Shot("m_side", 90, 8, 12, false);
    Pose("turret_sweep", 35 / 30f); L("SWEEP muzzle " + B("muzzle_main").position.ToString("F2")); Shot("m_sweep", 145, 40, 14, false); Pose("main_gun", 5 / 30f); L("SHOT gun " + B("gun").position.ToString("F3")); Shot("m_shot", 60, 20, 12, false);
    Pose("ramp_open", 40 / 30f); L("RAMP up " + B("ramp").up.ToString("F2") + " hatch up " + B("rear_hatch").up.ToString("F2")); Shot("m_ramp", 332, 26, 12, false); Shot("m_ramp_night", 332, 26, 12, true); Pose("door_open", 24 / 30f); L("DOOR " + B("side_door").position.ToString("F3")); Shot("m_door", 100, 24, 12, false); Pose("destroyed", 2f); Shot("m_wreck", 142, 30, 12, false);
    L("DONE");
  }
  static GameObject Soldier() {
    var go = UnityEngine.Object.Instantiate(Load("actor/combatant/human/xenonaut/guardian^default^male"));
    var eth = go.transform.Find("Ethnicities"); if (eth) foreach (Transform c in eth) if (!c.GetComponent<Renderer>()) c.gameObject.SetActive(c.name == "default");
    var an = go.GetComponent<Animator>(); an.cullingMode = AnimatorCullingMode.AlwaysAnimate; an.applyRootMotion = false; an.Rebind(); an.Update(1f);
    return go;
  }
}
