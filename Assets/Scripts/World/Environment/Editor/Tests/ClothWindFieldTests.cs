#if UNITY_EDITOR
using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;

/// <summary>
/// ClothWindField packs walkers and wind for Environment/ClothWindLit.
/// </summary>
[TestFixture]
public sealed class ClothWindFieldTests
{
    private readonly List<GameObject> created = new List<GameObject>();

    [TearDown]
    public void TearDown()
    {
        foreach (var go in created)
            if (go != null)
                Object.DestroyImmediate(go);
        created.Clear();
    }

    private Transform Walker(Vector3 at)
    {
        var go = new GameObject("Walker");
        created.Add(go);
        go.transform.position = at;
        return go.transform;
    }

    [Test]
    public void PacksPositionsAndGroundSpeed()
    {
        var walker = Walker(new Vector3(1f, 2f, 3f));
        var last = new Dictionary<Transform, Vector3>();
        var slots = new Vector4[ClothWindField.MaxWalkers];

        Assert.AreEqual(1, ClothWindField.Pack(new[] { walker }, last, 0.1f, slots));
        Assert.AreEqual(new Vector4(1f, 2f, 3f, 0f), slots[0], "no speed before a second sample");

        // 0.3 across and 0.4 along in 0.1 s is 5 units a second; climbing doesn't count.
        walker.position = new Vector3(1.3f, 9f, 3.4f);
        ClothWindField.Pack(new[] { walker }, last, 0.1f, slots);
        Assert.That(slots[0].w, Is.EqualTo(5f).Within(1e-3f));
        Assert.AreEqual(new Vector3(1.3f, 9f, 3.4f), (Vector3)slots[0]);
    }

    [Test]
    public void KeepsAtMostEightWalkersAndClearsUnusedSlots()
    {
        var walkers = new List<Transform>();
        for (int i = 0; i < 10; i++)
            walkers.Add(Walker(new Vector3(i, 0f, 0f)));
        var slots = new Vector4[ClothWindField.MaxWalkers];
        for (int i = 0; i < slots.Length; i++)
            slots[i] = Vector4.one;

        Assert.AreEqual(ClothWindField.MaxWalkers, ClothWindField.Pack(walkers, new Dictionary<Transform, Vector3>(), 0.1f, slots));
        Assert.AreEqual(1, ClothWindField.Pack(new[] { null, walkers[3] }, new Dictionary<Transform, Vector3>(), 0.1f, slots));
        Assert.AreEqual(3f, slots[0].x);
        for (int i = 1; i < slots.Length; i++)
            Assert.AreEqual(Vector4.zero, slots[i], "slot " + i);
    }

    [Test]
    public void WindIsAUnitDirectionWithStrengthAndGustiness()
    {
        Vector4 wind = ClothWindField.WindVector(new Vector2(3f, 4f), 1.5f, 2f);
        Assert.That(wind.x, Is.EqualTo(0.6f).Within(1e-5f));
        Assert.That(wind.y, Is.EqualTo(0.8f).Within(1e-5f));
        Assert.AreEqual(1.5f, wind.z);
        Assert.AreEqual(1f, wind.w, "gustiness is clamped to 0..1");
        Assert.AreEqual(Vector4.zero, ClothWindField.WindVector(Vector2.zero, -1f, -1f));
    }
}
#endif
