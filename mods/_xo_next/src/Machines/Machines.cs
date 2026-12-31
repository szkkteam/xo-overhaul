using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Common.Mechanics.Factions;
using Common;
using Common.Boards;
using Common.Boards.System;
using Common.Components;
using Common.UI.Toasts;
using Xenonauts;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Boards.Natures;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Utils;

namespace XoOverhaul.BigMachines
{
    // Which units are big. The mark is the size itself: a combatant whose footprint profile has 25 slots (3x3 tiles). The
    // game saves it, so there is nothing of ours in a save for this.
    internal static class Machines
    {
        public const int SLOTS = 25;
        public static World World { get; private set; }
        public static readonly HashSet<Entity> Live = new HashSet<Entity>();
        public static bool Ready; // the mission has begun or is loaded; before that nothing here is complete

        public static void Enter(World world)
        {
            World = world;
            Ready = false;
            Live.Clear();
            RidersModule.Inside.Clear();
        }

        // That mission is over; nothing of it may be kept.
        public static void Leave(World world) { if (ReferenceEquals(world, World)) Enter(null); }

        public static bool IsBig(Entity e) => Live.Count > 0 && e != null && Live.Contains(e);

        public static bool HasMark(Entity e) => e.HasFootprintProfile() && e.FootprintProfile().value.Count == SLOTS && e.HasGCCombatantMeta();

        public static void Rescan()
        {
            if (Board == null) { Live.Clear(); return; } // still loading
            var found = Combatants().Where(e => HasMark(e) && e.IsMemberOfOnBoard() && e.IsCombatantConscious()).ToList();
            Live.Clear();
            Live.UnionWith(found);
        }

        public static IEnumerable<Entity> Combatants() => World == null ? Enumerable.Empty<Entity>() : World.FindGroup<CombatantsGroup>().ToList();

        public static Board Board => World?.GetSystem<BoardSystem>()?.Board;

        public static Entity Player => World.GetPlayer(XenonautsConstants.Players.XENONAUT);

        // The 25 half-tile slots, never rotated.
        public static IEnumerable<Address> Square(Address middle)
        {
            for (int di = -2; di <= 2; di++)
                for (int dj = -2; dj <= 2; dj++)
                    yield return new Address(middle.floor, middle.i + di, middle.j + dj, middle.boardParam);
        }

        // The nine tiles among them.
        public static IEnumerable<Address> Tiles(Address middle)
        {
            for (int di = -2; di <= 2; di += 2)
                for (int dj = -2; dj <= 2; dj += 2)
                    yield return new Address(middle.floor, middle.i + di, middle.j + dj, middle.boardParam);
        }

        public static bool InSquare(Address middle, Address a) => a.floor == middle.floor && Math.Abs(a.i - middle.i) <= 2 && Math.Abs(a.j - middle.j) <= 2;

        // Distance in whole tiles from the edge of the square; 1 = right beside it.
        public static int TilesFrom(Address middle, Address a) =>
            a.floor != middle.floor ? int.MaxValue : Math.Max(0, Math.Max(Math.Abs(a.i - middle.i), Math.Abs(a.j - middle.j)) / 2 - 1);

        // Right beside the square, and no wall between.
        public static bool IsBeside(Address middle, Address a) => TilesFrom(middle, a) == 1 && !WallBetween(middle, a);

        // For a tile right beside the square: is the way over the half tile between them shut? At a corner also when both ways
        // round it are.
        public static bool WallBetween(Address middle, Address a)
        {
            Address edge = Nearest(middle, a);
            int di = (edge.i - a.i) / 2, dj = (edge.j - a.j) / 2;
            bool Shut(int i, int j)
            {
                var slot = new Address(a.floor, i, j, a.boardParam);
                return !slot.isValid || Board.IsAnySet(slot, Pathing.BlockingIfNotCrushable);
            }
            if (Shut(a.i + di, a.j + dj)) return true;
            if (di == 0 || dj == 0) return false;
            return (Shut(a.i + di, a.j) || Shut(edge.i, a.j + dj)) && (Shut(a.i, a.j + dj) || Shut(a.i + di, edge.j));
        }

        public static Entity At(Address a) => Live.Count == 0 ? null : Live.FirstOrDefault(m => m.HasAddress() && InSquare(m.Address().value, a));

        // Middle nearest to a tile among the nine.
        public static Address Nearest(Address middle, Address to) => Tiles(middle).OrderBy(t => t.EuclidTileSqrDistanceTo(to)).First();

        public static IEnumerable<Address> Around(Address middle, int tiles)
        {
            for (int di = -tiles; di <= tiles; di++)
                for (int dj = -tiles; dj <= tiles; dj++)
                    yield return new Address(middle.floor, middle.i + 2 * di, middle.j + 2 * dj, middle.boardParam);
        }

        // Puts a unit there the way the deployment does; address and footprint follow.
        public static void Place(Entity unit, Address at)
        {
            unit.AddTransformation(at.position + Board.GetTotalMaxOffsetVector3(at), unit.Transformation().rotation, unit.Transformation().localScale);
            if (!unit.HasAddress() || !unit.Address().value.Equals(at)) unit.AddAddress(at);
        }

        // Without the part 'size' nobody can find a way for nine tiles: from now on it is a normal vehicle with the looks of a M.A.R.S.
        // In the next mission too: a part that has failed stays off until the game is started again. Then he has his full size again, it comes from the template.
        public static void Shrink()
        {
            foreach (Entity machine in Combatants().Where(c => HasMark(c) && c.IsCombatantConscious() && RidersModule.RidersOf(c).Count == 0).ToList())
            {
                PuppetModule.Of(machine)?.Release(false);
                Live.Remove(machine);
                machine.AddFootprintProfile(new HashSet<Address> { new Address(0, 0, 0) });
                Overhaul.Log.Error($"[xobig] {NameOf(machine)} stands on one tile now, because the part 'size' does not run");
            }
        }

        public static bool TileIsFree(Board board, Address a)
        {
            if (!a.isValid || a.addressType != AddressType.Centre) return false;
            if (!board.IsAnySet(a, Pathing.Walkable) || board.IsAnySet(a, Pathing.BlockingIfNotCrushable) || board.IsAnySet(a, Pathing.DontStop)) return false;
            return !board.GetSlot(a).GetEntities().Any(e => e.IsMemberOfCombatants() && e.IsCombatantConscious());
        }

        public static string NameOf(Entity e) => e == null ? "nobody" : e.HasName() ? e.Name().value : e.ToString();

        public static void Toast(string text) => World?.QueueEvent(new ShowToastCommand(text, Constants.DEFAULT_TOAST_LIFETIME));
    }
}
