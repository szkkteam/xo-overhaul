using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Common.Components;
using Common;
using UnityEngine;
using Xenonauts.GroundCombat;
using Xenonauts.UI;

namespace XoAutoTest
{
    /// <summary>What the seconds of the other sides' turn go into, frame by frame, in seconds at normal speed. One TURN block per side after every endturn.</summary>
    internal static class TurnWatch
    {
        private static readonly string[] Shoot = { "Ability", "Overwatch", "ResolveConflict", "Reload", "SwitchItem", "InteractItem", "FocusMind", "Berserk" };
        private static readonly string[] Die = { "LifeStatus", "Death", "Zombify", "Falling", "Unconscious", "Conscious" };

        private sealed class Side
        {
            public readonly Dictionary<string, float> What = new Dictionary<string, float>(), Raw = new Dictionary<string, float>();
            public readonly Dictionary<Entity, float> Who = new Dictionary<Entity, float>();
            public readonly Dictionary<Entity, string> Names = new Dictionary<Entity, string>();
            public float All, Seen, Longest, Still; public int Units; public string LongestAt = "";
        }
        private static readonly Dictionary<string, Side> _sides = new Dictionary<string, Side>();
        private static Vector3 _eye; private static float _zoom;

        internal static void Start() { _sides.Clear(); _eye = Vector3.zero; try { _far = Far(); } catch (Exception e) { _far = null; L.Info("TURN", "distances not measured: " + e.Message); } }

        // How far every alien is from the nearest of ours, in tiles: do the far ones come into the fight?
        private static Dictionary<Entity, (float Away, Common.Boards.Address At)> _far;

        private static Dictionary<Entity, (float Away, Common.Boards.Address At)> Far()
        {
            var all = Game.World.FindGroup<Xenonauts.GroundCombat.Components.Groups.CombatantsGroup>().Where(u => Tac.Alive(u) && u.HasAddress()).ToList();
            var ours = all.Where(u => Tac.SideName(u) == "xenonauts").Select(u => u.Address().value).ToList();
            var d = new Dictionary<Entity, (float, Common.Boards.Address)>();
            foreach (var u in all.Where(u => Tac.SideName(u) == "alien")) { var a = u.Address().value; d[u] = (ours.Count == 0 ? 999 : ours.Min(o => Away(a, o)), a); }
            return d;
        }

        private static float Away(Common.Boards.Address a, Common.Boards.Address b) => Mathf.Sqrt(Mathf.Pow(Tac.X(a) - Tac.X(b), 2) + Mathf.Pow(Tac.Z(a) - Tac.Z(b), 2));

        private static string Spread(IEnumerable<float> l) { var o = l.OrderBy(x => x).ToList(); return o.Count == 0 ? "none" : "nearest " + S(o[0]) + ", middle " + S(o[o.Count / 2]) + ", within 10/20/30: " + o.Count(x => x <= 10) + "/" + o.Count(x => x <= 20) + "/" + o.Count(x => x <= 30) + " of " + o.Count; }

        private static void Coming()
        {
            if (_far == null || _far.Count == 0) return;
            var now = Far(); var both = _far.Where(k => now.ContainsKey(k.Key) && k.Value.Away > 20).Select(k => (Was: k.Value.Away, Is: now[k.Key].Away, Walked: Away(k.Value.At, now[k.Key].At))).ToList();
            L.Info("TURN", "aliens to the nearest of ours, before: " + Spread(_far.Values.Select(v => v.Away)) + "; after: " + Spread(now.Values.Select(v => v.Away)));
            L.Info("TURN", "far aliens (over 20 tiles): " + both.Count + ", walked " + S(both.Sum(x => x.Walked)) + " tiles, came closer by " + S(both.Sum(x => x.Was - x.Is)) + " together; 4 or more closer: " + both.Count(x => x.Was - x.Is >= 4) + ", arrived within 20: " + both.Count(x => x.Is <= 20));
        }

        // The rooms of a UFO as the map marks them: the control rooms of the objective and the inner region of the hull.
        private static HashSet<(int, int, int)> Ship()
        {
            var r = new HashSet<(int, int, int)>();
            foreach (var kind in new[] { GroundCombatConstants.TaxonomyConstants.REGION_UFO_INNER, GroundCombatConstants.TaxonomyConstants.REGION_META_LOGIC_KOTH })
                foreach (var region in Xenonauts.GroundCombat.GroundCombatRegionSystem.GetRegions(Game.World, kind, null)) foreach (Common.Boards.Address t in region.Footprint().value) r.Add(Key(t));
            return r;
        }
        private static (int, int, int) Key(Common.Boards.Address a) => ((int)Tac.X(a), (int)Tac.Z(a), a.floor);

        // Who stays in the ship, who comes out? The numbers are the ones of the lines "[xo] tactics", so a raider can be followed.
        private static void Rooms()
        {
            if (_far == null) return;
            var ship = Ship(); if (ship.Count == 0) return;
            var now = Far(); string Ids(IEnumerable<Entity> l) { string t = string.Join(" ", l.Select(e => "#" + e.ID)); return t == "" ? "none" : t; }
            var before = _far.Where(k => ship.Contains(Key(k.Value.At))).Select(k => k.Key).ToList(); var after = now.Where(k => ship.Contains(Key(k.Value.At))).Select(k => k.Key).ToList();
            L.Info("TURN", "aliens in the UFO (" + ship.Count + " tiles): " + before.Count + " of " + _far.Count + " before, " + after.Count + " of " + now.Count + " after, outside " + (now.Count - after.Count) + "; went out " + Ids(before.Where(e => now.ContainsKey(e) && !after.Contains(e))) + "; went in " + Ids(after.Where(e => _far.ContainsKey(e) && !before.Contains(e))) + "; inside " + Ids(after));
        }

        // Who did nothing at all (no act of his ran and he stands where he stood), near our men and far away, without the crew that stays in its ship.
        private static void Idle()
        {
            if (_far == null) return;
            var ship = Ship(); var now = Far(); _sides.TryGetValue("alien", out var side); var acted = side == null ? new HashSet<Entity>() : new HashSet<Entity>(side.Who.Keys);
            var all = _far.Where(k => now.ContainsKey(k.Key)).Select(k => (Unit: k.Key, k.Value.Away, In: ship.Contains(Key(k.Value.At)), Idle: !acted.Contains(k.Key) && k.Value.At.Equals(now[k.Key].At))).ToList();
            string Part(string name, Func<(Entity Unit, float Away, bool In, bool Idle), bool> f) { var l = all.Where(f).ToList(); return name + " " + l.Count(x => x.Idle) + " of " + l.Count + " (" + string.Join(" ", l.Where(x => x.Idle).Select(x => "#" + x.Unit.ID)) + ")"; }
            L.Info("TURN", "idle aliens: " + Part("within 30 tiles", x => !x.In && x.Away <= 30) + ", " + Part("beyond 30", x => !x.In && x.Away > 30) + ", " + Part("in the ship", x => x.In));
        }

        private static void Add<T>(Dictionary<T, float> d, T k, float x) => d[k] = (d.TryGetValue(k, out float v) ? v : 0) + x;

        /// <summary>Called once per frame while a turn plays.</summary>
        internal static void Frame(World w)
        {
            if (w == null) return;
            string owner = null; try { owner = w.FindTagged<TurnOwnerPlayerTag>()?.Name().value; } catch { }
            if (owner == null) return;
            float dt = Time.unscaledDeltaTime * Time.timeScale;
            if (!_sides.TryGetValue(owner, out var s)) { _sides[owner] = s = new Side(); s.Units = w.FindGroup<Xenonauts.GroundCombat.Components.Groups.CombatantsGroup>().Count(u => Tac.Alive(u) && Tac.SideName(u) == owner); }
            var run = w.GetSystem<ActionSystem>().AllActs.Where(t => t.X.ToString() == "Running").Select(t => t.Z).ToList();
            var names = run.Select(a => a.GetType().Name.Replace("Act", "")).ToList();
            var cam = Camera.main; bool pan = false;
            if (cam != null) { pan = _eye != Vector3.zero && ((cam.transform.position - _eye).magnitude > 0.002f || Math.Abs(cam.orthographicSize - _zoom) > 0.001f); _eye = cam.transform.position; _zoom = cam.orthographicSize; }
            var acts = names.Where(n => !n.StartsWith("CameraTracking")).ToList();
            string what = acts.Any(n => Shoot.Any(n.StartsWith)) ? "shooting" : acts.Any(n => Die.Any(n.StartsWith)) ? "dying" : acts.Any(n => n == "Wait") ? "wait act" : acts.Count > 0 ? "moving" : pan ? "camera travel" : names.Count > 0 ? "camera act, still" : "nothing runs";
            Add(s.What, what, dt); s.All += dt;
            Add(s.Raw, names.Count == 0 ? "-" : string.Join("+", names.Distinct().OrderBy(x => x)), dt);
            if (Game.TacticalUi(w) != GroundCombatUIState.EnemyPlayingScreenBlocked) s.Seen += dt;
            foreach (var u in run.Where(a => !a.GetType().Name.StartsWith("CameraTracking")).Select(a => a.Actor).Where(u => u != null && Tac.SideName(u) == owner).Distinct()) { Add(s.Who, u, dt); if (!s.Names.ContainsKey(u)) s.Names[u] = Tac.UnitName(u); }
            if (what == "nothing runs" || what == "camera act, still") { s.Still += dt; if (s.Still > s.Longest) s.Longest = s.Still; } else s.Still = 0;
        }

        private static string S(float x) => x.ToString("0.0", System.Globalization.CultureInfo.InvariantCulture);

        /// <summary>What the player waits when hidden moves run at x3; calculated, whatever speed this run had.</summary>
        internal static float Wait(string side, out string how)
        {
            var l = _sides.Where(k => side == "*" || k.Key == side).ToList(); if (l.Count == 0) throw new UsageException("no turn of " + side + ", only " + string.Join(", ", _sides.Keys));
            float seen = l.Sum(k => k.Value.Seen), hidden = l.Sum(k => k.Value.All - k.Value.Seen);
            how = side + " on screen " + S(seen) + "s, hidden " + S(hidden) + "s / 3: a wait of " + S(seen + hidden / 3) + "s"; return seen + hidden / 3;
        }

        internal static void Report()
        {
            try { Coming(); } catch (Exception e) { L.Info("TURN", "distances not measured: " + e.Message); }
            try { Idle(); } catch (Exception e) { L.Info("TURN", "idle aliens not measured: " + e.Message); }
            Hits.Report();
            try { Rooms(); } catch (Exception e) { L.Info("TURN", "UFO not measured: " + e.Message); }
            foreach (var kv in _sides.Where(k => k.Value.All > 2))
            {
                var s = kv.Value; int n = s.Who.Count;
                var deeds = Crews.Deeds.Where(d => s.Names.ContainsKey(d.Key)).Select(d => d.Value).ToList();
                L.Info("TURN", kv.Key + " " + S(s.All) + "s: " + n + " of " + s.Units + " acted, " + S(n > 0 ? s.All / n : 0) + "s each, " + deeds.Sum(d => d.Attacks) + " attacks, " + deeds.Sum(d => d.Moves) + " tiles; on screen " + S(s.Seen) + "s, hidden " + S(s.All - s.Seen) + "s");
                L.Info("TURN", kv.Key + " by kind: " + string.Join(", ", s.What.OrderByDescending(x => x.Value).Select(x => x.Key + " " + S(x.Value))) + "; longest stillness " + S(s.Longest));
                L.Info("TURN", kv.Key + " by acts: " + string.Join(", ", s.Raw.OrderByDescending(x => x.Value).Take(12).Select(x => x.Key + " " + S(x.Value))));
                L.Info("TURN", kv.Key + " longest: " + string.Join(", ", s.Who.OrderByDescending(x => x.Value).Take(6).Select(x => s.Names[x.Key] + " " + S(x.Value))));
            }
        }
    }
}
