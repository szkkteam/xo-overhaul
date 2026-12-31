using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using Artitas;
using Artitas.Utils;
using Common;
using Common.Components;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.Mechanics.Factions;
using Common.RPG;
using Common.Util;
using Xenonauts.Strategy.Utils;
using GroundCombat.Systems;
using HarmonyLib;
using Xenonauts;
using Xenonauts.Common;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Stats;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.Strategy;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Data.EntityEffects;
using Xenonauts.Strategy.Data.Missions;
using Xenonauts.Strategy.Systems;
using Xenonauts.Strategy.UI;
using Xenonauts.Strategy.UI.Components;
using XoOverhaul.Soldiers;

namespace XoOverhaul.Medals
{
    // Vanilla's eight medals give every soldier the same +1 to everything. Here each has its own few points and lets the
    // player pick one of two or three abilities, and there are two awards of our own. An award is no medal to the game: a medal type of ours in the save
    // would make it unreadable without this DLL.
    internal sealed class MedalsModule : IModule
    {
        internal static MedalConfig Config; // null = not running

        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            var config = MedalConfig.Load(Path.Combine(modPath, "assembly", "common", "medals.json"));
            var known = XenonautsConstants.Medals.DEFINITIONS.ToDictionary(m => m.GetType().Name, m => m.GetType());
            var unknown = config.Medals.Keys.FirstOrDefault(m => !known.ContainsKey(m));
            if (unknown != null) throw new FormatException($"medals.json: there is no medal {unknown} (there are {string.Join(", ", known.Keys)})");

            // Stats
            foreach (var medal in config.Medals.Keys)
                harmony.Patch(AccessTools.PropertyGetter(known[medal], "Modifiers") ?? throw new MissingMethodException(medal, "Modifiers"), postfix: Hook(nameof(MedalHooks.ModifiersPostfix)));
            harmony.Patch(Method(typeof(MedalSystem), "OnActorEarnedMedals"), prefix: Hook(nameof(MedalHooks.EarnedPrefix)), finalizer: Hook(nameof(MedalHooks.EarnedFinalizer)));
            harmony.Patch(Method(typeof(MedalSystem), "GetMedalModifiers"), postfix: Hook(nameof(MedalHooks.ShownModifiersPostfix)));
            harmony.Patch(Method(typeof(GroundCombatMission), "CeremonyPhase"), prefix: Hook(nameof(MedalHooks.CeremonyPrefix)), postfix: Hook(nameof(MedalHooks.CeremonyPostfix)));
            // Awards
            harmony.Patch(Method(typeof(GroundCombatMission), "ProcessCombatantLevelUps"), postfix: Hook(nameof(MedalHooks.LevelUpsPostfix)));
            harmony.Patch(Method(typeof(DamageSystem), "AdjustHpStunAndBleed"), postfix: Hook(nameof(MedalHooks.TreatedPostfix)));
            harmony.Patch(Method(typeof(MindControlAbility), "StartMindControl"), postfix: Hook(nameof(MedalHooks.ControlledPostfix)));
            // The button, and the portrait tooltip before the mutations, which come at its end.
            harmony.Patch(Method(typeof(SoldierInfoPanelController), "SetStat"), postfix: new HarmonyMethod(typeof(MedalHooks), nameof(MedalHooks.SetStatPostfix)) { priority = Priority.Low });
            harmony.Patch(Method(typeof(MedalController), "Common.Systems.ITooltipCreator.AcquireTooltip"), prefix: Hook(nameof(MedalHooks.MedalTooltipPrefix)));
            // Unbroken
            harmony.Patch(Method(typeof(MoraleSystem.MoraleCheckSystem), "PerformMoraleCheckOnUnit"), prefix: Hook(nameof(MedalHooks.MoraleCheckPrefix)));
            harmony.Patch(Method(typeof(MoraleSystem), "CalculateMoraleDelta"), transpiler: Hook(nameof(MedalHooks.MoraleDeltaTranspiler)));
            harmony.Patch(MedalHooks.InMesmerize("Bravery"), transpiler: Hook(nameof(MedalHooks.MesmerizeTranspiler)));
            harmony.Patch(MedalHooks.InMesmerize("DeltaMorale"), transpiler: Combat(nameof(CombatHooks.MesmerizeLossTranspiler)));
            harmony.Patch(Method(typeof(SuppressionSystem), "JoinLeaveSuppressedState"), prefix: Hook(nameof(MedalHooks.SuppressedPrefix)));
            harmony.Patch(Method(typeof(PsionicConflict), "ComputeChanceToHit"), postfix: Hook(nameof(MedalHooks.MindAttackPostfix)));
            // Aim, defence, damage, suppression, morale, medikits
            harmony.Patch(OnShot("CalculateAttributeBasedAccuracyModifier"), postfix: Combat(nameof(CombatHooks.AccuracyPostfix)));
            harmony.Patch(OnShot("CalculateAttributeBasedDefenceModifier"), postfix: Combat(nameof(CombatHooks.DefencePostfix)));
            harmony.Patch(Method(typeof(SingleTargetDamage), "Apply"), transpiler: Combat(nameof(CombatHooks.DamageTranspiler)));
            harmony.Patch(Method(typeof(BleedingSystem), "ApplyBleedingWounds"), prefix: Combat(nameof(CombatHooks.BleedingPrefix)));
            harmony.Patch(Method(typeof(FirearmConflict), "SuppressionDamageBasedOnFlyby"), postfix: Combat(nameof(CombatHooks.FlybyPostfix)));
            harmony.Patch(Method(typeof(MoraleSystem), "CalculateMoraleDelta"), postfix: Combat(nameof(CombatHooks.MoralePostfix)));
            harmony.Patch(Method(typeof(DamageSystem), "AdjustHpStunAndBleed"), postfix: Combat(nameof(CombatHooks.HealedPostfix)));
            harmony.Patch(Method(typeof(FirearmConflict), "CalculateRecoilModifierForBurst"), postfix: Combat(nameof(CombatHooks.RecoilPostfix)));
            harmony.Patch(Method(typeof(FirearmConflict), "WeaponSuppressionDamage"), postfix: Combat(nameof(CombatHooks.SuppressionPostfix)));
            harmony.Patch(Method(typeof(OverwatchSystem), "GetInitiative"), postfix: Combat(nameof(CombatHooks.InitiativePostfix)));
            // Gallantry Citation
            harmony.Patch(Method(typeof(GallantryCitation), "Apply"), postfix: Hook(nameof(MedalHooks.GallantryPostfix)));
            // Run For Your Life
            harmony.Patch(Method(typeof(PathingSystem), "AddressContext"), postfix: new HarmonyMethod(typeof(Movement), nameof(Movement.AddressContextPostfix)));
            harmony.Patch(Method(typeof(PathingSystem), "PositionContext"), postfix: new HarmonyMethod(typeof(Movement), nameof(Movement.PositionContextPostfix)));
            foreach (var action in Movement.Actions)
                harmony.Patch(AccessTools.PropertyGetter(action, "Cost") ?? throw new MissingMethodException(action.Name, "Cost"), postfix: new HarmonyMethod(typeof(Movement), nameof(Movement.CostPostfix)));
            Config = config;
            return $"{config.Medals.Count} medals, {config.Awards.Count} awards, {config.Abilities.Count} abilities";
        }

        private static HarmonyMethod Hook(string name) => new HarmonyMethod(typeof(MedalHooks), name);

        private static HarmonyMethod Combat(string name) => new HarmonyMethod(typeof(CombatHooks), name);

        // The sum over attacker, target and weapon.
        private static MethodInfo OnShot(string name) =>
            AccessTools.DeclaredMethod(typeof(BaseConflict), name, new[] { typeof(float), typeof(bool) }) ?? throw new MissingMethodException(nameof(BaseConflict), name);

        private static MethodInfo Method(Type type, string name) =>
            AccessTools.DeclaredMethod(type, name) ?? throw new MissingMethodException(type.FullName, name);

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world)
        {
            CombatHooks.Forget();
            if (section == IContentPackLifecycle.Section.GroundCombat) world.RegisterSystem<MedalAbilitySystem>();
            if (section != IContentPackLifecycle.Section.Strategy) return;
            WriteTooltips();
            world.RegisterSystem<AbilityChoiceSystem>();
        }

        // From the numbers in medals.json, into the loaded templates. Every time, because content may be unloaded. With the
        // module off the files are untouched, so vanilla's text belongs to vanilla's effect.
        private static void WriteTooltips()
        {
            foreach (var definition in XenonautsConstants.Medals.DEFINITIONS)
            {
                if (!Config.Medals.TryGetValue(definition.GetType().Name, out var medal)) continue;
                WriteTooltip(definition, medal, null);
            }
        }

        // picked: the ability this soldier has chosen for the medal; null shows all of them.
        internal static void WriteTooltip(IMedalDefinition definition, Honour medal, Ability picked)
        {
            var tooltip = definition.Tooltip.Get();
            string rest = picked == null && !MedalStore.Live ? ". Its abilities are switched off in the settings." : picked == null ? $", and one ability of your choice.\n\n{string.Join("\n\n", medal.Offers)}" : $".\n\n<b>{picked.Name}:</b> {MedalHooks.TextOf(picked)}";
            tooltip.Add(new NameComponent { value = definition.Name });
            tooltip.Add(new DescriptionComponent { value = $"{medal.Earned}\n\n{medal.Gain}{rest}" });
            tooltip.Add(new LocalizableGUIDComponent()); // or the translation of the old text is shown
        }

        public void Stop() => Config = null;
    }

    internal static class MedalHooks
    {
        private static MedalConfig Config => MedalsModule.Config;

        // ---- stats of vanilla's medals ----

        private static bool _awarding;

        // The game applies the modifiers of a medal once, at the moment a soldier gets it.
        public static void EarnedPrefix() => _awarding = true;
        public static void EarnedFinalizer() => _awarding = false;

        public static void ModifiersPostfix(object __instance, ref IEnumerable<IModifier> __result)
        {
            if (_awarding && Config != null && Config.Medals.TryGetValue(__instance.GetType().Name, out var medal)) __result = Modifiers(medal);
        }

        // As MedalSystem.CreateDefaultMedalModifiers: Health is two components, and only Time Units and Health raise the maximum.
        private static List<IModifier> Modifiers(Honour medal)
        {
            var all = new List<IModifier>();
            foreach (var s in medal.Stats)
            {
                float max = s.Key.RaisesMaximum ? s.Value : 0;
                if (s.Key.Component == typeof(UnmodifiedHitPoints)) all.Add(new RangeComponentModifier(typeof(HitPoints), s.Value, 0, max));
                all.Add(new RangeComponentModifier(s.Key.Component, s.Value, 0, max));
            }
            return all;
        }

        // The stat tooltips add up all medals. One from before the mod gave +1 and must keep saying so.
        public static void ShownModifiersPostfix(Entity actor, Type rangeType, ref List<RangeComponentModifier> __result)
        {
            try
            {
                if (Config == null || actor == null || !actor.HasMedals()) return;
                var history = actor.Get<HistoryComponent>();
                __result = actor.Medals().SelectMany(m => history != null && history.ContainsKey(MedalStore.THEMED + m.GetType().Name) && Config.Medals.TryGetValue(m.GetType().Name, out var medal)
                    ? Modifiers(medal) : MedalSystem.CreateDefaultMedalModifiers()).OfType<RangeComponentModifier>().Where(m => m.Target == rangeType).ToList();
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.ShownModifiers", e); }
        }

        private static List<Template> Results(Entity mission) => (mission.MissionResult()?.value as MissionCombatResult)?.CombatantModifications ?? new List<Template>();

        public static void CeremonyPrefix(Entity mission, out Dictionary<Template, List<string>> __state)
        {
            __state = null;
            try { __state = Results(mission).ToDictionary(t => t, t => MedalStore.Medals(t).ToList()); }
            catch (Exception e) { Overhaul.ErrorOnce("medals.CeremonyPrefix", e); }
        }

        // The game writes this History into the soldier together with the medals.
        public static void CeremonyPostfix(Entity mission, Dictionary<Template, List<string>> __state)
        {
            try
            {
                if (Config == null || __state == null) return;
                foreach (var soldier in __state)
                    foreach (var medal in MedalStore.Medals(soldier.Key).Except(soldier.Value).Where(Config.Medals.ContainsKey))
                        soldier.Key.Get<HistoryComponent>()?.Set(MedalStore.THEMED + medal, MedalStore.NOW);
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.CeremonyPostfix", e); }
        }

        // The game asks for half of the squad. The same question with our share.
        public static void GallantryPostfix(Entity campaign, Entity actor, ref bool __result)
        {
            try
            {
                if (__result || Config == null) return;
                float share = Config.Medals[MedalConfig.GALLANTRY].FallenPercent / 100f;
                __result = actor.CombatantMissionHistory().Select(id => campaign.MissionHistory().Get<GCMissionInfo>(id)).Any(m => m.Outcome.IsXenonautVictory() && StoodAmongFallen(m, actor, share));
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Gallantry", e); }
        }

        private static bool StoodAmongFallen(GCMissionInfo mission, Entity actor, float share)
        {
            var squad = mission.CombatantInfo.Where(i => i.Owner.Equals(XenonautsConstants.Players.XENONAUT)).ToList();
            var he = squad.FirstOrDefault(i => i.Guid.Equals(actor.Guid()));
            return he != null && he.LifeStatusAfterRecoveryPhase.HasFlag(LifeStatusComponent.Status.Conscious) && !Fell(he) && squad.Count(Fell) >= squad.Count * share;
        }

        private static bool Fell(GCCombatantMissionInfo soldier) => soldier.LifeStatusBeforeRecoveryPhase.HasFlag(LifeStatusComponent.Status.Dead);

        // ---- our awards ----

        // Mission results and level-ups have just been written into the soldiers.
        public static void LevelUpsPostfix(Entity mission)
        {
            try
            {
                if (Config == null || mission.World.IsMutationDelayed()) return;
                var squad = (mission.MissionCombatants() ?? Enumerable.Empty<Entity>()).ToList();
                foreach (var soldier in squad)
                {
                    try
                    {
                        if (!Mutations.MutationSystem.CanMutate(soldier) || soldier.Get<HistoryComponent>()?.IsMia() == true) continue; // living people of ours
                        foreach (var award in MedalStore.Earned(Config, soldier.Get<HistoryComponent>())) Give(soldier, award);
                    }
                    catch (Exception e) { Overhaul.ErrorOnce("medals.Give", e); }
                }
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.LevelUps", e); }
        }

        private static void Give(Entity soldier, Honour award)
        {
            var history = (HistoryComponent)((ICloneable)soldier.Get<HistoryComponent>()).Clone();
            history.Set(MedalStore.AWARD + award.Id, MedalStore.NOW);
            SoldierStore.AddPoints(soldier, history, award.Stats.Select(s => (MedalStore.GOT + award.Id + ".", s.Key, s.Value)));
            Notify(soldier, $"{soldier.Get<NameComponent>()?.value} has earned the {award.Name} ({award.Gain}).");
        }

        // The kind decides whether the world map shows the line (StrategyConstants.NOTIFICATION_SETTINGS): "recovered" is shown,
        // "promoted" never.
        internal static void Notify(Entity soldier, string text)
        {
            Overhaul.Log.Warn("[xo] medals: " + text);
            try
            {
                Template.CreateNotificationWithAuthor(Common.Util.ColorUtil.ParseHex("#08a300"), text, soldier, TimeSpan.Zero, TimeSpan.FromDays(1), true, NotificationID.XenonautRecovered())
                    .OnNotificationStateMachine().On(NotificationStateMachineComponent.Triggers.Open, Effects.QueueMoveToTrigger(StrategyUIStates.Soldiers)).End().Create(soldier.World);
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Notify", e); }
        }

        public static void TreatedPostfix(Entity target, BaseConflict conflict)
        {
            try
            {
                Entity medic = conflict is MedikitConflict ? conflict.Attacker : null;
                if (Config == null || medic == null || medic.Equals(target) || !MedalAbilitySystem.IsOurs(target) || !MedalAbilitySystem.IsOurs(medic) || !medic.HasHistory()) return;
                medic.History().Set(MedalStore.PATIENT + target.ID, 1); // as the game counts kills
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Treated", e); }
        }

        // Not run: the Psion Master was pinned before he got him.
        public static void ControlledPostfix(Entity target, bool __runOriginal)
        {
            try { if (__runOriginal && Config != null && MedalAbilitySystem.IsOurs(target) && target.HasHistory()) target.History().Set(MedalStore.CONTROLLED, 1); }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Controlled", e); }
        }

        // ---- Unbroken ----

        public static bool MoraleCheckPrefix(Entity target)
        {
            try
            {
                if (!MedalAbilitySystem.Can(target, MedalConfig.UNBROKEN)) return true;
                if (target.HasMorale() && target.Morale().Value < GroundCombatConstants.MORALE_CHECK_THRESHOLD)
                    target.World.HandleEvent(new MessageTickerCommand(target, "<color=\"white\">Unbroken</color>"));
                return false;
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.MoraleCheck", e); return true; }
        }

        // A loss of morale has a fixed part and one that Bravery (with the bonus of the commander) reduces. The bonus of the
        // comrade is added right where the game turns that Bravery into a share. It never gets into the stat itself, which
        // a mission writes back into the soldier.
        public static IEnumerable<CodeInstruction> MoraleDeltaTranspiler(IEnumerable<CodeInstruction> code)
        {
            var all = code.ToList();
            all.InsertRange(OnlyCall(all, typeof(RangeExtensions), nameof(RangeExtensions.NormalizedValue)) + 1,
                new[] { new CodeInstruction(OpCodes.Ldarg_2), new CodeInstruction(OpCodes.Call, AccessTools.DeclaredMethod(typeof(MedalHooks), nameof(SteadyShare))) }); // argument 2 = target
            return all;
        }

        public static float SteadyShare(float share, Entity target)
        {
            try
            {
                if (Config != null && MedalAbilitySystem.HasSteadyComrade(target))
                    return Math.Min(1, share + (float)Config.Abilities[MedalConfig.UNBROKEN]["bravery"] / (StrategyConstants.MAX_STAT_VALUE - StrategyConstants.MIN_STAT_VALUE));
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.SteadyShare", e); }
            return share;
        }

        // The only lambda of Mesmerize that asks the unit for this.
        public static MethodInfo InMesmerize(string what)
        {
            var found = typeof(MesmerizeAbility).GetNestedTypes(AccessTools.all).SelectMany(t => t.GetMethods(AccessTools.allDeclared))
                .Where(m => m.GetMethodBody() != null && PatchProcessor.ReadMethodBody(m).Any(i => i.Value is MethodInfo called && called.DeclaringType == typeof(Entity) && called.Name == what)).ToList();
            return found.Count == 1 ? found[0] : throw new MissingMethodException($"MesmerizeAbility: {found.Count} methods call {what} instead of 1");
        }

        // It rolls 0 to 99 against (Bravery - 25) x 2.
        public static IEnumerable<CodeInstruction> MesmerizeTranspiler(IEnumerable<CodeInstruction> code)
        {
            var all = code.ToList();
            var call = all[OnlyCall(all, typeof(Entity), "Bravery")];
            call.opcode = OpCodes.Call;
            call.operand = AccessTools.DeclaredMethod(typeof(MedalHooks), nameof(BraveryInMind));
            return all;
        }

        // One point of Bravery is worth two of the roll. A copy: the stat itself stays.
        public static Bravery BraveryInMind(Entity target)
        {
            var bravery = target.Bravery();
            try
            {
                if (Config == null) return bravery;
                var unbroken = Config.Abilities[MedalConfig.UNBROKEN];
                float more = (MedalAbilitySystem.Can(target, MedalConfig.UNBROKEN) ? unbroken["resistance"] / 2f : 0) + (MedalAbilitySystem.HasSteadyComrade(target) ? unbroken["bravery"] : 0);
                return more == 0 ? bravery : new Bravery(bravery.Minimum, bravery.Value + more, bravery.Maximum + more);
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Mesmerize", e); return bravery; }
        }

        // Where that method is called. Anything but one place means the game has changed: the module stays off.
        internal static int OnlyCall(List<CodeInstruction> all, Type type, string method)
        {
            var at = Enumerable.Range(0, all.Count).Where(i => all[i].operand is MethodInfo m && m.DeclaringType == type && m.Name == method).ToList();
            return at.Count == 1 ? at[0] : throw new MissingMethodException($"{type.Name}.{method} is called {at.Count} times instead of once");
        }

        // Pinned = suppression at or above Bravery.
        public static bool SuppressedPrefix(Entity actor)
        {
            try
            {
                if (Config == null || !actor.LifeStatus().IsConscious()) return true;
                if (CombatHooks.CannotBePinned(actor))
                {
                    actor.LeaveSuppressed();
                    return false;
                }
                float over = actor.Suppression().Value - actor.Bravery().Value;
                if (over < 0 || over >= Config.Abilities[MedalConfig.UNBROKEN]["bravery"] || !MedalAbilitySystem.HasSteadyComrade(actor)) return true;
                actor.LeaveSuppressed();
                return false;
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Suppressed", e); return true; }
        }

        // Only the true chance: what the alien expects stays as it is, so it still tries.
        public static void MindAttackPostfix(PsionicConflict __instance)
        {
            try
            {
                Entity target = __instance.Target;
                if (Config == null || __instance.TrueChanceToHit <= 0 || target == null || !target.IsAlive()) return;
                var unbroken = Config.Abilities[MedalConfig.UNBROKEN];
                float less = (MedalAbilitySystem.Can(target, MedalConfig.UNBROKEN) ? unbroken["resistance"] : 0)
                    + (MedalAbilitySystem.HasSteadyComrade(target) ? unbroken["bravery"] * GroundCombatConstants.MIND_CONTROL_MORALE_SCALE : 0); // this one scales Bravery too
                __instance.TrueChanceToHit = Math.Max(0, __instance.TrueChanceToHit - less);
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.MindAttack", e); }
        }

        // ---- soldier screen ----

        // SetStat runs for all six stats at every refresh.
        public static void SetStatPostfix(SoldierInfoPanelController __instance, Optional<Entity> actor, Type compType)
        {
            try
            {
                if (Config == null) return;
                Entity soldier = actor.IsSet ? actor.Value : null;
                var stat = Stat.All.FirstOrDefault(s => s.Component == compType);
                int points = stat == null || soldier == null ? 0 : MedalStore.Points(soldier.Get<HistoryComponent>(), stat);
                if (points != 0) SoldierPage.ShowPoints(SoldierPage.BarOf(__instance, compType), points, "Awards");
                if (compType != typeof(TimeUnits)) return; // the rest once per refresh
                Panels.RemoveWhere(p => p == null); // Unity's null: destroyed with its screen
                Panels.Add(__instance);
                SoldierPage.ShowSection(SoldierPage.PortraitTooltip(__instance), SoldierPage.MEDALS, soldier == null ? "" : Listing(soldier));
                AbilityButton.Show(__instance, soldier);
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.SetStat", e); }
        }

        private static readonly HashSet<SoldierInfoPanelController> Panels = new HashSet<SoldierInfoPanelController>();

        // All soldiers share one tooltip template per medal, and the game reads it at every hover: so it is written anew for the soldier
        // whose medal this is. Elsewhere (mission results) no panel is found, and all abilities are shown.
        public static void MedalTooltipPrefix(MedalController __instance)
        {
            try
            {
                var medal = __instance.Target;
                if (Config == null || medal == null || !Config.Medals.TryGetValue(medal.X.GetType().Name, out var honour)) return;
                var panel = medal.Y != MedalState.Earned ? null
                    : Panels.FirstOrDefault(p => p != null && p.medalContainers.Any(c => c != null && __instance.transform.IsChildOf(c.transform)));
                Entity soldier = panel == null || panel.Target == null ? null : panel.Target.X;
                MedalsModule.WriteTooltip(medal.X, honour, soldier == null ? null : MedalStore.Picked(honour, soldier.Get<HistoryComponent>()));
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.MedalTooltip", e); }
        }

        internal static string TextOf(Ability picked) => picked.Text + (picked.Works ? "" : " Switched off at the moment.");

        // Every medal and award with its ability, or with what there is to choose. Awards have no picture in the row of medals.
        private static string Listing(Entity soldier)
        {
            var history = soldier.Get<HistoryComponent>();
            return string.Join("\n", MedalStore.Honours(Config, soldier).Select(h =>
            {
                var picked = MedalStore.Picked(h, history);
                string head = $"<b>{h.Title}</b>" + (Config.Awards.ContainsKey(h.Id) ? $" ({h.Gain}, {h.Earned})" : "");
                return $"{head}: " + (picked == null && !MedalStore.Live ? "abilities switched off" : picked == null ? $"to choose, {string.Join(" or ", h.Options.Where(o => o.Works).Select(o => o.Name))}"
                    : $"{picked.Name}. {TextOf(picked)}");
            }));
        }
    }
}
