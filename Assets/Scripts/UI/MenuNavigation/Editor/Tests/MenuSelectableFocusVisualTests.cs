using System.Reflection;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation.Editor.Tests
{
    /// <summary>
    /// A selectable focused when its menu closes gets no OnDeselect (inactive objects receive no events), so its ring
    /// used to stay on and show beside the real focus when the menu opened again (seen on the RAM shop's cards).
    /// </summary>
    public class MenuSelectableFocusVisualTests
    {
        private static void Call(MenuSelectableFocusVisual visual, string method) =>
            typeof(MenuSelectableFocusVisual).GetMethod(method, BindingFlags.Instance | BindingFlags.NonPublic).Invoke(visual, null);

        [Test]
        public void Ring_ClearsWhenDisabled_AndReturnsOnlyForTheCurrentSelection()
        {
            var card = new GameObject("FocusVisualTest", typeof(RectTransform), typeof(Image), typeof(Button));
            try
            {
                // Edit Mode runs no Awake or OnEnable: the public helper builds the ring.
                MenuSelectableFocusVisual visual = MenuSelectableFocusVisual.EnsureOn(card.GetComponent<Button>());
                Image ring = card.transform.Find("FocusFrame").GetComponent<Image>();

                visual.OnSelect(null);
                Assert.That(ring.enabled, Is.True, "focused");

                Call(visual, "OnDisable");
                Assert.That(ring.enabled, Is.False, "the menu closed with this card focused");

                Call(visual, "OnEnable");
                Assert.That(ring.enabled, Is.False, "the menu reopened with the focus elsewhere");
            }
            finally
            {
                Object.DestroyImmediate(card);
            }
        }
    }
}
