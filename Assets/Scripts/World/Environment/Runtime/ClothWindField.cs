using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// Feeds Environment/ClothWindLit: the scene's wind, and up to eight walkers the cloth reacts to.
/// Walkers are the active roots of objects carrying the player tag (hub avatars, the overworld player).
/// </summary>
[DisallowMultipleComponent]
public sealed class ClothWindField : MonoBehaviour
{
    public const int MaxWalkers = 8;

    private static readonly int WindId = Shader.PropertyToID("_ClothWind");
    private static readonly int WalkersId = Shader.PropertyToID("_ClothInteractors");
    private static readonly int WalkerCountId = Shader.PropertyToID("_ClothInteractorCount");

    [Tooltip("Direction the wind blows toward, in world XZ.")]
    [SerializeField] private Vector2 windDirection = new Vector2(1f, 0.35f);
    [SerializeField, Range(0f, 2f)] private float windStrength = 1f;
    [Tooltip("0 keeps the wind steady; 1 lets gusts drop it almost slack.")]
    [SerializeField, Range(0f, 1f)] private float gustiness = 0.6f;
    [SerializeField] private string walkerTag = "Player";
    [Tooltip("Seconds between searches for walkers. Their positions update every frame.")]
    [SerializeField] private float refreshInterval = 0.5f;

    private readonly List<Transform> walkers = new List<Transform>();
    private readonly Dictionary<Transform, Vector3> lastPositions = new Dictionary<Transform, Vector3>();
    private readonly Vector4[] slots = new Vector4[MaxWalkers];
    private float nextRefresh;

    private void OnEnable()
    {
        nextRefresh = 0f;
    }

    private void OnDisable()
    {
        Shader.SetGlobalFloat(WalkerCountId, 0f);
        Shader.SetGlobalVector(WindId, Vector4.zero);
    }

    private void LateUpdate()
    {
        if (Time.unscaledTime >= nextRefresh)
        {
            RefreshWalkers();
            nextRefresh = Time.unscaledTime + refreshInterval;
        }

        int count = Pack(walkers, lastPositions, Time.deltaTime, slots);
        Shader.SetGlobalVectorArray(WalkersId, slots);
        Shader.SetGlobalFloat(WalkerCountId, count);
        Shader.SetGlobalVector(WindId, WindVector(windDirection, windStrength, gustiness));
    }

    private void RefreshWalkers()
    {
        walkers.Clear();
        foreach (GameObject tagged in GameObject.FindGameObjectsWithTag(walkerTag))
        {
            GameObject root = PlayerRootResolver.ResolveCandidate(tagged, walkerTag);
            if (root != null && root.activeInHierarchy && !walkers.Contains(root.transform))
                walkers.Add(root.transform);
        }

        var stale = new List<Transform>();
        foreach (Transform known in lastPositions.Keys)
        {
            if (known == null || !walkers.Contains(known))
                stale.Add(known);
        }
        foreach (Transform gone in stale)
            lastPositions.Remove(gone);
    }

    /// <summary>
    /// Writes walker positions (xyz) and ground speeds (w) into <paramref name="slots"/>, at most
    /// <see cref="MaxWalkers"/>, clears the rest, and returns how many were written.
    /// </summary>
    public static int Pack(IReadOnlyList<Transform> walkers, Dictionary<Transform, Vector3> lastPositions,
        float deltaTime, Vector4[] slots)
    {
        int count = 0;
        for (int i = 0; i < walkers.Count && count < slots.Length; i++)
        {
            Transform walker = walkers[i];
            if (walker == null)
                continue;

            Vector3 position = walker.position;
            float speed = 0f;
            if (deltaTime > 0f && lastPositions.TryGetValue(walker, out Vector3 last))
                speed = new Vector2(position.x - last.x, position.z - last.z).magnitude / deltaTime;
            lastPositions[walker] = position;
            slots[count++] = new Vector4(position.x, position.y, position.z, speed);
        }

        for (int i = count; i < slots.Length; i++)
            slots[i] = Vector4.zero;
        return count;
    }

    /// <summary>Wind as the shader reads it: unit XZ direction, strength, gustiness 0..1.</summary>
    public static Vector4 WindVector(Vector2 direction, float strength, float gustiness)
    {
        Vector2 unit = direction.sqrMagnitude > 1e-6f ? direction.normalized : Vector2.zero;
        return new Vector4(unit.x, unit.y, Mathf.Max(0f, strength), Mathf.Clamp01(gustiness));
    }
}
