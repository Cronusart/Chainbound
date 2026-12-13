using System;
using DG.Tweening;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// The way into the RAM shop from the Player Menu hub: the RAM row on the right-hand info panel. While the shop is
    /// locked the row only shows the balance (not selectable, no hint); once it unlocks it gains a "SHOP" hint, Right on
    /// the tab list reaches it, A or a tap opens the shop, and Left returns to the tab the player came from.
    /// The menu controller owns it: it sets availability and the return target, and listens for <see cref="Clicked"/>.
    /// </summary>
    [DisallowMultipleComponent]
    [RequireComponent(typeof(Button))]
    public sealed class RamShopHubEntry : MonoBehaviour
    {
        [SerializeField] private Button button;
        [Tooltip("The SHOP hint, shown only while the shop is unlocked.")]
        [SerializeField] private GameObject shopHint;
        [Tooltip("Scaled in a short pop when the entry unlocks while the hub is on screen.")]
        [SerializeField] private RectTransform popTarget;
        [SerializeField] private string guideAnchorId = "hub.ram_shop";

        private bool available;
        private bool initialized;
        private bool wired;
        private Tween pop;

        public event Action Clicked;

        public Button Button => button != null ? button : button = GetComponent<Button>();
        public bool IsAvailable => available;
        public string GuideAnchorId => guideAnchorId;

        private void Awake()
        {
            EnsureWired();
        }

        private void OnDestroy()
        {
            if (wired && button != null)
                button.onClick.RemoveListener(HandleClick);
            pop?.Kill();
        }

        /// <summary>Hooks the button once: from Awake, or from the first availability update (Edit Mode runs no Awake).</summary>
        private void EnsureWired()
        {
            if (wired || Button == null)
                return;
            Button.onClick.AddListener(HandleClick);
            wired = true;
        }

        private void OnDisable()
        {
            pop?.Kill(complete: true);
        }

        /// <summary>
        /// Unlocked: selectable and tappable with the SHOP hint. Locked: a plain balance row. <paramref name="announce"/>
        /// plays a short pop when it just unlocked in view.
        /// </summary>
        public void SetAvailable(bool value, bool announce)
        {
            EnsureWired();
            bool unlockedNow = initialized && value && !available;
            available = value;
            initialized = true;
            Button.interactable = value;
            // A locked row takes no raycasts: a tap would otherwise pull focus onto it (pointer enter selects).
            if (Button.targetGraphic != null)
                Button.targetGraphic.raycastTarget = value;
            if (shopHint != null)
                shopHint.SetActive(value);

            if (unlockedNow && announce && isActiveAndEnabled)
                PlayPop();
        }

        /// <summary>Where Left goes from the entry: the tab that had focus before Right was pressed.</summary>
        public void SetReturnTarget(Selectable target)
        {
            Navigation navigation = Button.navigation;
            navigation.mode = Navigation.Mode.Explicit;
            navigation.selectOnLeft = target;
            navigation.selectOnRight = null;
            navigation.selectOnUp = null;
            navigation.selectOnDown = null;
            Button.navigation = navigation;
        }

        private void HandleClick()
        {
            if (available)
                Clicked?.Invoke();
        }

        private void PlayPop()
        {
            RectTransform target = popTarget != null ? popTarget : (RectTransform)transform;
            pop?.Kill(complete: true);
            target.localScale = Vector3.one;
            pop = target.DOPunchScale(new Vector3(0.18f, 0.18f, 0f), 0.45f, 6, 0.6f).SetUpdate(true);
        }
    }
}
