using System;

namespace XoOverhaul.AiSpeed
{
    // How many cells each tile sees, as the game's VisibilityLayer counts them, kept until a wall or door within reach changes.
    // The game counts with the walls of the ground floor on every floor (its lookup has no floor in it), so one value per column of tiles is enough.
    // Every call compares all walls with the last call; nobody has to announce a change.
    internal sealed class VisibilityCache
    {
        internal const int RANGE = 32; // slots, |dx| + |dy|: the game's own limit. Farther walls are never asked.

        private readonly int _width, _depth, _tilesX, _tilesY; // slots, tiles
        private readonly byte[] _walls;
        private readonly int[] _cells;                         // -1 = not known
        internal int Counted, Asked, Dropped;

        internal VisibilityCache(int width, int depth)
        {
            _width = width; _depth = depth; _tilesX = (width - 1) / 2; _tilesY = (depth - 1) / 2;
            _walls = new byte[width * depth];
            _cells = new int[_tilesX * _tilesY];
            for (int i = 0; i < _cells.Length; i++) _cells[i] = -1;
        }

        internal bool Fits(int width, int depth) => width == _width && depth == _depth;

        // `opaque(slot)` for the slots of the ground floor.
        internal void Walls(Func<int, bool> opaque)
        {
            for (int slot = 0; slot < _walls.Length; slot++)
            {
                byte now = opaque(slot) ? (byte)1 : (byte)0;
                if (now == _walls[slot]) continue;
                _walls[slot] = now;
                Drop(slot % _width, slot / _width);
            }
        }

        private void Drop(int x, int y)
        {
            for (int ty = Math.Max(0, (y - RANGE - 1) / 2); ty < _tilesY && 2 * ty + 1 <= y + RANGE; ty++)
            {
                int left = RANGE - Math.Abs(2 * ty + 1 - y);
                if (left < 0) continue;
                for (int tx = Math.Max(0, (x - left - 1) / 2); tx < _tilesX && 2 * tx + 1 <= x + left; tx++) { _cells[ty * _tilesX + tx] = -1; Dropped++; }
            }
        }

        internal int Cells(int tx, int ty, Func<int, int, int> count)
        {
            Asked++;
            int i = ty * _tilesX + tx;
            if (_cells[i] >= 0) return _cells[i];
            Counted++;
            return _cells[i] = count(tx, ty);
        }
    }
}
