using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Common.Content;
using Common.Content.DataStructures;
using Common.Boards.System;
using Common.RPG;
using HarmonyLib;
using UniversalTweenEngine;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Components;
using Xenonauts.Common.Components.Item;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Scripts;
using Xenonauts.GroundCombat.Systems.Animation;
using Xenonauts.GroundCombat.Utils;
using Object = UnityEngine.Object;

namespace XoOverhaul.BigMachines
{
    // Our model on a hidden vanilla M.A.R.S. The hidden one still does all the game asks of it (animator states, aiming,
    // visibility); ours follows it and is moved by script.
    internal sealed class PuppetModule : Part
    {
        public override string Name => "puppet";
        internal static readonly Dictionary<WeaponDataBehaviour, Transform> Muzzles = new Dictionary<WeaponDataBehaviour, Transform>();

        protected override string Start(Harmony h)
        {
            h.Patch(Method(typeof(WeaponDataBehaviour), "LateUpdate"), prefix: new HarmonyMethod(typeof(PuppetModule), nameof(MuzzlePrefix)));
            h.Patch(Method(typeof(FirearmAbility), "FireProjectile"), prefix: new HarmonyMethod(typeof(PuppetModule), nameof(ShotPrefix)));
            h.Patch(Method(typeof(SwitchItemAct), "EquipItemSet"), postfix: new HarmonyMethod(typeof(PuppetModule), nameof(EquippedPostfix)));
            h.Patch(Method(typeof(TurnAct), "OnActivated"), postfix: new HarmonyMethod(typeof(PuppetModule), nameof(TurnPostfix)));
            foreach (string part in new[] { "UpdateActive", "TrySuspend", "TryInterrupt" })
                h.Patch(Method(typeof(MoveAnimationAct), part), prefix: new HarmonyMethod(typeof(PuppetModule), nameof(PacePrefix)));
            return "models: " + string.Join(", ", MachinesModule.Config.Hulls.Select(x => $"{x.Id} {ModelEntry.Read(x.Model, MachinesModule.Config.Object("models")).Name}"));
        }

        internal static PuppetView Latest; // also after his death

        public override void OnMission(World world) { Muzzles.Clear(); Latest = null; }

        internal void Rebuild()
        {
            Muzzles.Clear();
            foreach (var view in Object.FindObjectsOfType<PuppetView>()) view.Release(true);
            Tick(Machines.World);
        }

        // Also covers a loaded game, where the game has just built a new M.A.R.S.
        public override void Tick(World world)
        {
            foreach (Entity machine in Machines.Live.Concat(Machines.Combatants().Where(e => Machines.HasMark(e) && !e.IsCombatantConscious())).ToList())
            {
                bool dead = !Machines.IsBig(machine);
                var go = machine.HasGameObject() ? machine.GameObject().value : null;
                if (go == null) continue;
                var view = go.GetComponent<PuppetView>();
                if (view != null && !view.Belongs(machine)) { view.Release(true); view = null; } // the game uses its bodies again
                if (view == null)
                {
                    view = go.AddComponent<PuppetView>();
                    view.Build(machine);
                    if (dead) view.Die(true); // a wreck out of a save
                    Say($"{Machines.NameOf(machine)} wears {view.What}: {(view.Clips == null ? "no clips" : "clips " + string.Join(" ", view.Clips.Roles) + (view.Clips.Missing.Count > 0 ? ", MISSING " + string.Join(", ", view.Clips.Missing) : ""))}, {view.Wheels.Count} wheels, turret {(view.Turret != null ? "yes" : "NO")}, {view.Pitch.Count} tilting parts, main muzzle {(view.MuzzleMain != null ? "yes" : "NO")}, MG muzzle {(view.MuzzleMg != null ? "yes" : "NO")}, {view.HiddenCount} vanilla parts hidden");
                }
                Latest = view;
                if (dead) view.Die(false); else view.Refresh(machine);
            }
        }

        protected override void OnFail(World world)
        {
            Muzzles.Clear();
            foreach (var view in Object.FindObjectsOfType<PuppetView>()) view.Release(false);
        }

        internal static PuppetView Of(Entity machine) =>
            machine != null && machine.HasGameObject() && machine.GameObject().value != null ? machine.GameObject().value.GetComponent<PuppetView>() : null;

        // The game reads the muzzle here once per frame; every shot starts there.
        public static void MuzzlePrefix(WeaponDataBehaviour __instance, Transform ___muzzle)
        {
            if (Muzzles.Count == 0 || ___muzzle == null || !Muzzles.TryGetValue(__instance, out Transform ours) || ours == null) return;
            var view = ours.GetComponentInParent<PuppetView>();
            ___muzzle.SetPositionAndRotation(ours.position, view != null ? view.GunRotation : ours.rotation); // an empty from Blender may look anywhere
        }

        // Time runs slower in his moves. The pace itself belongs to the animation set, which all M.A.R.S. share.
        public static void PacePrefix(MoveAnimationAct __instance, ref float deltaTime)
        {
            if (!Machines.IsBig(__instance.Actor) || !MachinesModule.Puppet.Live) return;
            var view = Of(__instance.Actor);
            if (view != null) deltaTime /= view.Entry.Slow;
        }

        // The game turns a unit in 0.05 seconds per 45 degrees. A giant needs time to step round.
        public static void TurnPostfix(TurnAct __instance, Timeline ____animation)
        {
            if (____animation == null || !Machines.IsBig(__instance.Actor) || !MachinesModule.Puppet.Live) return;
            var view = Of(__instance.Actor);
            if (view != null && view.Entry.TurnTime > 0) ____animation.Speed = 0.05f / view.Entry.TurnTime;
        }

        // Every swap makes new guns, which would be seen until the next tick.
        public static void EquippedPostfix(Entity actor)
        {
            if (!Machines.IsBig(actor) || !MachinesModule.Puppet.Live) return;
            try { Of(actor)?.Refresh(actor); }
            catch (Exception e) { MachinesModule.Puppet.Fail("swap", e); }
        }

        // Runs for every single shot of a burst.
        public static void ShotPrefix(AbilityState state)
        {
            if (!MachinesModule.Puppet.Live) return;
            try
            {
                Entity weapon = state.Source;
                Entity attacker = (state.Parameters as FirearmConflict)?.Attacker;
                var view = Machines.IsBig(attacker) ? Of(attacker) : null;
                if (view == null) return;
                view.Shots++;
                view.Fired(view.GunOf(weapon));
            }
            catch (Exception e) { MachinesModule.Puppet.Fail("shot", e); }
        }
    }

    internal sealed class PuppetView : MonoBehaviour
    {
        internal string What;
        internal GameObject Model;
        internal ModelEntry Entry;
        internal ClipBody Clips;              // null = the model brings none
        internal Transform Turret, MuzzleMain, MuzzleMg;
        internal readonly List<Transform> Pitch = new List<Transform>();
        internal int Shots;
        internal bool Dead { get; private set; }
        internal bool Dark { get; private set; }         // lamps are out
        internal float Walked, Fastest;                  // units, units per second
        internal readonly List<Transform> Wheels = new List<Transform>();
        internal float WheelDegrees;          // turned since it was built
        internal float TurretYaw { get; private set; }   // relative to the hull
        internal Vector3? Aim { get; private set; }
        internal int HiddenCount => _hidden.Count;

        private readonly HashSet<Renderer> _hidden = new HashSet<Renderer>();
        private Renderer[] _ours = new Renderer[0];
        private AActorDataBehaviour _actor;
        private CapsuleCollider _capsule;
        private Vector3 _capsuleCentre; private float _capsuleRadius, _capsuleHeight;
        private Entity _machine;
        private Quaternion _turretRest, _turretLocal;    // in the frame of the unit; in the frame of its parent
        private readonly List<Quaternion> _pitchLocal = new List<Quaternion>(), _wheelLocal = new List<Quaternion>();
        private readonly List<Vector3> _wheelAxis = new List<Vector3>();
        private MaterialPropertyBlock _lamps;
        private readonly Dictionary<string, Kicker> _kickers = new Dictionary<string, Kicker>();

        // A gun whose shot is moved by code: barrel back and forth, barrels round, torso tipped.
        private sealed class Kicker { public ModelEntry.Recoil How; public Transform Bone; public Vector3 At; public Quaternion Rest; public float Since = 99, Angle, Speed; }
        private Vector3 _last, _lastForward;
        private float _pitch, _turn, _roll, _exact, _aimed, _radius = 0.35f;
        private readonly Dictionary<string, float> _doorUntil = new Dictionary<string, float>();

        internal Quaternion GunRotation => transform.rotation * Quaternion.Euler(-_pitch, TurretYaw, 0);

        internal bool Shown => _ours.Length > 0 && _ours.Any(r => r != null && r.enabled && !r.forceRenderingOff && r.gameObject.activeInHierarchy);
        internal bool VanillaHidden => _hidden.Count > 0 && _hidden.Where(r => r != null).All(r => r.forceRenderingOff);

        internal void Build(Entity machine)
        {
            _actor = GetComponent<AActorDataBehaviour>() ?? throw new MissingComponentException("AActorDataBehaviour on " + name);
            var vanilla = GetComponentsInChildren<Renderer>(true);
            var body = vanilla.FirstOrDefault(r => r is MeshRenderer && r.gameObject.name.Contains("body")) ?? vanilla.First(r => !(r is ParticleSystemRenderer));
            _machine = machine;
            Entry = ModelEntry.Read(MachinesModule.Config.HullOf(machine).Model, MachinesModule.Config.Object("models"));
            GameObject prefab = null;
            if (Entry.Prefab != "")
            {
                var asset = AssetReference.Asset<GameObject>(Entry.Prefab, GameScreens.GroundCombat, ruleOverride: LoadingRule.Lazy);
                if (asset.Exists()) prefab = asset.Get(); // without the question a missing one is the pink placeholder
            }
            if (Entry.Prefab != "" && prefab == null)
            {
                MachinesModule.Puppet.Say($"model '{Entry.Name}': no prefab '{Entry.Prefab}' in the bundles, a box is built instead");
                Entry = ModelEntry.Box;
            }
            var frame = new GameObject("xobig_puppet").transform; // takes scale and yaw, so the model keeps its own
            frame.SetParent(transform, false);
            frame.localRotation = Quaternion.Euler(0, Entry.Yaw, 0);
            frame.localScale = Vector3.one * Entry.Scale;
            Model = prefab != null ? Object.Instantiate(prefab, frame, false) : Box(frame, body.sharedMaterial);
            What = Entry.Name;

            var parts = Model.GetComponentsInChildren<Transform>(true);
            Transform Find(string part) => string.IsNullOrEmpty(part) ? null : parts.FirstOrDefault(t => string.Equals(t.name, part, StringComparison.OrdinalIgnoreCase));
            Turret = Find(Entry.Torso);
            Pitch.AddRange(Entry.Pitch.Select(Find).Where(t => t != null));
            MuzzleMain = Find(Entry.MuzzleMain);
            MuzzleMg = Find(Entry.MuzzleMg);
            if (Entry.Wheels != "") Wheels.AddRange(parts.Where(t => t.name.StartsWith(Entry.Wheels, StringComparison.OrdinalIgnoreCase)));
            foreach (var c in Model.GetComponentsInChildren<Collider>(true)) Object.Destroy(c);
            foreach (var t in parts) t.gameObject.layer = body.gameObject.layer;
            _ours = Model.GetComponentsInChildren<Renderer>(true);
            foreach (var skin in _ours.OfType<SkinnedMeshRenderer>()) skin.updateWhenOffscreen = true; // its box belongs to the rest pose
            if (Turret != null) { _turretRest = Quaternion.Inverse(transform.rotation) * Turret.rotation; _turretLocal = Turret.localRotation; }
            _pitchLocal.AddRange(Pitch.Select(t => t.localRotation));
            foreach (var r in Entry.Recoils)
            {
                var bone = Find(r.Value.Bone);
                if (bone == null) MachinesModule.Puppet.Say($"model '{What}': no part '{r.Value.Bone}' for the recoil of {r.Key}");
                else _kickers[r.Key] = new Kicker { How = r.Value, Bone = bone, At = bone.localPosition, Rest = bone.localRotation };
            }
            _wheelLocal.AddRange(Wheels.Select(t => t.localRotation));
            _wheelAxis.AddRange(Wheels.Select(t => t.parent.InverseTransformDirection(transform.right)));
            if (Entry.WheelTurn > 0) _radius = Entry.WheelTurn / (2 * Mathf.PI);
            else if (Wheels.Count > 0)
            {
                var bounds = Wheels[0].GetComponentInChildren<Renderer>();
                if (bounds != null && bounds.bounds.extents.y > 0.05f) _radius = bounds.bounds.extents.y;
            }
            if (Entry.Clips.Clips.Count > 0)
            {
                var animator = Model.GetComponentInChildren<Animator>(true);
                if (animator == null) throw new MissingComponentException($"the prefab of '{Entry.Name}' has no Animator");
                var box = animator.runtimeAnimatorController;
                Clips = new ClipBody(animator, box == null ? new AnimationClip[0] : box.animationClips, Entry.Clips, transform);
            }
            _capsule = GetComponent<CapsuleCollider>();
            if (_capsule != null)
            {
                _capsuleCentre = _capsule.center; _capsuleRadius = _capsule.radius; _capsuleHeight = _capsule.height;
                _capsule.radius = Entry.PickRadius;
                _capsule.height = Mathf.Max(2 * Entry.PickRadius, Entry.PickHeight);
                _capsule.center = new Vector3(0, Entry.PickHeight / 2, 0);
            }
            _lastForward = transform.forward;
            _last = transform.position;
            HideVanilla();
        }

        internal bool Belongs(Entity machine) => machine.Equals(_machine);

        // Weapons are built again whenever he changes the active one.
        internal void Refresh(Entity machine)
        {
            HideVanilla();
            foreach (var gone in PuppetModule.Muzzles.Keys.Where(w => w == null).ToList()) PuppetModule.Muzzles.Remove(gone);
            foreach (Entity item in TurretModule.Weapons(machine))
            {
                Transform muzzle = GunOf(item) == "mg" ? MuzzleMg ?? MuzzleMain : MuzzleMain;
                if (muzzle == null) continue;
                var go = item.HasGameObject() ? item.GameObject().value : null;
                var weapon = go != null ? go.GetComponent<WeaponDataBehaviour>() : null;
                if (weapon != null) PuppetModule.Muzzles[weapon] = muzzle;
            }
        }

        // The second gun, and a first one that knows only bursts: a mech carries either a cannon or a rotary gun there.
        internal string GunOf(Entity weapon)
        {
            if (_machine.GetInventoryOfSlot(CombatantSlots.Secondary()).Contains(weapon)) return "mg";
            var shots = weapon.Abilities()?.value.Values.Select(a => a.GetNumberOfShots()).Where(n => n > 0).ToList();
            return shots != null && shots.Count > 0 && shots.All(n => n > 1) ? "mg" : "main";
        }

        internal void Fired(string gun)
        {
            Clips?.Fire(gun);
            if (_kickers.TryGetValue(gun, out var k)) k.Since = 0;
        }

        // 0 -> 1 in 0.05 seconds, back to 0 at the end.
        private static float Blow(Kicker k) => k.Since < 0.05f ? k.Since / 0.05f : 1 - Mathf.SmoothStep(0, 1, (k.Since - 0.1f) / Mathf.Max(0.02f, k.How.Seconds - 0.1f));

        private void Kick(float dt)
        {
            Vector3 ahead = GunRotation * Vector3.forward;
            foreach (var k in _kickers.Values)
            {
                k.Speed = Mathf.MoveTowards(k.Speed, k.Since < 0.35f ? k.How.Spin : 0, k.How.Spin * 3 * dt);
                k.Angle = Mathf.Repeat(k.Angle + k.Speed * dt, 360);
                if (k.How.Back != 0) k.Bone.position -= ahead * (k.How.Back * Entry.Scale * Blow(k));
                if (k.How.Spin != 0) k.Bone.Rotate(ahead, k.Angle, Space.World);
                k.Since += dt;
            }
        }

        // An order to shoot has begun, the first shot follows after the aiming of the hidden M.A.R.S.
        internal void Brace(Entity weapon)
        {
            if (Clips != null && TurretModule.Weapons(_machine).Contains(weapon)) Clips.Aim(GunOf(weapon));
        }

        // Somebody gets in or out: the door on his side opens and shuts again by itself. Called for each of several, it stays open.
        internal void OpenDoor(string door, float seconds)
        {
            if (Dead || Clips == null || !Clips.HasDoor(door)) return;
            _doorUntil[door] = Mathf.Max(_doorUntil.TryGetValue(door, out float was) ? was : 0, Time.time + seconds);
        }

        // The ramp, or the door in the left side for somebody who stands there.
        internal string DoorFor(Vector3 from)
        {
            Vector3 at = transform.InverseTransformPoint(from);
            return at.x < -1 && at.z > -1 && Clips != null && Clips.HasDoor("side") ? "side" : "ramp";
        }

        internal float HatchOpen => Clips == null || Entry.Hatch == "" ? 0 : Clips.DoorOpen(Entry.Hatch);

        // The open hatch and the gun need the same place: a gun that has a target goes first, otherwise the hatch.
        private void Doors(bool moving)
        {
            foreach (string door in _doorUntil.Keys.ToList())
            {
                bool wanted = Time.time < _doorUntil[door] && !moving && !Dead;
                if (door == Entry.Hatch && wanted)
                {
                    if (Aim.HasValue && Time.time - _aimed > 3) Aim = null; // that shot is long over
                    if (Aim.HasValue ? Entry.Rules.PassesBehind(TurretYaw, WantedYaw(Aim.Value)) : Entry.Rules.Behind(TurretYaw)) wanted = false;
                }
                Clips.Door(door, wanted, Aim.HasValue && !wanted ? 5 : 1);
                if (Time.time >= _doorUntil[door] && Clips.DoorOpen(door) == 0) _doorUntil.Remove(door);
            }
        }

        private bool HatchWaits => Entry.Hatch != "" && !Dead && _doorUntil.TryGetValue(Entry.Hatch, out float until) && Time.time < until;

        internal void Die(bool atOnce)
        {
            if (Dead) return;
            Dead = true;
            Aim = null;
            Clips?.Die(atOnce);
        }

        // The lamps flicker for a second, then they are out.
        private void Lamps()
        {
            if (Dark || Clips == null) return;
            float on = Clips.DeadFor > 1 ? 0 : UnityEngine.Random.value < 0.5f ? 0.1f : 0.8f;
            if (_lamps == null) _lamps = new MaterialPropertyBlock();
            foreach (var r in _ours)
            {
                if (r == null || r.sharedMaterial == null || !r.sharedMaterial.HasProperty("_EmissionColor")) continue;
                r.GetPropertyBlock(_lamps);
                _lamps.SetColor("_EmissionColor", r.sharedMaterial.GetColor("_EmissionColor") * on);
                r.SetPropertyBlock(_lamps);
            }
            Dark = on == 0;
        }

        // forceRenderingOff, because the game itself only ever touches `enabled`.
        private void HideVanilla()
        {
            foreach (var r in GetComponentsInChildren<Renderer>(true))
            {
                if (r is ParticleSystemRenderer || r.transform.IsChildOf(Model.transform)) continue;
                r.forceRenderingOff = true;
                _hidden.Add(r);
            }
        }

        internal void AimAt(Vector3 point)
        {
            Aim = point;
            _aimed = Time.time;
            _turn = Mathf.Max(360, Mathf.Abs(Mathf.DeltaAngle(TurretYaw, WantedYaw(point))) / 0.2f); // there before the first shot
        }

        internal float WantedYaw(Vector3 point)
        {
            Vector3 to = transform.InverseTransformDirection(point - transform.position);
            return Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg;
        }

        private void LateUpdate()
        {
            try { Pose(); }
            catch (Exception e) { enabled = false; MachinesModule.Puppet.Fail("pose", e); }
        }

        private void Pose()
        {
            if (Model == null) return;
            bool visible = _actor.IsVisible;
            foreach (var r in _ours) if (r != null && r.enabled != visible) r.enabled = visible;

            float dt = Time.deltaTime;
            Vector3 step = transform.position - _last;
            _last = transform.position;
            float turned = Vector3.SignedAngle(_lastForward, transform.forward, Vector3.up);
            _lastForward = transform.forward;
            float ground = new Vector2(step.x, step.z).magnitude;
            bool placed = step.magnitude >= 3; // put there, not walked
            bool moving = ground > 0.001f && !placed;
            float forward = moving ? (Vector3.Dot(step, transform.forward) < 0 ? -ground : ground) : 0;
            if (moving)
            {
                Walked += ground;
                if (dt > 0) Fastest = Mathf.Max(Fastest, ground / dt);
                _roll += forward / _radius * Mathf.Rad2Deg;
                WheelDegrees += ground / _radius * Mathf.Rad2Deg;
            }
            if (moving || placed) Aim = null;

            // First the script's joints back to rest, then the clip, then the script on top: also right for a joint the clip leaves out.
            if (Turret != null) Turret.localRotation = _turretLocal;
            for (int i = 0; i < Pitch.Count; i++) Pitch[i].localRotation = _pitchLocal[i];
            foreach (var k in _kickers.Values) { k.Bone.localPosition = k.At; k.Bone.localRotation = k.Rest; }
            if (Clips != null) { Doors(moving); Clips.Step(dt, forward, placed ? 0 : turned); }
            for (int i = 0; i < Wheels.Count; i++) Wheels[i].localRotation = Quaternion.AngleAxis(_roll, _wheelAxis[i]) * _wheelLocal[i];
            if (Dead) Lamps();

            float yaw = Aim.HasValue ? WantedYaw(Aim.Value) : 0;
            float pitch = 0;
            if (Aim.HasValue)
            {
                Transform eye = Pitch.Count > 0 ? Pitch[0] : Turret ?? transform;
                Vector3 to = Aim.Value - eye.position;
                pitch = Mathf.Clamp(Mathf.Atan2(to.y, new Vector2(to.x, to.z).magnitude) * Mathf.Rad2Deg, -Entry.Rules.Down, Entry.Rules.Up);
            }
            // Back to the front only when he drives; a gun that has just fired stays where it is.
            // It also makes room for the hatch.
            bool room = !Aim.HasValue && !moving && HatchWaits && Entry.Rules.Behind(TurretYaw);
            if (Aim.HasValue || moving || Dead || room)
            {
                TurretYaw = Entry.Rules.Step(TurretYaw, yaw, (Aim.HasValue ? _turn : 120) * dt, HatchOpen == 0);
                _pitch = Mathf.MoveTowards(_pitch, pitch, 180 * dt);
            }
            _pitch = Entry.Rules.Pitch(_pitch, TurretYaw);
            if (Turret != null)
            {
                // While he aims, the turn that is in the clip itself is taken out again: the guns point at the target.
                _exact = Mathf.MoveTowards(_exact, Aim.HasValue ? 1 : 0, dt * 5);
                Quaternion now = Quaternion.Inverse(transform.rotation) * Turret.rotation;
                Vector3 front = now * Quaternion.Inverse(_turretRest) * Vector3.forward;
                float own = Mathf.Atan2(front.x, front.z) * Mathf.Rad2Deg;
                Turret.rotation = transform.rotation * Quaternion.Euler(0, TurretYaw - own * _exact, 0) * now;
                float tip = _kickers.Values.Sum(k => k.How.Kick * Blow(k));
                if (tip != 0) Turret.Rotate(transform.rotation * Quaternion.Euler(0, TurretYaw, 0) * Vector3.right, -tip, Space.World);
            }
            Vector3 right = transform.rotation * Quaternion.Euler(0, TurretYaw, 0) * Vector3.right;
            foreach (var part in Pitch) part.Rotate(right, -_pitch, Space.World);
            Kick(dt);
        }

        private void OnDestroy() => Clips?.Dispose();

        internal void Release(bool atOnce)
        {
            Clips?.Dispose();
            Clips = null;
            foreach (var r in _hidden) if (r != null) r.forceRenderingOff = false;
            if (_capsule != null) { _capsule.center = _capsuleCentre; _capsule.radius = _capsuleRadius; _capsule.height = _capsuleHeight; }
            var frame = Model != null ? Model.transform.parent.gameObject : null;
            if (atOnce) { if (frame != null) Object.DestroyImmediate(frame); Object.DestroyImmediate(this); }
            else { if (frame != null) Object.Destroy(frame); Object.Destroy(this); }
        }

        // Without a model: hull, four wheels, a turret and two barrels. The front is +Z.
        private static GameObject Box(Transform parent, Material vanilla)
        {
            var root = new GameObject("box");
            root.transform.SetParent(parent, false);
            Material Paint(Color colour)
            {
                var m = new Material(vanilla);
                foreach (string map in new[] { "_MainTex", "_BaseMap", "_BaseColorMap" }) if (m.HasProperty(map)) m.SetTexture(map, Texture2D.whiteTexture);
                foreach (string tint in new[] { "_Color", "_BaseColor" }) if (m.HasProperty(tint)) m.SetColor(tint, colour);
                return m;
            }
            Material green = Paint(new Color(0.30f, 0.36f, 0.24f)), dark = Paint(new Color(0.10f, 0.10f, 0.10f)), steel = Paint(new Color(0.35f, 0.35f, 0.38f));
            Transform Node(string name, Transform under, Vector3 at)
            {
                var t = new GameObject(name).transform;
                t.SetParent(under, false);
                t.localPosition = at;
                return t;
            }
            void Part(PrimitiveType shape, Transform under, Vector3 at, Vector3 size, Material paint, Vector3 turn = default)
            {
                var part = GameObject.CreatePrimitive(shape);
                Object.DestroyImmediate(part.GetComponent<Collider>());
                part.transform.SetParent(under, false);
                part.transform.localPosition = at;
                part.transform.localScale = size;
                part.transform.localRotation = Quaternion.Euler(turn);
                part.GetComponent<Renderer>().sharedMaterial = paint;
            }
            Transform hull = Node("hull", root.transform, Vector3.zero);
            Part(PrimitiveType.Cube, hull, new Vector3(0, 0.75f, 0), new Vector3(1.6f, 0.7f, 2.7f), green);
            Part(PrimitiveType.Cube, hull, new Vector3(0, 0.95f, 1.36f), new Vector3(1.2f, 0.25f, 0.06f), steel); // shows where the front is
            foreach (float x in new[] { -0.9f, 0.9f })
                foreach (float z in new[] { -0.9f, 0.9f })
                {
                    Transform wheel = Node($"wheel_{(z > 0 ? "F" : "R")}{(x < 0 ? "L" : "R")}", hull, new Vector3(x, 0.38f, z));
                    Part(PrimitiveType.Cylinder, wheel, Vector3.zero, new Vector3(0.76f, 0.13f, 0.76f), dark, new Vector3(0, 0, 90));
                    Part(PrimitiveType.Cube, wheel, new Vector3(x < 0 ? -0.14f : 0.14f, 0, 0), new Vector3(0.03f, 0.12f, 0.6f), steel); // a spoke, or nobody sees it turn
                }
            Transform turret = Node("turret", hull, new Vector3(0, 1.1f, 0));
            Part(PrimitiveType.Cube, turret, new Vector3(0, 0.18f, 0), new Vector3(0.9f, 0.36f, 1.0f), steel);
            Transform mount = Node("mount", turret, new Vector3(0, 0.2f, 0.4f));
            Part(PrimitiveType.Cylinder, mount, new Vector3(0, 0, 0.6f), new Vector3(0.14f, 0.6f, 0.14f), dark, new Vector3(90, 0, 0));
            Part(PrimitiveType.Cylinder, mount, new Vector3(0.28f, 0, 0.35f), new Vector3(0.06f, 0.35f, 0.06f), dark, new Vector3(90, 0, 0));
            Node("muzzle_main", mount, new Vector3(0, 0, 1.22f));
            Node("muzzle_mg", mount, new Vector3(0.28f, 0, 0.72f));
            return root;
        }
    }
}
