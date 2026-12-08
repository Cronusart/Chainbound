using System;
using Chainbound.Combat;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// Which Player Menu tabs appear on the tab bar. Hidden tabs are absent, not locked: the bar leaves their slot empty
    /// and navigation skips it. A WhenFeatureUnlocked tab (the Big Brain Book) shows once its feature unlocks
    /// (<see cref="FeatureUnlockRuntime"/>) and it has a screen to open; the Colosseum build rule still applies.
    /// </summary>
    public static class PlayerMenuTabVisibility
    {
        public static bool IsVisible(MenuTabDefinitionSO definition, bool hasScreen)
        {
            if (definition == null)
                return false;
            if (!ColosseumMenuVisibility.IsMenuTabAllowed(definition.TabId))
                return false;
            if (definition.VisibilityRule == PlayerMenuTabVisibilityRule.WhenFeatureUnlocked)
                return hasScreen && FeatureUnlockRuntime.IsUnlocked(definition.FeatureKey);
            return true;
        }

        /// <summary>
        /// Same length as <paramref name="definitions"/> so tab indices stay aligned; hidden slots are null, which the
        /// tab bar does not draw. <paramref name="hasScreen"/> reports whether slot i has a screen to open.
        /// </summary>
        public static MenuTabDefinitionSO[] ForMenuBar(MenuTabDefinitionSO[] definitions, Func<int, bool> hasScreen)
        {
            if (definitions == null)
                return null;

            var visible = new MenuTabDefinitionSO[definitions.Length];
            for (int i = 0; i < definitions.Length; i++)
            {
                MenuTabDefinitionSO definition = definitions[i];
                visible[i] = IsVisible(definition, hasScreen == null || hasScreen(i)) ? definition : null;
            }

            return visible;
        }
    }
}
