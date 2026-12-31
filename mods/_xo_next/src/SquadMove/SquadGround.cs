using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Utils;
using Common.AI.General;
using Common.Boards;
using Common.Boards.System;
using Common.Components;
using Common.Mechanics.Factions;
using Xenonauts;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.AI.Layers;
using Xenonauts.GroundCombat.Boards.Natures;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Systems.Actions;
using Xenonauts.GroundCombat.Utils;
using XoOverhaul.SquadMove.Plan;
using XoOverhaul.Strikes;
using XoOverhaul.Tactics.Plan;
using Ground = XoOverhaul.SquadMove.Plan.Ground;

namespace XoOverhaul.SquadMove
{
    // The map as the player knows it. Whoever stands somewhere unseen is not asked for: his tile counts as free, and the game's own move finds out.
    internal sealed class SquadGround
    {
        private const float FAR = 22, CLOSE = 2; // tiles, as in the game's own cover values for the aliens

        private readonly World _world;
        private readonly Entity _player;
        private readonly Board _board;
        private readonly Tactics.Plan.Land _land;
        private readonly List<Entity> _aliens;
        private readonly List<(Strike Strike, Address At, HashSet<Address> Line)> _marks;

        internal SquadGround(World world, Entity player)
        {
            _world = world;
            _player = player;
            _board = world.GetSystem<BoardSystem>().Board;
            _land = Tactics.Terrain.Read(world);
            _aliens = Known(player).ToList();
            _marks = Marks(world, _board);
        }

        internal static Tile TileOf(Address a) => Tactics.TacticsSystem.TileOf(a);
        internal Address At(Tile t) => Address.ConstructTile(t.Floor, t.X, t.Y, _board.BoardParam);

        private static HashSet<Entity> Seen(Entity player) =>
            player.HasVisibleCombatantsAccumulator() ? player.VisibleCombatantsAccumulator().value : player.HasVisibleCombatants() ? player.VisibleCombatants().value : new HashSet<Entity>();

        // The aliens the game shows him in this turn.
        internal static IEnumerable<Entity> Known(Entity player) =>
            Seen(player).Where(e => e != null && e.IsAlive() && e.HasAddress() && e.IsCombatantConscious() && player.IsHostileTo(e));

        internal bool Open(Tile a, Tile b) => _land.Open(a, b);

        internal Ground Of(Tile t, Func<Entity, bool> leaves)
        {
            var p = _board.BoardParam;
            if (t.X < 0 || t.Y < 0 || t.Floor < 0 || t.X >= p.widthInTiles || t.Y >= p.depthInTiles || t.Floor >= p.floors) return default;
            Address a = At(t);
            var g = new Ground { OnMap = a.isValid && ZoneHooks.OnMap(_board, a), Discovered = SightSystem.IsAddressDiscoveredBy(_player, a) };
            if (!g.OnMap || !g.Discovered) return g;
            g.Blocked = _board.IsAnySet(a, Pathing.Impassable | Pathing.Vaultable) || !_board.IsAnySet(a, Pathing.Walkable);
            g.NoStop = _board.IsAnySet(a, Pathing.DontStop | Pathing.Teleporter);
            bool somebody = false;
            foreach (Entity e in _board.GetSlot(a).GetEntities().ToList())
            {
                if (e.IsMemberOfCombatants())
                {
                    if (!e.IsCombatantConscious()) continue;
                    somebody = true;
                    if (!leaves(e) && (e.IsLinkedToController(_player) || Seen(_player).Contains(e))) g.Taken = true;
                }
                else if (e.HasEnvironmentEffect())
                {
                    string file = Strike.FileOf(e);
                    if (file != null && (Strike.OfMark(file) != null || Strike.OfZone(file) != null)) g.Strike = true;
                    else if (Harms(e)) g.Hazard = true;
                }
            }
            if (!somebody && _board.IsAnySet(a, Pathing.Occupied)) g.Blocked = true;
            if (_marks.Any(m => m.Line != null ? m.Line.Contains(a) : Math.Abs(m.At.floor - a.floor) < m.Strike.Zone && m.At.EuclidTileDistanceTo(new Address(m.At.floor, a.i, a.j, p)) <= m.Strike.Zone)) g.Strike = true;
            return g;
        }

        // Fire, gas, smoke that stuns: what the game's own AI calls a hazard, but without his armour, for the whole squad the same.
        private static bool Harms(Entity effect)
        {
            if (effect.HasEnvironmentEffectState() && effect.EnvironmentEffectState().IsInDisabledState()) return false;
            return effect.EnvironmentEffect().OfType<EnvironmentEffect>().Any(x => x.Trigger.Any(t => t is MovementEnvironmentEffectTrigger) && x.Handler.Any(h =>
                h is DamageEnvironmentEffect d && d.Damage is SingleTargetDamage s && s.direct + s.stun + s.morale + s.suppression + s.empDamage + s.armour > 0));
        }

        // Before a mark goes off there is no zone yet, but the player has been told: its future zone counts already.
        private static List<(Strike, Address, HashSet<Address>)> Marks(World world, Board board)
        {
            var marks = new List<(Strike, Address, HashSet<Address>)>();
            var system = world.GetSystem<StrikeSystem>();
            if (system == null) return marks;
            foreach (Entity mark in system.Find(f => Strike.OfMark(f) != null))
            {
                var strike = Strike.OfMark(Strike.FileOf(mark));
                Address at = mark.Address().value;
                if (mark.HasFootprint()) at = mark.Footprint().value.Where(x => x.addressType == AddressType.Centre).OrderBy(x => x.EuclidTileSqrDistanceTo(at)).DefaultIfEmpty(at).First();
                HashSet<Address> line = null;
                if (strike.Line)
                {
                    var from = new Address(at.floor, at.i - 2 * ZoneHooks.Note(mark, ZoneHooks.DI), at.j - 2 * ZoneHooks.Note(mark, ZoneHooks.DJ), at.boardParam);
                    line = new HashSet<Address>(ZoneHooks.LineOf?.Invoke(board, from, at) ?? new List<Address>());
                }
                marks.Add((strike, at, line));
            }
            return marks;
        }

        // 0 = open to all, 1 = nobody can hit him well. Half the average, half the worst, so one open side counts.
        internal float CoverAt(Tile t)
        {
            float sum = 0, least = 1;
            int n = 0;
            Address a = At(t);
            foreach (Entity alien in _aliens)
            {
                Address b = alien.Address().value;
                float far = a.EuclidTileDistanceTo(b);
                if (far > FAR) continue;
                float one;
                if (!_land.Line(t, TileOf(b))) one = 1;
                else if (far <= CLOSE) one = 0;
                else
                {
                    Cover side = _board.Get<Cover>(a + Direction.Construct((b.position - a.position).normalized).ToBoardSpace());
                    one = (side & (Cover.FullCover | Cover.Obstruction)) != 0 ? 1 : (side & Cover.HalfCover) != 0 ? 0.5f : 0;
                }
                sum += one; least = Math.Min(least, one); n++;
            }
            return n == 0 ? 0 : 0.5f * sum / n + 0.5f * least;
        }

        // The way the game shows for a click there: the same call as in its MovementControlFragment, smoke avoided like there.
        internal Path<Position> PathOf(Entity man, Address to)
        {
            var hazard = _world.GetSystem<AISystem>()?.FindLayer<HazardLayer>();
            Optional<Func<Address, float>> extra = Optional<Func<Address, float>>.None;
            if (hazard != null)
            {
                hazard.PrepareForUpdate(man.Controller(), man, "retreat");
                hazard.UpdateValues();
                extra = new Optional<Func<Address, float>>(x => hazard.GetData(x) * GroundCombatConstants.PLANNING_TU_COST_OF_SMOKE / 36f);
            }
            return _world.GetSystem<PathingSystem>().PathPosition(man, man.Address(), to, adjacentTo: false, ignoreObstaclesInShroud: true, extra, limitToTimeUnits: false).GetOrDefault();
        }

        // Where he can go of it now. The answer never hangs on anybody the player does not see.
        internal Way Reach(Entity man, Path<Position> path, Address target, out Address end)
        {
            end = target;
            if (path == null || path.Count < 2 || path.Any(p => p.Action is FlyingAction)) return Way.None;
            float reserve = man.IsTUReservedAndLegal() ? man.ReservedAction().tuCost : 0;
            Address start = man.Address().value;
            var way = path.Select(p => new Stop
            {
                Left = p.TimeUnitsLeft + reserve,
                Legal = p.Address != start && p.IsLegalEndPosition(_board),
                Good = p.Address != start && Of(TileOf(p.Address), e => e == man).Good,
            }).ToList();
            Way result = Budget.Reach(way, reserve, out int index);
            if (result == Way.Shorter) end = path[index].Address;
            return result;
        }
    }
}
