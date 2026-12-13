using System;
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    public sealed class ArenaModeChoice
    {
        public string Id;
        public string Section;
        public string Title;
        public string Badge;
        public string Summary;
        public string Schedule;
        public string Rules;
        public string Settings;
        public Color Accent;
        public bool Locked;
        public Chainbound.Combat.PvpModeDefinition Mode;
    }

    public static class ArenaModeListView
    {
        public static List<Button> Rebuild(
            RectTransform content,
            IReadOnlyList<ArenaModeChoice> choices,
            Action<ArenaModeChoice> onSelect,
            string selectedId,
            string queuedId = null)
        {
            var buttons = new List<Button>();
            if (content == null)
                return buttons;
            for (int i = content.childCount - 1; i >= 0; i--)
                UnityEngine.Object.DestroyImmediate(content.GetChild(i).gameObject);

            string section = null;
            if (choices == null)
                return buttons;
            for (int i = 0; i < choices.Count; i++)
            {
                ArenaModeChoice choice = choices[i];
                if (choice == null)
                    continue;
                if (!string.Equals(section, choice.Section, StringComparison.Ordinal))
                {
                    section = choice.Section;
                    TMP_Text header = PlayerMenuUiFactory.CreateText(
                        "Section_" + section, content, section, 20f, TextAlignmentOptions.MidlineLeft);
                    PlayerMenuUiFactory.LayoutElement(header.gameObject, preferredHeight: 36f, flexibleWidth: 1f);
                    header.color = ArenaEntryLayout.Ink;
                    ArenaEntryLayout.ApplyFont(header);
                }

                bool selected = string.Equals(choice.Id, selectedId, StringComparison.Ordinal);
                Color color = choice.Locked ? ArenaEntryLayout.Gray : selected ? ArenaEntryLayout.Orange : ArenaEntryLayout.Maroon;
                bool queued = !choice.Locked && !string.IsNullOrEmpty(queuedId)
                    && string.Equals(choice.Id, queuedId, StringComparison.Ordinal);
                string label = queued ? choice.Title + "  (in queue)" : choice.Title;
                Button button = ArenaEntryLayout.RowButton(content, "Mode_" + choice.Id, label, color);
                ArenaModeChoice captured = choice;
                button.onClick.AddListener(() => onSelect?.Invoke(captured));
                buttons.Add(button);
            }
            return buttons;
        }
    }
}
