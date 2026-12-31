using System;
using System.Collections.Generic;
using System.Linq;

namespace XoOverhaul.Tactics.Plan
{
    // Who moves before he shoots, who acts first, whom a group prefers.
    public static class Rules
    {
        private const float GAIN = 15; // degrees further round the target
        public const float SIDE = 60; // degrees from where he looks that count as beside him, as the checks in the game count
        public const float BEHIND = 45; // degrees from the middle of their back
        public const float SIGHT = 18; // tiles a shot is worth thinking of
        public const float POKE = 28; // so near a group comes that has waited in vain: just within Planner.FAR
        public const float AWAY = 3; // tiles farther from the nearest man that make it a way out
        private const float COUNTS = 30; // a man farther off than that does not matter to who runs away

        // Is a tile nearer to any of these men than another one?
        public static bool Nearer(List<Tile> men, Tile from, Tile to)
        {
            foreach (var m in men) { float now = m.To(to); if (now < COUNTS && now < m.To(from) - 0.01f) return true; }
            return false;
        }

        // Has who falls back got away from where his turn began? The same measure as his points for a tile (Bias).
        public static bool GotAway(Decision d, Order o, Tile at) => !at.Equals(o.Unit.At) && (d.Men.Count == 0 || Gain(d.Men, o.Unit.At, at) >= 1);

        // How much farther from the nearest of them.
        public static float Gain(List<Tile> men, Tile from, Tile to) => men.Count == 0 ? 0 : Nearest(men, to) - Nearest(men, from);

        public static float Nearest(List<Tile> men, Tile at)
        {
            float x = float.MaxValue;
            foreach (var m in men) x = Math.Min(x, m.To(at));
            return x;
        }

        public static bool MovesFirst(Role r) => r == Role.Flanker || r == Role.Gatherer || r == Role.Rusher || r == Role.Bait;

        // Has he got beside the man they go round?
        public static bool Beside(Decision d, Tile at) => d.Anchor != null && Bias.Angle(d.Anchor.Value, d.Looks ?? d.Base, at) >= SIDE;

        // Still on his way there, and there is one that is worth it (Planner.Round). After two rounds for nothing the plan is over.
        public static bool GoesRound(Decision d, Order o, Tile at) =>
            o.Role == Role.Flanker && o.Left != null && !Beside(d, at) && o.Left.TryGetValue(at, out int left) && left > 0;

        public const int ROUNDS = 2; // to get round somebody
        public const int CROWD = 3;  // so many attack one man in a turn; the next ones look for another
        public const float SPENT = 0.6f; // on the game's own value of a man on whom enough of them have been

        // Machines take more than three.
        public static bool Spent(int others, bool machine) => !machine && others >= CROWD;

        // The game lets a unit shoot first when the shot from here is worth more than the one from its goal. A mover may pass that up, but only for
        // a tile the plan itself wants more than the present one, from which he can shoot now or next turn, or where the plan gets ready.
        public static bool WorthTheWay(Decision d, Order o, Tile from, Spot goal, float points, float pointsHere)
        {
            if (d.Plan == null || d.Anchor == null || o.Unit.Bound != null || goal.Hazard || !MovesFirst(o.Role) || points <= pointsHere) return false;
            Tile target = d.Anchor.Value;
            float before = target.To(from), after = target.To(goal.At);
            bool shoots = goal.Shot || goal.Seen > 0 && after <= SIGHT;
            switch (o.Role)
            {
                case Role.Flanker:
                    float round = Bias.Angle(target, d.Looks ?? d.Base, goal.At);
                    return round >= Bias.Angle(target, d.Looks ?? d.Base, from) + GAIN && (shoots || round >= SIDE && after <= SIGHT);
                case Role.Gatherer: return goal.Seen == 0 && after < before - 1;
                case Role.Rusher: return after < before - 1 && (goal.Shot || after * 4 <= o.Unit.TimeUnitsMax);
                default: return !o.Shown && d.Stage != null && d.Stage.Show.Contains(goal.At); // the bait shows himself once
            }
        }

        public const float SELF = 6; // tiles within which everybody defends himself

        // No attack decision, and only a shot that kills: who lies in wait, who is on his way behind or round them, and the bait once he has been seen.
        // Whoever was hit or has a man close by defends himself; the bait does that behind his corner. `men` = the men he or his side knows of.
        public static bool HoldsFire(Decision d, Order o, Tile at, IEnumerable<Tile> men, bool hit, Settings s)
        {
            if (!s.HoldFire || o.Unit.Bound != null) return false;
            // Who falls back goes, also with a man beside him or after a hit: in the live run just those stayed and fought. Without a way out he shoots,
            // but never on his way past somebody.
            if (o.Role == Role.Runner && (d.Plan == PlanKind.FallBack && o.Flees || Nearer(d.Men, o.Unit.At, at))) return true;
            // A shot from the front is worth 15 points and more to the game, so he would never go. Being hit does not stop him, a man before him does.
            if (GoesRound(d, o, at)) return !men.Any(m => m.Floor == at.Floor && m.To(at) <= SELF);
            bool bait = o.Role == Role.Bait && d.Stage != null;
            if (d.Plan == PlanKind.BaitAndAmbush ? !(o.Role == Role.Hidden || o.Role == Role.Bait) || bait && !o.Shown
                : d.Plan != PlanKind.StrikeRear || o.Role != Role.Raider || d.Anchor == null || d.Goal == null || Bias.Angle(d.Anchor.Value, d.Goal.Value, at) <= BEHIND) return false;
            return (bait || !hit) && !men.Any(m => m.Floor == at.Floor && m.To(at) <= SELF);
        }

        // How likely one attack takes the target out, by hits of the same size. `chance` 0 to 1 for each shot.
        public static float KillChance(float chance, int shots, float damage, float health)
        {
            if (health <= 0) return 1;
            if (damage <= 0 || shots <= 0 || chance <= 0) return 0;
            int need = (int)Math.Ceiling(health / damage);
            if (need > shots) return 0;
            double p = Math.Min(1, chance), miss = 0, ways = 1;
            for (int k = 0; k < need; k++) { miss += ways * Math.Pow(p, k) * Math.Pow(1 - p, shots - k); ways = ways * (shots - k) / (k + 1); }
            return (float)Math.Max(0, 1 - miss);
        }

        // Plans in which it matters who goes first.
        public static bool HasOrder(Decision d) => d.Plan == PlanKind.Poke || d.Plan == PlanKind.PinAndFlank || d.Plan == PlanKind.GatherAndRush || d.Plan == PlanKind.BaitAndAmbush || d.Plan == PlanKind.FallBack;

        // Smoke takes the view of both sides, so it needs a reason: they run, one is hit and hides, or they go in and many can see them. Never over men whom the others hold down with fire.
        public static float Smoke(Decision d, Order o, bool hurt, bool there)
        {
            if (there) return 0;
            if (d?.Plan == null || o == null) return hurt ? 1 : 0;
            switch (d.Plan.Value)
            {
                case PlanKind.FallBack: return 2;
                case PlanKind.HoldQuiet: return hurt ? 1.5f : 0;
                case PlanKind.GatherAndRush: return d.Going ? 1.5f : 0;
                case PlanKind.StrikeRear: case PlanKind.Search: return d.Outgunned ? 1.5f : 0;
                default: return d.Outgunned && hurt ? 1 : 0;
            }
        }

        // A flash pays when others come in after it, and not for somebody who is down already.
        public static float Flash(Decision d, Order o, bool pinned) => pinned ? 0.1f
            : d?.Plan == PlanKind.PinAndFlank && o?.Role != Role.Flanker || d?.Plan == PlanKind.GatherAndRush && d.Going ? 1.6f : 1;

        // Together: first everybody who shoots from where he is, in all groups, then who goes round them or rushes. So the ones who move meet men who are pinned.
        public static (int Group, int Turn) Place(Decision d, Order o, Settings s) => !s.Together ? (d.Group.Number, o.Turn)
            : (0, (o.Role == Role.Flanker || o.Role == Role.Rusher || o.Role == Role.Raider || o.Role == Role.Gatherer ? 1000000 : 0) + 100 * d.Group.Number + o.Turn);

        // The game's order stays; only within a group its members swap the places they have. `place` = null for everybody else.
        public static List<T> Sequence<T>(IEnumerable<T> units, Func<T, (int Group, int Turn)?> place)
        {
            var all = units.ToList();
            var at = all.Select(place).ToList();
            foreach (var group in Enumerable.Range(0, all.Count).Where(i => at[i] != null).GroupBy(i => at[i].Value.Group).ToList())
            {
                var slots = group.ToList();
                var members = slots.OrderBy(i => at[i].Value.Turn).Select(i => all[i]).ToList();
                for (int k = 0; k < slots.Count; k++) all[slots[k]] = members[k];
            }
            return all;
        }

        // Whom the group would like to shoot, best first: hurt or pinned men before nearer ones. Only who was seen lately.
        public static List<Enemy> Targets(Group g, IEnumerable<Enemy> enemies)
        {
            float far(Enemy e) => g.Members.Average(u => u.At.To(e.At));
            return enemies.Where(e => !e.Harmless && e.Age < 2).OrderBy(e => far(e) - (e.Hurt ? 6 : 0) - (e.Pinned ? 6 : 0)).ThenBy(e => e.Id).ToList();
        }

        // On the game's own value of that one man. `most` at most 1.25.
        public static float Preference(bool hurt, bool pinned, bool open, float most) => 1 + (most - 1) * (0.4f + (hurt ? 0.2f : 0) + (pinned ? 0.2f : 0) + (open ? 0.2f : 0));
    }
}
