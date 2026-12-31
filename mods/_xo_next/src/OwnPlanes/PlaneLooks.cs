using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Artitas;
using Common.Content;
using HarmonyLib;
using Newtonsoft.Json;
using UnityEngine;
using Xenonauts;
using Xenonauts.AirCombat;
using Xenonauts.Strategy;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Scripts;

namespace XoOverhaul.OwnPlanes
{
    /// <summary>One entry of planes.json. Key = file name of the plane's battle icon (ACUIPortrait), which every plane has to itself.</summary>
    internal sealed class PlaneLook
    {
        public string sprite;        // loose picture under texture/strategy/, nose up
        public float width;          // wing tip to wing tip in world units; the length follows from the picture
        public float[] collider;     // factor on the prefab's click and hit shape: wide, long
        public float[][] hardpoints; // [right, ahead] before the prefab's own scale, in the order of the profile's hardpoint slots; the rest stays

        [JsonIgnore] internal AssetReference<Sprite> Ref;
    }

    internal sealed class PlaneFile { public int version; public Dictionary<string, PlaneLook> planes; }

    /// <summary>Marks a plane that wears its own look (the same object can be set up twice).</summary>
    internal sealed class OwnLook : MonoBehaviour { public string Key; }

    /// <summary>
    /// A new aircraft uses a vanilla battle prefab, which is a flat picture with points on it. When the game sets such a plane up, its four
    /// pictures (itself and three manoeuvre previews), the size, the hit shape and the muzzles are replaced. No bundle needed.
    /// </summary>
    internal static class PlaneLooks
    {
        internal static Dictionary<string, PlaneLook> Known = new Dictionary<string, PlaneLook>();
        private static Material _material;
        private static List<string> _bare = new List<string>();

        internal static string Start(string modPath, Harmony h)
        {
            Load(Path.Combine(modPath, "assembly", "common", "planes.json"));
            h.Patch(AccessTools.DeclaredMethod(typeof(ACSelectionSystem), "SetupAircraft") ?? throw new MissingMethodException("ACSelectionSystem.SetupAircraft"),
                postfix: new HarmonyMethod(typeof(PlaneLooks), nameof(SetupPostfix)));
            return Known.Count + " own aircraft" + (_bare.Count == 0 ? "" : ", without their picture they fly as their parent: " + string.Join(", ", _bare));
        }

        internal static void Load(string file)
        {
            var read = JsonConvert.DeserializeObject<PlaneFile>(File.ReadAllText(file), new JsonSerializerSettings { MissingMemberHandling = MissingMemberHandling.Error });
            if (read == null || read.version != 1 || read.planes == null) throw new InvalidDataException("planes.json: version 1 with \"planes\" expected");
            foreach (var p in read.planes)
            {
                var l = p.Value;
                if (string.IsNullOrEmpty(l.sprite) || !(l.width > 0) || l.collider?.Length != 2 || l.collider.Any(x => !(x > 0)) || l.hardpoints == null || l.hardpoints.Any(x => x?.Length != 2))
                    throw new InvalidDataException("planes.json: " + p.Key + " needs sprite, width > 0, collider [wide, long] > 0 and hardpoints [[right, ahead], ...]");
            }
            // a missing picture would stop the loading of the geoscape
            string pictures = Path.Combine(Path.GetDirectoryName(file), "..", "..", "texture", "strategy");
            _bare = read.planes.Where(p => !File.Exists(Path.Combine(pictures, p.Value.sprite))).Select(p => p.Key).ToList();
            foreach (string key in _bare) read.planes.Remove(key);
            Known = read.planes;
        }

        /// <summary>The fight itself loads nothing, so its pictures are asked for with the geoscape.</summary>
        internal static IEnumerable<Descriptor> Pictures() => Known.Values.Select(l => Reference(l).Descriptor);

        private static AssetReference<Sprite> Reference(PlaneLook l) => l.Ref ?? (l.Ref = AssetReference.Asset<Sprite>(l.sprite, GameScreens.Strategy));

        internal static PlaneLook Of(Entity plane, out string key)
        {
            key = plane.HasAirCombatUIPortrait() ? plane.AirCombatUIPortrait().value?.Descriptor?.AsAssetDescriptor()?.GetFileNameWithoutExtension() : null;
            return key != null && Known.TryGetValue(key, out var l) ? l : null;
        }

        private static void SetupPostfix(Entity aircraft)
        {
            try
            {
                var look = Of(aircraft, out string key);
                if (look != null) Wear(aircraft.GameObject().value, look, key);
            }
            catch (Exception e) { Overhaul.ErrorOnce("OwnPlanes.Setup", e); }
        }

        private static void Wear(GameObject go, PlaneLook look, string key)
        {
            if (go.GetComponent<OwnLook>() != null) return;
            var data = go.GetComponent<AirCombatAircraftDataBehaviour>();
            Sprite sprite = Reference(look).Get() ?? throw new FileNotFoundException(look.sprite);
            Transform scaler = data.visualRootContainer.transform.parent;
            float size = look.width / (sprite.bounds.size.x * scaler.localScale.x);
            var all = data.normalRenderers.Concat(new[] { data.evasiveRollLeftPreview, data.evasiveRollRightPreview, data.wingoverPreview }
                .Where(p => p != null).SelectMany(p => p.GetComponentsInChildren<SpriteRenderer>(true))).ToList();
            if (_material == null)
            {
                // vanilla's planes are vector pictures, their material shows no texture
                var shader = Shader.Find("Sprites/Default") ?? throw new InvalidOperationException("no shader Sprites/Default");
                _material = new Material(shader) { name = "xo_own_planes", hideFlags = HideFlags.DontUnloadUnusedAsset };
            }
            foreach (var r in all) { r.sprite = sprite; r.sharedMaterial = _material; r.transform.localScale = new Vector3(size, size, size); }
            // turned 90 degrees about X: its own y is "ahead"
            Transform shape = scaler.Find("collider");
            if (shape != null) shape.localScale = new Vector3(shape.localScale.x * look.collider[0], shape.localScale.y * look.collider[1], shape.localScale.z);
            for (int i = 0; i < look.hardpoints.Length; i++)
            {
                // the vanilla prefabs have six; without its point a weapon fires from the middle of the plane
                if (i == data.hardpointAnchorGOs.Count)
                {
                    var more = new GameObject("hardpoint_" + i);
                    more.transform.SetParent(data.hardpointAnchorGOs[0].transform.parent, false);
                    data.hardpointAnchorGOs.Add(more);
                }
                data.hardpointAnchorGOs[i].transform.localPosition = new Vector3(look.hardpoints[i][0], 0, look.hardpoints[i][1]);
            }
            go.AddComponent<OwnLook>().Key = key;
        }
    }
}
