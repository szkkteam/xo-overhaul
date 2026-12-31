using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Utils;
using Common.RPG;
using Common.Boards.System;
using Common;
using Common.Content;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.Mechanics.Factions;
using HarmonyLib;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Systems;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Abilities.Shoot;
using Xenonauts.GroundCombat.Animation.Acts;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Utils;

namespace XoOverhaul.Mines
{
    // The vanilla proximity grenade (unused by the game) turns into an effect that goes off as soon as anything is in
    // its area, itself included, so it explodes on landing. Here it is armed once the thrower's turn is over, and only
    // an enemy of the thrower who moves in its area sets it off. The mine itself, its blast and its save data stay
    // vanilla; we only write down who threw it and when, and filter what the vanilla trigger reports.
    internal sealed class MinesModule : IModule, IFallback
    {
        private const string ITEM = "item/weapon/grenade_proximity";

        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            harmony.Patch(Method(typeof(ProximityGrenadeAbility), "PrimeGrenade"), prefix: new HarmonyMethod(typeof(MineHooks), nameof(MineHooks.Landing)), postfix: new HarmonyMethod(typeof(MineHooks), nameof(MineHooks.Landed)));
            harmony.Patch(Method(typeof(MovementEnvironmentEffectTrigger), "Targets"), postfix: new HarmonyMethod(typeof(MineHooks), nameof(MineHooks.Targets)));
            harmony.Patch(Method(typeof(DamageEnvironmentEffect), "Apply"), prefix: new HarmonyMethod(typeof(MineHooks), nameof(MineHooks.GoOff)), finalizer: new HarmonyMethod(typeof(MineHooks), nameof(MineHooks.Blast)));
            return "5/5 hooks";
        }

        private static System.Reflection.MethodInfo Method(Type type, string name) =>
            AccessTools.DeclaredMethod(type, name) ?? throw new MissingMethodException(type.FullName, name);

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world) => MineHooks.Pending.Clear();

        // Without us the mine explodes on landing, stays in the world and would be in the stores again after the mission.
        // So it becomes a normal grenade, which is used up. Changes the loaded template, no save.
        public void Fallback(string modPath, IContentPackLifecycle.Section section)
        {
            if (section != IContentPackLifecycle.Section.GroundCombat) return;
            var mine = Overhaul.IfLoaded(ITEM);
            if (mine == null) return; // nobody brought one
            var abilities = mine.Get<GCAbilityDefinitionsComponent>().value;
            for (int i = 0; i < abilities.Count; i++)
                if (abilities[i] is ProximityGrenadeAbilityDefinition a)
                    abilities[i] = new GrenadeAbilityDefinition
                    {
                        Name = a.Name, AbsoluteCostTimeUnits = a.AbsoluteCostTimeUnits, PercentageCostTimeUnits = a.PercentageCostTimeUnits,
                        ImportanceScale = a.ImportanceScale, Crosshair = a.Crosshair, Accuracy = a.Accuracy, Tooltip = a.Tooltip,
                    };
        }

        public void Stop() => MineHooks.Pending.Clear();
    }

    internal static class MineHooks
    {
        // On the History component of the mine, which is saved with it.
        private const string THROWER = "xo.mine.by."; // + name of the thrower's player -> round of the throw
        private const string SPENT = "xo.mine.spent"; // it has gone off, or can never go off

        // The blast waits for the camera as an act of the victim. If he dies first, the game may drop the act; then the
        // mine is still armed. Not saved: the game saves only when no act is left.
        internal static readonly Dictionary<Entity, (Entity Victim, int Frame)> Pending = new Dictionary<Entity, (Entity, int)>();

        private static bool IsPending(Entity mine) => Pending.TryGetValue(mine, out var p)
            && (Time.frameCount - p.Frame < 5 || mine.World.GetSystem<ActionSystem>().HasPendingActFor<ObservedAct>(p.Victim));

        // Before the game turns the grenade into an effect: that can already ask for targets.
        public static void Landing(AbilityState state, ProjectileImpactReport impact)
        {
            try
            {
                Entity mine = state.Source;
                string player = impact.Projectile.Conflict.Attacker.Controller().Value.Name().value;
                var history = new HistoryComponent();
                history.Set(THROWER + player, Round(mine.World));
                mine.Add(history);
            }
            catch (Exception e) { Overhaul.ErrorOnce("mines.Landing", e); }
        }

        // The game gives the mine a priority among smoke, fire and gas, the lowest: any of them takes its tiles out of the mine's area for good.
        // Without a priority the game leaves its area alone, and the other effect lies there as well.
        public static void Landed(AbilityState state)
        {
            try { if (state.Source.HasPriority()) state.Source.RemovePriority(); }
            catch (Exception e) { Overhaul.ErrorOnce("mines.Landed", e); }
        }

        // Runs for fire, gas and every other effect with this trigger too: those have no record of ours.
        public static void Targets(Entity effect, IEvent @event, ref IEnumerable<Entity> __result)
        {
            bool ours = false;
            try
            {
                var history = effect.HasHistory() ? effect.History() : null;
                string key = history?.value.Keys.FirstOrDefault(k => k.StartsWith(THROWER, StringComparison.Ordinal));
                if (key == null) return;
                ours = true;
                Entity victim = null;
                if (@event is MovedToReport && !history.Has(SPENT) && !IsPending(effect))
                {
                    Entity thrower = effect.World.GetPlayer((XenonautsConstants.Players)key.Substring(THROWER.Length));
                    Entity turn = effect.World.FindTagged<TurnOwnerPlayerTag>();
                    bool armed = Round(effect.World) > history.Get(key, 0) || turn != null && !turn.Equals(thrower);
                    if (armed) victim = __result.FirstOrDefault(t => t.IsMemberOfCombatants() && t.IsCombatantConscious() && thrower.IsHostileTo(t));
                }
                if (victim != null && !CanExplode(effect))
                {
                    history.Set(SPENT, 1);
                    victim = null;
                }
                if (victim != null) Pending[effect] = (victim, Time.frameCount);
                __result = victim == null ? Enumerable.Empty<Entity>() : new[] { victim };
            }
            catch (Exception e)
            {
                Overhaul.ErrorOnce("mines.Targets", e);
                if (ours) __result = Enumerable.Empty<Entity>(); // in doubt it lies inert; the vanilla answer would hit anyone
            }
        }

        // What the blast needs comes back from the save. A mine that lost it stays a harmless object.
        private static bool CanExplode(Entity mine)
        {
            var blast = mine.EnvironmentEffect().value.OfType<EnvironmentEffect>().SelectMany(e => e.Handler)
                .OfType<ObservedEnvironmentEffect>().SelectMany(o => o.delegates).OfType<DamageEnvironmentEffect>().FirstOrDefault();
            if (!mine.HasAddress() || !(blast?.Damage is ExplosionDamage explosion) || explosion.damage == null || explosion.explosionPrefab == null)
            {
                Overhaul.Log.Error("[xo] mines: a mine has lost its explosive and lies inert");
                return false;
            }
            // The thrower may have left the map or the save. Without him the game uses the mine itself, as for any fire.
            if (blast.Origin != null && !(blast.Origin.IsAlive() && blast.Origin.HasAddress())) blast.Origin = null;
            return true;
        }

        // DamageEnvironmentEffect.Apply, the moment it really goes off. From here on it is used up, whatever the blast does:
        // an empty recovery list is how the game itself says "do not bring this back". One blast only.
        public static bool GoOff(Entity effect)
        {
            try
            {
                var history = effect.HasHistory() ? effect.History() : null;
                if (history == null || !history.value.Keys.Any(k => k.StartsWith(THROWER, StringComparison.Ordinal))) return true;
                if (history.Has(SPENT)) return false;
                history.Set(SPENT, 1);
                Pending.Remove(effect);
                effect.AddRecoveredItems();
            }
            catch (Exception e) { Overhaul.ErrorOnce("mines.GoOff", e); }
            return true;
        }

        // A blast of ours that fails must not break the step that set it off.
        public static Exception Blast(Entity effect, Exception __exception)
        {
            if (__exception == null) return null;
            try
            {
                if (!effect.HasHistory() || !effect.History().Has(SPENT)) return __exception;
                Overhaul.ErrorOnce("mines.Blast", __exception);
                return null;
            }
            catch { return __exception; }
        }

        private static int Round(World world) => (int)Math.Round(world.GetMission().Rounds().Value);
    }
}
