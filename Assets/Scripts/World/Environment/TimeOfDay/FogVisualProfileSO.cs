using UnityEngine;

/// <summary>
/// Selects how a scene or temporary presentation layer should treat fog.
/// </summary>
public enum FogOverrideMode
{
    InheritTimeOfDay = 0,
    Disabled = 1,
    Fixed = 2,
    TimeOfDayScaled = 3
}

/// <summary>
/// Data-driven fog presentation that can temporarily override the persistent
/// time-of-day writer without introducing another RenderSettings owner.
/// </summary>
[CreateAssetMenu(fileName = "FogVisualProfile", menuName = "Chainbound/World/Time of Day/Fog Visual Profile")]
public sealed class FogVisualProfileSO : ScriptableObject
{
    [SerializeField] private FogOverrideMode mode = FogOverrideMode.InheritTimeOfDay;

    [Header("Fixed Fog")]
    [SerializeField] private FogMode fixedFogMode = FogMode.ExponentialSquared;
    [SerializeField, Min(0f)] private float fixedDensity = 0.001f;
    [SerializeField] private Color fixedColor = new Color(0.5f, 0.5f, 0.55f, 1f);
    [SerializeField, Min(0f)] private float fixedLinearStart = 10f;
    [SerializeField, Min(0f)] private float fixedLinearEnd = 100f;

    [Header("Time-of-Day Scaling")]
    [SerializeField, Min(0f)] private float densityMultiplier = 1f;
    [Tooltip("RGB is the tint and alpha is its blend strength.")]
    [SerializeField] private Color tint = new Color(1f, 1f, 1f, 0f);

    public FogOverrideMode Mode => mode;
    public FogMode FixedFogMode => fixedFogMode;
    public float FixedDensity => fixedDensity;
    public Color FixedColor => fixedColor;
    public float FixedLinearStart => fixedLinearStart;
    public float FixedLinearEnd => fixedLinearEnd;
    public float DensityMultiplier => densityMultiplier;
    public Color Tint => tint;

    private void OnValidate()
    {
        fixedDensity = Mathf.Max(0f, fixedDensity);
        fixedLinearStart = Mathf.Max(0f, fixedLinearStart);
        fixedLinearEnd = Mathf.Max(fixedLinearStart, fixedLinearEnd);
        densityMultiplier = Mathf.Max(0f, densityMultiplier);
    }
}
