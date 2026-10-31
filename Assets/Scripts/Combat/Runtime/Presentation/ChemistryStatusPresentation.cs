namespace Chainbound.Combat
{
    /// <summary>
    /// Player-facing labels, icons, and tooltips using the shared chemistry-family rules.
    /// </summary>
    public static class ChemistryStatusPresentation
    {
        public static ChemistryStatusFamily GetFamily(StatusId statusId)
        {
            return ChemistryStatusRules.GetFamily(statusId);
        }

        public static string GetFamilyLabel(StatusId statusId)
        {
            return GetFamily(statusId).ToString().ToUpperInvariant();
        }

        public static string GetIconKey(StatusId statusId)
        {
            if (statusId == StatusId.Kindled)
                return "status_kindled";
            ChemistryStatusFamily family = GetFamily(statusId);
            return family == ChemistryStatusFamily.None
                ? string.Empty
                : $"status_{family.ToString().ToLowerInvariant()}";
        }

        /// <summary>
        /// Float text: the crypto headline, then the plain rule from the shared Effects v2 formatter
        /// (for example "JAMMED · ACC -1"). Deprecated tags never reach the player.
        /// </summary>
        public static string FormatCombatLabel(StatusDefinitionSO definition, StatusId fallbackId)
        {
            string name = definition != null && !string.IsNullOrWhiteSpace(definition.displayName)
                ? definition.displayName
                : fallbackId != StatusId.None ? fallbackId.ToString() : "Status";
            name = name.Replace("[Deprecated]", string.Empty).Trim();
            string label = name.ToUpperInvariant();
            string behavior = GetCompactBehavior(definition != null ? definition.statusId : fallbackId);
            return string.IsNullOrEmpty(behavior) ? label : $"{label} · {behavior}";
        }

        public static string GetTooltip(StatusDefinitionSO definition, StatusId fallbackId)
        {
            if (definition != null && !string.IsNullOrWhiteSpace(definition.effectSummary))
                return definition.effectSummary.Trim();
            return fallbackId != StatusId.None ? fallbackId.ToString() : "Status";
        }

        private static string GetCompactBehavior(StatusId statusId)
        {
            return CombatEffectChipFormatter.GetPlainRule(statusId, CombatEffectChipFormatter.CurrentMode);
        }
    }
}
