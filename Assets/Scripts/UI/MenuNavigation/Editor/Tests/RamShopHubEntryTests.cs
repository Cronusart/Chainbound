using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation.Editor.Tests
{
    /// <summary>The way into the RAM shop from the hub: the RAM row on the right-hand info panel.</summary>
    public sealed class RamShopHubEntryTests
    {
        private const string RootPath = "Assets/Prefabs/UI/PlayerMenu/PlayerMenuRoot.prefab";

        [Test]
        public void PlayerMenuRoot_HasTheEntryOnTheRamRowAndNoShopTab()
        {
            GameObject root = PrefabUtility.LoadPrefabContents(RootPath);
            try
            {
                PlayerMenuController controller = root.GetComponentInChildren<PlayerMenuController>(true);
                RamShopHubEntry entry = root.GetComponentInChildren<RamShopHubEntry>(true);
                Assert.That(entry, Is.Not.Null, "the RAM row carries a RamShopHubEntry");
                Assert.That(entry.transform.name, Is.EqualTo("Ram"));
                Assert.That(entry.transform.parent.name, Is.EqualTo("RightInfoPanel"));

                var controllerSo = new SerializedObject(controller);
                Assert.That(controllerSo.FindProperty("ramShopEntry").objectReferenceValue, Is.SameAs(entry));

                Button button = entry.Button;
                Assert.That(button.transition, Is.EqualTo(Selectable.Transition.None), "a locked row doesn't tint grey");
                Assert.That(button.interactable, Is.False, "off until the shop unlocks");
                Transform hint = entry.transform.Find("ShopHint");
                Assert.That(hint, Is.Not.Null);
                Assert.That(hint.gameObject.activeSelf, Is.False, "the SHOP hint shows only once unlocked");

                Assert.That(button.targetGraphic, Is.Not.Null);
                Assert.That(button.targetGraphic.raycastTarget, Is.False, "a locked row takes no taps");
                Rect hit = button.targetGraphic.rectTransform.rect;
                Assert.That(Mathf.Min(hit.width, hit.height), Is.GreaterThanOrEqualTo(60f), "thumb-sized touch target");
                LayoutElement hitLayout = button.targetGraphic.GetComponent<LayoutElement>();
                Assert.That(hitLayout != null && hitLayout.ignoreLayout, Is.True, "the hit area doesn't move the row");

                Component motion = entry.GetComponents<MonoBehaviour>().FirstOrDefault(c => c != null && c.GetType().Name == "UiSelectableMotion");
                Assert.That(motion, Is.Not.Null, "focus motion like the tabs");
                Assert.That(new SerializedObject(motion).FindProperty("targetTransform").objectReferenceValue, Is.SameAs(entry.transform),
                    "the motion scales the row, not a tab");

                MenuTabBar tabBar = root.GetComponentInChildren<MenuTabBar>(true);
                Assert.That(tabBar.GetComponentsInChildren<Button>(true).Any(b => b.name == "RamShopTabButton"), Is.False,
                    "the shop is never a tab");
            }
            finally
            {
                PrefabUtility.UnloadPrefabContents(root);
            }
        }

        [Test]
        public void Entry_IsSelectableOnlyWhileAvailableAndLeftReturnsToTheTab()
        {
            var host = new GameObject("EntryHost", typeof(RectTransform));
            try
            {
                var tab = new GameObject("Tab", typeof(RectTransform), typeof(Image), typeof(Button)).GetComponent<Button>();
                tab.transform.SetParent(host.transform, false);
                var row = new GameObject("Ram", typeof(RectTransform), typeof(Image), typeof(Button), typeof(RamShopHubEntry));
                row.transform.SetParent(host.transform, false);
                var hint = new GameObject("ShopHint", typeof(RectTransform));
                hint.transform.SetParent(row.transform, false);
                RamShopHubEntry entry = row.GetComponent<RamShopHubEntry>();
                row.GetComponent<Button>().targetGraphic = row.GetComponent<Image>();
                var so = new SerializedObject(entry);
                so.FindProperty("button").objectReferenceValue = row.GetComponent<Button>();
                so.FindProperty("shopHint").objectReferenceValue = hint;
                so.ApplyModifiedPropertiesWithoutUndo();

                entry.SetAvailable(false, announce: false);
                Assert.That(entry.Button.interactable, Is.False);
                Assert.That(entry.Button.targetGraphic.raycastTarget, Is.False, "locked: taps pass through");
                Assert.That(hint.activeSelf, Is.False);

                entry.SetAvailable(true, announce: false);
                Assert.That(entry.Button.interactable, Is.True);
                Assert.That(entry.Button.targetGraphic.raycastTarget, Is.True);
                Assert.That(hint.activeSelf, Is.True);

                entry.SetReturnTarget(tab);
                Assert.That(entry.Button.navigation.mode, Is.EqualTo(Navigation.Mode.Explicit));
                Assert.That(entry.Button.navigation.selectOnLeft, Is.SameAs(tab));
                Assert.That(entry.Button.navigation.selectOnRight, Is.Null);

                int clicks = 0;
                entry.Clicked += () => clicks++;
                entry.Button.onClick.Invoke();
                Assert.That(clicks, Is.EqualTo(1));
                entry.SetAvailable(false, announce: false);
                entry.Button.onClick.Invoke();
                Assert.That(clicks, Is.EqualTo(1), "a locked row opens nothing");
            }
            finally
            {
                Object.DestroyImmediate(host);
            }
        }

        [Test]
        public void TabBar_KeepsRightOnTheSideTargetWhenItRebuildsItsNavigation()
        {
            var host = new GameObject("TabBarHost", typeof(RectTransform));
            try
            {
                var bar = host.AddComponent<MenuTabBar>();
                var tabs = new List<Button>();
                var so = new SerializedObject(bar);
                SerializedProperty bindings = so.FindProperty("bindings");
                bindings.arraySize = 3;
                for (int i = 0; i < 3; i++)
                {
                    var tab = new GameObject("Tab" + i, typeof(RectTransform), typeof(Image), typeof(Button)).GetComponent<Button>();
                    tab.transform.SetParent(host.transform, false);
                    tabs.Add(tab);
                    bindings.GetArrayElementAtIndex(i).FindPropertyRelative("button").objectReferenceValue = tab;
                }

                so.ApplyModifiedPropertiesWithoutUndo();
                var side = new GameObject("Ram", typeof(RectTransform), typeof(Image), typeof(Button)).GetComponent<Button>();
                side.transform.SetParent(host.transform, false);

                bar.SetSideTarget(side);
                foreach (Button tab in tabs)
                    Assert.That(tab.navigation.selectOnRight, Is.SameAs(side), tab.name);

                // What enabling the bar or changing its tabs does: rebuild every tab's navigation.
                typeof(MenuTabBar).GetMethod("ConfigureVerticalNavigation", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic)
                    .Invoke(bar, null);
                foreach (Button tab in tabs)
                    Assert.That(tab.navigation.selectOnRight, Is.SameAs(side), tab.name + ": a rebuild keeps Right on the RAM entry");

                bar.SetSideTarget(null);
                foreach (Button tab in tabs)
                    Assert.That(tab.navigation.selectOnRight, Is.Null, tab.name + ": cleared with the shop locked");
            }
            finally
            {
                Object.DestroyImmediate(host);
            }
        }

        [Test]
        public void HubList_LinksRightToTheSideTargetWhileOneIsSet()
        {
            var host = new GameObject("NavHost", typeof(RectTransform));
            try
            {
                var context = host.AddComponent<MenuInputContextController>();
                var tabs = new List<Button>();
                for (int i = 0; i < 3; i++)
                {
                    var tab = new GameObject("Tab" + i, typeof(RectTransform), typeof(Image), typeof(Button)).GetComponent<Button>();
                    tab.transform.SetParent(host.transform, false);
                    tabs.Add(tab);
                }

                var side = new GameObject("Ram", typeof(RectTransform), typeof(Image), typeof(Button)).GetComponent<Button>();
                side.transform.SetParent(host.transform, false);

                var so = new SerializedObject(context);
                SerializedProperty order = so.FindProperty("navigationOrder");
                order.arraySize = tabs.Count;
                for (int i = 0; i < tabs.Count; i++)
                    order.GetArrayElementAtIndex(i).objectReferenceValue = tabs[i];
                so.FindProperty("configureExplicitNavigation").boolValue = true;
                so.ApplyModifiedPropertiesWithoutUndo();

                context.SetHubSideTarget(side);
                context.ConfigureNavigation();
                foreach (Button tab in tabs)
                    Assert.That(tab.navigation.selectOnRight, Is.SameAs(side), tab.name + ": Right reaches the RAM entry");
                Assert.That(tabs[1].navigation.selectOnUp, Is.SameAs(tabs[0]), "Up and Down still walk the list");

                // The hub is configured mid-entrance, before its panels turn interactable: the link must survive that.
                side.interactable = false;
                context.ConfigureNavigation();
                foreach (Button tab in tabs)
                    Assert.That(tab.navigation.selectOnRight, Is.SameAs(side), tab.name + ": kept through a non-interactable moment");

                // A locked shop: the menu controller clears the side target.
                side.interactable = true;
                context.SetHubSideTarget(null);
                context.ConfigureNavigation();
                foreach (Button tab in tabs)
                    Assert.That(tab.navigation.selectOnRight, Is.Null, tab.name + ": a locked entry isn't reachable");
            }
            finally
            {
                Object.DestroyImmediate(host);
            }
        }
    }
}
