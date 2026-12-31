using System;
using Artitas;
using Artitas.Core.Utils;
using Common;
using Common.DataStructures;
using Common.Util;
using Plugins.Xenonauts.Artitas;
using Xenonauts.Common.Components.Item;

namespace XoAutoTest
{
    /// <summary>The kit of our own units and machines is ordered from the stores of their base, which a mission does not have: during `spawn` it is made on the spot, as for aliens.</summary>
    internal static class SpawnKit
    {
        internal static bool OrderPre(Entity request, ref Either<Entity, Result> __result)
        {
            if (!Tac.Spawning) return true;
            __result = CreateItemRequestStrategy.Default.RequestItem(request); return false;
        }
    }
}
