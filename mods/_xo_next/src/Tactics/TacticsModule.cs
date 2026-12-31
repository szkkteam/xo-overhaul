using System;
using System.IO;
using System.Linq;
using Artitas;
using Assets.Common.Util.Datastructures;
using Common.AI.General;
using Common.Boards.System;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using HarmonyLib;
using Newtonsoft.Json.Linq;
using Xenonauts.Combat.Data.AI.Behaviors;
using Xenonauts.GroundCombat.AI.Layers;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Systems.AI;
using XoOverhaul.Tactics.Plan;

namespace XoOverhaul.Tactics
{
    // Slice 10. Every alien turn it forms the groups and draws a plan for each (TacticsSystem, Plan/), adds points to the tiles that suit the
    // plan (Steer), and can write down what the game decides and how long that takes (Watch). Nothing is stored on a unit, so nothing is saved.
    // Off unless modules.json says true.
    internal sealed class TacticsModule : IModule
    {
        internal static Settings Settings { get; private set; }

        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            _file = Path.Combine(modPath, "assembly", "common", "tactics.json");
            _written = File.GetLastWriteTimeUtc(_file);
            _root = JObject.Parse(File.ReadAllText(_file));
            var settings = Read(_root);
            Watch.Trace = (bool?)_root["trace"] ?? false;
            int hooks = 0;
            void Time(Type type, string name, string note)
            {
                harmony.Patch(AccessTools.DeclaredMethod(type, name) ?? throw new MissingMethodException(type.Name, name),
                    prefix: new HarmonyMethod(typeof(Watch), nameof(Watch.Begin)), postfix: new HarmonyMethod(typeof(Watch), note));
                hooks++;
            }
            var behaviour = typeof(CombatantAttackAIBehavior);
            Time(typeof(DecisionLayer), nameof(DecisionLayer.CalculateValues), nameof(Watch.Decided));
            Time(behaviour, "ExecuteAttack", nameof(Watch.Attacked));
            Time(behaviour, "IsGoodTimeToInterruptMove", nameof(Watch.Stepped));
            Time(typeof(GCAISystem), "SetupCharacterAndMarkAsActive", nameof(Watch.Started));
            // Every layer has its own UpdateValues or inherits one.
            foreach (var update in GCAISystem.LAYER_TYPES.Where(t => t != typeof(DecisionLayer)).Select(t => AccessTools.Method(t, nameof(KnowledgeLayer.UpdateValues), Type.EmptyTypes)).Where(m => m != null && !m.IsAbstract)
                .Select(m => AccessTools.DeclaredMethod(m.DeclaringType, m.Name, Type.EmptyTypes)).Distinct())
            {
                harmony.Patch(update, prefix: new HarmonyMethod(typeof(Watch), nameof(Watch.Begin)), postfix: new HarmonyMethod(typeof(Watch), nameof(Watch.Layer)));
                hooks++;
            }
            harmony.Patch(AccessTools.DeclaredMethod(behaviour, "PerformMoveToBestTile") ?? throw new MissingMethodException(behaviour.Name, "PerformMoveToBestTile"),
                prefix: new HarmonyMethod(typeof(Watch), nameof(Watch.PickBegins)), postfix: new HarmonyMethod(typeof(Watch), nameof(Watch.Picked)));
            harmony.Patch(AccessTools.DeclaredMethod(typeof(PathingSystem), nameof(PathingSystem.Reachable)) ?? throw new MissingMethodException(nameof(PathingSystem), nameof(PathingSystem.Reachable)),
                postfix: new HarmonyMethod(typeof(Watch), nameof(Watch.Reached)));
            harmony.Patch(AccessTools.DeclaredMethod(typeof(MovementAct), nameof(MovementAct.ConstructPath)) ?? throw new MissingMethodException(nameof(MovementAct), nameof(MovementAct.ConstructPath)),
                prefix: new HarmonyMethod(typeof(Watch), nameof(Watch.Going)));
            harmony.Patch(AccessTools.DeclaredMethod(typeof(DecisionLayer), nameof(DecisionLayer.CalculateValues)), postfix: new HarmonyMethod(typeof(Steer), nameof(Steer.Bias)));
            harmony.Patch(AccessTools.DeclaredMethod(typeof(StandardCombatantAIBehaviour), "IsGoodTimeToPatrol") ?? throw new MissingMethodException(nameof(StandardCombatantAIBehaviour), "IsGoodTimeToPatrol"),
                postfix: new HarmonyMethod(typeof(Steer), nameof(Steer.Patrol)));
            void Hook(Type type, string name, string before, string after, int priority = Priority.Normal)
            {
                HarmonyMethod Own(string own) => own == null ? null : new HarmonyMethod(typeof(Steer), own) { priority = priority };
                harmony.Patch(AccessTools.DeclaredMethod(type, name) ?? throw new MissingMethodException(type.Name, name), Own(before), Own(after));
                hooks++;
            }
            Hook(typeof(GCAISystem), nameof(GCAISystem.GetUnits), null, nameof(Steer.Sequence));
            Hook(typeof(GCAISystem), nameof(GCAISystem.GetTargetBonusForDamage), null, nameof(Steer.Value));
            Hook(typeof(GCAISystem), nameof(GCAISystem.FindAllAttacks), null, nameof(Steer.Shots));
            Hook(typeof(DecisionLayer), nameof(DecisionLayer.CalculateValues), nameof(Steer.Aim), null);
            Hook(typeof(DecisionLayer), nameof(DecisionLayer.DetermineMood), null, nameof(Steer.Mood));
            Hook(behaviour, "PerformMoveToBestTile", nameof(Steer.PickBegins), nameof(Steer.Picked), Priority.First); // its postfix before Watch.Picked
            Hook(behaviour, "PerformMoveToBestTile", nameof(Steer.Hold), null, Priority.Last); // it may leave the pick out, so after all who have to know of it
            Hook(behaviour, "PerformDecisionLayer", nameof(Steer.Needed), null);
            Hook(typeof(Xenonauts.GroundCombat.Abilities.ThrowingConflict), "ComputeBaseWorth", null, nameof(Steer.Throw));
            Hook(typeof(GCMetricsSystem), nameof(GCMetricsSystem.RecordAIAttack), nameof(Steer.Strikes), null);
            Hook(behaviour, "ExecuteAttack", nameof(Steer.AttackComes), nameof(Steer.AttackBegins));
            Hook(behaviour, "OnTick", nameof(Steer.Ticks), null);
            Hook(behaviour, "IsGoodTimeToInterruptMove", nameof(Steer.StepBegins), nameof(Steer.Stepped));
            Settings = settings;
            return $"plans {string.Join(", ", settings.Active.OrderBy(p => p))}, {hooks + 5} hooks, trace {(Watch.Trace ? "on" : "off")}";
        }

        // tactics.json as it was read last, and when it was written.
        private static string _file;
        private static DateTime _written;
        private static JObject _root;

        // The file with the player's choices from the settings screen on top.
        private static (bool Light, bool Ambush, bool Rear, bool Help) _wishes;
        private static (bool Light, bool Ambush, bool Rear, bool Help) Wanted() =>
            (Options.Choices.Value(Options.Option.TACTICS) == 1, Options.Choices.On(Options.Option.AMBUSH), Options.Choices.On(Options.Option.REAR), Options.Choices.On(Options.Option.HELP));

        private static Settings Read(JObject root)
        {
            var w = Wanted();
            var settings = Wishes.Apply(Reader.Read(root), w.Light, w.Ambush, w.Rear, w.Help);
            _wishes = w;
            return settings;
        }

        // Nothing of it is in a save, so a value may change in a running campaign: whoever edits the file has it from the next mission on.
        private static void ReadAgain()
        {
            try
            {
                DateTime written = File.GetLastWriteTimeUtc(_file);
                if (written == _written && _wishes.Equals(Wanted())) return;
                _written = written; // a mistake is said once, and the old values stay
                var root = JObject.Parse(File.ReadAllText(_file));
                Settings = Read(root);
                _root = root;
                Watch.Trace = (bool?)root["trace"] ?? false;
                Overhaul.Log.Error($"[xo] tactics: tactics.json or the options have changed, {_wishes}, plans {string.Join(", ", Settings.Active.OrderBy(p => p))}, intensity {Watch.S(Settings.Intensity)}, sharedTarget {Settings.SharedTarget}");
            }
            catch (Exception e) { Overhaul.Log.Error($"[xo] tactics: tactics.json has changed but cannot be read, the old values stay: {e.Message}"); }
        }

        // For the tests: one number of tactics.json by its path, at once, until the file changes or the game ends.
        internal static void Set(string path, float value)
        {
            var root = (JObject)_root.DeepClone();
            (root.SelectToken(path) as JValue ?? throw new ArgumentException($"tactics.json has no value {path}")).Value = value;
            var settings = Read(root);
            settings.Active = Settings.Active; // xo_tac_plans stays
            Settings = settings;
            _root = root;
        }

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world)
        {
            Watch.Forget();
            Steer.Forget();
            Terrain.Forget();
            if (section != IContentPackLifecycle.Section.GroundCombat || Settings == null) return;
            ReadAgain();
            WarmUp();
            world.RegisterSystem<TacticsSystem>();
        }

        // The planning is compiled when it runs for the first time. Better here, while the mission loads, than in the first alien turn.
        private static bool _warm;
        private static void WarmUp()
        {
            if (_warm) return;
            _warm = true;
            try
            {
                var clock = System.Diagnostics.Stopwatch.StartNew();
                Rehearsal.Run(Settings);
                Overhaul.Log.Error($"[xo] tactics: planning rehearsed in {Watch.S(clock.Elapsed.TotalMilliseconds)} ms");
            }
            catch (Exception e) { Overhaul.ErrorOnce("tactics.WarmUp", e); }
        }

        public void Stop()
        {
            Settings = null;
            Watch.Forget();
            Steer.Forget();
        }
    }
}
