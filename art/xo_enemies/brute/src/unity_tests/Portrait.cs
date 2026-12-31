using System; using System.IO; using System.Linq; using System.Collections.Generic; using UnityEngine; using UnityEditor;
public static class Portrait {
 static string Out=Environment.GetEnvironmentVariable("X2OUT"), Dir=Environment.GetEnvironmentVariable("X2B"); const string R="assets/assets/xenonauts/";
 static void L(string s){Debug.Log("[PROBE] "+s);} static List<AssetBundle> bs=new List<AssetBundle>();
 public static void Run(){try{Go();}catch(Exception e){L("EXC "+e);}}
 static void Go(){
  foreach(var f in Directory.GetFiles(Dir).Where(f=>!f.EndsWith(".manifest"))){var n=Path.GetFileName(f); if(n.StartsWith("generated_")&&(n.Contains("prefab_ground")||n.Contains("model_ground")||n.Contains("material_")||n.Contains("shader")||n.Contains("animat")||n.Contains("texture_ground")||n.Contains("texture_common"))){var b=AssetBundle.LoadFromFile(f); if(b) bs.Add(b);}}
  RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight=new Color(.34f,.34f,.38f);
  var pre=bs.Select(b=>b.LoadAsset<GameObject>(R+"prefab/groundcombat/actor/combatant/brute/default/large_powerarmor_helmet^default^default.prefab")).First(x=>x);
  var clips=new List<AnimationClip>(); foreach(var b in bs) foreach(var a in b.GetAllAssetNames().Where(a=>a.Contains("sebillian_brute")&&a.EndsWith(".fbx"))) foreach(var c in b.LoadAssetWithSubAssets<AnimationClip>(a)) if(!clips.Any(k=>k.name==c.name)) clips.Add(c);
  L("clips "+string.Join(", ",clips.Select(c=>c.name+":"+c.length.ToString("F1"))));
  var lg=new GameObject("l").AddComponent<Light>(); lg.type=LightType.Directional; lg.intensity=1.15f; lg.transform.rotation=Quaternion.Euler(50,20,0);
  var want=(Environment.GetEnvironmentVariable("X2CLIPS")??"").Split(new[]{';'},StringSplitOptions.RemoveEmptyEntries);
  var yaws=(Environment.GetEnvironmentVariable("X2YAW")??"125").Split(',').Select(float.Parse).ToArray(); int size=int.Parse(Environment.GetEnvironmentVariable("X2SIZE")??"500");
  foreach(var it in want){ var p=it.Split('@'); var c=clips.FirstOrDefault(x=>x.name==p[0]); if(!c){L("no clip "+p[0]);continue;} float fr=float.Parse(p[1],System.Globalization.CultureInfo.InvariantCulture);
   var go=UnityEngine.Object.Instantiate(pre,Vector3.zero,Quaternion.identity); var an=go.GetComponent<Animator>(); an.cullingMode=AnimatorCullingMode.AlwaysAnimate; an.applyRootMotion=false;
   var oc=new AnimatorOverrideController(an.runtimeAnimatorController); foreach(var k in an.runtimeAnimatorController.animationClips.Distinct()) if(k.name=="idle1") oc[k]=c; an.runtimeAnimatorController=oc; an.Rebind(); an.Update(0); an.Update(c.length*fr);
   Func<string,Transform> B=n=>go.GetComponentsInChildren<Transform>().First(t=>t.name==n);
   Action<string,float> bend=(n,a)=>{var t=B(n); t.rotation=Quaternion.AngleAxis(a,Vector3.right)*t.rotation;};
   var fl=B("Bip001 L Foot"); var fr2=B("Bip001 R Foot"); var ql=fl.rotation; var qr=fr2.rotation;
   bend("Bip001 Spine",14); bend("Bip001 Spine1",10); bend("Bip001 Head",16);
   bend("Bip001 L Thigh",-6); bend("Bip001 L Calf",10); bend("Bip001 R Thigh",-6); bend("Bip001 R Calf",10); fl.rotation=ql; fr2.rotation=qr;
   foreach(var r in go.GetComponentsInChildren<Renderer>()) if(r.name=="dropshadow") r.enabled=false;
   foreach(var s in go.GetComponentsInChildren<SkinnedMeshRenderer>()) s.updateWhenOffscreen=true;
   var head=go.GetComponentsInChildren<Transform>().First(t=>t.name=="Bip001 Head"); var pel=go.GetComponentsInChildren<Transform>().First(t=>t.name=="Bip001 Pelvis");
   foreach(var y in yaws){ var cg=new GameObject("cam"); var cam=cg.AddComponent<Camera>(); cam.clearFlags=CameraClearFlags.SolidColor; cam.backgroundColor=new Color(0,0,0,0); cam.fieldOfView=20; cam.nearClipPlane=.01f; var ce=(head.position+pel.position)*.5f; ce.y=Mathf.Max(.55f,ce.y-.1f); var d=Quaternion.Euler(12,y,0)*Vector3.forward; cam.transform.position=ce-d*6f; cam.transform.LookAt(ce); lg.transform.rotation=Quaternion.Euler(48,y+35,0);
    var rt=new RenderTexture(size,size,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB); rt.antiAliasing=8; cam.targetTexture=rt; cam.Render(); RenderTexture.active=rt; var t=new Texture2D(size,size,TextureFormat.ARGB32,false); t.ReadPixels(new Rect(0,0,size,size),0,0); t.Apply(); File.WriteAllBytes(Path.Combine(Out,"p_"+p[0]+"_"+p[1]+"_"+y+".png"),t.EncodeToPNG()); RenderTexture.active=null; cam.targetTexture=null; UnityEngine.Object.DestroyImmediate(cg); }
   UnityEngine.Object.DestroyImmediate(go);
  }}
}
