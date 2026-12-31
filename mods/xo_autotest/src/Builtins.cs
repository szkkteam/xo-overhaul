using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Core.Utils;
using Common.Components;
using Common.Content;
using Xenonauts.Common.GlobalVariables;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Utils;
using Xenonauts.Strategy.Components;
using static XoAutoTest.Commands;

namespace XoAutoTest
{
    internal static class Builtins
    {
        internal static void Register()
        {
            Crews.Register(); Shots.Register(); Projects.Register(); Screens.Register(); Honours.Register(); Scenes.Register(); Hits.Register();
            // any screen
            Commands.Register("help", "[regex] list commands and checks", (w, a) => Help(Arg(a, 0, ".")));
            Commands.Register("where", "screen, UI state, date", (w, a) => L.Info("GAME", UiPilot.Dump()));
            Commands.Register("view", "cameras, lights, scenes, canvases", (w, a) => ShotCheck.DumpView());
            Commands.Register("mods", "active content packs and loaded mod DLLs", (w, a) =>
            {
                foreach (var p in Packs()) L.Info("MODS", "active pack " + p);
                L.Info("MODS", "DLLs " + string.Join(", ", AppDomain.CurrentDomain.GetAssemblies().Select(x => x.GetName().Name).Where(n => n.StartsWith("Xo", StringComparison.Ordinal))));
            });
            RegisterCheck("mod?", "<folder regex> this mod is active", (w, a) => Packs().Any(p => Rx(Arg(a, 0)).IsMatch(p)));
            RegisterCheck("strategy?", "in strategy", (w, a) => Game.IsStrategy(w));
            RegisterCheck("tactical?", "in a ground mission", (w, a) => Game.IsTactical(w));
            RegisterCheck("nofail?", "no FAIL line and no exception in this script so far", (w, a) => L.Fails == 0 && Watch.Count == 0);
            RegisterCheck("exceptions?", "<op> <n> exception lines in this script so far", (w, a) => Compare(Watch.Count, a, 0));
            RegisterCheck("missions?", "<op> <n> missions finished in this script", (w, a) => Compare(Results.Missions, a, 0));
            RegisterCheck("won?", "<op> <n> missions won in this script", (w, a) => Compare(Results.Won, a, 0));

            // strategy
            Commands.Register("cash", "<n> add cash", (w, a) => { NeedStrategy(w); Game.Player(w).DeltaCash(Num(a, 0)); L.Info("STRATEGY", "cash " + Game.Player(w).Cash().Value); });
            RegisterCheck("cash?", "<op> <n>", (w, a) => { NeedStrategy(w); return Compare(Game.Player(w).Cash().Value, a, 0); });
            Commands.Register("items", "<regex> list item templates", (w, a) => { NeedStrategy(w); var re = Rx(Arg(a, 0, ".")); List("ITEM", StrategyTools.ItemRefs().Select(r => StrategyTools.RelPath(r)).Where(p => p != null && re.IsMatch(p))); });
            Commands.Register("give", "<item stem or regex> [n] add items to the first base's stores", (w, a) =>
            {
                NeedStrategy(w); var hit = StrategyTools.FindItem(Arg(a, 0));
                StrategyTools.Give(w, Base(w), hit, (int)Num(a, 1, 1)); L.Info("STRATEGY", "gave " + Num(a, 1, 1) + " x " + StrategyTools.Stem(hit));
            });
            Commands.Register("clock", "stop|go no geoscape time passes, also after load; days, mission and the next script start it again", (w, a) => { string s = Arg(a, 0); if (s != "stop" && s != "go") throw new UsageException("clock stop|go"); Clock.Set(s == "stop", "clock"); });
            Commands.Register("build", "finish all buildings under construction (next clock tick)", (w, a) => { NeedStrategy(w); L.Info("STRATEGY", StrategyTools.CompleteBuildings(w) + " building(s) finished"); });
            Commands.Register("research", "finish running research and engineering (next clock tick)", (w, a) => { NeedStrategy(w); StrategyTools.CompleteProjects(w); L.Info("STRATEGY", "projects completed"); });
            Commands.Register("hire", "soldier|scientist|engineer [n] free and instant", (w, a) =>
            {
                NeedStrategy(w); string k = Arg(a, 0).TrimEnd('s').ToLowerInvariant();
                var t = k == "soldier" ? DivisionTypeComponent.Type.Soldier : k == "scientist" ? DivisionTypeComponent.Type.Scientist : k == "engineer" ? DivisionTypeComponent.Type.Engineer : throw new UsageException("soldier|scientist|engineer");
                StrategyTools.Hire(w, Base(w), t, (int)Num(a, 1, 1)); L.Info("STRATEGY", "hired " + Num(a, 1, 1) + " " + t);
            });
            Commands.Register("var", "[name] [value] list, read or write global variables", (w, a) =>
            {
                NeedStrategy(w);
                if (a.Length == 0) { List("VAR", w.GetSystem<GlobalVariableSystem>().All().Select(e => StrategyTools.VarName(e) + "  " + StrategyTools.VarValue(e))); return; }
                Entity v = StrategyTools.FindVar(w, a[0]) ?? throw new UsageException("no global variable " + a[0]);
                if (a.Length > 1)
                {
                    if (v.HasFloat()) v.DeltaFloat(Num(a, 1) - v.Float().value);
                    else if (v.HasBool()) v.AddBool(a[1] == "1" || a[1].Equals("true", StringComparison.OrdinalIgnoreCase));
                    else throw new UsageException("only Float and Bool can be written");
                }
                L.Info("STRATEGY", a[0] + " = " + StrategyTools.VarValue(v));
            });
            Commands.Register("missiondefs", "[regex] list mission definitions", (w, a) => { NeedStrategy(w); var re = Rx(Arg(a, 0, ".")); List("MISSION", Missions.Definitions().Select(Missions.DefName).Where(n => re.IsMatch(n))); });
            Commands.Register("sites", "ground missions on the map", (w, a) => { NeedStrategy(w); List("MISSION", Missions.OnMap(w).Select(m => m.Mission().value.DefinitionType.Name + " " + m.Mission().GetRawDefinition())); });

            // ground combat: looking
            Commands.Register("units", "[side] list units with all values", (w, a) => { NeedTactical(w); foreach (var e in a.Length > 0 ? Tac.UnitsOf(Tac.Side(w, a[0])) : w.FindGroup<Xenonauts.GroundCombat.Components.Groups.CombatantsGroup>().ToList()) Tac.Info(w, e); });
            Commands.Register("info", "UNIT all values of one unit", (w, a) => Tac.Info(w, Tac.Unit(w, Arg(a, 0))));
            Commands.Register("board", "TILE [radius] draw the tiles around it into the log", (w, a) => Tac.DumpBoard(w, Tac.Tile(w, Arg(a, 0)), (int)Num(a, 1, 5)));
            Commands.Register("loadouts", "<regex> list spawnable loadouts", (w, a) => { NeedTactical(w); var re = Rx(Arg(a, 0, ".")); List("LOADOUT", Tac.Loadouts().Select(r => StrategyTools.Stem(r) ?? "?").Where(s => re.IsMatch(s))); });
            Commands.Register("bodies", "<regex> list body files", (w, a) => { NeedTactical(w); var re = Rx(Arg(a, 0, ".")); List("BODY", Tac.Actors().Select(r => StrategyTools.RelPath(r) ?? "?").Where(s => re.IsMatch(s))); });
            Commands.Register("focus", "[UNIT|TILE] camera there (default: the selected soldier)", (w, a) => Tac.Focus(w, Tac.Tile(w, Arg(a, 0, "selected"))));
            Commands.Register("zoom", "0 (closest) .. 4 (widest), 2 = the game's normal zoom; the player's own steps (then wait 1)", (w, a) => { NeedTactical(w); Tac.Zoom(w, (int)Num(a, 0)); });
            Commands.Register("select", "UNIT of ours, as a click on him does", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)), p = Game.Player(w);
                if (!Tac.Alive(u) || !Tac.UnitsOf(p).Contains(u)) throw new UsageException(Tac.Describe(u) + " is not ours to select");
                p.LinkToSelectedCombatant(u); L.Info("TACTICAL", Tac.Describe(u) + " selected");
            });
            RegisterCheck("selected?", "UNIT is the selected soldier", (w, a) => { Entity p = Game.Player(w); return p.HasSelectedCombatant() && p.SelectedCombatant().Value == Tac.Unit(w, Arg(a, 0)); });
            Commands.Register("name", "<name> UNIT give a unit a name for this script", (w, a) => { var u = Tac.Unit(w, Arg(a, 1)); Tac.Name(Arg(a, 0), u); L.Info("TACTICAL", a[0] + " = " + Tac.Describe(u)); });
            Commands.Register("mark", "<name> TILE remember a tile, use it as mark:<name>", (w, a) => Tac.Mark(Arg(a, 0), Tac.Tile(w, Arg(a, 1))));

            // ground combat: changing
            Commands.Register("spawn", "<body path | loadout regex> <side> TILE [as <name>] [loadout=<regex>]", (w, a) =>
            {
                NeedTactical(w); int i = Array.IndexOf(a, "as"); string kit = a.FirstOrDefault(x => x.StartsWith("loadout="))?.Substring(8);
                if (i > 0) Tac.Name(Arg(a, i + 1), null);   // if this fails, the name must not mean the one before
                var l = Tac.Spawn(w, Arg(a, 0), Tac.Side(w, Arg(a, 1)), Tac.Tile(w, Arg(a, 2)), kit);
                if (i > 0) Tac.Name(Arg(a, i + 1), l[l.Count - 1]);
            });
            Commands.Register("lane", "NAME UNIT <n> marks NAME.from and NAME.to, n tiles apart with a free line between them, and NAME.side, NAME.side2 for those who wait", (w, a) => { NeedTactical(w); Tac.Lane(w, Arg(a, 0), Tac.Unit(w, Arg(a, 1)), (int)Num(a, 2)); });
            Commands.Register("put", "UNIT TILE relocate at once, without a move; refused where another living unit stands", (w, a) => { var u = Tac.Unit(w, Arg(a, 0)); var t = Tac.Tile(w, Arg(a, 1)); Tac.NobodyThere(w, u, t); Tac.Put(u, t); L.Info("TACTICAL", Tac.Describe(u) + " put at " + Tac.Str(t)); });
            Commands.Register("face", "UNIT UNIT|TILE turn him there at once, no TU, no reaction fire; sight and fog follow", (w, a) => Tac.Face(Tac.Unit(w, Arg(a, 0)), Tac.Tile(w, Arg(a, 1))));
            Commands.Register("hp", "UNIT|soldier:* <n> set hit points of the living; more than his maximum raises that too (for this mission)", (w, a) => { foreach (var u in Tac.Units(w, Arg(a, 0))) if (!Tac.Alive(u)) throw new UsageException(Tac.Describe(u) + " is dead"); else
                {
                    float n = Num(a, 1);   // more than he can have: his maximum grows with it, the game would cut it off
                    if (n > u.HitPoints().Maximum) { if (u.HasUnmodifiedHitPoints()) u.AddUnmodifiedHitPoints(0, n, n); u.AddHitPoints(0, n, n); } else u.DeltaHitPoints(n - u.HitPoints().Value);
                } });
            Commands.Register("tu", "UNIT|side:* <n|max> set time units", (w, a) => { foreach (var u in Tac.Units(w, Arg(a, 0)).Where(x => x.HasTimeUnits())) if (Arg(a, 1) == "max") u.TimeUnitsToMaximum(); else u.DeltaTimeUnits(Num(a, 1) - u.TimeUnits().Value); });
            Commands.Register("kill", "UNIT|side:* the script goes on when the bodies have left the board", (w, a) => { Tac.Killed.Clear(); foreach (var u in Tac.Units(w, Arg(a, 0))) { u.HitPointsToMinimum(); Tac.Killed.Add(u); L.Info("TACTICAL", "killed " + Tac.Describe(u)); } if (!Hold.On && !Tac.UnitsOf(Tac.Side(w, "alien")).Any(Tac.Alive)) L.Warn("TACTICAL", "that was the last enemy: the mission ends in some seconds (cmd nowin on before it keeps it open)"); });
            Commands.Register("nowin", "on|off no victory and no defeat while a script shows single units; win, endmission, mission and the next script switch it off", (w, a) => { NeedTactical(w); string s = Arg(a, 0); if (s != "on" && s != "off") throw new UsageException("nowin on|off"); Hold.Set(s == "on", "nowin"); });
            Commands.Register("heal", "all living soldiers to full HP and TU", (w, a) => { NeedTactical(w); foreach (var e in Tac.Soldiers(w).Where(Tac.Alive)) { e.HitPointsToMaximum(); if (e.HasTimeUnits()) e.TimeUnitsToMaximum(); } });
            Commands.Register("reveal", "reveal the map", (w, a) => { NeedTactical(w); Tac.RevealAll(w); });

            // ground combat: checks
            RegisterCheck("seen?", "UNIT is seen by one of ours right now, by the game's own rule", (w, a) => { var by = Tac.Watcher(Tac.Unit(w, Arg(a, 0))); if (by != null) L.Info("CHECK", "seen by " + Tac.Describe(by)); return by != null; });
            RegisterCheck("visible?", "UNIT is on screen, seen by our side, his body is drawn and the picture there is not black or flat (cmd face, focus and wait 1 first)", (w, a) => ShotCheck.UnitVisible(Tac.Unit(w, Arg(a, 0, "selected"))));
            RegisterCheck("turn?", "<op> <n> player turn number", (w, a) => { NeedTactical(w); return Compare(Game.PlayerTurn, a, 0); });
            RegisterCheck("count?", "<side> <op> <n> living units", (w, a) => { NeedTactical(w); return Compare(Tac.UnitsOf(Tac.Side(w, Arg(a, 0))).Count(Tac.Alive), a, 1); });
            RegisterCheck("exists?", "UNIT", (w, a) => Tac.FindUnit(w, Arg(a, 0)) != null);
            RegisterCheck("alive?", "UNIT", (w, a) => Tac.Alive(Tac.Unit(w, Arg(a, 0))));
            RegisterCheck("conscious?", "UNIT", (w, a) => Tac.Unit(w, Arg(a, 0)).IsCombatantConscious());
            RegisterCheck("onboard?", "UNIT is registered on the board", (w, a) => Tac.Unit(w, Arg(a, 0)).IsMemberOfOnBoard());
            RegisterCheck("side?", "UNIT <side>", (w, a) => { var u = Tac.Unit(w, Arg(a, 0)); return u.HasController() && u.Controller().Value == Tac.Side(w, Arg(a, 1)); });
            RegisterCheck("at?", "UNIT TILE its middle stands there", (w, a) => Tac.SameTile(Tac.Where(Tac.Unit(w, Arg(a, 0))), Tac.Tile(w, Arg(a, 1))));
            RegisterCheck("hp?", "UNIT <op> <n>", (w, a) => Compare(Tac.Unit(w, Arg(a, 0)).HitPoints().Value, a, 1));
            RegisterCheck("tu?", "UNIT <op> <n>", (w, a) => Compare(Tac.Unit(w, Arg(a, 0)).TimeUnits().Value, a, 1));
            RegisterCheck("stun?", "UNIT <op> <n>", (w, a) => { var u = Tac.Unit(w, Arg(a, 0)); return Compare(u.HasStun() ? u.Stun().Value : 0, a, 1); });
            RegisterCheck("armour?", "UNIT <op> <n> armour points left, the number on the HUD", (w, a) => Compare(Tac.Armour(Tac.Unit(w, Arg(a, 0))), a, 1));
            RegisterCheck("armourover?", "UNIT OTHER <op> <n> armour points of the first above those of the second (two soldiers in the same suit)", (w, a) => { float x = Tac.Armour(Tac.Unit(w, Arg(a, 0))), y = Tac.Armour(Tac.Unit(w, Arg(a, 1))); L.Info("CHECK", "armour " + x + " and " + y); return Compare(x - y, a, 2); });
            RegisterCheck("resist?", "UNIT <damage type> <op> <n> resistance in percent, body + worn armour", (w, a) => Compare(Tac.Resist(Tac.Unit(w, Arg(a, 0)), Arg(a, 1)), a, 2));
            RegisterCheck("hand?", "UNIT <regex> name or template path of the item in hand", (w, a) => { string s = Tac.InHand(Tac.Unit(w, Arg(a, 0))); bool ok = Rx(Arg(a, 1)).IsMatch(s); if (!ok) L.Info("CHECK", "in hand: " + (s == "" ? "nothing" : s)); return ok; });
            RegisterCheck("footprint?", "UNIT <op> <n> whole tiles the board has it on", (w, a) => Compare(Tac.Footprint(w, Tac.Unit(w, Arg(a, 0))).Count, a, 1));
            RegisterCheck("covers?", "UNIT TILE the board has the unit on that tile", (w, a) => Tac.UnitsIn(w, Tac.Tile(w, Arg(a, 1))).Contains(Tac.Unit(w, Arg(a, 0))));
            Commands.Register("thingspot", "NAME <regex over template paths> TILE [r] marks the free tile of this floor with the most of these things around it, e.g. cabbage", (w, a) => Tac.ThingSpot(w, Arg(a, 0), Arg(a, 1), Tac.Tile(w, Arg(a, 2)), (int)Num(a, 3, 3)));
            Commands.Register("wallspot", "NAME TILE [r] marks the free tile near by with the most walls and props around it", (w, a) => Tac.WallSpot(w, Arg(a, 0), Tac.Tile(w, Arg(a, 1)), (int)Num(a, 2, 2)));
            Commands.Register("notewalls", "TILE [r] remember the hit points of walls, props and floors there, for wallslost?", (w, a) => Tac.NoteWalls(w, Tac.Tile(w, Arg(a, 0)), (int)Num(a, 1, 3)));
            RegisterCheck("wallslost?", "<op> <n> of the noted ones are destroyed or damaged", (w, a) => Compare(Tac.WallsLost(w), a, 0));
            RegisterCheck("blocked?", "TILE nobody can walk there (impassable, occupied or no floor)", (w, a) => Tac.Blocked(w, Tac.Tile(w, Arg(a, 0))));
            RegisterCheck("pathcost?", "UNIT TILE <op> <n>", (w, a) => Compare(Tac.PathCost(w, Tac.Unit(w, Arg(a, 0)), Tac.Tile(w, Arg(a, 1))) ?? throw new UsageException("no path"), a, 2));
            RegisterCheck("arrived?", "the last move step ended on its target tile", (w, a) => Tac.SameTile(Tac.Moved().End, Tac.Moved().To));
            RegisterCheck("movecost?", "<op> <n> TU spent by the last move step", (w, a) => Compare(Tac.Moved().Cost, a, 0));
            RegisterCheck("moved?", "<op> <n> tiles between start and end of the last move step", (w, a) => Compare(Tac.Moved().From.EuclidTileDistanceTo(Tac.Moved().End), a, 0));
        }

        private static Entity Base(World w) => Game.FirstBase(w) ?? throw new UsageException("no base");
        private static IEnumerable<string> Packs() => AssetReference.ContentManager.GetConfig().GetAllActiveContentPacks().Select(p => p.path);
        private static void List(string area, IEnumerable<string> items)
        {
            var l = items.ToList(); foreach (var s in l.Take(80)) L.Info(area, s);
            L.Info(area, l.Count + " in total");
        }
    }
}
