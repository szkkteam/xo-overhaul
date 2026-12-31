using UnityEngine;

namespace XoOverhaul.BigMachines
{
    // Where the gun of a machine may point without going through its own body. Degrees; yaw from the front, right is
    // positive. Only UnityEngine in this file: the test project (src/unity/) tries it.
    internal sealed class TurretRules
    {
        public float Up = 35, Down = 12;
        public float DownRear = -1;   // below 0 = the same as Down
        public float RearFrom = 90;   // from this angle on, to either side, DownRear counts
        public float HatchFrom = 180; // from this angle on the open rear hatch is in the way; 180 = no such hatch

        private const float Blend = 10;

        internal static float Side(float yaw) => Mathf.Abs(Mathf.DeltaAngle(0, yaw));

        public float Lowest(float yaw) => DownRear < 0 ? Down : Mathf.Lerp(Down, DownRear, (Side(yaw) - RearFrom + Blend) / Blend);

        public float Pitch(float wanted, float yaw) => Mathf.Clamp(wanted, -Lowest(yaw), Up);

        public bool Behind(float yaw) => HatchFrom < 180 && Side(yaw) > HatchFrom;

        // The short way round, as MoveTowardsAngle takes it.
        public bool PassesBehind(float from, float to)
        {
            if (HatchFrom >= 180) return false;
            if (Behind(from) || Behind(to)) return true;
            float start = Mathf.DeltaAngle(0, from);
            return Mathf.Abs(start + Mathf.DeltaAngle(from, to)) > 180;
        }

        // One step of the turret. While the hatch is not shut it stops where the hatch would be in its way.
        public float Step(float from, float to, float degrees, bool hatchShut)
        {
            float next = Mathf.MoveTowardsAngle(from, to, degrees);
            if (hatchShut || Behind(from) || !PassesBehind(from, next)) return next;
            return Mathf.DeltaAngle(0, from) < 0 ? -HatchFrom : HatchFrom;
        }
    }
}
