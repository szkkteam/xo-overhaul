using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;

namespace XoOverhaul.Looks
{
    internal sealed class Look
    {
        public string Template; // the ground combat armour template, "item/armour/..." without .json
        // Mesh mode: a body of our own with an ArmorID of our own. Body mode: such an ArmorID on a whole vanilla prefab
        public string Armour;   // that ArmorID
        public string Base;     // the vanilla ArmorID whose skeleton it uses
        public string Prefab, RootBone;
        public string Body;     // body mode: that prefab as "species/group/name", and Base is only for the module being off
        public float Scale = 1f;
        public bool ScaleHeld;  // guns, turrets and shells in its hands grow with it; false = they keep their vanilla size
        public string Corpse;  // the ArmorID part in the file names of its corpse pictures, when it shares a vanilla ArmorID
        // Material mode: a vanilla body with other textures. The armour keeps its vanilla ArmorID, so it is found by its
        // template. Vanilla material name -> shader property -> texture path
        public readonly Dictionary<string, Dictionary<string, string>> Textures = new Dictionary<string, Dictionary<string, string>>();
    }

    // looks.json, read once. Any mistake throws, which switches the whole module off with one clear log line.
    internal sealed class LooksConfig
    {
        public readonly List<Look> Looks = new List<Look>();
        // Looks with an ArmorID of their own, longest id first: an id may be the beginning of another one.
        public List<Look> Bodies = new List<Look>();
        // Looks of guns: Template is "item/weapon/..." and only Textures is used.
        public readonly List<Look> Guns = new List<Look>();

        public Look FindGun(string path) => Guns.FirstOrDefault(l => string.Equals(l.Template, Plain(path), StringComparison.OrdinalIgnoreCase));

        // `path` as the content system writes it: "item/armour/human/xenonaut/xo_fox.json"
        public Look Find(string armour, string path) =>
            Bodies.FirstOrDefault(l => string.Equals(l.Armour, armour, StringComparison.OrdinalIgnoreCase))
            ?? Looks.FirstOrDefault(l => l.Armour == null && string.Equals(l.Template, Plain(path), StringComparison.OrdinalIgnoreCase));

        private static string Plain(string path)
        {
            if (path == null) return null;
            path = path.Replace('\\', '/');
            return path.EndsWith(".json", StringComparison.OrdinalIgnoreCase) ? path.Substring(0, path.Length - 5) : path;
        }

        // "human/xenonaut/xo_fox_jetpack^temperate^male" -> "human/xenonaut/tactical_jetpack^temperate^male"
        public string ToVanilla(string key)
        {
            int start = key.LastIndexOfAny(new[] { '/', '\\' }) + 1;
            foreach (var look in Bodies)
            {
                int end = start + look.Armour.Length;
                if (string.Compare(key, start, look.Armour, 0, look.Armour.Length, StringComparison.OrdinalIgnoreCase) != 0) continue;
                if (end < key.Length && key[end] != '_' && key[end] != '^') continue;
                if (look.Body == null) return key.Substring(0, start) + look.Base + key.Substring(end);
                // Another species' folder: it has no variants for modules, only the parts after ^ stay.
                int rest = key.IndexOf('^', end);
                return look.Body + (rest < 0 ? "" : key.Substring(rest));
            }
            return key;
        }

        // "wraith^default^wraith_warrior^dead^default^default" -> "wraith^default^xo_wraith_stalker^dead^default^default".
        // null: no picture of our own. A body in pieces has "default" there and keeps the vanilla picture.
        public static string CorpseKey(string key, string armour, string corpse)
        {
            var parts = key?.Split('^');
            if (parts == null || parts.Length != 6 || !string.Equals(parts[2], armour, StringComparison.OrdinalIgnoreCase) || parts[3] == "gibbed") return null;
            parts[2] = corpse;
            return string.Join("^", parts);
        }

        public static LooksConfig Load(string file)
        {
            var root = JObject.Parse(File.ReadAllText(file));
            if ((int?)root["version"] != 1) throw new FormatException($"looks.json has version {root["version"]}, expected 1");
            var cfg = new LooksConfig();
            foreach (var o in root["mesh"] ?? new JArray())
            {
                var look = cfg.AddBody(o);
                look.Prefab = Text(o, "prefab");
                look.RootBone = (string)o["rootBone"] ?? "Bip001 Pelvis";
            }
            foreach (var o in root["body"] ?? new JArray())
            {
                var look = cfg.AddBody(o);
                look.Body = Text(o, "body");
                if (look.Body.Split('/').Length != 3 || look.Body.Contains("^")) throw new FormatException($"look '{look.Template}': body must be species/group/name");
                AddTextures(look, o);
            }
            foreach (var o in root["material"] ?? new JArray())
            {
                var look = Add(cfg.Looks, o);
                AddTextures(look, o);
                if (look.Textures.Count == 0 && look.Corpse == null && look.Scale == 1f) throw new FormatException($"look '{look.Template}' has neither textures nor corpse nor scale");
            }
            foreach (var o in root["gun"] ?? new JArray())
            {
                var look = Add(cfg.Guns, o);
                AddTextures(look, o);
                if (look.Textures.Count == 0) throw new FormatException($"gun '{look.Template}' has no textures");
                if (look.Scale != 1f) throw new FormatException($"gun '{look.Template}': only bodies have a scale");
            }
            cfg.Bodies = cfg.Bodies.OrderByDescending(l => l.Armour.Length).ToList();
            return cfg;
        }

        private Look AddBody(JToken o)
        {
            var look = Add(Looks, o);
            look.Armour = Text(o, "armour");
            look.Base = Text(o, "base");
            if (Bodies.Any(l => string.Equals(l.Armour, look.Armour, StringComparison.OrdinalIgnoreCase))) throw new FormatException($"ArmorID '{look.Armour}' is listed twice");
            Bodies.Add(look);
            return look;
        }

        private static void AddTextures(Look look, JToken o)
        {
            if (o["textures"] is JObject materials)
                foreach (var m in materials.Properties())
                    look.Textures[m.Name] = ((JObject)m.Value).Properties().ToDictionary(p => p.Name, p => (string)p.Value);
        }

        private static Look Add(List<Look> list, JToken o)
        {
            var look = new Look { Template = Plain(Text(o, "template")), Corpse = (string)o["corpse"], Scale = (float?)o["scale"] ?? 1f, ScaleHeld = (bool?)o["scaleHeld"] ?? false };
            if (!(look.Scale > 0)) throw new FormatException($"look '{look.Template}': scale must be positive");
            if (list.Any(l => string.Equals(l.Template, look.Template, StringComparison.OrdinalIgnoreCase))) throw new FormatException($"look '{look.Template}' is listed twice");
            list.Add(look);
            return look;
        }

        private static string Text(JToken o, string key)
        {
            var s = (string)o[key];
            if (string.IsNullOrEmpty(s)) throw new FormatException($"'{key}' is missing at {o.Path}");
            return s;
        }
    }
}
