using System;
using Artitas;
using Common.Boards;
using HarmonyLib;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.AI.Layers;
using Xenonauts.GroundCombat.Boards.Natures;

namespace XoOverhaul.AiSpeed
{
    // HazardPathLayer looks at every way a unit could walk and adds up the fire, gas and smoke on it. Where none of it is within reach every sum is 0, and
    // the whole search (a sixth of the thinking, log of 2026-12-23) only says which tiles he reaches, which the pick asks for by itself.
    // Other than the game: a tile he cannot pay for may have 0 instead of 100 and the other way round. Nobody can choose it.
    public static class NoHazard
    {
        internal static readonly Part Part = new Part("noHazard");
        private static readonly AccessTools.FieldRef<HazardPathLayer, Address> At = AccessTools.FieldRefAccess<HazardPathLayer, Address>("previousAddress");
        private const float UNREACHED = 100;

        public static bool Fill(HazardPathLayer __instance, Entity actor, HazardLayer hazardLayer) => Part.Run(__instance, () => Fast(__instance, actor, hazardLayer));

        // A tile only one of the two has reached counts if he can pay for the way there: then he could choose it.
        public static void Compare(HazardPathLayer __instance, Entity actor)
        {
            if (!Part.Compares) return;
            var costs = __instance.System.FindLayer<TUCostLayer>();
            if (costs.IfNeedToUpdate(actor)) costs.CalculateTUCostForTiles(actor);
            Count(__instance, costs, actor.TimeUnits().Value);
        }

        private static void Count(HazardPathLayer layer, TUCostLayer costs, float timeUnits) =>
            Part.Compare(layer, (f, i, ours, game) => ours != UNREACHED && game != UNREACHED || costs.Data[f].Matrix[i] >= 0 && costs.Data[f].Matrix[i] <= timeUnits);

        private static bool Fast(HazardPathLayer layer, Entity actor, HazardLayer hazard)
        {
            Address at = actor.Address().value;
            if (At(layer).Equals(at)) return false; // the game has nothing to do either
            var param = layer.Board.BoardParam;
            int far = (int)Math.Ceiling(actor.TimeUnits().Value / GroundCombatConstants.TIME_UNIT_CARDINAL_MOVEMENT); // farther he comes in no direction
            int x0 = BoardParam.SlotsToTiles(at.i), y0 = BoardParam.SlotsToTiles(at.j), width = param.widthInTiles;
            int left = Math.Max(0, x0 - far), right = Math.Min(width - 1, x0 + far), top = Math.Max(0, y0 - far), bottom = Math.Min(param.depthInTiles - 1, y0 + far);
            var paths = layer.Board.AccessRawNatureCacheSegment<Pathing>();
            for (int f = 0; f < param.floors; f++)
            {
                float[] burns = hazard.Data[f].Matrix;
                for (int y = top; y <= bottom; y++) for (int x = left; x <= right; x++) if (burns[y * width + x] != 0 || (paths[param.TileIndexToSlot(param.GetTileIndex(f, x, y))] & (int)Pathing.Teleporter) != 0) return false; // a teleporter costs nothing and leads out of these limits
            }
            for (int f = 0; f < param.floors; f++)
            {
                layer.Data[f].Reset(UNREACHED);
                float[] ways = layer.Data[f].Matrix;
                for (int y = top; y <= bottom; y++) for (int x = left; x <= right; x++) ways[y * width + x] = 0;
            }
            if (!Part.Check) At(layer) = at; // else the game would find its work done already
            return true;
        }
    }
}
