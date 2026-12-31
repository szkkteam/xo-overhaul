// Runtime repair of the vanilla brute power-armour prefabs (Chieftain look). Spec: docs/design/chieftain-look.md.
// Tested in Unity 2022.3.62f2 on the vanilla prefab with the game's FinalIK code. Copy into the overhaul DLL as is.
using RootMotion.FinalIK;
using UnityEngine;
using Xenonauts.GroundCombat.Scripts;

namespace XoOverhaul.Enemies
{
    internal static class BruteIkRepair
    {
        private const string Spine = "Bip001/Bip001 Pelvis/Bip001 Spine";
        private const string Spine1 = Spine + "/Bip001 Spine1";
        private const string LArm = Spine1 + "/Bip001 L Clavicle/Bip001 L UpperArm";
        private const string RArm = Spine1 + "/Bip001 R Clavicle/Bip001 R UpperArm";
        private const string LFore = LArm + "/Bip001 L Forearm", LHand = LFore + "/Bip001 L Hand";
        private const string RFore = RArm + "/Bip001 R Forearm", RHand = RFore + "/Bip001 R Hand";

        // Call as a Harmony PREFIX of HumanIkControl.OnEnable: that method switches the IK components off, and
        // switching them off initiates their solvers, so the references must be right before it runs.
        // Returns true only when it repaired something. Healthy prefabs and other species are left alone.
        internal static bool Repair(HumanIkControl ik)
        {
            if (ik == null || ik.LeftHandPalmOffset != null) return false;
            var aim = ik.GetComponent<AimIK>();
            var look = ik.GetComponent<LookAtIK>();
            var body = ik.GetComponent<FullBodyBipedIK>();
            if (aim == null || look == null || body == null || aim.solver.bones.Length != 0) return false;

            Transform root = ik.transform;
            Transform spine = root.Find(Spine), spine1 = root.Find(Spine1), head = root.Find(Spine1 + "/Bip001 Neck/Bip001 Head");
            Transform lFore = root.Find(LFore), lHand = root.Find(LHand), lPalm = root.Find(LHand + "/LeftPalm");
            Transform rArm = root.Find(RArm), rFore = root.Find(RFore), rHand = root.Find(RHand);
            if (!spine || !spine1 || !head || !lFore || !lHand || !lPalm || !rArm || !rFore || !rHand) return false;

            ik.LeftHandPalmOffset = lPalm.gameObject;

            aim.fixTransforms = false;
            aim.solver.bones = new[]
            {
                new IKSolver.Bone(spine, 0.5f), new IKSolver.Bone(spine1, 0.7f),
                new IKSolver.Bone(rArm, 0.9f), new IKSolver.Bone(rHand, 1f),
            };

            look.fixTransforms = false;
            look.solver.head.transform = head;
            look.solver.headWeight = 0.75f;
            look.solver.bodyWeight = 0f;

            Transform goal = spine1.Find("IKTarget:OutwardArm");
            if (!goal)
            {
                goal = new GameObject("IKTarget:OutwardArm").transform;
                goal.SetParent(spine1, false);
                goal.localPosition = new Vector3(0f, 0.01f, 0.5f);
                goal.localRotation = new Quaternion(0.5f, -0.5f, -0.5f, -0.5f);
            }
            body.fixTransforms = false;
            body.solver.chain[1].bendConstraint.bendGoal = goal;
            body.solver.chain[1].bendConstraint.weight = 0.3f;
            body.solver.effectors[5].positionWeight = 1f;
            body.solver.effectors[5].rotationWeight = 1f;
            body.references.leftForearm = lFore;
            body.references.leftHand = lHand;
            body.references.rightForearm = rFore;
            body.references.rightHand = rHand;
            // Rewrites the solver's chains, effectors and limb mappings from the references (and initiates in play mode).
            body.SetReferences(body.references, body.solver.rootNode);
            return true;
        }
    }
}
