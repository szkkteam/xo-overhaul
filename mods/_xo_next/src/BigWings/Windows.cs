using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using Strategy.UI.Components;
using UnityEngine;
using UnityEngine.UI;
using Xenonauts.Strategy.UI;

namespace XoOverhaul.BigWings
{
    /// <summary>
    /// Launch, squadron and interception windows show their aircraft as cards side by side. The game takes the cards from a pool and hangs
    /// them into three empty places of the window (memberInfoContainers), so only the places are copied, before the first cards arrive.
    /// </summary>
    internal static class Windows
    {
        internal static void Hook(Harmony h)
        {
            HarmonyMethod Pre(string n) => new HarmonyMethod(typeof(Windows), n);
            h.Patch(WingsModule.Need(typeof(AirLaunchControlElement), "OnEnter"), prefix: Pre(nameof(LaunchPrefix)));
            // this one has the loop over the cards in the patched method itself: Harmony compiles it before OnWorldCreate has raised the constant
            h.Patch(WingsModule.Need(typeof(AirSquadronInfoElement), "OnEnter"), prefix: Pre(nameof(SquadronPrefix)), transpiler: new HarmonyMethod(typeof(WingsModule), nameof(WingsModule.ShownTranspiler)));
            // the three interception windows share a generic base class, which Harmony cannot patch safely: each one's own method instead
            h.Patch(WingsModule.Need(typeof(AirUFOInterceptedElement), "OnEnter"), prefix: Pre(nameof(UfoPrefix)));
            h.Patch(WingsModule.Need(typeof(AirSquadronInterceptedElement), "OnEnter"), prefix: Pre(nameof(HuntedPrefix)));
            h.Patch(WingsModule.Need(typeof(AirUFORetaliationInterceptedElement), "OnCreate"), prefix: Pre(nameof(RetaliationPrefix)));
            h.Patch(WingsModule.Need(typeof(XenonautAircraftController), "RefreshDisplay"), postfix: new HarmonyMethod(typeof(Windows), nameof(HangarPostfix)));
        }

        /// <summary>The hangar: no vanilla plane is without a weapon slot (our AWACS is), so the game empties the weapon box but leaves its frame and title.</summary>
        private static void HangarPostfix(XenonautAircraftController __instance)
        {
            try
            {
                if (WeaponBox(__instance) is GameObject box) box.SetActive(__instance.pairedWeaponHardpointContainer.activeSelf || __instance.singleWeaponHardpointContainer.activeSelf);
            }
            catch (Exception e) { Overhaul.ErrorOnce("BigWings.Hangar", e); }
        }

        internal static GameObject WeaponBox(XenonautAircraftController doll)
        {
            Transform box = doll.singleWeaponHardpointContainer.transform.parent;
            return box != doll.transform && box == doll.pairedWeaponHardpointContainer.transform.parent && box != doll.singleNonWeaponHardpointContainer.transform.parent ? box.gameObject : null;
        }

        private static void LaunchPrefix(AirLaunchControlElement __instance) => Grow(__instance, __instance.memberInfoContainers, true, __instance.aircraftInfoController);
        private static void SquadronPrefix(AirSquadronInfoElement __instance) => Grow(__instance, __instance.memberInfoContainers, false, null);
        private static void UfoPrefix(AirUFOInterceptedElement __instance) => Grow(__instance, __instance.memberInfoContainers, false, null);
        private static void HuntedPrefix(AirSquadronInterceptedElement __instance) => Grow(__instance, __instance.memberInfoContainers, false, null);
        private static void RetaliationPrefix(AirUFORetaliationInterceptedElement __instance) => Grow(__instance, __instance.memberInfoContainers, false, null);

        private static void Grow(Component window, List<GameObject> places, bool all, Component beside)
        {
            try
            {
                if (places.Count != WingsModule.VANILLA) return;
                Transform row = places[0].transform.parent;
                var made = new List<GameObject>();
                for (int i = places.Count; i < WingsModule.FIVE; i++)
                {
                    var p = UnityEngine.Object.Instantiate(places[places.Count - 1], row, false);
                    p.name = "member_info_" + i;
                    for (int c = p.transform.childCount - 1; c >= 0; c--) UnityEngine.Object.DestroyImmediate(p.transform.GetChild(c).gameObject);
                    made.Add(p);
                }
                // vanilla order on screen is 1, 0, 2 with the leader in the middle: 3 goes to the left end, 4 to the right end
                int left = places.Min(p => p.transform.GetSiblingIndex()); made[0].transform.SetSiblingIndex(left);
                int right = places.Max(p => p.transform.GetSiblingIndex()); made[1].transform.SetSiblingIndex(right + 1);
                places.AddRange(made);
                row.gameObject.AddComponent<WingRow>().Begin(window.transform, places, all, beside == null ? null : beside.transform as RectTransform);
            }
            catch (Exception e) { Overhaul.ErrorOnce("BigWings.Windows " + window.GetType().Name, e); }
        }
    }

    /// <summary>
    /// Makes the window as wide as its cards. With three aircraft or fewer the last two places are hidden and every width is the vanilla one;
    /// the launch window always shows as many places as may fly, since there the empty ones are an offer.
    /// </summary>
    internal sealed class WingRow : MonoBehaviour
    {
        private const float CARD = 186f; // width of a place in all five windows
        private Transform _window; private List<GameObject> _places; private bool _all; private RectTransform _beside, _frame;
        private float _besideX, _frameWidth; private int _shown;
        private readonly List<(LayoutElement E, float Width, float Pad)> _widths = new List<(LayoutElement, float, float)>();
        private float _framePad;
        private readonly List<(LayoutElement E, float Flex)> _headings = new List<(LayoutElement, float)>();

        internal void Begin(Transform window, List<GameObject> places, bool all, RectTransform beside)
        {
            _window = window; _places = places; _all = all; _beside = beside; _besideX = beside == null ? 0 : beside.anchoredPosition.x;
            float pad = 0;
            for (Transform t = transform; t != null && t != window; t = t.parent)
            {
                var g = t.GetComponent<HorizontalOrVerticalLayoutGroup>(); if (g != null) pad += g.padding.horizontal;
                var e = t.GetComponent<LayoutElement>(); if (e != null && e.preferredWidth > 0) _widths.Add((e, e.preferredWidth, pad));
                if (t.parent == window) { _frame = t as RectTransform; _framePad = pad; var f = t.GetComponent<ContentSizeFitter>(); if (f == null || f.horizontalFit == ContentSizeFitter.FitMode.Unconstrained) _frameWidth = _frame.sizeDelta.x; }
            }
            // the rows of a table grow with the window, its headings do not. In the launch window only the column "name" grows, in the others all do.
            var headings = window.GetComponentsInChildren<HorizontalLayoutGroup>(true).FirstOrDefault(g => g.name == "headers");
            if (headings != null) foreach (Transform t in headings.transform)
                if (t.GetComponent<LayoutElement>() is LayoutElement e && (!all || t.name == "name")) _headings.Add((e, e.flexibleWidth));
            Fit(_all ? WingsModule.Max() : WingsModule.VANILLA);
        }

        private void LateUpdate()
        {
            if (_places == null) return;
            int n = _all ? WingsModule.Max() : WingsModule.VANILLA;
            if (!_all) for (int i = n; i < _places.Count; i++) if (Occupied(_places[i])) n = i + 1;
            if (n != _shown) Fit(n);
        }

        internal static bool Occupied(GameObject place) => place.transform.childCount > 0 && place.GetComponentInChildren<SquadronMemberInfoUnoccupiedController>(true) == null;

        private void Fit(int n)
        {
            _shown = n;
            for (int i = WingsModule.VANILLA; i < _places.Count; i++) _places[i].SetActive(i < n);
            var group = GetComponent<HorizontalLayoutGroup>();
            float cards = n * CARD + (n - 1) * (group == null ? 0 : group.spacing);
            bool wide = n > WingsModule.VANILLA;
            foreach (var (e, width, pad) in _widths) e.preferredWidth = wide ? Mathf.Max(width, cards + pad) : width;
            foreach (var (e, flex) in _headings) e.flexibleWidth = wide ? 1 : flex;
            float frame = cards + _framePad;
            if (_frame != null && _frameWidth > 0) _frame.sizeDelta = new Vector2(wide ? Mathf.Max(_frameWidth, frame) : _frameWidth, _frame.sizeDelta.y);
            if (_beside != null) _beside.anchoredPosition = new Vector2(wide ? Mathf.Min(_besideX, -frame / 2 - 22) : _besideX, _beside.anchoredPosition.y);
        }
    }
}
