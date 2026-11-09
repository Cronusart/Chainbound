using UnityEngine;

/// <summary>
/// Scene-local binding for a reusable fog profile. The persistent
/// TimeOfDayVisualApplier remains the only RenderSettings writer.
/// </summary>
[DisallowMultipleComponent]
public sealed class SceneFogOverride : MonoBehaviour
{
    [SerializeField] private FogVisualProfileSO profile;
    [SerializeField] private int priority = 100;

    private FogOverrideHandle handle;
    private TimeOfDayVisualApplier boundApplier;

    public FogVisualProfileSO Profile => profile;
    public int Priority => priority;

    private void OnEnable()
    {
        if (!Application.isPlaying)
            return;

        TimeOfDayVisualApplier.ActiveWriterChanged += HandleActiveWriterChanged;
        Bind(TimeOfDayVisualApplier.ActiveWriter);
    }

    private void OnDisable()
    {
        TimeOfDayVisualApplier.ActiveWriterChanged -= HandleActiveWriterChanged;
        Release();
    }

    private void HandleActiveWriterChanged(TimeOfDayVisualApplier applier)
    {
        Bind(applier);
    }

    private void Bind(TimeOfDayVisualApplier applier)
    {
        if (boundApplier == applier && handle.IsValid && !handle.IsReleased)
            return;

        Release();
        if (applier == null || profile == null)
            return;

        boundApplier = applier;
        handle = applier.AcquireFogOverride(this, profile, priority);
    }

    private void Release()
    {
        handle.Release();
        handle = default;
        boundApplier = null;
    }
}
