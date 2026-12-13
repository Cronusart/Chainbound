using System;
using Chainbound.Hub;
using UnityEngine;

/// <summary>
/// Press-to-enter gate for a gather ring. The local avatar is inside when their feet
/// pass HubGatherRing.IsInside. Stepping in shows the interact prompt. It does not join by itself.
/// </summary>
[DisallowMultipleComponent]
public sealed class HubGatherRingGate : MonoBehaviour, IInteractable
{
    [SerializeField] private HubGatherRing ring;
    [SerializeField] private InteractableIndicator indicator;
    [SerializeField] private string enterCaption = "Enter the Arena";
    [SerializeField] private string searchingCaption = "Queue status";

    public event Action LocalEntered;
    public event Action LocalExited;
    public event Action Interacted;

    public bool LocalInside { get; private set; }
    public HubGatherRing Ring => ring;

    Transform IInteractable.Transform => ring != null ? ring.transform : transform;

    bool IInteractable.IsInteractable
    {
        get
        {
            if (!LocalInside)
                return false;
            InputLockService locks = InputLockService.Instance;
            return locks == null || !locks.IsInteractionLocked;
        }
    }

    public void Bind(HubGatherRing target)
    {
        ring = target;
    }

    private void Awake()
    {
        if (ring == null)
            ring = GetComponentInChildren<HubGatherRing>(true);
        if (indicator == null)
            indicator = GetComponentInChildren<InteractableIndicator>(true);
    }

    private void OnDisable()
    {
        if (!LocalInside)
            return;
        LocalInside = false;
        InteractableRegistry.Instance?.Unregister(this);
        indicator?.SetInRange(false);
    }

    private void Update()
    {
        Poll();
    }

    /// <summary>Re-reads the local avatar against the ring. Edit Mode tests call this directly.</summary>
    public void Poll()
    {
        if (ring == null)
            return;

        InteractableRegistry registry = InteractableRegistry.Instance;
        Transform avatar = registry != null ? registry.PlayerTransform : null;
        bool inside = avatar != null && HubGatherRing.IsInside(ring.transform.position, ring.Radius, avatar.position);
        if (inside == LocalInside)
        {
            RefreshCaption();
            return;
        }

        LocalInside = inside;
        if (inside)
        {
            registry.Register(this);
            indicator?.SetInRange(true);
            RefreshCaption();
            LocalEntered?.Invoke();
        }
        else
        {
            registry.Unregister(this);
            indicator?.SetInRange(false);
            LocalExited?.Invoke();
        }
    }

    public void SetSearchingCaption(bool searching)
    {
        RefreshCaption(searching);
    }

    void IInteractable.Interact()
    {
        if (!((IInteractable)this).IsInteractable)
            return;
        Interacted?.Invoke();
    }

    private void RefreshCaption()
    {
        bool searching = ring != null && ring.Searching;
        RefreshCaption(searching);
    }

    private void RefreshCaption(bool searching)
    {
        if (indicator == null)
            return;
        indicator.SetCaption(searching ? searchingCaption : enterCaption);
    }
}
