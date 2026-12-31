using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Common;
using Common.Content.Lifecycle;

namespace XoOverhaul.Options
{
    // What the player has chosen in the settings screen (OptionsModule shows it, Option lists it, OptionFile keeps it), and when it counts:
    //   combatlog, drawbacks   at once: the window is only hidden; the drawbacks are worked out when a serum is injected
    //   the switches of modules   with the next screen that is loaded (mission, geoscape, a save). Their systems join a mission at its start and
    //                          their hooks run in the middle of a turn, so a running mission keeps what it began with
    //   the others (Value)     at once on the geoscape; a running mission keeps what it began with, or was loaded with
    internal static class Choices
    {
        internal const string TACTICS = Option.TACTICS, FASTTURNS = Option.FASTTURNS, SQUADMOVE = Option.SQUADMOVE, COMBATLOG = Option.COMBATLOG, DRAWBACKS = Option.DRAWBACKS, OPTIONS = "options";

        private static Dictionary<string, int> _mod = new Dictionary<string, int>(); // as the files of the mod have it
        private static readonly Dictionary<string, bool> Due = new Dictionary<string, bool>(); // module switches that wait for the next screen
        private static Dictionary<string, int> _counts = new Dictionary<string, int>();
        private static bool _mission;

        internal static Dictionary<string, int> Now { get; private set; } = new Dictionary<string, int>();
        internal static Dictionary<string, int> Mod => _mod;

        internal static string File => Constants.Folders.Settings() + OptionFile.NAME;

        // What is chosen, whether it counts already or not.
        internal static bool Has(string key) => !Now.TryGetValue(key, out int value) || value > 0;

        // What counts now.
        internal static int Value(string key) => _counts.TryGetValue(key, out int value) ? Option.Of(key).Clamp(value) : Option.Of(key).Standard;
        internal static bool On(string key) => Value(key) > 0;

        // Only what can be switched and is there.
        internal static IEnumerable<Option> Rows() => Option.All.Where(o => o.Module ? Overhaul.CanSwitch(o.Key) : Overhaul.IsThere(o.Needs));

        // At the start of the game, before any module. off = the modules that modules.json switches off; the player's file is written into it.
        internal static void Begin(string modPath, HashSet<string> off)
        {
            try
            {
                var modules = Option.All.Where(o => o.Module && Overhaul.CanSwitch(o.Key)).Select(o => o.Key).ToList();
                _mod = Option.All.Where(o => !o.Module || modules.Contains(o.Key)).ToDictionary(o => o.Key, o => o.Module && off.Contains(o.Key) ? 0 : o.Standard);
                _mod[DRAWBACKS] = OptionFile.Flag(Path.Combine(modPath, "assembly", "common", "mutations.json"), DRAWBACKS, false) ? 1 : 0;
                Now = new Dictionary<string, int>(_mod);
                _counts = new Dictionary<string, int>(_mod);
                Due.Clear();
                if (off.Contains(OPTIONS)) return;
                var player = OptionFile.Read(File, _mod.Keys, out string problem);
                if (problem != null) Overhaul.Log.Error("[xo] options: " + problem);
                Now = OptionFile.Merge(_mod, player);
                _counts = new Dictionary<string, int>(Now);
                OptionFile.Switch(off, Now, modules, COMBATLOG);
            }
            catch (Exception e) { Overhaul.ErrorOnce("options.begin", e); }
        }

        // Before the modules are asked again for a new screen.
        internal static void World(IContentPackLifecycle.Section section, Action<string, bool> set)
        {
            foreach (var p in Due.ToList())
                try { set(p.Key, p.Value); }
                catch (Exception e) { Overhaul.ErrorOnce("options.switch", e); }
            Due.Clear();
            _mission = section == IContentPackLifecycle.Section.GroundCombat;
            _counts = new Dictionary<string, int>(Now);
            Drawbacks();
        }

        // The soldiers are about to be copied into a mission. On: start now. Off waits, the geoscape still needs them, but the hook that copies asks Has.
        internal static void Launch()
        {
            try { if (Due.TryGetValue(Option.MUTATIONS, out bool on) && on) { Overhaul.Early(Option.MUTATIONS); Due.Remove(Option.MUTATIONS); } }
            catch (Exception e) { Overhaul.ErrorOnce("options.launch", e); }
        }

        // Also when the mutations start: their file does not know what the player has chosen.
        internal static void Drawbacks()
        {
            if (Mutations.MutationsModule.Config != null && Now.TryGetValue(DRAWBACKS, out int on)) Mutations.MutationsModule.Config.Drawbacks = on > 0;
        }

        // The player has pressed Apply and kept it.
        internal static void Keep(Dictionary<string, int> chosen)
        {
            if (OptionFile.Same(chosen, Now)) return;
            var changed = chosen.Where(p => !Now.TryGetValue(p.Key, out int was) || was != p.Value).ToList();
            Now = new Dictionary<string, int>(chosen);
            if (!_mission) _counts = new Dictionary<string, int>(Now);
            foreach (var p in changed.Where(p => Option.Of(p.Key).Module && (p.Key != COMBATLOG || p.Value > 0))) Due[p.Key] = p.Value > 0;
            Drawbacks();
            Overhaul.Log.Error("[xo] options: " + string.Join(", ", changed.Select(p => $"{p.Key} {Option.Of(p.Key).Name(p.Value)}")));
            try { OptionFile.Write(File, _mod, Now); }
            catch (Exception e) { Overhaul.Log.Error($"[xo] options: {File} cannot be written, the change counts only until the game ends: {e.Message}"); }
        }
    }
}
