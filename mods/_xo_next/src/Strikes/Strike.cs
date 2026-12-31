using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Artitas;
using Artitas.Components;
using Artitas.Core.Utils;
using Common;
using Common.Components;
using Common.Content;
using Common.Mechanics.Factions;
using Common.Taxonomies;
using Common.UI.Toasts;
using HarmonyLib;
using Newtonsoft.Json.Linq;
using RandomGenerators;
using Xenonauts;
using Xenonauts.Common.Components;
using Xenonauts.Common.Systems;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.Strategy;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Systems;

namespace XoOverhaul.Strikes
{
    // One row of balance/strikes.csv. Everything is recognised by the file name of its template (docs/design/slice-8-handoff/strikes.md):
    //   item  <id>            what is thrown
    //   xo_mark_<key>         lies on one tile until the end of the round; the beacon has none
    //   xo_shell_<key>, _2 .. where a shell lands (xo_shell_none is a dud of the data)
    //   xo_zone_<key>         every tile that can be hit; only our code lays it
    internal sealed class Strike
    {
        public string Id, Name, Key;
        public bool Ours, Line;
        public float Zone, Blast; // radius in tiles
        public int Shells, Delay, PerMission;

        internal static readonly List<Strike> All = new List<Strike>();
        internal static readonly Dictionary<string, string> Planes = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase); // aircraft type -> guns | bombs

        internal const string GUNS = "xo_marker_strafe", BOMBS = "xo_marker_bomb", BEACON = "alien_beacon";

        internal static void Load(string modPath)
        {
            var json = JObject.Parse(File.ReadAllText(Path.Combine(modPath, "assembly", "common", "strikes.json")));
            All.Clear();
            foreach (var s in json["strikes"])
                All.Add(new Strike
                {
                    Id = (string)s["id"], Name = (string)s["name"], Key = KeyOf((string)s["id"]), Ours = (bool)s["ours"], Line = (string)s["shape"] == "line",
                    Zone = (float)s["zone"], Blast = (float)s["blast"], Shells = (int)s["shells"], Delay = (int)s["delay"], PerMission = (int)s["per_mission"],
                });
            Planes.Clear();
            foreach (var p in ((JObject)json["planes"]).Properties()) Planes[p.Name] = (string)p.Value;
            if (All.Count == 0) throw new InvalidDataException("strikes.json has no strikes");
        }

        private static string KeyOf(string id) => id == BEACON ? "lance" : id.Substring(id.LastIndexOf('_') + 1); // artillery, battery, strafe, bomb, mortar

        // Called from far away by hand: our markers and the beacon. The mortar is a gun on the field, its rounds do not come from the sky.
        internal bool Called => Id == BEACON || Id.StartsWith("xo_marker_", StringComparison.OrdinalIgnoreCase);

        internal static Strike OfItem(Entity item) => OfItem(FileOf(item));
        internal static Strike OfItem(string file) => file == null ? null : All.FirstOrDefault(s => Same(s.Id, file));
        internal static Strike OfMark(string file) => Find(file, "xo_mark_");
        internal static Strike OfZone(string file) => Find(file, "xo_zone_");
        internal static Strike OfShell(string file) => Find(file, "xo_shell_");

        private static Strike Find(string file, string prefix) =>
            file == null || !file.StartsWith(prefix, StringComparison.OrdinalIgnoreCase) ? null
                : All.FirstOrDefault(s => Same(prefix + s.Key, file) || file.StartsWith(prefix + s.Key + "_", StringComparison.OrdinalIgnoreCase));

        internal static string FileOf(IComposable thing) => FileOf(thing?.Get<TemplateReferenceComponent>()?.value);
        internal static string FileOf(IReference<Template> reference) => reference?.GetAssetDescriptor()?.GetFileNameWithoutExtension();
        internal static string FileOf(SpawnData spawn) => FileOf(spawn.Template) ?? FileOf(spawn.Template?.Get());

        internal static bool Same(string a, string b) => string.Equals(a, b, StringComparison.OrdinalIgnoreCase);
    }

    internal static class Tools
    {
        internal static System.Reflection.MethodInfo Method(Type type, string name) =>
            AccessTools.DeclaredMethod(type, name) ?? throw new MissingMethodException(type.FullName, name);

        internal static bool IsOurs(Entity unit) => unit != null && unit.HasController() && unit.IsLinkedToController(XenonautsConstants.Players.XENONAUT);

        // On the geoscape. A campaign without the project (tutorial, an old save) has no entity for it: not finished.
        internal static bool IsFinished(World world, string research)
        {
            var project = world.GetSystem<ProjectSystem>().GetProjectFromCache(AssetReference.Asset<Template>(research, GameScreens.Strategy));
            return project.IsSet && project.Value.HasProjectFinishedDateTime() && project.Value.ProjectFinishedDateTime().Any();
        }

        internal static int Round(World world) => (int)Math.Round(world.GetMission().Rounds().Value);

        internal static void Toast(World world, string text)
        {
            world.QueueEvent(new ShowToastCommand(text, Constants.DEFAULT_TOAST_LIFETIME));
            Overhaul.Log.Error("[xo] strikes: " + text);
        }
    }

    // Below ground nobody can call a strike. The game notes on its mission entity (saved with it) which kind of map it has picked, and that map
    // says itself what it is ("Biome" in map/groundcombat/meta/**): xenonautbase = base defence, Atlas Base, Cleaner base; alienbase = the alien
    // bases and the last stage of the endgame; orbital = the two missions aboard UOO-1. Every other map has a sky.
    internal static class Sky
    {
        private static readonly string[] Bases = { "alienbase", "xenonautbase" };
        private const string STATION = "orbital";

        private static string Reason(string biome) =>
            Bases.Any(b => Strike.Same(b, biome)) ? "No strike can reach us below ground." : Strike.Same(STATION, biome) ? "No strike can reach us aboard the station." : null;

        // Null under open sky.
        internal static string Closed(World world)
        {
            var mission = world.GetMission();
            return mission != null && mission.HasBiome() ? Reason(mission.Biome().value) : null;
        }

        // On the geoscape, where the map may not be picked yet: ask a copy, all maps for one kind of mission are of the same kind.
        internal static bool IsClosed(GCStateConfiguration config)
        {
            if (config == null) return false;
            if (!config.IsResolved || config.IsDirty)
            {
                config = (GCStateConfiguration)config.Clone();
                config.Resolve(new MersenneTwister(1));
            }
            return Reason(config.ResolvedMapMetaProperties.Get<Biome>()?.value) != null;
        }
    }

    // How many strikes of each kind the squad has called in this mission. It is a note on the game's own mission entity, beside its
    // round counter: saved and loaded with the mission, gone with it, and never part of the campaign.
    internal static class Battery
    {
        private const string NOTE = "xo.strike.";

        // The mortar is limited by its ammunition, the aliens by what their crew carries.
        internal static bool Limited(Strike s) => s != null && s.Ours && s.PerMission > 0 && s.Id.StartsWith("xo_marker_", StringComparison.OrdinalIgnoreCase);

        internal static int Left(World world, Strike s)
        {
            var mission = world.GetMission();
            int used = mission != null && mission.HasHistory() ? mission.History().Get(NOTE + s.Key, 0) : 0;
            return Math.Max(0, s.PerMission - used);
        }

        internal static void Use(World world, Strike s)
        {
            if (Sky.Closed(world) != null) return; // it does not come about
            var mission = world.GetMission();
            var history = mission.HasHistory() ? mission.History() : new HistoryComponent();
            history.Delta(NOTE + s.Key, 1);
            if (!mission.HasHistory()) mission.Add(history);
        }

        // It was thrown, but does not come about.
        internal static void GiveBack(World world, Strike s)
        {
            if (Limited(s) && Left(world, s) < s.PerMission) world.GetMission().History().Delta(NOTE + s.Key, -1);
        }

        // Why it cannot be called now, or null.
        internal static string Refusal(World world, Strike s) => Sky.Closed(world) ?? (Limited(s) && Left(world, s) == 0 ? Reason(s) + "." : null);

        internal static string Reason(Strike s) => $"{Short(s)}: none left, all {s.PerMission} of this mission are used";
        internal static string Tip(Strike s, int left, int carried) => left == 0 ? Reason(s) : $"{Short(s)}: {left} of {s.PerMission} left in this mission, {carried} carried here";
        internal static string Short(Strike s) => s.Name.Replace(" Marker", "");
    }
}
