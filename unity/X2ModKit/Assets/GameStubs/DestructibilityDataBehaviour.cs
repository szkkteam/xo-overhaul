// STUB of the game's Common.Scripts.DestructibilityDataBehaviour + its serialized helper classes [Assembly-CSharp, 7.29].
// The game calls Switch("undamaged"|"damaged"|"destroyed") on the held/dropped item's root when its HitPoints change
// (DamageSystem.TriggerHitAndHPUpdateVisuals → TrySwitchDestructibility, only if the root has no Animator). No vanilla
// shield uses it. SoundOverride (MaterialIdentifierComponent) is not serialized by Unity and is left out on purpose.
// Rules as in WeaponDataBehaviour.cs: no logic, no .asmdef.
using System;
using System.Collections.Generic;
using UnityEngine;

namespace Common.Scripts
{
    [Serializable] public sealed class WeightedGameObjectEntry { public GameObject Target; public float Weight = 1f; }
    [Serializable] public sealed class SpawnPrefabGroupDefinition { public List<GameObject> Options = new List<GameObject>(); }
    [Serializable] public sealed class MaterialReplacementEntry { public Material Source; public Material Target; }
    [Serializable] public sealed class DamageStateVisualDefinition
    {
        public List<WeightedGameObjectEntry> Enable = new List<WeightedGameObjectEntry>();
        public List<SpawnPrefabGroupDefinition> SpawnGroups = new List<SpawnPrefabGroupDefinition>();
    }

    [DisallowMultipleComponent]
    public class DestructibilityDataBehaviour : MonoBehaviour
    {
        public RuntimeAnimatorController Animator;
        public DamageStateVisualDefinition Undamaged = new DamageStateVisualDefinition();
        public DamageStateVisualDefinition Damaged = new DamageStateVisualDefinition();
        public DamageStateVisualDefinition Destroyed = new DamageStateVisualDefinition();
        public bool EnableAllOnTarget;
        public List<MaterialReplacementEntry> MaterialReplacements = new List<MaterialReplacementEntry>();
    }
}
