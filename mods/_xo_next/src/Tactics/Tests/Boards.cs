using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using XoOverhaul.Tactics.Plan;

// A real map of the game, written by boards.py from a mission save: walls, ways and cover, read by the same rules as Terrain.cs and the game's CoverLayer.
internal sealed class Board
{
    public readonly string Name;
    public readonly int Floors, Width, Depth;
    private readonly int[] _sight, _path, _cover;
    public readonly Land Land;

    public Board(string file)
    {
        Name = Path.GetFileNameWithoutExtension(file);
        using (var r = new BinaryReader(File.OpenRead(file)))
        {
            Floors = r.ReadInt32(); Width = r.ReadInt32(); Depth = r.ReadInt32();
            int things = r.ReadInt32(), slots = Floors * Width * Depth;
            _sight = new int[slots]; _path = new int[slots]; _cover = new int[slots];
            for (; things > 0; things--)
            {
                int sight = r.ReadInt32(), path = r.ReadInt32(), cover = r.ReadInt32();
                for (int n = r.ReadInt32(); n > 0; n--) { int s = r.ReadInt32(); _sight[s] |= sight; _path[s] |= path; _cover[s] |= cover; }
            }
        }
        Land = new Land { Width = Width / 2, Depth = Depth / 2, Line = Line, Open = Open, Steps = Steps };
    }

    // A field without a wall.
    private Board(int size)
    {
        Name = "field"; Floors = 1; Width = Depth = 2 * size + 1; int slots = Width * Depth;
        _sight = new int[slots]; _cover = new int[slots]; _path = Enumerable.Repeat(2, slots).ToArray();
        Land = new Land { Width = size, Depth = size, Line = Line, Open = Open, Steps = Steps };
    }
    public static Board Field(int size) => new Board(size);

    private int Slot(Tile t) => t.Floor * Width * Depth + (2 * t.Y + 1) * Width + 2 * t.X + 1;

    public bool Free(Tile t) => Land.Has(t) && (_path[Slot(t)] & 1) == 0 && (_path[Slot(t)] & 2) != 0;

    // BoardProbe.LinecastColliderFirstHit of the game over tiles, both ways, with its rule for looking round corners. The same answer as LineOfSight.CanSee for 240 000 pairs on
    // 12 maps. Between two floors still a straight line.
    public bool Line(Tile a, Tile b)
    {
        if (Math.Abs(a.Floor - b.Floor) > 1) return false;
        if (a.Floor == b.Floor) return Cast(a, b) || Cast(b, a);
        if (b.X < a.X || b.X == a.X && b.Y < a.Y) { var c = a; a = b; b = c; }
        int start = Math.Max(a.Floor, b.Floor) * Width * Depth, x = 2 * a.X + 1, y = 2 * a.Y + 1, dx = 2 * (b.X - a.X), dy = 2 * (b.Y - a.Y), n = Math.Max(Math.Abs(dx), Math.Abs(dy));
        for (int i = 1; i < n; i++) if ((_sight[start + (int)Math.Round(y + (double)dy * i / n) * Width + (int)Math.Round(x + (double)dx * i / n)] & 1) != 0) return false;
        return true;
    }

    private bool Cast(Tile a, Tile b)
    {
        int x = a.X * 3 + 1, y = a.Y * 3 + 1, x2 = b.X * 3 + 1, y2 = b.Y * 3 + 1, floor = a.Floor * Width * Depth; bool swap = Math.Abs(y2 - y) > Math.Abs(x2 - x);
        if (swap) { int t = x; x = y; y = t; t = x2; x2 = y2; y2 = t; }
        int dx = Math.Abs(x2 - x), dy = Math.Abs(y2 - y), e = dx / 2, sx = x <= x2 ? 1 : -1, sy = y <= y2 ? 1 : -1, px = a.X, py = a.Y;
        while (x != x2)
        {
            e -= dy; if (e < 0) { y += sy; e += dx; }
            x += sx;
            int cx = (swap ? y : x) / 3, cy = (swap ? x : y) / 3;
            if (cx == px && cy == py) continue;
            int over = floor + (py + cy + 1) * Width + px + cx + 1, to = floor + (2 * cy + 1) * Width + 2 * cx + 1;
            if ((_sight[over] & 1) != 0 && !(cx != px && cy != py && Corner(over, px < cx ? py > cy : py < cy))) return false;
            if ((_sight[to] & 1) != 0) return cx == b.X && cy == b.Y;
            px = cx; py = cy;
        }
        return true;
    }

    // BoardProbe.IsIgnorableCorner
    private bool Corner(int at, bool rising)
    {
        bool Wall(int d) => at + d < 0 || at + d >= _sight.Length || (_sight[at + d] & 1) != 0;
        bool l = Wall(-1), r = Wall(1), u = Wall(-Width), d2 = Wall(Width);
        if (l && r || u && d2) return false;
        if (rising) return !(l && d2 || r && u) && ((l || u) && !Wall(1 + Width)) ^ ((r || d2) && !Wall(-1 - Width));
        return !(l && u || r && d2) && ((l || d2) && !Wall(1 - Width)) ^ ((r || u) && !Wall(-1 + Width));
    }

    public bool Open(Tile a, Tile b)
    {
        if (b.Floor < 0 || b.Floor >= Floors) return false;
        int from = Slot(a), to = Slot(b);
        if (a.Floor != b.Floor) return ((_path[from] | _path[to]) & 1) == 0 || (_path[Math.Max(from, to)] & 2) != 0;
        int over = _path[(from + to) / 2];
        return ((over & 1) == 0 || (over & 32) != 0) && (_path[to] & 1) == 0;
    }

    private Func<Tile, int> Steps(Tile from)
    {
        var steps = new Dictionary<Tile, int> { [from] = 0 }; var q = new Queue<Tile>(); q.Enqueue(from);
        while (q.Count > 0)
        {
            var t = q.Dequeue(); if (steps[t] >= 30) continue;
            for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) { var n = new Tile(t.X + dx, t.Y + dy, t.Floor); if (Land.Has(n) && !steps.ContainsKey(n) && Open(t, n)) { steps[n] = steps[t] + 1; q.Enqueue(n); } }
        }
        return t => steps.TryGetValue(t, out int x) ? x : -1;
    }

    private static readonly (int X, int Y)[] Compass = { (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1) };

    public float Walls(Tile t, int k) { int c = _cover[Slot(t) + Compass[k].Y * Width + Compass[k].X]; return (c & 2) != 0 ? 1 : (c & 1) != 0 ? 0.5f : 0; } // the 4 (Obstruction) lies on nearly every slot and says nothing

    // The game's CoverLayer.UpdateCoverLayerValues.
    public float Cover(Tile t, IEnumerable<Tile> men)
    {
        var walls = Compass.Select(d => { int c = _cover[Slot(t) + d.Y * Width + d.X]; return c == 4 ? 0 : c / 2f; }).ToArray();
        if (walls.All(w => w == 0)) return 0;
        double sum = 0;
        foreach (var m in men)
        {
            double far = t.To(m); if (far <= 2) return 0; if (far > 22) continue;
            double near = Clamp((far - 2) / 3), wide = 1 - 0.75 * Clamp((far - 14) / 4), zone = Math.Min(near, wide), open = 1 - Math.Pow(far / 22, 6);
            int k = ((int)Math.Round(Math.Atan2(m.X - t.X, m.Y - t.Y) / (Math.PI / 4)) % 8 + 8) % 8;
            double a = walls[k], b = walls[(k + 7) % 8], c = walls[(k + 1) % 8];
            sum += a * zone + b * zone * 0.125 + c * zone * 0.125 - (a == 0 ? open : 0) - (b == 0 ? 0.5 * open : 0) - (c == 0 ? 0.5 * open : 0);
        }
        return (float)Math.Max(0, Math.Min(1, sum / 4.375)); // 4.375 = full cover against one man; checked against the CoverLayer points of a live log (20, 17.1, 15.8, 15.7)
    }

    private static double Clamp(double x) => Math.Max(0, Math.Min(1, x));
}
