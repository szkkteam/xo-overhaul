using System;
using UnityEngine;
using UnityEngine.UI;

namespace XoInventory
{
    // Fits Kit (belt_row) + Backpack (backpack_row) into the loadout column. 1.1.1: event-driven and analytic.
    //  * Runs only when marked dirty (board target / mask / cells / config changed, or the panel re-opens),
    //    two frames later, max 4 fits per second (a cap trip is logged).
    //  * Measures only things we never modify: the unscaled preferred heights of the kit/pack rows and of the
    //    other rows, layout-group padding/spacing, and a fixed room (Armory: the screen-stretched loadout column;
    //    GC: the full-screen panel root minus the other master_container rows). Our outputs (row scale,
    //    actor_loadout minHeight, column width, panel scale) are computed from those numbers, never read back.
    //  * stacked if s = (room - base) / (kit + pack) >= minScale, else side by side with s = (room - base) / max(kit, pack).
    //  * applied only if the mode changes or the scale moves > 2 %.
    internal sealed class XoFitView : MonoBehaviour
    {
        public static int DirtyStamp;
        public static void MarkDirty() => DirtyStamp++;

        private bool _strategy;
        private RectTransform _list, _belt, _pack, _roomRect, _panel, _upperRow, _wrapper;
        private VerticalLayoutGroup _vlg, _invVlg;
        private LayoutElement _columnLE;
        private float _origMinW, _origPrefW, _origMinH;
        private int _beltIndex, _packIndex;
        private float _scale = -1f, _panelScale = 1f;
        private bool _side;
        private int _seenStamp = -1, _waitFrames;
        private float _capWindow; private int _capCount; private bool _capLogged;
        private string _lastLog;

        public static void Attach(Transform beltController, bool strategy)
        {
            Transform beltRow = null;
            for (var t = beltController.parent; t != null; t = t.parent) if (t.name == "belt_row") { beltRow = t; break; }
            if (beltRow == null || beltRow.parent == null) return;
            var list = beltRow.parent;
            if (list.name == "xo_kit_pack_row") list = list.parent; // side-by-side mode is active
            if (list == null) return;
            if (list.GetComponent<XoFitView>() != null) { MarkDirty(); return; }
            var pack = list.Find("backpack_row");
            if (pack == null) { Hooks.Log("fit: no backpack_row next to belt_row, fit off"); return; }
            var f = list.gameObject.AddComponent<XoFitView>();
            f._strategy = strategy;
            f._list = (RectTransform)list;
            f._vlg = list.GetComponent<VerticalLayoutGroup>();
            f._belt = (RectTransform)beltRow;
            f._pack = (RectTransform)pack;
            string column = strategy ? "loadout" : "actor_loadout";
            Transform prev = list;
            for (var t = list; t != null; prev = t, t = t.parent)
            {
                if (t.name == column) { f._columnLE = t.GetComponent<LayoutElement>(); if (strategy) { f._roomRect = (RectTransform)t; break; } }
                if (!strategy && t.name == "inventory_container") f._invVlg = t.GetComponent<VerticalLayoutGroup>();
                if (!strategy && t.name == "master_container") { f._panel = (RectTransform)t; f._upperRow = prev as RectTransform; f._roomRect = t.parent as RectTransform; break; }
            }
            if (f._columnLE != null) { f._origMinW = f._columnLE.minWidth; f._origPrefW = f._columnLE.preferredWidth; f._origMinH = f._columnLE.minHeight; }
            if (f._vlg != null) { f._vlg.childScaleHeight = true; f._vlg.childScaleWidth = true; }
            if (strategy && f._vlg != null && Layouts.Config.Ui.ArmorySpacing >= 0f) f._vlg.spacing = Layouts.Config.Ui.ArmorySpacing; // once
            Hooks.Log($"fit helper attached: {(strategy ? "Armory" : "GC")} list '{list.name}', column LE {(f._columnLE != null)}, room '{f._roomRect?.name}', upper row '{f._upperRow?.name}'");
            MarkDirty();
        }

        private void OnEnable() => MarkDirty();

        private void LateUpdate()
        {
            if (_list == null || _vlg == null || _roomRect == null) return;
            if (_seenStamp != DirtyStamp) { _seenStamp = DirtyStamp; _waitFrames = 2; return; } // let new cells settle
            if (_waitFrames <= 0) return;
            if (--_waitFrames > 0) return;
            float now = Time.unscaledTime;
            if (now - _capWindow > 1f) { _capWindow = now; _capCount = 0; }
            if (++_capCount > 4)
            {
                if (!_capLogged) { _capLogged = true; Hooks.Log("fit: more than 4 fits in one second — skipped (cap)"); }
                _waitFrames = 1;
                return;
            }
            try { Fit(); }
            catch (Exception e) { Plugin.WarnOnce("Fit", e); _list = null; }
        }

        private static float Pref(RectTransform rt) => LayoutUtility.GetPreferredHeight(rt);

        private static bool Ignored(RectTransform rt)
        {
            var le = rt.GetComponent<LayoutElement>();
            return le != null && le.ignoreLayout;
        }

        private void Fit()
        {
            var ui = Layouts.Config.Ui;
            // fresh preferred sizes of the rows' own content (independent of our scale / min height)
            LayoutRebuilder.ForceRebuildLayoutImmediate(_belt);
            LayoutRebuilder.ForceRebuildLayoutImmediate(_pack);
            bool packOn = _pack.gameObject.activeSelf;
            float kitH = Pref(_belt), packH = packOn ? Pref(_pack) : 0f;
            float kitW = LayoutUtility.GetPreferredWidth(_belt), packW = packOn ? LayoutUtility.GetPreferredWidth(_pack) : 0f;

            float others = _vlg.padding.top + _vlg.padding.bottom; int nOthers = 0;
            for (int c = 0; c < _list.childCount; c++)
            {
                var ch = _list.GetChild(c) as RectTransform;
                if (ch == null || ch == _belt || ch == _pack || ch == _wrapper || !ch.gameObject.activeSelf || Ignored(ch)) continue;
                others += Pref(ch); nOthers++;
            }
            float sp = _vlg.spacing;

            float room, avail = 0f, masterOverhead = 0f, invPad = 0f;
            if (_strategy) room = _roomRect.rect.height; // stretched by the screen layout, never touched by us
            else
            {
                avail = _roomRect.rect.height * 0.95f; // full-screen panel root (1080 reference units), never touched
                var mv = _panel.GetComponent<VerticalLayoutGroup>();
                int n = 0;
                if (mv != null) masterOverhead += mv.padding.top + mv.padding.bottom;
                for (int c = 0; c < _panel.childCount; c++)
                {
                    var ch = _panel.GetChild(c) as RectTransform;
                    if (ch == null || !ch.gameObject.activeSelf || Ignored(ch)) continue;
                    n++;
                    if (ch != _upperRow) masterOverhead += Pref(ch); // top bar, Ground row, bottom bar: not ours
                }
                if (mv != null && n > 1) masterOverhead += mv.spacing * (n - 1);
                if (_invVlg != null) invPad = _invVlg.padding.top + _invVlg.padding.bottom;
                room = avail - masterOverhead - invPad;
            }

            float baseSt = others + sp * (nOthers + (packOn ? 1 : 0));
            float baseSide = others + sp * nOthers;
            float sSt = kitH + packH > 1f ? (room - baseSt) / (kitH + packH) : 1f;
            bool side = ui.FitToScreen && packOn && sSt < ui.MinScale;
            float s = !ui.FitToScreen ? 1f
                    : !side ? Mathf.Clamp(sSt, ui.MinScale, 1f)
                    : Mathf.Clamp((room - baseSide) / Mathf.Max(1f, Mathf.Max(kitH, packH)), ui.MinScale, 1f);
            float listNeed = side ? baseSide + s * Mathf.Max(kitH, packH) : baseSt + s * (kitH + packH);

            bool apply = side != _side || _scale < 0f || Mathf.Abs(s - _scale) / Mathf.Max(0.01f, _scale) > 0.02f;
            if (apply)
            {
                SetSide(side);
                _scale = s;
                var v = new Vector3(s, s, 1f);
                _belt.localScale = v; _pack.localScale = v;
                if (_columnLE != null)
                {
                    float w = s * (kitW + packW) + 12f;
                    _columnLE.minWidth = side ? Mathf.Max(_origMinW, w) : _origMinW;
                    _columnLE.preferredWidth = side ? Mathf.Max(_origPrefW, w) : _origPrefW;
                    if (!_strategy) _columnLE.minHeight = Mathf.Max(_origMinH, listNeed + invPad); // computed, never measured back
                }
                if (!_strategy && _panel != null)
                {
                    float panelNeed = masterOverhead + Mathf.Max(listNeed + invPad, _origMinH);
                    _panelScale = ui.FitToScreen && panelNeed > avail ? Mathf.Clamp(avail / panelNeed, ui.MinScale, 1f) : 1f;
                    _panel.localScale = new Vector3(_panelScale, _panelScale, 1f);
                }
            }
            string line = $"fit {(_strategy ? "Armory" : "GC")}: room {room:0} (other rows {baseSt:0}), kit {kitH:0} + pack {packH:0} → {(side ? "SIDE-BY-SIDE" : "stacked")}, rows scale {_scale:0.00}" +
                          (_strategy ? "" : $", panel overhead {masterOverhead:0}, panel scale {_panelScale:0.00}") + $", applied {apply}, screen {Screen.width}x{Screen.height}";
            if (line != _lastLog) { _lastLog = line; Hooks.Log(line); }
        }

        private void SetSide(bool side)
        {
            if (side == _side) return;
            _side = side;
            if (side)
            {
                _beltIndex = _belt.GetSiblingIndex(); _packIndex = _pack.GetSiblingIndex();
                var go = new GameObject("xo_kit_pack_row", typeof(RectTransform));
                _wrapper = (RectTransform)go.transform;
                _wrapper.SetParent(_list, false);
                _wrapper.SetSiblingIndex(Math.Min(_beltIndex, _packIndex));
                var h = go.AddComponent<HorizontalLayoutGroup>();
                h.spacing = 12f; h.childAlignment = TextAnchor.UpperLeft;
                h.childControlWidth = true; h.childControlHeight = true;
                h.childForceExpandWidth = false; h.childForceExpandHeight = false;
                h.childScaleWidth = true; h.childScaleHeight = true;
                _belt.SetParent(_wrapper, false);
                _pack.SetParent(_wrapper, false);
                Hooks.Log("fit: backpack placed beside the kit");
            }
            else if (_wrapper != null)
            {
                var first = _beltIndex < _packIndex ? _belt : _pack;
                var second = first == _belt ? _pack : _belt;
                first.SetParent(_list, false); first.SetSiblingIndex(Math.Min(_beltIndex, _packIndex));
                second.SetParent(_list, false); second.SetSiblingIndex(Math.Max(_beltIndex, _packIndex));
                Destroy(_wrapper.gameObject);
                _wrapper = null;
                Hooks.Log("fit: backpack back in the column");
            }
        }
    }
}
