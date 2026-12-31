using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using Artitas;
using Artitas.Core.Utils;
using Artitas.Utils;
using Common.Boards;
using Common.Boards.System;
using Common.Components;
using Common.Content;
using Common.Content.DataStructures;
using HarmonyLib;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Systems;
using Xenonauts.Common.Util;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Boards.Natures;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.Strategy;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Data.Missions;
using Xenonauts.Strategy.Factories;
using Xenonauts.Strategy.Systems;
using Xenonauts.Common.Components.Item;

namespace XoOverhaul.Strikes
{
    // Commands for our own test harness (mods/xo_autotest, tools/harness), names s8.*. Does nothing at all without it.
    internal static class StrikeCommands
    {
        private static readonly Harmony Fault = new Harmony("xo.strikes.fault");
        private static Entity _victim;
        private static float _hp;

        internal static void Bind()
        {
            if (!(AppDomain.CurrentDomain.GetData("xo.autotest") is Dictionary<string, Delegate> all)) return;
            void C(string name, Action<World, string[]> run) => all[name] = run;
            void Q(string name, Func<World, string[], bool> ask) => all[name] = ask;

            C("s8.give", Give);                                                  // UNIT <item file> [n]: onto the belt, the game's rules decide about room
            Q("s8.sky?", (w, a) => { Overhaul.Log.Error($"[xo] test: map {w.GetMission().GCStateConfiguration().value.ResolvedMap.Descriptor}, biome {w.GetMission().Biome().value}: {Sky.Closed(w) ?? "open sky"}"); return Sky.Closed(w) == null == (a[0] == "open"); }); // open|closed
            C("s8.raid", (w, a) => {                                             // on the geoscape: the crew of a UFO (air.ufo) stands in our base, as RetaliationMission.ProcessOutcomeEffects does it
                var def = (XenonautBaseMissionDefinition)AssetReference.Asset<MissionDefinition>("xenonaut_base/xenonaut_base^default", GameScreens.Strategy).Get().Copy();
                Entity ufo = w.FindAllEntitiesMatching(StrategyAircraftArchetypes.AlienAircraft.Matcher).FirstOrDefault(u => u.HasSquadronLeader()) ?? throw new InvalidOperationException("no UFO: air.ufo first");
                def.UFO = ufo;
                def.Target = w.GetSystem<GeoBaseSystem>().GetAliveGeoBases().First();
                def.Initialize(w);
                def.CreateInstance(w, Reference.Live((MissionDefinition)def), ufo.Squadron().Value.ParticipatingMission().Value).Mission().Start();
            });
            Q("s8.effects?", (w, a) => Cmp(a[0], Effects(w, a[0]).Count, a, 1)); // <start of the file name> op n: marks, zones, shells on the map
            Q("s8.tiles?", (w, a) => Cmp("tiles of " + a[0], Tiles(w, a[0]).Count, a, 1));
            Q("s8.inside?", (w, a) => { var t = Tiles(w, a[0]); int o = t.Count(x => !ZoneHooks.OnMap(w.GetSystem<BoardSystem>().Board, x)); Overhaul.Log.Error($"[xo] test: {a[0]} on {t.Count} tiles, {o} outside the map"); return t.Count > 0 && o == 0; }); // <start of the file name>: there are some, and none in the black border
            Q("s8.covers?", (w, a) => Tiles(w, a[0]).Contains(Tile(w, a[1])));   // <start of the file name> TILE
            Q("s8.under?", (w, a) => Tiles(w, "xo_shell_" + a[0]).All(Tiles(w, "xo_zone_" + a[0]).Contains)); // <key>: every shell lies in its zone
            Q("s8.warned?", (w, a) => Effects(w, "xo_shell_").Where(e => ZoneHooks.IsShell(Strike.FileOf(e))).All(e => ZoneHooks.Note(e, ZoneHooks.WARNED) > 0));
            Q("s8.rounds?", (w, a) => Cmp("rounds to the impact", w.GetSystem<StrikeSystem>().Marks().Where(m => m.Strike.Key == a[0]).Select(m => m.Rounds).DefaultIfEmpty(-1).Max(), a, 1)); // <key> op n
            Q("s8.left?", (w, a) => Cmp(a[0] + " left", Battery.Left(w, Key(a[0])), a, 1)); // <key> op n
            Q("s8.fair?", (w, a) => Cmp(a[0] + " counted", Key(a[0]).PerMission - Battery.Left(w, Key(a[0])), new[] { Effects(w, "xo_mark_" + a[0]).Count.ToString() }, 0)); // <key>: in the turn of the throw, as many counted as marks lie
            C("s8.drop", Drop);                                                  // <item file> TILE [TILE of the thrower]: lands there exactly, without range, cost and scatter; counted like a throw
            C("s8.spot", Spot);                                                  // <name> floors|cover|edge TILE: remember the nearest tile with a free floor right above it, with solid cover on its floor, or beside the black border
            Q("s8.has?", (w, a) => Cmp(a[0] + " " + a[1], Units(w, a[0]).Sum(u => u.InventorySlots().GetInventory().Count(i => Strike.Same(Strike.FileOf(i), a[1]))), a, 2)); // ours|others <item file> op n
            C("s8.fault", (w, a) => { Heal(); if (a[0] == "on") Fault.Patch(AccessTools.DeclaredMethod(typeof(StrikeSystem), "LayZone"), prefix: new HarmonyMethod(typeof(StrikeCommands), nameof(NoZone))); }); // on|off: no zone can be laid
            C("s8.under", (w, a) => {                                            // UNIT <start of the file name>: onto the first such shell; from now on s8.hurt? asks for him
                Address t = Tiles(w, a[1]).First();
                all["put"].DynamicInvoke(w, new[] { a[0], $"{Test("Tac", "X", t)},{Test("Tac", "Z", t)},{t.floor}" });
                _victim = Unit(w, a[0]); _hp = _victim.HitPoints().Value;
            });
            Q("s8.hurt?", (w, a) => _victim != null && (!_victim.IsAlive() || _victim.HitPoints().Value < _hp));
            C("s8.near", (w, a) => AirSupportModule.Near = Num(a[0]));           // <range>: how far our fighters may be from the site
            C("s8.rank", (w, a) => Unit(w, a[0]).AddRank(((Rank)AccessTools.Method(typeof(Rank), a[1]).Invoke(null, null)).value));  // UNIT Sergeant. Never ToString(): it gives "Rank:sergeant"
            Q("s8.rank?", (w, a) => { string rank = Unit(w, a[0]).Rank()?.value; Overhaul.Log.Error($"[xo] test: rank '{rank}'"); return string.Equals(rank, a[1], StringComparison.Ordinal); }); // UNIT sergeant: exactly as it is stored
            C("s8.promote", (w, a) => {                                          // <points>, on the geoscape: all our soldiers earn them (17 = sergeant) and are promoted by the game's own code
                foreach (Entity actor in w.FindAllEntitiesMatching(XenonautsArchetypes.CanGainExperience.Matcher).Where(e => e.Owner().Value.Name().Equals(XenonautsConstants.Players.XENONAUT) && e.HitPoints() > 0).ToList())
                {
                    actor.Add(new ExperienceComponent { [ExperienceComponent.Attribute.Rank] = Num(a[0]) });
                    StrategyExperienceSystem.ProcessLevelUp(actor);
                }
            });
            C("s8.broke", (w, a) => { var u = Unit(w, a[0]); w.GetSystem<RallySystem>().Break(u); u.DeltaTimeUnits(-u.TimeUnits().Value); }); // UNIT: what a panic leaves behind
            C("s8.blow", (w, a) => { var u = Unit(w, a[0]); w.GetSystem<RallySystem>().Blow(u, RallySystem.WhistleOf(u) ?? throw new ArgumentException("he has no whistle")); });
            C("s8.morale", (w, a) => { var u = Unit(w, a[0]); u.DeltaMorale(Num(a[1]) - u.Morale().Value); });
            Q("s8.morale?", (w, a) => Cmp("morale", Unit(w, a[0]).Morale().Value, a, 1));
            Q("s8.tupart?", (w, a) => { var t = Unit(w, a[0]).TimeUnits(); return Cmp("percent of his time units", 100 * t.Value / t.Maximum, a, 1); });
            Q("s8.whistle?", (w, a) => Strike.Same(WhistleButton.State, a[0]));  // on|off|none: the button of the selected soldier
            C("@reset s8", (w, a) => { Heal(); _victim = null; AirSupportModule.Near = AirSupportModule.REACH; });
        }

        private static void Heal() => Fault.UnpatchAll(Fault.Id);

        public static void NoZone() => throw new InvalidOperationException("test: no zone");

        private static void Give(World w, string[] a)
        {
            Entity unit = Unit(w, a[0]);
            Template_(a[1], out var item);
            for (int i = a.Length > 2 ? (int)Num(a[2]) : 1; i > 0; i--)
                Test("Gear", "Add", w, Test("Gear", "Slot", unit, CombatantSlots.Belt()), Test("Gear", "Make", w, item));
        }

        private static void Template_(string id, out IReference<Template> item)
        {
            var asset = AssetReference.Asset<Template>("item/weapon/" + id, GameScreens.GroundCombat);
            if (!asset.Exists()) throw new ArgumentException("no item " + id);
            item = asset;
        }

        private static void Drop(World w, string[] a)
        {
            Template_(a[0], out var item);
            Template file;
            using (AssetReference.ContentManager.SetLoadingRule(LoadingRule.Immediate)) file = item.Get();
            Entity thing = (Entity)Test("Gear", "Make", w, item);
            Address at = Tile(w, a[1]), from = a.Length > 2 ? Tile(w, a[2]) : at;
            var strike = Strike.OfItem(a[0]);
            if (Battery.Limited(strike)) Battery.Use(w, strike);
            var blast = (DamageVectorComponent.ExplosionVector)thing.DamageVector();
            ExplosionDamage.SpawnExplosionEffects(w, at, new List<Address> { at }, w.GetSystem<BoardSystem>().Board, blast.SpawnOnExplosion, from, Optional<DamageTypeComponent>.None);
            thing.Delete();
        }

        private static void Spot(World w, string[] a)
        {
            var board = w.GetSystem<BoardSystem>().Board;
            Address start = Tile(w, a[2]);
            bool Free(Address t) => t.isValid && board.IsAnySet(t, Pathing.Walkable) && !board.IsAnySet(t, Pathing.Impassable | Pathing.Occupied);
            bool Fits(Address t) => a[1] == "floors" ? Free(t) && t.floor + 1 < board.BoardParam.floors && Free(new Address(t.floor + 1, t.i, t.j, board.BoardParam))
                : a[1] == "cover" ? t.isValid && board.IsAnySet(t, Pathing.Walkable) && board.IsAnySet(t, Pathing.Impassable) && t.GetNeighbours(AddressType.Centre, allowIllegal: false).Any(Free)
                : a[1] == "edge" ? Free(t) && ZoneHooks.OnMap(board, t) && t.GetNeighbours(AddressType.Centre, allowIllegal: false).Any(n => !ZoneHooks.OnMap(board, n))
                : throw new ArgumentException("floors, cover or edge");
            var found = (from i in Enumerable.Range(-60, 121) from j in Enumerable.Range(-60, 121) orderby i * i + j * j select new Address(start.floor, start.i + 2 * i, start.j + 2 * j, board.BoardParam))
                .Where(Fits).Cast<Address?>().FirstOrDefault() ?? throw new InvalidOperationException("this map has no such tile near by");
            Test("Tac", "Mark", a[0], found);
            Overhaul.Log.Error($"[xo] test: {a[1]} at {found}");
        }

        private static List<Entity> Effects(World w, string start) => w.GetSystem<StrikeSystem>().Find(f => f != null && f.StartsWith(start, StringComparison.OrdinalIgnoreCase));

        private static HashSet<Address> Tiles(World w, string start) =>
            new HashSet<Address>(Effects(w, start).Where(e => e.HasFootprint()).SelectMany(e => e.Footprint().value).Where(t => t.addressType == AddressType.Centre));

        private static List<Entity> Units(World w, string side) => w.FindGroup<CombatantsGroup>().Where(c => c.HasInventorySlots()
            && Tools.IsOurs(c) == (side == "ours")).ToList();

        private static Strike Key(string key) => Strike.All.FirstOrDefault(s => s.Key == key) ?? throw new ArgumentException("no strike " + key);

        private static object Test(string type, string method, params object[] args) =>
            (AccessTools.Method(AccessTools.TypeByName("XoAutoTest." + type), method) ?? throw new MissingMethodException($"XoAutoTest.{type}.{method}")).Invoke(null, args);

        private static Entity Unit(World w, string name) => (Entity)Test("Tac", "Unit", w, name);
        private static Address Tile(World w, string name) => (Address)Test("Tac", "Tile", w, name);
        private static float Num(string s) => float.Parse(s, CultureInfo.InvariantCulture);

        private static bool Cmp(string what, float x, string[] a, int i)
        {
            string op = a.Length > i + 1 ? a[i] : "==";
            float y = Num(a[a.Length > i + 1 ? i + 1 : i]);
            Overhaul.Log.Error($"[xo] test: {what} {x:0.##} {op} {y}?");
            switch (op)
            {
                case "==": return Mathf.Abs(x - y) < 0.01f;
                case ">": return x > y;
                case ">=": return x >= y;
                case "<": return x < y;
                case "<=": return x <= y;
                default: throw new ArgumentException("unknown operator " + op);
            }
        }
    }
}
