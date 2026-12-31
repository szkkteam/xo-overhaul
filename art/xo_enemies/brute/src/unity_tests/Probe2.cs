using System; using System.IO; using System.Linq; using System.Collections.Generic; using UnityEngine; using UnityEditor; using RootMotion; using RootMotion.FinalIK; using Xenonauts.GroundCombat.Scripts; using XoOverhaul.Enemies;
public static class Probe2 {
 static string Out=Environment.GetEnvironmentVariable("X2OUT"), Dir=Environment.GetEnvironmentVariable("X2B"); const string R="assets/assets/xenonauts/";
 static void L(string s){Debug.Log("[PROBE] "+s);} static List<AssetBundle> bs=new List<AssetBundle>();
 static T Load<T>(string p) where T:UnityEngine.Object{foreach(var b in bs) if(b.Contains(R+p)) return b.LoadAsset<T>(R+p); L("NOT FOUND "+p); return null;}
 static AnimationClip[] Clips(string p){foreach(var b in bs) if(b.Contains(R+p)) return b.LoadAssetWithSubAssets<AnimationClip>(R+p); return new AnimationClip[0];}
 static string N(UnityEngine.Object o){return o? o.name:"NULL";}
 public static void Run(){try{Go();}catch(Exception e){L("EXC "+e);}}
 static void Go(){
  foreach(var f in Directory.GetFiles(Dir).Where(f=>!f.EndsWith(".manifest"))){var n=Path.GetFileName(f); if(n.StartsWith("generated_")&&(n.Contains("prefab_ground")||n.Contains("model_ground")||n.Contains("material_")||n.Contains("shader")||n.Contains("animat")||n.Contains("texture_ground")||n.Contains("texture_common"))){var b=AssetBundle.LoadFromFile(f); if(b) bs.Add(b);}}
  RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight=new Color(.55f,.55f,.6f);
  var lg=new GameObject("l").AddComponent<Light>(); lg.type=LightType.Directional; lg.intensity=1.3f; lg.transform.rotation=Quaternion.Euler(40,145,0);
  var l2=new GameObject("l2").AddComponent<Light>(); l2.type=LightType.Directional; l2.intensity=.5f; l2.transform.rotation=Quaternion.Euler(20,240,0);
  var M="model/groundcombat/actor/combatant/sebillian/sebillian_brute_"; var cl=Clips(M+"rifle.fbx").Concat(Clips(M+"rifle_vault.fbx")).ToArray();
  var targets=new Dictionary<string,Vector3>{{"level",new Vector3(0,1.0f,6)},{"high",new Vector3(0,4.0f,6)},{"low",new Vector3(0,-2f,6)},{"side",new Vector3(2.8f,1f,5.3f)}};
  foreach(var gun in new[]{"alien_magnetic_lmg","alien_plasma_lmg","alien_fusion_lmg"}) foreach(var v in new[]{"large_light","large_powerarmor_helmet","large_powerarmor_helmet+fix","large_powerarmor+fix"}) foreach(var tg in targets){
   if(gun!="alien_magnetic_lmg"&&tg.Key!="level") continue;
   var go=UnityEngine.Object.Instantiate(Load<GameObject>("prefab/groundcombat/actor/combatant/brute/default/"+v.Replace("+fix","")+"^default^default.prefab"),Vector3.zero,Quaternion.identity);
   var ik=go.GetComponent<HumanIkControl>(); var aim=go.GetComponent<AimIK>(); var look=go.GetComponent<LookAtIK>(); var fb=go.GetComponent<FullBodyBipedIK>(); var hd=go.GetComponent<HumanoidDataBehaviour>();
   if(!ik||!aim||!look||!fb||!hd){L(v+" scripts missing "+ik+aim+look+fb+hd);return;}
   bool rep=false; if(v.EndsWith("+fix")){rep=BruteIkRepair.Repair(ik); if(BruteIkRepair.Repair(ik)) L("second repair ran!");} else if(v=="large_light"&&BruteIkRepair.Repair(ik)) L("REPAIRED A HEALTHY PREFAB");
   string m1="",m2="",m3="",e1="",w1="";
   bool va=aim.solver.IsValid(ref m1), vl=look.solver.IsValid(ref m2), vf=fb.solver.IsValid(ref m3); bool re=fb.ReferencesError(ref e1), rw=fb.ReferencesWarning(ref w1);
   aim.solver.Initiate(go.transform); look.solver.Initiate(go.transform); fb.solver.Initiate(go.transform);
   if(tg.Key=="level"&&gun=="alien_magnetic_lmg"){ L(v+" repaired="+rep+" valid aim="+va+"("+m1+") look="+vl+"("+m2+") body="+vf+"("+m3+") refErr="+re+"("+e1+") refWarn="+rw+"("+w1+") palm="+N(ik.LeftHandPalmOffset)+" aimBones="+string.Join(",",aim.solver.bones.Select(b=>N(b.transform)+":"+b.weight))+" head="+N(look.solver.head.transform)+" root="+N(fb.solver.rootNode)+" Larm="+string.Join(">",fb.solver.chain[1].nodes.Select(n=>N(n.transform)))+" Rarm="+string.Join(">",fb.solver.chain[2].nodes.Select(n=>N(n.transform)))+" eff5="+N(fb.solver.effectors[5].bone)+" eff6="+N(fb.solver.effectors[6].bone)+" limb0="+N(fb.solver.limbMappings[0].bone1)+">"+N(fb.solver.limbMappings[0].bone2)+">"+N(fb.solver.limbMappings[0].bone3)+" limb1="+N(fb.solver.limbMappings[1].bone2)+">"+N(fb.solver.limbMappings[1].bone3)+" bend="+N(fb.solver.chain[1].bendConstraint.bendGoal)+" axis="+aim.solver.axis+" it="+aim.solver.maxIterations+" clamp="+aim.solver.clampWeight+" palms="+N(hd.leftPalm)+"/"+N(hd.rightPalm)); }
   var an=go.GetComponent<Animator>(); an.cullingMode=AnimatorCullingMode.AlwaysAnimate; var oc=new AnimatorOverrideController(an.runtimeAnimatorController); foreach(var c in an.runtimeAnimatorController.animationClips.Distinct()){var r=cl.FirstOrDefault(x=>x.name==(c.name=="idle1"?"aim":c.name)); if(r) oc[c]=r;} an.runtimeAnimatorController=oc; an.Rebind();
   var w=UnityEngine.Object.Instantiate(Load<GameObject>("prefab/groundcombat/item/weapon/"+gun+".prefab")); w.transform.SetParent(hd.rightPalm.transform); w.transform.localScale=Vector3.one; w.transform.localPosition=Vector3.zero; w.transform.localRotation=Quaternion.identity; var wd=w.GetComponent<WeaponDataBehaviour>();
   foreach(var r in w.GetComponentsInChildren<Renderer>(true)) r.enabled=true;
   var mz=wd.GetMuzzle(); var lh=wd.leftHandHandler.transform; var palm=hd.leftPalm.transform;
   float a0=0,a1=0,d0=0,d1=0,r0=0,r1=0; bool nan=false;
   for(int i=0;i<12;i++){ an.Update(0.033f); var t=tg.Value; a0=Vector3.Angle(mz.forward,t-mz.position); d0=Vector3.Distance(palm.position,lh.position); r0=Quaternion.Angle(palm.rotation,lh.rotation);
     float x=1f; aim.solver.IKPositionWeight=x; look.solver.IKPositionWeight=x; fb.solver.IKPositionWeight=x; aim.solver.transform=mz; look.solver.IKPosition=t; aim.solver.IKPosition=t;
     aim.solver.Update(); look.solver.Update();
     // vanilla disables the whole control when the palm offset is null
     if(ik.LeftHandPalmOffset){ Align(lh,ik.LeftHandPalmOffset.transform,fb.solver.leftHandEffector); fb.solver.Update(); }
     a1=Vector3.Angle(mz.forward,t-mz.position); d1=Vector3.Distance(palm.position,lh.position); r1=Quaternion.Angle(palm.rotation,lh.rotation); nan|=float.IsNaN(d1)||float.IsNaN(a1)||float.IsNaN(palm.position.x);
   }
   L(gun+" "+v+" "+tg.Key+" muzzle-to-target "+a0.ToString("F1")+" -> "+a1.ToString("F1")+" deg; left palm to grip "+(d0*100).ToString("F1")+" -> "+(d1*100).ToString("F1")+" cm, rot "+r0.ToString("F0")+" -> "+r1.ToString("F0")+" nan="+nan);
   foreach(var r in go.GetComponentsInChildren<Renderer>()) if(r.name=="dropshadow") r.enabled=false;
   foreach(var s in go.GetComponentsInChildren<SkinnedMeshRenderer>()) s.updateWhenOffscreen=true;
   if(gun=="alien_magnetic_lmg") Shot(Path.Combine(Out,"ik_"+v+"_"+tg.Key+".png"));
   UnityEngine.Object.DestroyImmediate(go);
  }}
 static void Align(Transform tgt,Transform off,IKEffector eff){ Quaternion q=Quaternion.identity; Vector3 v=Vector3.zero; var t=off; while(t!=null&&t!=eff.bone){v=t.localPosition+t.localRotation*v; q=t.localRotation*q; t=t.parent;} var q2=tgt.rotation*Quaternion.Inverse(q); eff.target=null; eff.position=tgt.position-q2*v; eff.rotation=q2; }
 static void Shot(string f){ var cg=new GameObject("cam"); var cam=cg.AddComponent<Camera>(); cam.clearFlags=CameraClearFlags.SolidColor; cam.backgroundColor=new Color(.32f,.34f,.38f); cam.fieldOfView=22; cam.nearClipPlane=.01f; var c=new Vector3(0,.8f,.1f); var dir=Quaternion.Euler(8,115,0)*Vector3.forward; cam.transform.position=c-dir*5.4f; cam.transform.LookAt(c);
  var rt=new RenderTexture(700,700,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB); rt.antiAliasing=4; cam.targetTexture=rt; cam.Render(); RenderTexture.active=rt; var t=new Texture2D(700,700,TextureFormat.RGB24,false); t.ReadPixels(new Rect(0,0,700,700),0,0); t.Apply(); File.WriteAllBytes(f,t.EncodeToPNG()); RenderTexture.active=null; cam.targetTexture=null; UnityEngine.Object.DestroyImmediate(cg);}
}
