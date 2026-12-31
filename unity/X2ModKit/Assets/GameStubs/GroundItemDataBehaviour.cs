// STUB of the game's Xenonauts.GroundCombat.Scripts.GroundItemDataBehaviour [Assembly-CSharp] — see WeaponDataBehaviour.cs.
// Fields match the decompiled 7.29 class. Defaults = vanilla human_ballistic_rifle prefab values (how the item lies
// on the ground); the game class itself defaults groundPositionOffset to (0,0,0).
using UnityEngine;

namespace Xenonauts.GroundCombat.Scripts
{
    public class GroundItemDataBehaviour : MonoBehaviour
    {
        public Vector3 groundPositionRotation = new Vector3(0f, 0f, 90f);
        public Vector3 groundPositionOffset = new Vector3(0f, 0.01f, 0f);
        public int objectMaxDistanceFromTileCenter = 50;
    }
}
