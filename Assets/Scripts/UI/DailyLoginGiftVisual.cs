using Chainbound.Combat;
using UnityEngine;

public sealed class DailyLoginGiftVisual : MonoBehaviour
{
    [SerializeField] private GameObject box;
    private DailyLoginRewardService service;
    private void OnEnable()
    {
        service = DailyLoginRewardService.EnsureInstance();
        service.OnStatusChanged += Render;
        box.SetActive(false);
        _ = service.RefreshAsync();
    }

    private void OnDisable()
    {
        if (service != null) service.OnStatusChanged -= Render;
    }

    private void Render()
    {
        bool available = service.CanClaim;
        if (box.activeSelf == available) return;
        box.SetActive(available);
        if (available && box.TryGetComponent<SyncedOutlineFrameAnimator>(out var animation) && animation.isActiveAndEnabled)
            animation.Play();
    }
}
