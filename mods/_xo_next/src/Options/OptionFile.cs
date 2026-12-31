using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;

namespace XoOverhaul.Options
{
    // The player's own choices, without any game type. One file beside the game's settings; it holds only what differs from the files of the mod,
    // so whatever was never touched follows the mod.
    internal static class OptionFile
    {
        internal const string NAME = "xo_overhaul.json";
        private const string DOC = "Options of the mod XO Overhaul, written by the game's settings screen (Gameplay). Delete this file to go back to the values of the mod.";

        // Never throws. problem = null, or one sentence for the log.
        internal static Dictionary<string, int> Read(string file, ICollection<string> names, out string problem)
        {
            problem = null;
            var found = new Dictionary<string, int>();
            try
            {
                if (!File.Exists(file)) return found;
                foreach (var p in JObject.Parse(File.ReadAllText(file)).Properties().Where(p => names.Contains(p.Name)))
                    if (Value(Option.Of(p.Name), p.Value) is int value) found[p.Name] = value;
                    else problem = $"{NAME}: {p.Name} cannot be {p.Value} and is left out";
                return found;
            }
            catch (Exception e)
            {
                problem = $"{NAME} cannot be read, the values of the mod count: {e.Message}";
                return new Dictionary<string, int>();
            }
        }

        // true and false are also understood by a row with names (files of 2.5 and older): the most and the least.
        private static int? Value(Option option, JToken token)
        {
            if (token.Type == JTokenType.Boolean) return (bool)token ? option.Most : 0;
            int at = option.Names == null || token.Type != JTokenType.String ? -1 : Array.IndexOf(option.Names, (string)token);
            return at < 0 ? (int?)null : at;
        }

        // First the player's file, then the mod's.
        internal static Dictionary<string, int> Merge(Dictionary<string, int> mod, Dictionary<string, int> player) =>
            mod.ToDictionary(p => p.Key, p => player.TryGetValue(p.Key, out int own) ? own : p.Value);

        internal static void Write(string file, Dictionary<string, int> mod, Dictionary<string, int> now)
        {
            var root = new JObject { ["_doc"] = DOC };
            foreach (var p in now.Where(p => !mod.TryGetValue(p.Key, out int same) || same != p.Value))
                root[p.Key] = Option.Of(p.Key).Names == null ? new JValue(p.Value > 0) : new JValue(Option.Of(p.Key).Name(p.Value));
            File.WriteAllText(file, root.ToString());
        }

        // One true or false at the top of a file of the mod.
        internal static bool Flag(string file, string name, bool otherwise)
        {
            try { return JObject.Parse(File.ReadAllText(file))[name] is JValue v && v.Type == JTokenType.Boolean ? (bool)v : otherwise; }
            catch (Exception) { return otherwise; } // the module that owns the file says so itself
        }

        internal static bool Same(Dictionary<string, int> a, Dictionary<string, int> b) => a.Count == b.Count && a.All(p => b.TryGetValue(p.Key, out int v) && v == p.Value);

        // What the switches of the modules become: off = the names modules.json switches off. A module in `hides` is never stopped for the player's sake.
        internal static void Switch(HashSet<string> off, Dictionary<string, int> now, IEnumerable<string> modules, string hides)
        {
            foreach (string name in modules)
                if (!now.TryGetValue(name, out int on)) continue;
                else if (on > 0) off.Remove(name);
                else if (name != hides) off.Add(name);
        }
    }
}
