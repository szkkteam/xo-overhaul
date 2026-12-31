using Common.FSM.Systems;
using Common.FSM.Components;

namespace XoOverhaul
{
    internal static class ScreenState
    {
        // Never read StateMachine.State of a screen system in a frame handler. While a mission or a save loads, the game takes the state away for a
        // while ("[FSM state-loss:inaccessible]" in every log), and FSMSystem.StateAccessor then throws. False = there is no state now.
        internal static bool TryState<TState, TTrigger, TComponent>(this FSMSystem<TState, TTrigger, TComponent> screen, out TState state) where TComponent : FSMStateComponent<TState>, new()
        {
            state = default;
            var entity = screen?.GetStateEntity();
            var component = entity == null ? null : entity.Get<TComponent>();
            if (component == null) return false;
            state = component.state;
            return true;
        }
    }
}
