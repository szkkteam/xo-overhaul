using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;

namespace XoOverhaul.Tactics.Plan
{
    public static class Reader
    {
        // Any mistake throws, which keeps the module off.
        public static Settings Load(string file) => Read(JObject.Parse(File.ReadAllText(file)));

        public static Settings Read(JObject root)
        {
            if ((int?)root["schema"] != 1) throw new FormatException($"tactics.json has schema {root["schema"]}, expected 1");
            var s = new Settings
            {
                LinkTiles = Number(root, "linkTiles", 1, 30),
                LinkTilesOtherFloor = Number(root, "linkTilesOtherFloor", 0, 30),
                MaxSize = (int)Number(root, "maxSize", 2, 12),
                OpeningRounds = (int)Number(root, "openingRounds", 0, 20),
                CapAttack = Number(root, "capAttack", 0, 20),
                CapFlank = Number(root, "capFlank", 0, 20),
                CapRetreat = Number(root, "capRetreat", 0, 20),
                CapBait = Number(root, "capBait", 0, 60),
                HoldFire = Number(root, "holdFire", 0, 1) > 0,
                HoldRounds = (int)Number(root, "holdRounds", 1, 50),
                Patrol = Number(root, "patrol", 0, 100),
                Parties = (int)Number(root, "parties", 1, 99),
                Apart = (int)Number(root, "apart", 0, 20),
                RearRound = (int)Number(root, "rearRound", 1, 20),
                Help = Number(root, "help", 0, 1) > 0,
                Careful = Number(root, "careful", 0, 1) > 0,
                Together = Number(root, "together", 0, 1) > 0,
                Intensity = Number(root, "intensity", 0, 1),
                Ranks = Names(root, "ranks"),
                Alone = Names(root, "alone"),
                Shy = Names(root, "shy"),
                Front = Names(root, "front"),
                Hunters = Names(root, "hunters"),
                KeepShot = Number(root, "keepShot", 0, 1),
                SharedTarget = Number(root, "sharedTarget", 1, 1.25f),
                Weights = Plans(root["weights"], "weights"),
            };
            foreach (string name in Names(root, "active")) s.Active.Add(Kind(name, "active"));
            foreach (var c in ((JObject)root["characters"] ?? throw new FormatException("tactics.json: 'characters' is missing")).Properties())
                s.Characters[c.Name] = Plans(c.Value, c.Name);
            return s;
        }

        private static Dictionary<PlanKind, float> Plans(JToken o, string where)
        {
            var plans = new Dictionary<PlanKind, float>();
            foreach (var p in (o as JObject ?? throw new FormatException($"tactics.json: '{where}' is not a list of plans")).Properties())
            {
                var plan = Kind(p.Name, where);
                float x = (float)p.Value;
                plans[plan] = x >= 0 ? x : throw new FormatException($"tactics.json, {where}: {p.Name} is negative");
            }
            return plans;
        }

        private static PlanKind Kind(string name, string where) =>
            Enum.TryParse(name, true, out PlanKind plan) && Enum.IsDefined(typeof(PlanKind), plan) ? plan : throw new FormatException($"tactics.json, {where}: there is no plan {name}");

        private static string[] Names(JObject root, string key) => (root[key] ?? throw new FormatException($"tactics.json: '{key}' is missing")).Select(t => (string)t).ToArray();

        private static float Number(JObject root, string key, float least, float most)
        {
            float x = (float?)root[key] ?? throw new FormatException($"tactics.json: '{key}' is missing");
            return x >= least && x <= most ? x : throw new FormatException($"tactics.json: '{key}' must be {least} to {most}");
        }
    }
}
