using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Common.Boards;
using Common.Boards.System;
using Common.Components;
using Common.Mechanics.Factions;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Systems;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Systems.AI;
using Xenonauts.GroundCombat.Utils;
using XoOverhaul.BigMachines;

namespace XoOverhaul.Tactics
{
    // Test only: counts what the aliens do in a fight of several rounds, and lets a squad behind cover shoot back, always in the same way.
    public static class Fight
    {
        private sealed class Tally { public HashSet<int> First, Ever = new HashSet<int>(); public int Mute, Together; public int Rounds, Shots, Side, Open, Ends, Covered, Idle, Aliens, Men, AliensLeft, MenLeft, Passed, Target; public float Round; public double Seconds; public string Name; public bool Over; }

        private static readonly Dictionary<string, Tally> _all = new Dictionary<string, Tally>();
        private static Tally _now;
        private static readonly Dictionary<int, Address> _from = new Dictionary<int, Address>();
        private static readonly HashSet<int> _shot = new HashSet<int>();
        private static readonly Queue<Entity> _volley = new Queue<Entity>();

        private static List<Entity> Living(World w, bool aliens) => (w.GetPlayer(aliens ? XenonautsConstants.Players.ALIEN : XenonautsConstants.Players.XENONAUT).Controlling() ?? Enumerable.Empty<Entity>())
            .Where(e => e.IsCombatantConscious() && e.HasAddress() && e.IsMemberOfOnBoard()).OrderBy(e => e.ID).ToList();

        internal static void Start(World w, string name)
        {
            _volley.Clear(); _from.Clear(); _shot.Clear();
            _all[name] = _now = new Tally { Name = name, First = new HashSet<int>(Living(w, true).Select(a => a.ID)), Aliens = Living(w, true).Count, Men = Living(w, false).Count };
            _half = 0; _hunt = null;
        }

        internal static void Forget() { _now = null; _volley.Clear(); }

        // Harness only, on GCMetricsSystem.RecordAIAttack: every attack an AI unit has decided on, just before it happens.
        public static void Attacked(Entity actor, BaseConflict attack)
        {
            try
            {
                if (_now == null || _now.Over || !TacticsSystem.IsAlien(actor.Controller()?.Value)) return;
                _shot.Add(actor.ID); _now.Ever.Add(actor.ID);
                Entity man = attack.Target;
                if (man == null || !man.HasTransformation() || !actor.IsHostileTo(man) || TacticsSystem.IsAlien(man.Controller()?.Value)) return;
                if (!Equals(man.Controller()?.Value, actor.World.GetPlayer(XenonautsConstants.Players.XENONAUT))) return; // civilians and local forces do not count
                _now.Shots++;
                if (Facing.FacingHooks.Angle(man, actor.Address().value.position) > 60) _now.Side++;
                if (Steer.Open(man, actor)) _now.Open++;
                if (Steer.IsShared(man)) _now.Target++;
            }
            catch (Exception e) { Overhaul.ErrorOnce("test.tactics.Attacked", e); }
        }

        internal static void TurnBegins(World w)
        {
            _from.Clear(); _shot.Clear();
            if (_now != null) foreach (var a in Living(w, true)) _from[a.ID] = a.Address().value;
        }

        internal static void TurnEnds(World w)
        {
            if (_now == null || _now.Over) return;
            var men = Living(w, false); var aliens = Living(w, true);
            _now.Rounds++; _now.Passed += Steer.Passed; _now.AliensLeft = aliens.Count; _now.MenLeft = men.Count;
            foreach (var o in Steer.Orders.Values.Where(o => o.Order.Role == Plan.Role.Flanker && o.Plan.Anchor != null))
                if (aliens.FirstOrDefault(a => a.ID == o.Order.Unit.Id) is Entity f)
                    _now.Round = Math.Max(_now.Round, Plan.Bias.Angle(o.Plan.Anchor.Value, o.Plan.Base, TacticsSystem.TileOf(f.Address().value)));
            _now.Seconds += Watch.Normal;
            // Who fell without one attack of his own, and who still has two others within twelve tiles.
            var left = new HashSet<int>(aliens.Select(a => a.ID)); _now.Mute = _now.First.Count(i => !left.Contains(i) && !_now.Ever.Contains(i));
            _now.Together = aliens.Count(a => aliens.Count(b => b.Address().value.EuclidTileDistanceTo(a.Address().value) <= 12) >= 3);
            _now.Over = men.Count <= 1 || aliens.Count == 0; // the last man stays alive, so that the script can go on
            if (men.Count == 0) { Line(); return; }
            foreach (var a in aliens)
            {
                _now.Ends++;
                var near = men.OrderBy(m => m.Address().value.EuclidTileSqrDistanceTo(a.Address().value)).First();
                if (!Steer.Open(a, near) && men.Count(m => m.HasVisibleCombatants() && m.VisibleCombatants().value.Contains(a)) <= 1) _now.Covered++;
                if (!_shot.Contains(a.ID) && _from.TryGetValue(a.ID, out var from) && from.Equals(a.Address().value)) _now.Idle++;
            }
            Line();
        }

        // After every alien turn, for Tests/table.py; the last one of a fight counts.
        private static void Line()
        {
            var t = _now;
            Overhaul.Log.Error($"[xo] test: FIGHT {t.Name} rounds={t.Rounds} men={t.Men} menleft={t.MenLeft} aliens={t.Aliens} aliensleft={t.AliensLeft} mute={t.Mute} together={t.Together} seconds={Watch.S(t.Seconds)} shots={t.Shots} side={t.Side} ends={t.Ends} idle={t.Idle} covered={t.Covered} vanilla={Steer.Vanilla}");
        }

        internal static float Of(string name, string what)
        {
            if (!_all.TryGetValue(name, out var t) || t.Rounds == 0) throw new InvalidOperationException("no fight under the name " + name);
            Overhaul.Log.Error($"[xo] test: fight {name}, {t.Rounds} rounds: {t.Shots} shots at our men, {t.Side} from the side or rear, {t.Open} at men without cover on that side, {t.Target} at the shared target; {t.Ends} alien turns, {t.Covered} ended in cover and seen by one at most, {t.Idle} idle; aliens {t.Aliens} to {t.AliensLeft}, men {t.Men} to {t.MenLeft}; {t.Passed} shots passed up, flankers got {Watch.S(t.Round)} degrees round");
            switch (what)
            {
                case "rounds": return t.Rounds;
                case "shots": return t.Shots;
                case "side": return 100f * t.Side / Math.Max(1, t.Shots); // these three in percent
                case "covered": return 100f * t.Covered / Math.Max(1, t.Ends);
                case "idle": return 100f * t.Idle / Math.Max(1, t.Ends);
                case "aliens": return t.Aliens - t.AliensLeft;            // lost
                case "men": return t.Men - t.MenLeft;
                case "passed": return t.Passed;
                case "round": return t.Round;
                default: throw new ArgumentException("rounds, shots, side, covered, idle, aliens, men, passed or round");
            }
        }

        // n of our soldiers behind cover against the nearest alien, near the first of them.
        internal static void Leave(World w, int n) { foreach (var man in Living(w, false).Skip(n).ToList()) man.HitPointsToMinimum(); }

        internal static void Dig(World w, int n)
        {
            var men = Living(w, false).Take(n).ToList();
            var foes = Living(w, true);
            if (men.Count < n || foes.Count == 0) throw new InvalidOperationException($"{men.Count} soldiers, {foes.Count} aliens");
            Address middle = men[0].Address().value;
            Address foe = foes.OrderBy(a => a.Address().value.EuclidTileSqrDistanceTo(middle)).First().Address().value;
            var board = w.GetSystem<BoardSystem>().Board;
            var places = Machines.Around(middle, 12).Where(a => a.addressType == AddressType.Centre && Machines.TileIsFree(board, a)).ToList();
            var taken = new List<Address>();
            int covered = 0;
            foreach (var man in men)
            {
                var at = places.Where(a => taken.All(t => t.EuclidTileDistanceTo(a) >= 2)).OrderBy(a => Steer.Open(a, foe.position, board)).ThenBy(a => a.EuclidTileSqrDistanceTo(middle)).Cast<Address?>().FirstOrDefault() ?? throw new InvalidOperationException("no room for the squad");
                taken.Add(at);
                if (!Steer.Open(at, foe.position, board)) covered++;
                Machines.Place(man, at);
            }
            Overhaul.Log.Error($"[xo] test: {n} soldiers around {Watch.T(middle)}, {covered} of them behind cover against {Watch.T(foe)}");
        }

        private static Address? _mouth;

        // A scene for baits and ways round: all aliens but the last stand together, our first soldier is `from` to `to` tiles away and none of them can see him,
        // the last alien stands alone where it sees him, so that the side knows of him. corner: there has to be one round which he would come to them.
        internal static void Corner(World w, float from, float to, bool corner)
        {
            var land = Terrain.Read(w);
            var board = w.GetSystem<BoardSystem>().Board;
            var aliens = Living(w, true); var man = Living(w, false).First(); var scout = aliens.Last();
            var group = aliens.Take(aliens.Count - 1).ToList();
            List<Address> Free(Address a, float far) => Machines.Around(a, (int)far).Where(t => t.addressType == AddressType.Centre && t.floor == a.floor && t.EuclidTileDistanceTo(a) <= far && Machines.TileIsFree(board, t)).ToList();
            foreach (var first in Free(group[0].Address().value, 30).OrderBy(a => a.EuclidTileSqrDistanceTo(group[0].Address().value)).Where((a, i) => i % 7 == 0).Take(120))
            {
                var stand = new List<Address>();
                foreach (var a in Free(first, 4).OrderBy(a => a.EuclidTileSqrDistanceTo(first))) if (stand.Count < group.Count && stand.All(s => s.EuclidTileDistanceTo(a) >= 1.9f) && land.Line(TacticsSystem.TileOf(first), TacticsSystem.TileOf(a))) stand.Add(a);
                if (stand.Count < group.Count) continue;
                var homes = stand.Select(TacticsSystem.TileOf).ToList();
                foreach (var goal in Free(first, to).Where(a => a.EuclidTileDistanceTo(first) >= from).Where((a, i) => i % 5 == 0))
                {
                    var at = TacticsSystem.TileOf(goal);
                    if (homes.Any(h => h.To(at) < from || land.Line(at, h))) continue;
                    var ways = corner ? homes.Select(h => land.Way(at, h)).ToList() : null;
                    if (corner && ways.Any(x => x == null)) continue;
                    if (corner)
                    {
                        // And a place for the bait, in the view of our man when he looks at that corner.
                        Plan.Tile mouth = ways[0].Mouth;
                        var view = new Plan.Enemy { Id = man.ID, At = at, Sees = t => Plan.Bias.Angle(at, mouth, t) <= 40 && land.Line(at, t) };
                        var baits = group.Skip(1).Select((u, i) => new Plan.Unit { Id = u.ID, At = homes[i + 1], TimeUnitsMax = u.TimeUnits().Maximum });
                        if (Plan.Planner.Lure(baits, new List<Plan.Enemy> { view }, land, TacticsModule.Settings).Stage == null) continue;
                    }
                    var post = Free(goal, 14).Where(a => a.EuclidTileDistanceTo(goal) >= 7 && land.Line(at, TacticsSystem.TileOf(a)) && homes.All(h => h.To(TacticsSystem.TileOf(a)) > 14)).Cast<Address?>().FirstOrDefault();
                    if (post == null) continue;
                    for (int i = 0; i < group.Count; i++) Machines.Place(group[i], stand[i]);
                    Machines.Place(man, goal); Machines.Place(scout, post.Value);
                    _mouth = corner ? Free(goal, 40).OrderBy(a => TacticsSystem.TileOf(a).To(ways[0].Mouth)).Cast<Address?>().FirstOrDefault() : null;
                    if (_mouth != null) w.HandleEvent(new TurnToActParameters(man, Direction.Construct((_mouth.Value.position - goal.position).normalized), true).CreateActCommand(userInitiated: true)); // he looks there, as somebody who expects them
                    Overhaul.Log.Error($"[xo] test: {group.Count} aliens around {Watch.T(first)}, our man at {Watch.T(goal)}, the scout at {Watch.T(post.Value)}{(corner ? $", he would come round {ways[0].Mouth}" : "")}");
                    return;
                }
            }
            throw new InvalidOperationException("no such place on this map");
        }

        // Our man walks into it.
        internal static void Come(World w) => Machines.Place(Living(w, false).First(), _mouth ?? throw new InvalidOperationException("no free corner"));

        // Every soldier who sees an alien attacks once, one after the other, with the attack the game's own AI would take.
        internal static void Volley(World w) { _hunt = null; _volley.Clear(); _goes.Clear(); if (Finished(w)) return; foreach (var m in Living(w, false)) _volley.Enqueue(m); }

        // Decided: the rest of the aliens go too, so that the turns left in the script pass quickly.
        private static bool Finished(World w)
        {
            if (_now == null || !_now.Over) return false;
            foreach (var a in Living(w, true)) a.HitPointsToMinimum();
            return true;
        }

        private static readonly HashSet<int> _goes = new HashSet<int>();
        private static int _half;

        internal static void Bounds(World w)
        {
            Volley(w);
            if (_volley.Count < 2) return;
            // Those who cover shoot first, then the others go.
            var men = _volley.ToList(); _volley.Clear(); _half++;
            foreach (var m in men.Where((m, i) => (i + _half) % 2 == 0)) _volley.Enqueue(m);
            foreach (var m in men.Where((m, i) => (i + _half) % 2 != 0)) { _volley.Enqueue(m); _goes.Add(m.ID); }
        }

        // Up to eight tiles nearer to the nearest alien, behind cover against him if there is any, but not beside him.
        private static void Go(World w, Entity man)
        {
            Address at = man.Address().value;
            var foe = Living(w, true).OrderBy(a => a.Address().value.EuclidTileSqrDistanceTo(at)).FirstOrDefault()?.Address().value;
            if (foe == null) return;
            var board = w.GetSystem<BoardSystem>().Board;
            float far = at.EuclidTileDistanceTo(foe.Value);
            var goal = w.GetSystem<PathingSystem>().Reachable(man, at, lowEstimateFirst: false, cardinalOnly: false).Select(p => p.Address)
                .Where(a => a.isValid && a.addressType == AddressType.Centre && a.floor == at.floor && a.EuclidTileDistanceTo(at) <= 8 && a.EuclidTileDistanceTo(foe.Value) >= 6 && a.EuclidTileDistanceTo(foe.Value) < far - 1 && Machines.TileIsFree(board, a))
                .OrderBy(a => a.EuclidTileDistanceTo(foe.Value) + (Steer.Open(a, foe.Value.position, board) ? 4 : 0)).Cast<Address?>().FirstOrDefault();
            if (goal != null) w.HandleEvent(new MoveToActParameters(man, goal.Value).CreateActCommand(userInitiated: true, allowQueueing: true)); // stops when he sees somebody new, as for the player
        }

        private static Dictionary<int, int> _hunt; // what each man has done in this turn; null = no hunt

        // As a player who attacks: whoever sees an alien shoots as long as his time units last, the others go up to eight tiles nearer, twice at most, and shoot then.
        internal static void Hunt(World w) { if (_now != null && !_now.Over && Living(w, true).Count == 0) TurnEnds(w); /* the last one fell in our turn: now the count is final */ Volley(w); _hunt = new Dictionary<int, int>(); }

        private static void Hunts(World w, Entity man)
        {
            _hunt.TryGetValue(man.ID, out int done); if (done >= 100 + 6) return;
            var foes = man.HasVisibleCombatants() ? man.VisibleCombatants().value.Where(e => man.IsHostileTo(e) && e.IsCombatantConscious() && TacticsSystem.IsAlien(e.Controller()?.Value)).ToList() : new List<Entity>();
            var shot = foes.Count == 0 ? null : GCAISystem.FindBestAttack(man, 0, foes);
            if (shot != null && shot.TimeUnits <= man.TimeUnits().Value)
            {
                _hunt[man.ID] = Math.Max(100, done) + 1; _volley.Enqueue(man); // who has shot stays where he is
                w.HandleEvent(new ResolveConflictActParameters(shot).CreateActCommand(userInitiated: true, allowQueueing: true, Mathf.RoundToInt(w.GetMission().Rounds().Value)));
            }
            else if (done < 2 && foes.Count == 0) { _hunt[man.ID] = done + 1; _volley.Enqueue(man); Go(w, man); }
        }

        internal static bool Silent(World w) => _volley.Count == 0 && !w.GetSystem<ActionSystem>().IsBusy;

        internal static void Frame(World w)
        {
            if (_volley.Count == 0 || w.GetSystem<ActionSystem>().IsBusy) return;
            Entity man = _volley.Dequeue();
            if (!man.IsCombatantConscious() || !man.HasAddress()) return;
            if (_hunt != null) { Hunts(w, man); return; }
            if (_goes.Remove(man.ID)) { Go(w, man); return; }
            if (!man.HasVisibleCombatants()) return;
            var foes = man.VisibleCombatants().value.Where(e => man.IsHostileTo(e) && e.IsCombatantConscious() && TacticsSystem.IsAlien(e.Controller()?.Value)).ToList();
            var shot = foes.Count == 0 ? null : GCAISystem.FindBestAttack(man, 0, foes);
            if (shot == null || shot.TimeUnits > man.TimeUnits().Value) return;
            w.HandleEvent(new ResolveConflictActParameters(shot).CreateActCommand(userInitiated: true, allowQueueing: true, Mathf.RoundToInt(w.GetMission().Rounds().Value)));
        }
    }
}
