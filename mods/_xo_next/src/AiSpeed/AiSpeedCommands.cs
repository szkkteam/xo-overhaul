using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;

namespace XoOverhaul.AiSpeed
{
    // Test commands, only with the harness.
    internal static class AiSpeedCommands
    {
        internal static void Bind(Dictionary<string, Delegate> all)
        {
            all["xo_ais_check"] = (Action<World, string[]>)((w, a) => { Part.Check = a[0] == "on"; Part.Reset(); }); // the game computes as well, every value is compared
            all["xo_ais?"] = (Func<World, string[], bool>)((w, a) => // since xo_ais_check: [sight. | distance. | hazardPath. | noHazard.] runs, checked, differ, broken, ms, gamems (of one run), then op n; without a name all of them together
            {
                foreach (var p in Part.All) Overhaul.Log.Error("[xo] test: " + (p == Sightlines.Part ? Sightlines.Told : p.Told));
                string[] of = a[0].Split('.');
                var parts = of.Length == 1 ? Part.All : Part.All.Where(p => p.Name == of[0]).ToArray();
                if (parts.Length == 0) throw new ArgumentException("sight, distance, hazardPath or noHazard");
                double x;
                switch (of.Last())
                {
                    case "runs": x = parts.Sum(p => p.Runs); break;
                    case "checked": x = parts.Sum(p => p.Checked); break;
                    case "differ": x = parts.Sum(p => p.Different); break;
                    case "broken": x = parts.Count(p => p.Broken); break;
                    case "ms": x = parts.Sum(p => p.Ms) / Math.Max(1, parts.Sum(p => p.Runs)); break;
                    case "gamems": x = parts.Sum(p => p.GameMs) / Math.Max(1, parts.Sum(p => p.Checked)); break;
                    default: throw new ArgumentException("runs, checked, differ, broken, ms or gamems");
                }
                return TestHooks.Compare((float)x, a.Skip(1).ToArray(), 0);
            });
        }
    }
}
