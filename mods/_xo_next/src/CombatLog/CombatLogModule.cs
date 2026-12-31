using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Events;
using Artitas.Systems;
using Artitas.Utils;
using Common.Boards;
using Common.Components;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.FSM.Systems;
using Common.Input;
using Common.Input.DataStructures;
using Common.Mechanics.Factions;
using Common.Screens;
using Common.UI.Toasts;
using HarmonyLib;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Events;
using Xenonauts.Common.Settings;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Abilities.Shoot;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.UI;

namespace XoOverhaul.CombatLog
{
    // Slice 11 B: what happened in the mission, one line per action. No patch: one system that listens to the game's own reports (this file),
    // the log itself without any game type (Book) and the window (Panel). Nothing is saved.
    internal sealed class CombatLogModule : IModule
    {
        public string Blocker(ContentPackState pack) => null;
        public string Start(string modPath, Harmony harmony) => $"key {CombatLogSystem.KEY}, the last {Book.MOST} lines";

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world)
        {
            if (section != IContentPackLifecycle.Section.GroundCombat) return;
            world.RegisterSystem<CombatLogSystem>();
            CombatLogCommands.Bind();
        }

        public void Stop() { }
    }

    public sealed class CombatLogSystem : EventSystem
    {
        internal const KeyCode KEY = KeyCode.L; // free in the game's key map
        private const string NO_ABILITY = "NOT SET"; // what the game writes into the attack of fire, gas and the like
        private const int PATIENCE = 5; // errors before the log gives up for this mission

        internal static bool Open; // for the session

        internal readonly Book Book = new Book();
        internal Panel Panel { get; private set; }
        internal bool Off { get; private set; }

        private bool _started, _shown, _keyIsFree = true;
        private int _errors;
        private GroundCombatUIStateSystem _ui;

        // ---- window ----

        // Everything in which the player looks at the map; not the menus, the inventory, the briefing and the landing.
        private static readonly HashSet<GroundCombatUIState> OnTheMap = new HashSet<GroundCombatUIState>
        {
            GroundCombatUIState.ActiveMission, GroundCombatUIState.BetweenPlayers, GroundCombatUIState.PlayerTurn, GroundCombatUIState.PlayerControl, GroundCombatUIState.PlayerOverwatch,
            GroundCombatUIState.EnemyTurn, GroundCombatUIState.EnemyOverwatch, GroundCombatUIState.EnemyPlayingRevealed, GroundCombatUIState.EnemyPlayingScreenBlocked,
            GroundCombatUIState.AllyTurn, GroundCombatUIState.AllyOverwatch, GroundCombatUIState.AllyPlayingRevealed, GroundCombatUIState.AllyPlayingScreenBlocked,
            GroundCombatUIState.MissionDebrief,
        };

        [Subscriber]
        public void OnFrame(DeltaTimeEvent time)
        {
            if (_fallen.Count > 0) Do("fallen", TellFallen);
            if (Off) return;
            try
            {
                _ui ??= World.GetSystem<GroundCombatUIStateSystem>();
                bool show = Options.Choices.Has(Options.Choices.COMBATLOG) && _ui != null && _ui.TryState(out var state) && OnTheMap.Contains(state);
                if (show && Panel == null)
                {
                    Panel = new Panel(World, _ui.GetCanvas(), Toggle, LookAt);
                    _keyIsFree = IsFree(KEY);
                    if (!_keyIsFree) Overhaul.Log.Error($"[xo] combatlog: {KEY} is one of the player's own keys, the log opens with its button only");
                }
                if (show && !_shown) _keyIsFree = IsFree(KEY); // the key settings can have changed in a menu
                _shown = show;
                Panel?.Show(show, Open, _keyIsFree ? KEY.ToString() : null, Book);
            }
            catch (Exception e) { GiveUp("panel", e); }
        }

        internal void Toggle() => Open = !Open;

        private static bool IsFree(KeyCode key) =>
            !GlobalGameMain.Instance.SettingsManager.Get<InputSettings>().GetActionMappings().Values
                .Any(m => new[] { m.KeyBinding1, m.KeyBinding2 }.Any(b => b.IsSet && b.Value.Matches(key, Modifiers.None, false)));

        // The game does not send this while a text field has the keyboard or the input is locked.
        [Subscriber]
        public void OnKey(KeyboardCodeStateReport report)
        {
            if (Off || !_shown || !_keyIsFree || report.KeyCode != KEY || report.KeyState != KeyState.Down || report.Modifiers != Modifiers.None) return;
            Toggle();
        }

        // Before the camera, which would zoom.
        [Subscriber(Priority = int.MaxValue)]
        public void OnWheel(MouseScrollReport report)
        {
            if (Off || !_shown || !Open || Panel == null) return;
            try { if (Panel.IsOver(report.ScreenPosition)) report.Consumed = true; }
            catch (Exception e) { GiveUp("wheel", e); }
        }

        // Only while the player has control: in the aliens' turn the game leads the camera.
        internal bool LookAt(Line line)
        {
            try
            {
                if (!(line.Place is Address place) || !place.isValid || !_ui.TryState(out var state) || state != GroundCombatUIState.PlayerControl) return false;
                GroundCombatCameraCutoffSystem.MoveCameraToCenterOn(World, place);
                return true;
            }
            catch (Exception e) { Fault("look", e); return false; }
        }

        public override void OnDispose()
        {
            try { Panel?.Destroy(); }
            catch (Exception e) { Overhaul.ErrorOnce("combatlog.dispose", e); }
            Panel = null;
            base.OnDispose();
        }

        private void Fault(string site, Exception e)
        {
            Overhaul.ErrorOnce("combatlog." + site, e);
            if (++_errors >= PATIENCE) GiveUp(site, e);
        }

        private void GiveUp(string site, Exception e)
        {
            Off = true;
            Overhaul.ErrorOnce("combatlog." + site, e);
            Overhaul.Log.Error("[xo] combatlog: switched off for this mission");
            try { Panel?.Destroy(); } catch (Exception x) { Overhaul.ErrorOnce("combatlog.destroy", x); }
            Panel = null;
        }

        private void Do(string site, Action what)
        {
            if (Off) return;
            try { what(); }
            catch (Exception e) { Fault(site, e); }
        }

        // ---- who the player knows ----

        private static float Now => Time.time;
        private Entity Player => World.FindTagged<LastLocalPlayerTag>();

        private bool IsHostile(Entity e) => Player is Entity player && e.IsHostileTo(player);

        // Exactly those whose model the game shows. In the player's own turn that includes an alien seen earlier in it, as on the screen.
        private static bool IsInView(Entity e) => e.SightingState() is SightingStateComponent s ? s.IsVisible() : SightSystem.IsCombatantVisibleForAnyLocalPlayer(e, currentOnly: true);

        private Who Of(Entity e)
        {
            if (e == null || !e.IsMemberOfCombatants()) return Who.Nobody;
            bool ours = e.IsControlledByLocalPlayer();
            string name = e.Name()?.value;
            return new Who(e.ID, name, ours ? Side.Ours : IsHostile(e) ? Side.Theirs : Side.Neutral, !string.IsNullOrEmpty(name) && (ours || IsInView(e)));
        }

        // For numbers and hits: as EntityMessageTickerSystem decides whether to show one.
        private Who Counted(Entity e)
        {
            var who = Of(e);
            if (!who.Known || who.Side == Side.Ours) return who;
            var at = e.Address();
            who.Known = !(who.Side == Side.Theirs && !Numbers) && (at == null || SightSystem.IsAddressVisibleForAnyLocalPlayer(World, at.value));
            return who;
        }

        private bool Numbers => World.GetSystem<EntityMessageTickerSystem>().ShowEnemyDamageTicker;

        private static object PlaceOf(Who who, Entity e) => who.Known && e.Address() is AddressComponent at && at.value.isValid ? (object)at.value : null;

        // ---- attacks ----

        private void Begin(BaseConflict c, Kind kind, int shots, int pellets, Address blast = default)
        {
            var attacker = Of(c.Attacker);
            var target = Of(c.Target);
            if (target.Side == Side.Theirs && !Numbers) shots = 0;
            object place = !attacker.Known ? null : PlaceOf(target, c.Target) ?? PlaceOf(attacker, c.Attacker);
            if (kind == Kind.Explosion && blast.isValid && SightSystem.IsAddressVisibleForAnyLocalPlayer(World, blast)) place = blast;
            bool reaction = c.ReactionFire || attacker.Id != 0 && c.Attacker.IsTaggedAsExecutingOverwatch();
            Book.Begin(c, kind, attacker, attacker.Side == Side.Ours ? c.AbilitySource?.Name()?.value : null, shots, pellets, target, reaction, place, Now);
        }

        [Subscriber]
        public void OnSequence(ShotSequenceStartReport r) => Do("shots", () => Begin(r.Conflict, Kind.Shot, r.Sequence.Count, r.Sequence.Count == 0 ? 1 : r.Sequence.Max(s => s.projectiles.Count)));

        [Subscriber]
        public void OnSequenceOver(ShotSequenceFinishedReport r) => Do("shots over", () => Book.End(r.Conflict, Now));

        [Subscriber]
        public void OnFired(ProjectileShotEvent r) => Do("fired", () =>
        {
            var c = r.Projectile.Conflict;
            if (c is ThrowingConflict && !Book.IsOpen(c, Now)) Begin(c, Kind.Throw, 1, 1); // a throw has no sequence
            Book.Fired(c, Now);
        });

        [Subscriber]
        public void OnImpact(ProjectileImpactReport r) => Do("impact", () =>
        {
            // A grenade that lands at somebody's feet has not hit him yet.
            Book.Arrived(r.Conflict, r.Conflict is ThrowingConflict ? Who.Nobody : Counted(r.Target), Now);
            if (r.Conflict is ThrowingConflict) Book.End(r.Conflict, Now);
        });

        [Subscriber]
        public void OnMiss(ProjectileMissEvent r) => Do("miss", () =>
        {
            Book.Missed(r.Projectile.Conflict, Now);
            if (r.Projectile.Conflict is ThrowingConflict) Book.End(r.Projectile.Conflict, Now);
        });

        [Subscriber]
        public void OnMelee(MeleeStartedEvent r) => Do("melee", () => Begin(r.Conflict, Kind.Melee, 1, 1));

        [Subscriber]
        public void OnMeleeHit(MeleeImpactReport r) => Do("melee hit", () => { Book.Arrived(r.Conflict, Counted(r.Target), Now); Book.End(r.Conflict, Now); });

        [Subscriber]
        public void OnMeleeMiss(MeleeMissEvent r) => Do("melee miss", () => { Book.Missed(r.Conflict, Now); Book.End(r.Conflict, Now); });

        [Subscriber]
        public void OnBlast(ShockwaveStartReport r) => Do("blast", () =>
        {
            if (r.Conflict == null) return;
            if (Book.IsOpen(r.Conflict, Now)) Book.Blast(r.Conflict, Now);
            else Begin(r.Conflict, Kind.Explosion, 0, 0, r.Cause?.ImpactAddress ?? default);
        });

        [Subscriber]
        public void OnBlastOver(ShockwaveFinishReport r) => Do("blast over", () => Book.End(r.Conflict, Now));

        // ---- what it did ----

        // The attack a number or a death belongs to; null = nobody's (bleeding, fire, gas).
        private static object CauseOf(StatChangeReport r) => r != null && r.Conflict.IsSet && r.Conflict.Value is BaseConflict c && c.AbilityKey != NO_ABILITY ? c : null;

        [Subscriber]
        public void OnNumber(StatChangeReport r) => Do("number", () =>
        {
            if (!r.Display || r.Target == null || !r.Target.IsMemberOfCombatants()) return;
            var who = Counted(r.Target);
            object cause = CauseOf(r);
            if (r.Stat == StatChangeReport.StatType.Suppression) { Book.Pressed(cause, who, Now); return; }
            float damage = 0, stun = 0;
            if (r.Stat == StatChangeReport.StatType.HitPoint && (r.Amount < 0 || r.Amount == 0 && r.ForceDisplay)) damage = -r.Amount;
            else if (r.Stat == StatChangeReport.StatType.Stun && r.Amount > 0 && r.Target.IsCombatantConscious()) stun = r.Amount;
            else return;
            // An attack that announces itself in no other way (a mind attack, a stomp).
            if (cause is BaseConflict c && who.Known && !Book.IsOpen(cause, Now) && c.Attacker != null && c.Attacker.IsMemberOfCombatants()) Begin(c, Kind.Other, 0, 0);
            Book.Damage(cause, who, damage, stun, PlaceOf(who, r.Target), Now);
        });

        // A real shot kills before its own number is told (the number waits in the queue, the death does not), so the history still ends with
        // the shot before. One frame later the killing one is in it. What the player saw is asked at once: the body can leave the picture.
        private readonly List<(int Frame, Entity Unit, bool Dead, Who Who, object Place)> _fallen = new List<(int, Entity, bool, Who, object)>();

        [Subscriber]
        public void OnLife(CombatantLifecycleEvent r) => Do("life", () =>
        {
            if (!_started || r.Status == LifeStatusComponent.Status.Conscious) return; // bodies that lie on the map from the start
            var who = Of(r.Target);
            _fallen.Add((Time.frameCount, r.Target, r.Status == LifeStatusComponent.Status.Dead, who, PlaceOf(who, r.Target)));
        });

        private void TellFallen()
        {
            while (_fallen.Count > 0 && _fallen[0].Frame < Time.frameCount)
            {
                var (_, unit, dead, who, place) = _fallen[0];
                _fallen.RemoveAt(0);
                object cause = CauseOf(unit.DamageHistory()?.value?.LastOrDefault(d => d.Stat == StatChangeReport.StatType.HitPoint || !dead && d.Stat == StatChangeReport.StatType.Stun));
                if (dead) Book.Killed(cause, who, place, Now);
                else Book.Stunned(cause, who, place, Now);
            }
        }

        [Subscriber]
        public void OnSuppressed(SuppressedReport r) => Do("suppressed", () => { var who = Of(r.Actor); Book.Suppressed(who, PlaceOf(who, r.Actor), Now); });

        [Subscriber]
        public void OnBleeding(BleedingWoundsDamageReport r) => Do("bleeding", () => { var who = Counted(r.Actor); Book.Bled(who, Math.Abs(r.Damage), PlaceOf(who, r.Actor), Now); });

        [Subscriber]
        public void OnMind(MindControlReport r) => Do("mind", () =>
        {
            var target = Of(r.Target);
            if (!target.Known) return;
            var attacker = Of(r.Attacker);
            string by = attacker.Known ? attacker.Name : "Unknown";
            string text = r.Message == MindControlReport.MessageType.CriticalSuccess || r.Message == MindControlReport.MessageType.Success ? $"{by}: takes control of {target.Name}"
                : r.Message == MindControlReport.MessageType.Fail ? $"{by}: fails to take control of {target.Name}" : $"{target.Name} is free of mind control";
            Book.Note(text, attacker.Known ? attacker.Side : Side.Neutral, PlaceOf(target, r.Target));
        });

        // Panic, flight and rage have no report of their own, only the message on the screen, and the game shows that only if the player sees it.
        [Subscriber]
        public void OnMessage(ShowToastCommand r) => Do("message", () =>
        {
            foreach (var (text, what) in new[] { ((string)GroundCombatTranslation.MESSAGE_UNIT_PANICKED, "panics"), (GroundCombatTranslation.MESSAGE_UNIT_FLEEING, "flees"), (GroundCombatTranslation.MESSAGE_UNIT_BERSERKED, "goes berserk") })
            {
                int at = text.IndexOf("{0}", StringComparison.Ordinal);
                if (at < 0 || r.Message == null) continue;
                string before = text.Substring(0, at), after = text.Substring(at + 3);
                if (r.Message.Length <= before.Length + after.Length || !r.Message.StartsWith(before, StringComparison.Ordinal) || !r.Message.EndsWith(after, StringComparison.Ordinal)) continue;
                string name = r.Message.Substring(before.Length, r.Message.Length - before.Length - after.Length);
                var unit = World.FindGroup<CombatantsGroup>().FirstOrDefault(e => e.Name()?.value == name && Of(e).Known);
                var who = Of(unit);
                Book.Note($"{name} {what}", who.Known ? who.Side : Side.Neutral, who.Known ? PlaceOf(who, unit) : null);
                return;
            }
        });

        // ---- turns ----

        [Subscriber]
        public void OnTurn(PhaseStepReport<GCPhases.TurnBegin, Steps.Begin> r) => Do("turn", () =>
        {
            _started = true;
            var turn = r.GetParameter0<GCTurnParameters>();
            bool ours = turn.TurnOwner.IsMemberOfLocalPlayers(), aliens = turn.TurnOwner.Name()?.value == XenonautsConstants.Players.ALIEN.value;
            Book.Turn($"Turn {turn.Round.Value:0}: {(ours ? "Xenonauts" : aliens ? "aliens" : "others")}", ours || aliens);
        });

        [Subscriber]
        public void OnLoaded(PostLoadGameReport r) => Do("loaded", () =>
        {
            _started = true;
            Book.Note("Game loaded. The log starts here.");
        });
    }
}
