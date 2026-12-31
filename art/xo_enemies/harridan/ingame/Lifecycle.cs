// XO Harridan TEST mod. TEST ONLY: the runtime mesh swap is a test harness to see the Harridan model and the vanilla
// Psyon animations in game. The shipping route for new bodies is open (docs/backlog.md #5). Everything lives in this
// mod so it is easy to drop; xo_devtools is not modified (the "harridan" command is hooked into its console by reflection).
using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Artitas;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.Logging;
using HarmonyLib;
using log4net;
using UnityEngine;

namespace XoHarridanTest
{
    public class HarridanLifecycle : IContentPackLifecycle
    {
        internal static readonly ILog Log = GameLogger.GetLogger(typeof(HarridanLifecycle));
        internal static Harmony Patcher;
        private static GameObject _host;

        internal static void W(string msg) => Log.Warn("[xo_harridan] " + msg);

        public void Create(ContentPackState pack, Harmony patcher)
        {
            Patcher = patcher;
            Patches.Apply(patcher);
            if (_host == null)
            {
                _host = new GameObject("XoHarridanTest");
                UnityEngine.Object.DontDestroyOnLoad(_host);
                _host.AddComponent<HarridanHost>();
            }
            W("loaded (" + pack.path + "): TEST mod. F10 console (xo_devtools) -> 'harridan help'; fallback hotkey Ctrl+Shift+H = 'harridan 2 near passive'");
        }

        public void Destroy()
        {
            if (_host != null) UnityEngine.Object.Destroy(_host);
            _host = null;
            W("Destroy");
        }

        public void OnWorldCreate(IContentPackLifecycle.Section section, WeakReference<World> world)
        {
            if (section == IContentPackLifecycle.Section.GroundCombat) { HarridanState.Passive.Clear(); HarridanState.Spawned.Clear(); }
        }

        public void OnWorldDispose(IContentPackLifecycle.Section section, WeakReference<World> world) { }

        public IEnumerable<Common.Content.Descriptor> GetRequiredAssets(IContentPackLifecycle.Section section)
        {
            return Enumerable.Empty<Common.Content.Descriptor>();
        }
    }

    internal static class HarridanState
    {
        public const string ACTOR_KEY = "harridan";                // strategy Name -> CombatantTemplateKey -> psyon/default/officer/harridan.json
        public const string DISPLAY_NAME = "Harridan (XO test)";    // Name in that GC template
        public static readonly HashSet<Entity> Spawned = new HashSet<Entity>();
        public static readonly HashSet<Entity> Passive = new HashSet<Entity>();
        public static readonly List<Entity> PendingViews = new List<Entity>();

        public static bool IsHarridan(Entity e)
        {
            if (e == null) return false;
            if (Spawned.Contains(e)) return true;
            try { return e.HasName() && e.Name().value != null && e.Name().value.StartsWith("Harridan"); } catch { return false; }
        }
    }

    // Per-frame work outside the game's systems: pending view swaps, the console hook (xo_devtools may load after us),
    // and the fallback hotkey.
    internal class HarridanHost : MonoBehaviour
    {
        private float _nextHookTry;
        private int _hookTries;

        private void Update()
        {
            if (HarridanState.PendingViews.Count > 0)
            {
                Entity[] todo = HarridanState.PendingViews.ToArray();
                HarridanState.PendingViews.Clear();
                foreach (Entity e in todo)
                {
                    try
                    {
                        if (!HarridanState.IsHarridan(e) || !e.HasGameObject() || e.GameObject().value == null) continue;
                        HarridanSkin.Apply(e, e.GameObject().value);
                    }
                    catch (Exception ex) { HarridanLifecycle.W("view swap failed, vanilla Psyon look kept: " + ex); }
                }
            }

            if (!DevConsoleHook.Hooked && _hookTries < 60 && Time.unscaledTime >= _nextHookTry)
            {
                _hookTries++;
                _nextHookTry = Time.unscaledTime + 1f;
                DevConsoleHook.TryHook(_hookTries == 60);
            }

            if (Input.GetKeyDown(KeyCode.H) && (Input.GetKey(KeyCode.LeftControl) || Input.GetKey(KeyCode.RightControl))
                && (Input.GetKey(KeyCode.LeftShift) || Input.GetKey(KeyCode.RightShift)))
                HarridanCommands.Run("harridan 2 near passive");
        }
    }

    // Hooks "harridan ..." into xo_devtools' console without referencing its DLL (cross-mod DLL references are fragile).
    internal static class DevConsoleHook
    {
        public static bool Hooked;
        private static MethodInfo _print;

        public static void TryHook(bool last)
        {
            try
            {
                Type cmds = AccessTools.TypeByName("XoDevTools.Commands");
                MethodInfo exec = cmds != null ? AccessTools.Method(cmds, "Execute", new[] { typeof(string) }) : null;
                if (exec == null)
                {
                    if (last) HarridanLifecycle.W("xo_devtools console not found: use the hotkey Ctrl+Shift+H (spawns 2 near passive)");
                    return;
                }
                Type console = AccessTools.TypeByName("XoDevTools.DevConsole");
                _print = console != null ? AccessTools.Method(console, "Print", new[] { typeof(string) }) : null;
                HarridanLifecycle.Patcher.Patch(exec, prefix: new HarmonyMethod(typeof(DevConsoleHook), nameof(Prefix)));
                Hooked = true;
                HarridanLifecycle.W("hooked into the xo_devtools console (F10): type 'harridan help'");
            }
            catch (Exception ex)
            {
                Hooked = true; // don't retry a broken hook every second
                HarridanLifecycle.W("console hook failed: " + ex.Message + " (hotkey Ctrl+Shift+H still works)");
            }
        }

        public static bool Prefix(string line)
        {
            if (line == null) return true;
            string t = line.TrimStart();
            if (!t.StartsWith("harridan", StringComparison.OrdinalIgnoreCase)) return true;
            HarridanCommands.Run(t);
            return false;
        }

        public static void Print(string msg)
        {
            try { _print?.Invoke(null, new object[] { msg }); } catch { }
        }
    }
}
