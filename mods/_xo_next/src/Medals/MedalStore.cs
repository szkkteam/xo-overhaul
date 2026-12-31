using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Utils;
using Common;
using Common.Components;
using Common.Taxonomies;
using Xenonauts;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.GroundCombat.Utils;
using XoOverhaul.Soldiers;

namespace XoOverhaul.Medals
{
    // On the soldier's History (SoldierStore):
    //   xo.medal.<class>              this vanilla medal gave our stats and not +1 to everything. 1: those until 2.3.0, NOW: today's
    //   xo.award.<id>                 has our award; 1 and NOW as above
    //   xo.pick.<medal>.<ability>     the ability the player chose for this medal or award. 1: until 2.4.0, he may choose again; NOW: today's
    //   xo.awardgot.<id>.<stat>       points really added for it; <id> is also old_hand_1, old_hand_2, ... for the ability Old Hand of 2.4.0, whose points stay
    //   xo.run.*                      this mission only, cleared when the next one begins
    internal static class MedalStore
    {
        public const string THEMED = "xo.medal.", AWARD = "xo.award.", GOT = "xo.awardgot.", PICK = "xo.pick.", RUN = "xo.run.";
        public const int NOW = 2;
        public const string CONTROLLED = RUN + "controlled", STOPPED = RUN + "stopped", PATIENT = RUN + "patient.", ZONE = RUN + "zone", SNAP = RUN + "snap", FEET = RUN + "feet", ATTACKED = RUN + "attacked",
            WIND = RUN + "wind", ANGRY = RUN + "angry", KILLED = RUN + "killed", MAXIMUM = RUN + "max"; // Health he could have when the mission began

        public static bool HasAward(HistoryComponent history, string award) => history != null && history.ContainsKey(AWARD + award);

        public static int Points(HistoryComponent history, Stat stat) =>
            history == null ? 0 : (int)Math.Round(history.value.Where(p => p.Key.StartsWith(GOT, StringComparison.Ordinal) && p.Key.EndsWith("." + stat.Key, StringComparison.Ordinal)).Sum(p => p.Value));

        public static IEnumerable<string> Medals(IComposable soldier) =>
            (soldier.Get<MedalsComponent>() ?? Enumerable.Empty<IMedalDefinition>()).Select(m => m.GetType().Name);

        // The abilities of all medals can be switched off (Options); points, medals and what was chosen stay.
        public static bool Live => Options.Choices.On(Options.Option.ABILITIES);

        public static bool Has(MedalConfig config, HistoryComponent history, string ability) => Live && history != null && history.ContainsKey(config.Abilities[ability].Key);

        // Everything he may choose or has chosen an ability for. Medals from the time before the mod count as well.
        public static IEnumerable<Honour> Honours(MedalConfig config, IComposable soldier)
        {
            var medals = Medals(soldier).ToList();
            var history = soldier.Get<HistoryComponent>();
            return config.Medals.Values.Where(m => medals.Contains(m.Id)).Concat(config.Awards.Values.Where(a => HasAward(history, a.Id)));
        }

        public static Ability Picked(Honour honour, HistoryComponent history) => honour.Options.FirstOrDefault(a => history != null && history.ContainsKey(a.Key));

        // Those still without an ability.
        public static List<Honour> Pending(MedalConfig config, IComposable soldier) =>
            Honours(config, soldier).Where(h => Picked(h, soldier.Get<HistoryComponent>()) == null).ToList();

        // Without the mission notes of the mission before, and without anything else.
        public static void ForgetMission(HistoryComponent history)
        {
            foreach (var key in history.value.Keys.Where(k => k.StartsWith(RUN, StringComparison.Ordinal)).ToList()) history.value.Remove(key);
        }

        // Which awards this soldier has just earned.
        public static List<Honour> Earned(MedalConfig config, HistoryComponent history)
        {
            var earned = new List<Honour>();
            if (history == null) return earned;
            if (history.ContainsKey(CONTROLLED) || history.ContainsKey(STOPPED)) earned.Add(config.Awards[MedalConfig.CLEAR_MIND]);
            var angel = config.Awards[MedalConfig.GUARDIAN_ANGEL];
            if (history.value.Keys.Count(k => k.StartsWith(PATIENT, StringComparison.Ordinal)) >= angel.Patients) earned.Add(angel);
            return earned.Where(a => !HasAward(history, a.Id)).ToList();
        }
    }
}
