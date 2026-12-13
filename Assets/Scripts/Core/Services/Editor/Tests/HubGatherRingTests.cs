#if UNITY_EDITOR
using Chainbound.Hub;
using NUnit.Framework;
using UnityEngine;

/// <summary>
/// A party ring counts the players standing inside its line, on its own floor.
/// </summary>
[TestFixture]
public sealed class HubGatherRingTests
{
    private static readonly Vector3 Centre = new Vector3(-330f, -13.75f, 355f);

    [Test]
    public void PlayersInsideTheLineAreCounted()
    {
        var feet = new[] { Centre, Centre + new Vector3(10f, 0f, 0f), Centre + new Vector3(-7f, 0.2f, 7f) };
        Assert.AreEqual(3, HubGatherRing.CountInside(Centre, 11f, feet));
    }

    [Test]
    public void PlayersOutsideTheLineAreNot()
    {
        var feet = new[] { Centre + new Vector3(11.5f, 0f, 0f), Centre + new Vector3(8f, 0f, 8f), Centre + new Vector3(0f, 0f, -30f) };
        Assert.AreEqual(0, HubGatherRing.CountInside(Centre, 11f, feet));
    }

    [Test]
    public void PlayersOnAnotherLevelAreNot()
    {
        // the labyrinth's porch is 10 units over its forecourt
        var feet = new[] { Centre + new Vector3(0f, 10f, 5f), Centre + new Vector3(0f, -11.25f, 0f), Centre };
        Assert.AreEqual(1, HubGatherRing.CountInside(Centre, 11f, feet));
    }

    [Test]
    public void IsInsideUsesTheRingRadiusAndTheFloor()
    {
        Assert.IsTrue(HubGatherRing.IsInside(Centre, 11f, Centre + new Vector3(11f, 0f, 0f)));
        Assert.IsFalse(HubGatherRing.IsInside(Centre, 11f, Centre + new Vector3(11.2f, 0f, 0f)));
        Assert.IsFalse(HubGatherRing.IsInside(Centre, 11f, Centre + new Vector3(0f, 4f, 0f)));
    }

    [Test]
    public void GateFollowsTheLocalAvatarInAndOut()
    {
        InteractableRegistry[] before = Object.FindObjectsByType<InteractableRegistry>(FindObjectsInactive.Include, FindObjectsSortMode.None);
        InteractableRegistry registry = InteractableRegistry.Instance;
        bool createdRegistry = System.Array.IndexOf(before, registry) < 0;
        Transform previous = registry.PlayerTransform;

        var ringObject = new GameObject("Ring");
        ringObject.transform.position = Vector3.zero;
        var ring = ringObject.AddComponent<HubGatherRing>();
        var gateObject = new GameObject("Gate");
        var gate = gateObject.AddComponent<HubGatherRingGate>();
        gate.Bind(ring);
        var avatar = new GameObject("Avatar");
        int entered = 0;
        int exited = 0;
        gate.LocalEntered += () => entered++;
        gate.LocalExited += () => exited++;

        try
        {
            avatar.transform.position = Vector3.zero;
            registry.SetPlayerTransform(avatar.transform);
            gate.Poll();
            Assert.IsTrue(gate.LocalInside);
            Assert.AreEqual(1, entered);

            avatar.transform.position = new Vector3(40f, 0f, 0f);
            gate.Poll();
            Assert.IsFalse(gate.LocalInside);
            Assert.AreEqual(1, exited);
        }
        finally
        {
            registry.SetPlayerTransform(previous);
            Object.DestroyImmediate(avatar);
            Object.DestroyImmediate(gateObject);
            Object.DestroyImmediate(ringObject);
            if (createdRegistry)
                Object.DestroyImmediate(registry.gameObject);
        }
    }
}
#endif
