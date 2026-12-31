using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Artitas;
using Artitas.Core.Utils;
using Artitas.Utils;
using Common.Components;
using Common.Content;
using Common.Mechanics.Factions;
using HarmonyLib;
using UnityEngine;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Item;
using Xenonauts.Common.GameOvers;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Data.EntitySelectors;
using Xenonauts.Strategy.Data.EntityEffects;
using Xenonauts.Strategy.Factories;
using Xenonauts.Strategy.Systems;
using static XoAutoTest.Commands;

namespace XoAutoTest
{
    /// <summary>Research and engineering, what they need and what they give.</summary>
    internal static class Projects
    {
        private static readonly Dictionary<string, float> _noted = new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase);
        internal static void Reset() => _noted.Clear();

        internal static void Register()
        {
            Commands.Register("project.start", "<research/file | engineering/file> put it into the first base's queue, with cost and gates", (w, a) => Start(w, Arg(a, 0)));
            Commands.Register("project.force", "<project> finish it now with its effects, whatever its gates say; nothing when it is done", (w, a) => Force(w, Arg(a, 0)));
            RegisterCheck("project?", "<project> locked|open|done", (w, a) => { string s = State(Find(w, Arg(a, 0))); bool ok = s == Want(Arg(a, 1), false); if (!ok) L.Info("PROJECT", a[0] + " is " + s); return ok; });
            RegisterCheck("projects?", "<regex> locked|open|done|any <op> <n> number of projects in that state", (w, a) =>
            {
                NeedStrategy(w); var re = Rx(Arg(a, 0)); string want = Want(Arg(a, 1), true);
                var hit = All(w).Where(p => re.IsMatch(Path(p)) && (want == "any" || State(p) == want)).ToList();
                bool ok = Compare(hit.Count, a, 2);
                if (!ok) L.Info("PROJECT", hit.Count + " " + want + ": " + string.Join(", ", hit.Take(40).Select(Path)));
                return ok;
            });
            Commands.Register("projects.finish", "<regex> <n> finish the first n open ones that can be done only once", (w, a) =>
            {
                NeedStrategy(w); var re = Rx(Arg(a, 0));
                var l = All(w).Where(p => re.IsMatch(Path(p)) && State(p) == "open" && !p.ProjectMeta().Has(ProjectMetaComponent.Type.Repeatable)).Select(Path).ToList();
                foreach (var p in l.Take((int)Num(a, 1))) Force(w, p.StartsWith("projects/") ? p.Substring(9) : p);
                L.Info("PROJECT", l.Count + " were open");
            });
            Commands.Register("project.play", "<project..> finish each now; a warning for every one the game still had locked", (w, a) =>
            {
                var locked = new List<string>(); int n = 0;
                foreach (string name in a)
                {
                    string s = State(Find(w, name)); if (s == "done") continue;
                    if (s == "locked") locked.Add(name);
                    Force(w, name); n++;
                }
                L.Info("PROJECT", n + " of " + a.Length + " played");
                if (locked.Count > 0) L.Warn("PROJECT", "still locked in the game: " + string.Join(", ", locked));
            });
            Commands.Register("evidence", "<item/path..> one of each into the first base's stores, by the exact path under template/strategy", (w, a) =>
            {
                NeedStrategy(w); var all = StrategyTools.ItemRefs(); var none = new List<string>();
                foreach (string path in a)
                {
                    var hit = all.FirstOrDefault(r => { string q = (StrategyTools.RelPath(r) ?? "").Replace('\\', '/').Replace(".json", ""); return q == path || q.EndsWith("/" + path); });
                    if (hit == null) none.Add(path); else StrategyTools.Give(w, Site(w), hit, 1);
                }
                L.Info("STRATEGY", a.Length - none.Count + " thing(s) found");
                if (none.Count > 0) L.Warn("STRATEGY", "no such item: " + string.Join(", ", none));
            });
            Commands.Register("regions.hold", "no region is lost: panic and infiltration back to 0 everywhere (a script that plays no missions loses the war otherwise)", (w, a) =>
            {
                NeedStrategy(w); var log = new List<string>();
                foreach (var r in w.GetSystem<RegionalRelationsSystem>().GetAllPoliticalGeoRegions().ToList())
                {
                    log.Add(r.GeoRegion().value + " " + r.RegionalRelations().Value.ToString("0") + "/" + r.RegionalInfiltration().Value.ToString("0") + " " + r.RelationshipStatus().value);
                    r.AddRegionalRelations(0f); r.AddRegionalInfiltration(0f);
                    if (r.RelationshipStatus().value != RelationshipStatusComponent.Type.Stable) r.AddRelationshipStatus(RelationshipStatusComponent.Type.Stable);
                }
                L.Info("STRATEGY", "regions held, before: " + string.Join(", ", log));
            });
            RegisterCheck("store?", "<item stem or regex> <op> <n> amount in the first base's stores", (w, a) =>
            {
                NeedStrategy(w); var item = StrategyTools.FindItem(Arg(a, 0));
                float n = Site(w).GetItem(item, MainBaseSlots.Stores()).Select(e => e.HasQuantity() ? e.Quantity().Value : 1f).GetOr(0f);
                // endless stock: "infinite >= 1e6" holds, "infinite == n" does not
                bool ok = Compare(n, a, 1); if (!ok) L.Info("STORE", StrategyTools.Stem(item) + ": " + n); return ok;
            });
            RegisterCheck("projects.art?", "<regex> name, description and picture of every project load", (w, a) =>
            {
                NeedStrategy(w); var re = Rx(Arg(a, 0)); int n = 0, bad = 0;
                foreach (var p in All(w).Where(p => re.IsMatch(Path(p))))
                {
                    n++; var why = new List<string>(); bool eng = Path(p).Contains("/engineering/");
                    Text(why, "name", p.HasName() ? p.Name().value : null); Text(why, "description", p.HasDescription() ? p.Description().value : null);
                    if (p.HasPortrait()) Picture(why, "picture", p.Portrait().value, eng ? "preview_placeholder_engineering" : null); else if (eng) why.Add("no picture");
                    if (why.Count > 0) { bad++; L.Info("ART", Path(p) + ": " + string.Join(", ", why)); }
                }
                L.Info("ART", n + " project(s), " + bad + " with something missing"); return n > 0 && bad == 0;
            });
            RegisterCheck("items.art?", "<regex> name and pictures of every strategy item load", (w, a) =>
            {
                NeedStrategy(w); var re = Rx(Arg(a, 0)); int n = 0, bad = 0; var none = new List<string>();
                foreach (var r in StrategyTools.ItemRefs().Where(r => re.IsMatch(StrategyTools.RelPath(r) ?? "")))
                {
                    n++; var why = new List<string>();
                    try
                    {
                        var t = r.Get(); Text(why, "name", t.Get<NameComponent>()?.value); int pics = 0;
                        foreach (var kv in Sprites(t)) { pics++; Picture(why, kv.Key, kv.Value, null); }
                        // most items show the picture of their ground-combat twin
                        var gc = Xenonauts.Common.Util.ItemTranslationUtil.TranslateToGC(r);
                        if (gc != null && gc.Exists()) foreach (var kv in Sprites(gc.Get())) { pics++; Picture(why, "ground-combat " + kv.Key, kv.Value, null); }
                        if (pics == 0) none.Add(StrategyTools.Stem(r));
                    }
                    catch (Exception e) { why.Add(e.GetType().Name + ": " + e.Message); }
                    if (why.Count > 0) { bad++; L.Info("ART", StrategyTools.RelPath(r) + ": " + string.Join(", ", why)); }
                }
                L.Info("ART", n + " item(s), " + bad + " with something missing, " + none.Count + " name no picture at all: " + string.Join(", ", none)); return n > 0 && bad == 0;
            });
            Commands.Register("remember", "player <component> | region <component> | damage <species> | var <name>: a number for grew?", (w, a) => { string k = Key(a); _noted[k] = Number(w, a); L.Info("NOTE", k + " = " + _noted[k]); });
            RegisterCheck("grew?", "<the same words as in remember> <op> <x> how much it rose since", (w, a) =>
            {
                string k = Key(a); if (!_noted.TryGetValue(k, out float old)) throw new UsageException("no `cmd remember " + k + "` before this");
                float now = Number(w, a); float top = Arg(a, 0) == "player" && Game.Player(w).Get(Component(Arg(a, 1))) is RangeComponent rc ? rc.Maximum : float.MaxValue;
                L.Info("NOTE", k + ": " + old + " -> " + now + (now >= top ? ", its maximum" : "")); return now >= top || Compare(now - old, a, 2);
            });
            RegisterCheck("own?", "<regex> <op> <n> the player's aircraft (type name) and living vehicles or units (template path)", (w, a) =>
            {
                NeedStrategy(w); var re = Rx(Arg(a, 0));
                var names = w.GetSystem<XenonautAircraftSystem>().GetXenonautAircraft().Select(e => e.HasXenonautAircraftType() ? e.XenonautAircraftType().value : Gear.PathOf(e))
                    .Concat(w.FindAllEntitiesMatching(StrategyArchetypes.StrategyActor).Where(e => HomeCrew.Active(e) && !e.IsLinkedToBigCheese(Xenonauts.XenonautsConstants.Players.ALIEN)).Select(e => (Gear.PathOf(e) ?? "").Replace(".json", ""))).ToList();
                bool ok = Compare(names.Count(x => x != null && re.IsMatch(x)), a, 1);
                if (!ok) L.Info("OWN", string.Join(", ", names.GroupBy(x => x ?? "?").Select(g => g.Key + " x" + g.Count()).Take(40)));
                return ok;
            });
            Commands.Register("hangar", "<n> at least n finished, empty hangars in the first base", (w, a) => Hangars(w, (int)Num(a, 0, 1)));
            Commands.Register("nogameover", "remove the campaign's defeats and victories", (w, a) =>
            {
                NeedStrategy(w); var l = w.GetSystem<StrategyGameOverSystem>().GetGameOvers().ToList(); foreach (var e in l) e.Delete();
                L.Info("STRATEGY", l.Count + " game over(s) removed");
            });
        }

        private static Entity Site(World w) => Game.FirstBase(w) ?? throw new UsageException("no base");
        private static IEnumerable<Entity> All(World w) => w.GetSystem<ProjectSystem>().Projects.ToList();
        private static string Path(Entity p) { string s = (Gear.PathOf(p) ?? "?").Replace(".json", ""); int i = s.IndexOf("projects/", StringComparison.OrdinalIgnoreCase); return i > 0 ? s.Substring(i) : s; }
        private static Entity Find(World w, string project)
        {
            NeedStrategy(w); if (!project.Contains("/")) throw new UsageException("project = research/<file> or engineering/<file>");
            var p = w.GetSystem<ProjectSystem>().GetProjectFromCache("projects/" + project); return p.IsSet ? p.Value : throw new UsageException("no project " + project);
        }
        private static string Want(string s, bool any) => s == "locked" || s == "open" || s == "done" || any && s == "any" ? s : throw new UsageException("state: locked | open | done" + (any ? " | any" : ""));
        private static string State(Entity p) =>
            p.HasProjectTasks() && p.ProjectTasks().Any(t => t.IsInProjectStateMachine(ProjectStateMachineComponent.States.Finished)) ? "done"
            : p.UnlockedStateMachine().IsInState(UnlockedStateMachineComponent.States.Unlocked) ? "open" : "locked";

        private static void Start(World w, string name)
        {
            Entity p = Find(w, name), site = Site(w); string s = State(p);
            if (s == "locked") throw new UsageException(name + " is still locked: " + p.Prerequisites().ApplySlow(Prerequisite.Types.Unlocks, p));
            if (s == "done" && !p.ProjectMeta().Has(ProjectMetaComponent.Type.Repeatable)) throw new UsageException(name + " is done already");
            // research belongs to the player, engineering to a base
            Entity q = new[] { site, Game.Player(w) }.Where(e => e.HasProjectQueues()).SelectMany(e => e.ProjectQueues()).FirstOrDefault(x => x.ProjectType().Is(p.ProjectType())) ?? throw new UsageException("the base has no queue for " + p.ProjectType());
            var can = q.ProjectQueue().CanEnqueueProjectSlow(q, p);
            if (can.Failed || !q.ProjectQueue().CanEnqueueProjectFast(q, p)) throw new UsageException(name + " cannot start: " + can);
            q.ProjectQueue().EnqueueProject(q, p);
            L.Info("PROJECT", name + " started");
        }

        /// <summary>The game's own ProjectSystem.CompleteProject, for the first base instead of the selected one.</summary>
        private static void Force(World w, string name)
        {
            Entity p = Find(w, name); if (State(p) == "done") return;
            Entity site = Site(w);
            Entity t = Template.CreateProjectTask(p).Add(new ProgressPoints(1f, 1f, 1f)).Add(p.ProjectStateMachine().UnsafeCopy()).Create(w);
            MyOneSelector.Set<MyGeoBaseSelector>(t.ProjectStateMachine().AllEffects(), site);
            t.AddTasks(Effects.TriggerProjectStateMachine(ProjectStateMachineComponent.Triggers.GoTo, ProjectStateMachineComponent.States.Finished));
            MyOneSelector.Set<MyGeoBaseSelector>(t.ProjectStateMachine().AllEffects(), null);
            L.Info("PROJECT", name + " forced, now " + State(p));
        }

        // ---- texts and pictures
        private static void Text(List<string> why, string what, string s) { if (string.IsNullOrWhiteSpace(s)) why.Add("no " + what); }
        private static void Picture(List<string> why, string what, AssetReference<Sprite> r, string placeholder)
        {
            string path = "?"; try { path = r?.Descriptor?.ToString() ?? "none"; } catch { }
            try
            {
                Sprite s = r?.Get();
                if (s == null || s.texture == null) why.Add(what + " does not load (" + path + ")");
                else if (placeholder != null && (path.Contains(placeholder) || s.name.Contains(placeholder))) why.Add(what + " is the placeholder");
            }
            catch (Exception e) { why.Add(what + " " + e.GetType().Name + " (" + path + ")"); }
        }
        /// <summary>Every sprite a template names, its own and inherited ones.</summary>
        private static IEnumerable<KeyValuePair<string, AssetReference<Sprite>>> Sprites(Template t)
        {
            var done = new HashSet<Type>();   // a child's component replaces the parent's
            foreach (var c in new[] { t }.Concat(t.Ancestry.Select(p => p.Get())).SelectMany(x => x.Components).Where(c => done.Add(c.GetType())))
                foreach (var f in c.GetType().GetFields(BindingFlags.Public | BindingFlags.Instance))
                    if (f.FieldType == typeof(AssetReference<Sprite>) && f.GetValue(c) is AssetReference<Sprite> r) yield return new KeyValuePair<string, AssetReference<Sprite>>(c.GetType().Name.Replace("Component", ""), r);
        }

        // ---- numbers
        private static string Key(string[] a) => Arg(a, 0) + " " + Arg(a, 1);
        private static float Number(World w, string[] a)
        {
            NeedStrategy(w); string what = Arg(a, 1);
            switch (Arg(a, 0))
            {
                case "var": { Entity v = StrategyTools.FindVar(w, what) ?? throw new UsageException("no global variable " + what); return v.HasFloat() ? v.Float().value : v.HasBool() ? (v.Bool().value ? 1 : 0) : v.HasDoomsdayCounter() ? v.DoomsdayCounter().Value : throw new UsageException(what + " is no number"); }
                case "damage":
                    {
                        Entity me = Game.Player(w); // a species without an entry counts as 1 (FindResistanceTo), and the effect starts from 1 too
                        if (!me.HasSpeciesDamageModifier()) return 1;
                        foreach (var kv in me.SpeciesDamageModifier()) if (string.Equals(kv.Key.value, what, StringComparison.OrdinalIgnoreCase)) return kv.Value.Value;
                        return 1;
                    }
                case "player": { var c = Game.Player(w).Get(Component(what)); return c == null ? 0 : Value(c); }
                case "region": { Type t = Component(what); var l = w.FindAllEntitiesMatching(Matcher.All(t)).ToList(); if (l.Count == 0) throw new UsageException("nothing has " + what); return l.Sum(e => Value(e.Get(t))); }
                default: throw new UsageException("player <component> | region <component> | damage <species> | var <name>");
            }
        }
        private static Type Component(string name) => AccessTools.GetTypesFromAssembly(typeof(ProjectSystem).Assembly).FirstOrDefault(t => (t.Name == name || t.Name == name + "Component") && typeof(IComponent).IsAssignableFrom(t) && !t.IsAbstract) ?? throw new UsageException("no component " + name);
        private static float Value(IComponent c)
        {
            if (c is RangeComponent r) return r.Value;
            object v = c.GetType().GetField("value")?.GetValue(c); try { return Convert.ToSingle(v); } catch { throw new UsageException(c.GetType().Name + " is no number"); }
        }

        // ---- hangars
        /// <summary>Not through the construction prerequisites: the three grid ones ask ConstructBuildingElement for the building in the hand of the open build
        /// screen and throw without it, and the start base has power for one more hangar only. So the way the game lays out its start base: place, link, GoTo.</summary>
        private static void Hangars(World w, int n)
        {
            NeedStrategy(w); Entity site = Site(w); var grid = site.BuildingGrid().value; var power = w.GetSystem<PowerSystem>();
            int Free() => w.FindAllEntitiesMatching(StrategyArchetypes.EmptyEnabledHangarOnSite).Count(h => h.IsLinkedToBuildSite(site));
            int had = Free(), built = 0; var filled = new HashSet<Vector2Int>(); // the grid itself may learn of a building only after this command
            Vector2Int Cell(Vector3 v) => new Vector2Int(Mathf.RoundToInt(v.x), Mathf.RoundToInt(v.y));
            bool Taken(Vector2Int c) => filled.Contains(c) || (grid.GetCell(new Vector3(c.x, c.y, 0))?.Count ?? 0) > 0;
            var beside = new[] { Vector2Int.up, Vector2Int.down, Vector2Int.left, Vector2Int.right };
            for (; had + built < n; built++)
            {
                Entity b = AssetReference.Asset<Template>("construction/building/hangar", Xenonauts.GameScreens.Strategy).Get().Create(w); Vector2 size = (Vector3)b.Size();
                (Vector3 At, OrientationComponent.Orientation Way, List<Vector2Int> Cells)? place = null;
                foreach (bool touching in new[] { true, false })          // a room apart from the base is no rule of the game, but good enough for a test
                    foreach (var way in new[] { OrientationComponent.Orientation.Horizontal, OrientationComponent.Orientation.Vertical })
                        for (int x = 0; x < grid.Width && place == null; x++) for (int y = 0; y < grid.Depth && place == null; y++)
                        {
                            var at = new Vector3(x, y, 0);
                            var cells = Xenonauts.Strategy.Data.BuildingGrid.GenerateFootprint(at, new OrientationComponent { value = way }.ToRotation(), size).Select(Cell).ToList();
                            if (cells.Any(c => grid.GetCell(new Vector3(c.x, c.y, 0)) == null || Taken(c))) continue;
                            if (touching && !cells.Any(c => beside.Any(d => !cells.Contains(c + d) && Taken(c + d)))) continue;
                            place = (at, way, cells);
                        }
                if (place == null) { b.Delete(); throw new UsageException("room for " + built + " more hangar(s) only, " + (had + built) + " empty of " + n + " asked: the " + grid.Width + "x" + grid.Depth + " grid of the base is full"); }
                var p = place.Value;
                b.AddBuildingGrid(site.BuildingGrid()).AddOrientation(p.Way).AddPosition(p.At).AddRotation(new OrientationComponent { value = p.Way }.ToRotation()).LinkToBuildSite(site)
                    .TriggerBuildingStateMachine(BuildingStateMachineComponent.Triggers.GoTo, BuildingStateMachineComponent.States.Enabled);
                foreach (var c in p.Cells) filled.Add(c);
                if (!StrategyArchetypes.EmptyEnabledHangarOnSite.Accepts(b)) throw new Exception("the new hangar is no empty, enabled hangar: state " + b.BuildingStateMachine().State);
            }
            // else the next real building of this base would stay disabled
            float gap = power.GetGeoBasePowerUsage(site) - power.GetGeoBasePowerGeneration(site);
            Entity plant = gap > 0 ? site.Buildings().FirstOrDefault(x => StrategyArchetypes.EnabledPowerProducer.Accepts(x)) : null;
            if (plant != null) { var g = plant.PowerGeneration(); plant.Add(new PowerGeneration(g.Minimum, g.Value + gap, Mathf.Max(g.Maximum, g.Value + gap))); }
            L.Info("STRATEGY", had + " empty hangar(s), " + built + " more built" + (plant != null ? ", " + gap + " more power" : ""));
            if (Free() < n) throw new UsageException(Free() + " empty hangar(s) found instead of " + n);
        }
    }
}
