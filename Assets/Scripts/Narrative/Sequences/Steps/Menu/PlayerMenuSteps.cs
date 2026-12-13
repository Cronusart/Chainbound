using SignalJam.UI.MenuNavigation;
using UnityEngine;

/// <summary>Shared lookups for the sequence steps that drive the Player Menu (Rog's RAM shop beat and later tutorials).</summary>
public static class PlayerMenuSteps
{
    public static PersistentPlayerMenuHost FindHost()
    {
        return Object.FindFirstObjectByType<PersistentPlayerMenuHost>(FindObjectsInactive.Include);
    }

    private static PlayerMenuController cachedMenu;

    /// <summary>
    /// The live Player Menu, instantiating it through its host when needed; null when the scene has none. Cached until
    /// that menu is destroyed: the wait steps poll this every frame, and both the scene search and the host's
    /// <c>Menu</c> accessor (which re-normalizes the menu's transform) are too costly to repeat per frame.
    /// </summary>
    public static PlayerMenuController FindMenu()
    {
        if (cachedMenu != null)
            return cachedMenu;
        PersistentPlayerMenuHost host = FindHost();
        cachedMenu = host != null
            ? host.Menu
            : Object.FindFirstObjectByType<PlayerMenuController>(FindObjectsInactive.Include);
        return cachedMenu;
    }

    public static bool IsMenuOpen()
    {
        PlayerMenuController menu = FindMenu();
        return menu != null && menu.IsOpen;
    }

    public static MenuNarrativeOverlay FindOverlay()
    {
        if (MenuNarrativeOverlay.Current != null)
            return MenuNarrativeOverlay.Current;
        PlayerMenuController menu = FindMenu();
        return menu != null ? menu.GetComponentInChildren<MenuNarrativeOverlay>(true) : null;
    }

    /// <summary>True when the menu shows the screen with <paramref name="screenId"/>.</summary>
    public static bool IsScreenShowing(string screenId)
    {
        PlayerMenuController menu = FindMenu();
        if (menu == null || !menu.IsOpen || string.IsNullOrWhiteSpace(screenId))
            return false;
        foreach (MenuScreen screen in menu.GetComponentsInChildren<MenuScreen>(true))
        {
            if (screen != null && screen.IsVisible && string.Equals(screen.ScreenId, screenId.Trim(), System.StringComparison.OrdinalIgnoreCase))
                return true;
        }

        return false;
    }

    /// <summary>
    /// Jumps the sequence that runs <paramref name="context"/> (the main sequence or a child track, such as Rog's offer
    /// started from his interaction) to <paramref name="label"/>; false when there is no label or runner.
    /// </summary>
    public static bool Jump(SequenceContext context, string label)
    {
        if (string.IsNullOrWhiteSpace(label) || SequenceRunner.Instance == null)
            return false;
        SequenceRunner.Instance.JumpToLabel(context, label.Trim());
        return true;
    }
}
