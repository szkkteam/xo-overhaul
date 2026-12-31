using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Artitas;
using Common.Content;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.Logging;
using HarmonyLib;
using log4net;
using Newtonsoft.Json.Linq;
using Xenonauts;

namespace XoOverhaul
{
    // One feature of the overhaul. Start may throw: the shell logs it, removes the module's patches and carries on.
    internal interface IModule
    {
        // null = may run; otherwise the reason to stand down (re-checked at every world creation).
        string Blocker(ContentPackState pack);
        // Returns one short status line for the log.
        string Start(string modPath, Harmony harmony);
        void OnWorldCreate(IContentPackLifecycle.Section section, World world);
        void Stop();
    }

    // For modules whose content needs a harmless replacement while they do not run (switched off, or failed).
    internal interface IFallback
    {
        void Fallback(string modPath, IContentPackLifecycle.Section section);
    }

    // The same with the world: for a module that has left something in a saved mission.
    internal interface IWorldFallback
    {
        void Fallback(string modPath, IContentPackLifecycle.Section section, World world);
    }

    // For modules that need content loaded with a screen because nothing in the data names it.
    internal interface IAssets
    {
        IEnumerable<Common.Content.Descriptor> Assets(IContentPackLifecycle.Section section);
    }

    // The only IContentPackLifecycle of the mod. There are no [HarmonyPatch] attributes in this DLL: the loader runs
    // PatchAll before Create, outside our error handling, so every patch is applied by hand inside a module.
    public class Overhaul : IContentPackLifecycle
    {
        internal static readonly ILog Log = GameLogger.GetLogger(typeof(Overhaul));
        internal const string VERSION = "1.24.0";

        // Factories, not instances: a module whose types no longer match the game must not break the others.
        // A new module adds its line here and in modules.json. MustRun = why it cannot be switched off.
        private static readonly (string Name, Func<IModule> Make, string MustRun)[] Factories =
        {
            ("inventory", () => new InventoryModule(), null),
            ("catchup", () => new CatchUp.CatchUpModule(), "a campaign that lacks our new items breaks when one of them is delivered"),
            ("spawnorder", () => new SpawnOrder.SpawnOrderModule(), null),
            ("moreenemies", () => new SpawnOrder.MoreEnemiesModule(), null),
            ("bigsquads", () => new BigSquads.BigSquadsModule(), "with more than 16 soldiers a mission or a shot-down dropship would lose some of them"),
            ("squadsize", () => new BigSquads.SquadSizeModule(), null),
            ("tucost", () => new TuCost.TuCostModule(), null),
            ("enemies", () => new Enemies.EnemiesModule(), null),
            ("bruteik", () => new Enemies.BruteIkModule(), null),
            ("looks", () => new Looks.LooksModule(), null),
            ("caller", () => new Enemies.CallerModule(), null),
            ("mines", () => new Mines.MinesModule(), null),
            ("traumakit", () => new Medic.TraumaKitModule(), null),
            ("mutations", () => new Mutations.MutationsModule(), null),
            ("praetor", () => new Enemies.PraetorModule(), null),
            ("medals", () => new Medals.MedalsModule(), null),
            ("psion", () => new Enemies.PsionModule(), null),
            ("andronx", () => new Enemies.AndronxModule(), null),
            ("facing", () => new Facing.FacingModule(), null),
            ("scale", () => new Looks.ScaleModule(), null),
            ("machines", () => new BigMachines.MachinesModule(), null),
            ("wings", () => new BigWings.WingsModule(), "a fight with more than three aircraft on one side, in our missions or in a save, would crash"),
            ("bigwings", () => new BigWings.BigWingsModule(), null), // after wings
            ("ownplanes", () => new OwnPlanes.OwnPlanesModule(), null),
            ("strikewarn", () => new Strikes.StrikeWarnModule(), "without it nothing marks where a strike will land, so no strike goes off"),
            ("airsupport", () => new Strikes.AirSupportModule(), null), // after strikewarn
            ("rally", () => new Strikes.RallyModule(), null),
            ("locals", () => new Strikes.LocalsModule(), null),
            ("fastturns", () => new FastTurns.FastTurnsModule(), null),
            ("tactics", () => new Tactics.TacticsModule(), null),
            ("opening", () => new Opening.OpeningModule(), null),
            ("aispeed", () => new AiSpeed.AiSpeedModule(), null),
            ("squadmove", () => new SquadMove.SquadMoveModule(), null),
            ("combatlog", () => new CombatLog.CombatLogModule(), null),
            ("options", () => new Options.OptionsModule(), null),
            ("slotguard", () => new SlotGuard.SlotGuardModule(), "armour on a machine without a second weapon slot could close the game"),
        };

        // Off unless modules.json says true, also when the file or the entry is missing.
        private static readonly string[] OptIn = { "fastturns", "tactics", "aispeed" };

        internal static bool CanSwitch(string name) => Factories.Any(f => f.Name == name && f.MustRun == null);

        // Runs, or would run if the player switched it on.
        internal static bool IsThere(string name) => _self?._slots.Any(s => s.Name == name && !s.Failed && (s.Running || Options.Option.All.Any(o => o.Module && o.Key == name))) ?? false;

        private sealed class Slot
        {
            public string Name;
            public IModule Module;
            public Harmony Harmony;
            public bool Running, Failed, Off;
            public string LastBlocker;
        }

        private readonly List<Slot> _slots = new List<Slot>();
        private ContentPackState _pack;
        private string _harmonyId;
        private static Overhaul _self;

        // What could not start, by the names in modules.json, for the message to the player (FailureNotice).
        private static readonly HashSet<string> NotStarted = new HashSet<string>();

        internal static List<string> Failures() => NotStarted.Concat(BigMachines.MachinesModule.All.Where(p => p.Failed && p.FailText.StartsWith("start: ")).Select(p => "machines: " + p.Name)).ToList();

        public void Create(ContentPackState pack, Harmony patcher)
        {
            _self = this;
            _pack = pack;
            _harmonyId = patcher.Id;
            var off = SwitchedOff(pack.path);
            Options.Choices.Begin(pack.path, off); // the player's own switches, from the settings screen
            foreach (var f in Factories)
            {
                var slot = new Slot { Name = f.Name, Off = off.Remove(f.Name) };
                if (slot.Off && f.MustRun != null)
                {
                    slot.Off = false;
                    Log.Error($"[xo] {f.Name}: stays on although modules.json says off, {f.MustRun}");
                }
                try { slot.Module = f.Make(); }
                catch (Exception e) { slot.Failed = true; NotStarted.Add(f.Name); Log.Error($"[xo] {f.Name}: could not be created, skipped: {e}"); }
                _slots.Add(slot);
            }
            if (off.Count > 0) Log.Error($"[xo] modules.json: there is no module {string.Join(", ", off)}");
            Reconsider();
            // Error level on purpose: the release build hides everything below it, and this line proves the DLL is live.
            Log.Error($"[xo] XO Overhaul v{VERSION} loaded ({pack.path}): " +
                      string.Join(", ", _slots.Select(s => s.Name + (s.Running ? " on" : s.Off ? " off (modules.json)" : s.Failed ? " FAILED" : " off"))));
        }

        // assembly/common/modules.json. No file or no entry = on.
        private static HashSet<string> SwitchedOff(string modPath)
        {
            var off = new HashSet<string>(OptIn);
            string file = Path.Combine(modPath, "assembly", "common", "modules.json");
            try
            {
                if (File.Exists(file))
                    foreach (var p in JObject.Parse(File.ReadAllText(file)).Properties().Where(p => p.Name != "_doc"))
                        if ((bool)p.Value) off.Remove(p.Name);
                        else off.Add(p.Name);
            }
            catch (Exception e) { Log.Error($"[xo] modules.json cannot be read, every module is on except {string.Join(", ", OptIn)}: {e.Message}"); return new HashSet<string>(OptIn); }
            return off;
        }

        // Starts modules that may run and stops those that must stand down.
        private void Reconsider()
        {
            foreach (var slot in _slots)
            {
                if (slot.Failed || slot.Off) continue;
                try
                {
                    string blocker = slot.Module.Blocker(_pack);
                    if (blocker != null)
                    {
                        if (slot.Running) StopSlot(slot);
                        if (blocker != slot.LastBlocker) Log.Error($"[xo] {slot.Name}: standing down, {blocker}");
                    }
                    else if (!slot.Running)
                    {
                        // Own Harmony id per module, so one module can be unpatched alone.
                        slot.Harmony = new Harmony(_harmonyId + "#" + slot.Name);
                        string status = slot.Module.Start(_pack.path, slot.Harmony);
                        slot.Running = true;
                        Log.Error($"[xo] {slot.Name}: started, {status}");
                    }
                    slot.LastBlocker = blocker;
                }
                catch (Exception e)
                {
                    slot.Failed = true;
                    NotStarted.Add(slot.Name);
                    Log.Error($"[xo] {slot.Name}: failed to start, skipped: {e}");
                    StopSlot(slot);
                }
            }
        }

        private static void StopSlot(Slot slot)
        {
            slot.Running = false;
            try { slot.Harmony?.UnpatchAll(slot.Harmony.Id); }
            catch (Exception e) { Log.Error($"[xo] {slot.Name}: unpatch failed: {e.Message}"); }
            try { slot.Module?.Stop(); }
            catch (Exception e) { Log.Error($"[xo] {slot.Name}: stop failed: {e.Message}"); }
            slot.Harmony = null;
        }

        public void Destroy()
        {
            foreach (var slot in _slots) if (slot.Running) StopSlot(slot);
            _slots.Clear();
        }

        public void OnWorldCreate(IContentPackLifecycle.Section section, WeakReference<World> world)
        {
            Options.Choices.World(section, Switch);
            Reconsider(); // mods can be switched in the main menu without a restart
            if (!world.TryGetTarget(out var w)) return;
            foreach (var slot in _slots)
            {
                try
                {
                    if (slot.Running) slot.Module.OnWorldCreate(section, w);
                    else if (slot.Module is IFallback module) module.Fallback(_pack.path, section);
                    else if (slot.Module is IWorldFallback other) other.Fallback(_pack.path, section, w);
                }
                catch (Exception e) { NotStarted.Add(slot.Name); Log.Error($"[xo] {slot.Name}: OnWorldCreate({section}) failed: {e}"); }
            }
            try { if (section == IContentPackLifecycle.Section.Strategy && FailureNotice.IsNeeded()) w.RegisterSystem<FailureNotice>(); }
            catch (Exception e) { Log.Error($"[xo] the message about parts that failed cannot be shown: {e}"); }
            TestHooks.Bind(section, w);
        }

        public void OnWorldDispose(IContentPackLifecycle.Section section, WeakReference<World> world)
        {
            if (section == IContentPackLifecycle.Section.GroundCombat) FastTurns.FastTurnsModule.Leave();
            if (world.TryGetTarget(out var w)) BigMachines.Machines.Leave(w);
        }

        public IEnumerable<Common.Content.Descriptor> GetRequiredAssets(IContentPackLifecycle.Section section)
        {
            var all = new List<Common.Content.Descriptor>();
            foreach (var slot in _slots)
            {
                if (!slot.Running || !(slot.Module is IAssets module)) continue;
                try { all.AddRange(module.Assets(section)); }
                catch (Exception e) { Log.Error($"[xo] {slot.Name}: its content for {section} is not loaded: {e}"); }
            }
            return all;
        }

        // For tests: like modules.json, but in the running game. On takes effect with the next screen (Reconsider).
        internal static void Switch(string name, bool on)
        {
            var slot = _self?._slots.FirstOrDefault(s => s.Name == name) ?? throw new ArgumentException("there is no module " + name);
            if (!on && slot.Running) StopSlot(slot);
            slot.Off = !on;
        }

        // A mission takes its soldiers from the campaign before its own world is there: a module switched on in the settings has to run by then (Choices.Launch).
        internal static void Early(string name) { Switch(name, true); _self.Reconsider(); }

        // ---- helpers shared by the modules ----

        private static readonly HashSet<string> Seen = new HashSet<string>();

        // Hot or repeated call sites: the same problem is logged once per session.
        internal static void ErrorOnce(string site, Exception e)
        {
            lock (Seen) { if (!Seen.Add(site + e.GetType().Name + e.Message)) return; }
            Log.Error($"[xo] exception at {site} (vanilla behaviour kept there): {e}");
        }

        // A template of the ground-combat folder, or null while it is not loaded. A mission loads only what it uses and refuses
        // everything else ("STRICT MODE ERROR", docs/code-mods.md): what is not loaded is worn or carried by nobody.
        internal static Template IfLoaded(string path)
        {
            var asset = AssetReference.Asset<Template>(path, GameScreens.GroundCombat);
            return asset.Exists() ? IfLoaded(asset) : throw new FileNotFoundException(path + " is not in the game or the mod");
        }

        // For hot call sites: keep the reference, then this is one look into the game's table.
        internal static Template IfLoaded(AssetReference<Template> asset) =>
            AssetReference.ContentManager.IsLoaded(asset.Descriptor, false) ? asset.Get() : null;

        internal static bool IsPackActive(string uid, string folder)
        {
            foreach (var p in Common.Content.AssetReference.ContentManager.GetConfig().GetAllActiveContentPacks())
            {
                if (p.type != ContentPackType.Mod) continue;
                if (string.Equals(Path.GetFileName(p.path.TrimEnd('/', '\\')), folder, StringComparison.OrdinalIgnoreCase)) return true;
                if (string.Equals(p.UID, uid, StringComparison.OrdinalIgnoreCase)) return true;
            }
            return false;
        }
    }

    internal sealed class InventoryModule : IModule
    {
        public string Blocker(ContentPackState pack) =>
            Overhaul.IsPackActive("28464ed3-0e50-4c6d-be60-79718dbf174b", "xo_inventory")
                ? "the separate mod xo_inventory is active and does the same job (disable it, XO Overhaul contains it)"
                : null;

        public string Start(string modPath, Harmony harmony) => XoInventory.Plugin.Start(modPath, harmony);
        public void OnWorldCreate(IContentPackLifecycle.Section section, World world) { }
        public void Stop() { }
    }
}
