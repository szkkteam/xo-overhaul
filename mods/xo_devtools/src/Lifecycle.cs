using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.Logging;
using HarmonyLib;
using log4net;
using UnityEngine;

namespace XoDevTools
{
    // Found by ContentPackState.Patch (every IContentPackLifecycle in every DLL under the mod folder).
    // Harmony attributes in this DLL are already applied (PatchAll) before Create runs.
    public class DevToolsLifecycle : IContentPackLifecycle
    {
        internal static readonly ILog Log = GameLogger.GetLogger(typeof(DevToolsLifecycle));
        private static GameObject _host;

        public void Create(ContentPackState pack, Harmony patcher)
        {
            if (_host == null)
            {
                _host = new GameObject("XoDevTools");
                UnityEngine.Object.DontDestroyOnLoad(_host);
                _host.AddComponent<DevConsole>();
            }
            // Error level so it shows at every log level; the per-command lines use Warn.
            Log.Error("[xo_devtools] loaded (" + pack.path + "): press " + DevConsole.HOTKEY + " in the geoscape or in ground combat to open the dev console");
        }

        public void Destroy()
        {
            DevState.God = false;
            if (_host != null) UnityEngine.Object.Destroy(_host);
            _host = null;
            Log.Warn("[xo_devtools] Destroy");
        }

        public void OnWorldCreate(IContentPackLifecycle.Section section, WeakReference<World> world)
        {
            if (section == IContentPackLifecycle.Section.GroundCombat) DevState.God = false; // never carry god mode into a new mission silently
        }

        public void OnWorldDispose(IContentPackLifecycle.Section section, WeakReference<World> world) { }

        public IEnumerable<Common.Content.Descriptor> GetRequiredAssets(IContentPackLifecycle.Section section)
        {
            return Enumerable.Empty<Common.Content.Descriptor>();
        }
    }

    internal static class DevState
    {
        public static bool God;
        public static readonly HashSet<Entity> Protected = new HashSet<Entity>();
        public static bool BlockGameInput;
    }
}
