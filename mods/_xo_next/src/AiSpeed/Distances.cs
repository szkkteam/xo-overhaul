using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Utils;
using Assets.Common.Util.Datastructures;
using Common.AI.General;
using Common.Boards;
using HarmonyLib;
using Xenonauts.Common.Assets.Identifiers;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.GroundCombat.AI;
using Xenonauts.GroundCombat.AI.Layers;
using Xenonauts.GroundCombat.Boards.Natures;
using Xenonauts.GroundCombat.Systems.AI;
using Xenonauts.GroundCombat.Utils;

namespace XoOverhaul.AiSpeed
{
    // How many steps each tile is from the nearest enemy, the nearest friend, the unit itself (EnemyDistance, ArmedEnemyDistance, AlliesNotMeDistance,
    // AllyDistance, UnitDistance). The game spreads from the starting tiles through its general path search, with several objects for every step.
    // Every step costs 1 there, so the value of a tile is the least number of steps, whatever the order; a plain queue finds the same.
    public static class Distances
    {
        internal static readonly Part Part = new Part("distance");
        private static readonly AccessTools.FieldRef<GroupDistanceLayer, ContextLayer> Context = AccessTools.FieldRefAccess<GroupDistanceLayer, ContextLayer>("_context");
        private static readonly AccessTools.FieldRef<GroupDistanceLayer, AIBlackboardSystem> Blackboard = AccessTools.FieldRefAccess<GroupDistanceLayer, AIBlackboardSystem>("_blackboard");

        private static int[] _queue = new int[0], _seen = new int[0];
        private static int _mark;

        internal static void Forget() { _queue = _seen = new int[0]; _mark = 0; }

        // GroupDistanceLayer.CalculateUnitDistance line by line, only the search is ours.
        public static bool Group(GroupDistanceLayer __instance, Entity playingPlayer, bool enemies, bool filterOutUnarmed, Optional<Entity> includeCombatant, Optional<Entity> excludeCombatant, float valueLimit) =>
            Part.Run(__instance, () =>
            {
                if (valueLimit <= 0) return false; // means "no limit" there, nobody asks for it
                foreach (var map in __instance.Data) map.Reset(valueLimit);
                var context = Context(__instance);
                var units = new HashSet<Entity>(enemies ? context.Enemies : context.Allies);
                if (includeCombatant.IsSet) units.Add(includeCombatant.Value);
                if (excludeCombatant.IsSet) units.Remove(excludeCombatant.Value);
                if (filterOutUnarmed) units.RemoveWhere(c => c.HasRank() && c.Rank().Equals(Rank.Civilian()));
                units.RemoveWhere(c => !c.IsCombatantConscious() || !c.HasAddress() || !c.IsMemberOfOnBoard());
                if (units.Count == 0) return true;
                var blackboard = Blackboard(__instance);
                var at = new HashSet<Address>(units.Select(u => enemies ? blackboard.GetBelievedAddress(playingPlayer, u) : u.Address().value)).ToList();
                if (!Spread(__instance.Board, __instance.Data, at.Select(a => new BoardLocation(a)).ToList(), true, valueLimit)) return false;
                foreach (var a in at) __instance.SetData(a, 0);
                return true;
            });

        public static void GroupDone(GroupDistanceLayer __instance) => Part.Compare(__instance);

        // UnitDistanceLayer.UpdateUnitDistanceValues: from one unit, on its own floor, without a limit; -1 = no way there.
        public static bool Unit(UnitDistanceLayer __instance, Entity actor) =>
            Part.Run(__instance, () =>
            {
                foreach (var map in __instance.Data) map.Reset(-1);
                return Spread(__instance.Board, __instance.Data, new List<BoardLocation> { new BoardLocation(actor.Address().value) }, false, float.MaxValue);
            });

        public static void UnitDone(UnitDistanceLayer __instance) => Part.Compare(__instance);

        // Writes the steps from the nearest of `from` into every tile it reaches with at most `most` steps, doors count as open. Of the starting tiles
        // only the first gets its 0, as in the game. False = the game would do something odd with these, let it.
        internal static bool Spread(Board board, List<MatrixMap> maps, List<BoardLocation> from, bool stairs, float most)
        {
            var p = board.BoardParam;
            var way = board.AccessRawNatureCacheSegment<Pathing>();
            int width = p.widthInTiles, floor = p.tilesPerFloor, floors = maps.Count, row = p.width, storey = p.slotsPerFloor;
            const int STOP = (int)Pathing.Impassable, DOOR = (int)Pathing.Interactable, WALK = (int)Pathing.Walkable;
            if (_seen.Length != floor * floors) { _seen = new int[floor * floors]; _queue = new int[floor * floors]; _mark = 0; }
            int mark = ++_mark, tail = 0;
            foreach (var s in from)
            {
                if (s.floor < 0 || s.floor >= floors || s.tileIndex < 0 || s.tileIndex >= floor) return false;
                int i = s.floor * floor + s.tileIndex;
                if (_seen[i] == mark) return false; // two on one tile: the game throws there
                _seen[i] = mark; _queue[tail++] = i;
            }
            maps[from[0].floor][from[0].tileIndex] = 0;
            for (int head = 0, end = tail, steps = 1; head < tail && steps <= most; steps++, end = tail)
                for (; head < end; head++)
                {
                    int i = _queue[head], f = i / floor, t = i % floor, x = t % width, y = t / width, slot = f * storey + (2 * y + 1) * row + 2 * x + 1;
                    float[] map = maps[f].Matrix;
                    for (int dy = -1; dy <= 1; dy++)
                    {
                        if (y + dy < 0 || (y + dy) * width >= floor) continue;
                        for (int dx = -1; dx <= 1; dx++)
                        {
                            if (dx == 0 && dy == 0 || x + dx < 0 || x + dx >= width) continue;
                            int n = i + dy * width + dx;
                            if (_seen[n] == mark) continue;
                            int over = way[slot + dy * row + dx];
                            if ((over & STOP) != 0 && (over & DOOR) == 0 || (way[slot + 2 * (dy * row + dx)] & STOP) != 0) continue;
                            _seen[n] = mark; _queue[tail++] = n; map[t + dy * width + dx] = steps;
                        }
                    }
                    if (!stairs) continue;
                    for (int d = -1; d <= 1; d += 2)
                    {
                        if (f + d < 0 || f + d >= floors) continue;
                        int n = i + d * floor, to = slot + d * storey;
                        if (_seen[n] == mark || ((way[slot] | way[to]) & STOP) != 0 && (way[Math.Max(slot, to)] & WALK) == 0) continue;
                        _seen[n] = mark; _queue[tail++] = n; maps[f + d][t] = steps;
                    }
                }
            return true;
        }
    }
}
