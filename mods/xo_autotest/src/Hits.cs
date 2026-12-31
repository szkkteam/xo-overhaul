using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using HarmonyLib;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Events;

namespace XoAutoTest
{
    /// <summary>What the attacks of the aliens really do to our men, hit by hit. Hooked only after `cmd hits on`, so no other script runs with it.</summary>
    internal static class Hits
    {
        private sealed class Hit { public string By, On; public float Damage; public bool Area; }
        private static readonly List<Hit> _hits = new List<Hit>();
        private static bool _hooked, _on;

        internal static void Register()
        {
            Commands.Register("hits", "on|off  one line HITS after every endturn: how often shots, blows and explosions of the aliens hit our men, with what damage, and on how many men", (w, a) =>
            {
                _hits.Clear(); _on = a.Length == 0 || a[0] == "on";
                if (!_on || _hooked) return;
                new Harmony("xo.autotest.hits").Patch(AccessTools.DeclaredMethod(typeof(SingleTargetDamage), nameof(SingleTargetDamage.Apply)) ?? throw new MissingMethodException("SingleTargetDamage.Apply"),
                    prefix: new HarmonyMethod(typeof(Hits), nameof(Pre)), postfix: new HarmonyMethod(typeof(Hits), nameof(Post)));
                _hooked = true;
            });
        }

        public static void Pre(IImpactReport report, out float __state) { __state = float.NaN; try { if (_on) __state = Now(report?.Target); } catch (Exception e) { L.Ex("HITS", e); } }

        public static void Post(BaseConflict conflict, IImpactReport report, float __state)
        {
            try
            {
                if (!_on || float.IsNaN(__state)) return;
                Entity man = report.Target, by = conflict?.Attacker;
                if (by == null || !Tac.IsUnit(man) || Tac.SideName(man) != "xenonauts" || !Tac.IsUnit(by) || Tac.SideName(by) != "alien") return;
                _hits.Add(new Hit { By = by.ID.ToString(), On = Tac.Describe(man).Split('[')[0], Damage = __state - Now(man), Area = !(report is ProjectileImpactReport || report is MeleeImpactReport) });
            }
            catch (Exception e) { L.Ex("HITS", e); }
        }

        private static float Now(Entity e) => e != null && e.HasHitPoints() ? e.HitPoints().Value : float.NaN;

        internal static void Report()
        {
            if (!_on) return;
            string Part(bool area) { var l = _hits.Where(h => h.Area == area).ToList(); return l.Count + " (" + l.Count(h => h.Damage <= 0) + " without damage), damage " + l.Sum(h => h.Damage).ToString("0") + ", on " + l.Select(h => h.On).Distinct().Count() + " men"; }
            var most = _hits.GroupBy(h => h.On).OrderByDescending(g => g.Sum(h => h.Damage)).FirstOrDefault();
            L.Info("HITS", "by shots and blows " + Part(false) + "; by explosions " + Part(true) + (most == null ? "" : "; most on " + most.Key + ": " + most.Sum(h => h.Damage).ToString("0") + " by " + most.Select(h => h.By).Distinct().Count() + " aliens"));
            _hits.Clear();
        }
    }
}
