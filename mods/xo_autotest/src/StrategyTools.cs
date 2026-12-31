using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Artitas;
using Artitas.Components;
using Artitas.Core.Utils;
using Common.Content;
using Common.Mechanics.Factions;
using HarmonyLib;
using Xenonauts;
using Xenonauts.Common;
using Xenonauts.Common.Components.Item;
using Xenonauts.Common.GlobalVariables;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Factories;
using Xenonauts.Strategy.Systems;
using Xenonauts.Strategy.Utils;

namespace XoAutoTest
{
    /// <summary>Common strategy operations for modules and commands.</summary>
    public static class StrategyTools
    {
        private static List<AssetReference<Template>> _items;
        public static List<AssetReference<Template>> ItemRefs() =>
            _items ?? (_items = AssetReference.Directory<Template>("item", default, SearchOption.AllDirectories, GameScreens.Strategy).ToList());

        /// <summary>Path of a template file relative to its root, or null.</summary>
        public static string RelPath(IReference<Template> r)
        {
            try { return (r as AssetReference<Template>)?.Descriptor.AsAssetDescriptor().GetRelativePath(); } catch { return null; }
        }
        public static string Stem(IReference<Template> r) { var p = RelPath(r); return p == null ? null : Path.GetFileNameWithoutExtension(p); }

        /// <summary>Item template by exact file stem ("alloys"), else null.</summary>
        public static AssetReference<Template> ItemRef(string stem) => ItemRefs().FirstOrDefault(r => string.Equals(Stem(r), stem, StringComparison.OrdinalIgnoreCase));

        /// <summary>By exact file stem, else by regex over the path.</summary>
        public static AssetReference<Template> FindItem(string what)
        {
            var re = Commands.Rx(what);
            return ItemRef(what) ?? ItemRefs().FirstOrDefault(r => re.IsMatch((RelPath(r) ?? "").Replace('\\', '/'))) ?? throw new UsageException("no item matches " + what);
        }

        public static void Give(World w, Entity site, IReference<Template> item, int n)
            => site.DeltaItem(w.FindTagged<CampaignTag>(), MainBaseSlots.Stores(), item, n);

        public static void Hire(World w, Entity site, DivisionTypeComponent.Type t, int n)
        {
            Entity pool = w.GetSystem<HiringPoolSystem>().GetHiringPool(Game.Player(w), t);
            var can = w.GetSystem<PersonnelManagementSystem>().CanHire(pool, n, site, ignoreCost: true);
            if (can.Failed) L.Warn("STRATEGY", "hire: game says no (" + can + "), hiring anyway");
            w.HandleEvent(HirePersonnelCommand.FromPoolGeneric(site, pool, n, replace: true, ignoreCost: true, delayed: false));
        }

        public static int CompleteBuildings(World w)
        {
            int n = 0;
            foreach (Entity e in w.FindAllEntitiesMatching(StrategyArchetypes.Building).ToList())
                if (e.IsInBuildingStateMachine(BuildingStateMachineComponent.States.Constructing)) { e.ProgressPointsToMaximum(); n++; }
            return n;
        }

        public static void CompleteProjects(World w) => AccessTools.Method(typeof(ProjectSystem), "CompleteCurrentProjects").Invoke(w.GetSystem<ProjectSystem>(), null);

        public static string VarName(Entity e)
        {
            try { var s = Stem(e.TemplateReference().value as AssetReference<Template>); if (s != null) return s; } catch { }
            return e.Name()?.value ?? ("#" + e.ID);
        }
        public static Entity FindVar(World w, string name) => w.GetSystem<GlobalVariableSystem>().All().FirstOrDefault(e => string.Equals(VarName(e), name, StringComparison.OrdinalIgnoreCase));
        public static string VarValue(Entity e) => e.HasFloat() ? "Float=" + e.Float().value : e.HasBool() ? "Bool=" + e.Bool().value
            : e.HasDoomsdayCounter() ? "DoomsdayCounter=" + e.DoomsdayCounter().Value : e.HasTimeSpan() ? "TimeSpan=" + e.TimeSpan().value : "(other type)";
        public static bool SetFloat(World w, string name, float v)
        {
            Entity e = FindVar(w, name);
            if (e == null || !e.HasFloat()) return false;
            e.DeltaFloat(v - e.Float().value); return true;
        }

        /// <summary>Place the first base from code at the first legal spot. Returns the base or null.</summary>
        public static Entity PlaceFirstBase(World w, string name)
        {
            var bs = w.GetSystem<GeoBaseSystem>(); var ps = w.GetSystem<GeoscapePositioningSystem>();
            var r = Xenonauts.Strategy.StrategyConstants.GEOSCAPE_TORUS_PLAYABLE_BOUNDS;
            float width = r.width / 3f;
            string last = "";
            for (int yi = 0; yi < 14; yi++)
                for (int xi = 0; xi < 40; xi++)
                {
                    // the middle copy of the wrapped map, northern band first
                    var pos = new UnityEngine.Vector2(r.xMin + width + width * (xi + 0.5f) / 40f, r.yMax - r.height * (yi + 2.5f) / 17f);
                    var can = bs.CanBuildGeoBaseHere(pos, false);
                    if (!can.Succeeded) { last = can.ToString(); continue; }
                    float cost = ps.GetGeoBaseBuildCost(pos);
                    Game.Player(w).DeltaCash(-cost);
                    int number = bs.GetAllGeoBases().Count();
                    Entity b = bs.BuildGeoBase(name, pos);
                    w.QueueEvent(new Xenonauts.Strategy.Events.BaseConstructionReport(number, b));
                    L.Info("STRATEGY", "base '" + name + "' at " + pos + " region " + ps.GetRegion(pos) + " cost " + cost);
                    return b;
                }
            L.Fail("STRATEGY", "no legal base position, last reason: " + last);
            return null;
        }
    }
}
