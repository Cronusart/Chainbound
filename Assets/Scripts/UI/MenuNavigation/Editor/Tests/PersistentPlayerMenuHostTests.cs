using System.Reflection;
using NUnit.Framework;
using UnityEngine;

namespace SignalJam.UI.MenuNavigation.Editor.Tests
{
    /// <summary>
    /// The host re-normalizes its menu on every access. A menu whose canvas is a root canvas sizes its own rect, and
    /// stretching it under the host collapsed the layout until the canvas's next update; the narrative guide frame,
    /// measured in LateUpdate, then landed half a screen off.
    /// </summary>
    public class PersistentPlayerMenuHostTests
    {
        private static void Normalize(PersistentPlayerMenuHost host, PlayerMenuController menu) =>
            typeof(PersistentPlayerMenuHost).GetMethod("NormalizeMenuTransform", BindingFlags.Instance | BindingFlags.NonPublic)
                .Invoke(host, new object[] { menu });

        [Test]
        public void Normalize_LeavesARootCanvasMenusRectToItsCanvas()
        {
            var hostObject = new GameObject("MenuHost_NormalizeTest");
            try
            {
                var host = hostObject.AddComponent<PersistentPlayerMenuHost>();
                var menuObject = new GameObject("PlayerMenuRoot_NormalizeTest", typeof(RectTransform), typeof(Canvas));
                menuObject.transform.SetParent(hostObject.transform, false);
                var menu = menuObject.AddComponent<PlayerMenuController>();
                var rect = (RectTransform)menuObject.transform;
                rect.anchorMin = rect.anchorMax = Vector2.zero;
                rect.sizeDelta = new Vector2(1920f, 1080f);
                Assert.That(menuObject.GetComponent<Canvas>().isRootCanvas, Is.True);

                Normalize(host, menu);
                Assert.That(rect.anchorMax, Is.EqualTo(Vector2.zero), "no stretch under a host with no rect of its own");
                Assert.That(rect.rect.size, Is.EqualTo(new Vector2(1920f, 1080f)), "the canvas-driven size survives");
            }
            finally
            {
                Object.DestroyImmediate(hostObject);
            }
        }
    }
}
