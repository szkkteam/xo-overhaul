using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using Artitas;
using Artitas.Components;
using Artitas.Core.Utils;
using Artitas.Utils;
using Common.Boards;
using Common.Components;
using Common.Content;
using Common.Content.Descriptors;
using Common.Mechanics.Factions;
using Common.Screens;
using Common.Taxonomies;
using HarmonyLib;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Stats;
using Xenonauts.Common.Systems;
using Xenonauts.Common.UI.Unity.CustomEditors;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Systems.Debugging;
using Xenonauts.GroundCombat.Systems.Objectives;
using Xenonauts.Strategy;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Components.MainBase;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Factories;
using Xenonauts.Strategy.Systems;
using Xenonauts.Strategy.Utils;
using Xenonauts.UI;
using CombatRank = Xenonauts.Common.Components.Combatant.Rank;

namespace XoDevTools
{
    internal static class Commands
    {
        internal enum Layer { NoWorld, Strategy, GroundCombat, Other }

        internal static bool VanillaCheatsOn => XenonautsConstants.CheatMode;

        private static readonly int[] RANK_RATINGS = { 1, 6, 17, 32, 50, 70, 98, 128 };

        private const string HELP =
@"Commands (case-insensitive; <name> matches a file name or part of a path):
 general:  help | clear | vanilla on|off  (vanilla -cheatmode/-showDebugUI: H = GC cheat panel, letter cheat keys)
 STRATEGY
  cash [amount=100000]            add funds
  research <name> | avail | all | list [filter]   complete research (all = repeat until nothing is left)
  finish                          finish all running research/engineering + buildings under construction
  item <name> [qty=1] | item list [filter]        put items into the selected base's stores
  aircraft <name> | aircraft list  build an aircraft instantly into an empty hangar (e.g. dropship_tier2)
  recruit [n=8]                   hire n soldiers for free (bypasses living space)
  soldiers                        list soldiers with rank and stats
  stats [value=90] [name|all]     set Accuracy/TU/Reflexes/Bravery/HP/Strength/Psi of soldiers
  promote [name|all]              raise rank by one (fires the promotion event)
  day [n=1] | day stop            fast-forward n days (top speed, then restores your speed)
  mission <name> [force] | mission list [filter]  start a strategy mission now (e.g. abduction^tier2)
 GROUND COMBAT
  reveal | tu | heal | god on|off | win
  kill [visible|all]              kill visible aliens (default) or every alien
  spawn <producer> | spawn list [filter]  spawn an alien crew/producer in the alien spawn zone nearest the selected soldier
                                  (producers: data/common/template_producers, e.g. ufos/crew_scout^psyon)";

        // ---------------------------------------------------------------- plumbing

        internal static void Out(string msg)
        {
            DevConsole.Print(msg);
            DevToolsLifecycle.Log.Warn("[xo_devtools] " + msg.Replace("\n", " | "));
        }

        internal static World CurrentWorld()
        {
            IGameMain gm = GlobalGameMain.Instance;
            if (gm == null) return null;
            // CurrentWorld is only set while a WorldManagedScreen is inside Update/event handling and is
            // cleared right after (WorldManagedScreen.cs). OnGUI runs outside that window, so fall back to
            // LastKnownWorld (the current screen's world) — the same pattern the game uses (ScribanSystem).
            Optional<World> w = gm.CurrentWorld.IfNone(() => gm.LastKnownWorld);
            return w.IsSet ? w.Value : null;
        }

        internal static Layer CurrentLayer(out World world)
        {
            world = CurrentWorld();
            if (world == null) return Layer.NoWorld;
            if (world.HasSystem<ProjectSystem>()) return Layer.Strategy;
            if (world.HasSystem<DamageSystem>()) return Layer.GroundCombat;
            return Layer.Other;
        }

        internal static void Execute(string line)
        {
            DevToolsLifecycle.Log.Warn("[xo_devtools] > " + line);
            string[] parts = line.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
            if (parts.Length == 0) return;
            string cmd = parts[0].ToLowerInvariant();
            string[] a = parts.Skip(1).ToArray();
            Layer layer = CurrentLayer(out World world);

            switch (cmd)
            {
                case "help": case "?": DevConsole.Print(HELP); return;
                case "clear": DevConsole.Clear(); return;
                case "vanilla": Vanilla(a); return;
            }

            bool strategyCmd = new[] { "cash", "research", "finish", "item", "aircraft", "recruit", "soldiers", "stats", "promote", "day", "mission" }.Contains(cmd);
            bool gcCmd = new[] { "reveal", "tu", "heal", "god", "win", "kill", "spawn" }.Contains(cmd);
            if (!strategyCmd && !gcCmd) { Out("unknown command '" + cmd + "' - type help"); return; }
            if (strategyCmd && layer != Layer.Strategy) { Out("'" + cmd + "' works in the strategy layer (geoscape); current: " + layer); return; }
            if (gcCmd && layer != Layer.GroundCombat) { Out("'" + cmd + "' works in ground combat; current: " + layer); return; }

            switch (cmd)
            {
                case "cash": Cash(world, a); break;
                case "research": Research(world, a); break;
                case "finish": Finish(world); break;
                case "item": Item(world, a); break;
                case "aircraft": Aircraft(world, a); break;
                case "recruit": Recruit(world, a); break;
                case "soldiers": ListSoldiers(world); break;
                case "stats": Stats(world, a); break;
                case "promote": Promote(world, a); break;
                case "day": Day(world, a); break;
                case "mission": Mission(world, a); break;
                case "reveal": Reveal(world); break;
                case "tu": Tu(world); break;
                case "heal": Heal(world); break;
                case "god": God(world, a); break;
                case "win": Win(world); break;
                case "kill": Kill(world, a); break;
                case "spawn": Spawn(world, a); break;
            }
        }

        private static float ArgF(string[] a, int i, float def)
        {
            return a.Length > i && float.TryParse(a[i], NumberStyles.Float, CultureInfo.InvariantCulture, out float v) ? v : def;
        }

        private static string RefPath<T>(IReference<T> r)
        {
            if (r == null) return "?";
            try
            {
                if (r is IAssetReference ar && ar.Descriptor is AssetDescriptor d) return d.GetRelativePathWithoutExtension();
            }
            catch { }
            return r.ToString();
        }

        private static string TemplatePath(IReference<Template> r)
        {
            try { AssetDescriptor d = r.GetAssetDescriptor(); if (d != null) return d.GetRelativePathWithoutExtension(); }
            catch { }
            return RefPath(r);
        }

        private static string LastSegment(string path)
        {
            int i = path.LastIndexOf('/');
            return i >= 0 ? path.Substring(i + 1) : path;
        }

        // Best-tier match: exact file name, then path suffix, then substring.
        private static List<T> Match<T>(IEnumerable<T> items, Func<T, string> key, string q)
        {
            q = q.ToLowerInvariant().Replace('\\', '/');
            List<(T item, string k)> all = items.Select(i => (i, (key(i) ?? "").ToLowerInvariant())).ToList();
            List<T> tier = all.Where(x => LastSegment(x.k) == q || x.k == q).Select(x => x.item).ToList();
            if (tier.Count > 0) return tier;
            tier = all.Where(x => x.k.EndsWith("/" + q)).Select(x => x.item).ToList();
            if (tier.Count > 0) return tier;
            return all.Where(x => x.k.Contains(q)).Select(x => x.item).ToList();
        }

        private static void PrintList(IEnumerable<string> names, string filter, int max = 80)
        {
            List<string> list = names.Where(n => filter == null || n.ToLowerInvariant().Contains(filter.ToLowerInvariant())).OrderBy(n => n).ToList();
            foreach (string n in list.Take(max)) DevConsole.Print("  " + n);
            Out(list.Count + " match(es)" + (list.Count > max ? " (first " + max + " shown, add a filter)" : ""));
        }

        // Several matches → list them and refuse, unless one is exact.
        private static bool Single<T>(List<T> found, Func<T, string> key, string what, string q, out T result)
        {
            result = default;
            if (found.Count == 0) { Out("no " + what + " matches '" + q + "' (try '" + what + " list')"); return false; }
            // The same template can be listed more than once (e.g. the item requisition list holds duplicate
            // entries for one path). Matches that resolve to the same path are the same thing — take the first.
            found = found.GroupBy(f => (key(f) ?? "").ToLowerInvariant()).Select(g => g.First()).ToList();
            if (found.Count > 1)
            {
                Out(found.Count + " " + what + "s match '" + q + "', be more specific:");
                foreach (T f in found.Take(30)) DevConsole.Print("  " + key(f));
                return false;
            }
            result = found[0];
            return true;
        }

        // ---------------------------------------------------------------- general

        private static void Vanilla(string[] a)
        {
            bool on = a.Length == 0 ? !XenonautsConstants.CheatMode : a[0].ToLowerInvariant() == "on";
            XenonautsConstants.CheatMode = on;
            XenonautsConstants.ShowDebugUI = on;
            Out("vanilla cheat mode " + (on ? "ON: in ground combat press H for the cheat panel; letter keys (M,N,U,K,T,...) now act as cheats over the cursor"
                                            : "OFF"));
        }

        // ---------------------------------------------------------------- strategy helpers

        private static Entity Player(World w) => w.GetPlayer(XenonautsConstants.Players.XENONAUT);

        private static Entity Base(World w)
        {
            GeoBaseSystem gbs = w.GetSystem<GeoBaseSystem>();
            Entity sel = null;
            try { sel = gbs.GetSelectedGeoBase(); } catch { }
            return sel ?? gbs.GetAliveGeoBases().FirstOrDefault();
        }

        private static List<Entity> Soldiers(World w)
        {
            return w.EntityManager.FindAliveEntities()
                .Where(e => StrategyArchetypes.StrategyActor.Accepts(e)
                            && e.IsLinkedToBigCheese(XenonautsConstants.Players.XENONAUT)
                            && ActorAssignmentSystem.IsActorActive(e)
                            && e.IsSoldier())
                .ToList();
        }

        private static List<Entity> PickSoldiers(World w, string[] a, int from)
        {
            List<Entity> all = Soldiers(w);
            if (a.Length <= from || a[from].ToLowerInvariant() == "all") return all;
            string q = string.Join(" ", a.Skip(from)).ToLowerInvariant();
            return all.Where(s => SoldierName(s).ToLowerInvariant().Contains(q)).ToList();
        }

        private static string SoldierName(Entity s)
        {
            try { return s.Name().value; } catch { return s.ToString(); }
        }

        private static string RankOf(Entity s)
        {
            try { return s.Get<CombatRank>().value; } catch { return "?"; }
        }

        // ---------------------------------------------------------------- strategy commands

        private static void Cash(World w, string[] a)
        {
            float amount = ArgF(a, 0, 100000f);
            Entity p = Player(w);
            p.DeltaCash(amount);
            Out("cash " + (amount >= 0 ? "+" : "") + amount.ToString("N0", CultureInfo.InvariantCulture) + " -> " + p.Cash().Value.ToString("N0", CultureInfo.InvariantCulture));
        }

        private static bool IsResearch(Entity p) => p.HasProjectType() && p.ProjectType().value == "Research";
        private static bool IsFinished(Entity p) => p.HasProjectTasks() && p.ProjectTasks().Any(t => t.IsInProjectStateMachine(ProjectStateMachineComponent.States.Finished));
        private static bool IsUnlocked(Entity p) => p.HasUnlockedStateMachine() && p.UnlockedStateMachine().IsInState(UnlockedStateMachineComponent.States.Unlocked);
        private static string ProjectPath(Entity p) => TemplatePath(p.TemplateReference().value);

        private static readonly FieldInfo GEO_BASE_CONTEXT = AccessTools.Field(typeof(ProjectSystem), "_geoBaseContext");
        private static readonly MethodInfo COMPLETE_PROJECT = AccessTools.Method(typeof(ProjectSystem), "CompleteProject", new[] { typeof(IReference<Template>) });
        private static readonly MethodInfo COMPLETE_CURRENT = AccessTools.Method(typeof(ProjectSystem), "CompleteCurrentProjects");

        // Vanilla editor helper ProjectSystem.CompleteProject: creates a finished task for the project
        // (all completion effects, unlocks and notifications run as normal).
        private static string CompleteOne(World w, Entity project)
        {
            if (project.HasProjectTasks())
            {
                Entity running = project.ProjectTasks().FirstOrDefault(t => t.IsInProjectStateMachine(ProjectStateMachineComponent.States.InProgress));
                if (running != null) { running.ProgressPointsToMaximum(); return "finished running task"; }
            }
            if (GEO_BASE_CONTEXT == null || COMPLETE_PROJECT == null) throw new Exception("ProjectSystem.CompleteProject not found (game update?)");
            ProjectSystem ps = w.GetSystem<ProjectSystem>();
            EntitySelector sel = (EntitySelector)GEO_BASE_CONTEXT.GetValue(ps);
            Optional<Entity> prev = sel.target;
            sel.target = Base(w);
            try { COMPLETE_PROJECT.Invoke(ps, new object[] { project.TemplateReference().value }); }
            finally { sel.target = prev; }
            return "completed";
        }

        private static List<Entity> AllProjects(World w) => w.GetSystem<ProjectSystem>().Projects.ToList();

        private static void Research(World w, string[] a)
        {
            if (a.Length == 0) { Out("usage: research <name> | avail | all | list [filter]"); return; }
            string sub = a[0].ToLowerInvariant();
            List<Entity> research = AllProjects(w).Where(IsResearch).ToList();

            if (sub == "list")
            {
                PrintList(research.Select(p => LastSegment(ProjectPath(p)) + (IsFinished(p) ? "  [done]" : IsUnlocked(p) ? "  [available]" : "  [locked]")),
                          a.Length > 1 ? a[1] : null, 120);
                return;
            }
            if (sub == "avail")
            {
                int n = 0;
                foreach (Entity p in research.Where(p => IsUnlocked(p) && !IsFinished(p)).ToList()) { CompleteOne(w, p); n++; Out("research " + LastSegment(ProjectPath(p)) + " completed"); }
                Out(n + " available research project(s) completed; newly unlocked ones appear next tick");
                return;
            }
            if (sub == "all")
            {
                ResearchAllJob(w);
                return;
            }

            string q = string.Join(" ", a);
            List<Entity> found = Match(research, ProjectPath, q);
            if (found.Count == 0) found = Match(AllProjects(w), ProjectPath, q); // engineering etc.
            if (!Single(found, ProjectPath, "research", q, out Entity proj)) return;
            if (IsFinished(proj)) Out("note: " + ProjectPath(proj) + " was already completed once");
            string how = CompleteOne(w, proj);
            Out("research " + ProjectPath(proj) + ": " + how + (IsUnlocked(proj) ? "" : " (it was still locked - prerequisites skipped)"));
        }

        private static void ResearchAllJob(World w)
        {
            HashSet<Entity> done = new HashSet<Entity>();
            int frame = 0, idle = 0, passes = 0;
            Out("research all: completing every available research, repeating while new ones unlock (watch the log)...");
            DevConsole.Instance.AddJob(() =>
            {
                World cur = CurrentWorld();
                if (cur != w) { Out("research all: world changed, stopped after " + done.Count); return false; }
                if (++frame % 6 != 0) return true;
                passes++;
                List<Entity> todo = AllProjects(w).Where(p => IsResearch(p) && IsUnlocked(p) && !IsFinished(p) && !done.Contains(p)).ToList();
                foreach (Entity p in todo)
                {
                    done.Add(p);
                    try { CompleteOne(w, p); DevToolsLifecycle.Log.Warn("[xo_devtools] research all: " + ProjectPath(p)); }
                    catch (Exception e) { Out("research " + ProjectPath(p) + " failed: " + e.Message); }
                }
                idle = todo.Count == 0 ? idle + 1 : 0;
                if (idle >= 8 || passes > 600)
                {
                    int left = AllProjects(w).Count(p => IsResearch(p) && !IsFinished(p));
                    Out("research all: done, " + done.Count + " completed, " + left + " research project(s) still locked/unfinished");
                    return false;
                }
                return true;
            });
        }

        private static void Finish(World w)
        {
            if (COMPLETE_CURRENT == null) throw new Exception("ProjectSystem.CompleteCurrentProjects not found (game update?)");
            ProjectSystem ps = w.GetSystem<ProjectSystem>();
            int running = ps.Projects.SelectMany(p => p.HasProjectTasks() ? p.ProjectTasks() : Enumerable.Empty<Entity>())
                                     .Count(t => t.IsInProjectStateMachine(ProjectStateMachineComponent.States.InProgress));
            COMPLETE_CURRENT.Invoke(ps, null);
            int buildings = 0;
            foreach (Entity b in w.EntityManager.FindAliveEntities()
                                  .Where(e => e.HasBuildingStateMachine() && e.IsInBuildingStateMachine(BuildingStateMachineComponent.States.Constructing)).ToList())
            {
                b.ProgressPointsToMaximum();
                buildings++;
            }
            Out("finish: " + running + " running project task(s) and " + buildings + " building(s) set to complete (multi-unit manufacturing finishes one unit per call - repeat)");
        }

        private static List<IReference<Template>> ItemRefs(World w)
        {
            Entity campaign = w.FindTagged<CampaignTag>();
            return campaign.ItemRequisition().Select(r => r.Get().Get<TemplateReferenceComponent>().value).ToList();
        }

        private static void Item(World w, string[] a)
        {
            if (a.Length == 0) { Out("usage: item <name> [qty] | item list [filter]"); return; }
            List<IReference<Template>> refs = ItemRefs(w);
            if (a[0].ToLowerInvariant() == "list") { PrintList(refs.Select(TemplatePath), a.Length > 1 ? a[1] : null, 150); return; }

            int qty = 1;
            string[] nameParts = a;
            if (a.Length > 1 && int.TryParse(a[a.Length - 1], out int q)) { qty = q; nameParts = a.Take(a.Length - 1).ToArray(); }
            string name = string.Join(" ", nameParts);
            if (!Single(Match(refs, TemplatePath, name), TemplatePath, "item", name, out IReference<Template> item)) return;
            Entity geoBase = Base(w);
            Entity campaign = w.FindTagged<CampaignTag>();
            geoBase.DeltaItem(campaign, Xenonauts.Common.Components.Item.MainBaseSlots.Stores(), item, qty);
            Out("item " + TemplatePath(item) + " x" + qty + " added to the stores of " + SoldierName(geoBase));
        }

        private static string AircraftKey(Reference<Template> r)
        {
            Template t = r.Get();
            try { return TemplatePath(t.Get<TemplateReferenceComponent>().value); } catch { }
            try { AssetDescriptor d = t.GetAssetDescriptor(); if (d != null) return d.GetRelativePathWithoutExtension(); } catch { }
            try { return t.Get<NameComponent>().value; } catch { }
            return r.ToString();
        }

        private static void Aircraft(World w, string[] a)
        {
            CampaignLogicSystem cls = w.GetSystem<CampaignLogicSystem>();
            List<Reference<Template>> list = cls.Campaign.AircraftRequisition().ToList();
            if (a.Length == 0 || a[0].ToLowerInvariant() == "list") { PrintList(list.Select(AircraftKey), a.Length > 1 ? a[1] : null); return; }
            string q = string.Join(" ", a);
            if (!Single(Match(list, AircraftKey, q), AircraftKey, "aircraft", q, out Reference<Template> pick)) return;

            XenonautAircraftSystem acs = w.GetSystem<XenonautAircraftSystem>();
            Entity geoBase = Base(w);
            Entity hangar;
            try { hangar = acs.GetEmptyHangarInGeoBase(geoBase); }
            catch (InvalidOperationException)
            {
                Out("no empty, enabled hangar at " + SoldierName(geoBase) + ": build a hangar, then 'finish' to complete it, then retry");
                return;
            }
            List<Entity> built = acs.BuildAircraft(hangar, pick.Get()).ToList();
            foreach (Entity ac in built) ac.TriggerAircraftStateMachine(AircraftStateMachineComponent.Triggers.Done);
            Out("aircraft " + AircraftKey(pick) + ": " + built.Count + " built and ready at " + SoldierName(geoBase));
        }

        private static void Recruit(World w, string[] a)
        {
            int n = Mathf.Clamp((int)ArgF(a, 0, 8f), 1, 100);
            Entity player = Player(w);
            Entity geoBase = Base(w);
            Entity pool = w.GetSystem<HiringPoolSystem>().GetHiringPool(player, DivisionTypeComponent.Type.Soldier);
            int before = Soldiers(w).Count;
            for (int i = 0; i < n; i++)
            {
                w.HandleEvent(HirePersonnelCommand.FromPoolGeneric(geoBase, pool, 1, replace: true, ignoreCost: true, delayed: false));
            }
            int after = Soldiers(w).Count;
            Out("recruit: " + (after - before) + " soldier(s) hired free at " + SoldierName(geoBase) + " (now " + after + ")");
        }

        private static readonly Type[] STAT_TYPES =
            { typeof(Accuracy), typeof(TimeUnits), typeof(Reflexes), typeof(Bravery), typeof(HitPoints), typeof(Strength), typeof(PsionicStrength) };

        private static string StatLine(Entity s)
        {
            string r = SoldierName(s) + "  [" + RankOf(s) + "]";
            foreach (Type t in STAT_TYPES)
            {
                if (s.Has(t)) r += "  " + t.Name.Substring(0, Math.Min(3, t.Name.Length)) + " " + ((RangeComponent)s.Get(t)).Value.ToString("0");
            }
            return r;
        }

        private static void ListSoldiers(World w)
        {
            List<Entity> all = Soldiers(w);
            foreach (Entity s in all) DevConsole.Print("  " + StatLine(s));
            Out(all.Count + " soldier(s)");
        }

        private static void Stats(World w, string[] a)
        {
            float v = ArgF(a, 0, 90f);
            List<Entity> who = PickSoldiers(w, a, 1);
            foreach (Entity s in who)
            {
                foreach (Type t in STAT_TYPES)
                {
                    if (!s.Has(t)) continue;
                    RangeComponent rc = (RangeComponent)((ICloneable)s.Get(t)).Clone();
                    rc.Initialise(rc.Minimum, v, Math.Max(v, rc.Maximum));
                    s.Add(rc);
                }
            }
            Out("stats: " + who.Count + " soldier(s) set to " + v);
        }

        private static void Promote(World w, string[] a)
        {
            List<Entity> who = PickSoldiers(w, a, 0);
            int n = 0;
            foreach (Entity s in who)
            {
                ProgressComponent progress = s.Get<ProgressComponent>();
                CombatRank rank = s.Get<CombatRank>();
                if (progress == null || rank == null) continue;
                int cur = XenonautsConstants.GetRatingForRank(rank);
                int next = RANK_RATINGS.FirstOrDefault(r => r > cur);
                if (next == 0) { DevConsole.Print("  " + SoldierName(s) + " is already max rank"); continue; }
                float have = progress.GetValue(ExperienceComponent.Attribute.Rank);
                if (have < next) progress.DeltaProgressPoints(ExperienceComponent.Attribute.Rank, next - have);
                string old = RankOf(s);
                StrategyExperienceSystem.TryUpdateRankBasedOnProgress(s);
                DevConsole.Print("  " + SoldierName(s) + ": " + old + " -> " + RankOf(s));
                n++;
            }
            Out("promote: " + n + " soldier(s) promoted (XenonautPromotedReport fires for active soldiers)");
        }

        private static void Day(World w, string[] a)
        {
            if (a.Length > 0 && a[0].ToLowerInvariant() == "stop") { DevConsole.Instance.CancelJobs(); Out("day: background jobs cancelled"); return; }
            float days = Mathf.Clamp(ArgF(a, 0, 1f), 0.01f, 60f);
            TimeTransitionSystem tts = w.GetSystem<TimeTransitionSystem>();
            Entity clock = w.FindTagged<GeoscapeClockTag>();
            DateTime start = clock.GeoscapeDateTime().value;
            DateTime target = start + TimeSpan.FromDays(days);
            TimeSpan prev = tts.GameTimeAdvancePerUpdate;
            int prevIndex = StrategyConstants.ADVANCE_TIME_RATE_PER_TICK_SPEEDS.FindIndex(t => t.X == prev);
            if (prevIndex < 0 || prevIndex == 3) prevIndex = 1;
            int top = StrategyConstants.ADVANCE_TIME_RATE_PER_TICK_SPEEDS.Count - 1;
            w.HandleEvent(TimeControlCommand.SetSpeedTo(top));
            Out("day: fast-forwarding " + days + " day(s) to " + target.ToString("yyyy-MM-dd HH:mm") + (tts.IsPaused() ? " - time is PAUSED: close dialogs / press play" : "") + " ('day stop' cancels)");
            DevConsole.Instance.AddJob(() =>
            {
                if (CurrentWorld() != w) return false;
                if (clock.GeoscapeDateTime().value < target) return true;
                w.HandleEvent(TimeControlCommand.SetSpeedTo(prevIndex));
                Out("day: reached " + clock.GeoscapeDateTime().value.ToString("yyyy-MM-dd HH:mm") + ", speed restored");
                return false;
            });
        }

        private static List<AssetReference<T>> Directory<T>(Enum screen)
        {
            return AssetReference.Directory<T>("", default(Optional<IEnumerable<string>>), SearchOption.AllDirectories, screen).ToList();
        }

        private static void Mission(World w, string[] a)
        {
            List<AssetReference<MissionDefinition>> defs = Directory<MissionDefinition>(GameScreens.Strategy);
            if (a.Length == 0 || a[0].ToLowerInvariant() == "list") { PrintList(defs.Select(d => RefPath(d)), a.Length > 1 ? a[1] : null, 160); return; }
            bool force = a.Length > 1 && a[a.Length - 1].ToLowerInvariant() == "force";
            string q = string.Join(" ", force ? a.Take(a.Length - 1) : a);
            if (!Single(Match(defs, d => RefPath(d), q), d => RefPath(d), "mission", q, out AssetReference<MissionDefinition> pick)) return;

            MissionDefinition def = (MissionDefinition)pick.Get().Clone();
            bool ok;
            try { ok = def.CanCreateInstance(w, Player(w)); } catch (Exception e) { ok = false; DevToolsLifecycle.Log.Warn("[xo_devtools] CanCreateInstance threw: " + e.Message); }
            if (!ok && !force) { Out("mission " + RefPath(pick) + ": its create prerequisite is not met now; add 'force' to start it anyway"); return; }
            def.Initialize(w);
            Entity m = def.CreateInstance(w, Reference.Live(def), Optional<Entity>.None);
            m.Mission().Start();
            Out("mission " + RefPath(pick) + " started (" + def.MissionType + ") - let time run to see it on the geoscape");
        }

        // ---------------------------------------------------------------- ground combat

        private static Entity GcPlayer(World w) => w.GetPlayer(XenonautsConstants.Players.XENONAUT);

        private static List<Entity> XenoUnits(World w)
        {
            IEnumerable<Entity> c = GcPlayer(w).Controlling();
            return (c ?? Enumerable.Empty<Entity>()).ToList();
        }

        private static List<Entity> Aliens(World w)
        {
            Entity team = w.FindGroup<TeamsGroup>().FirstOrDefault(t => (string)t.Name() == (string)XenonautsConstants.Teams.ALIEN);
            List<Entity> result = new List<Entity>();
            if (team == null || !team.HasMembers()) return result;
            foreach (Entity player in team.Members())
            {
                IEnumerable<Entity> c = player.Controlling();
                foreach (Entity e in c ?? Enumerable.Empty<Entity>()) result.Add(e);
            }
            return result;
        }

        private static void Reveal(World w)
        {
            GCVisualizationSightSystem.RevealAll(GcPlayer(w));
            Out("reveal: whole map revealed for the Xenonauts (same as the vanilla cheat panel)");
        }

        private static void Tu(World w)
        {
            int n = 0;
            foreach (Entity e in XenoUnits(w)) if (e.HasTimeUnits()) { e.TimeUnitsToMaximum(); n++; }
            Out("tu: " + n + " Xenonaut(s) refilled");
        }

        private static void Heal(World w)
        {
            int n = 0;
            foreach (Entity e in XenoUnits(w))
            {
                if (e.HasHitPoints()) { e.HitPointsToMaximum(); n++; }
                if (e.HasStun()) e.StunToMinimum();
                if (e.HasBleedWounds() && e.BleedWounds().Value > 0f) e.DeltaBleedWounds(-e.BleedWounds().Value);
            }
            Out("heal: " + n + " Xenonaut(s) at full HP, stun and bleeding cleared");
        }

        private static void God(World w, string[] a)
        {
            bool on = a.Length == 0 ? !DevState.God : a[0].ToLowerInvariant() == "on";
            DevState.Protected.Clear();
            if (on) foreach (Entity e in XenoUnits(w)) DevState.Protected.Add(e);
            DevState.God = on;
            Out("god mode " + (on ? "ON for " + DevState.Protected.Count + " Xenonaut(s) (HP cannot drop, stun cannot rise; resets each mission)" : "OFF"));
        }

        private static void Kill(World w, string[] a)
        {
            bool all = a.Length > 0 && a[0].ToLowerInvariant() == "all";
            List<Entity> aliens = Aliens(w);
            HashSet<Entity> visible = new HashSet<Entity>();
            Entity xeno = GcPlayer(w);
            if (!all && xeno.HasVisibleCombatants()) foreach (Entity v in xeno.VisibleCombatants()) visible.Add(v);
            int n = 0;
            foreach (Entity e in aliens)
            {
                if (!e.HasLifeStatus() || !e.LifeStatus().IsConscious() || !e.HasHitPoints()) continue;
                if (!all && !visible.Contains(e)) continue;
                e.HitPointsToMinimum();
                n++;
            }
            Out("kill " + (all ? "all" : "visible") + ": " + n + " alien(s) killed" + (all ? "" : " (" + visible.Count + " combatants visible)"));
        }

        private static void Win(World w)
        {
            Entity player = GcPlayer(w);
            CampaignLogicSystem cls = w.GetSystem<CampaignLogicSystem>();
            Entity local = w.FindTagged<LastLocalPlayerTag>();
            Entity actor = local != null && local.HasControlling() ? ((IEnumerable<Entity>)local.Controlling()).FirstOrDefault() : null;
            int targets = 0;
            if (actor != null)
            {
                foreach (Entity t in w.FindGroup<MissionTargetGroup>().ToList())
                {
                    if (!t.HasInteractiveState()) continue;
                    InteractiveItemsSystem.Interact(actor, t, cls.Campaign);
                    targets++;
                }
            }
            int objectives = 0;
            foreach (ICheatWin o in player.Objectives().ToList().OfType<ICheatWin>()) { o.CheatWin(); objectives++; }
            w.GetSystem<GroundCombatUIStateSystem>()?.TryEndTurn(w, player);
            Out("win: " + targets + " mission target(s) interacted, " + objectives + " objective(s) cheat-won, turn ended (= vanilla Ctrl+F)");
        }

        private static void Spawn(World w, string[] a)
        {
            List<AssetReference<ITemplateProducer>> producers = Directory<ITemplateProducer>(null);
            if (a.Length == 0 || a[0].ToLowerInvariant() == "list") { PrintList(producers.Select(p => RefPath(p)), a.Length > 1 ? a[1] : null, 160); return; }
            string q = string.Join(" ", a);
            if (!Single(Match(producers, p => RefPath(p), q), p => RefPath(p), "producer", q, out AssetReference<ITemplateProducer> pick)) return;

            Entity anchor = null;
            Entity active = w.FindTagged<ActivePlayerTag>();
            if (active != null && active.HasSelectedCombatant()) anchor = active.SelectedCombatant();
            if (anchor == null || !anchor.HasAddress()) anchor = XenoUnits(w).FirstOrDefault(e => e.HasAddress());
            Vector3 at = anchor != null ? anchor.Address().value.position : Vector3.zero;

            List<Entity> regions = w.FindGroup<SpawnPointsGroup>().Where(r => r.HasFootprint() && r.HasSpawnPoint()).ToList();
            List<Entity> alienRegions = regions.Where(r => Equals(r.SpawnPoint().Player, XenonautsConstants.Players.ALIEN)).ToList();
            List<Entity> pool = alienRegions.Count > 0 ? alienRegions : regions;
            if (pool.Count == 0) { Out("spawn: this map has no spawn regions"); return; }
            Entity region = pool.OrderBy(r => r.Footprint().value.Where(ad => ad.addressType == AddressType.Centre)
                                                 .Select(ad => (ad.position - at).sqrMagnitude).DefaultIfEmpty(float.MaxValue).Min()).First();

            SpawnCombatantCommand cmd = new SpawnCombatantCommand { Producer = pick, Player = XenonautsConstants.Players.ALIEN, Spawner = region };
            w.HandleEvent(cmd);
            int n = cmd.Spawned != null ? cmd.Spawned.Count : 0;
            Out("spawn " + RefPath(pick) + ": " + n + " alien(s) spawned in the alien spawn zone nearest " + (anchor != null ? anchor.ToString() : "map origin"));
        }
    }
}
