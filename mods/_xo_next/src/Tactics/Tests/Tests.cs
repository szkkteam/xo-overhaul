using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using XoOverhaul.Tactics.Plan;

// Run:  cd mods/_xo_next/src/Tactics/Tests && dotnet run -c Release -- ../../../assembly/common/tactics.json
// Exit code 1 = a test failed. `fail` as second argument breaks a rule on purpose: the run must then report it.
internal static class Tests
{
    private static int _bad, _good, _id;
    private static Settings S;

    private static void Check(string what, bool ok) { if (ok) _good++; else { _bad++; Console.WriteLine("FAIL " + what); } }

    private static Unit U(int x, int y, string kind = "psyon.soldier", int floor = 0, float health = 50, float tu = 60, bool melee = false, string bound = null, bool seen = false, bool pinned = false) =>
        new Unit { Id = ++_id, Species = kind.Split('.')[0], Rank = kind.Split('.')[1], At = new Tile(x, y, floor), Health = health, HealthMax = 50, TimeUnits = tu, TimeUnitsMax = tu, Melee = melee, Bound = bound, Seen = seen, Pinned = pinned, Machine = kind.StartsWith("drone") };

    private static Enemy E(int x, int y, int age = 0) => new Enemy { Id = ++_id, At = new Tile(x, y), Age = age };

    private static List<Unit> L(params Unit[] u) => u.ToList();
    private static List<Enemy> N(params Enemy[] e) => e.ToList();

    private static bool Fits(List<Unit> u, List<Enemy> e, int round, PlanKind p, bool shotAt = false) =>
        Planner.Fitting(Groups.Build(u, S)[0], e, round, shotAt, false, S).ContainsKey(p);

    private static int Main(string[] a)
    {
        if (Environment.GetEnvironmentVariable("XO_ONLY") == "hunt") { Hunt.Run(a); return 0; }
        if (Environment.GetEnvironmentVariable("XO_ONLY") == "opening") return Openings.Run(a.Length > 1 && a[1] == "fail");
        S = Reader.Load(a[0]);
        bool fail = a.Length > 1 && a[1] == "fail";
        if (fail) S.MaxSize = 7;
        var released = new HashSet<PlanKind>(S.Active);
        Points(fail);
        S.Active = new HashSet<PlanKind>((PlanKind[])Enum.GetValues(typeof(PlanKind)));
        // In parts that can run beside each other: rules, maps, sides, missions. Nothing said = everything.
        string part = Environment.GetEnvironmentVariable("XO_ONLY"); bool Part(string p) => string.IsNullOrEmpty(part) || part == p;
        if (part == "speed") { Speed(); Fleeing(); }
        // The checks of the plans were written for the limits of 2.2.0 and keep them: what holds without the limits is in Free().
        var free = Reader.Load(a[0]); free.Active = S.Active; var limits = Limits(Reader.Load(a[0])); limits.Active = S.Active;
        if (Part("maps")) { Shows(fail); Strikes(fail); Runs(fail); Fires(fail); Speed(); S = limits; Third(fail); Fleeing(); S = free; }
        if (Part("sides")) Sides(fail);
        if (part == "bodies") Bodies();
        if (Part("rules")) { Free(fail); S = limits; if (fail) S.MaxSize = 7; Grouping(); Leaders(); Plans(); Course(); MoveFirst(fail); Sequence(); Flank(); Pair(); Beside(); Corners(); Bait(); Holding(fail); Rear(); Nearing(); Round(fail); Gathering(fail); Crowd(fail); Together(); Characters(); SharedTarget(); Hunters(); Intensity(fail); Waiting(); Rush(); Losses(); Fields(); UnderFire(); Sniper(); S.Active = released; Released(); Chosen(a[0], fail); }
        S.Active = released;
        if (Part("missions")) Missions(fail);
        Console.WriteLine($"{_good} checks passed, {_bad} failed");
        return _bad == 0 ? 0 : 1;
    }

    private static Settings Limits(Settings s) { (s.LinkTiles, s.MaxSize, s.OpeningRounds, s.Parties, s.Apart, s.RearRound, s.HoldRounds, s.Help, s.Careful, s.Together) = (11, 6, 2, 2, 3, 4, 3, false, false, false); return s; }

    // Order of 2026-12-29: no limits of ours, they plan together over longer distances, and know only what one of them has seen or heard.
    private static void Free(bool fail)
    {
        Land Plain() => new Land { Width = 120, Depth = 120, Line = (a, b) => true, Open = (a, b) => true, Steps = from => t => (int)from.To(t) };
        List<Unit> At(int x, int y, int n = 4) => Enumerable.Range(0, n).Select(i => U(x + i % 2 * 2, y + i / 2 * 2)).ToList();
        var active = S.Active; S.Active = new HashSet<PlanKind>(active.Where(p => p != PlanKind.Muster)); // not released: to gather first made it easier for the player
        int came = 0, all = 0, stayed = 0, many = 0;
        for (int seed = 0; seed < 60; seed++)
        {
            // Two groups fight, three more are 40 tiles and farther away, one of them inside its ship.
            var m = new Memory(); var dice = new Random(seed); var foes = N(E(60, 60), E(62, 60)); var land = Plain();
            var home = At(60, 104); foreach (var u in home) u.Home = true; var units = At(48, 60).Concat(At(72, 60)).Concat(At(14, 60)).Concat(At(106, 60)).Concat(home).ToList();
            Planner.Plan(units, foes, 2, m, S, dice, land); var ds = Planner.Plan(units, foes, 3, m, S, dice, land);
            foreach (var d in ds.Where(d => d.Nearest > Planner.FAR)) if (d.AtHome || d.Group.Members[0].Home) stayed += d.Plan == PlanKind.HoldQuiet || d.Plan == null ? 1 : 0; else { all++; if (d.Plan == PlanKind.Search || d.Plan == PlanKind.StrikeRear) came++; }
            many = Math.Max(many, ds.Count(d => d.Plan != null && d.Plan != PlanKind.HoldQuiet));
        }
        Check($"who is far off comes to help ({came} of {all})", all >= 100 && came >= all * 0.95);
        Check($"a crew inside its ship stays ({stayed} of 60)", stayed == 60);
        Check($"four groups in the fight at the same time ({many})", many >= 4);

        int heard = 0, blind = 0, early = 0;
        for (int seed = 0; seed < 40; seed++)
        {
            var m = new Memory(); var dice = new Random(seed); var a = At(20, 60); var b = At(70, 60); var units = a.Concat(b).ToList();
            Planner.Plan(units, N(), 1, m, S, dice, Plain()); var calm = Planner.Plan(units, N(), 2, m, S, dice, Plain()); if (calm.Any(d => d.Plan == PlanKind.Search)) blind++;
            units.Remove(a[0]); var ds = Planner.Plan(units, N(), 3, m, S, dice, Plain());
            if (ds.Any(d => d.Group.Members.Any(b.Contains) && d.Plan == PlanKind.Search && d.Anchor is Tile t && t.To(new Tile(20, 60)) < 6)) heard++;
            var n = new Memory(); if (Planner.Plan(At(20, 60).Concat(At(70, 60)).ToList(), N(E(110, 60)), 1, n, S, dice, Plain()).Any(d => d.Advance)) early++;
        }
        Check($"one has fallen and nobody is seen: the others go to where he stood ({heard} of 40)", heard >= 38);
        Check($"nothing seen and nothing heard: nobody goes for an enemy ({blind})", blind == (fail ? 1 : 0));
        Check($"in the first round nobody advances ({early})", early == 0);

        S.Active = active;
        // Who shoots from where he is comes before who moves, in all groups; without the switch group after group.
        var d1 = new Decision { Group = new Group { Number = 1 } }; var d2 = new Decision { Group = new Group { Number = 2 } }; var goes = new Order { Role = Role.Flanker, Turn = 1 }; var pins = new Order { Role = Role.Pinner, Turn = 5 };
        Check("the pinner of the second group before the flanker of the first", Rules.Place(d2, pins, S).CompareTo(Rules.Place(d1, goes, S)) < 0 && Rules.Place(d2, pins, Limits(Reader.Load(Environment.GetCommandLineArgs()[1]))).CompareTo((1, 1)) > 0);
        Decision P(PlanKind k, bool going = false, bool out_ = false) => new Decision { Group = new Group { Number = 1 }, Plan = k, Going = going, Outgunned = out_ };
        Check("smoke to run away, not over men who are held down, not twice on one place", Rules.Smoke(P(PlanKind.FallBack), pins, false, false) > 1 && Rules.Smoke(P(PlanKind.PinAndFlank), pins, false, false) == 0 && Rules.Smoke(P(PlanKind.Poke), pins, true, false) == 0 && Rules.Smoke(P(PlanKind.FallBack), pins, false, true) == 0 && Rules.Smoke(null, null, false, false) == 0);
        Check("smoke before a rush, and for a way in the view of many", Rules.Smoke(P(PlanKind.GatherAndRush, true), goes, false, false) > 1 && Rules.Smoke(P(PlanKind.GatherAndRush), goes, false, false) == 0 && Rules.Smoke(P(PlanKind.Search, false, true), goes, false, false) > 1);
        Check("a flash before the others come in, none for who is down", Rules.Flash(P(PlanKind.PinAndFlank), pins, false) > 1 && Rules.Flash(P(PlanKind.PinAndFlank), goes, false) == 1 && Rules.Flash(P(PlanKind.PinAndFlank), pins, true) < 0.2f);
        Check("the numbers of tactics.json", S.Help && S.Careful && S.Together && S.Parties == 99 && S.Apart == 0 && S.RearRound == 2 && S.OpeningRounds == 1);
    }

    private static void Grouping()
    {
        Check("11 tiles link", Groups.Build(L(U(0, 0), U(11, 0)), S).Count == 1);
        Check("12 tiles do not", Groups.Build(L(U(0, 0), U(12, 0)), S).Count == 0);
        Check("a chain of two links is one group", Groups.Build(L(U(0, 0), U(10, 0), U(20, 0)), S).Single().Members.Count == 3);
        Check("a longer one is not", Groups.Build(L(U(0, 0), U(10, 0), U(20, 0), U(30, 0)), S).Count == 2);
        // the live game, s10_4_plans round 2: #105 got two men more than 20 tiles away
        var far = Groups.Build(L(U(35, 28, "psyon.alpha"), U(37, 32, "psyon.alpha"), U(37, 42), U(42, 38), U(41, 45, "psyon.leader"), U(46, 50), U(49, 45)), S);
        Check("leaders side by side do not get far men", far.Count == 2 && far.All(g => g.Members.All(a => g.Members.All(b => a.At.To(b.At) <= 16))));
        Check("next floor, 4 tiles", Groups.Build(L(U(0, 0), U(4, 0, floor: 1)), S).Count == 1);
        Check("next floor, 5 tiles", Groups.Build(L(U(0, 0), U(5, 0, floor: 1)), S).Count == 0);
        Check("two floors apart", Groups.Build(L(U(0, 0), U(0, 0, floor: 2)), S).Count == 0);
        Check("bound ones stay out", Groups.Build(L(U(0, 0), U(1, 0), U(2, 0, bound: "task")), S).Single().Members.Count == 2);
        Check("a bound one is no bridge", Groups.Build(L(U(0, 0), U(10, 0, bound: "task"), U(20, 0)), S).Count == 0);
        Check("reapers stay alone", Groups.Build(L(U(0, 0, "reaper.reaper"), U(1, 0, "reaper.reaper")), S).Count == 0);
        for (int n = 2; n <= 44; n++)
        {
            var units = Enumerable.Range(0, n).Select(i => U(i % 7 * 2, i / 7 * 2)).ToList();
            var g = Groups.Build(units, S);
            Check($"{n} together: sizes {string.Join(",", g.Select(x => x.Members.Count))}", g.All(x => x.Members.Count >= 2 && x.Members.Count <= 6) && g.Sum(x => x.Members.Count) == n && g.SelectMany(x => x.Members).Distinct().Count() == n && g.All(x => x.Members.Contains(x.Leader)));
        }
    }

    private static void Leaders()
    {
        Check("rank leads", Groups.Build(L(U(0, 0), U(1, 0, "psyon.leader"), U(2, 0, "psyon.elite")), S)[0].Leader.Rank == "leader");
        Check("then health", Groups.Build(L(U(0, 0, health: 10), U(1, 0, health: 40)), S)[0].Leader.Health == 40);
        Check("no machine over the living", Groups.Build(L(U(0, 0, "drone.general"), U(1, 0, "psyon.noncom")), S)[0].Leader.Rank == "noncom");
        var big = Enumerable.Range(0, 10).Select(i => U(i, 0)).Concat(new[] { U(0, 1, "psyon.leader"), U(9, 1, "psyon.officer") }).ToList();
        Check("the highest rank leads each part", Groups.Build(big, S).All(g => g.Leader == Groups.ByCommand(g.Members, S).First()));
        for (int seed = 0; seed < 300; seed++)
        {
            var r = new Random(seed); var units = Enumerable.Range(0, 30).Select(i => U(r.Next(50), r.Next(50))).ToList(); var groups = Groups.Build(units, S);
            var single = units.Where(u => !groups.Any(g => g.Members.Contains(u))).ToList();
            Check("near enough together, nobody left beside a neighbour", groups.All(g => g.Members.Count <= 6 && g.Members.All(a => g.Members.All(b => a.At.To(b.At) <= 2 * S.LinkTiles)))
                && single.All(u => units.All(v => v == u || u.At.To(v.At) > S.LinkTiles || groups.Any(g => g.Members.Count == 2 && g.Members.Contains(v)))));
        }
    }

    private static void Plans()
    {
        var three = L(U(0, 0), U(1, 0), U(2, 0));
        Check("nobody known: hold", Fits(three, N(), 5, PlanKind.HoldQuiet) && !Fits(three, N(), 5, PlanKind.Poke));
        Check("old news: hold", Fits(three, N(E(10, 0, 2)), 5, PlanKind.HoldQuiet));
        Check("three may flank", Fits(three, N(E(10, 0)), 1, PlanKind.PinAndFlank));
        Check("two may not without a shot", !Fits(L(U(0, 0), U(1, 0)), N(E(10, 0)), 5, PlanKind.PinAndFlank));
        Check("no rush in round 2", !Fits(three, N(E(10, 0)), 2, PlanKind.GatherAndRush));
        Check("unless shot at", Fits(three, N(E(10, 0)), 2, PlanKind.GatherAndRush, shotAt: true));
        Check("rush in round 3", Fits(three, N(E(10, 0), E(11, 0)), 3, PlanKind.GatherAndRush));
        Check("not 3 against 3", !Fits(three, N(E(10, 0), E(11, 0), E(12, 0)), 3, PlanKind.GatherAndRush));
        Check("rear not in the first three rounds, not even when shot at", !Fits(three, N(E(30, 0, 1)), 3, PlanKind.StrikeRear) && !Fits(three, N(E(30, 0, 1)), 2, PlanKind.StrikeRear, shotAt: true) && !Fits(three, N(E(30, 0, 1)), 1, PlanKind.StrikeRear));
        Check("rear when out of contact", Fits(three, N(E(30, 0, 1)), 4, PlanKind.StrikeRear) && !Fits(three, N(E(8, 0)), 4, PlanKind.StrikeRear));
        Check("no bait when two are seen, one seen is the bait", !Fits(L(U(0, 0, seen: true), U(1, 0, seen: true), U(2, 0)), N(E(10, 0)), 3, PlanKind.BaitAndAmbush) && Fits(L(U(0, 0, seen: true), U(1, 0)), N(E(10, 0)), 3, PlanKind.BaitAndAmbush));
        var lost = Planner.Fitting(Groups.Build(three, S)[0], N(E(10, 0)), 5, true, true, S).Keys.ToList();
        Check("leader lost: hold or fall back only", lost.Count == 2 && lost.Contains(PlanKind.HoldQuiet) && lost.Contains(PlanKind.FallBack));
        Check("character: species.rank wins", S.Likes(U(0, 0, "psyon.engineer"), PlanKind.GatherAndRush) == 0 && S.Likes(U(0, 0, "psyon.elite"), PlanKind.GatherAndRush) > 0);
    }

    private static void Course()
    {
        var units = Enumerable.Range(0, 12).Select(i => U(i % 4 * 2, i / 4 * 2, i % 3 == 0 ? "sebillian.warrior" : "psyon.soldier")).ToList();
        var foes = N(E(14, 0), E(15, 2, 1));
        string Run(int seed) => string.Join(" ", Planner.Plan(units, foes, 4, new Memory(), S, new Random(seed)).Select(d => $"{d.Plan}:{string.Join(",", d.Orders.Select(o => o.Role))}"));
        Check("same seed, same plans", Run(7) == Run(7));
        Check("other seeds, other plans", Enumerable.Range(0, 20).Select(Run).Distinct().Count() > 3);
        for (int seed = 0; seed < 200; seed++)
            foreach (var d in Planner.Plan(units, foes, 4, new Memory(), S, new Random(seed)).Where(d => d.Plan != null))
            {
                Check("everybody has one role", d.Orders.Select(o => o.Unit).Distinct().Count() == d.Group.Members.Count);
                if (d.Plan == PlanKind.PinAndFlank) Check("flankers last", d.Orders.Last().Role == Role.Flanker && d.Orders.First().Role == Role.Pinner);
                if (d.Plan == PlanKind.BaitAndAmbush) Check("one bait, last", d.Orders.Count(o => o.Role == Role.Bait) == 1 && d.Orders.Last().Role == Role.Bait);
            }
        // a plan is kept, and the death of the leader ends it
        var g = L(U(0, 0, "psyon.leader"), U(1, 0), U(2, 0), U(3, 0));
        var m = new Memory();
        var dice = new Random(1);
        S.Patrol = 0;
        var first = Planner.Plan(g, N(), 5, m, S, dice)[0];
        var second = Planner.Plan(g, N(), 6, m, S, dice)[0];
        Check("kept", second.Plan == first.Plan && second.Rounds == 2);
        var other = new Memory();
        Check("nobody waits longer than three rounds, then they patrol until something happens", string.Join("", Enumerable.Range(5, 9).Select(r => Planner.Plan(g, N(), r, other, S, dice)[0].Rounds)) == "123000000");
        S.Patrol = 1;
        int waits = Enumerable.Range(0, 400).Count(i => Planner.Plan(g, N(), 5, new Memory(), S, new Random(i))[0].Plan == PlanKind.HoldQuiet);
        Check($"nobody known: some wait, some patrol ({waits} of 400)", waits > 100 && waits < 320);
        var hunters = L(U(0, 0), U(1, 0), U(2, 0)); hunters[1].Searching = true;
        Check("who searches our base never waits or goes away", !Fits(hunters, N(), 5, PlanKind.HoldQuiet) && !Fits(hunters, N(E(30, 0, 1)), 5, PlanKind.StrikeRear) && Fits(hunters, N(E(10, 0)), 5, PlanKind.PinAndFlank));
        g.RemoveAt(0);
        var third = Planner.Plan(g, N(E(12, 0)), 7, m, S, dice)[0];
        Check("leader dead: hold or fall back", third.Plan == PlanKind.HoldQuiet || third.Plan == PlanKind.FallBack);
        var prey = N(E(6, 0), E(7, 0)); foreach (var e in prey) e.Harmless = true;
        Check("only civilians: no plan", Planner.Plan(units, prey, 5, new Memory(), S, dice).All(d => d.Plan == null));
        Check("civilians are no strength", Enumerable.Range(0, 50).SelectMany(i => Planner.Plan(units, foes.Concat(prey).ToList(), 5, new Memory(), S, new Random(i))).All(d => d.Plan != null));
        // a pinned one never flanks, baits or runs
        for (int seed = 0; seed < 100; seed++)
            foreach (var d in Planner.Plan(L(U(0, 0, pinned: true), U(1, 0), U(2, 0), U(3, 0)), foes, 4, new Memory(), S, new Random(seed)))
                Check("pinned: watches, pins or hides", d.Orders.Where(o => o.Unit.Pinned).All(o => o.Role == Role.Watcher || o.Role == Role.Pinner || o.Role == Role.Hidden));
    }

    private static Decision D(PlanKind p, Role role, Unit u, Tile? anchor, int rounds = 1, Tile? from = null) =>
        new Decision { Plan = p, Rounds = rounds, Anchor = anchor, Base = from ?? u.At, Orders = { new Order { Unit = u, Role = role } } };

    private static float P(Decision d, bool attack, int x, int y, int seen = 0, float cover = 0, bool shot = false, bool hazard = false) =>
        Bias.Of(d, d.Orders[0], attack, new Spot { At = new Tile(x, y), Seen = seen, Cover = cover, Shot = shot, Hazard = hazard }, S);

    private static Stage Stage() => new Stage { Show = new HashSet<Tile> { new Tile(3, 0) }, Back = new Dictionary<Tile, int> { [new Tile(1, 0)] = 0, [new Tile(2, 0)] = 3, [new Tile(3, 0)] = 6 } };

    // The points themselves: never over the cap, never on a hazard, never for a bound one, and in the right direction.
    private static void Points(bool fail)
    {
        if (fail) S.CapAttack = 25;
        Check("caps as agreed: 10 and 20", S.CapAttack == 10 && S.CapFlank == 10 && S.CapRetreat == 20);
        var r = new Random(5);
        var roles = (Role[])Enum.GetValues(typeof(Role));
        bool over = false, hazard = false, bound = false, none = false, any = false;
        for (int i = 0; i < 200000; i++)
        {
            var u = U(r.Next(60), r.Next(60), bound: i % 10 == 0 ? "task" : null);
            var d = D(PlanKind.Poke, roles[r.Next(roles.Length)], u, i % 7 == 0 ? (Tile?)null : new Tile(r.Next(60), r.Next(60)), r.Next(1, 4), new Tile(r.Next(60), r.Next(60)));
            bool attack = r.Next(2) == 0, burns = r.Next(4) == 0;
            if (i % 11 == 0) d.Plan = null;
            float p = P(d, attack, r.Next(60), r.Next(60), r.Next(5), (float)r.NextDouble(), r.Next(2) == 0, burns);
            over |= float.IsNaN(p) || p < 0 || p > (attack ? 10.001f : 20.001f);
            hazard |= burns && p != 0; bound |= u.Bound != null && p != 0; none |= d.Plan == null && p != 0; any |= p > 0;
        }
        Check("0 to the cap", !over); Check("nothing on a hazard", !hazard); Check("nothing for a bound one", !bound); Check("nothing without a plan", !none); Check("but something", any);
        S.Intensity = 0; Check("intensity 0 = the game alone", P(D(PlanKind.Poke, Role.Shooter, U(0, 0), null), false, 1, 0) == 0); S.Intensity = 1;

        var man = U(0, 0); var foe = new Tile(20, 0);
        var poke = D(PlanKind.Poke, Role.Shooter, man, foe);
        Check("poke: shoots as the game does", P(poke, true, 3, 0, 1, 1, true) == 0);
        Check("poke: then out of sight, cover or not", P(poke, false, 3, 0) == 20 && P(poke, false, 3, 0, 1, 1) == 0);
        var hold = D(PlanKind.HoldQuiet, Role.Watcher, man, null);
        Check("hold: near, not far", P(hold, false, 3, 0) > P(hold, false, 11, 0) && P(hold, false, 13, 0) == 0 && P(hold, false, 3, 0, 1) == 0);
        Check("hold: from the second round on he stays", P(D(PlanKind.HoldQuiet, Role.Watcher, man, null, 2), false, 0, 0) == 20 && P(D(PlanKind.HoldQuiet, Role.Watcher, man, null, 2), false, 1, 0, 0, 1) < 20);
        var flank = D(PlanKind.PinAndFlank, Role.Flanker, U(8, 3), foe, 1, new Tile(8, 0));
        Check("flank: beside or behind, not in front", P(flank, true, 20, 10) > P(flank, true, 12, 2) + 3 && P(flank, true, 28, 0) >= P(flank, true, 20, 10));
        var pin = D(PlanKind.PinAndFlank, Role.Pinner, man, foe);
        Check("pin: where he can shoot, in cover", P(pin, true, 1, 0, 1, 1, true) > P(pin, true, 2, 0, 1, 0, true) && P(pin, true, 2, 0, 1, 1) == 0);
        Check("pin: keeps an eye on them", P(pin, false, 1, 0, 1, 1) > P(pin, false, 1, 0, 0, 1));
        var gather = D(PlanKind.GatherAndRush, Role.Gatherer, man, foe);
        Check("gather: nearer, but unseen", P(gather, false, 8, 0) > P(gather, false, 0, 0) && P(gather, false, 8, 0, 1) == 0);
        var rush = D(PlanKind.GatherAndRush, Role.Rusher, man, foe);
        Check("rush: the nearer the better", P(rush, true, 15, 0, 3) > P(rush, true, 5, 0) && P(rush, true, 0, 0) == 0);
        var bait = D(PlanKind.BaitAndAmbush, Role.Bait, man, foe);
        bait.Stage = Stage();
        Check("bait: shows himself from afar, near his hiding place, to two at most", P(bait, false, 3, 0, 1) > 20 + 9 && P(bait, true, 3, 0, 1, 1) == S.CapBait && P(bait, false, 2, 0, 1) == 0 && P(bait, false, 1, 0) == 0);
        bait.Orders[0].Shown = true;
        Check("then he is gone, whatever the game wants", P(bait, false, 3, 0, 1) == 0 && P(bait, true, 1, 0) > 20 + 9 && P(bait, true, 3, 0, 1, 0, true) == 0);
        // Live, s10_9_bait with 1.17.8: no tile passed every test, so the game alone chose, and he stood in the open.
        Check("a grenade over the wall is no reason not to hide there", P(bait, false, 1, 0, 0, 0, true) > P(bait, false, -5, 0) + 5);
        bait.Men.Add(foe);
        Check("no such place: where nobody looks now, else cover farther from them", P(bait, false, -5, 0) > P(bait, false, -5, 0, 1, 1) && P(bait, false, -5, 0, 1, 1) > P(bait, false, 5, 0, 1, 1) && P(bait, false, -5, 0, 1, 1) > 0);
        var hidden = D(PlanKind.BaitAndAmbush, Role.Hidden, man, foe);
        Check("hidden: stays out of sight", P(hidden, true, 1, 0) > 0 && P(hidden, true, 1, 0, 1) == 0);
        var away = D(PlanKind.FallBack, Role.Runner, man, new Tile(-20, 0));
        bool Fires(bool flees) { away.Orders[0].Flees = flees; return !Rules.HoldsFire(away, away.Orders[0], man.At, new[] { new Tile(man.At.X + 3, man.At.Y) }, true, S); }
        Check("fall back: hit and with a man beside him he goes, without a way out he shoots", !Fires(true) && Fires(false)); away.Orders[0].Flees = false;
        Check("fall back: towards the others, unseen first", P(away, false, -10, 0) > P(away, false, 0, 0) && P(away, false, -5, 0) > P(away, false, -10, 0, 1));
        var raid = D(PlanKind.StrikeRear, Role.Raider, man, foe);
        raid.Goal = new Tile(foe.X + 12, foe.Y); raid.Side = Bias.SideOf(foe, raid.Goal.Value, new Tile(5, 12));
        Check("rear: round them, unseen", P(raid, false, 5, 12) > P(raid, false, 8, 0) && P(raid, false, 5, 12, 1) == 0);
    }

    // Who may walk although he could shoot from here.
    private static void MoveFirst(bool fail)
    {
        var foe = new Tile(20, 20); var at = new Tile(10, 20);
        bool Goes(Role role, int x, int y, int seen = 0, bool shot = false, bool hazard = false, string bound = null, bool wasSeen = false, float tu = 60)
        {
            var u = U(at.X, at.Y, bound: bound, seen: wasSeen, tu: tu);
            var d = D(role == Role.Flanker ? PlanKind.PinAndFlank : role == Role.Bait ? PlanKind.BaitAndAmbush : PlanKind.GatherAndRush, role, u, foe, 1, at);
            d.Orders[0].Shown = wasSeen;
            if (role == Role.Bait) d.Stage = new Stage { Show = new HashSet<Tile> { new Tile(9, 20) }, Back = new Dictionary<Tile, int> { [at] = 0, [new Tile(9, 20)] = 3 } };
            var goal = new Spot { At = new Tile(x, y), Seen = seen, Shot = shot, Hazard = hazard };
            float here = Bias.Of(d, d.Orders[0], true, new Spot { At = at, Seen = role == Role.Bait && !wasSeen ? 0 : 1, Shot = true }, S);
            return Rules.WorthTheWay(d, d.Orders[0], at, goal, Bias.Of(d, d.Orders[0], true, goal, S), here);
        }
        Check("flanker: to the side, where he can shoot", Goes(Role.Flanker, 20, 12, 1, true));
        Check("flanker: to the side, unseen, to shoot next turn", Goes(Role.Flanker, 20, 10));
        Check("flanker: seen there and near enough", Goes(Role.Flanker, 16, 12, 1));
        Check("flanker: not for a tile beside him", !Goes(Role.Flanker, 10, 21, 1, true) && !Goes(Role.Flanker, 12, 20, 1, true));
        Check("flanker: not far away", !Goes(Role.Flanker, 20, 45) && !Goes(Role.Flanker, 20, 45, 1));
        Check("flanker: not a little further round without a shot", !Goes(Role.Flanker, 12, 15));
        Check("gatherer: nearer and unseen", Goes(Role.Gatherer, 14, 20) && !Goes(Role.Gatherer, 14, 20, 1) && !Goes(Role.Gatherer, 8, 20));
        Check("rusher: nearer, and in reach next turn", Goes(Role.Rusher, 15, 20, 2) && !Goes(Role.Rusher, 9, 20, 2, true) && !Goes(Role.Rusher, 12, 20, 2, tu: 20) && Goes(Role.Rusher, 12, 20, 2, true, tu: 20));
        Check("bait: shows himself once", Goes(Role.Bait, 9, 20, 1) && !Goes(Role.Bait, 8, 20, 1) && !Goes(Role.Bait, 9, 20, 1, wasSeen: true));
        Check("never through fire, never a bound one", !Goes(Role.Flanker, 20, 12, 1, true, hazard: true) && !Goes(Role.Flanker, 20, 12, 1, true, bound: "task"));
        bool others = false;
        var r = new Random(11);
        for (int i = 0; i < 20000; i++) foreach (var role in new[] { Role.Watcher, Role.Shooter, Role.Pinner, Role.Hidden, Role.Runner, Role.Raider }) others |= Goes(role, r.Next(40), r.Next(40), r.Next(3), r.Next(2) == 0);
        Check("everybody else keeps the game's rule", !others);

        if (fail) S.KeepShot = 0;
        Check("chance: one shot, one hit", Math.Abs(Rules.KillChance(0.7f, 1, 50, 50) - 0.7f) < 1e-4);
        Check("chance: one of three", Math.Abs(Rules.KillChance(0.5f, 3, 60, 50) - 0.875f) < 1e-4);
        Check("chance: two of three", Math.Abs(Rules.KillChance(0.5f, 3, 30, 50) - 0.5f) < 1e-4);
        Check("chance: three of three", Math.Abs(Rules.KillChance(0.5f, 3, 20, 50) - 0.125f) < 1e-4);
        Check("chance: never enough", Rules.KillChance(1, 3, 10, 50) == 0 && Rules.KillChance(0.9f, 5, 0, 50) == 0);
        Check("chance: a sure thing", Rules.KillChance(1, 1, 60, 50) == 1);
        // against dice
        for (int k = 0; k < 40; k++)
        {
            float p = (float)r.NextDouble(); int shots = r.Next(1, 9), damage = r.Next(5, 60), health = r.Next(10, 100), down = 0;
            for (int i = 0; i < 20000; i++) { int hits = 0; for (int j = 0; j < shots; j++) if (r.NextDouble() < p) hits++; if (hits * damage >= health) down++; }
            Check($"chance {p:0.00} x {shots}, {damage} against {health}", Math.Abs(down / 20000f - Rules.KillChance(p, shots, damage, health)) < 0.02f);
        }
        Check("a likely kill is never passed up: the limit is between a coin and a sure thing", S.KeepShot >= 0.5f && S.KeepShot <= 0.7f);
    }

    private static void Sequence()
    {
        (int, int)? None() => null;
        string Row(string game, Func<char, (int, int)?> place) => new string(Rules.Sequence(game, place).ToArray());
        Check("nobody has a plan: the game's order", Row("abcdef", c => None()) == "abcdef");
        Check("within the group only, on its own places", Row("abcdef", c => c == 'a' ? (1, 3) : c == 'd' ? (1, 1) : c == 'f' ? (1, 2) : None()) == "dbcfea");
        Check("two groups", Row("abcd", c => c == 'a' ? (1, 2) : c == 'c' ? (1, 1) : c == 'b' ? (2, 2) : (2, 1)) == "cdab");
        var r = new Random(4);
        for (int i = 0; i < 200; i++)
        {
            var units = Enumerable.Range(0, 20).ToList(); var place = units.ToDictionary(u => u, u => r.Next(3) == 0 ? None() : (r.Next(4), r.Next(100)));
            var row = Rules.Sequence(units, u => place[u]);
            Check("everybody once, strangers stay, groups in order", row.OrderBy(u => u).SequenceEqual(units) && units.All(u => place[u] != null || row[u] == u)
                && Enumerable.Range(0, 4).All(g => { var turns = row.Where(u => place[u]?.Item1 == g).Select(u => place[u].Value.Item2).ToList(); return turns.SequenceEqual(turns.OrderBy(t => t)); }));
            // asked again after some have fallen: the rest keeps its order
            var left = units.Where(u => u % 3 != 0).ToList();
            Check("the same order without the fallen", Enumerable.Range(0, 4).All(g => Rules.Sequence(left, u => place[u]).Where(u => place[u]?.Item1 == g).SequenceEqual(row.Where(u => u % 3 != 0 && place[u]?.Item1 == g))));
        }
    }

    // One flank over several rounds.
    private static void Flank()
    {
        var active = S.Active;
        S.Active = new HashSet<PlanKind> { PlanKind.PinAndFlank, PlanKind.Poke };
        List<Unit> Four() => L(U(0, 0, "psyon.leader"), U(2, 0), U(0, 2), U(2, 2, tu: 90));
        var u = Four(); var foes = N(E(14, 0), E(15, 2), E(16, 4), E(14, 5));
        int seed = Enumerable.Range(0, 100).First(i => Planner.Plan(u, foes, 3, new Memory(), S, new Random(i))[0].Plan == PlanKind.PinAndFlank);
        Decision Next(Memory m, int round) => Planner.Plan(u, foes, round, m, S, new Random(seed)).FirstOrDefault(d => d.Group.Members.Count > 1);
        var memory = new Memory();
        var first = Next(memory, 3);
        var flanker = first.Orders.Last();
        Check("the fastest goes round, last", flanker.Role == Role.Flanker && flanker.Unit == u[3] && first.Orders.Take(3).All(o => o.Role == Role.Pinner));
        int target = first.Target;
        u[3].At = new Tile(14, 14); foes.Add(E(3, 9)); // far from the others by now, and another man is nearer
        var second = Next(memory, 4);
        Check("on his way he still belongs to them, and the man stays the same", second.Plan == PlanKind.PinAndFlank && second.Rounds == 2 && second.Group.Members.Count == 4 && second.Orders.Last().Unit == u[3] && second.Target == target);
        u[3].Pinned = true;
        var third = Next(memory, 5);
        Check("flanker pinned: poke", third.Plan == PlanKind.Poke && third.Why == "the flank failed");
        u = Four(); u[3].Beacon = true;
        for (int i = 0; i < 60; i++) foreach (var d in Planner.Plan(u, foes, 3, new Memory(), S, new Random(i)))
            Check("no flank with a beacon in the hand", d.Orders.Single(o => o.Unit == u[3]).Role != Role.Flanker);
        S.CapFlank = 18;
        Check("a cap of their own", P(first, true, 14, 14, 0) <= 18 && Bias.Of(first, first.Orders.Last(), true, new Spot { At = new Tile(target == foes[0].Id ? 14 : 16, 12), Shot = true, Seen = 1 }, S) > 10
            && P(D(PlanKind.PinAndFlank, Role.Pinner, u[0], foes[0].At), true, 5, 0, 1, 1, true) == 10);
        S.CapFlank = 10;
        Check("rehearsal", Rehearsal.Run(S) > 10);
        u = Four(); memory = new Memory(); Next(memory, 3); u.RemoveAt(3);
        Check("flanker dead: poke", Next(memory, 4).Plan == PlanKind.Poke);
        u = L(U(0, 0), U(1, 0), U(2, 0, "psyon.engineer", tu: 99));
        for (int i = 0; i < 60; i++) foreach (var d in Planner.Plan(u, foes, 3, new Memory(), S, new Random(i)))
            Check("the Caller shows himself in no role", d.Plan == null || d.Orders.Single(o => o.Unit == u[2]).Role == Role.Watcher);
        S.Active = active;
    }

    // Two: one pins, one goes round, but only while the one who stays has the man before him.
    private static void Pair()
    {
        var active = S.Active;
        S.Active = new HashSet<PlanKind> { PlanKind.PinAndFlank, PlanKind.Poke, PlanKind.HoldQuiet, PlanKind.GatherAndRush };
        var foes = N(E(10, 0), E(12, 6), E(13, 1, 1)); int asked = 0;
        Func<int, bool> Hits(params Enemy[] e) => id => { asked++; return e.Any(x => x.Id == id); };
        List<Unit> Two(Func<int, bool> a, Func<int, bool> b, string kind = "psyon.soldier") { var l = L(U(0, 0), U(2, 0, kind, tu: 90)); l[0].Reaches = a; l[1].Reaches = b; return l; }
        Decision Draw(List<Unit> u, Memory m, int round, int seed) => Planner.Plan(u, foes, round, m, S, new Random(seed)).Single();
        bool Ever(List<Unit> u) => Enumerable.Range(0, 60).Any(i => Draw(u, new Memory(), 5, i).Plan == PlanKind.PinAndFlank);
        Check("two may, when one has a shot", Fits(Two(Hits(foes[0]), Hits()), foes, 5, PlanKind.PinAndFlank));
        Check("not at a man seen a round ago", !Fits(Two(Hits(foes[2]), Hits(foes[2])), foes, 5, PlanKind.PinAndFlank));
        var pinned = Two(Hits(foes[0]), Hits()); pinned[0].Pinned = true;
        Check("not when he is pinned himself", !Ever(pinned));
        Check("not when the one who could go never shows himself", !Ever(Two(Hits(foes[0]), Hits(), "psyon.engineer")));
        var melee = Two(Hits(foes[0]), Hits()); melee[1].Melee = true;
        Check("nor a melee one", !Ever(melee));
        int plans = 0;
        for (int i = 0; i < 60; i++)
        {
            // the fast one has the shot: he stays, the slow one goes
            var u = Two(Hits(), Hits(foes[1])); var m = new Memory(); var d = Draw(u, m, 5, i);
            if (d.Plan != PlanKind.PinAndFlank) continue;
            plans++;
            Check("who has the shot pins, the other goes round that man, last", d.Orders.Count == 2 && d.Orders[0].Unit == u[1] && d.Orders[0].Role == Role.Pinner && d.Orders[1].Unit == u[0] && d.Orders[1].Role == Role.Flanker
                && d.Target == foes[1].Id && d.Anchor.Value.Equals(foes[1].At) && d.Base.Equals(u[1].At));
            u[0].At = new Tile(12, 14); // far from him by now
            var second = Draw(u, m, 6, i);
            Check("it goes on with the same two", second.Plan == PlanKind.PinAndFlank && second.Rounds == 2 && second.Orders[1].Unit == u[0] && second.Target == foes[1].Id);
            u[1].Reaches = Hits(foes[0]);
            Check("he has another man before him now: round that one", Draw(u, m, 7, i) is Decision third && third.Plan == PlanKind.PinAndFlank && third.Target == foes[0].Id && third.Orders[1].Unit == u[0]);
            u[0].At = new Tile(8, 8); u[1].Reaches = Hits(); u[0].Reaches = Hits(foes[0]);
            var last = Draw(u, m, 8, i);
            Check("no shot any more: poke, and they do not swap", last.Plan == PlanKind.Poke && last.Why == "the pinner has no shot" && last.Rounds == 1);
        }
        Check($"a pair often draws it ({plans} of 60)", plans > 20 && plans < 60);
        asked = 0; Draw(L(U(0, 0), U(1, 0), U(0, 1), U(1, 1)), new Memory(), 5, 1);
        var four = L(U(0, 0), U(1, 0), U(0, 1), U(1, 1)); foreach (var u in four) u.Reaches = Hits();
        Draw(four, new Memory(), 5, 1);
        Check("three or more are not asked", asked == 0);
        S.Active = active;
    }

    // A map of walls, with the same questions as Terrain.cs answers in the game.
    private static Land Map(bool[,] wall, Tile? ship = null)
    {
        int w = wall.GetLength(0), h = wall.GetLength(1);
        bool Free(Tile t) => t.X >= 0 && t.Y >= 0 && t.X < w && t.Y < h && t.Floor == 0 && !wall[t.X, t.Y];
        return new Land
        {
            Width = w, Depth = h, Ship = ship,
            Line = (a, b) => { int n = Math.Max(Math.Abs(a.X - b.X), Math.Abs(a.Y - b.Y)); for (int i = 1; i < n; i++) if (wall[a.X + (b.X - a.X) * i / n, a.Y + (b.Y - a.Y) * i / n]) return false; return true; },
            Open = (a, b) => Free(a) && Free(b),
            Steps = from =>
            {
                var steps = new Dictionary<Tile, int> { [from] = 0 }; var q = new Queue<Tile>(); q.Enqueue(from);
                while (q.Count > 0)
                {
                    var t = q.Dequeue(); if (steps[t] >= 30) continue;
                    for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) { var n = new Tile(t.X + dx, t.Y + dy); if (Free(n) && !steps.ContainsKey(n)) { steps[n] = steps[t] + 1; q.Enqueue(n); } }
                }
                return t => steps.TryGetValue(t, out int x) ? x : -1;
            },
        };
    }

    private static bool[,] House() { var wall = new bool[40, 40]; for (int y = 10; y <= 25; y++) wall[15, y] = true; return wall; } // one long wall, its ends are the corners

    private static void Corners()
    {
        var land = Map(House());
        var way = land.Way(new Tile(25, 18), new Tile(12, 20));
        Check("he comes round the end of the wall", way != null && Math.Abs(way.Mouth.X - 15) <= 3 && (way.Mouth.Y >= 25 || way.Mouth.Y <= 10));
        Check("from there one sees the corner, he does not see it", way.Watched.Contains(way.Mouth) && !land.Line(new Tile(25, 18), way.Mouth) && way.Watched.All(t => land.Line(way.Mouth, t) && t.To(way.Mouth) <= 12));
        Check("no corner in the open", land.Way(new Tile(25, 35), new Tile(12, 35)) == null);
        var shut = House(); for (int y = 0; y < 40; y++) shut[15, y] = true;
        Check("no way in at all", Map(shut).Way(new Tile(25, 18), new Tile(12, 20)) == null);
        land.Ship = new Tile(30, 38);
        Check("behind them is where their ship is", land.Behind(new Tile(20, 20), new Tile(20, 5), null) is Tile b && Bias.Angle(new Tile(20, 20), b, land.Ship.Value) < 5);
        land.Ship = null;
        Check("without one it is the side away from the others", land.Behind(new Tile(20, 20), new Tile(8, 20), new Tile(20, 8)) is Tile c && c.Y > 30);
        Check("never beyond the edge", land.Behind(new Tile(36, 20), new Tile(5, 20), null) is Tile e && land.Has(e));
        Check("who is behind them already need not go", land.Behind(new Tile(20, 20), new Tile(20, 30), new Tile(20, 8)) == null);
    }

    private static void Bait()
    {
        var active = S.Active;
        S.Active = new HashSet<PlanKind> { PlanKind.BaitAndAmbush, PlanKind.Poke };
        var land = Map(House());
        var man = E(27, 18); var foes = N(man);
        List<Unit> Four() => L(U(12, 20, "psyon.leader"), U(11, 21, health: 20), U(12, 22), U(10, 20, "psyon.elite"));
        Decision Next(List<Unit> u, Memory m, int round, int seed) => Planner.Plan(u, foes, round, m, S, new Random(seed), land).Single();
        int drawn = 0, standing = 0;
        for (int i = 0; i < 40; i++)
        {
            var u = Four(); var m = new Memory(); var d = Next(u, m, 1, i);
            Check("behind the wall nobody is seen", u.All(x => !x.Seen));
            if (d.Plan != PlanKind.BaitAndAmbush) continue;
            drawn++;
            var bait = d.Orders.Last();
            Check("the bait is a simple soldier who can take a hit, and goes last", bait.Role == Role.Bait && bait.Unit == u[2] && d.Orders.Take(3).All(o => o.Role == Role.Hidden) && d.Way != null);
            var second = Next(u, m, 2, i);
            Check("the same corner, the same bait", second.Plan == PlanKind.BaitAndAmbush && second.Rounds == 2 && second.Way == d.Way && second.Orders.Last().Unit == u[2]);
            var third = Next(u, m, 3, i);
            Check("nobody came for two rounds: poke", third.Plan == PlanKind.Poke && third.Why == "nobody came");
            Check("and no second bait at once", Next(u, m, 4, i).Plan == PlanKind.Poke && Next(u, m, 5, i).Plan != PlanKind.BaitAndAmbush);
            m = new Memory(); Next(u, m, 1, i); Next(u, m, 2, i); foes[0].At = new Tile(d.Way.Mouth.X + 3, d.Way.Mouth.Y > 20 ? 30 : 5);
            foreach (var x in u) x.At = new Tile(x.At.X, x.At.Y > 20 ? 19 : x.At.Y); // out of his sight
            var waits = Next(u, m, 3, i);
            Check("he is coming: they wait on, or he has seen them", waits.Plan == PlanKind.BaitAndAmbush && waits.Rounds == 3 || u.Any(x => x.Seen));
            for (int round = 4; round < 6; round++) waits = Next(u, m, round, i);
            Check("but never more than four rounds", waits.Plan != PlanKind.BaitAndAmbush);
            foes[0].At = man.At = new Tile(27, 18);
            u = Four(); m = new Memory(); Next(u, m, 1, i); u[2].Health = 10;
            Check("the bait is hurt: over", Next(u, m, 2, i).Plan != PlanKind.BaitAndAmbush);
        }
        Check($"it is drawn ({drawn} of 40)", drawn > 10 && drawn < 40);
        // A man who has stood at the corner from the start does not come.
        for (int i = 0, n = 0; i < 200 && n < 5; i++)
        {
            var near = N(E(18, 24)); var u = L(U(10, 16, "psyon.leader"), U(9, 15), U(9, 16), U(10, 14, "psyon.elite")); var m = new Memory();
            var d = Planner.Plan(u, near, 1, m, S, new Random(i), land).Single();
            if (d.Plan != PlanKind.BaitAndAmbush || d.Way.Mouth.To(near[0].At) > 6) continue;
            n++; Planner.Plan(u, near, 2, m, S, new Random(i), land);
            var after = Planner.Plan(u, near, 3, m, S, new Random(i), land).Single(); standing++;
            Check("who stands at the corner from the start is not coming", after.Plan != PlanKind.BaitAndAmbush);
        }
        Check("that has been tried", standing > 0);
        var open = Four(); foreach (var x in open) x.At = new Tile(x.At.X, x.At.Y + 14);
        foes[0].At = new Tile(27, 35);
        Check("no bait without a corner", Enumerable.Range(0, 40).All(i => Next(open, new Memory(), 1, i).Plan != PlanKind.BaitAndAmbush) && open.All(x => x.Seen));
        foes[0].At = new Tile(27, 18);
        var weak = Four(); foreach (var x in weak) x.Health = 20;
        Check("nor when nobody can take a hit", Enumerable.Range(0, 40).All(i => Next(weak, new Memory(), 1, i).Plan != PlanKind.BaitAndAmbush));
        var struck = Four(); var hit = new Memory(); Next(struck, hit, 1, 1); struck[0].Health -= 5; Next(struck, hit, 2, 1);
        Check("who was hit has been seen", struck[0].Seen && !struck[1].Seen);
        S.Active = active;
    }

    // Who takes no attack decision, and who does all the same.
    private static void Holding(bool fail)
    {
        bool was = S.HoldFire; if (fail) S.HoldFire = false;
        var foe = new Tile(20, 0); var u = U(0, 0); var none = new Tile[0]; var far = new[] { foe };
        bool Holds(PlanKind p, Role role, Tile at, IEnumerable<Tile> men, bool hit = false, bool shown = false, bool stage = true)
        {
            var d = D(p, role, u, foe); d.Orders[0].Shown = shown; if (stage) d.Stage = Stage(); if (p == PlanKind.StrikeRear) d.Goal = new Tile(32, 0);
            return Rules.HoldsFire(d, d.Orders[0], at, men, hit, S);
        }
        Check("who lies in wait holds his fire", Holds(PlanKind.BaitAndAmbush, Role.Hidden, u.At, far));
        Check("not when hit, not with a man beside him", !Holds(PlanKind.BaitAndAmbush, Role.Hidden, u.At, far, hit: true) && !Holds(PlanKind.BaitAndAmbush, Role.Hidden, u.At, new[] { foe, new Tile(4, 0) }));
        Check("the bait: only on his way back, then even when hit", !Holds(PlanKind.BaitAndAmbush, Role.Bait, u.At, far) && Holds(PlanKind.BaitAndAmbush, Role.Bait, u.At, far, shown: true) && Holds(PlanKind.BaitAndAmbush, Role.Bait, u.At, far, hit: true, shown: true));
        Check("the bait who waits with the others does as they do", Holds(PlanKind.BaitAndAmbush, Role.Bait, u.At, far, stage: false) && !Holds(PlanKind.BaitAndAmbush, Role.Bait, u.At, far, hit: true, stage: false));
        Check("the raider: until he is behind them, or hit", Holds(PlanKind.StrikeRear, Role.Raider, u.At, far) && !Holds(PlanKind.StrikeRear, Role.Raider, new Tile(32, 2), far) && !Holds(PlanKind.StrikeRear, Role.Raider, u.At, far, hit: true));
        Check("nobody else does", ((PlanKind[])Enum.GetValues(typeof(PlanKind))).All(p => ((Role[])Enum.GetValues(typeof(Role))).All(r => p == PlanKind.BaitAndAmbush || p == PlanKind.StrikeRear && r == Role.Raider || !Holds(p, r, u.At, none))));
        S.HoldFire = was;
        // The wall behind which he wanted to go back is gone by then.
        var wall = House(); var stageNow = new Stage { Back = new Dictionary<Tile, int> { [new Tile(13, 18)] = 0 } }; var man = new Tile(25, 18);
        for (int y = 15; y <= 20; y++) wall[15, y] = false;
        var now = Map(wall); Planner.Turn(stageNow, new Tile(17, 24), 40, new List<Tile> { man }, now);
        Check("the way back is looked for as the walls stand then", stageNow.Back.Count > 0 && !stageNow.Back.ContainsKey(new Tile(13, 18)) && stageNow.Back.Keys.All(t => man.To(t) > Rules.SIGHT || !now.Line(man, t)));
    }

    // Ambushes on real maps (folder XO_BOARDS, written by boards.py) with the points the game itself gives on the retreat, read from a live log.
    // An ambush whose bait nobody has seen is only waiting: that is what this counts.
    private static void Shows(bool fail)
    {
        string dir = Environment.GetEnvironmentVariable("XO_BOARDS");
        if (string.IsNullOrEmpty(dir)) { Console.WriteLine("no XO_BOARDS: the bait is not tried on real maps"); return; }
        var active = S.Active; float cap = S.CapBait; bool holds = S.HoldFire;
        S.Active = new HashSet<PlanKind> { PlanKind.BaitAndAmbush, PlanKind.Poke };
        if (fail) { S.CapBait = 1; S.HoldFire = false; } // as it was in 1.17.2 and 1.17.4
        int hiders = 0, hidden = 0, early = 0, tried = 0, drawn = 0, shown = 0, back = 0, maps = 0, blind = 0, met = 0;
        foreach (string file in System.IO.Directory.GetFiles(dir, "*.board").OrderBy(x => x))
        {
            var b = new Board(file); var r = new Random(7); int here = 0, seenHere = 0; maps++;
            for (int n = 0; n < 1500; n++)
            {
                var man = new Tile(r.Next(b.Land.Width), r.Next(b.Land.Depth)); var lead = new Tile(man.X + r.Next(-18, 19), man.Y + r.Next(-18, 19));
                if (!b.Free(man) || !b.Free(lead) || man.To(lead) < 7 || b.Line(man, lead)) continue;
                var places = new List<Tile>(); for (int k = 0; k < 60 && places.Count < 4; k++) { var t = new Tile(lead.X + r.Next(-3, 4), lead.Y + r.Next(-3, 4)); if (b.Free(t) && !places.Contains(t) && !b.Line(man, t)) places.Add(t); }
                if (places.Count < 4) continue;
                double looks = Math.Atan2(lead.Y - man.Y, lead.X - man.X) + (r.NextDouble() - 0.5) * Math.PI; // roughly their way, up to 90 degrees off
                bool Sees(Tile t) { double off = Math.Abs(Math.IEEERemainder(Math.Atan2(t.Y - man.Y, t.X - man.X) - looks, 2 * Math.PI)); return off <= Math.PI / 4 && man.To(t) <= Rules.SIGHT && b.Line(man, t); }
                bool now = n % 2 == 0; // every other time somebody else has him in sight, and they know where he looks
                var foes = N(new Enemy { Id = 1, At = man, Age = now ? 0 : 1, Sees = now ? Sees : (Func<Tile, bool>)null });
                var units = new List<Unit> { U(0, 0, "psyon.leader"), U(0, 0), U(0, 0), U(0, 0, "psyon.warrior") }; for (int k = 0; k < 4; k++) units[k].At = places[k];
                tried++;
                var d = Planner.Plan(units, foes, 1, new Memory(), S, new Random(n), b.Land).FirstOrDefault(x => x.Plan == PlanKind.BaitAndAmbush);
                if (d == null) continue;
                drawn++; here++;
                bool Believed(Tile t) => now ? Sees(t) : man.To(t) <= Rules.SIGHT && b.Line(man, t);
                foreach (var o in d.Orders.OrderBy(x => x.Turn))
                {
                    var game = new GameTurn { Map = b, Man = man, S = S, Seen = Believed, Taken = new HashSet<Tile>(units.Where(u => u != o.Unit).Select(u => u.At)) };
                    var end = game.Play(d, o, r.Next(4) > 0); // three of four have seen him lately
                    bool line = man.To(end) <= Rules.SIGHT && b.Line(man, end);
                    if (o.Role == Role.Hidden) { hiders++; if (!line) hidden++; early += game.ShotFrom.Count(t => man.To(t) > Rules.SELF); continue; }
                    var stage = game.Stops.Where(Believed).Select(t => (Tile?)t).FirstOrDefault();
                    if (stage == null) continue;
                    shown++; seenHere++;
                    if (!now) { blind++; if (Sees(stage.Value)) met++; } // they did not know where he looks
                    if (!line) back++;
                }
            }
            Console.WriteLine($"  {b.Name}: {here} ambushes, bait in sight {seenHere}");
        }
        S.CapBait = cap; S.HoldFire = holds; S.Active = active;
        Console.WriteLine($"of {hiders} who should hide {hidden} are out of his line at the end, {early} shots before anybody came");
        Check($"who lies in wait does not shoot first ({early} shots)", early == 0);
        Check($"and is hidden ({hidden} of {hiders})", hidden >= 0.95 * hiders);
        Console.WriteLine($"baits on {maps} real maps: {tried} places tried, {drawn} ambushes, the bait was in sight in {shown}, and out of it again in {back}; when they could not know where he looks he really looked there in {met} of {blind}");
        Check("there are ambushes on real maps", drawn >= 100);
        // The plan is only drawn when he has such a tile in reach, so he should all but always get there; the rest is a tile somebody else stands on.
        Check($"the bait was really in sight ({shown} of {drawn})", shown >= 0.95 * drawn);
        Check($"and is gone again ({back} of {shown})", back >= 0.95 * shown);
    }

    // The way behind them on the same maps with the same points of the game: do they get on, or does cover hold them? `alone` = the game's points only.
    private static void Strikes(bool fail)
    {
        string dir = Environment.GetEnvironmentVariable("XO_BOARDS"); if (string.IsNullOrEmpty(dir)) return;
        var active = S.Active; float cap = S.CapRetreat; bool holds = S.HoldFire; S.Active = new HashSet<PlanKind> { PlanKind.StrikeRear }; if (fail) { S.CapRetreat = 1; S.HoldFire = false; }
        int front = 0, begun = 0, behind = 0, turns = 0, seenTurns = 0, moved = 0, behindAlone = 0; double degrees = 0, plan = 0, coverPoints = 0;
        foreach (string file in System.IO.Directory.GetFiles(dir, "*.board").OrderBy(x => x))
        {
            var b = new Board(file); var r = new Random(11); var met = new Random(12);
            for (int n = 0; n < 400; n++)
            {
                var man = new Tile(r.Next(b.Land.Width), r.Next(b.Land.Depth)); var lead = new Tile(man.X + r.Next(-26, 27), man.Y + r.Next(-26, 27));
                if (!b.Free(man) || !b.Free(lead) || man.To(lead) < 14 || man.To(lead) > 26 || b.Line(man, lead)) continue;
                var places = new List<Tile>(); for (int k = 0; k < 60 && places.Count < 3; k++) { var t = new Tile(lead.X + r.Next(-3, 4), lead.Y + r.Next(-3, 4)); if (b.Free(t) && !places.Contains(t) && !b.Line(man, t)) places.Add(t); }
                if (places.Count < 3) continue;
                foreach (bool alone in new[] { false, true })
                {
                    var units = new List<Unit> { U(0, 0, "psyon.leader"), U(0, 0), U(0, 0) }; for (int k = 0; k < 3; k++) units[k].At = places[k];
                    var m = new Memory(); Tile? goal = null; bool there = false;
                    for (int round = 4; round < 11 && !there; round++)
                    {
                        var d = Planner.Plan(units, N(new Enemy { Id = 1, At = man, Age = 1 }), round, m, S, new Random(n), b.Land).FirstOrDefault(x => x.Plan == PlanKind.StrikeRear);
                        if (d == null || d.Goal == null) break;
                        if (goal == null) { goal = d.Goal; if (!alone) { begun++; } }
                        foreach (var o in d.Orders.OrderBy(x => x.Turn))
                        {
                            var from = o.Unit.At;
                            var game = new GameTurn { Map = b, Man = man, S = S, Ours = !alone, Seen = t => man.To(t) <= Rules.SIGHT && b.Line(man, t), Taken = new HashSet<Tile>(units.Where(u => u != o.Unit).Select(u => u.At)) };
                            var best = game.Play(d, o, met.Next(4) > 0);
                            if (alone) continue;
                            turns++; plan += game.Points; coverPoints += game.Cover; degrees += Bias.Angle(man, goal.Value, from) - Bias.Angle(man, goal.Value, best); if (best.To(from) >= 3) moved++; if (man.To(best) <= Rules.SIGHT && b.Line(man, best)) seenTurns++;
                            front += game.ShotFrom.Count(t => man.To(t) > Rules.SELF && Bias.Angle(man, goal.Value, t) > Rules.BEHIND);
                        }
                        there = units.Average(u => Bias.Angle(man, goal.Value, u.At)) <= Rules.BEHIND;
                    }
                    if (goal != null && there) { if (alone) behindAlone++; else behind++; }
                }
            }
        }
        S.CapRetreat = cap; S.HoldFire = holds; S.Active = active;
        Check($"nobody attacks from the front on the way behind them ({front} shots)", front == 0);
        Console.WriteLine($"strikes on real maps: {begun} begun, {behind} got behind him within seven rounds ({behindAlone} by the game's points alone); {turns} turns: walked in {moved}, seen at the end of {seenTurns}, {front} shots from the front, {degrees / turns:0} degrees nearer each; on the tile taken PLAN {plan / turns:0.0}, Cover {coverPoints / turns:0.0}");
        Check("there are strikes on real maps", begun >= 100);
        Check($"half of them get behind him against the pull of cover ({behind} of {begun})", behind >= 0.5 * begun);
    }

    // What 1.17.7 added: groups far away come nearer, one dead does not end a flank, a lone man can be rushed beside many, who fights may go round.
    private static void Nearing()
    {
        var active = S.Active; S.Active = new HashSet<PlanKind> { PlanKind.HoldQuiet };
        var u = L(U(0, 0), U(1, 0)); var m = new Memory(); var foes = N(E(50, 0));
        Decision Turn(int round) => Planner.Plan(u, foes, round, m, S, new Random(1)).Single();
        var ds = Enumerable.Range(1, 3).Select(Turn).ToList();
        Check("for two rounds they wait for us", ds.Take(2).All(d => !d.Closer) && ds[2].Closer && ds[2].Plan == PlanKind.HoldQuiet);
        Check("then they come nearer, unseen, in cover if there is any", P(ds[2], false, 12, 0) > P(ds[2], false, 6, 0) && P(ds[2], false, 6, 0) > P(ds[2], false, 0, 0) && P(ds[2], false, 12, 0, 1) == 0 && P(ds[2], false, 12, 0, 0, 1) > P(ds[2], false, 12, 0));
        for (int round = 4; round < 12; round++) { Check("and go on as long as nobody comes", Turn(round).Closer); }
        u[0].At = new Tile(21, 0); u[1].At = new Tile(22, 0);
        var edge = Turn(12);
        Check("at the edge of the fight that is over", !edge.Closer && (edge.Plan == null || P(edge, false, 30, 0, 0, 1) == 0));
        S.Active = new HashSet<PlanKind> { PlanKind.PinAndFlank, PlanKind.Poke };
        u = L(U(0, 0, "psyon.leader"), U(2, 0), U(0, 2), U(2, 2)); m = new Memory(); foes = N(E(14, 0), E(15, 0)); int seed = Enumerable.Range(0, 200).First(i => Planner.Plan(u, foes, 4, new Memory(), S, new Random(i)).Single().Plan == PlanKind.PinAndFlank);
        var flank = Planner.Plan(u, foes, 4, m, S, new Random(seed)).Single(); u.Remove(flank.Orders.First(o => o.Role == Role.Pinner && o.Unit != flank.Group.Leader).Unit);
        Check("one pinner down: they go on round him", Turn(5).Plan == PlanKind.PinAndFlank && Turn(6).Rounds == 3);
        Check("one man apart from the others can be rushed, a crowd cannot", Fits(L(U(0, 0), U(1, 0), U(2, 0)), N(E(14, 0), E(2, 27), E(3, 27), E(4, 27)), 5, PlanKind.GatherAndRush) && !Fits(L(U(0, 0), U(1, 0), U(2, 0)), N(E(14, 0), E(15, 0), E(16, 0), E(17, 0)), 5, PlanKind.GatherAndRush));
        // from the front, from the side: where he really looks counts, not where the others are
        var man = E(20, 20); man.Front = () => (0, 1); var f = U(10, 20); var way = D(PlanKind.PinAndFlank, Role.Flanker, f, man.At, 1, new Tile(20, 10)); way.Front = man.Front; way.Look();
        Check("behind his back is better than behind the pinners", P(way, true, 20, 10, 0, 0, true) > P(way, true, 20, 30, 1, 0, true));
        way.Front = () => (0, -1); way.Look(); Check("and he may turn", P(way, true, 20, 10, 1, 0, true) < P(way, true, 20, 30, 0, 0, true));
        var poke = D(PlanKind.Poke, Role.Shooter, f, man.At); poke.Advance = true; poke.Front = man.Front; poke.Look();
        Check("who pokes likes his side too", P(poke, true, 10, 20, 0, 0, true) > P(poke, true, 20, 30, 0, 0, true));
        S.Active = active;
    }

    // The flankers of the live log of 23 December, rounds 5 to 12: they shot from the front, had no time units, or a man in a plane whom nobody gets beside.
    private static void Round(bool fail)
    {
        var active = S.Active; S.Active = new HashSet<PlanKind> { PlanKind.PinAndFlank, PlanKind.Poke };
        // One man at (40,40) who looks west, where they are. `hull`: he stands in a plane that is open to the west only.
        Land Field(bool hull) => new Land { Width = 80, Depth = 80, Steps = _ => _ => -1, Open = (a, b) => b.X >= 0 && b.Y >= 0 && b.X < 80 && b.Y < 80,
            Line = (a, b) => { var o = a.X == 40 && a.Y == 40 ? b : a; return !hull || Bias.Angle(new Tile(40, 40), new Tile(0, 40), o) < 45; } };
        List<Unit> Four(float tu = 60) { var l = L(U(20, 40, "psyon.leader"), U(20, 42), U(20, 38), U(21, 41)); foreach (var u in l.Skip(1)) u.TimeUnits = tu; l[0].TimeUnits = tu; return l; }
        List<Enemy> Man() { var e = E(40, 40); e.Front = () => (-1, 0); return N(e); }
        int flanks = 0, stuck = 0, gone = 0, rounds = 0, arrived = 0, front = 0;
        for (int seed = 0; seed < 60; seed++)
        {
            Check("nobody gets beside a man in a plane: no flank", Planner.Plan(Four(), Man(), 5, new Memory(), S, new Random(seed), Field(true)).Single().Plan == PlanKind.Poke);
            Check("nobody has time units: no flank", Planner.Plan(Four(20), Man().Select(e => e).ToList(), 5, new Memory(), S, new Random(seed), Field(false)).All(d => d.Orders.All(o => o.Unit.TimeUnits * 2 >= o.Unit.TimeUnitsMax || o.Role != Role.Flanker)));
            foreach (bool moves in new[] { false, true })
            {
                var u = Four(); var foes = Man(); var m = new Memory(); var land = Field(false); bool on = false;
                for (int round = 5; round < 9; round++)
                {
                    var d = Planner.Plan(u, foes, round, m, S, new Random(seed), land).Single();
                    if (round == 5) { on = d.Plan == PlanKind.PinAndFlank; if (!on) break; flanks++; }
                    if (!moves) { if (round == 6) Check("he may need two rounds", d.Plan == PlanKind.PinAndFlank); if (round >= 7) { stuck++; if (d.Plan == PlanKind.Poke) gone++; } continue; }
                    foreach (var o in d.Orders.Where(o => o.Role == Role.Flanker))
                    {
                        if (fail) o.Left = null;
                        d.Look();
                        bool goes = Rules.GoesRound(d, o, o.Unit.At); var at = o.Unit.At;
                        if (goes) Check("on his way he passes up a shot from the front, also when hit", Rules.HoldsFire(d, o, at, new[] { foes[0].At }, true, S) && !Rules.HoldsFire(d, o, at, new[] { new Tile(at.X + 4, at.Y) }, false, S));
                        else if (!Rules.Beside(d, at)) front++;
                        rounds++;
                        var reach = land.Costs(new[] { at }, 56); Tile best = at; float most = float.MinValue;
                        // the game's side of it: a shot from the front is worth 24 points in the attack, cover 20 on the retreat
                        foreach (var t in reach.Keys) { float v = Bias.Of(d, o, !goes, new Spot { At = t, Seen = t.X < 40 && Math.Abs(t.Y - 40) < 40 - t.X ? 1 : 0, Shot = !goes && t.To(foes[0].At) <= 18, Cover = t.X % 3 == 0 ? 0.6f : 0 }, S) + (goes ? t.X % 3 == 0 ? 12 : 0 : t.To(foes[0].At) <= 18 ? 24 : 0); if (v > most) { most = v; best = t; } }
                        o.Unit.At = best; if (round == 6 && Rules.Beside(d, best) && best.To(foes[0].At) <= 18) arrived++;
                    }
                }
            }
        }
        Console.WriteLine($"round a man who looks at them: {flanks} flanks, {arrived} beside him in the second round, {front} turns in front of him without going; {gone} of {stuck} rounds after two without a step were no flank any more");
        Check("they do flank", flanks > 40); Check("who does not get on gives it up", gone == stuck);
        Check("two rounds are enough", arrived * 2 >= flanks); Check("nobody stands in front of him", front == 0);
        // Beside him: the plan goes on, and he shoots.
        var way = new Dictionary<Tile, int> { [new Tile(10, 20)] = 30, [new Tile(14, 14)] = 12, [new Tile(20, 10)] = 0, [new Tile(20, 6)] = 0 };
        var f = U(10, 20); var p = D(PlanKind.PinAndFlank, Role.Flanker, f, new Tile(20, 20), 1, new Tile(10, 20)); p.Orders[0].Left = way; p.Men = L2(new Tile(20, 20));
        Check("nearer by the way, best the nearest place beside him", P(p, false, 14, 14) > P(p, false, 10, 20, 0, 1) + 15 && P(p, false, 20, 10) > P(p, false, 14, 14, 0, 1) && P(p, false, 20, 10) >= P(p, false, 20, 6));
        Check("there he shoots", !Rules.HoldsFire(p, p.Orders[0], new Tile(20, 10), new[] { new Tile(20, 20) }, false, S));
        S.Active = active;
    }

    // Round 9 of the same log: six aliens of three groups, all at the man whom each group had picked. Nobody counted what the others did.
    private static void Crowd(bool fail)
    {
        Check("three on one man, then another", !Rules.Spent(2, false) && Rules.Spent(3, false) && !Rules.Spent(6, true) && Rules.SPENT < 1 && Rules.SPENT * S.SharedTarget < 1);
        foreach (int men in new[] { 1, 2, 4 })
        {
            var all = Enumerable.Range(0, men).Select(i => new Tile(20, 20 + 2 * i)).ToList(); var attackers = fail ? null : new Dictionary<Tile, HashSet<int>>(); var count = new Dictionary<Tile, HashSet<int>>();
            for (int i = 0; i < 6; i++)
            {
                var u = U(8, 18 + i); var d = D(PlanKind.Poke, Role.Shooter, u, all[0]); d.Advance = true;
                var g = new GameTurn { Map = Board.Field(60), Men = all, Man = all[0], S = S, SeenBy = _ => 0, Prefer = all[0], Attackers = attackers, Taken = new HashSet<Tile>(all) };
                g.Play(d, d.Orders[0], true);
                foreach (var m in g.ShotAt) { if (!count.TryGetValue(m, out var by)) count[m] = by = new HashSet<int>(); by.Add(u.Id); }
            }
            int most = count.Values.Max(c => c.Count);
            Check($"six on {men} men: {most} on one", men == 1 ? most == 6 : most == 3);
        }
    }

    // Round 7: pinners who stand 12 to 16 tiles from the others after a move became a third group.
    private static void Together()
    {
        var u = L(U(0, 0), U(15, 0)); Func<Unit, Unit, bool> old = (a, b) => true;
        Check("who fought together stays together a little longer", Groups.Build(u, S).Count == 0 && Groups.Build(u, S, null, old).Count == 1);
        u[1].At = new Tile(17, 0); Check("not for ever", Groups.Build(u, S, null, old).Count == 0);
    }

    // Who runs away on real maps: never nearer to any man he knows of, out of sight if he can, no shot on the way. `old` = the points of 1.17.6.
    private static void Runs(bool fail)
    {
        string dir = Environment.GetEnvironmentVariable("XO_BOARDS"); if (string.IsNullOrEmpty(dir)) return;
        var active = S.Active; bool holds = S.HoldFire;
        foreach (bool old in new[] { true, false })
        {
            int turns = 0, nearer = 0, farther = 0, hid = 0, sawn = 0, shots = 0, stays = 0, stayShots = 0, stayCover = 0, close = 0, closeGone = 0, stuck = 0, stuckIdle = 0, aside = 0, asideShots = 0, unknown = 0, blockedAway = 0, firstShots = 0, idle = 0, idleBefore = 0, awayShots = 0; double gain = 0;
            foreach (string file in System.IO.Directory.GetFiles(dir, "*.board").OrderBy(x => x))
            {
                var b = new Board(file); var r = new Random(21);
                for (int n = 0; n < 500; n++)
                {
                    var c = new Tile(r.Next(b.Land.Width), r.Next(b.Land.Depth)); var lead = new Tile(c.X + r.Next(-18, 19), c.Y + r.Next(-18, 19));
                    if (!b.Free(c) || !b.Free(lead) || c.To(lead) < 5) continue;
                    var men = Places(b, r, c, 1 + n % 6, 8, t => t.To(lead) > 3); var places = Places(b, r, lead, 4, 3, t => men.All(m => m.To(t) > 2));
                    if (men.Count < 1 + n % 6 || places.Count < 4) continue;
                    var units = places.Select(p => U(p.X, p.Y)).ToList(); var others = Enumerable.Range(0, 2).Select(i => U(2 + i, 2)).ToList();
                    var foes = men.Select((m, i) => new Enemy { Id = 1 + i, At = m }).ToList(); var memory = new Memory();
                    S.Active = new HashSet<PlanKind> { PlanKind.Poke };
                    Planner.Plan(units.Concat(others).ToList(), foes, 5, memory, S, new Random(n), b.Land);
                    units.RemoveRange(2, 2); S.Active = new HashSet<PlanKind> { PlanKind.FallBack };
                    var d = Planner.Plan(units.Concat(others).ToList(), foes, 6, memory, S, new Random(n), b.Land).FirstOrDefault(x => x.Plan == PlanKind.FallBack);
                    if (d == null) continue;
                    S.HoldFire = !old && !fail; if (old || fail) d.Men.Clear();
                    foreach (var o in d.Orders)
                    {
                        var from = o.Unit.At; int By(Tile t) => men.Count(m => m.To(t) <= Rules.SIGHT && b.Line(m, t)); bool hit = r.Next(4) == 0;
                        var game = new GameTurn { Map = b, Men = men, Man = men[0], S = S, SeenBy = By, Hit = hit, Taken = new HashSet<Tile>(units.Where(u => u != o.Unit).Select(u => u.At)) };
                        var end = game.Play(d, o, r.Next(4) > 0); o.Unit.At = from; turns++;
                        if (Rules.Nearer(men, from, end)) nearer++;
                        if (o.Flees) { gain += Rules.Gain(men, from, end); if (Rules.Gain(men, from, end) >= 1) farther++; if (By(from) > 0) { sawn++; if (By(end) == 0) hid++; } if (end.Equals(from)) { stuck++; if (By(from) > 0 && game.Shots == 0) stuckIdle++; } else if (!old && !Rules.GotAway(d, o, end)) { aside++; asideShots += game.Shots; } else shots += game.Shots; if (hit || men.Any(m => m.To(from) <= Rules.SELF)) { close++; if (By(end) == 0 || Rules.Gain(men, from, end) >= 3) closeGone++; } }
                        else { stays++; stayShots += game.Shots; if (b.Cover(end, men) >= b.Cover(from, men)) stayCover++; }
                        // The same turn with no tile left that leads away (two of three turns) or few of them, and a way out taken for granted (LOOKS).
                        if (!old && d.Men.Count > 0) foreach (bool silent in new[] { true, false })
                        {
                            bool flees = o.Flees; o.Flees = true; o.Unit.At = from;
                            var tight = new HashSet<Tile>(game.Taken); for (int x = -24; x <= 24; x++) for (int y = -24; y <= 24; y++) { var t = new Tile(from.X + x, from.Y + y); if (Rules.GotAway(d, o, t) && (n % 3 != 0 || ((x * 7 + y * 13 + n) & 7) != 0)) tight.Add(t); }
                            var again = new GameTurn { Map = b, Men = men, Man = men[0], S = S, SeenBy = By, Hit = hit, Taken = tight, Silent = silent };
                            var stop = again.Play(d, o, true); o.Unit.At = from; bool away = Rules.GotAway(d, o, stop), idles = !away && !stop.Equals(from) && By(stop) > 0 && again.Shots == 0 && again.Left >= 24;
                            if (silent) { if (idles) idleBefore++; } else { awayShots += again.ShotFrom.Count(t => Rules.GotAway(d, o, t)); if (away) { blockedAway++; firstShots += again.Shots; } else if (!stop.Equals(from)) unknown++; if (idles) idle++; }
                            o.Flees = flees;
                        }
                        o.Unit.At = end;
                    }
                }
            }
            S.HoldFire = holds; S.Active = active;
            int run = turns - stays;
            Console.WriteLine($"who runs away{(old ? " (as in 1.17.6)" : "")}: {turns} turns, {nearer} end nearer to a man; {run} with a way out: {farther} farther ({gain / run:0.0} tiles), of {sawn} who were in sight {hid} are out of it, {shots} shots of those who left; of {close} who were hit or had a man within {Rules.SELF} tiles {closeGone} are out of sight or 3 tiles farther; {stuck} did not get away, {stuckIdle} of them stood in sight without a shot; {stays} without a way: {stayShots} shots, {stayCover} in as good cover as before or better");
            if (old) continue;
            Console.WriteLine($"  shifted without getting away: {aside}, {asideShots} shots; with the ways away taken: {unknown} shifted, {blockedAway} got away, idle in sight with time for a shot {idleBefore} before, {idle} now; {firstShots} shots of those who got away in the end, {awayShots} shots from a tile that is away");
            Check($"who shifts a tile or two and does not get away shoots ({idle} of {unknown} idle, {idleBefore} before)", unknown > 300 && idleBefore > 50 && idle == 0);
            Check($"nobody shoots from a tile that is away, also with most ways taken ({awayShots}; {blockedAway} got there)", blockedAway > 300 && awayShots == 0);
            Check($"who runs away never ends nearer to a man ({nearer} of {turns})", turns > 1000 && nearer == 0);
            Check($"he gets farther ({farther} of {run}) and does not shoot ({shots})", farther >= 0.95 * run && shots == 0);
            // Live, s10_13_fallback with 1.17.17: two of three had a man within 6 tiles and fought on, the plan was to leave.
            Check($"also with a man beside him or after a hit ({closeGone} of {close})", close > 300 && closeGone >= 0.95 * close);
            Check($"who does not get away shoots ({stuckIdle} of {stuck} idle in sight)", stuckIdle == 0);
        }
    }

    // Who runs away and stands in fire: out of it first, even if every way leads nearer to a man; and not back into it.
    private static void Fires(bool fail)
    {
        string dir = Environment.GetEnvironmentVariable("XO_BOARDS"); if (string.IsNullOrEmpty(dir)) return;
        int turns = 0, stay = 0, forced = 0, needless = 0;
        foreach (string file in System.IO.Directory.GetFiles(dir, "*.board").OrderBy(x => x))
        {
            var b = new Board(file); var r = new Random(41);
            for (int n = 0; n < 200; n++)
            {
                var at = new Tile(r.Next(b.Land.Width), r.Next(b.Land.Depth)); if (!b.Free(at)) continue;
                var men = Places(b, r, at, 1 + n % 3, 12, t => t.To(at) > 7); if (men.Count == 0) continue;
                // Fire on every tile that is not nearer to one of them, or only round him.
                bool all = n % 2 == 0; var fire = new HashSet<Tile>(); for (int x = -20; x <= 20; x++) for (int y = -20; y <= 20; y++) { var t = new Tile(at.X + x, at.Y + y); if (all ? !Rules.Nearer(men, at, t) : t.To(at) <= 2.5f) fire.Add(t); }
                var ways = b.Land.Costs(new[] { at }, 50).Keys.Where(t => !fire.Contains(t)).ToList(); if (ways.Count == 0) continue;
                var u = U(at.X, at.Y); var d = Planner.Rehearse(PlanKind.FallBack, L(u, U(at.X, at.Y)), men.Select((m, i) => new Enemy { Id = 1 + i, At = m }).ToList(), S); var o = d.Orders.First(x => x.Unit == u); o.Flees = true;
                var game = new GameTurn { Map = b, Men = men, Man = men[0], S = S, SeenBy = t => men.Count(m => m.To(t) <= Rules.SIGHT && b.Line(m, t)), Fire = fire, Taken = new HashSet<Tile>(), Forgets = fail };
                var end = game.Play(d, o, true); turns++;
                if (fire.Contains(end)) stay++; else if (Rules.Nearer(men, at, end)) { if (ways.Any(t => !Rules.Nearer(men, at, t))) needless++; else forced++; }
            }
        }
        Console.WriteLine($"who runs away out of fire: {turns} turns, {stay} still in it, {forced} went nearer to a man because every way did, {needless} without need");
        Check($"out of the fire first ({stay} stay), and nearer to a man only if there is no other way ({needless})", turns > 500 && forced > 100 && stay == 0 && needless == 0);
    }

    // Two groups fight, a third knows of it from 24 to 45 tiles away: by itself, with no plan drawn that sends it in, it never comes within 20 tiles.
    private static void Third(bool fail)
    {
        string dir = Environment.GetEnvironmentVariable("XO_BOARDS"); if (string.IsNullOrEmpty(dir)) return;
        int runs = 0, inside = 0, nearer = 0, home = 0, homeMoves = 0, away = 0, joined = 0; string how = ""; double before = 0, after = 0;
        foreach (string file in System.IO.Directory.GetFiles(dir, "*.board").OrderBy(x => x))
        {
            var b = new Board(file); var r = new Random(51);
            for (int n = 0; n < 260; n++)
            {
                var c = new Tile(r.Next(b.Land.Width), r.Next(b.Land.Depth)); if (!b.Free(c)) continue;
                var men = Places(b, r, c, 4, 4, t => true); var one = Places(b, r, new Tile(c.X - 12, c.Y), 3, 3, t => men.All(m => m.To(t) > 5)); var two = Places(b, r, new Tile(c.X + 12, c.Y), 3, 3, t => men.All(m => m.To(t) > 5));
                double way = r.NextDouble() * 2 * Math.PI; int far = r.Next(24, 46); var lead = new Tile(c.X + (int)(far * Math.Cos(way)), c.Y + (int)(far * Math.Sin(way)));
                var three = Places(b, r, lead, 3, 3, t => men.All(m => m.To(t) > 20.5f) && one.Concat(two).All(o => o.To(t) > 16)); if (men.Count < 4 || one.Count < 3 || two.Count < 3 || three.Count < 3) continue;
                var third = three.Select(t => U(t.X, t.Y)).ToList(); var units = one.Concat(two).Select(t => U(t.X, t.Y)).Concat(third).ToList();
                bool ship = n % 6 == 0; if (ship) foreach (var u in third) u.Home = true;
                float Off() => third.Min(u => men.Min(m => m.To(u.At))); float start = Off(); runs++; if (!ship) { away++; before += start; } var memory = new Memory(); string story = $" {start:0.0}";
                for (int round = 1; round <= 10; round++)
                {
                    var foes = men.Select((m, i) => new Enemy { Id = 1 + i, At = m }).ToList();
                    var ds = Planner.Plan(units, foes, round, memory, S, new Random(n * 31 + round), b.Land).Where(x => x.Group.Members.Any(third.Contains)).ToList();
                    if (ds.Any(d => !d.Group.Members.All(third.Contains))) { joined++; break; } // one group with some who fight already: then there are still two
                    foreach (var d in ds)
                    {
                        if (d.Plan == null) continue; // the patrol of the game
                        if (ship) { home++; if (d.Closer || d.Plan == PlanKind.HoldQuiet && !d.AtHome) homeMoves++; }
                        if (fail) d.Men.Clear();
                        foreach (var o in d.Orders.Where(x => third.Contains(x.Unit)))
                        {
                            var game = new GameTurn { Map = b, Men = men, Man = men[0], S = S, SeenBy = t => men.Count(m => m.To(t) <= Rules.SIGHT && b.Line(m, t)), Taken = new HashSet<Tile>(units.Where(u => u != o.Unit).Select(u => u.At)) };
                            game.Play(d, o, false);
                        }
                        if (Environment.GetEnvironmentVariable("XO_WHY") != null && Off() <= Planner.NEAR) Console.WriteLine("inside: " + string.Join("; ", d.Orders.Select(o => $"{o.Role} at {o.Unit.At}, {men.Min(m => m.To(o.Unit.At)):0.0} off, third {third.Contains(o.Unit)}")) + $", {d.Why}, men {d.Men.Count}, rounds {d.Rounds}");
                        story += $" r{round} {d.Plan}{(d.Closer ? " nearer" : "")} {Off():0.0}";
                    }
                    if (Off() <= Planner.NEAR) { inside++; if (how == "") how = b.Name + story; break; }
                }
                if (!ship) { after += Off(); if (Off() < start - 1) nearer++; }
            }
        }
        Console.WriteLine($"a third group beside two that fight: {runs} runs, {inside} times within 20 tiles; {joined} times it became one group with some who fight already; {nearer} of {away} came nearer, on average from {before / away:0.0} to {after / away:0.0} tiles; {home} orders inside their own ship, {homeMoves} of them to come nearer {how}");
        Check($"with two groups in the fight no third one comes in by itself ({inside} of {runs})", runs > 200 && inside == 0);
        Check($"who holds quiet in his own ship is not sent nearer ({homeMoves} of {home})", home > 50 && homeMoves == 0);
    }

    // As many as can run away at once, with many time units: the planning has 250 ms.
    private static void Fleeing()
    {
        string dir = Environment.GetEnvironmentVariable("XO_BOARDS"); if (string.IsNullOrEmpty(dir)) return;
        var active = S.Active; double worst = 0, sum = 0; int n = 0, most = 0, stand = 0;
        foreach (string file in System.IO.Directory.GetFiles(dir, "*.board").OrderBy(x => x))
        {
            var b = new Board(file); var r = new Random(61);
            for (int k = 0; k < 4; k++)
            {
                Tile Spot() { while (true) { var t = new Tile(r.Next(b.Land.Width), r.Next(b.Land.Depth)); if (b.Free(t)) return t; } }
                var foes = Enumerable.Range(0, k % 2 == 0 ? 16 : 40).Select(i => new Enemy { Id = 1 + i, At = Spot() }).ToList();
                var middles = new List<Tile>(); // far enough from each other to stay groups of their own
                var units = Enumerable.Range(0, 60).SelectMany(i => Places(b, r, foes[i % foes.Count].At, 1, 14, t => middles.All(x => x.To(t) > 13)).Select(c => { middles.Add(c); return c; }).SelectMany(c => Places(b, r, c, 6, 2, t => true))).Distinct().Select(t => U(t.X, t.Y, tu: 90)).ToList();
                var m = new Memory(); S.Active = new HashSet<PlanKind> { PlanKind.Poke }; var groups = Planner.Plan(units, foes, 5, m, S, r, b.Land).Select(d => d.Group).ToList();
                foreach (var g in groups) foreach (var u in g.Members.Where(u => u != g.Leader).Take((g.Members.Count + 1) / 2)) units.Remove(u);
                S.Active = new HashSet<PlanKind> { PlanKind.FallBack }; var w = Stopwatch.StartNew(); var ds = Planner.Plan(units, foes, 6, m, S, r, b.Land); double ms = w.Elapsed.TotalMilliseconds;
                var run = ds.SelectMany(d => d.Orders).Where(o => o.Role == Role.Runner).ToList(); if (n++ > 0) { sum += ms; worst = Math.Max(worst, ms); } most = Math.Max(most, run.Count); stand += run.Count(o => !o.Flees);
            }
        }
        S.Active = active;
        Console.WriteLine($"up to {most} run away at once with 90 time units ({stand} without a way out): {sum / (n - 1):0.0} ms per turn, worst {worst:0.0} ms");
        Check("all of them in under 100 ms", worst < 100 && most >= 45);
    }

    // Free tiles round a place, no two alike.
    private static List<Tile> Places(Board b, Random r, Tile round, int count, int by, Func<Tile, bool> good)
    {
        var l = new List<Tile>();
        for (int k = 0; k < 120 && l.Count < count; k++) { var t = new Tile(round.X + r.Next(-by, by + 1), round.Y + r.Next(-by, by + 1)); if (b.Free(t) && !l.Contains(t) && good(t)) l.Add(t); }
        return l;
    }

    // Six rounds of five aliens against men who stand there as in the live comparison: how many of the shots come from the side or the rear, with plans and without?
    private static void Sides(bool fail)
    {
        string dir = Environment.GetEnvironmentVariable("XO_BOARDS"); if (string.IsNullOrEmpty(dir)) return;
        var active = S.Active; S.Active = new HashSet<PlanKind>(((PlanKind[])Enum.GetValues(typeof(PlanKind))));
        foreach (string scene in new[] { "one man", "six men", "sixteen men" }) foreach (bool turning in new[] { false, true })
        {
            int count = scene == "one man" ? 1 : scene == "six men" ? 6 : 16; var share = new Dictionary<string, double>();
            foreach (string mode in new[] { "alone", "1.17.6", "now" })
            {
                int shots = 0, side = 0, fights = 0, flankShots = 0, flankSide = 0, flankTurns = 0, idle = 0, turns = 0; var by = new SortedDictionary<string, (int All, int Side)>(); var plans = new SortedDictionary<string, int>();
                foreach (string file in System.IO.Directory.GetFiles(dir, "*.board").OrderBy(x => x))
                {
                    var b = new Board(file); var r = new Random(31);
                    for (int n = 0; n < (int.TryParse(Environment.GetEnvironmentVariable("XO_FIGHTS"), out int many) ? many : 15); n++)
                    {
                        var c = new Tile(r.Next(b.Land.Width), r.Next(b.Land.Depth)); double way = r.NextDouble() * 2 * Math.PI, far = 14 + r.Next(9); var lead = new Tile(c.X + (int)(far * Math.Cos(way)), c.Y + (int)(far * Math.Sin(way)));
                        if (!b.Free(c) || !b.Free(lead)) continue;
                        var men = count == 1 ? L2(c) : Places(b, r, c, count, count == 6 ? 5 : 7, t => t.To(lead) > 8); var places = Places(b, r, lead, 5, 4, t => men.All(m => m.To(t) > 5));
                        if (men.Count < count || places.Count < 5) continue;
                        fights++; var looks = men.Select(m => count == 1 ? Math.Atan2(lead.Y - m.Y, lead.X - m.X) : r.NextDouble() * 2 * Math.PI).ToArray(); // one man looks their way, many look round
                        var units = places.Select((p, i) => { var u = U(p.X, p.Y, "psyon." + (i == 0 ? "leader" : "soldier")); u.Reaches = id => men[id - 1].To(u.At) <= Rules.SIGHT && b.Line(men[id - 1], u.At); return u; }).ToList();
                        bool Sees(int i, Tile t) => men[i].To(t) <= Rules.SIGHT && Math.Abs(Math.IEEERemainder(Math.Atan2(t.Y - men[i].Y, t.X - men[i].X) - looks[i], 2 * Math.PI)) <= Math.PI / 4 && b.Line(men[i], t);
                        int By(Tile t) => Enumerable.Range(0, count).Count(i => Sees(i, t));
                        var memory = new Memory(); var dice = new Random(n); var saw = new Dictionary<int, int>(); var last = new Dictionary<int, int>();
                        for (int round = 3; round < 9; round++)
                        {
                            for (int i = 0; i < count; i++) if (round == 3 || units.Any(u => men[i].To(u.At) <= Rules.SIGHT && b.Line(men[i], u.At))) last[i] = round;
                            var foes = last.Where(l => round - l.Value <= 3).Select(l => { int i = l.Key; return new Enemy { Id = i + 1, At = men[i], Age = round - l.Value, Sees = round == l.Value ? t => Sees(i, t) : (Func<Tile, bool>)null, Front = round == l.Value && mode == "now" ? () => ((float)Math.Cos(looks[i]), (float)Math.Sin(looks[i])) : (Func<(float, float)?>)null }; }).ToList();
                            var ds = mode == "alone" ? new List<Decision>() : Planner.Plan(units, foes, round, memory, S, dice, b.Land);
                            foreach (var d in ds) plans[d.Plan?.ToString() ?? "-"] = (plans.TryGetValue(d.Plan?.ToString() ?? "-", out int k) ? k : 0) + 1;
                            var shooters = new Dictionary<int, Tile>();
                            foreach (var u in units.OrderBy(x => ds.SelectMany(d => d.Orders).FirstOrDefault(o => o.Unit == x)?.Turn ?? 0))
                            {
                                var d = ds.FirstOrDefault(x => x.Plan != null && x.Group.Members.Contains(u)); var o = d?.Orders.First(x => x.Unit == u); var was = u.At;
                                var game = new GameTurn { Map = b, Men = men, Man = men[0], S = S, SeenBy = By, Ours = d != null, Prefer = d == null || d.Target == 0 ? (Tile?)null : men[(o.Role == Role.Flanker || d.Targets.Count == 0 ? d.Target : d.Targets[0].Id) - 1], Taken = new HashSet<Tile>(units.Where(x => x != u).Select(x => x.At).Concat(men)) };
                                game.Play(d ?? new Decision(), o ?? new Order { Unit = u }, saw.TryGetValue(u.Id, out int s0) && round - s0 <= 3);
                                turns++; if (game.Shots == 0 && u.At.Equals(was)) idle++;
                                if (game.Shots > 0) saw[u.Id] = round; string role = d == null ? "-" : $"{d.Plan} {o.Role}"; if (o?.Role == Role.Flanker) flankTurns++;
                                for (int i = 0; i < game.Shots; i++)
                                {
                                    int m = men.IndexOf(game.ShotAt[i]); var at = game.ShotFrom[i]; shots++;
                                    bool s = Math.Abs(Math.IEEERemainder(Math.Atan2(at.Y - men[m].Y, at.X - men[m].X) - looks[m], 2 * Math.PI)) > Math.PI / 3; if (s) side++;
                                    by.TryGetValue(role, out var w); by[role] = (w.All + 1, w.Side + (s ? 1 : 0)); if (o?.Role == Role.Flanker) { flankShots++; if (s) flankSide++; }
                                    shooters[m] = at;
                                }
                            }
                            // The player's turn: whoever was shot at turns to where the last shot came from.
                            if (turning) foreach (var x in shooters) looks[x.Key] = Math.Atan2(x.Value.Y - men[x.Key].Y, x.Value.X - men[x.Key].X);
                        }
                    }
                }
                share[mode] = side * 100.0 / Math.Max(1, shots);
                Console.WriteLine($"{scene}{(turning ? ", turning to who shot" : ", standing")}, {mode}: {fights} fights, {shots * 1.0 / fights:0.0} shots each, {share[mode]:0.0} % from the side or rear; idle turns {idle * 100.0 / turns:0} %; flankers {flankTurns} turns, {flankShots} shots, {flankSide * 100.0 / Math.Max(1, flankShots):0} %; " + (mode == "alone" ? "" : string.Join(", ", by.OrderByDescending(x => x.Value.All).Take(6).Select(x => $"{x.Key} {x.Value.All} ({x.Value.Side * 100 / x.Value.All} %)")) + " | " + string.Join(", ", plans.Select(p => $"{p.Key} {p.Value}"))));
            }
            Check($"{scene}: from the side or rear at least as often as without plans ({share["now"]:0.0} against {share["alone"]:0.0} %)", share["now"] >= share["alone"]);
        }
        S.Active = active;
    }

    private static List<Tile> L2(params Tile[] t) => t.ToList();

    // Six rounds of five aliens against six men, with eight dead ones between and among them: what they did when a body counted as a man beside them, and what they do now.
    // Only a measurement (XO_ONLY=bodies); the rule itself is checked with the game's own units in src/AiSpeed/Tests.
    private static void Bodies()
    {
        string dir = Environment.GetEnvironmentVariable("XO_BOARDS"); if (string.IsNullOrEmpty(dir)) return;
        int many = int.TryParse(Environment.GetEnvironmentVariable("XO_FIGHTS"), out int f) ? f : 15; var active = S.Active;
        var all = (PlanKind[])Enum.GetValues(typeof(PlanKind));
        foreach (var (name, plans) in new[] { ("all plans", all), ("only pin and flank", new[] { PlanKind.PinAndFlank }), ("only strike the rear", new[] { PlanKind.StrikeRear }), ("only bait and ambush", new[] { PlanKind.BaitAndAmbush }) })
        {
            S.Active = new HashSet<PlanKind>(plans);
            foreach (string mode in new[] { "bodies count", "now" })
            {
                int fights = 0, shots = 0, side = 0, turns = 0, seen = 0, near = 0, nearShots = 0; var by = new SortedDictionary<string, (int Turns, int Shots, int NearTurns, int NearShots)>();
                foreach (string file in System.IO.Directory.GetFiles(dir, "*.board").OrderBy(x => x))
                {
                    var b = new Board(file); var r = new Random(71);
                    for (int n = 0; n < many; n++)
                    {
                        var c = new Tile(r.Next(b.Land.Width), r.Next(b.Land.Depth)); double way = r.NextDouble() * 2 * Math.PI, far = 14 + r.Next(9); var lead = new Tile(c.X + (int)(far * Math.Cos(way)), c.Y + (int)(far * Math.Sin(way)));
                        if (!b.Free(c) || !b.Free(lead)) continue;
                        var men = Places(b, r, c, 6, 5, t => t.To(lead) > 8); var places = Places(b, r, lead, 5, 4, t => men.All(m => m.To(t) > 5));
                        var dead = Places(b, r, c, 4, 7, t => !men.Contains(t)).Concat(Places(b, r, lead, 4, 7, t => !men.Contains(t) && !places.Contains(t))).ToList();
                        if (men.Count < 6 || places.Count < 5 || dead.Count < 8) continue;
                        fights++; var looks = men.Select(m => r.NextDouble() * 2 * Math.PI).ToArray();
                        var units = places.Select((p, i) => { var u = U(p.X, p.Y, "psyon." + (i == 0 ? "leader" : "soldier")); u.Reaches = id => men[id - 1].To(u.At) <= Rules.SIGHT && b.Line(men[id - 1], u.At); return u; }).ToList();
                        bool Sees(int i, Tile t) => men[i].To(t) <= Rules.SIGHT && Math.Abs(Math.IEEERemainder(Math.Atan2(t.Y - men[i].Y, t.X - men[i].X) - looks[i], 2 * Math.PI)) <= Math.PI / 4 && b.Line(men[i], t);
                        int By(Tile t) => Enumerable.Range(0, 6).Count(i => Sees(i, t));
                        var memory = new Memory(); var dice = new Random(n); var saw = new Dictionary<int, int>(); var last = new Dictionary<int, int>();
                        for (int round = 3; round < 9; round++)
                        {
                            for (int i = 0; i < 6; i++) if (round == 3 || units.Any(u => men[i].To(u.At) <= Rules.SIGHT && b.Line(men[i], u.At))) last[i] = round;
                            var foes = last.Where(l => round - l.Value <= 3).Select(l => { int i = l.Key; return new Enemy { Id = i + 1, At = men[i], Age = round - l.Value, Sees = round == l.Value ? t => Sees(i, t) : (Func<Tile, bool>)null, Front = round == l.Value ? () => ((float)Math.Cos(looks[i]), (float)Math.Sin(looks[i])) : (Func<(float, float)?>)null }; }).ToList();
                            var ds = Planner.Plan(units, foes, round, memory, S, dice, b.Land); var shooters = new Dictionary<int, Tile>();
                            foreach (var u in units.OrderBy(x => ds.SelectMany(d => d.Orders).FirstOrDefault(o => o.Unit == x)?.Turn ?? 0))
                            {
                                var d = ds.FirstOrDefault(x => x.Plan != null && x.Group.Members.Contains(u)); var o = d?.Orders.First(x => x.Unit == u); var was = u.At;
                                var game = new GameTurn { Map = b, Men = men, Man = men[0], S = S, SeenBy = By, Ours = d != null, Bodies = mode == "bodies count" ? dead : null, Prefer = d == null || d.Target == 0 ? (Tile?)null : men[(o.Role == Role.Flanker || d.Targets.Count == 0 ? d.Target : d.Targets[0].Id) - 1], Taken = new HashSet<Tile>(units.Where(x => x != u).Select(x => x.At).Concat(men)) };
                                game.Play(d ?? new Decision(), o ?? new Order { Unit = u }, saw.TryGetValue(u.Id, out int s0) && round - s0 <= 3);
                                bool body = dead.Any(m => m.To(was) <= Rules.SELF && b.Line(m, was)); turns++; if (By(u.At) > 0) seen++; if (game.Shots > 0) saw[u.Id] = round;
                                string role = d == null ? "no plan" : $"{d.Plan} {o.Role}"; by.TryGetValue(role, out var w); by[role] = (w.Turns + 1, w.Shots + game.Shots, w.NearTurns + (body ? 1 : 0), w.NearShots + (body ? game.Shots : 0));
                                if (body) { near++; nearShots += game.Shots; } shots += game.Shots;
                                for (int i = 0; i < game.Shots; i++)
                                {
                                    int m = men.IndexOf(game.ShotAt[i]); var at = game.ShotFrom[i]; shooters[m] = at;
                                    if (Math.Abs(Math.IEEERemainder(Math.Atan2(at.Y - men[m].Y, at.X - men[m].X) - looks[m], 2 * Math.PI)) > Math.PI / 3) side++;
                                }
                            }
                            foreach (var x in shooters) looks[x.Key] = Math.Atan2(x.Value.Y - men[x.Key].Y, x.Value.X - men[x.Key].X);
                        }
                    }
                }
                Console.WriteLine($"{name}, {mode}: {fights} fights, {shots * 1.0 / fights:0.0} shots each, {side * 100.0 / Math.Max(1, shots):0.0} % from the side or rear, in sight at the end of {seen * 100.0 / turns:0} % of the turns; {near * 100.0 / turns:0} % of the turns begin near a body, {nearShots * 1.0 / Math.Max(1, near):0.00} shots each there; "
                    + string.Join(", ", by.OrderByDescending(x => x.Value.Turns).Take(12).Select(x => $"{x.Key} {x.Value.Turns} turns {x.Value.Shots} shots (near a body {x.Value.NearTurns}/{x.Value.NearShots})")));
            }
        }
        S.Active = active;
    }

    // Civilians beside one group, a soldier known elsewhere; and no more than two groups leave for him.
    private static void Beside()
    {
        var town = N(new Enemy { Id = 990, At = new Tile(76, 74), Harmless = true }, new Enemy { Id = 900, At = new Tile(5, 5) });
        for (int seed = 0; seed < 100; seed++)
        {
            var m = new Memory();
            for (int round = 1; round <= 5; round++)
            {
                var ds = Planner.Plan(L(U(70, 70), U(71, 70), U(72, 70), U(12, 5), U(13, 5), U(14, 5)), town, round, m, S, new Random(seed * 31 + round));
                Check("civilians beside them, the soldier far away: the game alone", ds.Single(d => d.Group.Members[0].At.X == 70).Plan == null);
                Check("the soldier near the others: they plan", ds.Single(d => d.Group.Members[0].At.X == 12).Plan != null);
            }
            Check("a soldier near them too: they plan", Planner.Plan(L(U(70, 70), U(71, 70), U(72, 70)), N(town[0], E(80, 70)), 5, new Memory(), S, new Random(seed)).Single().Plan != null);
        }
        int most = 0, left = 0, again = 0;
        for (int seed = 0; seed < 100; seed++)
        {
            var m = new Memory(); var gone = new HashSet<int>();
            List<Unit> side = Enumerable.Range(0, 15).Select(i => U(45 + i / 3 * 14 % 42, 45 + i / 9 * 20 + i % 3)).ToList();
            for (int round = 1; round <= 30; round++)
            {
                if (round == 20) { again += gone.Count > 0 ? 1 : 0; side.RemoveAll(u => gone.Contains(u.Id)); gone.Clear(); }
                foreach (var d in Planner.Plan(side, round < 4 ? N(E(5, 5)) : N(new Enemy { Id = 900, At = new Tile(5, 5), Age = 2 }), round, m, S, new Random(seed * 31 + round)))
                    if (d.Plan == PlanKind.Search || d.Plan == PlanKind.StrikeRear) foreach (var u in d.Group.Members) gone.Add(u.Id);
                most = Math.Max(most, gone.Count); if (round > 20 && gone.Count > 0) { left++; break; }
            }
        }
        Check($"never more than two of five groups leave for him ({most} aliens), and others when these are dead ({left} of {again})", most == 6 && left > again / 2 && again > 50);
    }

    // Three of them walk round a man, by our points alone, tile by tile.
    private static void Rear()
    {
        var active = S.Active;
        S.Active = new HashSet<PlanKind> { PlanKind.StrikeRear, PlanKind.PinAndFlank, PlanKind.Poke, PlanKind.Search };
        var wall = new bool[60, 60]; var r = new Random(4); for (int i = 0; i < 260; i++) wall[r.Next(60), r.Next(60)] = true;
        var them = new Tile(30, 30); wall[30, 30] = false;
        var land = Map(wall, new Tile(30, 50));
        int started = 0, arrived = 0, seen = 0, early = 0, together = 0;
        for (int i = 0; i < 200; i++)
        {
            var u = L(U(30, 8), U(32, 7), U(29, 6)); var others = L(U(18, 30, bound: "task")); var foes = N(new Enemy { Id = 7000, At = them });
            foreach (var x in u) { while (wall[x.At.X, x.At.Y]) x.At = new Tile(x.At.X + 1, x.At.Y); }
            var m = new Memory(); var dice = new Random(i);
            if (Planner.Plan(u.Concat(others).ToList(), foes, 3, m, S, dice, land).Any(d => d.Plan == PlanKind.StrikeRear)) early++;
            m = new Memory(); var plan = PlanKind.StrikeRear; int rounds = 0;
            for (int round = 4; round < 14; round++)
            {
                if (round > 5) foes[0].Age = Math.Min(3, round - 5);
                var known = foes[0].Age > 2 ? N() : foes; // the sighting gets old while they walk
                var d = Planner.Plan(u.Concat(others).ToList(), known, round, m, S, dice, land).Single();
                if (d.Plan != plan) { if (rounds > 0) { if (d.Why == "behind them") arrived++; else if (d.Why == "seen on the way") seen++; } break; }
                rounds++;
                foreach (var o in d.Orders)
                {
                    Tile best = o.Unit.At; float top = -1;
                    for (int x = Math.Max(0, o.Unit.At.X - 9); x <= Math.Min(59, o.Unit.At.X + 9); x++) for (int y = Math.Max(0, o.Unit.At.Y - 9); y <= Math.Min(59, o.Unit.At.Y + 9); y++)
                    {
                        var t = new Tile(x, y); if (wall[x, y] || t.To(o.Unit.At) > 9) continue;
                        float v = P(d, o, t, them.To(t) <= Rules.SIGHT && land.Line(them, t) ? 1 : 0);
                        if (v > top) { top = v; best = t; }
                    }
                    o.Unit.At = best;
                }
            }
            if (rounds > 0) { started++; if (u.Max(a => u.Max(b => a.At.To(b.At))) <= 16) together++; }
            Check("six rounds at most", rounds <= 6);
        }
        Console.WriteLine($"strike the rear: {started} of 200 began it, {arrived} got behind them, {seen} were seen on the way, {together} were still together");
        Check("never before round 4", early == 0);
        Check("it is drawn, and most of them arrive", started > 40 && arrived >= started * 0.6 && together >= started * 0.8);
        S.Active = active;
    }

    private static float P(Decision d, Order o, Tile t, int seen) => Bias.Of(d, o, false, new Spot { At = t, Seen = seen }, S);

    // Who is who shows in what they do; and a plan they have often shown comes up less.
    private static void Characters()
    {
        var land = Map(House()); var foes = N(E(27, 18), E(28, 20));
        Dictionary<PlanKind, int> Share(string kind, Memory m = null)
        {
            var n = Enum.GetValues(typeof(PlanKind)).Cast<PlanKind>().ToDictionary(k => k, k => 0);
            for (int i = 0; i < 1000; i++) { var d = Planner.Plan(L(U(12, 20, kind), U(11, 21, kind), U(12, 22, kind), U(10, 20, kind)), foes, 5, m == null ? new Memory() : Copy(m), S, new Random(i), land).Single(); if (d.Plan != null) n[d.Plan.Value]++; }
            return n;
        }
        Memory Copy(Memory m) { var c = new Memory(); foreach (var k in m.Shown) c.Shown[k.Key] = k.Value; foreach (var k in m.Worth) c.Worth[k.Key] = k.Value; return c; }
        var secton = Share("secton.soldier"); var lizard = Share("sebillian.warrior"); var andron = Share("andron.soldier"); var psyon = Share("psyon.soldier"); var wraith = Share("wraith.soldier");
        Check("Sebillians rush, Sectons do not", lizard[PlanKind.GatherAndRush] > 2.5 * secton[PlanKind.GatherAndRush]);
        Check("Sectons poke more", secton[PlanKind.Poke] > 1.3 * lizard[PlanKind.Poke]);
        Check("Androns pin and flank, they set no baits", andron[PlanKind.PinAndFlank] > andron[PlanKind.GatherAndRush] && andron[PlanKind.BaitAndAmbush] < psyon[PlanKind.BaitAndAmbush] / 2);
        Check("Wraiths strike the rear", wraith[PlanKind.StrikeRear] > 1.5 * secton[PlanKind.StrikeRear]);
        var knows = new Memory(); knows.Shown[PlanKind.GatherAndRush] = 3;
        Check("what they have shown often comes less", Share("sebillian.warrior", knows)[PlanKind.GatherAndRush] < 0.75 * lizard[PlanKind.GatherAndRush]);
        var burnt = new Memory(); burnt.Worth[PlanKind.GatherAndRush] = 1 / 3f;
        Check("what cost half of them for nothing even less", Share("sebillian.warrior", burnt)[PlanKind.GatherAndRush] < 0.6 * lizard[PlanKind.GatherAndRush]);
        var won = new Memory(); won.Worth[PlanKind.Poke] = 1.5f;
        Check("what worked comes more, but not twice in a row", Planner.Learned(won, PlanKind.Poke, null) == 1.5f && Planner.Learned(won, PlanKind.Poke, PlanKind.Poke) == 1);
        // learned in a real course: half of them fall in a poke, nobody of the enemy
        var active = S.Active; S.Active = new HashSet<PlanKind> { PlanKind.Poke };
        var u = L(U(0, 0), U(1, 0), U(2, 0), U(3, 0)); var m2 = new Memory(); var foe = N(E(14, 0));
        Planner.Plan(u, foe, 5, m2, S, new Random(1)); var both = u.GetRange(0, 2); S.Active = new HashSet<PlanKind> { PlanKind.HoldQuiet };
        Planner.Plan(both, foe, 6, m2, S, new Random(1));
        Check("half of them dead for nothing: a third", Math.Abs(Planner.Learned(m2, PlanKind.Poke, null) - 1 / 3f) < 0.01f);
        S.Active = new HashSet<PlanKind> { PlanKind.Poke }; m2 = new Memory();
        Planner.Plan(u, foe, 5, m2, S, new Random(1)); m2.Fallen.Add(foe[0].Id); S.Active = new HashSet<PlanKind> { PlanKind.HoldQuiet };
        Planner.Plan(u, N(), 6, m2, S, new Random(1));
        Check("a man shot down: half as much again", Planner.Learned(m2, PlanKind.Poke, null) == 1.5f);
        S.Active = active;
        var front = L(U(0, 0, "brute.guard", tu: 99), U(1, 0, "brute.soldier"), U(2, 0, "brute.soldier"), U(3, 0, "brute.soldier"));
        for (int i = 0; i < 60; i++) foreach (var d in Planner.Plan(front, foe, 5, new Memory(), S, new Random(i))) if (d.Plan != null)
            Check("the Shield-bearer goes first and round nobody", d.Orders[0].Unit == front[0] && d.Orders[0].Role != Role.Flanker && d.Orders[0].Role != Role.Bait);
    }

    // Nobody to be seen: how long do they wait, and what then?
    private static void Waiting()
    {
        var active = S.Active;
        S.Active = new HashSet<PlanKind> { PlanKind.HoldQuiet, PlanKind.Search, PlanKind.Poke };
        for (int seed = 0; seed < 100; seed++)
        {
            // 24 aliens that wander about, so that groups and leaders change all the time
            var r = new Random(seed);
            var units = Enumerable.Range(0, 24).Select(i => U(r.Next(40), r.Next(40), i % 5 == 0 ? "psyon.leader" : "psyon.soldier")).ToList();
            var m = new Memory(); var quiet = units.ToDictionary(u => u.Id, u => 0); int worst = 0;
            for (int round = 1; round <= 30; round++)
            {
                foreach (var d in Planner.Plan(units, N(), round, m, S, r)) foreach (var u in d.Group.Members) if (d.Plan == PlanKind.HoldQuiet) worst = Math.Max(worst, ++quiet[u.Id]);
                foreach (var u in units) u.At = new Tile(u.At.X + r.Next(-3, 4), u.At.Y + r.Next(-3, 4));
            }
            Check($"in 30 rounds without news nobody waits more than 3 ({worst})", worst <= 3);
        }
        var g = L(U(0, 0, "psyon.leader"), U(2, 0), U(0, 2)); var foe = E(30, 0); var memory = new Memory();
        S.Active.Remove(PlanKind.Poke); S.Patrol = 0;
        Planner.Plan(g, N(foe), 1, memory, S, new Random(1));
        var plans = Enumerable.Range(3, 6).Select(round => Planner.Plan(g, N(), round, memory, S, new Random(1))[0]).ToList();
        Check("lost sight of them: three rounds of waiting, then they go and look", plans.Take(3).All(d => d.Plan == PlanKind.HoldQuiet) && plans.Skip(3).All(d => d.Plan == PlanKind.Search && d.Anchor.Value.Equals(foe.At) && d.Orders.All(o => o.Role == Role.Seeker)));
        var seeker = plans.Last();
        Check("seekers go there", P(seeker, true, 9, 0) > P(seeker, true, 4, 0) && P(seeker, true, 4, 0) > 0 && P(seeker, true, 0, 9) == 0 && P(seeker, true, 14, 0) == 10);
        g[1].At = new Tile(27, 0); g[0].At = new Tile(25, 0); g[2].At = new Tile(24, 0);
        var there = Planner.Plan(g, N(), 9, memory, S, new Random(1))[0];
        Check("nobody there: back to the patrol", there.Plan == null && there.Orders.Count == 0);
        memory = new Memory(); Planner.Plan(g, N(E(60, 0)), 1, memory, S, new Random(1));
        for (int round = 3; round < 6; round++) Planner.Plan(g, N(), round, memory, S, new Random(1));
        Check("old news is no news", Planner.Plan(g, N(), 14, memory, S, new Random(1))[0].Plan == null);
        S.Patrol = 1; S.Active = active;
    }

    // Gather, then rush: over several rounds, with a leader who comes later, and after loading.
    private static void Rush()
    {
        var active = S.Active;
        S.Active = new HashSet<PlanKind> { PlanKind.GatherAndRush };
        List<Unit> Four(string kind = "sebillian.warrior") => L(U(0, 0, kind), U(2, 0, kind), U(0, 2, kind), U(2, 2, kind));
        void Go(List<Unit> l, int by) { foreach (var x in l) x.At = new Tile(x.At.X + by, x.At.Y); }
        var u = Four(); var foe = E(29, 0); var m = new Memory(); var dice = new Random(3);
        Decision Turn(int round, params Enemy[] e) => Planner.Plan(u, e.ToList(), round, m, S, dice).Single();
        bool All(Decision d, Role role) => d.Orders.All(o => o.Role == role);
        var a = Turn(4, foe);
        Check("too far: they gather", a.Plan == PlanKind.GatherAndRush && !a.Going && All(a, Role.Gatherer) && a.Rounds == 1);
        Go(u, 5); foe.Age = 1;
        var near = E(6, 24);
        var b = Turn(5, foe, near);
        Check("they gather on against the same man", b.Rounds == 2 && b.Target == foe.Id && All(b, Role.Gatherer));
        Go(u, 7); foe.Age = 2;
        var c = Turn(6, foe);
        Check("near enough, and nobody sees him any more: the rush", c.Rounds == 3 && c.Going && All(c, Role.Rusher) && c.Orders.Count == 4);
        foreach (var x in u) x.TimeUnitsMax = 8; // even if they were late now
        foe.Age = 0;
        var d2 = Turn(7, foe);
        Check("once begun, all go on", d2.Rounds == 4 && d2.Going && All(d2, Role.Rusher));
        Check("after two rounds of rush they choose anew", Turn(8, foe).Rounds == 1);

        u = Four(); m = new Memory();
        for (int round = 4; round < 7; round++) Check("still far", !Turn(round, foe).Going);
        Check("three rounds of gathering are enough: they go", Turn(7, foe).Going);
        S.Active.Add(PlanKind.Poke);
        u = Four("secton.soldier"); m = new Memory(); int seed = Enumerable.Range(0, 200).First(i => Planner.Plan(u, N(foe), 4, new Memory(), S, new Random(i))[0].Plan == PlanKind.GatherAndRush);
        dice = new Random(seed); Turn(4, foe); Turn(5, foe); Turn(6, foe);
        Check("not the timid ones: they choose anew", Turn(7, foe).Rounds == 1);
        // two Sectons hid for twelve rounds
        for (int k = 0; k < 200; k++)
        {
            u = L(U(0, 0, "secton.soldier"), U(2, 0, "secton.soldier")); m = new Memory(); dice = new Random(k); int hidden = 0, since = 99;
            for (int round = 3; round <= 14; round++)
            {
                var d = Turn(round, foe); bool gathers = d.Plan == PlanKind.GatherAndRush && !d.Going;
                Check("no gathering again right after giving it up", !gathers || since > 2);
                if (gathers) { hidden++; if (hidden == 3) { since = 0; hidden = 0; } } else { since++; hidden = 0; }
            }
        }
        foreach (string kind in new[] { "secton.soldier", "sebillian.warrior" })
        {
            u = Four(kind); u[2].Searching = true; m = new Memory(); int rushes = 0;
            for (int k = 0; k < 40; k++) { m = new Memory(); dice = new Random(k); var d = Turn(1, foe); if (d.Plan == PlanKind.GatherAndRush) { rushes++; Check("in our base they rush at once", d.Going && All(d, Role.Rusher)); } }
            Check("and they do", rushes > 0);
        }
        S.Active.Remove(PlanKind.Poke);

        u = Four(); m = new Memory(); Turn(4, foe);
        u.Add(U(1, 1, "sebillian.officer"));
        var joined = Turn(5, foe);
        Check("a higher one joins: the plan goes on", joined.Rounds == 2 && joined.Group.Leader == u[4]);
        m = new Memory(); // a loaded game
        var loaded = Turn(6, foe);
        Check("after loading: chosen anew, gathered from the start", loaded.Rounds == 1 && !loaded.Going && loaded.Orders.Count == 5);
        var first = Four(); var second = Four(); u = first; m = new Memory(); Turn(4, foe);
        u = second; m = new Memory();
        Check("nothing stays behind anywhere", Turn(4, foe).Rounds == 1);

        var rusher = D(PlanKind.GatherAndRush, Role.Rusher, U(0, 0), new Tile(20, 0));
        Check("rush, after the shot: nearer, in cover if there is any", P(rusher, false, 10, 0, 1, 1) > P(rusher, false, 10, 0, 1) && P(rusher, false, 0, 0, 0, 1) == 0);
        S.Active = active;
    }

    private static void Losses()
    {
        var active = S.Active;
        S.Active = new HashSet<PlanKind> { PlanKind.Poke };
        List<Unit> Four() => L(U(0, 0, "psyon.leader"), U(2, 0), U(0, 2), U(2, 2));
        var foes = N(E(14, 0), E(15, 0), E(16, 0), E(17, 0));
        var u = Four(); var others = L(U(-30, 0), U(-30, 2)); var m = new Memory();
        Decision Turn(int round) => Planner.Plan(u.Concat(others).ToList(), foes, round, m, S, new Random(1)).Single(d => d.Group.Leader == u[0]);
        Check("they fight", Turn(4).Plan == PlanKind.Poke);
        u.RemoveAt(3); S.Active = new HashSet<PlanKind> { PlanKind.FallBack };
        Check("one of four down: no flight", Turn(5).Plan == null);
        u.RemoveAt(2);
        var away = Turn(6);
        Check("half of them down: back to the others", away.Plan == PlanKind.FallBack && away.Anchor.Value.X == -30 && away.Orders.All(o => o.Role == Role.Runner));
        Check("for three rounds at most", Turn(7).Rounds == 2 && Turn(8).Rounds == 3 && Turn(9).Plan == null && Turn(10).Plan == null);
        u = Four(); m = new Memory(); Turn(4); u.RemoveRange(2, 2); Turn(5);
        others[0].At = new Tile(1, 4); others[1].At = new Tile(3, 4);
        Check("they have found the others: over", Turn(6).Plan != PlanKind.FallBack);
        others = L(U(-30, 0, bound: "task")); u = Four(); m = new Memory(); Turn(4); u.RemoveRange(2, 2);
        Check("no other group: to whoever is left", Turn(5).Anchor.Value.X == -30);
        int fled = 0;
        for (int k = 0; k < 100; k++)
        {
            S.Active = new HashSet<PlanKind> { PlanKind.PinAndFlank, PlanKind.Poke, PlanKind.FallBack };
            u = Four(); m = new Memory(); var dice = new Random(k);
            Decision Next(int round) => Planner.Plan(u.Concat(others).ToList(), foes, round, m, S, dice).Single(d => d.Group.Leader == u[0]);
            Next(4); u.RemoveRange(2, 2); if (Next(5).Plan == PlanKind.FallBack) { fled++; for (int round = 6; round < 12; round++) Next(round); }
        }
        Check($"half of them down in the middle of another plan: some run, some stand ({fled} of 100)", fled > 25 && fled < 90);
        S.Active = new HashSet<PlanKind> { PlanKind.FallBack };
        others.Clear(); u = Four(); m = new Memory(); Turn(4); var gone = u.GetRange(2, 2);
        gone[0].At = new Tile(30, 0); gone[1].At = new Tile(31, 0); u.RemoveRange(2, 2); others = gone;
        Check("who walked away is not dead", Turn(5).Plan == null);
        S.Active = active;
    }

    private static void SharedTarget()
    {
        var g = Groups.Build(L(U(0, 0), U(2, 0)), S)[0];
        var near = E(8, 0); var hurt = E(12, 0); hurt.Hurt = true; var old = E(3, 0, 2); var civilian = E(4, 0); civilian.Harmless = true;
        Check("a hurt man before a nearer one; nobody unseen, no civilian", Rules.Targets(g, N(near, hurt, old, civilian)).SequenceEqual(new[] { hurt, near }));
        Check("nobody known, no target", Rules.Targets(g, N(old)).Count == 0);
        foreach (bool h in new[] { false, true }) foreach (bool p in new[] { false, true }) foreach (bool o in new[] { false, true })
        {
            float x = Rules.Preference(h, p, o, S.SharedTarget);
            Check("between 1 and 1.25", x > 1 && x <= 1.2501f);
            Check("more for each weakness", h || x < Rules.Preference(true, p, o, S.SharedTarget));
        }
        Check("the most: hurt, pinned and open", Math.Abs(Rules.Preference(true, true, true, S.SharedTarget) - 1.25f) < 1e-4);
    }

    // The Scuttler (servitor.elite): at a machine they know of, past every man; else he waits, but not for ever.
    private static void Hunters()
    {
        Unit bug = U(0, 0, "servitor.elite", tu: 90), friend = U(1, 0), other = U(2, 0);
        var man = E(8, 0); var tank = E(16, 6); tank.Machine = true;
        Decision Of(List<Enemy> foes, int round, Memory m = null) => Planner.Plan(L(bug, friend, other), foes, round, m ?? new Memory(), S, new Random(1)).FirstOrDefault(d => d.Group.Members.Contains(bug));
        Check("he is in no group", Groups.Build(L(bug, friend, other), S).Single().Members.Count == 2);
        var d1 = Of(N(man, tank), 5);
        Check("he runs at the machine, not at the nearer man", d1.Plan == PlanKind.GatherAndRush && d1.Going && d1.Target == tank.Id && d1.Orders.Single().Role == Role.Rusher && d1.Targets.Single() == tank && d1.Group.Members.Count == 1);
        Check("its number is his own", Planner.Plan(L(bug, friend, other, U(3, 1, "servitor.elite")), N(tank), 5, new Memory(), S, new Random(1)).Select(d => d.Group.Number).Distinct().Count() == 3);
        float At(int x, int y) => Bias.Of(d1, d1.Orders[0], true, new Spot { At = new Tile(x, y), Seen = 2 }, S);
        Check("the nearer to it the more points", At(14, 5) > At(8, 3) && At(8, 3) > At(0, 0) && At(-5, 0) == 0);
        Check("he passes up a poor shot on the way", Rules.WorthTheWay(d1, d1.Orders[0], bug.At, new Spot { At = new Tile(12, 5), Seen = 1 }, At(12, 5), At(0, 0)));
        tank.Age = 2; Check("not at an old sighting", Of(N(man, tank), 5).Plan == PlanKind.HoldQuiet); tank.Age = 0;
        Check("not in the opening", Of(N(man, tank), 1).Plan == PlanKind.HoldQuiet);
        tank.At = new Tile(40, 0); Check("not across the whole map", Of(N(man, tank), 5).Plan == PlanKind.HoldQuiet); tank.At = new Tile(16, 6);
        var m1 = new Memory(); var waits = Enumerable.Range(5, 6).Select(r => Of(N(man), r, m1)?.Plan).ToList();
        Check("without a machine he waits three rounds, then the game alone", waits.Take(S.HoldRounds).All(p => p == PlanKind.HoldQuiet) && waits.Skip(S.HoldRounds).All(p => p == null));
        Check("and goes when one turns up", Of(N(man, tank), 11, m1).Plan == PlanKind.GatherAndRush);
        bug.Pinned = true; Check("pinned he stays down", Of(N(tank), 5).Orders.Single().Role == Role.Watcher); bug.Pinned = false;
        bug.Bound = "objective"; Check("bound he has no order", Of(N(tank), 5) == null); bug.Bound = null;
        Check("the Swarm Drone has none either, it is alone by nature", S.IsAlone(U(0, 0, "drone.drone")) && !S.IsHunter(U(0, 0, "drone.drone")));
    }

    // intensity 0 = nothing of this module; between 0 and 1 points and shared target go down together.
    private static void Intensity(bool fail)
    {
        float was = S.Intensity;
        var tank = E(12, 4); tank.Machine = true;
        var units = Enumerable.Range(0, 12).Select(i => U(i % 4 * 2, i / 4 * 2, i == 0 ? "servitor.elite" : "sebillian.warrior")).ToList();
        S.Intensity = 0; if (fail) S.Intensity = 0.01f;
        for (int i = 0; i < 40; i++) Check("intensity 0: no orders", Planner.Plan(units, N(E(14, 0), tank), 5, new Memory(), S, new Random(i)).Count == 0);
        Check("and no shared target", S.Shared == 1);
        S.Intensity = 0.5f; Check("half: 1.125", Math.Abs(S.Shared - (1 + (S.SharedTarget - 1) / 2)) < 1e-5 && Planner.Plan(units, N(E(14, 0), tank), 5, new Memory(), S, new Random(1)).Count > 1);
        S.Intensity = 1; Check("full: as it stands in the file", Math.Abs(S.Shared - S.SharedTarget) < 1e-5);
        S.Intensity = was;
    }

    // Small fights without the game: the value of a tile as the game gives it (cover, sight, a little chance) with our points, eight rounds each. The plan has to show.
    private static void Fields()
    {
        int flanked = 0, front = 0, hid = 0, hidAlone = 0, moved = 0; const int GAMES = 400;
        for (int seed = 0; seed < GAMES; seed++)
        {
            var r = new Random(seed);
            var cover = new float[40, 40]; var wall = new bool[40, 40];
            for (int i = 0; i < 45; i++) wall[r.Next(40), r.Next(40)] = true;
            // Low cover on the side of the enemy: good to shoot from, but he still sees the tile.
            var chance = new float[40, 40];
            for (int x = 0; x < 40; x++) for (int y = 0; y < 40; y++) { cover[x, y] = r.Next(12) == 0 ? 1 : 0; chance[x, y] = (float)r.NextDouble(); }
            var foe = new Tile(28, 20); wall[28, 20] = false;
            bool Sees(int x, int y) { int n = Math.Max(Math.Abs(x - foe.X), Math.Abs(y - foe.Y)); for (int i = 1; i < n; i++) if (wall[foe.X + (x - foe.X) * i / n, foe.Y + (y - foe.Y) * i / n]) return false; return true; }
            var sees = new bool[40, 40];
            for (int x = 0; x < 40; x++) for (int y = 0; y < 40; y++) sees[x, y] = Sees(x, y);
            Tile Pick(Decision d, Tile from, bool attack, bool ours)
            {
                Tile best = from; float top = float.MinValue;
                for (int x = Math.Max(0, from.X - 8); x <= Math.Min(39, from.X + 8); x++) for (int y = Math.Max(0, from.Y - 8); y <= Math.Min(39, from.Y + 8); y++)
                {
                    if (wall[x, y] || new Tile(x, y).To(foe) < 3) continue;
                    bool s = sees[x, y], shot = s && new Tile(x, y).To(foe) < 18;
                    float v = (attack ? shot ? 15 : 0 : 0) + cover[x, y] * (attack ? 6 : 20) - (s ? 2 : 0) + chance[x, y];
                    if (ours) v += P(d, attack, x, y, s ? 1 : 0, cover[x, y], shot);
                    if (v > top) { top = v; best = new Tile(x, y); }
                }
                return best;
            }
            foreach (bool ours in new[] { false, true })
            {
                var man = U(10, 20); var d = D(PlanKind.PinAndFlank, Role.Flanker, man, foe, 1, new Tile(10, 20));
                bool round = false;
                for (int i = 0; i < 8; i++) { man.At = Pick(d, man.At, true, ours); round |= Bias.Angle(foe, new Tile(10, 20), man.At) >= 60; }
                if (round) { if (ours) flanked++; else front++; }
                man = U(14, 20); d = D(PlanKind.Poke, Role.Shooter, man, foe);
                man.At = Pick(d, man.At, true, ours);
                var after = Pick(d, man.At, false, ours);
                if (!sees[after.X, after.Y]) { if (ours) hid++; else hidAlone++; }
                if (ours && !after.Equals(man.At)) moved++;
            }
        }
        Console.WriteLine($"{GAMES} small fights: got round the enemy {flanked}, without the plan {front}; out of sight after the shot {hid}, without {hidAlone}");
        Check("flankers get round", flanked > GAMES * 0.6 && flanked > front * 1.5);
        Check("who pokes ends out of sight", hid > GAMES * 0.95 && hid > hidAlone);
    }

    // Whole missions with everything that happens in them, as the module plays them: no exception, everybody has his place, and no waiting beside the enemy.
    private static void Missions(bool fail)
    {
        string[] kinds = { "secton.soldier", "secton.leader", "sebillian.warrior", "sebillian.officer", "psyon.soldier", "psyon.engineer", "psyon.elite", "brute.guard", "mantid.warrior", "andron.soldier", "wraith.soldier", "servitor.elite", "reaper.reaper", "drone.gundrone", "praetorian.blade" };
        int held = 0, longGuards = 0, longest = 0; string guard = "";
        const int SIZE = 60; int GAMES = int.TryParse(Environment.GetEnvironmentVariable("XO_GAMES"), out int few) ? few : 2000, broken = 0, turns = 0, near = 0, planned = 0, worst = 0, waits = 0, guarded = 0, pairs = 0, crowd = 0, grouped = 0; string first = "", how = "";
        int corners = 0; var stops = new Dictionary<string, int>(); var used = new SortedDictionary<PlanKind, int>(); var draws = new SortedDictionary<PlanKind, int>(); var why = new SortedDictionary<string, int>(); var who = new Dictionary<(string, PlanKind), int>(); var shows = new SortedDictionary<PlanKind, (int All, int Tile, int Patrol, int Any)>();
        for (int game = 0; game < GAMES; game++)
        {
            var r = new Random(game); bool ground = game % 4 == 0, defence = game % 5 == 0; // every fourth with walls and lines of sight, the others with random steps
            var wall = new bool[SIZE, SIZE]; for (int i = 0; i < 260; i++) wall[r.Next(SIZE), r.Next(SIZE)] = true;
            bool Line(Tile a, Tile b) { int n = Math.Max(Math.Abs(a.X - b.X), Math.Abs(a.Y - b.Y)); for (int i = 1; i < n; i++) if (wall[a.X + (b.X - a.X) * i / n, a.Y + (b.Y - a.Y) * i / n]) return false; return true; }
            Tile Free(int x0, int y0, int by) { while (true) { int x = x0 + r.Next(-by, by + 1), y = y0 + r.Next(-by, by + 1); if (x >= 0 && y >= 0 && x < SIZE && y < SIZE && !wall[x, y]) return new Tile(x, y); } }
            var land = Map(wall, r.Next(3) == 0 ? (Tile?)null : new Tile(r.Next(6, 54), r.Next(2) == 0 ? 5 : 54));
            string race = r.Next(3) == 0 ? null : kinds[r.Next(kinds.Length)].Split('.')[0]; var one = race == null ? null : kinds.Where(k => k.StartsWith(race + ".")).ToArray(); // most crews are of one race
            Unit New() { string k = one != null && r.Next(6) > 0 ? one[r.Next(one.Length)] : kinds[r.Next(kinds.Length)]; var p = Free(30, 30, 30); bool blade = k == "reaper.reaper" || k == "praetorian.blade"; var u = U(p.X, p.Y, k, melee: blade, bound: r.Next(12) == 0 ? "task" : null, tu: r.Next(50, 70)); u.Searching = defence; return u; }
            var side = Enumerable.Range(0, r.Next(3, 26)).Select(i => New()).ToList();
            int cx = r.Next(8, 52), cy = r.Next(8, 52);
            var men = Enumerable.Range(0, r.Next(1, 14)).Select(i => { var p = Free(cx, cy, 6); return E(p.X, p.Y, 9); }).ToList();
            var believed = new Dictionary<int, (Tile At, int Round)>(); var saw = new Dictionary<int, int>(); var idle = new Dictionary<int, int>(); var story = new Dictionary<int, string>(); var ghost = new HashSet<int>();
            var memory = new Memory();
            for (int round = 1; round <= 14; round++)
            {
                void Look() { foreach (var u in side) foreach (var m in men) if (u.At.To(m.At) <= Rules.SIGHT && Line(u.At, m.At)) { believed[m.Id] = (m.At, round); saw[u.Id] = round; } }
                Look();
                foreach (var u in side) { var me = u; me.Reaches = id => men.Any(m => m.Id == id && m.At.To(me.At) <= Rules.SIGHT && Line(me.At, m.At)); u.Seen = saw.TryGetValue(u.Id, out int s0) && s0 == round; u.Pinned = u.Seen && r.Next(8) == 0; if (u.Seen && r.Next(3) == 0) u.Health -= r.Next(5, 40); }
                side.RemoveAll(u => u.Health <= 0);
                if (r.Next(6) == 0) side.Add(New());
                var known = men.Where(m => believed.ContainsKey(m.Id) && round - believed[m.Id].Round <= 3).Select(m => new Enemy { Id = m.Id, At = believed[m.Id].At, Age = round - believed[m.Id].Round, Hurt = m.Hurt, Harmless = m.Harmless, Machine = m.Id % 5 == 0 }).ToList();
                List<Decision> ds;
                try { ds = Planner.Plan(side, known, round, memory, S, r, land); }
                catch (Exception e) { broken++; if (first == "") first = $"mission {game}, round {round}: {e.GetType().Name} {e.StackTrace.Split('\n')[0].Trim()}"; break; }
                turns++;
                if (ds.SelectMany(d => d.Group.Members).GroupBy(u => u.Id).Any(g => g.Count() > 1) || ds.Any(d => d.Plan != null && (!S.Active.Contains(d.Plan.Value) || d.Orders.Count != d.Group.Members.Count))) broken++;
                if (game % 12 == 0) foreach (var d in ds) if (d.Plan != null && d.Rounds == 1 && d.Nearest <= Planner.FAR && Planner.Corner(d.Group, known.Where(e => !e.Harmless).ToList(), land) != null)
                {
                    var g = d.Group; void Stop(string w) => stops[w] = (stops.TryGetValue(w, out int n9) ? n9 : 0) + 1;
                    corners++; if (d.Plan == PlanKind.BaitAndAmbush) { Stop("DRAWN"); continue; }
                    int seenBy = g.Members.Count(u => u.Seen), guns = g.Members.Count(u => u.Armed && !u.Melee);
                    if (defence) Stop("our base"); else if (guns < 2) Stop("fewer than two guns"); else if (!g.Members.Any(u => Planner.CanBait(u, S))) Stop("nobody can be the bait"); else if (d.Nearest <= 6) Stop("nearer than 6"); else if (d.Nearest > 24) Stop("farther than 24");
                    else if (seenBy == 1) Stop("one seen"); else if (seenBy > 1) Stop("more seen"); else if (d.Why != "guns" && !d.Why.StartsWith("three") && !d.Why.StartsWith("maj") && !d.Why.StartsWith("two,") && !d.Why.StartsWith("melee")) Stop("follows: " + d.Why); else Stop("another plan drawn or resting");
                }
                foreach (var d in ds) if (d.Plan != null)
                {
                    if (d.Rounds == 1 && d.Group.Members.Count > 1) draws[d.Plan.Value] = (draws.TryGetValue(d.Plan.Value, out int n1) ? n1 : 0) + 1;
                    if (d.Rounds == 1) why[$"{d.Plan}: {d.Why}"] = (why.TryGetValue($"{d.Plan}: {d.Why}", out int n3) ? n3 : 0) + 1;
                    foreach (var u in d.Group.Members.Where(u => ground && d.Rounds == 1)) who[(u.Species, d.Plan.Value)] = (who.TryGetValue((u.Species, d.Plan.Value), out int n2) ? n2 : 0) + 1;
                    if (d.Plan == PlanKind.StrikeRear && round < S.RearRound || d.Rounds > (d.Plan == PlanKind.BaitAndAmbush ? 4 : d.Plan == PlanKind.StrikeRear ? 6 : 99) || d.Plan == PlanKind.BaitAndAmbush && (d.Way == null || d.Orders.Count(o => o.Role == Role.Bait) != 1)) { broken++; if (first == "") first = $"mission {game}, round {round}: {d.Plan} for {d.Rounds} rounds, {string.Join(" ", d.Orders.Select(o => o.Role))}"; }
                }
                foreach (var d in ds) if (d.Plan == PlanKind.PinAndFlank && d.Group.Members.Count == 2) { pairs++; if (d.Orders.Count(o => o.Role == Role.Flanker) != 1 || !d.Orders.Any(o => o.Role == Role.Pinner && o.Unit.Reaches(d.Target))) broken++; }
                foreach (var d in ds) { if (d.Nearest <= 25) { near++; if (d.Plan != null) planned++; } if (d.Plan != null) used[d.Plan.Value] = (used.TryGetValue(d.Plan.Value, out int n) ? n : 0) + 1; }
                var fresh = known.Where(e => e.Age < 2).ToList();
                foreach (var u in side.Where(u => u.Bound == null && !S.IsAlone(u) && fresh.Any(e => e.At.To(u.At) <= 25))) { crowd++; if (ds.Any(d => d.Group.Members.Contains(u))) grouped++; }
                if (!ground) { foreach (var u in side) u.At = Free(u.At.X, u.At.Y, 5); if (men.Count > 1 && r.Next(5) == 0) { memory.Fallen.Add(men[0].Id); men.RemoveAt(0); } continue; }
                foreach (var u in side)
                {
                    var d = ds.FirstOrDefault(x => x.Plan != null && x.Group.Members.Contains(u)); var o = d?.Orders.First(x => x.Unit == u);
                    Tile was = u.At; bool shot = false, contact = saw.TryGetValue(u.Id, out int s1) && round - s1 <= 3;
                    bool stays = d != null && o.Role != Role.Free && (d.Plan != PlanKind.Poke || d.Advance && o.Role == Role.Shooter); // Steer.Patrol
                    bool other = false;
                    if (u.Bound != null || u.Pinned) { }
                    else if (!contact && !stays) u.At = Free(u.At.X, u.At.Y, 6);
                    else for (int step = 0; step < 3; step++)
                    {
                        bool holds = o != null && Rules.HoldsFire(d, o, u.At, men.Where(m => u.At.To(m.At) <= Rules.SIGHT && Line(u.At, m.At)).Select(m => m.At), u.Hit, S);
                        bool attack = !shot && contact && !holds; int reach = step == 0 ? 9 : 5; Tile best = u.At; float top = float.MinValue, alone = float.MinValue; Tile vanilla = u.At;
                        if (o != null) { o.Met = shot; o.Shown = shot || step > 0 && d.Plan == PlanKind.BaitAndAmbush && known.Any(e => e.At.To(u.At) <= Rules.SIGHT && Line(u.At, e.At)); }
                        for (int x = Math.Max(0, u.At.X - reach); x <= Math.Min(SIZE - 1, u.At.X + reach); x++) for (int y = Math.Max(0, u.At.Y - reach); y <= Math.Min(SIZE - 1, u.At.Y + reach); y++)
                        {
                            if (wall[x, y] || men.Any(m => m.At.X == x && m.At.Y == y)) continue;
                            var t = new Tile(x, y); int seen = known.Count(e => e.At.To(t) <= Rules.SIGHT && Line(t, e.At)); float cover = (x * 7 + y * 13) % 11 == 0 ? 1 : 0;
                            float v = (attack && (u.Melee ? men.Any(m => m.At.To(t) <= 2) : seen > 0) ? 15 : 0) + cover * (attack ? 6 : 15) - 2 * Math.Min(5, seen) + (x * 31 + y * 17) % 7 / 7f;
                            if (v > alone) { alone = v; vanilla = t; }
                            if (o != null) { var from = o.Unit.At; v += Bias.Of(d, o, attack, new Spot { At = t, Seen = seen, Cover = cover, Shot = attack && seen > 0 }, S); }
                            if (v > top) { top = v; best = t; }
                        }
                        other |= !best.Equals(vanilla); u.At = best;
                        var man = men.Where(m => u.At.To(m.At) <= (u.Melee ? 2 : Rules.SIGHT) && Line(u.At, m.At)).OrderBy(m => m.At.To(u.At)).FirstOrDefault();
                        if (man == null) { if (step > 0 && o?.Role != Role.Bait) break; continue; }
                        saw[u.Id] = round; believed[man.Id] = (man.At, round); contact = true;
                        if (o != null && Rules.HoldsFire(d, o, u.At, men.Where(m => u.At.To(m.At) <= Rules.SIGHT && Line(u.At, m.At)).Select(m => m.At), u.Hit, S)) { held++; continue; }
                        if (!shot) { shot = true; if (men.Count > 1 && r.Next(9) == 0) { memory.Fallen.Add(man.Id); men.Remove(man); } }
                    }
                    if (d != null && o.Role != Role.Free && u.Bound == null && !u.Pinned)
                    {
                        shows.TryGetValue(d.Plan.Value, out var w0); bool home = stays && !contact;
                        shows[d.Plan.Value] = (w0.All + 1, w0.Tile + (other ? 1 : 0), w0.Patrol + (home ? 1 : 0), w0.Any + (other || home ? 1 : 0));
                    }
                    // A known enemy, and neither a shot nor a step towards him.
                    bool counts = d != null && (d.Advance || round > S.OpeningRounds) && d.Nearest <= Planner.FAR && d.Plan != PlanKind.FallBack && o.Role != Role.Free && !S.IsShy(u) && u.Bound == null;
                    bool closer = fresh.Any(e => u.At.To(e.At) <= was.To(e.At) - 1);
                    // He keeps his gun on a place where one was seen. The game too forgets a sighting only after three rounds, not when the place is seen empty.
                    bool guards = counts && !shot && !closer && known.Any(e => e.Age > 0 && e.At.To(u.At) <= Rules.SIGHT && Line(u.At, e.At) && !men.Any(m => m.Id == e.Id && m.At.Equals(e.At)));
                    if (!counts || shot || closer) { idle.Remove(u.Id); story.Remove(u.Id); ghost.Remove(u.Id); continue; }
                    if (guards) { guarded++; ghost.Add(u.Id); }
                    idle[u.Id] = (idle.TryGetValue(u.Id, out int w) ? w : 0) + 1; story[u.Id] = (story.TryGetValue(u.Id, out string h) ? h : $"mission {game}, {u.Kind}") + $"; r{round} {d.Plan} {o.Role} {was}-{u.At}, enemy {fresh.Min(e => e.At.To(u.At)):0}{(u.Pinned ? " pinned" : "")}{(d.Advance ? "" : " opening")}";
                    if (idle[u.Id] > 4 && ghost.Contains(u.Id)) { if (idle[u.Id] == 5) { longGuards++; } if (idle[u.Id] > longest) { longest = idle[u.Id]; guard = story[u.Id]; } continue; }
                    if (idle[u.Id] > 4) waits++;
                    if (idle[u.Id] > worst) { worst = idle[u.Id]; how = story[u.Id]; }
                }
                for (int i = 0; i < men.Count; i++) if (r.Next(3) == 0) men[i].At = Free(men[i].At.X, men[i].At.Y, 3);
            }
        }
        Console.WriteLine($"{GAMES} missions, {turns} alien turns: {planned} of {near} group turns near an enemy have a plan, {grouped} of {crowd} aliens there are in a group; longest without a shot or a step towards him {worst} rounds; {string.Join(", ", used.Select(p => p.Key + " " + p.Value))}");
        var plans = draws.Keys.ToList();
        Console.WriteLine($"a corner in {corners} draws near an enemy; bait: " + string.Join(", ", stops.OrderByDescending(p => p.Value).Select(p => $"{p.Key} {p.Value * 100.0 / corners:0.#} %")));
        Console.WriteLine("drawn: " + string.Join(", ", draws.Select(p => $"{p.Key} {p.Value * 100.0 / draws.Values.Sum():0.#} %")));
        Console.WriteLine("why: " + string.Join("; ", why.Select(w => $"{w.Key} {w.Value}")));
        Console.WriteLine($"{"by species, %",-14}" + string.Concat(plans.Select(p => $"{p,15}")));
        foreach (string kind in who.Keys.Select(k => k.Item1).Distinct().OrderBy(k => k))
        {
            double all = plans.Sum(p => who.TryGetValue((kind, p), out int n) ? n : 0);
            Console.WriteLine($"{kind,-14}" + string.Concat(plans.Select(p => $"{(who.TryGetValue((kind, p), out int n) ? n * 100 / all : 0),15:0.#}")));
        }
        // Running away and searching are not up to the dice but to the fight: Search was at 1.9 % once plans without a way round were drawn again (1.17.9), 1618 rounds of it.
        Check("every plan is drawn often enough", plans.Count == 8 && plans.All(p => draws[p] >= draws.Values.Sum() * (p == PlanKind.FallBack ? 0.005 : p == PlanKind.Search ? 0.015 : 0.02)));
        Console.WriteLine("differs from the game alone, by unit turns: " + string.Join("; ", shows.Select(p => $"{p.Key} {p.Value.Any * 100 / p.Value.All} % of {p.Value.All} (tile {p.Value.Tile}, no patrol {p.Value.Patrol})")));
        Check("every plan shows in at least half of the unit turns, poke (nearly what the game does by itself) in a quarter", shows.Count >= 8 && shows.All(p => p.Value.Any * (p.Key == PlanKind.Poke ? 4 : 2) >= p.Value.All));
        if (worst > 4) Console.WriteLine($"{waits} rounds too long: " + how);
        Check("no mission breaks the planning: " + first, broken == 0);
        Check($"pairs flank ({pairs} times), and the pinner always has a shot", pairs > 100);
        Console.WriteLine($"pairs that pin and flank: {pairs}");
        Console.WriteLine($"{held} times one had a man before him and held his fire");
        Console.WriteLine($"{guarded} unit turns on guard over a place where somebody was; {longGuards} times one stood longer than four rounds with such a turn among them, at most {longest}: {guard}");
        // Allowed openly: 3 measured in 2000 missions, the longest 6 rounds; the reviewer has looked at all three and found them harmless. More than 5, or longer than 7 rounds, is a fault.
        Check("standing on guard for more than four rounds stays the rare case", longGuards <= Math.Max(1, GAMES * 5 / 2000) && longest <= 7);
        Check("near a known enemy nearly every group has a plan", planned >= near * 0.9 && near > 1000);
        Check("and most of those who could be are in a group", grouped >= crowd * 0.5);
        // Four rounds of gathering after a round in which he came to no shot: five, 4 times in 2000 missions (1.19.0).
        Check("nobody waits beside a known enemy for more than four rounds, a fifth is the rare case", worst <= (fail ? 0 : 5) && waits <= Math.Max(1, GAMES / 200));
    }

    // The shooting has begun: who is not in it goes to one place out of sight, strikes when three can shoot in the same turn, and nobody waits for ever.
    private static void Gathering(bool fail)
    {
        var released = S.Active; S.Active = new HashSet<PlanKind>(released) { PlanKind.Muster }; // written, not released (2026-12-28)
        // a long wall at x = 20 with an end at y = 40: the men in front of it, they behind it
        var wall = new bool[60, 60]; for (int y = 0; y < 40; y++) wall[20, y] = true; var land = Map(wall); var men = N(E(10, 20), E(11, 21), E(10, 22), E(12, 20), E(12, 22), E(11, 19));
        var units = L(U(34, 12, "cleaner.soldier"), U(46, 20, "cleaner.soldier"), U(34, 32, "cleaner.soldier"), U(47, 34, "cleaner.soldier"));
        Check("nobody gathers before the shooting", Planner.Plan(units, N(), 1, new Memory(), S, new Random(1), land).All(d => d.Plan != PlanKind.Muster));
        var memory = new Memory(); var ds = Planner.Plan(units, men, 1, memory, S, new Random(1), land); var all = ds.Where(d => d.Plan == PlanKind.Muster).ToList();
        Check("far from each other: all four go to one place, in the first round already", all.Sum(d => d.Orders.Count) == 4 && all.Select(d => d.Anchor).Distinct().Count() == 1 && all.SelectMany(d => d.Orders).All(o => o.Role == Role.Joiner));
        Check("out of sight, and not beside the men", men.All(m => m.At.To(all[0].Anchor.Value) > Planner.NEAR && !land.Line(m.At, all[0].Anchor.Value)));
        var one = all.SelectMany(d => d.Orders.Select(o => (d, o))).OrderByDescending(x => x.d.Path[x.o.Unit.At]).First();
        float P(Tile t, int seen = 0) => Bias.Of(one.d, one.o, false, new Spot { At = t, Seen = seen, Cover = 0 }, S);
        var next = one.d.Path.Where(t => t.Key.To(one.o.Unit.At) <= 8).OrderBy(t => t.Value).First().Key;
        Check("he goes there, not where he is seen", P(next) > 15 && P(next, 1) == 0 && P(one.o.Unit.At) <= 5 && P(new Tile(21, 20)) < 0);
        // They stand at the end of the wall: three who can step round it and shoot strike together, one alone waits.
        var near = N(E(12, 44), E(11, 45), E(10, 44), E(12, 46), E(11, 47), E(10, 46)); var ready = L(U(24, 34, "cleaner.soldier"), U(25, 33, "cleaner.soldier"), U(23, 33, "cleaner.soldier"), U(48, 14, "cleaner.soldier"), U(50, 14, "cleaner.soldier"));
        memory = new Memory(); ds = Planner.Plan(ready, near, 1, memory, S, new Random(1), land);
        if (Environment.GetEnvironmentVariable("XO_WHY") != null) Console.WriteLine("strike: " + string.Join("; ", ready.Select(u => $"{u.At} seen {u.Seen}")) + " | " + string.Join("; ", ds.Select(d => $"{d.Plan} {d.Why} x{d.Group.Members.Count}")) + " | " + string.Join(" ", memory.Rallies.Select(p => p.At + ":" + p.Units.Count)));
        Check("three strike in the same turn", memory.Strikes.Count == 3 && ds.Where(d => d.Group.Members.Any(u => memory.Strikes.Contains(u.Id))).All(d => d.Plan != PlanKind.Muster && d.Plan != PlanKind.HoldQuiet && d.Advance));
        Check("the two far off do not", ds.Where(d => d.Group.Members.Contains(ready[4])).All(d => d.Plan == PlanKind.Muster));
        memory = new Memory(); Planner.Plan(ready.Skip(2).ToList(), near, 1, memory, S, new Random(1), land);
        Check("one of three alone does not", memory.Strikes.Count == 0);
        // Whoever has shot goes out of sight, towards the others; against few he may stay.
        var shot = new Decision { Group = new Group { Leader = ready[0], Members = ready }, Plan = PlanKind.PinAndFlank, Anchor = near[0].At, Base = ready[0].At, Outgunned = true, Advance = true, Men = near.Select(e => e.At).ToList() };
        var pinner = new Order { Unit = ready[0], Role = Role.Pinner, Met = true };
        Check("outgunned: out of their sight after the shot", Bias.Of(shot, pinner, false, new Spot { At = new Tile(23, 34) }, S) > Bias.Of(shot, pinner, false, new Spot { At = new Tile(22, 40), Seen = 3, Cover = 1 }, S));
        shot.Outgunned = fail; Check("else he keeps them in view", Bias.Of(shot, pinner, false, new Spot { At = new Tile(22, 40), Seen = 1, Cover = 1 }, S) > Bias.Of(shot, pinner, false, new Spot { At = new Tile(23, 34) }, S));
        // Placed before the mission: in the first round nobody walks off, whatever the dice say; from the second on they are like all others.
        var placed = L(U(34, 12), U(36, 14), U(33, 15)); foreach (var u in placed) u.Settled = !fail;
        var first = Enumerable.Range(0, 60).Select(i => Planner.Plan(placed, N(), 1, new Memory(), S, new Random(i), land)).ToList();
        Check("who has been placed holds quiet in round 1", first.All(d => d.Count == 1 && d[0].Plan == PlanKind.HoldQuiet));
        Check("and stays on his tile", first[0][0].Orders.All(o => Bias.Of(first[0][0], o, false, new Spot { At = o.Unit.At }, S) > Bias.Of(first[0][0], o, false, new Spot { At = new Tile(o.Unit.At.X + 4, o.Unit.At.Y), Cover = 1 }, S)));
        // Nobody comes: they do not wait for ever.
        memory = new Memory(); int waited = 0, most = 0; for (int round = 1; round <= 14; round++) { ds = Planner.Plan(units, men, round, memory, S, new Random(round), land); bool waits = ds.Any(d => d.Group.Members.Contains(units[0]) && (d.Plan == PlanKind.Muster || d.Plan == PlanKind.HoldQuiet && !d.Closer)); waited = waits ? waited + 1 : 0; most = Math.Max(most, waited); }
        Check($"four rounds of waiting at most ({most})", most <= 4);
        var off = S.Active; S.Active = new HashSet<PlanKind>(off.Where(p => p != PlanKind.Muster)); Check("switched off: nobody gathers", Planner.Plan(units, men, 1, new Memory(), S, new Random(1), land).All(d => d.Plan != PlanKind.Muster && d.Path == null && !d.Outgunned)); S.Active = released;
    }

    // As tactics.json has it: only released plans are ever drawn.
    private static void Released()
    {
        var foes = N(E(14, 0), E(15, 2, 1), E(16, 4));
        var drawn = new HashSet<PlanKind>();
        var land = Map(House());
        for (int seed = 0; seed < 400; seed++) foreach (var d in Planner.Plan(L(U(12, 20), U(11, 21), U(12, 22)), N(E(27, 18)), 5, new Memory(), S, new Random(seed), land)) if (d.Plan != null) drawn.Add(d.Plan.Value);
        for (int seed = 0; seed < 400; seed++)
            foreach (var d in Planner.Plan(Enumerable.Range(0, 1 + seed % 9).Select(i => U(i % 4 * 2, i / 4 * 2)).ToList(), seed % 3 == 0 ? N() : foes, 5, new Memory(), S, new Random(seed)))
                if (d.Plan != null) drawn.Add(d.Plan.Value);
        Console.WriteLine("released: " + string.Join(", ", drawn.OrderBy(p => p)));
        drawn.Remove(PlanKind.Muster); // not up to the dice: Gathering()
        // these two need a past: Waiting() and Losses()
        Check("only released plans, and all of them", drawn.SetEquals(S.Active.Where(p => p != PlanKind.FallBack && p != PlanKind.Search && p != PlanKind.Muster)) && S.Active.Contains(PlanKind.FallBack) && S.Active.Contains(PlanKind.Search) && !S.Active.Contains(PlanKind.Muster));
    }

    // The settings screen: every mixture of the four rows plays eight rounds without a plan that is switched off, and the most is the file as it is.
    private static void Chosen(string file, bool fail)
    {
        string Say(Settings s) => string.Join(" ", s.LinkTiles, s.MaxSize, s.OpeningRounds, s.Parties, s.Apart, s.RearRound, s.HoldRounds, s.Help, s.Careful, s.Together, string.Join(",", s.Active.OrderBy(p => p)));
        Check("everything on is tactics.json", Say(Wishes.Apply(Reader.Load(file), fail, true, true, true)) == Say(Reader.Load(file)));
        Check("light is the teamwork of 2.2.0", Say(Wishes.Apply(Reader.Load(file), true, true, true, true)) == Say(Limits(Reader.Load(file))));
        var land = Map(House());
        for (int k = 0; k < 16; k++)
        {
            bool light = (k & 1) != 0, ambush = (k & 2) != 0, rear = (k & 4) != 0, help = (k & 8) != 0;
            var s = Wishes.Apply(Reader.Load(file), light, ambush, rear, help); var drawn = new HashSet<PlanKind>(); int silent = 0;
            for (int seed = 0; seed < 150; seed++)
            {
                var memory = new Memory(); var units = L(U(12, 20), U(11, 21), U(12, 22), U(30, 30), U(31, 31), U(29, 32));
                for (int round = 1; round <= 8; round++)
                {
                    var ds = Planner.Plan(units, seed % 3 == 0 ? N(E(27, 18)) : N(E(24, 20), E(25, 22, 1), E(26, 24)), round, memory, s, new Random(seed * 8 + round), land);
                    if (ds.Count == 0) silent++;
                    foreach (var d in ds) if (d.Plan != null) drawn.Add(d.Plan.Value);
                }
            }
            string what = $"light {light}, ambush {ambush}, rear {rear}, help {help}";
            Check(what + ": nothing that is switched off, everything else", silent == 0 && drawn.Contains(PlanKind.BaitAndAmbush) == ambush && drawn.Contains(PlanKind.StrikeRear) == rear && drawn.Contains(PlanKind.PinAndFlank) && drawn.Contains(PlanKind.Poke));
            Check(what + ": help", s.Help == (help && !light) && s.Together == (help && !light) && s.Careful == !light);
        }
    }

    // Two groups fight, a third one is shot at every round from 25 tiles: it shoots back, goes out of sight or moves, in every single round.
    private static void UnderFire()
    {
        var all = S.Active; int rounds = 0, idle = 0, holds = 0, armed = 0, blindIdle = 0;
        foreach (bool released in new[] { true, false })
        {
            if (released) S.Active = new HashSet<PlanKind>(all.Where(p => p != PlanKind.FallBack && p != PlanKind.Search)); // as shipped
            for (int seed = 0; seed < 200; seed++)
                foreach (bool known in new[] { true, false }) // do they know who it is?
                    foreach (string kind in new[] { "psyon.soldier", "praetorian.blade" })
                    {
                        var r = new Random(seed); bool blade = kind == "praetorian.blade";
                        var units = L(U(0, 0), U(1, 0), U(2, 0), U(0, 50), U(1, 50), U(2, 50));
                        var third = L(U(50, 25, kind, melee: blade, health: 5000), U(51, 25, kind, melee: blade, health: 5000), U(52, 25, kind, melee: blade, health: 5000));
                        units.AddRange(third);
                        var foes = N(E(10, 0), E(10, 50)); if (known) foes.Add(E(25, 25));
                        var m = new Memory();
                        for (int round = 1; round <= 10; round++)
                        {
                            if (round > 1) third[r.Next(3)].Health -= 5;
                            var d = Planner.Plan(units, foes, round, m, S, r).Single(x => x.Group.Members.Contains(third[0]));
                            if (round == 1) continue;
                            rounds++;
                            if (d.Plan == null) { if (known) idle++; else blindIdle++; }
                            if (known && !blade) { armed++; if (d.Plan == PlanKind.HoldQuiet) holds++; }
                        }
                    }
            S.Active = all;
        }
        Console.WriteLine($"under fire while two groups fight elsewhere: {rounds} rounds, without a plan {idle} (they know the man) and {blindIdle} (they do not), {holds} of {armed} with guns only held quiet");
        Check("under fire nobody is left without a plan", idle + blindIdle == 0);
        Check("and who has a gun and knows the man does not hold quiet", holds == 0);
    }

    // Somebody whom they never see hits one of them in every round in which they were not hiding.
    private static void Sniper()
    {
        var all = S.Active; S.Active = new HashSet<PlanKind>(all.Where(p => p != PlanKind.FallBack && p != PlanKind.Search)); // as shipped
        int rounds = 0, hits = 0, inARow = 0, most = 0;
        foreach (bool others in new[] { true, false }) // do two groups fight elsewhere?
            for (int seed = 0; seed < 300; seed++)
            {
                var r = new Random(seed); var units = L(U(0, 0), U(1, 0), U(2, 0), U(0, 50), U(1, 50), U(2, 50)); if (!others) units.Clear();
                var group = L(U(50, 25, health: 5000), U(51, 25, health: 5000), U(52, 25, health: 5000)); units.AddRange(group);
                var foes = others ? N(E(10, 0), E(10, 50)) : N(); var m = new Memory(); bool open = true; inARow = 0;
                for (int round = 1; round <= 20; round++)
                {
                    rounds++;
                    if (open) { group[r.Next(3)].Health -= 5; hits++; most = Math.Max(most, ++inARow); } else inARow = 0;
                    open = Planner.Plan(units, foes, round, m, S, r).Single(d => d.Group.Members.Contains(group[0])).Plan != PlanKind.HoldQuiet;
                }
            }
        S.Active = all;
        Console.WriteLine($"an unseen sniper: hits in {hits * 100.0 / rounds:0} % of {rounds} rounds, at most {most} in a row");
        Check("a sniper nobody sees does not empty a group", hits <= 0.35 * rounds && most <= 2); // three rounds hidden, one out = a quarter, and the first round
    }

    private static void Speed()
    {
        var r = new Random(3);
        var units = Enumerable.Range(0, 44).Select(i => U(r.Next(60), r.Next(60))).ToList();
        var foes = Enumerable.Range(0, 16).Select(i => E(r.Next(60), r.Next(60), r.Next(3))).ToList();
        Planner.Plan(units, foes, 4, new Memory(), S, r);
        var w = Stopwatch.StartNew();
        for (int i = 0; i < 100; i++) Planner.Plan(units, foes, 4, new Memory(), S, r);
        Console.WriteLine($"44 units, 16 enemies: {w.Elapsed.TotalMilliseconds / 100:0.00} ms per turn");
        Check("under 30 ms", w.Elapsed.TotalMilliseconds / 100 < 30);
        // As many as the greatest missions have, over some rounds, on a real map if there is one: walls make the corners and the ways dear.
        string dir = Environment.GetEnvironmentVariable("XO_BOARDS"); if (string.IsNullOrEmpty(dir)) return;
        var b = new Board(System.IO.Directory.GetFiles(dir, "townsov*.board").OrderBy(x => x).First());
        double worst = 0, sum = 0; int n = 0; var asked = new Dictionary<string, int>();
        for (int game = 0; game < 12; game++)
        {
            Tile Spot() { while (true) { var t = new Tile(r.Next(b.Land.Width), r.Next(b.Land.Depth)); if (b.Free(t)) return t; } }
            units = Enumerable.Range(0, 80).Select(i => { var u = U(0, 0); u.At = Spot(); return u; }).ToList();
            foes = Enumerable.Range(0, 16).Select(i => new Enemy { Id = 100000 + i, At = Spot(), Age = r.Next(3) }).ToList();
            var m = new Memory(); int steps = 0, lines = 0;
            var land = new Land { Width = b.Land.Width, Depth = b.Land.Depth, Open = b.Land.Open, Line = (x, y) => { lines++; return b.Line(x, y); }, Steps = x => { steps++; return b.Land.Steps(x); } };
            for (int round = 1; round <= 8; round++)
            {
                steps = lines = 0; w.Restart(); Planner.Plan(units, foes, round, m, S, r, land); double ms = w.Elapsed.TotalMilliseconds;
                if (game > 1) { sum += ms; n++; if (ms > worst) { worst = ms; asked["steps"] = steps; asked["lines"] = lines; } }
            }
        }
        Console.WriteLine($"80 units, 16 enemies on {b.Name}: {sum / n:0.0} ms per turn, worst {worst:0.0} ms ({asked["steps"]} searches for ways, {asked["lines"]} lines of sight)");
        Check("80 units in under 100 ms", worst < 100); // the limit in the game is 250
    }
}
