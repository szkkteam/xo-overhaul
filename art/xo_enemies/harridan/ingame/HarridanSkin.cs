// TEST ONLY runtime mesh swap: keeps the live vanilla Psyon officer (Animator, Humanoid clips, FinalIK, weapon attach)
// and replaces what is drawn. Bundle prefab xo_harridan_skin (built by unity/X2ModKit X2SkinFactory) = 6 SkinnedMeshRenderers
// whose bind poses were computed on a copy of the vanilla psyon_armour_heavy_purple Skeleton, geometry /1.30.
// Here: bones remapped by name onto the live Skeleton, vanilla SMRs get forceRenderingOff (Show/Hide only toggle
// `enabled`), ours join VisibilityBehaviour.activeRenderers (fog of war Show/Hide), the actor root is scaled x1.30
// (Harridan 1.70 m) and held weapons are counter-scaled 1/1.30 so they keep the vanilla size.
using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Common.Assets;
using Common.Content;
using HarmonyLib;
using UnityEngine;
using Xenonauts.GroundCombat.Scripts;

namespace XoHarridanTest
{
    internal static class HarridanSkin
    {
        public const string PREFAB = "actor/combatant/psyon/xo_harridan_skin"; // assets/assets/xenonauts/prefab/groundcombat/...prefab
        public static float Scale = 1.30f;
        private static GameObject _prefab;
        private static bool _loadTried;
        private static readonly AccessTools.FieldRef<VisibilityBehaviour, HashSet<Renderer>> ActiveRenderers =
            AccessTools.FieldRefAccess<VisibilityBehaviour, HashSet<Renderer>>("activeRenderers");

        private static GameObject Prefab()
        {
            if (_prefab != null || _loadTried) return _prefab;
            _loadTried = true;
            try
            {
                _prefab = AssetReference.Asset<GameObject>(PREFAB, Xenonauts.GameScreens.GroundCombat).Get();
                HarridanLifecycle.W(_prefab != null
                    ? "bundle prefab loaded: " + PREFAB + " (" + _prefab.GetComponentsInChildren<SkinnedMeshRenderer>(true).Length + " skinned meshes)"
                    : "bundle prefab NOT found: " + PREFAB + " - is assetbundle/windows/xo_harridan_test_assets deployed?");
            }
            catch (Exception ex) { HarridanLifecycle.W("bundle prefab load failed: " + ex.Message); }
            return _prefab;
        }

        public static bool Apply(Entity e, GameObject go)
        {
            if (go.GetComponent<HarridanView>() != null) return true;
            GameObject prefab = Prefab();
            if (prefab == null) return false;
            Transform skel = go.transform.Find("Skeleton");
            if (skel == null) { HarridanLifecycle.W("actor " + go.name + " has no Skeleton child, vanilla look kept"); return false; }
            var live = new Dictionary<string, Transform>();
            foreach (Transform t in skel.GetComponentsInChildren<Transform>(true)) if (!live.ContainsKey(t.name)) live[t.name] = t;
            if (!live.TryGetValue("Bip001 Pelvis", out Transform pelvis)) { HarridanLifecycle.W("no Bip001 Pelvis on " + go.name + ", vanilla look kept"); return false; }

            GameObject inst = UnityEngine.Object.Instantiate(prefab, go.transform, false);
            inst.name = "XO_Harridan";
            try
            {
                SkinnedMeshRenderer[] ours = inst.GetComponentsInChildren<SkinnedMeshRenderer>(true);
                int mapped = 0; var missing = new HashSet<string>();
                var remap = new List<Transform[]>();
                foreach (SkinnedMeshRenderer smr in ours)
                {
                    var nb = new Transform[smr.bones.Length];
                    for (int k = 0; k < nb.Length; k++)
                    {
                        string n = smr.bones[k] != null ? smr.bones[k].name : "<null>";
                        if (live.TryGetValue(n, out Transform t)) { nb[k] = t; mapped++; }
                        else { missing.Add(n); nb[k] = pelvis; }
                    }
                    remap.Add(nb);
                }
                HarridanLifecycle.W("bone mapping on " + go.name + ": " + ours.Length + " meshes, " + mapped + " bone slots mapped by name, missing " + missing.Count
                                    + (missing.Count > 0 ? " (" + string.Join(", ", missing) + ")" : ""));
                if (missing.Count > 0 || ours.Length == 0) { UnityEngine.Object.Destroy(inst); HarridanLifecycle.W("swap aborted, vanilla Psyon look kept"); return false; }

                for (int i = 0; i < ours.Length; i++)
                {
                    ours[i].bones = remap[i];
                    ours[i].rootBone = pelvis;
                    ours[i].updateWhenOffscreen = true;
                    ours[i].gameObject.layer = go.layer;
                }
                Transform copySkel = inst.transform.Find("Skeleton");
                if (copySkel != null) UnityEngine.Object.Destroy(copySkel.gameObject);
                inst.layer = go.layer;

                int hidden = 0;
                foreach (SkinnedMeshRenderer r in go.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                {
                    if (r.transform.IsChildOf(inst.transform)) continue;
                    r.forceRenderingOff = true;
                    hidden++;
                }

                VisibilityBehaviour vb = go.GetComponent<VisibilityBehaviour>();
                bool visible = vb == null || vb.IsVisible;
                if (vb != null) { HashSet<Renderer> set = ActiveRenderers(vb); foreach (var r in ours) set.Add(r); }
                foreach (var r in ours) r.enabled = visible;

                go.AddComponent<HarridanView>().Init(go.GetComponent<AActorDataBehaviour>());
                HarridanLifecycle.W("renderers swapped on " + go.name + " (entity " + e + "): " + hidden + " vanilla SkinnedMeshRenderers hidden, "
                                    + ours.Length + " Harridan meshes shown, visible=" + visible + ", root scale x" + Scale);
                return true;
            }
            catch
            {
                if (inst != null) UnityEngine.Object.Destroy(inst);
                foreach (SkinnedMeshRenderer r in go.GetComponentsInChildren<SkinnedMeshRenderer>(true)) r.forceRenderingOff = false;
                throw;
            }
        }
    }

    // Keeps the actor root at HarridanSkin.Scale and held weapons at their vanilla world size.
    internal class HarridanView : MonoBehaviour
    {
        private Transform _lp, _rp;
        private readonly HashSet<Transform> _scaled = new HashSet<Transform>();

        public void Init(AActorDataBehaviour adb)
        {
            _lp = adb != null && adb.leftPalm != null ? adb.leftPalm.transform : FindDeep(transform, "LeftPalm");
            _rp = adb != null && adb.rightPalm != null ? adb.rightPalm.transform : FindDeep(transform, "RightPalm");
        }

        private static Transform FindDeep(Transform t, string n)
        {
            foreach (Transform c in t.GetComponentsInChildren<Transform>(true)) if (c.name == n) return c;
            return null;
        }

        private void LateUpdate()
        {
            float s = HarridanSkin.Scale;
            if (Mathf.Abs(transform.localScale.x - s) > 1e-4f) transform.localScale = Vector3.one * s;
            Vector3 inv = Vector3.one / s;
            foreach (Transform palm in new[] { _lp, _rp })
            {
                if (palm == null) continue;
                for (int i = 0; i < palm.childCount; i++)
                {
                    Transform w = palm.GetChild(i);
                    if (w.GetComponent<WeaponDataBehaviour>() == null) continue;
                    if (w.localScale != inv) w.localScale = inv;
                    _scaled.Add(w);
                }
            }
            if (_scaled.Count == 0) return;
            foreach (Transform w in _scaled.ToList())
            {
                if (w == null) { _scaled.Remove(w); continue; }
                if (w.parent != _lp && w.parent != _rp) { w.localScale = Vector3.one; _scaled.Remove(w); } // dropped: back to vanilla scale
            }
        }
    }
}
