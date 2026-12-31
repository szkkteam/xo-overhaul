using System;
using System.Linq;
using Artitas;
using Artitas.Core.Utils;
using Artitas.Utils;
using Common.Mechanics.Factions;
using Common.Screens;
using Xenonauts.Strategy.Components.MainBase;
using Common.Systems;
using Xenonauts;
using Xenonauts.GroundCombat;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Factories;
using Xenonauts.Strategy.Systems;
using Xenonauts.UI;

namespace XoAutoTest
{
    /// <summary>Where are we: screen, world, player, clock. Safe to call from anywhere (OnGUI, coroutines, patches).</summary>
    public static class Game
    {
        public static XenonautsMain Main => XenonautsMain.Instance;

        /// <summary>The live world, or null. (CurrentWorld is only set inside a screen's update, so fall back to LastKnownWorld.)</summary>
        public static World World
        {
            get
            {
                try
                {
                    IGameMain gm = GlobalGameMain.Instance;
                    if (gm == null || Main == null || Main.ScreenManager == null) return null;
                    var w = gm.CurrentWorld.IfNone(() => gm.LastKnownWorld);
                    return w.IsSet ? w.Value : null;
                }
                catch { return null; }
            }
        }

        public static bool IsStrategy(World w) => w != null && w.HasSystem<ProjectSystem>();
        public static bool IsTactical(World w) => w != null && w.HasSystem<DamageSystem>();
        public static bool InStrategy => IsStrategy(World);
        public static bool InTactical => IsTactical(World);

        public static GameScreens Screen { get { try { return Main.ScreenManager.CurrentScreen; } catch { return GameScreens.Loading; } } }
        public static bool Transitioning { get { try { return Main.ScreenManager.IsTransitioning; } catch { return true; } } }

        /// <summary>The player's side in either world.</summary>
        public static Entity Player(World w) => w.GetPlayer(XenonautsConstants.Players.XENONAUT);

        /// <summary>The geoscape clock (strategy), or the initial date.</summary>
        public static DateTime Now(World w)
        {
            try { var c = w.FindTagged<GeoscapeClockTag>(); if (c != null) return c.GeoscapeDateTime(); } catch { }
            return XenonautsConstants.INITIAL_DATE;
        }

        public static StrategyUIStates? StrategyUi(World w)
        {
            try { return w?.GetSystem<StrategyUISystem>()?.StateMachine.State; } catch { return null; }
        }
        public static GroundCombatUIState? TacticalUi(World w)
        {
            try { return w?.GetSystem<GroundCombatUIStateSystem>()?.StateMachine.State; } catch { return null; }
        }

        /// <summary>True when the current tactical world was loaded from a save (not started from strategy).</summary>
        public static bool TacticalFromSave { get; internal set; }
        /// <summary>Player turns started in the current mission (1 = first turn).</summary>
        public static int PlayerTurn { get; internal set; }
        /// <summary>The mission has ended (MissionEndReport seen).</summary>
        public static bool MissionOver { get; internal set; }

        /// <summary>The strategy screen is up and the modules' OnStrategy has run.</summary>
        public static bool StrategyEntered { get; internal set; }

        /// <summary>First living base owned by the player, or null.</summary>
        public static Entity FirstBase(World w)
        {
            Entity me = Player(w);
            var bases = w.GetSystem<GeoBaseSystem>().GetAliveGeoBases().ToList();
            return bases.FirstOrDefault(e => e.HasOwner() && e.Owner().Value == me) ?? bases.FirstOrDefault();
        }
    }
}
