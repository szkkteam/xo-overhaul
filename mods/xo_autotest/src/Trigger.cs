using System;
using System.Linq;
using Artitas;
using Artitas.Utils;
using Common.Components;
using HarmonyLib;
using Xenonauts;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Components.Item;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.UI;
using Xenonauts.GroundCombat.UI.Fragments;
using Xenonauts.UI;
using static XoAutoTest.Commands;

namespace XoAutoTest
{
    /// <summary>Guns on the way from the stores to the shot: what is in the magazine at home, and what the player's own click does (`fire` orders the shot past the interface).</summary>
    internal static class Trigger
    {
        private static string _last;

        internal static void Register()
        {
            RegisterCheck("mag?", "<name or regex> primary|secondary <op> <n> magazines in the gun of a soldier or machine on the geoscape; a request that waits for one is written down but does not count", (w, a) =>
            {
                Entity e = HomeCrew.One(w, Arg(a, 0)), slot = Gear.Slot(e, Arg(a, 1) == "primary" ? CombatantSlots.Primary() : CombatantSlots.Secondary());
                int n = 0; string s = "";
                foreach (var gun in Gear.GetContentsOfInventorySlot(slot))
                {
                    var place = gun.HasInventorySlots() ? Gear.SlotOrNull(gun, FirearmSlots.Ammo()) : null; var inside = place == null ? null : Gear.GetContentsOfInventorySlot(place);
                    foreach (var i in inside ?? Enumerable.Empty<Entity>()) if (!i.HasItemRequest()) n++;
                    s += " | " + What(gun) + ": " + (inside == null ? "no place for a magazine" : inside.Count == 0 ? "EMPTY" : string.Join(", ", inside.Select(What)));
                }
                L.Info("HOME", Tac.UnitName(e) + " " + a[1] + s + ", magazines " + n); return Compare(n, a, 2);
            });
            Commands.Register("nameby", "<name> <regex> give the first of ours whose item in hand has this path a name for this script", (w, a) =>
            {
                var re = Rx(Arg(a, 1)); var u = Tac.Units(w, "soldier:*").FirstOrDefault(x => Tac.Alive(x) && (x.HasActiveItem() || x.HasMainHand()) && re.IsMatch(Gear.PathOf(Shots.InHand(x)) ?? "")) ?? throw new UsageException("nobody of ours holds " + a[1]);
                Tac.Name(Arg(a, 0), u); L.Info("TACTICAL", a[0] + " = " + Tac.Describe(u));
            });
            Commands.Register("trigger", "UNIT TARGET the player's way to a shot: mouse over the target, then the button of the fire mode, target, click, through the game's own aiming code; ask with trigger?", (w, a) =>
            {
                NeedTactical(w); Entity u = Tac.Unit(w, Arg(a, 0)), t = Tac.Unit(w, Arg(a, 1)), gun = Shots.InHand(u); _last = null;
                var f = (UiPilot.TacticalElement(w, GroundCombatUIState.PlayerControl) as GCPlayerControlElement)?.GetFragment<SelectionFrameFragment>() ?? throw new UsageException("the player cannot act now");
                object Do(string m, params object[] p) => AccessTools.Method(typeof(SelectionFrameFragment), m).Invoke(f, p);
                var at = t.Address().value; string key = gun.HasSelectedAbility() ? gun.SelectedAbility().value : gun.Abilities().value.Keys.First();
                try
                {
                    var hover = (BaseConflict)Do("GenerateConflict", u, t, at, false);
                    L.Info("TACTICAL", "mouse over the target: " + (hover == null ? "no aim, no crosshair" : hover.PerceivedChanceToHit.ToString("0") + "%"));
                    var c = gun.Abilities().FindAbility(key).CreateConflict(u, null, gun, key);
                    w.HandleEvent(new ConflictTargetSelectionCommand(c, true));                                     // the button
                    Do("EnsureCreateSelectionFrame", Enum.GetValues(typeof(Common.Mechanics.Factions.AlignmentComponent.Alignment)).GetValue(0), at);
                    AccessTools.Field(typeof(SelectionFrameFragment), "_hoveredAddress").SetValue(f, at);
                    c.SetTarget(t); c.TargetAddress = at; Do("SetMoveAndAttackModeInConflict", false, c);             // the mouse on the target
                    Do("UpdateSelectionFrameCrosshair", c); Do("DestroyAbilityPath"); Do("EnsureCreateAbilityPath", c);
                    AccessTools.Field(typeof(SelectionFrameFragment), "_countDown").SetValue(f, 0f);
                    bool ready = c.IsProperlySetup(); string why = c.LastErrorMessage;
                    Do("TryResolveConflict", f.Command.Value);                                                       // the click
                    _last = f.State == SelectionFrameFragment.States.Normal ? "shot" : "nothing";
                    L.Info("TACTICAL", "button and click: " + _last + (ready ? "" : ", the game holds the shot as not set up (" + why + ")"));
                    if (_last == "nothing") w.HandleEvent(new StopForcedFireModeCommand());
                }
                catch (Exception x) { var e = x.InnerException ?? x; _last = "exception"; L.Info("TACTICAL", "the click throws: " + e.GetType().Name + " " + e.Message + " " + (e.StackTrace ?? "").Split('\n').FirstOrDefault()); }
            });
            RegisterCheck("trigger?", "shot|nothing|exception what the last `cmd trigger` led to", (w, a) => { L.Info("CHECK", "trigger: " + _last); return _last == Arg(a, 0); });
        }

        private static string What(Entity i) => System.IO.Path.GetFileNameWithoutExtension(Gear.PathOf(i) ?? "?") + (i.HasItemRequest() ? " (only asked for)" : i.HasQuantity() ? " x" + i.Quantity().Value : "");
    }
}
