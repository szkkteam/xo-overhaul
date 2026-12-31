using System;
using System.Linq;
using Common.Components;
using Xenonauts.Common.Stats;

namespace XoOverhaul.Soldiers
{
    // One of the six soldier stats a medal or a mutation may change. All six are components of the strategy actor.
    internal sealed class Stat
    {
        public readonly string Key, Label;
        public readonly Type Component; // the type the soldier screen asks for
        public readonly bool RaisesMaximum;

        private Stat(string key, string label, Type component, bool raisesMaximum)
        {
            Key = key; Label = label; Component = component; RaisesMaximum = raisesMaximum;
        }

        public static readonly Stat[] All =
        {
            new Stat("timeUnits", "Time Units", typeof(TimeUnits), true),
            new Stat("hitPoints", "Health", typeof(UnmodifiedHitPoints), true), // HitPoints is raised along with it
            new Stat("accuracy", "Accuracy", typeof(Accuracy), false),
            new Stat("strength", "Strength", typeof(Strength), false),
            new Stat("reflexes", "Reflexes", typeof(Reflexes), false),
            new Stat("bravery", "Bravery", typeof(Bravery), false),
        };

        public static Stat ByKey(string key) =>
            All.FirstOrDefault(s => s.Key == key) ?? throw new FormatException($"unknown stat '{key}' (allowed: {string.Join(", ", All.Select(s => s.Key))})");
    }
}
