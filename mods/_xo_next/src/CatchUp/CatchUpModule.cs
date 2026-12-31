using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Artitas;
using Artitas.Components;
using Artitas.Core.Utils;
using Artitas.Events;
using Artitas.Systems;
using Artitas.Utils;
using Common;
using Common.Content;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.Extensions;
using Common.Mechanics.Factions;
using Common.RPG;
using Common.Screens;
using Common.Taxonomies;
using Common.Util;
using HarmonyLib;
using Xenonauts;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.GameDifficulty;
using Xenonauts.Common.Xenopedia;
using Xenonauts.Strategy;
using Xenonauts.Strategy.Components;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Data.EntityEffects;
using Xenonauts.Strategy.Events;
using Xenonauts.Strategy.Factories;
using Xenonauts.Strategy.Systems;

namespace XoOverhaul.CatchUp
{
    // A campaign gets its projects, pages, item list and so on once, when it starts (NewGameParameters,
    // StrategyInitialization). This module gives an older save what the installed version of the mod adds. It
    // appends templates of this mod. Existing entries stay as they are, with one exception: project times.
    internal sealed class CatchUpModule : IModule
    {
        internal static string PackPath;

        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            PackPath = modPath;
            return LateGrants.Install(harmony) + ", " + SpeciesBonus.Install(harmony);
        }

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world)
        {
            if (section != IContentPackLifecycle.Section.Strategy) return;
            world.RegisterSystem<CatchUpSystem>();
            world.RegisterSystem<QuietPagesSystem>();
        }

        public void Stop() { }
    }

    public class CatchUpSystem : EventSystem
    {
        internal readonly List<Entity> NewPages = new List<Entity>(); // for QuietPagesSystem

        // Directly after the game's own save upgrade (int.MaxValue) and before every default-priority subscriber.
        // ProjectSystem, StrategyXenopediaSystem and StrategyGlobalVariableSystem fill their lookups from the same
        // event with Dictionary.Add, so they must find the new entities there: filling them twice would throw.
        // After the next save everything added here is part of the save.
        [Subscriber(Priority = int.MaxValue - 1)]
        public void OnLoaded(PostDeSerializationEvent report)
        {
            if (report.Result.Failed) return;
            try
            {
                _toRemember.Clear();
                NewPages.Clear();
                // The tutorial campaign starts without projects on purpose; it is left alone.
                if (!World.FindAllEntitiesMatching(StrategyArchetypes.Project.Matcher).Any()) return;
                var campaign = Campaign();
                var upgrades = FinishedUpgrades();
                var counts = new List<string>();
                var held = new List<string>();
                var orphans = new List<string>();

                Step("global variables", counts, () => AddEntities(null, XenonautsConstants.GlobalVariables.TEMPLATES, XenonautsArchetypes.GlobalVariable));
                Step("items", counts, () => AppendTo(campaign.ItemRequisition().value, null, Items(), upgrades, false));
                Step("aircraft", counts, () => AppendTo(campaign.AircraftRequisition().value, "aircraft", StrategyConstants.XENONAUT_AIRCRAFT, upgrades, true));
                Step("soldier profiles", counts, () => AppendTo(campaign.ActorRequisition().value, "profile", StrategyConstants.XENONAUT_PROFILE_TEMPLATES, upgrades, true));
                Step("hiring pools", counts, () => AddEntities(null, StrategyConstants.HIRING_POOLS, StrategyArchetypes.HiringPool, SetUpHiringPool));
                Step("loadout profiles", counts, () => AddEntities("loadout", StrategyConstants.LOADOUT_PROFILES, StrategyArchetypes.LoadoutProfile, (e, r) => SetUpLoadoutProfile(e, upgrades)));
                CorrectProjectTimes();
                // After the lists: a project may deliver an item that was only just added.
                Step("projects", counts, () => AddEntities(null, StrategyConstants.PROJECT_TEMPLATES, StrategyArchetypes.Project, SetUpProject, (r, _) => MayAddProject(r, campaign), held));
                Step("Xenopedia pages", counts, () => AddEntities(null, XenonautsConstants.XENOPEDIA_ENTRIES, XenonautsArchetypes.XenopediaEntry, (e, r) => NewPages.Add(e), HasParent, orphans));

                SaveMemory();
                Overhaul.Log.Error("[xo] catchup: added to this save: " + string.Join(", ", counts) +
                    (held.Count == 0 ? "" : $"; held back {held.Count} projects that deliver an item or aircraft this campaign does not know: {string.Join(", ", held)}") +
                    (orphans.Count == 0 ? "" : $"; left out {orphans.Count} Xenopedia pages without their parent page: {string.Join(", ", orphans)}"));
            }
            catch (Exception e) { Overhaul.ErrorOnce("catchup.OnLoaded", e); }
        }

        // A new campaign has everything. Remember the lists that can lose an entry (see Missing).
        [Subscriber(Priority = int.MinValue)]
        public void OnNewCampaign(GameStartReport report)
        {
            try
            {
                _toRemember.Clear();
                Remember("aircraft", StrategyConstants.XENONAUT_AIRCRAFT.Where(IsOurs));
                Remember("profile", StrategyConstants.XENONAUT_PROFILE_TEMPLATES.Where(IsOurs));
                Remember("loadout", StrategyConstants.LOADOUT_PROFILES.Where(IsOurs));
                SaveMemory();
            }
            catch (Exception e) { Overhaul.ErrorOnce("catchup.OnNewCampaign", e); }
        }

        // New game, loaded game and return from a mission: the stores can be changed safely from here on.
        [Subscriber]
        public void OnScreenRevealed(LoadScreenRevealedReport report)
        {
            try
            {
                if (!World.FindAllEntitiesMatching(StrategyArchetypes.Project.Matcher).Any()) return; // tutorial
                LateGrants.TopUp(World, Campaign(), Key);
            }
            catch (Exception e) { Overhaul.ErrorOnce("catchup.OnScreenRevealed", e); }
        }

        private static void Step(string name, List<string> counts, Func<int> add)
        {
            try { counts.Add(add() + " " + name); }
            catch (Exception e)
            {
                counts.Add(name + " FAILED");
                Overhaul.ErrorOnce("catchup." + name, e);
            }
        }

        private Entity Campaign() => World.FindAllEntitiesMatching(StrategyArchetypes.StrategyCampaign.Matcher).Single();

        // The same two folders as StrategyInitialization.CreateStartingEntities.
        private static IEnumerable<AssetReference<Template>> Items() => StrategyConstants.ITEM_TEMPLATES.Union(StrategyConstants.GC_ITEM_TEMPLATES);

        // ---- entities ----

        // `accept` sees the keys that really exist in the campaign. What it refuses is tried again after every round,
        // because another new entity may be what was missing (a page and its parent page). The rest ends up in `refused`.
        private int AddEntities(string memory, IEnumerable<AssetReference<Template>> templates, Archetype archetype,
            Action<Entity, AssetReference<Template>> setUp = null, Func<AssetReference<Template>, HashSet<string>, bool> accept = null, List<string> refused = null)
        {
            var present = Keys(World.FindAllEntitiesMatching(archetype.Matcher).Select(e => e.Get<TemplateReferenceComponent>()));
            var waiting = Missing(memory, templates, present);
            var added = new List<AssetReference<Template>>();
            bool progress = true;
            while (progress && waiting.Count > 0)
            {
                progress = false;
                foreach (var reference in waiting.ToList())
                {
                    Entity entity = null;
                    try
                    {
                        if (accept != null && !accept(reference, present)) continue;
                        waiting.Remove(reference);
                        entity = reference.Get().Create(World); // what StrategyInitialization does for a new campaign
                        setUp?.Invoke(entity, reference);
                        added.Add(reference);
                        present.Add(Key(reference));
                        progress = true;
                    }
                    catch (Exception e)
                    {
                        waiting.Remove(reference);
                        Overhaul.Log.Error($"[xo] catchup: {Key(reference)} skipped: {e}");
                        // Half-finished entities must not reach the game's lookups or the save.
                        try { entity?.Delete(); }
                        catch (Exception e2) { Overhaul.ErrorOnce("catchup.Delete", e2); }
                    }
                }
            }
            refused?.AddRange(waiting.Select(Key));
            Remember(memory, added);
            return added.Count;
        }

        // HiringPoolSystem.SetupAndRefreshHiringPools does this, but only when a campaign starts. Filling the pool
        // needs systems that are not ready during loading, hence the queued command.
        private void SetUpHiringPool(Entity pool, AssetReference<Template> reference)
        {
            pool.LinkToBigCheese(World.GetPlayer(XenonautsConstants.Players.XENONAUT));
            World.QueueEvent(new RefreshHiringPoolCommand { HiringPool = reference });
        }

        // LoadoutProfileSystem.InternalizeLoadoutProfileITCs: the campaign owns its copy of the loadout.
        private static void SetUpLoadoutProfile(Entity profile, List<UpgradeItemsEffect> upgrades)
        {
            if (!(profile.InventoryTemplate().value is AssetReference<Template> shared)) return;
            var own = shared.Get().Copy(); // never upgrade the shared one: every other user of the file would change
            Upgrade(own, upgrades, true);
            profile.AddInventoryTemplate(Reference.Live(own));
        }

        // ---- project times ----

        // The difficulty multiplies the duration of every project when a campaign starts (0.8 and 0.9 on the two easier
        // settings). From then on it differs from the file, is saved, and a new time in the file no longer arrives. A
        // running task has its own copy and keeps the old time on every setting.
        // Research is corrected only where the difficulty was never applied: projects that an earlier load added.
        private void CorrectProjectTimes()
        {
            int engineering = 0, research = 0, running = 0;
            try
            {
                var tasks = World.FindAllEntitiesMatching(StrategyArchetypes.ProjectTask.Matcher)
                    .Where(t => t.Get<ProjectLink>()?.Value != null).ToLookup(t => t.Get<ProjectLink>().Value);
                foreach (var project in World.FindAllEntitiesMatching(StrategyArchetypes.Project.Matcher).Where(p => IsEngineering(p) || IsResearch(p) && LacksDifficulty(p)).ToList())
                {
                    try
                    {
                        if (!(project.Get<TemplateReferenceComponent>()?.value is AssetReference<Template> reference) || !IsOurs(reference) && !IsPatchedByUs(reference)) continue;
                        if (!(Duration(project, reference) is (float duration, float factor))) continue;
                        // A project that can only be done once is over when its task is finished. A repeatable one is the
                        // model for the next order, so it is corrected however often it was built.
                        bool done = !project.ProjectMeta().Has(ProjectMetaComponent.Type.Repeatable) && tasks[project].Any(t => t.IsInProjectStateMachine(ProjectStateMachineComponent.States.Finished));
                        if (!done && SetDuration(project, duration)) { if (IsEngineering(project)) engineering++; else research++; }
                        foreach (var task in tasks[project].Where(t => t.IsInProjectStateMachine(ProjectStateMachineComponent.States.Setup) || t.IsInProjectStateMachine(ProjectStateMachineComponent.States.InProgress)))
                            if (SetDuration(task, duration)) running++;
                        NoteDifficulty(project, reference, factor);
                    }
                    catch (Exception e) { Overhaul.ErrorOnce("catchup.CorrectProjectTimes.project", e); }
                }
            }
            catch (Exception e) { Overhaul.ErrorOnce("catchup.CorrectProjectTimes", e); }
            Overhaul.Log.Error($"[xo] catchup: project times corrected: {engineering} engineering, {research} research, {running} in work");
        }

        // A project added to a running campaign gets the difficulty as well, which the game applies only at the start.
        private void SetUpProject(Entity project, AssetReference<Template> reference)
        {
            // Without the factor the project still works, so a failure here must not cost the project.
            try
            {
                if (!IsEngineering(project) && !IsResearch(project) || !(Duration(project, reference) is (float duration, float factor))) return;
                SetDuration(project, duration);
                NoteDifficulty(project, reference, factor);
            }
            catch (Exception e) { Overhaul.ErrorOnce("catchup.SetUpProject", e); }
        }

        private static bool LacksDifficulty(Entity project)
        {
            var setting = XenonautsConstants.DifficultySettings.PROJECT_DURATION;
            return project.Get<DifficultyModifiableComponent>()?.Has(setting) == true && project.Get<DifficultyModifiedComponent>()?.Has(setting) != true;
        }

        private static bool IsResearch(Entity project) => project.Get<ProjectType>()?.Is(ProjectType.Research()) == true;

        private static bool IsEngineering(Entity project) => project.Get<ProjectType>()?.Is(ProjectType.Engineering()) == true;

        // The time in the file, with our patch in it, times the difficulty. Null = not known, leave the project alone.
        // Only calculates.
        private (float Duration, float Factor)? Duration(Entity project, AssetReference<Template> reference)
        {
            var file = reference.Get().Get<ProgressPoints>();
            if (file == null || file.Maximum <= 0 || file.Maximum == float.MaxValue) return null;
            var setting = XenonautsConstants.DifficultySettings.PROJECT_DURATION;
            var modified = project.Get<DifficultyModifiedComponent>();
            float factor = 1f;
            if (modified != null && modified.Has(setting)) factor = modified.GetSingle(setting);
            else if (project.Get<DifficultyModifiableComponent>()?.Has(setting) == true)
            {
                var config = World.FindAllEntitiesMatching(Matcher.All<ActiveDifficultyConfigTag>()).FirstOrDefault();
                if (config == null) return null;
                factor = config.DifficultySettings().GetSingle(setting);
            }
            return (file.Maximum * factor, factor);
        }

        // Notes the applied difficulty on the project, the way DifficultyConfigSystem does. Call it last: research with
        // this record is never looked at again, so after a failure the record must still be missing.
        private static void NoteDifficulty(Entity project, AssetReference<Template> reference, float factor)
        {
            var file = reference.Get().Get<ProgressPoints>();
            // ModifierSystem calculates later changes from the value it kept here.
            var storage = project.Get<RangeModifierStorageComponent>();
            if (storage != null && storage.Storage.TryGetValue(typeof(ProgressPoints), out var kept) && kept.Original.Maximum != file.Maximum)
            {
                storage = storage.Copy();
                storage.Storage[typeof(ProgressPoints)].Original = file.Copy();
                project.Add(storage);
            }
            if (!LacksDifficulty(project)) return;
            var modified = project.Get<DifficultyModifiedComponent>();
            modified = modified == null ? new DifficultyModifiedComponent() : modified.Copy();
            modified.Add(new DifficultySettingValueRecordsComponent.Record { Key = XenonautsConstants.DifficultySettings.PROJECT_DURATION, Value = factor });
            project.Add(modified);
        }

        // Keeps the share that is done. Reaching the maximum would finish the order in the middle of loading.
        private static bool SetDuration(Entity target, float duration)
        {
            var now = target.Get<ProgressPoints>();
            if (now == null || now.AtMaximum() || Math.Abs(now.Maximum - duration) < 0.01f || now.Maximum <= now.Minimum || duration <= now.Minimum) return false;
            float share = Math.Min((now.Value - now.Minimum) / (now.Maximum - now.Minimum), 0.999f);
            target.Add(new ProgressPoints(now.Minimum, now.Minimum + share * (duration - now.Minimum), duration));
            return true;
        }

        // A patched vanilla file still counts as a file of the base game, so look for the patch itself.
        private static bool IsPatchedByUs(AssetReference<Template> reference) =>
            File.Exists(Path.Combine(CatchUpModule.PackPath, "template", "strategy", Key(reference) + ".patch"));

        // ---- the campaign's own lists of items, aircraft and soldier profiles ----

        // Only appends. The lists are what DeltaItem, StartBuildAircraftEffect and the aircraft screen look things up in.
        private int AppendTo(List<Reference<Template>> list, string memory, IEnumerable<AssetReference<Template>> templates, List<UpgradeItemsEffect> upgrades, bool upgradeParent)
        {
            var missing = Missing(memory, templates, Keys(list.Select(r => r?.Get()?.Get<TemplateReferenceComponent>())));
            var added = new List<AssetReference<Template>>();
            foreach (var reference in missing)
            {
                try
                {
                    var template = new Template(reference);
                    // StrategyRequisitionSystem.InternalizeRequisitionTemplates, for this entry only: its public
                    // request would go over the existing entries as well.
                    foreach (var component in template.Parent.Get().ToList())
                        if (!template.Has(component.GetType(), false) && StrategyArchetypes.RequisitionToInternalize.Matcher.AllTypes.Contains(component.GetType()))
                            template.Add(component.Copy());
                    Upgrade(template, upgrades, upgradeParent);
                    list.Add(Reference.Live(template));
                    added.Add(reference);
                }
                catch (Exception e) { Overhaul.Log.Error($"[xo] catchup: {Key(reference)} skipped: {e}"); }
            }
            Remember(memory, added);
            return added.Count;
        }

        // A finished upgrade project rewrote every entry that existed at that time (missile 1 -> missile 2). Entries
        // added later must catch up, or a new aircraft would be delivered with equipment the campaign has replaced.
        private List<UpgradeItemsEffect> FinishedUpgrades()
        {
            try
            {
                return World.FindAllEntitiesMatching(StrategyArchetypes.ProjectTask.Matcher)
                    .Where(t => t.IsInProjectStateMachine(ProjectStateMachineComponent.States.Finished))
                    .SelectMany(t => t.ProjectStateMachine().AllEffects().ToList().FlattenRecursively<UpgradeItemsEffect>())
                    .ToList();
            }
            catch (Exception e) { Overhaul.ErrorOnce("catchup.FinishedUpgrades", e); return new List<UpgradeItemsEffect>(); }
        }

        private static readonly System.Reflection.MethodInfo UpgradeTemplate = AccessTools.Method(typeof(UpgradeItemsEffect), "TryUpgradeTemplateRecursive",
            new[] { typeof(Template), typeof(bool), typeof(bool), typeof(bool), typeof(bool) });

        private static void Upgrade(Template template, List<UpgradeItemsEffect> upgrades, bool upgradeParent)
        {
            if (UpgradeTemplate == null) { Overhaul.ErrorOnce("catchup.Upgrade", new MissingMethodException("UpgradeItemsEffect.TryUpgradeTemplateRecursive")); return; }
            // The order in which the projects finished is not stored: repeat for the longest chain (4 tiers).
            for (int pass = 0; pass < 4; pass++)
                foreach (var upgrade in upgrades)
                    UpgradeTemplate.Invoke(upgrade, new object[] { template, true, upgradeParent, true, true });
        }

        // ---- which templates are new to this campaign ----

        private const string SEEN = "xo.seen.";
        private readonly HashSet<string> _toRemember = new HashSet<string>();

        // Missing = ours and not in the campaign. With a memory name also: never added before. That is for the three lists
        // that can lose an entry again, which would otherwise come back at every load: the player deletes loadout
        // profiles, and an upgrade project turns an aircraft or soldier profile into another one.
        private List<AssetReference<Template>> Missing(string memory, IEnumerable<AssetReference<Template>> templates, HashSet<string> present)
        {
            var history = memory == null ? null : Campaign().Get<HistoryComponent>();
            var ours = templates.Where(r => !present.Contains(Key(r)) && IsOurs(r)).ToList();
            return history == null ? ours : ours.Where(r => !history.Has(SEEN + memory + "." + Key(r))).ToList();
        }

        private void Remember(string memory, IEnumerable<AssetReference<Template>> references)
        {
            if (memory == null) return;
            foreach (var reference in references) _toRemember.Add(SEEN + memory + "." + Key(reference));
        }

        // Written once per event: the game may delay component changes, so a second write could start from old data.
        private void SaveMemory()
        {
            if (_toRemember.Count == 0) return;
            var campaign = Campaign();
            var history = campaign.Get<HistoryComponent>();
            history = history == null ? new HistoryComponent() : (HistoryComponent)((ICloneable)history).Clone();
            foreach (var key in _toRemember) history.Set(key, 1);
            campaign.Add(history);
            _toRemember.Clear();
        }

        private static HashSet<string> Keys(IEnumerable<TemplateReferenceComponent> references) =>
            new HashSet<string>(references.Where(t => t?.value != null).Select(t => Key(t.value)), StringComparer.OrdinalIgnoreCase);

        // "projects/engineering/grenade_plasma": without the pack, so an override of a file is still the same project.
        // Items get the screen in front ("Strategy:item/..."), because they have a file of the same name in both.
        private static string Key(IReference<Template> reference)
        {
            var descriptor = reference.GetAssetDescriptor();
            if (descriptor == null) return ""; // not a file but a template made by the game: matches nothing of ours
            string path = descriptor.GetRelativePathWithoutExtension().Replace('\\', '/');
            return path.StartsWith("item/", StringComparison.OrdinalIgnoreCase) ? descriptor.assetPath.screen + ":" + path : path;
        }

        private static bool IsOurs(AssetReference<Template> reference)
        {
            AssetReference.ContentManager.Resolve(reference.Descriptor);
            return string.Equals(reference.Descriptor.FileHandle?.contentPackPath, CatchUpModule.PackPath, StringComparison.OrdinalIgnoreCase);
        }

        // The Xenopedia looks parents up with Single(): a page without its parent would break loading the save.
        private static bool HasParent(AssetReference<Template> page, HashSet<string> present)
        {
            var parent = page.Get().Get<XenopediaParentComponent>()?.value;
            return parent == null || present.Contains(Key(parent));
        }

        // Safety net after the lists were extended: a project that delivers something the campaign still does not
        // know would throw in the middle of its own start or completion.
        private static bool MayAddProject(AssetReference<Template> project, Entity campaign)
        {
            var effects = project.Get().Get<ProjectStateMachineComponent>().AllEffects().ToList();
            return effects.FlattenRecursively<DeltaItemEffect>().All(e => campaign.ItemRequisition().Get(e.Item).IsSet)
                && effects.FlattenRecursively<StartBuildAircraftEffect>().All(e => campaign.AircraftRequisition().Get(e.AircraftType).IsSet);
        }
    }
}
