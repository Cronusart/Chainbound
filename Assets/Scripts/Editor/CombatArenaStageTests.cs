using System.Linq;
using Chainbound.Combat;
using NUnit.Framework;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

/// <summary>
/// The PvP arena stage (AgentScripts/BuildCombatArena.cs): the far half of a colosseum on the
/// lobby's atlas, with its own waving banners and a cheering crowd drawn in one cheap mesh.
/// </summary>
public sealed class CombatArenaStageTests
{
    private const string PrefabPath = "Assets/Prefabs/Combat/Stages/Colosseum.prefab";
    private const string HarnessPath = "Assets/Scenes/Combat2_TestHarness.unity";
    private const string LobbyMaterialPath = "Assets/Sprites/World/SocialLobby/SocialLobby_Scenery.mat";

    private static GameObject Arena()
    {
        var arena = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath);
        Assert.IsNotNull(arena, PrefabPath);
        return arena;
    }

    [Test]
    public void TheArenaIsTheColosseumStage()
    {
        var marker = Arena().GetComponent<CombatStageMarker>();
        Assert.IsNotNull(marker, "no stage marker");
        Assert.AreEqual(CombatStageIds.Colosseum, marker.StageId);
    }

    private const string ClothShader = "Environment/ClothWindLit";

    [Test]
    public void ItsSceneryUsesTheLobbyColosseumsAtlas()
    {
        var lobby = AssetDatabase.LoadAssetAtPath<Material>(LobbyMaterialPath);
        foreach (var renderer in Arena().GetComponentsInChildren<MeshRenderer>(true))
        {
            if (renderer.name == "Arena_Crowd")
                continue;
            if (renderer.sharedMaterial.shader.name == ClothShader)
                Assert.AreSame(lobby.GetTexture("_BaseMap"), renderer.sharedMaterial.GetTexture("_BaseMap"), renderer.name);
            else
                Assert.AreSame(lobby, renderer.sharedMaterial, renderer.name);
        }
    }

    [Test]
    public void OnlyTheHalfFacingTheCameraIsBuilt()
    {
        // the camera looks along +z from 42 units behind the middle of the sand: the half ring's ends
        // reach a little behind the middle at its sides, but nothing comes near the camera (a whole
        // ring would reach 150 units behind), and the far wall is well back
        var walls = Arena().transform.Find("Arena_Walls").GetComponent<MeshFilter>().sharedMesh.bounds;
        Assert.That(walls.min.z, Is.GreaterThan(-30f), "the near half of the ring is still there");
        Assert.That(walls.max.z, Is.GreaterThan(90f), "the far wall is too close to show the crowd");
    }

    [Test]
    public void TheCrowdIsOneMeshThatCheersOnItsOwnBeat()
    {
        var crowd = Arena().transform.Find("Arena_Crowd");
        Assert.IsNotNull(crowd, "no crowd");
        var renderer = crowd.GetComponent<MeshRenderer>();
        Assert.AreEqual("Environment/CrowdCheerLit", renderer.sharedMaterial.shader.name);
        Assert.AreEqual(ShadowCastingMode.Off, renderer.shadowCastingMode, "a crowd's shadows cost more than they show");
        var mesh = crowd.GetComponent<MeshFilter>().sharedMesh;
        Assert.That(mesh.vertexCount / 4, Is.GreaterThan(500), "a thin crowd");
        var beats = new System.Collections.Generic.List<Vector2>();
        mesh.GetUVs(1, beats);
        Assert.AreEqual(mesh.vertexCount, beats.Count, "every spectator needs its beat in uv2");
        Assert.That(beats.Select(b => b.x).Distinct().Count(), Is.GreaterThan(100), "the crowd cheers in step");
        // a spectator's four corners share one beat, or the quad would tear as it hops
        for (int i = 0; i < beats.Count; i += 4)
            Assert.IsTrue(beats[i] == beats[i + 1] && beats[i] == beats[i + 2] && beats[i] == beats[i + 3], $"spectator {i / 4}");
    }

    [Test]
    public void ItsOwnBannersAndDrapeWave()
    {
        var arena = Arena();
        Assert.IsNotNull(arena.GetComponent<ClothWindField>(), "no wind for the banners");
        var cloth = arena.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.sharedMaterial.shader.name == ClothShader).ToArray();
        Assert.That(cloth.Count(r => r.name.StartsWith("Arena_Banner")), Is.GreaterThanOrEqualTo(8), "too few banners");
        Assert.IsTrue(cloth.Any(r => r.name == "Arena_Drape"), "no drape over the gate");
        Assert.IsTrue(cloth.Any(r => r.name == "Arena_BannerRed") && cloth.Any(r => r.name == "Arena_BannerTeal"), "red and teal");
        Assert.IsFalse(arena.GetComponentsInChildren<Transform>(true).Any(t => PrefabUtility.IsAnyPrefabInstanceRoot(t.gameObject)),
            "the arena should have pieces of its own, not lobby prefabs");
    }

    [Test]
    public void TheHarnessHasTheArenaBesideTheOtherStages()
    {
        Scene scene = SceneManager.GetSceneByPath(HarnessPath);
        bool opened = !scene.isLoaded;
        if (opened)
            scene = EditorSceneManager.OpenScene(HarnessPath, OpenSceneMode.Additive);
        try
        {
            var stage = scene.GetRootGameObjects().SingleOrDefault(g => g.name == "Colosseum");
            Assert.IsNotNull(stage, "the harness has no Colosseum stage");
            Assert.AreEqual(PrefabPath, PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(stage));
            // the middle of the sand between the teams' slots (z -7.5 and -17.5)
            Assert.That(stage.transform.position.z, Is.EqualTo(-12.5f).Within(0.01f));
        }
        finally
        {
            if (opened)
                EditorSceneManager.CloseScene(scene, true);
        }
    }
}
