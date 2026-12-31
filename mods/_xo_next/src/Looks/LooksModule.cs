using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Artitas;
using Artitas.Events;
using Artitas.Systems;
using Artitas.Utils;
using Common;
using Common.Assets;
using Common.Boards.System;
using Common.Components;
using Common.Content;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.Systems;
using Common.Taxonomies;
using Common.Util;
using HarmonyLib;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common;
using Xenonauts.Common.Components.Item;
using Xenonauts.Common.Systems;
using Xenonauts.GroundCombat;
using Xenonauts.GroundCombat.Assets.Identifiers;
using Xenonauts.GroundCombat.Components;
using Xenonauts.GroundCombat.Components.Groups;
using Xenonauts.GroundCombat.Scripts;
using Xenonauts.GroundCombat.Systems;
using Object = UnityEngine.Object;

namespace XoOverhaul.Looks
{
    // Our own looks, driven by looks.json. Three kinds: an armour that keeps its vanilla ArmorID gets other textures and is
    // found by its template; an armour with an ArmorID of ours gets the prefab of its base armour and our meshes on it, or
    // the prefab of quite another vanilla unit (the combat droid is a vehicle to the game and looks like an Andron).
    // Guns on a vanilla prefab get other textures too, found by the template of the gun.
    internal sealed class LooksModule : IModule, IFallback
    {
        internal static LooksConfig Config;

        public string Blocker(ContentPackState pack) => null;

        // All or nothing: without the first patch an actor with an ArmorID of ours is the pink placeholder. If anything
        // throws here, the shell removes the patches and calls Fallback.
        public string Start(string modPath, Harmony harmony)
        {
            Config = Read(modPath);
            if (Config.Looks.Count + Config.Guns.Count == 0) return "no looks listed, nothing patched";
            if (Config.Guns.Count > 0)
            {
                harmony.Patch(Method(typeof(SwitchItemAct), "InstantiateWeaponGameObject"), postfix: new HarmonyMethod(typeof(LooksHooks), nameof(LooksHooks.HeldGunPostfix)));
                harmony.Patch(Method(typeof(ItemContainerDataBehaviour), "Setup"), postfix: new HarmonyMethod(typeof(LooksHooks), nameof(LooksHooks.GroundPostfix)));
            }
            if (Config.Looks.Any(l => l.Prefab == null && l.Textures.Count > 0)) harmony.Patch(Method(typeof(SwitchItemAct), "EquipItemSet"), postfix: new HarmonyMethod(typeof(LooksHooks), nameof(LooksHooks.EquippedPostfix)));
            if (Config.Bodies.Count > 0) harmony.Patch(Method(typeof(ActorPrototypeKey), "ResolveKeyToAsset"), prefix: new HarmonyMethod(typeof(LooksHooks), nameof(LooksHooks.ResolvePrefix)));
            if (Config.Looks.Any(l => l.Corpse != null)) harmony.Patch(Method(typeof(GCInventorySystem), "CreateBodyItemFromStatus"), postfix: new HarmonyMethod(typeof(LooksHooks), nameof(LooksHooks.CorpsePostfix)));
            harmony.Patch(Method(typeof(PrototypeGameObjectSystem), "ReturnGameObjectToPool"), prefix: new HarmonyMethod(typeof(LooksHooks), nameof(LooksHooks.ReturnPrefix)));
            return $"{Config.Guns.Count} guns, {Config.Looks.Count} looks: {string.Join(", ", Config.Looks.Select(l => Path.GetFileName(l.Template) + (l.Armour == null ? "" : " on " + (l.Body ?? l.Base))))}";
        }

        private static System.Reflection.MethodInfo Method(Type type, string name) =>
            AccessTools.DeclaredMethod(type, name) ?? throw new MissingMethodException(type.FullName, name);

        private static LooksConfig Read(string modPath) => LooksConfig.Load(Path.Combine(modPath, "assembly", "common", "looks.json"));

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world)
        {
            if (section == IContentPackLifecycle.Section.GroundCombat && Config.Looks.Count + Config.Guns.Count > 0) world.RegisterSystem<LooksSystem>();
        }

        // Module off or broken: armours with an ArmorID of ours wear the vanilla one. Every time, because content may be unloaded.
        public void Fallback(string modPath, IContentPackLifecycle.Section section)
        {
            if (section != IContentPackLifecycle.Section.Strategy && section != IContentPackLifecycle.Section.GroundCombat) return;
            foreach (var look in Read(modPath).Bodies)
            {
                // Each for itself: a mission loads only the armours somebody wears.
                try { Overhaul.IfLoaded(look.Template)?.Add(new ArmorIdentifierComponent { value = look.Base }); }
                catch (Exception e) { Overhaul.ErrorOnce("looks.Fallback " + look.Template, e); }
            }
        }

        public void Stop() => Config = null;
    }

    // The switch for `scale` and `scaleHeld` of looks without a mesh of our own. The work is done in LooksSystem.
    internal sealed class ScaleModule : IModule
    {
        internal static bool Running;

        public string Blocker(ContentPackState pack) => null;
        public string Start(string modPath, Harmony harmony) { Running = true; return "used by looks"; }
        public void OnWorldCreate(IContentPackLifecycle.Section section, World world) { }
        public void Stop() => Running = false;
    }

    internal static class LooksHooks
    {
        // The key is species/group/ArmorID[_modules]^biome^gender. For our meshes only the ArmorID is exchanged, so modules
        // and gender still pick the right vanilla prefab. For a body of another species the whole path is.
        public static void ResolvePrefix(ref string constructedKey)
        {
            try { if (constructedKey != null) constructedKey = LooksModule.Config.ToVanilla(constructedKey); }
            catch (Exception e) { Overhaul.ErrorOnce("looks.Resolve", e); }
        }

        // The game picks the picture of a dead or stunned body by species and ArmorID. A unit that shares its ArmorID with a
        // vanilla one gets its own here, afterwards, so that vanilla's is already there if ours is missing.
        public static void CorpsePostfix(Entity actor, Optional<Entity> __result)
        {
            try
            {
                if (!__result.IsSet) return;
                var armour = actor.GetInventoryOfSlot(CombatantSlots.Armour()).FirstOrDefault();
                string id = armour != null && armour.HasArmorIdentifier() ? armour.ArmorIdentifier().value : null;
                var look = id == null ? null : LooksModule.Config?.Find(id, LooksSystem.PathOf(armour));
                if (look?.Corpse == null) return;
                var key = LookupKeys<BodyItemPortraitKey>.INSTANCE;
                string name = LooksConfig.CorpseKey(key.Construct(actor, armour).Key, id, look.Corpse);
                if (name == null) return;
                var picture = key.Directory.Value.GetExactWithFallbackWithSeparator(name);
                // The search also accepts a "default" file, which is no picture of ours.
                if (picture != null && picture.Descriptor.AsAssetDescriptor().GetFileNameWithoutExtension().Split('^')[2] == look.Corpse) __result.Value.AddPortrait(picture);
                else Overhaul.ErrorOnce("looks.Corpse " + look.Template, new FileNotFoundException(name + " is not in the mod, vanilla picture used"));
            }
            catch (Exception e) { Overhaul.ErrorOnce("looks.Corpse", e); }
        }

        // The game makes a new object from the prefab whenever a gun is taken in hand (also at mission start and after a
        // load) or lies on the ground, and destroys it afterwards. Only that object is painted, never the prefab.
        public static void HeldGunPostfix(Entity item, WeaponDataBehaviour __result)
        {
            try { if (__result != null) LooksSystem.PaintGun(item, __result.gameObject); }
            catch (Exception e) { Overhaul.ErrorOnce("looks.HeldGun", e); }
        }

        // Every swap, pick up and inventory move destroys what a unit holds and makes new objects for both hands. A tank's
        // turret gets its paint from the look of the tank, so it is painted again here, in the same frame.
        public static void EquippedPostfix(Entity actor)
        {
            try { LooksSystem.Redress(actor); }
            catch (Exception e) { Overhaul.ErrorOnce("looks.Equipped", e); }
        }

        // Runs again whenever something on the tile changes. Guns painted before are left alone.
        public static void GroundPostfix(Dictionary<Entity, GameObject> ____itemObjects)
        {
            try { foreach (var i in ____itemObjects) if (i.Value != null) LooksSystem.PaintGun(i.Key, i.Value); }
            catch (Exception e) { Overhaul.ErrorOnce("looks.GroundGun", e); }
        }

        // The game does not pool combatants (GCParameters.GeneratePrototype leaves pool = false). If that ever changes,
        // a vanilla unit must not get our look.
        public static void ReturnPrefix(GameObjectComponent gameObjectComponent)
        {
            try
            {
                var view = gameObjectComponent?.value == null ? null : gameObjectComponent.value.GetComponent<LookView>();
                if (view != null) LooksSystem.TakeOff(view);
            }
            catch (Exception e) { Overhaul.ErrorOnce("looks.Return", e); }
        }
    }

    // Dresses every actor soon after its GameObject appears: at mission start, as a reinforcement, or when a save made
    // in a mission is loaded. Not at once, because a new actor gets its armour only after its GameObject.
    public class LooksSystem : EventSystem
    {
        private const int PATIENCE = 600; // frames to wait for armour; some actors have none

        private static readonly AccessTools.FieldRef<VisibilityBehaviour, HashSet<Renderer>> ActiveRenderers =
            AccessTools.FieldRefAccess<VisibilityBehaviour, HashSet<Renderer>>("activeRenderers");
        private static readonly HashSet<string> Reported = new HashSet<string>();
        private static readonly Dictionary<string, Material> Paint = new Dictionary<string, Material>();

        private static readonly HashSet<string> BrokenGuns = new HashSet<string>(); // not tried again in this mission

        private readonly Dictionary<Entity, int> _waiting = new Dictionary<Entity, int>();

        public override void OnInitialize()
        {
            base.OnInitialize();
            foreach (var m in Paint.Values) if (m != null) Object.Destroy(m); // of the mission before
            Paint.Clear();
            BrokenGuns.Clear();
            World.RegisterFamily(Matcher.All<CombatantsGroup, GameObjectComponent>())
                .EntityAdd((Entity e) => _waiting[e] = 0)
                .ComponentAdd<GameObjectComponent>((Entity e) => _waiting[e] = 0);
            // The shell of a drone is an item in its hand and may appear after the body.
            World.RegisterFamily(Matcher.All<OffHolderLink, GameObjectComponent>()).EntityAdd((Entity e) => { if (e.OffHolder()?.Value != null) _waiting[e.OffHolder().Value] = 0; });
        }

        [Subscriber]
        public void OnFrame(DeltaTimeEvent report)
        {
            if (_waiting.Count == 0) return;
            foreach (var actor in _waiting.Keys.ToList())
            {
                try
                {
                    if (!Dress(actor) && ++_waiting[actor] < PATIENCE) continue;
                }
                catch (Exception e) { Overhaul.ErrorOnce("looks.Dress", e); }
                _waiting.Remove(actor);
            }
        }

        internal static string PathOf(Entity armour) => ItemRequestSystem.Util.GetItemReference(armour)?.GetAssetDescriptor()?.GetRelativePath();

        // For a unit that wears its look already. One that does not is still waiting, and is dressed with all it holds.
        internal static void Redress(Entity actor)
        {
            var go = actor.HasGameObject() ? actor.GameObject().value : null;
            if (go != null && go.GetComponent<LookView>() != null) Dress(actor);
        }

        // false: not ready yet
        private static bool Dress(Entity actor)
        {
            if (!actor.IsAlive()) return true;
            var go = actor.HasGameObject() ? actor.GameObject().value : null;
            var armour = actor.HasInventorySlots() ? actor.GetInventoryOfSlot(CombatantSlots.Armour()).FirstOrDefault() : null;
            if (go == null || armour == null) return false;
            var look = LooksModule.Config?.Find(armour.HasArmorIdentifier() ? armour.ArmorIdentifier().value : null,
                PathOf(armour));
            bool sized = look != null && look.Prefab == null && look.Scale != 1f && ScaleModule.Running;
            if (look == null || look.Prefab == null && look.Textures.Count == 0 && !sized || look.Prefab != null && go.GetComponent<LookView>() != null) return true;

            string problem = null;
            try
            {
                if (look.Prefab != null) PutOnSkin(actor, go, look, out problem);
                else if (look.Textures.Count > 0)
                {
                    bool uncloaked = PaintUncloaked(go, look);
                    SkinBinder.Repaint(go, Held(actor), (name, vanilla) => PaintFor(look, name, vanilla), out problem);
                    if (uncloaked) problem = null; // cloaked now, so there was nothing to paint; the paint comes when he uncloaks
                }
            }
            catch (Exception e) { problem = e.GetType().Name + ": " + e.Message; }
            // Also without the paint.
            try { if (sized) Resize(go, look.Scale, look.ScaleHeld); }
            catch (Exception e) { problem = (problem == null ? "" : problem + "; ") + e.GetType().Name + ": " + e.Message; }
            Report(look, problem);
            return true;
        }

        // A cloak takes the body's material away and, when it ends, puts back the one it was given in the prefab. This unit's cloak gets ours.
        // True if one of them was exchanged.
        private static bool PaintUncloaked(GameObject go, Look look)
        {
            var cloak = go.GetComponent<AnimateCloakingFieldBehaviour>();
            bool any = false;
            for (int i = 0; cloak?.Swap != null && i < cloak.Swap.Count; i++)
            {
                var swap = cloak.Swap[i];
                var ours = swap.Y == null ? null : PaintFor(look, swap.Y.name, swap.Y);
                if (ours == null) continue;
                swap.Y = ours;
                cloak.Swap[i] = swap;
                any = true;
            }
            return any;
        }

        private static void Report(Look look, string problem)
        {
            if (problem != null && Reported.Add(look.Template + problem))
                Overhaul.Log.Error($"[xo] looks: {look.Template} keeps the vanilla look: {problem}");
        }

        // Our materials are named xo_..., so a unit's look never paints over a gun's.
        internal static void PaintGun(Entity gun, GameObject go)
        {
            var config = LooksModule.Config;
            if (config == null || config.Guns.Count == 0 || go.GetComponent<LookView>() != null) return;
            // A destroyed gun is the game's placeholder: nothing to paint, and no reason to give up on its type.
            if (gun.HasDamageState() && gun.DamageState().IsInState(DamageStateComponent.DESTROYED)) return;
            var look = config.FindGun(PathOf(gun));
            if (look == null || BrokenGuns.Contains(look.Template)) return;
            string problem;
            try { SkinBinder.Repaint(go, new GameObject[0], (name, vanilla) => PaintFor(look, name, vanilla), out problem); }
            catch (Exception e) { problem = e.GetType().Name + ": " + e.Message; }
            if (problem != null) BrokenGuns.Add(look.Template);
            Report(look, problem);
        }

        private static IEnumerable<GameObject> Held(Entity actor) =>
            new[] { actor.MainHand()?.Value, actor.OffHand()?.Value }.Where(i => i != null && i.IsAlive() && i.HasGameObject()).Select(i => i.GameObject().value).Where(o => o != null).ToList();

        private static IEnumerable<Transform> Palms(GameObject go)
        {
            var data = go.GetComponent<AActorDataBehaviour>();
            return data == null ? null : new[] { data.leftPalm, data.rightPalm }.Where(p => p != null).Select(p => p.transform);
        }

        // Turrets and the shell of a drone hang on a palm like a gun.
        private static Func<Transform, bool> KeepsItsSize(bool heldGrows) => heldGrows ? null : (Func<Transform, bool>)(t => t.GetComponent<WeaponDataBehaviour>() != null);

        internal static void Resize(GameObject go, float scale, bool heldGrows) => SkinSize.Resize(go, scale, Palms(go), KeepsItsSize(heldGrows));

        private static void PutOnSkin(Entity actor, GameObject go, Look look, out string problem)
        {
            var view = SkinBinder.Bind(go, Load<GameObject>(look.Prefab), look.RootBone, look.Scale, Palms(go), KeepsItsSize(look.ScaleHeld), out problem);
            if (view == null) return;
            // Fog of war shows and hides exactly the renderers in this set.
            var visibility = go.GetComponent<VisibilityBehaviour>();
            if (visibility != null)
            {
                ActiveRenderers(visibility).UnionWith(view.Renderers);
                foreach (var r in view.Renderers) r.enabled = visibility.IsVisible;
            }
            // Both filters remember the renderers of a unit.
            foreach (var filter in Object.FindObjectsOfType<OutlineFilter>()) filter.RefreshEntityRenderers(actor);
            foreach (var filter in Object.FindObjectsOfType<HighlightFilter>()) filter.RefreshEntityRenderers(actor);
        }

        internal static void TakeOff(LookView view)
        {
            var visibility = view.GetComponent<VisibilityBehaviour>();
            if (visibility != null) ActiveRenderers(visibility).ExceptWith(view.Renderers);
            view.Release();
        }

        // One copy of the vanilla material per look and mission, shared by everybody who wears it.
        private static Material PaintFor(Look look, string name, Material vanilla)
        {
            if (!look.Textures.TryGetValue(name, out var textures)) return null;
            string key = look.Template + "/" + name;
            if (Paint.TryGetValue(key, out var ours) && ours != null) return ours;
            var loaded = textures.ToDictionary(t => t.Key, t => Load<Texture2D>(t.Value));
            foreach (var property in loaded.Keys)
                if (!vanilla.HasProperty(property)) throw new FormatException($"material {name} has no property {property}");
            ours = new Material(vanilla) { name = "xo_" + name };
            foreach (var t in loaded) ours.SetTexture(t.Key, t.Value);
            return Paint[key] = ours;
        }

        private static T Load<T>(string path) where T : Object
        {
            var asset = AssetReference.Asset<T>(path, GameScreens.GroundCombat, ruleOverride: LoadingRule.Lazy);
            if (!asset.Exists()) throw new FileNotFoundException(path + " is not in the mod");
            var value = asset.Get();
            return value != null ? value : throw new FileNotFoundException(path + " could not be loaded");
        }
    }
}
