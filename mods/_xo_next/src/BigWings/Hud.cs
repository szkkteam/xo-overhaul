using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Common.Input;
using Artitas;
using Common.Input.DataStructures;
using Common.InputHandling;
using HarmonyLib;
using UnityEngine;
using UnityEngine.UI;
using Xenonauts;
using Xenonauts.Strategy.UI;
using Xenonauts.Strategy.UI.Components.AirCombat;

namespace XoOverhaul.BigWings
{
    /// <summary>
    /// The fight's own screen. Two things there know only three aircraft: the keys 1-3 are an array that is asked for every aircraft at every
    /// key press (a fourth one throws), and three cards fill the right edge from top to bottom. And every card has room for two rows of
    /// weapons, ours carry up to four: a card grows by the rows it lacks.
    /// </summary>
    internal static class Hud
    {
        internal const float WIDTH = 313, HEIGHT = 346, GAP = 10, ROOM = 1060; // the screen is always 1080 high here, 10 free above and below
        private const float ROW = 55, WEAPONS = 113, FULL = 301, BETWEEN = 3; private const int ROWS = 2; // the card's prefab: room for two rows
        internal static float Scale = 0.72f; // two columns, three rows
        private static InputMap[] _keys;

        internal static void Hook(Harmony h)
        {
            h.Patch(WingsModule.Need(typeof(AirCombatElement), "OnInputEvents"), transpiler: new HarmonyMethod(typeof(Hud), nameof(KeysTranspiler)));
            h.Patch(WingsModule.Need(typeof(AirCombatElement), "OnEnter"), postfix: new HarmonyMethod(typeof(Hud), nameof(EnterPostfix)));
        }

        private static readonly FieldInfo MapsField = AccessTools.Field(typeof(AirCombatElement), "SELECTION_INPUT_MAPS");
        private static IEnumerable<CodeInstruction> KeysTranspiler(IEnumerable<CodeInstruction> instructions) =>
            WingsModule.Swap(instructions, MapsField, AccessTools.Method(typeof(Hud), nameof(Keys)), "OnInputEvents");

        /// <summary>Vanilla's three (the player may have changed them in the options), then the plain keys 4 to 9.</summary>
        public static InputMap[] Keys()
        {
            if (_keys != null) return _keys;
            var list = ((InputMap[])MapsField.GetValue(null)).ToList();
            for (int i = list.Count + 1; i <= 9; i++)
                list.Add(new InputMap
                {
                    Context = Taxonomies.InputMappings.XENONAUTS_AIR_COMBAT, UID = "select_unit_" + i, Name = "Select Unit " + i, Description = "", IsEditable = false, SortOrder = 10f + i,
                    DefaultStrategy = new ActionInputMapStrategy { KeyState = KeyState.Down, KeyBinding1 = new KeyBinding(Modifiers.None, KeyCode.Alpha0 + i) }
                });
            return _keys = list.ToArray();
        }

        private static void EnterPostfix(AirCombatElement __instance)
        {
            try { Arrange(__instance); } catch (Exception e) { Overhaul.ErrorOnce("BigWings.Hud", e); }
        }

        internal static void Arrange(AirCombatElement hud)
        {
            Transform panel = hud._localPlayerPanel.aircraftContainer.transform;
            var cards = panel.Cast<Transform>().Where(t => t.gameObject.activeSelf).Select(t => t.GetComponent<AirCombatAircraftController>()).Where(c => c != null).ToList();
            if (cards.Count == 0) return; // nobody there yet, or nobody left
            Transform back = panel.parent.Find("interceptors_panel_background");
            var group = panel.GetComponent<VerticalLayoutGroup>();
            bool many = cards.Count > WingsModule.VANILLA;
            int columns = many ? 2 : 1;
            // side by side they are as high as the taller one
            var heights = cards.Select((c, i) => (Height: HEIGHT + ROW * Math.Max(0, Rows(c) - ROWS), Line: i / columns)).GroupBy(x => x.Line).Select(g => g.Max(x => x.Height)).ToList();
            for (int i = 0; i < cards.Count; i++) Resize(cards[i], heights[i / columns]);
            // the dark boxes behind the three vanilla cards; every card draws its own
            if (back != null && back != panel) back.gameObject.SetActive(!many && heights.All(x => x <= HEIGHT));
            if (group != null) group.enabled = !many;
            float scale = Math.Min(many ? Scale : 1, ROOM / (heights.Sum() + GAP * (heights.Count - 1)));
            panel.localScale = new Vector3(scale, scale, 1);
            if (!many) return;
            for (int i = 0; i < cards.Count; i++)
            {
                var t = (RectTransform)cards[i].transform;
                t.anchorMin = t.anchorMax = t.pivot = Vector2.one;
                t.sizeDelta = new Vector2(WIDTH, heights[i / 2]);
                t.anchoredPosition = new Vector2(i % 2 == 0 ? -(WIDTH + GAP) : 0, -heights.Take(i / 2).Sum(x => x + GAP));
            }
        }

        // As the card's own flow layout does it: a new row when the next weapon does not fit any more.
        internal static int Rows(AirCombatAircraftController card)
        {
            int rows = 0; float used = 0;
            foreach (Transform t in card.weaponContainer.transform)
            {
                var weapon = t.GetComponent<AirCombatWeaponController>();
                if (weapon == null || !t.gameObject.activeSelf) continue;
                float width = weapon.layoutElement.preferredWidth;
                if (rows == 0 || used + BETWEEN + width > FULL + 0.5f) { rows++; used = width; }
                else used += BETWEEN + width;
            }
            return rows;
        }

        // The cards come from a pool, so a plain one is set back as well. All parts of a card hang from its top edge, only the weapons from the bottom.
        private static void Resize(AirCombatAircraftController card, float height)
        {
            if (card.GetComponent<LayoutElement>() is LayoutElement whole) whole.minHeight = height;
            if (card.aliveContainer.GetComponent<LayoutElement>() is LayoutElement alive) alive.preferredHeight = height;
            var weapons = (RectTransform)card.weaponContainer.transform;
            weapons.sizeDelta = new Vector2(weapons.sizeDelta.x, WEAPONS + height - HEIGHT);
        }
    }
}
