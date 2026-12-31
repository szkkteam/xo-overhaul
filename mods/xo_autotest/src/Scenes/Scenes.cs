using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Artitas;
using Artitas.Systems;
using Common.Boards;
using Common.Boards.System;
using Common.Content;
using GroundCombat.Utils;
using HarmonyLib;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Systems;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Boards.Natures;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Systems.AI;
using Xenonauts.GroundCombat.Utils;
using XoOverhaul.Tactics.Plan;
using static XoAutoTest.Commands;

namespace XoAutoTest
{
    /// <summary>Puts our men, a group of aliens and a scout where a plan of the overhaul can be seen, and counts from which side the aliens attack.</summary>
    internal static class Scenes
    {
        private sealed class Set { public string Kind; public string[] Names; public int Count; public World In; public List<Entity> Men, Group; public Entity Scout; public Place Place; }
        private static Set _last;

        internal static void Register()
        {
            All["@reset scenes"] = new Action<World, string[]>((w, a) => { _last = null; _attacks.Clear(); _calm.Clear(); });
            Commands.Register("scene", "rear|rush|bait MAN[,MAN..] ALIEN,ALIEN,.. SCOUT finds a place on this map where the plan works in a rehearsal, and puts them there; the men look at the scout (bait: at the corner). `scene again` = everybody back there; `scene come` = the first man steps round the corner (bait). The scout should be a reaper that is frozen", (w, a) =>
            {
                if (!Game.IsTactical(w)) throw new UsageException("not in a mission");
                string kind = Arg(a, 0);
                if (kind == "again") { Back(w, Who(w, Last())); return; }
                if (kind == "come") { Come(w, Who(w, Last())); return; }
                if (kind != "rear" && kind != "rush" && kind != "bait") throw new UsageException("scene rear|rush|bait MEN ALIENS SCOUT, scene again, scene come");
                var men = Arg(a, 1).Split(',');
                _last = Make(w, Who(w, new Set { Kind = kind, Count = men.Length, Names = men.Concat(Arg(a, 2).Split(',')).Concat(new[] { Arg(a, 3) }).ToArray() }));
            });
            Commands.Register("calm", "UNIT|soldier:* [off] his morale stays full, so he never panics or goes berserk; again after loading", (w, a) =>
            {
                foreach (var u in Tac.Units(w, Arg(a, 0))) if (Arg(a, 1, "on") == "off") _calm.Remove(u); else _calm.Add(u);
            });
            Commands.Register("attacks", "count the attacks of the aliens on our men from here on, by the side they come from", (w, a) => { Hook(); _attacks.Clear(); });
            RegisterCheck("attacks?", "all|side|back <op> <n> since `cmd attacks`: side = more than 60 degrees off where the man looks (the back too), back = more than 120", (w, a) =>
            {
                if (!_hooked) throw new UsageException("cmd attacks first");
                float from = Arg(a, 0) == "all" ? -1 : a[0] == "side" ? 60 : a[0] == "back" ? 120 : throw new UsageException("all, side or back");
                L.Info("ATTACK", _attacks.Count + " attacks on our men, degrees off their front: " + string.Join(" ", _attacks.Select(x => x.ToString("0"))));
                return Compare(_attacks.Count(x => x > from), a, 1);
            });
        }

        private static Set Last() => _last ?? throw new UsageException("no `cmd scene` in this script yet");

        // By name, new after every load.
        private static Set Who(World w, Set s)
        {
            if (s.In == w) return s;
            var all = s.Names.Select(x => Tac.Unit(w, x)).ToList();
            s.Men = all.Take(s.Count).ToList(); s.Group = all.Skip(s.Count).Take(all.Count - s.Count - 1).ToList(); s.Scout = all.Last(); s.In = w; return s;
        }

        // ---- the place
        private static Set Make(World w, Set s)
        {
            var settings = Reader.Load(SettingsFile());
            int floors = Tac.Board(w).BoardParam.floors;
            foreach (bool careful in new[] { true, false })
            {
                var ground = Read(w, careful); string line = "nothing tried"; int refused = 0;
                foreach (var p in SceneSearch.Find(s.Kind, ground, settings, s.Men.Count, s.Group.Select(Read).ToList(), Read(s.Scout), 1, 15, x => line = x))
                {
                    s.Place = p; string no = Put(w, s);
                    if (no != null) { L.Info("SCENE", "place refused, " + no); if (++refused >= 25) break; continue; }
                    if (!careful) L.Warn("SCENE", "something that explodes is near our men");
                    if (p.Good < p.Of) L.Warn("SCENE", "no sure place on this map: this one worked " + p.Good + " times of " + p.Of);
                    L.Info("SCENE", s.Kind + ": men at " + string.Join(" ", p.Men) + ", aliens at " + string.Join(" ", p.Group) + ", scout at " + p.Scout + ", they look at " + p.Look + (ground.Land.Ship is Tile ship ? ", dropship " + ship : "") + ". Rehearsal " + p.Good + "/" + p.Of + ": " + p.Says + " (" + line + ")");
                    return s;
                }
                L.Info("SCENE", (careful ? "no place without explosives near: " : "no place: ") + line + ", " + refused + " refused by the game");
            }
            throw new UsageException("no place for '" + s.Kind + "' on this map (" + floors + " floors)");
        }

        // Everybody off to spare tiles first, so that nobody is put on a tile that another one of them still holds. Null = done, else why not.
        private static string Put(World w, Set s)
        {
            var p = s.Place; var who = s.Men.Concat(s.Group).Concat(new[] { s.Scout }).ToList();
            var to = p.Men.Concat(p.Group).Concat(new[] { p.Scout }).Select(t => At(w, t)).ToList();
            foreach (var u in who) if (!Tac.Alive(u)) throw new UsageException(Tac.Describe(u) + " is dead");
            var spare = Tac.FreeTilesAround(w, to[0], 60, 400).Where(t => !to.Any(x => Tac.SameTile(x, t))).Take(who.Count).ToList();
            if (spare.Count < who.Count) return "no spare tiles";
            for (int i = 0; i < who.Count; i++) Tac.Put(who[i], spare[i]);
            var taken = to.Where(t => !Tac.Free(w, t)).ToList();
            if (taken.Count > 0) return "taken or blocked: " + string.Join(" ", taken.Select(Tac.Str));
            for (int i = 0; i < who.Count; i++) Tac.Put(who[i], to[i]);
            foreach (var m in s.Men) if (!Tac.SameTile(Tac.Where(m), At(w, p.Look))) Tac.Face(m, At(w, p.Look));
            Tac.Face(s.Scout, to[0]);
            var sight = w.GetSystem<SightSystem>();
            if (!sight.CalculateIsCombatantVisibleFor(s.Scout, s.Men[0])) return "the scout does not see our man";
            foreach (var g in s.Group) foreach (var m in s.Men)
            {
                Tac.Face(g, Tac.Where(m)); if (sight.CalculateIsCombatantVisibleFor(g, m)) return Tac.Describe(g) + " sees our man";
                if (sight.CalculateIsCombatantVisibleFor(m, g)) return "our man sees " + Tac.Describe(g);
            }
            return null;
        }

        private static void Back(World w, Set s)
        {
            string no = Put(w, s); if (no != null) throw new UsageException("the scene does not fit any more: " + no);
            L.Info("SCENE", "everybody back in the place for '" + s.Kind + "'");
        }

        private static void Come(World w, Set s)
        {
            if (s.Place.Mouth == null) throw new UsageException("only for `scene bait`");
            var corner = At(w, s.Place.Mouth.Value); var sight = w.GetSystem<SightSystem>();
            var to = Tac.FreeTilesAround(w, corner, 4, 40).Where(t => s.Group.All(g => !Tac.Alive(g) || Tac.Where(g).EuclidTileDistanceTo(t) >= 2)).Cast<Address?>().FirstOrDefault() ?? throw new UsageException("no free tile at the corner");
            Tac.Put(s.Men[0], to);
            var near = s.Group.Where(Tac.Alive).OrderBy(g => Tac.Where(g).EuclidTileDistanceTo(to)).FirstOrDefault(); if (near != null) Tac.Face(s.Men[0], Tac.Where(near));
            L.Info("SCENE", Tac.Describe(s.Men[0]) + " steps round the corner to " + Tac.Str(to) + "; in the free line of " + s.Group.Count(g => Tac.Alive(g) && sight.CalculateIsAddressVisibleFor(g, to)) + " of them as they look now");
        }

        // ---- the map
        private static Address At(World w, Tile t) => Address.ConstructTile(t.Floor, t.X, t.Y, Tac.Board(w).BoardParam);
        private static Tile TileOf(Address a) => new Tile(BoardParam.SlotsToTiles(a.i), BoardParam.SlotsToTiles(a.j), a.floor);

        private static Man Read(Entity e) => new Man { Id = e.ID, Species = e.BodyIdentifier()?.species?.value ?? "", Rank = e.Rank()?.value ?? "", Health = e.HitPoints().Maximum, TimeUnits = e.TimeUnits().Maximum, Melee = GCAISystem.IsMelee(e) };

        private static Ground Read(World w, bool careful)
        {
            var b = Tac.Board(w); var p = b.BoardParam;
            Tile? ship = null;   // as in Tactics/Terrain.cs
            using (var at = w.FindRegionsAsAddressSet(GroundCombatConstants.TaxonomyConstants.REGION_SPAWN_XENONAUTS, "spawn/xenonauts/dropship"))
                if (at.target.Count > 0) ship = new Tile((int)at.target.Average(a => BoardParam.SlotsToTiles(a.i)), (int)at.target.Average(a => BoardParam.SlotsToTiles(a.j)));
            var danger = new HashSet<Tile>();
            if (careful) for (int x = 0; x < p.widthInTiles; x++) for (int y = 0; y < p.depthInTiles; y++)
            {
                var a = Address.ConstructTile(0, x, y, p); if (!a.isValid) continue;
                var things = b.GetSlot(a)?.GetEntities(); if (things != null && things.Any(e => e != null && e.HasEnvironmentEffect() && e.HasHitPoints())) danger.Add(new Tile(x, y, 0));
            }
            return new Ground(p.floors, p.width, p.slotsPerFloor / p.width, Copy(b.AccessRawNatureCacheSegment<Sight>()), Copy(b.AccessRawNatureCacheSegment<Pathing>()), Copy(b.AccessRawNatureCacheSegment<Cover>()), ship, danger);
        }

        private static int[] Copy(Common.DataStructures.ArraySegmentSlim<int> from) { var a = new int[from.Count]; Array.Copy(from.Array, from.Offset, a, 0, a.Length); return a; }

        private static string SettingsFile() =>
            AssetReference.ContentManager.GetConfig().GetAllActiveContentPacks().Select(p => Path.Combine(p.path, "assembly/common/tactics.json")).FirstOrDefault(File.Exists) ?? throw new UsageException("no active mod with assembly/common/tactics.json");

        // ---- calm
        private static readonly HashSet<Entity> _calm = new HashSet<Entity>();
        private static bool Upset(Entity u) => u.HasMorale() && u.Morale().Value < u.Morale().Maximum;

        internal static void Tick()
        {
            if (_calm.Count == 0) return;
            World w = Game.World; if (w == null || Game.Transitioning || !Game.IsTactical(w)) return;
            _calm.RemoveWhere(u => u.World != w || !Tac.Alive(u));
            if (_calm.Any(Upset)) w.QueueTask(() => { foreach (var u in _calm.Where(u => u.World == w && Tac.Alive(u) && Upset(u)).ToList()) u.DeltaMorale(u.Morale().Maximum - u.Morale().Value); });
        }

        // ---- attacks
        private static readonly List<float> _attacks = new List<float>();
        private static bool _hooked;

        private static void Hook()
        {
            if (_hooked) return;
            new Harmony("xo.autotest.scenes").Patch(AccessTools.DeclaredMethod(typeof(GCMetricsSystem), nameof(GCMetricsSystem.RecordAIAttack)), prefix: new HarmonyMethod(typeof(Scenes), nameof(AttackPre)));
            _hooked = true;
        }

        public static void AttackPre(Entity actor, BaseConflict attack)
        {
            try
            {
                Entity man = attack?.Target; if (man == null || !man.HasAddress() || !actor.HasAddress() || !Tac.IsUnit(man) || Tac.SideName(man) != "xenonauts" || Tac.SideName(actor) != "alien") return;
                Vector3 d = Tac.Where(actor).position - Tac.Where(man).position; d.y = 0;
                float off = d.sqrMagnitude < 0.01f ? 0 : Vector3.Angle(d, man.Direction().value.ToWorldSpace());
                _attacks.Add(off); L.Info("ATTACK", Tac.Describe(actor) + " at " + Tac.Str(Tac.Where(actor)) + " attacks " + Tac.Describe(man) + " at " + Tac.Str(Tac.Where(man)) + ", " + off.ToString("0") + " degrees off his front");
            }
            catch (Exception e) { L.Ex("ATTACK", e); }
        }
    }
}
