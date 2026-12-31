using System;
using System.Linq;
using Common.UI.Tooltips.Creators;
using UnityEngine;
using Xenonauts.Common.Components.Combatant;
using Xenonauts.Common.Stats;
using Xenonauts.Strategy.UI;

namespace XoOverhaul.Soldiers
{
    // The page of a soldier on the geoscape: stat bars, their tooltips and the portrait.
    internal static class SoldierPage
    {
        internal static SoldierInfoPanelController.StatSlider BarOf(SoldierInfoPanelController panel, Type compType) =>
            compType == typeof(TimeUnits) ? panel.TimeUnits
            : compType == typeof(Accuracy) ? panel.Accuracy
            : compType == typeof(Strength) ? panel.Strength
            : compType == typeof(Reflexes) ? panel.Reflexes
            : compType == typeof(Bravery) ? panel.Bravery
            : panel.Health;

#pragma warning disable CS0618 // StaticTextTooltipCreator is marked obsolete, but the stat bars of this very panel use it
        internal static void ShowPoints(SoldierInfoPanelController.StatSlider bar, int points, string label)
        {
            if (bar == null) return;
            if (bar.Base != null && points > 0) bar.Base.value -= points; // vanilla counts our points as inborn
            if (bar.Tooltip != null && !string.IsNullOrEmpty(bar.Tooltip.Description)) bar.Tooltip.Description = WithLine(bar.Tooltip.Description, points, label);
        }

        internal static Transform Portrait(SoldierInfoPanelController panel)
        {
            var portrait = panel.mergedPortraitImage == null ? null : panel.mergedPortraitImage.transform;
            while (portrait != null && portrait.name != "portrait") portrait = portrait.parent;
            return portrait;
        }

        // The portrait of the soldier screen has no tooltip in vanilla.
        internal static StaticTextTooltipCreator PortraitTooltip(SoldierInfoPanelController panel)
        {
            var portrait = Portrait(panel);
            if (portrait == null || panel.Health == null || panel.Health.Tooltip == null || panel.Health.Tooltip.Tooltip == null) return null;
            var tooltip = portrait.GetComponent<StaticTextTooltipCreator>();
            if (tooltip == null)
            {
                tooltip = portrait.gameObject.AddComponent<StaticTextTooltipCreator>();
                tooltip.Title = tooltip.Description = "";
            }
            tooltip.Tooltip = panel.Health.Tooltip.Tooltip;
            tooltip.tooltipAnchorTransform = (RectTransform)portrait;
            return tooltip;
        }

        // Sections of the portrait text, in the order in which their modules write them.
        internal const string MEDALS = "<b>Medals and awards</b>", MUTATIONS = "<b>Mutations</b>";

        // Writes one of them at the end. The text of the last soldier is still there: his part of it goes, and the later
        // section too, which its own module writes again.
        internal static void ShowSection(StaticTextTooltipCreator tooltip, string header, string own)
        {
            if (tooltip == null) return;
            string text = tooltip.Description ?? "";
            int old = text.IndexOf(header, StringComparison.Ordinal);
            if (old < 0 && header == MEDALS) old = text.IndexOf(MUTATIONS, StringComparison.Ordinal);
            if (old >= 0) text = text.Substring(0, old).TrimEnd();
            tooltip.Description = own == "" ? text : (text == "" ? "" : text + "\n\n") + header + "\n" + own;
            tooltip.AllowTooltip = tooltip.Description != "" || !string.IsNullOrEmpty(tooltip.Title);
        }

#pragma warning restore CS0618

        // Vanilla lines: "52<pos=25%>Soldier attribute", "+3<pos=25%>Combat experience", then equipment, medals, ...
        private static string WithLine(string description, int points, string label)
        {
            string line = (points > 0 ? "+" : "") + points + "<pos=25%>" + label;
            var lines = description.Split('\n').ToList();
            int tag = lines[0].IndexOf("<pos=", StringComparison.Ordinal);
            if (lines.Count < 2 || tag <= 0 || !int.TryParse(lines[0].Substring(0, tag), out int inborn)) return description + "\n" + line;
            lines[0] = (inborn - points) + lines[0].Substring(tag);
            lines.Insert(2, line);
            return string.Join("\n", lines);
        }
    }
}
