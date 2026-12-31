using System;

namespace XoOverhaul.Tactics.Plan
{
    // What the game has already worked out about one tile for the unit that acts.
    public struct Spot
    {
        public Tile At;
        public int Seen;        // how many known enemies see it
        public float Cover;     // 0 to 1, against the known enemies
        public bool Shot;       // there is something to attack from here
        public bool Hazard;     // fire, gas, smoke, or the way there leads through it
    }

    // Points for a tile: from 0 to the cap of the mood. The game adds its own and takes the best tile.
    public static class Bias
    {
        public static float Of(Decision d, Order o, bool attack, Spot t, Settings s)
        {
            if (d.Plan == null || o.Unit.Bound != null) return 0;
            if (o.Role == Role.Runner && d.Men.Count > 0)
            {
                // The only one who loses points: nobody runs away towards them, whatever the game likes about the tile.
                // Out of fire and gas first (80 points of the game), then away from them.
                if (Rules.Nearer(d.Men, o.Unit.At, t.At)) return (o.Burns ? -2 : -5) * s.CapRetreat * s.Intensity;
                if (o.Flees && !attack && Rules.Gain(d.Men, o.Unit.At, t.At) < 1) return -s.CapRetreat * s.Intensity;
            }
            // Only two groups at a time go in: who waits farther off does not go there for better cover either, which the game pays with up to 20 points.
            if (o.Role == Role.Watcher && d.Plan == PlanKind.HoldQuiet && !attack && d.Men.Count > 0)
            {
                float off = Rules.Nearest(d.Men, o.Unit.At), then = Rules.Nearest(d.Men, t.At);
                if (off > Planner.NEAR && then <= Planner.NEAR && then < off - 0.01f) return -s.CapRetreat * s.Intensity;
            }
            // On his way to the others he makes a wide way round us, and once there he does not come out again.
            if (o.Role == Role.Joiner && d.Men.Count > 0 && Rules.Nearest(d.Men, t.At) <= Planner.NEAR && Rules.Nearer(d.Men, o.Unit.At, t.At)) return -s.CapRetreat * s.Intensity;
            if (t.Hazard) return 0;
            float want = Want(d, o, attack, t);
            return Math.Max(0, Math.Min(1, want)) * (o.Role == Role.Bait && d.Stage != null || Rules.GoesRound(d, o, o.Unit.At) || o.Role == Role.Joiner ? s.CapBait : !attack ? s.CapRetreat : o.Role == Role.Flanker ? s.CapFlank : s.CapAttack) * s.Intensity;
        }

        private static float Want(Decision d, Order o, bool attack, Spot t)
        {
            Tile from = o.Unit.At, target = d.Anchor ?? from;
            float moved = from.To(t.At), distance = target.To(t.At);
            bool unseen = t.Seen == 0;
            // Who has seen nobody himself decides as if he were on the retreat, and then the game does not say from where he could shoot.
            if (d.Outgunned && !t.Shot && !unseen && (o.Role == Role.Pinner || o.Role == Role.Shooter)) return 0; // into the view of many only for a shot in this turn
            bool goes = d.Advance && (attack || !o.Met), shot = t.Shot || !attack && t.Seen > 0 && distance <= Rules.SIGHT;
            switch (o.Role)
            {
                case Role.Watcher: // find a place nearby, then stay there
                    if (attack || !unseen) return 0;
                    if (d.Closer)
                    {
                        // Up to the edge of the fight, seen from the nearest of them, and no farther: only two groups at a time go in.
                        float off = Rules.Nearest(d.Men, from), then = Rules.Nearest(d.Men, t.At);
                        return then < Rules.POKE - 2 ? 0 : 0.8f * Part(off - Math.Max(Rules.POKE, then), Math.Max(1, Math.Min(12, off - Rules.POKE))) + 0.2f * t.Cover;
                    }
                    if (o.Unit.Settled) return moved < 0.5f ? 1 : 0; // he has been given cover and his group
                    return d.Rounds > 1 && moved < 0.5f ? 1 : 0.7f * Near(moved, 6, 12) + 0.2f * t.Cover;
                case Role.Shooter: // up to where he can shoot, from cover, seen by few; after the shot out of sight, even if another tile has better cover
                    if (goes)
                    {
                        // The game itself values a shot at 15 to 20; between two tiles with one our points decide.
                        float safe = 0.5f * t.Cover + 0.5f * Math.Max(0, 1 - 0.25f * Math.Max(0, t.Seen - 1));
                        if (d.Looks != null) safe = 0.6f * safe + 0.4f * Math.Min(1, Angle(target, d.Looks.Value, t.At) / 90); // from where he does not look
                        return !shot ? 0.6f * Closer(from, target, distance) : attack ? 0.1f + 0.9f * safe : 0.6f + 0.4f * safe;
                    }
                    if (!attack && d.Path != null && unseen && d.Path.TryGetValue(from, out int off0) && d.Path.TryGetValue(t.At, out int off1)) return 0.6f + 0.4f * Part(off0 - off1, 24); // to the others
                    return attack || !unseen ? 0 : d.Advance ? 0.8f + 0.2f * Near(distance, 16, 30) : 1;
                case Role.Pinner: // stay where the target can be seen and hit
                    float few = t.Seen <= 2 ? 1 : Math.Max(0.4f, 1 - 0.15f * (t.Seen - 2));
                    if (attack || goes) return shot ? (0.5f + 0.5f * t.Cover) * few : goes && d.Outgunned ? (unseen ? 0.4f : 0) : goes ? 0.4f * Closer(from, target, distance) : 0;
                    if (d.Outgunned && o.Met) return !unseen ? 0 : 0.6f + 0.2f * t.Cover + 0.2f * (d.Path != null && d.Path.TryGetValue(from, out int now) && d.Path.TryGetValue(t.At, out int then1) ? Part(now - then1, 24) : Near(moved, 4, 12));
                    return t.Seen > 0 ? (0.3f + 0.7f * t.Cover) * few : 0;
                case Role.Flanker: // around the target, away from the pinners
                    if (d.Anchor == null) return 0;
                    if (Rules.GoesRound(d, o, from))
                    {
                        // By the way that is left, not by the angle: walls lie between. There at the nearest place, with time units left for the shot.
                        if (!o.Left.TryGetValue(t.At, out int left) || Rules.Nearest(d.Men, t.At) <= Rules.SELF) return 0;
                        int all = o.Left[from];
                        if (left == 0) return 0.8f + 0.2f * Near(moved, 4, 24);
                        return left >= all ? 0 : 0.6f * Part(all - left, Math.Min(all, 0.8f * Math.Max(20, o.Unit.TimeUnitsMax))) + (unseen ? 0.12f : 0) + 0.05f * t.Cover;
                    }
                    return (0.6f * Math.Min(1, Angle(target, d.Looks ?? d.Base, t.At) / 90) + 0.4f * (shot && (attack || goes) ? 1 : !unseen ? 0 : goes ? 0.4f + 0.4f * Closer(from, target, distance) : 1)) * Near(distance, 14, 40);
                case Role.Gatherer: // out of sight, within one move of the target
                    return unseen ? 0.4f + 0.6f * Near(distance, 12, 40) : 0;
                case Role.Rusher:
                    if (d.Anchor == null) return 0;
                    float nearer = (from.To(target) - distance) / Math.Max(1, from.To(target) - 1);
                    return attack ? nearer : 0.7f * nearer + (nearer > 0 ? 0.3f * t.Cover : 0);
                case Role.Joiner: // the way that is left, over the ground; there he takes a place out of sight and stays
                    if (!unseen || d.Path == null || !d.Path.TryGetValue(t.At, out int rest1)) return 0;
                    int rest0 = d.Path.TryGetValue(from, out int r0) ? r0 : rest1;
                    if (rest0 <= 18) return rest1 > 24 ? 0 : 0.3f + 0.15f * t.Cover + 0.05f * Near(moved, 2, 8);
                    return rest1 >= rest0 ? 0 : 0.85f * Part(rest0 - Math.Max(12, rest1), Math.Max(1, Math.Min(30, rest0 - 12))) + 0.15f * t.Cover;
                case Role.Seeker: // to where they were last seen; twelve tiles nearer is as good as it gets
                    if (d.Anchor == null) return 0;
                    float on = (from.To(target) - distance) / Math.Max(1, Math.Min(12, from.To(target)));
                    return !d.Careful || on <= 0 ? on : on * (unseen ? 1 : t.Shot ? 0.9f : 0.3f + 0.4f * t.Cover); // not across the open in front of them
                case Role.Bait when d.Stage != null: // out into somebody's view, then out of everybody's line
                    if (o.Shown)
                    {
                        // Out of everybody's line. That he could attack from there may only mean a grenade over the wall. Without such a place: where nobody looks now, else cover farther from them.
                        bool gone = d.Stage.Back.TryGetValue(t.At, out int home) && home == 0; float off = 0.1f * Part(Rules.Gain(d.Men, from, t.At), 8) + 0.1f * t.Cover;
                        return unseen && gone ? (t.Shot ? 0.62f : 0.7f) + 0.3f * Near(moved, 6, 14) : unseen ? 0.3f + off : off;
                    }
                    return d.Stage.Show.Contains(t.At) ? 0.85f + 0.15f * t.Cover : 0;
                case Role.Bait: // they are coming: he waits with the others
                case Role.Hidden: // out of sight, but the corner round which they come is in his
                    if (!unseen || t.Shot) return 0; // from where he can shoot he will be seen
                    if (d.Way == null) return 0.6f * Near(moved, 4, 12) + 0.4f * Near(distance, 14, 24);
                    float corner = d.Way.Mouth.To(t.At);
                    return d.Way.Watched.Contains(t.At) && corner >= 2 ? 0.6f + 0.2f * Near(corner, 6, 12) + 0.1f * Near(moved, 4, 12) + 0.1f * t.Cover : 0.3f * Near(corner, 6, 20);
                case Role.Runner when d.Men.Count > 0:
                    float farther = Rules.Gain(d.Men, from, t.At);
                    if (!o.Flees) return attack ? 0.7f * t.Cover + 0.3f * Near(moved, 2, 8) : 0.5f * t.Cover + 0.3f * Near(moved, 2, 8) + (unseen ? 0.2f : 0);
                    return farther < 1 ? 0 : (unseen ? 0.35f : 0) + 0.45f * Part(farther, 12) + (d.Anchor == null ? 0 : 0.2f * Part(from.To(target) - distance, 12));
                case Role.Runner:
                    return (unseen ? 0.5f : 0) + (d.Anchor == null ? 0 : 0.5f * (from.To(target) - distance) / Math.Max(1, from.To(target)));
                case Role.Raider: // a wide way round, never through what they see
                    if (!unseen || distance < 8 || d.Goal == null) return 0;
                    float away = from.To(target), open = Angle(target, d.Goal.Value, from), rest = Angle(target, d.Goal.Value, t.At);
                    if (open <= Rules.BEHIND) return rest > Rules.BEHIND ? 0 : 0.3f + 0.6f * Part(away - Math.Max(10, distance), Math.Max(1, away - 10)) + 0.1f * t.Cover;
                    float turned = Part(open - rest, Math.Min(open, 12 / Math.Max(10, away) * 57.3f)); // a move is worth about twelve tiles
                    return (0.7f * turned + 0.3f * (away > 20 ? Part(away - Math.Max(14, distance), 12) : Near(Math.Abs(distance - 16), 4, 14))) * (turned <= 0 ? 0.3f : rest > 20 && SideOf(target, d.Goal.Value, t.At) != d.Side ? 0.3f : 1); // all on one side
                default: return 0;
            }
        }

        // The way to a place from which a shot is worth it, twelve tiles at most: 0 to 1.
        private static float Closer(Tile from, Tile target, float distance) => from.To(target) <= 8 ? 0 : (from.To(target) - Math.Max(8, distance)) / Math.Min(12, from.To(target) - 8);

        // On which side of the line from `centre` to `goal` a tile is: 1 or -1.
        public static int SideOf(Tile centre, Tile goal, Tile t) => (goal.X - centre.X) * (t.Y - centre.Y) - (goal.Y - centre.Y) * (t.X - centre.X) < 0 ? -1 : 1;

        private static float Part(float x, float whole) => Math.Max(0, Math.Min(1, x / whole));

        // 1 up to `full`, 0 from `none` on.
        private static float Near(float x, float full, float none) => Math.Max(0, Math.Min(1, (none - x) / (none - full)));

        // Seen from `centre`, how far apart two tiles are, 0 to 180 degrees.
        public static float Angle(Tile centre, Tile a, Tile b)
        {
            double ax = a.X - centre.X, ay = a.Y - centre.Y, bx = b.X - centre.X, by = b.Y - centre.Y, n = Math.Sqrt((ax * ax + ay * ay) * (bx * bx + by * by));
            return n < 1e-6 ? 0 : (float)(Math.Acos(Math.Max(-1, Math.Min(1, (ax * bx + ay * by) / n))) * 180 / Math.PI);
        }
    }
}
