using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Utils;
using Common.Components;
using Common.Util;
using Xenonauts;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Components.Item;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Factories;
using Xenonauts.Strategy.Systems;
using static XoAutoTest.Commands;

namespace XoAutoTest
{
    /// <summary>Our soldiers and machines on the geoscape: who lives, who flies.</summary>
    internal static class HomeCrew
    {
        /// <summary>After `seat` or `unseat` the script decides who flies: `mission` fills no empty seat until the script ends.</summary>
        internal static bool Fixed;

        internal static void Register()
        {
            Trigger.Register();
            Commands.Register("unseat", "<n>|<name or regex> take the last n soldiers (never machines), or everybody of that name, out of the dropship; `mission` then leaves seats empty", (w, a) =>
            {
                Entity ship = Ship(w, out Entity home); string who = Arg(a, 0); var aboard = Aboard(ship);
                var go = int.TryParse(who, out int n) ? aboard.Where(e => !Machine(e)).Reverse().Take(n).ToList() : Named(aboard, who, "in the dropship");
                if (n > 0 && go.Count < n) throw new UsageException("only " + go.Count + " soldier(s) in the dropship");
                foreach (var e in go) w.GetSystem<StrikeTeamSystem>().UnAssignActorFromStrikeTeam(e, home, MainBaseSlots.Stores(), !e.HasRecoverable(), true); // as AircraftEditorElement does
                Fixed = true; Say(ship, "out: " + Names(go));
            });
            Commands.Register("seat", "<n>|*|<name or regex> put n free soldiers (never machines), as many as fit, or everybody of that name, into the dropship; `mission` then adds nobody", (w, a) =>
            {
                Entity ship = Ship(w, out Entity home); string who = Arg(a, 0); var sts = w.GetSystem<StrikeTeamSystem>();
                var free = All(w).Where(e => !e.HasAssignedStrikeTeamSlot()).ToList();
                var men = free.Where(e => !Machine(e)).ToList(); int n = 0;
                var go = who == "*" ? men.Take(StrikeTeamSystem.GetEmptyStrikeTeamSlots(ship).Count()).ToList() : int.TryParse(who, out n) ? men.Take(n).ToList() : Named(free, who, "free at home");
                if (n > 0 && go.Count < n) throw new UsageException("only " + go.Count + " free soldier(s)");
                foreach (var e in go)
                {
                    var empty = StrikeTeamSystem.GetEmptyStrikeTeamSlots(ship).ToList();
                    if (empty.Count == 0) throw new UsageException("no empty seat for " + Tac.UnitName(e));
                    Entity slot = empty.FirstOrDefault(s => sts.CanAssignActorToStrikeTeamSlot(ship, s, e)) ?? throw new UsageException("the game lets " + Tac.UnitName(e) + " into none of " + empty.Count + " empty seat(s), he is " + State(e));
                    sts.AssignActorToStrikeTeamSlot(e, slot, home, MainBaseSlots.Stores(), true, true);
                }
                Fixed = true; Say(ship, "in: " + Names(go));
            });
            Commands.Register("dress", "<name or regex> primary|secondary|armour <item> on the geoscape, as a drag in the armoury: from the stores of his base onto him, the old one goes back", (w, a) =>
            {
                Entity e = One(w, Arg(a, 0)); string where = Arg(a, 1);
                var type = where == "primary" ? (Xenonauts.Common.Components.Item.IInventorySlotType)CombatantSlots.Primary() : where == "secondary" ? CombatantSlots.Secondary() : where == "armour" ? CombatantSlots.Armour() : throw new UsageException("primary | secondary | armour");
                if (!e.HasAssignedPersonnelOwner()) throw new UsageException(Tac.UnitName(e) + " has no base");
                Entity mine = Gear.Slot(e, type), stores = Gear.Slot(e.AssignedPersonnelOwner(), MainBaseSlots.Stores()); var re = Rx(Arg(a, 2));
                Entity item = Gear.GetContentsOfInventorySlot(stores).FirstOrDefault(i => re.IsMatch(Gear.PathOf(i) ?? "")) ?? throw new UsageException("the stores hold no " + a[2]);
                // as ArmoryInventorySlotWithSizeDropdownController.CalculateInventoryParameters
                var how = StrategyInventoryParameters.Default.Copy().Set("validateInventory", true).Set("processItemRequests", true).Set("ignoreItemRequests", true)
                    .Set("returnInventory", (e.AssignedPersonnelOwner().Value, (Xenonauts.Common.Components.Item.IInventorySlotType)MainBaseSlots.Stores()).AsOptional());
                var bag = w.GetSystem<Xenonauts.Common.Systems.InventorySystem>();
                var r = bag.TryAddOrSwap(mine, bag.GetItemsOrPreviewedItemRequestsFromSlot(mine).FirstOrOptional(), stores, item, true, how, Optional.None, Prerequisite.Types.All, true);
                if (r.Failed) throw new UsageException("the armoury refuses: " + r);
                L.Info("HOME", Tac.UnitName(e) + " " + where + ": " + string.Join(", ", Gear.GetContentsOfInventorySlot(mine).Select(Gear.PathOf)));
            });
            RegisterCheck("wears?", "UNIT <regex> path of his armour item, in the mission", (w, a) => { var u = Tac.Unit(w, Arg(a, 0)); string s = string.Join(", ", Gear.GetContentsOfInventorySlot(Gear.Slot(u, CombatantSlots.Armour())).Select(Gear.PathOf)); bool ok = Rx(Arg(a, 1)).IsMatch(s); if (!ok) L.Info("CHECK", a[0] + " wears " + s); return ok; });
            RegisterCheck("hud?", "name <regex> the name written on the panel of the selected unit (the portrait has to be looked at: a loose PNG has no name in the game)", (w, a) =>
            {
                NeedTactical(w); var f = UnityEngine.Object.FindObjectOfType<Xenonauts.GroundCombat.UI.GCActorDisplayFragment>() ?? throw new UsageException("the panel is not on screen");
                string s = Arg(a, 0) == "name" ? f.TextName.text : throw new UsageException("name");
                L.Info("CHECK", "panel " + a[0] + ": " + s); return Rx(Arg(a, 1)).IsMatch(s);
            });
            RegisterCheck("aboard?", "<name or regex> <op> <n> soldiers and machines with a seat in the dropship at home", (w, a) => { var l = Aboard(Ship(w, out _)); return Compare(Match(l, Arg(a, 0)).Count, a, 1); });
            RegisterCheck("athome?", "<name or regex> <op> <n> living soldiers and machines of ours on the geoscape", (w, a) => { NeedStrategy(w); return Compare(Match(All(w), Arg(a, 0)).Count, a, 1); });
            RegisterCheck("homehp?", "<name or regex> <op> <n|before> hit points of one living soldier or machine on the geoscape; before = at `note soldiers`", (w, a) =>
            {
                NeedStrategy(w); Entity e = One(w, Arg(a, 0)); float hp = e.HitPoints().Value; string op = Arg(a, 1);
                float y = Arg(a, 2) == "before" ? Crews.HpBefore(e) : Num(a, 2);
                L.Info("HOME", Tac.UnitName(e) + ": " + hp.ToString("0.#") + " of " + e.UnmodifiedHitPoints().Maximum.ToString("0.#") + " health, " + State(e) + ", compared with " + y.ToString("0.#"));
                return Compare(hp, new[] { op, y.ToString(System.Globalization.CultureInfo.InvariantCulture) }, 0);
            });
        }

        internal static bool Machine(Entity e) => e.HasBodyIdentifier() && Species.Mechanical().Equals(e.BodyIdentifier().species);
        /// <summary>The dead, the missing and the dismissed stay strategy actors.</summary>
        internal static bool Active(Entity e) => !e.HasActorAssignmentStateMachine() || ActorAssignmentSystem.IsActorActive(e);
        internal static string State(Entity e) => e.HasActorAssignmentStateMachine() ? e.ActorAssignmentStateMachine().State.ToString() : "without a state";

        internal static List<Entity> Ours(World w) => w.FindAllEntitiesMatching(StrategyArchetypes.StrategyActor).Where(e => e.HasName() && e.HasGuid() && e.HasDivisionType() && e.DivisionType().value == DivisionTypeComponent.Type.Soldier
            && Common.Mechanics.Factions.FactionEntityExtensions.IsLinkedToBigCheese(e, XenonautsConstants.Players.XENONAUT)).ToList();
        internal static List<Entity> All(World w) => Ours(w).Where(Active).ToList();

        /// <summary>A name given in battle and noted there (`cmd note one`) means the same man at home.</summary>
        private static List<Entity> Match(IEnumerable<Entity> l, string who)
        {
            if (Crews.NotedId(who) is Guid id) return l.Where(e => e.Guid().value == id).ToList();
            var re = Rx(who); return l.Where(e => re.IsMatch(Tac.UnitName(e))).ToList();
        }
        private static List<Entity> Named(IEnumerable<Entity> l, string who, string where) { var m = Match(l, who); return m.Count > 0 ? m : throw new UsageException("nobody called " + who + " is " + where); }
        internal static Entity One(World w, string who)
        {
            if (who.StartsWith("seat:") && int.TryParse(who.Substring(5), out int n))   // the n-th man (no machine) in the dropship, counted from 0
            {
                var men = Aboard(Ship(w, out _)).Where(e => !Machine(e)).ToList(); return n >= 0 && n < men.Count ? men[n] : throw new UsageException("only " + men.Count + " men in the dropship");
            }
            if (who == "a_man" || who == "a_woman") return Ours(w).Where(Active).FirstOrDefault(e => !Machine(e) && e.HasBodyIdentifier() && string.Equals(e.BodyIdentifier().gender?.value, who == "a_man" ? "male" : "female", StringComparison.OrdinalIgnoreCase)) ?? throw new UsageException("no such soldier at home");
            var l = Match(Ours(w), who); if (l.Count == 0) throw new UsageException("nobody called " + who + " on the geoscape");
            var alive = l.Where(Active).ToList(); if (alive.Count == 0) throw new UsageException(Tac.UnitName(l[0]) + " does not live here any more: " + State(l[0]));
            return alive.Count == 1 ? alive[0] : throw new UsageException(who + " means " + Names(alive));
        }

        private static Entity Ship(World w, out Entity home)
        {
            NeedStrategy(w); var l = Missions.Dropships(w, out string why); if (l.Count == 0) throw new UsageException(why);
            home = l[0].home; return l[0].ship;
        }
        private static List<Entity> Aboard(Entity ship) => StrikeTeamSystem.GetMembersOfStrikeTeam(ship).ToList();
        private static string Names(IEnumerable<Entity> l) => string.Join(", ", l.Select(Tac.UnitName));
        private static void Say(Entity ship, string what) => L.Info("HOME", what + ". Now in the dropship: " + Names(Aboard(ship)) + "; " + StrikeTeamSystem.GetEmptyStrikeTeamSlots(ship).Count() + " empty seat(s)");
    }
}
