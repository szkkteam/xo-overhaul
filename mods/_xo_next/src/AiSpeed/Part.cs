using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using Xenonauts.GroundCombat.AI.Layers;

namespace XoOverhaul.AiSpeed
{
    // One thing that is computed faster than the game does it: the clock, the comparison with the game, and the way back to it after an error.
    internal sealed class Part
    {
        internal static Part[] All => new[] { Sightlines.Part, Distances.Part, HazardWays.Part, NoHazard.Part };
        internal static bool Check;     // test: the game computes as well, both are compared, the game's values stay

        internal readonly string Name;  // as in aispeed.json
        internal int Runs, Checked;
        internal long Different;
        internal double Ms, GameMs;
        internal bool Broken;
        private List<float[]> _ours;
        private long _start;

        internal Part(string name) { Name = name; }

        internal static void Reset() { foreach (var p in All) { p.Runs = p.Checked = 0; p.Different = 0; p.Ms = p.GameMs = 0; } }

        internal string Told => $"{Name} computed {Runs} times{(Ms > 0 ? $", {Ms / Runs:0.00} ms each" : "")}; compared {Checked} times{(GameMs > 0 ? $", the game {GameMs / Checked:0.00} ms each" : "")}, {Different} values differ{(Broken ? "; BROKEN, the game computes for itself" : "")}";

        internal void Fail(Exception e) { Broken = true; _ours = null; Overhaul.ErrorOnce($"aispeed.{Name}, the game computes for itself from now on", e); }

        private static double Since(long start) => (Stopwatch.GetTimestamp() - start) * 1000.0 / Stopwatch.Frequency;

        // For a prefix. `fast` fills the layer completely, or says no and the game does it. The game's own way always starts by emptying the layer.
        internal bool Run(TileKnowledgeLayer layer, Func<bool> fast)
        {
            _ours = null;
            if (Broken) return true;
            long start = Stopwatch.GetTimestamp();
            try
            {
                if (!fast()) return true;
                Runs++; Ms += Since(start);
                if (!Check) return false;
                _ours = layer.Data.Select(m => (float[])m.Matrix.Clone()).ToList();
                _start = Stopwatch.GetTimestamp();
            }
            catch (Exception e) { Fail(e); }
            return true;
        }

        // For the postfix.
        internal bool Compares => _ours != null;

        // `counts`: floor, tile, our value, the game's; null = every tile.
        internal void Compare(TileKnowledgeLayer layer, Func<int, int, float, float, bool> counts = null)
        {
            var ours = _ours;
            if (ours == null) return;
            _ours = null;
            GameMs += Since(_start); Checked++;
            for (int f = 0; f < ours.Count; f++)
            {
                float[] game = layer.Data[f].Matrix;
                for (int i = 0; i < game.Length; i++) if (game[i] != ours[f][i] && (counts == null || counts(f, i, ours[f][i], game[i]))) Different++;
            }
        }
    }
}
