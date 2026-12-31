using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text.RegularExpressions;
using Artitas;

namespace XoAutoTest
{
    /// <summary>
    /// Script commands (`cmd name args`) and yes/no checks (`assert name? args`, `assert !name? args`).
    /// They live in one plain dictionary in the AppDomain, so any mod can add its own without a reference to this DLL, in any load order:
    ///   var d = AppDomain.CurrentDomain.GetData("xo.autotest") as Dictionary&lt;string, Delegate&gt;;
    ///   if (d == null) AppDomain.CurrentDomain.SetData("xo.autotest", d = new Dictionary&lt;string, Delegate&gt;(StringComparer.OrdinalIgnoreCase));
    ///   d["big.turn"]  = new Action&lt;World, string[]&gt;((w, a) => ...);       // cmd big.turn ...
    ///   d["big.size?"] = new Func&lt;World, string[], bool&gt;((w, a) => ...);   // assert big.size? ...
    ///   d["@reset big"] = new Action&lt;World, string[]&gt;((w, a) => ...);      // optional: runs before every script
    /// An exception fails the step with its message.
    /// </summary>
    public static class Commands
    {
        public const string KEY = "xo.autotest";
        private static readonly SortedDictionary<string, string> _help = new SortedDictionary<string, string>(StringComparer.OrdinalIgnoreCase);

        public static Dictionary<string, Delegate> All
        {
            get
            {
                var d = AppDomain.CurrentDomain.GetData(KEY) as Dictionary<string, Delegate>;
                if (d == null) AppDomain.CurrentDomain.SetData(KEY, d = new Dictionary<string, Delegate>(StringComparer.OrdinalIgnoreCase));
                return d;
            }
        }

        internal static void Register(string name, string help, Action<World, string[]> run) { All[name] = run; _help[name] = help; }
        internal static void RegisterCheck(string name, string help, Func<World, string[], bool> check) { All[name] = check; _help[name] = help; }

        internal static void RunResets()
        {
            foreach (var kv in All.Where(k => k.Key.StartsWith("@reset", StringComparison.OrdinalIgnoreCase)).ToList())
            {
                try { ((Action<World, string[]>)kv.Value)(Game.World, new string[0]); } catch (Exception e) { L.Ex("RESET " + kv.Key, e); }
            }
        }

        private static Delegate Find(string name) => name != null && !name.StartsWith("@") && All.TryGetValue(name, out var d) ? d : null;

        /// <summary>Run a command (a check logs its answer). Null when it worked, else the reason.</summary>
        public static string Run(string line)
        {
            if (!Split(line, out string cmd, out string[] args)) return "empty command";
            try
            {
                switch (Find(cmd))
                {
                    case Action<World, string[]> run: run(Game.World, args); return null;
                    case Func<World, string[], bool> check: L.Info("CHECK", line + " = " + check(Game.World, args)); return null;
                    case null: return "unknown command '" + cmd + "'";
                    default: return "'" + cmd + "' has the wrong delegate type (Action<World,string[]> or Func<World,string[],bool>)";
                }
            }
            catch (UsageException u) { return u.Message; }
            catch (Exception x) { L.Ex("COMMAND '" + line + "'", x); return L.Say(x); }
        }

        /// <summary>Evaluate a check. A leading ! inverts. False + why when it does not hold or could not be evaluated.</summary>
        public static bool Check(string line, out string why, bool trying = false)
        {
            why = null; line = line.Trim();
            bool not = line.StartsWith("!"); if (not) line = line.Substring(1);
            if (!Split(line, out string cmd, out string[] args)) { why = "empty"; return false; }
            if (!(Find(cmd) is Func<World, string[], bool> check)) { why = "no check named '" + cmd + "'"; return false; }
            Seen = null; Reason = null;
            try { bool r = check(Game.World, args); if (r == not) why = "is " + r + (Seen != null ? " (value " + Seen + ")" : "") + (Reason != null ? ": " + Reason : ""); return r != not; }
            catch (UsageException u) { why = u.Message; return false; }
            catch (Exception x) { why = L.Say(x); if (!trying) L.Ex("CHECK '" + line + "'", x); return false; }
        }
        /// <summary>The number the last Compare looked at, for the failure message.</summary>
        private static string Seen;
        /// <summary>A check may say in words what it saw, for the failure message.</summary>
        internal static string Reason;

        internal static bool Has(string name) => Find(name) != null;

        internal static bool Split(string line, out string cmd, out string[] args)
        {
            // "double quotes" keep spaces together
            var a = Regex.Matches(line ?? "", "\"([^\"]*)\"|(\\S+)").Cast<Match>().Select(m => m.Groups[1].Success ? m.Groups[1].Value : m.Groups[2].Value).ToArray();
            cmd = a.Length > 0 ? a[0] : null; args = a.Skip(1).ToArray();
            return a.Length > 0;
        }

        internal static void Help(string rx)
        {
            var re = Rx(rx);
            foreach (var n in All.Keys.OrderBy(k => k).Where(k => re.IsMatch(k))) L.Info("HELP", n.PadRight(14) + (_help.TryGetValue(n, out var h) ? h : "(from another mod)"));
        }

        public static void NeedStrategy(World w) { if (!Game.IsStrategy(w)) throw new UsageException("needs the strategy screen"); }
        public static void NeedTactical(World w) { if (!Game.IsTactical(w)) throw new UsageException("needs a ground mission"); }
        public static Regex Rx(string s) { try { return new Regex(s ?? ".", RegexOptions.IgnoreCase); } catch { return new Regex(Regex.Escape(s), RegexOptions.IgnoreCase); } }
        public static string Arg(string[] a, int i, string def = null) => a.Length > i ? a[i] : def ?? throw new UsageException("missing argument " + (i + 1));
        public static float Num(string[] a, int i, float? def = null)
        {
            if (a.Length <= i) return def ?? throw new UsageException("missing number (argument " + (i + 1) + ")");
            return float.TryParse(a[i], NumberStyles.Float, CultureInfo.InvariantCulture, out float f) ? f : throw new UsageException("not a number: " + a[i]);
        }
        /// <summary>value OP number, from args i and i+1: == != > >= &lt; &lt;=.</summary>
        public static bool Compare(float x, string[] a, int i)
        {
            Seen = x.ToString("0.###", CultureInfo.InvariantCulture);
            float y = Num(a, i + 1);
            switch (Arg(a, i)) { case "==": case "=": return Math.Abs(x - y) < 0.001f; case "!=": return Math.Abs(x - y) >= 0.001f; case ">": return x > y; case ">=": return x >= y; case "<": return x < y; case "<=": return x <= y; default: throw new UsageException("operator " + a[i]); }
        }
    }
    public sealed class UsageException : Exception { public UsageException(string m) : base(m) { } }
}
