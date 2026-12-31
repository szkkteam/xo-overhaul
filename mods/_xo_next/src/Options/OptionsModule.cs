using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.CompilerServices;
using Artitas;
using Common;
using Common.Content.DataStructures;
using Common.Content.Lifecycle;
using Common.Settings;
using HarmonyLib;
using TMPro;
using UnityEngine;
using Xenonauts;
using Xenonauts.Common.Settings;
using Xenonauts.Common.UI.Elements;
using Xenonauts.MainMenu.Systems;
using Xenonauts.Strategy.Systems;
using Xenonauts.UI;
using Object = UnityEngine.Object;

namespace XoOverhaul.Options
{
    // Slice 11 C: sections "XO Overhaul: .." at the end of the General tab of the game's settings, in all three screens that have one.
    // The rows are copies of a row of the game. Their values ride on the GeneralSettings object the screen edits (Pending), so Apply, its
    // question "keep the changes?", Discard and Defaults treat them as the game treats its own; general.json itself never holds any of it.
    internal sealed class OptionsModule : IModule
    {
        // The values of the rows for one copy of the game's settings. None = as kept (Choices.Now).
        private static readonly ConditionalWeakTable<GeneralSettings, Dictionary<string, int>> Pending = new ConditionalWeakTable<GeneralSettings, Dictionary<string, int>>();

        public string Blocker(ContentPackState pack) => null;

        public string Start(string modPath, Harmony harmony)
        {
            foreach (var tab in new[] { typeof(AbstractGeneralSettingsTabMenuElement<MainMenuState>), typeof(AbstractGeneralSettingsTabMenuElement<StrategyUIStates>), typeof(AbstractGeneralSettingsTabMenuElement<GroundCombatUIState>) })
                Hook(harmony, tab, "SetSettings", Type.EmptyTypes, nameof(ShowPostfix));
            Hook(harmony, typeof(GeneralSettings), nameof(GeneralSettings.Clone), Type.EmptyTypes, nameof(ClonePostfix));
            Hook(harmony, typeof(GeneralSettings), nameof(GeneralSettings.Equals), new[] { typeof(GeneralSettings) }, nameof(EqualsPostfix));
            Hook(harmony, typeof(GeneralSettings), nameof(GeneralSettings.ToDefault), Type.EmptyTypes, nameof(DefaultPostfix));
            Hook(harmony, typeof(SettingsManager), "Save", new[] { typeof(string), typeof(Type), typeof(ISettings) }, nameof(SavePostfix));
            var create = AccessTools.DeclaredMethod(typeof(Xenonauts.GroundCombat.StrategyToGCMissionStartParameters), "Create") ?? throw new MissingMethodException("StrategyToGCMissionStartParameters", "Create");
            harmony.Patch(create, prefix: new HarmonyMethod(typeof(OptionsModule), nameof(LaunchPrefix)));
            Hooked.Add(create);
            var own = Choices.Now.Where(p => !Choices.Mod.TryGetValue(p.Key, out int v) || v != p.Value).Select(p => $"{p.Key} {Option.Of(p.Key).Name(p.Value)}").ToList();
            return "8 hooks, the player's own: " + (own.Count == 0 ? "nothing" : string.Join(", ", own));
        }

        public static void LaunchPrefix() => Choices.Launch();

        private static Harmony _harmony;
        private static readonly List<System.Reflection.MethodBase> Hooked = new List<System.Reflection.MethodBase>();

        // For the test that asks whether a fault is ours.
        internal static void Unhook()
        {
            foreach (var method in Hooked) _harmony.Unpatch(method, HarmonyPatchType.All, _harmony.Id);
            Hooked.Clear();
        }

        private static void Hook(Harmony harmony, Type type, string method, Type[] arguments, string postfix)
        {
            var target = AccessTools.DeclaredMethod(type, method, arguments) ?? throw new MissingMethodException(type.Name, method);
            harmony.Patch(target, postfix: new HarmonyMethod(typeof(OptionsModule), postfix));
            _harmony = harmony;
            Hooked.Add(target);
        }

        public void OnWorldCreate(IContentPackLifecycle.Section section, World world) => OptionCommands.Bind();
        public void Stop() { }

        // ---- the values ----

        internal static Dictionary<string, int> Of(GeneralSettings settings) => Pending.TryGetValue(settings, out var own) ? own : null;

        private static void Set(GeneralSettings settings, Dictionary<string, int> values)
        {
            Pending.Remove(settings);
            if (values != null) Pending.Add(settings, new Dictionary<string, int>(values));
        }

        public static void ClonePostfix(GeneralSettings __instance, object __result)
        {
            try { if (__result is GeneralSettings copy && Of(__instance) is Dictionary<string, int> own) Set(copy, own); }
            catch (Exception e) { Overhaul.ErrorOnce("options.clone", e); }
        }

        // The screen compares what it edits with what is kept, to know whether there is something to ask.
        public static void EqualsPostfix(GeneralSettings __instance, GeneralSettings other, ref bool __result)
        {
            try
            {
                if (!__result || ReferenceEquals(__instance, other)) return;
                var a = Of(__instance);
                var b = Of(other);
                if (a != null || b != null) __result = OptionFile.Same(a ?? Choices.Now, b ?? Choices.Now);
            }
            catch (Exception e) { Overhaul.ErrorOnce("options.equals", e); }
        }

        // The button Defaults. The game also calls this when general.json is missing or broken: then nothing rides on the object, and ours stays.
        public static void DefaultPostfix(GeneralSettings __instance)
        {
            try { if (Of(__instance) != null) Set(__instance, Choices.Mod); }
            catch (Exception e) { Overhaul.ErrorOnce("options.default", e); }
        }

        // Also called for the copy that goes into a bug report, in another folder.
        public static void SavePostfix(string path, ISettings settings)
        {
            try
            {
                if (!(settings is GeneralSettings general) || !(Of(general) is Dictionary<string, int> own)) return;
                if (!string.Equals(Path.GetFullPath(Path.GetDirectoryName(path)), Path.GetFullPath(Constants.Folders.Settings()).TrimEnd('\\', '/'), StringComparison.OrdinalIgnoreCase)) return;
                Choices.Keep(own);
                Set(general, null); // from now on it is what is kept
            }
            catch (Exception e) { Overhaul.ErrorOnce("options.save", e); }
        }

        // ---- the rows ----

        // Runs whenever the tab is opened or filled again.
        public static void ShowPostfix(MonoBehaviour __instance, GeneralSettings ___targetSettings, TMP_Dropdown ___lockMouseToWindowDropdown)
        {
            try
            {
                if (___targetSettings == null) return;
                var rows = __instance.GetComponent<OptionRows>();
                if (rows == null)
                {
                    rows = __instance.gameObject.AddComponent<OptionRows>(); // first, so that a mistake is not made again at every opening
                    rows.Build(___lockMouseToWindowDropdown);
                }
                if (Of(___targetSettings) == null) Set(___targetSettings, Choices.Now);
                rows.Fill(Of(___targetSettings));
            }
            catch (Exception e) { Overhaul.ErrorOnce("options.show", e); }
        }
    }

    internal sealed class OptionRows : MonoBehaviour
    {
        internal readonly Dictionary<string, TMP_Dropdown> Rows = new Dictionary<string, TMP_Dropdown>();
        private readonly List<GameObject> _made = new List<GameObject>();
        private Dictionary<string, int> _values;

        internal void Build(TMP_Dropdown model)
        {
            Transform row = model.transform.parent, list = row.parent;
            var header = list.Find("header_analytics") ?? list.Find("header_gameplay") ?? throw new MissingMemberException("the settings have no header to copy");
            // Copies are made in a switched-off place: nothing on them may wake up before it is stripped.
            var workshop = new GameObject("xo_options_workshop", typeof(RectTransform));
            workshop.SetActive(false);
            try
            {
                string group = null;
                foreach (var option in Choices.Rows())
                {
                    string key = option.Key;
                    if (option.Group != group) Label(Copy(header, workshop.transform, list, "header_xo_" + option.Group), "XO Overhaul: " + (group = option.Group));
                    var made = Copy(row, workshop.transform, list, "xo_" + key);
                    Label(made, option.Label);
                    var dropdown = made.GetComponentInChildren<TMP_Dropdown>(true);
                    dropdown.name = "dropdown_xo_" + key;
                    dropdown.onValueChanged = new TMP_Dropdown.DropdownEvent();
                    dropdown.ClearOptions();
                    dropdown.AddOptions((option.Names ?? new string[] { XenonautsTranslation.DISABLED, XenonautsTranslation.ENABLED }).Select(n => new TMP_Dropdown.OptionData(n)).ToList());
                    dropdown.onValueChanged.AddListener(index => { if (_values != null) _values[key] = index; });
                    Rows[key] = dropdown;
                }
            }
            catch
            {
                foreach (var made in _made) Destroy(made);
                Rows.Clear();
                throw;
            }
            finally { Destroy(workshop); }
        }

        private Transform Copy(Transform model, Transform workshop, Transform list, string name)
        {
            var made = Instantiate(model.gameObject, workshop, false);
            _made.Add(made);
            made.name = name;
            // The game's texts and tooltips belong to the row that was copied.
            foreach (var part in made.GetComponentsInChildren<MonoBehaviour>(true))
                if (part != null && (part.GetType().Name is "Localize" || part.GetType().Name is "TranslationScanKeyBehaviour" || part.GetType().Name.Contains("Tooltip")))
                    DestroyImmediate(part);
            made.transform.SetParent(list, false);
            made.transform.SetAsLastSibling();
            made.SetActive(true);
            return made.transform;
        }

        private static void Label(Transform row, string text) => (row.Find("label") ?? throw new MissingMemberException(row.name + " has no label")).GetComponent<TMP_Text>().text = text;

        internal void Fill(Dictionary<string, int> values)
        {
            _values = values;
            foreach (var p in Rows)
            {
                p.Value.SetValueWithoutNotify(values.TryGetValue(p.Key, out int value) ? value : 0);
                p.Value.RefreshShownValue();
            }
        }
    }
}
