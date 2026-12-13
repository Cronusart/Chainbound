#if UNITY_EDITOR
using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;

/// <summary>
/// The pooled fire lights go to the fires nearest where the camera looks, nearest first.
/// </summary>
[TestFixture]
public sealed class FireLightPoolTests
{
    private static readonly Vector3[] Fires =
    {
        new Vector3(40f, 0f, 0f), new Vector3(5f, 0f, 0f), new Vector3(-12f, 0f, 3f),
        new Vector3(0f, 0f, 1f), new Vector3(100f, 0f, 100f),
    };

    [Test]
    public void TheNearestFiresAreLitNearestFirst()
    {
        var into = new List<int>();
        FireLightPool.Nearest(Vector3.zero, Fires, 3, into);
        CollectionAssert.AreEqual(new[] { 3, 1, 2 }, into);
    }

    [Test]
    public void FewerFiresThanLightsLightsThemAll()
    {
        var into = new List<int>();
        FireLightPool.Nearest(Vector3.zero, new[] { Fires[0], Fires[4] }, 4, into);
        CollectionAssert.AreEqual(new[] { 0, 1 }, into);
    }

    [Test]
    public void NoFiresLightsNone()
    {
        var into = new List<int> { 7 };
        FireLightPool.Nearest(Vector3.zero, new Vector3[0], 4, into);
        Assert.IsEmpty(into);
    }
}
#endif
