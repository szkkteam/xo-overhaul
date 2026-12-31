using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace XoOverhaul.Looks
{
    // Gives one actor GameObject another look and can take it off again. Only UnityEngine and System in this file: the
    // same file is compiled in unity/X2ModKit for the playback test (there it must not sit in an Editor folder,
    // because LookView is a component).
    //
    // Both methods return the view, or null with a reason. With a reason nothing on the actor was changed.
    public static class SkinBinder
    {
        // Our skinned meshes on the live vanilla skeleton. The vanilla meshes stay, but are not drawn: the game only
        // toggles `enabled`, never forceRenderingOff. Bones are matched by name; the bind poses of the skin prefab
        // must have been made on a copy of the same skeleton.
        // heldItem: is this child of a palm a held weapon? It keeps its vanilla size when scale is not 1.
        public static LookView Bind(GameObject actor, GameObject skinPrefab, string rootBone, float scale,
            IEnumerable<Transform> palms, Func<Transform, bool> heldItem, out string problem)
        {
            problem = null;
            if (actor.GetComponent<LookView>() != null) { problem = "the actor already has a look"; return null; }
            var bones = new Dictionary<string, Transform>();
            foreach (var t in (actor.transform.Find("Skeleton") ?? actor.transform).GetComponentsInChildren<Transform>(true))
                if (!bones.ContainsKey(t.name)) bones[t.name] = t;
            if (!bones.TryGetValue(rootBone, out var root)) { problem = $"{actor.name} has no bone '{rootBone}'"; return null; }

            var source = skinPrefab.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            if (source.Length == 0) { problem = $"{skinPrefab.name} has no skinned mesh"; return null; }
            foreach (var r in source)
                if (r.sharedMesh == null || r.sharedMesh.bindposeCount != r.bones.Length)
                {
                    problem = $"{r.name} has no mesh, or not one bind pose per bone";
                    return null;
                }
            var missing = source.SelectMany(r => r.bones).Select(b => b == null ? "<none>" : b.name).Distinct().Where(b => !bones.ContainsKey(b)).ToList();
            if (missing.Count > 0) { problem = $"{actor.name} lacks {missing.Count} bones: {string.Join(", ", missing)}"; return null; }

            var skin = UnityEngine.Object.Instantiate(skinPrefab, actor.transform, false);
            LookView view = null;
            try
            {
                skin.name = "xo_skin";
                skin.layer = actor.layer;
                view = actor.AddComponent<LookView>();
                view.Skin = skin;
                var ours = skin.GetComponentsInChildren<SkinnedMeshRenderer>(true);
                foreach (var r in ours)
                {
                    r.bones = r.bones.Select(b => bones[b.name]).ToArray();
                    r.rootBone = root;
                    r.updateWhenOffscreen = true;
                    r.gameObject.layer = actor.layer;
                }
                var copy = skin.transform.Find("Skeleton");
                if (copy != null) LookView.Kill(copy.gameObject);
                foreach (var r in actor.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                {
                    if (r.forceRenderingOff || Array.IndexOf(ours, r) >= 0) continue;
                    r.forceRenderingOff = true;
                    view.Hidden.Add(r);
                }
                view.Renderers = ours;
                view.HoldScale(scale, palms, heldItem);
                return view;
            }
            catch
            {
                if (view != null) view.Release();
                else LookView.Kill(skin);
                throw;
            }
        }

        // Other materials on the vanilla body. replace gets the name of a vanilla material and returns ours, or null
        // to keep it. It may throw. Can be called again for things the actor holds (`held`, wherever they hang): what is
        // painted already has our materials and is left alone.
        public static LookView Repaint(GameObject actor, IEnumerable<GameObject> held, Func<string, Material, Material> replace, out string problem)
        {
            problem = null;
            var view = actor.GetComponent<LookView>();
            var changes = new List<KeyValuePair<Renderer, Material[]>>();
            var seen = new HashSet<string>();
            foreach (var r in held.Prepend(actor).SelectMany(o => o.GetComponentsInChildren<Renderer>(true)).Distinct())
            {
                var materials = r.sharedMaterials; // a copy
                bool changed = false;
                for (int i = 0; i < materials.Length; i++)
                {
                    if (materials[i] == null) continue;
                    string name = materials[i].name.Replace(" (Instance)", "");
                    seen.Add(name);
                    var ours = replace(name, materials[i]);
                    if (ours == null) continue;
                    materials[i] = ours;
                    changed = true;
                }
                if (changed) changes.Add(new KeyValuePair<Renderer, Material[]>(r, materials));
            }
            if (changes.Count == 0 && view != null) return view;
            if (changes.Count == 0) { problem = $"none of the materials of {actor.name} is listed; it has: {string.Join(", ", seen)}"; return null; }

            if (view == null) view = actor.AddComponent<LookView>();
            view.Painted.RemoveAll(p => p.Key == null); // guns that were put away
            foreach (var c in changes)
            {
                view.Painted.Add(new KeyValuePair<Renderer, Material[]>(c.Key, c.Key.sharedMaterials));
                c.Key.sharedMaterials = c.Value;
            }
            return view;
        }
    }

    public static class SkinSize
    {
        // Another size without another mesh. Works on an actor that Repaint has painted and on one that keeps its paint.
        // heldItem as for Bind; null = whatever he holds grows with him.
        public static void Resize(GameObject actor, float scale, IEnumerable<Transform> palms, Func<Transform, bool> heldItem)
        {
            var view = actor.GetComponent<LookView>();
            if (view == null) view = actor.AddComponent<LookView>();
            view.HoldScale(scale, palms, heldItem);
        }
    }

    // Marks an actor with one of our looks, remembers what to undo, and holds the size.
    public sealed class LookView : MonoBehaviour
    {
        internal GameObject Skin;
        internal readonly List<Renderer> Hidden = new List<Renderer>();
        internal readonly List<KeyValuePair<Renderer, Material[]>> Painted = new List<KeyValuePair<Renderer, Material[]>>();
        public SkinnedMeshRenderer[] Renderers = new SkinnedMeshRenderer[0]; // ours

        private float _scale = 1f;
        private Vector3 _vanillaScale = Vector3.one;
        private Transform[] _palms = new Transform[0];
        private Func<Transform, bool> _heldItem;
        private readonly List<Transform> _shrunk = new List<Transform>();

        internal void HoldScale(float scale, IEnumerable<Transform> palms, Func<Transform, bool> heldItem)
        {
            VanillaSize(); // what is there now may be our own size of the time before
            _vanillaScale = transform.localScale;
            _scale = scale;
            _palms = (palms ?? new Transform[0]).Where(p => p != null).ToArray();
            _heldItem = heldItem;
            Hold();
        }

        private void VanillaSize()
        {
            if (_scale == 1f) return;
            transform.localScale = _vanillaScale;
            foreach (var item in _shrunk) if (item != null) item.localScale = Vector3.one;
            _shrunk.Clear();
            _scale = 1f;
        }

        private void LateUpdate() => Hold();

        // The game writes the scale of the root whenever a unit moves, and sets a weapon to scale 1 when it is taken in hand.
        public void Hold()
        {
            if (_scale == 1f) return;
            transform.localScale = _vanillaScale * _scale;
            foreach (var palm in _palms)
            {
                if (palm == null) continue;
                for (int i = 0; i < palm.childCount; i++)
                {
                    var item = palm.GetChild(i);
                    if (_shrunk.Contains(item) || _heldItem == null || !_heldItem(item)) continue;
                    _shrunk.Add(item);
                }
            }
            for (int i = _shrunk.Count - 1; i >= 0; i--)
            {
                var item = _shrunk[i];
                bool held = item != null && Array.IndexOf(_palms, item.parent) >= 0;
                if (item != null) item.localScale = held ? Vector3.one / _scale : Vector3.one;
                if (!held) _shrunk.RemoveAt(i);
            }
        }

        // Back to vanilla, for good.
        public void Release()
        {
            foreach (var r in Hidden) if (r != null) r.forceRenderingOff = false;
            foreach (var p in Painted) if (p.Key != null) p.Key.sharedMaterials = p.Value;
            VanillaSize();
            if (Skin != null) { Skin.transform.SetParent(null); Kill(Skin); }
            // At once, so that a pooled actor can get a new look in the same frame.
            DestroyImmediate(this);
        }

        internal static void Kill(UnityEngine.Object o)
        {
            if (Application.isPlaying) Destroy(o);
            else DestroyImmediate(o);
        }
    }
}
