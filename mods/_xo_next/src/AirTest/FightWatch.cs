using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using Artitas;
using Artitas.Systems;
using Artitas.Utils;
using Common.Mechanics.Factions;
using UnityEngine;
using Xenonauts;
using Xenonauts.AirCombat;
using Xenonauts.AirCombat.Core;
using Xenonauts.AirCombat.Factories;
using Xenonauts.Common;
using Xenonauts.Strategy.Components;

namespace XoOverhaul.AirTest
{
    /// <summary>Measures a fight by hand while it runs, in seconds of the fight's own clock (pause and fast forward taken out). Kept until the next fight begins.</summary>
    public sealed class FightWatch : EventSystem
    {
        internal sealed class Plane
        {
            public string Name, Side, Order; public float Max, Harm, Spent, HalfTurn = float.MaxValue, Behind, FirstHit = -1, Lost = -1; public bool Commanded;
            internal float Health = -1, Rounds, Yaw, Sum; internal bool Alive = true;
            internal readonly List<(float T, float Sum)> Way = new List<(float, float)>();
        }

        private const float EVERY = 0.05f, LONGEST = 30;
        private static Dictionary<Entity, Plane> _planes = new Dictionary<Entity, Plane>();
        private static float _clock;
        private float _next;

        public override void OnInitialize() { base.OnInitialize(); _planes = new Dictionary<Entity, Plane>(); _clock = 0; _kept = null; }

        internal static IEnumerable<Plane> Of(string side) => side == "alien" || side == "xenonaut" ? _planes.Values.Where(p => p.Side == side) : throw new InvalidOperationException("xenonaut or alien");
        internal static int Count(string what, string side) => Of(side).Count(p => what == "turn" ? p.HalfTurn < float.MaxValue : what == "behind" ? p.Behind > 0.5f : what == "lost" ? p.Lost >= 0 && !p.Commanded : throw new InvalidOperationException("turn, behind or lost"));
        /// <summary>A command changes this plane's health now, so the next loss is not the enemy's.</summary>
        internal static void Touched(Entity plane) { if (Equals(_kept, plane)) _kept = null; if (_planes.TryGetValue(plane, out var p)) { p.Health = -1; p.Commanded = true; } }

        private static Entity _kept;
        /// <summary>This plane is repaired whenever it is half down, until a command changes its health: the pictures need it alive.</summary>
        internal static void Keep(Entity plane) => _kept = plane;

        /// <summary>What a command told this plane, for the report.</summary>
        internal static void Told(Entity plane, string order) { if (_planes.TryGetValue(plane, out var p)) p.Order = order; }

        private static string S(float x) => x.ToString("0.0", CultureInfo.InvariantCulture);
        internal static List<string> Lines()
        {
            var l = new List<string> { $"measured over {S(_clock)} s of fight:" };
            foreach (var p in _planes.Values.OrderBy(p => p.Side))
            {
                string s = $"  {p.Side} {p.Name}{(p.Order != null ? " (" + p.Order + ")" : "")}: half turn {(p.HalfTurn < float.MaxValue ? S(p.HalfTurn) + " s" : "none")}, behind an enemy {S(p.Behind)} s, rounds {p.Spent:0}, damage taken {p.Harm:0} of {p.Max:0}";
                if (p.FirstHit >= 0) s += $", first hit at {S(p.FirstHit)} s";
                if (p.Lost >= 0) s += p.Commanded ? $", ended by command at {S(p.Lost)} s" : $", lost at {S(p.Lost)} s, {S(p.Lost - p.FirstHit)} s after the first hit";
                l.Add(s);
            }
            foreach (var g in _planes.Values.GroupBy(p => p.Side)) l.Add($"  {g.Key} side: {g.Sum(p => p.Harm) / Math.Max(1, g.Sum(p => p.Max)):P0} of its health and plating lost, {g.Count(p => p.Lost >= 0 && !p.Commanded)} of {g.Count()} aircraft shot down");
            return l;
        }

        [Subscriber]
        public void OnTick(ACCombatFixedUpdateReport r)
        {
            _clock += r.FixedDeltaTime * r.Speed;
            if (_clock < _next) return;
            float step = EVERY + _clock - _next; _next = _clock + EVERY;
            try { Look(step); } catch (Exception e) { Overhaul.ErrorOnce("FightWatch", e); }
        }

        private void Look(float step)
        {
            var all = World.FindAllEntitiesMatching(AirCombatArchetypes.Aircraft).ToList(); Entity us = World.GetPlayer(XenonautsConstants.Players.XENONAUT);
            foreach (Entity x in all)
            {
                if (!_planes.TryGetValue(x, out var p)) _planes[x] = p = new Plane { Name = x.Name().value, Side = x.IsLinkedToOwner(us) ? "xenonaut" : "alien", Yaw = Yaw(x) };
                if (!p.Alive) continue;
                if (p.Health < 0) p.Max = x.HitPoints().Maximum + x.AirCombatArmor().Maximum;
                float health = x.HitPoints().Value + x.AirCombatArmor().Value, rounds = x.ACUnitAllWeapons().Where(g => g.HasAirCombatAmmo()).Sum(g => g.AirCombatAmmo().Value);
                if (p.Health >= 0 && health < p.Health) { p.Harm += p.Health - health; if (p.FirstHit < 0) p.FirstHit = _clock; }
                if (rounds < p.Rounds) p.Spent += p.Rounds - rounds;
                p.Health = health; p.Rounds = rounds;
                if (Equals(_kept, x) && x.HitPoints().Value > 0 && x.HitPoints().Value < x.HitPoints().Maximum / 2) { x.HitPointsToMaximum(); p.Health = x.HitPoints().Value + x.AirCombatArmor().Value; }
                if (!x.ACActorIsActive()) { p.Alive = false; if (x.HitPoints().Value <= x.HitPoints().Minimum) p.Lost = _clock; continue; }
                float yaw = Yaw(x); p.Sum += Mathf.DeltaAngle(p.Yaw, yaw); p.Yaw = yaw;
                p.Way.Add((_clock, p.Sum));
                for (int i = p.Way.Count - 1; i >= 0 && _clock - p.Way[i].T < Math.Min(p.HalfTurn, LONGEST); i--)
                    if (Math.Abs(p.Sum - p.Way[i].Sum) >= 180) { p.HalfTurn = _clock - p.Way[i].T; break; }
                // behind: he is before our nose and flies away from us
                Vector3 at = x.Transformation().position, nose = x.Transformation().rotation * Vector3.forward;
                if (all.Any(o => o.IsLinkedToOwner(us) != (p.Side == "xenonaut") && o.ACActorIsActive() && Vector3.Angle(nose, o.Transformation().position - at) < 30
                    && Vector3.Angle(o.Transformation().rotation * Vector3.forward, o.Transformation().position - at) < 60)) p.Behind += step;
            }
        }

        private static float Yaw(Entity x) => x.Transformation().rotation.eulerAngles.y;
    }
}
