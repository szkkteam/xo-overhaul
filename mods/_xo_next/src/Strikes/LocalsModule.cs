using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Core.Utils;
using Artitas.Utils;
using Common;
using Common.Content;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using HarmonyLib;
using Xenonauts;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Strategy;
using Xenonauts.Strategy.Data;
using Xenonauts.Strategy.Data.Missions;
using Xenonauts.Strategy.Systems;
using Rules = Xenonauts.Strategy.Data.Prerequisites.Prerequisites;
using Gender = Xenonauts.Common.Components.Gender;

namespace XoOverhaul.Strikes
{
    // Once xo_liaison is finished, terror sites get 5-6 local soldiers instead of 3-4, one stage ahead (docs/design/slice-8-handoff/code.md).
    // One row in front of the game's own list. Before the project, or when anything here fails, it hands on to the rows behind it.
    // The mission's own biome is the land around the site and never a town: TerrorMission asks for the town only when the map is chosen. So the
    // game's rows for soldiers in towns (3-4 of them) never hold, and a site gets the 0-2 armed civilians of its landscape. We go by the
    // type of the mission, and take the kind of town from the map.
    internal sealed class LocalsModule : IModule
    {
        private const string PROJECT = "projects/research/xo_liaison";
        private TTuple<IPrerequisite, IReference<ITemplateProducer>> _row;

        public string Blocker(ContentPackState pack) => null;
        public string Start(string modPath, Harmony harmony) => "one row for terror sites, set when a campaign begins";

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world)
        {
            if (section != IContentPackLifecycle.Section.Strategy || _row != null) return;
            var list = (ConditionalTemplateProducer)TemplateProducers.LOCAL_FORCES_PRODUCER.Get();
            Optional<Type> terror = typeof(TerrorMission);
            var row = TTuples.New((IPrerequisite)Rules.Mission(missionType: terror), (IReference<ITemplateProducer>)Reference.Live((ITemplateProducer)new Producer(list)));
            list.value.Insert(0, row);
            _row = row;
        }

        public void Stop()
        {
            if (_row != null) ((ConditionalTemplateProducer)TemplateProducers.LOCAL_FORCES_PRODUCER.Get()).value.Remove(_row);
            _row = null;
        }

        private sealed class Producer : ITemplateProducer
        {
            private readonly ConditionalTemplateProducer _all;
            public Producer(ConditionalTemplateProducer all) => _all = all;
            public object Clone() => new Producer(_all);

            public IEnumerable<IReference<Template>> Produce(Entity context, Random rng)
            {
                try
                {
                    if (Tools.IsFinished(context.World, PROJECT))
                    {
                        bool soviet = IsSoviet(context);
                        int weapon = Stage(context);
                        var soldiers = Squad(weapon, soviet).Produce(context, rng).ToList();
                        Overhaul.Log.Error($"[xo] locals: {soldiers.Count} local soldiers on this terror site, {(soviet ? "soviet" : "western")}, weapons of stage {weapon}");
                        if (soldiers.Count > 0) return soldiers;
                    }
                }
                catch (Exception e) { Overhaul.ErrorOnce("locals.Produce", e); }
                return new ConditionalTemplateProducer { value = _all.value.Where(r => !(r.Y.Get() is Producer)).ToList() }.Produce(context, rng);
            }
        }

        // The map that was picked; before that, the kind of map the site asks for. A town that is neither counts as western.
        private static bool IsSoviet(Entity mission)
        {
            var config = mission.Mission().As<TerrorMission>().GetGCStateConfiguration().Item1;
            var biome = config.IsResolved && !config.IsDirty ? config.ResolvedMapMetaProperties.Get<Biome>() : config.mapRequirements.biome;
            return biome != null && biome.Overlaps(DataLoadedEnums.Biome.TownSoviet());
        }

        // One stage ahead of the game's own rows, which start with 1.
        private static int Stage(Entity mission) =>
            Rules.Targets.ProjectProliferated(StrategyConstants.PROJECT_RESEARCH_WEAPON_TIER_3).ApplyFast(mission) ? 4
            : Rules.Targets.ProjectProliferated(StrategyConstants.PROJECT_RESEARCH_WEAPON_TIER_2).ApplyFast(mission) ? 3 : 2;

        private static ListTemplateProducer Squad(int weapon, bool soviet)
        {
            string kit = $"human^local_forces^soldier^weapon{weapon}_armour1_", end = soviet ? "_soviet" : "";
            var group = soviet ? RoleGroup.Soviet() : RoleGroup.Western();
            return new ListTemplateProducer
            {
                { Species.Human(), Ethnicity.Random(), group, Rank.Soldier(), Gender.Random(), new XRange(4f, 6f), kit + "rifle" + end }, // 6 is never drawn
                { Species.Human(), Ethnicity.Random(), group, Rank.Soldier(), Gender.Random(), new XRange(1f, 2f), kit + "lmg" + end },
            };
        }
    }
}
