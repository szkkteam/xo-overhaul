using System;
using System.Collections.Generic;
using System.Linq;

namespace XoOverhaul.CombatLog
{
    internal enum Side { Ours, Theirs, Neutral }

    internal enum Kind
    {
        Shot,      // one pull of the trigger: a burst, a shot, a load of pellets
        Melee,
        Throw,     // the way of the thing; if it goes off within the action, the explosion joins this line
        Explosion, // of something that was thrown, planted or fired earlier
        Other,     // any other attack the game reports damage of
    }

    // A unit in one event. Known = the player knows at this moment who it is (his own, or in view).
    internal struct Who
    {
        public int Id;
        public string Name;
        public Side Side;
        public bool Known;

        public Who(int id, string name, Side side, bool known) { Id = id; Name = name; Side = side; Known = known; }
        public static readonly Who Nobody = new Who(0, null, Side.Neutral, false);
    }

    internal sealed class Line
    {
        public string Text;
        public Side Side;
        public bool Header;
        public object Place;  // null = nothing to show the player there
        public int Changed;   // raised with every new text, for the panel
    }

    // The log without the game: takes what happened and keeps one line per action. A line is written when the action begins and its text is made
    // anew with every event, so an action that never ends (shooter or target dead, burst broken off) still has a true line.
    // Fairness is decided here: an unknown unit never gives a name, a number, a colour or a place.
    internal sealed class Book
    {
        internal const int MOST = 400;
        internal const float LATE = 3f;   // seconds after the end in which an event still belongs to the action
        internal const float LOST = 60f;  // an action whose end is never reported

        internal readonly List<Line> Lines = new List<Line>();
        internal int Version { get; private set; }

        private sealed class Victim
        {
            public Who Who;
            public int Hits;
            public float Damage, Stun;
            public bool Struck, Killed, Stunned, Suppressed; // Struck: a number was shown, also a zero
            public bool Hurt => Hits > 0 || Struck || Killed || Stunned;
        }

        private sealed class Action
        {
            public object Key;
            public Kind Kind;
            public Who Shooter, Target;
            public string Weapon;
            public int Shots, Pellets, Fired, Flown;
            public bool Reaction, Counted, Blast, Over;
            public float Last;
            public readonly List<Victim> Victims = new List<Victim>();
            public Line Line;
            public object Place;

            public Victim Of(Who who)
            {
                var v = Victims.FirstOrDefault(x => x.Who.Id == who.Id);
                if (v == null) Victims.Add(v = new Victim { Who = who });
                return v;
            }
        }

        // What happens to somebody without an attack: bleeding, fire, a death nobody caused.
        private sealed class Loss
        {
            public Who Who;
            public float Damage, Stun, Bled, Last;
            public bool Killed, Stunned, Suppressed;
            public Line Line;
        }

        private readonly List<Action> _actions = new List<Action>(); // newest last
        private readonly List<Loss> _losses = new List<Loss>();
        private string _header;                                       // of a turn in which nothing was seen yet

        // ---- turns ----

        // always = also when nothing follows
        internal void Turn(string text, bool always)
        {
            _header = null;
            if (always) Add(new Line { Text = text, Side = Side.Neutral, Header = true });
            else _header = text;
        }

        internal Line Note(string text, Side side = Side.Neutral, object place = null) => Add(new Line { Text = text, Side = side, Place = place });

        // ---- actions ----

        // shots = 0: not known. counted = false: hits of others than ours are not counted (the game's own numbers are off).
        internal void Begin(object key, Kind kind, Who shooter, string weapon, int shots, int pellets, Who target, bool reaction, object place, float now)
        {
            var a = new Action
            {
                Key = key, Kind = kind, Shooter = shooter, Target = target, Weapon = weapon, Shots = shots, Pellets = Math.Max(1, pellets), Reaction = reaction,
                Counted = shooter.Known && shots > 0, Last = now, Place = place, Blast = kind == Kind.Explosion,
            };
            _actions.Add(a);
            Tidy(now);
            Write(a);
        }

        internal bool IsOpen(object key, float now) => Find(key, now) != null;

        internal void Fired(object key, float now)
        {
            var a = Find(key, now);
            if (a == null) return;
            a.Fired++;
            a.Last = now;
        }

        // This action may have pinned him: a later Suppressed belongs to it.
        internal void Pressed(object key, Who victim, float now)
        {
            if (victim.Known) Find(key, now)?.Of(victim);
        }

        // One bullet, blow or thrown thing arrived. victim = Nobody: a wall, the ground, or somebody the player does not see.
        internal void Arrived(object key, Who victim, float now)
        {
            var a = Find(key, now);
            if (a == null) return;
            a.Flown++;
            a.Last = now;
            if (victim.Known) a.Of(victim).Hits++;
            Write(a);
        }

        internal void Missed(object key, float now)
        {
            var a = Find(key, now);
            if (a == null) return;
            a.Flown++;
            a.Last = now;
            Write(a);
        }

        internal void Blast(object key, float now)
        {
            var a = Find(key, now);
            if (a == null) return;
            a.Blast = true;
            a.Last = now;
            Write(a);
        }

        internal void End(object key, float now)
        {
            var a = Find(key, now);
            if (a == null) return;
            a.Over = true;
            a.Last = now;
            Write(a);
        }

        // A number as the game shows it. key without an open action (or null): nobody's doing.
        internal void Damage(object key, Who victim, float damage, float stun, object place, float now)
        {
            var a = Find(key, now);
            if (a == null)
            {
                if (!victim.Known || damage == 0 && stun == 0) return;
                var l = LossOf(victim, now);
                l.Damage += damage;
                l.Stun += stun;
                Write(l, place);
                return;
            }
            a.Last = now;
            if (!victim.Known) return;
            var v = a.Of(victim);
            v.Struck = true;
            v.Damage += damage;
            v.Stun += stun;
            a.Place = a.Place ?? place;
            Write(a);
        }

        internal void Bled(Who victim, float damage, object place, float now)
        {
            if (!victim.Known) return;
            var l = LossOf(victim, now);
            // the same points came as a number without a cause just before
            l.Damage = Math.Max(0, l.Damage - damage);
            l.Bled += damage;
            Write(l, place);
        }

        internal void Killed(object key, Who victim, object place, float now) => Fell(key, victim, true, place, now);
        internal void Stunned(object key, Who victim, object place, float now) => Fell(key, victim, false, place, now);

        private void Fell(object key, Who victim, bool dead, object place, float now)
        {
            var a = Find(key, now);
            // The body can be out of view a moment after the shot that was seen to hit it.
            if (a != null && !victim.Known && a.Victims.FirstOrDefault(x => x.Who.Id == victim.Id) is Victim seen) victim = seen.Who;
            if (!victim.Known) return;
            if (a != null)
            {
                var v = a.Of(victim);
                if (dead) v.Killed = true; else v.Stunned = true;
                a.Last = now;
                a.Place = a.Place ?? place;
                Write(a);
                return;
            }
            var l = LossOf(victim, now);
            if (dead) l.Killed = true; else l.Stunned = true;
            Write(l, place);
        }

        // Comes about half a second after the shot and does not say whose it was.
        internal void Suppressed(Who victim, object place, float now)
        {
            if (!victim.Known) return;
            for (int i = _actions.Count - 1; i >= 0; i--)
            {
                var a = _actions[i];
                if (now - a.Last > LATE || a.Line == null) continue;
                if (a.Target.Id != victim.Id && a.Victims.All(v => v.Who.Id != victim.Id)) continue;
                a.Of(victim).Suppressed = true;
                a.Place = a.Place ?? place;
                Write(a);
                return;
            }
            var l = LossOf(victim, now);
            l.Suppressed = true;
            Write(l, place);
        }

        // ---- inside ----

        private Action Find(object key, float now)
        {
            if (key == null) return null;
            for (int i = _actions.Count - 1; i >= 0; i--)
                if (ReferenceEquals(_actions[i].Key, key)) return now - _actions[i].Last <= (_actions[i].Over ? LATE : LOST) ? _actions[i] : null;
            return null;
        }

        private Loss LossOf(Who who, float now)
        {
            _losses.RemoveAll(l => now - l.Last > LATE);
            var loss = _losses.FirstOrDefault(l => l.Who.Id == who.Id);
            if (loss == null) _losses.Add(loss = new Loss { Who = who });
            loss.Last = now;
            return loss;
        }

        private void Tidy(float now) => _actions.RemoveAll(a => now - a.Last > LOST || a.Over && now - a.Last > LATE);

        private Line Add(Line line)
        {
            if (_header != null && !line.Header)
            {
                string header = _header;
                _header = null;
                Add(new Line { Text = header, Side = Side.Neutral, Header = true });
            }
            Lines.Add(line);
            if (Lines.Count > MOST) Lines.RemoveRange(0, Lines.Count - MOST);
            Version++;
            return line;
        }

        private void Put(ref Line line, string text, Side side, object place)
        {
            if (line == null) line = Add(new Line { Text = text, Side = side, Place = place });
            else if (line.Text != text || line.Place == null && place != null)
            {
                line.Text = text;
                line.Place = line.Place ?? place;
                line.Changed++;
                Version++;
            }
        }

        private void Write(Loss l, object place)
        {
            string name = l.Who.Name, text;
            if (l.Killed) text = l.Bled > 0 ? $"{name} bled to death" : l.Damage > 0 ? $"{name}: {Number(l.Damage)} damage, killed" : $"{name} died";
            else
            {
                var parts = new List<string>();
                if (l.Bled > 0) parts.Add($"bleeding, {Number(l.Bled)} damage");
                if (l.Damage > 0) parts.Add($"{Number(l.Damage)} damage");
                if (l.Stun > 0) parts.Add($"{Number(l.Stun)} stun");
                if (l.Stunned) parts.Add("stunned");
                if (l.Suppressed) parts.Add("suppressed");
                if (parts.Count == 0) return;
                text = $"{name}: {string.Join(", ", parts)}";
            }
            Put(ref l.Line, text, l.Who.Side, place);
        }

        private void Write(Action a)
        {
            string text = a.Shooter.Known ? Known(a) : Unknown(a);
            if (text == null) return;
            Put(ref a.Line, (a.Reaction ? "Reaction fire: " : "") + text, a.Shooter.Known ? a.Shooter.Side : Side.Neutral, a.Place);
        }

        // Only what it did to people in view. A shot that did nothing to them is not told: whom it was meant for is not known.
        private static string Unknown(Action a)
        {
            var hit = a.Victims.Where(v => v.Hurt).ToList();
            if (hit.Count == 0) return null;
            return $"Unknown: {(a.Blast ? "explosion " : "")}hits {People(hit)}{Pinned(a, null)}";
        }

        private static string Known(Action a)
        {
            string head = a.Shooter.Name + (a.Shooter.Side == Side.Ours && !string.IsNullOrEmpty(a.Weapon) ? ", " + a.Weapon : "");
            string at = a.Target.Known && a.Target.Id != a.Shooter.Id ? " at " + a.Target.Name : "";
            var hit = a.Victims.Where(v => v.Hurt).ToList();
            if (a.Kind == Kind.Explosion) return $"{head}: explosion{(hit.Count > 0 ? " hits " + People(hit) : "")}{Pinned(a, null)}";
            if (a.Kind == Kind.Other) return hit.Count == 0 ? null : $"{head}: hits {People(hit)}{Pinned(a, null)}";
            string line = $"{head}, {Verb(a)}{at}";
            if (a.Blast) return $"{line}: explosion{(hit.Count > 0 ? " hits " + People(hit) : "")}{Pinned(a, null)}";
            if (a.Kind == Kind.Throw) return hit.Count == 0 ? line + Pinned(a, null) : $"{line}: hits {People(hit)}{Pinned(a, null)}";

            var target = a.Target.Known ? a.Victims.FirstOrDefault(v => v.Who.Id == a.Target.Id) : null;
            var others = hit.Where(v => v != target).ToList();
            var parts = new List<string>();
            string count = a.Target.Known && a.Counted ? Count(a, target?.Hits ?? 0) : null;
            if (count != null) parts.Add(count);
            if (target != null) parts.AddRange(Effects(target));
            if (others.Count > 0) parts.Add("hits " + People(others));
            return (parts.Count == 0 ? line : $"{line}: {string.Join(", ", parts)}") + Pinned(a, target);
        }

        // Those it did not hit but who took cover from it.
        private static string Pinned(Action a, Victim target)
        {
            var names = a.Victims.Where(v => v.Suppressed && !v.Hurt && v != target).Select(v => v.Who.Name).ToList();
            return names.Count == 0 ? "" : "; suppresses " + string.Join(", ", names);
        }

        private static string Verb(Action a) =>
            a.Kind == Kind.Melee ? "melee" : a.Kind == Kind.Throw ? "throw" : a.Shots > 1 ? "burst" : "shot";

        // "3 of 8 hit". While the burst lasts it counts what has arrived, after its end what was fired.
        private static string Count(Action a, int hits)
        {
            int all = a.Shots * a.Pellets, fired = Math.Min(all, Math.Max(a.Fired, a.Flown));
            if (all == 1) return hits > 0 ? "hit" : a.Flown > 0 ? "missed" : null;
            int of = a.Over ? fired : a.Flown;
            if (of == 0) return a.Over ? "broken off" : null;
            return $"{hits} of {of} {(a.Shots == 1 ? "pellets " : "")}hit{(a.Over && fired < all ? ", broken off" : "")}";
        }

        private static string People(List<Victim> hit) => string.Join("; ", hit.Select(v => string.Join(", ", new[] { v.Who.Name }.Concat(Effects(v)))));

        private static IEnumerable<string> Effects(Victim v)
        {
            if (v.Damage > 0) yield return Number(v.Damage) + " damage";
            else if (v.Struck && v.Stun <= 0) yield return "no damage";
            if (v.Stun > 0) yield return Number(v.Stun) + " stun";
            if (v.Killed) yield return "killed";
            else if (v.Stunned) yield return "stunned";
            if (v.Suppressed && !v.Killed && !v.Stunned) yield return "suppressed";
        }

        private static string Number(float f) => Math.Max(1, (int)Math.Round(f, MidpointRounding.AwayFromZero)).ToString();
    }
}
