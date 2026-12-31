using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;

namespace XoOverhaul.Enemies
{
    internal sealed class UnitKind
    {
        public string Species, Rank;
        public string Loadout; // strategy template, for the units that come later

        public string Key => Species + "." + Rank;
    }

    // caller.json, read once. Any mistake throws, which switches the module off: every crew is then complete.
    internal sealed class CallerConfig
    {
        public UnitKind Caller;
        public int Reserve, PerCall, MaxCalls, Every, Within;
        public string SpawnTarget;
        public List<UnitKind> From;

        public static CallerConfig Load(string file)
        {
            var root = JObject.Parse(File.ReadAllText(file));
            if ((int?)root["schema"] != 1) throw new FormatException($"caller.json has schema {root["schema"]}, expected 1");
            var cfg = new CallerConfig
            {
                Caller = Kind(root["caller"]),
                Reserve = Number(root, "reserve", 1),
                PerCall = Number(root, "perCall", 1),
                MaxCalls = Number(root, "maxCalls", 1),
                Every = Number(root, "everyAlienTurns", 2), // one turn to channel, the next one to arrive
                Within = Number(root, "withinTiles", 1),
                SpawnTarget = (string)root["spawnTarget"] ?? "General",
                From = (root["from"] ?? throw new FormatException("caller.json: 'from' is missing")).Select(Kind).ToList(),
            };
            if (cfg.From.Count == 0) throw new FormatException("caller.json: 'from' is empty");
            return cfg;
        }

        private static UnitKind Kind(JToken o)
        {
            var kind = new UnitKind { Species = (string)o?["species"], Rank = (string)o?["rank"], Loadout = (string)o?["loadout"] };
            if (string.IsNullOrEmpty(kind.Species) || string.IsNullOrEmpty(kind.Rank)) throw new FormatException("caller.json: a unit needs species and rank");
            kind.Loadout ??= $"loadout/combatant/{kind.Species}^default^{kind.Rank}^plasma"; // what all four crews with a Caller use
            return kind;
        }

        private static int Number(JObject root, string key, int least)
        {
            int value = (int?)root[key] ?? throw new FormatException($"caller.json: '{key}' is missing");
            return value >= least ? value : throw new FormatException($"caller.json: '{key}' must be at least {least}");
        }
    }
}
