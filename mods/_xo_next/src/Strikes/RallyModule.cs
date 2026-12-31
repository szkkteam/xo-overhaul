using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Events;
using Artitas.Systems;
using Artitas.Utils;
using Common.Boards.System;
using Common.Components;
using Common.Content;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.FSM.Systems;
using Common.Systems;
using Common.UI.DataStructures;
using HarmonyLib;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Assets.Identifiers;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Systems;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.UI;
using Xenonauts.GroundCombat.Utils;

namespace XoOverhaul.Strikes
{
    // The signal whistle (item xo_rally): a sergeant or higher blows it, once per turn. Soldiers within six tiles gain nerve, and whoever
    // broke in this turn has half of his time units again. The game keeps no record of a panic, so we do, for this turn only, as a
    // note on the mission: it is saved, and the game saves right after the roll for panic.
    internal sealed class RallyModule : IModule
    {
        internal const string ITEM = "xo_rally";
        internal const int TILES = 6, COST = 10, NERVE = 20;

        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            foreach (Type act in new[] { typeof(PanicAct), typeof(FleeAct), typeof(BerserkAct) })
                harmony.Patch(Tools.Method(act, "Setup"), postfix: new HarmonyMethod(typeof(RallyModule), nameof(Broke)));
            harmony.Patch(Tools.Method(typeof(GCUsablesItemFragment), "Enable"), postfix: new HarmonyMethod(typeof(WhistleButton), nameof(WhistleButton.Open)));
            harmony.Patch(Tools.Method(typeof(GCUsablesItemFragment), "Disable"), prefix: new HarmonyMethod(typeof(WhistleButton), nameof(WhistleButton.Close)));
            return "5/5 hooks";
        }

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world)
        {
            WhistleButton.Forget();
            if (section == IContentPackLifecycle.Section.GroundCombat) world.RegisterSystem<RallySystem>();
        }

        public void Stop() => WhistleButton.Forget();

        public static void Broke(Act __instance)
        {
            try { __instance.Actor?.World.GetSystem<RallySystem>()?.Break(__instance.Actor); }
            catch (Exception e) { Overhaul.ErrorOnce("rally.Broke", e); }
        }
    }

    public class RallySystem : EventSystem
    {
        private const string BLOWN = "xo.blown"; // note on the whistle, saved with it: the round it was used in, plus one
        private const string RALLIED = "xo.rallied."; // the same for each soldier, but on the mission: his own notes go home with him, and the next mission has the same rounds

        private const string BROKE = "xo.broke."; // like RALLIED: the round he broke in, plus one; 0 = not since the last turn began, or already rallied

        private static string NoteOf(Entity soldier, string note = RALLIED) => note + (soldier.HasGuid() ? soldier.Guid().value.ToString("N") : "id" + soldier.ID);

        // Nerve comes once per soldier and turn, however many whistles there are.
        internal bool CanGain(Entity soldier) => ZoneHooks.Note(World.GetMission(), NoteOf(soldier)) != Tools.Round(World) + 1;
        internal bool IsBroken(Entity soldier) => ZoneHooks.Note(World.GetMission(), NoteOf(soldier, BROKE)) == Tools.Round(World) + 1;
        internal void Break(Entity soldier) => ZoneHooks.Write(World.GetMission(), NoteOf(soldier, BROKE), Tools.Round(World) + 1);
        private float _wait;

        private static readonly HashSet<string> Leaders = new HashSet<string>(new[] { Rank.Sergeant(), Rank.SergeantMajor(), Rank.Lieutenant(), Rank.Captain(), Rank.Major(), Rank.Colonel(), Rank.Commander() }.Select(r => r.value));

        // The game rolls for panic in the last step of this phase.
        [Subscriber]
        public void OnTurnBegin(PhaseStepReport<GCPhases.TurnBegin, Steps.Begin> report)
        {
            try
            {
                Entity mission = World.GetMission();
                if (mission == null || !mission.HasHistory()) return;
                foreach (string key in mission.History().value.Keys.Where(k => k.StartsWith(BROKE, StringComparison.Ordinal)).ToList()) ZoneHooks.Write(mission, key, 0);
            }
            catch (Exception e) { Overhaul.ErrorOnce("rally.OnTurnBegin", e); }
        }

        [Subscriber]
        public void Tick(DeltaTimeEvent time)
        {
            _wait -= time.dT;
            if (_wait > 0) return;
            _wait = 0.25f;
            try { WhistleButton.Refresh(this); }
            catch (Exception e) { Overhaul.ErrorOnce("rally.Tick", e); }
        }

        internal static Entity WhistleOf(Entity soldier) => soldier == null || !soldier.IsAlive() || !soldier.HasInventorySlots() || !Tools.IsOurs(soldier) ? null
            : soldier.InventorySlots().GetInventory().FirstOrDefault(i => Strike.Same(Strike.FileOf(i), RallyModule.ITEM));

        internal IEnumerable<Entity> InReach(Entity soldier) => World.FindGroup<CombatantsGroup>().Where(c => Tools.IsOurs(c) && c.HasAddress() && c.HasMorale() && c.IsCombatantConscious()
            && Species.Human().Equals(c.BodyIdentifier()?.species) && c.Address().value.EuclidTileDistanceTo(soldier.Address().value) <= RallyModule.TILES).ToList();

        // null = he may.
        internal string Refusal(Entity soldier, Entity whistle)
        {
            if (!Leaders.Contains(soldier.Rank()?.value)) return "only a sergeant or higher is obeyed";
            if (ZoneHooks.Note(whistle, BLOWN) == Tools.Round(World) + 1) return "already used in this turn";
            if (soldier.TimeUnits() < RallyModule.COST) return "not enough Time Units";
            return null;
        }

        internal void Blow(Entity soldier, Entity whistle)
        {
            string problem = Refusal(soldier, whistle);
            if (problem != null) { Tools.Toast(World, $"Whistle: {problem}."); return; }
            ZoneHooks.Write(whistle, BLOWN, Tools.Round(World) + 1);
            soldier.DeltaTimeUnits(-RallyModule.COST);
            int back = 0, all = 0;
            foreach (Entity mate in InReach(soldier))
            {
                if (CanGain(mate))
                {
                    ZoneHooks.Write(World.GetMission(), NoteOf(mate), Tools.Round(World) + 1);
                    mate.DeltaMorale(RallyModule.NERVE);
                    all++;
                }
                if (!IsBroken(mate)) continue;
                ZoneHooks.Write(World.GetMission(), NoteOf(mate, BROKE), 0); // each once, however many whistles there are
                float half = Mathf.Floor(mate.TimeUnits().Maximum / 2), more = half - mate.TimeUnits().Value;
                if (more <= 0) continue;
                mate.DeltaTimeUnits(more);
                back++;
                World.QueueEvent(new MessageTickerCommand(mate, "<color=orange>Rallied</color>"));
            }
            Tools.Toast(World, $"{soldier.Name().value} rallies {all} {(all == 1 ? "soldier" : "soldiers")}" + (back > 0 ? $", {back} of them {(back == 1 ? "is" : "are")} back in the fight." : "."));
            XenonautsAudioSystem.PlayOneShot(GroundCombatAudioSystem.GC_LOADING_COMPLETE, Common.Constants.Audio.Materials.SFX_UI);
        }
    }

    // One of the game's own buttons, beside those for grenades.
    internal static class WhistleButton
    {
        private sealed class Order : IOperationAction, IHasTooltip
        {
            public string Tip;
            public bool Off;
            public Action Do;
            public bool IsBlocked() => Off;
            public void Execute() { try { Do(); } catch (Exception e) { Overhaul.ErrorOnce("rally.Execute", e); } }
            public Optional<string> CreateTooltip() => Tip;
        }

        private static GCUsablesItemFragment _panel;
        private static UILayoutController<GCOperationButtonController, GCOperation> _buttons;
        private static bool _open;
        private static string _shown = "";
        internal static string State { get; private set; } = "none"; // for tests: on, off, none

        internal static void Forget() { _panel = null; _buttons = null; _open = false; _shown = ""; }

        public static void Open(GCUsablesItemFragment __instance)
        {
            try
            {
                if (!ReferenceEquals(_panel, __instance)) { _panel = __instance; _buttons = null; }
                Clear();
                _open = true;
                Refresh(_panel.World.GetSystem<RallySystem>());
            }
            catch (Exception e) { Overhaul.ErrorOnce("rally.Open", e); }
        }

        public static void Close(GCUsablesItemFragment __instance)
        {
            if (!ReferenceEquals(_panel, __instance)) return;
            try { _open = false; Clear(); }
            catch (Exception e) { Overhaul.ErrorOnce("rally.Close", e); }
        }

        internal static void Refresh(RallySystem system)
        {
            if (!_open || _panel == null || system == null) return;
            Entity soldier = _panel.Actor, whistle = _panel.Mode == GCUIOperationMode.Normal ? RallySystem.WhistleOf(soldier) : null;
            string problem = whistle == null ? null : system.Refusal(soldier, whistle);
            int gain = whistle == null || problem != null ? 0 : system.InReach(soldier).Count(system.CanGain);
            string tip = whistle == null ? "" : problem != null ? $"Signal whistle: {problem}"
                : $"Signal whistle: {RallyModule.NERVE} morale for {gain} {(gain == 1 ? "soldier" : "soldiers")} within {RallyModule.TILES} tiles; those who broke this turn get half their Time Units back";
            string key = whistle == null ? "" : whistle.ID + tip;
            if (key == _shown) return;
            Clear();
            if (whistle == null) return;
            Add(new Order { Tip = tip, Off = problem != null, Do = () => system.Blow(soldier, whistle) }, whistle);
            _shown = key;
            State = problem == null ? "on" : "off";
        }

        private static void Add(Order order, Entity whistle)
        {
            if (_buttons == null)
                _buttons = new UILayoutController<GCOperationButtonController, GCOperation>(_panel.World, GCUsablesItemFragment.CONTROLLER_PROTOTYPE, _panel.ContainerOperations, nullOnRemove: true)
                {
                    OnAcquire = b => { b.Parent = _panel; b.Button.gameObject.tag = "Untagged"; },
                    OnRelease = b => b.Parent = null,
                };
            var operation = new GCOperation(order, order.Off ? GCOperation.State.Disabled : GCOperation.State.Default, whistle.Portrait()?.value?.Get(), GCOperation.Category.Other, 0);
            _buttons.Add(operation);
            var button = _buttons.First(b => ReferenceEquals(b.Target, operation));
            button.TUCost.text = RallyModule.COST.ToString();
        }

        private static void Clear()
        {
            _shown = "";
            State = "none";
            if (_buttons == null || !_buttons.Any()) return;
            _buttons.Clear();
            _panel.World?.QueueEvent(new GCPlayerElementUITooltipCommand(show: false, ""));
        }
    }
}
