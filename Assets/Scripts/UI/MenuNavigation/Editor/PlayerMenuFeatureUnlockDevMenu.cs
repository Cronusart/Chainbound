using Chainbound.Combat;
using UnityEditor;
using UnityEngine;

namespace SignalJam.UI.MenuNavigation.Editor
{
    /// <summary>
    /// Play Mode helper: unlock the Big Brain Book feature without Momo's book. The tab still needs a screen to appear.
    /// </summary>
    public static class PlayerMenuFeatureUnlockDevMenu
    {
        private const string MenuPath = "Tools/Chainbound/UI/Player Menu Dev/Unlock Big Brain Book (Play Mode)";

        [MenuItem(MenuPath, priority = 80)]
        private static void ToggleHandbook()
        {
            bool unlocked = !FeatureUnlockRuntime.HasDevOverride(FeatureUnlockRuntime.Handbook);
            FeatureUnlockRuntime.SetDevOverride(FeatureUnlockRuntime.Handbook, unlocked);
            Debug.Log($"[PlayerMenu] Big Brain Book dev unlock {(unlocked ? "on" : "off")}.");
        }

        [MenuItem(MenuPath, true)]
        private static bool ToggleHandbookValidate()
        {
            Menu.SetChecked(MenuPath, FeatureUnlockRuntime.HasDevOverride(FeatureUnlockRuntime.Handbook));
            return EditorApplication.isPlaying;
        }
    }
}
