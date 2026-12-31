using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using Artitas.Utils;
using Common.Boards;
using Common.Boards.System;
using Common.Cameras;
using Common.Components;
using Common.RPG;
using UnityEngine;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Components.Item;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Abilities;
using Xenonauts.GroundCombat.Abilities.Shoot;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Events;
using Xenonauts.GroundCombat.Scripts;
using Xenonauts.GroundCombat.Utils;
using static XoAutoTest.Commands;

namespace XoAutoTest
{
    /// <summary>Weapons: put one into a hand, shoot it the way a click does, measure what it did, look at it from close by.</summary>
    internal static class Shots
    {
        internal sealed class Shot
        {
            public Entity Who, Target, Gun; public string Mode; public float Cost;
            public float TuBefore, TuAfter, HpBefore, HpAfter, SupBefore, SupAfter; public int AmmoBefore, AmmoAfter;
            public bool Started, Finished, Done; public string Refused;
            public int Total, Ended, Hits; public float EndedAt;
            public bool AllEnded => Finished && Ended >= Total;
        }
        internal static Shot Last;
        internal static string Reason;   // last "this is not possible" message of the game
        private static Shot Fired() => Last != null && Last.Done && Last.Refused == null ? Last : throw new UsageException("no finished shot before this" + (Last?.Refused != null ? ", it was refused: " + Last.Refused : ""));

        internal static void Reset() { Last = null; Reason = null; Refusal = null; Closeup.Off(); }

        internal static void Register()
        {
            Commands.Register("arm", "UNIT <weapon> [clip=<ammo>] new weapon with a full clip into the main hand, both hands emptied before", (w, a) =>
                Arm(w, Tac.Unit(w, Arg(a, 0)), Arg(a, 1), a.FirstOrDefault(x => x.StartsWith("clip="))?.Substring(5)));
            Commands.Register("tryfire", "UNIT TARGET [\"mode name\"] [timeout] like the step `fire`, but a refusal is no failure", (w, a) => throw new UsageException("tryfire works only as a line of a script"));
            Commands.Register("throw", "UNIT <item regex> TILE he throws it there at the player's cost, as a click on the ground does (may scatter)", (w, a) => { if (!Throw(w, a)) throw new UsageException(Refusal); });
            Commands.Register("trythrow", "UNIT <item regex> TILE the same, a refusal is no failure", (w, a) => Throw(w, a));
            RegisterCheck("refused?", "the game refused the last throw/trythrow", (w, a) => { if (Refusal != null) L.Info("CHECK", Refusal); return Refusal != null; });
            Commands.Register("closeup", "UNIT | off camera close to the unit's weapon, from the side", (w, a) => { if (Arg(a, 0) == "off") Closeup.Off(); else Closeup.On(w, Tac.Unit(w, a[0])); });

            RegisterCheck("fired?", "the last fire/tryfire was accepted and ended", (w, a) => Last != null && Last.Done && Last.Refused == null);
            RegisterCheck("firecost?", "<op> <n> TU spent by the last shot", (w, a) => Compare(Fired().TuBefore - Fired().TuAfter, a, 0));
            RegisterCheck("ammoused?", "<op> <n> rounds used by the last shot", (w, a) => Compare(Fired().AmmoBefore - Fired().AmmoAfter, a, 0));
            RegisterCheck("ammo?", "UNIT <op> <n> rounds in the weapon in hand", (w, a) => Compare(Rounds(InHand(Tac.Unit(w, Arg(a, 0)))), a, 1));
            RegisterCheck("bullets?", "<op> <n> bullets of the last shot whose flight ended", (w, a) => Compare(Fired().Ended, a, 0));
            RegisterCheck("suppressed?", "<op> <n> suppression the target gained by the last shot", (w, a) => Compare(Fired().SupAfter - Fired().SupBefore, a, 0));
            RegisterCheck("suppression?", "UNIT <op> <n> suppression now", (w, a) => Compare(Suppression(Tac.Unit(w, Arg(a, 0))), a, 1));
            RegisterCheck("model?", "UNIT <regex> the item in hand is drawn by this prefab: meshes, materials, no error shader", (w, a) => Model(Tac.Unit(w, Arg(a, 0)), Arg(a, 1)));
        }

        internal static Entity InHand(Entity u) => (u.HasActiveItem() ? u.ActiveItem().Value : u.HasMainHand() ? u.MainHand().Value : null) ?? throw new UsageException(Tac.Describe(u) + " holds nothing");
        /// <summary>The game may delete an empty clip: no clip = 0 rounds.</summary>
        private static int Rounds(Entity gun) { Entity c = gun.HasLoadedAmmo() ? gun.LoadedAmmo().Value : null; return c != null && c.HasShots() ? Mathf.RoundToInt(c.Shots().Value) : 0; }
        private static float Suppression(Entity u) => u.HasSuppression() ? u.Suppression().Value : 0;
        private static float Hp(Entity u) => u.HasHitPoints() ? u.HitPoints().Value : 0;
        private static float Tu(Entity u) => u.HasTimeUnits() ? u.TimeUnits().Value : 0;

        // ---- shooting
        internal static void Order(World w, Entity who, Entity target, string mode)
        {
            Entity gun = InHand(who);
            if (!gun.HasAbilities()) throw new UsageException(Tac.ItemText(gun) + " cannot shoot");
            var all = gun.Abilities().value; string key;
            if (mode == null) key = gun.HasSelectedAbility() ? gun.SelectedAbility().value : all.Keys.First();
            else
            {
                var re = Rx(mode);
                key = all.Where(k => string.Equals(k.Value.Definition.Name, mode, StringComparison.OrdinalIgnoreCase)).Select(k => k.Key).FirstOrDefault() ?? all.Where(k => re.IsMatch(k.Value.Definition.Name)).Select(k => k.Key).FirstOrDefault()
                    ?? throw new UsageException(Tac.ItemText(gun) + " has no mode '" + mode + "', only " + string.Join(", ", all.Values.Select(v => v.Definition.Name)));
            }
            Reason = null;
            var c = FirearmConflict.Generate(who, target, gun, key);
            c.Compute();
            Last = new Shot { Who = who, Target = target, Gun = gun, Mode = all[key].Definition.Name, Cost = c.TimeUnits, TuBefore = Tu(who), HpBefore = Hp(target), SupBefore = Suppression(target), AmmoBefore = Rounds(gun), EndedAt = Time.realtimeSinceStartup };
            if (!new ReadyConflictCommand(c, true).Execute()) Last.Refused = "the game refuses the shot (" + Last.Mode + ", " + c.TimeUnits + " of " + Last.TuBefore + " TU, " + Last.AmmoBefore + " rounds" + (string.IsNullOrEmpty(c.LastErrorMessage) ? "" : ", " + c.LastErrorMessage) + ")";
        }

        internal static string Refusal;
        private static bool Throw(World w, string[] a)
        {
            Entity u = Tac.Unit(w, Arg(a, 0)); var re = Rx(Arg(a, 1)); Address at = Tac.Tile(w, Arg(a, 2));
            Entity item = u.InventorySlots().GetInventory().FirstOrDefault(i => i != null && i.HasAbilities() && re.IsMatch(Tac.TemplatePath(i) ?? "")) ?? throw new UsageException(Tac.Describe(u) + " has no " + a[1]);
            // the target of a throw is the floor of the tile (ThrowingConflict.ResolveTarget)
            Entity floor = Tac.Board(w).GetSlot(at).GetEntities(e => e.HasTaxonomy() && e.Taxonomy().IsA(GroundCombatConstants.TaxonomyConstants.FLOOR)).FirstOrDefault() ?? throw new UsageException("no floor at " + Tac.Str(at));
            string key = item.HasSelectedAbility() ? item.SelectedAbility().value : item.Abilities().value.Keys.First();
            Reason = null; Refusal = null;
            var c = ThrowingConflict.Generate(u, floor, item, key); c.SetTarget(floor, at); c.Compute();
            float tu = Tu(u);
            if (!new ReadyConflictCommand(c, true).Execute()) Refusal = "the game refuses the throw (" + c.TimeUnits + " of " + tu + " TU, in range " + c.TargetIsWithinRange + ")" + (Reason != null ? ": " + Reason : "") + (string.IsNullOrEmpty(c.LastErrorMessage) ? "" : ", " + c.LastErrorMessage);
            L.Info("TACTICAL", Refusal ?? Tac.Describe(u) + " throws " + Tac.ItemText(item) + " at " + Tac.Str(at) + ", " + c.TrueChanceToHit.ToString("0") + "% to land there");
            return Refusal == null;
        }

        internal static void End()
        {
            var s = Last; s.TuAfter = Tu(s.Who); s.AmmoAfter = Rounds(s.Gun); s.HpAfter = Hp(s.Target); s.SupAfter = Suppression(s.Target); s.Done = true;
            if (s.Refused != null) { if (Reason != null) s.Refused += ": " + Reason; L.Info("SHOT", Tac.Describe(s.Who) + " " + s.Refused); return; }
            L.Info("SHOT", Tac.Describe(s.Who) + " " + Tac.ItemText(s.Gun) + " \"" + s.Mode + "\" at " + Tac.Describe(s.Target) + ": " + (s.TuBefore - s.TuAfter) + " TU (shown " + s.Cost + "), " + (s.AmmoBefore - s.AmmoAfter) + " rounds, bullets "
                + s.Hits + " hit " + (s.Ended - s.Hits) + " missed of " + s.Total + ", target HP " + s.HpBefore + " -> " + s.HpAfter + ", suppression " + s.SupBefore + " -> " + s.SupAfter);
        }

        private static bool Mine(BaseConflict c) => Last != null && !Last.Done && c != null && c.Attacker == Last.Who;
        internal static void Start(ShotSequenceStartReport r) { if (Mine(r.Conflict)) { Last.Started = true; Last.EndedAt = Time.realtimeSinceStartup; } }
        internal static void Finish(ShotSequenceFinishedReport r) { if (Mine(r.Conflict)) { Last.Started = Last.Finished = true; Last.Total += r.Sequence.Sum(s => s.projectiles.Count); Last.EndedAt = Time.realtimeSinceStartup; } }
        internal static void Landed(BaseConflict c, bool hit, Entity what) { if (!Mine(c)) return; Last.Ended++; if (hit && what == Last.Target) Last.Hits++; Last.EndedAt = Time.realtimeSinceStartup; }

        // ---- arming
        private static bool Built(Entity item) => item.HasGCItemMeta() && item.GCItemMeta().Integrated();
        private static void Arm(World w, Entity u, string weapon, string clip)
        {
            var gunRef = Gear.ItemTemplate(weapon, "weapon"); var clipRef = clip == null ? null : Gear.ItemTemplate(clip, "ammo");
            var body = u.HasGameObject() ? u.GameObject().value.GetComponent<AActorDataBehaviour>() : null;
            if (body == null) throw new UsageException(Tac.Describe(u) + " has no body to hold a weapon");
            Entity gun = Gear.Make(w, gunRef), later = null;
            try
            {
                Entity ammoSlot = Gear.SlotOrNull(gun, FirearmSlots.Ammo());
                if (clipRef != null)
                {
                    Entity c = Gear.Make(w, clipRef);
                    if (!gun.IsAmmoCompatible(c)) { c.Delete(); throw new UsageException(weapon + " does not take " + clip); }
                    if (ammoSlot == null) { c.Delete(); throw new UsageException(weapon + " has no place for a clip"); }
                    // a machine's weapon asks its carrier who may hold it, also for the magazine, and has none yet; the right kind of magazine was checked above
                    if (Built(gun)) Gear.Put(w, ammoSlot, c);
                    else
                        try { Gear.Add(w, ammoSlot, c); }
                        catch (Exception x) when (x.Message.Contains("CarrierLink"))
                        {
                            later = c; L.Info("TACTICAL", "the magazine of " + weapon + " asks who carries the gun: loaded after it is in the hand");
                        }
                    if (later == null) gun.LinkToLoadedAmmo(c);
                }
                else if (ammoSlot != null && !gun.HasLoadedAmmo()) throw new UsageException(weapon + " is empty, give clip=<ammo>");
            }
            catch { gun.Delete(); throw; }
            Entity main = Gear.Slot(u, CombatantSlots.Primary());
            Gear.Check(w, main, gun);
            SwitchItemAct.UnequipItemSet(u, body, EquipSet.GetCurrentEquipSet(u));
            foreach (var slot in new[] { main, Gear.SlotOrNull(u, CombatantSlots.Secondary()) })
                if (slot != null) foreach (var old in slot.GetContentsOfInventorySlot()) if (!Built(old) || Built(gun)) Gear.Drop(w, slot, old);   // a machine's gun is part of it: only another such gun takes its place
            try { Gear.Add(w, main, gun); } catch { SwitchItemAct.AutoEquip(u, body); throw; }
            if (later != null) { Gear.Add(w, Gear.Slot(gun, FirearmSlots.Ammo()), later); gun.LinkToLoadedAmmo(later); }
            SwitchItemAct.AutoEquip(u, body);
            w.HandleEvent(new SwitchedItemReport(u, gun));
            if (InHand(u) != gun) throw new UsageException("he holds " + Tac.ItemText(InHand(u)) + " instead");
            L.Info("TACTICAL", Tac.Describe(u) + " holds " + Tac.ItemText(gun) + ", " + Rounds(gun) + " rounds, modes: " + string.Join(", ", gun.HasAbilities() ? gun.Abilities().value.Values.Select(v => v.Definition.Name) : new string[0]));
        }

        private static bool Model(Entity u, string rx)
        {
            Entity i = InHand(u); string path = "?";
            try { path = i.Prototype().value.ToString(); } catch { }
            GameObject go = i.HasGameObject() ? i.GameObject().value : null;
            if (go == null) { L.Info("MODEL", Tac.ItemText(i) + " has no model, prefab " + path); return false; }
            var bad = new List<string>(); int n = 0;
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                if (!(r is MeshRenderer) && !(r is SkinnedMeshRenderer)) continue;
                n++;
                var m = r is SkinnedMeshRenderer s ? s.sharedMesh : r.GetComponent<MeshFilter>()?.sharedMesh;
                if (m == null || m.vertexCount == 0) bad.Add(r.name + " has no mesh");
                if (r.sharedMaterials.Length == 0) bad.Add(r.name + " has no material");
                foreach (var x in r.sharedMaterials) if (x == null) bad.Add(r.name + " misses a material"); else if (x.shader == null || x.shader.name == "Hidden/InternalErrorShader") bad.Add(r.name + " is pink (" + x.name + ")");
            }
            if (n == 0) bad.Add("nothing to draw");
            bool fits = Rx(rx).IsMatch(path) || Rx(rx).IsMatch(go.name);
            if (!fits) bad.Add("another prefab");
            L.Info("MODEL", go.name + " from " + path + ", " + n + " renderer(s)" + (bad.Count == 0 ? ", fine" : ": " + string.Join("; ", bad.Distinct().Take(8))));
            return bad.Count == 0;
        }
    }

    /// <summary>Camera beside one unit. Applied every frame after the game moved its camera; off puts everything back.</summary>
    internal static class Closeup
    {
        internal static Entity Unit { get; private set; }
        internal static Vector3 Pivot { get; private set; }
        private static Transform _arm; private static Vector3 _pos; private static Quaternion _rot;
        private static readonly List<(Camera c, float size, float near, float far)> _cams = new List<(Camera, float, float, float)>();

        internal static void On(World w, Entity u)
        {
            Off();
            Entity cam = w.FindTagged<ActiveCameraTag>(); var root = cam != null && cam.HasGameObject() ? cam.GameObject().value : null;
            var first = root == null ? null : root.GetComponentInChildren<Camera>();
            if (first == null || first.transform.parent == null) throw new UsageException("no game camera");
            Tac.Focus(w, u);
            _arm = first.transform.parent; _pos = _arm.localPosition; _rot = _arm.localRotation;
            foreach (var c in root.GetComponentsInChildren<Camera>()) _cams.Add((c, c.orthographicSize, c.nearClipPlane, c.farClipPlane));
            Unit = u;
        }

        internal static void Off()
        {
            Unit = null;
            if (_arm != null) { _arm.localPosition = _pos; _arm.localRotation = _rot; }
            foreach (var k in _cams) if (k.c != null) { k.c.orthographicSize = k.size; k.c.nearClipPlane = k.near; k.c.farClipPlane = k.far; }
            _cams.Clear(); _arm = null;
        }

        /// <summary>From Host.LateUpdate.</summary>
        internal static void Tick()
        {
            if (Unit == null) return;
            if (_arm == null || !Unit.IsAlive() || !Unit.HasGameObject() || Unit.GameObject().value == null) { Off(); return; }
            var body = Unit.GameObject().value.transform; Bounds b = default; bool any = false;
            Entity gun = Unit.HasActiveItem() ? Unit.ActiveItem().Value : null;
            if (gun != null && gun.HasGameObject() && gun.GameObject().value != null)
                foreach (var r in gun.GameObject().value.GetComponentsInChildren<Renderer>())
                    if (r is MeshRenderer || r is SkinnedMeshRenderer) { if (any) b.Encapsulate(r.bounds); else { b = r.bounds; any = true; } }
            if (!any) b = new Bounds(body.position + Vector3.up, Vector3.one * 1.6f);
            Pivot = b.center; float size = Mathf.Max(0.2f, b.extents.magnitude * 1.35f);
            Vector3 dir = Quaternion.AngleAxis(65, Vector3.up) * body.forward; dir.y = 0; dir = (dir.normalized + Vector3.up * 0.27f).normalized;
            const float FAR = 20;
            _arm.position = Pivot + dir * FAR; _arm.LookAt(Pivot);
            foreach (var k in _cams)
            {
                if (k.c == null) continue;
                float d = Vector3.Distance(k.c.transform.position, Pivot);
                if (!k.c.orthographic) { d = size / Mathf.Tan(k.c.fieldOfView * 0.5f * Mathf.Deg2Rad); _arm.position = Pivot + dir * d; }
                k.c.orthographicSize = size;
                // cut away what stands between us and him
                k.c.nearClipPlane = Mathf.Max(0.05f, d - 1.5f); k.c.farClipPlane = d + 60;
            }
        }
    }
}
