using System;
using System.Collections.Generic;
using System.IO;
using Artitas;
using Artitas.Utils;
using Common.Components;
using Common.Mechanics.Factions;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.RPG;
using HarmonyLib;
using Newtonsoft.Json.Linq;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Components.Item;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Systems;
using Xenonauts.GroundCombat.Utils;

namespace XoOverhaul.Facing
{
    internal sealed class FacingConfig
    {
        public float Front, RearFrom, Side, Rear;
        public bool ShowText;

        public static FacingConfig Load(string file)
        {
            var root = JObject.Parse(File.ReadAllText(file));
            if ((int?)root["schema"] != 1) throw new FormatException($"facing.json has schema {root["schema"]}, expected 1");
            var c = new FacingConfig { Front = (float)root["frontDegrees"], RearFrom = (float)root["rearDegrees"], Side = (float)root["side"], Rear = (float)root["rear"], ShowText = (bool?)root["showText"] ?? true };
            return c.Front < 0 || c.RearFrom < c.Front || c.RearFrom > 180 || c.Side < 0 || c.Side > 1 || c.Rear < 0 || c.Rear > 1
                ? throw new FormatException("facing.json: 0 <= frontDegrees <= rearDegrees <= 180, side and rear between 0 and 1") : c;
        }
    }

    // Machines have thinner armour at the side and in the rear. Nothing is written into the armour: the damage gets back
    // what the missing part of it would have stopped.
    internal sealed class FacingModule : IModule
    {
        internal static FacingConfig Config; // null = not running

        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            var config = FacingConfig.Load(Path.Combine(modPath, "assembly", "common", "facing.json"));
            var target = AccessTools.DeclaredMethod(typeof(SingleTargetDamage), "HandleInterveningArmourDamage") ?? throw new MissingMethodException("SingleTargetDamage.HandleInterveningArmourDamage");
            harmony.Patch(target, prefix: new HarmonyMethod(typeof(FacingHooks), nameof(FacingHooks.ArmourPrefix)));
            Config = config;
            return $"1/1 hook, side x{config.Side}, rear x{config.Rear}";
        }

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world) => FacingHooks.Forget();
        public void Stop() { Config = null; FacingHooks.Forget(); }
    }

    internal static class FacingHooks
    {
        // DamageEnvironmentEffect gives its conflicts this key: fire, gas, mines, the blast of a dying unit.
        private const string FROM_AN_EFFECT = "NOT SET";

        private static BaseConflict _last;                               // one text per attack and machine, not one per bullet
        private static readonly HashSet<Entity> Told = new HashSet<Entity>();

        internal static void Forget() { _last = null; Told.Clear(); }

        // Every damage to a single target ends here: bullets, melee, blasts. Vanilla then takes off `armour - penetration`.
        public static void ArmourPrefix(BaseConflict conflict, Entity armour, Entity target, ref float direct, ref float stun)
        {
            var config = FacingModule.Config;
            if (config == null) return;
            try
            {
                float part = Part(config, conflict, armour, target);
                if (part >= 1f) return;
                float value = armour.HitPoints().Value;
                float penetration = Mathf.Max(0, (conflict.AbilitySource.ArmourPenetration()?.Value ?? 0) - (armour.ArmourPenetrationReduction()?.Value ?? 0));
                float back = Mathf.Max(0, value - penetration) - Mathf.Max(0, part * value - penetration);
                if (back <= 0) return;
                bool hurts = direct > 0 || stun > 0;
                if (direct > 0) direct += back;
                if (stun > 0) stun += back;
                if (hurts && config.ShowText) Tell(conflict, target, part == config.Rear ? "REAR" : "SIDE");
            }
            catch (Exception e) { Overhaul.ErrorOnce("facing.Armour", e); }
        }

        // 1 = full armour. The hook also runs for a shield, which has its own rule for the direction.
        private static float Part(FacingConfig config, BaseConflict conflict, Entity armour, Entity target)
        {
            if (conflict == null || !target.HasGCCombatantMeta() || !target.GCCombatantMeta().IsEMPVulnerable()) return 1f;
            if (target.Wearing()?.Value != armour || conflict.AbilityKey == FROM_AN_EFFECT || !target.HasTransformation()) return 1f;
            // Not the place of the blast: a rocket that hits him goes off on his own tile.
            float angle = Angle(target, conflict.AttackerAddress.position);
            return angle <= config.Front ? 1f : angle < config.RearFrom ? config.Side : config.Rear;
        }

        // 0 = straight in front of him, also for an attacker on his own tile.
        internal static float Angle(Entity target, Vector3 attacker)
        {
            Vector3 to = attacker - target.Address().value.position, front = target.Transformation().rotation * Vector3.forward;
            to.y = front.y = 0;
            return to.sqrMagnitude < 0.01f ? 0f : Vector3.Angle(front, to);
        }

        private static void Tell(BaseConflict conflict, Entity target, string text)
        {
            if (!ReferenceEquals(conflict, _last)) { Told.Clear(); _last = conflict; }
            if (!Told.Add(target)) return;
            var world = target.World;
            var player = world.FindTagged<LastLocalPlayerTag>();
            var ticker = world.GetSystem<EntityMessageTickerSystem>();
            if (player != null && ticker != null && !ticker.ShowEnemyDamageTicker && target.IsHostileTo(player)) return; // the player's setting for damage numbers
            world.QueueEvent(new MessageTickerCommand(target, $"<color=orange>{text}</color>"));
        }
    }
}
