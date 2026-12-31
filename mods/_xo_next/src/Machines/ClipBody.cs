using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;

namespace XoOverhaul.BigMachines
{
    // Which clip plays what, and how clip time follows the ground. Only UnityEngine and System in this file: the test
    // project (src/unity/) compiles it too.
    internal sealed class ClipPlan
    {
        internal sealed class Shot { public string Clip; public float From, To = -1, Aim = -1, AimTo = -1; public bool Burst; }

        // A ramp or a door: a clip that opens it, laid over whatever else plays and only on these bones.
        internal sealed class Door { public string Clip; public string[] Parts; }

        public readonly Dictionary<string, Door> Doors = new Dictionary<string, Door>();
        public readonly Dictionary<string, string> Clips = new Dictionary<string, string>(); // role -> clip name; roles: idle walk turn_left turn_right stomp death
        public readonly Dictionary<string, Shot> Shots = new Dictionary<string, Shot>();     // "main", "mg" -> part of a clip
        public float Stride;                  // units walked in one round of the walk clip
        public float WalkFrom;                // phase (0..1) at which a walk starts
        public float TurnDegrees = 90;        // hull degrees in one turn clip
        public bool TurnEase;                 // the clip turns with a smooth start and end
        public float TurnLead;                // ... and stands still for this part of itself at either end
        public string[] Feet = new string[0]; // joints that must not slide
    }

    // Plays the clips of our model with a graph of its own. Nothing here runs on the clock while he walks or turns: phase =
    // distance / stride and angle / TurnDegrees, so the feet stay on the ground at any speed.
    internal sealed class ClipBody : IDisposable
    {
        private const float Still = 0.2f; // seconds without a movement before he stops walking (between two tiles there can be a pause)

        private sealed class Track { public AnimationClip Clip; public AnimationClipPlayable Playable; public float Weight, Time; }

        private readonly ClipPlan _plan;
        private readonly Dictionary<string, Track> _tracks = new Dictionary<string, Track>();
        private readonly List<Track> _order = new List<Track>();
        private readonly List<Transform> _feet = new List<Transform>();
        private readonly List<float> _restHeight = new List<float>();
        private readonly List<Vector3?> _lastFoot = new List<Vector3?>();
        private readonly Transform _root;
        private PlayableGraph _graph;
        private AnimationMixerPlayable _mixer;
        private AnimationLayerMixerPlayable _layers;  // 0 = the body, then one for each door
        private sealed class Leaf { public AnimationClipPlayable Playable; public float Length, Open; public int Layer; public bool Wanted; public float Hurry = 1; }
        private readonly Dictionary<string, Leaf> _doors = new Dictionary<string, Leaf>();
        private float _phase, _turned, _sinceMove = 9, _sinceTurn = 9, _shotUntil, _shotClock, _forced;
        private string _once;          // fire_main, fire_mg, stomp, or a clip asked for by name
        private bool _stompWaits, _right, _aiming;
        private float _aimUntil;

        internal string Playing { get; private set; } = "";
        internal readonly Dictionary<string, int> Played = new Dictionary<string, int>(); // times each role has begun
        internal readonly List<string> Missing = new List<string>();
        internal float Phase => _phase;
        internal float Slid { get; private set; }        // how far feet moved while they stood on the ground
        internal float Ground { get; private set; }      // how far he walked meanwhile
        internal bool Dead { get; private set; }
        internal float DeadFor { get; private set; }
        internal bool AtEnd => _tracks.TryGetValue(Playing, out var t) && t.Time >= t.Clip.length - 0.01f;
        internal bool Has(string role) => _tracks.ContainsKey(role);
        internal IEnumerable<string> Roles => _tracks.Keys;

        // clips: whatever the model brings. A clip of an FBX is called "armature|walk"; the part before the bar does not count.
        internal ClipBody(Animator animator, IEnumerable<AnimationClip> clips, ClipPlan plan, Transform root)
        {
            _plan = plan;
            _root = root;
            var known = new Dictionary<string, AnimationClip>(StringComparer.OrdinalIgnoreCase);
            foreach (var clip in clips) if (clip != null) known[clip.name.Substring(clip.name.LastIndexOf('|') + 1)] = clip;
            _graph = PlayableGraph.Create("xobig " + animator.name);
            _graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
            void Add(string role, string name)
            {
                if (!known.TryGetValue(name, out var clip)) { Missing.Add($"{role} ({name})"); return; }
                _tracks[role] = new Track { Clip = clip };
            }
            foreach (var c in plan.Clips) Add(c.Key, c.Value);
            foreach (var s in plan.Shots) Add("fire_" + s.Key, s.Value.Clip);
            _order.AddRange(_tracks.Values);
            if (!_tracks.ContainsKey("idle")) { _graph.Destroy(); throw new InvalidOperationException("the model has no idle clip; it brings: " + (known.Count == 0 ? "none" : string.Join(", ", known.Keys))); }
            animator.runtimeAnimatorController = null; // it was only the box the clips came in
            animator.applyRootMotion = false;
            animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            _mixer = AnimationMixerPlayable.Create(_graph, _order.Count);
            for (int i = 0; i < _order.Count; i++)
            {
                _order[i].Playable = AnimationClipPlayable.Create(_graph, _order[i].Clip);
                _order[i].Playable.SetApplyFootIK(false);
                _graph.Connect(_order[i].Playable, 0, _mixer, i);
            }
            var bones = root.GetComponentsInChildren<Transform>(true);
            _layers = AnimationLayerMixerPlayable.Create(_graph, 1 + plan.Doors.Count);
            _graph.Connect(_mixer, 0, _layers, 0);
            _layers.SetInputWeight(0, 1);
            foreach (var d in plan.Doors) AddDoor(d.Key, d.Value, known, bones, animator.transform);
            AnimationPlayableOutput.Create(_graph, "body", animator).SetSourcePlayable(_layers);
            foreach (string foot in plan.Feet)
            {
                var bone = bones.FirstOrDefault(b => string.Equals(b.name, foot, StringComparison.OrdinalIgnoreCase));
                if (bone == null) { Missing.Add("foot " + foot); continue; }
                _feet.Add(bone);
                _restHeight.Add(root.InverseTransformPoint(bone.position).y);
                _lastFoot.Add(null);
            }
            _tracks["idle"].Weight = 1;
            Start("idle");
            _graph.Play();
        }

        private void AddDoor(string name, ClipPlan.Door door, Dictionary<string, AnimationClip> known, Transform[] bones, Transform top)
        {
            if (!known.TryGetValue(door.Clip, out var clip)) { Missing.Add($"door {name} ({door.Clip})"); return; }
            var paths = new List<string>();
            foreach (string part in door.Parts)
            {
                var bone = bones.FirstOrDefault(b => string.Equals(b.name, part, StringComparison.OrdinalIgnoreCase));
                if (bone == null) { Missing.Add($"door {name}: {part}"); continue; }
                string path = bone.name;
                for (var t = bone.parent; t != null && t != top; t = t.parent) path = t.name + "/" + path;
                paths.Add(path);
            }
            if (paths.Count == 0) return;
            var mask = new AvatarMask { transformCount = paths.Count };
            for (int i = 0; i < paths.Count; i++) { mask.SetTransformPath(i, paths[i]); mask.SetTransformActive(i, true); }
            var leaf = new Leaf { Playable = AnimationClipPlayable.Create(_graph, clip), Length = clip.length, Layer = 1 + _doors.Count };
            _graph.Connect(leaf.Playable, 0, _layers, leaf.Layer);
            _layers.SetLayerMaskFromAvatarMask((uint)leaf.Layer, mask);
            _doors[name] = leaf;
        }

        // hurry: 4 = four times as fast as the clip. It shuts by running the same clip backwards, so it can turn round half way.
        internal void Door(string name, bool open, float hurry = 1)
        {
            if (!_doors.TryGetValue(name, out var leaf)) return;
            leaf.Wanted = open && !Dead;
            leaf.Hurry = hurry;
        }

        internal bool HasDoor(string name) => _doors.ContainsKey(name);

        // 0 = shut, 1 = open
        internal float DoorOpen(string name) => _doors.TryGetValue(name, out var leaf) ? leaf.Open : 0;

        // The gun is about to shoot: he braces himself (from Aim to AimTo in half a second) and holds that until the shot.
        internal void Aim(string gun)
        {
            if (Dead || !Has("fire_" + gun) || _plan.Shots[gun].Aim < 0) return;
            Once("fire_" + gun);
            _tracks[_once].Time = _plan.Shots[gun].Aim;
            _aiming = true;
            _aimUntil = _shotClock + 4;
        }

        internal void Fire(string gun)
        {
            string role = "fire_" + gun;
            if (Dead || !_tracks.ContainsKey(role)) return;
            var shot = _plan.Shots[gun];
            if (_once == role && shot.Burst && !_aiming) { _shotUntil = _shotClock + 0.35f; return; } // the burst goes on
            Once(role);
            _tracks[role].Time = shot.From;
            _shotUntil = _shotClock + 0.35f;
        }

        // Not while he walks: the clip stamps on the spot and his feet would slide.
        internal void Stomp() { if (!Dead && Has("stomp")) _stompWaits = true; }

        internal void Die(bool atOnce)
        {
            if (Dead) return;
            Dead = true;
            _once = null; _stompWaits = false; _forced = 0;
            foreach (var leaf in _doors.Values) leaf.Wanted = false;
            if (!Has("death")) return;
            _tracks["death"].Time = atOnce ? _tracks["death"].Clip.length : 0;
            if (atOnce) { DeadFor = 999; foreach (var t in _order) t.Weight = 0; _tracks["death"].Weight = 1; }
        }

        // For pictures: plays a role on the spot, whatever he does.
        internal void Force(string role, float seconds)
        {
            if (!_tracks.ContainsKey(role)) throw new ArgumentException($"no clip for '{role}', there are: {string.Join(", ", _tracks.Keys)}");
            Once(role);
            _tracks[role].Time = role.StartsWith("fire_") ? _plan.Shots[role.Substring(5)].From : 0;
            _forced = seconds > 0 ? seconds : _tracks[role].Clip.length;
        }

        private void Once(string role) { _once = role; _aiming = false; Start(role); }

        private void Start(string role)
        {
            Playing = role;
            Played.TryGetValue(role, out int n);
            Played[role] = n + 1;
        }

        // Once per frame, after he was moved. forward: units along his front; yaw: degrees, right is positive.
        internal void Step(float dt, float forward, float yaw)
        {
            _shotClock += dt;
            _sinceMove = Mathf.Abs(forward) > 0.0005f ? 0 : _sinceMove + dt;
            _sinceTurn = Mathf.Abs(yaw) > 0.02f ? 0 : _sinceTurn + dt;
            if (_sinceTurn == 0) _right = yaw > 0;
            string role = Choose(dt);
            if (role != Playing)
            {
                if (role == "walk" && _tracks["walk"].Weight < 0.05f) _phase = _plan.WalkFrom;
                if (role == "idle" && _tracks["idle"].Weight < 0.05f) _tracks["idle"].Time = 0;
                if (role.StartsWith("turn")) _turned = 0;
                Start(role);
            }
            Track now = _tracks[role];
            if (role == "walk" && _forced <= 0)
            {
                _phase = Mathf.Repeat(_phase + forward / _plan.Stride, 1);
                now.Time = _phase * now.Clip.length;
            }
            else if (role.StartsWith("turn") && _forced <= 0) { _turned += yaw; now.Time = TurnTime(role, now.Clip.length); }
            else if (_aiming && role == _once)
            {
                var hold = _plan.Shots[role.Substring(5)];
                float to = hold.AimTo >= 0 ? hold.AimTo : hold.From;
                now.Time = Mathf.Min(now.Time + dt * Mathf.Max(1, (to - hold.Aim) / 0.5f), to);
            }
            else if (role.StartsWith("fire_") && _plan.Shots[role.Substring(5)] is var shot && shot.Burst && _shotClock < _shotUntil && now.Time + dt >= End(shot, now)) now.Time = shot.From;
            else if (!Dead || role == "death") now.Time += dt;
            if (role == "idle" || role == "walk") now.Time = Mathf.Repeat(now.Time, now.Clip.length);
            now.Time = Mathf.Min(now.Time, now.Clip.length - 0.001f);

            float fade = role.StartsWith("fire_") && !_aiming ? 0.06f : 0.2f, sum = 0;
            foreach (var t in _order) { t.Weight = Mathf.MoveTowards(t.Weight, t == now ? 1 : 0, dt / fade); sum += t.Weight; }
            for (int i = 0; i < _order.Count; i++)
            {
                float weight = sum > 0 ? _order[i].Weight / sum : _order[i] == now ? 1 : 0;
                _mixer.SetInputWeight(i, weight);
                if (weight > 0) _order[i].Playable.SetTime(_order[i].Time);
            }
            foreach (var leaf in _doors.Values)
            {
                leaf.Open = Mathf.MoveTowards(leaf.Open, leaf.Wanted ? 1 : 0, dt * leaf.Hurry / leaf.Length);
                _layers.SetInputWeight(leaf.Layer, leaf.Open > 0 ? 1 : 0);
                leaf.Playable.SetTime(Mathf.Min(leaf.Open * leaf.Length, leaf.Length - 0.001f));
            }
            _graph.Evaluate(0);
            if (Dead) DeadFor += dt;
            Watch(role == "walk" && now.Weight > 0.99f && _forced <= 0, Mathf.Abs(forward));
        }

        private float End(ClipPlan.Shot shot, Track t) => shot.To > 0 ? Mathf.Min(shot.To, t.Clip.length) : t.Clip.length;

        private string Choose(float dt)
        {
            if (Dead) return Has("death") ? "death" : "idle";
            if (_forced > 0)
            {
                _forced -= dt;
                if (_forced > 0) return _once;
                _once = null;
            }
            bool moving = _sinceMove < Still && Has("walk") && _plan.Stride > 0, turning = _sinceTurn < Still;
            if (moving) { _once = null; return "walk"; }
            if (_once != null)
            {
                var t = _tracks[_once];
                bool over = _aiming ? _shotClock > _aimUntil : _once.StartsWith("fire_") ? t.Time >= End(_plan.Shots[_once.Substring(5)], t) - 0.002f : t.Time >= t.Clip.length - 0.002f;
                if (!over) return _once;
                _once = null;
            }
            if (_stompWaits) { _stompWaits = false; _tracks["stomp"].Time = 0; _once = "stomp"; return "stomp"; }
            if (turning && _right && Has("turn_right")) return "turn_right";
            return turning && Has("turn_left") ? "turn_left" : "idle";
        }

        // Hull angle -> clip time. Without a clip for the right he steps the left one backwards.
        private float TurnTime(string role, float length)
        {
            float all = Mathf.Abs(_turned), d = _plan.TurnDegrees;
            float y = all < 0.001f ? 0 : (all - d * Mathf.Floor((all - 0.01f) / d)) / d;
            y = Mathf.Clamp01(y);
            if (role == "turn_left" && _turned > 0) y = 1 - y;
            if (!_plan.TurnEase) return y * length;
            float u = 0.5f - Mathf.Sin(Mathf.Asin(Mathf.Clamp(1 - 2 * y, -1, 1)) / 3); // the way back from u*u*(3-2u)
            return (u + _plan.TurnLead) / (1 + 2 * _plan.TurnLead) * length;
        }

        // Does a foot that stands on the ground stay where it is?
        private void Watch(bool walking, float forward)
        {
            for (int i = 0; i < _feet.Count; i++)
            {
                Vector3 at = _feet[i].position;
                bool down = walking && _root.InverseTransformPoint(at).y < _restHeight[i] + 0.02f;
                if (down && _lastFoot[i].HasValue)
                {
                    Vector3 slip = at - _lastFoot[i].Value;
                    Slid += new Vector2(slip.x, slip.z).magnitude;
                    Ground += forward;
                }
                _lastFoot[i] = down ? at : (Vector3?)null;
            }
        }

        internal void ResetWatch() { Slid = 0; Ground = 0; Played.Clear(); }

        public void Dispose() { if (_graph.IsValid()) _graph.Destroy(); }
    }
}
