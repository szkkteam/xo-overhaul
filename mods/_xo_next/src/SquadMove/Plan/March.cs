using System.Collections.Generic;
using System.Linq;

namespace XoOverhaul.SquadMove.Plan
{
    // When everybody stops. Only what the player sees counts.
    public enum Why { None, NewAlien, ShotAt, Hurt, Panic, Player, TurnOver, Selection, Stuck, Fault }

    // One man after the other. It knows no game: the system asks it every frame what to do.
    public sealed class March
    {
        public enum Do { Wait, Go, Over }

        public const float PATIENCE = 60; // seconds one move may last before nobody else is sent

        private readonly Queue<int> _waiting;
        private readonly HashSet<int> _known;
        private readonly HashSet<int> _again = new HashSet<int>();
        private float _busy;
        private bool _pause;

        public int? Walking { get; private set; }
        public Why Halt { get; private set; }
        public readonly List<int> Stayed = new List<int>(); // wanted to go but could not
        public readonly List<int> Went = new List<int>();
        public IEnumerable<int> Waiting => _waiting;

        public March(IEnumerable<int> order, IEnumerable<int> knownAliens)
        {
            _waiting = new Queue<int>(order);
            _known = new HashSet<int>(knownAliens);
        }

        // Nobody else goes. The first reason stays.
        public void Stop(Why why) { if (Halt == Why.None) Halt = why; }

        // The aliens the player knows of now.
        public void Sees(IEnumerable<int> aliens) { if (aliens.Any(a => !_known.Contains(a))) Stop(Why.NewAlien); }

        // busy = the game still plays something. turn = it is still the player's own turn. covered = a menu, the inventory or a message lies over the map.
        public Do Next(float seconds, bool busy, bool turn, bool covered, out int man)
        {
            man = 0;
            if (!turn) Stop(Why.TurnOver);
            if (covered) Stop(Why.Player); // he has turned to something else
            if (busy)
            {
                _busy += seconds;
                if (_busy < PATIENCE) return Do.Wait;
                Stop(Why.Stuck);
                return Do.Over; // it lets go; what still plays belongs to the game
            }
            _busy = 0;
            if (Walking != null) { Walking = null; _pause = true; }
            if (Halt != Why.None) return Do.Over;
            if (_pause) { _pause = false; return Do.Wait; } // one frame for what the game has to tell about the last man
            if (_waiting.Count == 0) return Do.Over;
            man = _waiting.Dequeue();
            return Do.Go;
        }

        public void Sent(int man) { Walking = man; Went.Add(man); }
        // Somebody stands in his way: once more after all the others. False = he had that chance, or nobody else goes.
        public bool Later(int man)
        {
            if (_waiting.Count == 0 || !_again.Add(man)) return false;
            _waiting.Enqueue(man);
            return true;
        }

        public void Stays(int man) { Stayed.Add(man); }
    }
}
