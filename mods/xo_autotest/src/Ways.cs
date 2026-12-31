using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Common.Boards;
using Xenonauts;
using Xenonauts.GroundCombat.AI.Layers;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Systems.AI;
using static XoAutoTest.Commands;

namespace XoAutoTest
{
    /// <summary>Can he get there, and who stands in whose way: a closed block of men, a start tile with a proven way.</summary>
    internal static class Ways
    {
        private const int Everywhere = 60000;   // steps of a search; the game's own ends after 9000, about 1100 open tiles
        private static readonly List<(Entity who, Address from)> _aside = new List<(Entity, Address)>();
        internal static void Reset() => _aside.Clear();

        internal static void Register()
        {
            RegisterCheck("canmove?", "<side> [outer] every living unit of the side finds a way to some tile 1 to 3 tiles away, by the game's pathfinder; those who are shut in are written down. outer: who has comrades on all four sides may be shut in (then `cmd stepaside <side>`, wait 1, `canmove? <side>`, `cmd stepback`)", (w, a) =>
            {
                bool outer = Arg(a, 1, "") == "outer"; if (!outer && Arg(a, 1, "") != "") throw new UsageException("canmove? <side> [outer]");
                var all = Living(w, Arg(a, 0)); var shut = all.Where(u => !CanStep(w, u)).ToList(); var inner = shut.Where(u => Ringed(w, u)).ToList(); var bad = outer ? shut.Except(inner).ToList() : shut;
                L.Info("CHECK", (all.Count - shut.Count) + " of " + all.Count + " can move" + (shut.Count > 0 ? "; shut in by comrades on all four sides: " + inner.Count + ", by something else: " + (shut.Count - inner.Count) : "") + (bad.Count > 0 ? "; shut in: " + Names(bad) : ""));
                return shut.Count < all.Count && bad.Count == 0;
            });
            RegisterCheck("apart?", "UNIT <side> <op> <n> tiles in a straight line from UNIT (its middle) to the nearest living one of this side on his floor, himself not counted; nobody there = no", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)); var at = Tac.Where(u);
                var near = Living(w, Arg(a, 1)).Where(e => e != u && e.HasAddress() && Tac.Where(e).floor == at.floor).OrderBy(e => Tac.Where(e).EuclidTileSqrDistanceTo(at)).FirstOrDefault();
                if (near == null) { L.Info("WAYS", "nobody of " + Arg(a, 1) + " on this floor"); return false; }
                float n = Tac.Where(near).EuclidTileDistanceTo(at);
                L.Info("WAYS", Tac.Describe(u) + " at " + Tac.Str(at) + ", nearest " + Tac.Describe(near) + " at " + Tac.Str(Tac.Where(near)) + ": " + n.ToString("0.0") + " tiles");
                return Compare(n, a, 2);
            });
            Commands.Register("killnear", "UNIT <side> <n> everybody of this side within n tiles of UNIT on his floor dies; nobody there is fine; the script goes on when the bodies have left the board", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)); var at = Tac.Where(u); float n = Num(a, 2); Tac.Killed.Clear();
                foreach (var e in Living(w, Arg(a, 1)).Where(e => e != u && e.HasAddress() && Tac.Where(e).floor == at.floor && Tac.Where(e).EuclidTileDistanceTo(at) <= n).ToList()) { e.HitPointsToMinimum(); Tac.Killed.Add(e); }
                L.Info("WAYS", Tac.Killed.Count + " killed within " + n + " tiles of " + Tac.Describe(u) + ": " + Names(Tac.Killed));
            });
            Commands.Register("drivespot", "NAME UNIT <n> marks NAME = the nearest tile n or more tiles away that UNIT finds a way to with the time units he has; none = the step fails", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 1)); var at = Tac.Where(u); float n = Num(a, 2), tu = u.TimeUnits().Value;
                var to = Tac.FreeTilesAround(w, at, 12, int.MaxValue).Where(t => t.EuclidTileDistanceTo(at) >= n).Take(200).Cast<Address?>().FirstOrDefault(t => Tac.PathCost(w, u, t.Value) <= tu);
                if (to == null) throw new UsageException(Tac.Describe(u) + " at " + Tac.Str(at) + " finds no way to any place " + n + " or more tiles away");
                Tac.Mark(a[0], to.Value);
            });
            Commands.Register("stepaside", "<side> everybody who can move is put on a free tile that he can walk to, 3 or more tiles from those who are shut in; then wait 1, `canmove? <side>`, and `cmd stepback`", (w, a) =>
            {
                if (_aside.Count > 0) throw new UsageException("they have stepped aside already: cmd stepback first");
                var all = Living(w, Arg(a, 0)); var shut = all.Where(u => !CanStep(w, u)).ToList(); var go = all.Except(shut).ToList(); var to = new List<(Entity who, Address tile)>();
                if (shut.Count == 0) { L.Info("WAYS", "nobody is shut in, all stay"); return; }
                foreach (var u in go)   // all ways are asked for while everybody still stands: a man never counts on a gap that another one leaves
                {
                    var t = Tac.FreeTilesAround(w, Tac.Where(u), 25, int.MaxValue).Where(x => shut.All(s => Apart(x, Tac.Where(s)) >= 3) && to.All(o => !Tac.SameTile(o.tile, x))).Take(60).Cast<Address?>().FirstOrDefault(x => Tac.PathCost(w, u, x.Value) != null);
                    if (t == null) throw new UsageException("no tile to step aside to for " + Tac.Describe(u) + " at " + Tac.Str(Tac.Where(u)) + ", " + to.Count + " others have one; nobody was moved");
                    to.Add((u, t.Value));
                }
                foreach (var (u, t) in to) { _aside.Add((u, Tac.Where(u))); Tac.Put(u, t); }
                L.Info("WAYS", to.Count + " step aside, " + shut.Count + " were shut in: " + Names(shut) + "; aside: " + string.Join(", ", _aside.Select((x, i) => Tac.Str(x.from) + " -> " + Tac.Str(to[i].tile))));
            });
            Commands.Register("stepback", "those of `stepaside` stand again where they stood", (w, a) =>
            {
                NeedTactical(w); var back = _aside.Where(x => x.who.World == w && Tac.Alive(x.who)).ToList(); _aside.Clear();
                foreach (var (u, t) in back) { Tac.NobodyThere(w, u, t); Tac.Put(u, t); }
                L.Info("WAYS", back.Count + " are back");
            });
            RegisterCheck("path?", "UNIT TILE the game's pathfinder finds a way, TU not counted; without one the log says why: no way at all, or only too long for the game's search", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)); var to = Tac.Tile(w, Arg(a, 1)); var c = Tac.PathCost(w, u, to);
                if (c != null) { L.Info("WAYS", Tac.Describe(u) + " " + Tac.Str(Tac.Where(u)) + " -> " + Tac.Str(to) + " costs " + c + " TU"); return true; }
                var area = Area(w, u, Tac.Where(u));
                L.Info("WAYS", Tac.Describe(u) + " " + Tac.Str(Tac.Where(u)) + " -> " + Tac.Str(to) + ": the game finds no way. He can get to " + area.Count + " tiles, " + (area.Any(t => Tac.SameTile(t, to)) ? "this one TOO: only the game's search gives up" : "NOT to this one: one of the two is closed off; from the target one gets to " + Area(w, u, to).Count + " tiles"));
                return false;
            });
            Commands.Register("wayspot", "NAME UNIT TARGET <min> <max> marks NAME.to, a free tile beside TARGET, and NAME.from, the farthest free tile min to max tiles away from which UNIT has a way there by the game's own search (then cmd put UNIT mark:NAME.from)", (w, a) =>
            {
                string name = Arg(a, 0); Entity u = Tac.Unit(w, Arg(a, 1)); var goal = Tac.Tile(w, Arg(a, 2)); float min = Num(a, 3), max = Num(a, 4); int small = 0, big = 0;
                foreach (var to in Tac.FreeTilesAround(w, goal, 4, 40))
                {
                    var area = Area(w, u, to); if (area.Count < 300) { small++; continue; }   // a cockpit, a closed room
                    if (++big > 3) break;
                    int asked = 0;
                    foreach (var from in area.Where(t => t.floor == goal.floor && Tac.Free(w, t) && t.EuclidTileDistanceTo(goal) >= min && t.EuclidTileDistanceTo(goal) <= max).OrderByDescending(t => t.EuclidTileDistanceTo(goal)))
                    {
                        if (++asked > 40) break;
                        var c = Tac.PathCost(w, u, to, from); if (c == null) continue;
                        Tac.Mark(name + ".to", to); Tac.Mark(name + ".from", from);
                        L.Info("WAYS", name + ": " + from.EuclidTileDistanceTo(goal).ToString("0.0") + " tiles away, the way costs " + c + " TU, " + area.Count + " tiles hang together, " + asked + " starts asked, " + small + " tiles beside the target closed off");
                        return;
                    }
                }
                throw new UsageException("no tile " + min + " to " + max + " away with a way to " + a[2] + " for " + Tac.Describe(u) + "; " + small + " tiles beside it are closed off");
            });
        }

        /// <summary>The hazard map of the aliens is made anew only for another unit, another mood or a new hazard. Made while a lone one was frozen (0 time units) it
        /// calls every tile out of reach, and he stands still after the thaw as well (live 2026-12-23, s10_13_small).</summary>
        internal static void Thaw(World w)
        {
            var ai = w.GetSystem<GCAISystem>(); if (ai == null) return;
            if (ai.TryFindLayer<HazardPathLayer>() is var h && h.IsSet) h.Value.SetDirty(); if (ai.TryFindLayer<SmokelessHazardPathLayer>() is var s && s.IsSet) s.Value.SetDirty();
        }

        private static List<Entity> Living(World w, string side) => Tac.Units(w, side + ":*").Where(Tac.Alive).ToList();
        private static string Names(IEnumerable<Entity> l) => string.Join(", ", l.Select(u => Tac.Describe(u) + " at " + Tac.Str(Tac.Where(u))));
        private static int Apart(Address a, Address b) => a.floor != b.floor ? 99 : Math.Max(Math.Abs(Tac.X(a) - Tac.X(b)), Math.Abs(Tac.Z(a) - Tac.Z(b)));
        private static List<Address> Area(World w, Entity u, Address from) => w.GetSystem<PathingSystem>().Reachable(u, from, false, false, limitToTimeUnits: false, searchLimitOpenNodes: Everywhere).Select(p => p.Address).ToList();

        private static bool CanStep(World w, Entity u)
        {
            for (int r = 1; r <= 3; r++) for (int dx = -r; dx <= r; dx++) for (int dz = -r; dz <= r; dz++)
                if (Math.Max(Math.Abs(dx), Math.Abs(dz)) == r) try { if (Tac.PathCost(w, u, Tac.Tile(w, "id:" + u.ID + "+" + dx + "," + dz)) != null) return true; } catch (UsageException) { }
            return false;
        }

        private static bool Ringed(World w, Entity u)
        {
            foreach (var d in new[] { "1,0", "-1,0", "0,1", "0,-1" })
                try { if (!Tac.UnitsIn(w, Tac.Tile(w, "id:" + u.ID + "+" + d)).Any(o => o != u && Tac.Alive(o) && Tac.SideName(o) == Tac.SideName(u))) return false; } catch (UsageException) { return false; }
            return true;
        }
    }
}
