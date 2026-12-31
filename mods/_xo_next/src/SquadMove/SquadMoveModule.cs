using System;
using System.IO;
using System.Linq;
using Artitas;
using Common;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.Input;
using Common.Input.DataStructures;
using Common.InputHandling;
using Common.Screens;
using Common.Taxonomies;
using Common.UI.Unity;
using FullSerializer;
using HarmonyLib;
using UnityEngine;
using UnityEngine.EventSystems;
using Xenonauts;
using Xenonauts.Common.Settings;
using Xenonauts.GroundCombat.UI;

namespace XoOverhaul.SquadMove
{
    // Slice 11, part A: several soldiers go with one click, each to his own tile. Only the player's own orders are given, by the game's own
    // command; no value is changed and nothing is saved.
    internal sealed class SquadMoveModule : IModule
    {
        internal static bool Running { get; private set; }

        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            harmony.Patch(AccessTools.DeclaredMethod(typeof(GHIToggle), nameof(GHIToggle.OnPointerClick)) ?? throw new MissingMethodException(nameof(GHIToggle), nameof(GHIToggle.OnPointerClick)),
                prefix: new HarmonyMethod(typeof(SquadMoveModule), nameof(PortraitClicked)));
            string key = SquadKey.Register();
            Running = true;
            return $"Shift + click chooses, {key} takes everybody near";
        }

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world)
        {
            if (section != IContentPackLifecycle.Section.GroundCombat) return;
            world.RegisterSystem<SquadMoveSystem>();
            SquadMoveCommands.Bind();
        }

        public void Stop() => Running = false; // the key stays in the list: the game's settings would throw over an entry without one

        // The portraits. false = the game does not see this click.
        public static bool PortraitClicked(GHIToggle __instance, PointerEventData eventData)
        {
            try
            {
                if (!Running || eventData.button != PointerEventData.InputButton.Left) return true;
                var portrait = __instance.GetComponentInParent<GCControlledActorController>();
                if (portrait == null || portrait.ToggleSelected != __instance || portrait.Target == null) return true;
                var system = portrait.Target.World?.GetSystem<SquadMoveSystem>();
                return system == null || !system.Portrait(portrait.Target, InputSystem.GetModifiers() == Modifiers.Shift);
            }
            catch (Exception e) { Overhaul.ErrorOnce("squadmove.Portrait", e); return true; }
        }
    }

    // One entry in the game's own key settings, so the player can change it there like any other.
    internal static class SquadKey
    {
        internal static InputMap Map { get; private set; }

        internal static string Register()
        {
            if (Map == null)
            {
                var map = new InputMap
                {
                    Context = Taxonomies.InputMappings.XENONAUTS_GROUND_COMBAT_CONTROL,
                    UID = "xo_squad_near",
                    Name = "Squad Move: Choose Everyone Near",
                    Description = "Chooses everyone within 8 tiles of the selected soldier for a squad move.",
                    SortOrder = 900f,
                    IsEditable = true,
                    DefaultStrategy = new ActionInputMapStrategy { KeyState = KeyState.Down, KeyBinding1 = new KeyBinding(Modifiers.None, KeyCode.G) },
                };
                XenonautsInputMappings.INPUT_MAPPINGS[map.GUID] = map;
                Map = map;
            }
            var settings = GlobalGameMain.Instance?.SettingsManager?.Get<InputSettings>();
            if (settings == null) return "G";
            if (!settings.actionMappings.ContainsKey(Map.GUID)) settings.actionMappings[Map.GUID] = Saved() ?? Default(settings);
            var strategy = settings.actionMappings[Map.GUID];
            return strategy.KeyBinding1.IsSet ? strategy.KeyBinding1.Value.ToString() : strategy.KeyBinding2.IsSet ? strategy.KeyBinding2.Value.ToString() : "no key";
        }

        // The settings are read before the mods, and an entry the game does not know yet is dropped then. The file still has it.
        private static ActionInputMapStrategy Saved()
        {
            try
            {
                string file = Constants.Folders.Settings() + "input.json";
                if (!File.Exists(file)) return null;
                object result = null;
                var read = new fsSerializer().TryDeserialize(fsJsonParser.Parse(File.ReadAllText(file)), typeof(InputSettings), ref result);
                return read.Succeeded && result is InputSettings old && old.actionMappings.TryGetValue(Map.GUID, out var ours) && ours != null && ours.IsValid() ? ours : null;
            }
            catch (Exception e) { Overhaul.ErrorOnce("squadmove.Key", e); return null; }
        }

        // A key the player has given to something else is not taken from him.
        private static ActionInputMapStrategy Default(InputSettings settings)
        {
            var ours = (ActionInputMapStrategy)((ActionInputMapStrategy)Map.DefaultStrategy).Clone();
            string other = Taken(settings, ours);
            if (other == null) return ours;
            Overhaul.Log.Error($"[xo] squadmove: G is already \"{other}\", so everybody near has no key until you choose one in the key settings");
            return new ActionInputMapStrategy { KeyState = KeyState.Down };
        }

        // Which other action of a mission has one of these keys. The game's own search (InputSettings.GetConflicts) sees only the same branch and those above and
        // below it: from "control" never "movement", "fire_mode", "soldier", "context" or "camera". So all are asked, except those of the geoscape and the air war.
        private static string Taken(InputSettings settings, ActionInputMapStrategy ours) =>
            XenonautsInputMappings.INPUT_MAPPINGS.Values.Where(m => !m.GUID.Equals(Map.GUID) && !m.Context.IsA(Taxonomies.InputMappings.XENONAUTS_STRATEGY) && !m.Context.IsA(Taxonomies.InputMappings.XENONAUTS_AIR_COMBAT))
                .FirstOrDefault(m => (m.IsEditable && settings.actionMappings.TryGetValue(m.GUID, out var set) ? set : m.DefaultStrategy as ActionInputMapStrategy) is ActionInputMapStrategy s && ours.ConflictsWith(s))?.Name;

        // Asked with every press: the key page does not warn of a sibling branch either. Then the key belongs to the game's action.
        internal static bool IsFree()
        {
            var settings = GlobalGameMain.Instance.SettingsManager.Get<InputSettings>();
            string other = settings.actionMappings.TryGetValue(Map.GUID, out var ours) ? Taken(settings, ours) : null;
            if (other == null) return true;
            if (_said != other) Overhaul.Log.Error($"[xo] squadmove: the key for everybody near is also \"{other}\", it does only that");
            _said = other;
            return false;
        }

        private static string _said;
    }
}
