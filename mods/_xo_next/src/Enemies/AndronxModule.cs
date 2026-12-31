using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Artitas;
using Artitas.Components;
using Artitas.Events;
using Artitas.Systems;
using Artitas.Utils;
using Common;
using Common.Boards;
using Common.Components;
using Common.Content.DataStructures;
using Common.Mechanics.Factions;
using Common.UI.Toasts;
using Common.Content.Lifecycle;
using Common.FSM.Systems;
using HarmonyLib;
using Newtonsoft.Json.Linq;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Utils;

namespace XoOverhaul.Enemies
{
    internal sealed class AndronxConfig
    {
        public UnitKind Andronx;
        public HashSet<string> Machines;
        public int Within, Accuracy;

        public static AndronxConfig Load(string file)
        {
            var root = JObject.Parse(File.ReadAllText(file));
            if ((int?)root["schema"] != 1) throw new FormatException($"andronx.json has schema {root["schema"]}, expected 1");
            var cfg = new AndronxConfig
            {
                Andronx = new UnitKind { Species = (string)root["species"], Rank = (string)root["rank"] },
                Machines = new HashSet<string>(root["machines"].Select(m => (string)m), StringComparer.OrdinalIgnoreCase),
                Within = (int)root["withinTiles"], Accuracy = (int)root["accuracy"],
            };
            return string.IsNullOrEmpty(cfg.Andronx.Species) || string.IsNullOrEmpty(cfg.Andronx.Rank) || cfg.Machines.Count == 0 || cfg.Within < 1 || cfg.Accuracy < 0
                ? throw new FormatException("andronx.json: species, rank, machines, withinTiles and accuracy are needed") : cfg;
        }
    }

    // The Andronx links the alien machines: they aim better near him, and all of them stand still for a turn when he falls.
    internal sealed class AndronxModule : IModule
    {
        internal static AndronxConfig Config; // null = not running

        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            var config = AndronxConfig.Load(Path.Combine(modPath, "assembly", "common", "andronx.json"));
            // The sum over attacker, target and weapon; its only caller works out the aim of a shot.
            harmony.Patch(AccessTools.DeclaredMethod(typeof(BaseConflict), "CalculateAttributeBasedAccuracyModifier", new[] { typeof(float), typeof(bool) })
                    ?? throw new MissingMethodException(nameof(BaseConflict), "CalculateAttributeBasedAccuracyModifier"),
                postfix: new HarmonyMethod(typeof(AndronxHooks), nameof(AndronxHooks.AccuracyPostfix)));
            Config = config;
            return $"1/1 hooks, +{config.Accuracy} accuracy within {config.Within} tiles";
        }

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world)
        {
            if (section == IContentPackLifecycle.Section.GroundCombat) world.RegisterSystem<AndronxSystem>();
        }

        public void Stop() => Config = null;
    }

    internal static class AndronxHooks
    {
        public static void AccuracyPostfix(BaseConflict __instance, ref float __result)
        {
            if (AndronxModule.Config == null) return;
            try { if (AndronxSystem.IsLinked(__instance.Attacker, __instance.AttackerAddress)) __result += AndronxModule.Config.Accuracy; }
            catch (Exception e) { Overhaul.ErrorOnce("andronx.Accuracy", e); }
        }
    }

    public class AndronxSystem : EventSystem
    {
        // On the History, which the game saves in a mission.
        private const string FELL = "xo.andronx.fell"; // on him: his machines have been told
        private const string DOWN = "xo.andronx.down"; // on a machine: PENDING until its next turn begins, NOW until that turn ends
        private const int PENDING = 1, NOW = 2;

        private static bool IsAndronx(Entity unit) => CallerHooks.IsKind(unit, AndronxModule.Config.Andronx);

        private static bool IsAlienMachine(Entity unit) =>
            unit.HasBodyIdentifier() && unit.BodyIdentifier().species != null && AndronxModule.Config.Machines.Contains(unit.BodyIdentifier().species.value) && unit.IsLinkedToController(XenonautsConstants.Players.ALIEN);

        private static int State(Entity unit) => unit.HasHistory() && unit.History().Has(DOWN) ? (int)unit.History().Get(DOWN, 0) : 0;

        // It is losing its turn right now.
        internal static bool IsDown(Entity unit) => AndronxModule.Config != null && State(unit) == NOW;

        // The AI weighs hundreds of shots in one frame, so the conscious Andronx are looked up once per frame.
        private static World _world;
        private static int _frame = -1;
        private static List<Entity> _andronx = new List<Entity>();

        // `at`: the AI also asks for places the machine has not gone to yet.
        internal static bool IsLinked(Entity machine, Address at)
        {
            if (machine == null || !IsAlienMachine(machine)) return false;
            if (_world != machine.World || _frame != Time.frameCount)
            {
                _world = machine.World;
                _frame = Time.frameCount;
                _andronx = _world.FindGroup<CombatantsGroup>().Where(c => c.HasAddress() && IsAndronx(c)).ToList();
            }
            return _andronx.Any(a => !a.Equals(machine) && a.IsAlive() && a.HasAddress() && a.IsCombatantConsciousOnBoard() && a.IsLinkedToController(XenonautsConstants.Players.ALIEN)
                && a.Address().value.EuclidTileDistanceTo(at) <= AndronxModule.Config.Within);
        }

        [Subscriber]
        public void OnFall(CombatantLifecycleEvent report)
        {
            try
            {
                Entity andronx = report.Target;
                if (AndronxModule.Config == null || report.Status == LifeStatusComponent.Status.Conscious || !IsAndronx(andronx) || !andronx.HasHistory() || andronx.History().Has(FELL)) return;
                andronx.History().Set(FELL, 1);
                var machines = World.FindGroup<CombatantsGroup>().Where(c => !c.Equals(andronx) && c.HasHistory() && IsAlienMachine(c) && c.IsCombatantConsciousOnBoard()).ToList();
                foreach (var machine in machines) if (State(machine) == 0) machine.History().Set(DOWN, PENDING);
                if (machines.Count > 0) Toast($"The {andronx.Name().value} is down. Every alien machine on the map loses its next turn.");
            }
            catch (Exception e) { Overhaul.ErrorOnce("andronx.OnFall", e); }
        }

        // After the step in which the game fills up the time units.
        [Subscriber]
        public void OnTurnReady(PhaseStepReport<GCPhases.TurnBegin, Steps.End> report)
        {
            try
            {
                if (AndronxModule.Config == null || !IsAliens(report)) return;
                var machines = World.FindGroup<CombatantsGroup>().Where(c => State(c) == PENDING).ToList();
                if (machines.Count > 0) report.AddPromise(() => ShutDown(machines));
            }
            catch (Exception e) { Overhaul.ErrorOnce("andronx.OnTurnReady", e); }
        }

        private void ShutDown(List<Entity> machines)
        {
            foreach (var machine in machines)
            {
                try
                {
                    machine.History().Set(DOWN, NOW);
                    if (!machine.IsCombatantConsciousOnBoard() || !machine.HasTimeUnits()) continue;
                    machine.TimeUnitsToMinimum();
                    // Only what the player can see anyway.
                    if (SightSystem.IsCombatantVisibleForAnyLocalPlayer(machine)) World.HandleEvent(new MessageTickerCommand(machine, "<color=\"white\">No signal</color>"));
                }
                catch (Exception e) { Overhaul.ErrorOnce("andronx.ShutDown", e); }
            }
        }

        [Subscriber]
        public void OnTurnEnd(PhaseStepReport<GCPhases.TurnEnd, Steps.End> report)
        {
            try
            {
                if (AndronxModule.Config == null || !IsAliens(report)) return;
                foreach (var machine in World.FindGroup<CombatantsGroup>().Where(c => State(c) == NOW).ToList()) machine.History().value.Remove(DOWN);
            }
            catch (Exception e) { Overhaul.ErrorOnce("andronx.OnTurnEnd", e); }
        }

        private static bool IsAliens(IPhaseStepReport report) => report.GetParameter0<GCTurnParameters>().TurnOwner.Name().Equals(XenonautsConstants.Players.ALIEN);

        private void Toast(string text) => World.QueueEvent(new ShowToastCommand(text, GroundCombatConstants.MESMERIZE_TOAST_LIFETIME));
    }
}
