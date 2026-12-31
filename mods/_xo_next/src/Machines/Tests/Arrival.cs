using System; using System.Collections.Generic; using System.Diagnostics; using System.IO; using System.Linq; using System.Reflection; using System.Runtime.InteropServices; using System.Runtime.CompilerServices; using System.Runtime.Serialization;
using Artitas; using Common.Boards; using Common.Boards.System; using Common.Components; using Common.Mechanics.Factions; using HarmonyLib; using UnityEngine;
using Common.Boards.DataStructures.Linecast; using Xenonauts.GroundCombat; using Xenonauts.GroundCombat.Boards.Natures; using Xenonauts.GroundCombat.Components; using Xenonauts.GroundCombat.Systems;
// Started by run.py. The search is the mod's own, the board and the line of sight are the game's; world, units and the dropship are stand-ins.
static class T {
  const BindingFlags B = BindingFlags.Static | BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
  [DllImport("kernel32")] static extern IntPtr GetCurrentProcess(); [DllImport("kernel32")] static extern bool TerminateProcess(IntPtr p, uint c);
  delegate IntPtr Call(); static readonly Call nothing = () => IntPtr.Zero;
  static readonly GCHandle here = GCHandle.Alloc(Directory.GetCurrentDirectory().Replace('\\', '/'), GCHandleType.Pinned);
  static readonly Call folder = () => here.AddrOfPinnedObject() - RuntimeHelpers.OffsetToStringData;
  [DllImport("__Internal")] static extern void mono_add_internal_call(string n, IntPtr f);
  static Board board; static List<Entity> units; static HashSet<Address> ship; static World world; static Entity player;
  static readonly MethodInfo link = typeof(Slot).GetMethod("LinkEntity", B), unlink = typeof(Slot).GetMethod("UnlinkEntity", B);
  static bool GetBoard(ref Board __result) { __result = board; return false; }
  static bool GetWorld(ref World __result) { __result = world; return false; }
  static bool GetPlayer(ref Entity __result) { __result = player; return false; }
  static readonly Dictionary<Entity, HashSet<Address>> placed = new Dictionary<Entity, HashSet<Address>>(); // machines that stand already
  static bool Lift(Entity machine, ref HashSet<Address> __result) { __result = placed.TryGetValue(machine, out var tiles) ? tiles : null; if (tiles != null) foreach (var q in tiles) board.RemoveNature(q, Pathing.Occupied); return false; }
  static bool Lower(HashSet<Address> tiles) { if (tiles != null) foreach (var q in tiles) board.AddNature(q, Pathing.Occupied); return false; }
  static bool Units(ref IEnumerable<Entity> __result) { __result = units; return false; }
  static bool NoArea(ref HashSet<Address> __result) { __result = new HashSet<Address>(); return false; }
  static bool Ship(ref HashSet<Address> __result) { __result = ship; return false; }
  static bool Yes(ref bool __result) { __result = true; return false; }
  static bool Crush(ref bool __result) { __result = true; return false; }
  static bool Once(string site, Exception e) { Console.WriteLine("ERROR " + site + " " + e); return false; }
  static int Main(string[] a) { int c = 1; try { c = Go(a); } catch (Exception e) { Console.WriteLine("BROKEN " + e); } Console.Out.Flush(); TerminateProcess(GetCurrentProcess(), (uint)c); return c; }
  static int[] Read(BinaryReader r, int n) => Enumerable.Range(0, n).Select(_ => r.ReadInt32()).ToArray();
  static int Go(string[] a) {
    IntPtr f = Marshal.GetFunctionPointerForDelegate(nothing), d = Marshal.GetFunctionPointerForDelegate(folder);
    foreach (var file in Directory.GetFiles(a[0], "UnityEngine*.dll")) { Type[] ts; try { ts = Assembly.LoadFrom(file).GetTypes(); } catch (ReflectionTypeLoadException e) { ts = e.Types.Where(t => t != null).ToArray(); }
      foreach (var t in ts) foreach (var m in t.GetMethods(B | BindingFlags.DeclaredOnly)) if ((m.GetMethodImplementationFlags() & MethodImplAttributes.InternalCall) != 0) mono_add_internal_call(t.FullName.Replace('+', '/') + "::" + m.Name, t == typeof(Application) && m.Name.EndsWith("Path") ? d : f); }
    return Rest(a);
  }
  [MethodImpl(MethodImplOptions.NoInlining)] static int Rest(string[] a) {
    NatureIndexRegistry.Warmup();
    var ours = Assembly.LoadFrom(a[1]); var h = new Harmony("t"); HarmonyMethod P(string n) => new HarmonyMethod(typeof(T), n);
    var mac = ours.GetType("XoOverhaul.BigMachines.Machines", true); var arr = ours.GetType("XoOverhaul.BigMachines.ArrivalModule", true);
    h.Patch(AccessTools.PropertyGetter(mac, "Board"), prefix: P("GetBoard")); h.Patch(AccessTools.PropertyGetter(mac, "World"), prefix: P("GetWorld")); h.Patch(AccessTools.PropertyGetter(mac, "Player"), prefix: P("GetPlayer")); h.Patch(AccessTools.Method(mac, "Combatants"), prefix: P("Units"));
    h.Patch(AccessTools.Method(arr, "Area"), prefix: P("NoArea")); h.Patch(AccessTools.Method(arr, "Dropship"), prefix: P("Ship"));
    h.Patch(AccessTools.Method(typeof(GCCombatantMetaComponent), "CanCrush"), prefix: P("Crush"));
    h.Patch(AccessTools.Method(ours.GetType("XoOverhaul.Overhaul", true), "ErrorOnce"), prefix: P("Once"));
    foreach (var n in new[] { "IsMemberOfOnBoard", "IsMemberOfCombatants" }) h.Patch(AccessTools.DeclaredMethod(typeof(Entity), n), prefix: P("Yes"));
    var size = ours.GetType("XoOverhaul.BigMachines.SizeHooks", true); h.Patch(AccessTools.Method(size, "Lift"), prefix: P("Lift")); h.Patch(AccessTools.Method(size, "Lower"), prefix: P("Lower"));
    var better = arr.GetMethod("Better", B); int bad = 0, lines = 0;
    foreach (var file in a.Skip(2)) {
      int fl, w, dp; int[] path, logic, sight, men, foe, shp, spawn, tries;
      using (var r = new BinaryReader(File.OpenRead(file))) { fl = r.ReadInt32(); w = r.ReadInt32(); dp = r.ReadInt32(); int n = fl * w * dp; path = Read(r, n); logic = Read(r, n); sight = Read(r, n); men = Read(r, r.ReadInt32()); foe = Read(r, r.ReadInt32()); shp = Read(r, r.ReadInt32()); spawn = Read(r, r.ReadInt32()); tries = Read(r, r.ReadInt32()); }
      var param = new BoardParam(fl, w, dp, 0.5f, 1.5f); board = new Board(param); var saved = men; men = spawn.OrderBy(s => s).Take(16).ToArray();
      foreach (int s in saved) path[s] &= ~64; foreach (int s in men.Concat(foe)) path[s] |= 64;
      for (int s = 0; s < path.Length; s++) { var at = new Address(s, param); board.SetNature(at, (Pathing)path[s]); board.SetNature(at, (GameLogic)logic[s]); board.SetNature(at, (Sight)sight[s]); }
      ship = new HashSet<Address>(shp.Select(s => new Address(s, param)));
      world = (World)typeof(World).GetConstructors(B)[0].Invoke(new object[] { new WorldConfiguration() });
      var ss = (SightSystem)FormatterServices.GetUninitializedObject(typeof(SightSystem)); typeof(SightSystem).GetField("_los", B).SetValue(ss, new LineOfSight(new BoardProbe(board))); world.SystemsLookup[typeof(SightSystem)] = ss;
      Entity us = world.CreateEntity(), them = world.CreateEntity(); us.AddName("xenonauts"); them.AddName("alien");
      us.AddAlignment(new Dictionary<Entity, AlignmentComponent.Alignment> { [them] = AlignmentComponent.Alignment.Hostile }); them.AddAlignment(new Dictionary<Entity, AlignmentComponent.Alignment> { [us] = AlignmentComponent.Alignment.Hostile });
      player = us; Entity Unit(Entity side, int s) { var e = world.CreateEntity(); e.LinkToController(side); e.AddAddress(new Address(s, param)); e.AddHitPoints(0, 50, 50); e.AddLifeStatus(LifeStatusComponent.Status.Conscious); e.AddPathing(Pathing.Occupied); link.Invoke(board.GetSlot(s), new object[] { e }); return e; }
      units = men.Select(s => Unit(us, s)).Concat(foe.Select(s => Unit(them, s))).ToList();
      var foes = foe.Select(s => new Address(s, param)).ToList(); var los = ss.LineOfSight;
      Dictionary<int, int> Walk(Address from, bool doors) { // steps on foot, through shut doors or not, whoever stands there
        bool Open(int i, int j) { var q = new Address(from.floor, i, j, param); return q.isValid && (!board.IsAnySet(q, Pathing.Impassable) || doors && board.IsAnySet(q, Pathing.Interactable)); }
        var steps = new Dictionary<int, int> { [from.id] = 0 }; var open = new Queue<Address>(); open.Enqueue(from);
        while (open.Count > 0) { var q = open.Dequeue(); for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) {
          if (!Open(q.i + 2 * i, q.j + 2 * j) || !Open(q.i + i, q.j + j) || i != 0 && j != 0 && !(Open(q.i + i, q.j) && Open(q.i, q.j + j))) continue;
          var next = new Address(q.floor, q.i + 2 * i, q.j + 2 * j, param); if (steps.ContainsKey(next.id) || !board.IsAnySet(next, Pathing.Walkable)) continue; steps[next.id] = steps[q.id] + 1; open.Enqueue(next); } }
        return steps; }
      foreach (int s in tries) { placed.Clear(); for (int turn = 1; turn <= 3; turn++) { // three machines from the same place, one after the other
        var at = new Address(s, param); var mach = Unit(us, s); unlink.Invoke(board.GetSlot(s), new object[] { mach }); mach.AddName("M"); mach.AddGCCombatantMeta(default(GCCombatantMetaComponent.Type));
        var was = board.Get<Pathing>(at); board.SetNature(at, was & ~Pathing.Occupied);
        var c = Stopwatch.StartNew(); var args = new object[] { mach, at, placed.Keys.ToList(), null }; var got = (Address?)better.Invoke(null, args); double ms = c.Elapsed.TotalMilliseconds; board.SetNature(at, was);
        var to = got ?? at; var near = foes.Where(e => e.floor == to.floor).OrderBy(e => e.EuclidTileSqrDistanceTo(to)).Cast<Address?>().FirstOrDefault();
        var way = Walk(at, true); var free = Walk(at, false);
        bool Bad(int o) { for (int i = -o; i <= o; i++) for (int j = -o; j <= o; j++) { var q = new Address(to.floor, to.i + i, to.j + j, param); if (q.isValid && q.addressType != AddressType.Centre && board.IsAnySet(q, Pathing.Impassable)) return true; } return false; }
        bool Door() { for (int i = -3; i <= 3; i++) for (int j = -3; j <= 3; j++) { var q = new Address(to.floor, to.i + i, to.j + j, param); if (q.isValid && q.addressType != AddressType.Centre && board.IsAnySet(q, Pathing.Interactable)) return true; } return false; }
        bool seen = foes.Any(e => e.EuclidTileSqrDistanceTo(to) <= 400 && Enumerable.Range(-1, 3).Any(i => Enumerable.Range(-1, 3).Any(j => los.CanSee(e, new Address(to.floor, to.i + 2 * i, to.j + 2 * j, param)))));
        bool wrong = Bad(2) || turn == 1 && file.Contains("uoo_bridge") && (Door() || to.j / 2 <= 40 || to.EuclidTileDistanceTo(at) > 12 || seen && !file.Contains("+") || file.Contains("+live") && near.Value.EuclidTileDistanceTo(to) <= 3); lines++; if (wrong) bad++;
        Console.WriteLine($"{(wrong ? "WRONG " : "")}{Path.GetFileNameWithoutExtension(file)}|{at.i / 2},{at.j / 2}|{to.i / 2},{to.j / 2}|{to.EuclidTileDistanceTo(at):0.0}|{(near == null ? -1 : near.Value.EuclidTileDistanceTo(to)):0.0}|{(seen ? "seen" : "-")}|{(Bad(2) ? "WALL IN" : Door() ? "door" : Bad(3) ? "beside" : "-")}|{ms:0}|{(turn > 1 ? "#" + turn : "")}|{(way.TryGetValue(to.id, out int steps) ? steps : -1)}{(steps > 0 && !free.ContainsKey(to.id) ? "D" : "")}|{args[3]}");
        unlink.Invoke(board.GetSlot(s), new object[] { mach }); if (got == null) break;
        mach.AddAddress(to); var put = placed[mach] = new HashSet<Address>();
        for (int i = -2; i <= 2; i++) for (int j = -2; j <= 2; j++) { var q = new Address(to.floor, to.i + i, to.j + j, param); if (!board.IsAnySet(q, Pathing.Occupied)) { board.AddNature(q, Pathing.Occupied); put.Add(q); } } // nobody of the squad: he does not step aside
        } foreach (var q in placed.Values.SelectMany(p => p)) board.RemoveNature(q, Pathing.Occupied);
      }
    }
    Console.WriteLine(bad == 0 && lines > 0 ? $"RESULT ok, {lines} arrivals" : $"RESULT {bad} of {lines} arrivals are wrong");
    return bad == 0 ? 0 : 1;
  }
}
