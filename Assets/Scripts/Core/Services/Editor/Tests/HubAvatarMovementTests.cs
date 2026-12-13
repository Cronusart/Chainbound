#if UNITY_EDITOR
using System.Collections.Generic;
using Chainbound.Hub;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

/// <summary>
/// The hub avatar moves like the overworld player: PlayerRoot's body and PlayerMovement3D settings
/// (walk, sprint, jump, ground layers), so it stands on the same floors and has the same moves.
/// </summary>
[TestFixture]
public sealed class HubAvatarMovementTests
{
    private const string PlayerRootPath = "Assets/Prefabs/Player/PlayerRoot.prefab";
    private const string HubAvatarPath = "Assets/Prefabs/Player/HubAvatar.prefab";

    private static GameObject Load(string path)
    {
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
        Assert.IsNotNull(prefab, path);
        return prefab;
    }

    // Values of a component's serialized fields, leaving out references (each prefab points at its own parts).
    private static Dictionary<string, string> Settings(Component component)
    {
        var values = new Dictionary<string, string>();
        var it = new SerializedObject(component).GetIterator();
        bool enter = true;
        while (it.Next(enter))
        {
            enter = it.propertyType == SerializedPropertyType.Generic;
            if (it.propertyType == SerializedPropertyType.ObjectReference || it.propertyPath.StartsWith("m_"))
                continue;
            if (!enter)
                values[it.propertyPath] = it.propertyType == SerializedPropertyType.AnimationCurve
                    ? it.animationCurveValue.keys.Length.ToString()
                    : it.boxedValue?.ToString() ?? "";
        }
        return values;
    }

    [Test]
    public void TheAvatarMovesWithPlayerRootsController()
    {
        var player = Load(PlayerRootPath);
        var avatar = Load(HubAvatarPath);
        var movement = avatar.GetComponent<PlayerMovement3D>();
        Assert.IsNotNull(movement, "the hub avatar has no PlayerMovement3D, so it cannot sprint or jump");
        Assert.AreSame(movement, new SerializedObject(avatar.GetComponent<HubAvatar>()).FindProperty("movement").objectReferenceValue);
        CollectionAssert.AreEquivalent(Settings(player.GetComponent<PlayerMovement3D>()), Settings(movement),
            "the hub avatar's movement settings differ from PlayerRoot's");
        Assert.IsNotNull(avatar.transform.Find("FallCollider"), "no falling collider for ledges");
    }

    [Test]
    public void TheAvatarHasPlayerRootsBody()
    {
        var player = Load(PlayerRootPath);
        var avatar = Load(HubAvatarPath);
        Assert.AreEqual(player.layer, avatar.layer, "on another layer than PlayerRoot");
        var capsule = avatar.GetComponent<CapsuleCollider>();
        var playerCapsule = player.GetComponent<CapsuleCollider>();
        Assert.AreEqual(playerCapsule.radius, capsule.radius);
        Assert.AreEqual(playerCapsule.height, capsule.height);
        Assert.AreEqual(playerCapsule.center, capsule.center);
        Assert.AreEqual(playerCapsule.sharedMaterial, capsule.sharedMaterial);
        var body = avatar.GetComponent<Rigidbody>();
        Assert.IsFalse(body.isKinematic, "the local avatar is moved by physics");
        Assert.IsTrue(body.useGravity, "the avatar cannot fall back from a jump");
        Assert.AreEqual(player.GetComponent<Rigidbody>().constraints, body.constraints);
    }
}
#endif
