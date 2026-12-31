using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Events;
using Artitas.Systems;
using Artitas.Utils;
using Artitas.Components;
using Common;
using Common.Boards;
using Common.Boards.System;
using Common.Components;
using Common.FSM.Systems;
using Common.Mechanics.Factions;
using Common.RPG;
using Common.Taxonomies;
using Common.Util;
using RSG;
using Xenonauts;
using Xenonauts.Common;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Systems;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Utils;

namespace XoOverhaul.Medals
{
    // What medals and awards do in a mission. People of the player only, and only while they are conscious and themselves.
    public class MedalAbilitySystem : EventSystem
    {
        private static MedalConfig Config => MedalsModule.Config;

        internal static bool IsOurs(Entity unit) =>
            unit.HasBodyIdentifier() && unit.BodyIdentifier().species.Is(Species.Human()) && unit.IsLinkedToOwner(XenonautsConstants.Players.XENONAUT);

        // Standing, on the map, and not under alien control.
        internal static bool IsHimself(Entity unit) => unit.IsAlive() && unit.IsCombatantConsciousOnBoard() && unit.Controller()?.Value != null && unit.Controller().Value.Equals(unit.Owner()?.Value);

        internal static bool Can(Entity unit, string ability) => Config != null && IsOurs(unit) && IsHimself(unit) && unit.HasHistory() && MedalStore.Has(Config, unit.History(), ability);

        // An Unbroken soldier near this one.
        internal static bool HasSteadyComrade(Entity unit)
        {
            if (Config == null || !unit.HasController() || !unit.HasAddress()) return false;
            int tiles = Config.Abilities[MedalConfig.UNBROKEN]["tiles"];
            return unit.World.FindGroup<CombatantsGroup>().Any(c => !c.Equals(unit) && c.HasAddress() && c.HasController() && c.Controller().Value.Equals(unit.Controller().Value)
                && c.Address().value.EuclidTileDistanceTo(unit.Address().value) <= tiles && Can(c, MedalConfig.UNBROKEN));
        }

        internal static int Round(World world) => (int)Math.Round(world.GetMission().Rounds().Value);

        private List<Entity> Holders(string ability, string used) =>
            World.FindGroup<CombatantsGroup>().Where(c => Can(c, ability) && c.HasHistory() && c.HasAddress() && !c.History().Has(used)).ToList();

        internal static void Say(Entity unit, string text) => unit.World.HandleEvent(new MessageTickerCommand(unit, $"<color=\"white\">{text}</color>"));

        [Subscriber(Priority = -1000)]
        public void OnMissionBegin(PhaseStepReport<GCPhases.GameBegin, Steps.End> report)
        {
            report.AddPromise(() =>
            {
                try
                {
                    foreach (var unit in World.FindGroup<CombatantsGroup>().Where(c => c.HasHistory()).ToList())
                    {
                        MedalStore.ForgetMission(unit.History());
                        if (IsOurs(unit) && unit.HasHitPoints()) unit.History().Set(MedalStore.MAXIMUM, unit.HitPoints().Maximum);
                    }
                }
                catch (Exception e) { Overhaul.ErrorOnce("medals.OnMissionBegin", e); }
            });
        }

        // Before the game fills up the time units in this same step, so that whoever comes back gets his turn.
        [Subscriber(Priority = 1000)]
        public void OnTurnBegin(PhaseStepReport<GCPhases.TurnBegin, Steps.Begin> report)
        {
            try
            {
                if (!IsPlayers(report)) return;
                foreach (var holder in Holders(MedalConfig.SNAP_OUT, MedalStore.SNAP)) report.AddPromise(() => Guarded("SnapOut", () => SnapOut(holder)));
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.OnTurnBegin", e); }
        }

        // After that, or the comrade would get up with all of them.
        [Subscriber(Priority = 1000)]
        public void OnTurnReady(PhaseStepReport<GCPhases.TurnBegin, Steps.End> report)
        {
            try
            {
                if (!IsPlayers(report)) return;
                foreach (var holder in Holders(MedalConfig.ON_YOUR_FEET, MedalStore.FEET)) report.AddPromise(() => Guarded("OnYourFeet", () => OnYourFeet(holder)));
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.OnTurnReady", e); }
        }

        private static bool IsPlayers(IPhaseStepReport report) => report.GetParameter0<GCTurnParameters>().TurnOwner.Name().Equals(XenonautsConstants.Players.XENONAUT);

        // A failed step must never hold up the turn.
        private static IPromise Guarded(string site, Func<IPromise> step)
        {
            try { return step() ?? Promise.Resolved(); }
            catch (Exception e) { Overhaul.ErrorOnce("medals." + site, e); return Promise.Resolved(); }
        }

        private IPromise SnapOut(Entity holder)
        {
            if (!Can(holder, MedalConfig.SNAP_OUT)) return null;
            Address at = holder.Address().value;
            var sight = new LineOfSight(World.GetSystem<GCBoardSystem>().Probe);
            foreach (var comrade in World.FindGroup<CombatantsGroup>()
                .Where(c => IsOurs(c) && c.IsCombatantConsciousOnBoard() && c.HasAddress() && !IsHimself(c)
                    && c.Address().value.EuclidTileDistanceTo(at) <= Config.Abilities[MedalConfig.SNAP_OUT]["tiles"])
                .OrderBy(c => c.Address().value.EuclidTileDistanceTo(at)).ToList())
            {
                var control = ControlOf(comrade);
                if (control == null || !sight.CanSee(at, comrade.Address().value, 360f)) continue;
                holder.History().Set(MedalStore.SNAP, 1);
                // The game gives a freed soldier back only after its camera work. Done at once, a save in between is safe,
                // and doing it a second time changes nothing.
                MindControlAbility.EndMindcontrol(control, null, default);
                control.Stop(); // the usual end follows by itself, with its message
                Say(holder, "Snap out of it!");
                return World.WaitFor(1f);
            }
            return null;
        }

        // The control this soldier is under, or null.
        private static AbilityState ControlOf(Entity soldier)
        {
            var abilities = soldier.World.GetSystem<Common.RPG.AbilitySystem>();
            foreach (var id in new[] { GroundCombatConstants.NAME_ABILITY_MIND_CONTROL, GroundCombatConstants.NAME_ABILITY_MIND_CONTROL_MESMERIZE })
            {
                var state = abilities.GetAbilityActiveOnTarget(id, soldier);
                if (state.IsSet && !state.Value.IsDone()) return state.Value;
            }
            return null;
        }

        private IPromise OnYourFeet(Entity holder)
        {
            if (!Can(holder, MedalConfig.ON_YOUR_FEET)) return null;
            Address at = holder.Address().value;
            var board = World.GetSystem<BoardSystem>().Board;
            var comrade = World.FindGroup<CombatantsGroup>().FirstOrDefault(c => IsOurs(c) && c.LifeStatus().IsUnconscious() && c.HasStun() && c.HitPoints().Value >= 1
                && c.HasAddress() && c.Address().value.floor == at.floor && c.Address().value.IsTileAdjacent(at) && StunSystem.CanActorStandUp(board, c));
            if (comrade == null) return null;
            holder.History().Set(MedalStore.FEET, 1);
            // Pinned from the alien turn, he would wake up pinned and lose all his time units a frame later.
            if (comrade.HasSuppression()) comrade.SuppressionToMinimum();
            // Half of his health in stun, so that he does not drop again at the next scratch.
            var stun = comrade.Stun();
            comrade.AddStun(stun.Minimum, Math.Min(stun.Value, (float)Math.Floor(comrade.HitPoints().Value / 2)), stun.Maximum);
            var time = comrade.TimeUnits();
            comrade.AddTimeUnits(time.Minimum, (float)Math.Floor(time.Maximum * Config.Abilities[MedalConfig.ON_YOUR_FEET]["timeUnits"] / 100f), time.Maximum);
            World.HandleEvent(new MoveToCameraCommand(at.position, 0.5f));
            Say(holder, "On your feet!");
            return World.WaitFor(1.5f);
        }

        internal static bool IsHisTurn(Entity unit) => unit.HasController() && unit.Controller().Value.Equals(unit.World.FindTagged<TurnOwnerPlayerTag>());

        // His last attack in a turn of his own side was in this round.
        internal static bool HasAttacked(Entity unit) =>
            unit.HasHistory() && unit.History().Has(MedalStore.ATTACKED) && unit.History().Get(MedalStore.ATTACKED, 0) == Round(unit.World);

        [Subscriber]
        public void OnShot(ProjectileShotEvent report) => Attacked(report.Projectile?.Conflict?.Attacker); // grenades too

        [Subscriber]
        public void OnMelee(MeleeFinishedEvent report) => Attacked(report.Conflict?.Attacker);

        private void Attacked(Entity unit)
        {
            try
            {
                Entity turn = World.FindTagged<TurnOwnerPlayerTag>();
                if (unit == null || turn == null || !IsOurs(unit) || !unit.HasHistory() || !unit.HasController() || !unit.Controller().Value.Equals(turn) || HasAttacked(unit)) return;
                unit.History().Set(MedalStore.ATTACKED, Round(World));
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Attacked", e); }
        }

        // Aliens that fell while they controlled one of us. The reports after a fall come too late to see it: the game ends
        // the control on this event, so it is looked up before the game's own ability system (priority 0) gets it.
        private readonly HashSet<Entity> _controllers = new HashSet<Entity>();

        [Subscriber(Priority = 1000)]
        public void OnFall(CombatantLifecycleEvent report)
        {
            try
            {
                if (Config == null || report.Status == LifeStatusComponent.Status.Conscious || IsOurs(report.Target)) return;
                if (World.GetSystem<Common.RPG.AbilitySystem>().GetActiveAbilities().Any(s => report.Target.Equals(s.Source) && s.Target != null && s.Target.IsAlive() && IsOurs(s.Target)
                    && (s.Ability.Definition.ID == GroundCombatConstants.NAME_ABILITY_MIND_CONTROL || s.Ability.Definition.ID == GroundCombatConstants.NAME_ABILITY_MIND_CONTROL_MESMERIZE)))
                    _controllers.Add(report.Target);
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.OnFall", e); }
        }

        [Subscriber]
        public void OnDeath(PostCombatantDeathReport report)
        {
            Freed(report.Actor);
            MakeAnExample(report.Actor);
            try
            {
                Entity killer = KillerOf(report.Actor, death: true);
                if (killer != null && !IsOurs(report.Actor) && Can(killer, MedalConfig.UNTOUCHABLE) && killer.IsHostileTo(report.Actor)) killer.History().Set(MedalStore.KILLED, Round(World));
                Entity turn = World.FindTagged<TurnOwnerPlayerTag>();
                if (killer == null || turn == null || IsOurs(report.Actor) || !Can(killer, MedalConfig.IN_THE_ZONE) || !killer.HasHistory() || !killer.IsHostileTo(report.Actor) || !killer.Controller().Value.Equals(turn)) return;
                int round = Round(World);
                if (killer.History().Has(MedalStore.ZONE) && killer.History().Get(MedalStore.ZONE, 0) == round) return;
                killer.History().Set(MedalStore.ZONE, round);
                float before = killer.TimeUnits().Value;
                killer.DeltaTimeUnits(Config.Abilities[MedalConfig.IN_THE_ZONE]["timeUnits"]);
                Say(killer, $"In the zone: +{killer.TimeUnits().Value - before:0} TU");
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.InTheZone", e); }
        }

        // One system may listen to a report only once, so OnDeath calls this. What pins an alien loses its time units, as with every other suppression.
        private void MakeAnExample(Entity victim)
        {
            try
            {
                Entity killer = KillerOf(victim, death: true);
                if (killer == null || IsOurs(victim) || !victim.HasAddress() || !Can(killer, MedalConfig.EXAMPLE) || !killer.IsHostileTo(victim)) return;
                var example = Config.Abilities[MedalConfig.EXAMPLE];
                Address at = victim.Address().value;
                var shaken = World.FindGroup<CombatantsGroup>().Where(c => !c.Equals(victim) && c.IsAlive() && c.IsCombatantConsciousOnBoard() && c.HasGCCombatantMeta() && c.GCCombatantMeta().CanBeSuppressed(c) && killer.IsHostileTo(c)
                    && c.HasAddress() && c.Address().value.floor == at.floor && c.Address().value.EuclidTileDistanceTo(at) <= example["tiles"]).ToList();
                foreach (var unit in shaken) unit.DeltaSuppression(SingleTargetDamage.CalculatePostResistanceDamage(DataLoadedEnums.DamageType.Suppression(), example["suppression"], unit));
                // Nothing is said about aliens nobody sees.
                if (shaken.Any(c => SightSystem.IsCombatantVisibleFor(killer.Controller(), c))) Say(killer, "Made an example");
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Example", e); }
        }

        [Subscriber]
        public void OnStun(PostCombatantStunReport report) => Freed(report.Actor);

        // Who did it is known only now.
        private void Freed(Entity alien)
        {
            try
            {
                if (!_controllers.Remove(alien)) return;
                Entity saviour = KillerOf(alien, death: alien.LifeStatus().IsDead());
                if (saviour != null && IsOurs(saviour) && saviour.HasHistory() && saviour.IsHostileTo(alien)) saviour.History().Set(MedalStore.STOPPED, 1);
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Freed", e); }
        }

        // A Psion Master was pinned and lost this soldier (PsionHooks.Release).
        internal static void Pinned(Entity alien, Entity soldier)
        {
            try
            {
                if (Config == null || !IsOurs(soldier) || !alien.HasDamageHistory()) return;
                var last = alien.DamageHistory().LastOrDefault(e => e.Stat == StatChangeReport.StatType.Suppression);
                Entity saviour = last == null || !last.Conflict.IsSet ? null : last.Conflict.Value.Attacker;
                if (saviour != null && saviour.IsAlive() && IsOurs(saviour) && saviour.HasHistory() && saviour.IsHostileTo(alien)) saviour.History().Set(MedalStore.STOPPED, 1);
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Pinned", e); }
        }

        // As GCExperienceSystem.RecordStunOrDeath finds him.
        private static Entity KillerOf(Entity victim, bool death)
        {
            if (!victim.HasDamageHistory()) return null;
            var last = victim.DamageHistory().LastOrDefault(e => e.Stat == StatChangeReport.StatType.HitPoint || !death && e.Stat == StatChangeReport.StatType.Stun);
            var attacker = last == null || !last.Conflict.IsSet ? null : last.Conflict.Value.Attacker;
            return attacker != null && attacker.IsAlive() && attacker.IsMemberOfCombatants() ? attacker : null;
        }
    }
}
