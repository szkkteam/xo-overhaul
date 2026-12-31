using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Artitas;
using Artitas.Events;
using Artitas.Systems;
using Artitas.Utils;
using Common;
using Common.Components;
using Common.Mechanics.Factions;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using EnumT.Extensions;
using GroundCombat.Systems;
using HarmonyLib;
using Newtonsoft.Json.Linq;
using Xenonauts;
using Xenonauts.Common;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Utils;

namespace XoOverhaul.Enemies
{
    internal sealed class PraetorConfig
    {
        public UnitKind Praetor;
        public int Within, MoraleLoss;
        public List<UnitKind> Except; // he has no effect on these

        public static PraetorConfig Load(string file)
        {
            var root = JObject.Parse(File.ReadAllText(file));
            if ((int?)root["schema"] != 1) throw new FormatException($"praetor.json has schema {root["schema"]}, expected 1");
            var cfg = new PraetorConfig { Praetor = new UnitKind { Species = (string)root["species"], Rank = (string)root["rank"] }, Within = (int)root["withinTiles"], MoraleLoss = (int)root["moraleLoss"],
                Except = (root["except"] ?? new JArray()).Select(k => new UnitKind { Species = (string)k["species"], Rank = (string)k["rank"] }).ToList() };
            return string.IsNullOrEmpty(cfg.Praetor.Species) || string.IsNullOrEmpty(cfg.Praetor.Rank) || cfg.Within < 1 || cfg.MoraleLoss < 0 ? throw new FormatException("praetor.json: species, rank, withinTiles and moraleLoss are needed") : cfg;
        }
    }

    // While a Praetor is conscious, the aliens near him cannot be pinned and do not panic. When he falls, they lose heart.
    // Looked up live; nothing is written into the units but the note that his fall has been felt.
    internal sealed class PraetorModule : IModule
    {
        internal static PraetorConfig Config; // null = not running

        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            var config = PraetorConfig.Load(Path.Combine(modPath, "assembly", "common", "praetor.json"));
            harmony.Patch(Method(typeof(MoraleSystem.MoraleCheckSystem), "PerformMoraleCheckOnUnit"), prefix: new HarmonyMethod(typeof(PraetorHooks), nameof(PraetorHooks.MoraleCheckPrefix)));
            harmony.Patch(Method(typeof(SuppressionSystem), "JoinLeaveSuppressedState"), prefix: new HarmonyMethod(typeof(PraetorHooks), nameof(PraetorHooks.SuppressedPrefix)));
            Config = config;
            return $"2/2 hooks, {config.Within} tiles";
        }

        private static System.Reflection.MethodInfo Method(Type type, string name) =>
            AccessTools.DeclaredMethod(type, name) ?? throw new MissingMethodException(type.FullName, name);

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world)
        {
            if (section == IContentPackLifecycle.Section.GroundCombat) world.RegisterSystem<PraetorSystem>();
        }

        public void Stop() => Config = null;
    }

    internal static class PraetorHooks
    {
        public static bool MoraleCheckPrefix(Entity target)
        {
            try { return !PraetorSystem.IsLed(target); }
            catch (Exception e) { Overhaul.ErrorOnce("praetor.MoraleCheck", e); return true; }
        }

        public static bool SuppressedPrefix(Entity actor)
        {
            try
            {
                if (!actor.LifeStatus().IsConscious() || actor.Suppression() < actor.Bravery() || !PraetorSystem.IsLed(actor)) return true;
                actor.LeaveSuppressed();
                return false;
            }
            catch (Exception e) { Overhaul.ErrorOnce("praetor.Suppressed", e); return true; }
        }
    }

    public class PraetorSystem : EventSystem
    {
        private const string FELL = "xo.praetor.fell"; // on his History: 1 once his crew has felt it

        private static bool IsAlien(Entity unit) => unit.IsLinkedToController(XenonautsConstants.Players.ALIEN);

        private static bool IsPraetor(Entity unit) => CallerHooks.IsKind(unit, PraetorModule.Config.Praetor);

        private static bool IsExcept(Entity unit) => PraetorModule.Config.Except.Any(k => CallerHooks.IsKind(unit, k));

        private static bool IsNear(Entity a, Entity b) => a.Address().value.EuclidTileDistanceTo(b.Address().value) <= PraetorModule.Config.Within;

        // An alien with a conscious Praetor near by; he himself is one too.
        internal static bool IsLed(Entity unit) => PraetorModule.Config != null && unit.HasAddress() && IsAlien(unit) && !IsExcept(unit)
            && unit.World.FindGroup<CombatantsGroup>().Any(c => c.HasAddress() && IsPraetor(c) && IsAlien(c) && c.IsCombatantConsciousOnBoard() && IsNear(c, unit));

        [Subscriber]
        public void OnDeath(PostCombatantDeathReport report) => Fall(report.Actor);

        [Subscriber]
        public void OnStun(PostCombatantStunReport report) => Fall(report.Actor);

        private void Fall(Entity praetor)
        {
            try
            {
                if (PraetorModule.Config == null || !praetor.HasAddress() || !praetor.HasHistory() || !IsPraetor(praetor) || praetor.History().Has(FELL)) return;
                praetor.History().Set(FELL, 1);
                // The owner too: a soldier of ours under mind control is not one of his crew.
                foreach (var alien in World.FindGroup<CombatantsGroup>().Where(c => !c.Equals(praetor) && c.HasAddress() && c.HasMorale() && IsAlien(c) && c.IsLinkedToOwner(XenonautsConstants.Players.ALIEN) && !IsExcept(c) && c.IsCombatantConsciousOnBoard()
                    && c.CombatantMeta()?.value.Has(CombatantMetaComponent.Type.MoraleImmune) != true && IsNear(c, praetor)).ToList())
                {
                    if (IsLed(alien)) continue; // another one still stands
                    alien.DeltaMorale(-PraetorModule.Config.MoraleLoss);
                    // Only what the player can see anyway.
                    if (SightSystem.IsCombatantVisibleForAnyLocalPlayer(alien)) World.HandleEvent(new MessageTickerCommand(alien, "<color=\"purple\">Loses heart</color>"));
                }
            }
            catch (Exception e) { Overhaul.ErrorOnce("praetor.Fall", e); }
        }
    }
}
