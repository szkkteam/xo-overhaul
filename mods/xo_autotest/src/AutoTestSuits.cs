using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using Artitas;
using Artitas.Utils;
using Common;
using Common.Boards;
using Common.Boards.System;
using Common.Components;
using Common.Content;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.DataStructures;
using Common.RPG;
using Common.UI;
using Common.Util;
using HarmonyLib;
using Strategy.UI.Components.Armory;
using UnityEngine;
using UnityEngine.EventSystems;
using Xenonauts;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Components.Item;
using Xenonauts.Common.Systems;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Systems.Actions;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Systems;
using Xenonauts.Strategy.UI.Components.Armory;
using static XoAutoTest.Commands;
using Section = Common.Content.Lifecycle.IContentPackLifecycle.Section;

namespace XoAutoTest
{
    /// <summary>The game makes one of every lifecycle class in a mod DLL, so these commands need no line in Builtins.</summary>
    public sealed class SuitsEntry : IContentPackLifecycle
    {
        public void Create(ContentPackState pack, Harmony patcher)
        {
            if (string.IsNullOrEmpty(Environment.GetEnvironmentVariable("XO_AUTOTEST"))) return;
            try { Suits.Register(); } catch (Exception e) { L.Ex("BOOT suits", e); }
        }
        public void Destroy() { }
        public void OnWorldCreate(Section section, WeakReference<World> world) { }
        public void OnWorldDispose(Section section, WeakReference<World> world) { }
        public IEnumerable<Descriptor> GetRequiredAssets(Section section) => Enumerable.Empty<Descriptor>();
    }

    /// <summary>Suits: the armoury page as the player clicks it, what lies where, what a suit gives in battle, jetpacks, healing, gauntlets.</summary>
    internal static class Suits
    {
        private static readonly Dictionary<string, Dictionary<string, float>> _notes = new Dictionary<string, Dictionary<string, float>>(StringComparer.OrdinalIgnoreCase);
        private static Dictionary<string, float> _stock;

        internal static void Register()
        {
            All["@reset suits"] = new Action<World, string[]>((w, a) => { _notes.Clear(); _stock = null; });

            // ---- the armoury page (cmd soldier MAN, wait 2 before)
            Commands.Register("suit.pick", "MAN <armour regex> chooses this suit in the armour list of his open page, as a click on the row does; then wait 1", (w, a) =>
            {
                var c = Page(w, Arg(a, 0)); var re = Rx(Arg(a, 1)); var d = c.dropdown;
                int n = d.options.FindIndex(o => re.IsMatch(Gear.PathOf(((RuntimeOptionData<Entity>)o).context) ?? ""));
                if (n < 0) throw new UsageException("the list has no " + a[1] + ", only " + string.Join(", ", d.options.Select(o => Stem(((RuntimeOptionData<Entity>)o).context))));
                if (d.value == n) throw new UsageException("he wears it already");
                if (!d.IsActive() || !d.IsInteractable()) throw new UsageException("the list cannot be used");
                d.value = n;
                L.Info("SUIT", a[0] + " picked row " + n + ", wears " + string.Join(", ", In(Gear.Slot(Man(w, a[0]), CombatantSlots.Armour())).Select(Stem)));
            });
            Commands.Register("suit.click", "MAN <module regex> a real click on this module box of his open page; then wait 1", (w, a) =>
            {
                var b = Box(w, Arg(a, 0), Arg(a, 1)) ?? throw new UsageException("there is no box " + a[1] + ", only " + Boxes(w, a[0]));
                if (!b.Toggle.IsActive() || !b.Toggle.IsInteractable()) throw new UsageException("the box cannot be clicked");
                string s = Stem(b.Target);
                b.Toggle.OnPointerClick(new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left, clickCount = 1 });
                L.Info("SUIT", a[0] + " clicked the box " + s);
            });
            Commands.Register("suit.tick", "MAN <module regex> on|off a click on the module box, but only when it is not so already (start loadouts such as Assault come with Heavy Armour); off without a box is fine; then wait 1", (w, a) =>
            {
                string want = Arg(a, 2); if (want != "on" && want != "off") throw new UsageException("on|off"); var b = Box(w, Arg(a, 0), Arg(a, 1));
                if (b == null && want == "on") throw new UsageException("there is no box " + a[1] + ", only " + Boxes(w, a[0]));
                if (b == null || b.Toggle.isOn == (want == "on")) { L.Info("SUIT", a[0] + " " + a[1] + " is " + want + " already: " + Boxes(w, a[0])); return; }
                if (!b.Toggle.IsActive() || !b.Toggle.IsInteractable()) throw new UsageException("the box cannot be clicked"); string s = Stem(b.Target);
                b.Toggle.OnPointerClick(new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left, clickCount = 1 });
                L.Info("SUIT", a[0] + " clicked the box " + s + " " + want);
            });
            RegisterCheck("suit.box?", "MAN <module regex> on|off|none the module box on his open page is ticked, not ticked, not there", (w, a) =>
            {
                string want = Arg(a, 2); if (want != "on" && want != "off" && want != "none") throw new UsageException("on|off|none");
                var b = Box(w, Arg(a, 0), Arg(a, 1)); Reason = Boxes(w, a[0]); L.Info("SUIT", a[0] + " boxes: " + Reason);
                return want == (b == null ? "none" : b.Toggle.isOn ? "on" : "off");
            });
            Commands.Register("suit.cell", "MAN <item regex> x,y a drag from the stores of his base into this cell of the vest and pouches (0,0 = top left)", (w, a) =>
            {
                NeedStrategy(w); Entity e = Man(w, Arg(a, 0)), belt = Gear.Slot(e, CombatantSlots.Belt()); var r = Drag(w, e, belt, Arg(a, 1), Cell(belt, Arg(a, 2)));
                if (r.Failed) throw new UsageException("the armoury refuses: " + r);
                L.Info("SUIT", a[0] + " carries " + Carried(belt));
            });
            Commands.Register("suit.fill", "MAN <item regex> one of them from the stores into every cell of vest, pouches and backpack that takes one, as drags; cmd suit.empty MAN before", (w, a) =>
            {
                NeedStrategy(w); Entity e = Man(w, Arg(a, 0)); int n = 0;
                foreach (var t in new IInventorySlotType[] { CombatantSlots.Belt(), CombatantSlots.Backpack() })
                {
                    Entity bag = Gear.Slot(e, t); var bp = bag.Board().value.BoardParam;
                    for (int y = 0; y < bp.depth; y++) for (int x = 0; x < bp.width; x++) if (Cell(bag, x, y) is PositionData at && Drag(w, e, bag, Arg(a, 1), at).Succeeded) n++;
                }
                L.Info("SUIT", a[0] + " got " + n + " x " + a[1]);
            });
            Commands.Register("suit.empty", "MAN vest, pouches and backpack go back into the stores, one by one, as drags", (w, a) =>
            {
                NeedStrategy(w); Entity e = Man(w, Arg(a, 0)); var sys = w.GetSystem<StrategyInventorySystem>(); var how = StrategyInventoryParameters.Default;
                foreach (var t in new IInventorySlotType[] { CombatantSlots.Belt(), CombatantSlots.Backpack() })
                {
                    var s = Gear.SlotOrNull(e, t); if (s == null) continue;
                    foreach (var i in Gear.GetContentsOfInventorySlot(s)) { sys.RemoveFromSlot(s, i, how); sys.ReturnItemToInventory(e.AssignedPersonnelOwner(), MainBaseSlots.Stores(), i); }
                }
            });
            RegisterCheck("suit.lies?", "MAN <item regex> x,y one of these lies with its corner in this cell of vest and pouches (home or mission)", (w, a) =>
            {
                Entity belt = Gear.Slot(Man(w, Arg(a, 0)), CombatantSlots.Belt()); var re = Rx(Arg(a, 1)); var at = Cell(belt, Arg(a, 2)).Address; Reason = Carried(belt); L.Info("SUIT", a[0] + " carries " + Reason);
                return In(belt).Any(i => re.IsMatch(Gear.PathOf(i) ?? "") && i.HasAddress() && i.Address().value.i == at.i && i.Address().value.j == at.j);
            });
            RegisterCheck("suit.has?", "MAN <item regex> <op> <n> of them on him: hands, vest, pack, suit and the modules in it (real things, no requests)", (w, a) =>
            {
                var re = Rx(Arg(a, 1)); var l = Deep(Man(w, Arg(a, 0))).ToList(); Reason = string.Join(", ", l.Select(Stem)); L.Info("SUIT", a[0] + " has " + Reason);
                return Compare(l.Count(i => re.IsMatch(Gear.PathOf(i) ?? "")), a, 2);
            });
            RegisterCheck("suit.module?", "MAN <module regex> it is fitted in the suit he wears (a real one, no request)", (w, a) =>
            {
                Entity suit = In(Gear.Slot(Man(w, Arg(a, 0)), CombatantSlots.Armour())).FirstOrDefault() ?? throw new UsageException(a[0] + " wears nothing"); var re = Rx(Arg(a, 1));
                var place = Gear.SlotOrNull(suit, ArmourSlots.Modules()); var l = place == null ? new List<Entity>() : In(place);
                Reason = Stem(suit) + " with " + (l.Count == 0 ? "no module" : string.Join(", ", l.Select(Stem))); L.Info("SUIT", a[0] + " wears " + Reason);
                return l.Any(i => re.IsMatch(Gear.PathOf(i) ?? ""));
            });
            RegisterCheck("suit.waits?", "MAN <op> <n> requests on him that no store has filled", (w, a) =>
            {
                var l = Deep(Man(w, Arg(a, 0)), true).Where(i => i.HasItemRequest()).ToList(); L.Info("SUIT", a[0] + " waits for " + string.Join(", ", l.Select(Stem))); return Compare(l.Count, a, 1);
            });
            Commands.Register("suit.count", "remember how many of everything there are, stores of the first base and all our soldiers together, for suit.count?", (w, a) => { _stock = Stock(w); L.Info("SUIT", _stock.Count + " kinds of things counted"); });
            RegisterCheck("suit.count?", "stores and soldiers together hold exactly what they held at `cmd suit.count`: nothing lost, nothing doubled", (w, a) =>
            {
                if (_stock == null) throw new UsageException("cmd suit.count first"); var now = Stock(w);
                var bad = _stock.Keys.Union(now.Keys).Select(k => (k, was: _stock.TryGetValue(k, out float x) ? x : 0, isn: now.TryGetValue(k, out float y) ? y : 0)).Where(d => !d.was.Equals(d.isn)).OrderBy(d => d.k).ToList();
                Reason = bad.Count == 0 ? "all the same" : string.Join(", ", bad.Select(d => d.k + " " + d.was + " -> " + d.isn)); L.Info("SUIT", "stores and soldiers: " + Reason);
                return bad.Count == 0;
            });

            // ---- what the suit gives
            Commands.Register("suit.note", "UNIT remember his values for suit.was?: tu strength reflexes accuracy range angle armour hp stun bleed penalty (TU lost by weight) fire (TU for one use of the gun in hand) share (that in percent of his TU)", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)); var v = Values(u); _notes[a[0]] = v; L.Info("SUIT", a[0] + ": " + Text(v));
            });
            RegisterCheck("suit.was?", "UNIT <value> +|x <n> at `suit.note` the value was the value of now plus n, or n times the value of now (one point of rounding allowed for x)", (w, a) =>
            {
                if (!_notes.TryGetValue(Arg(a, 0), out var old)) throw new UsageException("cmd suit.note " + a[0] + " first"); float x = One(old, Arg(a, 1)), y = One(Values(Tac.Unit(w, a[0])), a[1]), n = Num(a, 3);
                Reason = a[1] + " " + F(x) + " at the note, " + F(y) + " now"; L.Info("SUIT", a[0] + " " + Reason);
                return Arg(a, 2) == "+" ? Math.Abs(x - y - n) < 0.01f : a[2] == "x" ? y > 0 && Math.Abs(x - y) > 1.01f && Math.Abs(x - y * n) <= 1.01f : throw new UsageException("+ or x");
            });
            RegisterCheck("suit.value?", "UNIT <value as in suit.note> <op> <n> the value now", (w, a) => Compare(One(Values(Tac.Unit(w, Arg(a, 0))), Arg(a, 1)), a, 2));

            // ---- room
            RegisterCheck("suit.cells?", "UNIT belt|pack \"xxxx. xxxx. ...\" the game takes a hand grenade in exactly these cells, row by row from the top (cmd strip UNIT first); rows not named must be shut", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)), slot = Bag(u, Arg(a, 1)); if (Gear.GetContentsOfInventorySlot(slot).Count > 0) throw new UsageException("cmd strip " + a[0] + " first");
                var bp = slot.Board().value.BoardParam; var rows = new List<string>();
                WithNew(w, "grenade_frag", i => { for (int z = 0; z < bp.depth; z++) rows.Add(new string(Enumerable.Range(0, bp.width).Select(x => Takes(w, slot, i, x, z) ? 'x' : '.').ToArray())); });
                string shut = new string('.', bp.width); while (rows.Count > 0 && rows[rows.Count - 1] == shut) rows.RemoveAt(rows.Count - 1);
                Reason = string.Join(" ", rows); L.Info("SUIT", a[0] + " " + a[1] + ": " + Reason + " (" + Reason.Count(c => c == 'x') + " cells)"); return Reason == Arg(a, 2);
            });
            RegisterCheck("suit.fits?", "UNIT <item regex> belt|pack x,y the game takes this new item with its corner in this cell", (w, a) =>
            {
                Entity slot = Bag(Tac.Unit(w, Arg(a, 0)), Arg(a, 2)); var c = Cell(slot, Arg(a, 3)).Address; bool ok = false;
                WithNew(w, Arg(a, 1), i => { ok = Takes(w, slot, i, c.i, c.j); }); return ok;
            });

            // ---- ways
            RegisterCheck("suit.way?", "UNIT TILE fly|vault|climb|jump|walk the way the game would take there has such a step (walk: none of the others); no way = no", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)); var p = Way(w, u, Tac.Where(u), Tac.Tile(w, Arg(a, 1))); if (p == null) { Reason = "no way"; L.Info("SUIT", a[0] + ": no way"); return false; }
                var l = p.Select(s => Kind(s.Action)).Where(k => k != null).ToList(); Reason = p.Cost + " TU: " + string.Join(" ", l); L.Info("SUIT", a[0] + " " + Reason);
                return Arg(a, 2) == "walk" ? l.All(k => k == "walk") : l.Contains(a[2]);
            });
            Commands.Register("suit.roof", "NAME WALKER FLYER <floors> marks NAME.from and NAME.to: a tile, and one beside it so many floors higher, that WALKER can reach by no way at all and FLYER by one flight", (w, a) =>
                Roof(w, Arg(a, 0), Tac.Unit(w, Arg(a, 1)), Tac.Unit(w, Arg(a, 2)), (int)Num(a, 3)));

            Commands.Register("suit.flank", "NAME UNIT.. puts them one tile beside the line of a `lane`, close to NAME.to and never in it", (w, a) =>
            {
                NeedTactical(w); Address p = Tac.Tile(w, "mark:" + Arg(a, 0) + ".from"), q = Tac.Tile(w, "mark:" + a[0] + ".to"); int dx = Math.Sign(Tac.X(q) - Tac.X(p)), dz = Math.Sign(Tac.Z(q) - Tac.Z(p));
                if (dx != 0 && dz != 0) throw new UsageException("no straight lane"); Arg(a, 1);
                for (int k = 1; k < a.Length; k++)
                {
                    int back = (k + 1) / 2, side = k % 2 == 1 ? 1 : -1; Entity u = Tac.Unit(w, a[k]);
                    var t = Address.ConstructTile(q.floor, Tac.X(q) - dx * back + dz * side, Tac.Z(q) - dz * back + dx * side, q.boardParam); Tac.NobodyThere(w, u, t); Tac.Put(u, t);
                }
            });

            // ---- wounds, things in use
            Commands.Register("suit.bleed", "UNIT <n> bleeding wounds more", (w, a) => { Entity u = Tac.Unit(w, Arg(a, 0)); u.DeltaBleedWounds(Num(a, 1)); L.Info("SUIT", a[0] + " bleeds from " + u.BleedWounds().Value + " wounds"); });
            Commands.Register("suit.hold", "UNIT <item regex> a click on the item in his panel: it becomes the active one; then until 10 suit.idle? UNIT", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)), i = Item(u, Arg(a, 1)); w.HandleEvent(new SwitchItemActParameters(u, i).CreateActCommand(true)); L.Info("SUIT", a[0] + " takes " + Tac.ItemText(i));
            });
            RegisterCheck("suit.idle?", "UNIT no act of his is running", (w, a) => { Entity u = Tac.Unit(w, Arg(a, 0)); return !w.GetSystem<ActionSystem>().AllActs.Any(x => x.Z.Actor == u) && u.IsAnimationIdle(); });
            Commands.Register("suit.use", "UNIT <item regex> TARGET he uses this item of his (medikit, gauntlet) on the target at the player's price; the game's rules decide; then until 20 suit.idle? UNIT", (w, a) => { string no = Use(w, a); if (no != null) throw new UsageException(no); });
            RegisterCheck("suit.refuses?", "UNIT <item regex> TARGET the game refuses this use (when it does not, the use takes place)", (w, a) => { Reason = Use(w, a); return Reason != null; });
        }

        // ---- who, what
        private static Entity Man(World w, string who)
        {
            try { return (Entity)AccessTools.Method(typeof(Honours), "Man").Invoke(null, new object[] { w, who }); }
            catch (System.Reflection.TargetInvocationException x) { throw x.InnerException ?? x; }
        }
        private static string Stem(Entity i) => System.IO.Path.GetFileNameWithoutExtension(Gear.PathOf(i) ?? "?") + (i.HasItemRequest() ? " (only asked for)" : "");
        private static string F(float x) => x.ToString("0.##", CultureInfo.InvariantCulture);
        /// <summary>Real things only: a request is a wish of the armoury.</summary>
        private static List<Entity> In(Entity slot) => Gear.GetContentsOfInventorySlot(slot).Where(i => !i.HasItemRequest()).ToList();
        private static IEnumerable<Entity> Deep(Entity owner, bool wishes = false)
        {
            if (!owner.HasInventorySlots()) yield break;
            foreach (Entity slot in owner.InventorySlots().ToList()) foreach (var i in wishes ? Gear.GetContentsOfInventorySlot(slot) : In(slot)) { yield return i; foreach (var j in Deep(i, wishes)) yield return j; }
        }
        private static string Carried(Entity slot) => string.Join(", ", Gear.GetContentsOfInventorySlot(slot).Select(i => Stem(i) + (i.HasAddress() ? " at " + i.Address().value.i + "," + i.Address().value.j : "")));
        private static Dictionary<string, float> Stock(World w)
        {
            NeedStrategy(w); var d = new Dictionary<string, float>(); Entity home = Game.FirstBase(w) ?? throw new UsageException("no base");
            void Add(Entity i) { string k = Stem(i); d.TryGetValue(k, out float n); d[k] = n + (i.HasQuantity() ? i.Quantity().Value : 1); }
            foreach (var i in In(Gear.Slot(home, MainBaseSlots.Stores()))) { Add(i); foreach (var j in Deep(i)) Add(j); }
            foreach (var man in HomeCrew.All(w)) foreach (var i in Deep(man)) Add(i);
            foreach (var k in d.Where(x => x.Value == 0).Select(x => x.Key).ToList()) d.Remove(k);   // an empty row of the stores is no thing
            return d;
        }

        /// <summary>As SoldierEditorElement.CalculateInventoryParameters and CommonInventorySlotWithBoardController.OnDrop.</summary>
        private static Result Drag(World w, Entity e, Entity bag, string what, PositionData at)
        {
            Entity stores = Gear.Slot(e.AssignedPersonnelOwner(), MainBaseSlots.Stores()); var re = Rx(what);
            Entity item = In(stores).FirstOrDefault(i => re.IsMatch(Gear.PathOf(i) ?? "") && (!i.HasQuantity() || i.Quantity().Value > 0)) ?? throw new UsageException("the stores hold no " + what);
            if (!e.HasAssignedStrikeTeamSlot()) throw new UsageException("he has no seat in the dropship, the page would only plan");
            var how = StrategyInventoryParameters.Default.Copy().Set("processItemRequests", true).Set("ignoreItemRequests", true)
                .Set("returnInventory", (e.AssignedPersonnelOwner().Value, (IInventorySlotType)MainBaseSlots.Stores()).AsOptional());
            return w.GetSystem<InventorySystem>().TryAddOrSwap(bag, Optional.None, stores, item, false, how, at, Prerequisite.Types.All, true);
        }

        // ---- the armoury page
        private static ArmorSlotController Page(World w, string who)
        {
            NeedStrategy(w); Entity slot = Gear.Slot(Man(w, who), CombatantSlots.Armour());
            return UnityEngine.Object.FindObjectsOfType<ArmorSlotController>().FirstOrDefault(c => c.isActiveAndEnabled && c.Target != null && c.Target.Equals(slot)) ?? throw new UsageException("the armoury page of " + who + " is not open: cmd soldier " + who + ", wait 2");
        }
        private static List<ArmorAttachmentToggleController> Toggles(World w, string who) =>
            Page(w, who).AttachmentsContainer.GetComponentsInChildren<ArmorAttachmentToggleController>(false).Where(t => t.isActiveAndEnabled && t.Target != null).ToList();
        private static ArmorAttachmentToggleController Box(World w, string who, string rx) { var re = Rx(rx); return Toggles(w, who).FirstOrDefault(t => re.IsMatch(Gear.PathOf(t.Target) ?? "")); }
        private static string Boxes(World w, string who) => string.Join(", ", Toggles(w, who).Select(t => Stem(t.Target) + (t.Toggle.isOn ? " ON" : " off"))) is var s && s != "" ? s : "none";

        // ---- values
        private static Dictionary<string, float> Values(Entity u)
        {
            var v = new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase)
            {
                ["tu"] = u.UnmodifiedTimeUnits().Maximum, ["strength"] = u.Strength().Value, ["reflexes"] = u.Reflexes().Value, ["accuracy"] = u.Accuracy().Value, ["range"] = u.VisionRange().Value,
                ["angle"] = u.VisionAngle().Value, ["armour"] = Tac.Armour(u), ["hp"] = u.HitPoints().Value, ["stun"] = u.HasStun() ? u.Stun().Value : 0, ["bleed"] = u.HasBleedWounds() ? u.BleedWounds().Value : 0,
                ["penalty"] = u.HasModifiers() ? -CarryCapacitySystem.GetCurrentTuPenalty(u.Modifiers()) : 0,
            };
            Entity gun = u.HasActiveItem() ? u.ActiveItem().Value : null;
            if (gun != null && gun.HasAbilities() && gun.Abilities().value.Count > 0)
                try { string key = gun.HasSelectedAbility() ? gun.SelectedAbility().value : gun.Abilities().value.Keys.First(); v["fire"] = gun.Abilities().FindAbility(key).CreateConflict(u, null, gun, key).ComputeTimeUnits(); v["share"] = 100 * v["fire"] / v["tu"]; }
                catch (Exception e) { L.Warn("SUIT", "no price for " + Tac.ItemText(gun) + ": " + e.Message); }
            return v;
        }
        private static float One(Dictionary<string, float> v, string k) => v.TryGetValue(k, out float x) ? x : throw new UsageException("no value " + k + ", only " + string.Join(" ", v.Keys));
        private static string Text(Dictionary<string, float> v) => string.Join(", ", v.Select(x => x.Key + " " + F(x.Value)));

        // ---- room
        private static Entity Bag(Entity u, string s) => Gear.Slot(u, s == "belt" ? CombatantSlots.Belt() : s == "pack" ? (IInventorySlotType)CombatantSlots.Backpack() : throw new UsageException("belt|pack"));
        private static PositionData Cell(Entity slot, string xy)
        {
            var p = xy.Split(','); if (p.Length != 2 || !int.TryParse(p[0], out int x) || !int.TryParse(p[1], out int y)) throw new UsageException("a cell is x,y");
            return Cell(slot, x, y) ?? throw new UsageException("no cell " + xy);
        }
        private static PositionData? Cell(Entity slot, int x, int y)
        {
            foreach (var s in slot.Board().value.Slots) if (s.address.floor == 0 && s.address.i == x && s.address.j == y) return new PositionData { Address = s.address, Direction = Direction.Construct(Quaternion.identity) };
            return null;
        }
        private static bool Takes(World w, Entity slot, Entity item, int x, int y) =>
            Cell(slot, x, y) is PositionData at && w.GetSystem<InventorySystem>().CanAddToSlot(slot, item, at, GCInventoryParameters.Default, null, Prerequisite.Types.All, false).Succeeded;
        /// <summary>A new thing that lies nowhere yet, as Gear.Add does it, and away with it.</summary>
        private static void WithNew(World w, string what, Action<Entity> run)
        {
            var fresh = AccessTools.Field(typeof(Gear), "_new") ?? throw new MissingFieldException("Gear._new"); Entity i = Gear.Make(w, Gear.ItemTemplate(what, "weapon"));
            fresh.SetValue(null, true); try { run(i); } finally { fresh.SetValue(null, false); i.Delete(); }
        }

        // ---- ways
        private static Path<Position> Way(World w, Entity u, Address from, Address to)
        {
            var p = w.GetSystem<PathingSystem>().PathPosition(u, from, to, false, false, default(Optional<Func<Address, float>>), limitToTimeUnits: false);
            return p.IsSet && p.Value.Count > 1 && Tac.SameTile(p.Value[p.Value.Count - 1].Address, to) ? p.Value : null;
        }
        private static string Kind(PathAction a) => a is FlyingAction ? "fly" : a is VaultAction v ? v.Variation == VaultAction.Type.JumpDown ? "jump" : "vault" : a is ClimbAction ? "climb" : a is MovementAction ? "walk" : null;

        private static void Roof(World w, string name, Entity walker, Entity flyer, int up)
        {
            if (up < 1 || up > 4) throw new UsageException("1..4 floors");
            var at = Tac.Where(walker); var bp = at.boardParam; int nx = BoardParam.SlotsToTiles(bp.width), nz = BoardParam.SlotsToTiles(bp.depth), tried = 0;
            var land = new HashSet<(int, int, int)>(w.GetSystem<PathingSystem>().Reachable(walker, at, false, false, limitToTimeUnits: false, searchLimitOpenNodes: 60000).Select(p => ((int)p.Address.floor, Tac.X(p.Address), Tac.Z(p.Address))));
            if (land.Count < 300) throw new UsageException(Tac.Describe(walker) + " can get to only " + land.Count + " tiles, put him into the open first");
            var spots = new List<(Address from, Address to, double far)>();
            for (int f = up; f < 12; f++) for (int x = 0; x < nx; x++) for (int z = 0; z < nz; z++)
            {
                var to = Address.ConstructTile(f, x, z, bp); if (!to.isValid || !Tac.Free(w, to) || land.Contains((f, x, z))) continue;
                foreach (var d in new[] { (x: 1, z: 0), (x: -1, z: 0), (x: 0, z: 1), (x: 0, z: -1) })
                    if (land.Contains((f - up, x + d.x, z + d.z)) && Address.ConstructTile(f - up, x + d.x, z + d.z, bp) is var g && g.isValid && Tac.Free(w, g)) spots.Add((g, to, g.EuclidTileDistanceTo(at)));
            }
            foreach (var s in spots.OrderBy(s => s.far))
            {
                if (++tried > 150) break;
                var p = Way(w, flyer, s.from, s.to); if (p == null) continue;
                var kinds = p.Select(q => Kind(q.Action)).Where(k => k != null).ToList();
                if (kinds.Any(k => k != "fly") || kinds.Count != up + 3 || Way(w, walker, s.from, s.to) != null) continue;   // lift off, up, across, land; the price holds the turn as well
                Tac.Mark(name + ".from", s.from); Tac.Mark(name + ".to", s.to); L.Info("SUIT", spots.Count + " roof tiles beside open ground, " + tried + " asked; the flight costs " + p.Cost + " TU with the turn"); return;
            }
            throw new UsageException("no roof tile " + up + " floor(s) up that only a flight reaches (" + spots.Count + " tiles beside open ground, " + tried + " asked)");
        }

        // ---- things in use
        private static Entity Item(Entity u, string rx) { var re = Rx(rx); return Deep(u).FirstOrDefault(i => i.HasAbilities() && re.IsMatch(Gear.PathOf(i) ?? "")) ?? throw new UsageException(Tac.Describe(u) + " has no " + rx + ", only " + string.Join(", ", Deep(u).Select(Stem))); }
        private static string Use(World w, string[] a)
        {
            NeedTactical(w); Entity u = Tac.Unit(w, Arg(a, 0)), i = Item(u, Arg(a, 1)), t = Tac.Unit(w, Arg(a, 2)); string key = i.HasSelectedAbility() ? i.SelectedAbility().value : i.Abilities().value.Keys.First();
            var c = i.Abilities().FindAbility(key).CreateConflict(u, t, i, key); c.Compute(); Shots.Reason = null;
            bool ok = new ReadyConflictCommand(c, false).Execute();
            string s = Tac.Describe(u) + " " + Tac.ItemText(i) + " on " + Tac.Describe(t) + ": " + c.TrueChanceToHit.ToString("0") + "%, " + c.TimeUnits + " of " + u.TimeUnits().Value + " TU"; L.Info("SUIT", s + (ok ? "" : ", REFUSED"));
            return ok ? null : "the game refuses: " + s + (string.IsNullOrEmpty(c.LastErrorMessage) ? "" : ", " + c.LastErrorMessage);
        }
    }
}
