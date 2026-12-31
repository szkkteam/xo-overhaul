using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Utils;
using Common.Boards;
using Common.Components;
using Common.Content;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using HarmonyLib;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Components.Item;
using Xenonauts.Common.Systems;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Boards.Natures;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Systems.Objectives;
using Xenonauts.GroundCombat.Utils;
using static XoAutoTest.Commands;

namespace XoAutoTest
{
    /// <summary>Entry point of its own, so that no other file has to name it: the game creates every IContentPackLifecycle of a DLL.</summary>
    public sealed class RepairTestMod : IContentPackLifecycle
    {
        public void Create(ContentPackState pack, Harmony patcher)
        {
            if (string.IsNullOrEmpty(Environment.GetEnvironmentVariable("XO_AUTOTEST"))) return;
            try { RepairTests.Register(); } catch (Exception e) { L.Ex("BOOT repairs", e); }
        }
        public void Destroy() { }
        public void OnWorldCreate(IContentPackLifecycle.Section section, WeakReference<World> world) { }
        public void OnWorldDispose(IContentPackLifecycle.Section section, WeakReference<World> world) { }
        public IEnumerable<Common.Content.Descriptor> GetRequiredAssets(IContentPackLifecycle.Section section) => Enumerable.Empty<Common.Content.Descriptor>();
    }

    /// <summary>For the repairs of 2026-12-23 (docs/design/slice-9-handoff/last-review.md): data raids, mines under smoke, paint behind a cloak, destroyed guns.</summary>
    internal static class RepairTests
    {
        internal static void Register()
        {
            Commands.All["@reset repairs"] = new Action<World, string[]>((w, a) => _paths.Clear());

            // ---- data raid
            Commands.Register("raid.crew", "<n> only the first n men of ours stay in this mission, the others are killed (room in the dropship)", (w, a) =>
            {
                NeedTactical(w); Tac.Killed.Clear();
                foreach (var u in Tac.Units(w, "soldier:*").Where(u => Tac.Alive(u) && !HomeCrew.Machine(u)).Skip((int)Num(a, 0)).ToList()) { u.HitPointsToMinimum(); Tac.Killed.Add(u); }
                L.Info("RAID", Tac.Killed.Count + " men taken out");
            });
            Commands.Register("raid.give", "UNIT <n>|rest he gets n pieces of the mission's data out of the consoles into his backpack or belt; rest = what is still missing with all that is carried", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)); var all = Data(w);
                int n = Arg(a, 1) == "rest" ? Raid(w).ResourcesRequired - all.Count(i => Holder(i) is Entity h && (h.IsTaggedAsMission() || h.IsLinkedToController(Game.Player(w)))) : (int)Num(a, 1);
                var free = all.Where(i => Holder(i) is Entity h && !h.IsTaggedAsMission() && !h.IsMemberOfCombatants()).Take(n).ToList();
                if (n < 1 || free.Count < n) throw new UsageException("wanted " + n + ", the consoles hold " + free.Count + " of " + all.Count + " pieces");
                foreach (var i in free) Hand(w, u, i);
                L.Info("RAID", Tac.Describe(u) + " got " + n + ": " + string.Join(", ", free.Select(i => (i.HasName() ? i.Name().value : "?") + "#" + i.ID)));
            });
            RegisterCheck("raid.needs?", "<op> <n> pieces of data for a victory", (w, a) => Compare(Raid(w).ResourcesRequired, a, 0));
            RegisterCheck("raid.extracted?", "<op> <n> pieces the game counts as brought out; false when one of them counts twice", (w, a) =>
            {
                var list = w.FindTagged<MissionTag>().MissionReports().Get<AbortCollectionMissionObjectiveReport>().registers.Select(r => r.Item).ToList(); int stored = Data(w).Count(i => Holder(i)?.IsTaggedAsMission() == true);
                L.Info("RAID", list.Count + " counted, " + list.Distinct().Count() + " different ones, " + stored + " in the mission's store");
                bool ok = Compare(list.Count, a, 0); if (list.Count != list.Distinct().Count() || stored != list.Count) { Commands.Reason = "counted " + list.Count + ", different " + list.Distinct().Count() + ", stored " + stored; return false; }
                return ok;
            });
            RegisterCheck("raid.carries?", "UNIT <op> <n> pieces of data on him", (w, a) => { Entity u = Tac.Unit(w, Arg(a, 0)); return Compare(Data(w).Count(i => Holder(i) == u), a, 1); });
            RegisterCheck("raid.over?", "the mission has ended or is ending", (w, a) => Game.MissionOver || Tac.Concluding(w));
            RegisterCheck("raid.inside?", "UNIT stands in the extraction zone", (w, a) => Zone(w).Contains(Tac.Where(Tac.Unit(w, Arg(a, 0)))));
            Commands.Register("raid.gate", "NAME UNIT marks NAME.to, a place for him in the extraction zone with as much of the zone around it as possible, and NAME.from, the nearest place well outside from which he has a way there; a big machine gets places for its nine tiles", Gate);
            Commands.Register("raid.place", "UNIT TILE relocated at once, a big machine with all inside; no walk, so the game takes no data from him", (w, a) => Place(w, Tac.Unit(w, Arg(a, 0)), Tac.Tile(w, Arg(a, 1))));
            Commands.Register("raid.into", "UNIT MACHINE GATE he is put into the extraction zone where the way of MACHINE between GATE.from and GATE.to stays open; no walk", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)), m = Tac.Unit(w, Arg(a, 1)); Address from = Tac.Tile(w, "mark:" + Arg(a, 2) + ".from"), to = Tac.Tile(w, "mark:" + a[2] + ".to"), old = Tac.Where(u);
                foreach (var t in Zone(w).Where(t => Far(t, to) > 1 && Tac.Free(w, t)).OrderByDescending(t => t.EuclidTileDistanceTo(from)).Take(40).ToList())
                {
                    Place(w, u, t);
                    if (Tac.PathCost(w, m, to, from) != null) { L.Info("RAID", Tac.Describe(u) + " waits in the zone at " + Tac.Str(t)); return; }
                }
                Place(w, u, old); throw new UsageException("no tile in the zone that leaves the way open");
            });
            Commands.Register("raid.turn", "MACHINE turned on the spot (no TU) so that the next one who gets out lands in the extraction zone: they get out at its back", (w, a) =>
            {
                Entity m = Tac.Unit(w, Arg(a, 0)); if (!Big(m)) throw new UsageException(a[0] + " is no big machine"); Address mid = Tac.Where(m); var zone = Zone(w); const string RULES = "XoOverhaul.BigMachines.Machines";
                bool Asks(string rule, params object[] x) => (bool)Call(RULES, rule).Invoke(null, x);
                // the same tiles in the same order as RidersModule.Leave
                var spots = ((IEnumerable<Address>)Call(RULES, "Around").Invoke(null, new object[] { mid, 2 })).Where(t => !Asks("InSquare", mid, t) && Asks("TileIsFree", Tac.Board(w), t) && Asks("IsBeside", mid, t)).ToList();
                for (int x = -1; x <= 1; x++) for (int z = -1; z <= 1; z++)
                {
                    if (x == 0 && z == 0 || spots.Count == 0) continue;
                    var ahead = new Address(mid.floor, mid.i + 2 * x, mid.j + 2 * z, mid.boardParam); Vector3 back = -Direction.Construct((ahead.position - mid.position).normalized).ToWorldSpace();
                    Address spot = spots.OrderBy(s => -Vector3.Dot((s.position - mid.position).normalized, back.normalized)).First(); if (!zone.Contains(spot)) continue;
                    Tac.Face(m, ahead); L.Info("RAID", Tac.Describe(m) + " turned, the next one gets out at " + Tac.Str(spot)); return;
                }
                throw new UsageException("of " + spots.Count + " free tiles beside it " + spots.Count(zone.Contains) + " lie in the zone, none of them at its back however it stands");
            });
            Commands.Register("raid.out", "UNIT MACHINE he alone gets out, as a click on his portrait", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)), m = Tac.Unit(w, Arg(a, 1)); object riders = Field("XoOverhaul.BigMachines.MachinesModule", "Riders") ?? throw new UsageException("the machines are off");
                if (AccessTools.Method(riders.GetType(), "LeaveByOrder").Invoke(riders, new object[] { m, u }) is string why) throw new UsageException(why);
            });

            // ---- mines and smoke
            Commands.Register("mines", "NAME marks NAME1, NAME2 ... where the proximity grenades really lie, in the order they were made", (w, a) =>
            {
                var l = Mines(w); if (l.Count == 0) throw new UsageException("no mine lies on the map");
                for (int i = 0; i < l.Count; i++) { Tac.Mark(Arg(a, 0) + (i + 1), l[i].Address().value); L.Info("MINE", a[0] + (i + 1) + ": " + (l[i].HasFootprint() ? l[i].Footprint().value.Count(t => t.addressType == AddressType.Centre) : 0) + " tiles" + (l[i].HasPriority() ? ", priority " + l[i].Priority().value : "")); }
            });
            RegisterCheck("mines?", "<op> <n> proximity grenades that lie there and have not gone off", (w, a) => { NeedTactical(w); return Compare(Mines(w).Count, a, 0); });
            Commands.Register("smoke", "TILE <r> the game's smoke grenade goes off there: smoke on every tile within r", (w, a) =>
            {
                Address at = Tac.Tile(w, Arg(a, 0)); float r = Num(a, 1); Entity g = Gear.Make(w, Gear.ItemTemplate("grenade_smoke", "weapon"));
                var tiles = new List<Address>(); int n = Mathf.CeilToInt(r);
                for (int x = -n; x <= n; x++) for (int z = -n; z <= n; z++) { var t = new Address(at.floor, at.i + 2 * x, at.j + 2 * z, at.boardParam); if (t.isValid && t.EuclidTileDistanceTo(at) <= r && !Walled(w, t)) tiles.Add(t); }
                ExplosionDamage.SpawnExplosionEffects(w, at, tiles, Tac.Board(w), ((DamageVectorComponent.ExplosionVector)g.DamageVector()).SpawnOnExplosion, at, Optional<DamageTypeComponent>.None);
                g.Delete(); L.Info("MINE", "smoke on " + tiles.Count + " tiles around " + Tac.Str(at));
            });
            RegisterCheck("clouded?", "TILE smoke, fire or gas lies on this tile (a mine does not count)", (w, a) =>
            {
                Address t = Tac.Tile(w, Arg(a, 0)); var mines = Mines(w);
                return Tac.Board(w).GetEntitiesIn(t).Any(e => e.HasGameLogic() && e.GameLogic().IsEnvironmentEffect && e.HasPriority() && !mines.Contains(e));
            });

            // ---- paint of a body, also behind a cloak
            RegisterCheck("cloaked?", "UNIT his cloak is on, as drawn and by the rule of the game (wait 3 after a change: it takes two seconds). A common Wraith walks visible: a wound switches it on, the next wound or the start of his own turn off; our Stalker the other way round", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)); var c = Cloak(u) ?? throw new UsageException(a[0] + " has no cloak on his model"); int fades = ((IDictionary)AccessTools.Field(c.GetType(), "_activeFades").GetValue(c)).Count;
                if (fades > 0) throw new UsageException("his cloak is still changing: wait 3 first");
                bool drawn = (bool)AccessTools.Field(c.GetType(), "_cloaked").GetValue(c); var rule = u.History().GetCloak();
                if (drawn != (rule.IsSet && rule.Value != 0)) throw new UsageException("drawn " + (drawn ? "cloaked" : "visible") + ", but by the rule of the game he is not");
                return drawn;
            });
            RegisterCheck("coat?", "UNIT what his body is drawn with now has a texture of our paint for his armour (looks.json)", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)); var all = Skin(u).SelectMany(r => r.sharedMaterials).Where(m => m != null).ToList();
                return Ours(u, all, "drawn with");
            });
            RegisterCheck("coat.kept?", "UNIT what his cloak will put back on when it ends has a texture of our paint for his armour", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)); var c = Cloak(u) ?? throw new UsageException(a[0] + " has no cloak on his model");
                return Ours(u, c.Swap.Where(s => s.Y != null).Select(s => s.Y).ToList(), "under the cloak");
            });
            Commands.Register("wound", "UNIT <n> he loses n hit points as by bleeding: with the game's report, so cloaks end", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)); float n = Num(a, 1); if (n <= 0 || n >= u.HitPoints().Value) throw new UsageException("he has " + u.HitPoints().Value + " hit points");
                DamageSystem.AdjustHpStunAndBleed(u, -n, 0, DataLoadedEnums.DamageType.Kinetic()); L.Info("TACTICAL", Tac.Describe(u) + " wounded");
            });

            // ---- guns on the ground
            RegisterCheck("lies?", "<regex> <op> <n> weapons of this template path on the ground that are whole", (w, a) => { NeedTactical(w); return Compare(OnGround(w, Arg(a, 0)).Count(i => !Destroyed(i)), a, 1); });
            RegisterCheck("wrecked?", "<regex> <op> <n> weapons of this template path on the ground that are destroyed", (w, a) => { NeedTactical(w); return Compare(OnGround(w, Arg(a, 0)).Count(Destroyed), a, 1); });
            Commands.Register("wreck", "<regex> all weapons of this template path on the ground are destroyed, as the game does it to a dead man's things", (w, a) =>
            {
                NeedTactical(w); var l = OnGround(w, Arg(a, 0)).Where(i => !Destroyed(i)).ToList(); if (l.Count == 0) throw new UsageException("no whole weapon " + a[0] + " lies on the ground");
                foreach (var i in l) { if (i.HasHitPoints()) i.HitPointsToMinimum(); else i.DamageState().SwitchTo(i, DamageStateComponent.DESTROYED); }
                L.Info("TACTICAL", l.Count + " destroyed: " + string.Join(", ", l.Select(Tac.ItemText)));
            });
        }

        // ---- raid
        private static CaptureResourcesPlayerGCObjective Raid(World w)
        {
            NeedTactical(w); Entity p = Game.Player(w);
            return (p.HasObjectives() ? p.Objectives().OfType<CaptureResourcesPlayerGCObjective>().FirstOrDefault() : null) ?? throw new UsageException("this mission is no data raid");
        }
        private static List<Entity> Data(World w) => w.FindGroup<MissionTargetGroup>().Where(e => e.IsMemberOfItems()).ToList();
        private static Entity Holder(Entity item) { var o = item.RetrieveSlotOwner(); return o.IsSet ? o.Value : null; }
        private static HashSet<Address> Zone(World w) => new HashSet<Address>(CaptureResourcesPlayerGCObjective.UnionExtractionRegions(w).Where(t => t.addressType == AddressType.Centre));
        private static int Far(Address a, Address b) => a.floor != b.floor ? 99 : Math.Max(Math.Abs(Tac.X(a) - Tac.X(b)), Math.Abs(Tac.Z(a) - Tac.Z(b)));

        private static void Hand(World w, Entity u, Entity item)
        {
            var inv = w.GetSystem<InventorySystem>(); var p = GCInventoryParameters.Default; Entity from = item.Carrier().Value; string why = "";
            inv.RemoveFromSlot(from, item, p);
            foreach (var t in new IInventorySlotType[] { CombatantSlots.Backpack(), CombatantSlots.Belt() })
            {
                var slot = Gear.SlotOrNull(u, t); if (slot == null) continue;
                try { Gear.Add(w, slot, item); return; } catch (UsageException x) { why += " " + x.Message; }
            }
            item.LinkToCarrier(from); throw new UsageException("no room on " + Tac.Describe(u) + ":" + why);
        }

        private static bool Big(Entity u) => u.HasFootprint() && u.Footprint().value.Count(t => t.addressType == AddressType.Centre) >= 9;
        private static object Field(string type, string field) => (AccessTools.Field(AccessTools.TypeByName(type) ?? throw new UsageException("the overhaul is not loaded: no " + type), field) ?? throw new UsageException("no field " + field)).GetValue(null);
        private static System.Reflection.MethodInfo Call(string type, string method) => AccessTools.Method(AccessTools.TypeByName(type) ?? throw new UsageException("the overhaul is not loaded: no " + type), method) ?? throw new UsageException("no method " + type + "." + method);

        private static void Place(World w, Entity u, Address at)
        {
            if (!Big(u)) { Tac.NobodyThere(w, u, at); Tac.Put(u, at); return; }
            Call("XoOverhaul.BigMachines.Machines", "Place").Invoke(null, new object[] { u, at });
            object riders = Field("XoOverhaul.BigMachines.MachinesModule", "Riders"); if (riders != null) AccessTools.Method(riders.GetType(), "Follow").Invoke(riders, new object[] { u });
        }

        private static void Gate(World w, string[] a)
        {
            string name = Arg(a, 0); Entity u = Tac.Unit(w, Arg(a, 1)); bool big = Big(u); var zone = Zone(w); int ring = big ? 2 : 1, asked = 0; Board b = Tac.Board(w);
            if (zone.Count == 0) throw new UsageException("this map has no extraction zone");
            Func<Address, bool> fits = t => Tac.Free(w, t); object lifted = null; System.Reflection.MethodInfo lower = null;
            if (big)
            {
                var fit = Call("XoOverhaul.BigMachines.SizeModule", "Fits"); fits = t => (bool)fit.Invoke(null, new object[] { b, t, false, null, false });
                lifted = Call("XoOverhaul.BigMachines.SizeHooks", "Lift").Invoke(null, new object[] { u }); lower = Call("XoOverhaul.BigMachines.SizeHooks", "Lower");
            }
            List<Address> ends, starts;
            try
            {
                Address Near(Address t, int x, int z) => new Address(t.floor, t.i + 2 * x, t.j + 2 * z, t.boardParam);
                IEnumerable<Address> Around(Address t, int r) { for (int x = -r; x <= r; x++) for (int z = -r; z <= r; z++) yield return Near(t, x, z); }
                // a big machine needs free zone tiles beside it for those who get out
                ends = zone.Where(fits).OrderByDescending(t => big ? Math.Min(4, Around(t, 2).Count(x => Far(x, t) == 2 && zone.Contains(x) && Tac.Free(w, x))) : 0).ThenByDescending(t => Around(t, ring).Count(zone.Contains)).Take(8).ToList();
                if (ends.Count == 0) throw new UsageException("no room in the extraction zone (" + zone.Count + " tiles)");
                int f = ends[0].floor; int x0 = zone.Min(t => t.i) - 40, x1 = zone.Max(t => t.i) + 40, z0 = zone.Min(t => t.j) - 40, z1 = zone.Max(t => t.j) + 40; starts = new List<Address>();
                Address c = ends[0];
                for (int i = c.i - (c.i - x0) / 2 * 2; i <= x1; i += 2) for (int j = c.j - (c.j - z0) / 2 * 2; j <= z1; j += 2)
                    { var t = new Address(f, i, j, c.boardParam); if (t.isValid && !Around(t, 3).Any(zone.Contains) && fits(t)) starts.Add(t); }
            }
            finally { if (big) lower.Invoke(null, new[] { u, lifted }); }
            foreach (var to in ends)
                foreach (var from in starts.OrderBy(t => t.EuclidTileDistanceTo(to)).Take(40))
                {
                    asked++; var cost = Tac.PathCost(w, u, to, from); if (cost == null) continue;
                    Tac.Mark(name + ".to", to); Tac.Mark(name + ".from", from); L.Info("RAID", "gate " + name + " for " + Tac.Describe(u) + ": the way costs " + cost + " TU, zone " + zone.Count + " tiles, " + asked + " ways asked"); return;
                }
            throw new UsageException("no way into the zone for " + Tac.Describe(u) + ": " + ends.Count + " places inside, " + starts.Count + " outside, " + asked + " ways asked");
        }

        // ---- mines
        private static List<Entity> Mines(World w) => w.FindAllEntitiesMatching(Matcher.All<HistoryComponent>()).Where(e => e.IsAlive() && e.HasAddress() && !e.History().Has("xo.mine.spent") && e.History().value.Keys.Any(k => k.StartsWith("xo.mine.by.", StringComparison.Ordinal))).OrderBy(e => e.ID).ToList();
        private static bool Walled(World w, Address t) => Tac.Board(w).IsAnySet(t, Pathing.Impassable);

        // ---- paint
        private static AnimateCloakingFieldBehaviour Cloak(Entity u) => u.HasGameObject() && u.GameObject().value != null ? u.GameObject().value.GetComponent<AnimateCloakingFieldBehaviour>() : null;
        private static List<Renderer> Skin(Entity u)
        {
            var go = u.HasGameObject() ? u.GameObject().value : null; if (go == null) throw new UsageException(Tac.Describe(u) + " has no model");
            return go.GetComponentsInChildren<Renderer>(true).Where(r => r is SkinnedMeshRenderer && r.GetComponentInParent<Xenonauts.GroundCombat.Scripts.WeaponDataBehaviour>() == null).ToList();
        }
        private static bool Ours(Entity u, List<Material> now, string what)
        {
            string armour = Gear.PathOf(u.GetInventoryOfSlot(CombatantSlots.Armour()).FirstOrDefault() ?? throw new UsageException(Tac.Describe(u) + " wears nothing")) ?? "?"; string stem = System.IO.Path.GetFileNameWithoutExtension(armour);
            var paint = ((Dictionary<string, Material>)Field("XoOverhaul.Looks.LooksSystem", "Paint")).Where(k => k.Key.Contains("/" + stem + "/") && k.Value != null).Select(k => k.Value).ToList();
            Texture Main(Material m) => m.HasProperty("_MainTex") ? m.GetTexture("_MainTex") : null;
            var ours = paint.Select(Main).Where(t => t != null).ToList(); bool yes = now.Select(Main).Any(t => t != null && ours.Contains(t));
            string say = what + " " + string.Join(", ", now.Select(m => m.name + " (" + (Main(m) == null ? "no texture" : Main(m).name) + ")").Distinct()) + "; our paint for " + stem + ": " + (paint.Count == 0 ? "none made" : string.Join(", ", paint.Select(m => m.name)));
            L.Info("PAINT", Tac.Describe(u) + " " + say); if (!yes) Commands.Reason = say; return yes;
        }

        // ---- guns
        private static bool Destroyed(Entity i) => i.HasDamageState() && i.DamageState().IsInState(DamageStateComponent.DESTROYED);
        private static readonly Dictionary<Entity, string> _paths = new Dictionary<Entity, string>(); // a destroyed thing may no longer know what it was
        private static string Path(Entity i) { string p = Gear.PathOf(i); if (p != null) _paths[i] = p; return p ?? (_paths.TryGetValue(i, out var old) ? old : ""); }
        private static List<Entity> OnGround(World w, string rx)
        {
            var re = Rx(rx); return w.FindGroup<ItemsGroup>().Where(i => i.HasCarrier() && i.Carrier().Value != null && i.Carrier().Value.HasInventorySlotType() && i.Carrier().Value.InventorySlotType().Is(ContainerSlots.Ground())
                && Path(i).Contains("/weapon/") && re.IsMatch(Path(i))).ToList();
        }
    }
}
