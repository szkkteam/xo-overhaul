using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Common.Boards;
using Common.Components;
using Common.Content.DataStructures;
using Common.Mechanics.Factions;
using Common.Content.Lifecycle;
using HarmonyLib;
using Xenonauts;
using Xenonauts.Common.Assets.Identifiers;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Systems;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Boards.Natures;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Utils;
using XoOverhaul.Tactics;
using XoOverhaul.Tactics.Plan;

namespace XoOverhaul.SpawnOrder
{
    // How many enemies are on the map when a mission begins: the crew of the crew files times the player's choice (Options, enemies), and by chance up to 40 % more
    // (Options, extra), every number between equally likely (order of 2026-12-29). Only ordinary soldiers are added or left out. (Numbers)
    // And everybody gets a place: the game leaves out whoever finds no free tile in the spawn regions of the map (12 of 30 on ambush_tropical_1).
    // Reinforcements follow the player's choice, without the dice; whom the Caller calls was held back from the crew and is counted there.
    // Commanders and other special units are never doubled and never left out.
    internal sealed class MoreEnemiesModule : IModule
    {
        internal static float? Share; // for the test commands: this share of the most instead of the dice
        private static float Times => Options.Option.Crews[Options.Choices.Value(Options.Option.ENEMIES)];
        private static float Most => Options.Option.Dice[Options.Choices.Value(Options.Option.EXTRA)];
        internal static string Report = "";

        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            var target = AccessTools.DeclaredMethod(typeof(GroundCombatInitialization), "SpawnActorsForPlayer") ?? throw new MissingMethodException(nameof(GroundCombatInitialization), "SpawnActorsForPlayer");
            harmony.Patch(target, prefix: new HarmonyMethod(typeof(MoreEnemiesModule), nameof(Before)) { priority = Priority.First + 100 }, // before the Caller holds somebody back
                postfix: new HarmonyMethod(typeof(MoreEnemiesModule), nameof(After)) { priority = Priority.Last - 100 });
            harmony.Patch(AccessTools.DeclaredMethod(typeof(GroundCombatInitialization), nameof(GroundCombatInitialization.PopulateLevel)) ?? throw new MissingMethodException(nameof(GroundCombatInitialization), nameof(GroundCombatInitialization.PopulateLevel)),
                prefix: new HarmonyMethod(typeof(MoreEnemiesModule), nameof(Whose)));
            return $"2/2 hooks, {Times:0.##} times the plain game, up to {Most * 100:0} % more";
        }

        private static bool _done, _campaign;
        public static void Whose(GCParameters gcp) => _campaign = gcp is StrategyToGCMissionStartParameters; // the tutorial moves its actors by a script: nobody else belongs there
        public void OnWorldCreate(IContentPackLifecycle.Section section, World world) { _done = false; }
        public void Stop() { }

        private static readonly HashSet<string> Ordinary = new HashSet<string>(StringComparer.OrdinalIgnoreCase) { "soldier", "noncom", "warrior", "guard", "elite", "sniper" };
        private static readonly HashSet<string> Never = new HashSet<string>(StringComparer.OrdinalIgnoreCase) { "eternal", "spawner", "mechanical" };

        public static void Before(World world, Entity player, ref IEnumerable<CombatantConfig> units, Board board, List<GroundCombatInitialization.SpawnRegionAllotment> spawnRegions,
            GroundCombatInitialization.GenerateSpawnPointRestrictions spawnRequirements, out bool __state)
        {
            __state = false;
            try
            {
                // Once in a mission, and only the crew that is there from the start: reinforcements ask with other rules for their places.
                if (spawnRequirements?.Method.Name == "StrictSpawnRequirements" && player.Name().Equals(XenonautsConstants.Players.ALIEN)) { units = Wave(world, units.ToList()); return; }
                if (_done || !_campaign || !player.Name().Equals(XenonautsConstants.Players.ALIEN) || spawnRequirements?.Method.Name != "FallbackSpawnRequirements") return;
                var list = units.ToList(); int n = list.Sum(u => u.quantity); if (n == 0) return;
                _done = __state = true;
                var dice = new Random(Guid.NewGuid().GetHashCode());
                list = Scale(list, Numbers.Crew(n, Times), dice); int crew = list.Sum(u => u.quantity);
                units = list = Scale(list, crew + Numbers.Extra(crew, Most, Math.Min(Share ?? dice.NextDouble(), 0.999999)), dice);
                int now = list.Sum(u => u.quantity), room = Room(world, board, spawnRegions, player, now);
                Report = $"{n} enemies ordered, {crew} at {Times:0.##}x, {now - crew} more by chance{(room < 0 ? "" : $", {room} places added")}";
                Overhaul.Log.Error("[xo] moreenemies: " + Report);
            }
            catch (Exception e) { Overhaul.ErrorOnce("moreenemies.Before", e); }
        }

        // The extra ones are copies of somebody the campaign knows. They have no counterpart there, like reinforcements, from whom the game takes this mark as well.
        public static void After(List<Entity> __result, bool __state)
        {
            if (!__state || __result == null) return;
            try
            {
                var known = new HashSet<Guid>(); int cut = 0;
                foreach (var e in __result) if (e.HasGUIDReference() && !known.Add(e.GUIDReference().value)) { e.RemoveGUIDReference(); cut++; }
                Report += $"; {__result.Count} on the map";
                Overhaul.Log.Error($"[xo] moreenemies: {__result.Count} on the map, {cut} without a counterpart in the campaign");
            }
            catch (Exception e) { Overhaul.ErrorOnce("moreenemies.After", e); }
        }

        // To so many, by adding copies of ordinary soldiers in the mixture of the crew or leaving some of them out.
        // The game takes the last one first, so the copies stand in front: when there is no room, a copy is left out.
        private static List<CombatantConfig> Scale(List<CombatantConfig> list, int wanted, Random dice, bool wave = false)
        {
            int n = list.Sum(u => u.quantity); if (n == wanted) return list;
            var ordinary = list.Where(u => MayDouble(u, !wave)).SelectMany(u => Enumerable.Repeat(u, u.quantity)).ToList(); if (ordinary.Count == 0) return list;
            if (wanted > n)
            {
                var extra = new List<CombatantConfig>();
                while (extra.Count < wanted - n) extra.AddRange(ordinary.OrderBy(_ => dice.Next()).Take(wanted - n - extra.Count));
                return extra.Select(u => One(u)).Concat(list).ToList();
            }
            var gone = ordinary.OrderBy(_ => dice.Next()).Take(n - wanted).GroupBy(u => u).ToDictionary(g => g.Key, g => g.Count());
            return list.Where(u => !gone.TryGetValue(u, out int all) || all < u.quantity).Select(u => gone.TryGetValue(u, out int some) ? One(u, u.quantity - some) : u).ToList();
        }

        private static IEnumerable<CombatantConfig> Wave(World world, List<CombatantConfig> list)
        {
            int n = list.Sum(u => u.quantity); if (n == 0 || world.GetSystem<CampaignLogicSystem>().IsTutorial) return list;
            var dice = new Random(Guid.NewGuid().GetHashCode());
            int wanted = Numbers.Wave(n, Times, dice.NextDouble()); if (wanted == n) return list;
            list = Scale(list, wanted, dice, true);
            Overhaul.Log.Error($"[xo] moreenemies: reinforcements, {n} ordered, {list.Sum(u => u.quantity)} at {Times:0.##}x");
            return list;
        }

        // An entry of its own: the Caller holds back entries, and with the same one twice he would take both (terror test of 2026-12-29, two men short).
        private static CombatantConfig One(CombatantConfig u, int quantity = 1) =>
            new CombatantConfig { Combatant = u.Combatant, Items = u.Items, quantity = quantity, archetype = u.archetype, spawnTarget = u.spawnTarget, patrolTarget = u.patrolTarget };

        private static bool MayDouble(CombatantConfig unit, bool spawners)
        {
            var t = unit.Combatant?.Get();
            return t != null && Ordinary.Contains(t.Get<Rank>()?.value ?? "") && !Never.Contains(t.Get<BodyIdentifierComponent>()?.species?.value ?? "") && !SpawnOrderHooks.IsCritical(unit, spawners);
        }

        // More places beside the ordinary ones, used only when those are full. -1 = there are enough.
        private const int WAY = 48, FAR = 14, NEAR = 8; // time units from an ordinary place; tiles from our men, and at least so many
        private static int Room(World world, Board board, List<GroundCombatInitialization.SpawnRegionAllotment> regions, Entity player, int needed)
        {
            var ask = new SpawnPointComponent { Player = (XenonautsConstants.Players)player.Name().value, Target = SpawnTarget.GENERAL };
            var own = regions.Where(r => r.SpawnPoint.Accepts(ask)).ToList(); int have = own.Where(r => r.SpawnPoint.Number > 0).Sum(r => Math.Min(r.SpawnPoint.Number - r.Spawned, r.RemainingOptions.Count));
            if (have >= needed) return -1;
            if (own.Count == 0) { ask.Target = SpawnTarget.ANY; own = regions.Where(r => r.SpawnPoint.Accepts(ask)).ToList(); } if (own.Count == 0) return 0;
            var land = Terrain.Read(world); var men = new HashSet<Tile>(); var taken = new HashSet<Tile>(); var us = new SpawnPointComponent { Player = XenonautsConstants.Players.XENONAUT };
            foreach (var r in regions)
                foreach (var a in r.SpawnRegion.Footprint().value) { var t = TacticsSystem.TileOf(a); taken.Add(t); if (r.SpawnPoint.Player != null && r.SpawnPoint.Player.Overlaps(us.Player)) men.Add(t); }
            foreach (var e in world.GetPlayer(XenonautsConstants.Players.XENONAUT)?.Controlling() ?? Enumerable.Empty<Entity>()) if (e.HasAddress()) men.Add(TacticsSystem.TileOf(e.Address().value));
            var added = new List<(Tile At, GroundCombatInitialization.SpawnRegionAllotment By, int Way)>();
            foreach (var r in own)
            {
                var from = r.SpawnRegion.Footprint().value.Select(TacticsSystem.TileOf).Distinct().ToList(); if (from.Count == 0) continue;
                foreach (var p in land.Costs(from, WAY)) if (p.Value > 0 && !taken.Contains(p.Key) && Free(board, p.Key)) added.Add((p.Key, r, p.Value));
            }
            float Off(Tile t) { float d = float.MaxValue; foreach (var m in men) d = Math.Min(d, m.To(t)); return d; }
            var places = new List<(Tile At, GroundCombatInitialization.SpawnRegionAllotment By)>(); var used = new HashSet<Tile>(); int missing = needed - have;
            var sorted = added.GroupBy(a => a.At).Select(g => g.OrderBy(a => a.Way).First()).Select(a => (a.At, a.By, a.Way, Off: Off(a.At))).Where(a => a.Off >= NEAR).OrderBy(a => a.Off >= FAR ? 0 : 1).ThenBy(a => a.Way).ThenBy(a => a.At.X).ThenBy(a => a.At.Y).ToList();
            foreach (int apart in new[] { 2, 1 }) // not shoulder to shoulder as long as there is room
                foreach (var a in sorted)
                {
                    if (places.Count >= missing + missing / 2) break;
                    if (used.Contains(a.At) || apart == 2 && used.Any(o => o.Floor == a.At.Floor && o.To(a.At) < 2)) continue;
                    used.Add(a.At); places.Add((a.At, a.By));
                }
            foreach (var g in places.GroupBy(p => p.By))
                regions.Add(new GroundCombatInitialization.SpawnRegionAllotment
                {
                    SpawnRegion = g.Key.SpawnRegion, SquadGuid = g.Key.SquadGuid, RemainingOptions = g.Select(p => Of(board, p.At)).ToList(),
                    SpawnPoint = new SpawnPointComponent { Player = g.Key.SpawnPoint.Player, Target = g.Key.SpawnPoint.Target, Number = 999, Facing = g.Key.SpawnPoint.Facing },
                });
            return places.Count;
        }

        private static Address Of(Board board, Tile t) => new Address(t.Floor, 2 * t.X + 1, 2 * t.Y + 1, board.BoardParam);

        // The game's own question for a tile of a spawn region.
        private static bool Free(Board board, Tile t)
        {
            var a = Of(board, t);
            return a.isValid && board.IsAnySet(a, Pathing.Walkable) && !board.IsAnySet(a, Pathing.Impassable | Pathing.Occupied) && !board.IsAnySet(a, Meta.DisallowSpawn) && !board.IsAnySet(a, GameLogic.EnvironmentEffect);
        }
    }
}
