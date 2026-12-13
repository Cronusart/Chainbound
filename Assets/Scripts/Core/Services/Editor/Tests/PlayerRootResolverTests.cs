#if UNITY_EDITOR
using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;

/// <summary>
/// In the hub every avatar carries PlayerMovement3D, and only the one this client drives has it
/// enabled. The player lookup that camera zones, music volumes and NPC facing use must pick that
/// avatar, not another player's, and not the overworld player parked through the visit.
/// </summary>
[TestFixture]
public sealed class PlayerRootResolverTests
{
    private readonly List<GameObject> made = new List<GameObject>();

    [TearDown]
    public void TearDown()
    {
        foreach (GameObject go in made)
            if (go != null)
                Object.DestroyImmediate(go);
        made.Clear();
    }

    private PlayerMovement3D Mover(string name, bool driven)
    {
        var go = new GameObject(name);
        made.Add(go);
        var movement = go.AddComponent<PlayerMovement3D>();
        movement.enabled = driven;
        return movement;
    }

    [Test]
    public void TheAvatarThisClientDrivesIsChosenOverOtherPlayers()
    {
        PlayerMovement3D remote = Mover("RemoteAvatar", false);
        PlayerMovement3D local = Mover("LocalAvatar", true);
        Assert.AreSame(local.gameObject, PlayerRootResolver.ChooseActivePlayer(null, new[] { remote, local }));
    }

    [Test]
    public void AParkedOverworldPlayerGivesWayToTheHubAvatar()
    {
        PlayerMovement3D parked = Mover("PlayerRoot", true);
        parked.gameObject.SetActive(false);
        PlayerMovement3D local = Mover("LocalAvatar", true);
        Assert.AreSame(local.gameObject, PlayerRootResolver.ChooseActivePlayer(parked.gameObject, new[] { local }));
        // with nothing else moving, the parked player is still the player
        Assert.AreSame(parked.gameObject, PlayerRootResolver.ChooseActivePlayer(parked.gameObject, new PlayerMovement3D[0]));
    }

    [Test]
    public void ThePlayerIsStillFoundWhenItsMovementIsOff()
    {
        PlayerMovement3D player = Mover("PlayerRoot", false);
        Assert.AreSame(player.gameObject, PlayerRootResolver.ChooseActivePlayer(null, new[] { player }));
        Assert.AreSame(player.gameObject, PlayerRootResolver.ChooseActivePlayer(player.gameObject, new[] { Mover("Other", true) }),
            "an active spawn root is the player whatever else moves");
    }
}
#endif
