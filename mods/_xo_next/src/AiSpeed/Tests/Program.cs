using System; using System.Collections.Generic; using System.Diagnostics; using System.IO; using System.Linq; using System.Reflection; using System.Runtime.CompilerServices; using System.Runtime.InteropServices; using System.Runtime.Serialization;
using Artitas; using Assets.Common.Util.Datastructures; using Common.AI.Pathfinding; using Common.Boards; using FullSerializer; using HarmonyLib; using Sirenix.Serialization; using UnityEngine;
using Xenonauts.GroundCombat.AI; using Xenonauts.GroundCombat.AI.Layers; using Xenonauts.GroundCombat.Boards.Natures; using Xenonauts.GroundCombat.Systems; using Xenonauts.Common.Components.Item;

// Started by run.py. The layer, the board and the way of counting are the game's own; only the engine is missing.
static class Program {
  const BindingFlags B = BindingFlags.Static | BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;

  static int Main(string[] a) {
    int code = 1;
    try { code = a[0] == "dump" ? Dump(a.Skip(1)) : Test(a[1], a[2], a[3], a.Skip(4)); } catch (Exception e) { Console.WriteLine("RESULT broken: " + e); }
    Console.Out.Flush();
    TerminateProcess(GetCurrentProcess(), (uint)code); // a normal end runs finalizers into the engine that is not there
    return code;
  }
  [DllImport("kernel32")] static extern IntPtr GetCurrentProcess();
  [DllImport("kernel32")] static extern bool TerminateProcess(IntPtr process, uint code);
  delegate IntPtr Call();
  static readonly GCHandle here = GCHandle.Alloc(Directory.GetCurrentDirectory().Replace('\\', '/'), GCHandleType.Pinned);
  static readonly Call nothing = () => IntPtr.Zero, folder = () => here.AddrOfPinnedObject() - RuntimeHelpers.OffsetToStringData;
  [DllImport("__Internal")] static extern void mono_add_internal_call(string name, IntPtr function);

  static int Dump(IEnumerable<string> files) {
    typeof(UnityEngine.Debug).GetField("s_Logger", B).SetValue(null, new UnityEngine.Logger(new Silent()));
    Assembly.Load("Assembly-CSharp"); // brings the way fsData is written
    foreach (var f in files) using (var w = new StreamWriter(Path.ChangeExtension(f, ".json"))) fsJsonPrinter.CompressedJson(SerializationUtility.DeserializeValue<fsData>(File.ReadAllBytes(f), DataFormat.Binary), w);
    return 0;
  }
  class Silent : ILogHandler { public void LogFormat(LogType t, UnityEngine.Object c, string f, params object[] a) { } public void LogException(Exception e, UnityEngine.Object c) { Console.WriteLine(e); } }

  class Thing { public int Sight, Layer, Pathing; public int[] Slots; public bool Gone; }

  // The game's own search as UnitDistanceLayer.UpdateUnitDistanceValues sets it up; only the unit is replaced by its tile.
  class OneUnit : UnitDistanceLayer {
    public void Own(BoardLocation from) {
      int num = Board.BoardParam.tilesPerFloor * Board.BoardParam.floors;
      foreach (var m in Data) m.Reset(num);
      var c = new SearchContext<Board, BoardLocation, BoardLocation, Entity, List<BoardLocation>>();
      c.domain = Board; c.goal = (x, y) => false;
      c.expansion = (x, target) => from idx in ExpandOnMatrix(x, target, true) select new BoardLocation(target.floor, idx, target.value + 1f);
      c.blocked = BlockAndApply;
      c.search = GraphSearchStrategy.BreadthFirst<Board, BoardLocation, BoardLocation, Entity, List<BoardLocation>>(num);
      c.source = from; c.target = from; c.Reset(); c.Execute();
      foreach (var m in Data) for (int i = 0; i < m.Size; i++) if (m[i] == num) m[i] = -1f;
    }
  }

  // The game's own `goal` of the way through hazards, with our lookup in it, against a list kept by hand. Check compares every answer with FindIndex too.
  static bool Hazard(Assembly ours, bool clockOnly) {
    var goal = (MethodInfo)ours.GetType("XoOverhaul.AiSpeed.HazardWays", true).GetMethod("Goal", B).Invoke(null, null);
    var kind = typeof(HazardPathLayer).GetNestedType("HazardPosition", B); var make = kind.GetConstructors(B)[0];
    var reached = goal.DeclaringType.GetFields(B).Single(f => f.FieldType.IsGenericType && f.FieldType.GetGenericTypeDefinition() == typeof(List<>));
    var param = new BoardParam(3, 81, 81, 0.5f, 1.5f); var dice = new System.Random(5); var check = ours.GetType("XoOverhaul.AiSpeed.Part", true).GetField("Check", B);
    var clock = new Stopwatch();
    for (int run = clockOnly ? 4 : 0; run < 6; run++) {
      check.SetValue(null, run < 4); // the last two only for the clock
      if (run == 4) clock.Start();
      var closure = Activator.CreateInstance(goal.DeclaringType, true); var list = (System.Collections.IList)Activator.CreateInstance(reached.FieldType); reached.SetValue(closure, list);
      var byHand = new List<(Address At, float Hazard, float Depth)>();
      for (int i = 0; i < 6000; i++) {
        var at = new Address(dice.Next(3), 2 * dice.Next(40) + 1, 2 * dice.Next(40) + 1, param); float hazard = dice.Next(4), depth = dice.Next(9);
        goal.Invoke(closure, new[] { null, make.Invoke(new object[] { null, new Position(at, Direction.North, 50f, 0, 0f), hazard, depth }) });
        if (run >= 4) continue;
        int k = byHand.FindIndex(p => p.At == at);
        if (k < 0) byHand.Add((at, hazard, depth));
        else if (hazard > byHand[k].Hazard && depth <= byHand[k].Depth || depth < byHand[k].Depth) byHand[k] = (at, hazard, depth);
      }
      if (run >= 4) continue;
      var h = kind.GetProperty("Hazard"); var d = kind.GetProperty("MoveDepth");
      if (list.Count != byHand.Count || byHand.Where((p, i) => ((Position)list[i]).Address != p.At || (float)h.GetValue(list[i]) != p.Hazard || (float)d.GetValue(list[i]) != p.Depth).Any()) { Console.WriteLine("hazard: another list than by hand"); return false; }
    }
    Console.WriteLine($"ways through hazards: {(clockOnly ? "the game alone" : "the same list as by hand with our lookup")}, 6000 places in {clock.Elapsed.TotalMilliseconds / 2:0} ms with all around it");
    check.SetValue(null, true);
    return true;
  }

  // Two faults of 1.17.9, on a small board with the game's own world, units and layers: a unit on open ground, once with stun gas under it, once with a teleporter near it.
  static bool Faults(Assembly ours) {
    var param = new BoardParam(2, 201, 201, 0.5f, 1.5f); var board = new Board(param);
    var world = (World)typeof(World).GetConstructors(B)[0].Invoke(new object[] { new WorldConfiguration() });
    void Put(object to, string property, object value) { for (var t = to.GetType(); t != null; t = t.BaseType) { var p = t.GetProperty(property, B | BindingFlags.DeclaredOnly); if (p?.GetSetMethod(true) != null) { p.SetValue(to, value); return; } } throw new MissingMemberException(property); }
    T Bare<T>() => (T)FormatterServices.GetUninitializedObject(typeof(T).IsAbstract ? typeof(T).Assembly.GetTypes().First(t => !t.IsAbstract && typeof(T).IsAssignableFrom(t)) : typeof(T));
    var ai = Bare<Common.AI.General.AISystem>(); var boards = Bare<Common.Boards.System.BoardSystem>(); Put(boards, "Board", board);
    world.SystemsLookup[typeof(Common.AI.General.AISystem)] = ai; world.SystemsLookup[typeof(Common.Boards.System.BoardSystem)] = boards;
    T Layer<T>() where T : TileKnowledgeLayer {
      var l = Bare<T>(); typeof(TileKnowledgeLayer).GetProperty("Board").SetValue(l, board); Put(l, "System", ai);
      Put(l, "Data", Enumerable.Range(0, 2).Select(_ => new MatrixMap(param.widthInTiles, param.depthInTiles)).ToList()); return l; }
    var hazard = Layer<HazardLayer>(); var ways = Layer<HazardPathLayer>(); var costs = Layer<TUCostLayer>();
    Put(ai, "LayersLookup", new Dictionary<Type, Common.AI.General.KnowledgeLayer> { [typeof(HazardLayer)] = hazard, [typeof(HazardPathLayer)] = ways, [typeof(TUCostLayer)] = costs });
    Address Tile(int x, int y, int f = 0) => new Address(f, 2 * x + 1, 2 * y + 1, param);
    var player = world.CreateEntity(); player.AddName("alien");
    var unit = world.CreateEntity(); var here = Tile(50, 50); unit.AddAddress(here); unit.AddTimeUnits(0, 60, 60); unit.LinkToController(player);
    bool ok = true; void Check(string what, bool yes) { if (!yes) { Console.WriteLine("FAIL " + what); ok = false; } }

    // 1. Quiet watcher in stun gas: the layer is empty, because the last one who decided stood elsewhere, and the gas has done no damage.
    Type T(string n) => ours.GetType("XoOverhaul.Tactics." + n, true);
    object New(string n, params (string, object)[] set) { var o = Activator.CreateInstance(T(n), true); foreach (var (k, v) in set) T(n).GetField(k, B).SetValue(o, v); return o; }
    object Kind(string e, string v) => Enum.Parse(T(e), v);
    var order = New("Plan.Order", ("Unit", New("Plan.Unit", ("Id", unit.ID))), ("Role", Kind("Plan.Role", "Watcher")));
    var plan = New("Plan.Decision", ("Plan", Kind("Plan.PlanKind", "HoldQuiet")), ("Rounds", 3));
    var orders = (System.Collections.IDictionary)T("Steer").GetField("Orders", B).GetValue(null);
    orders[unit.ID] = Activator.CreateInstance(orders.GetType().GetGenericArguments()[1], plan, order);
    bool Thinks() => (bool)T("Steer").GetMethod("Needed", B).Invoke(null, new object[] { unit, "retreat" }) && !(bool)T("Steer").GetField("_broken", B).GetValue(null);
    Check("a quiet watcher does not decide again", !Thinks());
    board.SetNature(here, GameLogic.EnvironmentEffect);
    Check("in gas he does, whatever the layer shows", Thinks());
    board.SetNature(here, (GameLogic)0);
    Check("and not any more when it is gone", !Thinks());
    // A flanker whom the pick leaves where he is has no reason to hold his fire any more; one who goes has.
    var tile = T("Plan.Tile"); var left = Activator.CreateInstance(typeof(Dictionary<,>).MakeGenericType(tile, typeof(int)));
    T("Plan.Order").GetField("Role", B).SetValue(order, Kind("Plan.Role", "Flanker"));
    var picked = T("Steer").GetMethod("Picked", B);
    bool Going(string result) {
      T("Plan.Order").GetField("Left", B).SetValue(order, left); T("Steer").GetField("_picking", B).SetValue(null, unit);
      picked.Invoke(null, new[] { unit, "attack", null, Enum.Parse(picked.GetParameters()[3].ParameterType, result) }); return T("Plan.Order").GetField("Left", B).GetValue(order) != null; }
    Check("a flanker who stays is free to shoot", !Going("Failed"));
    Check("Steer has thrown nothing", !(bool)T("Steer").GetField("_broken", B).GetValue(null));

    // Who holds his fire, with a man of the other side 3 tiles away whom he sees: only one who stands counts. The game leaves bodies in the list of who is seen.
    var man = world.CreateEntity(); var ourSide = world.CreateEntity(); ourSide.AddName("xenonauts"); man.LinkToController(ourSide); man.AddAddress(Tile(53, 50)); man.AddHitPoints(0, 50, 50);
    player.AddAlignment(new Dictionary<Entity, Common.Mechanics.Factions.AlignmentComponent.Alignment> { [ourSide] = Common.Mechanics.Factions.AlignmentComponent.Alignment.Hostile }); ourSide.AddAlignment(new Dictionary<Entity, Common.Mechanics.Factions.AlignmentComponent.Alignment>());
    unit.AddHitPoints(0, 50, 50); unit.AddVisibleCombatants(new HashSet<Entity> { man }); Check("he sees an enemy", Common.Mechanics.Factions.FactionEntityExtensions.IsHostileTo(unit, man));
    var settings = T("TacticsModule").GetProperty("Settings", B); T("Steer").GetField("_stuck", B)?.SetValue(null, null);
    if (settings != null) settings.SetValue(null, New("Plan.Settings")); else T("TacticsModule").GetField("Settings", B).SetValue(null, New("Plan.Settings"));
    object At(int x, int y) => Activator.CreateInstance(tile, x, y, 0);
    var onHisWay = Activator.CreateInstance(left.GetType()); ((System.Collections.IDictionary)onHisWay)[At(50, 50)] = 20;
    foreach (var (role, p, flees) in new[] { ("Flanker", "PinAndFlank", false), ("Raider", "StrikeRear", false), ("Hidden", "BaitAndAmbush", false), ("Runner", "FallBack", true) }) {
      var o = New("Plan.Order", ("Unit", New("Plan.Unit", ("Id", unit.ID), ("At", At(50, 50)))), ("Role", Kind("Plan.Role", role)), ("Flees", flees), ("Left", role == "Flanker" ? onHisWay : null));
      var d = New("Plan.Decision", ("Plan", Kind("Plan.PlanKind", p))); if (role == "Raider") { T("Plan.Decision").GetField("Anchor", B).SetValue(d, At(70, 50)); T("Plan.Decision").GetField("Goal", B).SetValue(d, At(82, 50)); }
      orders[unit.ID] = Activator.CreateInstance(orders.GetType().GetGenericArguments()[1], d, o);
      bool Holds(Xenonauts.GroundCombat.Components.LifeStatusComponent.Status s) { man.AddLifeStatus(s); return (bool)T("Steer").GetMethod("HoldsFire", B).Invoke(null, new object[] { unit }) && !(bool)T("Steer").GetField("_broken", B).GetValue(null); }
      Check(role + ": a dead man 3 tiles away does not count", Holds(Xenonauts.GroundCombat.Components.LifeStatusComponent.Status.Dead));
      Check(role + ": an unconscious one neither", Holds(Xenonauts.GroundCombat.Components.LifeStatusComponent.Status.Unconscious));
      Check(role + (flees ? ": he goes even with a man who stands" : ": one who stands does"), Holds(Xenonauts.GroundCombat.Components.LifeStatusComponent.Status.Conscious) == flees);
    }
    // Who falls back, from his pick to his attack to his next pick, as the game goes through it. Two men in sight.
    {
      var second = world.CreateEntity(); second.LinkToController(ourSide); second.AddAddress(Tile(53, 52)); second.AddHitPoints(0, 50, 50); second.AddLifeStatus(Xenonauts.GroundCombat.Components.LifeStatusComponent.Status.Conscious);
      man.AddLifeStatus(Xenonauts.GroundCombat.Components.LifeStatusComponent.Status.Conscious); unit.AddVisibleCombatants(new HashSet<Entity> { man, second });
      var o = New("Plan.Order", ("Unit", New("Plan.Unit", ("Id", unit.ID), ("At", At(50, 50)))), ("Role", Kind("Plan.Role", "Runner")), ("Flees", true));
      var d = New("Plan.Decision", ("Plan", Kind("Plan.PlanKind", "FallBack"))); var known2 = (System.Collections.IList)T("Plan.Decision").GetField("Men", B).GetValue(d); known2.Add(At(53, 50)); known2.Add(At(53, 52));
      orders[unit.ID] = Activator.CreateInstance(orders.GetType().GetGenericArguments()[1], d, o);
      void Set(string f, object v) => T("Steer").GetField(f, B)?.SetValue(null, v);
      bool Fires() { bool h = (bool)T("Steer").GetMethod("HoldsFire", B).Invoke(null, new object[] { unit }); return !h && !(bool)T("Steer").GetField("_broken", B).GetValue(null); }
      void Pick() => T("Steer").GetMethod("PickBegins", B).Invoke(null, new object[] { unit, "retreat", null });
      void Ends(string result) => picked.Invoke(null, new[] { unit, "retreat", null, Enum.Parse(picked.GetParameters()[3].ParameterType, result) });
      void Attack() => T("Steer").GetMethod("Attacks", B)?.Invoke(null, new object[] { unit });
      Set("_stuck", null); Set("_holding", null); Set("_picking", null); Set("_cut", false);
      Pick(); Set("_holding", unit); Ends("Failed"); Attack(); man.AddLifeStatus(Xenonauts.GroundCombat.Components.LifeStatusComponent.Status.Dead);
      Pick(); Check("FallBack: after a shot that kills from where he began he goes, a second man in sight", !Fires());
      man.AddLifeStatus(Xenonauts.GroundCombat.Components.LifeStatusComponent.Status.Conscious);
      Ends("Failed"); Attack(); Check("FallBack: who does not get off his tile shoots", Fires());
      Pick(); Ends("Running"); unit.AddAddress(Tile(50, 51)); Attack(); Check("FallBack: who has only shifted a tile shoots at the end of his walk", Fires());
      Pick(); Ends("Running"); unit.AddAddress(Tile(45, 50)); Attack(); Check("FallBack: who has got away does not", !Fires());
      Pick(); Ends("Failed"); Attack(); Check("FallBack: nor when he then stays there", !Fires());
      unit.AddAddress(Tile(50, 51)); Pick(); Ends("Running"); Set("_cut", true); Attack(); Check("FallBack: nor who is stopped on the way", !Fires());
      unit.AddAddress(here); Set("_cut", false); Set("_stuck", null);
    }
    // The same for a man they knew of as the turn began and who has gone down since.
    if (T("Steer").GetNestedType("Known", B) is Type known && T("Steer").GetMethod("Standing", B) is MethodInfo standing) {
      unit.AddVisibleCombatants(new HashSet<Entity>()); var k = Activator.CreateInstance(known, true); known.GetField("Man", B).SetValue(k, man); known.GetField("At", B).SetValue(k, Tile(53, 50));
      var list = (System.Collections.IList)Activator.CreateInstance(typeof(List<>).MakeGenericType(known)); list.Add(k); var scene = T("Steer").GetField("Scene", B); scene.SetValue(null, Activator.CreateInstance(scene.FieldType, list, null, null));
      int Count() => ((System.Collections.IList)standing.Invoke(null, null)).Count; man.AddLifeStatus(Xenonauts.GroundCombat.Components.LifeStatusComponent.Status.Conscious); int before = Count(); man.AddLifeStatus(Xenonauts.GroundCombat.Components.LifeStatusComponent.Status.Dead);
      Check("shot down in this turn: he does not count any more", before == 1 && Count() == 0); scene.SetValue(null, Activator.CreateInstance(scene.FieldType));
    } else Check("shot down in this turn: he does not count any more", false);
    orders.Clear();

    // 2. No search for ways through hazards only where nothing leads out of the square he could walk.
    var no = ours.GetType("XoOverhaul.AiSpeed.NoHazard", true); var part = no.GetField("Part", B).GetValue(null); var partType = part.GetType(); var check = partType.GetField("Check", B);
    var fast = no.GetMethod("Fast", B); object[] all = { ways, unit, hazard }; long Differs() => Convert.ToInt64(partType.GetField("Different", B).GetValue(part));
    void Again() => typeof(HazardPathLayer).GetField("previousAddress", B).SetValue(ways, Address.EMPTY);
    check.SetValue(null, true); Again();
    Check("no hazard, no teleporter: no search", (bool)fast.Invoke(null, all));
    var stairs = Tile(60, 45); board.SetNature(stairs, Pathing.Teleporter); Again();
    Check("a teleporter within reach: the game searches", !(bool)fast.Invoke(null, all));
    board.SetNature(stairs, (Pathing)0); board.SetNature(Tile(90, 50), Pathing.Teleporter); Again();
    Check("one out of reach does not matter", (bool)fast.Invoke(null, all));
    // The comparison in the game: 20 tiles to the right is the edge of the square; what lies beyond and can be paid for has to count, the rest not.
    foreach (var m in costs.Data) m.Reset(-1); costs.Data[0][50 * param.widthInTiles + 95] = 12; costs.Data[0][50 * param.widthInTiles + 75] = 75;
    foreach (var (n, v) in new (string, object)[] { ("_previousActorID", unit.ID), ("_previousActorAddr", here), ("_previousActorMaxTU", 60f), ("_TUCost", new Dictionary<Address, float>()), ("_legalEndPositions", new Dictionary<Address, float>()) })
      typeof(TUCostLayer).GetField(n, B).SetValue(costs, v);
    long Compared(params int[] reached) {
      long before = Differs(); Again(); no.GetMethod("Fill", B).Invoke(null, all);
      foreach (int x in reached) ways.Data[0][50 * param.widthInTiles + x] = 0;
      var compare = no.GetMethod("Compare", B); compare.Invoke(null, compare.GetParameters().Length == 1 ? new object[] { ways } : new object[] { ways, unit }); return Differs() - before; }
    Check("xo_ais_check: the same ways, no difference", Compared() == 0);
    Check("xo_ais_check: farther than he can pay for does not count", Compared(75) == 0);
    Check("xo_ais_check: behind a teleporter counts", Compared(75, 95) == 1);
    if (ok) Console.WriteLine("bodies near a unit, gas under a quiet watcher, teleporters near a unit: all as it should be");
    return ok;
  }

  // The result the game itself writes for a dropship that meets a UFO (n4_wreck, 1.17.11), taken through every step that reads it, by the game's own functions.
  // First without our hook: it must still be the game's fault.
  static bool Counted(Xenonauts.Common.Components.Combatant.ACCombatantMissionInfo info) => (bool)typeof(Xenonauts.Common.GameOvers.UI.Elements.GameOverStatsElement).GetNestedTypes(B).SelectMany(t => t.GetMethods(B).Select(m => (t, m)))
    .Where(x => x.m.ReturnType == typeof(bool) && x.m.GetParameters().Length == 1 && x.m.GetParameters()[0].ParameterType == info.GetType()).Select(x => x.m.Invoke(Activator.CreateInstance(x.t, true), new object[] { info })).Single();
  static bool Nothing() => false;
  // The game's own list also asks for the kind "aircraft", which needs its content store.
  static bool AirForces(Entity mission, Xenonauts.XenonautsConstants.Teams team, ref IEnumerable<Entity> __result) { __result = mission.MissionCombatants().Where(c => c.Owner().Value.IsLinkedToTeam(Common.Mechanics.Factions.FactionWorldExtensions.GetTeam(mission.World, team))).ToList(); return false; }
  static string Steps(string who, bool simulated) {
    var world = (World)typeof(World).GetConstructors(B)[0].Invoke(new object[] { new WorldConfiguration() });
    Entity Side(string player, string team) { var t = world.CreateEntity(); t.AddName(team); t.JoinGroup<Common.Mechanics.Factions.TeamsGroup>(); var p = world.CreateEntity(); p.AddName(player); p.JoinGroup<Common.Mechanics.Factions.PlayersGroup>(); p.LinkToTeam(t); return p; }
    var us = Side(Xenonauts.XenonautsConstants.Players.XENONAUT.value, Xenonauts.XenonautsConstants.Teams.HUMAN.value); var them = Side(Xenonauts.XenonautsConstants.Players.ALIEN.value, Xenonauts.XenonautsConstants.Teams.ALIEN.value);
    var plane = world.CreateEntity(); var side = who == "UFO" ? them : us;
    plane.AddGuid(Guid.NewGuid()); plane.AddHitPoints(0, 1000, 1000); plane.LinkToOwner(side); plane.LinkToController(side);
    var campaign = world.CreateEntity(); campaign.Add(new Xenonauts.Common.CampaignTag());
    var mission = world.CreateEntity(); var activity = world.CreateEntity(); activity.AddGuid(Guid.NewGuid()); mission.LinkToMissionCombatants(plane); mission.AddSimulateMission(simulated);
    var air = typeof(Xenonauts.Strategy.Data.Missions.AirCombatMission); var steps = typeof(Xenonauts.Strategy.Data.Missions.CombatMission); var bad = new List<string>();
    var result = (Xenonauts.Strategy.Data.MissionCombatResult)air.GetMethod("SimulateUFOInterceptsDropship", B).Invoke(null, new object[] { mission, activity });
    if (result.CombatantModifications.Count != 1) return "the game did not see the aircraft";
    mission.AddMissionResult(result);
    void Step(string name, Action run) { try { run(); } catch (Exception e) { while (e is TargetInvocationException) e = e.InnerException; bad.Add(name + " " + e.GetType().Name); } }
    var info = new Xenonauts.Common.Components.Combatant.ACCombatantMissionInfo { HitPointsAfter = result.CombatantModifications[0].Get<Xenonauts.Common.Stats.HitPoints>() }; // as RegisterCombatantMissionHistory
    var system = FormatterServices.GetUninitializedObject(typeof(Xenonauts.Strategy.Systems.StrategyAchievementSystem));
    Step("achievements", () => system.GetType().GetMethod("ProcessACAchievements", B).Invoke(system, new object[] { new Xenonauts.Strategy.Systems.ProcessACAchievementsCommand(mission) }));
    foreach (var n in new[] { "ApplyCombatantModifications", "ApplyItemModifications", "ApplyCampaignModifications", "DeleteTemporaryCombatants" }) Step(n, () => steps.GetMethod(n, B).Invoke(null, new object[] { mission }));
    foreach (var n in new[] { "RecoverItems", "GenerateAlienThreat" }) Step(n, () => air.GetMethod(n, B).Invoke(null, new object[] { mission }));
    Step("statistics", () => { if (Counted(info) != (who != "UFO")) throw new Exception("counted wrong"); });
    if (plane.HitPoints().Value != (who == "UFO" ? 1000 : 0)) bad.Add("health " + plane.HitPoints().Value);
    return bad.Count == 0 ? "" : string.Join(", ", bad);
  }
  // The health after an injection (MutationStore.Share): what the text promises, for every full health and every whole percent; ours are 45 and 70.
  static bool Shares(Assembly ours) {
    var share = ours.GetType("XoOverhaul.Mutations.MutationStore", true).GetMethod("Share", B); if (share == null) { Console.WriteLine("FAIL health after an injection: this build has no such check"); return false; }
    int wrong = 0, was = 0; for (int full = 30; full <= 120; full++) for (int percent = 1; percent <= 100; percent++) {
      if ((double)share.Invoke(null, new object[] { (float)full, percent / 100f }) != full * percent / 100) wrong++;
      if ((percent == 45 || percent == 70) && Math.Floor((double)full * (percent / 100f)) != full * percent / 100) was++; }
    Console.WriteLine($"{(wrong == 0 ? "" : "FAIL ")}health after an injection, 30 to 120: {wrong} of 9100 shares differ from the promise; without the rounding {was} of 182 at 45 and 70 percent"); return wrong == 0 && was > 0;
  }
  // Two men with a gun each are shot down, lie in the wreck and come home: the game's own (Un)AssignActor.. on the engine's own queue of changes.
  // Stand-ins, as items need the content store: moving a man's things to a slot, and emptying him before he is dressed again. Both are the engine calls the game makes there.
  // A study with bonuses against two species, and two studies that finish one after the other in the same moment, as ProjectSystem.TryStartAutomaticProject creates them: every bonus counts, others keep theirs, the table of the start stays as it was.
  static bool Bonuses(Assembly ours) {
    var kind = typeof(Xenonauts.Strategy.Data.EntityEffects.MainBase.DeltaSpeciesDamageModifiersEffect); var hook = ours.GetType("XoOverhaul.CatchUp.SpeciesBonus")?.GetMethod("Install", B);
    Xenonauts.Common.Components.Species S(string n) => new Xenonauts.Common.Components.Species { value = n };
    string Play(params (string, float)[][] studies) {
      var world = (World)typeof(World).GetConstructors(B)[0].Invoke(new object[] { new WorldConfiguration() }); world.RegisterSystem<Artitas.Systems.DelayedTaskSystem>(); world.GetSystem<Artitas.Systems.DelayedTaskSystem>().World = world;
      try { world.GetSystem<Artitas.Systems.DelayedTaskSystem>().OnInitialize(); } catch (Exception) { }
      Common.XRange One() => new Common.XRange(0f, 1f, 100f);
      var start = new GroundCombat.Components.Damage.SpeciesDamageModifierComponent(new[] { "sebillian", "brute", "wraith" }.ToDictionary(S, n => One())); start[S("wraith")] = new Common.XRange(0f, 1.3f, 100f);
      var player = world.CreateEntity(); player.Add(start.Copy());
      foreach (var study in studies) {
        var effects = study.Select(b => { var e = (Xenonauts.Strategy.Data.EntityEffects.MainBase.DeltaSpeciesDamageModifiersEffect)Activator.CreateInstance(kind); e.Species = S(b.Item1); e.Value = b.Item2; return (Xenonauts.Strategy.Data.IEntityEffect)e; }).ToList();
        world.CreateEntity().AddTask((Action<Entity>)(_ => { foreach (var e in effects) ((Strategy.Data.Predicates.IAction<Entity>)e).Apply(player); }));
      }
      var now = player.SpeciesDamageModifier(); if (start[S("sebillian")].Value != 1f || start[S("brute")].Value != 1f) return "the table of the start has changed";
      return string.Join(" ", new[] { "sebillian", "brute", "wraith" }.Select(n => n + " " + now[S(n)].Value.ToString("0.00", System.Globalization.CultureInfo.InvariantCulture))); }
    string one = "sebillian 1.10 brute 1.05 wraith 1.30"; (string, float) seb = ("sebillian", 0.1f), brute = ("brute", 0.05f);
    string before = Play(new[] { seb, brute }), apart = Play(new[] { seb }, new[] { brute }), same = Play(new[] { seb }, new[] { seb });
    Console.WriteLine($"bonuses, the game alone: one study with two: {before}; two studies in one moment: {apart}; the same species twice: {same}");
    if (hook == null) { Console.WriteLine("FAIL bonuses: this build has no repair"); return false; }
    hook.Invoke(null, new object[] { new Harmony("test.bonus") });
    string now1 = Play(new[] { seb, brute }), now2 = Play(new[] { seb }, new[] { brute }), now3 = Play(new[] { seb, seb, brute }, new[] { brute });
    Console.WriteLine($"   with ours: {now1}; {now2}; twice the same in one study, and brute again: {now3}");
    return now1 == one && now2 == one && now3 == "sebillian 1.20 brute 1.10 wraith 1.30";
  }

  static bool Returned(Entity targetInventory, IInventorySlotType type, Entity sourceInventory) { foreach (var s in sourceInventory.InventorySlots().ToArray()) if (s.HasInventory()) foreach (var i in s.Inventory().ToArray()) i.LinkToCarrier(targetInventory.InventorySlots().Single(x => x.InventorySlotType().Is(type))); return false; }
  static bool Emptied(Entity inventory) { foreach (var s in inventory.InventorySlots().ToArray()) if (s.HasInventory()) foreach (var i in s.Inventory().ToArray()) i.Delete(); return false; }
  static void SlotNames(Type t, params string[] names) {
    var list = (System.Collections.IList)Activator.CreateInstance(typeof(List<>).MakeGenericType(t)); foreach (var n in names) { var x = Activator.CreateInstance(t, true); AccessTools.Field(t, "value").SetValue(x, n); list.Add(x); }
    var at = t; while (at.GetField("_values", B | BindingFlags.DeclaredOnly) == null) at = at.BaseType; at.GetField("_values", B | BindingFlags.DeclaredOnly).SetValue(null, list);
  }
  static string Gear(bool disbanded) {
    var world = (World)typeof(World).GetConstructors(B)[0].Invoke(new object[] { new WorldConfiguration() }); var teams = (Xenonauts.Strategy.Systems.StrikeTeamSystem)FormatterServices.GetUninitializedObject(typeof(Xenonauts.Strategy.Systems.StrikeTeamSystem));
    teams.GetType().GetField("_strategyInventorySystem", B).SetValue(teams, FormatterServices.GetUninitializedObject(typeof(Xenonauts.Strategy.Systems.StrategyInventorySystem)));
    Entity Slot(Entity owner, IInventorySlotType type) { var s = world.CreateEntity(); s.Add(new InventorySlotTypeComponent { type }); s.LinkToInventorySlotOwner(owner); return s; }
    var cargo = AircraftSlots.Cargo(); var stores = MainBaseSlots.Stores();
    var home = world.CreateEntity(); var shelf = Slot(home, stores);
    var ship = world.CreateEntity(); var shipCrew = Slot(ship, AircraftSlots.Crew()); var shipCargo = Slot(ship, cargo); ship.Add(new Xenonauts.Strategy.Components.AircraftStateMachineComponent { State = Xenonauts.Strategy.Components.AircraftStateMachineComponent.States.Crashed });
    ship.Add(new Xenonauts.Strategy.Components.AircraftMeta { value = "GenerateWreckageSite" });
    var mission = world.CreateEntity(); mission.Add(new Xenonauts.Strategy.Components.MissionComponent { value = new Strategy.Data.Missions.General.WreckageSiteMission() });
    var team = world.CreateEntity(); var teamCrew = Slot(team, AircraftSlots.Crew()); var teamCargo = Slot(team, cargo); team.LinkToParticipatingMission(mission);
    Entity Seat(Entity crew) { var s = world.CreateEntity(); s.LinkToCarrier(crew); return s; }
    var men = Enumerable.Range(0, 2).Select(i => { var m = world.CreateEntity(); var gun = world.CreateEntity(); gun.LinkToCarrier(Slot(m, CombatantSlots.Primary())); m.Add(new Strategy.Components.Item.InventoryTemplateComponent { value = Artitas.Utils.ReferenceExtensions.AsReference(new Template()) }); m.LinkToAssignedPersonnelOwner(home); Seat(shipCrew).LinkToAssignedStrikeTeamMember(m); return (m, gun); }).ToList();
    var gone = new HashSet<Entity>(); // for good: the engine gives the number of a deleted entity to a new one
    string Where((Entity m, Entity gun) x) => gone.Contains(x.m) || !x.gun.IsAlive() && gone.Add(x.m) ? "gone" : x.gun.Carrier().Value == shelf ? "stores" : x.gun.Carrier().Value == teamCargo ? "wreck" : x.gun.Carrier().Value == shipCargo ? "aircraft" : x.gun.Carrier().Value.InventorySlotOwner().Value == x.m ? "on him" : "?";
    string All() => string.Join("+", men.Select(Where).Distinct()); var way = new List<string>();
    var push = typeof(World).GetMethod("PushMutationDelayStack", B); var pop = typeof(World).GetMethod("PopAndHandleMutationDelayStack", B);
    push.Invoke(world, null); foreach (var x in men) teams.UnAssignActorFromStrikeTeam(x.m, ship, cargo, true, true); if (disbanded) foreach (var x in men) teams.UnAssignActorFromStrikeTeam(x.m, home, stores, true, true); pop.Invoke(world, null); way.Add(All());
    foreach (var x in men) teams.AssignActorToStrikeTeamSlot(x.m, Seat(teamCrew), team, cargo, true, true); way.Add(All());
    if (teamCargo.HasInventory()) foreach (var i in teamCargo.Inventory().ToArray()) i.LinkToCarrier(shelf); // TransferCargoToRecoveryTarget comes first
    foreach (var x in men) teams.UnAssignActorFromStrikeTeam(x.m, team, cargo, true, true);
    if (teamCargo.HasInventory()) foreach (var i in teamCargo.Inventory().ToArray()) i.Delete(); // DeleteStrikeTeam
    way.Add(All()); return string.Join(", ", way) + (men.Any(x => x.m.HasAssignedStrikeTeamSlot()) ? ", still seated" : "");
  }
  // The squadron whose only aircraft has just left it: nothing to look for aboard.
  static string EmptySquadron() {
    var world = (World)typeof(World).GetConstructors(B)[0].Invoke(new object[] { new WorldConfiguration() });
    try { typeof(Xenonauts.Strategy.Systems.XenonautSquadronSystem).GetMethod("RemoveRecoverableParticipantsFromSquadron", B).Invoke(null, new object[] { world.CreateEntity() }); return "cleaned up"; } catch (TargetInvocationException e) { return e.InnerException.GetType().Name; }
  }
  static bool Wreck(Assembly ours) {
    foreach (var (n, by) in new[] { ("ReturnItemsInSourceInventoryToSlotOnTargetInventory", "Returned"), ("ApplyInventoryTemplateToInventory", "Emptied") }) new Harmony("test.wreck.gear").Patch(AccessTools.Method(typeof(Xenonauts.Strategy.Systems.StrategyInventorySystem), n).GetDeclaredMember(), new HarmonyMethod(typeof(Program).GetMethod(by, B)));
    // The slot names come from the content store too.
    SlotNames(typeof(AircraftSlots), "Crew", "Cargo"); SlotNames(typeof(MainBaseSlots), "Stores"); SlotNames(typeof(CombatantSlots), "Primary");
    string gear = Gear(false) + "; " + Gear(true), flight = EmptySquadron();
    // The statistics of the player's account need the store the game was bought in; what is read before that is the point.
    foreach (var n in new[] { "SetMaxAchievementStat", "IncSumAchievementStat" }) new Harmony("test.wreck.account").Patch(typeof(Xenonauts.Common.Systems.AchievementSystem).GetMethods(B).Single(m => m.Name == n && m.GetParameters().Length == 2), new HarmonyMethod(typeof(Program).GetMethod("Nothing", B)));
    new Harmony("test.wreck.aircraft").Patch(typeof(Xenonauts.Strategy.Utils.MissionEntityExtensions).GetMethod("GetTeamAirForces", B), new HarmonyMethod(typeof(Program).GetMethod("AirForces", B)));
    var cases = new[] { ("dropship", false), ("dropship", true), ("UFO", false), ("UFO", true) };
    var game = cases.Select(c => Steps(c.Item1, c.Item2)).ToList();
    var module = Activator.CreateInstance(ours.GetType("XoOverhaul.BigSquads.BigSquadsModule", true), true); module.GetType().GetMethod("Start", B).Invoke(module, new object[] { "", new Harmony("test.wreck") });
    var mod = cases.Select(c => Steps(c.Item1, c.Item2)).ToList();
    bool ok = game.All(g => g.Contains("ApplyCampaignModifications NullReferenceException")) && game[1].Contains("achievements Null") && game[3].Contains("achievements Null") && game[2].Contains("statistics Null") && mod.All(m => m == "");
    for (int i = 0; i < cases.Length; i++) Console.WriteLine($"{(mod[i] == "" ? "" : "FAIL ")}{cases[i].Item1}, {(cases[i].Item2 ? "autoresolve" : "commence attack")}: the game alone: {game[i]}; with our hook: {(mod[i] == "" ? "all steps run" : mod[i])}");
    // Its crew: the step after it asks for the flag. The flags are those of the three dropships (dropship_tier2 with our patch), the list is aircraft_meta.json.
    var meta = typeof(Xenonauts.Strategy.Components.AircraftMeta); Xenonauts.Strategy.Components.AircraftMeta Flags(string s) => new Xenonauts.Strategy.Components.AircraftMeta { value = s };
    meta.BaseType.GetField("_values", B).SetValue(null, new[] { "GenerateCrashSite", "GenerateWreckageSite", "CanBeReplaced", "RelativeBattlefield", "CanTargetENDGAME" }.Select(Flags).ToList());
    var crash = typeof(Xenonauts.Strategy.Systems.XenonautAircraftSystem).GetMethod("OnXenonautAircraftCrashed", B);
    MethodInfo Asks(List<CodeInstruction> code) => code.Select(c => c.operand as MethodInfo).First(m => m != null && m.DeclaringType == meta.BaseType && m.ReturnType == typeof(bool));
    string Crews(MethodInfo asks) => string.Join(", ", new[] { "GenerateWreckageSite", "GenerateWreckageSite,CanBeReplaced", "GenerateWreckageSite,CanBeReplaced,CanTargetENDGAME", "CanBeReplaced" }.Select(f => (bool)asks.Invoke(Flags(f), new object[] { Flags("GenerateWreckageSite") }) ? "wreck" : "dead"));
    string before = Crews(Asks(PatchProcessor.GetOriginalInstructions(crash))), after = Crews(Asks(PatchProcessor.GetCurrentInstructions(crash)));
    bool saved = before == "wreck, dead, dead, dead" && after == "wreck, wreck, wreck, dead"; ok &= saved;
    Console.WriteLine($"{(saved ? "" : "FAIL ")}crew of Skyhawk, Dragonfly, Pegasus, a plane without the flag: the game alone {before}; with our hook {after}");
    string gearNow = Gear(false) + "; " + Gear(true), flightNow = EmptySquadron(); const string KEPT = "on him, on him, stores"; bool kept = gear == "gone, gone, gone; gone, gone, gone" && gearNow == KEPT + "; " + KEPT && flight == "NullReferenceException" && flightNow == "cleaned up"; ok &= kept;
    Console.WriteLine($"{(kept ? "" : "FAIL ")}gear after the crash, in the wreck, at home (aircraft replaced; disbanded as the Skyhawk): the game alone {gear}; with our hook {gearNow}. The flight of the empty squadron: the game alone {flight}; with our hook {flightNow}");
    return ok;
  }

  // The squad size of the settings on a real dropship of the engine, with the game's own questions for an empty seat. After Wreck: the slot names.
  static bool Seats(Assembly ours) {
    var teams = typeof(Xenonauts.Strategy.Systems.StrikeTeamSystem); var module = ours.GetType("XoOverhaul.BigSquads.SquadSizeModule", true);
    var counts = (Dictionary<string, int>)ours.GetType("XoOverhaul.Options.Choices", true).GetField("_counts", B).GetValue(null);
    var world = (World)typeof(World).GetConstructors(B)[0].Invoke(new object[] { new WorldConfiguration() });
    (Entity Ship, List<Entity> Seats, List<Entity> Men) Ship(int seats, int seated, Xenonauts.Strategy.Components.AircraftStateMachineComponent.States? state) {
      var ship = world.CreateEntity(); var crew = world.CreateEntity(); crew.Add(new InventorySlotTypeComponent { AircraftSlots.Crew() }); crew.LinkToInventorySlotOwner(ship);
      if (state != null) ship.Add(new Xenonauts.Strategy.Components.AircraftStateMachineComponent { State = state.Value });
      var all = Enumerable.Range(0, seats).Select(i => { var x = world.CreateEntity(); x.AddIndex(i); x.LinkToCarrier(crew); return x; }).ToList(); var men = new List<Entity>();
      for (int i = 0; i < seated; i++) { var m = world.CreateEntity(); all[i].LinkToAssignedStrikeTeamMember(m); men.Add(m); }
      return (ship, all, men);
    }
    module.GetMethod("Start", B).Invoke(Activator.CreateInstance(module, true), new object[] { "", new Harmony("test.seats") });
    var grounded = Xenonauts.Strategy.Components.AircraftStateMachineComponent.States.Grounded; var airborne = Xenonauts.Strategy.Components.AircraftStateMachineComponent.States.Airborne;
    var fresh = world.CreateEntity(); bool good = true;
    string Ask((Entity Ship, List<Entity> Seats, List<Entity> Men) x) {
      bool May(Entity seat, Entity man, params Entity[] ignored) { var a = new object[] { x.Ship, seat, man, Xenonauts.Strategy.Data.Prerequisite.Types.All, ignored.ToList(), true }; module.GetMethod("MayPostfix", B).Invoke(null, a); return (bool)a[5]; }
      int empty = Xenonauts.Strategy.Systems.StrikeTeamSystem.GetEmptyStrikeTeamSlots(x.Ship).Count(); bool one = Xenonauts.Strategy.Systems.StrikeTeamSystem.GetEmptyStrikeTeamSlot(x.Ship).IsSet;
      return $"{empty} {(one ? "one" : "none")}, new man {May(x.Seats.Last(), fresh)}, instead of the first {May(x.Seats[0], fresh)}, already in {May(x.Seats[0], x.Men[0], x.Men[0])}";
    }
    void Is(string what, int choice, (Entity, List<Entity>, List<Entity>) x, string wanted) { counts["squadsize"] = choice; string got = Ask(x); bool ok = got == wanted; good &= ok; Console.WriteLine($"{(ok ? "" : "FAIL ")}squad size, {what}: {got}{(ok ? "" : ", wanted " + wanted)}"); }
    Is("2x, 8 of 16 seated", 4, Ship(16, 8, grounded), "8 one, new man True, instead of the first True, already in True");
    Is("1x, 7 of 16", 0, Ship(16, 7, grounded), "1 one, new man True, instead of the first True, already in True");
    Is("1x, 8 of 16", 0, Ship(16, 8, grounded), "0 none, new man False, instead of the first True, already in True");
    Is("1x, 12 of 16 from before", 0, Ship(16, 12, grounded), "0 none, new man False, instead of the first False, already in True");
    Is("1x, 12 of 16 in the air", 0, Ship(16, 12, airborne), "4 one, new man True, instead of the first True, already in True");
    Is("1x, a team without a dropship", 0, Ship(16, 12, null), "4 one, new man True, instead of the first True, already in True");
    Is("1x, a dropship of an old save, 8 seats", 0, Ship(8, 7, grounded), "1 one, new man True, instead of the first True, already in True");
    Is("1.5x, 14 of 20", 2, Ship(20, 14, grounded), "1 one, new man True, instead of the first True, already in True");
    // Back from the defence of a base: everybody gets his seat again. And one the base has rescued is never refused.
    counts["squadsize"] = 0; var full = Ship(16, 12, grounded); var returning = module.GetField("_returning", B);
    bool May(Entity man) { var a = new object[] { full.Ship, full.Seats.Last(), man, Xenonauts.Strategy.Data.Prerequisite.Types.All, new List<Entity>(), true }; module.GetMethod("MayPostfix", B).Invoke(null, a); return (bool)a[5]; }
    returning.SetValue(null, true); bool back = May(fresh); returning.SetValue(null, false); bool then = May(fresh);
    var rescued = world.CreateEntity(); rescued.AddRecoverable(); bool saved = May(rescued); bool kept = back && !then && saved; good &= kept;
    Console.WriteLine($"{(kept ? "" : "FAIL ")}squad size, 1x, 12 of 16: back from a base defence {back}, afterwards {then}, a rescued soldier {saved}");
    counts.Remove("squadsize"); return good;
  }

  // The Caller's men (CallerSystem.Tiles, BringIn) round random places of a real map: no two on one tile, nobody on a taken one, who finds none waits.
  static bool Arrivals(Assembly ours, Board board, string file, System.Random dice) {
    var type = ours.GetType("XoOverhaul.Enemies.CallerSystem", true); var tiles = type.GetMethod("Tiles", B); var bring = type.GetMethod("BringIn", B);
    if (tiles == null || bring == null) { Console.WriteLine("FAIL arrivals: this build has no such check"); return false; }
    var param = board.BoardParam; var world = (World)typeof(World).GetConstructors(B)[0].Invoke(new object[] { new WorldConfiguration() });
    bool Free(Address a) => a.isValid && board.IsAnySet(a, Pathing.Walkable) && !board.IsAnySet(a, Pathing.BlockingIfNotCrushable | Pathing.DontStop);
    var places = Enumerable.Range(0, param.tilesPerFloor * param.floors).Select(i => new Address(param.TileIndexToSlot(i), param)).Where(Free).ToList();
    int men = 0, late = 0, twice = 0;
    for (int run = 0; run < 400; run++) {
      var centre = places[dice.Next(places.Count)]; int radius = 1 + run % 4, wanted = run % 5 == 4 ? 60 : 2; bool told = run % 2 == 0; // told: the board knows him at once
      if (centre.ConstructTileFilledCircleInt(radius).GroupBy(a => a).Any(g => g.Count() > 1)) twice++;
      var near = Enumerable.Range(-radius, 2 * radius + 1).SelectMany(x => Enumerable.Range(-radius, 2 * radius + 1).Select(y => new Address(centre.floor, centre.i + 2 * x, centre.j + 2 * y, param)))
        .Where(a => !a.Equals(centre) && centre.ConstructTileFilledCircleInt(radius).Contains(a) && Free(a)).ToList();
      var stand = new List<Address>(); var before = new Dictionary<Address, Pathing>(); bool onTaken = false;
      Func<List<Address>> free = () => (List<Address>)tiles.Invoke(null, new object[] { centre, radius, (Func<Address, bool>)Free, (Func<Address, bool>)(a => a.i >= centre.i) });
      Func<Address, Entity> spawn = a => { onTaken |= !Free(a); stand.Add(a); if (told) { if (!before.ContainsKey(a)) before[a] = board.Get<Pathing>(a); board.SetNature(a, board.Get<Pathing>(a) | Pathing.Occupied); } return world.CreateEntity(); };
      var call = new object[] { wanted, free, spawn, 0 }; int came = ((List<Entity>)bring.Invoke(null, call)).Count, waiting = (int)call[3];
      foreach (var b in before) board.SetNature(b.Key, b.Value);
      men += came; late += waiting;
      int tries = 0; var refused = new object[] { wanted, free, (Func<Address, Entity>)(a => ++tries > 1 ? null : world.CreateEntity()), 0 }; int one = ((List<Entity>)bring.Invoke(null, refused)).Count; // the game leaves the second one out
      if (one + (int)refused[3] != wanted) { Console.WriteLine($"FAIL {file}: {wanted} men, {one} came, the game refused one, only {refused[3]} wait"); return false; }
      if (stand.Distinct().Count() == stand.Count && !onTaken && came == Math.Min(wanted, near.Count) && came + waiting == wanted) continue;
      Console.WriteLine($"FAIL {file}: {wanted} men within {radius} of {centre}: {came} came, {waiting} wait, {stand.Distinct().Count()} different tiles, {near.Count} were free{(onTaken ? ", one was taken" : "")}"); return false;
    }
    Console.WriteLine($"   arrivals: {men} men, no two on a tile, {late} waited; the game's circle named tiles twice in {twice} of 400"); return true;
  }

  static int Test(string managed, string dll, string fail, IEnumerable<string> boards) {
    IntPtr f = Marshal.GetFunctionPointerForDelegate(nothing), dir = Marshal.GetFunctionPointerForDelegate(folder);
    foreach (var file in Directory.GetFiles(managed, "UnityEngine*.dll")) {
      Type[] types; try { types = Assembly.LoadFrom(file).GetTypes(); } catch (ReflectionTypeLoadException e) { types = e.Types.Where(t => t != null).ToArray(); }
      foreach (var t in types) foreach (var m in t.GetMethods(B | BindingFlags.DeclaredOnly)) if ((m.GetMethodImplementationFlags() & MethodImplAttributes.InternalCall) != 0)
        mono_add_internal_call(t.FullName.Replace('+', '/') + "::" + m.Name, t == typeof(Application) && m.Name.EndsWith("Path") ? dir : f);
    }
    NatureIndexRegistry.Warmup();
    var ours = Assembly.LoadFrom(dll);
    var lines = ours.GetType("XoOverhaul.AiSpeed.Sightlines", true);
    var module = Activator.CreateInstance(ours.GetType("XoOverhaul.AiSpeed.AiSpeedModule", true), true);
    Hazard(ours, true);
    module.GetType().GetMethod("Start", B).Invoke(module, new object[] { Path.GetFullPath(Path.Combine(Path.GetDirectoryName(dll), "..", "..")), new Harmony("test.aispeed") });
    if (!Faults(ours)) { Console.WriteLine("RESULT a fault of 1.17.9 or 1.17.17 is there"); return 1; }
    if (!Shares(ours)) { Console.WriteLine("RESULT the health after an injection is not what the text says"); return 1; }
    if (!Bonuses(ours)) { Console.WriteLine("RESULT a damage bonus against a species is lost"); return 1; }
    if (!Wreck(ours)) { Console.WriteLine("RESULT a lost dropship ends the game, or costs its crew or their gear"); return 1; }
    if (!Seats(ours)) { Console.WriteLine("RESULT the squad size of the settings is not kept"); return 1; }
    if (!boards.Any()) { Console.WriteLine("RESULT no map, everything else ok; sight and steps were not compared"); return 0; }
    var kinds = new[] { "Sightlines", "Distances", "HazardWays" }.ToDictionary(n => n, n => ours.GetType("XoOverhaul.AiSpeed." + n, true).GetField("Part", B).GetValue(null));
    var partType = ours.GetType("XoOverhaul.AiSpeed.Part", true);
    partType.GetField("Check", B).SetValue(null, true);
    var update = typeof(VisibilityLayer).GetMethod("UpdateVisibility", B);
    long Get(string kind, string n) => Convert.ToInt64(partType.GetField(n, B).GetValue(kinds[kind]));
    var spread = ours.GetType("XoOverhaul.AiSpeed.Distances", true).GetMethod("Spread", B);
    var flood = typeof(GroupDistanceLayer).GetMethod("CreateFloodFillSearch", B);
    long steps = 0; double oursMs = 0, gameMs = 0; int floods = 0;
    var dice = new System.Random(11);
    long values = 0;
    foreach (var file in boards) {
      var things = new List<Thing>(); int floors, width, depth;
      using (var r = new BinaryReader(File.OpenRead(file))) {
        floors = r.ReadInt32(); width = r.ReadInt32(); depth = r.ReadInt32(); int n = r.ReadInt32();
        for (int i = 0; i < n; i++) { var t = new Thing { Sight = r.ReadInt32(), Layer = r.ReadInt32(), Pathing = r.ReadInt32() }; t.Slots = Enumerable.Range(0, r.ReadInt32()).Select(_ => r.ReadInt32()).ToArray(); things.Add(t); }
      }
      var param = new BoardParam(floors, width, depth, 0.5f, 1.5f);
      var board = new Board(param);
      int[] sight = new int[param.slotCount], layer = new int[param.slotCount], pathing = new int[param.slotCount];
      void Lay() {
        Array.Clear(sight, 0, sight.Length); Array.Clear(layer, 0, layer.Length); Array.Clear(pathing, 0, pathing.Length);
        foreach (var t in things) if (!t.Gone) foreach (int s in t.Slots) { sight[s] |= t.Sight; layer[s] |= t.Layer; pathing[s] |= t.Pathing; }
        for (int s = 0; s < param.slotCount; s++) { var at = new Address(s, param); board.SetNature(at, (Sight)sight[s]); board.SetNature(at, (Layer)layer[s]); board.SetNature(at, (Pathing)pathing[s]); }
      }
      T New<T>() where T : TileKnowledgeLayer {
        var l = (T)FormatterServices.GetUninitializedObject(typeof(T));
        typeof(TileKnowledgeLayer).GetProperty("Board").SetValue(l, board);
        AccessTools.Property(typeof(TileKnowledgeLayer), "ExcludeFromRangeValue").SetValue(l, -1f);
        AccessTools.PropertySetter(typeof(Common.AI.General.KnowledgeLayer<List<MatrixMap>>), "Data").Invoke(l, new object[] { Enumerable.Range(0, floors).Select(_ => new MatrixMap(param.widthInTiles, param.depthInTiles)).ToList() });
        if (floors > 0 && typeof(T) != typeof(VisibilityLayer) && typeof(T) != typeof(BlockedKnowledgeLayer)) {
          AccessTools.Property(typeof(TileKnowledgeLayer), "RawPathingNature").SetValue(l, board.AccessRawNatureCacheSegment<Pathing>());
          var slots = (TranslationLayer)FormatterServices.GetUninitializedObject(typeof(TranslationLayer));
          AccessTools.PropertySetter(typeof(Common.AI.General.KnowledgeLayer<int[]>), "Data").Invoke(slots, new object[] { Enumerable.Range(0, param.tilesPerFloor * floors).Select(param.TileIndexToSlot).ToArray() });
          AccessTools.Property(typeof(TileKnowledgeLayer), "TileToSlotID").SetValue(l, slots);
        }
        return l;
      }
      var visibility = New<VisibilityLayer>(); var blocked = New<BlockedKnowledgeLayer>();
      typeof(VisibilityLayer).GetField("_blocked", B).SetValue(visibility, blocked);
      typeof(VisibilityLayer).GetField("_fow", B).SetValue(visibility, visibility.CreateFieldOfView(board));
      var group = New<EnemyDistanceLayer>(); var one = New<OneUnit>(); var mine = New<EnemyDistanceLayer>();
      bool Same(TileKnowledgeLayer game, string what) {
        for (int fl = 0; fl < floors; fl++) for (int i = 0; i < game.Data[fl].Size; i++) if (game.Data[fl][i] != mine.Data[fl][i]) {
          Console.WriteLine($"{file}: {what}, tile {i} on floor {fl}: the game {game.Data[fl][i]}, ours {mine.Data[fl][i]}"); return false; }
        steps += game.Data.Sum(m => (long)m.Size); return true;
      }
      // Steps from some units: with a limit of 30 through all floors as the group layers, without a limit on one floor as for the unit itself.
      bool Walk() {
        for (int round = 0; round < 3; round++) {
          var free = Enumerable.Range(0, param.tilesPerFloor * floors).Where(i => (pathing[param.TileIndexToSlot(i)] & 1) == 0 && (i < param.tilesPerFloor || (pathing[param.TileIndexToSlot(i)] & 2) != 0)).ToList();
          var from = Enumerable.Range(0, new[] { 1, 3, 14 }[round]).Select(_ => dice.Next(8) == 0 ? dice.Next(param.tilesPerFloor) : free[dice.Next(free.Count)]).Distinct().Select(i => new Address(param.TileIndexToSlot(i), param)).ToList();
          var clock = Stopwatch.StartNew();
          foreach (var m in mine.Data) m.Reset(30f);
          bool did = (bool)spread.Invoke(null, new object[] { board, mine.Data, from.Select(a => new BoardLocation(a)).ToList(), true, 30f });
          foreach (var a in from) mine.SetData(a, 0f);
          oursMs += clock.Elapsed.TotalMilliseconds; clock.Restart();
          foreach (var m in group.Data) m.Reset(30f);
          var search = (SearchContext<Board, BoardLocation, BoardLocation, Entity, List<BoardLocation>>)flood.Invoke(group, new object[] { true, param.tilesPerFloor * floors, 30f });
          search.source = new BoardLocation(from[0]); search.additionalSources = from.Count > 1 ? from.Skip(1).Select(a => new BoardLocation(a)) : null; search.Reset(); search.Execute();
          foreach (var a in from) group.SetData(a, 0f);
          gameMs += clock.Elapsed.TotalMilliseconds; floods++;
          if (fail == "steps" && round == 2) { mine.Data[0][from[0].ComputeTileIDFloor0()]++; }
          if (!did || !Same(group, from.Count + " units")) return false;
          foreach (var m in mine.Data) m.Reset(-1f);
          did = (bool)spread.Invoke(null, new object[] { board, mine.Data, new List<BoardLocation> { new BoardLocation(from[0]) }, false, float.MaxValue });
          one.Own(new BoardLocation(from[0]));
          if (!did || !Same(one, "one unit")) return false;
        }
        return true;
      }
      bool Step() {
        Lay();
        // as BlockedKnowledgeLayer does it
        for (int fl = 0; fl < floors; fl++) for (int y = 0; y < param.depthInTiles; y++) for (int x = 0; x < param.widthInTiles; x++) {
          int s = param.TileIndexToSlot(param.GetTileIndex(fl, x, y));
          blocked.Data[fl][x, y] = (pathing[s] & 1) != 0 ? 2 : (layer[s] & 64) != 0 ? 1 : 0;
        }
        update.Invoke(visibility, null);
        values += visibility.Data.Sum(m => (long)m.Size);
        return Walk();
      }
      partType.GetMethod("Reset", B).Invoke(null, null);
      if (!Step()) { Console.WriteLine("RESULT DIFFERENT"); return 1; }
      if (!Arrivals(ours, board, Path.GetFileNameWithoutExtension(file), new System.Random(3))) { Console.WriteLine("RESULT two arrivals on a tile"); return 1; }
      int seen = visibility.Data.Sum(m => m.Matrix.Count(v => v > 0)); double mean = visibility.Data.SelectMany(m => m.Matrix).Where(v => v > 0).DefaultIfEmpty(0).Average();
      string first = (string)lines.GetProperty("Told", B).GetValue(null);
      if (seen < 500) { Console.WriteLine("RESULT the board " + file + " is empty"); return 1; }
      Step(); // nothing has changed
      if (fail == "sight") { var cache = lines.GetField("_cache", B).GetValue(null); var cells = (int[])cache.GetType().GetField("_cells", B).GetValue(cache); int k = Array.FindIndex(cells, c => c > 0); cells[k]++; Step(); fail = ""; }
      var walls = things.Where(t => (t.Sight & 1) != 0).ToList(); var grounds = things.Where(t => (t.Layer & 1) != 0 && t.Slots[0] < param.slotsPerFloor).ToList();
      for (int i = 0; i < 24; i++) {
        switch (i % 4) {
          case 0: case 1: { var t = walls[dice.Next(walls.Count)]; t.Gone = !t.Gone; break; }                                          // shot to pieces, a door opened
          case 2: foreach (var t in walls.Where(t => t.Gone).Take(1)) t.Gone = false; break;                                              // a door closed
          case 3: if (i % 8 == 3) grounds[dice.Next(grounds.Count)].Gone = true;                                                       // a hole
                  else things.Add(new Thing { Pathing = 1, Layer = 64, Slots = new[] { param.TileIndexToSlot(dice.Next(param.tilesPerFloor)) } }); break; // a tile blocked
        }
        if (!Step()) { Console.WriteLine("RESULT DIFFERENT"); return 1; }
      }
      long different = Get("Sightlines", "Different");
      Console.WriteLine($"{Path.GetFileNameWithoutExtension(file)}: {seen} tiles, {mean:0} cells each; first: {first}");
      Console.WriteLine($"   after 25 more turns: {lines.GetProperty("Told", B).GetValue(null)}");
      if (different > 0 || Get("Sightlines", "Checked") < 26) { Console.WriteLine("RESULT DIFFERENT"); return 1; }
    }
    Console.WriteLine($"steps: {floods} times from up to 14 units, ours {oursMs / floods:0.00} ms each, the game {gameMs / floods:0.00}; {steps} values compared, none differs");
    if (!Hazard(ours, false)) { Console.WriteLine("RESULT DIFFERENT"); return 1; }
    if (Get("HazardWays", "Different") > 0 || Get("HazardWays", "Checked") < 10000) { Console.WriteLine("RESULT DIFFERENT, hazard"); return 1; }
    Console.WriteLine($"RESULT ok, {values} values of sight compared, none differs");
    return 0;
  }
}
