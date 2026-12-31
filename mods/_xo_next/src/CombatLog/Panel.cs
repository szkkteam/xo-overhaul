using System;
using System.Collections.Generic;
using Artitas;
using Common.UI.Systems;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using Object = UnityEngine.Object;

namespace XoOverhaul.CombatLog
{
    // The window of the log and its button, on a canvas of its own just above the mission's. It lives as long as the mission's world.
    // Bottom left: the shot info opens bottom right, the soldiers are at the top, the weapons and the end turn button in the middle,
    // the pictures of known aliens end at 254. Units are those of the game's canvas (1080 high).
    internal sealed class Panel
    {
        internal const float LEFT = 8, BUTTON_BOTTOM = 8, BUTTON_WIDTH = 92, BUTTON_HEIGHT = 26, BOTTOM = 262, WIDTH = 460, HEIGHT = 320;
        private const float TITLE = 24, EDGE = 8, GAP = 3, FONT = 14;
        private const int SORT = 25; // the mission's own is 20, dragged things 90, menus from 400

        private static readonly Color32 Back = new Color32(8, 10, 12, 225), Bar = new Color32(38, 42, 46, 255), Grey = new Color32(150, 150, 150, 255), Gold = new Color32(222, 170, 70, 255);
        private static readonly Dictionary<Side, Color32> Colours = new Dictionary<Side, Color32>
        {
            [Side.Ours] = new Color32(140, 205, 140, 255), [Side.Theirs] = new Color32(236, 130, 110, 255), [Side.Neutral] = new Color32(200, 200, 200, 255),
        };

        private sealed class Cell { public Line Line; public int Changed; public float Top, Height; }

        private readonly GameObject _root;
        private readonly RectTransform _window, _view, _content, _button;
        private readonly TextMeshProUGUI _caption, _measure;
        private readonly TMP_FontAsset _font;
        private readonly Func<Line, bool> _lookAt;
        private readonly Camera _camera;
        private readonly List<TextMeshProUGUI> _rows = new List<TextMeshProUGUI>();
        private List<Cell> _cells = new List<Cell>();
        private int _version = -1;
        private float _drawnAt = float.NaN;
        private string _key = "";

        internal Panel(World world, Canvas mission, Action toggle, Func<Line, bool> lookAt)
        {
            _lookAt = lookAt;
            _font = mission.GetComponentInChildren<TMP_Text>(true)?.font;
            _root = UnityUIStateSystem.CreateCanvas(world.Name, "xo_combatlog", SORT);
            _camera = _root.GetComponent<Canvas>().worldCamera;
            try
            {
                _button = Box("button", _root.transform, Back, LEFT, BUTTON_BOTTOM, BUTTON_WIDTH, BUTTON_HEIGHT);
                _button.gameObject.AddComponent<Click>().Do = toggle;
                _caption = Text("caption", _button, FONT, Grey);
                _caption.alignment = TextAlignmentOptions.Center;
                Fill(_caption.rectTransform, 0, 0, 0, 0);

                _window = Box("window", _root.transform, Back, LEFT, BOTTOM, WIDTH, HEIGHT);
                var title = Text("title", _window, FONT, Gold);
                title.text = "COMBAT LOG";
                Strip(title.rectTransform, EDGE, 0);
                var hint = Text("hint", _window, FONT - 2, Grey);
                hint.text = "click a line to look there";
                hint.alignment = TextAlignmentOptions.MidlineRight;
                Strip(hint.rectTransform, 0, EDGE);

                _view = Empty("view", _window);
                Fill(_view, EDGE, EDGE, EDGE + 10, TITLE);
                _view.gameObject.AddComponent<RectMask2D>();
                _content = Empty("content", _view);
                _content.anchorMin = new Vector2(0, 1); _content.anchorMax = Vector2.one; _content.pivot = new Vector2(0, 1);
                _content.offsetMin = _content.offsetMax = Vector2.zero;

                _measure = Row("measure");
                _measure.gameObject.SetActive(false);

                var bar = Box("bar", _window, Bar, 0, 0, 5, 0);
                bar.anchorMin = new Vector2(1, 0); bar.anchorMax = Vector2.one; bar.pivot = new Vector2(1, .5f);
                bar.offsetMin = new Vector2(-9, EDGE); bar.offsetMax = new Vector2(-4, -TITLE);
                var handle = Box("handle", bar, Grey, 0, 0, 0, 0);
                handle.offsetMin = handle.offsetMax = Vector2.zero;
                var scrollbar = bar.gameObject.AddComponent<Scrollbar>();
                scrollbar.handleRect = handle;
                scrollbar.targetGraphic = handle.GetComponent<Image>();
                scrollbar.direction = Scrollbar.Direction.BottomToTop;
                scrollbar.navigation = new Navigation { mode = Navigation.Mode.None };

                var scroll = _window.gameObject.AddComponent<ScrollRect>();
                scroll.horizontal = false;
                scroll.inertia = false;
                scroll.movementType = ScrollRect.MovementType.Clamped;
                scroll.scrollSensitivity = 30;
                scroll.viewport = _view;
                scroll.content = _content;
                scroll.verticalScrollbar = scrollbar;
                scroll.verticalScrollbarVisibility = ScrollRect.ScrollbarVisibility.AutoHide;
                _root.SetActive(false);
            }
            catch { Destroy(); throw; }
        }

        internal void Destroy() { if (_root != null) Object.Destroy(_root); }

        // Every frame. key = null: the player uses it for something else.
        internal void Show(bool shown, bool open, string key, Book book)
        {
            if (_root.activeSelf != shown) _root.SetActive(shown);
            if (!shown) return;
            string caption = (open ? "Close log" : "Log") + (key == null ? "" : $" [{key}]");
            if (caption != _key) _caption.text = _key = caption;
            if (_window.gameObject.activeSelf != open) { _window.gameObject.SetActive(open); _version = -1; }
            if (!open) return;
            if (book.Version != _version) Arrange(book);
            Draw();
        }

        internal bool IsShown => _root.activeSelf && _window.gameObject.activeSelf;
        internal bool IsOver(Vector2 screen) => IsShown && RectTransformUtility.RectangleContainsScreenPoint(_window, screen, _camera);
        internal bool Owns(GameObject thing) => thing.transform.IsChildOf(_root.transform);
        internal (Rect Window, Rect Button) OnScreen() => (Screened(_window), Screened(_button));

        private Rect Screened(RectTransform t)
        {
            var c = new Vector3[4];
            t.GetWorldCorners(c);
            Vector2 a = RectTransformUtility.WorldToScreenPoint(_camera, c[0]), b = RectTransformUtility.WorldToScreenPoint(_camera, c[2]);
            return Rect.MinMaxRect(a.x, a.y, b.x, b.y);
        }

        // Where every line stands. Whoever reads further up keeps his place; at the bottom the newest line stays in view.
        private void Arrange(Book book)
        {
            float view = _view.rect.height, width = _view.rect.width, y = _content.anchoredPosition.y;
            if (width <= 0) return; // not laid out yet, next frame
            bool bottom = _version < 0 || y >= _content.rect.height - view - 4;
            _version = book.Version;
            Cell first = null;
            var old = new Dictionary<Line, Cell>(_cells.Count);
            foreach (var c in _cells) { old[c.Line] = c; if (first == null && c.Top + c.Height > y) first = c; }

            var cells = new List<Cell>(book.Lines.Count);
            float top = 0, inside = y - (first?.Top ?? 0), found = -1;
            foreach (var line in book.Lines)
            {
                float height = old.TryGetValue(line, out var was) && was.Changed == line.Changed ? was.Height : Measure(line, width);
                if (first != null && line == first.Line) found = top;
                cells.Add(new Cell { Line = line, Changed = line.Changed, Top = top, Height = height });
                top += height;
            }
            _cells = cells;
            _content.SetSizeWithCurrentAnchors(RectTransform.Axis.Vertical, top);
            float end = Math.Max(0, top - view);
            _content.anchoredPosition = new Vector2(0, bottom ? end : Mathf.Clamp(found < 0 ? 0 : found + inside, 0, end));
            _drawnAt = float.NaN;
        }

        private float Measure(Line line, float width)
        {
            Style(_measure, line);
            return Mathf.Ceil(_measure.GetPreferredValues(line.Text, width, 0).y) + (line.Header ? 3 * GAP : GAP);
        }

        // Only the lines in view have an object.
        private void Draw()
        {
            float y = _content.anchoredPosition.y, view = _view.rect.height;
            if (y == _drawnAt) return;
            _drawnAt = y;
            int used = 0;
            foreach (var cell in _cells)
            {
                if (cell.Top + cell.Height <= y) continue;
                if (cell.Top >= y + view) break;
                if (used == _rows.Count) _rows.Add(Row("line"));
                var row = _rows[used++];
                Style(row, cell.Line);
                row.text = cell.Line.Text;
                row.raycastTarget = cell.Line.Place != null;
                var line = cell.Line;
                row.GetComponent<Click>().Do = () => _lookAt(line);
                var t = row.rectTransform;
                t.offsetMin = new Vector2(0, -cell.Top - cell.Height);
                t.offsetMax = new Vector2(0, -cell.Top);
                if (!row.gameObject.activeSelf) row.gameObject.SetActive(true);
            }
            for (int i = used; i < _rows.Count; i++) if (_rows[i].gameObject.activeSelf) _rows[i].gameObject.SetActive(false);
        }

        private static void Style(TextMeshProUGUI text, Line line)
        {
            text.color = line.Header ? Gold : Colours[line.Side];
            text.alignment = line.Header ? TextAlignmentOptions.BottomLeft : TextAlignmentOptions.TopLeft;
        }

        private TextMeshProUGUI Row(string name)
        {
            var row = Text(name, _content, FONT, Grey);
            row.enableWordWrapping = true;
            row.rectTransform.anchorMin = new Vector2(0, 1);
            row.rectTransform.anchorMax = Vector2.one;
            row.gameObject.AddComponent<Click>();
            return row;
        }

        private TextMeshProUGUI Text(string name, Transform parent, float size, Color32 colour)
        {
            var text = Empty(name, parent).gameObject.AddComponent<TextMeshProUGUI>();
            if (_font != null) text.font = _font;
            text.fontSize = size;
            text.color = colour;
            text.richText = false; // names are the player's
            text.enableWordWrapping = false;
            text.raycastTarget = false;
            text.alignment = TextAlignmentOptions.MidlineLeft;
            return text;
        }

        private static RectTransform Empty(string name, Transform parent)
        {
            var t = new GameObject(name, typeof(RectTransform)) { layer = parent.gameObject.layer }.GetComponent<RectTransform>();
            t.SetParent(parent, false);
            return t;
        }

        // From the bottom left corner.
        private static RectTransform Box(string name, Transform parent, Color32 colour, float x, float y, float width, float height)
        {
            var t = Empty(name, parent);
            t.anchorMin = t.anchorMax = t.pivot = Vector2.zero;
            t.anchoredPosition = new Vector2(x, y);
            t.sizeDelta = new Vector2(width, height);
            t.gameObject.AddComponent<Image>().color = colour;
            return t;
        }

        private static void Fill(RectTransform t, float left, float bottom, float right, float top)
        {
            t.anchorMin = Vector2.zero; t.anchorMax = Vector2.one;
            t.offsetMin = new Vector2(left, bottom); t.offsetMax = new Vector2(-right, -top);
        }

        private static void Strip(RectTransform t, float left, float right)
        {
            t.anchorMin = new Vector2(0, 1); t.anchorMax = Vector2.one;
            t.offsetMin = new Vector2(left, -TITLE); t.offsetMax = new Vector2(-right, 0);
        }
    }

    // Not a Button: that would keep the keyboard, and the space bar would press it again.
    internal sealed class Click : MonoBehaviour, IPointerClickHandler
    {
        public Action Do;

        public void OnPointerClick(PointerEventData data)
        {
            if (data.button != PointerEventData.InputButton.Left) return;
            try { Do?.Invoke(); }
            catch (Exception e) { Overhaul.ErrorOnce("combatlog.click", e); }
        }
    }
}
