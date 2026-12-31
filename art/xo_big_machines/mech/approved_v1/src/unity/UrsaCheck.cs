// Colour and import check of the exported walker: the FBX imported by Unity, Standard material with our maps, beside a
// vanilla soldier and the M.A.R.S. Env: X2B game bundles (only read), URSA = art/xo_big_machines/mech.
using System; using System.Collections.Generic; using System.IO; using System.Linq; using System.Text.RegularExpressions;
using UnityEditor; using UnityEngine;
public static class UrsaCheck {
  static readonly List<AssetBundle> bs = new List<AssetBundle>();
  const string R = "assets/assets/xenonauts/prefab/groundcombat/";
  static void L(string s) { Debug.Log("[CHECK] " + s); }
  static GameObject Load(string p) { foreach (var b in bs) if (b.Contains(R + p + ".prefab")) return b.LoadAsset<GameObject>(R + p + ".prefab"); throw new Exception("not found " + p); }
  public static void Run() { try { Go(); } catch (Exception e) { L("EXC " + e); EditorApplication.Exit(1); } }
  static Texture2D Tex(string f, bool linear) { var t = new Texture2D(2, 2, TextureFormat.RGBA32, true, linear); t.LoadImage(File.ReadAllBytes(f)); return t; }
  static void Go() {
    var U = Environment.GetEnvironmentVariable("URSA"); var outdir = U + "/tmp/shots"; Directory.CreateDirectory(outdir);
    foreach (var f in Directory.GetFiles(Environment.GetEnvironmentVariable("X2B")).Where(f => !f.EndsWith(".manifest"))) {
      var n = Path.GetFileName(f);
      if (n.StartsWith("generated_") && Regex.IsMatch(n, "prefab_ground|model_ground|material_|shader|animat|texture_ground|texture_common")) { var b = AssetBundle.LoadFromFile(f); if (b) bs.Add(b); }
    }
    Directory.CreateDirectory("Assets/Ursa"); File.Copy(U + "/export/ursa.fbx", "Assets/Ursa/ursa.fbx", true); AssetDatabase.Refresh();
    var imp = (ModelImporter)AssetImporter.GetAtPath("Assets/Ursa/ursa.fbx"); imp.animationType = ModelImporterAnimationType.Generic; imp.importAnimation = true; imp.animationCompression = ModelImporterAnimationCompression.Off; imp.SaveAndReimport();
    var clips = AssetDatabase.LoadAllAssetsAtPath("Assets/Ursa/ursa.fbx").OfType<AnimationClip>().Where(c => !c.name.StartsWith("__")).ToList();
    foreach (var c in clips) L("CLIP " + c.name + " " + c.length.ToString("F2") + "s");
    var mat = new Material(Shader.Find("Standard"));
    mat.mainTexture = Tex(U + "/textures/ursa_basecolor.png", false);
    mat.EnableKeyword("_METALLICGLOSSMAP"); mat.SetTexture("_MetallicGlossMap", Tex(U + "/textures/ursa_metallic.png", true)); mat.SetFloat("_GlossMapScale", .8f);
    mat.SetTexture("_OcclusionMap", Tex(U + "/textures/ursa_ao.png", true)); mat.SetFloat("_OcclusionStrength", .6f);
    mat.EnableKeyword("_EMISSION"); mat.SetTexture("_EmissionMap", Tex(U + "/textures/ursa_emissive.png", false)); mat.SetColor("_EmissionColor", Color.white);
    var go = UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Ursa/ursa.fbx"));
    foreach (var r in go.GetComponentsInChildren<Renderer>()) r.sharedMaterial = mat;
    var an = go.GetComponent<Animator>(); if (an) an.enabled = false;
    var bounds = new Bounds(Vector3.zero, Vector3.zero); foreach (var r in go.GetComponentsInChildren<Renderer>()) bounds.Encapsulate(r.bounds);
    L("BOUNDS min " + bounds.min.ToString("F2") + " max " + bounds.max.ToString("F2") + " renderers " + go.GetComponentsInChildren<Renderer>().Length);
    foreach (var t in go.GetComponentsInChildren<Transform>()) if (t.name.StartsWith("muzzle")) L("MUZZLE " + t.name + " " + t.position.ToString("F2"));
    var man = Soldier(); man.transform.position = new Vector3(2.0f, 0, .6f); man.transform.rotation = Quaternion.Euler(0, 15, 0);
    var mars = UnityEngine.Object.Instantiate(Load("actor/combatant/mechanical/xenonaut/mars_steel^default^default")); mars.transform.position = new Vector3(-2.5f, 0, .4f); mars.transform.rotation = Quaternion.Euler(0, -20, 0);
    RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight = new Color(.55f, .55f, .6f);
    var lg = new GameObject("l").AddComponent<Light>(); lg.type = LightType.Directional; lg.intensity = 1.3f; lg.shadows = LightShadows.Soft;
    var l2 = new GameObject("l2").AddComponent<Light>(); l2.type = LightType.Directional; l2.intensity = .5f;
    var floor = GameObject.CreatePrimitive(PrimitiveType.Plane); floor.transform.localScale = Vector3.one * 4; var fm = new Material(Shader.Find("Standard")); fm.color = new Color(.22f, .22f, .21f); fm.SetFloat("_Glossiness", 0); floor.GetComponent<Renderer>().sharedMaterial = fm;
    var lm = new Material(Shader.Find("Standard")); lm.color = new Color(.14f, .14f, .14f); lm.SetFloat("_Glossiness", 0);
    for (int i = -10; i <= 10; i++) foreach (var ax in new[] { 0, 1 }) { var q = GameObject.CreatePrimitive(PrimitiveType.Cube); q.transform.position = ax == 0 ? new Vector3(i + .5f, 0, 0) : new Vector3(0, 0, i + .5f); q.transform.localScale = ax == 0 ? new Vector3(.015f, .004f, 21) : new Vector3(21, .004f, .015f); q.GetComponent<Renderer>().sharedMaterial = lm; }
    Action<string, float, float, float> Shot = (name, yaw, pitch, dist) => {
      lg.transform.rotation = Quaternion.Euler(40, yaw + 30, 0); l2.transform.rotation = Quaternion.Euler(20, yaw - 60, 0);
      var cg = new GameObject("cam"); var cam = cg.AddComponent<Camera>(); cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.32f, .34f, .38f); cam.fieldOfView = 22; cam.nearClipPlane = .1f;
      var c = new Vector3(0, 1.7f, 0); var d = Quaternion.Euler(pitch, yaw, 0) * Vector3.forward; cam.transform.position = c - d * dist; cam.transform.LookAt(c);
      var rt = new RenderTexture(720, 720, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB); rt.antiAliasing = 4; cam.targetTexture = rt; cam.Render(); RenderTexture.active = rt;
      var t = new Texture2D(720, 720, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, 720, 720), 0, 0); t.Apply(); File.WriteAllBytes(outdir + "/" + name + ".png", t.EncodeToPNG());
      RenderTexture.active = null; cam.targetTexture = null; UnityEngine.Object.DestroyImmediate(cg); };
    Action<string, float> Pose = (clip, time) => { var c = clips.First(x => x.name.EndsWith("|" + clip) || x.name == clip); c.SampleAnimation(go, time); };
    Pose("idle", 0); Shot("u_front", 165, 12, 15); Shot("u_back", 340, 22, 15); Shot("u_game", 145, 45, 19); Shot("u_game2", 215, 45, 19); Shot("u_side", 90, 8, 15);
    Pose("walk", .2f); Shot("u_walk", 125, 25, 16); Pose("fire_all", 2.9f); Shot("u_fire", 140, 30, 17); Pose("stomp", 1.2f); Shot("u_stomp", 125, 20, 17); Pose("death", 3.8f); Shot("u_death", 140, 35, 17);
    L("DONE");
  }
  static GameObject Soldier() {
    var go = UnityEngine.Object.Instantiate(Load("actor/combatant/human/xenonaut/guardian^default^male"));
    var eth = go.transform.Find("Ethnicities"); if (eth) foreach (Transform c in eth) if (!c.GetComponent<Renderer>()) c.gameObject.SetActive(c.name == "default");
    var an = go.GetComponent<Animator>(); an.cullingMode = AnimatorCullingMode.AlwaysAnimate; an.applyRootMotion = false; an.Rebind(); an.Update(1f);
    return go;
  }
}
