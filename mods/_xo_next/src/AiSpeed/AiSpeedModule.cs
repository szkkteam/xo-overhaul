using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Artitas;
using Common.Boards;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using HarmonyLib;
using Newtonsoft.Json.Linq;
using Xenonauts.GroundCombat.AI.Algorithms.FieldOfView;
using Xenonauts.GroundCombat.AI.Layers;
using Xenonauts.GroundCombat.Boards.Natures;

namespace XoOverhaul.AiSpeed
{
    // Shorter thinking for every unit the computer plays, with the same results: each part gives the game's own values, only sooner (Part.cs, aispeed.json).
    // Off unless modules.json says true, until it is measured.
    internal sealed class AiSpeedModule : IModule
    {
        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            var parts = JObject.Parse(File.ReadAllText(Path.Combine(modPath, "assembly", "common", "aispeed.json")));
            bool On(Part part) => (bool?)parts[part.Name] ?? false;
            void Hook(Type type, string name, Type own, string before, string after) =>
                harmony.Patch(AccessTools.DeclaredMethod(type, name) ?? throw new MissingMethodException(type.Name, name), prefix: new HarmonyMethod(own, before), postfix: new HarmonyMethod(own, after));
            if (On(Sightlines.Part)) Hook(typeof(VisibilityLayer), "UpdateVisibility", typeof(Sightlines), nameof(Sightlines.Fill), nameof(Sightlines.Compare));
            if (On(Distances.Part))
            {
                Hook(typeof(GroupDistanceLayer), nameof(GroupDistanceLayer.CalculateUnitDistance), typeof(Distances), nameof(Distances.Group), nameof(Distances.GroupDone));
                Hook(typeof(UnitDistanceLayer), nameof(UnitDistanceLayer.UpdateUnitDistanceValues), typeof(Distances), nameof(Distances.Unit), nameof(Distances.UnitDone));
            }
            if (On(HazardWays.Part)) harmony.Patch(HazardWays.Goal(), transpiler: new HarmonyMethod(typeof(HazardWays), nameof(HazardWays.Look)));
            if (On(NoHazard.Part)) Hook(typeof(HazardPathLayer), "UpdateHazardPath", typeof(NoHazard), nameof(NoHazard.Fill), nameof(NoHazard.Compare));
            return "faster: " + string.Join(", ", Part.All.Where(On).Select(p => p.Name).DefaultIfEmpty("nothing"));
        }

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world) => Forget();

        public void Stop() => Forget();

        private static void Forget() { Sightlines.Forget(); Distances.Forget(); HazardWays.Forget(); }
    }

    // The game counts for every unit again how far each tile of the map can see, although that depends on the walls only.
    public static class Sightlines
    {
        internal static readonly Part Part = new Part("sight");
        private static readonly AccessTools.FieldRef<VisibilityLayer, IFieldOfView> Fov = AccessTools.FieldRefAccess<VisibilityLayer, IFieldOfView>("_fow");
        private static readonly AccessTools.FieldRef<VisibilityLayer, int> Cell = AccessTools.FieldRefAccess<VisibilityLayer, int>("_visibilityCell");
        private static readonly AccessTools.FieldRef<VisibilityLayer, BlockedKnowledgeLayer> Blocked = AccessTools.FieldRefAccess<VisibilityLayer, BlockedKnowledgeLayer>("_blocked");

        private static Board _board;
        private static VisibilityCache _cache;

        internal static void Forget() { _board = null; _cache = null; }

        internal static string Told => $"{Part.Told}; {_cache?.Counted ?? 0} of {_cache?.Asked ?? 0} tiles counted, {_cache?.Dropped ?? 0} thrown away";

        public static bool Fill(VisibilityLayer __instance) => Part.Run(__instance, () => { Fast(__instance); return true; });

        public static void Compare(VisibilityLayer __instance) => Part.Compare(__instance);

        // UpdateVisibility line by line, only the count of a tile comes from the cache.
        private static void Fast(VisibilityLayer layer)
        {
            var board = layer.Board;
            var param = board.BoardParam;
            var sight = board.AccessRawNatureCacheSegment<Sight>();
            var floors = board.AccessRawNatureCacheSegment<Layer>();
            var blocked = Blocked(layer).Data;
            if (!ReferenceEquals(board, _board) || _cache == null || !_cache.Fits(param.width, param.depth)) { _cache = new VisibilityCache(param.width, param.depth); _board = board; }
            _cache.Walls(slot => (sight[slot] & (int)Sight.WallOpaque) != 0);

            var fov = Fov(layer);
            Func<int, int, int> count = (x, y) =>
            {
                Cell(layer) = 0;
                fov.Compute(new Address(0, 2 * x + 1, 2 * y + 1, param), VisibilityCache.RANGE);
                return Cell(layer);
            };
            for (int f = 0; f < param.floors; f++)
            {
                var map = layer.Data[f];
                map.Reset(-1f); // ExcludeFromRangeValue of this layer
                for (int y = 0; y < param.depthInTiles; y++)
                    for (int x = 0; x < param.widthInTiles; x++)
                        if ((floors[f * param.slotsPerFloor + (2 * y + 1) * param.width + 2 * x + 1] & (int)Layer.Floor) != 0 && blocked[f][x, y] != BlockedKnowledgeLayer.IMPASSABLE)
                            map[x, y] = _cache.Cells(x, y, count);
            }
        }
    }
}
