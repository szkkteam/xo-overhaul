using System;
using System.Linq;
using Artitas;
using Artitas.Components;
using Common.Taxonomies;
using Common;
using Common.Components;
using Common.Content;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.Extensions;
using Common.RPG;
using Common.Util;
using HarmonyLib;
using UnityEngine;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Components;
using Xenonauts;
using Xenonauts.UI;

namespace XoOverhaul.Medic
{
    // The Field Trauma Kit is a medikit that heals only a little. The game has no heal amount in its data: every medikit
    // heals up to the current maximum. So without this module the kit costs more time than any medikit (Fallback).
    internal sealed class TraumaKitModule : IModule, IFallback
    {
        internal const string ITEM = "item/weapon/xo_trauma_kit";
        internal const float MAX_HP = 6f;
        internal const int MAX_STUN = 6;
        private const int UNCAPPED_COST = 50; // vanilla medikits: 25 and 12

        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            harmony.Patch(AccessTools.Method(typeof(DamageSystem), nameof(DamageSystem.AdjustHpStunAndBleed)) ?? throw new MissingMethodException("DamageSystem.AdjustHpStunAndBleed"),
                prefix: new HarmonyMethod(typeof(TraumaKitModule), nameof(AdjustPrefix)));
            harmony.Patch(AccessTools.Method(typeof(MedikitCrosshairBehaviour), nameof(MedikitCrosshairBehaviour.Setup)) ?? throw new MissingMethodException("MedikitCrosshairBehaviour.Setup"),
                postfix: new HarmonyMethod(typeof(TraumaKitModule), nameof(CrosshairPostfix)));
            return $"the trauma kit heals at most {MAX_HP} HP and {MAX_STUN} stun";
        }

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world) { }

        // "Stop the bleeding only" would need the same patch, and an item without any ability is untested ground. So the
        // kit heals like a medikit at twice the price of the plain one. Changes the loaded template, no save.
        public void Fallback(string modPath, IContentPackLifecycle.Section section)
        {
            if (section != IContentPackLifecycle.Section.GroundCombat) return;
            var kit = Overhaul.IfLoaded(ITEM);
            if (kit == null) return; // nobody brought one
            foreach (var heal in kit.Get<GCAbilityDefinitionsComponent>().value.OfType<MedikitAbilityDefinition>()) heal.AbsoluteCostTimeUnits = UNCAPPED_COST;
        }

        public void Stop() { }

        // Falls and regeneration use the same method without a MedikitConflict. Bleeding is still stopped completely.
        public static void AdjustPrefix(ref float deltaHp, ref int deltaStun, BaseConflict conflict)
        {
            try
            {
                if (!IsTraumaKit(conflict)) return;
                deltaHp = Mathf.Min(deltaHp, MAX_HP);
                deltaStun = Mathf.Max(deltaStun, -MAX_STUN);
            }
            catch (Exception e) { Overhaul.ErrorOnce("medic.Adjust", e); }
        }

        // The crosshair promises a full heal; show what the kit really gives.
        public static void CrosshairPostfix(MedikitCrosshairBehaviour __instance, BaseConflict conflict)
        {
            try
            {
                if (!IsTraumaKit(conflict) || !(conflict.Target.GCCombatantMeta()?.CanBeHealed() ?? false)) return;
                double full = Math.Round(conflict.Target.HitPoints().DeltaToMaximum());
                if (full <= MAX_HP) return;
                string shown = GroundCombatTranslation.TOOLTIP_MEDIKIT_HP_DELTA.Format(full);
                string text = __instance.healText.text;
                if (text != null && text.StartsWith(shown, StringComparison.Ordinal))
                    __instance.healText.text = GroundCombatTranslation.TOOLTIP_MEDIKIT_HP_DELTA.Format((double)MAX_HP) + text.Substring(shown.Length);
            }
            catch (Exception e) { Overhaul.ErrorOnce("medic.Crosshair", e); }
        }

        internal static bool IsTraumaKit(BaseConflict conflict)
        {
            if (!(conflict is MedikitConflict)) return false;
            var item = conflict.AbilitySource;
            if (item == null) return false;
            // Item templates carry a reference to their own file. Copies made for a mission inherit it, and saves are built
            // on it: a loaded item gets everything that is not in the save from that file.
            var file = item.Get<TemplateReferenceComponent>()?.value?.GetAssetDescriptor();
            if (file != null && string.Equals(file.GetRelativePathWithoutExtension().Replace('\\', '/'), ITEM, StringComparison.OrdinalIgnoreCase)) return true;
            // Second sign, in case the reference is missing. The kit's name has no translation, so it is the same in every
            // language. A kit that is not loaded is in nobody's hands. Runs while a medikit is aimed, so the reference is kept.
            var name = item.Get<NameComponent>()?.value;
            return name != null && name == (_name ??= Overhaul.IfLoaded(Kit)?.Get<NameComponent>()?.value);
        }

        private static readonly AssetReference<Template> Kit = AssetReference.Asset<Template>(ITEM, GameScreens.GroundCombat);
        private static string _name;
    }
}
