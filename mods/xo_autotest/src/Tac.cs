using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using Artitas;
using Artitas.Core.Utils;
using Artitas.Utils;
using Common.Boards;
using Common.Boards.System;
using Common.Components;
using Common.Content;
using Common.Mechanics.Factions;
using HarmonyLib;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Systems;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Boards.Natures;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Systems.Debugging;
using Xenonauts.GroundCombat.Systems.Objectives;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.Strategy.Components.Ranges;
using Xenonauts.Strategy.Data;

namespace XoAutoTest
{
    /// <summary>
    /// Ground combat for scripts. Tiles are whole tiles "x,z[,floor]" (half-tile slot = 2n+1).
    /// UNIT: name given with spawn/name | soldier[:n] alien[:n] local[:n] (living, in order) | selected | last | id:n | regex over unit names.
    /// TILE: x,z[,floor] | UNIT | UNIT+dx,dz | mark:name | free:UNIT[:n] (nearest free tile, where n x n tiles are free) | far:UNIT:r (farthest free tile within r).
    /// </summary>
    public static class Tac
    {
        private static readonly Dictionary<string, Entity> _names = new Dictionary<string, Entity>(StringComparer.OrdinalIgnoreCase);
        private static readonly Dictionary<string, Address> _marks = new Dictionary<string, Address>(StringComparer.OrdinalIgnoreCase);
        private static readonly Dictionary<string, List<(string name, int x, int z, int f, string unit)>> _saved = new Dictionary<string, List<(string, int, int, int, string)>>(StringComparer.OrdinalIgnoreCase);
        internal static void Reset() { _names.Clear(); _marks.Clear(); _saved.Clear(); _walls.Clear(); LastMove = null; }

        /// <summary>One UNIT, or all living units of a side: alien:*.</summary>
        internal static List<Entity> Units(World w, string s)
        {
            Commands.NeedTactical(w);
            if (s == null || !s.EndsWith(":*")) return new List<Entity> { Unit(w, s) };
            return UnitsOf(Side(w, s.Substring(0, s.Length - 2)) ?? throw new UsageException("that side is not in this mission")).Where(Alive).ToList();
        }

        internal static readonly List<Entity> Killed = new List<Entity>();
        /// <summary>His death act is over: body item dropped, tile free. (He stays in OnBoardGroup until the mission ends.)</summary>
        internal static bool DeathDone(Entity u) => !Alive(u) && !u.World.GetSystem<ActionSystem>().AllActs.Any(x => x.Z.Actor == u) && (!u.HasPathing() || (u.Pathing().value & Pathing.Occupied) == 0);
        /// <summary>The game has decided the mission and plays its last seconds.</summary>
        internal static bool Concluding(World w) { try { return w.FindTagged(GroundCombatConstants.MISSION_CONCLUDING_TAG) != null; } catch { return false; } }

        // ---- units
        public static bool IsUnit(Entity e) => e != null && e.IsMemberOfCombatants();
        public static bool Alive(Entity e) => e.HasHitPoints() && e.HitPoints().Value > e.HitPoints().Minimum;
        public static bool SameTile(Address x, Address y) => x.floor == y.floor && x.i == y.i && x.j == y.j;
        public static List<Entity> UnitsOf(Entity player) => (player?.Controlling() ?? Enumerable.Empty<Entity>()).Where(IsUnit).ToList();
        public static List<Entity> Soldiers(World w) => UnitsOf(Game.Player(w));
        public static string UnitName(Entity e) => e.HasName() ? e.Name().value : "?";
        public static string SideName(Entity e) => e.HasController() ? e.Controller().Value.Name().value : "nobody";
        public static string Describe(Entity e) => e == null ? "null" : UnitName(e) + "#" + e.ID + "[" + SideName(e) + " hp" + (e.HasHitPoints() ? ((int)e.HitPoints().Value).ToString() : "?") + "]";

        public static Entity Side(World w, string s)
        {
            switch ((s ?? "alien").ToLowerInvariant())
            {
                case "alien": case "aliens": return w.GetPlayer(XenonautsConstants.Players.ALIEN);
                case "local": case "local_forces": return w.GetPlayer(XenonautsConstants.Players.LOCAL_FORCES);
                case "enemy_vip": return w.GetPlayer(XenonautsConstants.Players.ENEMY_VIP);
                case "friendly_vip": return w.GetPlayer(XenonautsConstants.Players.FRIENDLY_VIP);
                case "soldier": case "soldiers": case "xenonaut": case "xenonauts": return Game.Player(w);
                default: throw new UsageException("side: soldier | alien | local | enemy_vip | friendly_vip");
            }
        }

        public static Entity Unit(World w, string s) => FindUnit(w, s) ?? throw new UsageException("no unit '" + s + "'");

        public static Entity FindUnit(World w, string s)
        {
            Commands.NeedTactical(w);
            if (string.IsNullOrEmpty(s)) throw new UsageException("which unit?");
            if (_names.TryGetValue(s, out var e))
            {
                if (e == null) throw new UsageException("there is no '" + s + "': his spawn failed, or he was not found again after loading");
                if (e.World != w) throw new UsageException("'" + s + "' belongs to an earlier world (load the save by its name in this script)");
                return e;
            }
            string[] p = s.Split(':'); string k = p[0].ToLowerInvariant(); int n = p.Length > 1 && int.TryParse(p[1], out int x) ? x : 0;
            switch (k)
            {
                case "selected": return Selected(w);
                case "id": return w.FindGroup<CombatantsGroup>().FirstOrDefault(c => c.ID == n);
                case "soldier": return UnitsOf(Side(w, k)).Where(e => Alive(e) && !HomeCrew.Machine(e)).Skip(n).FirstOrDefault(); // soldier:n is a man, machines go by name
                case "alien": case "local": case "enemy_vip": case "friendly_vip": return UnitsOf(Side(w, k)).Where(Alive).Skip(n).FirstOrDefault();
            }
            // a script's own short name that was never given must not hit somebody by chance: "t" once was Victoria, who then shot and killed herself
            if (s.Length < 3) return null;
            var re = Commands.Rx(s);
            return w.FindGroup<CombatantsGroup>().FirstOrDefault(c => re.IsMatch(UnitName(c)));
        }

        public static void Name(string name, Entity e) { _names[name] = e; }

        /// <summary>Entities are new objects after loading. Named units are found again by their tile and name.</summary>
        internal static void RememberNames(string save)
        {
            _saved[save] = _names.Where(k => k.Value != null && k.Value.World == Game.World && k.Value.HasAddress())
                .Select(k => (k.Key, X(k.Value.Address().value), Z(k.Value.Address().value), (int)k.Value.Address().value.floor, UnitName(k.Value))).ToList();
        }
        internal static void RebindNames(string save)
        {
            World w = Game.World;
            if (!Game.IsTactical(w) || !_saved.TryGetValue(save, out var l)) return;
            _names.Clear();
            foreach (var r in l)
            {
                Entity e = w.FindGroup<CombatantsGroup>().FirstOrDefault(c => c.HasAddress() && X(c.Address().value) == r.x && Z(c.Address().value) == r.z && c.Address().value.floor == r.f && UnitName(c) == r.unit);
                _names[r.name] = e; _names["last"] = _names.TryGetValue("last", out var o) ? o : e;
                L.Info("TACTICAL", "after loading: '" + r.name + "' = " + (e == null ? "NOT FOUND at " + r.x + "," + r.z + "," + r.f : Describe(e)));
            }
        }

        public static Entity Selected(World w)
        {
            Entity p = Game.Player(w);
            if (p.HasSelectedCombatant() && p.SelectedCombatant().Value != null) return p.SelectedCombatant().Value;
            return Soldiers(w).FirstOrDefault(Alive);
        }

        // ---- tiles
        public static Board Board(World w) => w.GetSystem<BoardSystem>().Board;
        public static int X(Address a) => BoardParam.SlotsToTiles(a.i);
        public static int Z(Address a) => BoardParam.SlotsToTiles(a.j);
        public static string Str(Address a) => X(a) + "," + Z(a) + "," + a.floor + (a.addressType == AddressType.Centre ? "" : "(slot " + a.i + "," + a.j + ")");
        private static Address At(World w, int x, int z, int f) => Address.ConstructTile(f, x, z, Board(w).BoardParam);
        public static Address Where(Entity e) => e.HasAddress() ? e.Address().value : throw new UsageException(Describe(e) + " has no tile");

        private static bool Coords(string s, out int[] c)
        {
            c = null; var p = s.Split(',');
            if (p.Length < 2 || p.Length > 3) return false;
            var r = new int[3];
            for (int i = 0; i < p.Length; i++) if (!int.TryParse(p[i], NumberStyles.Integer, CultureInfo.InvariantCulture, out r[i])) return false;
            c = r; return true;
        }

        public static Address Tile(World w, string s)
        {
            Commands.NeedTactical(w);
            Address a = RawTile(w, s);
            if (!a.isValid) throw new UsageException("tile " + s + " = " + Str(a) + " is off the map");
            return a;
        }

        private static Address RawTile(World w, string s)
        {
            if (string.IsNullOrEmpty(s)) throw new UsageException("which tile?");
            if (Coords(s, out var c)) return At(w, c[0], c[1], c[2]);
            int plus = s.LastIndexOf('+');
            if (plus > 0 && Coords(s.Substring(plus + 1), out var d)) { var b = RawTile(w, s.Substring(0, plus)); return At(w, X(b) + d[0], Z(b) + d[1], b.floor + d[2]); }
            if (s.StartsWith("mark:")) return _marks.TryGetValue(s.Substring(5), out var m) ? m : throw new UsageException("no mark '" + s.Substring(5) + "'");
            if (s.StartsWith("free:") || s.StartsWith("far:"))
            {
                bool far = s[1] == 'a'; string rest = s.Substring(s.IndexOf(':') + 1); int n = 1; int colon = rest.LastIndexOf(':');
                // soldier:0 has a colon of its own: only the last of two (or one after a name) is ours
                if (colon > 0 && int.TryParse(rest.Substring(colon + 1), out int v) && (rest.IndexOf(':') != colon || !HasIndex(rest.Substring(0, colon)))) { n = v; rest = rest.Substring(0, colon); }
                var centre = RawTile(w, rest);
                if (far)
                {
                    var l = FreeTilesAround(w, centre, n, 4000).Where(t => !SameTile(t, centre)).ToList();
                    return l.Count > 0 ? l[l.Count - 1] : throw new UsageException("no free tile for " + s);
                }
                // near him first, then the whole floor: a town has few open squares
                foreach (int r in new[] { 25, WholeMap(w) })
                    foreach (var t in FreeTilesAround(w, centre, r, int.MaxValue)) if (!SameTile(t, centre) && (n < 2 || Roomy(w, t, n))) return t;
                int most = n - 1; while (most > 1 && !FreeTilesAround(w, centre, WholeMap(w), int.MaxValue).Any(t => Roomy(w, t, most))) most--;
                throw new UsageException("no free tile for " + s + " on this floor of the map; the largest free square is " + most + " x " + most);
            }
            return Where(Unit(w, s));
        }
        private static bool HasIndex(string k) => k == "soldier" || k == "alien" || k == "local" || k == "id" || k == "enemy_vip" || k == "friendly_vip";

        /// <summary>n x n tiles around t are free, also the half-tile slots between them (walls).</summary>
        private static bool Roomy(World w, Address t, int n)
        {
            int h = n / 2; Board b = Board(w);
            for (int x = -h; x <= h; x++) for (int z = -h; z <= h; z++) if (!Free(w, At(w, X(t) + x, Z(t) + z, t.floor))) return false;
            for (int i = -2 * h; i <= 2 * h; i++) for (int j = -2 * h; j <= 2 * h; j++)
                { var a = new Address(t.floor, t.i + i, t.j + j, t.boardParam); if (!a.isValid || b.IsAnySet(a, Pathing.Impassable)) return false; }
            return true;
        }

        private static int WholeMap(World w) => Math.Max(BoardParam.SlotsToTiles(Board(w).BoardParam.width), BoardParam.SlotsToTiles(Board(w).BoardParam.depth));

        /// <summary>A firing lane: marks NAME.from and NAME.to, n tiles apart in a straight line with nothing and nobody in between, and
        /// NAME.side, NAME.side2 beside or behind the shooter for those who wait. Towns have no large empty square, but always a street.</summary>
        internal static void Lane(World w, string name, Entity near, int n)
        {
            if (n < 2 || n > 20) throw new UsageException("lane NAME UNIT 2..20");
            var at = Where(near); var sight = new LineOfSight(w.GetSystem<GCBoardSystem>().Probe);
            var people = w.FindGroup<CombatantsGroup>().Where(u => u != near && Alive(u) && u.HasAddress() && u.Address().value.floor == at.floor).Select(u => (x: X(u.Address().value), z: Z(u.Address().value))).ToList();
            foreach (int r in new[] { 25, WholeMap(w) })
            {
                var starts = FreeTilesAround(w, at, r, int.MaxValue);
                for (int air = 1; air >= 0; air--)   // first with a free tile on both sides and nobody close, then just the line itself
                    foreach (var a in starts) foreach (var d in new[] { (x: 1, z: 0), (x: 0, z: 1), (x: -1, z: 0), (x: 0, z: -1) })
                    {
                        if (!Clear(w, a, d.x, d.z, n, air, people)) continue;
                        var b = At(w, X(a) + d.x * n, Z(a) + d.z * n, a.floor);
                        if (!sight.CanSee(a, b, 360f)) continue;
                        var wait = new List<Address>();
                        for (int back = 0; back <= 3 && wait.Count < 2; back++) foreach (int q in new[] { 2, -2, 3, -3 })
                        {
                            var t = At(w, X(a) - d.x * back + d.z * q, Z(a) - d.z * back + d.x * q, a.floor);
                            if (wait.Count < 2 && Free(w, t)) wait.Add(t);
                        }
                        if (wait.Count < 2) continue;
                        Mark(name + ".from", a); Mark(name + ".to", b); Mark(name + ".side", wait[0]); Mark(name + ".side2", wait[1]);
                        if (air == 0) L.Warn("TACTICAL", "lane " + name + " is narrow or has people beside it: stray bullets may hit something");
                        return;
                    }
            }
            throw new UsageException("no straight free line of " + (n + 1) + " tiles on this floor of the map");
        }

        private static bool Clear(World w, Address a, int dx, int dz, int n, int air, List<(int x, int z)> people)
        {
            Board b = Board(w);
            for (int k = 0; k <= n; k++) for (int q = -air; q <= air; q++) if (!Free(w, At(w, X(a) + dx * k + dz * q, Z(a) + dz * k + dx * q, a.floor))) return false;
            // the half-tile slots hold the walls and fences
            for (int k = 0; k <= 2 * n; k++) for (int q = -2 * air - (1 - air); q <= 2 * air + (1 - air); q++)
                { var s = new Address(a.floor, a.i + dx * k + dz * q, a.j + dz * k + dx * q, a.boardParam); if (!s.isValid || b.IsAnySet(s, Pathing.Impassable)) return false; }
            if (air > 0) foreach (var p in people)
                { int along = (p.x - X(a)) * dx + (p.z - Z(a)) * dz, side = (p.x - X(a)) * dz + (p.z - Z(a)) * dx; if (along >= -2 && along <= n + 3 && Math.Abs(side) <= 3) return false; }
            return true;
        }

        public static void Mark(string name, Address a) { _marks[name] = a; L.Info("TACTICAL", "mark " + name + " = " + Str(a)); }

        /// <summary>Every combatant standing in the slot of this tile, whatever its footprint.</summary>
        public static List<Entity> UnitsIn(World w, Address a) => a.isValid ? Board(w).GetEntitiesIn(a).Where(IsUnit).Distinct().ToList() : new List<Entity>();
        public static bool Blocked(World w, Address a) { Board b = Board(w); return !a.isValid || !b.IsAnySet(a, Pathing.Walkable) || b.IsAnySet(a, Pathing.Impassable | Pathing.Occupied); }
        public static bool Free(World w, Address a) { try { return a.isValid && !Blocked(w, a) && UnitsIn(w, a).Count == 0; } catch { return false; } }

        public static List<Address> FreeTilesAround(World w, Address centre, int radius, int count)
        {
            var res = new List<Address>(); int cx = X(centre), cz = Z(centre);
            for (int x = -radius; x <= radius; x++) for (int z = -radius; z <= radius; z++)
                { var a = At(w, cx + x, cz + z, centre.floor); if (Free(w, a)) res.Add(a); }
            return res.OrderBy(a => a.EuclidTileDistanceTo(centre)).Take(count).ToList();
        }

        /// <summary>Whole tiles the game has registered this unit on: in its footprint AND in the board slot.</summary>
        public static List<Address> Footprint(World w, Entity e) =>
            !e.HasFootprint() ? new List<Address>() : e.Footprint().value.Where(a => a.isValid && a.addressType == AddressType.Centre && UnitsIn(w, a).Contains(e)).OrderBy(a => a.id).ToList();

        // ---- what can be shot to pieces: walls, fences, furniture
        private static readonly Dictionary<Entity, float> _walls = new Dictionary<Entity, float>();
        private static List<Entity> Walls(World w, Address c, int r, bool blocking)
        {
            Board b = Board(w); var l = new HashSet<Entity>();
            for (int i = -2 * r; i <= 2 * r; i++) for (int j = -2 * r; j <= 2 * r; j++)
            {
                var a = new Address(c.floor, c.i + i, c.j + j, c.boardParam);
                if (!a.isValid || blocking && !b.IsAnySet(a, Pathing.Impassable)) continue;
                foreach (var e in b.GetSlot(a)?.GetEntities() ?? Enumerable.Empty<Entity>()) if (e != null && e.HasHitPoints() && e.HitPoints().Value > 0 && !e.HasTimeUnits()) l.Add(e);
            }
            return l.ToList();
        }
        internal static void WallSpot(World w, string name, Address near, int r)
        {
            var best = FreeTilesAround(w, near, 30, int.MaxValue).Select(t => (t, n: Walls(w, t, r, true).Count)).OrderByDescending(x => x.n).FirstOrDefault();
            if (best.n == 0) throw new UsageException("nothing that can be shot to pieces within 30 tiles");
            Mark(name, best.t); L.Info("TACTICAL", best.n + " walls or props around it");
        }
        /// <summary>The free tile near by with the most of one kind of thing around it (by template path), such as the cabbages of a farm.</summary>
        internal static void ThingSpot(World w, string name, string what, Address near, int r)
        {
            Board b = Board(w); var re = Commands.Rx(what);
            var hit = new Dictionary<Entity, bool>();
            bool Is(Entity e) { if (e == null) return false; if (!hit.TryGetValue(e, out bool yes)) hit[e] = yes = re.IsMatch(Gear.PathOf(e) ?? ""); return yes; }
            int Around(Address t) { int n = 0; for (int x = -r; x <= r; x++) for (int z = -r; z <= r; z++) { var a = At(w, X(t) + x, Z(t) + z, t.floor); if (a.isValid && (b.GetSlot(a)?.GetEntities() ?? Enumerable.Empty<Entity>()).Any(Is)) n++; } return n; }
            var best = FreeTilesAround(w, near, WholeMap(w), int.MaxValue).Select(t => (t, n: Around(t))).OrderByDescending(x => x.n).FirstOrDefault();
            if (best.n == 0) throw new UsageException("nothing that matches " + what + " on this floor. There is: " + string.Join(", ", hit.Keys.Select(e => System.IO.Path.GetFileNameWithoutExtension(Gear.PathOf(e) ?? "?")).Distinct().OrderBy(x => x).Take(80)));
            Mark(name, best.t); L.Info("TACTICAL", best.n + " tiles with it around " + Str(best.t));
        }
        internal static void NoteWalls(World w, Address c, int r)
        {
            _walls.Clear(); foreach (var e in Walls(w, c, r, false)) _walls[e] = e.HitPoints().Value;
            L.Info("TACTICAL", _walls.Count + " walls, props and floors noted around " + Str(c));
        }
        internal static int WallsLost(World w)
        {
            if (_walls.Count == 0) throw new UsageException("cmd notewalls first (not across a load)");
            var gone = _walls.Where(k => k.Key.World != w || !k.Key.HasHitPoints() || k.Key.HitPoints().Value <= 0).ToList();
            int hurt = _walls.Count(k => !gone.Contains(k) && k.Key.HitPoints().Value < k.Value);
            L.Info("CHECK", gone.Count + " destroyed, " + hurt + " damaged of " + _walls.Count);
            return gone.Count + hurt;
        }

        internal static void DumpBoard(World w, Address c, int r)
        {
            L.Info("BOARD", "around " + Str(c) + ", x to the right, z up. # impassable, _ no floor, . free, letter = unit, o = occupied without a unit");
            var who = new Dictionary<Entity, char>();
            for (int z = r; z >= -r; z--)
            {
                var sb = new StringBuilder();
                for (int x = -r; x <= r; x++)
                {
                    var a = At(w, X(c) + x, Z(c) + z, c.floor); char ch;
                    if (!a.isValid) ch = ' ';
                    else
                    {
                        var u = UnitsIn(w, a).FirstOrDefault(); Board b = Board(w);
                        if (u != null) { if (!who.TryGetValue(u, out ch)) who[u] = ch = (char)('A' + who.Count % 26); }
                        else ch = b.IsAnySet(a, Pathing.Occupied) ? 'o' : b.IsAnySet(a, Pathing.Impassable) ? '#' : !b.IsAnySet(a, Pathing.Walkable) ? '_' : '.';
                    }
                    sb.Append(ch).Append(' ');
                }
                L.Info("BOARD", (Z(c) + z).ToString().PadLeft(4) + " " + sb);
            }
            foreach (var kv in who) L.Info("BOARD", kv.Value + " = " + Describe(kv.Key) + " middle " + (kv.Key.HasAddress() ? Str(kv.Key.Address().value) : "-") + ", " + Footprint(w, kv.Key).Count + " tile(s)");
        }

        // ---- values
        /// <summary>The shield number on the HUD: hit points of the worn armour, used up by hits.</summary>
        public static float Armour(Entity e) { Entity a = e.HasWearing() ? e.Wearing().Value : null; return a != null && a.HasHitPoints() ? a.HitPoints().Value : 0; }
        /// <summary>Resistance in percent, body + worn armour.</summary>
        public static float Resist(Entity e, string type) =>
            Xenonauts.GroundCombat.Abilities.SingleTargetDamage.DamageResistance(new DamageTypeComponent { value = type }, e);
        /// <summary>Name and template path of what the unit holds.</summary>
        public static string InHand(Entity e)
        {
            Entity i = e.HasActiveItem() ? e.ActiveItem().Value : e.HasMainHand() ? e.MainHand().Value : null;
            return i == null ? "" : ItemText(i);
        }
        public static string ItemText(Entity i) => (i.HasName() ? i.Name().value : "?") + " | " + (TemplatePath(i) ?? "?");
        public static string TemplatePath(Entity e) => Gear.PathOf(e);

        internal static void Info(World w, Entity e)
        {
            var sb = new StringBuilder(Describe(e));
            sb.Append(" template=").Append(TemplatePath(e) ?? "?");
            sb.Append(" tile=").Append(e.HasAddress() ? Str(e.Address().value) : "none").Append(" onboard=").Append(e.IsMemberOfOnBoard()).Append(" conscious=").Append(e.IsCombatantConscious());
            if (e.HasHitPoints()) sb.Append(" hp=").Append(e.HitPoints().Value).Append('/').Append(e.HitPoints().Maximum);
            if (e.HasTimeUnits()) sb.Append(" tu=").Append(e.TimeUnits().Value).Append('/').Append(e.TimeUnits().Maximum);
            if (e.HasStun()) sb.Append(" stun=").Append(e.Stun().Value);
            sb.Append(" armour=").Append(Armour(e)).Append(" (").Append(e.HasWearing() && e.Wearing().Value != null ? ItemText(e.Wearing().Value) : "wears nothing").Append(')');
            sb.Append(" hand=").Append(InHand(e));
            if (e.HasFootprint()) sb.Append(" footprint=").Append(e.Footprint().value.Count).Append(" slots valid=").Append(e.Footprint().isValid).Append(" tiles=").Append(string.Join(" ", Footprint(w, e).Select(Str)));
            L.Info("UNIT", sb.ToString());
        }

        // ---- moving
        internal sealed class MoveResult { public Entity Who; public Address From, To, End; public float TuBefore, TuAfter; public bool Path; public float PathCost; public bool Done; public float Cost => TuBefore - TuAfter; }
        internal static MoveResult LastMove;
        internal static MoveResult Moved() => LastMove != null && LastMove.Done ? LastMove : throw new UsageException("no finished move step before this");

        /// <summary>TU cost of the way the game's own move order would take, or null when there is none.</summary>
        public static float? PathCost(World w, Entity e, Address to, Address? from = null)
        {
            var p = w.GetSystem<PathingSystem>().PathPosition(e, from ?? Where(e), to, false, false, default(Optional<Func<Address, float>>), limitToTimeUnits: false);
            return p.IsSet && p.Value.Count > 1 && SameTile(p.Value[p.Value.Count - 1].Address, to) ? p.Value.Cost : (float?)null;
        }

        internal static void OrderMove(World w, Entity e, Address to)
        {
            float? c = PathCost(w, e, to);
            LastMove = new MoveResult { Who = e, From = Where(e), To = to, TuBefore = e.HasTimeUnits() ? e.TimeUnits().Value : 0, Path = c.HasValue, PathCost = c ?? 0 };
            L.Info("MOVE", Describe(e) + " " + Str(LastMove.From) + " -> " + Str(to) + ", path " + (c.HasValue ? "costs " + c.Value + " of " + LastMove.TuBefore + " TU" : "NONE"));
            w.HandleEvent(new MoveToActParameters(e, to, limitPathToNewSightings: false).CreateActCommand(true, true));
        }

        internal static void EndMove(World w)
        {
            var m = LastMove; m.End = m.Who.HasAddress() ? m.Who.Address().value : m.From; m.TuAfter = m.Who.HasTimeUnits() ? m.Who.TimeUnits().Value : 0; m.Done = true;
            L.Info("MOVE", Describe(m.Who) + " stands at " + Str(m.End) + (SameTile(m.End, m.To) ? ", arrived" : ", NOT arrived") + ", cost " + m.Cost + " TU");
        }

        /// <summary>Every tile he would cover must be free of other living units: two on one tile confuse the board, sight and every later step.</summary>
        internal static void NobodyThere(World w, Entity e, Address to)
        {
            var from = Where(e); var tiles = Footprint(w, e).Select(a => At(w, X(to) + X(a) - X(from), Z(to) + Z(a) - Z(from), to.floor + a.floor - from.floor)).Concat(new[] { to });
            foreach (var t in tiles)
            {
                Entity other = UnitsIn(w, t).FirstOrDefault(u => u != e && Alive(u));
                if (other != null) throw new UsageException("tile " + Str(t) + " is taken by " + Describe(other));
            }
        }

        /// <summary>Instant relocation without a movement report: no reaction fire.</summary>
        internal static void Put(Entity e, Address to)
        {
            e.AddTransformation(to.position + Board(e.World).GetTotalMaxOffsetVector3(to), e.Transformation().rotation);
            if (!e.HasAddress() || !e.Address().value.Equals(to)) e.AddAddress(to);
        }

        /// <summary>Turns him at once. The board makes Direction from the transformation (as in TurnAct) and SightSystem hears that, so sight, fog and models follow.
        /// Without TurnAct: no TU, no report, so no reaction fire. Returns whether he sees the tile now.</summary>
        internal static void Face(Entity u, Address at)
        {
            Vector3 d = at.position - u.Address().value.position; d.y = 0;
            if (d.sqrMagnitude < 0.01f) throw new UsageException("both stand on one tile");
            var dir = Direction.Construct(d.normalized);
            u.AddTransformation(u.Transformation().position, dir.ToRotationAroundUp());
            if ((int)u.Direction().value != (int)dir) throw new UsageException(Describe(u) + " does not turn");
            L.Info("TACTICAL", Describe(u) + " looks " + dir + " to " + Str(at) + (u.World.GetSystem<SightSystem>().CalculateIsAddressVisibleFor(u, at) ? ", sees that tile" : ", does NOT see that tile"));
        }

        /// <summary>By the game's own rule now, not "seen this turn": null or the one of our side who sees him.</summary>
        internal static Entity Watcher(Entity target)
        {
            var sight = target.World.GetSystem<SightSystem>();
            return target.World.FindGroup<LocalPlayersGroup>().SelectMany(UnitsOf).FirstOrDefault(s => Alive(s) && (s == target || sight.CalculateIsCombatantVisibleFor(s, target)));
        }

        // ---- spawning
        private static List<AssetReference<Template>> _loadouts, _actors;
        /// <summary>Loadout files; vanilla stems are species^group^rank^loadout.</summary>
        public static List<AssetReference<Template>> Loadouts() =>
            _loadouts ?? (_loadouts = AssetReference.Directory<Template>("loadout/combatant", default, SearchOption.AllDirectories, GameScreens.Strategy).ToList());
        /// <summary>Ground-combat bodies: actor/combatant/species/group/rank/name.</summary>
        public static List<AssetReference<Template>> Actors() =>
            _actors ?? (_actors = AssetReference.Directory<Template>("actor/combatant", default, SearchOption.AllDirectories, GameScreens.GroundCombat).ToList());

        /// <summary>By exact file name (the ^ in it is no regex then), else by regex over the file names.</summary>
        private static AssetReference<Template> Loadout(string s)
        {
            var re = Commands.Rx(s);
            return Loadouts().FirstOrDefault(x => string.Equals(StrategyTools.Stem(x), s, StringComparison.OrdinalIgnoreCase)) ?? Loadouts().FirstOrDefault(x => re.IsMatch(StrategyTools.Stem(x) ?? ""));
        }

        private static string[] ActorParts(AssetReference<Template> r)
        {
            string p = (StrategyTools.RelPath(r) ?? "").Replace('\\', '/').Replace(".json", ""); int i = p.IndexOf("actor/combatant/", StringComparison.OrdinalIgnoreCase);
            var a = (i < 0 ? p : p.Substring(i + 16)).Split('/');
            return a.Length == 4 ? a : null;
        }

        /// <summary>Name = makes the game pick exactly this body file (CombatantTemplateKey: species/group/rank/name).</summary>
        private sealed class NamedProducer : ITemplateProducer
        {
            public ITemplateProducer Inner; public string Name;
            public IEnumerable<IReference<Template>> Produce(Entity context, System.Random rng) =>
                Inner.Produce(context, rng).Select(r => { var t = r.Get(); t.Add(new NameComponent { value = Name }); return r; }).ToList();
            public object Clone() => new NamedProducer { Inner = Inner, Name = Name };
        }

        private static List<AssetReference<Template>> _ours;
        /// <summary>The campaign's own template for a xenonaut unit (machines: by file name, then by Rank; people: by rank). Stats and kit come from it.</summary>
        private static AssetReference<Template> Ours(string species, string stem, string rank)
        {
            _ours = _ours ?? AssetReference.Directory<Template>("actor/combatant", default, SearchOption.AllDirectories, GameScreens.Strategy).ToList();
            string At(AssetReference<Template> x) => (StrategyTools.RelPath(x) ?? "").Replace('\\', '/').ToLowerInvariant();
            string Flat(string x) => (x ?? "").Replace("_", "").ToLowerInvariant();
            var l = _ours.Where(x => At(x).Contains("actor/combatant/" + species.ToLowerInvariant() + "/xenonauts/")).ToList();
            if (species == "human") return l.FirstOrDefault(x => At(x).Contains("/rank/") && Flat(StrategyTools.Stem(x)) == Flat(rank)) ?? l.FirstOrDefault(x => StrategyTools.Stem(x) == "generated_soldier");
            return l.FirstOrDefault(x => stem != null && Flat(StrategyTools.Stem(x)) == Flat(stem)) ?? l.FirstOrDefault(x => Flat(StrategyTools.Stem(x)) == Flat(rank)) ?? l.FirstOrDefault(x => Flat(x.Get().Get<Rank>()?.value) == Flat(rank));
        }

        /// <summary>what = a body path (mechanical/xenonaut/mars/default) or a regex over loadout stems (brute.*melee). loadoutRx overrides the kit.</summary>
        public static List<Entity> Spawn(World w, string what, Entity player, Address tile, string loadoutRx)
        {
            // nothing of this was loaded with the mission
            var cfg = AssetReference.ContentManager.GetConfig(); var old = cfg.loadingRule;
            try { cfg.loadingRule = Common.Content.DataStructures.LoadingRule.Immediate; Spawning = true; return SpawnNow(w, what, player, tile, loadoutRx); }
            finally { cfg.loadingRule = old; Spawning = false; }
        }

        internal static bool Spawning;

        private static List<Entity> SpawnNow(World w, string what, Entity player, Address tile, string loadoutRx)
        {
            if (player == null) throw new UsageException("that side is not in this mission");
            string s, g, r, name = null; AssetReference<Template> lo = null, ours = null;
            string Stem(AssetReference<Template> x) => StrategyTools.Stem(x) ?? "";
            if (loadoutRx != null) lo = Loadout(loadoutRx) ?? throw new UsageException("no loadout matches " + loadoutRx);
            if (what.Contains("/"))
            {
                string want = what.Replace(".json", "").Trim('/'); int i = want.IndexOf("actor/combatant/", StringComparison.OrdinalIgnoreCase); if (i >= 0) want = want.Substring(i + 16);
                var body = Actors().Select(ActorParts).FirstOrDefault(p => p != null && string.Equals(string.Join("/", p), want, StringComparison.OrdinalIgnoreCase)) ?? throw new UsageException("no body file actor/combatant/" + want);
                s = body[0]; g = body[1]; r = body[2]; name = body[3];
                if (g == "xenonaut" && s != "human")
                {
                    ours = Ours(s, lo == null ? null : Stem(lo).Split('^').Last(), r) ?? throw new UsageException("no unit of the campaign for the body " + want);
                    lo = lo ?? Loadouts().FirstOrDefault(x => Stem(x).StartsWith(s + "^" + g + "^", StringComparison.OrdinalIgnoreCase) && string.Equals(Stem(x).Split('^').Last(), Stem(ours), StringComparison.OrdinalIgnoreCase));
                }
                // kit: same name as the body, else the closest vanilla file name
                foreach (var pre in new[] { name + "$", s + "\\^" + g + "\\^" + r + "\\^", s + "\\^" + g + "\\^[^^]*\\^" + r + "$", s + "\\^" + g + "\\^", s + "\\^" })
                    lo = lo ?? Loadouts().FirstOrDefault(x => System.Text.RegularExpressions.Regex.IsMatch(Stem(x), "^" + pre, System.Text.RegularExpressions.RegexOptions.IgnoreCase));
            }
            else
            {
                var src = Loadout(what) ?? throw new UsageException("no loadout matches " + what);
                lo = lo ?? src;
                string[] p = Stem(src).Split('^');
                if (p.Length < 3) throw new UsageException("loadout " + Stem(src) + " does not name a body: give the body path instead, with loadout=" + Stem(src));
                s = p[0]; g = p[1]; r = p[2];
                // our machines: mechanical^xenonaut^default^xo_tank_hunter is the unit xo_tank_hunter, whose Rank xo_tank names the body
                if (g == "xenonaut" && s != "human" && p.Length > 3 && (ours = Ours(s, p[3], p[3])) != null) r = ours.Get().Get<Rank>()?.value ?? r;
                // machines: mechanical^xenonaut^default^mars stands in the folder .../mars/
                if (p.Length > 3 && !Actors().Select(ActorParts).Any(a => a != null && a[0] == s && a[1] == g && a[2] == r) && Actors().Select(ActorParts).Any(a => a != null && a[0] == s && a[1] == g && a[2] == p[3])) r = p[3];
            }
            if (lo == null) throw new UsageException("no loadout found, give loadout=<regex>");
            if (g == "xenonaut" && ours == null) ours = Ours(s, null, r) ?? throw new UsageException("no unit of the campaign for " + s + "/" + g + "/" + r);
            // GenerateActor gives everybody of ours with a combat rating a portrait through StrategyPortraitLayerManagementSystem, which a mission does not
            // have (NullReferenceException). So he goes in with rating 0; the game sets the rating by rank right afterwards. He has no portrait on the HUD.
            var data = ours == null ? Optional<IReference<Template>>.None : new Optional<IReference<Template>>(Reference.Live(ours.Get().Wrap().Add(new CombatRating(0f, 0f, 0f)).Add(new Rank { value = r })));
            ITemplateProducer prod = new CombatantProducer
            {
                actorDataRef = data,
                species = new Species { value = s }, group = new RoleGroup { value = g }, rank = new Rank { value = r },
                aiArchetype = AIArchetypeComponent.AI_AGGRESSIVE,
                loadout = ((IReference<ITemplateProducer>)Reference.Live<ITemplateProducer>(new CombatantLoadoutProducer { value = lo })).AsOptional(),
            };
            if (name != null && name != "default") prod = new NamedProducer { Inner = prod, Name = name };
            Entity region = w.FindGroup<SpawnPointsGroup>().FirstOrDefault() ?? throw new Exception("map has no spawn regions");
            var allot = new GroundCombatInitialization.SpawnRegionAllotment
            {
                SpawnPoint = new SpawnPointComponent { Number = 1, Player = (XenonautsConstants.Players)player.Name().value, Target = SpawnTarget.ANY },
                SpawnRegion = region, Spawned = 0, RemainingOptions = new List<Address> { tile },
            };
            GroundCombatInitialization.GenerateSpawnPointRestrictions restr = (p, c, t) => new[] { new SpawnPointComponent() };
            Optional<Entity> req = w.GetSystem<CampaignLogicSystem>().Campaign;
            // the way vanilla reinforcements arrive (ReinforcementsSystem.SpawnInCombatant), on a tile of our choice
            {
                var res = (List<Entity>)AccessTools.Method(typeof(ReinforcementsSystem), "SpawnCombatant").Invoke(w.GetSystem<ReinforcementsSystem>(), new object[]
                    { Reference.Live<ITemplateProducer>(prod), w.GetMission(), player, req, new List<GroundCombatInitialization.SpawnRegionAllotment> { allot }, restr, false }) ?? new List<Entity>();
                if (res.Count == 0) throw new Exception("the game placed nobody");
                foreach (var e in res) if (e.HasTimeUnits()) e.TimeUnitsToMaximum();
                Name("last", res[res.Count - 1]);
                foreach (var e in res) L.Info("TACTICAL", "spawned " + s + "/" + g + "/" + r + "/" + (name ?? "default") + " with " + Stem(lo) + " -> " + Describe(e) + " at " + (e.HasAddress() ? Str(e.Address().value) : "no tile"));
                return res;
            }
        }

        // ---- mission
        public static void RevealAll(World w) => GCVisualizationSightSystem.RevealAll(Game.Player(w));
        public static Camera MapCamera() { var c = UnityEngine.Object.FindObjectOfType<Xenonauts.Common.Camera.XenonautsCamera>(); return c == null ? Camera.main : c.GetComponent<Camera>(); }
        public static void Focus(World w, Entity unit) => Focus(w, unit.Address().value);
        public static void Focus(World w, Address at) => w.HandleEvent(new MoveToCameraCommand(at.position));
        public static void Zoom(World w, int level)
        {
            if (level < 0 || level >= GroundCombatConstants.CAMERA_ZOOM_LEVELS.Count) throw new UsageException("zoom 0.." + (GroundCombatConstants.CAMERA_ZOOM_LEVELS.Count - 1));
            int now = (int)HarmonyLib.AccessTools.Field(typeof(GroundCombatCameraSystem), "_currentZoomLevelIndex").GetValue(w.GetSystem<GroundCombatCameraSystem>());
            if (now != level) w.HandleEvent(new ChangeCameraZoomLevelCommand(level - now));
        }

        /// <summary>Win now: complete the "cheatable" objectives, kill everyone on the enemy team, end the turn. True when the turn ended.</summary>
        public static bool Win(World w)
        {
            Entity p = Game.Player(w); int killed = 0;
            foreach (var side in new[] { w.GetPlayer(XenonautsConstants.Players.ALIEN), w.GetPlayer(XenonautsConstants.Players.ENEMY_VIP) })
                foreach (var u in UnitsOf(side).Where(Alive)) { u.HitPointsToMinimum(); killed++; }
            var wins = (p.Objectives() ?? Enumerable.Empty<object>()).OfType<ICheatWin>().ToList();
            foreach (var o in wins) o.CheatWin();
            bool ended = w.GetSystem<Xenonauts.UI.GroundCombatUIStateSystem>().TryEndTurn(w, p);
            L.Info("TACTICAL", "win: " + wins.Count + " objective(s) completed, " + killed + " enemies killed, turn ended=" + ended);
            return ended;
        }
    }
}
