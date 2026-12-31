using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Common.Boards;
using Common.Components;
using Common.Mechanics.Factions;
using GroundCombat.Utils;
using HarmonyLib;
using Xenonauts;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Boards.Natures;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Utils;

namespace XoOverhaul.BigMachines
{
    // The game puts everybody who arrives by dropship on one free tile, and the deployment asks for one free tile too.
    internal sealed class ArrivalModule : Part
    {
        public override string Name => "arrival";
        internal const int EVERYWHERE = 0;
        private const int NEAR = 12; // tiles; further away the player is told where his machine is
        internal const int ENOUGH = 40; // so many other squares must be within reach, or he stands in a trap
        private const int FAR = 8; // so many steps an enemy should be away from him,
        private const int APART = 3; // and never fewer, nor on the way from the squad to him
        private const int SPARE = 2; // the squad walks at most so many steps more for a better place
        private const int CLOSE = 4, DOOR = 2; // in the worst case the squad goes so many steps farther for a place not close to an enemy, or not at a door;
        private const int HALF = 6; // or with ENOUGH to drive to instead of half of it
        private const int GAP = 2; // free tiles between him and the dropship, so that he does not shut the ramp

        protected override string Start(Harmony h)
        {
            h.Patch(Method(typeof(ActionSystem), "DeployActor"), prefix: new HarmonyMethod(typeof(ArrivalModule), nameof(DeployPrefix)));
            return "looks for room at the start of a mission";
        }

        // The game has tested one tile for him. He always arrives somewhere:
        // 1. where the game put him, if he has room there and can drive off at once; 2. the nearest square with enough to drive to
        // that does not shut the ramp, in the deployment area if possible, first by the rules of OnTheSquadsSide, else anywhere on the map
        // (about a third of the maps have none near the dropship); 3. where the game put him, if the squad only has to get out
        // first; 4. the square with the most room to drive; 5. on a map without a single free square he stays where he is.
        // What he can crush does not stop him on his way, but he never arrives on top of it.
        // Several machines come one after the other. Who has not had his turn is off the board and in nobody's way; who has,
        // counts as solid, and nobody may take a place that shuts him in.
        internal void Settle()
        {
            if (!Live) return;
            var waiting = new List<(Entity Machine, HashSet<Address> Tiles)>();
            var settled = new List<Entity>();
            var clock = System.Diagnostics.Stopwatch.StartNew();
            try
            {
                foreach (Entity machine in Machines.Live.OrderBy(m => m.ID)) waiting.Add((machine, SizeHooks.Lift(machine)));
                foreach (var (machine, tiles) in waiting)
                {
                    Address at = machine.Address().value;
                    Address? better = Better(machine, at, settled, out string text);
                    SizeHooks.Lower(machine, tiles);
                    if (better != null) Machines.Place(machine, better.Value); // the board has the new square at once
                    settled.Add(machine);
                    Say(text);
                    float far = better?.EuclidTileDistanceTo(at) ?? 0;
                    if (far > NEAR) Machines.Toast($"No room for {Machines.NameOf(machine)} at the dropship, it was set down {far:0} tiles away.");
                }
            }
            catch (Exception e) { Fail("settle", e); }
            finally { foreach (var (machine, tiles) in waiting) SizeHooks.Lower(machine, tiles); } // does nothing for those that stand
            if (waiting.Count > 0) Say($"the search for room took {clock.ElapsedMilliseconds} ms");
        }

        // Null = he stays where he is.
        private static Address? Better(Entity machine, Address at, List<Entity> settled, out string text)
        {
            string who = Machines.NameOf(machine), why = "no room";
            bool crush = machine.GCCombatantMeta().CanCrush(machine);
            int here = -1;
            if (SizeModule.Fits(Machines.Board, at, false))
            {
                here = Reach(at, true, crush);
                int now = Reach(at, false, crush);
                if (now >= ENOUGH && !ShutsIn(at, settled)) { text = $"{who} arrives at {at.ToTileString()}, the way is free"; return null; }
                why = $"room but only {now} squares to go to, {here} without the squad";
            }
            var area = Area(machine.World);
            var ramp = AtTheShip();
            var free = Squares(at, EVERYWHERE).OrderBy(a => area.Contains(a) ? 0 : 1).ToList();
            var traps = new Dictionary<Address, int>(); // a map of many small yards would else be searched from each of its squares
            Address? better = OnTheSquadsSide(machine, at, free, area, a => !ramp.Contains((a.i, a.j)) && !ShutsIn(a, settled, true), crush, out string best);
            better = better ?? free.Where(a => !ramp.Contains((a.i, a.j)) && Reach(a, false, crush, null, traps) >= ENOUGH && !ShutsIn(a, settled)).Cast<Address?>().FirstOrDefault();
            if (better == null)
            {
                if (here >= ENOUGH && !ShutsIn(at, settled)) { text = $"{who} stays at {at.ToTileString()}, the squad has to get out first{best}"; return null; }
                traps.Clear();
                var ways = free.Select(a => (At: a, Way: Reach(a, true, crush, null, traps))).OrderByDescending(w => w.Way).ToList();
                var kind = ways.Where(w => w.Way > here && !ShutsIn(w.At, settled)).Concat(here < 0 ? ways : ways.Take(0)).Take(1).ToList();
                if (kind.Count == 0) { text = $"{who} has {why} at {at.ToTileString()}, and there is nothing better on the whole map{best}"; return null; }
                better = kind[0].At;
                best = $", with {kind[0].Way} squares to go to at best" + best;
            }
            text = $"{who} had {why} at {at.ToTileString()} and arrives at {better.Value.ToTileString()}, {better.Value.EuclidTileDistanceTo(at):0} tiles away{best}";
            return better;
        }

        // A place the squad can walk to without coming near an enemy. A closed door is a way there: the squad opens it for him. The squad
        // has to walk to him, so the fewest steps win (not the straight line: behind a wall is not near). Only among places at most SPARE
        // steps farther than the nearest one counts, in this order: the deployment area, no door beside him, out of the enemy's sight, far from him.
        // An enemy may stand in the only way out (station bridge: in front of the only big door): that is a fight to win, no trap, so
        // for the room to drive he does not count, like a shut door. If an enemy is close to every way: the place with the fewest steps
        // all the same, still better than one among the enemies behind the next door. Null = there is none, or something failed.
        // If the first rule finds nothing, the log says how many places were left.
        private static Address? OnTheSquadsSide(Entity machine, Address at, List<Address> free, HashSet<Address> area, Func<Address, bool> allowed, bool crush, out string text)
        {
            text = "";
            try
            {
                var board = Machines.Board;
                var enemies = Machines.Combatants().Where(c => c.IsMemberOfOnBoard() && c.HasAddress() && c.IsCombatantConscious() && c.IsHostileTo(machine)).Select(c => (At: c.Address().value, Sees: c.Get<VisionRange>()?.Value ?? 20f)).ToList();
                var steps = Steps(enemies.Where(e => e.At.floor == at.floor).Select(e => e.At), a => false, FAR);
                bool Close(Address a) => steps.TryGetValue(a, out int n) && n <= APART || enemies.Any(e => e.At.floor == a.floor && e.At.EuclidTileSqrDistanceTo(a) <= APART * APART);
                var side = Steps(new[] { at }, Close, int.MaxValue);
                var traps = new Dictionary<Address, int>();
                var los = Machines.World.GetSystem<SightSystem>().LineOfSight;
                bool Room(Address a) => Reach(a, false, crush, null, traps, true) >= ENOUGH;
                bool good(Address a) => Room(a) && allowed(a);
                bool Seen(Address a) => enemies.Any(e => e.At.EuclidTileSqrDistanceTo(a) <= e.Sees * e.Sees && Machines.Tiles(a).Any(t => los.CanSee(e.At, t)));
                int Away(Address a) => Machines.Tiles(a).Min(t => steps.TryGetValue(t, out int n) ? n : FAR + 1); // steps of the nearest enemy, more than FAR are all the same
                var near = new List<(Address At, bool Door, bool Seen, int Away)>();
                foreach (Address a in free.Where(a => side.ContainsKey(a) && !a.Equals(at)).OrderBy(a => side[a]))
                {
                    if (near.Count > 0 && side[a] > side[near[0].At] + SPARE) break;
                    if (good(a)) near.Add((a, !IsClear(board, a), Seen(a), Away(a)));
                }
                if (near.Count > 0)
                {
                    var best = near.OrderBy(p => area.Contains(p.At) ? 0 : 1).ThenBy(p => p.Door).ThenBy(p => p.Seen).ThenByDescending(p => p.Away).ThenBy(p => side[p.At]).First();
                    text = $", {side[best.At]} steps from the squad's place, on its side{(best.Door ? ", at a door" : "")}{(best.Seen ? ", in sight of the enemy" : "")}";
                    return best.At;
                }
                var there = free.Where(side.ContainsKey).ToList();
                text = $"; on the squad's side nothing: {free.Count} free places, {there.Count} reached without passing an enemy, {there.Count(Room)} of them with room to drive, {there.Count(good)} allowed";
                var walk = Steps(new[] { at }, a => false, int.MaxValue);
                int Way(Address a) => Reach(a, true, crush, null, traps, true);
                traps.Clear(); // now the squad does not count either, it can walk away
                Address? next = free.Where(a => walk.ContainsKey(a) && !a.Equals(at) && Way(a) >= ENOUGH / 2 && allowed(a)).OrderBy(a => walk[a] + (Close(a) ? CLOSE : 0) + (IsClear(board, a) ? 0 : DOOR) + (Way(a) >= ENOUGH ? 0 : HALF)).Cast<Address?>().FirstOrDefault();
                if (next != null) text = $", {walk[next.Value]} steps from the squad's place" + text;
                return next;
            }
            catch (Exception e) { Overhaul.ErrorOnce("machines.side", e); }
            return null;
        }

        // How many steps somebody on foot needs from there, through doors too, on this floor.
        private static Dictionary<Address, int> Steps(IEnumerable<Address> from, Func<Address, bool> shut, int most)
        {
            var board = Machines.Board;
            bool Open(Address a) => a.isValid && (!board.IsAnySet(a, Pathing.Impassable) || SizeModule.IsShutDoor(board, a));
            var steps = new Dictionary<Address, int>();
            var open = new Queue<Address>();
            foreach (Address a in from) if (!steps.ContainsKey(a)) { steps[a] = 0; open.Enqueue(a); }
            while (open.Count > 0)
            {
                Address a = open.Dequeue();
                if (steps[a] >= most) continue;
                for (int di = -1; di <= 1; di++)
                    for (int dj = -1; dj <= 1; dj++)
                    {
                        Address Slot(int i, int j) => new Address(a.floor, a.i + i, a.j + j, a.boardParam);
                        Address next = Slot(2 * di, 2 * dj);
                        if (steps.ContainsKey(next) || !Open(next) || !board.IsAnySet(next, Pathing.Walkable) || !Open(Slot(di, dj)) || shut(next)) continue;
                        if (di != 0 && dj != 0 && !(Open(Slot(di, 0)) && Open(Slot(0, dj)))) continue;
                        steps[next] = steps[a] + 1;
                        open.Enqueue(next);
                    }
            }
            return steps;
        }

        // No door between his tiles or right beside them, open or shut: he would stand in the way, and his body is drawn through it. Nor in an
        // opening without a door: something solid on both sides of him. (A wall between his tiles is never possible, see SizeModule.Fits.)
        private static bool IsClear(Board board, Address middle)
        {
            bool Has(int di, int dj, Pathing what)
            {
                var a = new Address(middle.floor, middle.i + di, middle.j + dj, middle.boardParam);
                return a.isValid && a.addressType != AddressType.Centre && board.IsAnySet(a, what);
            }
            for (int k = -3; k <= 3; k++)
            {
                for (int n = -3; n <= 3; n++) if (Has(k, n, Pathing.Interactable)) return false;
                if (Has(-3, k, Pathing.Impassable) && Has(3, k, Pathing.Impassable) || Has(k, -3, Pathing.Impassable) && Has(k, 3, Pathing.Impassable)) return false;
            }
            return true;
        }

        // Would a machine there take the way from one that stands already?
        private static bool ShutsIn(Address at, List<Entity> settled, bool later = false)
        {
            foreach (Entity other in settled)
            {
                Address from = other.Address().value;
                bool crush = other.GCCombatantMeta().CanCrush(other);
                var tiles = SizeHooks.Lift(other);
                try { if (Reach(from, true, crush, at, null, later) < ENOUGH && Reach(from, true, crush, null, null, later) >= ENOUGH) return true; }
                finally { SizeHooks.Lower(other, tiles); }
            }
            return false;
        }

        private static HashSet<Address> Area(World world)
        {
            try { return GroundCombatDeploymentSystem.HasDeploymentArea(world) ? GroundCombatDeploymentSystem.GetDeploymentArea(world) : new HashSet<Address>(); }
            catch (Exception e) { Overhaul.ErrorOnce("machines.area", e); return new HashSet<Address>(); }
        }

        // Would he fit there, not counting himself?
        internal static bool FitsAt(Entity machine, Address at)
        {
            var lifted = SizeHooks.Lift(machine);
            try { return SizeModule.Fits(Machines.Board, at, false); }
            finally { SizeHooks.Lower(machine, lifted); }
        }

        // Free 3x3 squares around a tile on the same floor, nearest first, open sky before roofs. EVERYWHERE = the whole map.
        internal static List<Address> Squares(Address around, int tiles)
        {
            var board = Machines.Board;
            if (tiles == EVERYWHERE) tiles = Math.Max(board.BoardParam.widthInTiles, board.BoardParam.depthInTiles);
            return Machines.Around(around, tiles).Where(a => a.isValid && a.addressType == AddressType.Centre && SizeModule.Fits(board, a, false))
                .OrderBy(a => Roof(board, a) ? 1 : 0).ThenBy(a => a.EuclidTileSqrDistanceTo(around)).ToList();
        }

        // To how many other squares can he drive from here? Stops counting at ENOUGH. He must be off the board himself.
        // later: shut doors and enemies do not count, the squad opens and clears the way. taken: a machine will stand there. traps: squares with fewer, from earlier questions of the same kind; whoever can drive
        // from one square to the other can drive back, so all squares of a trap have the same number. Only for squares that are free.
        internal static int Reach(Address from, bool squad, bool crush = false, Address? taken = null, Dictionary<Address, int> traps = null, bool later = false)
        {
            if (traps != null && traps.TryGetValue(from, out int known)) return known;
            var board = Machines.Board;
            var seen = new HashSet<Address> { from };
            var open = new Queue<Address>();
            open.Enqueue(from);
            while (open.Count > 0 && seen.Count <= ENOUGH)
            {
                Address a = open.Dequeue();
                foreach (var (di, dj) in new[] { (2, 0), (-2, 0), (0, 2), (0, -2) })
                {
                    var next = new Address(a.floor, a.i + di, a.j + dj, a.boardParam);
                    if (taken != null && Math.Abs(next.i - taken.Value.i) <= 4 && Math.Abs(next.j - taken.Value.j) <= 4) continue;
                    if (!seen.Contains(next) && SizeModule.Fits(board, next, crush, null, squad, later)) { seen.Add(next); open.Enqueue(next); }
                }
            }
            if (traps != null && seen.Count <= ENOUGH) foreach (Address a in seen) traps[a] = seen.Count - 1;
            return seen.Count - 1;
        }

        // The floor of the dropship, which the game knows as the place to leave the map from. Empty on maps without.
        internal static HashSet<Address> Dropship()
        {
            using (var region = Machines.World.FindRegionsAsAddressSet(GroundCombatConstants.TaxonomyConstants.REGION_META_LOGIC_EXTRACTION))
                return new HashSet<Address>(region.target.Where(a => a.addressType == AddressType.Centre));
        }

        // Middles from which he would stand in the dropship or right in front of it.
        private static HashSet<(int, int)> AtTheShip()
        {
            var close = new HashSet<(int, int)>();
            foreach (Address d in Dropship())
                for (int di = -1 - GAP; di <= 1 + GAP; di++)
                    for (int dj = -1 - GAP; dj <= 1 + GAP; dj++) close.Add((d.i + 2 * di, d.j + 2 * dj));
            return close;
        }

        // Free squares in the open: not on the dropship nor right in front of it, with room to drive.
        internal static IEnumerable<Address> Outside(Address around, int tiles)
        {
            var close = AtTheShip();
            return Squares(around, tiles).Where(a => !close.Contains((a.i, a.j)) && Reach(a, false) >= ENOUGH);
        }

        private static bool Roof(Board board, Address a)
        {
            var above = new Address(a.floor + 1, a.i, a.j, a.boardParam);
            return above.isValid && board.IsAnySet(above, Pathing.Walkable);
        }

        // The deployment screen has tested one tile only.
        public static bool DeployPrefix(DeployToCommand deployCommand)
        {
            if (!MachinesModule.Arrival.Live || !Machines.IsBig(deployCommand.Actor)) return true;
            try
            {
                if (FitsAt(deployCommand.Actor, deployCommand.Target)) return true;
                Machines.Toast("Not enough room here, it needs 3x3 free tiles.");
                return false;
            }
            catch (Exception e) { MachinesModule.Arrival.Fail("deploy", e); return true; }
        }
    }
}
