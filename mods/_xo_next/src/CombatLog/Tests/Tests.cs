#if XO_TESTS // so that the mod's DLL leaves it out
using System;
using System.Linq;
using XoOverhaul.CombatLog;

// Run:  python mods/_xo_next/src/CombatLog/Tests/run.py [fail]      `fail` breaks one expectation on purpose: the run must then report it.
internal static class Tests
{
    private static int _bad, _good;

    private static void Is(string what, string got, string want)
    {
        if (got == want) { _good++; return; }
        _bad++;
        Console.WriteLine($"FAIL {what}\n  got  {got ?? "(no line)"}\n  want {want ?? "(no line)"}");
    }

    private static void Check(string what, bool ok) => Is(what, ok ? "yes" : "no", "yes");

    private static readonly Who Man = new Who(1, "Kowalski", Side.Ours, true), Mate = new Who(2, "Smith", Side.Ours, true),
        Alien = new Who(10, "Secton Guard", Side.Theirs, true), Second = new Who(11, "Psyon Soldier", Side.Theirs, true),
        Hidden = new Who(12, "Mantid Lurker", Side.Theirs, false), Guard = new Who(20, "Farmer", Side.Neutral, true);

    private static string Last(Book b) => b.Lines.LastOrDefault()?.Text;

    private static object Shoot(Book b, Who who, Who at, int shots, int pellets = 1, bool reaction = false, string weapon = "Division Rifle", object place = null)
    {
        var key = new object();
        b.Begin(key, Kind.Shot, who, weapon, shots, pellets, at, reaction, place, 0);
        return key;
    }

    private static int Main(string[] a)
    {
        bool fail = a.Contains("fail");
        Bursts(fail); BrokenOff(); Deaths(); Unseen(); Explosions(); Thrown(); Others(); Losses(); Turns(); Limit();
        Console.WriteLine($"{_good} checks passed, {_bad} failed");
        return _bad == 0 ? 0 : 1;
    }

    private static void Bursts(bool fail)
    {
        var b = new Book();
        var k = Shoot(b, Man, Alien, 8, place: "tile");
        Is("before the first bullet", Last(b), "Kowalski, Division Rifle, burst at Secton Guard");
        for (int i = 0; i < 8; i++)
        {
            b.Fired(k, i * .1f);
            if (i < 3) { b.Arrived(k, Alien, i * .1f); b.Damage(k, Alien, i == 0 ? 12 : 11, 0, null, i * .1f); } else b.Missed(k, i * .1f);
        }
        b.End(k, 1);
        b.Suppressed(Alien, null, 1.5f);
        Is("burst", Last(b), "Kowalski, Division Rifle, burst at Secton Guard: 3 of 8 hit, 34 damage, suppressed" + (fail ? "!" : ""));
        Check("one line for the whole burst", b.Lines.Count == 1);
        Check("ours, with a place", b.Lines[0].Side == Side.Ours && (string)b.Lines[0].Place == "tile");

        b = new Book(); k = Shoot(b, Man, Alien, 1);
        b.Fired(k, 0); b.Missed(k, .1f); b.End(k, .2f);
        Is("one shot, missed", Last(b), "Kowalski, Division Rifle, shot at Secton Guard: missed");

        b = new Book(); k = Shoot(b, Man, Alien, 1);
        b.Arrived(k, Alien, .1f); b.Damage(k, Alien, 0, 0, null, .1f);
        Is("armour stops it", Last(b), "Kowalski, Division Rifle, shot at Secton Guard: hit, no damage");

        b = new Book(); k = Shoot(b, Man, Alien, 1, 6, weapon: "Shotgun");
        for (int i = 0; i < 6; i++) { b.Fired(k, 0); if (i % 2 == 0) { b.Arrived(k, Alien, .1f); b.Damage(k, Alien, 5, 0, null, .1f); } else b.Missed(k, .1f); }
        b.End(k, .2f);
        Is("pellets", Last(b), "Kowalski, Shotgun, shot at Secton Guard: 3 of 6 pellets hit, 15 damage");

        b = new Book(); k = Shoot(b, Alien, Man, 3, reaction: true, weapon: "Secret Gun");
        b.Arrived(k, Man, .1f); b.Damage(k, Man, 9, 0, null, .1f); b.Missed(k, .1f); b.Missed(k, .1f); b.End(k, .2f);
        Is("reaction fire of a seen alien, without his weapon", Last(b), "Reaction fire: Secton Guard, burst at Kowalski: 1 of 3 hit, 9 damage");
        Check("theirs", b.Lines[0].Side == Side.Theirs);

        // Two bursts at the same time do not mix.
        b = new Book(); k = Shoot(b, Man, Alien, 2); var k2 = Shoot(b, Mate, Second, 2);
        b.Arrived(k, Alien, 0); b.Damage(k, Alien, 5, 0, null, 0); b.Arrived(k2, Second, 0); b.Damage(k2, Second, 7, 0, null, 0); b.Missed(k, 0); b.Missed(k2, 0);
        Is("first of two", b.Lines[0].Text, "Kowalski, Division Rifle, burst at Secton Guard: 1 of 2 hit, 5 damage");
        Is("second of two", b.Lines[1].Text, "Smith, Division Rifle, burst at Psyon Soldier: 1 of 2 hit, 7 damage");

        // Hits somebody else, and pins a third.
        b = new Book(); k = Shoot(b, Man, Alien, 2);
        b.Arrived(k, Guard, 0); b.Damage(k, Guard, 14, 0, null, 0); b.Killed(k, Guard, null, 0); b.Missed(k, 0); b.Pressed(k, Second, 0); b.End(k, 0);
        b.Suppressed(Second, null, .5f);
        Is("the wrong one", Last(b), "Kowalski, Division Rifle, burst at Secton Guard: 0 of 2 hit, hits Farmer, 14 damage, killed; suppresses Psyon Soldier");
        Check("still one line", b.Lines.Count == 1);

        b = new Book(); k = Shoot(b, Man, Who.Nobody, 3);
        b.Missed(k, 0); b.Missed(k, 0); b.Missed(k, 0); b.End(k, 0);
        Is("at the ground", Last(b), "Kowalski, Division Rifle, burst");
    }

    private static void BrokenOff()
    {
        var b = new Book(); var k = Shoot(b, Man, Alien, 8);
        b.Fired(k, 0); b.Arrived(k, Alien, .1f); b.Damage(k, Alien, 12, 0, null, .1f); b.Fired(k, .2f); b.Fired(k, .3f); b.Missed(k, .3f);
        b.End(k, .4f);   // the shooter dies; the third bullet is still in the air
        Is("broken off", Last(b), "Kowalski, Division Rifle, burst at Secton Guard: 1 of 3 hit, 12 damage, broken off".Replace("12 damage, broken off", "broken off, 12 damage"));
        b.Arrived(k, Alien, .6f); b.Damage(k, Alien, 10, 0, null, .6f);
        Is("a late bullet counts", Last(b), "Kowalski, Division Rifle, burst at Secton Guard: 2 of 3 hit, broken off, 22 damage");
        b.Damage(k, Alien, 99, 0, null, 10f);
        Is("much later it does not", b.Lines[0].Text, "Kowalski, Division Rifle, burst at Secton Guard: 2 of 3 hit, broken off, 22 damage");

        b = new Book(); k = Shoot(b, Man, Alien, 8); b.End(k, 0);
        Is("dead before the first bullet", Last(b), "Kowalski, Division Rifle, burst at Secton Guard: broken off");

        b = new Book(); k = Shoot(b, Man, Alien, 8); b.Fired(k, 0); b.Arrived(k, Alien, 0); b.Damage(k, Alien, 12, 0, null, 0);
        Is("the end never comes", Last(b), "Kowalski, Division Rifle, burst at Secton Guard: 1 of 1 hit, 12 damage");
    }

    private static void Deaths()
    {
        var b = new Book(); var k = Shoot(b, Man, Alien, 4);
        b.Arrived(k, Alien, 0); b.Damage(k, Alien, 30, 0, null, 0); b.Killed(k, Alien, null, 0); b.Missed(k, .1f); b.Missed(k, .2f); b.Missed(k, .3f); b.End(k, .3f);
        Is("target dies in the middle", Last(b), "Kowalski, Division Rifle, burst at Secton Guard: 1 of 4 hit, 30 damage, killed");
        b.Suppressed(Alien, null, .5f);
        Is("the dead are not suppressed", Last(b), "Kowalski, Division Rifle, burst at Secton Guard: 1 of 4 hit, 30 damage, killed");

        b = new Book(); k = Shoot(b, Man, Alien, 1); b.Arrived(k, Alien, 0); b.Damage(k, Alien, 30, 0, null, 0);
        var gone = Alien; gone.Known = false;
        b.Killed(k, gone, null, .5f);
        Is("out of view after the hit that was seen", Last(b), "Kowalski, Division Rifle, shot at Secton Guard: hit, 30 damage, killed");

        b = new Book(); k = Shoot(b, Man, Alien, 1); b.Arrived(k, Alien, 0); b.Damage(k, Alien, 0, 25, null, 0); b.Stunned(k, Alien, null, .1f);
        Is("stunned", Last(b), "Kowalski, Division Rifle, shot at Secton Guard: hit, 25 stun, stunned");
    }

    private static void Unseen()
    {
        var shooter = Hidden;
        var b = new Book(); var k = Shoot(b, shooter, Man, 3, weapon: "Secret Gun", place: null);
        Check("nothing before it hits", b.Lines.Count == 0);
        b.Missed(k, 0);
        Check("a miss from nowhere is not told", b.Lines.Count == 0);
        b.Arrived(k, Man, .1f); b.Damage(k, Man, 12, 0, "Kowalski's tile", .1f); b.End(k, .2f);
        Is("unseen shooter", Last(b), "Unknown: hits Kowalski, 12 damage");
        Check("no colour, and the place is the victim's", b.Lines[0].Side == Side.Neutral && (string)b.Lines[0].Place == "Kowalski's tile");

        b = new Book(); k = Shoot(b, shooter, Hidden, 3); b.Arrived(k, Hidden, 0); b.Damage(k, Hidden, 5, 0, "x", 0); b.Killed(k, Hidden, "x", 0); b.Suppressed(Hidden, "x", 0); b.End(k, 0);
        Check("unseen at unseen: no line", b.Lines.Count == 0);

        b = new Book(); k = Shoot(b, Man, Hidden, 3); b.Arrived(k, Hidden, 0); b.Damage(k, Hidden, 5, 0, "x", 0); b.Killed(k, Hidden, "x", 0); b.Missed(k, 0); b.Missed(k, 0); b.End(k, 0); b.Suppressed(Hidden, "x", .5f);
        Is("unseen target", Last(b), "Kowalski, Division Rifle, burst");
        Check("one line, no place", b.Lines.Count == 1 && b.Lines[0].Place == null);

        b = new Book(); k = Shoot(b, Man, Alien, 2); b.Arrived(k, Hidden, 0); b.Damage(k, Hidden, 5, 0, "x", 0); b.Killed(k, Hidden, "x", 0); b.Missed(k, 0); b.End(k, 0);
        Is("the bullet hits somebody unseen", Last(b), "Kowalski, Division Rifle, burst at Secton Guard: 0 of 2 hit");

        b = new Book(); b.Damage(null, Hidden, 5, 0, "x", 0); b.Bled(Hidden, 5, "x", 0); b.Killed(null, Hidden, "x", 0); b.Stunned(null, Hidden, "x", 0);
        Check("an unseen one bleeds: no line", b.Lines.Count == 0);
    }

    private static void Explosions()
    {
        var b = new Book(); var k = new object();
        b.Begin(k, Kind.Explosion, Man, "C4", 0, 0, Who.Nobody, false, "there", 0);
        Is("nobody in view", Last(b), "Kowalski, C4: explosion");
        b.Damage(k, Alien, 40, 0, null, .1f); b.Damage(k, Hidden, 40, 0, null, .1f); b.Damage(k, Mate, 7, 0, null, .1f); b.Killed(k, Alien, null, .2f); b.Killed(k, Hidden, null, .2f); b.Damage(k, Second, 0, 0, null, .2f); b.End(k, .2f);
        Is("several victims, one of them unseen", Last(b), "Kowalski, C4: explosion hits Secton Guard, 40 damage, killed; Smith, 7 damage; Psyon Soldier, no damage");
        Check("one line", b.Lines.Count == 1);

        b = new Book(); k = new object();
        b.Begin(k, Kind.Explosion, Hidden, "Secret Mine", 0, 0, Who.Nobody, false, null, 0);
        Check("somebody else's, nobody in view", b.Lines.Count == 0);
        b.Damage(k, Man, 20, 0, "m", 0); b.Damage(k, Mate, 10, 0, "s", 0); b.End(k, 0);
        Is("somebody else's", Last(b), "Unknown: explosion hits Kowalski, 20 damage; Smith, 10 damage");

        b = new Book(); k = Shoot(b, Man, Alien, 1, weapon: "Rocket Launcher"); b.Fired(k, 0); b.Missed(k, .1f); b.Blast(k, .1f); b.Damage(k, Alien, 33, 0, null, .1f); b.End(k, .2f);
        Is("rocket", Last(b), "Kowalski, Rocket Launcher, shot at Secton Guard: explosion hits Secton Guard, 33 damage");
    }

    private static void Thrown()
    {
        var b = new Book(); var k = new object();
        b.Begin(k, Kind.Throw, Man, "Frag Grenade", 1, 1, Alien, false, null, 0);
        Is("in the air", Last(b), "Kowalski, Frag Grenade, throw at Secton Guard");
        b.Arrived(k, Who.Nobody, 1); b.End(k, 1); b.Blast(k, 1.5f); b.Damage(k, Alien, 20, 0, null, 1.5f);
        Is("goes off", Last(b), "Kowalski, Frag Grenade, throw at Secton Guard: explosion hits Secton Guard, 20 damage");
        Check("later it is another action", !b.IsOpen(k, 10));

        b = new Book(); k = new object();
        b.Begin(k, Kind.Melee, Man, "Knife", 1, 1, Alien, false, null, 0);
        b.Damage(k, Alien, 18, 0, null, .1f); b.Arrived(k, Alien, .1f); b.End(k, .1f);
        Is("blow, number before the hit", Last(b), "Kowalski, Knife, melee at Secton Guard: hit, 18 damage");
    }

    private static void Others()
    {
        // The game's own numbers for enemies are off: the caller does not count and passes nobody.
        var b = new Book(); var k = new object();
        b.Begin(k, Kind.Shot, Man, "Rifle", 0, 1, Alien, false, null, 0); b.Arrived(k, Who.Nobody, 0); b.End(k, 0); b.Killed(k, Alien, null, 0);
        Is("no numbers", Last(b), "Kowalski, Rifle, shot at Secton Guard: killed");

        b = new Book(); k = new object();
        b.Begin(k, Kind.Other, Alien, "Mind", 0, 0, Man, false, null, 0);
        Check("nothing yet", b.Lines.Count == 0);
        b.Damage(k, Man, 6, 0, null, 0);
        Is("any other attack", Last(b), "Secton Guard: hits Kowalski, 6 damage");
    }

    private static void Losses()
    {
        var b = new Book();
        b.Damage(null, Man, 3, 0, "tile", 0); b.Bled(Man, 3, "tile", 0);
        Is("bleeding", Last(b), "Kowalski: bleeding, 3 damage");
        b.Bled(Man, 3, "tile", 60);
        Check("a line for the next turn", b.Lines.Count == 2);
        b.Killed(null, Man, null, 60.5f);
        Is("bled to death", Last(b), "Kowalski bled to death");
        b = new Book(); b.Killed(null, Man, null, 0); b.Bled(Man, 3, null, .1f);
        Is("the death first", Last(b), "Kowalski bled to death");
        Check("one line", b.Lines.Count == 1);
        b = new Book(); b.Damage(null, Man, 8, 0, null, 0); b.Suppressed(Man, null, .5f);
        Is("fire", Last(b), "Kowalski: 8 damage, suppressed");
        b = new Book(); b.Killed(null, Guard, null, 0);
        Is("no cause", Last(b), "Farmer died");
    }

    private static void Turns()
    {
        var b = new Book();
        b.Turn("Turn 1: you", true); b.Turn("Turn 1: aliens", true); b.Turn("Turn 1: others", false); b.Turn("Turn 2: you", true);
        Check("a silent turn of others leaves no header", b.Lines.Count == 3 && b.Lines.All(l => l.Header));
        b.Turn("Turn 2: others", false); b.Note("x");
        Is("with something in it", b.Lines[3].Text, "Turn 2: others");
        Is("the line after it", Last(b), "x");
    }

    private static void Limit()
    {
        var b = new Book();
        for (int i = 1; i <= 1000; i++) { b.Note("line " + i); if (b.Lines.Count > Book.MOST) { Check("never more than the limit", false); return; } }
        Check("400 lines", b.Lines.Count == 400);
        Is("the newest stays", Last(b), "line 1000");
        Is("the oldest go", b.Lines[0].Text, "line 601");
        var k = Shoot(b, Man, Alien, 2); for (int i = 0; i < 500; i++) b.Note("more"); b.Arrived(k, Alien, 1); b.End(k, 1);
        Check("an action whose line is gone does not bring it back", b.Lines.Count == 400 && b.Lines.All(l => l.Text == "more"));
    }
}
#endif
