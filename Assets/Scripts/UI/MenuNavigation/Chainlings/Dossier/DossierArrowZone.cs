using System;
using UnityEngine;
using UnityEngine.EventSystems;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// A touch/mouse-only arrow on a dossier row. It is not a Selectable, so gamepad left/right still turns pages; a tap
    /// steps the row's option instead of pressing the row.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class DossierArrowZone : MonoBehaviour, IPointerClickHandler
    {
        [Tooltip("-1 steps to the previous option, +1 to the next.")]
        [SerializeField] private int step = 1;

        public event Action<int> Clicked;

        public int Step => step;

        public void OnPointerClick(PointerEventData eventData)
        {
            if (eventData != null && eventData.button != PointerEventData.InputButton.Left)
                return;
            Clicked?.Invoke(step);
        }
    }
}
