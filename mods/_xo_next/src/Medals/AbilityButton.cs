using System;
using System.Collections.Generic;
using System.Linq;
using Artitas;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using Xenonauts.Strategy.UI;
using XoOverhaul.Soldiers;

namespace XoOverhaul.Medals
{
    // "CHOOSE ABILITY" across the top of the portrait on the soldier screen, only while this soldier has a medal without
    // an ability. Sizes are shares of the portrait, so they hold for every resolution. The rank badge sits at the bottom.
    internal static class AbilityButton
    {
        internal const string NAME = "xo_choose_ability";
        private static readonly Color32 Amber = new Color32(240, 170, 40, 255), Dark = new Color32(15, 15, 15, 255);

        // Runs with every refresh of the panel, so the button goes as soon as the last ability is chosen.
        internal static void Show(SoldierInfoPanelController panel, Entity actor)
        {
            var portrait = SoldierPage.Portrait(panel);
            if (portrait == null) return;
            var button = portrait.Find(NAME);
            bool show = actor != null && Choices(actor)?.CanChoose(actor) == true;
            if (button == null)
            {
                if (!show) return;
                button = Build(panel, portrait);
            }
            button.gameObject.SetActive(show);
            if (!show) return;
            button.SetAsLastSibling();
            button.GetComponentInChildren<TMP_Text>().text = "CHOOSE ABILITY";
        }

        private static AbilityChoiceSystem Choices(Entity actor) =>
            actor.World.HasSystem<AbilityChoiceSystem>() ? actor.World.GetSystem<AbilityChoiceSystem>() : null;

        private static Transform Build(SoldierInfoPanelController panel, Transform portrait)
        {
            var strip = Part(NAME, portrait, new Vector2(0, 0.79f), Vector2.one);
            strip.gameObject.AddComponent<LayoutElement>().ignoreLayout = true;
            strip.gameObject.AddComponent<Image>().color = Amber;
            // Its own handler, so the click does not reach the portrait below, which injects serums.
            strip.gameObject.AddComponent<CombatLog.Click>().Do = () =>
            {
                Entity now = panel.Target == null ? null : panel.Target.X;
                if (now != null) Choices(now)?.Clicked(now);
            };
            var text = Part("text", strip, new Vector2(0.04f, 0.08f), new Vector2(0.96f, 0.92f)).gameObject.AddComponent<TextMeshProUGUI>();
            if (panel.NameText != null) text.font = panel.NameText.font;
            Style(text);
            text.gameObject.AddComponent<Styled>();
            return strip;
        }

        private static void Style(TMP_Text text)
        {
            text.color = Dark;
            text.raycastTarget = false;
            text.fontSize = 18;
            text.enableWordWrapping = false;
            text.alignment = TextAlignmentOptions.Center;
            text.enableAutoSizing = true;
            text.fontSizeMin = 6;
            text.fontSizeMax = 30;
            text.ForceMeshUpdate();
        }

        // The button is first built while the page is still hidden. The text wakes up later and takes the game's defaults
        // over ours (seen: two lines, cut off), so it is styled once more after that.
        private sealed class Styled : MonoBehaviour
        {
            private void Start() => Style(GetComponent<TMP_Text>());
        }

        private static RectTransform Part(string name, Transform parent, Vector2 from, Vector2 to)
        {
            var t = new GameObject(name, typeof(RectTransform)) { layer = parent.gameObject.layer }.GetComponent<RectTransform>();
            t.SetParent(parent, false);
            t.anchorMin = from;
            t.anchorMax = to;
            t.offsetMin = t.offsetMax = Vector2.zero;
            return t;
        }

        // ---- commands for our own test harness (TestHooks)
        internal static void Bind(Dictionary<string, Delegate> all)
        {
            all["xo_skillbutton?"] = new Func<World, string[], bool>((w, a) => (Shown()?.GetComponentInChildren<TMP_Text>().text ?? "none") == string.Join(" ", a)); // none | CHOOSE ABILITY
            all["xo_skillfits?"] = new Func<World, string[], bool>((w, a) =>
            {
                var text = Shown()?.GetComponentInChildren<TMP_Text>() ?? throw new InvalidOperationException("the button is not on screen");
                var room = text.rectTransform.rect;
                return text.textInfo.lineCount == 1 && text.textBounds.size.x <= room.width + 1 && text.textBounds.size.y <= room.height + 1;
            });
            all["xo_skillclick"] = new Action<World, string[]>((w, a) => ClickTop());
        }

        private static Transform Shown() => UnityEngine.Object.FindObjectsOfType<SoldierInfoPanelController>().Where(p => p.isActiveAndEnabled)
            .Select(p => SoldierPage.Portrait(p)?.Find(NAME)).FirstOrDefault(b => b != null && b.gameObject.activeInHierarchy);

        // Clicks whatever lies on top at the middle of the button, as the mouse would.
        private static void ClickTop()
        {
            var button = (RectTransform)(Shown() ?? throw new InvalidOperationException("the button is not on screen"));
            var canvas = button.GetComponentInParent<Canvas>().rootCanvas;
            var at = RectTransformUtility.WorldToScreenPoint(canvas.renderMode == RenderMode.ScreenSpaceOverlay ? null : canvas.worldCamera, button.TransformPoint(button.rect.center));
            var data = new PointerEventData(EventSystem.current) { position = at, button = PointerEventData.InputButton.Left, clickCount = 1 };
            var hits = new List<RaycastResult>();
            EventSystem.current.RaycastAll(data, hits);
            var target = hits.Count == 0 ? null : ExecuteEvents.GetEventHandler<IPointerClickHandler>(hits[0].gameObject);
            if (target != button.gameObject) throw new InvalidOperationException("a click there reaches " + (hits.Count == 0 ? "nothing" : hits[0].gameObject.name));
            ExecuteEvents.Execute(target, data, ExecuteEvents.pointerClickHandler);
        }
    }
}
