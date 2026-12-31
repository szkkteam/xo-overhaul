using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Core.Utils;
using Artitas.Utils;
using Artitas.Systems;
using Common.Components;
using Common.Systems;
using Common.Content;
using HarmonyLib;
using Strategy.Systems;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Components.Item;
using Xenonauts.GroundCombat;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Data.Missions;
using Xenonauts.Strategy.Systems;

namespace XoAutoTest
{
    /// <summary>Start a ground mission from code.</summary>
    public static class Missions
    {
        public const string DEFAULT = "terror/terror^tier0";

        /// <summary>Set when a launch that Launch accepted failed a moment later, inside the world update.</summary>
        public static string LaunchError { get; private set; }

        private static List<AssetReference<MissionDefinition>> _defs;
        public static List<AssetReference<MissionDefinition>> Definitions()
        {
            if (_defs == null) _defs = AssetReference.Directory<MissionDefinition>("", default, System.IO.SearchOption.AllDirectories, GameScreens.Strategy).ToList();
            return _defs;
        }
        /// <summary>A mission a strike team can enter (not an air or event mission).</summary>
        public static bool Launchable(AssetReference<MissionDefinition> r)
        {
            try { return r.Get() is AlienGroundMissionDefinition; } catch { return false; }
        }
        public static string DefName(AssetReference<MissionDefinition> r)
        {
            try { return r.Descriptor.AsAssetDescriptor().GetRelativePath().Replace(".json", ""); } catch { return r.ToString(); }
        }

        /// <summary>Ground missions waiting on the geoscape (sites the player could fly to).</summary>
        public static List<Entity> OnMap(World w) =>
            w.GetSystem<MissionSystem>().GetMissions().Where(m => { try { return m.HasMission() && m.Mission().Is<IMissionWithCreateGCMissionContext>() && m.Mission().DefinitionIs<AlienGroundMissionDefinition>(); } catch { return false; } }).ToList();

        /// <summary>`cmd crewpick`: used up by the next mission made from a definition.</summary>
        internal static string CrewPick;
        /// <summary>`cmd daylight`: day or night of the next mission made from a definition; else the hour at its place decides.</summary>
        internal static TimeOfDay Daylight;
        /// <summary>`cmd landscape`: biome of the map of the next mission made from a definition; else its place decides.</summary>
        internal static string Landscape;

        /// <summary>Leaves only the crews whose file name matches in every "one of these" list of the definition (a copy, so the file's own stays).</summary>
        private static void PickCrew(MissionDefinition def, string rx)
        {
            var d = def as StateMissionDefinition;
            if (d == null || !d.Participants.IsSet) throw new UsageException("crewpick: this mission has no crew of its own");
            var re = Commands.Rx(rx); var seen = new List<string>(); var picked = new List<string>();
            var table = new PlayerSpawnTable();
            foreach (var kv in d.Participants.Value.Get().value) table.value[kv.Key] = Narrow(kv.Value, re, seen, picked, 0);
            if (picked.Count == 0) throw new UsageException("crewpick: no crew matches '" + rx + "', there are " + (seen.Count == 0 ? "no alternatives" : string.Join(", ", seen.Distinct())));
            d.Participants = Reference.Live(table).AsOptional<IReference<PlayerSpawnTable>>();
            L.Info("MISSION", "crew: " + string.Join(", ", picked.Distinct()) + " of " + string.Join(", ", seen.Distinct()));
        }
        private static string ProducerName(IReference<ITemplateProducer> r)
        {
            try { return System.IO.Path.GetFileNameWithoutExtension((r as AssetReference<ITemplateProducer>)?.Descriptor.AsAssetDescriptor().GetRelativePath()); } catch { return null; }
        }
        /// <summary>File names behind one alternative.</summary>
        private static List<string> Names(IReference<ITemplateProducer> r, int depth)
        {
            string n = ProducerName(r); if (n != null) return new List<string> { n };
            var p = depth > 6 ? null : r.Get();
            if (p is ListTemplateProducer l) return l.value.SelectMany(x => Names(x, depth + 1)).ToList();
            if (p is OddmentTableTemplateProducer o) return o.SelectMany(x => Names(x.Y, depth + 1)).ToList();
            return new List<string>();
        }
        private static IReference<ITemplateProducer> Narrow(IReference<ITemplateProducer> r, System.Text.RegularExpressions.Regex re, List<string> seen, List<string> picked, int depth)
        {
            if (depth > 6) return r;
            var p = r.Get();
            if (p is OddmentTableTemplateProducer o)
            {
                var all = o.ToList(); foreach (var x in all) seen.AddRange(Names(x.Y, depth + 1));
                var fit = all.Where(x => Names(x.Y, depth + 1).Any(re.IsMatch)).ToList();
                if (fit.Count == 0) return r;
                // the definition may give a crew the weight 0; asked for by name it comes anyway
                var t = new OddmentTableTemplateProducer(); foreach (var x in fit) { t.Add(Math.Max(1f, x.X), Narrow(x.Y, re, seen, picked, depth + 1)); picked.AddRange(Names(x.Y, depth + 1).Where(n => re.IsMatch(n))); }
                return Reference.Live<ITemplateProducer>(t);
            }
            if (p is ListTemplateProducer l && l.value.Count > 0)
            {
                var kids = l.value.Select(x => Narrow(x, re, seen, picked, depth + 1)).ToList();
                if (kids.SequenceEqual(l.value)) return r;
                var c = (ListTemplateProducer)l.Clone(); c.value = kids; return Reference.Live<ITemplateProducer>(c);
            }
            return r;
        }

        /// <summary>
        /// The crash-site files wrap their UFO in a squadron (AlienSquadronProducer), but CrashSiteMission looks for the UFO itself among the participants
        /// (GetMainUFO, Single). The game never notices: its own crash sites get the shot-down UFO from AlienSquadronSystem and clear Participants.
        /// This puts the squadron's leader straight into the list, as crash_site^scout_plot does. Start() then gives it a position and minimum hit points.
        /// </summary>
        private static void UnpackUfo(MissionDefinition def)
        {
            if (def is LandSiteMissionDefinition) throw new UsageException("mission: the game cannot start a landing site from its file, use a crash_site");
            if (!(def is CrashSiteMissionDefinition c) || c.FromGameLogic) return;
            if (!c.Participants.IsSet) throw new UsageException("mission: this crash site names no UFO, take one with a crew (destroyer, cruiser, battleship...)");
            var table = new PlayerSpawnTable();
            foreach (var kv in c.Participants.Value.Get().value) table.value[kv.Key] = WithoutSquadron(kv.Value, 0);
            c.Participants = Reference.Live(table).AsOptional<IReference<PlayerSpawnTable>>();
        }
        private static IReference<ITemplateProducer> WithoutSquadron(IReference<ITemplateProducer> r, int depth)
        {
            var p = depth > 6 ? null : r.Get();
            if (p is SquadronProducer s) return WithoutSquadron(s.value[0], depth + 1);
            if (p is OddmentTableTemplateProducer o)
            {
                var t = new OddmentTableTemplateProducer(); foreach (var x in o.ToList()) t.Add(x.X, WithoutSquadron(x.Y, depth + 1));
                return Reference.Live<ITemplateProducer>(t);
            }
            if (p is ListTemplateProducer l)
            {
                var n = (ListTemplateProducer)l.Clone(); n.value = l.value.Select(x => WithoutSquadron(x, depth + 1)).ToList();
                return Reference.Live<ITemplateProducer>(n);
            }
            return r;
        }

        /// <summary>Create a geoscape mission from a definition file (path under data/strategy/mission_definitions, no extension).
        /// Works for definitions that don't need a UFO (terror, abduction, capture_resources, eliminate_vip...) and for crash sites (UnpackUfo).</summary>
        public static Entity Create(World w, string definition)
        {
            var before = new HashSet<Entity>(OnMap(w));
            var def = AssetReference.Asset<MissionDefinition>(definition, GameScreens.Strategy).Get().Copy();
            if (CrewPick != null)
            {
                try { PickCrew(def, CrewPick); } finally { CrewPick = null; }
            }
            if (Daylight != null)
            {
                if (def is AlienGroundMissionDefinition g) g.TimeOfDay = Daylight; else throw new UsageException("daylight: not a ground mission");
                L.Info("MISSION", "time of day: " + Daylight.value); Daylight = null;
            }
            if (Landscape != null)
            {
                if (def is AlienGroundMissionDefinition g) g.Biome = new Biome { value = Landscape }; else throw new UsageException("landscape: not a ground mission");
                L.Info("MISSION", "landscape: " + Landscape); Landscape = null;
            }
            UnpackUfo(def);
            def.Initialize(w);
            Entity m = def.CreateInstance(w, Reference.Live(def), Optional<Entity>.None);
            m.Mission().Start();
            return m;
        }

        internal const string AWAY = "dropship is not at base";
        /// <summary>Dropships standing at a player base, each with its base.</summary>
        internal static List<(Entity ship, Entity home)> Dropships(World w, out string why)
        {
            why = "no dropship at any base"; var l = new List<(Entity, Entity)>();
            foreach (Entity b in w.GetSystem<GeoBaseSystem>().GetAliveGeoBases().ToList())
                foreach (Entity ship in w.GetSystem<StrikeTeamSystem>().GetDefaultStrikeTeamsForGeoBase(b))
                {
                    if (!ship.HasDropshipIdentifier() || ship.DropshipIdentifier().Is(DropshipIdentifier.None())) continue;
                    if (ship.IsInAircraftStateMachine(AircraftStateMachineComponent.States.Grounded)) l.Add((ship, b)); else why = AWAY;
                }
            return l;
        }

        /// <summary>First dropship standing at a player base, crew topped up with available soldiers (not after `seat` or `unseat`).</summary>
        public static Entity ReadyDropship(World w, out string why)
        {
            var sts = w.GetSystem<StrikeTeamSystem>();
            foreach (var (ship, b) in Dropships(w, out why))
            {
                var free = HomeCrew.Fixed ? new List<Entity>() : sts.GetAvailableActorsForStrikeTeamsAtGeoBase(b, new List<Entity> { ship }, true, true).Where(a => !a.HasAssignedStrikeTeamSlot()).ToList();
                foreach (Entity slot in StrikeTeamSystem.GetStrikeTeamSlots(ship).ToList())
                {
                    if (slot.HasAssignedStrikeTeamMember()) continue;
                    Entity a = free.FirstOrDefault(x => sts.CanAssignActorToStrikeTeamSlot(ship, slot, x));
                    if (a == null) break;
                    free.Remove(a);
                    sts.AssignActorToStrikeTeamSlot(a, slot, b, MainBaseSlots.Stores(), true, true);
                }
                if (StrikeTeamSystem.GetMembersOfStrikeTeam(ship).Any()) { why = null; return ship; }
                why = "no soldiers available";
            }
            return null;
        }

        /// <summary>
        /// Fly-free launch: puts the strike team of the first ready dropship into the mission at once (same call the "Start mission" button makes).
        /// Afterwards the dropship is in the air at its base position and lands by itself. Returns the reason on failure, null when started.
        /// </summary>
        public static string Launch(World w, Entity geoMission)
        {
            if (!geoMission.Mission().DefinitionIs<AlienGroundMissionDefinition>()) return "'" + geoMission.Mission().GetRawDefinition() + "' is not a ground mission";
            Entity ship = ReadyDropship(w, out string why);
            if (ship == null) return why;
            var sys = w.GetSystem<XenonautSquadronSystem>();
            Entity squad = sys.CreateXenonautSquadron(ship.Position(), new List<Entity> { ship });
            var m = AccessTools.Method(typeof(XenonautSquadronSystem), "OnStartGCMission");
            if (m == null) return "XenonautSquadronSystem.OnStartGCMission not found";
            LaunchError = null;
            w.QueueTask(delegate
            {
                try { m.Invoke(null, new object[] { squad, geoMission }); }
                catch (Exception e) { LaunchError = (e.InnerException ?? e).Message; L.Ex("MISSION launch", e); }
            });
            L.Info("MISSION", "launching '" + geoMission.Mission().GetRawDefinition() + "' with " + StrikeTeamSystem.GetMembersOfStrikeTeam(ship).Count() + " unit(s)");
            return null;
        }

        /// <summary>
        /// Launch with the mission's own team (teleporter of the UOO and of the endgame, 20 and 24 seats) as the launch button does:
        /// AlienGroundMission.OnAssign fills it out of everybody at the base, OnLaunchPhase2 starts it without a flight.
        /// </summary>
        public static string LaunchTeam(World w, Entity geoMission)
        {
            var with = geoMission.Mission().As<IMissionWithCustomStrikeTeam>();
            if (with == null || !with.CustomStrikeTeam.IsSet) return "'" + geoMission.Mission().GetRawDefinition() + "' has no team of its own";
            Entity team = with.CustomStrikeTeam.Value, home = Game.FirstBase(w);
            AlienGroundMission.CustomStrikeTeam.SetTargetGeoBaseAndAssignActors(geoMission, home);
            int n = StrikeTeamSystem.GetMembersOfStrikeTeam(team).Count(), seats = StrikeTeamSystem.GetStrikeTeamSlots(team).Count();
            if (n == 0) return "nobody at home for the team";
            var def = geoMission.Mission().GetDefinition<AlienGroundMissionDefinition>();
            var after = (Action<Entity>)Delegate.CreateDelegate(typeof(Action<Entity>), AccessTools.Method(typeof(AlienGroundMission), "OnPostAllCombatMissions"));
            LaunchError = null;
            w.QueueTask(delegate
            {
                try
                {
                    StrikeTeamSystem.LaunchStrikeTeam(team);
                    GroundCombatMission.Start(team, geoMission, false, after, def.SkipCombatResults.GetOr(false), def.SkipPostGCAutoSave.GetOr(false));
                }
                catch (Exception e) { LaunchError = (e.InnerException ?? e).Message; L.Ex("MISSION launch", e); }
            });
            L.Info("MISSION", "launching '" + geoMission.Mission().GetRawDefinition() + "' with its own team, " + n + " of " + seats + " seats taken");
            return null;
        }

        /// <summary>False for map markers built as missions (World's signals): nobody is on their map, so they end on the first turn.</summary>
        private static bool HasParticipants(Entity m)
        {
            try { return !(m.Mission().GetRawDefinition() is AlienGroundMissionDefinition d) || d.Participants.IsSet; } catch { return true; }
        }

        /// <summary>"next" = the first mission on the map, else a new default one. Otherwise a regex over missions on the map, then over definition files.</summary>
        public static string LaunchByName(World w, string what, bool team = false)
        {
            var map = OnMap(w);
            Entity m;
            if (string.IsNullOrEmpty(what) || what == "next") m = map.FirstOrDefault(HasParticipants) ?? Create(w, DEFAULT);
            else
            {
                var re = Commands.Rx(what);
                m = map.FirstOrDefault(x => re.IsMatch(x.Mission().GetRawDefinition().ToString()) || re.IsMatch(x.Mission().value.DefinitionType.Name));
                if (m == null)
                {
                    // only what a strike team can enter: "terror" must not pick air_terror
                    var d = Definitions().Where(x => re.IsMatch(DefName(x)) && Launchable(x)).Select(DefName).FirstOrDefault();
                    if (d == null) return "no mission on the map and no ground mission definition matches '" + what + "'";
                    m = Create(w, d);
                }
            }
            return team ? LaunchTeam(w, m) : Launch(w, m);
        }
    }
}
