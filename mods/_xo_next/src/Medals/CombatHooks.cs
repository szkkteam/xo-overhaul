using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using Artitas;
using Artitas.Utils;
using Common.Boards;
using Common.Mechanics.Factions;
using HarmonyLib;
using Xenonauts;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Logic;
using Xenonauts.GroundCombat.Utils;

namespace XoOverhaul.Medals
{
    // The abilities that change a single shot, hit or shock: aim, defence, damage, suppression, morale, medikit.
    internal static class CombatHooks
    {
        private static MedalConfig Config => MedalsModule.Config;

        private static bool Has(Entity unit, string ability) => MedalStore.Has(Config, unit.History(), ability);

        // One of ours, awake and himself. Asked once, then only the History is looked at.
        private static bool Counts(Entity unit) => Config != null && unit != null && unit.HasHistory() && MedalAbilitySystem.IsOurs(unit) && MedalAbilitySystem.IsHimself(unit);

        private static bool BelowHalf(Entity unit) => unit.HasHitPoints() && unit.HitPoints().Value < (unit.UnmodifiedHitPoints()?.Maximum ?? unit.HitPoints().Maximum) / 2;

        // All abilities together, on one shot. Accuracy is still multiplied by the way of firing, Defence comes off the chance as it is.
        private const int MOST_ACCURACY = 25, MOST_DEFENCE = 25;

        // ---- aim ----

        // BaseConflict.CalculateAttributeBasedAccuracyModifier: points on top of the Accuracy of the attacker, in the chance the player sees as well.
        public static void AccuracyPostfix(BaseConflict __instance, ref float __result)
        {
            try { if (Counts(__instance.Attacker)) __result += Aim(__instance, !MedalAbilitySystem.IsHisTurn(__instance.Attacker)); }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Accuracy", e); }
        }

        // reacts: whoever shoots in the turn of the others.
        private static int Aim(BaseConflict shot, bool reacts)
        {
            Entity unit = shot.Attacker, target = shot.Target;
            Address at = shot.AttackerAddress, to = shot.TargetAddress;
            int points = 0;
            void Add(string ability, Func<Ability, bool> holds)
            {
                if (Has(unit, ability) && holds(Config.Abilities[ability])) points += Config.Abilities[ability]["accuracy"];
            }
            if (target != null && target.IsMemberOfCombatants() && unit.IsHostileTo(target))
            {
                Add(MedalConfig.CLOSE, a => at.EuclidTileDistanceTo(to) <= a["tiles"]);
                Add(MedalConfig.EXECUTIONER, a => BelowHalf(target));
            }
            Add(MedalConfig.LAST_STAND, a => BelowHalf(unit));
            Add(MedalConfig.HOLD, a => !shot.HasOrWillAttackerMove());
            Add(MedalConfig.ON_GUARD, a => reacts);
            if (Has(unit, MedalConfig.COLD_BLOOD)) points += PerEnemy(unit, MedalConfig.COLD_BLOOD, "accuracy");
            return Math.Min(MOST_ACCURACY, points);
        }

        // So much for every enemy he sees, up to the most.
        private static int PerEnemy(Entity unit, string ability, string number)
        {
            if (!unit.HasVisibleCombatants()) return 0;
            var a = Config.Abilities[ability];
            return Math.Min(a["most"], a[number] * unit.VisibleCombatants().Count(e => e.IsAlive() && e.IsCombatantConsciousOnBoard() && unit.IsHostileTo(e)));
        }

        // Steady Hands. The game has just worked out (1 - recoil) to the power of index.
        public static void RecoilPostfix(FirearmConflict __instance, int index, ref float __result)
        {
            try { if (index > 0 && Counts(__instance.Attacker) && Has(__instance.Attacker, MedalConfig.STEADY)) __result = Steady(__result, index); }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Recoil", e); }
        }

        internal static float Steady(float modifier, int index)
        {
            if (modifier < 0 || modifier >= 1) return modifier;
            double recoil = 1 - Math.Pow(modifier, 1.0 / index);
            return (float)Math.Pow(1 - recoil * (100 - Config.Abilities[MedalConfig.STEADY]["lessPercent"]) / 100.0, index);
        }

        // Keep Their Heads Down: hits and shots that pass by both start from this value.
        public static void SuppressionPostfix(FirearmConflict __instance, ref float __result)
        {
            try { if (__result > 0 && Counts(__instance.Attacker) && Has(__instance.Attacker, MedalConfig.HEADS_DOWN)) __result *= (100 + Config.Abilities[MedalConfig.HEADS_DOWN]["morePercent"]) / 100f; }
            catch (Exception e) { Overhaul.ErrorOnce("medals.HeadsDown", e); }
        }

        // On Guard: who shoots first. Only when he reacts, not when an alien reacts to him.
        public static void InitiativePostfix(Entity combatant, ref float __result)
        {
            try { if (Counts(combatant) && Has(combatant, MedalConfig.ON_GUARD) && !MedalAbilitySystem.IsHisTurn(combatant)) __result *= (100 + Config.Abilities[MedalConfig.ON_GUARD]["reflexesPercent"]) / 100f; }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Initiative", e); }
        }

        // Untouchable and Tactical Sense. Defence is taken from the chance to hit, point for point.
        public static void DefencePostfix(BaseConflict __instance, ref float __result)
        {
            try
            {
                Entity target = __instance.Target;
                if (!Counts(target)) return;
                int points = Has(target, MedalConfig.UNTOUCHABLE) && target.History().Has(MedalStore.KILLED) && target.History().Get(MedalStore.KILLED, 0) == MedalAbilitySystem.Round(target.World)
                    ? Config.Abilities[MedalConfig.UNTOUCHABLE]["accuracy"] : 0;
                if (Has(target, MedalConfig.SENSE)) points += PerEnemy(target, MedalConfig.SENSE, "defence");
                __result += Math.Min(MOST_DEFENCE, points);
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Defence", e); }
        }

        // ---- a hit ----

        // SingleTargetDamage.Apply, where shots, blasts and fire all end up. After armour and resistance, before anything is
        // written: the suppression goes through Shaken, the Health lost through Wounded.
        public static IEnumerable<CodeInstruction> DamageTranspiler(IEnumerable<CodeInstruction> code)
        {
            var all = code.ToList();
            var resist = Enumerable.Range(0, all.Count).Where(i => Calls(all[i], typeof(SingleTargetDamage), nameof(SingleTargetDamage.CalculatePostResistanceDamage))).ToList();
            var health = Enumerable.Range(0, all.Count).Where(i => Calls(all[i], typeof(Entity), nameof(Entity.HasHitPoints))).ToList();
            // direct, stun, suppression, in this order, each kept in its own local
            if (resist.Count != 3 || health.Count != 1 || health[0] < resist[2]) throw new MissingMethodException($"SingleTargetDamage.Apply has changed: {resist.Count} resistances, {health.Count} looks at Health");
            CodeInstruction direct = all[resist[0] + 1], suppression = all[resist[2] + 1];
            // The answer of HasHitPoints stays on the stack below.
            all.InsertRange(health[0] + 1, new[] { Load(direct), new CodeInstruction(OpCodes.Ldarg_1), new CodeInstruction(OpCodes.Ldarg_2), Call(nameof(Wounded)), new CodeInstruction(direct.opcode, direct.operand) });
            all.InsertRange(resist[2] + 2, new[] { Load(suppression), new CodeInstruction(OpCodes.Ldarg_2), Call(nameof(Shaken)), new CodeInstruction(suppression.opcode, suppression.operand) });
            return all;
        }

        private static bool Calls(CodeInstruction i, Type type, string method) => i.operand is MethodInfo m && m.DeclaringType == type && m.Name == method;

        private static CodeInstruction Call(string method) => new CodeInstruction(OpCodes.Call, AccessTools.DeclaredMethod(typeof(CombatHooks), method));

        // The load that belongs to this store.
        private static CodeInstruction Load(CodeInstruction store)
        {
            var op = store.opcode;
            if (op == OpCodes.Stloc_0) return new CodeInstruction(OpCodes.Ldloc_0);
            if (op == OpCodes.Stloc_1) return new CodeInstruction(OpCodes.Ldloc_1);
            if (op == OpCodes.Stloc_2) return new CodeInstruction(OpCodes.Ldloc_2);
            if (op == OpCodes.Stloc_3) return new CodeInstruction(OpCodes.Ldloc_3);
            if (op == OpCodes.Stloc_S) return new CodeInstruction(OpCodes.Ldloc_S, store.operand);
            if (op == OpCodes.Stloc) return new CodeInstruction(OpCodes.Ldloc, store.operand);
            throw new MissingMethodException($"SingleTargetDamage.Apply has changed: {op} after a resistance");
        }

        public static float Shaken(float suppression, IImpactReport report) => Shake(report.Target, suppression);

        // FirearmConflict.SuppressionDamageBasedOnFlyby: shots that pass by.
        public static void FlybyPostfix(Entity collateralTarget, ref float __result) => __result = Shake(collateralTarget, __result);

        private static float Shake(Entity unit, float suppression)
        {
            try { return suppression > 0 && Counts(unit) && Has(unit, MedalConfig.SHAKE_OFF) ? Less(suppression, MedalConfig.SHAKE_OFF) : suppression; }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Shake", e); return suppression; }
        }

        private static float Less(float value, string ability) => (float)Math.Round(value * (100 - Config.Abilities[ability]["lessPercent"]) / 100f);

        // Who was saved by Too Angry to Die, and from which attack. Every bullet of a burst and every pellet comes here alone, all
        // with the same conflict: none of them kills him. A blast or fire is a single hit; fire keeps its conflict for turns.
        private static Entity _saved;
        private static BaseConflict _savedFrom;

        internal static void Forget()
        {
            _saved = null;
            _savedFrom = null;
        }

        private static bool IsSaved(Entity unit, BaseConflict conflict) => _saved != null && ReferenceEquals(_savedFrom, conflict) && _saved.Equals(unit);

        public static float Wounded(float damage, BaseConflict conflict, IImpactReport report)
        {
            try
            {
                Entity unit = report.Target;
                if (IsSaved(unit, conflict)) return Math.Max(0, Math.Min(damage, unit.HitPoints().Value - 1)); // he may lie there unconscious
                if (damage <= 0 || !Counts(unit)) return damage;
                bool before = unit.History().Has(MedalStore.ANGRY);
                damage = Soften(unit, damage, report is ProjectileImpactReport && HasCover(conflict, unit));
                if (before || !unit.History().Has(MedalStore.ANGRY)) return damage;
                _saved = unit;
                _savedFrom = conflict;
                return damage;
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Wounded", e); return damage; }
        }

        // Against this shooter, as his chance to hit counts it. A stray bullet meant for somebody else finds no cover.
        private static bool HasCover(BaseConflict conflict, Entity target) => target.Equals(conflict.Target) && conflict.Cover.FinalCover?.stoppingChance > 0;

        private static float Soften(Entity unit, float damage, bool inCover)
        {
            if (inCover && Has(unit, MedalConfig.WILL)) damage = Less(damage, MedalConfig.WILL);
            float health = unit.HitPoints().Value;
            if (damage < health || !Has(unit, MedalConfig.ANGRY) || unit.History().Has(MedalStore.ANGRY)) return damage;
            unit.History().Set(MedalStore.ANGRY, 1);
            BleedingSystem.ResetBleedingWounds(unit);
            MedalAbilitySystem.Say(unit, "Too angry to die!");
            return Math.Max(0, health - 1);
        }

        // BleedingSystem.ApplyBleedingWounds, the last step of a hit in SingleTargetDamage.Apply. The game weighs suppression before
        // the Health is gone, so whoever has just fallen below half gets up again here (Last Stand).
        public static bool BleedingPrefix(BaseConflict conflict, Entity target)
        {
            try
            {
                if (target.HasSuppression() && CannotBePinned(target)) target.LeaveSuppressed();
                if (!IsSaved(target, conflict)) return true;
                if (!(conflict is ProjectileConflict)) Forget();
                return false;
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Bleeding", e); return true; }
        }

        // ---- morale ----

        // Steel Nerves: every loss, whatever the cause. All go through MoraleSystem.CalculateMoraleDelta, only Mesmerize takes its own.
        public static void MoralePostfix(Entity target, ref float __result) => __result = Steeled(target, __result);

        public static IEnumerable<CodeInstruction> MesmerizeLossTranspiler(IEnumerable<CodeInstruction> code)
        {
            var all = code.ToList();
            var call = all[MedalHooks.OnlyCall(all, typeof(Entity), nameof(Entity.DeltaMorale))];
            call.opcode = OpCodes.Call;
            call.operand = AccessTools.DeclaredMethod(typeof(CombatHooks), nameof(LoseMorale));
            return all;
        }

        public static Entity LoseMorale(Entity target, float delta) => target.DeltaMorale(Steeled(target, delta));

        private static float Steeled(Entity target, float delta)
        {
            try { return delta < 0 && Counts(target) && Has(target, MedalConfig.STEEL_NERVES) ? delta * (100 - Config.Abilities[MedalConfig.STEEL_NERVES]["lessPercent"]) / 100f : delta; }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Morale", e); return delta; }
        }

        // Last Stand
        internal static bool CannotBePinned(Entity unit) => Counts(unit) && Has(unit, MedalConfig.LAST_STAND) && BelowHalf(unit);

        // ---- Second Wind ----

        // DamageSystem.AdjustHpStunAndBleed. A medikit has just healed him to his maximum, which every wound of this mission has
        // lowered by half of its damage; older wounds may have lowered it before the mission. The trauma kit is no medikit in this sense. He may be unconscious.
        public static void HealedPostfix(Entity target, BaseConflict conflict)
        {
            try
            {
                if (Config == null || !(conflict is MedikitConflict) || Medic.TraumaKitModule.IsTraumaKit(conflict) || !target.HasHistory() || !MedalAbilitySystem.IsOurs(target)
                    || !Has(target, MedalConfig.SECOND_WIND) || target.History().Has(MedalStore.WIND) || target.UnmodifiedHitPoints() == null) return;
                float first = target.History().Has(MedalStore.MAXIMUM) ? target.History().Get(MedalStore.MAXIMUM, 0f) : target.UnmodifiedHitPoints().Maximum;
                float back = (float)Math.Floor((first - target.HitPoints().Maximum) * Config.Abilities[MedalConfig.SECOND_WIND]["backPercent"] / 100f);
                if (back < 1) return;
                target.History().Set(MedalStore.WIND, 1);
                target.DeltaHitPointsMaximum(back);
                if (target.HasStun()) target.DeltaStunMaximum(back); // lowered along with it
                target.DeltaHitPoints(back);
                MedalAbilitySystem.Say(target, $"Second wind: +{back:0} Health");
            }
            catch (Exception e) { Overhaul.ErrorOnce("medals.Healed", e); }
        }

        // ---- commands for our own test harness (TestHooks)
        internal static void Bind(Dictionary<string, Delegate> all)
        {
            FirearmConflict Shot(World w, string[] a)
            {
                Entity unit = TestHooks.Unit(w, a[0]), gun = unit.ActiveItem()?.Value ?? throw new InvalidOperationException(a[0] + " holds nothing");
                return (FirearmConflict)FirearmConflict.Generate(unit, TestHooks.Unit(w, a[1]), gun, gun.HasSelectedAbility() ? gun.SelectedAbility().value : gun.Abilities().value.Keys.First());
            }
            // xo_aim? UNIT TARGET <op> n: points of his abilities on this shot; xo_dodge?: points the target takes from it
            all["xo_aim?"] = new Func<World, string[], bool>((w, a) => { var shot = Shot(w, a); return TestHooks.Compare(Counts(shot.Attacker) ? Aim(shot, false) : 0, a, 2); });
            all["xo_react?"] = new Func<World, string[], bool>((w, a) => { var shot = Shot(w, a); return TestHooks.Compare(Counts(shot.Attacker) ? Aim(shot, true) : 0, a, 2); });
            all["xo_dodge?"] = new Func<World, string[], bool>((w, a) => { float points = 0; DefencePostfix(Shot(w, a), ref points); return TestHooks.Compare(points, a, 2); });
            // xo_recoil? UNIT TARGET BULLET <op> n: percent left at this bullet of the burst; xo_scare? UNIT TARGET <op> n: suppression of one hit; xo_first? UNIT <op> n: initiative
            all["xo_recoil?"] = new Func<World, string[], bool>((w, a) => TestHooks.Compare(100 * Shot(w, a).CalculateRecoilModifierForBurst(int.Parse(a[2]), false), a, 3));
            all["xo_scare?"] = new Func<World, string[], bool>((w, a) => TestHooks.Compare(Shot(w, a).WeaponSuppressionDamage(), a, 2));
            all["xo_first?"] = new Func<World, string[], bool>((w, a) => TestHooks.Compare(OverwatchSystem.GetInitiative(TestHooks.Unit(w, a[0])), a, 1));
            // xo_soft? UNIT DAMAGE cover|open <op> n: what is left of this damage. Counts as a hit for Too Angry to Die.
            all["xo_soft?"] = new Func<World, string[], bool>((w, a) => { var unit = TestHooks.Unit(w, a[0]); return TestHooks.Compare(Counts(unit) ? Soften(unit, float.Parse(a[1]), a[2] == "cover") : float.Parse(a[1]), a, 3); });
            all["xo_covered?"] = new Func<World, string[], bool>((w, a) => { var shot = Shot(w, a); return HasCover(shot, shot.Target); });
            // xo_shake? UNIT SUPPRESSION <op> n
            all["xo_shake?"] = new Func<World, string[], bool>((w, a) => TestHooks.Compare(Shake(TestHooks.Unit(w, a[0]), float.Parse(a[1])), a, 2));
        }
    }
}
