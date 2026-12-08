using System.Collections.Generic;
using Chainbound.Combat;
using NUnit.Framework;
using SignalJam.UI.MenuNavigation;
using UnityEditor;
using UnityEngine;

public class PlayerMenuTabVisibilityTests
{
    private const string HandbookTabPath = "Assets/Data/UI/PlayerMenuTab_handbook.asset";
    private const string PlayerMenuRootPath = "Assets/Prefabs/UI/PlayerMenu/PlayerMenuRoot.prefab";

    private readonly List<Object> created = new List<Object>();

    [SetUp]
    public void SetUp()
    {
        FeatureUnlockRuntime.ConfigureForTests(
            new[] { new FeatureUnlockConfigSO.Rule(FeatureUnlockRuntime.Handbook, "handbook_unlocked", "big_brain_book") },
            () => "");
    }

    [TearDown]
    public void TearDown()
    {
        FeatureUnlockRuntime.ResetForTests();
        foreach (Object item in created)
            Object.DestroyImmediate(item);
        created.Clear();
    }

    [Test]
    public void BigBrainBook_IsOffTheTabBarUntilItUnlocks()
    {
        MenuTabDefinitionSO chainlings = Tab("chainlings", PlayerMenuTabVisibilityRule.Always, "");
        MenuTabDefinitionSO handbook = Tab("handbook", PlayerMenuTabVisibilityRule.WhenFeatureUnlocked, FeatureUnlockRuntime.Handbook);
        var tabs = new[] { chainlings, handbook };

        MenuTabDefinitionSO[] bar = PlayerMenuTabVisibility.ForMenuBar(tabs, i => true);
        Assert.That(bar.Length, Is.EqualTo(2), "Slots stay aligned with the definitions.");
        Assert.That(bar[0], Is.SameAs(chainlings));
        Assert.That(bar[1], Is.Null, "Hidden, not locked: the slot is empty.");

        FeatureUnlockRuntime.ReportFlag("p1", "handbook_unlocked", true);
        Assert.That(PlayerMenuTabVisibility.ForMenuBar(tabs, i => true)[1], Is.SameAs(handbook));
    }

    [Test]
    public void UnlockedTabWithoutAScreen_StaysHidden()
    {
        MenuTabDefinitionSO handbook = Tab("handbook", PlayerMenuTabVisibilityRule.WhenFeatureUnlocked, FeatureUnlockRuntime.Handbook);
        FeatureUnlockRuntime.SetDevOverride(FeatureUnlockRuntime.Handbook, true);

        Assert.That(PlayerMenuTabVisibility.IsVisible(handbook, hasScreen: false), Is.False,
            "A tab that would open nothing never shows.");
        Assert.That(PlayerMenuTabVisibility.IsVisible(handbook, hasScreen: true), Is.True);
    }

    [Test]
    public void AlwaysTabs_ShowEvenBeforeTheirScreenResolves()
    {
        MenuTabDefinitionSO inventory = Tab("inventory", PlayerMenuTabVisibilityRule.Always, "");
        Assert.That(PlayerMenuTabVisibility.IsVisible(inventory, hasScreen: false), Is.True);
    }

    [Test]
    public void HandbookTabAsset_WaitsForTheBigBrainBook()
    {
        var handbook = AssetDatabase.LoadAssetAtPath<MenuTabDefinitionSO>(HandbookTabPath);
        Assert.That(handbook, Is.Not.Null);
        Assert.That(handbook.VisibilityRule, Is.EqualTo(PlayerMenuTabVisibilityRule.WhenFeatureUnlocked));
        Assert.That(handbook.FeatureKey, Is.EqualTo(FeatureUnlockRuntime.Handbook));
    }

    [Test]
    public void PlayerMenuRoot_ShowsFourTabsUntilTheBookUnlocks()
    {
        GameObject root = AssetDatabase.LoadAssetAtPath<GameObject>(PlayerMenuRootPath);
        Assert.That(root, Is.Not.Null);
        var controller = root.GetComponentInChildren<PlayerMenuController>(true);
        Assert.That(controller, Is.Not.Null);

        var so = new SerializedObject(controller);
        SerializedProperty definitions = so.FindProperty("tabDefinitions");
        SerializedProperty screens = so.FindProperty("tabScreens");
        var tabs = new MenuTabDefinitionSO[definitions.arraySize];
        for (int i = 0; i < tabs.Length; i++)
            tabs[i] = definitions.GetArrayElementAtIndex(i).objectReferenceValue as MenuTabDefinitionSO;

        MenuTabDefinitionSO[] bar = PlayerMenuTabVisibility.ForMenuBar(tabs, i =>
            i < screens.arraySize && screens.GetArrayElementAtIndex(i).objectReferenceValue != null);
        var shown = new List<string>();
        foreach (MenuTabDefinitionSO tab in bar)
        {
            if (tab != null)
                shown.Add(tab.TabId);
        }

        Assert.That(shown, Is.EqualTo(new[] { "chainlings", "inventory", "profile", "database" }));
    }

    private MenuTabDefinitionSO Tab(string id, PlayerMenuTabVisibilityRule rule, string featureKey)
    {
        var tab = ScriptableObject.CreateInstance<MenuTabDefinitionSO>();
        created.Add(tab);
        var so = new SerializedObject(tab);
        so.FindProperty("tabId").stringValue = id;
        so.FindProperty("visibilityRule").enumValueIndex = (int)rule;
        so.FindProperty("featureKey").stringValue = featureKey;
        so.ApplyModifiedPropertiesWithoutUndo();
        return tab;
    }
}
