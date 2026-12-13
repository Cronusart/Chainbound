#if UNITY_EDITOR
using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

/// <summary>
/// Checks the Social Lobby scenery built by AgentScripts/BuildSocialLobby.cs: pixel-aligned
/// UVs, layers the gameplay camera renders, mesh colliders on everything solid, Ground under
/// every walkable surface, and billboards that turn to the camera.
/// </summary>
[TestFixture]
public sealed class SocialLobbySceneryTests
{
    private const string PrefabDir = "Assets/Prefabs/SocialLobby";
    private const string ModelDir = "Assets/Sprites/World/SocialLobby/Models";
    private const string MaterialPath = "Assets/Sprites/World/SocialLobby/SocialLobby_Scenery.mat";
    private const string AtlasPath = "Assets/Sprites/World/SocialLobby/social_lobby_scenery.png";
    private const string LobbyScene = "Assets/Scenes/SocialLobby.unity";
    private const float FloorY = -2.5f;

    // Layers in the Loomville gameplay camera's culling mask that scenery may use.
    private static readonly string[] RenderedLayers = { "Water", "Buildings", "Trees", "PartialOccluders", "Ground" };
    private static readonly string[] SolidLayers = { "Ground", "Buildings", "Trees" };
    // what PlayerMovement3D stands on; a scene may put floors on a footstep surface layer such as Stone
    private static readonly string[] WalkerGroundLayers = { "Ground", "Wood", "Metal", "Stone", "Grass" };

    private static IEnumerable<string> PrefabPaths() =>
        AssetDatabase.FindAssets("t:Prefab", new[] { PrefabDir }).Select(AssetDatabase.GUIDToAssetPath).OrderBy(p => p);

    private static IEnumerable<string> ModelPaths() =>
        AssetDatabase.FindAssets("t:Model", new[] { ModelDir }).Select(AssetDatabase.GUIDToAssetPath).OrderBy(p => p);

    [Test]
    public void ModelsAndPrefabsExist()
    {
        Assert.That(ModelPaths().Count(), Is.GreaterThanOrEqualTo(50));
        Assert.That(PrefabPaths().Count(), Is.GreaterThanOrEqualTo(45));
        Assert.IsNotNull(AssetDatabase.LoadAssetAtPath<Material>(MaterialPath));
    }

    [Test]
    public void MaterialUsesTheLobbyAtlasWithPointFiltering()
    {
        var material = AssetDatabase.LoadAssetAtPath<Material>(MaterialPath);
        var atlas = AssetDatabase.LoadAssetAtPath<Texture2D>(AtlasPath);
        Assert.AreSame(atlas, material.GetTexture("_BaseMap"));
        Assert.AreEqual(FilterMode.Point, atlas.filterMode);
        Assert.AreEqual(1, atlas.mipmapCount, "mipmaps blur pixel art at a distance");
        var importer = (TextureImporter)AssetImporter.GetAtPath(AtlasPath);
        Assert.AreEqual(TextureImporterCompression.Uncompressed, importer.textureCompression);
    }

    [Test]
    public void EveryUvLandsOnAWholeAtlasPixel()
    {
        var atlas = AssetDatabase.LoadAssetAtPath<Texture2D>(AtlasPath);
        foreach (string path in ModelPaths())
        {
            Mesh mesh = AssetDatabase.LoadAllAssetsAtPath(path).OfType<Mesh>().First();
            foreach (Vector2 uv in mesh.uv)
            {
                float px = uv.x * atlas.width, py = uv.y * atlas.height;
                Assert.That(Mathf.Abs(px - Mathf.Round(px)), Is.LessThan(0.01f), $"{path} u={uv.x}");
                Assert.That(Mathf.Abs(py - Mathf.Round(py)), Is.LessThan(0.01f), $"{path} v={uv.y}");
            }
        }
    }

    [Test]
    public void PrefabRenderersUseTheLobbyMaterialOnRenderedLayers()
    {
        var material = AssetDatabase.LoadAssetAtPath<Material>(MaterialPath);
        foreach (string path in PrefabPaths())
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            foreach (var renderer in prefab.GetComponentsInChildren<Renderer>(true))
            {
                string layer = LayerMask.LayerToName(renderer.gameObject.layer);
                Assert.Contains(layer, RenderedLayers, $"{path}/{renderer.name}");
                // the fountain's foam is the jungle waterfall's particle systems, on their own material
                if (renderer is ParticleSystemRenderer)
                    continue;
                var used = renderer.sharedMaterial;
                if (used.shader.name == ClothShader)
                    Assert.AreSame(material.GetTexture("_BaseMap"), used.GetTexture("_BaseMap"), $"{path}/{renderer.name} cloth off the lobby atlas");
                else if (used.shader.name == FlameShader)
                    Assert.AreSame(material.GetTexture("_BaseMap"), used.GetTexture("_BaseMap"), $"{path}/{renderer.name} flame off the lobby atlas");
                else if (WaterShaders.Contains(used.shader.name))
                    Assert.AreEqual("Water", layer, $"{path}/{renderer.name}");
                else if (!EffectShaders.Contains(used.shader.name))
                    Assert.AreSame(material, used, $"{path}/{renderer.name}");
            }
        }
    }

    private const string ClothShader = "Environment/ClothWindLit";
    // fire on the braziers and sconces, and the party rings' light: drawn by their own shaders
    private const string FlameShader = "Environment/FlameFlipbook";
    private static readonly string[] EffectShaders = { "Environment/FireGlow", "Environment/AuroraRing" };
    private static readonly string[] ClothPrefabs = { "Lobby_Bunting", "Lobby_BB_BannerRed", "Lobby_BB_BannerTeal", "Lobby_PennantPole", "Lobby_OliveTree" };
    // Loomville's wave water and the jungle waterfall's scrolling curtain.
    private static readonly string[] WaterShaders = { "Environment/WaterWaves", "Environment/WaterfallScroll" };

    [Test]
    public void FountainBasinIsWalledAndHoldsLoomvilleWater()
    {
        WithPrefab("Lobby_Fountain", fountain =>
        {
            var renderers = fountain.GetComponentsInChildren<MeshRenderer>(true);
            Assert.AreEqual("Environment/WaterWaves", renderers.Single(r => r.name == "Lobby_FountainWater").sharedMaterial.shader.name);
            var falls = renderers.Where(r => r.name == "Lobby_FountainFall").ToArray();
            Assert.AreEqual(2, falls.Length, "a stream off each side of the bowl: two crossed pairs");
            Assert.That(falls.All(r => r.sharedMaterial.shader.name == "Environment/WaterfallScroll"));
            var foam = fountain.GetComponentsInChildren<ParticleSystem>(true).Where(p => p.transform.parent == null || p.transform.parent.GetComponent<ParticleSystem>() == null).ToArray();
            Assert.AreEqual(4, foam.Length, "foam where each stream meets the basin");
            Assert.That(foam.All(p => p.GetComponentsInChildren<ParticleSystem>(true).Length == 2), "each foam keeps the jungle's fine mist");

            // Between the water and the rim's top the inner walls are solid all the way round, so the
            // pitched camera never sees through the far side of the basin.
            var basin = fountain.GetComponentsInChildren<MeshCollider>(true).Single(c => c.name == "Lobby_Fountain");
            Physics.SyncTransforms();
            Vector3 root = fountain.transform.position;
            foreach (float y in new[] { 4f, 4.6f, 4.95f })
                foreach (Vector3 dir in new[] { Vector3.forward, Vector3.back, Vector3.left, Vector3.right })
                {
                    Vector3 from = root + new Vector3(0f, y, 0f) + Vector3.Cross(Vector3.up, dir) * 7f;
                    Assert.IsTrue(basin.Raycast(new Ray(from, dir), out RaycastHit hit, 12f), $"no inner wall toward {dir} at {y}");
                    Assert.That(hit.distance, Is.InRange(8.4f, 8.9f), $"toward {dir} at {y}");
                }
        });
    }

    [Test]
    public void ColosseumBandsStandOutAndArchesSinkIn()
    {
        WithPrefab("Lobby_Colosseum", colosseum =>
        {
            var wall = colosseum.GetComponentsInChildren<MeshCollider>(true).Single(c => c.name == "Lobby_Colosseum");
            Physics.SyncTransforms();
            // Face 5 looks north (+z), its plane 46.17 units out; probe it from beyond, looking south.
            float Surface(float x, float y)
            {
                Assert.IsTrue(wall.Raycast(new Ray(new Vector3(x, y, 80f), Vector3.back), out RaycastHit hit, 60f), $"nothing at {x}, {y}");
                return hit.point.z - 46.17f;
            }
            const float px = 0.3125f;
            Assert.That(Surface(7.8f, 0.6f), Is.EqualTo(3 * px).Within(0.05f), "the ground band stands 3 px out");
            Assert.That(Surface(0.6f, 8.4f), Is.EqualTo(2 * px).Within(0.05f), "the pilaster between bays stands 2 px out");
            Assert.That(Surface(7.8f, 5.1f), Is.EqualTo(-10 * px).Within(0.05f), "the archway sinks 10 px in");
            Assert.That(Surface(-7.8f, 15.3f), Is.EqualTo(3 * px).Within(0.05f), "the floor band between tiers is a 3 px ledge");
        });
    }

    [Test]
    public void RoofsHaveThickness()
    {
        foreach (string name in new[] { "Lobby_House_A", "Lobby_Station", "Lobby_Stoa", "Lobby_Temple" })
            WithPrefab(name, building =>
            {
                var body = building.GetComponentsInChildren<MeshCollider>(true).Single(c => c.name == name);
                Physics.SyncTransforms();
                // Under the eave just in front of the wall (every front stands at local z 0): down onto
                // the tiles, then up from under them into the boards of a slab no more than 1.5 deep.
                var down = new Ray(new Vector3(1f, 80f, -0.3f), Vector3.down);
                Assert.IsTrue(body.Raycast(down, out RaycastHit tiles, 100f), name + " has no roof over its front");
                Assert.Greater(tiles.normal.y, 0.5f, name);
                var up = new Ray(tiles.point - Vector3.up * 1.5f, Vector3.up);
                Assert.IsTrue(body.Raycast(up, out RaycastHit under, 1.49f), name + " roof is a single sheet with no underside");
                Assert.Less(under.normal.y, 0f, name);
            });
    }

    // Props that used to be billboards: turned round from their sprite, or given its shape with thickness.
    private static readonly string[] TurnedProps = { "Lobby_DockLamp", "Lobby_Bollard", "Lobby_Amphora", "Lobby_Barrel", "Lobby_OlivePot", "Lobby_ColumnStump", "Lobby_Brazier", "Lobby_PennantPole" };
    private static readonly string[] SolidProps = { "Lobby_StatueOrator", "Lobby_StatueChampion", "Lobby_Signpost", "Lobby_ArenaSign", "Lobby_TournamentBoard", "Lobby_Bench", "Lobby_Sacks", "Lobby_Anchor" };

    [Test]
    public void PropsHaveVolumeAndNoLongerTurnToTheCamera()
    {
        foreach (string name in TurnedProps.Concat(SolidProps))
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/{name}.prefab");
            Assert.IsNotNull(prefab, name);
            Assert.IsNull(prefab.GetComponentInChildren<SpriteBillboard>(true), name + " is still a billboard");
            var body = prefab.GetComponentsInChildren<MeshFilter>(true).Single(f => f.name == name).sharedMesh;
            Assert.That(body.bounds.size.z, Is.GreaterThanOrEqualTo(0.6f), name + " is flat");
        }
        // round props are at least ten-sided, and closed: every edge is shared by two faces
        foreach (string name in TurnedProps)
        {
            var body = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/{name}.prefab")
                .GetComponentsInChildren<MeshFilter>(true).Single(f => f.name == name).sharedMesh;
            Assert.That(SideDirections(body), Is.GreaterThanOrEqualTo(10), name);
            // the brazier's bowl is open; the amphora's handles are relief, closed but not edge-shared
            if (name != "Lobby_Brazier" && name != "Lobby_Amphora")
                Assert.AreEqual(0, OpenEdges(body), name + " has gaps between its faces");
        }
        // statues are thick through the body, not cut-outs
        foreach (string name in new[] { "Lobby_StatueOrator", "Lobby_StatueChampion" })
        {
            var body = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/{name}.prefab").GetComponent<MeshFilter>().sharedMesh;
            Assert.That(body.bounds.size.z, Is.GreaterThanOrEqualTo(2.5f), name);
        }
    }

    [Test]
    public void ColumnsAreRound()
    {
        foreach (string name in new[] { "Lobby_Temple", "Lobby_Stoa", "Lobby_Fountain", "Lobby_Parthenon" })
        {
            var body = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/{name}.prefab")
                .GetComponentsInChildren<MeshFilter>(true).Single(f => f.name == name).sharedMesh;
            Assert.That(SideDirections(body), Is.GreaterThanOrEqualTo(10), name + " columns are not round");
        }
    }

    [Test]
    public void SconcesAreSmallRoundPiecesOfTheirOwn()
    {
        // No house carries a sconce in its own mesh: nothing on A or C stands further out of the
        // front, at z 0, than the roof's 4 px overhang.
        foreach (string name in new[] { "Lobby_House_A", "Lobby_House_C" })
        {
            var house = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/{name}.prefab").GetComponent<MeshFilter>().sharedMesh;
            Assert.That(house.bounds.min.z, Is.GreaterThan(-2f), name + " still has its sconce built in");
        }
        var sconce = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/Lobby_Sconce.prefab").GetComponent<MeshFilter>().sharedMesh;
        Assert.That(sconce.bounds.max.z, Is.EqualTo(0f).Within(0.01f), "its plate sits against the wall behind it");
        Assert.That(sconce.bounds.min.z, Is.LessThan(-2.5f), "the cup stands out of the wall");
        Assert.That(sconce.bounds.size.x, Is.LessThan(2.2f), "no smaller than the 8 px cup it replaces");
        Assert.That(SideDirections(sconce), Is.GreaterThanOrEqualTo(10), "the cup is not round");
        WithLobby(roots =>
        {
            var sconces = roots.First(g => g.name == "SocialLobby_Scenery").GetComponentsInChildren<Transform>(true)
                .Where(t => t.name.StartsWith("Lobby_Sconce")).ToArray();
            Assert.That(sconces.Length, Is.GreaterThanOrEqualTo(1));
            foreach (var piece in sconces)
                Assert.IsTrue(PrefabUtility.IsOutermostPrefabInstanceRoot(piece.gameObject), piece.name + " cannot be moved on its own");
        });
    }

    [Test]
    public void CypressesAreSolidTreesInDarkerGreen()
    {
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/Lobby_Cypress.prefab");
        Assert.IsNull(prefab.GetComponentInChildren<SpriteBillboard>(true), "the cypress is still a billboard");
        Assert.AreEqual("Trees", LayerMask.LayerToName(prefab.layer));
        Assert.IsNotNull(prefab.GetComponent<MeshCollider>());
        var tree = prefab.GetComponent<MeshFilter>().sharedMesh;
        Assert.That(tree.bounds.size.y, Is.GreaterThanOrEqualTo(30f), "a cypress is tall");
        Assert.That(tree.bounds.size.z, Is.InRange(5f, 8f), "and slim, but not flat");
        Assert.That(tree.bounds.size.y / tree.bounds.size.x, Is.GreaterThan(4.5f));
        Assert.That(SideDirections(tree), Is.GreaterThanOrEqualTo(10));
        Assert.AreEqual(0, OpenEdges(tree), "gaps between the drums of foliage");

        // its leaf tile (cypress_foliage, 32 px at 416, 64) uses none of the lightest leaf green
        var pixels = new Texture2D(2, 2);
        pixels.LoadImage(System.IO.File.ReadAllBytes(AtlasPath));
        try
        {
            Color32 lightest = new Color32(0x91, 0xdb, 0x69, 255);
            for (int y = 64; y < 96; y++)
                for (int x = 416; x < 448; x++)
                {
                    Color32 c = pixels.GetPixel(x, pixels.height - 1 - y);
                    Assert.AreEqual(255, c.a, $"hole in the leaf tile at {x}, {y}");
                    Assert.IsFalse(c.r == lightest.r && c.g == lightest.g && c.b == lightest.b, $"light green at {x}, {y}");
                }
        }
        finally
        {
            Object.DestroyImmediate(pixels);
        }
    }

    [Test]
    public void OliveTreesHaveASolidTrunkUnderSwayingLeaves()
    {
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/Lobby_OliveTree.prefab");
        var trunk = prefab.transform.Find("Lobby_OliveTrunk");
        Assert.IsNull(trunk.GetComponent<SpriteBillboard>(), "the trunk turns to the camera");
        Assert.IsNotNull(trunk.GetComponent<MeshCollider>());
        Mesh wood = trunk.GetComponent<MeshFilter>().sharedMesh;
        Assert.That(wood.bounds.size.z, Is.GreaterThanOrEqualTo(1.5f), "the trunk is flat");
        Assert.AreEqual(0, OpenEdges(wood), "gaps in the trunk");

        var leaves = prefab.GetComponentInChildren<SpriteBillboard>(true);
        Assert.IsNotNull(leaves, "the leaves are not a billboard");
        Assert.AreEqual(ClothShader, leaves.GetComponent<MeshRenderer>().sharedMaterial.shader.name, "the leaves do not move with the wind");
        Assert.IsNull(leaves.GetComponent<Collider>());
        // the leaves pivot where the trunk ends, so they stay on it as they tilt to the camera
        Assert.That(leaves.transform.localPosition.y, Is.InRange(wood.bounds.max.y - 1.5f, wood.bounds.max.y));
        Mesh crown = leaves.GetComponent<MeshFilter>().sharedMesh;
        Assert.That(crown.bounds.min.y, Is.EqualTo(0f).Within(0.01f));
        Assert.That(crown.bounds.size.x, Is.GreaterThan(wood.bounds.size.x * 2f), "the crown keeps the olive tree's spread");
    }

    [Test]
    public void StoaWallsEncloseTheColonnadeAndShowFromInside()
    {
        WithPrefab("Lobby_Stoa", stoa =>
        {
            var hall = stoa.GetComponentsInChildren<MeshCollider>(true).Single(c => c.name == "Lobby_Stoa");
            Physics.SyncTransforms();
            Vector3 root = stoa.transform.position;
            float end = hall.sharedMesh.bounds.max.x;
            // Along the row of columns, at their height, the first thing met from outside is the end
            // wall, and the first column stands clear of the wall's inner face.
            foreach (float side in new[] { -1f, 1f })
            {
                Vector3 inward = Vector3.right * -side;
                Assert.IsTrue(hall.Raycast(new Ray(root + new Vector3(side * 40f, 5f, 3.75f), inward), out RaycastHit wall, 30f));
                Assert.That(40f - wall.distance, Is.EqualTo(end).Within(0.4f), "a column stands outside the end wall");
                Vector3 inside = root + new Vector3(side * (40f - wall.distance - 1.3f), 5f, 3.75f);
                Assert.IsTrue(hall.Raycast(new Ray(inside, inward), out RaycastHit column, 30f));
                Assert.That(column.distance, Is.InRange(0.4f, 3f), "the end column is not just inside the wall");

                // from inside the hall every wall has a face: the ends 1.25 units in from the outside
                Assert.IsTrue(hall.Raycast(new Ray(root + new Vector3(0f, 5f, 10f), -inward), out RaycastHit inner, 30f), "end wall is see-through from inside");
                Assert.That(inner.distance, Is.EqualTo(40f - wall.distance - 1.25f).Within(0.05f));
            }
            Assert.IsTrue(hall.Raycast(new Ray(root + new Vector3(0f, 18f, 10f), Vector3.forward), out RaycastHit back, 30f), "back wall is see-through from inside");
            Assert.That(back.distance, Is.EqualTo(8.75f).Within(0.05f), "the back wall has no thickness");
            // the roof ends with the walls, so halls set side by side meet without overlapping
            Assert.That(hall.sharedMesh.bounds.size.x, Is.EqualTo(47.5f).Within(0.7f));
        });
    }

    [Test]
    public void TempleDoorsAreSeparateLeavesThatSwingIntoTheRoom()
    {
        WithPrefab("Lobby_Parthenon", temple =>
        {
            var left = temple.transform.Find("Lobby_ParthenonDoor_Left");
            var right = temple.transform.Find("Lobby_ParthenonDoor_Right");
            Assert.IsNotNull(left, "no left leaf");
            Assert.IsNotNull(right, "no right leaf");
            // each leaf is hinged at its own origin, at the jamb
            Assert.That(left.GetComponent<MeshFilter>().sharedMesh.bounds.min.x, Is.EqualTo(0f).Within(0.01f));
            Assert.That(right.GetComponent<MeshFilter>().sharedMesh.bounds.max.x, Is.EqualTo(0f).Within(0.01f));
            Assert.That(left.GetComponent<MeshFilter>().sharedMesh.bounds.size.y, Is.GreaterThanOrEqualTo(25f), "the doors are not monumental");

            // the doorway shows between the two middle columns: looking straight in, 7 units either
            // side of the middle, the first thing in the way is a door leaf
            Physics.SyncTransforms();
            var solids = temple.GetComponentsInChildren<MeshCollider>(true);
            foreach (float x in new[] { -7f, 7f })
            {
                var ray = new Ray(temple.transform.position + new Vector3(x, 6f, -10f), Vector3.forward);
                string first = null;
                float nearest = float.MaxValue;
                foreach (var solid in solids)
                    if (solid.Raycast(ray, out RaycastHit hit, 80f) && hit.distance < nearest)
                    {
                        nearest = hit.distance;
                        first = solid.name;
                    }
                StringAssert.StartsWith("Lobby_ParthenonDoor", first, $"a column or wall hides the doors at x {x}");
            }

            // the project's door mechanics drive them, and they open inward
            var door = temple.GetComponent<DoorController>();
            Assert.IsNotNull(door, "no DoorController");
            var trigger = temple.GetComponentInChildren<DoorTrigger>(true);
            Assert.IsNotNull(trigger, "no DoorTrigger");
            Assert.IsTrue(trigger.GetComponent<Collider>().isTrigger);
            door.SnapOpen();
            Assert.AreEqual(DoorController.DoorState.Open, door.CurrentState);
            Assert.That(left.TransformPoint(new Vector3(10f, 0f, 0f)).z - left.position.z, Is.GreaterThan(8f), "left leaf does not swing into the room");
            Assert.That(right.TransformPoint(new Vector3(-10f, 0f, 0f)).z - right.position.z, Is.GreaterThan(8f), "right leaf does not swing into the room");
        });
    }

    [Test]
    public void TheWalkerClimbsTheAcropolisStairs()
    {
        // The steps rise 1.25 units each, too high to walk up, so the player stands on a hidden slope
        // under them that PlayerMovement3D can climb. Built far from the origin, clear of whatever
        // scene is open.
        var created = new List<GameObject>();
        try
        {
            Vector3 origin = new Vector3(4000f, 0f, 4000f);
            var acropolis = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/Lobby_Acropolis.prefab"));
            created.Add(acropolis);
            acropolis.transform.position = origin;
            var slope = acropolis.transform.Find("Lobby_AcropolisRamps");
            Assert.IsNull(slope.GetComponent<Renderer>(), "the slope under the stairs should not be drawn");
            Assert.AreEqual("Ground", LayerMask.LayerToName(slope.gameObject.layer));
            Assert.IsNull(acropolis.transform.Find("Lobby_AcropolisStairs").GetComponent<Collider>(), "the steps would stop the walker");

            var plaza = new GameObject("Plaza") { layer = LayerMask.NameToLayer("Ground") };
            created.Add(plaza);
            plaza.transform.position = origin + new Vector3(0f, -0.5f, -10f);
            plaza.AddComponent<BoxCollider>().size = new Vector3(240f, 1f, 20f);
            float maxSlope = new SerializedObject(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Player/PlayerRoot.prefab")
                .GetComponent<PlayerMovement3D>()).FindProperty("maxWalkableSlopeAngle").floatValue;
            Physics.SyncTransforms();

            // straight at the garden's retaining wall: a face too steep to walk up
            Assert.That(Climb(origin + new Vector3(0f, 0f, -5f), Vector3.forward, 12f, maxSlope), Is.EqualTo(0f).Within(0.01f),
                "the retaining wall can be walked up");
            // up the west flight to the landing, 10 units higher
            Vector3 landing = origin + new Vector3(-35f, 0f, -5f);
            Assert.That(Climb(landing, Vector3.forward, 32f, maxSlope), Is.EqualTo(10f).Within(0.05f), "did not reach the landing");
            // from the middle of the landing up the upper flight to the temple court, 20 units up
            Vector3 middle = landing + new Vector3(35f, 10f, 32f);
            Assert.That(Climb(middle, Vector3.forward, 40f, maxSlope), Is.EqualTo(10f).Within(0.05f), "did not reach the top");
        }
        finally
        {
            foreach (var go in created)
                Object.DestroyImmediate(go);
        }
    }

    // PlayerRoot's jump lifts its feet about 6.8 units (measured in Play Mode); a ledge this high it
    // clears with room to spare, and anything higher is a wall.
    private const float JumpRise = 6f;

    [Test]
    public void TheValleyStepsDownInTerracesAWalkerCanJumpBackUp()
    {
        // Down the path from the west lawn to the labyrinth's basin: every drop is a ledge the
        // player can jump back up, and the rims beside the terraces are too high to climb out over.
        var created = new List<GameObject>();
        try
        {
            Vector3 origin = new Vector3(4000f, 0f, -4000f);
            var valley = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/Lobby_WestGround.prefab"));
            created.Add(valley);
            valley.transform.position = origin;
            Physics.SyncTransforms();
            float Floor(float x, float z)
            {
                Assert.IsTrue(Physics.Raycast(origin + new Vector3(x, 50f, z), Vector3.down, out RaycastHit hit, 200f,
                    LayerMask.GetMask("Ground"), QueryTriggerInteraction.Ignore), $"no ground at {x}, {z}");
                return hit.point.y - origin.y;
            }

            float last = Floor(-120f, 286.5f), lowest = last;
            int drops = 0;
            for (float x = -121f; x >= -300f; x -= 1f)
            {
                float y = Floor(x, 286.5f);
                Assert.That(last - y, Is.LessThan(JumpRise * 0.7f), $"the path drops too far at x {x}");
                Assert.That(y - last, Is.LessThan(0.01f), $"the path climbs at x {x}");
                if (last - y > 1f)
                    drops++;
                last = y;
                lowest = Mathf.Min(lowest, y);
            }
            Assert.That(drops, Is.GreaterThanOrEqualTo(3), "the path should step down terrace by terrace");
            Assert.That(Floor(-120f, 286.5f) - lowest, Is.GreaterThan(10f), "the basin is not below the lawn");
            // beside the second terrace, the rim stands too high to climb
            Assert.That(Floor(-225f, 228f) - Floor(-225f, 250f), Is.GreaterThan(JumpRise), "a walker could climb out of the valley");
        }
        finally
        {
            foreach (var go in created)
                Object.DestroyImmediate(go);
        }
    }

    [Test]
    public void TheAqueductIsOneTallRunWithAGreatArchOverThePath()
    {
        WithLobby(roots =>
        {
            var aqueducts = roots.First(g => g.name == "SocialLobby_Scenery").GetComponentsInChildren<Transform>(true)
                .Where(t => PrefabUtility.IsOutermostPrefabInstanceRoot(t.gameObject)
                            && PrefabUtility.GetCorrespondingObjectFromSource(t.gameObject)?.name == "Lobby_Aqueduct").ToArray();
            Assert.AreEqual(1, aqueducts.Length, "the aqueduct should be one piece");
        });
        var created = new List<GameObject>();
        try
        {
            Vector3 origin = new Vector3(-4000f, 0f, 4000f);
            var aqueduct = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/Lobby_Aqueduct.prefab"));
            created.Add(aqueduct);
            aqueduct.transform.position = origin;
            var mesh = aqueduct.GetComponent<MeshFilter>().sharedMesh;
            Assert.That(mesh.bounds.size.x, Is.GreaterThan(170f), "shorter than the two old pieces end to end");
            Assert.That(mesh.bounds.size.y, Is.GreaterThan(38f), "no taller than the old pieces");
            Physics.SyncTransforms();
            bool Blocked(float x, float y) => Physics.Raycast(origin + new Vector3(x, y, -10f), Vector3.forward, 20f, ~0, QueryTriggerInteraction.Ignore);
            // the path passes under the great arch, 24 units wide and over 20 tall
            foreach (float x in new[] { -11f, 0f, 11f })
                Assert.IsFalse(Blocked(x, 2f), $"the great arch is blocked at {x}");
            Assert.IsFalse(Blocked(0f, 20f), "the great arch is low");
            Assert.IsTrue(Blocked(14f, 2f) && Blocked(-14f, 2f), "no piers either side of the great arch");
        }
        finally
        {
            foreach (var go in created)
                Object.DestroyImmediate(go);
        }
    }

    [Test]
    public void PartyRingsGlowAtTheLabyrinthAndBeforeTheArenaGate()
    {
        foreach (string name in new[] { "Lobby_GatherRing", "Lobby_GatherRingSmall" })
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/{name}.prefab");
            Assert.IsNotNull(prefab.GetComponent<Chainbound.Hub.HubGatherRing>(), name + " does not count the players in it");
            Assert.AreEqual("Environment/AuroraRing", prefab.transform.Find("Aurora").GetComponent<Renderer>().sharedMaterial.shader.name,
                name + " has no curtain of light");
            Assert.IsNotNull(prefab.GetComponentInChildren<ParticleSystem>(), name + " has no motes");
            Assert.That(prefab.GetComponentInChildren<ParticleSystem>().main.maxParticles, Is.LessThanOrEqualTo(60), name + " motes too many for phones");
            Assert.IsEmpty(prefab.GetComponentsInChildren<Collider>(), name + " would trip walkers");
        }
        WithLobby(roots =>
        {
            var gate = roots.Single(g => g.GetComponent<Chainbound.Hub.ColosseumInteractable>() != null);
            var ring = gate.GetComponentInChildren<Chainbound.Hub.HubGatherRing>();
            Assert.IsNotNull(ring, "no queue ring before the golden gate");
            Assert.IsNotNull(gate.GetComponent<HubGatherRingGate>(), "the arena ring is press-to-enter");
            Assert.IsNotNull(ring.GetComponentInChildren<InteractableIndicator>(true), "the ring has no prompt");
            var trigger = gate.GetComponent<BoxCollider>();
            Assert.IsFalse(trigger.enabled, "the old box must not open the queue from a corner");
            var mode = new SerializedObject(gate.GetComponent<InteractableObject>()).FindProperty("triggerMode");
            Assert.AreEqual(nameof(InteractableObject.TriggerMode.RequireInteract), mode.enumNames[mode.enumValueIndex],
                "stepping into the ring should not open the queue");
            var labyrinth = roots.First(g => g.name == "SocialLobby_Scenery").GetComponentsInChildren<Chainbound.Hub.HubGatherRing>(true);
            Assert.AreEqual(1, labyrinth.Length, "one party ring at the labyrinth");
        });
    }

    [Test]
    public void BraziersAndSconcesBurn()
    {
        foreach (string name in new[] { "Lobby_Brazier", "Lobby_Sconce" })
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/{name}.prefab");
            var fire = prefab.GetComponentInChildren<FireSpot>(true);
            Assert.IsNotNull(fire, name + " has no fire");
            var flame = fire.transform.Find("Flame").GetComponent<Renderer>();
            Assert.AreEqual(FlameShader, flame.sharedMaterial.shader.name, name);
            Assert.AreEqual(UnityEngine.Rendering.ShadowCastingMode.Off, flame.shadowCastingMode, name + " flame casts shadows");
            Assert.IsNotNull(fire.transform.Find("Glow"), name + " has no glow");
            Assert.IsNull(fire.GetComponentInChildren<Light>(true), name + " carries a light of its own; the pool lends them");
        }
        var brazier = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/Lobby_Brazier.prefab");
        float rim = brazier.GetComponent<MeshFilter>().sharedMesh.bounds.max.y;
        Assert.That(brazier.GetComponentInChildren<FireSpot>().transform.localPosition.y, Is.EqualTo(rim).Within(1.5f), "the fire is not in the bowl");
        WithLobby(roots =>
            Assert.IsNotNull(roots.Single(g => g.name == "HubLobby").GetComponent<FireLightPool>(), "no lights for the fires"));
    }

    [Test]
    public void GroundsMeetInBlendedEdges()
    {
        // where lawn, dry grass, barren earth, dirt and flagstones meet, the floors take their
        // corners from the edge tiles in the atlas's lower half, not a hard square edge
        var atlas = AssetDatabase.LoadAssetAtPath<Texture2D>(AtlasPath);
        foreach (string name in new[] { "Lobby_WestGround", "Lobby_Plaza", "Lobby_Grass", "Lobby_EastWalk" })
        {
            var mesh = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/{name}.prefab").GetComponentInChildren<MeshFilter>().sharedMesh;
            int edges = mesh.uv.Count(uv => { float y = (1f - uv.y) * atlas.height; return y > 576f && y < 640f; });
            Assert.That(edges, Is.GreaterThan(0), name + " has no blended edges");
        }
    }

    [Test]
    public void TheAqueductsArchesAreLinedInStone()
    {
        var atlas = AssetDatabase.LoadAssetAtPath<Texture2D>(AtlasPath);
        var mesh = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/Lobby_Aqueduct.prefab").GetComponent<MeshFilter>().sharedMesh;
        int lined = mesh.uv.Count(uv =>
        {
            float x = uv.x * atlas.width, y = (1f - uv.y) * atlas.height;
            return x >= 128f && x <= 160f && y >= 544f && y <= 560f;
        });
        Assert.That(lined, Is.GreaterThan(200), "the arches are lined with one stretched colour");
    }

    // Height above the start reached by following the ground in a direction while it is no steeper
    // than the slope limit; stops at the first face too steep to walk up.
    private static float Climb(Vector3 from, Vector3 direction, float distance, float maxSlope)
    {
        const float Step = 0.25f;
        float y = from.y;
        for (float walked = Step; walked <= distance; walked += Step)
        {
            Vector3 probe = from + direction * walked;
            // the topmost ground within a small step of the feet, so a ledge above is not taken
            if (!Physics.Raycast(new Vector3(probe.x, y + Step * Mathf.Tan(maxSlope * Mathf.Deg2Rad) + 0.01f, probe.z), Vector3.down,
                    out RaycastHit hit, 5f, LayerMask.GetMask(WalkerGroundLayers), QueryTriggerInteraction.Ignore))
                break;
            if (Vector3.Angle(hit.normal, Vector3.up) > maxSlope + 0.5f)
                break;
            y = hit.point.y;
        }
        return y - from.y;
    }

    [Test]
    public void AcropolisAndItsTempleStandBehindTheColosseum()
    {
        WithLobby(roots =>
        {
            var scenery = roots.First(g => g.name == "SocialLobby_Scenery").transform;
            var pieces = scenery.GetComponentsInChildren<Transform>(true).Where(t => PrefabUtility.IsOutermostPrefabInstanceRoot(t.gameObject)).ToArray();
            var colosseum = pieces.First(t => t.name == "Lobby_Colosseum");
            var acropolis = pieces.FirstOrDefault(t => t.name.StartsWith("Lobby_Acropolis"));
            var temple = pieces.FirstOrDefault(t => t.name.StartsWith("Lobby_Parthenon"));
            Assert.IsNotNull(acropolis, "no acropolis");
            Assert.IsNotNull(temple, "no temple on it");
            Assert.That(acropolis.position.z, Is.GreaterThan(colosseum.position.z + 46f), "the acropolis is not behind the colosseum");
            Assert.That(temple.position.y - FloorY, Is.GreaterThanOrEqualTo(15f), "the temple is not raised above the plaza");
            // the temple stands on the acropolis's top level
            Physics.SyncTransforms();
            var ground = acropolis.GetComponentsInChildren<MeshCollider>(true)
                .Where(c => WalkerGroundLayers.Contains(LayerMask.LayerToName(c.gameObject.layer))).ToArray();
            Assert.IsTrue(HitsGround(ground, temple.position + Vector3.up * 30f, out float y), "the temple hangs off the acropolis");
            Assert.That(y, Is.EqualTo(temple.position.y).Within(0.5f));
        });
    }

    [Test]
    public void TheFloorRunsUpToTheAcropolis()
    {
        // The acropolis gets moved by hand. Wherever it stands, floor reaches its front wall along its
        // whole width, so the stairs and the statues at their foot never stand over the void, and the
        // east walk leads to it without a break.
        WithLobby(roots =>
        {
            var scenery = roots.First(g => g.name == "SocialLobby_Scenery").transform;
            var acropolis = scenery.GetComponentsInChildren<Transform>(true)
                .First(t => t.name.StartsWith("Lobby_Acropolis") && PrefabUtility.IsOutermostPrefabInstanceRoot(t.gameObject));
            Bounds wall = acropolis.Find("Lobby_AcropolisWalls").GetComponent<Renderer>().bounds;
            Physics.SyncTransforms();
            int ground = LayerMask.GetMask(WalkerGroundLayers);
            // the stairs' hidden ramp starts just before the wall, a little over the floor
            bool Floor(float x, float z) =>
                Physics.Raycast(new Vector3(x, 80f, z), Vector3.down, out RaycastHit hit, 200f, ground, QueryTriggerInteraction.Ignore)
                && hit.point.y > FloorY - 0.5f && hit.point.y < FloorY + 1.5f;
            for (float x = wall.min.x + 0.5f; x < wall.max.x; x += 1f)
                foreach (float before in new[] { 1f, 10f })
                    Assert.IsTrue(Floor(x, wall.min.z - before), $"no floor at x {x:F1}, {before} units before the acropolis");
            for (float z = 270f; z < wall.min.z; z += 1f)
                Assert.IsTrue(Floor(acropolis.position.x, z), $"the walk to the acropolis breaks at z {z:F1}");
        });
    }

    [Test]
    public void LightsCarryNoPaintedFlames()
    {
        // Fire on the sconces and braziers comes from Unity lights and animated billboards, so the
        // rows where the flames were painted are empty.
        var atlas = AssetDatabase.LoadAssetAtPath<Texture2D>(AtlasPath);
        var pixels = new Texture2D(2, 2);
        pixels.LoadImage(System.IO.File.ReadAllBytes(AtlasPath));
        try
        {
            foreach (var (x, y, rows) in new[] { (384, 48, 6), (496, 64, 7) })   // torch_sconce and brazier: top-left in atlas pixels, rows above the cup
                for (int dy = 0; dy < rows; dy++)
                    for (int dx = 0; dx < 16; dx++)
                        Assert.AreEqual(0f, pixels.GetPixel(x + dx, atlas.height - 1 - (y + dy)).a, $"flame pixel at {x + dx}, {y + dy}");
        }
        finally
        {
            Object.DestroyImmediate(pixels);
        }
    }

    [Test]
    public void BazaarStallsAreSolidAndLeaveTheGateOpen()
    {
        // Stalls are arranged by hand, so this checks what any arrangement needs, not where each stands.
        WithLobby(roots =>
        {
            var scenery = roots.First(g => g.name == "SocialLobby_Scenery").transform;
            var colosseum = scenery.GetComponentsInChildren<Transform>(true).First(t => t.name == "Lobby_Colosseum" && t.parent.name == "Colosseum");
            var stalls = scenery.GetComponentsInChildren<Transform>(true)
                .Where(t => t.name.StartsWith("Lobby_Bazaar_") && PrefabUtility.IsAnyPrefabInstanceRoot(t.gameObject)).ToArray();
            Assert.That(stalls.Length, Is.GreaterThanOrEqualTo(6), "a bazaar needs stalls");
            foreach (var stall in stalls)
            {
                Assert.IsNull(stall.GetComponentInChildren<SpriteBillboard>(true), stall.name + " is a flat sprite");
                Assert.IsNotNull(stall.GetComponentInChildren<MeshCollider>(true), stall.name + " has nothing to bump into");
                Vector3 off = stall.position - colosseum.position;
                float angle = Mathf.Atan2(off.z, off.x) * Mathf.Rad2Deg;
                bool onTheApproach = Mathf.Abs(Mathf.DeltaAngle(angle, -90f)) < 30f && FlatDistance(stall.position, colosseum.position) < 75f;
                Assert.IsFalse(onTheApproach, stall.name + " blocks the way to the golden gate");
            }
        });
    }

    [Test]
    public void BannersShowFromBothSides()
    {
        // Banners are hung and turned by hand round the colosseum, so this checks what any
        // arrangement needs: the cloth has a back as well as a front.
        foreach (string name in new[] { "Lobby_BB_BannerRed", "Lobby_BB_BannerTeal" })
        {
            var cloth = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/{name}.prefab").GetComponentInChildren<MeshFilter>(true).sharedMesh;
            int front = cloth.normals.Count(n => n.z < -0.9f), back = cloth.normals.Count(n => n.z > 0.9f);
            Assert.That(front, Is.GreaterThan(0), name);
            Assert.AreEqual(front, back, name + " cannot be seen from behind");
        }
    }

    [Test]
    public void SolidPropsShowNoTransparentFaces()
    {
        // a face showing a transparent texel is a hole you see through: the plinth's corners, the
        // broken column's jagged top and the amphora's handles all had them
        var pixels = new Texture2D(2, 2);
        pixels.LoadImage(System.IO.File.ReadAllBytes(AtlasPath));
        try
        {
            foreach (string name in new[] { "Lobby_Plinth", "Lobby_ColumnStump", "Lobby_Amphora" })
            {
                var mesh = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/{name}.prefab")
                    .GetComponentsInChildren<MeshFilter>(true).Single(f => f.name == name).sharedMesh;
                var uvs = mesh.uv;
                var tris = mesh.triangles;
                for (int t = 0; t < tris.Length; t += 3)
                {
                    Vector2 c = (uvs[tris[t]] + uvs[tris[t + 1]] + uvs[tris[t + 2]]) / 3f;
                    int x = Mathf.FloorToInt(c.x * pixels.width), y = Mathf.FloorToInt(c.y * pixels.height);
                    Assert.AreEqual(255, ((Color32)pixels.GetPixel(x, y)).a, $"{name} triangle {t / 3} shows a transparent texel at {x}, {pixels.height - 1 - y}");
                }
            }
        }
        finally
        {
            Object.DestroyImmediate(pixels);
        }
        // the plinth's cap and base stand out from its body
        var plinth = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/Lobby_Plinth.prefab").GetComponent<MeshFilter>().sharedMesh;
        Assert.That(SideDirections(plinth), Is.EqualTo(4));
        float edge = plinth.bounds.extents.x;
        Assert.IsTrue(plinth.vertices.Any(v => Mathf.Abs(v.x) > edge * 0.6f && Mathf.Abs(v.x) < edge - 0.3f),
            "the plinth's body is as wide as its cap");
    }

    [Test]
    public void OliveLeavesSitCentredOnATaperingTrunk()
    {
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/Lobby_OliveTree.prefab");
        var trunk = prefab.transform.Find("Lobby_OliveTrunk").GetComponent<MeshFilter>().sharedMesh;
        var leaves = prefab.GetComponentInChildren<SpriteBillboard>(true).transform;
        Assert.AreEqual(0f, leaves.localPosition.x, 0.001f, "the leaves turn about a point off the trunk");
        Assert.AreEqual(0f, leaves.localPosition.z, 0.001f, "the leaves turn about a point off the trunk");
        var crown = leaves.GetComponent<MeshFilter>().sharedMesh;
        Assert.AreEqual(0f, crown.bounds.center.x, 0.5f, "the leaves are off-centre");
        Assert.That(crown.bounds.size.z, Is.LessThan(0.05f), "the leaves hang in front of the trunk's axis");
        var verts = trunk.vertices;
        float top = trunk.bounds.max.y;
        var tip = verts.Where(v => v.y > top - 0.4f).ToArray();
        var foot = verts.Where(v => v.y < 0.4f).ToArray();
        Assert.That(tip.Max(v => Mathf.Abs(v.x)), Is.LessThan(0.6f), "the trunk's tip is off the leaves' axis");
        Assert.That(tip.Max(v => Mathf.Abs(v.z)), Is.LessThan(0.6f), "the trunk's tip is off the leaves' axis");
        float Width(Vector3[] ring) => ring.Max(v => v.x) - ring.Min(v => v.x);
        Assert.That(Width(tip), Is.LessThan(Width(foot) * 0.5f), "the trunk does not thin towards the leaves");
    }

    [Test]
    public void TheCraneIsAMachineOfMovingParts()
    {
        var crane = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/Lobby_Crane.prefab");
        Assert.IsNotNull(crane, "no 3D crane");
        Assert.IsNull(crane.GetComponentInChildren<SpriteBillboard>(true), "the crane is still a billboard");
        Assert.IsNull(AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/Lobby_BB_Crane.prefab"));
        var slew = crane.transform.Find("Lobby_CraneSlew");
        Assert.IsNotNull(slew, "nothing to swing the jib round on");
        Assert.AreEqual(0f, slew.localPosition.x, 0.001f, "the slew turns about the pedestal");
        Assert.AreEqual(0f, slew.localPosition.z, 0.001f, "the slew turns about the pedestal");
        Assert.IsNotNull(crane.transform.Find("Lobby_CraneBase").GetComponent<MeshCollider>());
        foreach (string part in new[] { "Lobby_CraneWinch", "Lobby_CraneSheave", "Lobby_CraneRope", "Lobby_CraneLoad" })
        {
            var t = slew.Find(part);
            Assert.IsNotNull(t, part + " does not swing with the jib");
            Assert.IsNotNull(t.GetComponent<MeshRenderer>(), part);
        }
        // the rope hangs from its pivot, so scaling it pays it out; the load hangs at its end
        var rope = slew.Find("Lobby_CraneRope");
        var ropeMesh = rope.GetComponent<MeshFilter>().sharedMesh;
        Assert.AreEqual(0f, ropeMesh.bounds.max.y, 0.01f);
        var load = slew.Find("Lobby_CraneLoad");
        Assert.AreEqual(rope.localPosition.y + ropeMesh.bounds.min.y, load.localPosition.y, 0.01f, "the load is not on the rope's end");
        // the wheels turn about their own centres
        foreach (string wheel in new[] { "Lobby_CraneWinch", "Lobby_CraneSheave" })
        {
            var bounds = slew.Find(wheel).GetComponent<MeshFilter>().sharedMesh.bounds;
            Assert.AreEqual(0f, bounds.center.y, 0.35f, wheel + " is off its axle");
        }
    }

    [Test]
    public void TheFerryIsTwiceItsOldSizeAndClosedBelow()
    {
        var ferry = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/Lobby_Ferry.prefab").GetComponent<MeshFilter>().sharedMesh;
        Assert.That(ferry.bounds.size.x, Is.GreaterThanOrEqualTo(60f), "the ferry was 30 units long");
        Assert.That(ferry.bounds.size.z, Is.GreaterThanOrEqualTo(12.5f), "the ferry was 6.25 units wide");
        Assert.That(ferry.normals.Count(n => n.y < -0.9f), Is.GreaterThan(0), "the hull has no bottom");
        Assert.That(ferry.normals.Count(n => n.x < -0.9f), Is.GreaterThan(0), "the stern is open");
        Assert.That(ferry.bounds.min.y, Is.LessThan(-2f), "the hull stops at the waterline");
    }

    [Test]
    public void EveryPlayerHasABerthBesideAGalley()
    {
        var galley = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/Lobby_Galley.prefab");
        Assert.IsNotNull(galley, "no galley");
        Assert.IsNull(galley.GetComponentInChildren<SpriteBillboard>(true), "the sailboat is still a billboard");
        var sail = galley.transform.Find("Lobby_GalleySail");
        Assert.AreEqual(ClothShader, sail.GetComponent<MeshRenderer>().sharedMaterial.shader.name, "the sail does not move with the wind");
        Assert.That(galley.transform.Find("Lobby_Galley").GetComponent<MeshFilter>().sharedMesh.bounds.size.x, Is.GreaterThanOrEqualTo(28f));
        Assert.IsNull(AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/Lobby_BB_Sailboat.prefab"));

        WithLobby(roots =>
        {
            var berths = roots.Select(g => g.GetComponent<Chainbound.Hub.HubBerths>()).Single(b => b != null);
            Assert.AreEqual(Chainbound.Hub.HubSessionService.MaxPlayers, berths.Count, "a berth for every player the hub holds");
            var scenery = roots.First(g => g.name == "SocialLobby_Scenery");
            Physics.SyncTransforms();
            var ground = scenery.GetComponentsInChildren<MeshCollider>(true)
                .Where(c => WalkerGroundLayers.Contains(LayerMask.LayerToName(c.gameObject.layer))).ToArray();
            var galleys = scenery.GetComponentsInChildren<Transform>(true)
                .Where(t => PrefabUtility.IsOutermostPrefabInstanceRoot(t.gameObject) &&
                            PrefabUtility.GetCorrespondingObjectFromSource(t.gameObject)?.name == "Lobby_Galley")
                .Select(t => t.position).ToArray();
            var spots = new List<Vector3>();
            for (int i = 0; i < berths.Count; i++)
            {
                Assert.IsTrue(berths.TryGet(i, out Transform berth), "berth " + i);
                Vector3 at = berth.position;
                Assert.IsTrue(HitsGround(ground, at + Vector3.up * 20f, out float y), "berth " + i + " is not on the dock");
                Assert.AreEqual(FloorY, y, 0.01f, "berth " + i);
                // galleys moor about 10 units off the ladder; hand-placed ones sit a little further out
                Assert.That(galleys.Min(g => FlatDistance(g, at)), Is.LessThan(12f), "berth " + i + " has no galley beside it");
                Assert.IsFalse(spots.Any(s => FlatDistance(s, at) < 5f), "berth " + i + " shares its spot");
                spots.Add(at);
            }
            Assert.That(galleys.Length, Is.GreaterThanOrEqualTo(berths.Count));
            berths.TryGet(0, out Transform first);
            Assert.That(FlatDistance(roots.First(g => g.name == "HubSpawn").transform.position, first.position), Is.LessThan(0.01f),
                "the solo walker does not start at the first berth");
        });
    }

    [Test]
    public void TheHarbourUsesLoomvillesWater()
    {
        Assert.IsNull(AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/Lobby_Water.prefab"), "the flat water prefab is still there");
        WithLobby(roots =>
        {
            var scenery = roots.First(g => g.name == "SocialLobby_Scenery");
            var grid = scenery.GetComponentInChildren<WaterPatchGrid>(true);
            Assert.IsNotNull(grid, "no wave water in the harbour");
            var material = new SerializedObject(grid).FindProperty("sharedMaterial").objectReferenceValue;
            Assert.AreEqual("Assets/Scripts/World/Environment/Runtime/Water/WaterWaves.mat", AssetDatabase.GetAssetPath(material),
                "the harbour does not share Loomville's water");
            Assert.IsFalse(scenery.GetComponentsInChildren<MeshFilter>(true).Any(f => f.sharedMesh != null && f.sharedMesh.name == "Lobby_Water"),
                "the old flat water is still in the scene");
        });
    }

    // Distinct horizontal directions the mesh's side faces look in (4 for a box, 10 for a decagon).
    private static int SideDirections(Mesh mesh) => mesh.normals
        .Where(n => Mathf.Abs(n.y) < 0.5f)
        .Select(n => Mathf.RoundToInt(Mathf.Atan2(n.z, n.x) * Mathf.Rad2Deg / 2f))
        .Distinct().Count();

    // Edges used by only one triangle once vertices at the same place are joined.
    private static int OpenEdges(Mesh mesh)
    {
        var verts = mesh.vertices;
        var id = verts.Select(v => (Mathf.RoundToInt(v.x * 1000), Mathf.RoundToInt(v.y * 1000), Mathf.RoundToInt(v.z * 1000))).ToArray();
        var edges = new Dictionary<((int, int, int), (int, int, int)), int>();
        var tris = mesh.triangles;
        for (int t = 0; t < tris.Length; t += 3)
            for (int e = 0; e < 3; e++)
            {
                var a = id[tris[t + e]];
                var b = id[tris[t + (e + 1) % 3]];
                if (a.Equals(b)) continue;
                var key = a.CompareTo(b) < 0 ? (a, b) : (b, a);
                edges[key] = edges.TryGetValue(key, out int n) ? n + 1 : 1;
            }
        return edges.Values.Count(n => n != 2);
    }

    private static void WithPrefab(string name, System.Action<GameObject> check)
    {
        Scene preview = EditorSceneManager.NewPreviewScene();
        try
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/{name}.prefab");
            check((GameObject)PrefabUtility.InstantiatePrefab(prefab, preview));
        }
        finally
        {
            EditorSceneManager.ClosePreviewScene(preview);
        }
    }

    [Test]
    public void BuntingBannersAndPennantsWaveInTheWind()
    {
        foreach (string name in ClothPrefabs)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/{name}.prefab");
            // the pennant's pole is scenery; its flag is the cloth
            var renderer = prefab.GetComponentsInChildren<MeshRenderer>(true).Single(r => r.sharedMaterial.shader.name == ClothShader);
            var cloth = renderer.sharedMaterial;
            Assert.AreEqual(ClothShader, cloth.shader.name, name);
            Assert.IsTrue(cloth.IsKeywordEnabled("_ALPHATEST_ON"), name + " needs alpha clipping like the scenery");
            Vector4 mask = cloth.GetVector("_ClothMask");
            Assert.That(mask.z > mask.x && mask.w > mask.y, name + " moves no texels");

            // The shader finds each vertex's texel from a UV a hair inside it; one on an edge would
            // be read as the neighbouring texel and tear the cloth.
            var atlas = (Texture2D)cloth.GetTexture("_BaseMap");
            foreach (Vector2 uv in renderer.GetComponent<MeshFilter>().sharedMesh.uv)
            {
                float fx = uv.x * atlas.width - Mathf.Floor(uv.x * atlas.width);
                float fy = uv.y * atlas.height - Mathf.Floor(uv.y * atlas.height);
                Assert.That(Mathf.Min(fx, 1f - fx), Is.GreaterThan(0.0005f), $"{name} u={uv.x}");
                Assert.That(Mathf.Min(fy, 1f - fy), Is.GreaterThan(0.0005f), $"{name} v={uv.y}");
            }
        }
    }

    [Test]
    public void BannersLetWalkersThrough()
    {
        foreach (string name in new[] { "Lobby_BB_BannerRed", "Lobby_BB_BannerTeal" })
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/{name}.prefab");
            Assert.IsEmpty(prefab.GetComponentsInChildren<Collider>(true), name + " should part for walkers, not stop them");
            Assert.That(prefab.GetComponent<Renderer>() != null || prefab.GetComponentInChildren<SpriteBillboard>(true) != null);
        }
        WithLobby(roots => Assert.IsNotNull(roots.First(g => g.name == "HubLobby").GetComponent<ClothWindField>(),
            "nothing feeds the cloth its wind and walkers"));
    }

    [Test]
    public void SolidSceneryHasMeshColliders()
    {
        foreach (string path in PrefabPaths())
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            foreach (var renderer in prefab.GetComponentsInChildren<Renderer>(true))
            {
                if (renderer.GetComponent<SpriteBillboard>() != null)
                    continue;
                if (!SolidLayers.Contains(LayerMask.LayerToName(renderer.gameObject.layer)))
                    continue;
                var collider = renderer.GetComponent<MeshCollider>();
                Assert.IsNotNull(collider, $"{path}/{renderer.name} has no mesh collider");
                Assert.IsFalse(collider.isTrigger, $"{path}/{renderer.name}");
                Assert.AreSame(renderer.GetComponent<MeshFilter>().sharedMesh, collider.sharedMesh, $"{path}/{renderer.name}");
            }
            // a trigger (the temple's door trigger) is not scenery to bump into
            foreach (var collider in prefab.GetComponentsInChildren<Collider>(true).Where(c => !c.isTrigger))
                Assert.IsInstanceOf<MeshCollider>(collider, $"{path}/{collider.name}");
        }
    }

    [Test]
    public void WalkablePiecesAreOnGround()
    {
        string[] walkable = { "Lobby_DockDeck", "Lobby_Road", "Lobby_Sidewalk", "Lobby_Grass", "Lobby_Plaza" };
        foreach (string name in walkable)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/{name}.prefab");
            Assert.AreEqual("Ground", LayerMask.LayerToName(prefab.layer), name);
            Assert.IsNotNull(prefab.GetComponent<MeshCollider>(), name);
        }
        var temple = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/Lobby_Temple.prefab");
        Assert.AreEqual("Ground", LayerMask.LayerToName(temple.transform.Find("Lobby_TemplePodium").gameObject.layer));
        var colosseum = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/Lobby_Colosseum.prefab");
        Assert.AreEqual("Ground", LayerMask.LayerToName(colosseum.transform.Find("Lobby_ArenaFloor").gameObject.layer));
    }

    [Test]
    public void ColosseumHasOneGoldenGateFacingTheDocks()
    {
        var colosseum = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/Lobby_Colosseum.prefab");
        var leaves = colosseum.GetComponentsInChildren<MeshFilter>(true).Where(f => f.name.StartsWith("Lobby_GoldenGate_")).ToArray();
        Assert.AreEqual(2, leaves.Length, "one gate, two leaves");
        foreach (var leaf in leaves)
        {
            Assert.IsNotNull(leaf.GetComponent<MeshCollider>(), leaf.name);
            // The leaves span local +x, so a gate facing -z (down the road) has no yaw.
            Assert.That(Mathf.DeltaAngle(0f, leaf.transform.localEulerAngles.y), Is.EqualTo(0f).Within(0.5f), leaf.name);
        }
        var threshold = colosseum.GetComponentsInChildren<Transform>(true).Single(t => t.name == "Lobby_GateThreshold");
        Assert.That(threshold.localPosition.z, Is.LessThan(-40f), "the gateway is on the side toward the docks");
        Assert.That(Mathf.Abs(threshold.localPosition.x), Is.LessThan(0.01f), "the gateway is centred on the road");
    }

    [Test]
    public void OpenPlazaLiesBetweenTheFountainAndTheColosseum()
    {
        WithLobby(roots =>
        {
            var scenery = roots.First(g => g.name == "SocialLobby_Scenery").transform;
            var fountain = scenery.GetComponentsInChildren<Transform>(true).First(t => t.name == "Lobby_Fountain" && t.parent.name == "Plaza");
            var threshold = scenery.GetComponentsInChildren<Transform>(true).Single(t => t.name == "Lobby_GateThreshold");
            float gap = threshold.position.z - fountain.position.z;
            Assert.That(gap, Is.GreaterThanOrEqualTo(70f), "room to roam between the fountain and the colosseum");

            // No building stands in the open square on the road's axis. Props (signs, boards, stalls)
            // are placed there by hand and may stand anywhere.
            Physics.SyncTransforms();
            var buildings = new[] { "Lobby_Stoa", "Lobby_Temple", "Lobby_House_A", "Lobby_House_B", "Lobby_House_C", "Lobby_Station",
                                    "Lobby_Colosseum", "Lobby_Aqueduct", "Lobby_Fountain" };
            var solids = scenery.GetComponentsInChildren<Collider>(true).Where(c => !c.isTrigger &&
                new[] { "Buildings", "Trees" }.Contains(LayerMask.LayerToName(c.gameObject.layer)) &&
                buildings.Contains(PrefabUtility.GetNearestPrefabInstanceRoot(c.gameObject)?.name.Split(' ')[0])).ToArray();
            for (float z = fountain.position.z + 15f; z < threshold.position.z - 15f; z += 5f)
            {
                var ray = new Ray(new Vector3(fountain.position.x, 30f, z), Vector3.down);
                Assert.IsFalse(solids.Any(c => c.Raycast(ray, out _, 40f)), "something blocks the open square at z " + z);
            }

            int stoas = scenery.GetComponentsInChildren<Transform>(true).Count(t => t.name == "Lobby_Stoa" && t.parent.name == "Agora");
            Assert.That(stoas, Is.GreaterThanOrEqualTo(6), "market halls should line the agora");
        });
    }

    [Test]
    public void BillboardsTurnToFaceTheCamera()
    {
        Scene preview = EditorSceneManager.NewPreviewScene();
        try
        {
            var cameraObject = new GameObject("TestCamera");
            SceneManager.MoveGameObjectToScene(cameraObject, preview);
            var camera = cameraObject.AddComponent<Camera>();
            camera.scene = preview;
            camera.transform.SetPositionAndRotation(new Vector3(40f, 20f, -40f), Quaternion.Euler(20f, -45f, 0f));
            int checkedCount = 0;
            foreach (string path in PrefabPaths())
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if (prefab.GetComponentInChildren<SpriteBillboard>(true) == null)
                    continue;
                var instance = (GameObject)PrefabUtility.InstantiatePrefab(prefab, preview);
                var board = instance.GetComponentInChildren<SpriteBillboard>(true);
                Assert.AreEqual(UnityEngine.Rendering.ShadowCastingMode.Off, board.GetComponent<Renderer>().shadowCastingMode, path);
                board.SetTargetCamera(camera);
                Vector3 facing = -board.transform.forward;
                Vector3 toCamera = Vector3.ProjectOnPlane(camera.transform.position - board.transform.position, Vector3.up);
                Assert.That(Vector3.Angle(Vector3.ProjectOnPlane(facing, Vector3.up), toCamera), Is.LessThan(46f), path);
                checkedCount++;
            }
            // only the olive trees' leaves and the banners are still billboards
            Assert.That(checkedCount, Is.GreaterThanOrEqualTo(3));
        }
        finally
        {
            EditorSceneManager.ClosePreviewScene(preview);
        }
    }

    [Test]
    public void LobbyCameraFollowsTheAvatarWithTheExploreProfile()
    {
        WithLobby(roots =>
        {
            var follow = roots.First(g => g.name == "Main Camera").GetComponent<TopDownCameraController3D>();
            Assert.IsNotNull(follow, "the lobby camera does not follow the avatar");
            Assert.That(Quaternion.Angle(Quaternion.identity, follow.transform.rotation), Is.LessThan(0.01f),
                "the rig supplies the pitch; a tilted camera adds to it");
            var settings = new SerializedObject(follow);
            var profile = settings.FindProperty("defaultProfile").objectReferenceValue;
            Assert.AreEqual("ExploreProfile", profile != null ? profile.name : null);
            Assert.IsFalse(settings.FindProperty("enforceAspectRatio").boolValue, "the lobby fills phone screens, no letterbox");
            var lobby = roots.First(g => g.name == "HubLobby");
            Assert.IsNotNull(lobby.GetComponent<PlayerInteractor>(), "nothing routes Interact while the overworld player is parked");
            var director = new SerializedObject(lobby.GetComponent<Chainbound.Hub.HubLobbyDirector>());
            Assert.AreSame(follow, director.FindProperty("lobbyCamera").objectReferenceValue,
                "the director must point the lobby camera, not the overworld rig, at the avatar");
        });
    }

    [Test]
    public void HubAvatarWearsThePlayerSprite()
    {
        const string hubPath = "Assets/Prefabs/Player/HubAvatar.prefab";
        var avatar = AssetDatabase.LoadAssetAtPath<GameObject>(hubPath);
        var visual = avatar.transform.Find("Visual");
        Assert.IsNotNull(visual, "no sprite Visual on the hub avatar");
        var sprite = visual.GetComponent<MeshRendererPlayerVisual>();
        Assert.IsNotNull(sprite);
        Assert.IsNotNull(visual.GetComponent<SpriteBillboard>());
        Assert.AreEqual(new Vector2(5f, 5f), new SerializedObject(sprite).FindProperty("spriteSize").vector2Value,
            "the sprite should stand 5 units tall like the overworld player");
        Assert.AreSame(visual.GetComponent<PlayerAnimationController3D_Mesh>(),
            new SerializedObject(avatar.GetComponent<Chainbound.Hub.HubAvatar>()).FindProperty("spriteAnimation").objectReferenceValue);
        Assert.IsFalse(avatar.GetComponent<MeshRenderer>().enabled, "the grey capsule should be hidden");
        Assert.IsNotNull(avatar.transform.Find("Shadow"));

        // Nothing may still point into PlayerRoot.prefab, or the hub avatar would drive the overworld player.
        foreach (var component in avatar.GetComponentsInChildren<Component>(true))
        {
            var it = new SerializedObject(component).GetIterator();
            while (it.Next(true))
            {
                if (it.propertyType != SerializedPropertyType.ObjectReference || it.objectReferenceValue == null)
                    continue;
                Assert.AreNotEqual("Assets/Prefabs/Player/PlayerRoot.prefab", AssetDatabase.GetAssetPath(it.objectReferenceValue),
                    $"{component.GetType().Name}.{it.propertyPath}");
            }
        }
    }

    [Test]
    public void ColosseumInteractableStandsAtTheGoldenGate()
    {
        WithLobby(roots =>
        {
            var threshold = roots.First(g => g.name == "SocialLobby_Scenery").GetComponentsInChildren<Transform>(true)
                .Single(t => t.name == "Lobby_GateThreshold");
            var gates = roots.Where(g => g.GetComponent<Chainbound.Hub.ColosseumInteractable>() != null).ToArray();
            Assert.AreEqual(1, gates.Length, "one Colosseum interactable for the one gate");
            var gate = gates[0];
            Assert.That(FlatDistance(gate.transform.position, threshold.position), Is.LessThan(0.1f), gate.name);
            var trigger = gate.GetComponent<BoxCollider>();
            Assert.IsTrue(trigger.isTrigger, gate.name);
            Assert.That(trigger.size.x, Is.GreaterThanOrEqualTo(20f), gate.name + " trigger narrower than the gateway");
            var cube = gate.GetComponent<MeshRenderer>();
            Assert.IsTrue(cube == null || !cube.enabled, gate.name + " still shows the placeholder cube");
        });
    }

    [Test]
    public void LobbySceneHasSceneryOnGroundAtSpawnHeight()
    {
        WithLobby(roots =>
        {
            var scenery = roots.FirstOrDefault(g => g.name == "SocialLobby_Scenery");
            Assert.IsNotNull(scenery);
            foreach (string placeholder in new[] { "Dock_Ground", "Dock_Ground (1)" })
            {
                var go = roots.FirstOrDefault(g => g.name == placeholder);
                Assert.IsTrue(go == null || !go.activeSelf, placeholder + " (magenta placeholder) should stay disabled");
            }
            Physics.SyncTransforms();
            var spawn = roots.First(g => g.name == "HubSpawn").transform.position;
            var ground = scenery.GetComponentsInChildren<MeshCollider>(true)
                .Where(c => WalkerGroundLayers.Contains(LayerMask.LayerToName(c.gameObject.layer))).ToArray();
            Assert.IsTrue(HitsGround(ground, new Vector3(spawn.x, 20f, spawn.z), out float y), "nothing to stand on at the spawn");
            Assert.AreEqual(FloorY, y, 0.01f);
            foreach (var probe in new[] { new Vector3(5f, 20f, 90f), new Vector3(-30f, 20f, 190f), new Vector3(5f, 20f, 228f) })
            {
                Assert.IsTrue(HitsGround(ground, probe, out y), "no ground at " + probe);
                Assert.AreEqual(FloorY, y, 0.01f, probe.ToString());
            }
        });
    }

    [Test]
    public void CameraZonesTurnTheViewOnTheWaysToTheLandmarks()
    {
        WithLobby(roots =>
        {
            var zones = roots.SelectMany(r => r.GetComponentsInChildren<CameraZoneBehavior>(true)).ToDictionary(z => z.name);
            // the road and the acropolis approach look north, low and far back; the west looks to the
            // labyrinth; the gaps between the halls turn the default view away from the colosseum
            foreach (var (name, profile, yaw) in new[] { ("CameraZone_Road", "AcademyProfile", 0), ("CameraZone_West", "AcademyProfile", -1),
                                                          ("CameraZone_WestGap", null, -1), ("CameraZone_EastGap", null, 1),
                                                          ("CameraZone_Acropolis", "AcademyProfile", 0) })
            {
                Assert.IsTrue(zones.TryGetValue(name, out CameraZoneBehavior zone), "no " + name);
                Assert.AreEqual(profile, zone.ZoneProfile != null ? zone.ZoneProfile.name : null, name);
                Assert.AreEqual(yaw, new SerializedObject(zone).FindProperty("yawRotation90Steps").intValue, name);
                Assert.IsNotNull(zone.GetComponent<CameraZoneTrigger>(), name);
                Assert.IsTrue(zone.GetComponentsInChildren<BoxCollider>(true).All(b => b.isTrigger), name + " blocks walkers");
            }
        });
    }

    // what a camera zone's camera must never sit inside, taken by their renderers' bounds
    private static readonly string[] Buildings = { "Lobby_Colosseum", "Lobby_Stoa", "Lobby_House", "Lobby_Temple", "Lobby_Acropolis", "Lobby_Parthenon" };

    [Test]
    public void CameraZonesKeepTheCameraOutOfTheBuildings()
    {
        var explore = AssetDatabase.LoadAssetAtPath<CameraProfile>("Assets/Scripts/Camera/Profiles/ExploreProfile.asset");
        // a zone holds the walker while any of its capsule overlaps the zone's buffer
        var capsule = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Player/HubAvatar.prefab").GetComponent<CapsuleCollider>();
        float reach = capsule.radius + new Vector2(capsule.center.x, capsule.center.z).magnitude;
        WithLobby(roots =>
        {
            var solids = roots.SelectMany(r => r.GetComponentsInChildren<Transform>(true))
                .Where(t => Buildings.Any(t.name.StartsWith) && t.GetComponentInChildren<Renderer>(true) != null)
                .Select(t =>
                {
                    var renderers = t.GetComponentsInChildren<Renderer>(true);
                    Bounds bounds = renderers[0].bounds;
                    foreach (var r in renderers) bounds.Encapsulate(r.bounds);
                    return (t.name, bounds);
                }).ToList();
            Assert.That(solids.Count, Is.GreaterThanOrEqualTo(16), "the colosseum, halls, houses, temples and acropolis");
            var zones = roots.SelectMany(r => r.GetComponentsInChildren<CameraZoneBehavior>(true)).ToList();
            Assert.IsNotEmpty(zones);
            Physics.SyncTransforms();
            int ground = LayerMask.GetMask(WalkerGroundLayers), checkedPoints = 0;
            foreach (var zone in zones)
            {
                CameraProfile profile = zone.ZoneProfile != null ? zone.ZoneProfile : explore;
                int yaw = new SerializedObject(zone).FindProperty("yawRotation90Steps").intValue;
                float buffer = new SerializedObject(zone.GetComponent<CameraZoneTrigger>()).FindProperty("bufferZoneExtension").floatValue;
                // the settled camera from the player's feet: the rig's lift, then the profile's offset pitched and turned
                Vector3 offset = Vector3.up * profile.yAxisOffset +
                                 Quaternion.Euler(0f, yaw * 90f, 0f) * (Quaternion.Euler(profile.pitchAngle, 0f, 0f) * profile.followOffset);
                foreach (var box in zone.GetComponentsInChildren<BoxCollider>(true))
                {
                    Bounds held = box.bounds;
                    held.Expand(2f * (buffer + reach));
                    for (float x = held.min.x; x <= held.max.x; x += 1f)
                        for (float z = held.min.z; z <= held.max.z; z += 1f)
                        {
                            // the walker stands on the highest floor there (the acropolis rises 20 units); nowhere to stand, no walker
                            if (!Physics.Raycast(new Vector3(x, 80f, z), Vector3.down, out RaycastHit floor, 200f, ground, QueryTriggerInteraction.Ignore))
                                continue;
                            checkedPoints++;
                            Vector3 camera = floor.point + offset;
                            foreach (var (name, bounds) in solids)
                                Assert.IsFalse(bounds.Contains(camera), $"{zone.name}: a player at {x}, {z} puts the camera inside {name}");
                        }
                }
            }
            Assert.That(checkedPoints, Is.GreaterThan(10000), "the zones lie over walkable ground");
        });
    }

    private static void WithLobby(System.Action<GameObject[]> check)
    {
        Scene scene = SceneManager.GetSceneByPath(LobbyScene);
        bool opened = !scene.isLoaded;
        if (opened)
            scene = EditorSceneManager.OpenScene(LobbyScene, OpenSceneMode.Additive);
        try
        {
            check(scene.GetRootGameObjects());
        }
        finally
        {
            if (opened)
                EditorSceneManager.CloseScene(scene, true);
        }
    }

    private static float FlatDistance(Vector3 a, Vector3 b) => Vector2.Distance(new Vector2(a.x, a.z), new Vector2(b.x, b.z));

    private static bool HitsGround(MeshCollider[] colliders, Vector3 origin, out float y)
    {
        y = float.NaN;
        var ray = new Ray(origin, Vector3.down);
        foreach (var collider in colliders)
        {
            if (collider.Raycast(ray, out RaycastHit hit, 100f))
            {
                y = hit.point.y;
                return true;
            }
        }
        return false;
    }
}
#endif
