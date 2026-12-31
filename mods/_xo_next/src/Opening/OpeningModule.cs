using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using Artitas;
using Artitas.Events;
using Artitas.Systems;
using Artitas.Utils;
using Common.Boards;
using Common.Boards.System;
using Common.Components;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.Mechanics.Factions;
using HarmonyLib;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Systems;
using Xenonauts.Common.Events;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Boards.Natures;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Abilities.Shoot;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Systems.AI;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.Strategy.Data.Missions;
using XoOverhaul.Tactics;
using XoOverhaul.Tactics.Plan;
using Rules = XoOverhaul.Tactics.Plan.Opening;

namespace XoOverhaul.Opening
{
    // Where the enemies stand when a mission begins (Tactics/Plan/Opening.cs has the rules). The game has placed everybody; before the first turn those without a post of their own
    // go to places out of the squad's first reach, in groups and in cover. Only for a new mission, never for a loaded one. Number, gear and values stay as they are.
    internal sealed class OpeningModule : IModule
    {
        internal static readonly HashSet<int> Placed = new HashSet<int>(); // of this mission; not saved: after loading in round 1 they patrol as the game says

        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            harmony.Patch(AccessTools.DeclaredMethod(typeof(GroundCombatInitialization), nameof(GroundCombatInitialization.PopulateLevel)) ?? throw new MissingMethodException(nameof(GroundCombatInitialization), nameof(GroundCombatInitialization.PopulateLevel)),
                postfix: new HarmonyMethod(typeof(OpeningModule), nameof(Populated)));
            harmony.Patch(AccessTools.DeclaredMethod(typeof(GCAISystem), "FindAllAttacks") ?? throw new MissingMethodException(nameof(GCAISystem), "FindAllAttacks"), postfix: new HarmonyMethod(typeof(OpeningModule), nameof(Shots)) { priority = Priority.First });
            // Before the turn order of the tactics, and also without them.
            harmony.Patch(AccessTools.DeclaredMethod(typeof(GCAISystem), nameof(GCAISystem.GetUnits)) ?? throw new MissingMethodException(nameof(GCAISystem), nameof(GCAISystem.GetUnits)), postfix: new HarmonyMethod(typeof(OpeningModule), nameof(ReadyPostfix)) { priority = Priority.First });
            return "3/3 hooks";
        }

        public static void ReadyPostfix(ref IEnumerable<Entity> __result) => __result = Ready(__result);

        // The first round belongs to getting ready: who has been placed takes no turn in it, whomever else he has noticed (local soldiers, civilians), unless one of ours has him in sight or somebody has hurt him.
        // He still shoots at whoever walks into his view. Asked before every single turn, so who comes into sight during it acts after all.
        internal static IEnumerable<Entity> Ready(IEnumerable<Entity> units)
        {
            if (Placed.Count == 0 && _staged.Count == 0) return units;
            try
            {
                var all = units.ToList(); var world = all.FirstOrDefault(u => Placed.Contains(u.ID) || _staged.ContainsKey(u.ID))?.World;
                if (world == null || world.GetMission().Rounds().Value > 1) return all;
                all.RemoveAll(u => Busy(u) && !OnPrey(u));
                var seen = new HashSet<Entity>((world.GetPlayer(XenonautsConstants.Players.XENONAUT)?.Controlling() ?? Enumerable.Empty<Entity>()).Where(m => m.IsCombatantConscious() && m.HasVisibleCombatants()).SelectMany(m => m.VisibleCombatants().value));
                return all.Where(u => !Placed.Contains(u.ID) || seen.Contains(u) || u.HitPoints().Value < u.HitPoints().Maximum).ToList();
            }
            catch (Exception e) { Overhaul.ErrorOnce("opening.Ready", e); return units; }
        }

        internal static string Moves = ""; // for the test report: who went from where to where

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world) 
        {
            Placed.Clear(); _staged.Clear(); _world = null; Fired = false;
            if (section == IContentPackLifecycle.Section.GroundCombat) world.RegisterSystem<FirstShot>();
        }
        public void Stop() { Placed.Clear(); _staged.Clear(); _world = null; Fired = false; } // the tactics ask Busy, also when this is off

        public static void Populated(GCParameters gcp, World world)
        {
            try
            {
                string kind = gcp.gcStateConfig?.objectiveConfig?.GetType().Name ?? "none", map = gcp.gcStateConfig?.ResolvedMap?.ToString() ?? "", why = Leave(gcp, map);
                string text = why ?? Run(world, false, Environment.TickCount & 0xFFFFF, gcp.gcStateConfig?.objectiveConfig);
                Overhaul.Log.Error($"[xo] opening: {kind}, {map.Split('/').Last()}: {text}");
            }
            catch (Exception e) { Overhaul.ErrorOnce("opening", e); } // then everybody stands where the game has put him
        }

        // Missions that are made of who stands where: waves, our own base, the end of the game, an ambush.
        // What they are doing when the squad arrives: the places it happens at, nearest first. Nobody is added for it.
        private static (string Name, List<Tile> Goals, bool Prey) Story(World world, Board board, object goal)
        {
            List<Tile> At(IEnumerable<Entity> all) => all.Where(e => e != null && (e.HasAddress() || e.HasTransformation())).Select(e => TacticsSystem.TileOf(OpeningModule.At(e, board))).Distinct().ToList();
            IEnumerable<Entity> Of(XenonautsConstants.Players side) => world.GetPlayer(side)?.Controlling() ?? Enumerable.Empty<Entity>();
            var targets = At(world.FindGroup<MissionTargetGroup>());
            if (goal is AbductionObjectiveConfig) return ("at the tubes", targets, false);
            if (goal is TerrorObjectiveConfig) return ("hunting civilians", At(Of(XenonautsConstants.Players.LOCAL_FORCES).Where(e => e.HasRank() && e.Rank().Equals(Rank.Civilian()))), true);
            if (goal is UFOObjectiveConfig) return (goal is CrashSiteObjectiveConfig ? "round the wreck" : "at the ship", Terrain.HomeTiles(world), false);
            if (goal is VipObjectiveConfig) return ("at the prisoner", At(Of(XenonautsConstants.Players.FRIENDLY_VIP).Concat(Of(XenonautsConstants.Players.ENEMY_VIP))), false);
            // Nothing to be found on the map: a patrol passes by, as near to its beat as the squad can see.
            return targets.Count > 0 ? ("at the target", targets, false) : ("on patrol", At(Of(XenonautsConstants.Players.ALIEN)), false);
        }

        // Who is part of a scene. In the first round they are busy: no turn, or in a town they go on hunting civilians and fire at none of ours,
        // until one of ours has fired. They still shoot at whoever walks into their view.
        private static readonly Dictionary<int, bool> _staged = new Dictionary<int, bool>();
        private static World _world;

        internal static bool Busy(Entity unit) => unit != null && _staged.ContainsKey(unit.ID) && ReferenceEquals(unit.World, _world) && First;

        private static bool OnPrey(Entity unit) => _staged.TryGetValue(unit.ID, out bool prey) && prey;

        // The first round is for getting ready, for everybody: also who has a post of his own opens fire only when one of ours has (crash site test of 2026-12-29: a guard shot a man in the dropship).
        internal static bool Fired; // one of ours has shot, struck or thrown something in this mission
        private static bool First => _world != null && _world.GetMission().Rounds().Value <= 1 && !Fired;

        private static bool Enemy(Entity side) => TacticsSystem.IsAlien(side) || side != null && side.Name().Equals(XenonautsConstants.Players.ENEMY_VIP);

        // Loaded in the first round (the game saves on its own at the start of a turn): it stays quiet as before. Who was part of a scene is not saved, so they all count as placed.
        internal static void Loaded(World world)
        {
            var start = world.GetMission()?.GCStateConfiguration()?.value; if (_world != null || start == null || world.GetMission().Rounds().Value > 1) return;
            string map = start.ResolvedMap?.ToString() ?? ""; if (Stays(start.objectiveConfig, map) || map.IndexOf("tutorial", StringComparison.OrdinalIgnoreCase) >= 0) return;
            var foes = Units(world, XenonautsConstants.Players.ALIEN); _world = world;
            Fired = !(start.objectiveConfig is UFOObjectiveConfig) && foes.Any(f => f.Who.HitPoints().Value < f.Who.HitPoints().Maximum); // the shooting had begun; who has come down with his ship is hurt from the start
            foreach (var f in foes) if (Post(world, f.Who, f.At) == null) Placed.Add(f.Who.ID);
            Overhaul.Log.Error($"[xo] opening: loaded in round 1, {(Fired ? "the shooting has begun" : $"quiet as before, {Placed.Count} of {foes.Count} wait")}");
        }

        public static void Shots(Entity attacker, ref IEnumerable<BaseConflict> __result)
        {
            if (_world == null) return;
            try
            {
                if (!ReferenceEquals(attacker?.World, _world) || !Enemy(attacker.Controller()?.Value) || !First) return; // reaction fire does not ask here
                __result = __result.Where(c => c.Target == null || !(c.Target.HasController() && c.Target.Controller().Value.IsMemberOfLocalPlayers())).ToList();
            }
            catch (Exception e) { Overhaul.ErrorOnce("opening.Shots", e); }
        }

        private static string Leave(GCParameters gcp, string map)
        {
            return gcp is StrategyToGCMissionStartParameters && !Stays(gcp.gcStateConfig?.objectiveConfig, map) ? null : "left as it is";
        }

        private static bool Stays(object goal, string map) => goal is WaveDefenseObjectiveConfig || goal is BaseAttackObjectiveConfig || goal is EndGameObjectiveConfig || map.IndexOf("ambush", StringComparison.OrdinalIgnoreCase) >= 0;

        internal static string Run(World world, bool look, int seed, object goal = null)
        {
            var clock = Stopwatch.StartNew(); var board = world.GetSystem<BoardSystem>().Board; var land = Terrain.Read(world);
            var men = Units(world, XenonautsConstants.Players.XENONAUT); var foes = Units(world, XenonautsConstants.Players.ALIEN);
            if (men.Count == 0 || foes.Count == 0) return "nobody to place";
            var soldiers = men.Where(m => !TacticsSystem.IsMachine(m.Who)).DefaultIfEmpty(men[0]).ToList();
            int walk = (int)Math.Max(0, soldiers.Max(m => m.Who.TimeUnits().Maximum) - Rules.SHOT);
            var others = new HashSet<Tile>(world.FindGroup<CombatantsGroup>().Where(e => e.IsCombatantConscious() && foes.All(f => f.Who != e)).Select(e => TacticsSystem.TileOf(At(e, board))));
            Address Of(Tile t) => new Address(t.Floor, 2 * t.X + 1, 2 * t.Y + 1, board.BoardParam);
            var known = new Dictionary<Tile, bool>();
            bool Free(Tile t)
            {
                if (known.TryGetValue(t, out bool yes)) return yes;
                var a = Of(t);
                return known[t] = land.Has(t) && !others.Contains(t) && a.isValid && board.IsAnySet(a, Pathing.Walkable) && !board.IsAnySet(a, Pathing.BlockingIfNotCrushable) && !board.IsAnySet(a, Pathing.DontStop) && !board.IsAnySet(a, Meta.DisallowSpawn);
            }
            float Walls(Tile t, int k)
            {
                var side = Of(t) + Direction.COMPASS[k].ToBoardSpace(); if (!side.isValid) return 0;
                int c = board.AccessRawNatureCacheSegment<Cover>()[side.id]; return (c & (int)Cover.FullCover) != 0 ? 1 : (c & (int)Cover.HalfCover) != 0 ? 0.5f : 0;
            }
            var starters = foes.Select(f => new Starter { Id = f.Who.ID, At = f.At, Fixed = Post(world, f.Who, f.At) != null }).ToList();
            var dice = new System.Random(seed); var squad = men.Select(m => m.At).Distinct().ToList(); var scenes = new List<Rules.Scene>(); goal ??= world.GetMission()?.GCStateConfiguration()?.value?.objectiveConfig;
            var eyes = men.Where(m => m.Who.HasVisionRange() && m.Who.HasVisionAngle() && m.Who.HasTransformation()).Select(m => (m.At, Ahead: m.Who.Transformation().rotation * Vector3.forward, Range: m.Who.VisionRange().Value, Angle: m.Who.VisionAngle().Value)).ToList();
            int View(Tile t) => eyes.Count(m => Terrain.InView(m.At, m.Ahead, m.Range, m.Angle, t));
            // Three to five of them, two scenes when there are many; at least two thirds of the free ones stay out of sight.
            var story = Story(world, board, goal); int able = starters.Count(s => !s.Fixed);
            if (goal is AlienBaseObjectiveConfig) story.Goals.Clear(); // inside a base everybody has his post
            for (int n = 0; n < (able >= 16 ? 2 : 1) && story.Goals.Count > 0; n++)
            {
                int size = Math.Min(dice.Next(3, 6), able / (able >= 16 ? 6 : 3)); if (size < 2) break;
                // Before their eyes as they stand; when there is no room (they look at a wall, or it is night), where they would see it once they look round.
                var before = scenes.Select(s => s.At).ToList(); var scene = Rules.Stage(starters, story.Goals, squad, land, Free, Walls, dice, size, before, View) ?? (n == 0 ? Rules.Stage(starters, story.Goals, squad, land, Free, Walls, dice, size, before) : null); if (scene == null) break;
                scenes.Add(scene); foreach (var p in scene.Posts) { var s = starters.First(x => x.Id == p.Key); s.At = p.Value.At; s.Fixed = true; }
            }
            var staged = scenes.SelectMany(s => s.Posts).ToDictionary(p => p.Key, p => p.Value);
            var goals = goal is AbductionObjectiveConfig || goal is TerrorObjectiveConfig ? story.Goals.Where(g => scenes.All(s => s.At.To(g) > 12)).ToList() : null; // these are all over the map
            var result = Rules.Arrange(starters, squad, walk, land, Free, Walls, dice, goals); foreach (var p in staged) result.Posts[p.Key] = p.Value;
            string posts = string.Join(", ", foes.GroupBy(f => Post(world, f.Who, f.At) ?? "free").OrderByDescending(g => g.Count()).Select(g => $"{g.Count()} {g.Key}"));
            string play = scenes.Count == 0 ? $"no scene ({story.Name}, {story.Goals.Count} places)" : $"{story.Name}: " + string.Join(" and ", scenes.Select(s => $"{s.Posts.Count} at {s.At}, {s.Posts.Values.Count(p => View(p.At) > 0)} in view, {s.At.To(s.Goal):0} from it, {men.Min(m => m.At.To(s.At)):0} from us"));
            string text = $"{play}; {men.Count} of ours, {foes.Count} enemies ({posts}); in reach of our first round {result.Exposed}, with a post {result.Fixed}; walk {walk}";
            if (look) return text + $"; together {Together(foes.Select(f => f.At))}; nearest {foes.Min(f => men.Min(m => m.At.To(f.At))):0}; {clock.ElapsedMilliseconds} ms";
            var regions = world.FindGroup<SpawnPointsGroup>().Where(r => r.HasAddress() && r.SpawnPoint() != null && r.SpawnPoint().Target.Equals(SpawnTarget.GENERAL)).ToList();
            Placed.Clear(); _staged.Clear(); _world = world; Fired = false; foreach (int id in staged.Keys) _staged[id] = story.Prey; // true: they go on hunting
            Moves = string.Join(", ", foes.Select(f => $"#{f.Who.ID} {f.At}{(result.Posts.TryGetValue(f.Who.ID, out var p) ? " > " + p.At : " stays")}"));
            foreach (var f in foes)
            {
                if (!staged.ContainsKey(f.Who.ID) && !starters.First(s => s.Id == f.Who.ID).Fixed) Placed.Add(f.Who.ID); // who found no better place gets ready where he is
                if (!result.Posts.TryGetValue(f.Who.ID, out var post)) continue;
                var at = Of(post.At); var to = Of(post.Look).position - at.position; to.y = 0;
                f.Who.AddTransformation(at.position + board.GetTotalMaxOffsetVector3(at), Direction.Construct(to.normalized).ToRotationAroundUp(), f.Who.Transformation().localScale);
                if (f.Who.HasAddress() && !f.Who.Address().value.Equals(at)) f.Who.AddAddress(at);
                // His patrol begins at the place next to him, not where the game had put him.
                var near = regions.OrderBy(r => TacticsSystem.TileOf(r.Address().value).To(post.At)).FirstOrDefault();
                if (near != null && f.Who.HasOriginalSpawnPoint()) f.Who.AddOriginalSpawnPoint(near, f.Who.OriginalSpawnPoint().Restrictions);
            }
            var now = foes.Select(f => result.Posts.TryGetValue(f.Who.ID, out var p) ? p.At : f.At).ToList();
            return text + $" -> {result.Still}{(result.Reach < walk ? $" (counted with {result.Reach})" : "")}; {result.Text}; together {Together(foes.Select(f => f.At))} -> {Together(now)}; nearest {foes.Min(f => men.Min(m => m.At.To(f.At))):0} -> {now.Min(t => men.Min(m => m.At.To(t))):0}; {clock.ElapsedMilliseconds} ms";
        }

        private static int Together(IEnumerable<Tile> all) { var l = all.ToList(); return l.Count(a => l.Count(b => a.To(b) <= 12) >= 3); }

        private static List<(Entity Who, Tile At)> Units(World world, XenonautsConstants.Players side)
        {
            var board = world.GetSystem<BoardSystem>().Board;
            return (world.GetPlayer(side)?.Controlling() ?? Enumerable.Empty<Entity>()).Where(e => e.IsMemberOfCombatants() && e.IsCombatantConscious()).OrderBy(e => e.ID).Select(e => (e, TacticsSystem.TileOf(At(e, board)))).ToList();
        }

        // Before the first turn the board may not have given him an address yet.
        private static Address At(Entity e, Board board) => e.HasAddress() ? e.Address().value : new Address(e.Transformation().position, board.BoardParam);

        // Why he stays; null = he has only been put somewhere.
        private static string Post(World world, Entity e, Tile at)
        {
            var region = e.HasOriginalSpawnPoint() ? e.OriginalSpawnPoint().SpawnRegion : null; var target = region?.SpawnPoint()?.Target;
            if (target == null || !target.Equals(SpawnTarget.GENERAL)) return target?.value ?? "no place";
            if (Terrain.IsHome(world, at)) return "in the ship";
            if (e.HasGCCombatantMeta() && !e.GCCombatantMeta().CanMove()) return "cannot move";
            if (e.HasAIObjectives() && e.AIObjectives().Count > 0) return "objective";
            return e.HasFootprintProfile() && e.FootprintProfile().Count() > 1 ? "big" : null;
        }
    }

    // The computer's attacks are counted by the game, the player's are not: so listen for them.
    public sealed class FirstShot : EventSystem
    {
        private static void By(BaseConflict c)
        {
            try { if (!OpeningModule.Fired && Strikes.Tools.IsOurs(c?.Attacker)) OpeningModule.Fired = true; }
            catch (Exception e) { Overhaul.ErrorOnce("opening.FirstShot", e); }
        }
        [Subscriber] public void OnShots(ShotSequenceStartReport r) => By(r.Conflict);
        [Subscriber] public void OnMelee(MeleeStartedEvent r) => By(r.Conflict);
        [Subscriber] public void OnBlast(ShockwaveStartReport r) { if (r.Conflict?.AbilitySource == null || !Steer.IsSmoke(r.Conflict.AbilitySource)) By(r.Conflict); } // smoke is for getting ready
        [Subscriber] public void OnLoaded(PostLoadGameReport r) { try { OpeningModule.Loaded(World); } catch (Exception e) { Overhaul.ErrorOnce("opening.Loaded", e); } }
    }
}
