using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// Lights the fires nearest the camera's view with a few pooled point lights that flicker, so a
/// scene full of braziers and sconces pays for only a handful of real lights. Every fire glows
/// through its FireGlow halo anyway; the lights add the warm spill on the ground and walls
/// near where the player is looking.
/// </summary>
[DisallowMultipleComponent]
public sealed class FireLightPool : MonoBehaviour
{
    [SerializeField] private int lights = 4;
    [SerializeField] private float range = 14f;
    [SerializeField] private float intensity = 2.5f;
    [SerializeField] private Color colour = new Color(1f, 0.62f, 0.28f);
    [SerializeField, Range(0f, 1f)] private float flicker = 0.3f;
    [SerializeField] private float lift = 1.5f;
    [Tooltip("How far ahead of the camera the point it picks the nearest fires to is.")]
    [SerializeField] private float lookAhead = 30f;
    [SerializeField] private float reassignInterval = 0.5f;

    private readonly List<Vector3> spots = new List<Vector3>();
    private readonly List<int> nearest = new List<int>();
    private Light[] pool;
    private float nextAssign;

    /// <summary>Indices of up to count spots, nearest to from first.</summary>
    public static void Nearest(Vector3 from, IReadOnlyList<Vector3> spots, int count, List<int> into)
    {
        into.Clear();
        for (int i = 0; i < spots.Count; i++)
        {
            float d = (spots[i] - from).sqrMagnitude;
            int at = into.Count;
            while (at > 0 && (spots[into[at - 1]] - from).sqrMagnitude > d)
                at--;
            if (at >= count)
                continue;
            into.Insert(at, i);
            if (into.Count > count)
                into.RemoveAt(count);
        }
    }

    private void OnEnable()
    {
        if (pool != null)
            return;

        pool = new Light[Mathf.Max(0, lights)];
        for (int i = 0; i < pool.Length; i++)
        {
            var go = new GameObject("FireLight " + i);
            go.transform.SetParent(transform, false);
            var light = go.AddComponent<Light>();
            light.type = LightType.Point;
            light.color = colour;
            light.range = range;
            light.shadows = LightShadows.None;
            light.enabled = false;
            pool[i] = light;
        }
    }

    private void Update()
    {
        if (pool == null || pool.Length == 0)
            return;

        if (Time.time >= nextAssign)
        {
            nextAssign = Time.time + reassignInterval;
            Reassign();
        }

        float t = Time.time;
        for (int i = 0; i < pool.Length; i++)
        {
            if (!pool[i].enabled)
                continue;
            float n = Mathf.PerlinNoise(t * 3.1f + i * 7.3f, i * 1.7f) * 2f - 1f;
            pool[i].intensity = intensity * (1f + flicker * n);
        }
    }

    private void Reassign()
    {
        Camera cam = Camera.main;
        if (cam == null)
            return;

        spots.Clear();
        IReadOnlyList<FireSpot> fires = FireSpot.Active;
        for (int i = 0; i < fires.Count; i++)
            spots.Add(fires[i].transform.position);

        Vector3 look = cam.transform.position + cam.transform.forward * lookAhead;
        Nearest(look, spots, pool.Length, nearest);
        for (int i = 0; i < pool.Length; i++)
        {
            bool used = i < nearest.Count;
            pool[i].enabled = used;
            if (used)
                pool[i].transform.position = spots[nearest[i]] + Vector3.up * lift;
        }
    }
}
