using System;
using Artitas;
using Artitas.Components;
using Artitas.Events;
using Artitas.Systems;
using Artitas.Utils;
using Common.FSM.Systems;
using UnityEngine;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Events;

namespace XoOverhaul.BigMachines
{
    // The ears and the clock of the parts in a mission.
    public class MachineSystem : EventSystem
    {
        private float _next;

        // Everybody is on the map, nobody has looked round yet.
        [Subscriber(Priority = 1000)]
        public void OnMissionBegin(PhaseStepReport<GCPhases.GameBegin, Steps.End> report)
        {
            report.AddPromise(() =>
            {
                try
                {
                    RidersModule.ForgetMission();
                    Machines.Rescan();
                    MachinesModule.Arrival.Settle();
                }
                catch (Exception e) { Overhaul.ErrorOnce("machines.begin", e); }
                Machines.Ready = true;
            });
        }

        // After the game has given everybody his sight back; MachineLoadSystem comes before that.
        [Subscriber(Priority = -1000)]
        public void OnLoaded(PhaseStepReport<GCPhases.Load, Steps.End> report)
        {
            report.AddPromise(() =>
            {
                try
                {
                    Machines.Rescan();
                    MachinesModule.Riders.Loaded();
                }
                catch (Exception e) { Overhaul.ErrorOnce("machines.load", e); }
                Machines.Ready = true;
            });
        }

        // Not before one of the two above: half a mission looks like one without machines, and riders like orphans.
        [Subscriber]
        public void OnFrame(DeltaTimeEvent report)
        {
            foreach (var part in MachinesModule.All) part.Clean();
            if (!Machines.Ready || Machines.Board == null || Time.unscaledTime < _next) return;
            _next = Time.unscaledTime + 0.25f;
            try { Machines.Rescan(); }
            catch (Exception e) { Overhaul.ErrorOnce("machines.rescan", e); return; }
            foreach (var part in MachinesModule.All)
            {
                if (!part.Live) continue;
                try { part.Tick(World); }
                catch (Exception e) { part.Fail("tick", e); }
            }
            // Whatever breaks: nobody stays locked in, and a machine that cannot drive on nine tiles drives on one.
            bool size = MachinesModule.Size.Live;
            if (size && MachinesModule.Riders.Live && MachinesModule.Hud.Live) return;
            try
            {
                RidersModule.Rescue();
                if (!size) Machines.Shrink();
            }
            catch (Exception e) { Overhaul.ErrorOnce("machines.rescue", e); }
        }

        [Subscriber]
        public void OnMoving(MovingToReport report) => MachinesModule.Size.Crush(report);

        [Subscriber]
        public void OnMoved(MovedToReport report)
        {
            MachinesModule.Size.Arrived(report);
            MachinesModule.Riders.Follow(report.Actor);
        }

        // After the step in which the game fills up the time units.
        [Subscriber]
        public void OnTurnReady(PhaseStepReport<GCPhases.TurnBegin, Steps.End> report)
        {
            report.AddPromise(() => MachinesModule.Riders.NewTurn());
        }
    }

    // The game allows one method per kind of event in a system and refuses the whole system otherwise. This needs the same
    // event as MachineSystem.OnLoaded, only earlier, so it is a system of its own.
    public class MachineLoadSystem : EventSystem
    {
        // Before the game gives everybody his sight back: riders must not get theirs.
        [Subscriber(Priority = 1000)]
        public void OnLoading(PhaseStepReport<GCPhases.Load, Steps.End> report)
        {
            report.AddPromise(() =>
            {
                try { RidersModule.MarkInside(); }
                catch (Exception e) { Overhaul.ErrorOnce("machines.loading", e); }
            });
        }
    }
}
