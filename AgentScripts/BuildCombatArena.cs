using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

// Builds the PvP combat stage, the far half of a colosseum, from the OBJ models and layout written
// by AgentScripts/combat_arena_models.py. Its scenery is on the Social Lobby's atlas and scenery
// material; its banners and drape on cloth materials of its own (Environment/ClothWindLit, like the
// lobby's banners); its crowd is one mesh drawn by Environment/CrowdCheerLit.
//   unity command run_script --file AgentScripts/BuildCombatArena.cs --entry BuildCombatArena.Import
//   ... --entry BuildCombatArena.Prefab    (the crowd mesh and material, then Stages/Colosseum.prefab)
//   ... --entry BuildCombatArena.Harness   (Combat2_TestHarness open: adds the stage, inactive, beside the others)
public static class BuildCombatArena
{
    const string ModelDir = "Assets/Sprites/World/CombatArena/Models";
    const string ArenaDir = "Assets/Sprites/World/CombatArena";
    const string CrowdMeshPath = ArenaDir + "/Arena_Crowd.asset";
    const string CrowdMaterialPath = ArenaDir + "/CombatArena_Crowd.mat";
    const string CrowdShader = "Environment/CrowdCheerLit";
    const string AtlasPath = "Assets/Sprites/World/SocialLobby/social_lobby_scenery.png";
    const string MaterialPath = "Assets/Sprites/World/SocialLobby/SocialLobby_Scenery.mat";
    const string ClothShader = "Environment/ClothWindLit";
    const string PrefabPath = "Assets/Prefabs/Combat/Stages/Colosseum.prefab";
    const string LayoutPath = "AgentScripts/combat_arena_layout.json";
    const string HarnessPath = "Assets/Scenes/Combat2_TestHarness.unity";
    const string StageId = "colosseum";
    // The middle of the sand sits between the two teams' slots (z -7.5 and -17.5 in the harness).
    static readonly Vector3 HarnessPosition = new Vector3(0f, 0f, -12.5f);

    [Serializable] class Layout { public float pixel; public int[] atlas; public Part[] parts; public Cloth[] cloths; public Piece[] pieces; public Crowd crowd; }
    [Serializable] class Cloth { public string name; public float[] anchor; public float[] mask; public float[] shift; public float[] wave; public float[] push; }
    [Serializable] class Part { public string model; public string layer; public bool collider; }
    [Serializable] class Crowd { public int[] cell; public int cheerRow; public Person[] people; }
    [Serializable] class Person { public float[] at; public float[] along; public int fan; public float phase; public float rate; }
    [Serializable] class Piece { public string model; public float[] at; public float rotY; public string layer; public string material; }

    // JsonUtility cannot see types compiled into run_script's temporary assembly, so use Newtonsoft.
    static Layout Load() => Newtonsoft.Json.JsonConvert.DeserializeObject<Layout>(File.ReadAllText(LayoutPath));

    static Vector3 V(float[] a) => new Vector3(a[0], a[1], a[2]);

    static int Layer(string name)
    {
        int layer = LayerMask.NameToLayer(name);
        if (layer < 0) throw new InvalidOperationException("Missing layer " + name);
        return layer;
    }

    // Step 1: import the OBJs with the settings the lobby's Crocotile-style models use.
    public static string Import()
    {
        string[] objs = Directory.GetFiles(ModelDir, "*.obj").Select(p => p.Replace('\\', '/')).OrderBy(p => p).ToArray();
        foreach (string path in objs)
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
        int changed = 0;
        foreach (string path in objs)
        {
            var importer = (ModelImporter)AssetImporter.GetAtPath(path);
            importer.globalScale = 1f;
            importer.useFileScale = true;
            importer.importNormals = ModelImporterNormals.Import;
            importer.materialImportMode = ModelImporterMaterialImportMode.None;
            importer.importAnimation = false;
            importer.animationType = ModelImporterAnimationType.None;
            importer.importCameras = false;
            importer.importLights = false;
            importer.importBlendShapes = false;
            importer.isReadable = false;
            importer.meshCompression = ModelImporterMeshCompression.Off;
            importer.generateSecondaryUV = false;
            importer.SaveAndReimport();
            changed++;
        }
        return $"models={objs.Length} reimported={changed}";
    }

    static Mesh ModelMesh(string model) =>
        AssetDatabase.LoadAllAssetsAtPath($"{ModelDir}/{model}.obj").OfType<Mesh>().FirstOrDefault()
        ?? throw new InvalidOperationException("no mesh in " + model + ": run Import");

    // The crowd: one quad per spectator, facing the middle, its cell in arena_crowd as uv and its
    // beat (phase, rate) as uv2 for the shader.
    static Mesh CrowdMesh(Layout layout)
    {
        var crowd = layout.crowd;
        float w = crowd.cell[2] * layout.pixel, h = crowd.cell[3] * layout.pixel;
        float aw = layout.atlas[0], ah = layout.atlas[1];
        var vertices = new List<Vector3>();
        var normals = new List<Vector3>();
        var uvs = new List<Vector2>();
        var beats = new List<Vector2>();
        var triangles = new List<int>();
        foreach (var person in crowd.people)
        {
            Vector3 foot = V(person.at);
            var along = new Vector3(person.along[0], 0f, person.along[1]);
            Vector3 toMiddle = Vector3.Cross(Vector3.up, along);
            Vector3 left = foot - along * (w / 2f), right = foot + along * (w / 2f), up = Vector3.up * h;
            float x0 = crowd.cell[0] + crowd.cell[2] * person.fan, x1 = x0 + crowd.cell[2];
            float top = crowd.cell[1], bottom = top + crowd.cell[3];
            int i = vertices.Count;
            vertices.AddRange(new[] { left, left + up, right + up, right });
            uvs.AddRange(new[] { new Vector2(x0 / aw, 1f - bottom / ah), new Vector2(x0 / aw, 1f - top / ah),
                                 new Vector2(x1 / aw, 1f - top / ah), new Vector2(x1 / aw, 1f - bottom / ah) });
            for (int k = 0; k < 4; k++)
            {
                normals.Add(toMiddle);
                beats.Add(new Vector2(person.phase, person.rate));
            }
            triangles.AddRange(new[] { i, i + 1, i + 2, i, i + 2, i + 3 });
        }
        var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(CrowdMeshPath);
        bool created = mesh == null;
        if (created) mesh = new Mesh { name = "Arena_Crowd" };
        mesh.Clear();
        mesh.SetVertices(vertices);
        mesh.SetNormals(normals);
        mesh.SetUVs(0, uvs);
        mesh.SetUVs(1, beats);
        mesh.SetTriangles(triangles, 0);
        mesh.RecalculateBounds();
        // the hop lifts spectators a few texels above their seats
        var b = mesh.bounds;
        b.Expand(new Vector3(0f, 2f, 0f));
        mesh.bounds = b;
        if (created) AssetDatabase.CreateAsset(mesh, CrowdMeshPath);
        else EditorUtility.SetDirty(mesh);
        return mesh;
    }

    static Material CrowdMaterial(Layout layout)
    {
        var material = AssetDatabase.LoadAssetAtPath<Material>(CrowdMaterialPath);
        var shader = Shader.Find(CrowdShader) ?? throw new InvalidOperationException("shader " + CrowdShader + " missing");
        if (material == null)
        {
            material = new Material(shader) { name = "CombatArena_Crowd" };
            AssetDatabase.CreateAsset(material, CrowdMaterialPath);
        }
        material.shader = shader;
        material.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(AtlasPath));
        material.SetFloat("_CheerRow", layout.crowd.cheerRow);
        material.SetFloat("_TexelSize", layout.pixel);
        material.enableInstancing = false;
        EditorUtility.SetDirty(material);
        return material;
    }

    // Step 2: the crowd mesh and material, then the stage prefab: scenery parts on the lobby's
    // material, the crowd, the banners and drape on their cloth, the ruins, a stage marker and the
    // wind field that blows the cloth.
    public static string Prefab()
    {
        var layout = Load();
        var material = AssetDatabase.LoadAssetAtPath<Material>(MaterialPath) ?? throw new InvalidOperationException("lobby material missing");
        var crowdMesh = CrowdMesh(layout);
        var crowdMaterial = CrowdMaterial(layout);
        var root = new GameObject("Colosseum");
        try
        {
            var marker = new SerializedObject(root.AddComponent<Chainbound.Combat.CombatStageMarker>());
            marker.FindProperty("stageId").stringValue = StageId;
            marker.ApplyModifiedPropertiesWithoutUndo();
            root.AddComponent<ClothWindField>();
            foreach (var part in layout.parts)
            {
                var go = new GameObject(part.model) { layer = Layer(part.layer) };
                go.transform.SetParent(root.transform, false);
                Mesh mesh = ModelMesh(part.model);
                go.AddComponent<MeshFilter>().sharedMesh = mesh;
                go.AddComponent<MeshRenderer>().sharedMaterial = material;
                if (part.collider) go.AddComponent<MeshCollider>().sharedMesh = mesh;
            }
            var crowd = new GameObject("Arena_Crowd") { layer = Layer("PartialOccluders") };
            crowd.transform.SetParent(root.transform, false);
            crowd.AddComponent<MeshFilter>().sharedMesh = crowdMesh;
            var crowdRenderer = crowd.AddComponent<MeshRenderer>();
            crowdRenderer.sharedMaterial = crowdMaterial;
            crowdRenderer.shadowCastingMode = ShadowCastingMode.Off;
            var cloths = layout.cloths.ToDictionary(c => c.name, c => ClothMaterial(c, material));
            var pieces = new GameObject("Pieces").transform;
            pieces.SetParent(root.transform, false);
            foreach (var piece in layout.pieces)
            {
                var go = new GameObject(piece.model) { layer = Layer(piece.layer) };
                go.transform.SetParent(pieces, false);
                go.transform.localPosition = V(piece.at);
                go.transform.localRotation = Quaternion.Euler(0f, piece.rotY, 0f);
                Mesh mesh = ModelMesh(piece.model);
                go.AddComponent<MeshFilter>().sharedMesh = mesh;
                bool cloth = !string.IsNullOrEmpty(piece.material);
                var renderer = go.AddComponent<MeshRenderer>();
                renderer.sharedMaterial = cloth ? cloths[piece.material] : material;
                if (!cloth && piece.layer == "Buildings") go.AddComponent<MeshCollider>().sharedMesh = mesh;
            }
            PrefabUtility.SaveAsPrefabAsset(root, PrefabPath);
        }
        finally { Object.DestroyImmediate(root); }
        AssetDatabase.SaveAssets();
        return $"prefab={PrefabPath} spectators={layout.crowd.people.Length} pieces={layout.pieces.Length} cloths={layout.cloths.Length}";
    }

    static Vector4 V4(float[] a) => new Vector4(a[0], a[1], a[2], a[3]);

    // A copy of the lobby scenery material on the cloth shader, its wind settings from the layout,
    // as BuildSocialLobby makes the lobby's banners.
    static Material ClothMaterial(Cloth cloth, Material scenery)
    {
        string path = $"{ArenaDir}/{cloth.name}.mat";
        var material = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (material == null)
        {
            AssetDatabase.CopyAsset(MaterialPath, path);
            material = AssetDatabase.LoadAssetAtPath<Material>(path);
        }
        var shader = Shader.Find(ClothShader) ?? throw new InvalidOperationException("Missing shader " + ClothShader);
        if (material.shader != shader) material.shader = shader;
        material.SetTexture("_BaseMap", scenery.GetTexture("_BaseMap"));
        material.SetFloat("_AlphaClip", 1f);
        material.SetFloat("_Cutoff", scenery.GetFloat("_Cutoff"));
        material.EnableKeyword("_ALPHATEST_ON");
        material.renderQueue = scenery.renderQueue;
        material.SetVector("_ClothAnchor", V4(cloth.anchor));
        material.SetVector("_ClothMask", V4(cloth.mask));
        material.SetVector("_ClothShift", V4(cloth.shift));
        material.SetVector("_ClothWave", V4(cloth.wave));
        material.SetVector("_ClothPush", V4(cloth.push));
        EditorUtility.SetDirty(material);
        AssetDatabase.SaveAssetIfDirty(material);
        return material;
    }

    // Step 3: with Combat2_TestHarness open, adds the stage beside the others, inactive, so the
    // stage director shows it when an encounter asks for "colosseum". Safe to run again.
    public static string Harness()
    {
        var scene = EditorSceneManager.GetActiveScene();
        if (scene.path != HarnessPath) return "open " + HarnessPath + " first (active: " + scene.path + ")";
        var stage = scene.GetRootGameObjects().FirstOrDefault(g => g.name == "Colosseum");
        if (stage == null)
        {
            stage = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath), scene);
            stage.SetActive(false);
        }
        stage.transform.SetPositionAndRotation(HarnessPosition, Quaternion.identity);
        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);
        return $"Colosseum at {stage.transform.position} active={stage.activeSelf}";
    }
}
