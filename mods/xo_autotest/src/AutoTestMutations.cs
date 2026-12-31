using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Linq;
using System.Reflection;
using Artitas;
using Artitas.Utils;
using Common.Boards;
using Common.Components;
using Common.Content;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.Scripts;
using Common.UI.DataStructures;
using HarmonyLib;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using Xenonauts;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Components.Item;
using Xenonauts.Common.Stats;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Components.MainBase;
using Xenonauts.Strategy.Factories;
using Xenonauts.Strategy.Systems;
using Xenonauts.Strategy.UI;
using static XoAutoTest.Commands;

namespace XoAutoTest
{
    /// <summary>Entry point of its own, so that no file of the others has to name it: the game creates every IContentPackLifecycle of a DLL.</summary>
    public sealed class MutationTestMod : IContentPackLifecycle
    {
        public void Create(ContentPackState pack, Harmony patcher)
        {
            if (string.IsNullOrEmpty(Environment.GetEnvironmentVariable("XO_AUTOTEST"))) return;
            try { MutationTests.Register(); } catch (Exception e) { L.Ex("BOOT mutations", e); }
        }
        public void Destroy() { }
        public void OnWorldCreate(IContentPackLifecycle.Section section, WeakReference<World> world) { }
        public void OnWorldDispose(IContentPackLifecycle.Section section, WeakReference<World> world) { }
        public IEnumerable<Common.Content.Descriptor> GetRequiredAssets(IContentPackLifecycle.Section section) => Enumerable.Empty<Common.Content.Descriptor>();
    }

    /// <summary>Serums and mutations: the click on the portrait, the windows behind it, and what a mutation changes against a soldier without one.
    /// MAN = a name given with `cmd man`, at home and in the mission. Nothing here writes a mutation: only the mod's own window does that.</summary>
    internal static class MutationTests
    {
        private const string HAS = "xo.mut.", GOT = "xo.mutgot.";
        private sealed class Note { public Dictionary<string, float> Values; public string Marks, Serums; }
        private static readonly Dictionary<Guid, Note> _notes = new Dictionary<Guid, Note>();
        private static readonly Dictionary<string, float> _aims = new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase);

        internal static void Register()
        {
            All["@reset mutations"] = new Action<World, string[]>((w, a) => { _notes.Clear(); _aims.Clear(); });

            // ---- the player's hand
            Commands.Register("mut.click", "MAN a left click in the middle of his portrait on the open soldier page (cmd soldier MAN, wait 2): the game's own ray decides what it hits; then until 10 dialog? MAN ...", (w, a) => Click(w, Man(w, Arg(a, 0))));
            Commands.Register("mut.pick", "<regex> a click on the only button of the open window whose text matches", (w, a) =>
            {
                var box = Box(w) ?? throw new UsageException("no window is open"); var re = Rx(Arg(a, 0));
                var all = box.GetComponentsInChildren<DialogButtonController>(false).Where(b => b.Target.Value != null).ToList(); var fit = all.Where(b => re.IsMatch(b.Target.Value.Name)).ToList();
                if (fit.Count != 1) throw new UsageException(fit.Count + " buttons match " + a[0] + ", there are: " + string.Join(" | ", all.Select(b => b.Target.Value.Name)));
                string name = fit[0].Target.Value.Name;
                if (!fit[0].button.IsActive() || !fit[0].button.IsInteractable()) throw new UsageException("the button " + name + " cannot be clicked yet");
                Later("click on " + name, () => { if (!UiPilot.Click(fit[0].button)) throw new UsageException("the button is gone"); L.Info("DIALOG", "clicked: " + name); });
            });

            Commands.Register("mut.close", "No, None or Close to a window that is still open, nothing when there is none: a clean start for a section after a failed one; then wait 1", (w, a) =>
            {
                var box = Box(w); if (box == null) return;
                var b = box.GetComponentsInChildren<DialogButtonController>(false).FirstOrDefault(x => x.Target.Value != null && Common.Systems.DialogSystem.CANCEL.Equals(x.Target.Key)) ?? throw new UsageException("the window has no No");
                L.Warn("MUT", "a window was left open, closing it with " + b.Target.Value.Name); Later("closing", () => UiPilot.Click(b.button));
            });

            // ---- at home, preparation only
            Commands.Register("mut.same", "MAN OTHER gives him the same six values, health, defence and resistances as OTHER, so that every later difference is the mutation; not after an injection", (w, a) =>
            {
                NeedStrategy(w); Entity e = Man(w, Arg(a, 0)), o = Man(w, Arg(a, 1)); if (Marks(e) != "" || Marks(o) != "") throw new UsageException("one of the two has a mutation already");
                foreach (var t in new[] { typeof(TimeUnits), typeof(UnmodifiedHitPoints), typeof(HitPoints), typeof(Accuracy), typeof(Strength), typeof(Reflexes), typeof(Bravery), typeof(Defence), typeof(ResistancesComponent) })
                    if (o.Get(t) is ICloneable c) e.Add((IComponent)c.Clone());
            });
            Commands.Register("mut.heal", "MAN full health by the game's own healing, as after his days in the infirmary; then wait 0.5", (w, a) => { NeedStrategy(w); w.GetSystem<StrategyActorHealthSystem>().HealActor(Man(w, Arg(a, 0)), 1000); });
            Commands.Register("mut.hurt", "MAN <points>|<percent>% points: so many below his full health; percent: down (or up) to this part of it, rounded down as an injection does. At home and in the mission", (w, a) =>
            {
                Entity e = Man(w, Arg(a, 0)); string s = Arg(a, 1); float full = e.HitPoints().Maximum;
                float to = s.EndsWith("%") ? (float)Math.Floor(full * (float.Parse(s.TrimEnd('%'), CultureInfo.InvariantCulture) / 100f)) : full - Num(a, 1);
                if (to < 1 || to > full) throw new UsageException("that would be " + to + " of " + full); e.DeltaHitPoints(to - e.HitPoints().Value); L.Info("MUT", a[0] + " now has " + to + " of " + full + " health");
            });
            RegisterCheck("mut.full?", "MAN he has all the health he can have", (w, a) => { Entity e = Man(w, Arg(a, 0)); Reason = e.HitPoints().Value + " of " + e.HitPoints().Maximum; return Math.Abs(e.HitPoints().Value - e.HitPoints().Maximum) < 0.01f; });
            Commands.Register("mut.medbay", "a finished, working Medical Center in the first base, placed directly like the hangars of `hangar`", (w, a) => Medbay(w));
            Commands.Register("mut.site", "a terror site on the map that nobody flies to", (w, a) => { NeedStrategy(w); Missions.Create(w, "terror/terror^tier0"); });

            // ---- what he has
            Commands.Register("mut.note", "MAN|* remember values, mutations and all serums in the stores, for mut.only? mut.unchanged? mut.gain?", (w, a) =>
            {
                NeedStrategy(w);
                foreach (Entity e in Arg(a, 0) == "*" ? HomeCrew.All(w).Where(x => !HomeCrew.Machine(x)).ToList() : new List<Entity> { Man(w, a[0]) })
                    _notes[e.Guid().value] = new Note { Values = Values(e), Marks = Marks(e), Serums = Serums(w) };
                L.Info("MUT", "noted " + a[0] + ", serums in the stores: " + Serums(w));
            });
            RegisterCheck("mut.unchanged?", "MAN since `mut.note` neither he nor any serum in the stores changed", (w, a) =>
            {
                Entity e = Man(w, Arg(a, 0)); var n = Noted(e); var d = Changes(e, n);
                Reason = "he: " + Text(d) + ", mutations [" + n.Marks + "] -> [" + Marks(e) + "], serums [" + n.Serums + "] -> [" + Serums(w) + "]"; L.Info("MUT", a[0] + ": " + Reason);
                return d.Count == 0 && n.Marks == Marks(e) && n.Serums == Serums(w);
            });
            RegisterCheck("mut.only?", "MAN <key=n,key=n|nothing> since `mut.note` exactly these points and no others; keys timeUnits hitPoints accuracy strength reflexes bravery defence kinetic; hitPoints=-10% is a part of his health at the note. The health he has left is not looked at (mut.health?)", (w, a) =>
            {
                Entity e = Man(w, Arg(a, 0)); var n = Noted(e); var got = Changes(e, n); got.Remove("health"); var want = new Dictionary<string, float>();
                if (Arg(a, 1) != "nothing") foreach (string part in a[1].Split(','))
                {
                    var p = part.Split('='); if (p.Length != 2 || !n.Values.ContainsKey(p[0])) throw new UsageException("key=points, keys " + string.Join(" ", n.Values.Keys)); bool share = p[1].EndsWith("%");
                    float x = float.Parse(p[1].TrimEnd('%'), CultureInfo.InvariantCulture); want[p[0]] = share ? (float)Math.Round(n.Values[p[0]] * x / 100f) : x;
                }
                Reason = "wanted " + Text(want) + "; got " + Text(got); L.Info("MUT", a[0] + ": " + Reason);
                return want.Count == got.Count && want.All(k => got.TryGetValue(k.Key, out float x) && Math.Abs(x - k.Value) < 0.01f);
            });
            RegisterCheck("mut.gain?", "MAN <key> <op> <n> points since `mut.note`; key also health", (w, a) => { Entity e = Man(w, Arg(a, 0)); return Compare(Value(e, Arg(a, 1)) - Noted(e).Values[a[1]], a, 2); });
            RegisterCheck("mut.has?", "MAN none|<id,id..> he carries exactly these mutations, at home and in the mission", (w, a) =>
            {
                string want = Arg(a, 1) == "none" ? "" : string.Join(",", a[1].Split(',').OrderBy(x => x, StringComparer.Ordinal)), have = string.Join(",", Ids(Man(w, Arg(a, 0))));
                Reason = "he carries " + (have == "" ? "none" : have); return want == have;
            });
            RegisterCheck("mut.health?", "MAN <percent> his health is this part of his full health, rounded down", (w, a) =>
            {
                Entity e = Man(w, Arg(a, 0)); float hp = e.HitPoints().Value, full = e.UnmodifiedHitPoints().Value; Reason = hp + " of " + full; L.Info("MUT", a[0] + " has " + Reason + " health");
                return Math.Abs(hp - Math.Floor(full * (Num(a, 1) / 100f))) < 0.01f;
            });
            RegisterCheck("mut.state?", "MAN Available|Recovering|.. what he does at home", (w, a) => { NeedStrategy(w); Reason = HomeCrew.State(Man(w, Arg(a, 0))); return string.Equals(Reason, Arg(a, 1), StringComparison.OrdinalIgnoreCase); });
            RegisterCheck("mut.seated?", "MAN he has a seat in a dropship", (w, a) => { NeedStrategy(w); return Man(w, Arg(a, 0)).HasAssignedStrikeTeamSlot(); });

            // ---- against a man without
            RegisterCheck("mut.over?", "MAN OTHER <key> <op> <n> his value minus the other's, now; keys of mut.only? and health vision nightVision tu (time units left) carry (carrying capacity)", (w, a) =>
            {
                Entity e = Man(w, Arg(a, 0)), o = Man(w, Arg(a, 1)); float x = Value(e, Arg(a, 2)), y = Value(o, a[2]); L.Info("MUT", a[2] + ": " + a[0] + " " + x + ", " + a[1] + " " + y); return Compare(x - y, a, 3);
            });
            Commands.Register("mut.sightspot", "NAME MAN <n> [m] marks NAME.from, NAME.far (up to n tiles, and more than m, beyond the sight of MAN, a man without a mutation, line of sight free) and NAME.near (on the way, well within it); at night his night vision counts and NAME.far is dark", (w, a) => SightSpot(w, Arg(a, 0), Man(w, Arg(a, 1)), Num(a, 2), Num(a, 3, 0)));
            Commands.Register("mut.aim", "NAME SHOOTER TARGET remember the real chance to hit with the gun in hand from here, nobody shoots", (w, a) =>
            {
                Entity u = Tac.Unit(w, Arg(a, 1)), t = Tac.Unit(w, Arg(a, 2)), gun = Shots.InHand(u); if (!gun.HasAbilities()) throw new UsageException(Tac.ItemText(gun) + " cannot shoot");
                var c = FirearmConflict.Generate(u, t, gun, gun.HasSelectedAbility() ? gun.SelectedAbility().value : gun.Abilities().value.Keys.First()); c.Compute();
                _aims[Arg(a, 0)] = c.TrueChanceToHit; L.Info("MUT", a[0] + ": " + Tac.Describe(u) + " would hit " + Tac.Describe(t) + " with " + c.TrueChanceToHit.ToString("0.##") + "%");
            });
            RegisterCheck("mut.aimed?", "NAME OTHERNAME <op> <n> difference between two remembered chances", (w, a) => Compare(Aim(Arg(a, 0)) - Aim(Arg(a, 1)), a, 2));
        }

        // ---- who and what
        private static object Honour(string method, params object[] args)
        {
            var m = AccessTools.Method(typeof(Honours), method) ?? throw new UsageException("Honours." + method + " is gone");
            try { return m.Invoke(null, args); } catch (TargetInvocationException x) { throw x.InnerException ?? x; }
        }
        private static Entity Man(World w, string who) => (Entity)Honour("Man", w, who);
        private static Component Box(World w) { var args = new object[] { w, null }; Honour("Dialog", args); return args[1] as Component; }
        private static float Aim(string name) => _aims.TryGetValue(name, out float x) ? x : throw new UsageException("no `cmd mut.aim " + name + "` before");
        private static Note Noted(Entity e) => _notes.TryGetValue(e.Guid().value, out var n) ? n : throw new UsageException("no `cmd mut.note` for him before");

        private static readonly string[] KEYS = { "timeUnits", "hitPoints", "accuracy", "strength", "reflexes", "bravery", "defence", "kinetic", "health" };
        private static Dictionary<string, float> Values(Entity e) => KEYS.ToDictionary(k => k, k => Value(e, k));
        private static float Value(Entity e, string key)
        {
            switch (key)
            {
                case "timeUnits": return e.TimeUnits().Maximum;
                case "hitPoints": return e.UnmodifiedHitPoints().Maximum;
                case "accuracy": return e.Accuracy().Value;
                case "strength": return e.Strength().Value;
                case "reflexes": return e.Reflexes().Value;
                case "bravery": return e.Bravery().Value;
                case "defence": return e.Get<Defence>()?.Value ?? 0;
                case "kinetic": { var r = e.Get<ResistancesComponent>(); return r != null && r.value.TryGetValue(DataLoadedEnums.DamageType.Kinetic(), out var x) && x != null ? x.Value : 0; }
                case "health": return e.HitPoints().Value;
                case "tu": return e.TimeUnits().Value;
                case "vision": return e.Get<VisionRange>()?.Value ?? throw new UsageException("he has no vision here, only in a mission");
                case "nightVision": return e.Get<NightVisionRange>()?.Value ?? 0;
                case "carry": return Xenonauts.Common.Systems.CarryCapacitySystem.CalculateCarryCapacity(e, e.Strength());
                default: throw new UsageException("no key " + key);
            }
        }
        private static Dictionary<string, float> Changes(Entity e, Note n) => Values(e).Select(v => new KeyValuePair<string, float>(v.Key, v.Value - n.Values[v.Key])).Where(v => Math.Abs(v.Value) > 0.01f).ToDictionary(v => v.Key, v => v.Value);
        private static string Text(Dictionary<string, float> d) => d.Count == 0 ? "nothing" : string.Join(", ", d.Select(v => v.Key + " " + v.Value.ToString("+0.#;-0.#;0", CultureInfo.InvariantCulture)));
        private static IEnumerable<string> Ids(Entity e) => (e.Get<HistoryComponent>()?.value.Keys ?? Enumerable.Empty<string>()).Where(k => k.StartsWith(HAS, StringComparison.Ordinal)).Select(k => k.Substring(HAS.Length)).OrderBy(k => k, StringComparer.Ordinal);
        /// <summary>Everything the mod wrote about mutations into his history.</summary>
        private static string Marks(Entity e) => string.Join(" ", (e.Get<HistoryComponent>()?.value ?? new Dictionary<string, float>()).Where(k => k.Key.StartsWith(HAS, StringComparison.Ordinal) || k.Key.StartsWith(GOT, StringComparison.Ordinal)).OrderBy(k => k.Key, StringComparer.Ordinal).Select(k => k.Key + "=" + k.Value));
        private static string Serums(World w)
        {
            Entity home = Game.FirstBase(w) ?? throw new UsageException("no base");
            return string.Join(" ", Gear.GetContentsOfInventorySlot(Gear.Slot(home, MainBaseSlots.Stores())).Select(i => (p: System.IO.Path.GetFileNameWithoutExtension(Gear.PathOf(i) ?? ""), n: i.HasQuantity() ? i.Quantity().Value : 1f))
                .Where(x => x.p.StartsWith("xo_serum_", StringComparison.Ordinal) && x.n > 0).OrderBy(x => x.p, StringComparer.Ordinal).Select(x => x.p.Substring(9) + "x" + x.n));
        }

        // ---- the click. It runs in the next frame, outside the update of the world, like every event of the mouse: there the world takes changes at once, and the mod asks for that
        private static void Later(string what, Action a) => Host.Run(Wait(what, a));
        private static IEnumerator Wait(string what, Action a) { yield return null; try { a(); } catch (Exception e) { L.Fail("MUT", what + ": " + L.Say(e)); } }

        private static void Click(World w, Entity e)
        {
            NeedStrategy(w); if (UiPilot.DialogOpen(w)) throw new UsageException("a window is open already");
            var p = UnityEngine.Object.FindObjectsOfType<SoldierInfoPanelController>().FirstOrDefault(x => x.isActiveAndEnabled && x.Target != null && x.Target.X == e) ?? throw new UsageException("his page is not open: cmd soldier MAN, wait 2");
            var pic = p.mergedPortraitImage != null && p.mergedPortraitImage.isActiveAndEnabled ? (Graphic)p.mergedPortraitImage : p.missingPortraitImage; if (pic == null || !pic.isActiveAndEnabled) throw new UsageException("no portrait is shown");
            var root = pic.canvas.rootCanvas; Camera cam = root.renderMode == RenderMode.ScreenSpaceOverlay ? null : root.worldCamera; var c = new Vector3[4]; pic.rectTransform.GetWorldCorners(c);
            var at = RectTransformUtility.WorldToScreenPoint(cam, (c[0] + c[2]) / 2); var mouse = EventSystem.current ?? throw new UsageException("the game has no mouse now");
            var data = new PointerEventData(mouse) { position = at, pressPosition = at, button = PointerEventData.InputButton.Left, clickCount = 1 };
            var hits = new List<RaycastResult>(); mouse.RaycastAll(data, hits); if (hits.Count == 0) throw new UsageException("a click at " + at + " hits nothing at all");
            var hit = hits[0]; var take = ExecuteEvents.GetEventHandler<IPointerClickHandler>(hit.gameObject);
            string say = "a click at " + at + " hits " + hit.gameObject.name + ", " + (take == null ? "which nobody listens to" : take.name + " takes it with " + string.Join(", ", take.GetComponents<IPointerClickHandler>().Select(x => x.GetType().Name)));
            L.Info("MUT", say); if (take == null) return;   // the player's click does nothing either: the next line of the script sees that
            data.pointerCurrentRaycast = data.pointerPressRaycast = hit;
            Later("click on the portrait", () => ExecuteEvents.Execute(take, data, ExecuteEvents.pointerClickHandler));
        }

        // ---- a room for the wounded, as Projects.Hangars places its hangars
        private static void Medbay(World w)
        {
            NeedStrategy(w); Entity site = Game.FirstBase(w) ?? throw new UsageException("no base"); var grid = site.BuildingGrid().value; var power = w.GetSystem<PowerSystem>();
            if (w.GetSystem<StrategyActorHealthSystem>().CalculateMaximumHealingRate(site) > 0) throw new UsageException("the base heals already");
            bool Taken(int x, int y) => (grid.GetCell(new Vector3(x, y, 0))?.Count ?? 0) > 0;
            for (int x = 0; x < grid.Width; x++) for (int y = 0; y < grid.Depth; y++)
            {
                if (grid.GetCell(new Vector3(x, y, 0)) == null || Taken(x, y) || !new[] { (x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1) }.Any(c => c.Item1 >= 0 && c.Item2 >= 0 && c.Item1 < grid.Width && c.Item2 < grid.Depth && Taken(c.Item1, c.Item2))) continue;
                Entity b = AssetReference.Asset<Template>("construction/building/medical_room", GameScreens.Strategy).Get().Create(w); var way = OrientationComponent.Orientation.Horizontal;
                b.AddBuildingGrid(site.BuildingGrid()).AddOrientation(way).AddPosition(new Vector3(x, y, 0)).AddRotation(new OrientationComponent { value = way }.ToRotation()).LinkToBuildSite(site)
                    .TriggerBuildingStateMachine(BuildingStateMachineComponent.Triggers.GoTo, BuildingStateMachineComponent.States.Enabled);
                float gap = power.GetGeoBasePowerUsage(site) - power.GetGeoBasePowerGeneration(site);
                Entity plant = gap > 0 ? site.Buildings().FirstOrDefault(z => StrategyArchetypes.EnabledPowerProducer.Accepts(z)) : null;
                if (plant != null) { var g = plant.PowerGeneration(); plant.Add(new PowerGeneration(g.Minimum, g.Value + gap, Mathf.Max(g.Maximum, g.Value + gap))); }
                if (!StrategyArchetypes.EnabledMedBayHitPointsHealing.Accepts(b)) throw new Exception("the new room does not work: state " + b.BuildingStateMachine().State);
                L.Info("STRATEGY", "Medical Center at " + x + "," + y + (plant != null ? ", " + gap + " more power" : "")); return;
            }
            throw new UsageException("no free cell beside the base");
        }

        // ---- the mission
        private static void SightSpot(World w, string name, Entity man, float extra, float least)
        {
            NeedTactical(w); if (Ids(man).Any()) throw new UsageException("the man must be one without a mutation");
            var light = w.GetSystem<LightSystem>(); var los = w.GetSystem<SightSystem>().LineOfSight; bool night = light.Mode == LightSystem.OperationMode.Night;
            float reach = night ? Math.Min(man.VisionRange().Value, man.NightVisionRange().Value) : man.VisionRange().Value;
            var free = Tac.FreeTilesAround(w, Tac.Where(man), 200, int.MaxValue); var clock = Stopwatch.StartNew(); int tried = 0;
            for (int i = 0; i < free.Count; i++)
            {
                // starts spread over the map, not all of one corner
                Address a = free[(int)((long)i * 7919 % free.Count)];
                foreach (Address b in free)
                {
                    float d = a.EuclidTileDistanceTo(b); if (d <= reach + Math.Max(0.5f, least + 0.1f) || d > reach + extra - 0.2f) continue;
                    if (clock.ElapsedMilliseconds > 12000) throw new UsageException("no spot found in 12 s, " + tried + " pairs of tiles tried, his sight " + reach);
                    tried++; if (!los.CanSee(a, b, 360f)) continue;
                    // a lamp, a flare or a comrade near by would show the tile to anybody
                    if (night && light.IsInRangeOfAnyLightSource(man, a, Direction.North, man.NightVisionRange(), 360f, b)) continue;
                    var near = free.Where(t => t.EuclidTileDistanceTo(a) <= reach - 3 && t.EuclidTileDistanceTo(a) >= reach / 2 && t.EuclidTileDistanceTo(b) < d * 0.6f && los.CanSee(a, t, 360f)).OrderBy(t => t.EuclidTileDistanceTo(b)).ToList();
                    if (near.Count == 0) continue;
                    Tac.Mark(name + ".from", a); Tac.Mark(name + ".far", b); Tac.Mark(name + ".near", near[0]);
                    L.Info("MUT", (night ? "night" : "day") + ": a man without mutation sees " + reach + " tiles, wanted up to " + extra + " more; far is " + d.ToString("0.0") + " away, near " + near[0].EuclidTileDistanceTo(a).ToString("0.0") + ", " + tried + " pairs tried"); return;
                }
            }
            throw new UsageException("no two free tiles " + reach + " to " + (reach + extra) + " apart that see each other");
        }
    }
}
