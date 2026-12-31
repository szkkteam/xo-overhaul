using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using Common.Boards;
using HarmonyLib;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.AI.Layers;
using Xenonauts.GroundCombat.Systems;

namespace XoOverhaul.AiSpeed
{
    // HazardPathLayer writes every place its search comes to into a list and looks through the whole list for the tile each time. The search stays the
    // game's own; only "where in the list is this tile" is answered by a dictionary beside the list.
    public static class HazardWays
    {
        internal static readonly Part Part = new Part("hazardPath");
        private static object _list;
        private static readonly Dictionary<Address, int> _at = new Dictionary<Address, int>();

        internal static void Forget() { _list = null; _at.Clear(); }

        // The game's `goal` of that search: the only code there that asks FindIndex.
        internal static MethodInfo Goal() => typeof(HazardPathLayer).GetNestedTypes(AccessTools.all).SelectMany(t => t.GetMethods(AccessTools.all | BindingFlags.DeclaredOnly))
            .Single(m => m.ReturnType == typeof(bool) && m.GetParameters().Length == 2 && m.GetParameters()[1].ParameterType == typeof(Position) && !m.IsStatic);

        public static IEnumerable<CodeInstruction> Look(IEnumerable<CodeInstruction> code)
        {
            int n = 0;
            foreach (var c in code)
            {
                if (c.operand is MethodInfo m && m.Name == "FindIndex")
                {
                    n++;
                    yield return new CodeInstruction(OpCodes.Ldarg_2) { labels = c.labels }; // the position it asks about
                    yield return new CodeInstruction(OpCodes.Call, AccessTools.Method(typeof(HazardWays), nameof(Find)));
                }
                else yield return c;
            }
            if (n != 1) throw new InvalidOperationException($"HazardPathLayer asks FindIndex {n} times, not once");
        }

        // What is not there the game adds at the end at once; what is there it only replaces by another one of the same tile.
        public static int Find(IList list, Delegate same, Position pos)
        {
            if (Part.Broken) return Game(list, same);
            try
            {
                if (!ReferenceEquals(list, _list)) { _list = list; _at.Clear(); Part.Runs++; }
                if (!_at.TryGetValue(pos.Address, out int i)) { _at[pos.Address] = list.Count; i = -1; }
                if (Part.Check) { Part.Checked++; int game = Game(list, same); if (game != i) Part.Different++; return game; }
                return i;
            }
            catch (Exception e) { Part.Fail(e); return Game(list, same); }
        }

        private static int Game(IList list, Delegate same) => (int)list.GetType().GetMethod("FindIndex", new[] { same.GetType() }).Invoke(list, new object[] { same });
    }
}
