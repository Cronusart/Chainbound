using Chainbound.Combat;
using UnityEngine;

public sealed class DailyLoginTreeGift : MonoBehaviour
{
    [SerializeField] private GameObject box;

    private void Awake()
    {
        // The imported mesh pivot sits on a corner. Center targeting on the visible box.
        var renderer = box.GetComponentInChildren<Renderer>(true);
        var volume = new GameObject("Daily gift interaction");
        volume.layer = gameObject.layer;
        volume.transform.SetParent(box.transform, false);
        volume.transform.position = renderer.transform.TransformPoint(renderer.localBounds.center);
        var trigger = volume.AddComponent<BoxCollider>();
        trigger.isTrigger = true;
        var localBounds = renderer.localBounds;
        volume.transform.rotation = renderer.transform.rotation;
        Vector3 worldSize = Vector3.Scale(localBounds.size, renderer.transform.lossyScale);
        Vector3 scale = volume.transform.lossyScale;
        trigger.size = new Vector3((Mathf.Abs(worldSize.x) + 1.8f) / Mathf.Abs(scale.x),
            (Mathf.Abs(worldSize.y) + 1f) / Mathf.Abs(scale.y), (Mathf.Abs(worldSize.z) + 1.8f) / Mathf.Abs(scale.z));
        volume.AddComponent<InteractableObject>().AddInteractionListener(Claim);
    }

    public async void Claim()
    {
        var service = DailyLoginRewardService.EnsureInstance();
        if (service.Busy || !service.CanClaim) return;
        InputLockHandle handle = default;
        try
        {
            if (InputLockService.Instance != null)
                handle = InputLockService.Instance.AcquireLock("Daily gift", InputLockChannel.All, this);
            var gift = await service.ClaimAsync();
            if (this != null && gift != null)
                ItemObtainPresenter.Instance.ShowDailyGiftResult(gift);
        }
        finally
        {
            if (handle.IsValid) handle.Release();
        }
    }
}
