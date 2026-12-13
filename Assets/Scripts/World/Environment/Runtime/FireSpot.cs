using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// Marks where a fire burns (a brazier's bowl, a sconce's cup). The flame and its halo are
/// shader-animated children; FireLightPool lends the nearest few fires a real light.
/// </summary>
[DisallowMultipleComponent]
public sealed class FireSpot : MonoBehaviour
{
    private static readonly List<FireSpot> active = new List<FireSpot>();

    public static IReadOnlyList<FireSpot> Active => active;

    private void OnEnable() => active.Add(this);

    private void OnDisable() => active.Remove(this);
}
