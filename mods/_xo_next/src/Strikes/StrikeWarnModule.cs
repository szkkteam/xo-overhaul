using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Core.Utils;
using Artitas.Events;
using Artitas.Systems;
using Artitas.Utils;
using Common;
using Common.Boards;
using Common.Boards.System;
using Artitas.Components;
using Common.Components;
using Common.Content;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.ObjectLabels.Components;
using Common.RPG;
using Common.Systems;
using Common.Util;
using Common.UI.DataStructures;
using HarmonyLib;
using TMPro;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Systems;
using Xenonauts.GroundCombat;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Boards.Natures;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.UI;
using Xenonauts.GroundCombat.Utils;
using Object = UnityEngine.Object;

namespace XoOverhaul.Strikes
{
    // Always on, because the data lays marks and shells, but no danger zone:
    //   when a mark goes off, this lays the zone over every tile in reach, walls or not (their damage adds up, a later shell can break one);
    //   a line of text and a sound with every marker, a number of rounds over the marks;
    //   the number of strikes per mission.
    // No warning, no strike: a shell goes off only with our note that its tiles are marked. Without the note it is taken away, and if
    // that fails too, or this module does not start, the gate stops its blast.
    internal sealed class StrikeWarnModule : IModule, IAssets
    {
        private Harmony _gate;
        private bool _started;

        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            HarmonyMethod Hook(Type type, string name) => new HarmonyMethod(type, name);
            // First, and under its own name: it stays when something below fails and the module is taken out.
            _gate = new Harmony(harmony.Id + ".gate");
            _gate.Patch(Tools.Method(typeof(DamageEnvironmentEffect), "Apply"), prefix: Hook(typeof(ZoneHooks), nameof(ZoneHooks.MayFire)));
            Strike.Load(modPath);
            harmony.Patch(ZoneHooks.Spawn, postfix: Hook(typeof(ZoneHooks), nameof(ZoneHooks.Spawned)));
            harmony.Patch(Tools.Method(typeof(DeleteEnvironmentEffect), "Apply"), prefix: Hook(typeof(ZoneHooks), nameof(ZoneHooks.GoesOff)));
            harmony.Patch(Tools.Method(typeof(ThrowingConflict), "CanCast"), postfix: Hook(typeof(LimitHooks), nameof(LimitHooks.CanCast)));
            harmony.Patch(Tools.Method(typeof(ThrowingAbility), "CalculateAndQueueThrow"), prefix: Hook(typeof(LimitHooks), nameof(LimitHooks.Thrown)));
            harmony.Patch(Tools.Method(typeof(GCUsablesItemFragment), "EnableExtraOperations"), postfix: Hook(typeof(LimitHooks), nameof(LimitHooks.Dress)));
            harmony.Patch(Tools.Method(typeof(GCUsablesItemFragment), "UpdateOperationsStates"), postfix: Hook(typeof(LimitHooks), nameof(LimitHooks.Dress)));
            harmony.Patch(Tools.Method(typeof(GCOperationButtonController), "DoLeftButtonAction"), prefix: Hook(typeof(LimitHooks), nameof(LimitHooks.Click)));
            harmony.Patch(Tools.Method(typeof(GCOperationButtonController), "OnButtonPointerEnter"), postfix: Hook(typeof(LimitHooks), nameof(LimitHooks.Enter)));
            harmony.Patch(Tools.Method(typeof(GCOperationButtonController), "OnButtonPointerExit"), postfix: Hook(typeof(LimitHooks), nameof(LimitHooks.Exit)));
            _started = true;
            return $"10/10 hooks, {Strike.All.Count} strikes";
        }

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world)
        {
            if (section == IContentPackLifecycle.Section.GroundCombat) world.RegisterSystem<StrikeSystem>();
        }

        // Nothing in the data names these, so the game would not load them for a mission.
        public IEnumerable<Descriptor> Assets(IContentPackLifecycle.Section section) => section != IContentPackLifecycle.Section.GroundCombat ? Enumerable.Empty<Descriptor>()
            : Strike.All.Select(s => ZoneHooks.File("xo_zone_" + s.Key)).Append(ZoneHooks.File("xo_shell_strafe")).Where(a => a.Exists()).Select(a => a.Descriptor).ToList();

        // Also called when Start failed: then the gate stays.
        public void Stop()
        {
            if (_started) _gate?.UnpatchAll(_gate.Id);
            _started = false;
        }
    }

    internal static class ZoneHooks
    {
        internal const string WARNED = "xo.warned", LANDED = "xo.landed", DI = "xo.strafe.di", DJ = "xo.strafe.dj"; // notes on shells and marks, saved with them
        private const string FOLDER = "blueprints/common/common/simple/effect/environmental/strike/";

        internal static readonly System.Reflection.MethodInfo Spawn = AccessTools.DeclaredMethod(typeof(ExplosionDamage), "SpawnExplosionEffects",
            new[] { typeof(World), typeof(Address), typeof(IEnumerable<Address>), typeof(Board), typeof(List<SpawnData>), typeof(Address), typeof(Optional<DamageTypeComponent>) })
            ?? throw new MissingMethodException("ExplosionDamage.SpawnExplosionEffects");

        // Set by airsupport: the tiles of a strafing run, from the thrower's tile and the marker's.
        internal static Func<Board, Address, Address, List<Address>> LineOf;

        // The black border round the map is three rows of real tiles, and the ground's Walkable stays on them: only this tells them apart.
        // It lies on one floor, so the whole column is asked.
        internal static bool OnMap(Board board, Address a)
        {
            if (!a.isValid) return false;
            for (int floor = 0; floor < board.BoardParam.floors; floor++)
                if (board.IsAnySet(new Address(floor, a.i, a.j, board.BoardParam), Playable.False)) return false;
            return true;
        }

        internal static AssetReference<Template> File(string name) => AssetReference.Asset<Template>(FOLDER + name, GameScreens.GroundCombat);

        internal static int Note(Entity e, string key) => e.HasHistory() ? e.History().Get(key, 0) : 0;

        internal static void Write(Entity e, string key, float value)
        {
            var history = e.HasHistory() ? e.History() : new HistoryComponent();
            history.Set(key, value);
            if (!e.HasHistory()) e.Add(history);
        }

        // Asked by name alone, so that it holds without our table.
        internal static bool IsShell(string file) => file != null && file.StartsWith("xo_shell_", StringComparison.OrdinalIgnoreCase) && !Strike.Same(file, "xo_shell_none");

        public static bool MayFire(Entity effect)
        {
            bool shell = false;
            try
            {
                string file = Strike.FileOf(effect);
                shell = IsShell(file);
                if (!shell || Note(effect, WARNED) > 0) return true;
                Overhaul.Log.Error($"[xo] strikewarn: {file} was never announced, its blast is stopped");
                return false;
            }
            catch (Exception e) { Overhaul.ErrorOnce("strikewarn.MayFire", e); return !shell; }
        }

        // A blast has left something: a marker or a beacon has landed.
        public static void Spawned(World world, Address explosionCenter, List<SpawnData> spawnData, Address sourceAddr)
        {
            try
            {
                if (spawnData == null) return;
                foreach (string file in spawnData.Select(Strike.FileOf).ToList())
                {
                    var strike = Strike.OfMark(file) ?? (Strike.OfShell(file) is Strike s && !s.Ours ? s : null);
                    if (strike == null) continue;
                    StrikeSystem.Queue(world, system => system.Landed(strike, sourceAddr, explosionCenter));
                    return;
                }
            }
            catch (Exception e) { Overhaul.ErrorOnce("strikewarn.Spawned", e); }
        }

        // The last thing a mark does, in the same step as its shells: only what is laid now counts its rounds together with them.
        public static void GoesOff(Entity effect)
        {
            Strike strike = null;
            try
            {
                strike = Strike.OfMark(Strike.FileOf(effect));
                if (strike != null) effect.World.GetSystem<StrikeSystem>().GoesOff(strike, effect);
            }
            catch (Exception e) { Overhaul.ErrorOnce("strikewarn.GoesOff", e); }
            finally { if (strike != null) StrikeSystem.Queue(effect.World, system => system.Check()); } // also after a fault: it takes the shells away
        }
    }

    internal static class LimitHooks
    {
        private static readonly AccessTools.FieldRef<GCUsablesItemFragment, UILayoutController<GCOperationButtonController, GCOperation>> Buttons =
            AccessTools.FieldRefAccess<GCUsablesItemFragment, UILayoutController<GCOperationButtonController, GCOperation>>("_operations");

        // Also asked by the AI, which then uses another weapon. A soldier of ours under alien control is not on our account.
        public static void CanCast(Entity weapon, object conflictParameter, ref bool __result)
        {
            if (!__result || weapon == null) return;
            try
            {
                var strike = Strike.OfItem(weapon);
                if (strike == null) return;
                if (strike.Called && Sky.Closed(weapon.World) != null) __result = false;
                else if (Battery.Limited(strike) && Tools.IsOurs((conflictParameter as ThrowingConflict)?.Attacker) && Battery.Left(weapon.World, strike) == 0) __result = false;
            }
            catch (Exception e) { Overhaul.ErrorOnce("strikewarn.CanCast", e); }
        }

        // From here on the throw is certain; the time units are paid in this method.
        public static void Thrown(AbilityState state)
        {
            try
            {
                var strike = Strike.OfItem(state.Source);
                if (Battery.Limited(strike) && Tools.IsOurs(state.GetConflict()?.Attacker)) Battery.Use(state.Source.World, strike);
            }
            catch (Exception e) { Overhaul.ErrorOnce("strikewarn.Thrown", e); }
        }

        private static Strike Of(GCOperation operation) =>
            operation?.Parameters is ConflictTargetSelectionCommand c && Strike.OfItem(c.Conflict.AbilitySource) is Strike s && Tools.IsOurs(c.Conflict.Attacker)
                && (Battery.Limited(s) || s.Called && Sky.Closed(c.Conflict.AbilitySource.World) != null) ? s : null;

        public static void Dress(GCUsablesItemFragment __instance)
        {
            try
            {
                foreach (var button in Buttons(__instance))
                {
                    var strike = Of(button.Target);
                    if (strike == null) continue;
                    if (Battery.Limited(strike)) button.Times.text = $"{Battery.Left(__instance.World, strike)}/{strike.PerMission}";
                    if (Battery.Refusal(__instance.World, strike) != null) button.Target.CurrentState |= GCOperation.State.Disabled;
                }
            }
            catch (Exception e) { Overhaul.ErrorOnce("strikewarn.Dress", e); }
        }

        public static bool Click(GCOperationButtonController __instance)
        {
            try
            {
                var strike = Of(__instance.Target);
                string refusal = strike == null ? null : Battery.Refusal(__instance.World, strike);
                if (refusal == null) return true;
                Tools.Toast(__instance.World, refusal);
                return false;
            }
            catch (Exception e) { Overhaul.ErrorOnce("strikewarn.Click", e); return true; }
        }

        public static void Enter(GCOperationButtonController __instance)
        {
            try
            {
                var strike = Of(__instance.Target);
                if (strike != null) __instance.World.QueueEvent(new GCPlayerElementUITooltipCommand(show: true, Battery.Refusal(__instance.World, strike) ?? Battery.Tip(strike, Battery.Left(__instance.World, strike), __instance.Target.Times)));
            }
            catch (Exception e) { Overhaul.ErrorOnce("strikewarn.Enter", e); }
        }

        public static void Exit(GCOperationButtonController __instance)
        {
            try { if (Of(__instance.Target) != null) __instance.World.QueueEvent(new GCPlayerElementUITooltipCommand(show: false, "")); }
            catch (Exception e) { Overhaul.ErrorOnce("strikewarn.Exit", e); }
        }
    }

    // Keeps nothing: every number is read from the marks on the map, so it is right after loading too.
    public class StrikeSystem : EventSystem
    {
        private const string LABEL = "XO_STRIKE_ROUNDS";
        private Family _effects;
        private float _wait;
        private readonly List<Strike> _wentOff = new List<Strike>(); // marks since the last Check, a moment later

        public override void OnInitialize()
        {
            base.OnInitialize();
            _effects = World.RegisterFamily(Matcher.All<EnvironmentEffectComponent, AddressComponent, TemplateReferenceComponent>());
        }

        private Board Board => World.GetSystem<BoardSystem>().Board;

        internal List<Entity> Find(Func<string, bool> name) => _effects.Where(e => e.IsAlive() && name(Strike.FileOf(e))).ToList();

        // Where it lies. Its address is the middle of the blast that threw it, only the footprint tells the tile.
        private static Address TileOf(Entity effect)
        {
            Address middle = effect.Address().value;
            return !effect.HasFootprint() ? middle : effect.Footprint().value.Where(a => a.addressType == AddressType.Centre).Cast<Address?>()
                .OrderBy(a => a.Value.EuclidTileSqrDistanceTo(middle)).FirstOrDefault() ?? middle;
        }

        // Every tile of the playable map with a floor within the radius, on all floors the blast can reach. No wall is asked, and tiles under solid cover count too:
        // it can be shot away before the impact.
        private static List<Address> Disc(Board board, Address center, float radius)
        {
            var tiles = new List<Address>();
            int r = Mathf.FloorToInt(radius), floors = Mathf.CeilToInt(radius) - 1;
            for (int floor = Math.Max(0, center.floor - floors); floor <= Math.Min(board.BoardParam.floors - 1, center.floor + floors); floor++)
                for (int di = -r; di <= r; di++)
                    for (int dj = -r; dj <= r; dj++)
                    {
                        if (di * di + dj * dj > radius * radius) continue;
                        var a = new Address(floor, center.i + 2 * di, center.j + 2 * dj, board.BoardParam);
                        if (a.isValid && board.IsAnySet(a, Pathing.Walkable) && ZoneHooks.OnMap(board, a)) tiles.Add(a);
                    }
            return tiles;
        }

        // One entity per floor, as the game makes them, but not with its spawner: that one leaves out the tiles under solid cover.
        private void LayZone(Strike strike, Address center, List<Address> tiles)
        {
            using (AssetReference.ContentManager.SetLoadingRule(LoadingRule.Immediate))
                foreach (var floor in tiles.GroupBy(t => t.floor))
                {
                    var middle = new Address(floor.Key, center.i, center.j, center.boardParam);
                    var profile = new FootprintProfileComponent();
                    profile.value.UnionWith(floor.Select(t => t - middle));
                    ((IReference<Template>)ZoneHooks.File("xo_zone_" + strike.Key)).Wrap(new Transformation { position = middle.position }, profile).Create(World);
                }
        }

        // The game's own way to leave something behind after a blast.
        private void LayShell(Strike strike, Address tile)
        {
            var what = new List<SpawnData> { new SpawnData { Template = ZoneHooks.File("xo_shell_" + strike.Key), Chance = 100, SpawnStyles = new List<SpawnStyle> { SpawnStyle.SpawnAsGas } } };
            using (AssetReference.ContentManager.SetLoadingRule(LoadingRule.Immediate))
                ExplosionDamage.SpawnExplosionEffects(World, tile, new List<Address> { tile }, Board, what, tile, Optional<DamageTypeComponent>.None);
        }

        // The mark may lie one tile beside the target, if that is taken. Everything after it starts from where it lies.
        internal void Landed(Strike strike, Address from, Address at)
        {
            try
            {
                // Below ground it cannot be thrown at all. Should it lie there all the same: away with it, and the aliens' one in silence.
                if (strike.Called && Sky.Closed(World) is string closed)
                {
                    foreach (Entity effect in Find(f => Strike.OfMark(f) == strike || Strike.OfShell(f) == strike)) effect.Delete();
                    if (strike.Ours) Tools.Toast(World, closed);
                }
                else if (!strike.Ours) // the beacon has no mark: its shell lies there at once
                {
                    foreach (Entity shell in Find(f => Strike.OfShell(f) == strike).Where(e => ZoneHooks.Note(e, ZoneHooks.WARNED) == 0 && ZoneHooks.OnMap(Board, TileOf(e))))
                        LayZone(strike, TileOf(shell), Disc(Board, TileOf(shell), Math.Max(strike.Zone, strike.Blast)));
                }
                else if (Find(f => Strike.OfMark(f) == strike).Where(e => ZoneHooks.Note(e, ZoneHooks.LANDED) == 0).OrderBy(e => TileOf(e).EuclidTileSqrDistanceTo(at)).FirstOrDefault() is Entity mark)
                {
                    if (!ZoneHooks.OnMap(Board, TileOf(mark))) { mark.Delete(); Cancel(strike, "that is outside the combat area"); return; }
                    ZoneHooks.Write(mark, ZoneHooks.LANDED, 1);
                    if (strike.Line)
                    {
                        Address tile = TileOf(mark);
                        ZoneHooks.Write(mark, ZoneHooks.DI, (tile.i - from.i) / 2);
                        ZoneHooks.Write(mark, ZoneHooks.DJ, (tile.j - from.j) / 2);
                    }
                    Announce(strike, Rounds(mark, strike));
                }
                else Cancel(strike, "no open ground here");
            }
            catch (Exception e) { Overhaul.ErrorOnce("strikewarn.Landed", e); }
            finally { if (!strike.Ours) Queue(World, system => system.Check()); }
        }

        private void Cancel(Strike strike, string why)
        {
            Battery.GiveBack(World, strike);
            Tools.Toast(World, $"{Battery.Short(strike)}: {why}, nothing will come down." + (!Battery.Limited(strike) ? ""
                : strike.Id == Strike.GUNS || strike.Id == Strike.BOMBS ? " The marker is spent, the pilot turns for home." : " The marker is spent, but the strike is not counted."));
        }

        internal void GoesOff(Strike strike, Entity mark)
        {
            _wentOff.Add(strike);
            Address tile = TileOf(mark);
            var from = new Address(tile.floor, tile.i - 2 * ZoneHooks.Note(mark, ZoneHooks.DI), tile.j - 2 * ZoneHooks.Note(mark, ZoneHooks.DJ), tile.boardParam);
            void Now()
            {
                try
                {
                    if (strike.Called && Sky.Closed(World) != null) return; // a mark from an older save: without a zone Check takes the shells away
                    var tiles = !strike.Line ? Disc(Board, tile, strike.Zone) : ZoneHooks.LineOf?.Invoke(Board, from, tile) ?? new List<Address>();
                    LayZone(strike, tile, tiles);
                    if (strike.Line) foreach (Address one in tiles) LayShell(strike, one); // one entity, so one blast, for each
                }
                catch (Exception e) { Overhaul.ErrorOnce("strikewarn.Lay", e); }
            }
            if (World.IsMutationDelayed()) World.ExecuteTaskAfterDelayedMutations(Now); // as the game does with the blast itself
            else Now();
        }

        // The game closes when a queued task throws.
        internal static void Queue(World world, Action<StrikeSystem> task)
        {
            try
            {
                world.QueueTask(() =>
                {
                    try { task(world.GetSystem<StrikeSystem>()); }
                    catch (Exception e) { Overhaul.ErrorOnce("strikewarn.Task", e); } // shells without the note stay behind the gate
                });
            }
            catch (Exception e) { Overhaul.ErrorOnce("strikewarn.Queue", e); }
        }

        // Every new shell: are all tiles it can hit in a zone of its strike that lasts as long as it does? Then it may go off. If not, it is taken away.
        internal void Check()
        {
            var wentOff = _wentOff.ToList();
            _wentOff.Clear(); // first of all: after a fault below nothing may be given back later
            var shells = Find(ZoneHooks.IsShell).Where(e => ZoneHooks.Note(e, ZoneHooks.WARNED) == 0).ToList();
            // The game's spawner scatters them over the black border too. That is no fault, they are just not there.
            foreach (Entity outside in shells.Where(e => !ZoneHooks.OnMap(Board, TileOf(e))).ToList()) { shells.Remove(outside); outside.Delete(); }
            var good = new HashSet<Strike>();
            int bad = 0;
            foreach (Entity shell in shells)
            {
                bool marked = false;
                Strike strike = null;
                try
                {
                    strike = Strike.OfShell(Strike.FileOf(shell));
                    var zone = new HashSet<Address>(Find(f => strike != null && Strike.OfZone(f) == strike).Where(z => z.HasFootprint() && Rounds(z, strike) >= Rounds(shell, strike)).SelectMany(z => z.Footprint().value));
                    marked = strike != null && zone.Contains(TileOf(shell)) && Disc(Board, TileOf(shell), strike.Blast).All(zone.Contains);
                    if (marked) ZoneHooks.Write(shell, ZoneHooks.WARNED, 1);
                }
                catch (Exception e) { marked = false; Overhaul.ErrorOnce("strikewarn.Check", e); }
                if (marked) { good.Add(strike); continue; }
                bad++;
                Overhaul.Log.Error($"[xo] strikewarn: {Strike.FileOf(shell)} could hit tiles without a mark, it is taken away");
                shell.Delete();
            }
            if (bad > 0) Overhaul.Log.Error($"[xo] strikewarn: {bad} of {shells.Count} shells taken away");
            foreach (Strike strike in wentOff.Where(s => !good.Contains(s))) Cancel(strike, "no target there");
            foreach (Strike strike in good)
                Announce(strike, Find(f => Strike.OfZone(f) == strike).Select(z => Rounds(z, strike)).DefaultIfEmpty(1).Max());
        }

        internal IEnumerable<(Entity Effect, Strike Strike, int Rounds)> Marks() =>
            from e in Find(f => Strike.OfMark(f) != null || Strike.OfZone(f) != null)
            let strike = Strike.OfMark(Strike.FileOf(e)) ?? Strike.OfZone(Strike.FileOf(e))
            select (e, strike, Rounds(e, strike));

        // Round ends until the impact. A mark goes first, its shells come after it.
        private static int Rounds(Entity effect, Strike strike)
        {
            int left = effect.HasTurns() ? Mathf.RoundToInt(effect.Turns().Value)
                : effect.EnvironmentEffect().value.OfType<EnvironmentEffect>().SelectMany(x => x.Trigger).OfType<CountdownEnvironmentEffectTrigger>().Select(t => t.Countdown).DefaultIfEmpty(0).First();
            return Strike.OfMark(Strike.FileOf(effect)) != null ? left + strike.Delay : left;
        }

        // 1 is only ever said while a round ends, so it means the one that begins now.
        private void Announce(Strike strike, int rounds)
        {
            string when = rounds <= 1 ? "at the end of the coming round" : rounds == 2 ? "at the end of the next round" : $"in {rounds} rounds";
            Tools.Toast(World, strike.Ours ? $"{Battery.Short(strike)}: impact {when}. Keep off the marked tiles."
                : $"The aliens have marked a target! A lance strikes {when}. Leave the violet tiles.");
            Play(strike.Ours ? GroundCombatAudioSystem.GC_LOADING_COMPLETE : GroundCombatAudioSystem.MIND_WAR_ATTACK);
        }

        private static void Play(AssetReference<AudioClip> clip)
        {
            if (!AssetReference.ContentManager.IsLoaded(clip.Descriptor, false)) clip = XenonautsConstants.ERROR_SOUND;
            XenonautsAudioSystem.PlayOneShot(clip, Constants.Audio.Materials.SFX_UI);
        }

        [Subscriber]
        public void Tick(DeltaTimeEvent time)
        {
            _wait -= time.dT;
            if (_wait > 0) return;
            _wait = 0.5f;
            try
            {
                // A zone is one entity per floor: one number is enough, over the largest.
                foreach (var one in Marks().Where(m => m.Effect.HasGameObject()).GroupBy(m => (m.Strike, m.Rounds, m.Effect.Address().value.i, m.Effect.Address().value.j)).ToList())
                {
                    var (effect, _, rounds) = one.OrderByDescending(m => m.Effect.HasFootprint() ? m.Effect.Footprint().value.Count : 0).First();
                    Label(effect, rounds);
                }
            }
            catch (Exception e) { Overhaul.ErrorOnce("strikewarn.Tick", e); }
        }

        // The game's own label for damage numbers, held still over the middle of the marks. It dies with them and is not saved.
        private void Label(Entity effect, int rounds)
        {
            string text = $"<color=orange>{Math.Max(1, rounds)}</color>";
            var old = effect.GetLinkedObjectLabel(LABEL);
            if (old.IsSet)
            {
                var line = old.Value.ObjectLabel()?.GetInstantiatedLabel()?.GetComponentInChildren<TMP_Text>();
                if (line != null && line.text != text) line.text = text;
                return;
            }
            var stack = Object.Instantiate(EntityMessageTickerSystem.DAMAGE_TICKER_STACK.Get());
            var label = Object.Instantiate(EntityMessageTickerSystem.DAMAGE_TICKER_LABEL.Get(), stack.transform, worldPositionStays: false);
            label.SetActive(true);
            var group = label.GetComponent<CanvasGroup>();
            if (group != null) group.alpha = 1;
            var number = label.GetComponentInChildren<TMP_Text>();
            number.text = text;
            number.fontSize *= 2;
            World.CreateEntity().AddExcludeFromSerialization().CreateObjectLabel(LABEL, effect, stack, GroundCombatConstants.DAMAGE_TICKER_STACK_SCREEN_OFFSET,
                GroundCombatConstants.DAMAGE_TICKER_STACK_WORLD_OFFSET, 0f, objectLabelManaged: true, effect.GameObject(), trackVisibility: false);
        }
    }
}
