using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Common.Screens;
using UnityEngine;

namespace XoDevTools
{
    // IMGUI console window. Commands are queued from OnGUI and executed in Update (main thread,
    // outside the IMGUI layout pass), the same context vanilla uGUI button callbacks run in.
    public class DevConsole : MonoBehaviour
    {
        public const KeyCode HOTKEY = KeyCode.F10;
        private const string FIELD = "xo_devtools_cmd";
        private const int MAX_LINES = 120;

        internal static DevConsole Instance;

        private bool _visible;
        private bool _focusField;
        private string _input = "";
        private Vector2 _scroll;
        private Rect _window = new Rect(20, 60, 760, 600);
        private readonly List<string> _lines = new List<string>();
        private readonly Queue<string> _pending = new Queue<string>();
        private readonly List<string> _history = new List<string>();
        private int _historyIndex = -1;
        private bool _scrollToEnd;
        private float _scale = 1f;

        // Multi-frame jobs (research all, day skip). Return false when done.
        private readonly List<Func<bool>> _jobs = new List<Func<bool>>();

        private void Awake()
        {
            Instance = this;
            Print("XO Dev Tools - type 'help'. " + HOTKEY + " toggles this window.");
        }

        private void Update()
        {
            if (Input.GetKeyDown(HOTKEY))
            {
                _visible = !_visible;
                _focusField = _visible;
            }

            while (_pending.Count > 0)
            {
                string cmd = _pending.Dequeue();
                try { Commands.Execute(cmd); }
                catch (Exception e)
                {
                    Print("ERROR: " + e.Message);
                    DevToolsLifecycle.Log.Error("[xo_devtools] command '" + cmd + "' failed: " + e);
                }
            }

            for (int i = _jobs.Count - 1; i >= 0; i--)
            {
                bool keep;
                try { keep = _jobs[i](); }
                catch (Exception e)
                {
                    keep = false;
                    Print("ERROR in background job: " + e.Message);
                    DevToolsLifecycle.Log.Error("[xo_devtools] job failed: " + e);
                }
                if (!keep) _jobs.RemoveAt(i);
            }

            if (!_visible) { DevState.BlockGameInput = false; return; }
            Vector2 m = Input.mousePosition;
            Vector2 gui = new Vector2(m.x / _scale, (Screen.height - m.y) / _scale);
            DevState.BlockGameInput = _window.Contains(gui) || GUIFocused;
        }

        private bool GUIFocused;

        internal void AddJob(Func<bool> job) { _jobs.Add(job); }
        internal void CancelJobs() { _jobs.Clear(); }

        internal static void Print(string line)
        {
            DevConsole c = Instance;
            if (c == null) return;
            foreach (string l in line.Split('\n'))
            {
                c._lines.Add(l);
            }
            while (c._lines.Count > MAX_LINES) c._lines.RemoveAt(0);
            c._scrollToEnd = true;
        }

        internal static void Clear() { if (Instance != null) Instance._lines.Clear(); }

        internal static void Enqueue(string cmd)
        {
            if (Instance == null || string.IsNullOrWhiteSpace(cmd)) return;
            Instance._pending.Enqueue(cmd.Trim());
        }

        private void OnGUI()
        {
            if (!_visible) return;
            _scale = Mathf.Max(1f, Screen.height / 1080f);
            GUI.matrix = Matrix4x4.TRS(Vector3.zero, Quaternion.identity, new Vector3(_scale, _scale, 1f));
            _window = GUI.Window(0x5844, _window, DrawWindow, "XO Dev Tools  (" + HOTKEY + " to close)");
        }

        private void Run(string cmd)
        {
            if (string.IsNullOrWhiteSpace(cmd)) return;
            Print("> " + cmd);
            _history.Remove(cmd);
            _history.Add(cmd);
            _historyIndex = -1;
            Enqueue(cmd);
        }

        private void Btn(string label, string cmd, float w = 120)
        {
            if (GUILayout.Button(label, GUILayout.Width(w))) Run(cmd);
        }

        private void DrawWindow(int id)
        {
            UnityEngine.Event e = UnityEngine.Event.current;
            bool focused = GUI.GetNameOfFocusedControl() == FIELD;
            if (e.type == EventType.KeyDown && focused)
            {
                if (e.keyCode == KeyCode.Return || e.keyCode == KeyCode.KeypadEnter)
                {
                    Run(_input);
                    _input = "";
                    e.Use();
                }
                else if (e.keyCode == KeyCode.UpArrow && _history.Count > 0)
                {
                    _historyIndex = _historyIndex < 0 ? _history.Count - 1 : Math.Max(0, _historyIndex - 1);
                    _input = _history[_historyIndex];
                    e.Use();
                }
                else if (e.keyCode == KeyCode.DownArrow && _historyIndex >= 0)
                {
                    _historyIndex++;
                    if (_historyIndex >= _history.Count) { _historyIndex = -1; _input = ""; }
                    else _input = _history[_historyIndex];
                    e.Use();
                }
            }

            Commands.Layer layer = Commands.CurrentLayer(out _);
            GUILayout.Label("Context: " + layer + (DevState.God ? "   [GOD MODE ON]" : ""));

            if (layer == Commands.Layer.Strategy)
            {
                GUILayout.BeginHorizontal();
                Btn("+100k cash", "cash 100000");
                Btn("Finish projects", "finish");
                Btn("Research avail.", "research avail");
                Btn("Research ALL", "research all");
                Btn("+1 day", "day 1");
                GUILayout.EndHorizontal();
                GUILayout.BeginHorizontal();
                Btn("Recruit 8", "recruit 8");
                Btn("Stats 90 (all)", "stats 90");
                Btn("Promote all", "promote all");
                Btn("Soldiers", "soldiers");
                Btn("Aircraft list", "aircraft list");
                GUILayout.EndHorizontal();
            }
            else if (layer == Commands.Layer.GroundCombat)
            {
                GUILayout.BeginHorizontal();
                Btn("Reveal map", "reveal");
                Btn("Refill TU", "tu");
                Btn("Heal all", "heal");
                Btn(DevState.God ? "God OFF" : "God ON", DevState.God ? "god off" : "god on");
                GUILayout.EndHorizontal();
                GUILayout.BeginHorizontal();
                Btn("Kill visible", "kill visible");
                Btn("Kill all aliens", "kill all");
                Btn("Win mission", "win");
                Btn("Spawn list", "spawn list ufos");
                GUILayout.EndHorizontal();
            }
            GUILayout.BeginHorizontal();
            Btn("Help", "help", 80);
            if (GUILayout.Button("Clear", GUILayout.Width(80))) _lines.Clear();
            Btn(Commands.VanillaCheatsOn ? "Vanilla cheats OFF" : "Vanilla cheats ON", Commands.VanillaCheatsOn ? "vanilla off" : "vanilla on", 160);
            GUILayout.EndHorizontal();

            _scroll = GUILayout.BeginScrollView(_scroll, GUILayout.ExpandHeight(true));
            GUILayout.Label(string.Join("\n", _lines));
            GUILayout.EndScrollView();
            if (_scrollToEnd && e.type == EventType.Repaint) { _scroll.y = float.MaxValue; _scrollToEnd = false; }

            GUILayout.BeginHorizontal();
            GUI.SetNextControlName(FIELD);
            _input = GUILayout.TextField(_input ?? "", GUILayout.ExpandWidth(true));
            if (GUILayout.Button("Run", GUILayout.Width(60))) { Run(_input); _input = ""; }
            GUILayout.EndHorizontal();

            if (_focusField && e.type == EventType.Repaint)
            {
                GUI.FocusControl(FIELD);
                _focusField = false;
            }
            GUIFocused = GUI.GetNameOfFocusedControl() == FIELD;

            GUI.DragWindow(new Rect(0, 0, 10000, 22));
        }
    }
}
