using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using XoOverhaul.Soldiers;

namespace XoOverhaul.Mutations
{
    internal sealed class Mutation
    {
        public string Id, Name, Species, Site;
        public Dictionary<string, int> Effect, Drawback; // key -> points, keys of MutationConfig.Labels

        public string Item => "item/xo_serum_" + Id; // strategy template
    }

    // mutations.json, read once. Any mistake throws, which switches the module off: serums then stay in the stores.
    internal sealed class MutationConfig
    {
        public const string DEFENCE = "defence", KINETIC = "kineticResistance", VISION = "vision", REGENERATE = "regenerate", REGENERATE_START = "regenerateStart", CLOSED_MIND = "mindImmunity";

        public const string HEALTH_PERCENT = "hitPointsPercent"; // drawback only; becomes points of "hitPoints" at the injection

        // Not written into the soldier but worked out in every mission (MutationHooks.CreateCombatantPostfix, RegenerationSystem).
        public static readonly string[] PerMission = { VISION, REGENERATE, REGENERATE_START, CLOSED_MIND };

        public static readonly Dictionary<string, string> Labels = Stat.All.ToDictionary(s => s.Key, s => s.Label)
            .Concat(new Dictionary<string, string>
            {
                [DEFENCE] = "Defence (harder to hit)", [KINETIC] = "kinetic resistance", [VISION] = "tiles of vision", [REGENERATE] = "Health at the end of every turn", [REGENERATE_START] = "Health at the start of every turn", [HEALTH_PERCENT] = "% Health", [CLOSED_MIND] = "immune to mind attacks",
            }).ToDictionary(p => p.Key, p => p.Value);

        public bool Drawbacks;
        public int RejectionFrom, RejectionBravery;
        public float HealthAfter, SuiteHealthAfter; // 0..1
        public string Suite; // research project; once it is finished, the two Suite values count
        public int SuitePerSite;
        public List<Mutation> Mutations;

        public static MutationConfig Load(string file)
        {
            var root = JObject.Parse(File.ReadAllText(file));
            if ((int?)root["schema"] != 1) throw new FormatException($"mutations.json has schema {root["schema"]}, expected 1");
            var cfg = new MutationConfig
            {
                Drawbacks = (bool)root["drawbacks"],
                RejectionFrom = (int)root["rejection"]["from"],
                RejectionBravery = (int)root["rejection"]["bravery"],
                HealthAfter = (int)root["healthAfter"] / 100f,
                Suite = (string)root["surgerySuite"]["project"],
                SuiteHealthAfter = (int)root["surgerySuite"]["healthAfter"] / 100f,
                SuitePerSite = (int)root["surgerySuite"]["perSite"],
                Mutations = root["mutations"].Select(Read).ToList(),
            };
            if (new[] { cfg.HealthAfter, cfg.SuiteHealthAfter }.Any(h => h < 0.1f || h > 1f)) throw new FormatException("mutations.json: 'healthAfter' must be between 10 and 100");
            if (string.IsNullOrEmpty(cfg.Suite) || cfg.SuitePerSite < 1) throw new FormatException("mutations.json: 'surgerySuite' needs project and perSite");
            if (cfg.RejectionBravery > 0) throw new FormatException("mutations.json: 'rejection' must not be positive");
            if (cfg.Mutations.Select(m => m.Id).Distinct().Count() != cfg.Mutations.Count) throw new FormatException("mutations.json: an id is used twice");
            return cfg;
        }

        private static Mutation Read(JToken o)
        {
            var m = new Mutation
            {
                Id = (string)o["id"], Name = (string)o["name"], Species = (string)o["species"], Site = (string)o["site"],
                Effect = Points(o["effect"]), Drawback = Points(o["drawback"]),
            };
            if (new[] { m.Id, m.Name, m.Species, m.Site }.Any(string.IsNullOrEmpty)) throw new FormatException("mutations.json: a mutation needs id, name, species and site");
            if (m.Effect.Count == 0) throw new FormatException($"mutations.json: {m.Id} has no effect");
            if (m.Drawback.Keys.Any(PerMission.Contains)) throw new FormatException($"mutations.json: {m.Id}: {string.Join(", ", PerMission)} cannot be drawbacks");
            if (m.Effect.ContainsKey(HEALTH_PERCENT) || m.Drawback.TryGetValue(HEALTH_PERCENT, out int percent) && percent <= -100) throw new FormatException($"mutations.json: {m.Id}: {HEALTH_PERCENT} is for drawbacks, down to -99");
            if (m.Effect.Values.Any(v => v <= 0) || m.Drawback.Values.Any(v => v >= 0)) throw new FormatException($"mutations.json: {m.Id}: effects must be positive and drawbacks negative");
            return m;
        }

        private static Dictionary<string, int> Points(JToken o)
        {
            var points = ((JObject)o)?.Properties().ToDictionary(p => p.Name, p => (int)p.Value) ?? new Dictionary<string, int>();
            var unknown = points.Keys.FirstOrDefault(k => !Labels.ContainsKey(k));
            return unknown == null ? points : throw new FormatException($"mutations.json: unknown value '{unknown}' (allowed: {string.Join(", ", Labels.Keys)})");
        }

        public static string Text(IEnumerable<KeyValuePair<string, int>> points) =>
            string.Join(", ", points.Select(p => p.Key == CLOSED_MIND ? Labels[p.Key] : (p.Value >= 0 ? "+" : "-") + Math.Abs(p.Value) + " " + Labels[p.Key]));
    }
}
