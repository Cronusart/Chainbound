using System.Collections;
using UnityEngine;
using UnityEngine.AI;

/// <summary>
/// Hides an NPC during time-of-day segments it is absent from.
/// While absent, the listed child objects are inactive, the listed colliders are off,
/// and the NPC holds position through a route override. The host stays enabled
/// so the NPC remains registered.
/// </summary>
[DisallowMultipleComponent]
[RequireComponent(typeof(NPCController))]
public class NPCTimeOfDayPresence : MonoBehaviour
{
    private const int ExitWalkAttempts = 3;
    private const float ExitArrivalDistance = 1.5f;

    [Tooltip("Segments the NPC is present in. None means always present.")]
    [SerializeField] private TimeSegmentMask presentSegments = TimeSegmentMask.All;

    [Header("Hidden While Absent")]
    [Tooltip("Interaction child objects. Deactivated as soon as the NPC starts leaving.")]
    [SerializeField] private GameObject[] interactionObjects = new GameObject[0];

    [Tooltip("Visual child objects (visual, silhouette, shadow). Deactivated once the NPC has left.")]
    [SerializeField] private GameObject[] visualObjects = new GameObject[0];

    [Tooltip("Solid colliders disabled while the NPC is absent.")]
    [SerializeField] private Collider[] solidColliders = new Collider[0];

    [Header("Exit")]
    [Tooltip("Optional waypoint the NPC walks to before hiding, and reappears at.")]
    [SerializeField] private string exitWaypointId = "";

    [Tooltip("Longest time the NPC may spend walking to the exit before it is hidden anyway.")]
    [SerializeField] private float exitTimeoutSeconds = 20f;

    [Tooltip("Optional time-of-day source. Must implement ITimeOfDayService. Auto-resolves TimeOfDayManager when left empty.")]
    [SerializeField] private MonoBehaviour timeOfDaySourceOverride;

    private NPCController controller;
    private ITimeOfDayService timeService;
    private RouteOverrideHandle absentHold;
    private RouteOverrideHandle exitOverride;
    private Coroutine leaveCoroutine;
    private bool isPresent = true;

    public TimeSegmentMask PresentSegments => presentSegments;
    public string ExitWaypointId => exitWaypointId != null ? exitWaypointId.Trim() : "";
    public bool IsPresent => isPresent;

    public bool IsPresentIn(TimeSegment segment)
    {
        return TimeOfDayPredicateUtility.MatchesSegments(presentSegments, segment);
    }

    private void Awake()
    {
        controller = GetComponent<NPCController>();
    }

    private void OnEnable()
    {
        TimeOfDayManager.OnInstanceAvailable += HandleTimeOfDayAvailable;
    }

    private void Start()
    {
        Bind(ResolveTimeOfDayService());
    }

    private void OnDisable()
    {
        TimeOfDayManager.OnInstanceAvailable -= HandleTimeOfDayAvailable;
        Bind(null);
    }

    /// <summary>
    /// Subscribes to a time-of-day source and applies its current segment immediately.
    /// </summary>
    public void Bind(ITimeOfDayService service)
    {
        if (timeService == service)
            return;

        if (timeService != null)
        {
            timeService.OnSegmentChanged -= HandleSegmentChanged;
            timeService.OnHoldChanged -= HandleHoldChanged;
        }

        timeService = service;
        if (timeService == null)
            return;

        timeService.OnSegmentChanged += HandleSegmentChanged;
        timeService.OnHoldChanged += HandleHoldChanged;
        ApplyImmediate(timeService.CurrentSegment);
    }

    // A hold moves the clock to its forced segment without raising OnSegmentChanged.
    private void HandleHoldChanged(bool isHeld, string reason)
    {
        if (timeService != null)
            HandleSegmentChanged(timeService.CurrentSegment, timeService.CurrentSegment);
    }

    /// <summary>
    /// Shows or hides the NPC for a segment without walking it to its exit.
    /// </summary>
    public void ApplyImmediate(TimeSegment segment)
    {
        StopLeaving();
        SetPresent(IsPresentIn(segment));
    }

    private void HandleTimeOfDayAvailable(TimeOfDayManager manager)
    {
        if (timeOfDaySourceOverride == null)
            Bind(manager);
    }

    private void HandleSegmentChanged(TimeSegment previous, TimeSegment current)
    {
        bool shouldBePresent = IsPresentIn(current);
        if (shouldBePresent)
        {
            if (isPresent && leaveCoroutine == null)
                return;

            StopLeaving();
            if (!isPresent)
                WarpToExit();
            SetPresent(true);
            return;
        }

        if (!isPresent || leaveCoroutine != null)
            return;

        // The exit walk needs a running NavMeshAgent, so outside Play mode the NPC is hidden at once.
        if (!isActiveAndEnabled || !Application.isPlaying)
        {
            SetPresent(false);
            return;
        }

        leaveCoroutine = StartCoroutine(LeaveRoutine());
    }

    private IEnumerator LeaveRoutine()
    {
        // Let a conversation in progress finish before the NPC walks off.
        NPCInteractionSessionService sessions = NPCInteractionSessionService.Instance;
        while (sessions != null && sessions.TryGetActiveSessionId(controller, out _))
            yield return null;

        SetActive(interactionObjects, false);

        if (HasExitWaypoint())
        {
            exitOverride = controller.AcquireRouteOverride(RouteOverrideMode.DisableAutonomy, "time-of-day exit");

            // The agent can report arrival before a freshly requested path exists, so the
            // walk is asked for again while the NPC is still short of its exit.
            for (int attempt = 0; attempt < ExitWalkAttempts && !IsAtExit(); attempt++)
            {
                yield return null;
                yield return controller.MoveToWaypoint(ExitWaypointId, Mathf.Max(1f, exitTimeoutSeconds));
            }
        }

        leaveCoroutine = null;
        SetPresent(false);
        ReleaseExitOverride();
    }

    private void StopLeaving()
    {
        if (leaveCoroutine == null)
            return;

        StopCoroutine(leaveCoroutine);
        leaveCoroutine = null;
        ReleaseExitOverride();
    }

    private void ReleaseExitOverride()
    {
        exitOverride?.Release();
        exitOverride = null;
    }

    private void SetPresent(bool present)
    {
        isPresent = present;
        SetActive(interactionObjects, present);
        SetActive(visualObjects, present);

        for (int i = 0; i < solidColliders.Length; i++)
        {
            if (solidColliders[i] != null)
                solidColliders[i].enabled = present;
        }

        // Route overrides drive the NavMeshAgent, which only exists on the NavMesh in Play mode.
        if (!Application.isPlaying || controller == null)
            return;

        if (present)
        {
            absentHold?.Release();
            absentHold = null;
        }
        else if (absentHold == null || absentHold.IsReleased)
        {
            absentHold = controller.AcquireRouteOverride(RouteOverrideMode.ForceHoldPosition, "absent for time of day");
        }
    }

    private void WarpToExit()
    {
        if (!Application.isPlaying || !HasExitWaypoint())
            return;

        NavMeshAgent agent = GetComponent<NavMeshAgent>();
        NPCWaypointMarker marker = NPCWaypointRegistry.Instance.GetWaypoint(ExitWaypointId);
        if (agent != null && agent.enabled && marker != null)
            agent.Warp(marker.Position);
    }

    private bool IsAtExit()
    {
        NPCWaypointMarker marker = NPCWaypointRegistry.Instance.GetWaypoint(ExitWaypointId);
        if (marker == null)
            return true;

        Vector3 offset = marker.Position - transform.position;
        offset.y = 0f;
        return offset.sqrMagnitude <= ExitArrivalDistance * ExitArrivalDistance;
    }

    private bool HasExitWaypoint()
    {
        return !string.IsNullOrEmpty(ExitWaypointId) &&
               NPCWaypointRegistry.Instance.IsRegistered(ExitWaypointId);
    }

    private ITimeOfDayService ResolveTimeOfDayService()
    {
        if (timeOfDaySourceOverride != null)
            return timeOfDaySourceOverride as ITimeOfDayService;

        // A missing manager is picked up later through OnInstanceAvailable.
        return FindFirstObjectByType<TimeOfDayManager>();
    }

    private static void SetActive(GameObject[] objects, bool active)
    {
        for (int i = 0; i < objects.Length; i++)
        {
            if (objects[i] != null && objects[i].activeSelf != active)
                objects[i].SetActive(active);
        }
    }

    private void OnValidate()
    {
        if (timeOfDaySourceOverride != null && !(timeOfDaySourceOverride is ITimeOfDayService))
        {
            Debug.LogWarning(
                "[NPCTimeOfDayPresence] Time Of Day Source Override must implement ITimeOfDayService.",
                this);
        }

        for (int i = 0; i < visualObjects.Length; i++)
        {
            if (visualObjects[i] == gameObject)
                Debug.LogWarning("[NPCTimeOfDayPresence] Never hide the host. List its child objects instead.", this);
        }
    }
}
