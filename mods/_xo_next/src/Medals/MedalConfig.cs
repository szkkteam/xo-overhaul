using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using Xenonauts;
using Xenonauts.Common.Components.Combatant;
using XoOverhaul.Soldiers;

namespace XoOverhaul.Medals
{
    internal sealed class Ability
    {
        public string Id, Name, Text;
        public Dictionary<string, int> Numbers;
        public string Key; // on the History of a soldier who has learned it

        public int this[string number] => Numbers[number];

        // Is the code behind it in place?
        public bool Works => MedalStore.Live && KitAbilities.IsLive(Id);
    }

    // One of vanilla's medals (Id = its class name) or one of our awards.
    internal sealed class Honour
    {
        public string Id, Name, Earned;
        public Dictionary<Stat, int> Stats, Was; // Was: until version 2.3.0, only for vanilla's medals
        public List<Ability> Options;
        public int Patients, FallenPercent;

        // As the game shows it, in the player's language.
        public string Title => Name ?? XenonautsConstants.Medals.DEFINITIONS.FirstOrDefault(d => d.GetType().Name == Id)?.Name ?? Id;
        public IEnumerable<string> Offers => Options.Where(o => o.Works).Select(o => $"<b>{o.Name}:</b> {o.Text}");
        public string Gain => string.Join(", ", Stats.Select(s => SoldierStore.Points(s.Value, s.Key)));
    }

    // medals.json, read once. Any mistake throws, which switches the module off: medals are then vanilla's.
    internal sealed class MedalConfig
    {
        public const string IN_THE_ZONE = "in_the_zone", UNBROKEN = "unbroken", SNAP_OUT = "snap_out_of_it", ON_YOUR_FEET = "on_your_feet", RUN = "run_for_your_life";
        public const string CLOSE = "close_and_personal", HOLD = "hold_the_line", STEEL_NERVES = "steel_nerves", SHAKE_OFF = "shake_it_off", EXECUTIONER = "executioner",
            WILL = "will_to_survive", SECOND_WIND = "second_wind", ANGRY = "too_angry_to_die", UNTOUCHABLE = "untouchable",
            LAST_STAND = "last_stand", COLD_BLOOD = "cold_blood", STEADY = "steady_hands", ON_GUARD = "on_guard", EXAMPLE = "make_an_example", SENSE = "tactical_sense", HEADS_DOWN = "heads_down";
        public const string CLEAR_MIND = "clear_mind", GUARDIAN_ANGEL = "guardian_angel", GALLANTRY = nameof(GallantryCitation);

        // What the code asks for; everything else in the file is only text.
        private static readonly Dictionary<string, string[]> Needed = new Dictionary<string, string[]>
        {
            [IN_THE_ZONE] = new[] { "timeUnits" }, [UNBROKEN] = new[] { "resistance", "tiles", "bravery" }, [SNAP_OUT] = new[] { "tiles" }, [ON_YOUR_FEET] = new[] { "timeUnits" },
            [RUN] = new[] { "fasterPercent", "limitPercent" },
            [CLOSE] = new[] { "accuracy", "tiles" }, [HOLD] = new[] { "accuracy" }, [STEEL_NERVES] = new[] { "lessPercent" }, [SHAKE_OFF] = new[] { "lessPercent" },
            [EXECUTIONER] = new[] { "accuracy" }, [WILL] = new[] { "lessPercent" }, [SECOND_WIND] = new[] { "backPercent" }, [ANGRY] = new string[0],
            [UNTOUCHABLE] = new[] { "accuracy" }, [LAST_STAND] = new[] { "accuracy" }, [COLD_BLOOD] = new[] { "accuracy", "most" },
            [STEADY] = new[] { "lessPercent" }, [ON_GUARD] = new[] { "reflexesPercent", "accuracy" }, [EXAMPLE] = new[] { "suppression", "tiles" }, [SENSE] = new[] { "defence", "most" }, [HEADS_DOWN] = new[] { "morePercent" },
            [KitAbilities.LOCK_AND_LOAD] = new string[0], [KitAbilities.QUICK_PIN] = new string[0],
            [KitAbilities.FIELD_MEDIC] = new string[0],
        };

        public Dictionary<string, Ability> Abilities;
        public Dictionary<string, Honour> Medals, Awards;

        public static MedalConfig Load(string file)
        {
            var root = JObject.Parse(File.ReadAllText(file));
            if ((int?)root["schema"] != 2) throw new FormatException($"medals.json has schema {root["schema"]}, expected 2");
            var cfg = new MedalConfig { Abilities = Each(root, "abilities").ToDictionary(p => p.Name, ReadAbility) };
            foreach (var needed in Needed)
                if (!cfg.Abilities.TryGetValue(needed.Key, out var ability) || needed.Value.Any(n => !ability.Numbers.TryGetValue(n, out int v) || v <= 0))
                    throw new FormatException($"medals.json: ability '{needed.Key}' needs positive {string.Join(", ", needed.Value)}");
            cfg.Medals = Each(root, "medals").ToDictionary(p => p.Name, cfg.ReadHonour);
            cfg.Awards = Each(root, "awards").ToDictionary(p => p.Name, cfg.ReadHonour);
            if (!cfg.Awards.ContainsKey(CLEAR_MIND) || !cfg.Awards.TryGetValue(GUARDIAN_ANGEL, out var angel) || angel.Patients < 1 || cfg.Awards.Values.Any(a => string.IsNullOrEmpty(a.Name)))
                throw new FormatException($"medals.json: awards '{CLEAR_MIND}' and '{GUARDIAN_ANGEL}' (with patients) need a name");
            if (!cfg.Medals.TryGetValue(GALLANTRY, out var gallantry) || gallantry.FallenPercent < 1 || gallantry.FallenPercent > 100) throw new FormatException($"medals.json: '{GALLANTRY}' needs fallenPercent, 1 to 100");
            var orphan = cfg.Abilities.Values.FirstOrDefault(a => a.Key == null);
            if (orphan != null) throw new FormatException($"medals.json: no medal offers the ability '{orphan.Id}'");
            return cfg;
        }

        private static IEnumerable<JProperty> Each(JObject root, string key) =>
            (root[key] as JObject ?? throw new FormatException($"medals.json: '{key}' is missing")).Properties();

        private static Ability ReadAbility(JProperty p)
        {
            var numbers = Numbers(p.Value);
            return new Ability { Id = p.Name, Name = Text(p, "name"), Text = Fill(Text(p, "text"), numbers), Numbers = numbers };
        }

        private Honour ReadHonour(JProperty p)
        {
            var honour = new Honour
            {
                Id = p.Name, Name = (string)p.Value["name"], Earned = Fill(Text(p, "earned"), Numbers(p.Value)), Patients = (int?)p.Value["patients"] ?? 0, FallenPercent = (int?)p.Value["fallenPercent"] ?? 0,
                Stats = Points(p, "stats"), Was = Points(p, "was"), Options = new List<Ability>(),
            };
            if (honour.Stats.Count == 0 || honour.Stats.Values.Any(v => v <= 0)) throw new FormatException($"medals.json: {p.Name} needs stats, all of them positive");
            foreach (string id in (p.Value["options"] as JArray ?? throw new FormatException($"medals.json: {p.Name} needs options")).Select(o => (string)o))
            {
                if (!Abilities.TryGetValue(id, out var ability)) throw new FormatException($"medals.json: {p.Name}: unknown ability '{id}'");
                if (ability.Key != null) throw new FormatException($"medals.json: the ability '{id}' is offered twice");
                ability.Key = MedalStore.PICK + honour.Id + "." + id;
                honour.Options.Add(ability);
            }
            if (honour.Options.Count < 2 || honour.Options.Count > 3) throw new FormatException($"medals.json: {p.Name} needs two or three options");
            return honour;
        }

        private static Dictionary<Stat, int> Points(JProperty p, string key) =>
            ((p.Value[key] as JObject)?.Properties() ?? Enumerable.Empty<JProperty>()).ToDictionary(s => Stat.ByKey(s.Name), s => (int)s.Value);

        private static Dictionary<string, int> Numbers(JToken o) =>
            ((JObject)o).Properties().Where(n => n.Value.Type == JTokenType.Integer).ToDictionary(n => n.Name, n => (int)n.Value);

        private static string Fill(string text, Dictionary<string, int> numbers) => numbers.Aggregate(text, (t, n) => t.Replace("{" + n.Key + "}", n.Value.ToString()));

        private static string Text(JProperty p, string key)
        {
            var s = (string)p.Value[key];
            return string.IsNullOrEmpty(s) ? throw new FormatException($"medals.json: {p.Name} has no '{key}'") : s;
        }
    }
}
