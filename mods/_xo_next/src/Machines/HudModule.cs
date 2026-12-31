using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Core.Utils;
using Artitas.Utils;
using Common.Content;
using Common.Content.DataStructures;
using Common.UI.DataStructures;
using HarmonyLib;
using UnityEngine;
using UnityEngine.UI;
using Xenonauts;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.UI;
using Object = UnityEngine.Object;

namespace XoOverhaul.BigMachines
{
    // The buttons for getting in and out, in the place of the grenade buttons, left of the weapons (a machine has no grenades):
    // a soldier beside a machine gets "get in"; a machine gets "everybody out" and one button with the portrait of each rider.
    // They are vanilla's own buttons, in a list of ours, so the game never meets an order it does not know.
    internal sealed class HudModule : Part
    {
        public override string Name => "hud";
        private const string IN = "ui/xo_machines/get_in.png", OUT = "ui/xo_machines/get_out.png";
        private const string LAYER = "xobig_layer";

        internal sealed class Order : IOperationAction, IHasTooltip
        {
            public string Id, Tip, Count;   // Count: small text in the corner
            public float TimeUnits;         // shown only; whoever does it pays for it
            public bool Off;
            public Action Do;
            public List<Sprite> Pictures = new List<Sprite>();
            public string Key => $"{Id};{Tip};{Count};{Off}";
            public bool IsBlocked() => Off;
            public void Execute() => MachinesModule.Hud.Run(this);
            public Optional<string> CreateTooltip() => Tip;
        }

        private GCUsablesItemFragment _panel;
        private UILayoutController<GCOperationButtonController, GCOperation> _buttons;
        private bool _open;
        private string _shown = "";
        internal List<Order> Orders { get; private set; } = new List<Order>(); // what is on the screen now

        protected override string Start(Harmony h)
        {
            h.Patch(Method(typeof(GCUsablesItemFragment), "Enable"), postfix: new HarmonyMethod(typeof(HudModule), nameof(OpenPostfix)));
            h.Patch(Method(typeof(GCUsablesItemFragment), "Disable"), prefix: new HarmonyMethod(typeof(HudModule), nameof(ClosePrefix)));
            return "buttons for getting in and out";
        }

        public override void OnMission(World world) { _panel = null; _buttons = null; _open = false; _shown = ""; Orders = new List<Order>(); }

        public static void OpenPostfix(GCUsablesItemFragment __instance)
        {
            var hud = MachinesModule.Hud;
            if (!hud.Live) return;
            try
            {
                if (!ReferenceEquals(hud._panel, __instance)) { hud._panel = __instance; hud._buttons = null; }
                hud.Clear();
                hud._open = true;
                hud.Refresh();
            }
            catch (Exception e) { hud.Fail("open", e); }
        }

        public static void ClosePrefix(GCUsablesItemFragment __instance)
        {
            var hud = MachinesModule.Hud;
            if (!hud.Live || !ReferenceEquals(hud._panel, __instance)) return;
            try { hud._open = false; hud.Clear(); }
            catch (Exception e) { hud.Fail("close", e); }
        }

        // Whether somebody stands beside a machine changes without any event of the panel, so it is asked four times a second.
        public override void Tick(World world) => Refresh();

        private void Refresh()
        {
            if (!_open || _panel == null || !Machines.Ready) return;
            var orders = _panel.Mode == GCUIOperationMode.Normal ? For(_panel.Actor) : new List<Order>();
            string key = string.Join("|", orders.Select(o => o.Key));
            if (key == _shown) return;
            Clear();
            foreach (var order in orders) Add(order);
            Orders = orders;
            _shown = key;
        }

        private static List<Order> For(Entity actor)
        {
            var orders = new List<Order>();
            var riders = MachinesModule.Riders;
            if (!riders.Live || actor == null || !actor.IsAlive() || !Ours(actor)) return orders;
            if (Machines.IsBig(actor))
            {
                int seats = riders.SeatsOf(actor);
                if (seats == 0) return orders;
                var inside = RidersModule.RidersOf(actor);
                orders.Add(new Order
                {
                    Id = "out", Count = $"{inside.Count}/{seats}", Off = inside.Count == 0, Pictures = Picture(OUT, actor),
                    Tip = inside.Count == 0 ? $"Nobody inside, {seats} seats. To get in, select a soldier who stands beside it" : $"Everybody out ({inside.Count} of {seats} seats taken)",
                    Do = () => Tell(riders.LeaveByOrder(actor, null)),
                });
                foreach (Entity rider in inside)
                {
                    Entity who = rider;
                    orders.Add(new Order
                    {
                        Id = "out" + who.ID, Count = "", Pictures = Portrait(who),
                        Tip = $"{Machines.NameOf(who)} gets out ({who.HitPoints().Value:0}/{who.HitPoints().Maximum:0} health)",
                        Do = () => Tell(riders.LeaveByOrder(actor, who)),
                    });
                }
                return orders;
            }
            if (!actor.HasAddress() || RidersModule.IsRider(actor)) return orders;
            foreach (Entity machine in Machines.Live.Where(m => riders.SeatsOf(m) > 0 && Ours(m) && Machines.TilesFrom(m.Address().value, actor.Address().value) == 1).OrderBy(m => m.ID))
            {
                Entity to = machine;
                int seats = riders.SeatsOf(to), taken = RidersModule.RidersOf(to).Count;
                string problem = riders.Refusal(actor, to);
                orders.Add(new Order
                {
                    Id = "in" + to.ID, Count = $"{taken}/{seats}", Off = problem != null, TimeUnits = riders.BoardCost, Pictures = Picture(IN, to),
                    Tip = $"Get into {Machines.NameOf(to)}: " + (problem ?? $"{seats - taken} of {seats} seats free"),
                    Do = () => Tell(riders.Board(actor, to)),
                });
            }
            return orders;
        }

        private static bool Ours(Entity e) => e.HasController() && e.Controller().Value.Equals(Machines.Player);

        // The panel hears of it by the next tick, or at once if somebody else gets selected.
        internal void Run(Order order)
        {
            if (!Live) return;
            try { order.Do(); }
            catch (Exception e) { Fail("button " + order.Id, e); }
        }

        private static void Tell(string problem) { if (!string.IsNullOrEmpty(problem)) Machines.Toast(char.ToUpper(problem[0]) + problem.Substring(1) + "."); }

        private void Add(Order order)
        {
            if (_buttons == null)
                _buttons = new UILayoutController<GCOperationButtonController, GCOperation>(_panel.World, GCUsablesItemFragment.CONTROLLER_PROTOTYPE, _panel.ContainerOperations, nullOnRemove: true)
                {
                    OnAcquire = b => { b.Parent = _panel; b.Button.gameObject.tag = "Untagged"; },
                    OnRelease = Undress,
                };
            var state = order.Off ? GCOperation.State.Disabled : GCOperation.State.Default;
            var operation = new GCOperation(order, state, order.Pictures.FirstOrDefault(), GCOperation.Category.Other, 0);
            _buttons.Add(operation);
            var button = _buttons.First(b => ReferenceEquals(b.Target, operation));
            button.Times.text = order.Count;
            button.TUCost.text = order.TimeUnits > 0 ? $"{order.TimeUnits:0}" : "";
            foreach (var picture in order.Pictures.Skip(1))
            {
                var layer = new GameObject(LAYER, typeof(RectTransform), typeof(Image));
                layer.transform.SetParent(button.Icon.transform, false);
                var rect = (RectTransform)layer.transform;
                rect.anchorMin = Vector2.zero; rect.anchorMax = Vector2.one; rect.offsetMin = rect.offsetMax = Vector2.zero;
                var image = layer.GetComponent<Image>();
                image.sprite = picture; image.preserveAspect = true; image.raycastTarget = false;
            }
        }

        // The buttons go back to the game's own store and may be grenades next.
        private static void Undress(GCOperationButtonController button)
        {
            button.Parent = null;
            for (int i = button.Icon.transform.childCount - 1; i >= 0; i--)
                if (button.Icon.transform.GetChild(i).name == LAYER) Object.DestroyImmediate(button.Icon.transform.GetChild(i).gameObject);
        }

        private void Clear()
        {
            _shown = "";
            Orders = new List<Order>();
            if (_buttons == null || !_buttons.Any()) return;
            _buttons.Clear();
            _panel.World?.QueueEvent(new GCPlayerElementUITooltipCommand(show: false, "")); // the pointer may have been on it
        }

        private static List<Sprite> Layers(Entity unit) =>
            unit.HasPortraitLayers() ? unit.PortraitLayers().Select(r => r.Get()).Where(s => s != null).ToList() : new List<Sprite>();

        private static List<Sprite> Portrait(Entity soldier)
        {
            var layers = Layers(soldier);
            return layers.Count > 0 ? layers : Picture(OUT, soldier);
        }

        private static List<Sprite> Picture(string path, Entity instead)
        {
            var asset = AssetReference.Asset<Sprite>(path, GameScreens.GroundCombat, ruleOverride: LoadingRule.Lazy);
            var sprite = asset.Exists() ? asset.Get() : null; // without the question a missing one is the pink placeholder
            if (sprite != null) return new List<Sprite> { sprite };
            MachinesModule.Hud.SayOnce(path, $"the picture {path} is missing");
            return Layers(instead);
        }

        // Without the buttons nobody could get out again: MachineSystem lets everybody out.
        protected override void OnFail(World world)
        {
            _open = false;
            try { Clear(); }
            catch (Exception e) { Say("the buttons could not be taken away: " + e.Message); }
        }
    }
}
