using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using Artitas;
using Artitas.Core.Utils;
using Artitas.Utils;
using Common.Boards;
using Common.Boards.System;
using Common.Components;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.UI;
using Common.UI.DataStructures;
using HarmonyLib;
using UnityEngine;
using UnityEngine.EventSystems;
using Xenonauts;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Components.Item;
using Xenonauts.Common.Systems;
using Xenonauts.Common.UI.Elements;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Boards.Natures;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Factories;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Systems.Actions;
using Xenonauts.GroundCombat.UI;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Factories;
using Xenonauts.Strategy.Systems;
using Xenonauts.Strategy.UI;
using Xenonauts.Strategy.UI.Components.Armory;
using Xenonauts.Strategy.UI.Components.Inventory;
using static XoAutoTest.Commands;
using Section = Common.Content.Lifecycle.IContentPackLifecycle.Section;

namespace XoAutoTest
{
    /// <summary>Second entry point of this DLL: the game creates every IContentPackLifecycle it finds.</summary>
    public sealed class MachinePagesMod : IContentPackLifecycle
    {
        public void Create(ContentPackState pack, Harmony patcher)
        {
            if (string.IsNullOrEmpty(Environment.GetEnvironmentVariable("XO_AUTOTEST"))) return;
            try { MachinePages.Register(); MachineField.Register(); } catch (Exception e) { L.Ex("BOOT MachinePages", e); }
        }
        public void Destroy() { }
        public void OnWorldCreate(Section section, WeakReference<World> world) { }
        public void OnWorldDispose(Section section, WeakReference<World> world) { }
        public IEnumerable<Common.Content.Descriptor> GetRequiredAssets(Section section) => Enumerable.Empty<Common.Content.Descriptor>();
    }

    /// <summary>The armoury page of one soldier or machine (cmd soldier NAME, wait 2): what is written on it, and the player's own clicks and drags.</summary>
    internal static class MachinePages
    {
        internal static void Register()
        {
            Money();
            RegisterCheck("page.shows?", "name|plate|armour|primary|secondary <regex> what the open armoury page really shows (primary, secondary: the pictures in the slots, file stems; empty = nothing in it)", (w, a) =>
            {
                string s = Shown(w, Arg(a, 0)); L.Info("PAGE", a[0] + ": " + s); Commands.Reason = s;
                return Rx(Arg(a, 1)).IsMatch(s);
            });
            RegisterCheck("page.offers?", "plate|gun <regex> <op> <n> how many kinds the open page lets this one put on: choices of the plate list that are not grey, rows of the weapon list on screen", (w, a) =>
            {
                var re = Rx(Arg(a, 1)); List<string> l;
                if (Arg(a, 0) == "plate") l = Plates(w).dropdown.options.OfType<RuntimeOptionData<Entity>>().Where(o => o.interactable).Select(o => Stem(o.context)).ToList();
                else if (a[0] == "gun") { AllTab(w); l = Rows(w).Select(r => Stem(r.Target)).ToList(); }
                else throw new UsageException("plate | gun");
                L.Info("PAGE", a[0] + " offers " + l.Count + ": " + string.Join(", ", l)); return Compare(l.Count(s => re.IsMatch(s)), a, 2);
            });
            Commands.Register("page.plate", "<regex of the file stem> choose this armour in the list of the open page, as the player does", (w, a) =>
            {
                var c = Plates(w); c.Refresh(); var re = Rx(Arg(a, 0)); var o = c.dropdown.options;
                int i = o.FindIndex(x => x is RuntimeOptionData<Entity> r && re.IsMatch(Stem(r.context)));
                if (i < 0) throw new UsageException("the list has no " + a[0] + ": " + string.Join(", ", o.OfType<RuntimeOptionData<Entity>>().Select(x => Stem(x.context))));
                if (!((RuntimeOptionData<Entity>)o[i]).interactable) throw new UsageException(o[i].text + " is grey");
                if (!c.canvasGroup.interactable) throw new UsageException("the armour list is locked");
                if (c.dropdown.value == i) throw new UsageException(o[i].text + " is chosen already, a click on it changes nothing");
                c.dropdown.value = i;
                L.Info("PAGE", "chosen: " + o[i].text);
            });
            Commands.Register("page.gun", "<regex of the file stem> [primary|secondary] drag this row of the weapon list onto the slot of the open page", (w, a) =>
            {
                var page = Page(w); AllTab(w); var re = Rx(Arg(a, 0)); string where = Arg(a, 1, "primary");
                var row = Rows(w).FirstOrDefault(r => re.IsMatch(Stem(r.Target))) ?? throw new UsageException("no row of " + a[0] + ", the list shows " + string.Join(", ", Rows(w).Select(r => Stem(r.Target)).Take(40)));
                string what = Stem(row.Target);
                var slot = Slots(page).FirstOrDefault(s => s.Target == Gear.Slot(page.TargetActor, Kind(where))) ?? throw new UsageException("the page has no " + where + " slot");
                if (!slot.gameObject.activeInHierarchy) throw new UsageException("the " + where + " slot is not on the screen");
                if (!row.canvasGroup.interactable) throw new UsageException("the row of " + what + " is grey");
                var from = RectTransformUtility.WorldToScreenPoint(null, row.transform.position);
                var e = new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left, position = from, pressPosition = from, dragging = true };
                row.interactButton.onBeginDrag.Invoke(e);
                if (!page.TryGetLiveDraggedItem(out _)) throw new UsageException("the game does not let him drag " + what);
                slot.OnDrop(e);
                row.interactButton.onEndDrag.Invoke(e);
                L.Info("PAGE", "dragged " + what + " onto the " + where + " slot, there is now: " + Held(page, where));
            });
        }

        private static float _cash;
        private static void Money()
        {
            Commands.Register("cashnote", "remember the money of now, for cashdrop?", (w, a) => { NeedStrategy(w); _cash = Game.Player(w).Cash().Value; L.Info("STRATEGY", "money now " + _cash); });
            RegisterCheck("cashdrop?", "<op> <n> money spent since cmd cashnote (with cmd clock stop, else the days change it too)", (w, a) => { NeedStrategy(w); float d = _cash - Game.Player(w).Cash().Value; L.Info("STRATEGY", "spent " + d); return Compare(d, a, 0); });
        }

        private static SoldierEditorElement Page(World w)
        {
            NeedStrategy(w); var p = w.GetSystem<StrategyUISystem>().GetElement(StrategyUIStates.SoldierEditor) as SoldierEditorElement;
            if (p == null || !p.isActiveAndEnabled) throw new UsageException("no armoury page is open: cmd soldier NAME, wait 2");
            if (p.TargetActor == null) throw new UsageException("the armoury page shows nobody"); return p;
        }
        private static ArmoryElement Armoury(World w) => w.GetSystem<StrategyUISystem>().GetElement(StrategyUIStates.Armory) as ArmoryElement ?? throw new UsageException("no armoury");
        private static IEnumerable<ArmoryInventorySlotWithSizeController> Slots(SoldierEditorElement p) => p.armoryLoadout.inventorySlotControllers.Values.OfType<ArmoryInventorySlotWithSizeController>();
        private static ArmoryInventorySlotWithSizeDropdownController Plates(World w) => Page(w).GetComponentsInChildren<ArmoryInventorySlotWithSizeDropdownController>().FirstOrDefault(c => c.Target != null && c.Target == Gear.SlotOrNull(Page(w).TargetActor, CombatantSlots.Armour())) ?? throw new UsageException("the page has no list of armour for him");
        private static List<ArmoryItemController> Rows(World w) => Armoury(w).armoryInventory.rowsContainer.GetComponentsInChildren<ArmoryItemController>().Where(r => r.Target != null && r.Target.IsAlive() && r.transform.parent == Armoury(w).armoryInventory.rowsContainer.transform).ToList();
        /// <summary>The first tab, "all", so a row is not hidden behind another category.</summary>
        private static void AllTab(World w) { var i = Armoury(w).armoryInventory; if (i.SelectedSortCategoryRef.IsSet) i.categoryTabToggle.isOn = true; if (i.SelectedSortCategoryRef.IsSet) i.SetSelectedSortCategory(Optional<IReference<Template>>.None, false, true); }
        private static IInventorySlotType Kind(string s) => s == "primary" ? CombatantSlots.Primary() : s == "secondary" ? (IInventorySlotType)CombatantSlots.Secondary() : throw new UsageException("primary | secondary");
        private static string Stem(Entity i)
        {
            if (i == null) return "nothing";
            string p = Gear.PathOf(i); if (p == null || i.HasItemRequest()) try { p = StrategyTools.RelPath(ItemRequestSystem.Util.GetItemReference(i)) ?? p; } catch { }
            return System.IO.Path.GetFileNameWithoutExtension(p ?? "?");
        }
        private static string Held(SoldierEditorElement p, string where)
        {
            var e = Gear.SlotOrNull(p.TargetActor, Kind(where)); if (e == null) return "no such slot";
            var c = Slots(p).FirstOrDefault(s => s.Target == e); if (c == null || !c.gameObject.activeInHierarchy) return "the slot is not on the page";
            var l = c.slotContainer.GetComponentsInChildren<ArmoryItemController>().Where(x => x.Target != null).ToList();
            return l.Count == 0 ? "empty" : string.Join(", ", l.Select(x => Stem(x.Target) + (x.portraitImage.sprite == null ? " WITHOUT PICTURE" : "")));
        }
        private static string Shown(World w, string what)
        {
            var p = Page(w);
            switch (what)
            {
                case "name": return p.soldierInfoPanelController.NameText.text;
                case "plate": return Plates(w).text.text;
                case "armour": return string.Join(", ", p.soldierInfoPanelController.armourElements.Select(x => x.damageType?.value + "=" + x.text?.text));
                case "primary": case "secondary": return Held(p, what);
                default: throw new UsageException("name | plate | armour | primary | secondary");
            }
        }
    }

    /// <summary>Machines in a mission: the buttons of their weapons, a shot at the ground, smoke, doors, stairs, the medikit.</summary>
    internal static class MachineField
    {
        private static float _aim;
        private static readonly Dictionary<string, Entity> _doors = new Dictionary<string, Entity>();

        internal static void Register()
        {
            Commands.All["@reset machines"] = new Action<World, string[]>((w, a) => _doors.Clear());
            Commands.Register("hudgun", "UNIT primary|secondary <mode> click the picture of that weapon at the bottom of the screen if it is not the one in use, then the button of this fire mode; he has to be selected. `fire`, `trigger` and `shootground` then use this weapon", (w, a) =>
            {
                NeedTactical(w); Entity u = Tac.Unit(w, Arg(a, 0)), slot = Gear.Slot(u, Side(Arg(a, 1))); var re = Rx(Arg(a, 2));
                var gun = Gear.GetContentsOfInventorySlot(slot).FirstOrDefault() ?? throw new UsageException(Tac.Describe(u) + " has nothing in " + a[1]);
                var f = UnityEngine.Object.FindObjectsOfType<GCItemFragment>().Where(x => x.isActiveAndEnabled && x.Actor == u).ToList();
                if (f.Count == 0) throw new UsageException("the weapon panels do not show " + Tac.Describe(u) + ": cmd select first");
                var mine = f.Where(x => x.ItemSlot.IsSet && x.ItemSlot.Value == slot).ToList(); if (mine.Count == 0) throw new UsageException("no weapon panel shows " + Tac.ItemText(gun));
                // the game shows the mode buttons of the weapon in use only: the player clicks on the other weapon first
                if (Shots.InHand(u) != gun)
                {
                    if (!u.IsAnimationIdle()) throw new UsageException(Tac.Describe(u) + " still moves, the game ignores a click on the other weapon: wait 1");
                    mine[0].ButtonItem.onLeftClick.Invoke(new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left });
                    if (Shots.InHand(u) != gun) throw new UsageException(w.GetSystem<ActionSystem>().HasPendingActFor<SwitchItemAct>(u) ? "he is still taking " + Tac.ItemText(gun) + ", the main gun needs a moment: cmd pickgun, until 10 hand?, then hudgun" : "a click on " + Tac.ItemText(gun) + " changes nothing, he still uses " + Tac.ItemText(Shots.InHand(u)));
                    L.Info("MACHINE", "clicked on the picture of " + Tac.ItemText(gun));
                }
                var all = mine.SelectMany(x => x.GetComponentsInChildren<GCOperationButtonController>()).Where(b => b.Target?.Parameters is ConflictTargetSelectionCommand).ToList();
                string Name(GCOperationButtonController b) => ((ConflictTargetSelectionCommand)b.Target.Parameters).Conflict.Ability.Definition.Name;
                var hit = all.FirstOrDefault(b => re.IsMatch(Name(b))) ?? throw new UsageException("no button " + a[2] + " for " + Tac.ItemText(gun) + ", there are: " + string.Join(", ", all.Select(Name)));
                if (!hit.Button.IsActive() || !hit.Button.IsInteractable()) throw new UsageException("the button " + Name(hit) + " is grey");
                hit.Button.onLeftClick.Invoke(new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left });
                if (Shots.InHand(u) != gun) throw new UsageException("after the click he still uses " + Tac.ItemText(Shots.InHand(u)));
                L.Info("MACHINE", Tac.Describe(u) + " " + Tac.ItemText(gun) + ", mode " + Name(hit) + ", " + hit.TUCost.text + " TU on the button");
            });
            Commands.Register("pickgun", "UNIT primary|secondary only the click on the picture of that weapon; the change to the main gun takes a moment, so ask with `until 10 hand? UNIT <regex>`", (w, a) =>
            {
                NeedTactical(w); Entity u = Tac.Unit(w, Arg(a, 0)), slot = Gear.Slot(u, Side(Arg(a, 1)));
                var f = UnityEngine.Object.FindObjectsOfType<GCItemFragment>().FirstOrDefault(x => x.isActiveAndEnabled && x.Actor == u && x.ItemSlot.IsSet && x.ItemSlot.Value == slot) ?? throw new UsageException("no weapon panel shows the " + a[1] + " of " + Tac.Describe(u) + ": cmd select first");
                if (!u.IsAnimationIdle()) throw new UsageException(Tac.Describe(u) + " still moves, the game ignores a click on the other weapon: wait 1");
                L.Info("MACHINE", "click on the picture of the " + a[1] + " weapon, in use before: " + Tac.ItemText(Shots.InHand(u)));
                f.ButtonItem.onLeftClick.Invoke(new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left });
            });
            Commands.Register("turnoff", "UNIT TARGET 0|45|90|135|180 turn UNIT at once so that TARGET is so many degrees off its front", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)); Address me = Tac.Where(u), it = Tac.Tile(w, Arg(a, 1)); int by = (int)Num(a, 2);
                if (by < 0 || by > 180 || by % 45 != 0) throw new UsageException("0, 45, 90, 135 or 180 degrees");
                Vector3 d = it.position - me.position; d.y = 0; if (d.sqrMagnitude < 0.01f) throw new UsageException("both stand on one tile");
                var want = Direction.Construct(Quaternion.Euler(0, by, 0) * d.normalized);
                u.AddTransformation(u.Transformation().position, want.ToRotationAroundUp());
                L.Info("MACHINE", Tac.Describe(u) + " looks " + u.Direction().value + ", " + a[1] + " is " + Vector3.Angle(u.Direction().value.ToWorldSpace(), d).ToString("0") + " degrees off");
            });
            Commands.Register("shootground", "UNIT TILE the weapon and mode in use, at the floor of this tile, as a click there does (may scatter); wait some seconds for the impact", (w, a) =>
            {
                NeedTactical(w); Entity u = Tac.Unit(w, Arg(a, 0)), gun = Shots.InHand(u); Address at = Tac.Tile(w, Arg(a, 1));
                Entity floor = Tac.Board(w).GetSlot(at).GetEntities(e => e.HasTaxonomy() && e.Taxonomy().IsA(GroundCombatConstants.TaxonomyConstants.FLOOR)).FirstOrDefault() ?? throw new UsageException("no floor at " + Tac.Str(at));
                string key = gun.HasSelectedAbility() ? gun.SelectedAbility().value : gun.Abilities().value.Keys.First();
                float tu = u.TimeUnits().Value; Shots.Reason = null;
                var c = FirearmConflict.Generate(u, floor, gun, key); c.SetTarget(floor, at); c.Compute();
                if (!new ReadyConflictCommand(c, true).Execute()) throw new UsageException("the game refuses the shot at the ground (" + c.TimeUnits + " of " + tu + " TU)" + (Shots.Reason != null ? ": " + Shots.Reason : "") + (string.IsNullOrEmpty(c.LastErrorMessage) ? "" : ", " + c.LastErrorMessage));
                L.Info("MACHINE", Tac.Describe(u) + " " + Tac.ItemText(gun) + " \"" + gun.Abilities().value[key].Definition.Name + "\" at the floor of " + Tac.Str(at) + ", " + c.TimeUnits + " TU");
            });
            RegisterCheck("smoke?", "TILE <r> <op> <n> tiles with smoke (it makes shots through it less accurate) at most r tiles from there", (w, a) =>
            {
                NeedTactical(w); Address c = Tac.Tile(w, Arg(a, 0)); int r = (int)Num(a, 1), n = 0; float most = 0;
                for (int x = -r; x <= r; x++) for (int z = -r; z <= r; z++)
                {
                    var t = Address.ConstructTile(c.floor, Tac.X(c) + x, Tac.Z(c) + z, Tac.Board(w).BoardParam); if (!t.isValid) continue;
                    var s = (Tac.Board(w).GetSlot(t)?.GetEntities() ?? Enumerable.Empty<Entity>()).Where(e => e != null && e.HasAccuracyReduction() && e.HasTaxonomy() && e.Taxonomy().IsA(GroundCombatConstants.TaxonomyConstants.SMOKE)).ToList();
                    if (s.Count > 0) { n++; most = Math.Max(most, s.Max(e => e.AccuracyReduction().value)); }
                }
                L.Info("MACHINE", n + " tiles of smoke within " + r + " of " + Tac.Str(c) + ", each takes up to " + most + "% off a shot"); return Compare(n, a, 2);
            });
            Commands.Register("armside", "UNIT <weapon> clip=<ammo>|none new weapon with a full clip into the second weapon slot of a machine, the old one goes", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)), slot = Gear.Slot(u, CombatantSlots.Secondary()); string clip = Arg(a, 2, "none").Replace("clip=", "");
                Entity gun = Gear.Make(w, Gear.ItemTemplate(Arg(a, 1), "weapon"));
                if (clip != "none")
                {
                    Entity c = Gear.Make(w, Gear.ItemTemplate(clip, "ammo")); if (!gun.IsAmmoCompatible(c)) { c.Delete(); gun.Delete(); throw new UsageException(a[1] + " does not take " + clip); }
                    Gear.Put(w, Gear.Slot(gun, FirearmSlots.Ammo()), c); gun.LinkToLoadedAmmo(c);
                }
                Gear.Check(w, slot, gun);
                var main = Gear.GetContentsOfInventorySlot(Gear.Slot(u, CombatantSlots.Primary())).FirstOrDefault();
                foreach (var old in Gear.GetContentsOfInventorySlot(slot).ToList()) { if (main != null && Shots.InHand(u) == old) u.LinkToActiveItem(main); Gear.Drop(w, slot, old); }
                Gear.Put(w, slot, gun); L.Info("MACHINE", Tac.Describe(u) + " has " + Tac.ItemText(gun) + " in the second slot");
            });
            Commands.Register("doorspot", "NAME UNIT marks NAME.from and NAME.to, both sides of a closed door that UNIT can walk through; ask with door? and path?", (w, a) =>
            {
                NeedTactical(w); Entity u = Tac.Unit(w, Arg(a, 1)); int n = 0, sides = 0;
                foreach (var d in w.FindAllEntitiesMatching(GroundCombatArchetypes.Door).Where(d => d.HasDoorState() && d.DoorState().IsInClosedState() && d.HasAddress() && d.HasFootprint()).OrderBy(d => d.Address().value.EuclidTileDistanceTo(Tac.Where(u))).ToList())
                {
                    if (++n > 60) break;
                    var near = d.Footprint().value.Where(t => t.isValid).SelectMany(t => Tac.FreeTilesAround(w, t, 2, 12)).GroupBy(t => t.id).Select(g => g.First()).ToList();
                    foreach (var p in near) foreach (var q in near)
                    {
                        if (p.id == q.id || !Across(d.Address().value, p, q)) continue;
                        sides++; var way = w.GetSystem<PathingSystem>().PathPosition(u, p, q, false, false, default(Optional<Func<Address, float>>), limitToTimeUnits: false);
                        if (!way.IsSet || way.Value.Count < 2 || way.Value.Cost > 30 || !way.Value.Any(s => s.LastInteractedTarget.IsSet && s.LastInteractedTarget.Value == d)) continue;
                        Tac.Mark(a[0] + ".from", p); Tac.Mark(a[0] + ".to", q); _doors[a[0]] = d;
                        L.Info("MACHINE", "door " + System.IO.Path.GetFileNameWithoutExtension(Gear.PathOf(d) ?? "?") + " at " + Tac.Str(d.Address().value) + ": " + Tac.Str(p) + " -> " + Tac.Str(q) + ", " + way.Value.Cost + " TU"); return;
                    }
                }
                throw new UsageException("no closed door with a way through for " + Tac.Describe(u) + ": " + n + " doors, " + sides + " pairs of tiles asked");
            });
            RegisterCheck("door?", "NAME open|closed the door of doorspot", (w, a) =>
            {
                var d = _doors.TryGetValue(Arg(a, 0), out var x) && x.World == w ? x : throw new UsageException("no door " + a[0] + " in this mission"); string s = Arg(a, 1);
                if (!d.IsAlive() || !d.HasDoorState()) { L.Info("MACHINE", "the door is gone"); return false; }
                return s == "open" ? d.DoorState().IsInOpenState() : s == "closed" ? d.DoorState().IsInClosedState() : throw new UsageException("open | closed");
            });
            Commands.Register("wallline", "NAME UNIT <n> marks NAME.from and NAME.to, n tiles apart in a straight line with something between them that stops the view and can be shot to pieces", (w, a) =>
            {
                NeedTactical(w); var c = Tac.Where(Tac.Unit(w, Arg(a, 1))); int n = (int)Num(a, 2); var b = Tac.Board(w); var sight = new LineOfSight(w.GetSystem<GCBoardSystem>().Probe);
                if (n < 3 || n > 12) throw new UsageException("wallline NAME UNIT 3..12");
                foreach (var p in Tac.FreeTilesAround(w, c, 30, int.MaxValue)) foreach (var d in new[] { (x: 1, z: 0), (x: 0, z: 1), (x: -1, z: 0), (x: 0, z: -1) })
                {
                    var q = Address.ConstructTile(p.floor, Tac.X(p) + d.x * n, Tac.Z(p) + d.z * n, b.BoardParam); if (!q.isValid || !Tac.Free(w, q) || sight.CanSee(p, q, 360f)) continue;
                    int solid = 0, soft = 0;
                    for (int k = 1; k < 2 * n; k++)
                    {
                        var t = new Address(p.floor, p.i + d.x * k, p.j + d.z * k, p.boardParam); if (!t.isValid || !b.IsAnySet(t, Pathing.Impassable)) continue;
                        if ((b.GetSlot(t)?.GetEntities() ?? Enumerable.Empty<Entity>()).Any(e => e != null && e.HasHitPoints() && e.HitPoints().Value > 0 && e.HitPoints().Value < 1000 && !e.HasTimeUnits())) soft++; else solid++;
                    }
                    if (soft == 0 || soft > 2 || solid > 0) continue;
                    Tac.Mark(a[0] + ".from", p); Tac.Mark(a[0] + ".to", q); L.Info("MACHINE", "wall line: " + Tac.Str(p) + " -> " + Tac.Str(q) + ", " + soft + " slot(s) of wall between them"); return;
                }
                throw new UsageException("no wall between two free tiles " + n + " apart");
            });
            Commands.Register("stairspot", "NAME UNIT <TU> MAN marks NAME.from on his floor and NAME.to on another one, with a way for UNIT of at most so many TU; if there is none it says whether MAN finds one (no = the map has no stairs)", (w, a) =>
            {
                NeedTactical(w); Entity u = Tac.Unit(w, Arg(a, 1)); float max = Num(a, 2); var here = Tac.Where(u); var path = w.GetSystem<PathingSystem>();
                var up = path.Reachable(u, here, false, false, limitToTimeUnits: false, searchLimitOpenNodes: 60000).Select(p => p.Address).Where(t => t.floor != here.floor && Tac.Free(w, t)).ToList();
                foreach (var to in up.OrderBy(t => t.EuclidTileDistanceTo(here)).Take(400).Where((t, i) => i % 10 == 0))
                    foreach (var from in path.Reachable(u, to, false, false, limitToTimeUnits: false, searchLimitOpenNodes: 3000).Select(p => p.Address).Where(t => t.floor == here.floor && Tac.Free(w, t)).Take(5))
                    {
                        var c = Tac.PathCost(w, u, to, from); if (c == null || c > max) continue;
                        Tac.Mark(a[0] + ".from", from); Tac.Mark(a[0] + ".to", to); L.Info("MACHINE", "stairs: " + Tac.Str(from) + " -> " + Tac.Str(to) + ", " + c + " TU, " + up.Count + " tiles of other floors in reach"); return;
                    }
                Entity m = Tac.Unit(w, Arg(a, 3)); int his = path.Reachable(m, Tac.Where(m), false, false, limitToTimeUnits: false, searchLimitOpenNodes: 60000).Count(p => p.Address.floor != Tac.Where(m).floor);
                throw new UsageException("no other floor for " + Tac.Describe(u) + ": " + up.Count + " tiles of other floors can be walked to from here, by the man " + his + (his == 0 ? " (the SCENE: this map has no stairs)" : ""));
            });
            RegisterCheck("floors?", "UNIT <op> <n> tiles of other floors he can walk to from where he stands", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)); var at = Tac.Where(u);
                int n = w.GetSystem<PathingSystem>().Reachable(u, at, false, false, limitToTimeUnits: false, searchLimitOpenNodes: 60000).Count(p => p.Address.floor != at.floor);
                L.Info("MACHINE", Tac.Describe(u) + ": " + n + " tiles of other floors in reach"); return Compare(n, a, 1);
            });
            RegisterCheck("wayvaults?", "NAME UNIT the way of UNIT from mark NAME.from to NAME.to jumps over something (cmd vaultspot NAME MAN before); no way at all = no", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 1)); var way = w.GetSystem<PathingSystem>().PathPosition(u, Tac.Tile(w, "mark:" + a[0] + ".from"), Tac.Tile(w, "mark:" + a[0] + ".to"), false, false, default(Optional<Func<Address, float>>), limitToTimeUnits: false);
                bool over = way.IsSet && way.Value.Any(p => p.Action is VaultAction);
                L.Info("MACHINE", Tac.Describe(u) + ": " + (!way.IsSet ? "no way" : way.Value.Cost + " TU" + (over ? ", he jumps" : ", he walks round"))); return over;
            });
            Commands.Register("aimnote", "UNIT remember his accuracy now, for aimgain?", (w, a) => { Entity u = Tac.Unit(w, Arg(a, 0)); _aim = u.Accuracy().Value; L.Info("MACHINE", Tac.Describe(u) + " accuracy " + _aim); });
            RegisterCheck("aimgain?", "UNIT <op> <n> his accuracy now, compared with cmd aimnote", (w, a) => { Entity u = Tac.Unit(w, Arg(a, 0)); L.Info("MACHINE", Tac.Describe(u) + " accuracy " + u.Accuracy().Value + ", before " + _aim); return Compare(u.Accuracy().Value - _aim, a, 1); });
            RegisterCheck("cantreat?", "MEDIC TARGET the medikit of MEDIC takes TARGET as a patient (the rule behind the crosshair; a wounded man is the control)", (w, a) =>
            {
                Entity m = Tac.Unit(w, Arg(a, 0)), t = Tac.Unit(w, Arg(a, 1));
                var kit = Gear.Items(m).FirstOrDefault(i => (Gear.PathOf(i) ?? "").Contains("medikit") && i.HasAbilities()) ?? throw new UsageException(Tac.Describe(m) + " has no medikit");
                var c = MedikitConflict.Generate(m, t, kit, kit.Abilities().value.Keys.First()); bool ok = c.IsTargetValid(t);
                L.Info("MACHINE", Tac.Describe(t) + (ok ? " can" : " can NOT") + " be treated with " + Tac.ItemText(kit)); return ok;
            });
        }

        private static IInventorySlotType Side(string s) => s == "primary" ? CombatantSlots.Primary() : s == "secondary" ? (IInventorySlotType)CombatantSlots.Secondary() : throw new UsageException("primary | secondary");
        /// <summary>The door lies between the two tiles.</summary>
        private static bool Across(Address d, Address p, Address q)
        {
            Vector3 a = p.position - d.position, b = q.position - d.position; a.y = b.y = 0;
            return p.floor == q.floor && a.sqrMagnitude > 0.01f && b.sqrMagnitude > 0.01f && Vector3.Dot(a.normalized, b.normalized) < -0.8f;
        }
    }
}
