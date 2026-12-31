using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Common.Boards;
using Common.Boards.System;
using TMPro;
using UnityEngine;
using UnityEngine.UI;
using Xenonauts.GroundCombat.UI;
using Xenonauts.GroundCombat.UI.Systems;
using Object = UnityEngine.Object;

namespace XoOverhaul.SquadMove
{
    // What the player sees of the choice: the game's own ring under each chosen man, a bar on his portrait, a sign on each planned tile (SquadSigns).
    // Rings, and the frames that stand in for the signs if those cannot be made, come from the game's own commands, which keep them out of the save.
    internal sealed class SquadMarks
    {
        private static readonly Color BAR = new Color(1f, 0.72f, 0.2f, 0.95f);

        private readonly World _world;
        private readonly Dictionary<Entity, (Entity Ring, Address At)> _rings = new Dictionary<Entity, (Entity, Address)>();
        private readonly Dictionary<Entity, (Address At, bool Reached, bool Leader, Entity Frame)> _tiles = new Dictionary<Entity, (Address, bool, bool, Entity)>();
        private readonly Dictionary<GCControlledActorController, GameObject> _bars = new Dictionary<GCControlledActorController, GameObject>();
        private GCControlledActorsFragment _strip;
        private SquadSigns _signs;
        private bool _plain; // no signs in this mission, the game's frames instead

        internal SquadMarks(World world) => _world = world;

        internal int Rings => _rings.Count(r => r.Value.Ring != null && r.Value.Ring.IsAlive());
        internal int Frames => _plain ? _tiles.Count(t => t.Value.Frame != null && t.Value.Frame.IsAlive()) : _signs?.Count ?? 0;
        internal int Reached => _tiles.Count(t => t.Value.Reached);
        internal bool Plain => _plain;
        internal int Bars => _bars.Count(b => b.Value != null && b.Value.activeInHierarchy);

        private static void Delete(Entity e) { if (e != null && e.IsAlive()) e.Delete(); }

        // The selected man has the game's ring already.
        internal void Choice(ICollection<Entity> extras, bool portraits)
        {
            foreach (Entity gone in _rings.Keys.Where(m => !extras.Contains(m)).ToList()) { Delete(_rings[gone].Ring); _rings.Remove(gone); }
            foreach (Entity man in extras)
            {
                Address at = man.Address().value;
                if (at.addressType != AddressType.Centre) continue; // between two tiles, the ring follows with the next
                if (_rings.TryGetValue(man, out var old) && old.Ring.IsAlive())
                {
                    if (old.At == at) continue;
                    old.Ring.AddTransformation(at.position + _world.GetSystem<BoardSystem>().Board.GetTotalMaxOffsetVector3(at));
                    _rings[man] = (old.Ring, at);
                    continue;
                }
                var ring = new CreateHaloCommand { address = at, variant = "selected", hideable = false };
                _world.HandleEvent(ring);
                if (ring.element != null) _rings[man] = (ring.element, at);
            }
            if (portraits) Portraits(extras);
        }

        // The game takes portraits away and gives them to others, so this is looked at again and again while a choice stands.
        private void Portraits(ICollection<Entity> extras)
        {
            if (_strip == null)
            {
                if (extras.Count == 0) return;
                if (Strip() == null) return;
            }
            var wanted = new HashSet<GCControlledActorController>();
            foreach (Entity man in extras)
            {
                var portrait = _strip.FindMinitabForActor(man);
                if (portrait.IsSet && portrait.Value != null) wanted.Add(portrait.Value);
            }
            foreach (var p in _bars.Keys.Where(p => p == null).ToList()) _bars.Remove(p);
            foreach (var p in wanted.Where(p => !_bars.TryGetValue(p, out var bar) || bar == null).ToList()) _bars[p] = Bar(p);
            foreach (var p in _bars) if (p.Value != null && p.Value.activeSelf != wanted.Contains(p.Key)) p.Value.SetActive(wanted.Contains(p.Key));
        }

        private static GameObject Bar(GCControlledActorController portrait)
        {
            var bar = new GameObject("xo_squad", typeof(RectTransform), typeof(Image), typeof(LayoutElement));
            var place = (RectTransform)bar.transform;
            place.SetParent(portrait.ToggleSelected.transform, false);
            place.anchorMin = new Vector2(0, 1);
            place.anchorMax = new Vector2(1, 1);
            place.pivot = new Vector2(0.5f, 1);
            place.sizeDelta = new Vector2(0, 5);
            place.anchoredPosition = Vector2.zero;
            place.SetAsLastSibling();
            bar.GetComponent<LayoutElement>().ignoreLayout = true;
            var image = bar.GetComponent<Image>();
            image.color = BAR;
            image.raycastTarget = false; // clicks go to the portrait
            return bar;
        }

        // reached = he gets there in this turn.
        internal void Frame(Entity man, Address tile, bool reached, bool leader)
        {
            if (_tiles.TryGetValue(man, out var old))
            {
                if (old.At == tile && old.Reached == reached && old.Leader == leader) return;
                Delete(old.Frame);
            }
            _tiles[man] = (tile, reached, leader, null);
            if (!_plain)
            {
                try
                {
                    if (_signs == null) _signs = new SquadSigns(_world, Strip()?.GetComponentInChildren<TMP_Text>(true)?.font, Fall);
                    _signs.Put(man, tile, reached, leader);
                    return;
                }
                catch (Exception e) { Fall(e); return; }
            }
            Simple(man);
        }

        // The game's own frame: friendly = reached, else neutral.
        private void Simple(Entity man)
        {
            var t = _tiles[man];
            var frame = new CreateSelectionFrameCommand { address = t.At, variant = t.Reached ? "friendly" : "neutral" };
            _world.HandleEvent(frame);
            _tiles[man] = (t.At, t.Reached, t.Leader, frame.element);
        }

        // The signs cannot be made or moved: what is planned gets the frames, and so does every later plan of this mission.
        private void Fall(Exception e)
        {
            Overhaul.ErrorOnce("squadmove.signs", e);
            if (_plain) return;
            _plain = true;
            try { _signs?.Destroy(); }
            catch (Exception x) { Overhaul.ErrorOnce("squadmove.signs.away", x); }
            _signs = null;
            foreach (Entity man in _tiles.Keys.ToList()) Simple(man);
        }

        private GCControlledActorsFragment Strip() => _strip != null ? _strip : _strip = Object.FindObjectOfType<GCControlledActorsFragment>();

        // For the tests: does every sign carry the number that stands on the portrait?
        internal bool SameNumbers() => _signs != null && _tiles.Count > 0 && _tiles.All(t =>
        {
            var portrait = Strip().FindMinitabForActor(t.Key);
            return portrait.IsSet && portrait.Value.TextHotKey.text is string number && number != "" && _signs.TextOf(t.Key) == number + (t.Value.Reached ? "" : SquadSigns.LATER);
        });

        internal void Unframe(Entity man)
        {
            if (!_tiles.TryGetValue(man, out var old)) return;
            _tiles.Remove(man);
            _signs?.Take(man);
            Delete(old.Frame);
        }

        internal void Unframe()
        {
            _signs?.Clear();
            foreach (var t in _tiles.Values) Delete(t.Frame);
            _tiles.Clear();
        }

        // The mission's world ends: its entities go with it, Unity's objects would not.
        internal void Destroy()
        {
            _signs?.Destroy();
            _signs = null;
            _tiles.Clear();
        }

        internal void Clear()
        {
            Unframe();
            foreach (var r in _rings.Values) Delete(r.Ring);
            _rings.Clear();
            foreach (var bar in _bars.Values) if (bar != null) Object.Destroy(bar);
            _bars.Clear();
        }
    }
}
