// Scratch project only: same-name stubs so the vanilla prefabs' scripts bind.
using System.Collections.Generic; using UnityEngine;
namespace Xenonauts.GroundCombat.Systems.Animation { public class CombatantAnimations : MonoBehaviour {
  public CombatantAnimations Parent; public List<Object> _objectReferences; public List<string> _serializedStateKeys; public List<string> _serializedStateValues; } }
namespace Xenonauts.GroundCombat.Scripts { public class MechanicalDataBehaviour : MonoBehaviour { public GameObject leftPalm, rightPalm; } }
