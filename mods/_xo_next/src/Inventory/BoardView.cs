using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Artitas;
using Code.Screens.Strategy.UI.Components.Armory;
using Common.Boards;
using Common.UI.DataStructures;
using HarmonyLib;
using TMPro;
using UnityEngine;
using UnityEngine.UI;
using Xenonauts.Common.Components.Item;
using Xenonauts.Common.UI.Components.Inventory;
using Xenonauts.Strategy.Systems;

namespace XoInventory
{
    // Sits on each board view (ArmoryInventorySlotWithBoardController / GCInventorySlotWithBoardController).
    // Pure presentation + (Armory only) lazy re-validation; vanilla still owns cells, items, drag and drop.
    internal sealed class XoBoardView : MonoBehaviour
    {
        private MonoBehaviour _ctrl;
        private UIController<Entity> _ui;
        private bool _strategy;
        private FieldInfo _slotsF, _bgF, _normalF, _validF, _invalidF;
        private string _where;

        private Entity _target;
        private BoardMask _mask;
        private InventorySlotBoardController[] _cells;
        private int _cfgVersion = -1;
        private float _nextPoll;
        private readonly List<GameObject> _labels = new List<GameObject>();
        private Color[] _outlineOrig;
        private bool _needEnforce;
        private string _lastLog;
        private TMP_Text _title;
        private string _titleOrig;

        public void Init(MonoBehaviour ctrl)
        {
            _ctrl = ctrl;
            _ui = ctrl as UIController<Entity>;
            _strategy = ctrl is ArmoryInventorySlotWithBoardController;
            var t = ctrl.GetType();
            _slotsF = AccessTools.Field(t, "_slots");
            _bgF = AccessTools.Field(t, "boardBackgroundContainer");
            _normalF = AccessTools.Field(t, "NormalColor");
            _validF = AccessTools.Field(t, "ValidColor");
            _invalidF = AccessTools.Field(t, "InvalidColor");
            _where = (_strategy ? "Armory " : "GC ") + ctrl.gameObject.name;
            if (_slotsF == null) Plugin.WarnOnceMsg("noslots", "[xo] inventory: _slots field not found on " + t.FullName + " — tiles will not be painted");
        }

        private void LateUpdate()
        {
            if (_ui == null) return;
            try
            {
                Entity target = _ui.Target;
                var cells = _slotsF?.GetValue(_ctrl) as InventorySlotBoardController[];
                bool changed = !ReferenceEquals(target, _target) || !ReferenceEquals(cells, _cells) || _cfgVersion != Layouts.Version;
                if (changed || Time.unscaledTime >= _nextPoll)
                {
                    _nextPoll = Time.unscaledTime + 0.25f;
                    BoardMask mask = null;
                    if (target != null && target.IsAlive()) mask = Layouts.GetMask(target);
                    if (changed || !ReferenceEquals(mask, _mask))
                    {
                        if (!ReferenceEquals(cells, _cells)) { _outlineOrig = null; _labels.Clear(); }
                        bool maskChanged = !ReferenceEquals(mask, _mask) || !ReferenceEquals(target, _target);
                        _target = target; _cells = cells; _mask = mask; _cfgVersion = Layouts.Version;
                        Decorate(target);
                        if (maskChanged && _strategy && mask != null) _needEnforce = true;
                    }
                }
                Paint();
                if (_needEnforce) { _needEnforce = false; EnforceNow(); }
            }
            catch (Exception e) { Plugin.WarnOnce("BoardView " + _where, e); _ui = null; } // stop this view, vanilla keeps working
        }

        private void Decorate(Entity target)
        {
            var cfg = Layouts.Config.Ui;
            string kind = Layouts.BoardKind(target);
            int width = target != null && target.HasBoard() ? target.Board().value.BoardParam.width : 0;
            var bg = _bgF?.GetValue(_ctrl) as GameObject;
            var grid = bg != null ? bg.GetComponent<GridLayoutGroup>() : null;
            if (grid != null && width > 0 && grid.constraint == GridLayoutGroup.Constraint.FixedColumnCount && grid.constraintCount != width)
            {
                grid.constraintCount = width;
                Hooks.Log($"{_where}: grid column count set to board width {width}");
            }
            foreach (var l in _labels) if (l != null) Destroy(l);
            _labels.Clear();
            if (_cells == null) return;
            if (_outlineOrig == null)
            {
                _outlineOrig = new Color[_cells.Length];
                for (int c = 0; c < _cells.Length; c++) { var o = Outline(c); _outlineOrig[c] = o != null ? o.color : Color.white; }
            }
            var m = _mask;
            Board board = target != null && target.HasBoard() ? target.Board().value : null;
            int lastRowNeeded = m == null ? int.MaxValue : m.UsedRows - 1;
            if (m != null && board != null)
                for (int c = 0; c < _cells.Length && c < board.Slots.Length; c++)
                    if (board.Slots[c].Any()) lastRowNeeded = Math.Max(lastRowNeeded, c / Math.Max(1, m.Width)); // never hide a row that holds an item
            for (int c = 0; c < _cells.Length; c++)
            {
                var cell = _cells[c];
                if (cell == null) continue;
                var o = Outline(c);
                if (m == null)
                {
                    if (!cell.gameObject.activeSelf) cell.gameObject.SetActive(true);
                    if (o != null) o.color = _outlineOrig[c];
                    if (_normalF != null && cell.Background != null) cell.Background.color = (Color)_normalF.GetValue(_ctrl); // back to vanilla look
                    continue;
                }
                int row = c / m.Width, b = c < m.Cell.Length ? m.Cell[c] : -1;
                bool show = !cfg.HideEmptyTrailingRows || row <= lastRowNeeded;
                if (cell.gameObject.activeSelf != show) cell.gameObject.SetActive(show);
                if (o != null) o.color = b < 0 ? cfg.DisabledOutline : (cfg.Outline.TryGetValue(m.Blocks[b].Kind, out var oc) ? oc : _outlineOrig[c]);
            }
            if (m != null && cfg.BlockBorderWidth > 0f)
            {
                // a solid frame on every block edge (next to another block, a disabled cell or the board edge),
                // so adjacent pouches read as separate containers
                Color bc = cfg.Fill.TryGetValue("blockBorder", out var bcol) ? bcol : new Color(0.92f, 0.86f, 0.62f, 0.9f);
                for (int c = 0; c < _cells.Length && c < m.Cell.Length; c++)
                {
                    int b = m.Cell[c];
                    if (b < 0 || _cells[c] == null) continue;
                    int i = c % m.Width, j = c / m.Width;
                    if (m.BlockAt(i - 1, j) != b) _labels.Add(Edge(_cells[c].transform, 0, cfg.BlockBorderWidth, bc));
                    if (m.BlockAt(i + 1, j) != b) _labels.Add(Edge(_cells[c].transform, 1, cfg.BlockBorderWidth, bc));
                    if (m.BlockAt(i, j - 1) != b) _labels.Add(Edge(_cells[c].transform, 2, cfg.BlockBorderWidth, bc));
                    if (m.BlockAt(i, j + 1) != b) _labels.Add(Edge(_cells[c].transform, 3, cfg.BlockBorderWidth, bc));
                }
            }
            if (m != null && cfg.ShowLabels)
                foreach (var blk in m.Blocks)
                {
                    int c = blk.Y * m.Width + blk.X;
                    if (string.IsNullOrEmpty(blk.Label) || c >= _cells.Length || _cells[c] == null) continue;
                    _labels.Add(MakeLabel(_cells[c].transform, blk.Label, cfg.Label));
                }
            SetTitle(kind, m);
            string line = m == null ? $"{_where}: {(kind ?? "other")} slot, vanilla grid (armour '{Layouts.ArmourKey(Layouts.ArmourOf(Layouts.OwnerOf(target))) ?? "none"}')"
                                    : $"{_where}: armour '{m.ArmourKey}' -> {m.Describe()}";
            if (target != null && line != _lastLog) { _lastLog = line; Hooks.Log(line); }
            if (m != null && _strategy && kind == Layouts.KIT) StrategyBeltRowFixups();
            if (kind == Layouts.KIT) XoFitView.Attach(transform, _strategy);
        }

        private void Paint()
        {
            if (_cells == null || _mask == null) return;
            var cfg = Layouts.Config.Ui;
            Color valid = _validF != null ? (Color)_validF.GetValue(_ctrl) : new Color(1, 1, 1, 0.078f);
            Color invalid = _invalidF != null ? (Color)_invalidF.GetValue(_ctrl) : new Color(1, 0, 0, 0.078f);
            var m = _mask;
            for (int c = 0; c < _cells.Length; c++)
            {
                var cell = _cells[c];
                if (cell == null) continue;
                var img = cell.Background;
                if (img == null) continue;
                var cur = img.color;
                if (Near(cur, valid) || Near(cur, invalid)) continue; // vanilla drag feedback wins
                int b = c < m.Cell.Length ? m.Cell[c] : -1;
                Color want = b < 0 ? cfg.Disabled : (cfg.Fill.TryGetValue(m.Blocks[b].Kind, out var f) ? f : cur);
                if (!Near(cur, want)) img.color = want;
            }
        }

        private void EnforceNow()
        {
            try
            {
                var ctrl = _ctrl as ArmoryInventorySlotWithBoardController;
                if (ctrl == null || _target == null) return;
                var world = _ui.World;
                var sys = world.GetSystem<StrategyInventorySystem>();
                var p = ctrl.GetContext().CalculateInventoryParameters();
                Entity retInv = null; IInventorySlotType retSlot = MainBaseSlots.Stores();
                var ret = p.GetOrDefault<Artitas.Utils.Optional<(Entity, IInventorySlotType)>>("returnInventory", StrategyInventoryParameters.Default);
                if (ret.IsSet) { retInv = ret.Value.Item1; retSlot = ret.Value.Item2; }
                else retInv = world.GetSystem<GeoBaseSystem>()?.GetSelectedGeoBase();
                Enforcer.Enforce(sys, Layouts.OwnerOf(_target), p, retInv, retSlot, "Armory view");
            }
            catch (Exception e) { Plugin.WarnOnce("EnforceNow", e); }
        }

        // The strategy belt row carries a decorative 5x5 "fake_background" grid and a 280 px min height:
        // hide the fake cells and let the row shrink to the real (masked) board.
        private bool _beltRowDone;
        private void StrategyBeltRowFixups()
        {
            if (_beltRowDone) return;
            _beltRowDone = true;
            for (var t = transform.parent; t != null; t = t.parent)
            {
                if (t.name != "belt_row") continue;
                var le = t.GetComponent<LayoutElement>();
                if (le != null) le.minHeight = -1;
                var fake = t.Find("fake_background");
                if (fake != null)
                    foreach (var tr in fake.GetComponentsInChildren<Transform>(true))
                        if (tr.name.StartsWith("background - ")) tr.gameObject.SetActive(false);
                Hooks.Log("Armory belt row: decorative 5x5 grid hidden, min height released");
                break;
            }
        }

        private void SetTitle(string kind, BoardMask m)
        {
            if (kind == null) return;
            if (_title == null)
            {
                _title = FindTitle();
                if (_title == null) return;
                _titleOrig = _title.text;
                foreach (var mb in _title.GetComponents<MonoBehaviour>())
                    if (mb != null && mb.GetType().Name == "Localize") mb.enabled = false; // keep our text
            }
            var titles = Layouts.Config.BoardTitles;
            string baseName = titles.TryGetValue(kind, out var tt) ? tt : kind;
            _title.text = m == null ? (_titleOrig ?? baseName) : $"{baseName} · {m.LayoutLabel}";
        }

        private TMP_Text FindTitle()
        {
            var t = transform.Find("title/label");
            if (t != null) return t.GetComponent<TMP_Text>();
            // strategy belt: the visible label lives in the sibling decorative copy
            for (var p = transform.parent; p != null; p = p.parent)
                if (p.name == "belt_row")
                {
                    var l = p.Find("fake_background/belt/label_container/label");
                    return l != null ? l.GetComponent<TMP_Text>() : null;
                }
            return null;
        }

        private GameObject MakeLabel(Transform cell, string text, Color color)
        {
            var go = new GameObject("xo_label", typeof(RectTransform));
            go.transform.SetParent(cell, false);
            var rt = (RectTransform)go.transform;
            rt.anchorMin = Vector2.zero; rt.anchorMax = Vector2.one;
            rt.offsetMin = new Vector2(3, 2); rt.offsetMax = new Vector2(-2, -2);
            var le = go.AddComponent<LayoutElement>(); le.ignoreLayout = true;
            var tmp = go.AddComponent<TextMeshProUGUI>();
            var font = FontSource();
            if (font != null) { tmp.font = font.font; tmp.fontSharedMaterial = font.fontSharedMaterial; }
            tmp.text = text;
            tmp.fontSize = 11;
            tmp.enableWordWrapping = false;
            tmp.alignment = TextAlignmentOptions.TopLeft;
            tmp.color = color;
            tmp.raycastTarget = false;
            return go;
        }

        // side: 0 left, 1 right, 2 top, 3 bottom
        private static GameObject Edge(Transform cell, int side, float w, Color color)
        {
            var go = new GameObject("xo_edge", typeof(RectTransform));
            go.transform.SetParent(cell, false);
            var rt = (RectTransform)go.transform;
            switch (side)
            {
                case 0: rt.anchorMin = new Vector2(0, 0); rt.anchorMax = new Vector2(0, 1); rt.offsetMin = Vector2.zero; rt.offsetMax = new Vector2(w, 0); break;
                case 1: rt.anchorMin = new Vector2(1, 0); rt.anchorMax = new Vector2(1, 1); rt.offsetMin = new Vector2(-w, 0); rt.offsetMax = Vector2.zero; break;
                case 2: rt.anchorMin = new Vector2(0, 1); rt.anchorMax = new Vector2(1, 1); rt.offsetMin = new Vector2(0, -w); rt.offsetMax = Vector2.zero; break;
                default: rt.anchorMin = new Vector2(0, 0); rt.anchorMax = new Vector2(1, 0); rt.offsetMin = Vector2.zero; rt.offsetMax = new Vector2(0, w); break;
            }
            go.AddComponent<LayoutElement>().ignoreLayout = true;
            var img = go.AddComponent<Image>();
            img.color = color;
            img.raycastTarget = false;
            return go;
        }

        private TMP_Text FontSource()
        {
            if (_title != null) return _title;
            return GetComponentInChildren<TMP_Text>(true);
        }

        private Image Outline(int c)
        {
            var cell = _cells[c];
            if (cell == null) return null;
            var o = cell.transform.Find("outline");
            return o != null ? o.GetComponent<Image>() : null;
        }

        private static bool Near(Color a, Color b) => Mathf.Abs(a.r - b.r) < 0.01f && Mathf.Abs(a.g - b.g) < 0.01f && Mathf.Abs(a.b - b.b) < 0.01f && Mathf.Abs(a.a - b.a) < 0.01f;
    }
}
