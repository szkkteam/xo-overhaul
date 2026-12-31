using System;
using System.Collections.Generic;
using System.Linq;

// The planning of the aliens as a plain library: no type of the game or of Unity in this folder, so that Tactics/Tests can run it without the game.
namespace XoOverhaul.Tactics.Plan
{
    public enum PlanKind { HoldQuiet, Poke, PinAndFlank, GatherAndRush, BaitAndAmbush, FallBack, StrikeRear, Search, Muster }

    public enum Role { Watcher, Shooter, Pinner, Flanker, Gatherer, Rusher, Bait, Hidden, Runner, Raider, Seeker, Joiner, Free }

    // Whole tiles, as the harness counts them.
    public struct Tile : IEquatable<Tile> // without its own Equals and GetHashCode every look into a table took many times as long
    {
        public bool Equals(Tile o) => X == o.X && Y == o.Y && Floor == o.Floor;
        public override bool Equals(object o) => o is Tile t && Equals(t);
        public override int GetHashCode() => (Floor * 1009 + Y) * 1009 + X;
        public int X, Y, Floor;
        public Tile(int x, int y, int floor = 0) { X = x; Y = y; Floor = floor; }
        public float To(Tile o) { float x = X - o.X, y = Y - o.Y; return (float)Math.Sqrt(x * x + y * y); }
        public override string ToString() => $"({X},{Y},{Floor})";
    }

    public sealed class Unit
    {
        public int Id;
        public string Species = "", Rank = "", Name = "";
        public Tile At;
        public float Health = 1, HealthMax = 1, TimeUnits, TimeUnitsMax;
        public bool Machine, Melee, Armed = true, Pinned;
        public bool Seen; // a man the side knows of can see him, or somebody has hit him: worked out by the Planner from walls and sightings, never from what the player really sees
        public bool Hit; // has lost health since the last turn of his side: worked out by the Planner
        public bool Home; // stands inside their own ship
        public bool Beacon; // has one to throw: no way round before that
        public bool Settled; // has been placed with his group before the mission (Opening): in the first round they get ready instead of walking off
        public bool Searching; // attacks our base: it goes on looking for us, so no plan that waits or walks away
        public string Bound; // why it takes no part in a plan (mission task, cannot move, controlled soldier); null = free
        public Func<int, bool> Reaches; // can he shoot at that enemy from where he stands, or at least keep his head down? Asked only when a plan hangs on it; null = no
        public string Kind => Species + "." + Rank;
    }

    // What the side knows of one of its enemies: never more than the game's own blackboard says.
    public sealed class Enemy
    {
        public int Id, Age; // rounds since it was seen
        public Tile At;
        public bool Machine; // one of our vehicles, droids or mechs
        public bool Harmless; // a civilian: does not count as strength, and nobody makes plans against him
        public bool Hurt, Pinned; // only of one who was seen this round
        public Func<Tile, bool> Sees; // what lies in his view as he stands and looks now; only of one who is in sight now, else null
        public Func<(float X, float Y)?> Front; // which way he looks, as they see him; the same
    }

    public sealed class Group
    {
        public int Number;
        public Unit Leader;
        public List<Unit> Members = new List<Unit>();
    }

    // tactics.json
    public sealed class Settings
    {
        public float LinkTiles = 8, LinkTilesOtherFloor = 4;
        public int MaxSize = 6;
        public int OpeningRounds = 2;
        public float CapAttack = 10, CapFlank = 10, CapRetreat = 20, CapBait = 45, Intensity = 1; // points added to a tile, by mood; CapFlank = in attack, for flankers; CapBait = in both, for the bait: to step out of cover is what the game itself never does
        public bool HoldFire = true;                                   // who hides, goes round them or goes back takes no attack decision (Rules.HoldsFire)
        public int HoldRounds = 3;                                     // nobody holds quiet longer than that before he has done something else
        // How the whole side works together (order of 2026-12-29: no limits of ours any more). The numbers here are those of 2.2.0, tactics.json has the new ones.
        public int Parties = 2;      // groups that may be in the fight or on their way into it at the same time
        public int Apart = 3;        // rounds between two that leave
        public int RearRound = 4;    // nobody goes for their rear or their ship before this round
        public bool Help;            // who knows that the others fight, or has heard one of them fall, comes at once instead of waiting; not a crew inside its ship
        public bool Careful;         // on the way nobody steps into the view of many without a shot in the same turn
        public bool Together;        // one group holds them down, the next ones go round them; and who shoots from where he stands acts before who moves in
        public float Patrol = 1;                                       // weight of "no plan, patrol as the game does" while nobody is known
        public HashSet<PlanKind> Active = new HashSet<PlanKind>();     // only these are drawn
        public string[] Ranks = Array.Empty<string>();                 // highest first
        public string[] Alone = Array.Empty<string>();                 // species or species.rank that never join a group
        public string[] Front = Array.Empty<string>();                 // species or species.rank that go first and stay in front: pinners, never flankers
        public string[] Shy = Array.Empty<string>();                   // species or species.rank that never take a role in view of the enemy
        public string[] Hunters = Array.Empty<string>();               // species or species.rank that go for our machines, each on his own, and else wait
        public float KeepShot = 0.6f;                                  // a mover still shoots first if one attack takes a man out with this chance
        public float SharedTarget = 1.25f;                             // most the game's value of the man a group has picked is raised by
        public Dictionary<PlanKind, float> Weights = new Dictionary<PlanKind, float>();
        public Dictionary<string, Dictionary<PlanKind, float>> Characters = new Dictionary<string, Dictionary<PlanKind, float>>(); // species or species.rank

        public int RankOf(Unit u) { int i = Array.IndexOf(Ranks, u.Rank); return i < 0 ? Ranks.Length : i; }

        public bool IsAlone(Unit u) => Alone.Contains(u.Species) || Alone.Contains(u.Kind);

        public bool IsHunter(Unit u) => Hunters.Contains(u.Species) || Hunters.Contains(u.Kind);

        // At intensity 0 there are no orders and with them no shared target.
        public float Shared => 1 + (SharedTarget - 1) * Intensity;

        public bool IsFront(Unit u) => Front.Contains(u.Species) || Front.Contains(u.Kind);

        public bool IsShy(Unit u) => Shy.Contains(u.Species) || Shy.Contains(u.Kind);

        // species.rank wins over species.
        public float Likes(Unit u, PlanKind plan)
        {
            if (Characters.TryGetValue(u.Kind, out var c) && c.TryGetValue(plan, out float x)) return x;
            return Characters.TryGetValue(u.Species, out c) && c.TryGetValue(plan, out x) ? x : 1;
        }
    }
}
