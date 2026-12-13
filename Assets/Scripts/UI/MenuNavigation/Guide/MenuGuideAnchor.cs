using System.Collections.Generic;
using UnityEngine;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// Names a spot in the Player Menu that a tutorial can point at (e.g. "hub.ram_shop" on the RAM row). The
    /// <see cref="MenuNarrativeOverlay"/> frames the anchor's <see cref="Target"/> while it is on screen.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class MenuGuideAnchor : MonoBehaviour
    {
        private static readonly List<MenuGuideAnchor> Active = new List<MenuGuideAnchor>();

        [SerializeField] private string anchorId = "";
        [Tooltip("The rect to frame. Empty: this object's own rect.")]
        [SerializeField] private RectTransform target;

        public string AnchorId => anchorId;
        public RectTransform Target => target != null ? target : (RectTransform)transform;

        private void OnEnable()
        {
            if (!Active.Contains(this))
                Active.Add(this);
        }

        private void OnDisable()
        {
            Active.Remove(this);
        }

        /// <summary>The visible anchor with <paramref name="id"/>, if one is on screen.</summary>
        public static bool TryFind(string id, out RectTransform rect) => TryFind(id, null, out rect);

        /// <summary>
        /// The visible anchor with <paramref name="id"/> under the same root canvas as <paramref name="scope"/> (the
        /// overlay's own menu); any visible anchor when <paramref name="scope"/> is null. Another menu instance with the
        /// same ids (one whose canvas isn't laid out) would put the frame somewhere else entirely.
        /// </summary>
        public static bool TryFind(string id, Component scope, out RectTransform rect)
        {
            rect = null;
            if (string.IsNullOrWhiteSpace(id))
                return false;
            Canvas scopeRoot = RootCanvas(scope);
            for (int i = Active.Count - 1; i >= 0; i--)
            {
                MenuGuideAnchor anchor = Active[i];
                if (anchor == null)
                {
                    Active.RemoveAt(i);
                    continue;
                }

                if (!anchor.isActiveAndEnabled || !string.Equals(anchor.anchorId, id.Trim(), System.StringComparison.OrdinalIgnoreCase))
                    continue;
                if (scopeRoot != null && RootCanvas(anchor) != scopeRoot)
                    continue;

                rect = anchor.Target;
                return true;
            }

            return false;
        }

        private static Canvas RootCanvas(Component node)
        {
            if (node == null)
                return null;
            Canvas canvas = node.GetComponentInParent<Canvas>(true);
            return canvas != null ? canvas.rootCanvas : null;
        }
    }
}
