using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

// Builds the Social Lobby scenery from the Crocotile-style OBJ models and the placement
// manifest written by AgentScripts/social_lobby_models.py. Idempotent; run the steps in order:
//   unity command run_script --file AgentScripts/BuildSocialLobby.cs --entry BuildSocialLobby.Import
//   ... --entry BuildSocialLobby.FountainFoam   (once: copies the jungle waterfall's foam)
//   ... --entry BuildSocialLobby.Prefabs     (rebuilds every prefab; NewPrefabs builds only the missing ones)
//   ... --entry BuildSocialLobby.Place      (SocialLobby must be the active scene; refuses to run over
//                                            pieces moved, added or deleted by hand: PlaceOverHandEdits)
//   ... --entry BuildSocialLobby.ColosseumBanners  (adds the manifest's banners the scene lacks, nothing else)
//   ... --entry BuildSocialLobby.Retarget   (moves instances of renamed prefabs onto their new prefab, in place)
//   ... --entry BuildSocialLobby.Fittings   (hangs the manifest's fittings, such as sconces, on the pieces in the scene)
//   ... --entry BuildSocialLobby.Acropolis  (clears the trees in its way and adds the Acropolis group's missing pieces)
//   ... --entry BuildSocialLobby.Harbor     (after Retarget: retires the flat water and sailboat billboards, lays
//                                            Loomville's wave water, moves the ferry, adds the berths' galleys and
//                                            the hub's berth spawn points)
//   ... --entry BuildSocialLobby.Playable   (camera follow, interact routing, gate interactables)
//   ... --entry BuildSocialLobby.HubMovement (the hub avatar prefab only: PlayerRoot's body, movement and sprite)
//   ... --entry BuildSocialLobby.GatherRings (after Prefabs: the party rings' aurora, motes and HubGatherRing)
//   ... --entry BuildSocialLobby.Fires      (after Prefabs: fire on the braziers and sconces; with SocialLobby open,
//                                            the FireLightPool on HubLobby)
//   ... --entry BuildSocialLobby.West       (after GatherRings: mirrors the agora's east side onto the west, retires
//                                            the old aqueduct and the trees in the west path, adds the West and East
//                                            groups, and lays the queue ring before the golden gate)
//   ... --entry BuildSocialLobby.WireArenaRing (SocialLobby: press-to-enter on the arena ring; does not move scenery)
//   ... --entry BuildSocialLobby.CameraZones (SocialLobby open: the camera zones on the road, the west and east
//                                            gaps and the acropolis approach; replaces the CameraZones root)
// Walkable surfaces go on Ground, solid scenery on Buildings or Trees, billboards on
// PartialOccluders, water on Water: all layers the gameplay camera renders.
public static class BuildSocialLobby
{
    const string ModelDir = "Assets/Sprites/World/SocialLobby/Models";
    const string AtlasPath = "Assets/Sprites/World/SocialLobby/social_lobby_scenery.png";
    const string MaterialPath = "Assets/Sprites/World/SocialLobby/SocialLobby_Scenery.mat";
    const string TemplateMaterialPath = "Assets/Sprites/Materials/loomville.mat";
    const string PrefabDir = "Assets/Prefabs/SocialLobby";
    const string ManifestPath = "AgentScripts/social_lobby_layout.json";
    const string ScenePath = "Assets/Scenes/SocialLobby.unity";
    const string SceneryRootName = "SocialLobby_Scenery";

    // Placeholder floor objects the scenery replaces. They are deactivated, not deleted.
    static readonly string[] Placeholders = { "Dock_Ground", "Dock_Ground (1)", "Dock_Floor", "Dock_Floor (1)", "Dock_Floor (2)" };

    [Serializable] class Manifest { public float y0; public float pixel; public Cloth[] cloths; public MaterialDef[] materials; public PrefabDef[] prefabs; public Dictionary<string, string> renamed; public Fitting[] fittings; public Cleared[] cleared; public HarborDef harbor; public WestDef west; public FiresDef fires; public Instance[] instances; }
    [Serializable] class FiresDef { public int[] frame; public int frames; public Dictionary<string, FireOn> on; }
    [Serializable] class FireOn { public float[] at; public float scale; }
    [Serializable] class Cloth { public string name; public float[] anchor; public float[] mask; public float[] shift; public float[] wave; public float[] push; }
    [Serializable] class MaterialDef { public string name; public string template; public Dictionary<string, float> floats; public float emission; }
    [Serializable] class PrefabDef { public string name; public Part[] parts; public Col[] colliders; public Door door; }
    [Serializable] class Part { public string model; public string layer; public bool collider; public bool billboard; public float[] offset; public float rotY; public string material; public string prefab; public bool hidden; public string parent; }
    [Serializable] class Door { public string left; public string right; public float angle; public float seconds; public float[] trigger; public float radius; }
    [Serializable] class Fitting { public string on; public string prefab; public float[] offset; public float rotY; }
    [Serializable] class Cleared { public string[] prefabs; public float[] rect; }
    [Serializable] class HarborDef { public string[] retired; public WaterDef water; public Moved[] moved; public float[][] berths; }
    [Serializable] class WaterDef { public float[] origin; public int[] tiles; public float tileSize; public float pixelScale; public string material; }
    [Serializable] class Moved { public string prefab; public float[] from; public float fromRotY; public float[] to; public float rotY; }
    [Serializable] class Col { public float[] size; public float[] center; public string layer; }
    [Serializable] class Instance { public string prefab; public string group; public float[] position; public float rotY; }
    [Serializable] class WestDef { public float mirrorX; public string[] mirrorGroups; public float beyond; public Cleared[] cleared; public string[] retired; public string[] groups; public GateRing gateRing; }
    [Serializable] class GateRing { public string prefab; public float ahead; public float[] trigger; }

    // JsonUtility cannot see types compiled into run_script's temporary assembly, so use Newtonsoft.
    static Manifest Load() => Newtonsoft.Json.JsonConvert.DeserializeObject<Manifest>(File.ReadAllText(ManifestPath));

    static Vector3 V(float[] a) => new Vector3(a[0], a[1], a[2]);

    // Step 1: import every OBJ with the settings the Crocotile exports use, and make the material.
    // Models the manifest no longer uses (an earlier layout's) are deleted.
    public static string Import()
    {
        var log = new StringBuilder();
        var used = new HashSet<string>(Load().prefabs.SelectMany(p => p.parts).Select(p => p.model).Where(m => !string.IsNullOrEmpty(m)));
        foreach (string stale in Directory.GetFiles(ModelDir, "*.obj").Select(p => p.Replace('\\', '/'))
                     .Where(p => !used.Contains(Path.GetFileNameWithoutExtension(p))).ToArray())
        {
            AssetDatabase.DeleteAsset(stale);
            log.Append("deleted unused " + Path.GetFileName(stale) + "; ");
        }
        string[] objs = Directory.GetFiles(ModelDir, "*.obj").Select(p => p.Replace('\\', '/')).OrderBy(p => p).ToArray();
        foreach (string path in objs)
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
        int changed = 0;
        foreach (string path in objs)
        {
            var importer = AssetImporter.GetAtPath(path) as ModelImporter;
            if (importer == null) { log.AppendLine("not imported: " + path); continue; }
            bool dirty = false;
            void Set<T>(T current, T wanted, Action<T> apply) { if (!EqualityComparer<T>.Default.Equals(current, wanted)) { apply(wanted); dirty = true; } }
            Set(importer.globalScale, 1f, v => importer.globalScale = v);
            Set(importer.useFileScale, true, v => importer.useFileScale = v);
            Set(importer.importNormals, ModelImporterNormals.Import, v => importer.importNormals = v);
            Set(importer.materialImportMode, ModelImporterMaterialImportMode.None, v => importer.materialImportMode = v);
            Set(importer.importAnimation, false, v => importer.importAnimation = v);
            Set(importer.animationType, ModelImporterAnimationType.None, v => importer.animationType = v);
            Set(importer.importCameras, false, v => importer.importCameras = v);
            Set(importer.importLights, false, v => importer.importLights = v);
            Set(importer.importBlendShapes, false, v => importer.importBlendShapes = v);
            Set(importer.isReadable, false, v => importer.isReadable = v);
            Set(importer.meshCompression, ModelImporterMeshCompression.Off, v => importer.meshCompression = v);
            Set(importer.generateSecondaryUV, false, v => importer.generateSecondaryUV = v);
            if (dirty) { importer.SaveAndReimport(); changed++; }
        }

        var atlas = AssetDatabase.LoadAssetAtPath<Texture2D>(AtlasPath);
        if (atlas == null) return "atlas not imported: " + AtlasPath;
        var material = AssetDatabase.LoadAssetAtPath<Material>(MaterialPath);
        if (material == null)
        {
            AssetDatabase.CopyAsset(TemplateMaterialPath, MaterialPath);
            material = AssetDatabase.LoadAssetAtPath<Material>(MaterialPath);
        }
        material.SetTexture("_BaseMap", atlas);
        if (material.HasProperty("_MainTex")) material.SetTexture("_MainTex", atlas);
        EditorUtility.SetDirty(material);
        AssetDatabase.SaveAssetIfDirty(material);
        log.Append($"models={objs.Length} reimported={changed} material={MaterialPath} shader={material.shader.name}");
        return log.ToString();
    }

    static Mesh ModelMesh(string model)
    {
        string path = $"{ModelDir}/{model}.obj";
        Mesh mesh = AssetDatabase.LoadAllAssetsAtPath(path).OfType<Mesh>().FirstOrDefault();
        if (mesh == null) throw new InvalidOperationException("No mesh in " + path);
        return mesh;
    }

    static int Layer(string name)
    {
        int layer = LayerMask.NameToLayer(name);
        if (layer < 0) throw new InvalidOperationException("Missing layer " + name);
        return layer;
    }

    static void AddRenderer(GameObject go, Mesh mesh, Material material, bool billboard)
    {
        go.AddComponent<MeshFilter>().sharedMesh = mesh;
        var renderer = go.AddComponent<MeshRenderer>();
        renderer.sharedMaterial = material;
        renderer.shadowCastingMode = billboard ? ShadowCastingMode.Off : ShadowCastingMode.On;
        renderer.receiveShadows = true;
    }

    const string ClothShaderName = "Environment/ClothWindLit";

    static Vector4 V4(float[] a) => new Vector4(a[0], a[1], a[2], a[3]);

    // A copy of the scenery material on the cloth shader, so cloth lights exactly like the
    // rest of the lobby, with the manifest's anchor, mask and wave settings.
    static Material ClothMaterial(Cloth cloth, Material scenery)
    {
        string path = $"{Path.GetDirectoryName(MaterialPath).Replace('\\', '/')}/{cloth.name}.mat";
        var material = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (material == null)
        {
            AssetDatabase.CopyAsset(MaterialPath, path);
            material = AssetDatabase.LoadAssetAtPath<Material>(path);
        }
        var shader = Shader.Find(ClothShaderName) ?? throw new InvalidOperationException("Missing shader " + ClothShaderName);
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

    // A copy of a project material (Loomville's water, the jungle waterfall) with the manifest's
    // overrides, kept next to the scenery material.
    static Material CopiedMaterial(MaterialDef def)
    {
        string path = $"{Path.GetDirectoryName(MaterialPath).Replace('\\', '/')}/{def.name}.mat";
        var material = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (material == null)
        {
            if (!AssetDatabase.CopyAsset(def.template, path)) throw new InvalidOperationException("Cannot copy " + def.template);
            material = AssetDatabase.LoadAssetAtPath<Material>(path);
        }
        foreach (var pair in def.floats ?? new Dictionary<string, float>())
        {
            if (!material.HasProperty(pair.Key)) throw new InvalidOperationException($"{def.template} has no {pair.Key}");
            material.SetFloat(pair.Key, pair.Value);
        }
        // a glowing copy of the scenery material: the atlas lights itself
        if (def.emission > 0f)
        {
            material.EnableKeyword("_EMISSION");
            material.SetTexture("_EmissionMap", material.GetTexture("_BaseMap"));
            material.SetColor("_EmissionColor", Color.white * def.emission);
            material.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
        }
        EditorUtility.SetDirty(material);
        AssetDatabase.SaveAssetIfDirty(material);
        return material;
    }

    // Step 2: one prefab per manifest entry. Run FountainFoam once first.
    public static string Prefabs() => BuildPrefabs(true);

    // Only the manifest's prefabs that do not exist yet, with only the materials they use. Every
    // existing prefab, and any hand edit made to one, is left as it is; their models update on Import.
    public static string NewPrefabs() => BuildPrefabs(false);

    static string BuildPrefabs(bool all)
    {
        var manifest = Load();
        var material = AssetDatabase.LoadAssetAtPath<Material>(MaterialPath);
        if (material == null) return "run Import first";
        var defs = manifest.prefabs.Where(d => all || !File.Exists($"{PrefabDir}/{d.name}.prefab")).ToArray();
        var used = new HashSet<string>(defs.SelectMany(d => d.parts).Select(part => part.material).Where(m => !string.IsNullOrEmpty(m)));
        var materials = (manifest.cloths ?? new Cloth[0]).Where(c => all || used.Contains(c.name))
            .ToDictionary(c => c.name, c => ClothMaterial(c, material));
        foreach (var def in (manifest.materials ?? new MaterialDef[0]).Where(m => all || used.Contains(m.name)))
            materials[def.name] = CopiedMaterial(def);
        if (!AssetDatabase.IsValidFolder(PrefabDir)) AssetDatabase.CreateFolder("Assets/Prefabs", "SocialLobby");
        Mesh cube = Resources.GetBuiltinResource<Mesh>("Cube.fbx");
        int count = 0;
        foreach (var def in defs)
        {
            var root = new GameObject(def.name);
            try
            {
                root.layer = Layer(def.parts[0].layer);
                bool single = def.parts.Length == 1 && !def.parts[0].billboard && def.colliders.Length == 0
                              && V(def.parts[0].offset) == Vector3.zero && Mathf.Approximately(def.parts[0].rotY, 0f);
                foreach (var part in def.parts)
                {
                    if (!string.IsNullOrEmpty(part.prefab))
                    {
                        var nested = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/{part.prefab}.prefab")
                                     ?? throw new InvalidOperationException($"{part.prefab} missing: run FountainFoam first");
                        var instance = (GameObject)PrefabUtility.InstantiatePrefab(nested);
                        instance.transform.SetParent(root.transform, false);
                        instance.transform.localPosition = V(part.offset);
                        instance.transform.localRotation = Quaternion.Euler(0f, part.rotY, 0f);
                        continue;
                    }
                    GameObject go = root;
                    if (!single)
                    {
                        go = new GameObject(part.billboard ? "Visual" : part.model);
                        // a part hangs under another (the crane's moving parts), its offset in that part's space
                        Transform parent = string.IsNullOrEmpty(part.parent) ? root.transform
                            : root.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == part.parent)
                              ?? throw new InvalidOperationException($"{def.name}: no part {part.parent} to hang {part.model} on");
                        go.transform.SetParent(parent, false);
                        go.transform.localPosition = V(part.offset);
                        go.transform.localRotation = Quaternion.Euler(0f, part.rotY, 0f);
                        go.layer = Layer(part.layer);
                    }
                    Mesh mesh = ModelMesh(part.model);
                    var partMaterial = string.IsNullOrEmpty(part.material) ? material : materials[part.material];
                    // water and falls neither cast nor take scenery shadows, like Loomville's;
                    // a hidden part is only a collider (the slope a walker climbs under the stairs)
                    if (!part.hidden) AddRenderer(go, mesh, partMaterial, part.billboard || part.layer == "Water");
                    if (part.billboard) go.AddComponent<SpriteBillboard>();
                    if (part.collider) go.AddComponent<MeshCollider>().sharedMesh = mesh;
                }
                foreach (var col in def.colliders)
                {
                    var go = new GameObject("Collision");
                    go.transform.SetParent(root.transform, false);
                    go.transform.localPosition = V(col.center);
                    go.transform.localScale = V(col.size);
                    go.layer = Layer(col.layer);
                    go.AddComponent<MeshCollider>().sharedMesh = cube;
                }
                if (def.door != null) AddDoor(root, def.door);
                PrefabUtility.SaveAsPrefabAsset(root, $"{PrefabDir}/{def.name}.prefab");
                count++;
            }
            finally { Object.DestroyImmediate(root); }
        }
        if (!all) return $"new prefabs={count} [{string.Join(", ", defs.Select(d => d.name))}] materials={materials.Count}";
        // prefabs an earlier manifest made (the billboard props this one builds in 3D) go
        var current = new HashSet<string>(manifest.prefabs.Select(d => d.name)) { Path.GetFileNameWithoutExtension(FoamPrefabPath) };
        // a renamed prefab stays until Retarget has moved the scene's instances off it
        foreach (string old in (manifest.renamed ?? new Dictionary<string, string>()).Keys) current.Add(old);
        // so does a retired one, until Harbor has removed its instances
        foreach (string old in manifest.harbor?.retired ?? new string[0]) current.Add(old);
        var stale = Directory.GetFiles(PrefabDir, "*.prefab").Select(p => p.Replace('\\', '/'))
            .Where(p => !current.Contains(Path.GetFileNameWithoutExtension(p))).ToArray();
        foreach (string path in stale) AssetDatabase.DeleteAsset(path);
        return $"prefabs={count} materials={materials.Count} removed={stale.Length}";
    }

    // The project's own door mechanics: a DoorController that swings the two leaves about their
    // origins, opened by a DoorTrigger when a walker tagged Player comes near, as on Loomville's houses.
    static void AddDoor(GameObject root, Door door)
    {
        var controller = root.AddComponent<DoorController>();
        var so = new SerializedObject(controller);
        so.FindProperty("mode").enumValueIndex = (int)DoorController.DoorMode.SwingDouble;
        so.FindProperty("leftHinge").objectReferenceValue = root.transform.Find(door.left) ?? throw new InvalidOperationException("no leaf " + door.left);
        so.FindProperty("rightHinge").objectReferenceValue = root.transform.Find(door.right) ?? throw new InvalidOperationException("no leaf " + door.right);
        so.FindProperty("openAngle").floatValue = door.angle;
        so.FindProperty("openDuration").floatValue = door.seconds;
        so.FindProperty("closeDuration").floatValue = door.seconds;
        so.ApplyModifiedPropertiesWithoutUndo();

        var trigger = new GameObject("DoorTrigger");
        trigger.transform.SetParent(root.transform, false);
        trigger.transform.localPosition = V(door.trigger);
        trigger.layer = root.layer;
        var sphere = trigger.AddComponent<SphereCollider>();
        sphere.isTrigger = true;
        sphere.radius = door.radius;
        var doorTrigger = new SerializedObject(trigger.AddComponent<DoorTrigger>());
        doorTrigger.FindProperty("doorController").objectReferenceValue = controller;
        doorTrigger.FindProperty("autoCloseDelay").floatValue = 1f;
        doorTrigger.ApplyModifiedPropertiesWithoutUndo();
    }

    const string JungleScenePath = "Assets/Scenes/Jungle.unity";
    const string JungleFoamName = "WaterfallBaseFoam";
    const string FoamPrefabPath = PrefabDir + "/Lobby_FountainFoam.prefab";
    // The jungle fall is one curtain 35 units wide; each of the fountain's four streams is 3.75,
    // so its foam covers a little more than that, at half the jungle's depth and particle size.
    const float FoamWidth = 4.4f;
    const float FoamScale = 0.5f;
    const float FoamRate = 0.3f;

    // Step 1b (once, before Prefabs): the jungle waterfall's foam and mist particle systems,
    // copied and scaled down to one fountain stream. The Jungle scene is only read.
    public static string FountainFoam()
    {
        var scene = EditorSceneManager.OpenPreviewScene(JungleScenePath);
        GameObject copy = null;
        try
        {
            var source = scene.GetRootGameObjects().SelectMany(r => r.GetComponentsInChildren<Transform>(true))
                .FirstOrDefault(t => t.name == JungleFoamName)
                ?? throw new InvalidOperationException(JungleFoamName + " not found in " + JungleScenePath);
            copy = Object.Instantiate(source.gameObject);
            SceneManager_MoveToScene(copy, EditorSceneManager.GetActiveScene());
        }
        finally { EditorSceneManager.ClosePreviewScene(scene); }
        try
        {
            copy.name = "Lobby_FountainFoam";
            copy.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
            var log = new StringBuilder();
            foreach (var ps in copy.GetComponentsInChildren<ParticleSystem>(true))
            {
                ps.gameObject.layer = Layer("Water");
                bool mist = ps.transform != copy.transform;
                // the mist rose 3.3 units over the jungle pool and 1.6 in front of the curtain
                if (mist) ps.transform.localPosition = new Vector3(0f, 3.3f * FoamScale, 0f);
                var main = ps.main;
                main.startSize = Scaled(main.startSize, FoamScale);
                main.maxParticles = Mathf.CeilToInt(main.maxParticles * FoamRate * 1.2f);
                var emission = ps.emission;
                emission.rateOverTime = Scaled(emission.rateOverTime, FoamRate);
                var shape = ps.shape;
                shape.shapeType = ParticleSystemShapeType.Box;
                shape.position = Vector3.zero;
                shape.scale = new Vector3(FoamWidth + (mist ? 0.2f : 0f), shape.scale.y, shape.scale.z * FoamScale);
                log.Append($"{ps.name}: size {main.startSize.constantMin:0.##}-{main.startSize.constantMax:0.##} rate {emission.rateOverTime.constantMax:0.#} max {main.maxParticles}; ");
            }
            PrefabUtility.SaveAsPrefabAsset(copy, FoamPrefabPath);
            return log + "saved " + FoamPrefabPath;
        }
        finally { Object.DestroyImmediate(copy); }
    }

    static ParticleSystem.MinMaxCurve Scaled(ParticleSystem.MinMaxCurve curve, float factor)
    {
        switch (curve.mode)
        {
            case ParticleSystemCurveMode.Constant: return new ParticleSystem.MinMaxCurve(curve.constant * factor);
            case ParticleSystemCurveMode.TwoConstants: return new ParticleSystem.MinMaxCurve(curve.constantMin * factor, curve.constantMax * factor);
            default: curve.curveMultiplier *= factor; return curve;
        }
    }

    // Step 3: place the manifest in the open SocialLobby scene and save it.
    public static string Place() => PlaceScenery(false);

    // Step 3, discarding every hand edit to the scenery: only when that is what is wanted.
    public static string PlaceOverHandEdits() => PlaceScenery(true);

    static string PlaceScenery(bool overHandEdits)
    {
        var scene = EditorSceneManager.GetActiveScene();
        if (scene.path != ScenePath) return "open " + ScenePath + " first (active: " + scene.path + ")";
        var manifest = Load();
        var edits = HandEdits(scene, manifest);
        if (edits.Count > 0 && !overHandEdits)
            return $"not placed: {edits.Count} scenery pieces were moved, added or deleted by hand since the last Place " +
                   $"(first: {edits[0]}). Rebuilding would lose them; update prefabs with Prefabs, or run PlaceOverHandEdits.";

        var old = scene.GetRootGameObjects().FirstOrDefault(g => g.name == SceneryRootName);
        if (old != null) Object.DestroyImmediate(old);
        var root = new GameObject(SceneryRootName);
        SceneManager_MoveToScene(root, scene);
        var groups = new Dictionary<string, Transform>();
        int placed = 0;
        foreach (var inst in manifest.instances)
        {
            if (!groups.TryGetValue(inst.group, out Transform parent))
            {
                parent = new GameObject(inst.group).transform;
                parent.SetParent(root.transform, false);
                groups[inst.group] = parent;
            }
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/{inst.prefab}.prefab");
            if (prefab == null) return "missing prefab " + inst.prefab;
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, scene);
            go.transform.SetParent(parent, false);
            go.transform.SetPositionAndRotation(V(inst.position), Quaternion.Euler(0f, inst.rotY, 0f));
            placed++;
        }

        var disabled = new List<string>();
        foreach (var go in scene.GetRootGameObjects())
        {
            if (Array.IndexOf(Placeholders, go.name) < 0 || !go.activeSelf) continue;
            go.SetActive(false);
            disabled.Add(go.name);
        }

        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);
        return $"placed={placed} groups={groups.Count} disabled=[{string.Join(", ", disabled)}]";
    }

    // Scenery instances no manifest entry accounts for (moved, turned, rescaled or added by hand),
    // and manifest entries whose instance is gone. Empty when the scenery is as Place left it.
    static List<string> HandEdits(UnityEngine.SceneManagement.Scene scene, Manifest manifest)
    {
        var edits = new List<string>();
        var root = scene.GetRootGameObjects().FirstOrDefault(g => g.name == SceneryRootName);
        if (root == null) return edits;
        var expected = manifest.instances.ToList();
        foreach (Transform group in root.transform)
            foreach (Transform inst in group)
            {
                var source = PrefabUtility.GetCorrespondingObjectFromSource(inst.gameObject);
                int hit = expected.FindIndex(e => source != null && e.prefab == source.name && e.group == group.name
                    && (V(e.position) - inst.position).sqrMagnitude < 0.01f
                    && Mathf.Abs(Mathf.DeltaAngle(e.rotY, inst.eulerAngles.y)) < 0.5f && inst.localScale == Vector3.one);
                if (hit >= 0) expected.RemoveAt(hit);
                else edits.Add($"{group.name}/{inst.name} at {inst.position}");
            }
        edits.AddRange(expected.Select(e => $"{e.group}/{e.prefab} deleted from {V(e.position)}"));
        return edits;
    }

    // Adds the manifest's colosseum banners that the scene does not have yet (none within a unit
    // of the spot), leaving every other piece of scenery, hand-placed or not, as it is.
    public static string ColosseumBanners()
    {
        var scene = EditorSceneManager.GetActiveScene();
        if (scene.path != ScenePath) return "open " + ScenePath + " first (active: " + scene.path + ")";
        var root = scene.GetRootGameObjects().FirstOrDefault(g => g.name == SceneryRootName);
        if (root == null) return "run Place first";
        var group = root.transform.Find("Colosseum") ?? throw new InvalidOperationException("no Colosseum group");
        var banners = root.GetComponentsInChildren<Transform>(true)
            .Where(t => PrefabUtility.IsAnyPrefabInstanceRoot(t.gameObject) && t.name.StartsWith("Lobby_BB_Banner")).ToList();
        int added = 0;
        foreach (var inst in Load().instances.Where(i => i.prefab.StartsWith("Lobby_BB_Banner")))
        {
            Vector3 at = V(inst.position);
            if (banners.Any(b => Vector2.Distance(new Vector2(b.position.x, b.position.z), new Vector2(at.x, at.z)) < 1f)) continue;
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/{inst.prefab}.prefab");
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, scene);
            go.transform.SetParent(group, false);
            go.transform.SetPositionAndRotation(at, Quaternion.Euler(0f, inst.rotY, 0f));
            banners.Add(go.transform);
            added++;
        }
        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);
        return $"banners added={added} total={banners.Count}";
    }

    // The scenery's own prefab instances (not the prefabs nested inside them).
    static List<Transform> Pieces(GameObject root) => root.GetComponentsInChildren<Transform>(true)
        .Where(t => PrefabUtility.IsOutermostPrefabInstanceRoot(t.gameObject)).ToList();

    // The manifest's name for the prefab an instance comes from, following renames.
    static string PrefabName(Transform piece, Manifest manifest)
    {
        var source = PrefabUtility.GetCorrespondingObjectFromSource(piece.gameObject);
        if (source == null) return null;
        return manifest.renamed != null && manifest.renamed.TryGetValue(source.name, out string now) ? now : source.name;
    }

    static GameObject SceneryRoot(out UnityEngine.SceneManagement.Scene scene, out string problem)
    {
        scene = EditorSceneManager.GetActiveScene();
        problem = scene.path != ScenePath ? "open " + ScenePath + " first (active: " + scene.path + ")" : null;
        if (problem != null) return null;
        var root = scene.GetRootGameObjects().FirstOrDefault(g => g.name == SceneryRootName);
        if (root == null) problem = "run Place first";
        return root;
    }

    static Transform Spawn(UnityEngine.SceneManagement.Scene scene, string prefabName, Transform parent, Vector3 position, Quaternion rotation)
    {
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/{prefabName}.prefab")
                     ?? throw new InvalidOperationException("missing prefab " + prefabName + ": run Prefabs first");
        var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, scene);
        go.transform.SetParent(parent, false);
        go.transform.SetPositionAndRotation(position, rotation);
        return go.transform;
    }

    // Moves every instance of a renamed prefab (a billboard rebuilt in 3D) onto its new prefab,
    // keeping where it stands, then deletes the old prefab. Run after Prefabs.
    public static string Retarget()
    {
        var root = SceneryRoot(out var scene, out string problem);
        if (root == null) return problem;
        var manifest = Load();
        var renamed = manifest.renamed ?? new Dictionary<string, string>();
        int moved = 0;
        foreach (var piece in Pieces(root))
        {
            var source = PrefabUtility.GetCorrespondingObjectFromSource(piece.gameObject);
            if (source == null || !renamed.TryGetValue(source.name, out string now)) continue;
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{PrefabDir}/{now}.prefab");
            if (prefab == null) return "missing prefab " + now + ": run Prefabs first";
            string old = source.name;
            string suffix = piece.name.StartsWith(old) ? piece.name.Substring(old.Length) : null;
            PrefabUtility.ReplacePrefabAssetOfPrefabInstance(piece.gameObject, prefab, InteractionMode.AutomatedAction);
            if (suffix != null) piece.name = now + suffix;
            moved++;
        }
        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);
        int deleted = 0;
        foreach (string old in renamed.Keys)
            if (AssetDatabase.DeleteAsset($"{PrefabDir}/{old}.prefab")) deleted++;
        return $"retargeted={moved} old prefabs deleted={deleted}";
    }

    // Hangs each manifest fitting (a house's sconce) on every piece of that kind in the scene,
    // wherever the piece now stands, unless one already hangs within two units of the spot.
    // The fitting is its own object beside the piece, so it can be moved.
    public static string Fittings()
    {
        var root = SceneryRoot(out var scene, out string problem);
        if (root == null) return problem;
        var manifest = Load();
        var pieces = Pieces(root);
        int added = 0;
        foreach (var fitting in manifest.fittings ?? new Fitting[0])
            foreach (var host in pieces.Where(t => PrefabName(t, manifest) == fitting.on).ToArray())
            {
                Vector3 at = host.TransformPoint(V(fitting.offset));
                if (pieces.Any(t => PrefabName(t, manifest) == fitting.prefab && (t.position - at).sqrMagnitude < 4f)) continue;
                pieces.Add(Spawn(scene, fitting.prefab, host.parent, at, host.rotation * Quaternion.Euler(0f, fitting.rotY, 0f)));
                added++;
            }
        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);
        return $"fittings added={added}";
    }

    // Adds the acropolis behind the colosseum. Trees at plaza level inside the manifest's cleared
    // rectangles (where its stairs come down) are removed, then every manifest piece of the
    // Acropolis group that the scene lacks (none of that prefab within a unit of the spot) is
    // added. Nothing else is touched; a piece moved by hand since is added again, so run it once.
    public static string Acropolis()
    {
        var root = SceneryRoot(out var scene, out string problem);
        if (root == null) return problem;
        var manifest = Load();
        var removed = new List<string>();
        foreach (var clear in manifest.cleared ?? new Cleared[0])
            foreach (var piece in Pieces(root))
            {
                Vector3 p = piece.position;
                if (!clear.prefabs.Contains(PrefabName(piece, manifest)) || p.y > manifest.y0 + 1f) continue;
                if (p.x <= clear.rect[0] || p.x >= clear.rect[2] || p.z < clear.rect[1] || p.z > clear.rect[3]) continue;
                removed.Add($"{piece.name} at ({p.x:0.#}, {p.z:0.#})");
                Object.DestroyImmediate(piece.gameObject);
            }
        var pieces = Pieces(root).Select(t => (name: PrefabName(t, manifest), at: t.position)).ToList();
        int added = 0;
        foreach (var inst in manifest.instances.Where(i => i.group == "Acropolis"))
        {
            Vector3 at = V(inst.position);
            if (pieces.Any(e => e.name == inst.prefab && (e.at - at).sqrMagnitude < 1f)) continue;
            Transform group = root.transform.Find(inst.group);
            if (group == null)
            {
                group = new GameObject(inst.group).transform;
                group.SetParent(root.transform, false);
            }
            Spawn(scene, inst.prefab, group, at, Quaternion.Euler(0f, inst.rotY, 0f));
            pieces.Add((inst.prefab, at));
            added++;
        }
        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);
        return $"acropolis added={added} removed={removed.Count} [{string.Join("; ", removed)}]";
    }

    // The harbour as berths. Removes the retired pieces (the flat water, the sailboat billboards) and
    // deletes their prefabs; lays Loomville's wave water as a WaterPatchGrid; moves the ferry from
    // where the earlier manifest put it (left alone if it was moved by hand since); adds the Berths
    // group's missing pieces (a galley at each berth, bollards and lamps); and sets the hub's berths:
    // a HubBerths object with a point per berth, HubSpawn moved onto the first. Run after Retarget.
    public static string Harbor()
    {
        var root = SceneryRoot(out var scene, out string problem);
        if (root == null) return problem;
        var manifest = Load();
        var harbor = manifest.harbor ?? throw new InvalidOperationException("the manifest has no harbor: rerun the models script");

        int retired = 0;
        foreach (var piece in Pieces(root))
            if (harbor.retired.Contains(PrefabName(piece, manifest)))
            {
                Object.DestroyImmediate(piece.gameObject);
                retired++;
            }

        Transform harborGroup = root.transform.Find("Harbor");
        if (harborGroup == null)
        {
            harborGroup = new GameObject("Harbor").transform;
            harborGroup.SetParent(root.transform, false);
        }
        var water = harborGroup.Find("HarborWater")?.gameObject;
        if (water == null)
        {
            water = new GameObject("HarborWater") { layer = Layer("Water") };
            water.transform.SetParent(harborGroup, false);
            var grid = new SerializedObject(water.AddComponent<WaterPatchGrid>());
            grid.FindProperty("widthTiles").intValue = harbor.water.tiles[0];
            grid.FindProperty("heightTiles").intValue = harbor.water.tiles[1];
            grid.FindProperty("tileWorldSize").floatValue = harbor.water.tileSize;
            grid.FindProperty("pixelScale").floatValue = harbor.water.pixelScale;
            grid.FindProperty("sharedMaterial").objectReferenceValue = AssetDatabase.LoadAssetAtPath<Material>(harbor.water.material)
                ?? throw new InvalidOperationException("missing " + harbor.water.material);
            grid.FindProperty("generateOnAwake").boolValue = true;
            grid.FindProperty("generateInEditMode").boolValue = true;
            grid.FindProperty("planeAxis").enumValueIndex = (int)WaterPatchGrid.PlaneAxis.XZ;
            grid.FindProperty("anchor").enumValueIndex = (int)WaterPatchGrid.Anchor.BottomLeft;
            grid.ApplyModifiedPropertiesWithoutUndo();
        }
        water.transform.position = V(harbor.water.origin);
        water.GetComponent<WaterPatchGrid>().RegenerateGrid();

        int moved = 0;
        foreach (var move in harbor.moved ?? new Moved[0])
            foreach (var piece in Pieces(root).Where(t => PrefabName(t, manifest) == move.prefab))
            {
                bool untouched = (piece.position - V(move.from)).sqrMagnitude < 1f &&
                                 Mathf.Abs(Mathf.DeltaAngle(piece.eulerAngles.y, move.fromRotY)) < 1f;
                if (!untouched) continue;
                piece.SetPositionAndRotation(V(move.to), Quaternion.Euler(0f, move.rotY, 0f));
                moved++;
            }

        var pieces = Pieces(root).Select(t => (name: PrefabName(t, manifest), at: t.position)).ToList();
        int added = 0;
        foreach (var inst in manifest.instances.Where(i => i.group == "Berths"))
        {
            Vector3 at = V(inst.position);
            if (pieces.Any(e => e.name == inst.prefab && (e.at - at).sqrMagnitude < 1f)) continue;
            Transform group = root.transform.Find(inst.group);
            if (group == null)
            {
                group = new GameObject(inst.group).transform;
                group.SetParent(root.transform, false);
            }
            Spawn(scene, inst.prefab, group, at, Quaternion.Euler(0f, inst.rotY, 0f));
            pieces.Add((inst.prefab, at));
            added++;
        }

        var berthRoot = scene.GetRootGameObjects().FirstOrDefault(g => g.name == "HubBerths") ?? new GameObject("HubBerths");
        var points = new Transform[harbor.berths.Length];
        for (int i = 0; i < points.Length; i++)
        {
            string name = "Berth_" + (i + 1);
            points[i] = berthRoot.transform.Find(name) ?? new GameObject(name).transform;
            points[i].SetParent(berthRoot.transform, false);
            points[i].position = V(harbor.berths[i]);
            var boat = manifest.instances.Where(inst => inst.group == "Berths" && inst.prefab == "Lobby_Galley")
                .OrderBy(inst => (V(inst.position) - points[i].position).sqrMagnitude).First();
            var mooring = points[i].Find("Mooring") ?? new GameObject("Mooring").transform;
            mooring.SetParent(points[i], false);
            mooring.SetPositionAndRotation(V(boat.position), Quaternion.Euler(0, boat.rotY, 0));
        }
        var book = new SerializedObject(berthRoot.GetComponent<Chainbound.Hub.HubBerths>() ?? berthRoot.AddComponent<Chainbound.Hub.HubBerths>());
        var list = book.FindProperty("berths");
        list.arraySize = points.Length;
        for (int i = 0; i < points.Length; i++) list.GetArrayElementAtIndex(i).objectReferenceValue = points[i];
        book.ApplyModifiedPropertiesWithoutUndo();
        var spawn = scene.GetRootGameObjects().FirstOrDefault(g => g.name == "HubSpawn");
        if (spawn != null) spawn.transform.position = points[0].position;

        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);
        int deleted = 0;
        foreach (string old in harbor.retired)
            if (AssetDatabase.DeleteAsset($"{PrefabDir}/{old}.prefab")) deleted++;
        return $"harbor retired={retired} (prefabs deleted={deleted}) moved={moved} added={added} berths={points.Length} " +
               $"spawn={(spawn != null ? spawn.transform.position.ToString() : "missing")}";
    }

    static void SceneManager_MoveToScene(GameObject go, UnityEngine.SceneManagement.Scene scene)
    {
        if (go.scene != scene) UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(go, scene);
    }

    // The party rings: the labyrinth's round its mosaic, and the arena's before the golden gate.
    // Radius is where the light rises (GATHER_RINGS in the models script); a player within it counts.
    static readonly (string prefab, float radius, string caption)[] RingPrefabs =
    {
        ("Lobby_GatherRing", 13.75f, "Labyrinth party"),
        ("Lobby_GatherRingSmall", 10f, "Arena queue"),
    };
    const string AuroraShader = "Environment/AuroraRing";
    const string MoteTexturePath = "Assets/Sprites/World/atmosphere_mote.png";
    const float AuroraHeight = 7f;
    const int AuroraSegments = 48;
    static readonly Color AuroraColour = new Color(0.25f, 1.6f, 1.3f, 1f);

    // Step: each ring prefab becomes curtains of light round its edge (one open cylinder on
    // Environment/AuroraRing, one colour, additive), a few motes drifting up from the edge, and a
    // HubGatherRing that counts the players inside and brightens both while anyone is there. The
    // pixel ring the manifest's model draws is taken off. Run after Prefabs.
    public static string GatherRings()
    {
        string dir = Path.GetDirectoryName(MaterialPath).Replace('\\', '/');
        var aurora = AssetDatabase.LoadAssetAtPath<Material>($"{dir}/SocialLobby_Aurora.mat");
        if (aurora == null)
        {
            aurora = new Material(Shader.Find(AuroraShader) ?? throw new InvalidOperationException("missing " + AuroraShader));
            AssetDatabase.CreateAsset(aurora, $"{dir}/SocialLobby_Aurora.mat");
        }
        aurora.SetColor("_Color", AuroraColour);
        EditorUtility.SetDirty(aurora);
        var mote = MoteMaterial($"{dir}/SocialLobby_Mote.mat");
        var log = new List<string>();
        foreach (var (name, radius, caption) in RingPrefabs)
        {
            string path = $"{PrefabDir}/{name}.prefab";
            var mesh = AuroraMesh($"{dir}/{name}_Aurora.asset", radius);
            var ring = PrefabUtility.LoadPrefabContents(path);
            try
            {
                // the old pixel line
                foreach (var c in ring.GetComponents<MeshRenderer>()) Object.DestroyImmediate(c);
                foreach (var c in ring.GetComponents<MeshFilter>()) Object.DestroyImmediate(c);
                foreach (string child in new[] { "Aurora", "Motes" })
                {
                    var old = ring.transform.Find(child);
                    if (old != null) Object.DestroyImmediate(old.gameObject);
                }
                var curtain = new GameObject("Aurora") { layer = ring.layer };
                curtain.transform.SetParent(ring.transform, false);
                curtain.AddComponent<MeshFilter>().sharedMesh = mesh;
                var renderer = curtain.AddComponent<MeshRenderer>();
                renderer.sharedMaterial = aurora;
                renderer.shadowCastingMode = ShadowCastingMode.Off;
                renderer.receiveShadows = false;
                var motes = Motes(ring.transform, radius, mote);

                var gather = ring.GetComponent<Chainbound.Hub.HubGatherRing>() ?? ring.AddComponent<Chainbound.Hub.HubGatherRing>();
                var settings = new SerializedObject(gather);
                settings.FindProperty("radius").floatValue = radius;
                settings.FindProperty("caption").stringValue = caption;
                settings.FindProperty("glow").objectReferenceValue = renderer;
                settings.FindProperty("motes").objectReferenceValue = motes;
                settings.ApplyModifiedPropertiesWithoutUndo();
                PrefabUtility.SaveAsPrefabAsset(ring, path);
                log.Add($"{name} r={radius}");
            }
            finally { PrefabUtility.UnloadPrefabContents(ring); }
        }
        AssetDatabase.SaveAssets();
        return string.Join("; ", log);
    }

    // An open cylinder round the ring's edge: uv.x round it, uv.y up it.
    static Mesh AuroraMesh(string path, float radius)
    {
        var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(path);
        bool created = mesh == null;
        if (created) mesh = new Mesh { name = Path.GetFileNameWithoutExtension(path) };
        var vertices = new List<Vector3>();
        var uvs = new List<Vector2>();
        var triangles = new List<int>();
        for (int i = 0; i <= AuroraSegments; i++)
        {
            float a = 2f * Mathf.PI * i / AuroraSegments;
            var edge = new Vector3(Mathf.Cos(a) * radius, 0.05f, Mathf.Sin(a) * radius);
            vertices.Add(edge);
            vertices.Add(edge + Vector3.up * AuroraHeight);
            uvs.Add(new Vector2((float)i / AuroraSegments, 0f));
            uvs.Add(new Vector2((float)i / AuroraSegments, 1f));
            if (i == AuroraSegments) continue;
            int b = 2 * i;
            triangles.AddRange(new[] { b, b + 1, b + 3, b, b + 3, b + 2 });
        }
        mesh.Clear();
        mesh.SetVertices(vertices);
        mesh.SetUVs(0, uvs);
        mesh.SetTriangles(triangles, 0);
        mesh.RecalculateBounds();
        if (created) AssetDatabase.CreateAsset(mesh, path);
        else EditorUtility.SetDirty(mesh);
        return mesh;
    }

    // Additive soft motes for the rings, on URP's particle shader.
    static Material MoteMaterial(string path)
    {
        var material = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (material == null)
        {
            material = new Material(Shader.Find("Universal Render Pipeline/Particles/Unlit"));
            AssetDatabase.CreateAsset(material, path);
        }
        material.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(MoteTexturePath));
        material.SetColor("_BaseColor", AuroraColour);
        material.SetFloat("_Surface", 1f);
        material.SetFloat("_Blend", 2f);
        material.SetFloat("_SrcBlend", (float)BlendMode.One);
        material.SetFloat("_DstBlend", (float)BlendMode.One);
        material.SetFloat("_ZWrite", 0f);
        material.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
        material.renderQueue = (int)RenderQueue.Transparent;
        EditorUtility.SetDirty(material);
        return material;
    }

    // A few motes rising from the ring's edge and fading: cheap, and thicker while the ring is in use.
    static ParticleSystem Motes(Transform ring, float radius, Material material)
    {
        var go = new GameObject("Motes") { layer = ring.gameObject.layer };
        go.transform.SetParent(ring, false);
        go.transform.localRotation = Quaternion.Euler(-90f, 0f, 0f);       // the circle shape lies flat
        var ps = go.AddComponent<ParticleSystem>();
        var main = ps.main;
        main.loop = true;
        main.startLifetime = new ParticleSystem.MinMaxCurve(2.5f, 4f);
        main.startSpeed = new ParticleSystem.MinMaxCurve(0.05f, 0.25f);
        main.startSize = new ParticleSystem.MinMaxCurve(0.25f, 0.5f);
        main.startColor = AuroraColour;
        main.maxParticles = 40;
        main.simulationSpace = ParticleSystemSimulationSpace.Local;
        var emission = ps.emission;
        emission.rateOverTime = radius * 0.8f;
        var shape = ps.shape;
        shape.shapeType = ParticleSystemShapeType.Circle;
        shape.radius = radius;
        shape.radiusThickness = 0.1f;
        var rise = ps.velocityOverLifetime;                                 // they drift up, not out
        rise.enabled = true;
        rise.space = ParticleSystemSimulationSpace.World;
        rise.x = new ParticleSystem.MinMaxCurve(0f, 0f);
        rise.y = new ParticleSystem.MinMaxCurve(0.8f, 1.6f);
        rise.z = new ParticleSystem.MinMaxCurve(0f, 0f);
        var fade = ps.colorOverLifetime;
        fade.enabled = true;
        var gradient = new Gradient();
        gradient.SetKeys(new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                         new[] { new GradientAlphaKey(0f, 0f), new GradientAlphaKey(1f, 0.2f), new GradientAlphaKey(0f, 1f) });
        fade.color = gradient;
        var renderer = go.GetComponent<ParticleSystemRenderer>();
        renderer.sharedMaterial = material;
        renderer.shadowCastingMode = ShadowCastingMode.Off;
        renderer.receiveShadows = false;
        return ps;
    }

    const string FlameShader = "Environment/FlameFlipbook";
    const string GlowShader = "Environment/FireGlow";

    // Step: fire on every brazier and sconce, from the manifest's fires: a FireSpot where it burns,
    // a flame quad on Environment/FlameFlipbook (the atlas's frames, upright, turning only about its
    // own axis) and a halo on Environment/FireGlow. With SocialLobby open, HubLobby gets the
    // FireLightPool that lends the nearest fires real lights. Run after Prefabs; safe to run again.
    public static string Fires()
    {
        var manifest = Load();
        var fires = manifest.fires ?? throw new InvalidOperationException("the manifest has no fires: rerun the models script");
        string dir = Path.GetDirectoryName(MaterialPath).Replace('\\', '/');
        var atlas = AssetDatabase.LoadAssetAtPath<Texture2D>(AtlasPath) ?? throw new InvalidOperationException("atlas not imported");
        var flame = FxMaterial($"{dir}/SocialLobby_Flame.mat", FlameShader);
        flame.SetTexture("_BaseMap", atlas);
        flame.SetFloat("_Frames", fires.frames);
        flame.SetFloat("_FrameStep", fires.frame[2]);
        EditorUtility.SetDirty(flame);
        var glow = FxMaterial($"{dir}/SocialLobby_FireGlow.mat", GlowShader);
        var flameMesh = QuadMesh($"{dir}/Lobby_Flame.asset", manifest.pixel * fires.frame[2], manifest.pixel * fires.frame[3], false,
                                 new Rect((float)fires.frame[0] / atlas.width, 1f - (float)(fires.frame[1] + fires.frame[3]) / atlas.height,
                                          (float)fires.frame[2] / atlas.width, (float)fires.frame[3] / atlas.height));
        var glowMesh = QuadMesh($"{dir}/Lobby_FireGlow.asset", 1f, 1f, true, new Rect(0f, 0f, 1f, 1f));
        var log = new List<string>();
        foreach (var pair in fires.on)
        {
            string path = $"{PrefabDir}/{pair.Key}.prefab";
            var piece = PrefabUtility.LoadPrefabContents(path);
            try
            {
                var old = piece.transform.Find("Fire");
                if (old != null) Object.DestroyImmediate(old.gameObject);
                var fire = new GameObject("Fire", typeof(FireSpot)) { layer = Layer("PartialOccluders") };
                fire.transform.SetParent(piece.transform, false);
                fire.transform.localPosition = V(pair.Value.at);
                Fx(fire.transform, "Flame", flameMesh, flame, Vector3.zero, pair.Value.scale);
                Fx(fire.transform, "Glow", glowMesh, glow, Vector3.up * 2.2f * pair.Value.scale, 9f * pair.Value.scale);
                PrefabUtility.SaveAsPrefabAsset(piece, path);
                log.Add(pair.Key);
            }
            finally { PrefabUtility.UnloadPrefabContents(piece); }
        }
        AssetDatabase.SaveAssets();

        var scene = EditorSceneManager.GetActiveScene();
        if (scene.path != ScenePath) return $"fires on {string.Join(", ", log)}; open {ScenePath} to add the FireLightPool";
        var lobby = scene.GetRootGameObjects().FirstOrDefault(g => g.name == "HubLobby");
        if (lobby == null) return "no HubLobby in " + ScenePath;
        if (lobby.GetComponent<FireLightPool>() == null) lobby.AddComponent<FireLightPool>();
        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);
        return $"fires on {string.Join(", ", log)}; FireLightPool on HubLobby";
    }

    static Material FxMaterial(string path, string shaderName)
    {
        var material = AssetDatabase.LoadAssetAtPath<Material>(path);
        var shader = Shader.Find(shaderName) ?? throw new InvalidOperationException("missing " + shaderName);
        if (material == null)
        {
            material = new Material(shader);
            AssetDatabase.CreateAsset(material, path);
        }
        material.shader = shader;
        return material;
    }

    // A quad facing -z: pivot at the middle of its foot, or at its middle when centred.
    static Mesh QuadMesh(string path, float width, float height, bool centred, Rect uv)
    {
        var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(path);
        bool created = mesh == null;
        if (created) mesh = new Mesh { name = Path.GetFileNameWithoutExtension(path) };
        float y0 = centred ? -height / 2f : 0f;
        mesh.Clear();
        mesh.SetVertices(new List<Vector3> { new Vector3(-width / 2f, y0, 0f), new Vector3(-width / 2f, y0 + height, 0f),
                                             new Vector3(width / 2f, y0 + height, 0f), new Vector3(width / 2f, y0, 0f) });
        mesh.SetUVs(0, new List<Vector2> { new Vector2(uv.xMin, uv.yMin), new Vector2(uv.xMin, uv.yMax),
                                           new Vector2(uv.xMax, uv.yMax), new Vector2(uv.xMax, uv.yMin) });
        mesh.SetTriangles(new[] { 0, 1, 2, 0, 2, 3 }, 0);
        // the shaders turn these quads to the camera: bounds wide enough for any turn
        mesh.bounds = new Bounds(new Vector3(0f, y0 + height / 2f, 0f), new Vector3(width, height, width));
        if (created) AssetDatabase.CreateAsset(mesh, path);
        else EditorUtility.SetDirty(mesh);
        return mesh;
    }

    static void Fx(Transform parent, string name, Mesh mesh, Material material, Vector3 at, float scale)
    {
        var go = new GameObject(name) { layer = parent.gameObject.layer };
        go.transform.SetParent(parent, false);
        go.transform.localPosition = at;
        go.transform.localScale = Vector3.one * scale;
        go.AddComponent<MeshFilter>().sharedMesh = mesh;
        var renderer = go.AddComponent<MeshRenderer>();
        renderer.sharedMaterial = material;
        renderer.shadowCastingMode = ShadowCastingMode.Off;
        renderer.receiveShadows = false;
    }

    // Camera zones where the hub camera's default view (Explore, facing north) is blocked by the halls
    // or sits too high to show the big landmarks whole. Each is a CameraZoneTrigger and
    // CameraZoneBehavior set up like the overworld's (Loomville, Link1, Jungle); the camera goes back
    // to the default once the player has left every zone. Boxes are world x0, z0, x1, z1. Yaw is in
    // 90 degree steps from the default, clockwise (1 faces east). The boxes keep the camera out of the
    // colosseum and the halls: Academy sits 48.4 units behind the player, Explore 36.1, and a zone
    // takes the walker 2 units before its edge (the capsule touches it first) and holds the camera
    // until the walker's root is 3.5 units past it (buffer and capsule).
    class ZoneDef { public string name; public string profile; public int yaw; public float[][] boxes; }
    static readonly ZoneDef[] LobbyZones =
    {
        // the road from the docks past the fountain to its far rim: low and far back, the colosseum
        // ahead. It keeps between the houses' fronts so the camera behind never sits in or behind one;
        // the strip either side of the fountain lies in front of the last houses and the temples.
        new ZoneDef { name = "CameraZone_Road", profile = "AcademyProfile", yaw = 0,
                      boxes = new[] { new[] { -12f, 33f, 22f, 176f } } },
        // the gaps between the halls: the default view turned away from the colosseum, from the halls'
        // fronts. Facing north there, the camera sits inside the hall south of the gap.
        // (the west boxes are where the user moved them by hand on 2026-11-22)
        new ZoneDef { name = "CameraZone_WestGap", profile = null, yaw = -1,
                      boxes = new[] { new[] { -108.7f, 267.7f, -85.1f, 307.3f } } },
        new ZoneDef { name = "CameraZone_EastGap", profile = null, yaw = 1,
                      boxes = new[] { new[] { 95f, 267.7f, 135f, 307.3f } } },
        // west past the halls, through the aqueduct's great arch to the second terrace, facing the
        // labyrinth. It starts well into the gap, where Academy's camera behind clears the
        // colosseum, and keeps to the gap's width until that camera has passed the halls.
        new ZoneDef { name = "CameraZone_West", profile = "AcademyProfile", yaw = -1,
                      boxes = new[] { new[] { -166.25f, 267.7f, -110.15f, 307.3f }, new[] { -254.95f, 205f, -168.95f, 340f } } },
        // the east walk and the acropolis stairs up to the temple's front (the user moved the acropolis
        // to x 199.5, z 399.8 on 2026-11-22): low and far back, the temple ahead
        new ZoneDef { name = "CameraZone_Acropolis", profile = "AcademyProfile", yaw = 0,
                      boxes = new[] { new[] { 135f, 255f, 285f, 311f }, new[] { 120f, 311f, 285f, 475f } } },
    };

    // Lays the camera zones under a CameraZones root in SocialLobby, replacing the root's old zones.
    public static string CameraZones()
    {
        var scene = EditorSceneManager.GetActiveScene();
        if (scene.path != ScenePath) return "open " + ScenePath + " first";
        var old = scene.GetRootGameObjects().FirstOrDefault(g => g.name == "CameraZones");
        if (old != null) Object.DestroyImmediate(old);
        var root = new GameObject("CameraZones");
        // where the overworld's zones live; the walker's ground checks ignore triggers
        int layer = Layer("Ground");
        const float bottom = -20f, top = 40f;      // the valley floor is 11 units under the agora, the acropolis 20 over it
        var log = new List<string>();
        foreach (var def in LobbyZones)
        {
            var zone = new GameObject(def.name) { layer = layer };
            zone.transform.SetParent(root.transform, false);
            for (int i = 0; i < def.boxes.Length; i++)
            {
                float[] b = def.boxes[i];
                var host = zone;
                if (i > 0)
                {
                    host = new GameObject("Volume " + i) { layer = layer };
                    host.transform.SetParent(zone.transform, false);
                }
                host.transform.position = new Vector3((b[0] + b[2]) / 2f, (bottom + top) / 2f, (b[1] + b[3]) / 2f);
                var box = host.AddComponent<BoxCollider>();
                box.isTrigger = true;
                box.size = new Vector3(b[2] - b[0], top - bottom, b[3] - b[1]);
            }
            zone.AddComponent<CameraZoneTrigger>();
            var so = new SerializedObject(zone.AddComponent<CameraZoneBehavior>());
            so.FindProperty("zoneProfile").objectReferenceValue = def.profile == null ? null
                : AssetDatabase.LoadAssetAtPath<CameraProfile>($"Assets/Scripts/Camera/Profiles/{def.profile}.asset")
                  ?? throw new InvalidOperationException("missing camera profile " + def.profile);
            so.FindProperty("yawRotation90Steps").intValue = def.yaw;
            so.FindProperty("useAbsoluteYaw").boolValue = false;
            so.FindProperty("facingBehavior").enumValueIndex = (int)CameraZoneBehavior.FacingDirectionBehavior.RotateWithCamera;
            so.FindProperty("profileBlendTime").floatValue = 0.5f;
            so.FindProperty("rotationDuration").floatValue = 0.15f;
            so.FindProperty("freezePlayerDuringTransition").boolValue = true;
            so.FindProperty("exitBehavior").enumValueIndex = (int)CameraZoneBehavior.ExitBehavior.RestoreSnapshot;
            so.ApplyModifiedPropertiesWithoutUndo();
            log.Add($"{def.name} ({def.profile ?? "default"}, yaw {def.yaw})");
        }
        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);
        return string.Join("; ", log);
    }

    // The way west to the labyrinth and east to the acropolis. The agora's east side (market
    // halls, stalls and goods more than `beyond` units east of the road) is mirrored onto the west,
    // replacing what stood there, so the west gap between the halls matches the east one. The old
    // aqueduct pieces and the trees in the west path go; the West and East groups' missing pieces
    // are added; and a queue ring is laid before the golden gate. Pressing Interact there opens
    // the arena menu. Safe to run again.
    public static string West()
    {
        var root = SceneryRoot(out var scene, out string problem);
        if (root == null) return problem;
        var manifest = Load();
        var west = manifest.west ?? throw new InvalidOperationException("the manifest has no west: rerun the models script");
        var log = new StringBuilder();

        int mirrored = 0, replaced = 0;
        foreach (string groupName in west.mirrorGroups)
        {
            Transform group = root.transform.Find(groupName);
            if (group == null) continue;
            var pieces = group.Cast<Transform>().Where(t => PrefabUtility.IsOutermostPrefabInstanceRoot(t.gameObject)).ToList();
            foreach (var piece in pieces.Where(t => t.position.x < west.mirrorX - west.beyond))
            {
                Object.DestroyImmediate(piece.gameObject);
                replaced++;
            }
            foreach (var piece in pieces.Where(t => t != null && t.position.x > west.mirrorX + west.beyond))
            {
                Vector3 p = piece.position;
                var twin = Spawn(scene, PrefabName(piece, manifest), group, new Vector3(2f * west.mirrorX - p.x, p.y, p.z),
                                 Quaternion.Euler(0f, -piece.eulerAngles.y, 0f));
                twin.name = piece.name;
                mirrored++;
            }
        }
        log.Append($"mirrored={mirrored} replaced={replaced}");

        var removed = new List<string>();
        foreach (var piece in Pieces(root))
        {
            string name = PrefabName(piece, manifest);
            Vector3 p = piece.position;
            bool retired = west.retired.Contains(name) && piece.parent != null && !west.groups.Contains(piece.parent.name);
            bool inPath = west.cleared.Any(c => c.prefabs.Contains(name) && p.x > c.rect[0] && p.x < c.rect[2] && p.z > c.rect[1] && p.z < c.rect[3]);
            if (!retired && !inPath) continue;
            removed.Add($"{piece.name} at ({p.x:0.#}, {p.z:0.#})");
            Object.DestroyImmediate(piece.gameObject);
        }
        log.Append($"; removed {removed.Count} [{string.Join("; ", removed)}]");

        var present = Pieces(root).Select(t => (name: PrefabName(t, manifest), at: t.position)).ToList();
        int added = 0;
        foreach (var inst in manifest.instances.Where(i => west.groups.Contains(i.group)))
        {
            Vector3 at = V(inst.position);
            if (present.Any(e => e.name == inst.prefab && (e.at - at).sqrMagnitude < 1f)) continue;
            Transform group = root.transform.Find(inst.group);
            if (group == null)
            {
                group = new GameObject(inst.group).transform;
                group.SetParent(root.transform, false);
            }
            Spawn(scene, inst.prefab, group, at, Quaternion.Euler(0f, inst.rotY, 0f));
            present.Add((inst.prefab, at));
            added++;
        }
        log.Append($"; added={added}");

        // the arena's queue ring, before the golden gate; press Interact to open the menu
        var gate = scene.GetRootGameObjects().FirstOrDefault(g => g.GetComponent<Chainbound.Hub.ColosseumInteractable>() != null);
        if (gate == null) return log + "; no Colosseum interactable: run Playable first";
        var ring = gate.transform.Find(west.gateRing.prefab);
        if (ring == null)
            ring = Spawn(scene, west.gateRing.prefab, gate.transform, gate.transform.position, gate.transform.rotation);
        ring.localPosition = new Vector3(0f, 0f, -west.gateRing.ahead);
        ring.localRotation = Quaternion.identity;
        log.Append("; " + WireArenaRingOn(gate, ring.gameObject));

        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);
        return log.ToString();
    }

    // Press-to-enter on the arena ring only. Does not mirror or delete scenery.
    public static string WireArenaRing()
    {
        var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
        var gate = scene.GetRootGameObjects().FirstOrDefault(g => g.GetComponent<Chainbound.Hub.ColosseumInteractable>() != null);
        if (gate == null) return "no Colosseum interactable";
        var ring = gate.GetComponentInChildren<Chainbound.Hub.HubGatherRing>(true);
        if (ring == null) return "no arena gather ring";
        string note = WireArenaRingOn(gate, ring.gameObject);
        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);
        return note;
    }

    static string WireArenaRingOn(GameObject gate, GameObject ringObject)
    {
        var box = gate.GetComponent<BoxCollider>();
        if (box != null)
            box.enabled = false;
        var interactable = gate.GetComponent<InteractableObject>();
        if (interactable != null)
        {
            var mode = new SerializedObject(interactable);
            mode.FindProperty("triggerMode").enumValueIndex = (int)InteractableObject.TriggerMode.RequireInteract;
            mode.ApplyModifiedPropertiesWithoutUndo();
        }

        var ring = ringObject.GetComponent<Chainbound.Hub.HubGatherRing>();
        var gather = gate.GetComponent<HubGatherRingGate>() ?? gate.AddComponent<HubGatherRingGate>();
        InteractableIndicator indicator = gate.GetComponentInChildren<InteractableIndicator>(true);
        if (indicator == null)
            indicator = NpcInteractableAuthoring.EnsureIndicator(gate);
        if (indicator != null)
        {
            indicator.transform.SetParent(ringObject.transform, false);
            indicator.transform.localPosition = new Vector3(0f, 2.5f, 0f);
        }

        var wired = new SerializedObject(gather);
        wired.FindProperty("ring").objectReferenceValue = ring;
        wired.FindProperty("indicator").objectReferenceValue = indicator;
        wired.ApplyModifiedPropertiesWithoutUndo();

        var menu = AssetDatabase.LoadAssetAtPath<SignalJam.UI.MenuNavigation.ArenaEntryScreen>(
            "Assets/Prefabs/UI/PlayerMenu/ArenaEntryOverlay.prefab");
        var colosseum = gate.GetComponent<Chainbound.Hub.ColosseumInteractable>();
        if (colosseum != null)
        {
            var book = new SerializedObject(colosseum);
            book.FindProperty("gate").objectReferenceValue = gather;
            book.FindProperty("ring").objectReferenceValue = ring;
            if (menu != null)
                book.FindProperty("entryPrefab").objectReferenceValue = menu;
            book.ApplyModifiedPropertiesWithoutUndo();
        }

        return $"queue ring at {ringObject.transform.position}, press to enter";
    }

    const string CameraRigPrefabPath = "Assets/Prefabs/Camera/CameraRigRoot.prefab";
    const string HubAvatarPrefabPath = "Assets/Prefabs/Player/HubAvatar.prefab";
    const string ColosseumName = "Colosseum";
    const string EastGateName = "Colosseum (East Gate)";
    const float FloorY = -2.5f;
    // Trigger in front of each gate: the gateway is 20 units wide, the leaves sit 5 units behind the threshold.
    static readonly Vector3 GateTriggerCenter = new Vector3(0f, 2.5f, 0f);
    static readonly Vector3 GateTriggerSize = new Vector3(20f, 5f, 12f);

    // Step 4: make the lobby playable at Crocotile scale. The scene camera follows the avatar
    // with Loomville's camera settings, interact input is routed inside the lobby, and the
    // Colosseum interactable stands at the golden gate. SocialLobby must be the active scene.
    public static string Playable()
    {
        var scene = EditorSceneManager.GetActiveScene();
        if (scene.path != ScenePath) return "open " + ScenePath + " first (active: " + scene.path + ")";
        var roots = scene.GetRootGameObjects();
        GameObject Root(string name) => roots.FirstOrDefault(g => g.name == name)
                                        ?? throw new InvalidOperationException("Missing root object " + name);
        var log = new StringBuilder();

        // Camera: the same controller settings as the overworld CameraRigRoot (Explore profile).
        var cameraObject = Root("Main Camera");
        var template = AssetDatabase.LoadAssetAtPath<GameObject>(CameraRigPrefabPath).GetComponentInChildren<TopDownCameraController3D>(true);
        var follow = cameraObject.GetComponent<TopDownCameraController3D>() ?? cameraObject.AddComponent<TopDownCameraController3D>();
        EditorUtility.CopySerialized(template, follow);
        // The rig's pitch pivot supplies the tilt; a tilted camera inside it would add to it.
        cameraObject.transform.rotation = Quaternion.identity;
        // Full-screen on phones: no letterboxing to the overworld's fixed aspect ratio.
        var followSettings = new SerializedObject(follow);
        followSettings.FindProperty("enforceAspectRatio").boolValue = false;
        followSettings.ApplyModifiedPropertiesWithoutUndo();
        log.Append("camera follows with " + followSettings.FindProperty("defaultProfile").objectReferenceValue.name + ", no letterbox");

        // Interact input: the overworld player's interactor is parked while the hub is open.
        var lobby = Root("HubLobby");
        var director = new SerializedObject(lobby.GetComponent<Chainbound.Hub.HubLobbyDirector>());
        director.FindProperty("lobbyCamera").objectReferenceValue = follow;
        director.ApplyModifiedPropertiesWithoutUndo();
        if (lobby.GetComponent<PlayerInteractor>() == null) lobby.AddComponent<PlayerInteractor>();
        log.Append("; interactor on HubLobby");
        // Wind and walkers for the banners, bunting and pennants.
        if (lobby.GetComponent<ClothWindField>() == null) lobby.AddComponent<ClothWindField>();
        log.Append("; cloth wind on HubLobby");

        // Colosseum: the interactable stands at its one gateway, which faces the docks.
        var thresholds = Root(SceneryRootName).GetComponentsInChildren<Transform>(true)
            .Where(t => t.name == "Lobby_GateThreshold").ToArray();
        if (thresholds.Length != 1) return log + "; expected 1 gate threshold, found " + thresholds.Length;
        // An earlier two-gate layout added a second interactable; the colosseum has one gateway now.
        var east = roots.FirstOrDefault(g => g.name == EastGateName);
        if (east != null)
        {
            Object.DestroyImmediate(east);
            log.Append("; removed " + EastGateName);
        }
        var gate = Root(ColosseumName);
        Vector3 at = thresholds[0].position;
        gate.transform.SetPositionAndRotation(new Vector3(at.x, FloorY, at.z), Quaternion.Euler(0f, thresholds[0].eulerAngles.y, 0f));
        gate.transform.localScale = Vector3.one;
        var box = gate.GetComponent<BoxCollider>();
        box.isTrigger = true;
        box.center = GateTriggerCenter;
        box.size = GateTriggerSize;
        // The golden gate is the visual; the placeholder cube stays on the object, hidden.
        var cube = gate.GetComponent<MeshRenderer>();
        if (cube != null) cube.enabled = false;
        log.Append($"; {gate.name} at {gate.transform.position} yaw {gate.transform.eulerAngles.y:0.#}");

        log.Append("; " + HubMovement());

        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);
        return log.ToString();
    }

    // The hub avatar prefab moves and looks like the overworld player: PlayerRoot's body (capsule,
    // rigidbody, layer), its PlayerMovement3D with the same settings (walk, sprint, jump, ground
    // layers), its landing dust and occlusion silhouette, and its sprite in place of the grey capsule.
    public static string HubMovement()
    {
        var avatar = PrefabUtility.LoadPrefabContents(HubAvatarPrefabPath);
        try
        {
            string moved = MoveLikePlayerRoot(avatar);
            string dressed = DressHubAvatar(avatar);
            PrefabUtility.SaveAsPrefabAsset(avatar, HubAvatarPrefabPath);
            return moved + "; " + dressed;
        }
        finally { PrefabUtility.UnloadPrefabContents(avatar); }
    }

    // PlayerRoot's root components the hub avatar copies, in the order they are added.
    static readonly Type[] PlayerBody =
    {
        typeof(Rigidbody), typeof(CapsuleCollider), typeof(PlayerMovementSpeedModifierStack),
        typeof(LandingDustSpawner), typeof(OcclusionSilhouette), typeof(PlayerMovement3D),
    };

    static string MoveLikePlayerRoot(GameObject avatar)
    {
        var player = AssetDatabase.LoadAssetAtPath<GameObject>(PlayerRootPrefabPath);
        // the old hub walker's script is gone; its component would load as a missing script
        int missing = GameObjectUtility.RemoveMonoBehavioursWithMissingScript(avatar);
        avatar.layer = player.layer;
        foreach (var type in PlayerBody)
        {
            var source = player.GetComponent(type);
            var target = avatar.GetComponent(type) ?? avatar.AddComponent(type);
            EditorUtility.CopySerialized(source, target);
        }
        // ledge physics and the silhouette seen through walls
        foreach (string part in new[] { "FallCollider", "Silhouette" })
        {
            var old = avatar.transform.Find(part);
            if (old != null) Object.DestroyImmediate(old.gameObject);
            var copy = Object.Instantiate(player.transform.Find(part).gameObject, avatar.transform, false);
            copy.name = part;
        }
        var hub = new SerializedObject(avatar.GetComponent<Chainbound.Hub.HubAvatar>());
        hub.FindProperty("movement").objectReferenceValue = avatar.GetComponent<PlayerMovement3D>();
        hub.ApplyModifiedPropertiesWithoutUndo();
        return $"moves with PlayerMovement3D on {LayerMask.LayerToName(avatar.layer)}" + (missing > 0 ? $", {missing} missing script removed" : "");
    }

    const string PlayerRootPrefabPath = "Assets/Prefabs/Player/PlayerRoot.prefab";
    // PlayerMovement3D's ground layers on PlayerRoot: Ground, Wood, Metal, Stone, Grass.
    const int GroundLayers = 493568;

    // Copies PlayerRoot's Visual (5 unit billboard sprite and its animation) and Shadow children onto
    // the hub avatar, hides the capsule mesh, and hands the animation to HubAvatar. Run after
    // MoveLikePlayerRoot: the copies' references to PlayerRoot are pointed at the avatar.
    static string DressHubAvatar(GameObject avatar)
    {
        var player = AssetDatabase.LoadAssetAtPath<GameObject>(PlayerRootPrefabPath);
        foreach (string part in new[] { "Visual", "Shadow" })
        {
            var old = avatar.transform.Find(part);
            if (old != null) Object.DestroyImmediate(old.gameObject);
            var copy = Object.Instantiate(player.transform.Find(part).gameObject, avatar.transform, false);
            copy.name = part;
        }
        RemapReferences(avatar, PlayerRootPrefabPath);

        // The avatar has PlayerRoot's capsule, so its pivot is at the feet too and the sprite keeps
        // PlayerRoot's height offset.
        var visual = avatar.transform.Find("Visual");
        var spriteY = new SerializedObject(visual.GetComponent<MeshRendererPlayerVisual>()).FindProperty("yPositionOffset");

        // The shadow raycasts for the floor; keep it off the avatar's own capsule.
        var shadow = new SerializedObject(avatar.transform.Find("Shadow").GetComponent<PlayerShadowCaster>());
        shadow.FindProperty("shadowGroundLayers").intValue = GroundLayers;
        shadow.ApplyModifiedPropertiesWithoutUndo();

        var hub = new SerializedObject(avatar.GetComponent<Chainbound.Hub.HubAvatar>());
        hub.FindProperty("spriteAnimation").objectReferenceValue = visual.GetComponent<PlayerAnimationController3D_Mesh>();
        hub.ApplyModifiedPropertiesWithoutUndo();

        var capsuleMesh = avatar.GetComponent<MeshRenderer>();
        if (capsuleMesh != null) capsuleMesh.enabled = false;
        return $"sprite from PlayerRoot at y {spriteY.floatValue:0.##}, capsule hidden";
    }

    // References in the copy that still point into the source prefab are pointed at the object of the
    // same name and type in the copy, or cleared when the copy has none (PlayerRoot's own components).
    static void RemapReferences(GameObject copyRoot, string sourcePrefabPath)
    {
        var byName = copyRoot.GetComponentsInChildren<Transform>(true)
            .GroupBy(t => t.name).ToDictionary(g => g.Key, g => g.First());
        // the source's root is the copy's root under another name
        byName[AssetDatabase.LoadAssetAtPath<GameObject>(sourcePrefabPath).name] = copyRoot.transform;
        foreach (var component in copyRoot.GetComponentsInChildren<Component>(true))
        {
            if (component == null) continue;
            var so = new SerializedObject(component);
            var it = so.GetIterator();
            bool changed = false;
            while (it.Next(true))
            {
                if (it.propertyType != SerializedPropertyType.ObjectReference) continue;
                var target = it.objectReferenceValue;
                if (target == null || AssetDatabase.GetAssetPath(target) != sourcePrefabPath) continue;
                var source = target as GameObject ?? (target as Component)?.gameObject;
                Object replacement = null;
                if (source != null && byName.TryGetValue(source.name, out Transform match))
                    replacement = target is GameObject ? match.gameObject : (Object)match.GetComponent(target.GetType());
                it.objectReferenceValue = replacement;
                changed = true;
            }
            if (changed) so.ApplyModifiedPropertiesWithoutUndo();
        }
    }
}
