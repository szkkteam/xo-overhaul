using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Events;
using Artitas.Systems;
using Artitas.Utils;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.FSM.Systems;
using Common.Mechanics.Factions;
using Common.RPG;
using Common.Screens.Events;
using HarmonyLib;
using UnityEngine;
using Xenonauts;
using Xenonauts.Events;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Systems.Objectives;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Data.Missions;
using Section = Common.Content.Lifecycle.IContentPackLifecycle.Section;

namespace XoAutoTest
{
    /// <summary>Entry point. Without the environment variable XO_AUTOTEST this mod only logs nothing and does nothing.</summary>
    public sealed class AutoTestMod : IContentPackLifecycle
    {
        private static bool Wanted => !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("XO_AUTOTEST"));

        public void Create(ContentPackState pack, Harmony patcher)
        {
            if (!Wanted) return;
            try
            {
                Watch.Start();
                L.Info("BOOT", "xo_autotest from " + pack.path + " build " + typeof(AutoTestMod).Module.ModuleVersionId.ToString("N").Substring(0, 8));
                Host.Ensure();
                Builtins.Register();
                patcher.Patch(AccessTools.Method(typeof(GroundCombatMission), nameof(GroundCombatMission.ProcessOutcomeEffects)) ?? throw new MissingMethodException("GroundCombatMission.ProcessOutcomeEffects"),
                    postfix: new HarmonyMethod(typeof(Results), nameof(Results.MissionPost)));
                try { patcher.Patch(AccessTools.Method(typeof(EntityStatusGCObjective), nameof(EntityStatusGCObjective.Check), new Type[0]) ?? throw new MissingMethodException("EntityStatusGCObjective.Check"),
                    prefix: new HarmonyMethod(typeof(Hold), nameof(Hold.CheckPre))); }
                catch (Exception e) { L.Ex("BOOT nowin", e); }   // the scripts without nowin still run
                try { patcher.Patch(AccessTools.Method(typeof(Xenonauts.Strategy.Systems.TimeTransitionSystem), "UpdateTimeOnBase") ?? throw new MissingMethodException("TimeTransitionSystem.UpdateTimeOnBase"),
                    prefix: new HarmonyMethod(typeof(Clock), nameof(Clock.TickPre))); }
                catch (Exception e) { L.Ex("BOOT clock", e); }
                try { patcher.Patch(AccessTools.Method(typeof(Xenonauts.GroundCombat.Systems.GCInventorySystem), "HaveTuToMove") ?? throw new MissingMethodException("GCInventorySystem.HaveTuToMove"),
                    prefix: new HarmonyMethod(typeof(Gear), nameof(Gear.HaveTuPre))); }
                catch (Exception e) { L.Ex("BOOT wear, arm", e); }
                try { patcher.Patch(AccessTools.Method(typeof(Xenonauts.Common.Components.Item.GeoBaseItemRequestStrategy), "RequestItem", new[] { typeof(Artitas.Entity) }) ?? throw new MissingMethodException("GeoBaseItemRequestStrategy.RequestItem"),
                    prefix: new HarmonyMethod(typeof(SpawnKit), nameof(SpawnKit.OrderPre))); }
                catch (Exception e) { L.Ex("BOOT spawn", e); }
                AutoTest.StartIfRequested();
            }
            catch (Exception e) { L.Ex("BOOT", e); }
        }

        public void Destroy() { if (AutoTest.Active) L.Info("BOOT", "unloaded"); }

        public void OnWorldCreate(Section section, WeakReference<World> world)
        {
            if (!Wanted || !world.TryGetTarget(out World w)) return;
            try
            {
                if (section == Section.Strategy) { Game.StrategyEntered = false; w.RegisterSystem<StrategyWatch>(); }
                else if (section == Section.GroundCombat) w.RegisterSystem<TacticalWatch>();
            }
            catch (Exception e) { L.Ex("BOOT OnWorldCreate " + section, e); }
        }

        public void OnWorldDispose(Section section, WeakReference<World> world) { }
        public IEnumerable<Common.Content.Descriptor> GetRequiredAssets(Section section) => Enumerable.Empty<Common.Content.Descriptor>();
    }

    /// <summary>Carries the coroutine through every screen change.</summary>
    public sealed class Host : MonoBehaviour
    {
        private static Host _i;
        internal static void Ensure()
        {
            if (_i != null) return;
            var go = new GameObject("XoAutoTest");
            DontDestroyOnLoad(go);
            _i = go.AddComponent<Host>();
        }
        public static Coroutine Run(IEnumerator co) => _i.StartCoroutine(co);
        private bool _crashSaid;
        /// <summary>The game keeps the exception behind its crash window to itself. The last words are what run.py looks for: it ends the game and starts it again.</summary>
        private void Update()
        {
            if (_crashSaid) return;
            var m = Xenonauts.XenonautsMain.Instance; if (m == null || !m.HasCrashed) return;
            _crashSaid = true; Exception e = null;
            try { e = ((Artitas.Utils.Optional<Exception>)HarmonyLib.AccessTools.Field(typeof(Xenonauts.XenonautsMain), "_exitException").GetValue(m)).Value; } catch (Exception x) { e = x; }
            Debug.LogError("[xo] GAME CRASH " + e + "\nAn exception occurred during Update(crash window)");
        }
        private void LateUpdate() { try { Closeup.Tick(); } catch (Exception e) { Closeup.Off(); L.Ex("CLOSEUP", e); } }
    }

    /// <summary>cmd nowin on: a mission without enemies (or soldiers) goes on. Every "team or side is out" objective asks EntityStatusGCObjective.Check(),
    /// after a death and at the begin of each turn.</summary>
    internal static class Hold
    {
        public static bool On { get; private set; }
        public static void Set(bool on, string why) { if (On != on) L.Info("GAME", (on ? "victory and defeat are off" : "victory and defeat count again") + " (" + why + ")"); On = on; }
        public static bool CheckPre(ref Xenonauts.Common.Systems.Objective.Result __result) { if (!On) return true; __result = Xenonauts.Common.Systems.Objective.Result.Ongoing; return false; }
    }

    /// <summary>cmd clock stop: no geoscape time passes, also after loading and whatever a window does to the game's own pause counter. A script's clock runs otherwise.</summary>
    internal static class Clock
    {
        public static bool Stopped { get; private set; }
        public static void Set(bool stop, string why) { if (Stopped != stop) L.Info("GAME", (stop ? "the geoscape clock stands still" : "the geoscape clock runs again") + " (" + why + ")"); Stopped = stop; }
        public static bool TickPre() => !Stopped;
    }

    /// <summary>What the strategy side reported since the script began.</summary>
    internal static class Results
    {
        public static int Missions, Won;
        public static void Reset() { Missions = Won = 0; }

        /// <summary>Postfix on GroundCombatMission.ProcessOutcomeEffects: runs when the result screen is closed, after deaths and loot.</summary>
        public static void MissionPost(Entity mission)
        {
            try
            {
                var r = mission.MissionResult().value as MissionCombatResult;
                bool won = (r?.Outcome as GroundCombatOutcome)?.IsXenonautVictory() ?? false;
                Missions++; if (won) Won++;
                L.Info("GAME", "mission result: " + (won ? "WON" : "LOST") + ", map " + (r != null && r.Map.IsSet ? r.Map.Value.ToString() : "?") + ", item kinds recovered " + (r?.RecoveredItems?.Count() ?? 0));
            }
            catch (Exception e) { L.Ex("GAME mission result", e); }
        }
    }

    public sealed class StrategyWatch : EventSystem
    {
        private bool _entered;
        [Subscriber]
        public void OnEnter(EnterScreenReport r)
        {
            if (_entered) return;
            _entered = true;
            L.Info("GAME", "strategy ready, " + Game.Now(World).ToString("yyyy-MM-dd HH:mm"));
            Game.StrategyEntered = true;
        }
    }

    public sealed class TacticalWatch : EventSystem
    {
        [Subscriber]
        public void OnBegin(PhaseStepReport<GCPhases.GameBegin, Steps.End> r) { Ready(false); }
        [Subscriber]
        public void OnLoad(PhaseStepReport<GCPhases.Load, Steps.End> r) { Ready(true); }

        private void Ready(bool fromSave)
        {
            Game.TacticalFromSave = fromSave; Game.PlayerTurn = 0; Game.MissionOver = false;
            L.Info("GAME", "tactical ready" + (fromSave ? " (from save)" : "") + ", players: " + string.Join(", ",
                World.FindGroup<PlayersGroup>().Select(p => p.Name().value + "=" + (p.Controlling() ?? Enumerable.Empty<Entity>()).Count())));
        }

        [Subscriber]
        public void OnTurn(PhaseStepReport<GCPhases.TurnControl, Steps.Begin> r)
        {
            Entity owner = r.GetParameter0<GCTurnParameters>().TurnOwner;
            Crews.Phase(owner.Name().value);
            if (owner.IsMemberOfLocalPlayers()) Game.PlayerTurn++;
        }

        // ---- what units do (did?, fire). Counting only: a mistake here must never disturb the game
        private static void Try(Action a) { try { a(); } catch (Exception e) { L.Ex("WATCH", e); } }
        /// <summary>A shot at the ground has no target and counts too.</summary>
        private static bool AtEnemy(Entity who, Entity target) => who != null && (target == null || target != who && (!Tac.IsUnit(target) || who.IsHostileTo(target)));

        [Subscriber]
        public void OnShot(ProjectileShotEvent e) => Try(() => { var c = e.Projectile.Conflict; if (AtEnemy(c.Attacker, c.Target)) Crews.Attack(c.Attacker, c); });
        [Subscriber]
        public void OnMelee(MeleeFinishedEvent e) => Try(() => { if (AtEnemy(e.Conflict.Attacker, e.Conflict.Target)) Crews.Attack(e.Conflict.Attacker, e.Conflict); });
        [Subscriber]
        public void OnAbility(AbilityEvent e) => Try(() =>
        {
            // shots and bites are counted above; MIND_CONTROL is the result of the attack that was cast before
            if (e.Parameters is ProjectileConflict || e.Parameters is MeleeConflict || e.AbilityID == GroundCombatConstants.NAME_ABILITY_MIND_CONTROL) return;
            Entity who = (e.Parameters as BaseConflict)?.Attacker ?? e.Source;
            if (who != null && e.Target != null && Tac.IsUnit(who) && Tac.IsUnit(e.Target) && who != e.Target && who.IsHostileTo(e.Target)) Crews.Attack(who, e.Parameters ?? e);
        });
        [Subscriber]
        public void OnMoved(MovedToReport e) => Try(() => Crews.Moved(e.Actor, e.Previous, e.Next));
        [Subscriber]
        public void OnSequenceStart(ShotSequenceStartReport e) => Try(() => Shots.Start(e));
        [Subscriber]
        public void OnSequenceEnd(ShotSequenceFinishedReport e) => Try(() => Shots.Finish(e));
        [Subscriber]
        public void OnImpact(ProjectileImpactReport e) => Try(() => Shots.Landed(e.Conflict, true, e.Target));
        [Subscriber]
        public void OnMiss(ProjectileMissEvent e) => Try(() => Shots.Landed(e.Projectile.Conflict, false, null));
        [Subscriber]
        public void OnRefusal(InvalidOperationEvent e) => Try(() => Shots.Reason = string.IsNullOrEmpty(e.Reason) ? e.Error.ToString() : e.Reason);

        [Subscriber]
        public void OnEnd(MissionEndReport r) { Game.MissionOver = true; }
    }
}
