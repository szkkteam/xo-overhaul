using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using Artitas;
using Common.Boards;
using Common.Components;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using HarmonyLib;
using UnityEngine;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Components.Item;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Systems;
using static XoAutoTest.Commands;

namespace XoAutoTest
{
    /// <summary>Clouds, special rounds and strikes: who was hurt, by which file, by how much, and what smoke takes off a shot.
    /// Registers itself (the game makes every IContentPackLifecycle of the DLL), so no other file names it.</summary>
    public sealed class AutoTestClouds : IContentPackLifecycle
    {
        public void Create(ContentPackState pack, Harmony patcher)
        {
            if (string.IsNullOrEmpty(Environment.GetEnvironmentVariable("XO_AUTOTEST"))) return;
            try { Clouds.Register(); } catch (Exception e) { L.Ex("BOOT clouds", e); }
        }
        public void Destroy() { }
        public void OnWorldCreate(IContentPackLifecycle.Section section, WeakReference<World> world) { }
        public void OnWorldDispose(IContentPackLifecycle.Section section, WeakReference<World> world) { }
        public IEnumerable<Common.Content.Descriptor> GetRequiredAssets(IContentPackLifecycle.Section section) => Enumerable.Empty<Common.Content.Descriptor>();
    }

    internal static class Clouds
    {
        internal sealed class Hit { public Entity On; public string By; public float Hp, Stun, Armour, Sup, ArmourBefore, HpBefore, Resist, Scale; }
        private static readonly List<Hit> _hits = new List<Hit>();
        private static readonly Dictionary<int, string> _names = new Dictionary<int, string>();
        private static readonly Dictionary<string, float> _odds = new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase);
        private static readonly Dictionary<string, (string prefix, HashSet<Address> tiles)> _clouds = new Dictionary<string, (string, HashSet<Address>)>(StringComparer.OrdinalIgnoreCase);
        private static bool _on, _hooked;

        internal static void Register()
        {
            All["@reset clouds"] = new Action<World, string[]>((w, a) => { _on = false; _hits.Clear(); _names.Clear(); _odds.Clear(); _clouds.Clear(); });

            Commands.Register("dealt", "on|clear|off write down every hit on a unit (shot, blast, cloud, shell): by which file, health, stun, armour and suppression; clear forgets the hits so far", (w, a) =>
            {
                string how = Arg(a, 0); if (how != "on" && how != "clear" && how != "off") throw new UsageException("dealt on|clear|off");
                if (how == "clear" && !_on) throw new UsageException("`cmd dealt on` first");
                _hits.Clear(); if (how != "clear") _on = how == "on"; if (_on) Hook();
            });
            RegisterCheck("dealt?", "UNIT <regex: file of the cloud, shell, grenade, gun or its ammo> hp|stun|armour|sup|times|each:hp|each:stun|each:armour|each:sup <op> <n> since `cmd dealt on` or clear; the sum, or every single hit (at least one)", (w, a) =>
            {
                var l = On(w, a); string what = Arg(a, 2);
                if (what == "times") return Compare(l.Count, a, 3);
                bool each = what.StartsWith("each:"); if (each) what = what.Substring(5);
                Func<Hit, float> f = what == "hp" ? h => h.Hp : what == "stun" ? h => h.Stun : what == "armour" ? h => h.Armour : what == "sup" ? h => h.Sup : (Func<Hit, float>)null;
                if (f == null) throw new UsageException("hp, stun, armour, sup, times or each:...");
                if (!each) return Compare(l.Sum(f), a, 3);
                if (l.Count == 0) { Reason = "not hit at all by " + a[1]; return false; }
                bool ok = true; foreach (var h in l) ok &= Compare(f(h), a, 3);
                Reason = "single hits: " + string.Join(", ", l.Select(h => N(f(h)))); return ok;
            });
            RegisterCheck("dealt.as?", "UNIT <regex> <damage> <armour penetration> every hit (at least one) took exactly the health that this damage leaves after falloff, his resistance and his armour at that moment", (w, a) =>
            {
                var l = On(w, a); if (l.Count == 0) { Reason = "not hit at all by " + a[1]; return false; }
                float dmg = Num(a, 2), pen = Num(a, 3); bool ok = true; var said = new List<string>();
                foreach (var h in l)
                {
                    float want = Mathf.Max(0, Mathf.Round(Mathf.RoundToInt(dmg * h.Scale) * (1 - h.Resist / 100)) - Mathf.Max(0, h.ArmourBefore - pen)); want = Mathf.Min(want, h.HpBefore);
                    ok &= Mathf.Abs(want - h.Hp) < 1.01f && (want < 1 || h.Hp > 0);   // the game rounds half up or to even
                    said.Add("took " + N(h.Hp) + ", should " + N(want) + " (falloff " + N(h.Scale) + ", resistance " + N(h.Resist) + ", armour " + N(h.ArmourBefore) + ")");
                }
                Reason = string.Join("; ", said); L.Info("DEALT", a[0] + " " + a[1] + ": " + Reason); return ok;
            });
            Commands.Register("aim", "UNIT <n> his accuracy from now on (preparation: a shot that lands where it should); set it again right before each shot", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)); float n = Num(a, 1); if (!u.HasAccuracy()) throw new UsageException(Tac.Describe(u) + " has no accuracy");
                float old = u.Accuracy().Value; u.AddAccuracy(0, n, Mathf.Max(n, u.Accuracy().Maximum)); L.Info("TACTICAL", Tac.Describe(u) + " accuracy " + N(old) + " -> " + N(u.Accuracy().Value));
            });
            Commands.Register("along", "NAME LANE <k> [<s>] marks the tile k steps from LANE.from towards LANE.to (behind the end too), s steps beside the line", (w, a) =>
            {
                Address f = Tac.Tile(w, "mark:" + Arg(a, 1) + ".from"), t = Tac.Tile(w, "mark:" + a[1] + ".to"); int k = (int)Num(a, 2), s = (int)Num(a, 3, 0);
                int dx = Math.Sign(Tac.X(t) - Tac.X(f)), dz = Math.Sign(Tac.Z(t) - Tac.Z(f));
                Tac.Mark(Arg(a, 0), At(w, Tac.X(f) + dx * k + dz * s, Tac.Z(f) + dz * k + dx * s, f.floor));
            });
            Commands.Register("carrier", "<name> <regex> give the one of ours who carries this item, in hand, belt or pack, a name for this script", (w, a) =>
            {
                var re = Rx(Arg(a, 1)); var u = Tac.Units(w, "soldier:*").FirstOrDefault(x => Tac.Alive(x) && x.HasInventorySlots() && x.InventorySlots().GetInventory().Any(i => i != null && re.IsMatch(Gear.PathOf(i) ?? ""))) ?? throw new UsageException("nobody of ours carries " + a[1]);
                Tac.Name(Arg(a, 0), u); L.Info("TACTICAL", a[0] + " = " + Tac.Describe(u));
            });
            Commands.Register("sure", "UNIT <item id> [n] sees to it that he has n (1) of this item in all: gives what a loadout with a chance left out, by s8.give onto the belt", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 0)); var re = Rx("/" + Arg(a, 1) + @"(\.|$)");
                int has = u.InventorySlots().GetInventory().Count(i => i != null && re.IsMatch(Gear.PathOf(i) ?? "")), want = (int)Num(a, 2, 1);
                L.Info("TACTICAL", Tac.Describe(u) + " has " + has + " " + a[1] + " from his loadout, wanted " + want);
                if (has < want && Commands.Run("s8.give " + a[0] + " " + a[1] + " " + (want - has)) is string bad) throw new UsageException(bad);
            });

            // ---- smoke and shots
            Commands.Register("odds", "NAME SHOOTER TARGET \"mode\" remember the true chance to hit of this shot, for odds?", (w, a) =>
            {
                float x = Chance(w, Arg(a, 1), Arg(a, 2), Arg(a, 3));
                if (x <= 10 || x >= 99.5f) throw new UsageException("the chance is " + N(x) + "%: too near to 0 or 100 to see what smoke does, change it with `cmd aim`");
                _odds[Arg(a, 0)] = x;
            });
            RegisterCheck("odds?", "NAME SHOOTER TARGET \"mode\" <factor> | <cloud file>:<percent> the chance now is the remembered one times the factor, or less this percentage per tile of that cloud on the straight line (counted here, not asked from the game)", (w, a) =>
            {
                if (!_odds.TryGetValue(Arg(a, 0), out float before)) throw new UsageException("no `cmd odds " + a[0] + "` before");
                string f = Arg(a, 4); float now = Chance(w, Arg(a, 1), Arg(a, 2), Arg(a, 3)), k; int colon = f.IndexOf(':');
                if (colon > 0) { int n = Between(w, a[1], a[2], f.Substring(0, colon)); k = Mathf.Max(0, 1 - n * float.Parse(f.Substring(colon + 1), CultureInfo.InvariantCulture) / 100); } else k = Num(a, 4);
                Reason = "before " + N(before) + "%, factor " + N(k) + ", should be " + N(before * k) + "%, is " + N(now) + "%"; L.Info("SMOKE", a[0] + ": " + Reason);
                return Mathf.Abs(now - before * k) < 1;
            });
            RegisterCheck("thick?", "UNIT|TILE UNIT|TILE <start of the cloud's file name> <op> <n> tiles of this cloud on the straight line between them, both ends counted", (w, a) => Compare(Between(w, Arg(a, 0), Arg(a, 1), Arg(a, 2)), a, 3));
            RegisterCheck("sees?", "UNIT OTHER he sees him right now, by the game's rule for one unit", (w, a) => w.GetSystem<SightSystem>().CalculateIsCombatantVisibleFor(Tac.Unit(w, Arg(a, 0)), Tac.Unit(w, Arg(a, 1))));
            RegisterCheck("hits?", "<op> <n> bullets of the last shot that hit its target", (w, a) => Compare(Shots.Last != null && Shots.Last.Done && Shots.Last.Refused == null ? Shots.Last.Hits : throw new UsageException("no finished shot before this"), a, 0));

            // ---- the cloud itself
            Commands.Register("cloud", "NAME <start of its file name> remember the tiles it lies on, for cloud?", (w, a) =>
            {
                var t = Tiles(w, Arg(a, 1)); if (t.Count == 0) throw new UsageException("there is no " + a[1]);
                _clouds[Arg(a, 0)] = (a[1], t); L.Info("CLOUD", a[0] + ": " + a[1] + " on " + t.Count + " tiles");
            });
            RegisterCheck("cloud?", "NAME <op> <percent> of the remembered tiles still lie under it", (w, a) =>
            {
                if (!_clouds.TryGetValue(Arg(a, 0), out var c)) throw new UsageException("no `cmd cloud " + a[0] + "` before");
                int left = Tiles(w, c.prefix).Count(c.tiles.Contains); L.Info("CLOUD", a[0] + ": " + left + " of " + c.tiles.Count + " tiles left"); return Compare(100f * left / c.tiles.Count, a, 1);
            });
            Commands.Register("cloudedge", "NAME <start of its file name> marks NAME.out, a free tile without this cloud, and NAME.in, a free tile under it one step away with nothing between", (w, a) =>
            {
                var t = Tiles(w, Arg(a, 1)); Board b = Tac.Board(w);
                foreach (var i in t) foreach (var d in new[] { (x: 1, z: 0), (x: -1, z: 0), (x: 0, z: 1), (x: 0, z: -1) })
                {
                    if (!Tac.Free(w, i)) break;
                    var o = Address.ConstructTile(i.floor, Tac.X(i) + d.x, Tac.Z(i) + d.z, b.BoardParam); var mid = new Address(i.floor, i.i + d.x, i.j + d.z, i.boardParam);
                    if (!o.isValid || t.Contains(o) || !Tac.Free(w, o) || !mid.isValid || b.IsAnySet(mid, Xenonauts.GroundCombat.Boards.Natures.Pathing.Impassable)) continue;
                    Tac.Mark(Arg(a, 0) + ".in", i); Tac.Mark(a[0] + ".out", o); return;
                }
                throw new UsageException("no free tile at the edge of " + a[1] + ", it lies on " + t.Count + " tiles");
            });
        }

        private static string N(float x) => x.ToString("0.##", CultureInfo.InvariantCulture);
        private static string Stem(string path) => path == null ? "?" : Path.GetFileNameWithoutExtension(path);
        private static List<Hit> On(World w, string[] a)
        {
            if (!_on) throw new UsageException("`cmd dealt on` first");
            Entity u = Tac.Unit(w, Arg(a, 0)); var re = Rx(Arg(a, 1)); return _hits.Where(h => h.On == u && re.IsMatch(h.By)).ToList();
        }

        // ---- hits
        private static void Hook()
        {
            if (_hooked) return;
            var h = new Harmony("xo.autotest.clouds");
            h.Patch(AccessTools.DeclaredMethod(typeof(DamageEnvironmentEffect), nameof(DamageEnvironmentEffect.Apply)) ?? throw new MissingMethodException("DamageEnvironmentEffect.Apply"), prefix: new HarmonyMethod(typeof(Clouds), nameof(NamePre)));
            h.Patch(AccessTools.DeclaredMethod(typeof(SingleTargetDamage), nameof(SingleTargetDamage.Apply)) ?? throw new MissingMethodException("SingleTargetDamage.Apply"),
                prefix: new HarmonyMethod(typeof(Clouds), nameof(HitPre)), postfix: new HarmonyMethod(typeof(Clouds), nameof(HitPost)));
            _hooked = true;
        }

        /// <summary>The damage may come after the effect is gone: its name is written down while it lives.</summary>
        public static void NamePre(Entity effect) { try { if (_on && effect != null) _names[effect.ID] = Stem(Gear.PathOf(effect)); } catch (Exception e) { L.Ex("DEALT", e); } }

        public static void HitPre(SingleTargetDamage __instance, BaseConflict conflict, IImpactReport report, out Hit __state)
        {
            __state = null;
            try
            {
                Entity u = report?.Target; if (!_on || u == null || !Tac.IsUnit(u) || !u.HasHitPoints()) return;
                __state = new Hit { On = u, By = Source(conflict), HpBefore = u.HitPoints().Value, Hp = u.HitPoints().Value, Stun = u.HasStun() ? u.Stun().Value : 0, Sup = u.HasSuppression() ? u.Suppression().Value : 0,
                    ArmourBefore = Tac.Armour(u), Resist = __instance.damageType == null ? 0 : SingleTargetDamage.DamageResistance(__instance.damageType, u), Scale = __instance.scale * conflict.WeaponDamageDistance(report.ImpactAddress) };
            }
            catch (Exception e) { __state = null; L.Ex("DEALT", e); }
        }

        public static void HitPost(Hit __state)
        {
            var h = __state; if (h == null) return;
            try
            {
                Entity u = h.On; h.Hp -= u.HitPoints().Value; h.Stun = (u.HasStun() ? u.Stun().Value : 0) - h.Stun; h.Sup = (u.HasSuppression() ? u.Suppression().Value : 0) - h.Sup; h.Armour = h.ArmourBefore - Tac.Armour(u);
                _hits.Add(h);
                L.Info("DEALT", Tac.Describe(u) + " by " + h.By + ": health -" + N(h.Hp) + ", stun +" + N(h.Stun) + ", armour -" + N(h.Armour) + ", suppression +" + N(h.Sup) + " (falloff " + N(h.Scale) + ", resistance " + N(h.Resist) + "%, armour was " + N(h.ArmourBefore) + ")");
            }
            catch (Exception e) { L.Ex("DEALT", e); }
        }

        private static string Source(BaseConflict c)
        {
            Entity s = c?.AbilitySource; if (s == null) return "?";
            string n = null; try { n = Gear.PathOf(s); } catch { }
            if (n == null) return _names.TryGetValue(s.ID, out var old) ? old : "?";
            n = Stem(n); if (c is FirearmConflict f) try { if (f.Ammo.IsSet) n += "+" + Stem(Gear.PathOf(f.Ammo.Value)); } catch { }
            return n;
        }

        // ---- smoke
        private static float Chance(World w, string shooter, string target, string mode)
        {
            Entity who = Tac.Unit(w, shooter), at = Tac.Unit(w, target), gun = Shots.InHand(who); var all = gun.Abilities().value;
            string key = all.Where(k => string.Equals(k.Value.Definition.Name, mode, StringComparison.OrdinalIgnoreCase)).Select(k => k.Key).FirstOrDefault() ?? throw new UsageException(Tac.ItemText(gun) + " has no mode '" + mode + "', only " + string.Join(", ", all.Values.Select(v => v.Definition.Name)));
            var c = FirearmConflict.Generate(who, at, gun, key); c.Compute();
            L.Info("SMOKE", Tac.Describe(who) + " at " + Tac.Describe(at) + ", \"" + mode + "\": " + N(c.TrueChanceToHit) + "% (shown " + N(c.PerceivedChanceToHit) + "%), accuracy " + N(who.Accuracy().Value)); return c.TrueChanceToHit;
        }

        private static Address At(World w, int x, int z, int floor) => Tac.Tile(w, x + "," + z + "," + floor);
        private static bool Under(Board b, Address t, string prefix) =>
            b.GetSlot(t).GetEntities(e => e.HasTemplateReference() && !Tac.IsUnit(e)).Any(e => Stem(Gear.PathOf(e)).StartsWith(prefix, StringComparison.OrdinalIgnoreCase));

        private static int Between(World w, string from, string to, string prefix)
        {
            Address a = Tac.Tile(w, from), b = Tac.Tile(w, to); Board board = Tac.Board(w); int dx = Tac.X(b) - Tac.X(a), dz = Tac.Z(b) - Tac.Z(a);
            if (dx != 0 && dz != 0 || a.floor != b.floor) throw new UsageException(from + " and " + to + " do not stand in a straight line");
            int n = 0, len = Math.Max(Math.Abs(dx), Math.Abs(dz)); for (int k = 0; k <= len; k++) if (Under(board, At(w, Tac.X(a) + Math.Sign(dx) * k, Tac.Z(a) + Math.Sign(dz) * k, a.floor), prefix)) n++;
            return n;
        }

        private static HashSet<Address> Tiles(World w, string prefix)
        {
            NeedTactical(w); Board b = Tac.Board(w); var p = b.BoardParam; var res = new HashSet<Address>(); int nx = BoardParam.SlotsToTiles(p.width), nz = BoardParam.SlotsToTiles(p.depth);
            for (int f = 0; f < p.floors; f++) for (int x = 0; x < nx; x++) for (int z = 0; z < nz; z++)
            {
                var t = Address.ConstructTile(f, x, z, p); if (t.isValid && Under(b, t, prefix)) res.Add(t);
            }
            return res;
        }
    }
}
