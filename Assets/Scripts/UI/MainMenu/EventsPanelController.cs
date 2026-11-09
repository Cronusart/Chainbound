using Chainbound.Combat;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

[DisallowMultipleComponent]
public sealed class EventsPanelController : MainMenuPanelControllerBase
{
    [SerializeField] private MainMenuEventsFeedSO feed;
    [SerializeField] private TMP_Text titleLabel;
    [SerializeField] private TMP_Text bodyLabel;
    [SerializeField] private Button claimButton;
    [SerializeField] private TMP_Text claimLabel;
    private DailyLoginRewardService service;
    private bool showingReceipt;
    public event System.Action NavigationChanged;
    private long lastSecond = -1;

    protected override void OnPanelOpening()
    {
        base.OnPanelOpening();
        showingReceipt = false;
        if (feed != null)
        {
            titleLabel.text = feed.title;
            bodyLabel.text = feed.body;
        }
        service = DailyLoginRewardService.EnsureInstance();
        service.OnStatusChanged += Render;
        claimButton.onClick.AddListener(Claim);
        Render();
        _ = service.RefreshAsync();
    }

    protected override void OnPanelClosing()
    {
        Unsubscribe();
        base.OnPanelClosing();
    }

    protected override void OnDestroy()
    {
        Unsubscribe();
        base.OnDestroy();
    }

    private void Unsubscribe()
    {
        if (service != null) service.OnStatusChanged -= Render;
        if (claimButton != null) claimButton.onClick.RemoveListener(Claim);
    }

    public override void ClosePanel()
    {
        if (service == null || !service.Busy) base.ClosePanel();
    }

    private async void Claim()
    {
        var gift = await service.ClaimAsync();
        if (this == null || !IsOpen || gift == null || gift.already_claimed) return;
        if (gift.ok)
        {
            showingReceipt = true;
            titleLabel.text = "Daily gift received";
            string itemName = PlayerItemCatalogSeed.TryGet(gift.item_id, out var item) ? item.displayName : gift.item_id;
            bodyLabel.text = $"{gift.ram_amount} RAM\n{itemName} ×{gift.item_quantity}";
        }
        else
        {
            bodyLabel.text = (feed != null ? feed.body : "") + "\n\n" + (gift.error == "stack_full"
                ? "Your Signal Orb stack is full. Use one, then claim today's gift."
                : "Couldn’t confirm the daily gift. Please try again.");
        }
        Render();
    }

    private void Render()
    {
        var status = service.Status;
        bool available = service.CanClaim;
        bool countdown = status != null && status.enabled && status.unlocked && !string.IsNullOrEmpty(status.next_claim_at);
        bool wasUsable = claimButton.gameObject.activeSelf && claimButton.interactable;
        bool wasSelected = EventSystem.current != null && EventSystem.current.currentSelectedGameObject == claimButton.gameObject;
        claimButton.gameObject.SetActive((!showingReceipt && available) || countdown);
        claimButton.interactable = available && !service.Busy;
        claimLabel.text = service.Busy ? "Claiming…" : "Claim daily gift";
        lastSecond = -1;
        Update();
        RefreshNavigation();
        if (wasUsable != (claimButton.gameObject.activeSelf && claimButton.interactable)) NavigationChanged?.Invoke();
        if (wasSelected && !claimButton.IsInteractable()) EventSystem.current?.SetSelectedGameObject(FallbackSelection.gameObject);
    }

    private void Update()
    {
        if (service == null || !claimButton.gameObject.activeSelf || service.CanClaim) return;
        double remaining = service.SecondsUntilReset;
        if (double.IsInfinity(remaining)) return;
        long seconds = (long)System.Math.Ceiling(remaining);
        if (seconds == lastSecond) return;
        lastSecond = seconds;
        claimLabel.text = $"Next gift in {seconds / 3600:00}:{seconds / 60 % 60:00}:{seconds % 60:00}";
    }
}
