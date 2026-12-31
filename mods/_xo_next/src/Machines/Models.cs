using System;
using System.Collections.Generic;
using System.Linq;
using Newtonsoft.Json.Linq;

namespace XoOverhaul.BigMachines
{
    // One entry of "models" in machines.json. The defaults are the names the APC uses; the box uses them too.
    internal sealed class ModelEntry
    {
        public string Name, Prefab;
        public float Yaw, Scale = 1, PickRadius = 1.2f, PickHeight = 1.6f;
        public float Slow = 1;                        // 2 = he takes twice the time of a M.A.R.S. for a tile
        public float TurnTime;                        // seconds for 45 degrees of a turn on the spot, 0 = as the game does it (0.05)
        public string Torso = "turret";               // turned by script
        public string[] Pitch = { "mount" };          // tilted by script
        public readonly TurretRules Rules = new TurretRules();
        public string Hatch = "";                     // the door that opens behind the turret
        public string MuzzleMain = "muzzle_main", MuzzleMg = "muzzle_mg";
        public string Wheels = "wheel";               // names begin with this, empty = no wheels
        public float WheelTurn;                       // units driven in one turn of a wheel, 0 = measured
        public readonly ClipPlan Clips = new ClipPlan();
        public readonly Dictionary<string, Recoil> Recoils = new Dictionary<string, Recoil>(); // "main", "mg"

        internal sealed class Recoil { public string Bone; public float Back, Spin, Kick, Seconds; }

        public static ModelEntry Box => new ModelEntry { Name = "box", Prefab = "" };

        public static ModelEntry Read(string name, JObject models)
        {
            if (string.IsNullOrEmpty(name) || name == "box") return Box;
            if (!(models?.GetValue(name, StringComparison.OrdinalIgnoreCase) is JObject j)) throw new ArgumentException($"no model '{name}' in machines.json, there are: box" + (models == null ? "" : string.Concat(models.Properties().Select(p => ", " + p.Name))));
            var m = new ModelEntry { Name = name.ToLowerInvariant() };
            m.Prefab = (string)j["prefab"] ?? "";
            m.Yaw = (float?)j["yaw"] ?? 0;
            m.Scale = (float?)j["scale"] ?? 1;
            m.PickRadius = (float?)j["pickRadius"] ?? m.PickRadius;
            m.PickHeight = (float?)j["pickHeight"] ?? m.PickHeight;
            m.Slow = (float?)j["slow"] ?? 1;
            m.TurnTime = (float?)j["turnTime"] ?? 0;
            m.Torso = (string)j["torso"] ?? m.Torso;
            m.Pitch = Names(j["pitch"]) ?? m.Pitch;
            m.Rules.Down = (float?)j["pitchDown"] ?? m.Rules.Down;
            m.Rules.Up = (float?)j["pitchUp"] ?? m.Rules.Up;
            m.Rules.DownRear = (float?)j["pitchDownRear"] ?? m.Rules.DownRear;
            m.Rules.RearFrom = (float?)j["rearFrom"] ?? m.Rules.RearFrom;
            m.Rules.HatchFrom = (float?)j["hatchFrom"] ?? m.Rules.HatchFrom;
            m.Hatch = (string)j["hatch"] ?? "";
            if (j["doors"] is JObject doors)
                foreach (var d in doors) m.Clips.Doors[d.Key.ToLowerInvariant()] = new ClipPlan.Door { Clip = (string)d.Value["clip"], Parts = Names(d.Value["parts"]) ?? new string[0] };
            if (m.Hatch != "" && !m.Clips.Doors.ContainsKey(m.Hatch)) throw new ArgumentException($"model '{name}': hatch '{m.Hatch}' is not one of its doors");
            m.MuzzleMain = (string)j["muzzles"]?["main"] ?? m.MuzzleMain;
            m.MuzzleMg = (string)j["muzzles"]?["mg"] ?? m.MuzzleMg;
            m.Wheels = (string)j["wheels"] ?? m.Wheels;
            m.WheelTurn = (float?)j["wheelTurn"] ?? 0;
            if (j["clips"] is JObject clips) foreach (var c in clips) m.Clips.Clips[c.Key.ToLowerInvariant()] = (string)c.Value;
            if (j["shots"] is JObject shots)
                foreach (var s in shots)
                    m.Clips.Shots[s.Key.ToLowerInvariant()] = new ClipPlan.Shot { Clip = (string)s.Value["clip"], From = (float?)s.Value["from"] ?? 0, To = (float?)s.Value["to"] ?? -1, Aim = (float?)s.Value["aim"] ?? -1, AimTo = (float?)s.Value["aimTo"] ?? -1, Burst = (bool?)s.Value["burst"] ?? false };
            if (j["recoil"] is JObject recoil)
                foreach (var g in recoil)
                    m.Recoils[g.Key.ToLowerInvariant()] = new Recoil { Bone = (string)g.Value["bone"], Back = (float?)g.Value["back"] ?? 0, Spin = (float?)g.Value["spin"] ?? 0, Kick = (float?)g.Value["kick"] ?? 0, Seconds = (float?)g.Value["seconds"] ?? 0.12f };
            m.Clips.Stride = (float?)j["stride"] ?? 0;
            m.Clips.WalkFrom = (float?)j["walkFrom"] ?? 0;
            m.Clips.TurnDegrees = (float?)j["turnDegrees"] ?? 90;
            m.Clips.TurnEase = (bool?)j["turnEase"] ?? false;
            m.Clips.TurnLead = (float?)j["turnLead"] ?? 0;
            m.Clips.Feet = Names(j["feet"]) ?? m.Clips.Feet;
            if (m.Scale <= 0 || m.Slow <= 0 || m.Clips.TurnDegrees <= 0) throw new ArgumentException($"model '{name}': scale, slow and turnDegrees must be above 0");
            if (m.Clips.Clips.ContainsKey("walk") && m.Clips.Stride <= 0) throw new ArgumentException($"model '{name}': a walk clip needs 'stride'");
            return m;
        }

        private static string[] Names(JToken t) => t == null ? null : t is JArray a ? a.Select(x => (string)x).ToArray() : new[] { (string)t };
    }
}
