using System.Collections.Generic;
using System.Reflection;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace SignalJam.UI.MenuNavigation.Editor.Tests
{
    /// <summary>
    /// The menu guide frames the anchor in its own menu. Another menu instance with the same anchor ids (a second
    /// PlayerMenuRoot whose canvas isn't laid out) must not win just because it registered last.
    /// </summary>
    public class MenuGuideAnchorTests
    {
        private readonly List<GameObject> roots = new List<GameObject>();

        private static List<MenuGuideAnchor> Registry() =>
            (List<MenuGuideAnchor>)typeof(MenuGuideAnchor).GetField("Active", BindingFlags.Static | BindingFlags.NonPublic).GetValue(null);

        [TearDown]
        public void TearDown()
        {
            foreach (GameObject root in roots)
            {
                foreach (MenuGuideAnchor anchor in root.GetComponentsInChildren<MenuGuideAnchor>(true))
                    Registry().Remove(anchor);
                Object.DestroyImmediate(root);
            }
            roots.Clear();
        }

        private (Canvas canvas, RectTransform target) Menu(string name)
        {
            var root = new GameObject(name, typeof(RectTransform), typeof(Canvas));
            roots.Add(root);
            var row = new GameObject("Ram", typeof(RectTransform));
            row.transform.SetParent(root.transform, false);
            var hit = new GameObject("HitArea", typeof(RectTransform));
            hit.transform.SetParent(row.transform, false);
            MenuGuideAnchor anchor = row.AddComponent<MenuGuideAnchor>();
            var so = new SerializedObject(anchor);
            so.FindProperty("anchorId").stringValue = "hub.ram_shop";
            so.FindProperty("target").objectReferenceValue = hit.transform;
            so.ApplyModifiedPropertiesWithoutUndo();
            // Edit Mode doesn't run OnEnable: register the way it would.
            Registry().Add(anchor);
            return (root.GetComponent<Canvas>(), (RectTransform)hit.transform);
        }

        [Test]
        public void TryFind_WithAScope_ReturnsTheAnchorInTheScopesOwnMenu()
        {
            (Canvas live, RectTransform liveTarget) = Menu("LiveMenu");
            var overlay = new GameObject("NarrativeOverlay", typeof(RectTransform));
            overlay.transform.SetParent(live.transform, false);
            (Canvas _, RectTransform strayTarget) = Menu("StrayMenu");   // registered last

            Assert.That(MenuGuideAnchor.TryFind("hub.ram_shop", overlay.transform, out RectTransform found), Is.True);
            Assert.That(found, Is.SameAs(liveTarget), "the overlay's own menu, not the one registered last");

            Assert.That(MenuGuideAnchor.TryFind("hub.ram_shop", out RectTransform any), Is.True);
            Assert.That(any, Is.SameAs(strayTarget), "without a scope the old rule holds: the last registered");
        }
    }
}
