using NUnit.Framework;
using SignalJam.UI.MenuNavigation;
using UnityEditor;
using UnityEngine;

/// <summary>
/// The guards around <see cref="PlayerMenuController.SwitchToTab"/>. The open-menu path (push, request delivered,
/// B back to the same Inventory row) needs the opening sequence, so it is checked in Play Mode with the real
/// PlayerMenuRoot.
/// </summary>
public class PlayerMenuSwitchToTabTests
{
    private GameObject root;
    private MenuTabDefinitionSO inventoryTab;
    private MenuTabDefinitionSO profileTab;
    private PlayerMenuController controller;
    private ProfileMenuScreen profileScreen;

    [SetUp]
    public void SetUp()
    {
        root = new GameObject("PlayerMenuSwitchToTabRoot", typeof(RectTransform));
        root.SetActive(false);
        inventoryTab = CreateTab("inventory", "Inventory");
        profileTab = CreateTab("profile", "Profile");

        controller = root.AddComponent<PlayerMenuController>();
        MenuScreenStack stack = root.AddComponent<MenuScreenStack>();
        var inventoryScreen = new GameObject("Inventory", typeof(RectTransform)).AddComponent<MenuScreen>();
        inventoryScreen.transform.SetParent(root.transform, false);
        profileScreen = new GameObject("Profile", typeof(RectTransform)).AddComponent<ProfileMenuScreen>();
        profileScreen.transform.SetParent(root.transform, false);

        var so = new SerializedObject(controller);
        SerializedProperty tabs = so.FindProperty("tabDefinitions");
        tabs.arraySize = 2;
        tabs.GetArrayElementAtIndex(0).objectReferenceValue = inventoryTab;
        tabs.GetArrayElementAtIndex(1).objectReferenceValue = profileTab;
        SerializedProperty screens = so.FindProperty("tabScreens");
        screens.arraySize = 2;
        screens.GetArrayElementAtIndex(0).objectReferenceValue = inventoryScreen;
        screens.GetArrayElementAtIndex(1).objectReferenceValue = profileScreen;
        so.FindProperty("screenStack").objectReferenceValue = stack;
        so.ApplyModifiedPropertiesWithoutUndo();
    }

    [TearDown]
    public void TearDown()
    {
        Object.DestroyImmediate(root);
        Object.DestroyImmediate(inventoryTab);
        Object.DestroyImmediate(profileTab);
    }

    [Test]
    public void ResolveTabIndex_FindsTabsByTheirExactId()
    {
        Assert.That(controller.ResolveTabIndex("profile"), Is.EqualTo(1));
        Assert.That(controller.ResolveTabIndex(" inventory "), Is.EqualTo(0));
        Assert.That(controller.ResolveTabIndex("Profile"), Is.EqualTo(-1), "ids are case-sensitive");
        Assert.That(controller.ResolveTabIndex(""), Is.EqualTo(-1));
        Assert.That(controller.ResolveTabIndex(null), Is.EqualTo(-1));
    }

    [Test]
    public void SwitchToTab_IsRefusedWhileTheMenuIsClosed()
    {
        var request = new PlayerMenuTabRequest
        {
            Reason = PlayerMenuTabRequest.ReasonEquipped,
            FocusLine = "Now wearing Apprentice's Cap.",
        };

        Assert.That(controller.IsOpen, Is.False);
        Assert.That(controller.SwitchToTab("profile", request), Is.False);
        Assert.That(controller.SwitchToTab("nope", request), Is.False);
        Assert.That(controller.GetScreenStack().Current, Is.Null, "nothing was pushed");
    }

    [Test]
    public void ProfileScreen_TakesTheEquipRequest()
    {
        Assert.That(profileScreen, Is.InstanceOf<IPlayerMenuTabRequestReceiver>(),
            "the Inventory's equip jump hands the Profile its focus line through this");
    }

    private static MenuTabDefinitionSO CreateTab(string id, string name)
    {
        MenuTabDefinitionSO definition = ScriptableObject.CreateInstance<MenuTabDefinitionSO>();
        var so = new SerializedObject(definition);
        so.FindProperty("tabId").stringValue = id;
        so.FindProperty("displayName").stringValue = name;
        so.ApplyModifiedPropertiesWithoutUndo();
        return definition;
    }
}
