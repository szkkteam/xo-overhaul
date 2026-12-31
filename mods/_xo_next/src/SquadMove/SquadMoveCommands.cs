using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Artitas;
using Common.Boards;
using Common.FSM.Events;
using Common.Input;
using Common.Input.DataStructures;
using HarmonyLib;
using UnityEngine;
using Xenonauts;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.UI;
using XoOverhaul.SquadMove.Plan;
using XoOverhaul.Tactics.Plan;
using Spot = XoOverhaul.SquadMove.Plan.Spot;

namespace XoOverhaul.SquadMove
{
    // What the last plan and the last march did, for the test harness. Nothing in the game reads it.
    internal sealed class SquadNotes
    {
        private sealed class Trip { public int Id; public string Name; public Address From, End, At; public float Before, After, Price; public bool Whole, Cut; public int Aliens; }

        private readonly List<Trip> _trips = new List<Trip>();
        internal int Men, Tiles, Bad, Covered, There, Cut;
        internal Why Halt;
        internal bool Over;
        internal string Said = "";

        internal void Planned(SquadMoveSystem system, SquadGround ground, Dictionary<int, Tile> targets, List<Spot> spots)
        {
            Men = system.Chosen.Count();
            Tiles = targets.Values.Distinct().Count();
            Bad = targets.Values.Count(t => !ground.Of(t, e => system.Chosen.Contains(e)).Good) + targets.Count - Tiles;
            Covered = targets.Values.Count(t => spots.Any(s => s.At.Equals(t) && s.Cover >= 0.5f));
        }

        internal void Begun(SquadMoveSystem system) { _trips.Clear(); Cut = 0; Over = false; Halt = Why.None; Said = ""; }

        internal void Sent(Entity man, Path<Position> path, Address end)
        {
            int last = path.Nodes.FindLastIndex(p => p.Address == end);
            _trips.Add(new Trip { Id = man.ID, Name = man.Name()?.value, From = man.Address(), End = end, Before = man.TimeUnits().Value, Price = path.Nodes.Take(last + 1).Sum(p => p.Action.Cost), Whole = path[last].TimeUnitsLeft >= 0 });
        }

        internal void Interrupted() { Cut++; if (_trips.Count > 0) _trips[_trips.Count - 1].Cut = true; }

        internal void Arrived(Entity man, int aliens)
        {
            var trip = _trips.LastOrDefault();
            if (trip == null || trip.Id != man.ID || !man.IsAlive()) return;
            trip.Aliens = aliens;
            trip.After = man.TimeUnits().Value;
            trip.At = man.Address();
        }

        internal void Ended(Why why, Dictionary<int, Tile> targets)
        {
            Halt = why;
            There = _trips.Count(t => t.At.isValid && targets.TryGetValue(t.Id, out Tile to) && SquadGround.TileOf(t.At).Equals(to));
            Over = true;
            if (!SquadMoveCommands.Bound) return;
            foreach (var t in _trips) Overhaul.Log.Error($"[xo] test: squad {t.Name}: {t.From.ToTileString()} -> {t.At.ToTileString()} (ordered {t.End.ToTileString()}), paid {t.Before - t.After:0.#}, price {t.Price:0.#}{(t.Whole ? "" : ", as far as he could")}{(t.Cut ? ", cut at a sighting" : "")}, {t.Aliens} aliens known");
            Overhaul.Log.Error($"[xo] test: squad march over: {why}, {_trips.Count} sent, message \"{Said}\"");
        }

        internal int Sent() => _trips.Count;
        internal int Moved => _trips.Count(t => t.At.isValid && t.At != t.From);
        // Only who arrived where he was sent has paid the whole price.
        internal int Overcharged => _trips.Count(t => t.At == t.End && t.Whole && Math.Abs(t.Before - t.After - t.Price) > 0.01f);
        internal int Exact => _trips.Count(t => t.At == t.End && t.Whole && Math.Abs(t.Before - t.After - t.Price) <= 0.01f);
    }

    // Only with the harness. They call what the clicks call; the clicks themselves are for the hand.
    internal static class SquadMoveCommands
    {
        internal static bool Bound;

        private static object Tac(string name, World w, string s)
        {
            try { return (AccessTools.Method(AccessTools.TypeByName("XoAutoTest.Tac"), name, new[] { typeof(World), typeof(string) }) ?? throw new MissingMethodException("XoAutoTest.Tac." + name)).Invoke(null, new object[] { w, s }); }
            catch (TargetInvocationException e) { throw e.InnerException ?? e; }
        }

        // InputSystem.ProcessInput asks Unity for each key and calls this for one that went down. Everything after Unity's answer is the game's own way of a key.
        private static void Key(World w, KeyCode key)
        {
            var input = w.GetSystem<InputSystem>();
            if (!input.Enabled || (bool)AccessTools.Field(typeof(InputSystem), "_locked").GetValue(input)) throw new InvalidOperationException("the game takes no keys now");
            if ((bool)AccessTools.Method(typeof(InputSystem), "IsFocusedOnUIInputField").Invoke(null, null)) throw new InvalidOperationException("a text field has the keys");
            if (!Common.Constants.ALL_KEY_CODES.Contains(key)) throw new ArgumentException("the game does not listen to " + key);
            AccessTools.Method(typeof(InputSystem), "GenerateKeyCodeEvent").Invoke(input, new object[] { key, KeyState.Down, InputSystem.GetModifiers() });
        }

        // The same for a mouse button over a tile or a soldier: the game finds out itself what lies there, as with a real click. The hand has the real pointer elsewhere.
        private static void Mouse(World w, KeyCode button, Modifiers with, string what)
        {
            var camera = w.GetSystem<GroundCombatCameraSystem>().ActiveUnityCamera;
            Vector2 screen = Tac("FindUnit", w, what) is Entity man ? Over(w, camera, man) : (Vector2)camera.WorldToScreenPoint(((Address)Tac("Tile", w, what)).position);
            if (!new Rect(0, 0, UnityEngine.Screen.width, UnityEngine.Screen.height).Contains(screen)) throw new ArgumentException(what + " is not on the screen");
            foreach (var state in new[] { KeyState.Down, KeyState.Up }) w.HandleEvent(new MouseCodeStateReport(screen, state, button, with));
        }

        // As a player does: the pointer goes over him until the game itself says that it is he. Others may stand in front.
        private static Vector2 Over(World w, Camera camera, Entity man)
        {
            Vector3 feet = man.GameObject().value.transform.position;
            foreach (float up in new[] { 1.5f, 1.3f, 1.1f, 0.9f, 0.7f, 0.5f, 0.3f })
                foreach (float aside in new[] { 0f, 0.12f, -0.12f, 0.25f, -0.25f })
                {
                    Vector2 at = camera.WorldToScreenPoint(feet + Vector3.up * up + camera.transform.right * aside);
                    var look = new MouseHoverReport(at, KeyState.Released, KeyCode.None, Modifiers.None);
                    w.HandleEvent(look);
                    var pick = look.GetFirstReport<Xenonauts.GroundCombat.Picking.GCPickingReport>().GetOrDefault();
                    if (pick != null && pick.Success && pick.PickedEntity == man) return at;
                }
            throw new ArgumentException($"nowhere on the screen does the game pick {man.Name()?.value}");
        }

        internal static void Bind()
        {
            if (!(AppDomain.CurrentDomain.GetData("xo.autotest") is Dictionary<string, Delegate> all)) return;
            Bound = true;
            SquadMoveSystem Of(World w) => w.GetSystem<SquadMoveSystem>() ?? throw new InvalidOperationException("the module squadmove is off");
            void C(string name, Action<World, string[]> run) => all[name] = run;
            void Q(string name, Func<World, string[], bool> ask) => all[name] = ask;

            C("xo_sq_add", (w, a) => { foreach (string u in a) Of(w).Toggle((Entity)Tac("Unit", w, u)); });          // UNIT ..: Shift + click on each
            C("xo_sq_near", (w, a) => Of(w).Near());                                                                     // the key
            C("xo_sq_click", (w, a) => Of(w).Click((Address)Tac("Tile", w, a[0])));                                      // TILE: the first shows, the second goes
            C("xo_sq_end", (w, a) => Of(w).End(Why.Player));                                                             // Esc
            C("xo_sq_stop", (w, a) => Of(w).StopMarch());                                                                // Esc under way
            C("xo_sq_fast", (w, a) => Of(w).Hurry());                                                                    // Space under way
            C("xo_sq_menu", (w, a) => w.HandleTrigger(GroundCombatUITrigger.Pause));                                      // the menu button (GCTurnControlFragment)
            C("xo_sq_key", (w, a) => Key(w, (KeyCode)Enum.Parse(typeof(KeyCode), a[0])));                                 // KEYCODE: what the game does when Unity says the key went down
            C("xo_sq_mouse", (w, a) => Mouse(w, a[0] == "right" ? KeyCode.Mouse1 : KeyCode.Mouse0, a[1] == "shift" ? Modifiers.Shift : Modifiers.None, a[2])); // left|right none|shift UNIT|TILE
            C("xo_sq_sight", (w, a) => { foreach (Entity m in Of(w).Player.Controlling().ToList()) m.AddVisionRange(float.Parse(a[0])); });         // n: how far all our men see, so that a short lane is long enough
            Q("xo_sq_screen?", (w, a) => w.GetSystem<GroundCombatUIStateSystem>().TryState(out GroundCombatUIState state) && state.ToString() == a[0]); // PlayerControl PauseMenu Inventory ..
            Q("xo_sq_over?", (w, a) => Of(w).Notes.Over && !Of(w).Marching);
            Q("xo_sq_halt?", (w, a) => Of(w).Notes.Halt.ToString().Equals(a[0], StringComparison.OrdinalIgnoreCase));   // none newalien shotat hurt panic player turnover selection
            Q("xo_sq_said?", (w, a) => System.Text.RegularExpressions.Regex.IsMatch(Of(w).Notes.Said, string.Join(" ", a), System.Text.RegularExpressions.RegexOptions.IgnoreCase));
            C("xo_sq_nosigns", (w, a) => SquadSigns.Fail = a[0] == "on");                                                 // on|off: the signs cannot be made
            Q("xo_sq_signs?", (w, a) => TestHooks.Compare(SquadSigns.InScene(a[0]), a, 1));                               // ground|number|canvas|bar op n: what is in the scene; also after the mission
            Q("xo_sq_numbers?", (w, a) => Of(w).Marks.SameNumbers());                                                     // every sign has the number of the portrait
            Q("xo_sq_on?", (w, a) => !Of(w).Broken);
            Q("xo_sq?", (w, a) =>
            {
                var s = Of(w);
                var n = s.Notes;
                int x = a[0] == "chosen" ? s.Chosen.Count() : a[0] == "rings" ? s.Marks.Rings : a[0] == "bars" ? s.Marks.Bars : a[0] == "frames" ? s.Marks.Frames
                    : a[0] == "reached" ? s.Marks.Reached : a[0] == "there" ? n.There : a[0] == "cut" ? n.Cut : a[0] == "tiles" ? n.Tiles : a[0] == "bad" ? n.Bad : a[0] == "covered" ? n.Covered : a[0] == "sent" ? n.Sent() : a[0] == "moved" ? n.Moved
                    : a[0] == "overcharged" ? n.Overcharged : a[0] == "exact" ? n.Exact
                    : throw new ArgumentException("chosen, rings, bars, frames, reached, there, cut, tiles, bad, covered, sent, moved, overcharged or exact");
                return TestHooks.Compare(x, a, 1);
            });
        }
    }
}
