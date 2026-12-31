// STUB of the game's Xenonauts.GroundCombat.Scripts.WeaponDataBehaviour [Assembly-CSharp].
// Checked against the decompiled 7.29 class (reference/decompiled/Assembly-CSharp/Xenonauts.GroundCombat.Scripts/
// WeaponDataBehaviour.cs): serialized fields = muzzle ([SerializeField] private Transform), leftHandHandler (GameObject),
// ammoProgressBar (List<GameObject>). Visibility does not change serialization, so muzzle stays public here for
// X2PrefabFactory. This file compiles into this project's Assembly-CSharp, so the bundle's MonoScript reference is
// (Assembly-CSharp.dll, Xenonauts.GroundCombat.Scripts, WeaponDataBehaviour) and the game binds its own class at load.
// Never add logic here; never put an .asmdef next to it (that would change the assembly name).
using System.Collections.Generic;
using UnityEngine;

namespace Xenonauts.GroundCombat.Scripts
{
    public class WeaponDataBehaviour : MonoBehaviour
    {
        public Transform muzzle;                                       // vanilla: model/<mesh>/muzzle, rot 180° about Z
        public GameObject leftHandHandler;                             // vanilla: model/left_handler
        public List<GameObject> ammoProgressBar = new List<GameObject>(); // vanilla: empty
    }
}
