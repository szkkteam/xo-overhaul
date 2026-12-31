using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Utils;
using Common.Boards;
using Common.Mechanics.Factions;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Components.Item;
using Xenonauts.Common.Systems;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Utils;
using XoInventory;
using XoOverhaul.Medals;

namespace XoOverhaul.TuCost
{
    // What it costs to move an item, depending on where it is carried: draw (by source zone) + stow (by target slot).
    // Every method returns null for "keep the vanilla cost". Only the player's own soldiers whose armour has a kit
    // layout are affected; aliens, vehicles and the AI never are.
    internal static class Costs
    {
        internal enum Zone { Unknown, Hands, Vest, Pouch, Pack, Ground, Armour }

        internal static readonly Dictionary<Zone, float> Draw = new Dictionary<Zone, float>
        {
            [Zone.Hands] = 0, [Zone.Vest] = 2, [Zone.Pouch] = 3, [Zone.Pack] = 12, [Zone.Ground] = 6, [Zone.Armour] = 10,
        };

        // The game does not say in which cell an item lands, only in which slot. Vest and pouch cost the same for that reason.
        internal static readonly Dictionary<Zone, float> Stow = new Dictionary<Zone, float>
        {
            [Zone.Hands] = 0, [Zone.Vest] = 2, [Zone.Pouch] = 2, [Zone.Pack] = 6, [Zone.Ground] = 0, [Zone.Armour] = 10,
        };

        // Added to the weapon's own reload cost.
        internal static readonly Dictionary<Zone, float> ReloadDraw = new Dictionary<Zone, float>
        {
            [Zone.Hands] = 0, [Zone.Vest] = 0, [Zone.Pouch] = 2, [Zone.Pack] = 12, [Zone.Ground] = 6, [Zone.Armour] = 10,
        };

        internal const float HAND_TO_HAND = 4f;
        // masters/item/item.json: any own slot to any other. Mission items (data crystal, briefcase) have their own, lower price.
        private const float VANILLA_MOVE = 10f;

        // ---- where an item was before it was moved ----

        // The game asks for the price of a finished move after the item has left its cell, and for a swap it does not
        // keep the old cell at all. So the cell is remembered whenever an item leaves a grid in the inventory panel.
        private static readonly Dictionary<Entity, KeyValuePair<Entity, PositionData>> LastCell = new Dictionary<Entity, KeyValuePair<Entity, PositionData>>();

        internal static void Forget() => LastCell.Clear();

        internal static void Remember(GCInventorySystem inventory, Entity slot, Entity item, Optional<PositionData> position)
        {
            if (inventory.ActiveSoldier == null || !position.IsSet) return;
            // An item that was already moved in this session is priced from its first place.
            if (inventory.ActiveSoldier.InventoryMovementTracking()?.ContainsKey(item) == true) return;
            LastCell[item] = new KeyValuePair<Entity, PositionData>(slot, position.Value);
        }

        // A swap may record the move without its first cell. By then the item can lie somewhere else in the same grid, so
        // the remembered cell goes first: the check before the swap used it too, and both must give the same price.
        private static Optional<PositionData> OriginCell(Optional<PositionData> tracked, Entity item, Entity origin) =>
            !tracked.IsSet && LastCell.TryGetValue(item, out var last) && origin.Equals(last.Key) ? last.Value : tracked;

        // ---- prices ----

        internal static float? Move(InventoryMovementTrackingComponent moves, Entity actor, Entity item, Entity sourceSlot, Entity targetSlot)
        {
            if (!Applies(actor)) return null;
            bool moved = moves.ContainsKey(item);
            Entity origin = moved ? moves[item].Origin : sourceSlot;
            if (origin == null || origin.Equals(targetSlot)) return null; // vanilla: free
            if (item.InventoryMovementStrategy().Calculate(actor.GetSlot(CombatantSlots.Belt()).Value, actor.GetSlot(CombatantSlots.Primary()).Value) != VANILLA_MOVE) return null;

            Zone from = SourceZone(actor, item, origin, moved ? OriginCell(moves[item].OriginPositionData, item, origin) : Optional<PositionData>.None);
            if (from == Zone.Unknown) return null;

            if (targetSlot.InventorySlotType().Is(FirearmSlots.Ammo()))
            {
                Entity weapon = Layouts.OwnerOf(targetSlot);
                if (weapon == null || !item.IsMemberOfAmmo() || !weapon.HasReloadCost()) return null;
                return Reload(actor, weapon, from);
            }
            // Vanilla: free. The clip that a new one pushes out is charged as a second move, and the reload already pays for it.
            if (origin.InventorySlotType().Is(FirearmSlots.Ammo()) && from == Zone.Hands) return null;

            Zone to = SlotZone(actor, targetSlot, item, Optional<PositionData>.None);
            if (to == Zone.Unknown || from == Zone.Ground && to == Zone.Ground) return null;
            return from == Zone.Hands && to == Zone.Hands ? HAND_TO_HAND : Draw[from] + Stow[to];
        }

        // The reload button: the clip is still where it is carried.
        internal static float? QuickReload(Entity actor, Entity weapon, Entity clip)
        {
            if (weapon == null || clip == null || !Applies(actor) || !weapon.HasReloadCost() || weapon.FreeReload()) return null;
            if (!clip.HasCarrier() || clip.HasLoadedWeapon()) return null;
            Zone from = SlotZone(actor, clip.Carrier(), clip, Optional<PositionData>.None);
            return from == Zone.Unknown ? (float?)null : Reload(actor, weapon, from);
        }

        private static float Reload(Entity actor, Entity weapon, Zone from)
        {
            float cost = weapon.ReloadCost().Value;
            if ((from == Zone.Vest || from == Zone.Pouch) && KitAbilities.Has(actor.Get<HistoryComponent>(), KitAbilities.LOCK_AND_LOAD))
                cost = Mathf.Ceil(cost * KitAbilities.LOCK_AND_LOAD_FACTOR);
            return cost + ReloadDraw[from];
        }

        internal static List<Entity> VestFirst(Entity actor, List<Entity> clips)
        {
            if (clips == null || clips.Count < 2 || !Applies(actor)) return clips;
            return clips.OrderBy(c => c.HasCarrier() && SlotZone(actor, c.Carrier(), c, Optional<PositionData>.None) == Zone.Vest ? 0 : 1).ToList(); // stable: fullest first stays
        }

        // ---- zones ----

        internal static bool Applies(Entity actor)
        {
            if (actor == null || !actor.IsLinkedToController(XenonautsConstants.Players.XENONAUT)) return false;
            var belt = actor.GetSlot(CombatantSlots.Belt());
            return belt.IsSet && actor.GetSlot(CombatantSlots.Primary()).IsSet && Layouts.GetMask(belt.Value) != null;
        }

        // A clip taken out of a weapon counts from where that weapon is.
        private static Zone SourceZone(Entity actor, Entity item, Entity slot, Optional<PositionData> trackedCell)
        {
            if (!slot.InventorySlotType().Is(FirearmSlots.Ammo())) return SlotZone(actor, slot, item, trackedCell);
            Entity weapon = Layouts.OwnerOf(slot);
            return weapon == null || !weapon.HasCarrier() ? Zone.Unknown : SlotZone(actor, weapon.Carrier(), weapon, Optional<PositionData>.None);
        }

        private static Zone SlotZone(Entity actor, Entity slot, Entity item, Optional<PositionData> trackedCell)
        {
            if (slot == null || !slot.HasInventorySlotType()) return Zone.Unknown;
            var type = slot.InventorySlotType();
            if (type.Is(ContainerSlots.Ground())) return Zone.Ground;
            Entity owner = Layouts.OwnerOf(slot);
            if (owner == null || !owner.Equals(actor)) return Zone.Unknown; // somebody else's slot
            if (type.Is(CombatantSlots.Primary()) || type.Is(CombatantSlots.Secondary())) return Zone.Hands;
            if (type.Is(CombatantSlots.Armour())) return Zone.Armour;
            var mask = Layouts.GetMask(slot);
            if (mask == null) return Zone.Unknown;
            if (type.Is(CombatantSlots.Backpack())) return Zone.Pack;
            return BeltZone(mask, slot, item, trackedCell);
        }

        // Vest is the answer when the cell is not known: the cheaper one, never to the player's disadvantage.
        private static Zone BeltZone(BoardMask mask, Entity slot, Entity item, Optional<PositionData> trackedCell)
        {
            PositionData cell;
            if (trackedCell.IsSet) cell = trackedCell.Value;
            else if (item.HasCarrier() && slot.Equals(item.Carrier().Value) && item.HasPosition() && slot.HasBoardParams())
                cell = new PositionData { Address = new Address(item.Position(), slot.BoardParams()), Direction = Direction.Construct(item.HasRotation() ? (Quaternion)item.Rotation() : Quaternion.identity) };
            else if (LastCell.TryGetValue(item, out var last) && slot.Equals(last.Key)) cell = last.Value;
            else return Zone.Vest;

            foreach (var a in Hooks.Footprint(item, cell.Address, cell.Direction, Optional<Entity>.None) ?? new HashSet<Address> { cell.Address })
            {
                int block = mask.BlockAt(a.i, a.j);
                if (block < 0) continue;
                string kind = mask.Blocks[block].Kind;
                return kind == "pack" ? Zone.Pack : kind == "pouch" ? Zone.Pouch : Zone.Vest;
            }
            return Zone.Vest;
        }

        internal static string Table() =>
            "draw " + Row(Draw) + "; stow " + Row(Stow) + "; reload + " + Row(ReloadDraw) + $"; hand to hand {HAND_TO_HAND}";

        private static string Row(Dictionary<Zone, float> table) => string.Join(" ", table.Select(p => p.Key.ToString().ToLowerInvariant() + " " + p.Value));
    }
}
