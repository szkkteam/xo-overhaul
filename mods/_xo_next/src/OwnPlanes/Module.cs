using System.Collections.Generic;
using System.Linq;
using Artitas;
using Common.Content;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using HarmonyLib;

namespace XoOverhaul.OwnPlanes
{
    /// <summary>Own drawings in the fight for the aircraft in planes.json. Without an entry, a picture or this module, a plane flies as its vanilla parent.</summary>
    internal sealed class OwnPlanesModule : IModule, IAssets
    {
        public string Blocker(ContentPackState pack) => null;
        public string Start(string modPath, Harmony h) => PlaneLooks.Start(modPath, h);
        public void OnWorldCreate(IContentPackLifecycle.Section section, World world) { }
        public void Stop() => PlaneLooks.Known = new Dictionary<string, PlaneLook>();
        public IEnumerable<Descriptor> Assets(IContentPackLifecycle.Section section) =>
            section == IContentPackLifecycle.Section.Strategy ? PlaneLooks.Pictures() : Enumerable.Empty<Descriptor>();
    }
}
