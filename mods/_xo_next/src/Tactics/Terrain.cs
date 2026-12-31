using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using UnityEngine;
using Assets.Common.Util.Datastructures;
using Common.Boards;
using Common.Boards.DataStructures.Linecast;
using Common.Boards.System;
using Common.Datastructures;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.AI;
using Xenonauts.GroundCombat.Boards.Natures;
using Xenonauts.GroundCombat.Utils;
using XoOverhaul.Tactics.Plan;
using GroundCombat.Utils;

namespace XoOverhaul.Tactics
{
    // Walls and ways of the map for the planning. It reads the board only; the sight of a unit, the fog of war and the game's path search are never asked.
    internal static class Terrain
    {
        private static Board _board;
        private static List<MatrixMap> _steps;
        private static Tile? _ship;
        private static bool _warm;

        internal static void Forget() { _board = null; _los = null; _steps = null; _ship = null; _home = null; }

        private static HashSet<Tile> _home;

        // Inside the alien ship: the region for which the game's ShipInteriorLayer gives its points.
        internal static bool IsHome(World world, Tile at)
        {
            if (_home == null)
                using (var inside = world.FindRegionsAsAddressSet(GroundCombatConstants.TaxonomyConstants.REGION_META_LOGIC, "king_of_the_hill"))
                    _home = new HashSet<Tile>(inside.target.Select(TacticsSystem.TileOf));
            return _home.Contains(at);
        }

        internal static List<Tile> HomeTiles(World world) { IsHome(world, default); return _home.ToList(); }

        internal static Land Read(World world)
        {
            var board = world.GetSystem<BoardSystem>().Board;
            var p = board.BoardParam;
            if (!ReferenceEquals(board, _board))
            {
                _board = board; _ship = Ship(world); _los = new LineOfSight(new BoardProbe(board));
                _steps = Enumerable.Range(0, p.floors).Select(_ => new MatrixMap(p.widthInTiles, p.depthInTiles)).ToList();
            }
            if (!_warm) { _warm = true; Steps(new Tile(p.widthInTiles / 2, p.depthInTiles / 2)); } // compiled in the first planning, which may take longer
            return new Land { Width = p.widthInTiles, Depth = p.depthInTiles, Ship = _ship, Line = Line, Open = Open, Steps = Steps };
        }

        // Where the game's own AI looks for it (DropshipLayer).
        private static Tile? Ship(World world)
        {
            using (var at = world.FindRegionsAsAddressSet(GroundCombatConstants.TaxonomyConstants.REGION_SPAWN_XENONAUTS, "spawn/xenonauts/dropship"))
                return at.target.Count == 0 ? (Tile?)null : new Tile((int)at.target.Average(a => BoardParam.SlotsToTiles(a.i)), (int)at.target.Average(a => BoardParam.SlotsToTiles(a.j)));
        }

        // The game's own question for what a unit sees, without its range and the way it looks: also round a corner, and it is enough when one of the two sees the other.
        // Until 1.17.8 this was a straight line of our own. It never saw more than the game, but missed up to 15 % of the tiles a man sees behind corners (measured on 11 maps):
        // the bait went back to where he was seen. Only the board is read; about 2 microseconds.
        internal static bool Line(Tile a, Tile b) => _los.CanSee(At(a), At(b));

        // What a man really has in view from where he stands: how far, and which way he looks.
        internal static bool InView(Tile from, Vector3 forward, float range, float angle, Tile to) => from.To(to) <= range && _los.CanSee(At(from), At(to), angle, forward);

        private static LineOfSight _los;

        private static Address At(Tile t) => new Address(t.Floor, 2 * t.X + 1, 2 * t.Y + 1, _board.BoardParam);

        private static int Slot(Tile t) => t.Floor * _board.BoardParam.slotsPerFloor + (2 * t.Y + 1) * _board.BoardParam.width + 2 * t.X + 1;

        // One step, doors count as open: the rule of the game's distance layers (see AiSpeed/Distances.cs).
        private static bool Open(Tile a, Tile b)
        {
            var p = _board.BoardParam;
            if (b.Floor < 0 || b.Floor >= p.floors || a.Floor < 0 || a.Floor >= p.floors) return false;
            var way = _board.AccessRawNatureCacheSegment<Pathing>();
            int from = Slot(a), to = Slot(b);
            if (a.Floor != b.Floor) return ((way[from] | way[to]) & (int)Pathing.Impassable) == 0 || (way[Math.Max(from, to)] & (int)Pathing.Walkable) != 0;
            int over = way[(from + to) / 2];
            return ((over & (int)Pathing.Impassable) == 0 || (over & (int)Pathing.Interactable) != 0) && (way[to] & (int)Pathing.Impassable) == 0;
        }

        private static Func<Tile, int> Steps(Tile from)
        {
            var p = _board.BoardParam;
            foreach (var map in _steps) map.Reset(-1);
            AiSpeed.Distances.Spread(_board, _steps, new List<BoardLocation> { new BoardLocation(from.Floor, from.Y * p.widthInTiles + from.X) }, true, 30);
            var maps = _steps;
            return t => t.Floor < 0 || t.Floor >= p.floors || t.X < 0 || t.Y < 0 || t.X >= p.widthInTiles || t.Y >= p.depthInTiles ? -1 : (int)maps[t.Floor].Matrix[t.Y * p.widthInTiles + t.X];
        }
    }
}
