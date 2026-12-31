using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Artitas;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using HarmonyLib;
using Newtonsoft.Json.Linq;

namespace XoOverhaul.BigMachines
{
    // Units on 3x3 tiles that carry soldiers. One module of the mod, made of parts; a part that throws switches itself off
    // and the others go on. This folder uses nothing of the mod but IModule, IWorldFallback and Overhaul.Log, and nothing
    // in it is there only for a test.
    internal sealed class MachinesModule : IModule, IWorldFallback
    {
        internal static MachineConfig Config;
        internal static SizeModule Size;
        internal static ArrivalModule Arrival;
        internal static PuppetModule Puppet;
        internal static RidersModule Riders;
        internal static SightModule Sight;
        internal static TurretModule Turret;
        internal static HudModule Hud;
        internal static readonly List<Part> All = new List<Part>();

        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            Make(modPath);
            foreach (var part in All) if (Config.PartOn(part.Name)) part.Boot(harmony.Id);
            return State();
        }

        private static void Make(string modPath)
        {
            Config = new MachineConfig(modPath);
            All.Clear();
            All.Add(Size = new SizeModule());
            All.Add(Arrival = new ArrivalModule());
            All.Add(Puppet = new PuppetModule());
            All.Add(Riders = new RidersModule());
            All.Add(Sight = new SightModule());
            All.Add(Turret = new TurretModule());
            All.Add(Hud = new HudModule());
        }

        internal static string State() => string.Join(", ", All.Select(p => p.Name + (p.Live ? " on" : p.Failed ? " FAILED" : " off"))) + (Trouble == null ? "" : ", BUT IN THIS MISSION NOTHING RUNS: " + Trouble);

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world)
        {
            if (section != IContentPackLifecycle.Section.GroundCombat) return;
            Enter(world);
            foreach (var part in All) if (part.Live) part.OnMission(world);
        }

        // Why nothing of this module runs in the present mission. Null = it runs.
        internal static string Trouble { get; private set; }

        private static void Enter(World world)
        {
            Machines.Enter(world);
            Trouble = "the systems were not registered";
            try
            {
                world.RegisterSystem<MachineLoadSystem>();
                world.RegisterSystem<MachineSystem>();
                Trouble = null;
            }
            catch (Exception e) { Trouble = $"the systems could not start: {(e.InnerException ?? e).Message}"; throw; }
        }

        // Switched off or broken: the parts are there but off, so all that the system still does is to let out the riders
        // of a saved mission (the game itself never puts a hidden, healthy soldier back on the map) and to make the machines
        // as small as any other vehicle, so that they can be driven.
        public void Fallback(string modPath, IContentPackLifecycle.Section section, World world)
        {
            if (section != IContentPackLifecycle.Section.GroundCombat) return;
            Make(modPath);
            Enter(world);
        }

        // The parts have Harmony ids of their own.
        public void Stop()
        {
            foreach (var part in All) if (part.On) part.Stop();
            Machines.Enter(null);
            Trouble = null;
        }
    }

    internal abstract class Part
    {
        public abstract string Name { get; }
        public bool On { get; private set; }   // started
        public bool Failed { get; private set; }
        public bool Live => On && !Failed;
        public string FailText { get; private set; }

        private Harmony _harmony;
        private bool _unpatch;
        private readonly HashSet<string> _said = new HashSet<string>();

        protected abstract string Start(Harmony harmony);
        public virtual void OnMission(World world) { }
        public virtual void Tick(World world) { }    // four times a second in a mission that is ready
        protected virtual void OnFail(World world) { }

        public void Boot(string harmonyId)
        {
            _harmony = new Harmony(harmonyId + "#" + Name);
            try
            {
                string text = Start(_harmony);
                On = true;
                Say("ready, " + text);
            }
            catch (Exception e) { On = true; Fail("start", e); Clean(); }
        }

        // Error level on purpose: the release build hides everything below it.
        public void Say(string text) => Overhaul.Log.Error($"[xobig] {Name}: {text}");
        public void SayOnce(string key, string text) { if (_said.Add(key)) Say(text); }

        // Hooks return at once from now on. The patches come off at the next tick, not while one of them runs.
        public void Fail(string site, Exception e)
        {
            if (Failed) return;
            Failed = true;
            _unpatch = true;
            FailText = $"{site}: {e.GetType().Name}: {e.Message}";
            Overhaul.Log.Error($"[xobig] {Name}: FAILED at {site}, this part is now off: {e}");
            try { OnFail(Machines.World); }
            catch (Exception x) { Overhaul.Log.Error($"[xobig] {Name}: clean-up after the failure failed too: {x}"); }
        }

        public void Clean()
        {
            if (!_unpatch) return;
            _unpatch = false;
            try { _harmony?.UnpatchAll(_harmony.Id); }
            catch (Exception e) { Overhaul.Log.Error($"[xobig] {Name}: unpatch failed: {e.Message}"); }
        }

        public void Stop() { On = false; _unpatch = true; Clean(); }

        protected static System.Reflection.MethodInfo Method(Type type, string name, Type[] args = null) =>
            AccessTools.DeclaredMethod(type, name, args) ?? throw new MissingMethodException(type.FullName, name);
    }

    // assembly/common/machines.json
    internal sealed class MachineConfig
    {
        private readonly JObject _json;
        public MachineConfig(string modPath)
        {
            string file = Path.Combine(modPath, "assembly", "common", "machines.json");
            try { _json = JObject.Parse(File.ReadAllText(file)); }
            catch (Exception e) { _json = new JObject(); Overhaul.Log.Error($"[xobig] machines.json cannot be read, defaults are used: {e.Message}"); }
        }
        public bool PartOn(string name) => (bool?)_json["parts"]?[name] ?? true;
        public float Number(string name, float normal) => (float?)_json[name] ?? normal;
        public JObject Object(string name) => _json[name] as JObject;

        // One kind of machine. In a mission it is known by the ArmorID of its armour, which all its platings share. While the
        // module 'looks' is off that is a vanilla one, then its rank decides (each kind has a rank of its own, for the size).
        internal sealed class Hull { public string Id, Armour, Rank, Model; public int Seats; }

        private List<Hull> _hulls;
        private readonly Hull _other = new Hull { Id = "other", Model = "box", Seats = 0 }; // a big unit that nobody has described

        internal List<Hull> Hulls => _hulls ?? (_hulls = Object("hulls")?.Properties().Where(p => p.Value is JObject).Select(p => new Hull
        {
            Id = p.Name, Armour = (string)p.Value["armour"] ?? "", Rank = (string)p.Value["rank"] ?? "", Model = (string)p.Value["model"] ?? "box", Seats = (int?)p.Value["seats"] ?? 0,
        }).ToList() ?? new List<Hull>());

        internal Hull HullOf(Entity machine)
        {
            var armour = machine.Wearing()?.Value;
            string id = armour != null && armour.HasArmorIdentifier() ? armour.ArmorIdentifier().value : "";
            string rank = machine.HasRank() ? machine.Rank().value : "";
            return Hulls.FirstOrDefault(h => h.Armour != "" && string.Equals(h.Armour, id, StringComparison.OrdinalIgnoreCase))
                ?? Hulls.FirstOrDefault(h => h.Rank != "" && string.Equals(h.Rank, rank, StringComparison.OrdinalIgnoreCase)) ?? Hulls.FirstOrDefault(h => h.Id == "other") ?? _other;
        }
    }
}
