using System;
using System.Linq;

namespace XoOverhaul.Options
{
    // One row of the settings screen, without any game type. A value is the place of the chosen name in the row, the least first; on/off: 0 and 1.
    internal sealed class Option
    {
        internal string Key, Label, Group;
        internal string[] Names;      // null = on/off, with the game's own words
        internal int Standard = 1;    // what counts if no file says anything; of a module: modules.json
        internal string Needs;        // the module that does it
        internal bool Module;         // the row is the switch of that module: 0 = off

        internal int Most => (Names?.Length ?? 2) - 1;

        internal const string TACTICS = "tactics", FASTTURNS = "fastturns", SQUADMOVE = "squadmove", COMBATLOG = "combatlog", DRAWBACKS = "drawbacks",
            SQUADSIZE = "squadsize", ENEMIES = "enemies", EXTRA = "extra", AMBUSH = "ambush", REAR = "rear", HELP = "help", OPENING = "opening", MUTATIONS = "mutations", ABILITIES = "abilities";

        // What the names of three rows mean. The standard is the mod as it is built: seats and crews in its files are 2 and 1.75 times the plain game's.
        internal static readonly float[] Squads = { 1, 1.25f, 1.5f, 1.75f, 2 }, Crews = { 1, 1.25f, 1.5f, 1.75f, 2, 2.5f }, Dice = { 0, 0.2f, 0.4f };
        internal const float SEATS = 2, CREW = 1.75f, WAVE = 1.5f; // times the plain game: seats, crews and reinforcements in our files

        private static Option Switch(string group, string key, string label, bool module = true, string needs = null) =>
            new Option { Group = group, Key = key, Label = label, Module = module, Needs = needs ?? key };

        // In the order of the screen. A label must fit beside its box (xo_optfits?): not longer than the longest here.
        internal static readonly Option[] All =
        {
            new Option { Group = "Squad", Key = SQUADSIZE, Label = "Squad size", Names = new[] { "1x", "1.25x", "1.5x", "1.75x", "2x" }, Standard = 4, Needs = SQUADSIZE },
            Switch("Squad", SQUADMOVE, "Squad move (next mission)"),
            Switch("Squad", COMBATLOG, "Combat log"),
            new Option { Group = "Enemies", Key = ENEMIES, Label = "Number of enemies (next mission)", Names = new[] { "1x", "1.25x", "1.5x", "1.75x", "2x", "2.5x" }, Standard = 3, Needs = "moreenemies" },
            new Option { Group = "Enemies", Key = EXTRA, Label = "Random extra (next mission)", Names = new[] { "None", "Up to 20 %", "Up to 40 %" }, Standard = 2, Needs = "moreenemies" },
            new Option { Group = "Alien AI", Key = TACTICS, Label = "Alien teamwork (next mission)", Names = new[] { "Off", "Light", "Full" }, Standard = 2, Module = true, Needs = TACTICS },
            Switch("Alien AI", AMBUSH, "Ambushes, bait (next mission)", false, TACTICS),
            Switch("Alien AI", REAR, "Rear attacks (next mission)", false, TACTICS),
            Switch("Alien AI", HELP, "Groups help others (next mission)", false, TACTICS),
            Switch("Alien AI", OPENING, "Quiet first round (next mission)"),
            Switch("Alien AI", FASTTURNS, "Faster alien turns (next mission)"),
            Switch("Soldiers", MUTATIONS, "Mutations (next loading screen)"),
            Switch("Soldiers", DRAWBACKS, "Mutation drawbacks", false, MUTATIONS),
            Switch("Soldiers", ABILITIES, "Medal abilities (next mission)", false, "medals"),
        };

        internal static Option Of(string key) => All.FirstOrDefault(o => o.Key == key) ?? throw new ArgumentException("there is no option " + key);

        internal int Clamp(int value) => Math.Max(0, Math.Min(Most, value));

        // For the log and the file.
        internal string Name(int value) => Names == null ? value > 0 ? "on" : "off" : Names[Clamp(value)];
    }

    // Skyhawk, Dragonfly and Pegasus have 8, 10 and 12 seats in the plain game. Any other number is not ours (a dropship of an older save): no limit.
    internal static class Seats
    {
        internal static int? Most(int seats, int choice) => seats == 16 || seats == 20 || seats == 24 ? (int)Math.Ceiling(seats * Option.Squads[choice] / Option.SEATS) : (int?)null;
    }
}
