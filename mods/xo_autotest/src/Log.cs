using System;
using System.Text.RegularExpressions;
using UnityEngine;

namespace XoAutoTest
{
    /// <summary>Our log lines: "[xo] AREA PASS|FAIL|INFO|WARN msg" in Player.log. The release build drops LogType.Log, so we log as Warning, FAIL as Error.</summary>
    public static class L
    {
        public static int Fails { get; private set; }
        public static int Warns { get; private set; }
        internal static bool Writing;
        internal static void ResetCounts() { Fails = 0; Warns = 0; }

        public static void Info(string area, string msg) => Raw("[xo] " + area + " INFO " + msg);
        public static void Warn(string area, string msg) { Warns++; Raw("[xo] " + area + " WARN " + msg); }
        public static void Pass(string area, string msg) => Raw("[xo] " + area + " PASS " + msg);
        public static void Fail(string area, string msg) { Fails++; Raw("[xo] " + area + " FAIL " + msg, LogType.Error); }

        /// <summary>The real error behind a call by reflection.</summary>
        internal static Exception Real(Exception e) { while (e is System.Reflection.TargetInvocationException && e.InnerException != null) e = e.InnerException; return e; }
        /// <summary>One line for a failed step: type, message and where it was thrown.</summary>
        internal static string Say(Exception e)
        {
            e = Real(e); var m = Regex.Match(e.StackTrace ?? "", @"^\s*at (?!\(wrapper)(.+?)\s*(\[0x|in |$)", RegexOptions.Multiline);
            return e.GetType().Name + ": " + e.Message + (m.Success ? " in " + Regex.Replace(m.Groups[1].Value, @"\s*\(.*$", "") : "");
        }

        public static void Ex(string area, Exception e)
        {
            e = Real(e);
            Fail(area, e.GetType().Name + ": " + e.Message);
            Raw("[xo] " + area + " STACK " + e);
        }

        internal static void Raw(string line, LogType t = LogType.Warning)
        {
            Writing = true;
            try { Debug.LogFormat(t, LogOption.NoStacktrace, null, "{0}", line); } catch { } finally { Writing = false; }
        }
    }

    /// <summary>Counts exceptions anybody logs while a script runs: a script must not pass while the game throws.</summary>
    internal static class Watch
    {
        public static bool Fails = true;   // policy exceptions fail|warn
        public static int Count { get; private set; }
        public static string First { get; private set; }
        // same list as NOISE in tools/harness/run.py: vanilla noise, seen without any mod
        private static readonly Regex Noise = new Regex("SyntheticException|static ContentManager reference has not been set");
        private static readonly Regex Bad = new Regex(@"\b\w*Exception\b(?!Report)");
        private static readonly object Gate = new object();

        internal static void Start() { Application.logMessageReceivedThreaded -= On; Application.logMessageReceivedThreaded += On; }
        internal static void Reset() { lock (Gate) { Count = 0; First = null; Fails = true; } }

        private static void On(string text, string stack, LogType type)
        {
            if (L.Writing || text == null) return;
            if (type != LogType.Exception && !((type == LogType.Error || type == LogType.Assert) && Bad.IsMatch(text))) return;
            if (Noise.IsMatch(text)) return;
            lock (Gate)
            {
                Count++;
                if (First == null) { string s = text.Trim(); int n = s.IndexOf('\n'); if (n > 0 && !Bad.IsMatch(s.Substring(0, n))) s = s.Replace("\r", "").Replace('\n', ' '); else if (n > 0) s = s.Substring(0, n); First = s.Length > 220 ? s.Substring(0, 220) : s; }
            }
        }
    }
}
