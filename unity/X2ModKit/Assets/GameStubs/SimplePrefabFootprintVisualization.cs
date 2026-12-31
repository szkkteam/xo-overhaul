// STUB of the game's Xenonauts.GroundCombat.Scripts.SimplePrefabFootprintVisualization [Assembly-CSharp].
// Field names and order from the vanilla type tree of effects/environmental/smoke.prefab (UnityPy): FullInspector's four state fields, then prefabGo.
// The game places prefabGo on every tile of the entity's footprint. Never add logic here.
using System.Collections.Generic;
using UnityEngine;

namespace Xenonauts.GroundCombat.Scripts
{
    public class SimplePrefabFootprintVisualization : MonoBehaviour
    {
        [HideInInspector] public string _sharedStateGuid = "";
        [HideInInspector] public List<Object> _objectReferences = new List<Object>();
        [HideInInspector] public List<string> _serializedStateKeys = new List<string>();
        [HideInInspector] public List<string> _serializedStateValues = new List<string>();
        public GameObject prefabGo;
    }
}
