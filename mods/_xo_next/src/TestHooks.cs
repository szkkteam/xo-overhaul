using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using Artitas;
using Common.Boards;
using Common.Components;
using Common.Content.Lifecycle;
using Common.Mechanics.Factions;
using Common.Taxonomies;
using GroundCombat.Components.Damage;
using HarmonyLib;
using UnityEngine;
using Xenonauts.Common.Components.Item;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Scripts;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Systems.Objectives;
using Xenonauts.GroundCombat.UI;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.Strategy;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Factories;
using XoOverhaul.BigMachines;

namespace XoOverhaul
{
    // Commands for our own test harness (mods/xo_autotest, tools/harness). Does nothing at all without it.
    internal static class TestHooks
    {
        private static float _lost, _before;     // hit points lost by the last xo_hit and by the one before

        private static readonly Dictionary<Guid, string> _riders = new Dictionary<Guid, string>(); // who sat in a machine at xo_abort

        private static readonly HashSet<int> _held = new HashSet<int>(); // objects on the palms before xo_swap

        internal static void Bind(IContentPackLifecycle.Section section, World world)
        {
            try
            {
                if (!(AppDomain.CurrentDomain.GetData("xo.autotest") is Dictionary<string, Delegate> all)) return;
                AirTest.AirCommands.Bind(all);
                Strikes.StrikeCommands.Bind();
                FinishCommands.Bind(all, section, world);
                Tactics.TacticsCommands.Bind(all, section, world);
                AiSpeed.AiSpeedCommands.Bind(all);
                SlotGuard.SlotGuardCommands.Bind(all);
                Medals.AbilityButton.Bind(all);
                Medals.CombatHooks.Bind(all);
                all["xo_text?"] = new Func<World, string[], bool>((w, a) => // xo_text? <file stem> <words>: a project or page of this name in the campaign has these words in its text
                    w.FindAllEntitiesMatching(StrategyArchetypes.Project.Matcher).Concat(w.FindAllEntitiesMatching(Xenonauts.XenonautsArchetypes.XenopediaEntry.Matcher))
                        .Any(e => e.Get<Artitas.Components.TemplateReferenceComponent>()?.value?.GetAssetDescriptor()?.GetRelativePathWithoutExtension().Replace('\\', '/').EndsWith("/" + a[0]) == true && e.Get<DescriptionComponent>()?.value.Contains(string.Join(" ", a.Skip(1))) == true));
                if (section == IContentPackLifecycle.Section.AirCombat) world.RegisterSystem<AirTest.FightWatch>();
                all["xo_hit"] = new Action<World, string[]>(Hit);
                all["xo_lost?"] = new Func<World, string[], bool>((w, a) => Compare(_lost, a, 0));
                all["xo_than?"] = new Func<World, string[], bool>((w, a) => Compare(_lost, new[] { a[0], _before.ToString(CultureInfo.InvariantCulture) }, 0)); // xo_than? > : more than the hit before
                all["xo_size"] = new Action<World, string[]>(Size);
                all["xo_size?"] = new Func<World, string[], bool>((w, a) => Compare(Unit(w, a[0]).GameObject().value.transform.lossyScale.y, a, 1));
                all["xo_heldsize?"] = new Func<World, string[], bool>((w, a) => Compare(InHand(Unit(w, a[0])).lossyScale.y, a, 1));
                all["xo_swap"] = new Action<World, string[]>(Swap);
                all["xo_painted?"] = new Func<World, string[], bool>((w, a) => Painted(Unit(w, a[0])));
                all["xo_newheld?"] = new Func<World, string[], bool>((w, a) => !Hanging(Unit(w, a[0])).Any(h => _held.Contains(h.GetInstanceID())));
                all["xo_beside"] = new Action<World, string[]>((w, a) => Beside(Unit(w, a[0]), Unit(w, a[1])));
                all["xo_park"] = new Action<World, string[]>((w, a) => Park(Unit(w, a[0]), a[1]));
                all["xo_walled"] = new Action<World, string[]>((w, a) => Walled(Unit(w, a[0]), Unit(w, a[1])));
                all["xo_abort"] = new Action<World, string[]>((w, a) => Abort(w));
                all["xo_safe?"] = new Func<World, string[], bool>((w, a) => Safe(w, Unit(w, a[0])));
                all["xo_home?"] = new Func<World, string[], bool>((w, a) => Compare(Home(w, _riders, false), a, 0));
                all["xo_missing?"] = new Func<World, string[], bool>((w, a) => Compare(Home(w, _riders, true), a, 0));
                all["xo_bag"] = new Action<World, string[]>((w, a) => w.HandleEvent(a[0] == "close" ? new DisplayInventoryOperationRequest() : new DisplayInventoryOperationRequest(Unit(w, a[0]))));
                all["xo_bag?"] = new Func<World, string[], bool>((w, a) => { var now = w.GetSystem<GCInventorySystem>().ActiveSoldier; Overhaul.Log.Error("[xo] test: inventory of " + Machines.NameOf(now)); return a[0] == "no" ? now == null : Unit(w, a[0]).Equals(now); });
                all["xo_turn"] = new Action<World, string[]>((w, a) => { var u = Unit(w, a[0]); w.HandleEvent(new TurnToActParameters(u, Direction.Construct(Quaternion.Euler(0, Number(a[1]), 0) * u.Direction().value.ToWorldSpace()), isFree: true, interruptible: false).CreateActCommand(userInitiated: false)); });
                all["xo_lit?"] = new Func<World, string[], bool>((w, a) => Lit(Unit(w, a[0])));
                all["xo_behind"] = new Action<World, string[]>((w, a) => Behind(Unit(w, a[0]), Unit(w, a[1]), (int)Number(a[2])));
                all["xo_sees?"] = new Func<World, string[], bool>((w, a) => w.GetSystem<SightSystem>().CalculateIsCombatantVisibleFor(Unit(w, a[0]), Unit(w, a[1])));
                all["xo_press"] = new Action<World, string[]>((w, a) => Press(a[0]));
                all["xo_button?"] = new Func<World, string[], bool>((w, a) => Button(a[0]) is var b && (a[1] == "no" ? b == null : b != null && b.Off == (a[1] == "off")));
                all["xo_seats?"] = new Func<World, string[], bool>((w, a) => Compare(RidersModule.RidersOf(Unit(w, a[0])).Count, a, 1));
                all["xo_machine?"] = new Func<World, string[], bool>((w, a) => Machine(Unit(w, a[0]), a[1]));
                all["xo_tiles?"] = new Func<World, string[], bool>((w, a) => Compare(Unit(w, a[0]).Footprint().value.Count(t => t.addressType == AddressType.Centre), a, 1));
            }
            catch (Exception e) { Overhaul.ErrorOnce("testhooks", e); }
        }

        // xo_beside SOLDIER MACHINE: he stands beside it, with full time units, and is selected.
        private static void Beside(Entity soldier, Entity machine)
        {
            Address at = Machines.Around(machine.Address().value, 2).First(a => Machines.IsBeside(machine.Address().value, a) && Machines.TileIsFree(Machines.Board, a));
            Machines.Place(soldier, at);
            soldier.TimeUnitsToMaximum();
            Machines.Player.LinkToSelectedCombatant(soldier);
        }

        // xo_park MACHINE ship|outside: into the dropship, where as many tiles beside him as possible are outside of it, or far
        // away from it. Our soldiers who stand there step aside.
        private static void Park(Entity machine, string where)
        {
            var ship = ArrivalModule.Dropship();
            if (ship.Count == 0) throw new InvalidOperationException("this map has no place to leave from");
            Address now = machine.Address().value, at;
            if (where == "ship")
            {
                var lifted = SizeHooks.Lift(machine);
                List<Address> fit;
                try { fit = ship.Where(a => SizeModule.Fits(Machines.Board, a, false, null, true)).ToList(); }
                finally { SizeHooks.Lower(machine, lifted); }
                if (fit.Count == 0) throw new InvalidOperationException("no square in the dropship where it fits");
                at = fit.OrderByDescending(a => Machines.Around(a, 2).Count(t => !Machines.InSquare(a, t) && !ship.Contains(t))).First();
                foreach (Entity e in Machines.Combatants().Where(c => c.IsMemberOfOnBoard() && !c.Equals(machine) && c.HasAddress() && c.IsCombatantConscious() && Machines.InSquare(at, c.Address().value)).ToList())
                    Machines.Place(e, Machines.Around(at, 25).Where(t => !Machines.InSquare(at, t) && !Machines.InSquare(now, t) && Machines.TileIsFree(Machines.Board, t)).OrderBy(t => t.EuclidTileSqrDistanceTo(at)).First());
            }
            else at = ArrivalModule.Outside(now, ArrivalModule.EVERYWHERE).First();
            Machines.Place(machine, at);
            MachinesModule.Riders.Follow(machine); // a walk does this at every step
            Overhaul.Log.Error($"[xo] test: {Machines.NameOf(machine)} stands at {at.ToTileString()}, {(ship.Contains(at) ? "in" : "outside")} the dropship, {Machines.Around(at, 2).Count(t => !Machines.InSquare(at, t) && !ship.Contains(t))} of 16 tiles beside him are outside");
        }

        // Are the nine tiles seen, and the open air above them that his body reaches into, by him alone and in the fog that is drawn? The ones around him are only counted.
        private static bool Lit(Entity machine)
        {
            Address middle = machine.Address().value;
            var own = machine.FieldOfView();
            var fog = Machines.Player.FogOfWar();
            var tiles = Machines.Tiles(middle).ToList();
            var ring = Machines.Around(middle, 2).Where(t => t.isValid && !Machines.InSquare(middle, t)).ToList();
            int mine = tiles.Count(t => own.GetValue(t)), drawn = tiles.Count(t => fog.GetValue(t));
            var air = tiles.SelectMany(t => Enumerable.Range(1, SightModule.HIGH).Select(up => new Address(t.floor + up, t.i, t.j, t.boardParam)).TakeWhile(t => SightModule.IsAir(Machines.Board, t))).ToList();
            int above = air.Count(t => own.GetValue(t) && fog.GetValue(t));
            Overhaul.Log.Error($"[xo] test: above {Machines.NameOf(machine)} {above} of {air.Count} places in the open air are drawn as seen, one floor is {middle.boardParam.slotHeight} high");
            Overhaul.Log.Error($"[xo] test: {Machines.NameOf(machine)} looks {machine.Direction().value}: sees {mine} of his 9 tiles, {drawn} drawn as seen; of {ring.Count} around him {ring.Count(t => own.GetValue(t))}; {own.array.Count(x => x)} in all{(own.IsDirty ? ", VIEW OUT OF DATE" : "")}");
            return !own.IsDirty && mine == 9 && drawn == 9 && above == air.Count;
        }

        // xo_behind UNIT MACHINE TILES: he is put behind the machine, so many tiles from it (1 = touching), with an open line to it.
        private static void Behind(Entity unit, Entity machine, int tiles)
        {
            Address middle = machine.Address().value;
            var los = Machines.World.GetSystem<SightSystem>().LineOfSight;
            Vector3 back = -machine.Direction().value.ToWorldSpace();
            float Straight(Address t) => Vector3.Dot((t.position - middle.position).normalized, back.normalized);
            Address at = Machines.Around(middle, tiles + 1).Where(t => Machines.TilesFrom(middle, t) == tiles && Machines.TileIsFree(Machines.Board, t) && Straight(t) > 0.8f && los.CanSee(Machines.Nearest(middle, t), t))
                .OrderByDescending(Straight).Cast<Address?>().FirstOrDefault() ?? throw new InvalidOperationException("no such tile behind it");
            Machines.Place(unit, at);
        }

        // xo_walled SOLDIER MACHINE: both are put where a wall stands between them; full time units, he is selected.
        private static void Walled(Entity soldier, Entity machine)
        {
            Address now = machine.Address().value;
            foreach (Address at in ArrivalModule.Squares(now, ArrivalModule.EVERYWHERE))
                foreach (Address t in Machines.Around(at, 2).Where(t => Machines.TilesFrom(at, t) == 1 && Machines.TileIsFree(Machines.Board, t) && Machines.WallBetween(at, t)))
                {
                    Machines.Place(machine, at);
                    Machines.Place(soldier, t);
                    soldier.TimeUnitsToMaximum();
                    Machines.Player.LinkToSelectedCombatant(soldier);
                    Overhaul.Log.Error($"[xo] test: wall between {at.ToTileString()} and {t.ToTileString()}");
                    return;
                }
            throw new InvalidOperationException("no such place on this map");
        }

        // Would he come home if the mission were aborted now? What the abort window counts.
        private static bool Safe(World w, Entity unit)
        {
            HashSet<Entity> safe = new HashSet<Entity>(), lost = new HashSet<Entity>();
            GCToStrategyMissionReturnParameters.DetermineExtractableActors(w, safe, lost, false, false, Machines.Player);
            Overhaul.Log.Error($"[xo] test: abort now: safe {string.Join(", ", safe.Select(Machines.NameOf))}; left behind {string.Join(", ", lost.Select(Machines.NameOf))}");
            if (safe.Contains(unit) == lost.Contains(unit)) throw new InvalidOperationException("he is in none or both of the lists");
            return safe.Contains(unit);
        }

        // xo_abort: the button of the abort window.
        private static void Abort(World w)
        {
            _riders.Clear();
            foreach (Entity e in Machines.Combatants().Where(RidersModule.IsRider)) _riders[e.GUIDReference().value] = Machines.NameOf(e);
            Overhaul.Log.Error($"[xo] test: abort with {_riders.Count} riders: {string.Join(", ", _riders.Values)}");
            w.QueueEvent(new AbortMissionObjectiveCommand(Machines.Player));
        }

        // On the geoscape: how many of them are alive at home, or missing.
        private static int Home(World w, Dictionary<Guid, string> who, bool missing)
        {
            var found = w.FindAllEntitiesMatching(StrategyArchetypes.StrategyActor).Where(e => e.HasGuid() && who.ContainsKey(e.Guid().value)).ToList();
            Overhaul.Log.Error("[xo] test: riders after the abort: " + string.Join(", ", found.Select(e => $"{Machines.NameOf(e)} {e.ActorAssignmentStateMachine().State}")));
            return found.Count(e => missing ? e.ActorAssignmentStateMachine().State == ActorAssignment.MissingInAction : ActorAssignmentSystem.IsActorActive(e));
        }

        // The buttons on the screen now: in, out, or one (the first portrait).
        private static HudModule.Order Button(string which)
        {
            var all = MachinesModule.Hud.Orders;
            Overhaul.Log.Error("[xo] test: buttons: " + string.Join(" | ", all.Select(o => $"{o.Id} {(o.Off ? "grey" : "ready")} '{o.Count}' '{o.Tip}' {o.Pictures.Count} pictures")));
            return all.FirstOrDefault(o => which == "in" ? o.Id.StartsWith("in") : which == "out" ? o.Id == "out" : o.Id != "out" && o.Id.StartsWith("out"));
        }

        private static void Press(string which)
        {
            var order = Button(which) ?? throw new InvalidOperationException("no such button");
            if (order.Off) throw new InvalidOperationException("it is grey: " + order.Tip);
            GCOperationButtonController.RunOperation(Machines.World, order);
        }

        // xo_machine? UNIT MODEL: big, drawn as this model, and nothing vanilla shows.
        private static bool Machine(Entity unit, string model)
        {
            var view = PuppetModule.Of(unit);
            Overhaul.Log.Error($"[xo] test: {Machines.NameOf(unit)}: big {Machines.IsBig(unit)}, model {(view == null ? "none" : $"{view.What}, drawn {view.Shown}, vanilla hidden {view.VanillaHidden}, shots {view.Shots}, missing clips {view.Clips?.Missing.Count ?? -1}")}; {MachinesModule.State()}");
            return Machines.IsBig(unit) && view != null && view.What == model && view.Shown && view.VanillaHidden && view.Clips != null && view.Clips.Missing.Count == 0;
        }

        // xo_hit ATTACKER TARGET front|side|rear|0..180 DAMAGE: one hit through the game's own damage code, as if the attacker
        // stood five tiles away on that side. Without the random part (hit location), so that two hits can be compared.
        private static void Hit(World w, string[] a)
        {
            Entity attacker = Unit(w, a[0]), target = Unit(w, a[1]);
            float angle = a[2] == "front" ? 0 : a[2] == "side" ? 90 : a[2] == "rear" ? 180 : Number(a[2]);
            Entity gun = attacker.ActiveItem()?.Value ?? throw new InvalidOperationException(a[0] + " holds nothing");
            string mode = gun.HasSelectedAbility() ? gun.SelectedAbility().value : gun.Abilities().value.Keys.First();
            var conflict = FirearmConflict.Generate(attacker, target, gun, mode);
            Address at = target.Address().value;
            Vector3 way = target.Transformation().rotation * Quaternion.Euler(0, angle, 0) * Vector3.forward * 5;
            conflict.AttackerAddress = new Address(at.floor, at.i + 2 * Mathf.RoundToInt(way.x), at.j + 2 * Mathf.RoundToInt(way.z), at.boardParam);
            var damage = new SingleTargetDamage { damageType = conflict.DamageType, direct = Number(a[3]), damageLocation = DamageLocation.Everywhere(), gibs = SingleTargetDamage.Gibbing.Disallow };
            float before = target.HitPoints().Value, armour = target.Wearing()?.Value.HitPoints()?.Value ?? 0;
            damage.Apply(conflict, new EffectImpactReport(conflict, target, conflict.AttackerAddress, at));
            _before = _lost;
            _lost = before - target.HitPoints().Value;
            Overhaul.Log.Error($"[xo] test: {Number(a[3])} damage from the {a[2]} ({Facing.FacingHooks.Angle(target, conflict.AttackerAddress.position):0} degrees) on armour {armour}: {_lost} hit points lost");
        }

        // xo_size UNIT SCALE [held]: the scale route of the looks, on any unit.
        private static void Size(World w, string[] a) => Looks.LooksSystem.Resize(Unit(w, a[0]).GameObject().value, Number(a[1]), a.Length > 2 && a[2] == "held");

        // xo_swap UNIT: the game's own command to take a gun in hand, with the gun that is there already. Everything he holds
        // is put away and made again, like in every swap. Costs no time units.
        private static void Swap(World w, string[] a)
        {
            var unit = Unit(w, a[0]);
            _held.Clear();
            _held.UnionWith(Hanging(unit).Select(h => h.GetInstanceID()));
            w.HandleEvent(new SwitchItemActParameters(unit, unit.MainHand()?.Value ?? throw new InvalidOperationException(a[0] + " holds nothing")).CreateActCommand(userInitiated: false));
        }

        // Does everything on the palms have paint of ours?
        private static bool Painted(Entity unit)
        {
            var seen = Hanging(unit).Where(h => h.GetComponentsInChildren<Renderer>(true).Length > 0).ToList(); // the beam of a drone is an empty object
            var bare = seen.Where(h => !h.GetComponentsInChildren<Renderer>(true).SelectMany(r => r.sharedMaterials).Any(m => m != null && m.name.StartsWith("xo_"))).ToList();
            Overhaul.Log.Error($"[xo] test: holds {string.Join(", ", Hanging(unit).Select(h => h.name))}; without our paint: {string.Join(", ", bare.Select(h => h.name))}");
            return bare.Count == 0 && seen.Count > 0;
        }

        private static IEnumerable<WeaponDataBehaviour> Hanging(Entity unit)
        {
            var data = unit.GameObject().value.GetComponent<AActorDataBehaviour>();
            return new[] { data.rightPalm, data.leftPalm }.Where(p => p != null).SelectMany(p => p.GetComponentsInChildren<WeaponDataBehaviour>(true));
        }

        private static Transform InHand(Entity unit)
        {
            return Hanging(unit).FirstOrDefault()?.transform
                ?? throw new InvalidOperationException("nothing hangs on a palm");
        }

        private static float Number(string s) => float.Parse(s, CultureInfo.InvariantCulture);

        internal static bool Compare(float x, string[] a, int i)
        {
            float y = Number(a[i + 1]);
            Overhaul.Log.Error($"[xo] test: {x:0.###} {a[i]} {y}?");
            switch (a[i])
            {
                case "==": return Mathf.Abs(x - y) < 0.01f;
                case ">": return x > y;
                case ">=": return x >= y;
                case "<": return x < y;
                case "<=": return x <= y;
                default: throw new ArgumentException("unknown operator " + a[i]);
            }
        }

        // The harness knows the names that a script has given.
        internal static Entity Unit(World w, string name) =>
            (Entity)(AccessTools.Method(AccessTools.TypeByName("XoAutoTest.Tac"), "Unit") ?? throw new MissingMethodException("XoAutoTest.Tac.Unit")).Invoke(null, new object[] { w, name });
    }
}
