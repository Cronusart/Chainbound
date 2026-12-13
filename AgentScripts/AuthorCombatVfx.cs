using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using Chainbound.Combat;
using Newtonsoft.Json.Linq;
using SignalJam.VisualFx;
using UnityEditor;
using UnityEditor.U2D.Sprites;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

/// <summary>
/// Builds the palette-exact combat VFX from AgentScripts/combat_vfx_manifest.json (written by
/// combat_vfx_sprites.py): slices the strips, creates the palette material and preset, builds one
/// prefab per strip, rebuilds the 16 legacy PixelBattle prefabs in place (GUIDs and root file IDs
/// kept), adds pixel ParticleSystem layers and per-type heavy-hit post-FX cues, then fills
/// CombatVFXLibrary per move from a type + intent recipe and every CombatVFXFallbacks slot.
///
/// Run each entry with: unity command run_script --file AgentScripts/AuthorCombatVfx.cs --entry AuthorCombatVfx.&lt;Entry&gt;
/// Order: ImportA..ImportF, Materials, PrefabsA..PrefabsD, Legacy, PostFx, Library, Fallbacks, Report.
/// The big Mythic signatures alone (combat_vfx/fx_mythic.py): ImportMythic, PrefabsMythic, LibraryMythic (rewrites
/// only those ten moves' entries).
/// Every entry is idempotent and saves only the assets it touches (never AssetDatabase.SaveAssets,
/// which also rewrites Assets/Sprites/Materials/OffGrid.mat). Results: Temp/author_combat_vfx.txt
/// </summary>
public static class AuthorCombatVfx
{
    private const string ManifestPath = "AgentScripts/combat_vfx_manifest.json";
    private const string OutputPath = "Temp/author_combat_vfx.txt";
    private const string MaterialDir = "Assets/Data/Combat/VFX/PixelBattle/Materials";
    private const string ParticleMaterialDir = MaterialDir + "/Particles";
    private const string PresetDir = "Assets/Data/Combat/VFX/PixelBattle/Presets";
    private const string PaletteMaterialPath = MaterialDir + "/M_PixelBattle_Palette.mat";
    private const string PalettePresetPath = PresetDir + "/PixelBattle_Palette.asset";
    private const string StylePath = "Assets/Data/Combat/VFX/PixelBattle/Styles/PixelBattle_CombatStyle.asset";
    private const string PrefabRoot = "Assets/Prefabs/Combat/VFX";
    private const string LegacyPrefabDir = PrefabRoot + "/PixelBattle";
    private const string PostFxDir = "Assets/Data/Combat/PostFX/VFX";
    private const string LibraryPath = "Assets/Data/Combat/VFX/Registry/CombatVFXLibrary.asset";
    private const string FallbacksPath = "Assets/Data/Combat/VFX/Registry/CombatVFXFallbacks.asset";
    private const string MovesDir = "Assets/Data/Combat/Moves";

    // Chainling art: 64 px on a 5-unit quad. Sprite Size = canvas px x 5/64, so with the library's
    // world scale (1.2) an effect pixel is exactly a creature pixel.
    private const float UnitsPerPixel = 5f / 64f;

    // Moves whose entries the user tuned by hand; Library() never overwrites them.
    private static readonly HashSet<string> HandTunedEntries = new HashSet<string>(StringComparer.Ordinal)
    {
        "baseline_striker", "cipher_shot", "baseline_shot", "flame_charge", "baseline_jab"
    };

    private static readonly string[] TypeKeys =
    {
        "none", "node", "gas", "block", "encrypted", "burned", "frozen", "forked", "mined", "staked",
        "compressed", "bot", "glitched", "shard", "meme"
    };

    // Pixel particle sheet per type (hybrid layer on impacts and heavy impacts).
    private static readonly Dictionary<string, string> TypeParticles = new Dictionary<string, string>
    {
        { "none", "glints" }, { "node", "glints" }, { "gas", "bubbles" }, { "block", "dust" },
        { "encrypted", "glints" }, { "burned", "embers" }, { "frozen", "snow" }, { "forked", "sparks" },
        { "mined", "dust" }, { "staked", "coins" }, { "compressed", "glints" }, { "bot", "bits" },
        { "glitched", "bits" }, { "shard", "shards" }, { "meme", "confetti" },
    };

    // Type tones (Resurrect 64) for the heavy-hit post-FX cues: vignette (dark) and bloom tint (light).
    private static readonly Dictionary<string, (string dark, string light)> TypeTones =
        new Dictionary<string, (string, string)>
        {
            { "none", ("3e3546", "c7dcd0") }, { "node", ("694f62", "ab947a") }, { "gas", ("0b5e65", "30e1b9") },
            { "block", ("7a3045", "e6904e") }, { "encrypted", ("323353", "a884f3") },
            { "burned", ("6e2727", "f57d4a") }, { "frozen", ("323353", "8fd3ff") },
            { "forked", ("4c3e24", "fbff86") }, { "mined", ("3e3546", "9babb2") },
            { "staked", ("313638", "92a984") }, { "compressed", ("831c5d", "ed8099") },
            { "bot", ("45293f", "a884f3") }, { "glitched", ("323353", "8ff8e2") },
            { "shard", ("625565", "c7dcd0") }, { "meme", ("9e4539", "f9c22b") },
        };

    // Converted legacy impact art per type, used as the AoE variant ("classic") impact.
    private static readonly Dictionary<string, string> ClassicImpactPrefab = new Dictionary<string, string>
    {
        { "node", LegacyPrefabDir + "/Impact_Node_Fallback.prefab" },
        { "gas", LegacyPrefabDir + "/Impact_Gas_Fallback.prefab" },
        { "burned", LegacyPrefabDir + "/Impact_Burned_Fallback.prefab" },
        { "frozen", LegacyPrefabDir + "/Impact_Frozen_Fallback.prefab" },
        { "forked", LegacyPrefabDir + "/Impact_Forked_Fallback.prefab" },
        { "staked", LegacyPrefabDir + "/Impact_Staked_Fallback.prefab" },
        { "bot", LegacyPrefabDir + "/Impact_Bot_Fallback.prefab" },
        { "block", PrefabRoot + "/Types/Block/PF_VFX_Block_LegacyImpact.prefab" },
        { "compressed", PrefabRoot + "/Types/Compressed/PF_VFX_Compressed_LegacyImpact.prefab" },
        { "glitched", PrefabRoot + "/Types/Glitched/PF_VFX_Glitched_LegacyImpact.prefab" },
        { "shard", PrefabRoot + "/Types/Shard/PF_VFX_Shard_LegacyImpact.prefab" },
    };

    private enum MythicSlot { Impact, Strike, Projectile }

    // The big Mythic signatures (combat_vfx/fx_mythic.py), one per move: its strip, the phase that plays it, the
    // seconds from spawn to the frame where the blow lands (strikes and projectiles build up at the target first, so
    // the move's impactDelay holds the hit reaction and damage until then) and an optional hit post-FX cue (impacts).
    private static readonly Dictionary<string, (string strip, MythicSlot slot, float hitSeconds, string cue)> MythicSignatures =
        new Dictionary<string, (string, MythicSlot, float, string)>(StringComparer.Ordinal)
        {
            { "fuel_surge", ("vfx_sig_fuel_surge", MythicSlot.Impact, 0f, null) },
            { "voltage_rush", ("vfx_sig_voltage_rush", MythicSlot.Impact, 0f, null) },
            { "risk_spike", ("vfx_sig_leverage_up", MythicSlot.Impact, 0f, null) },
            { "data_scramble", ("vfx_sig_data_scramble", MythicSlot.Impact, 0f, null) },
            { "chaos_strike", ("vfx_sig_chaos_strike", MythicSlot.Strike, 3f / 22f, null) },
            { "all_in", ("vfx_sig_all_in", MythicSlot.Strike, 9f / 20f, null) },
            { "jackpot_shot", ("vfx_sig_jackpot_slots", MythicSlot.Projectile, 4f / 18f, null) },
            { "finish_burn", ("vfx_sig_finish_burn", MythicSlot.Projectile, 6f / 20f, null) },
            { "viral_surge", ("vfx_sig_viral_surge", MythicSlot.Impact, 0f, "meme") },
            { "glitch_barrage", ("vfx_sig_bit_rot", MythicSlot.Impact, 0f, null) },
        };

    // Rows between a Mythic canvas's ground row and its bottom edge (fx_mythic.GROUND_PAD). The floor hides rows more
    // than about 14 px under the ground row, so the bottom edge stays out of sight.
    private const int MythicGroundPad = 18;

    private static bool IsMythicStrip(Strip strip) => MythicSignatures.Values.Any(m => m.strip == strip.id);

    // Mythic art that reads one way (text, a dial, a chart): it keeps its facing when the source faces left, or the
    // right-hand team would cast "01x", a flipped E/F gauge and backwards 7s. The rest have a direction and mirror.
    private static readonly HashSet<string> KeepFacingMythicStrips = new HashSet<string>(StringComparer.Ordinal)
    {
        "vfx_sig_fuel_surge", "vfx_sig_leverage_up", "vfx_sig_data_scramble", "vfx_sig_viral_surge", "vfx_sig_jackpot_slots",
    };

    // Largest sideways move Keep In View may make for a Mythic effect (canvas px), so it stays on its target.
    private const int MythicKeepInViewMaxShift = 24;

    private static StringBuilder _log;

    // ------------------------------------------------------------------ entries

    public static string ImportA() => Run(() => ImportRange(0, 28));
    public static string ImportB() => Run(() => ImportRange(28, 28));
    public static string ImportC() => Run(() => ImportRange(56, 28));
    public static string ImportD() => Run(() => ImportRange(84, 28));
    public static string ImportE() => Run(() => ImportRange(112, 28));
    public static string ImportF() => Run(() => ImportRange(140, 40));
    public static string Materials() => Run(AuthorMaterials);
    public static string PrefabsA() => Run(() => PrefabRange(0, 45));
    public static string PrefabsB() => Run(() => PrefabRange(45, 45));
    public static string PrefabsC() => Run(() => PrefabRange(90, 45));
    public static string PrefabsD() => Run(() => PrefabRange(135, 45));
    public static string Legacy() => Run(RebuildLegacyPrefabs);
    public static string PostFx() => Run(AuthorPostFx);
    public static string Library() => Run(FillLibrary);
    public static string Fallbacks() => Run(FillFallbacks);
    public static string Report() => Run(WriteReport);
    public static string ImportMythic() => Run(() => ImportWhere(IsMythicStrip));
    public static string PrefabsMythic() => Run(() => PrefabsWhere(IsMythicStrip));
    public static string LibraryMythic() => Run(() => FillLibraryFor(MythicSignatures.Keys));

    private static string Run(Action action)
    {
        _log = new StringBuilder();
        try
        {
            action();
        }
        catch (Exception e)
        {
            _log.AppendLine("ERROR " + e);
        }

        string text = _log.ToString();
        Directory.CreateDirectory("Temp");
        File.WriteAllText(OutputPath, text);
        return text.Length > 6000 ? text.Substring(0, 6000) + "\n...(see " + OutputPath + ")" : text;
    }

    private static void Log(string line) => _log.AppendLine(line);

    // ------------------------------------------------------------------ manifest

    private sealed class Strip
    {
        public string id;
        public string path;
        public string folder;
        public int cellW;
        public int cellH;
        public int frames;
        public float fps;
        public bool loop;
        public string kind;
        public string tag;
        public int[] sequence;
        public string source;
    }

    private static List<Strip> LoadStrips()
    {
        JObject root = JObject.Parse(File.ReadAllText(ManifestPath));
        var list = new List<Strip>();
        foreach (JObject s in root["strips"])
        {
            var strip = new Strip
            {
                id = (string)s["id"],
                path = (string)s["path"],
                folder = (string)s["folder"],
                cellW = (int)s["cell"][0],
                cellH = (int)s["cell"][1],
                frames = (int)s["frames"],
                fps = (float)s["fps"],
                loop = (bool)s["loop"],
                kind = (string)s["kind"],
                tag = (string)s["tag"],
                source = (string)s["source"],
            };
            JToken seq = s["sequence"];
            strip.sequence = seq != null
                ? seq.Select(t => (int)t).ToArray()
                : Enumerable.Range(0, strip.frames).ToArray();
            list.Add(strip);
        }

        return list;
    }

    private static Strip FindStrip(List<Strip> strips, string id)
    {
        Strip strip = strips.FirstOrDefault(s => s.id == id);
        if (strip == null)
            throw new Exception("strip missing from manifest: " + id);
        return strip;
    }

    // ------------------------------------------------------------------ import + slice

    private static void ImportRange(int start, int count)
    {
        List<Strip> strips = LoadStrips();
        int end = Mathf.Min(strips.Count, start + count);
        AssetDatabase.Refresh(ImportAssetOptions.Default);
        for (int i = start; i < end; i++)
            ConfigureStrip(strips[i]);
        Log($"imported {start}..{end - 1} of {strips.Count}");
    }

    private static void ImportWhere(Func<Strip, bool> match)
    {
        List<Strip> strips = LoadStrips().Where(match).ToList();
        AssetDatabase.Refresh(ImportAssetOptions.Default);
        foreach (Strip strip in strips)
            ConfigureStrip(strip);
        Log($"imported {strips.Count}: {string.Join(", ", strips.Select(s => s.id))}");
    }

    private static void ConfigureStrip(Strip strip)
    {
        if (AssetImporter.GetAtPath(strip.path) == null)
            AssetDatabase.ImportAsset(strip.path, ImportAssetOptions.ForceSynchronousImport);

        var importer = (TextureImporter)AssetImporter.GetAtPath(strip.path);
        if (importer == null)
        {
            Log("MISSING importer " + strip.path);
            return;
        }

        importer.textureType = TextureImporterType.Sprite;
        importer.spriteImportMode = SpriteImportMode.Multiple;
        importer.filterMode = FilterMode.Point;
        importer.mipmapEnabled = false;
        importer.textureCompression = TextureImporterCompression.Uncompressed;
        importer.compressionQuality = 100;
        importer.crunchedCompression = false;
        importer.alphaIsTransparency = true;
        importer.alphaSource = TextureImporterAlphaSource.FromInput;
        importer.wrapMode = TextureWrapMode.Clamp;
        importer.npotScale = TextureImporterNPOTScale.None;
        importer.maxTextureSize = 4096;
        importer.spritePixelsPerUnit = 12.8f;
        importer.isReadable = false;
        importer.sRGBTexture = true;

        var settings = new TextureImporterSettings();
        importer.ReadTextureSettings(settings);
        settings.spriteMeshType = SpriteMeshType.FullRect;
        settings.spriteExtrude = 0;
        settings.spriteGenerateFallbackPhysicsShape = false;
        settings.spriteAlignment = (int)SpriteAlignment.Center;
        importer.SetTextureSettings(settings);

        foreach (string platform in new[] { "Android", "Standalone", "iPhone", "WebGL" })
        {
            TextureImporterPlatformSettings ps = importer.GetPlatformTextureSettings(platform);
            if (!ps.overridden)
                continue;
            ps.overridden = false;
            importer.SetPlatformTextureSettings(ps);
        }

        var factory = new SpriteDataProviderFactories();
        factory.Init();
        ISpriteEditorDataProvider provider = factory.GetSpriteEditorDataProviderFromObject(importer);
        provider.InitSpriteEditorDataProvider();
        Dictionary<string, SpriteRect> existing = provider.GetSpriteRects()
            .GroupBy(r => r.name)
            .ToDictionary(g => g.Key, g => g.First());
        var rects = new List<SpriteRect>();
        for (int i = 0; i < strip.frames; i++)
        {
            string name = $"{strip.id}_{i:00}";
            var rect = new SpriteRect
            {
                name = name,
                rect = new Rect(i * strip.cellW, 0, strip.cellW, strip.cellH),
                alignment = SpriteAlignment.Center,
                pivot = new Vector2(0.5f, 0.5f),
                border = Vector4.zero,
                spriteID = existing.TryGetValue(name, out SpriteRect old) ? old.spriteID : GUID.Generate(),
            };
            rects.Add(rect);
        }

        provider.SetSpriteRects(rects.ToArray());
        var nameIds = provider.GetDataProvider<ISpriteNameFileIdDataProvider>();
        nameIds?.SetNameFileIdPairs(rects.Select(r => new SpriteNameFileIdPair(r.name, r.spriteID)).ToList());
        provider.Apply();
        importer.SaveAndReimport();
    }

    private static Sprite[] LoadFrames(Strip strip)
    {
        Sprite[] sprites = AssetDatabase.LoadAllAssetRepresentationsAtPath(strip.path)
            .OfType<Sprite>()
            .OrderBy(s => s.name, StringComparer.Ordinal)
            .ToArray();
        if (sprites.Length != strip.frames)
            throw new Exception($"{strip.id}: expected {strip.frames} sliced frames, found {sprites.Length} (run Import first)");
        return strip.sequence.Select(i => sprites[i]).ToArray();
    }

    // ------------------------------------------------------------------ materials + preset

    private static Shader VfxShader()
    {
        Shader shader = Shader.Find("SignalJam/VFX/PixelBattleVfx");
        if (shader == null)
            throw new Exception("PixelBattleVfx shader not found");
        return shader;
    }

    private static void ConfigurePaletteMaterial(Material m, Texture texture, Vector2 canvas)
    {
        m.shader = VfxShader();
        m.SetFloat("_PaletteExact", 1f);
        m.SetFloat("_PixelCells", 0f);
        m.SetFloat("_PosterizeSteps", 0f);
        m.SetFloat("_EmissionStrength", 1f);
        m.SetFloat("_AlphaCutoff", 0.01f);
        m.SetFloat("_DissolveAmount", 0f);
        m.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
        m.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
        m.SetFloat("_ZWrite", 0f);
        m.SetFloat("_ZTest", (float)CompareFunction.LessEqual);
        m.SetColor("_Color", Color.white);
        m.SetVector("_PixelCanvasSize", new Vector4(canvas.x, canvas.y, 0f, 0f));
        if (texture != null)
            m.SetTexture("_MainTex", texture);
        m.renderQueue = 3000;
        m.enableInstancing = false;
        EditorUtility.SetDirty(m);
    }

    /// <summary>Creates every missing folder of an asset path through the AssetDatabase.</summary>
    private static void EnsureFolder(string folder)
    {
        folder = folder.Replace(Path.DirectorySeparatorChar, '/').TrimEnd('/');
        if (AssetDatabase.IsValidFolder(folder))
            return;
        string parent = Path.GetDirectoryName(folder).Replace(Path.DirectorySeparatorChar, '/');
        EnsureFolder(parent);
        AssetDatabase.CreateFolder(parent, Path.GetFileName(folder));
    }

    private static Material LoadOrCreateMaterial(string path, string name)
    {
        var m = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (m != null)
            return m;
        EnsureFolder(Path.GetDirectoryName(path));
        m = new Material(VfxShader()) { name = name };
        AssetDatabase.CreateAsset(m, path);
        return m;
    }

    private static void AuthorMaterials()
    {
        Material palette = LoadOrCreateMaterial(PaletteMaterialPath, "M_PixelBattle_Palette");
        ConfigurePaletteMaterial(palette, null, Vector2.zero);
        AssetDatabase.SaveAssetIfDirty(palette);
        Log("material " + PaletteMaterialPath);

        var alpha = AssetDatabase.LoadAssetAtPath<Material>(MaterialDir + "/M_PixelBattle_Alpha.mat");
        if (alpha != null && !Mathf.Approximately(alpha.GetFloat("_EmissionStrength"), 1f))
        {
            alpha.SetFloat("_EmissionStrength", 1f);
            EditorUtility.SetDirty(alpha);
            AssetDatabase.SaveAssetIfDirty(alpha);
            Log("M_PixelBattle_Alpha _EmissionStrength -> 1");
        }

        foreach (Strip strip in LoadStrips().Where(s => s.kind == "particles"))
        {
            var texture = AssetDatabase.LoadAssetAtPath<Texture2D>(strip.path);
            string path = $"{ParticleMaterialDir}/M_PixelBattle_Particle_{strip.tag}.mat";
            Material m = LoadOrCreateMaterial(path, "M_PixelBattle_Particle_" + strip.tag);
            ConfigurePaletteMaterial(m, texture, new Vector2(strip.cellW * strip.frames, strip.cellH));
            AssetDatabase.SaveAssetIfDirty(m);
        }

        var preset = AssetDatabase.LoadAssetAtPath<PixelBattleVfxPresetSO>(PalettePresetPath);
        if (preset == null)
        {
            preset = ScriptableObject.CreateInstance<PixelBattleVfxPresetSO>();
            AssetDatabase.CreateAsset(preset, PalettePresetPath);
        }

        var so = new SerializedObject(preset);
        so.FindProperty("material").objectReferenceValue = palette;
        so.FindProperty("overrideSourceTexture").boolValue = false;
        so.FindProperty("sourceTextureOverride").objectReferenceValue = null;
        so.FindProperty("style").objectReferenceValue = AssetDatabase.LoadAssetAtPath<PixelBattleVfxStyleSO>(StylePath);
        so.FindProperty("nativePixelGrid").boolValue = true;
        so.FindProperty("pixelCellMultiplier").floatValue = 1f;
        so.FindProperty("posterizeSteps").floatValue = 0f;
        so.FindProperty("tint").colorValue = Color.white;
        so.FindProperty("emissionStrength").floatValue = 1f;
        so.FindProperty("alphaCutoff").floatValue = 0.01f;
        so.FindProperty("dissolveAmount").floatValue = 0f;
        so.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(preset);
        AssetDatabase.SaveAssetIfDirty(preset);
        Log("preset " + PalettePresetPath);
    }

    // ------------------------------------------------------------------ prefabs

    private static string PrefabPathFor(Strip strip)
    {
        string folder = strip.folder;
        string name = "PF_VFX_" + string.Join("_", strip.id.Substring(4).Split('_')
            .Select(p => p.Length == 0 ? p : char.ToUpperInvariant(p[0]) + p.Substring(1)));
        // vfx_burned_impact_heavy -> PF_VFX_Burned_Impact_Heavy ; collapse the trailing words for readability
        name = name.Replace("_Impact_Heavy", "_ImpactHeavy").Replace("_Impact_Multi", "_ImpactMulti")
            .Replace("_Legacy_Impact", "_LegacyImpact").Replace("_Strike_Blunt", "_StrikeBlunt")
            .Replace("_Strike_Pierce", "_StrikePierce");
        return $"{PrefabRoot}/{folder}/{name}.prefab";
    }

    private static void PrefabRange(int start, int count)
    {
        List<Strip> strips = LoadStrips().Where(s => s.kind != "particles" && s.source == null).ToList();
        // legacy type impacts with no legacy prefab get a prefab of their own
        strips.AddRange(LoadStrips().Where(s => s.source != null && s.source.StartsWith("folder:impact_", StringComparison.Ordinal)
                                                && s.id.EndsWith("_legacy_impact", StringComparison.Ordinal)));
        int end = Mathf.Min(strips.Count, start + count);
        for (int i = start; i < end; i++)
        {
            Strip strip = strips[i];
            string path = PrefabPathFor(strip);
            BuildPrefab(strip, path);
        }

        Log($"prefabs {start}..{end - 1} of {strips.Count}");
    }

    private static void PrefabsWhere(Func<Strip, bool> match)
    {
        foreach (Strip strip in LoadStrips().Where(s => s.kind != "particles" && s.source == null).Where(match))
            BuildPrefab(strip, PrefabPathFor(strip));
    }

    private static void BuildPrefab(Strip strip, string path)
    {
        EnsureFolder(Path.GetDirectoryName(path));
        string name = Path.GetFileNameWithoutExtension(path);
        bool exists = AssetDatabase.LoadAssetAtPath<GameObject>(path) != null;
        GameObject root = exists ? PrefabUtility.LoadPrefabContents(path) : new GameObject(name);
        try
        {
            ConfigureVfxRoot(root, strip);
            PrefabUtility.SaveAsPrefabAsset(root, path);
        }
        finally
        {
            if (exists)
                PrefabUtility.UnloadPrefabContents(root);
            else
                UnityEngine.Object.DestroyImmediate(root);
        }

        Log("prefab " + path);
    }

    /// <summary>Root CombatMoveVFX + one billboarded quad child with the palette preset, sized so one
    /// strip pixel equals one creature pixel, plus an optional pixel particle layer.</summary>
    private static void ConfigureVfxRoot(GameObject root, Strip strip)
    {
        Sprite[] frames = LoadFrames(strip);
        Material palette = AssetDatabase.LoadAssetAtPath<Material>(PaletteMaterialPath);
        var preset = AssetDatabase.LoadAssetAtPath<PixelBattleVfxPresetSO>(PalettePresetPath);
        if (palette == null || preset == null)
            throw new Exception("run Materials first");

        var vfx = root.GetComponent<CombatMoveVFX>();
        if (vfx == null)
            vfx = root.AddComponent<CombatMoveVFX>();

        var oldSo = new SerializedObject(vfx);
        var keepRenderer = oldSo.FindProperty("spriteRenderer").objectReferenceValue as MeshRenderer;

        // Strip everything except the sprite quad: old additive glow quads, pulses and particle systems.
        for (int i = root.transform.childCount - 1; i >= 0; i--)
        {
            Transform child = root.transform.GetChild(i);
            if (keepRenderer != null && keepRenderer.transform == child)
                continue;
            UnityEngine.Object.DestroyImmediate(child.gameObject);
        }

        foreach (Component c in root.GetComponents<Component>())
        {
            if (c is ParticleSystem || c is ParticleSystemRenderer || c is PixelBattleVfxScaleFadePulse ||
                c is PixelBattleVfxApplicator)
                UnityEngine.Object.DestroyImmediate(c);
        }

        GameObject quad = keepRenderer != null ? keepRenderer.gameObject : new GameObject("Sprite");
        quad.name = "Sprite";
        quad.transform.SetParent(root.transform, false);
        quad.transform.localPosition = Vector3.zero;
        quad.transform.localRotation = Quaternion.identity;
        float w = strip.cellW * UnitsPerPixel;
        float h = strip.cellH * UnitsPerPixel;
        quad.transform.localScale = new Vector3(w, h, 1f);
        for (int i = quad.transform.childCount - 1; i >= 0; i--)
            UnityEngine.Object.DestroyImmediate(quad.transform.GetChild(i).gameObject);
        foreach (Component c in quad.GetComponents<Component>())
        {
            if (c is PixelBattleVfxScaleFadePulse || c is ParticleSystem || c is ParticleSystemRenderer)
                UnityEngine.Object.DestroyImmediate(c);
        }

        var filter = quad.GetComponent<MeshFilter>();
        if (filter == null)
            filter = quad.AddComponent<MeshFilter>();
        filter.sharedMesh = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
        var renderer = quad.GetComponent<MeshRenderer>();
        if (renderer == null)
            renderer = quad.AddComponent<MeshRenderer>();
        renderer.sharedMaterials = new[] { palette };
        renderer.shadowCastingMode = ShadowCastingMode.Off;
        renderer.receiveShadows = false;
        renderer.lightProbeUsage = LightProbeUsage.Off;
        renderer.reflectionProbeUsage = ReflectionProbeUsage.Off;
        renderer.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
        renderer.allowOcclusionWhenDynamic = false;

        PixelBattleVfxApplicator[] applicators = quad.GetComponents<PixelBattleVfxApplicator>();
        for (int i = 1; i < applicators.Length; i++)
            UnityEngine.Object.DestroyImmediate(applicators[i]);
        PixelBattleVfxApplicator applicator = applicators.Length > 0 ? applicators[0] : null;
        if (applicator == null)
            applicator = quad.AddComponent<PixelBattleVfxApplicator>();
        var aso = new SerializedObject(applicator);
        aso.FindProperty("preset").objectReferenceValue = preset;
        SerializedProperty targets = aso.FindProperty("targetRenderers");
        targets.arraySize = 1;
        targets.GetArrayElementAtIndex(0).objectReferenceValue = renderer;
        aso.FindProperty("includeChildRenderers").boolValue = false;
        aso.FindProperty("includeInactiveChildren").boolValue = true;
        aso.FindProperty("assignPresetMaterial").boolValue = true;
        aso.FindProperty("materialSlotIndex").intValue = 0;
        aso.FindProperty("sourceTextureAuthority").enumValueIndex = 1; // Renderer: the animated frame owns _MainTex
        aso.FindProperty("pixelCanvasSizeOverride").vector2IntValue = Vector2Int.zero;
        aso.FindProperty("applyOnEnable").boolValue = true;
        aso.FindProperty("clearOnDisable").boolValue = true;
        aso.ApplyModifiedPropertiesWithoutUndo();

        var so = new SerializedObject(vfx);
        SerializedProperty sprites = so.FindProperty("spriteSequence.sprites");
        sprites.arraySize = frames.Length;
        for (int i = 0; i < frames.Length; i++)
            sprites.GetArrayElementAtIndex(i).objectReferenceValue = frames[i];
        so.FindProperty("spriteFPS").floatValue = strip.fps > 0f ? strip.fps : 12f;
        so.FindProperty("loopSpriteSequence").boolValue = strip.loop;
        so.FindProperty("spriteRenderer").objectReferenceValue = renderer;
        so.FindProperty("spriteMaterialSlotIndex").intValue = 0;
        so.FindProperty("spriteSize").vector2Value = new Vector2(w, h);
        so.FindProperty("spriteCanvasSize").vector2IntValue = new Vector2Int(strip.cellW, strip.cellH);
        so.FindProperty("spriteAspectMode").enumValueIndex = 0; // Stretch: size already matches the canvas
        so.FindProperty("billboardSpriteRenderer").boolValue = true;
        so.FindProperty("billboardCamera").objectReferenceValue = null;
        so.FindProperty("durationMode").enumValueIndex = 0;
        so.FindProperty("startDelay").floatValue = 0f;
        so.FindProperty("autoDestroy").boolValue = true;
        bool mythic = IsMythicStrip(strip);
        so.FindProperty("keepAuthoredFacing").boolValue = mythic && KeepFacingMythicStrips.Contains(strip.id);
        so.FindProperty("keepInViewHalfWidthPixels").intValue = mythic ? ArtHalfWidthPixels(strip) : 0;
        so.FindProperty("keepInViewMaxShiftPixels").intValue = MythicKeepInViewMaxShift;
        so.ApplyModifiedPropertiesWithoutUndo();

        root.transform.localPosition = Vector3.zero;
        root.transform.localRotation = Quaternion.identity;
        root.transform.localScale = Vector3.one;

        ParticleRecipe recipe = ParticleRecipeFor(strip);
        if (recipe != null)
            AddParticles(root, recipe);
    }

    /// <summary>Half-width, in canvas px from the canvas centre, that holds 95% of the strip's art in its widest
    /// frame: what Keep In View keeps on screen (thin outer sprays may still cross the edge).</summary>
    private static int ArtHalfWidthPixels(Strip strip)
    {
        var tex = new Texture2D(2, 2, TextureFormat.RGBA32, false);
        try
        {
            if (!tex.LoadImage(File.ReadAllBytes(strip.path)))
                throw new Exception("cannot read " + strip.path);
            Color32[] px = tex.GetPixels32();
            int width = tex.width;
            float cx = (strip.cellW - 1) * 0.5f;
            float widest = 0f;
            var distances = new List<float>();
            for (int f = 0; f < strip.frames; f++)
            {
                distances.Clear();
                for (int y = 0; y < strip.cellH; y++)
                {
                    for (int x = 0; x < strip.cellW; x++)
                    {
                        if (px[y * width + f * strip.cellW + x].a > 0)
                            distances.Add(Mathf.Abs(x - cx));
                    }
                }

                if (distances.Count == 0)
                    continue;
                distances.Sort();
                widest = Mathf.Max(widest, distances[Mathf.Clamp(Mathf.CeilToInt(distances.Count * 0.95f) - 1, 0, distances.Count - 1)]);
            }

            return Mathf.CeilToInt(widest);
        }
        finally
        {
            UnityEngine.Object.DestroyImmediate(tex);
        }
    }

    // ------------------------------------------------------------------ pixel particles (hybrid layer)

    private sealed class ParticleRecipe
    {
        public string sheet;
        public int burstMin;
        public int burstMax;
        public float speedMin;
        public float speedMax;
        public float lifeMin;
        public float lifeMax;
        public float gravity;
        public float radius;
        public bool upwardCone;
        public bool randomFrame;
        public float trailRate;   // particles per world unit travelled (projectile trails)
        public float delay;
    }

    private static ParticleRecipe ParticleRecipeFor(Strip strip)
    {
        string type = strip.tag;
        if (strip.kind == "impact" || strip.kind == "impact_heavy")
        {
            if (!TypeParticles.TryGetValue(type ?? "", out string sheet))
                return null;
            bool heavy = strip.kind == "impact_heavy";
            var r = new ParticleRecipe
            {
                sheet = sheet,
                burstMin = heavy ? 12 : 6,
                burstMax = heavy ? 18 : 9,
                speedMin = heavy ? 5f : 3.5f,
                speedMax = heavy ? 10f : 7f,
                lifeMin = 0.35f,
                lifeMax = heavy ? 0.8f : 0.6f,
                gravity = 0.6f,
                radius = 0.4f,
                randomFrame = sheet == "confetti" || sheet == "bits",
                delay = 0.05f,
            };
            switch (sheet)
            {
                case "embers":
                    r.gravity = -0.35f;
                    r.upwardCone = true;
                    break;
                case "bubbles":
                    r.gravity = -0.25f;
                    r.upwardCone = true;
                    break;
                case "snow":
                case "glints":
                    r.gravity = 0.15f;
                    break;
                case "coins":
                case "shards":
                case "dust":
                    r.gravity = 1.4f;
                    r.upwardCone = true;
                    break;
                case "confetti":
                    r.gravity = 0.9f;
                    r.upwardCone = true;
                    break;
            }

            return r;
        }

        if (strip.kind == "projectile")
        {
            string sheet = type == "burned" ? "embers" : type == "frozen" ? "snow" : type == "forked" ? "sparks" :
                type == "gas" ? "bubbles" : type == "staked" ? "coins" : null;
            if (sheet == null)
                return null;
            return new ParticleRecipe
            {
                sheet = sheet, speedMin = 0.2f, speedMax = 1.2f, lifeMin = 0.25f, lifeMax = 0.45f,
                gravity = sheet == "embers" || sheet == "bubbles" ? -0.3f : 0.4f, radius = 0.25f, trailRate = 2.5f,
            };
        }

        if (strip.kind == "role" && (strip.tag == "heal" || strip.tag == "cleanse"))
        {
            return new ParticleRecipe
            {
                sheet = strip.tag == "heal" ? "pluses" : "bubbles", burstMin = 5, burstMax = 7, speedMin = 1.5f,
                speedMax = 3f, lifeMin = 0.6f, lifeMax = 0.9f, gravity = -0.25f, radius = 1.2f, upwardCone = true,
                delay = 0.15f,
            };
        }

        return null;
    }

    private static void AddParticles(GameObject root, ParticleRecipe r)
    {
        var sheet = LoadStrips().FirstOrDefault(s => s.kind == "particles" && s.tag == r.sheet);
        var material = AssetDatabase.LoadAssetAtPath<Material>($"{ParticleMaterialDir}/M_PixelBattle_Particle_{r.sheet}.mat");
        if (sheet == null || material == null)
            throw new Exception("particle sheet/material missing: " + r.sheet);

        var go = new GameObject("Particles_" + r.sheet);
        go.transform.SetParent(root.transform, false);
        var ps = go.AddComponent<ParticleSystem>();
        ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);

        ParticleSystem.MainModule main = ps.main;
        main.duration = r.trailRate > 0f ? 1.0f : 0.2f;
        main.loop = false;
        main.playOnAwake = true;
        main.startDelay = r.delay;
        main.startLifetime = new ParticleSystem.MinMaxCurve(r.lifeMin, r.lifeMax);
        main.startSpeed = new ParticleSystem.MinMaxCurve(r.speedMin, r.speedMax);
        main.startSize = sheet.cellW * UnitsPerPixel;
        main.startRotation = 0f;
        main.startColor = Color.white;
        main.gravityModifier = r.gravity;
        main.simulationSpace = ParticleSystemSimulationSpace.World;
        main.scalingMode = ParticleSystemScalingMode.Hierarchy;
        main.maxParticles = 48;
        main.stopAction = ParticleSystemStopAction.None;

        ParticleSystem.EmissionModule emission = ps.emission;
        emission.enabled = true;
        emission.rateOverTime = 0f;
        emission.rateOverDistance = r.trailRate;
        emission.SetBursts(r.burstMax > 0
            ? new[] { new ParticleSystem.Burst(0f, (short)r.burstMin, (short)r.burstMax) }
            : Array.Empty<ParticleSystem.Burst>());

        ParticleSystem.ShapeModule shape = ps.shape;
        shape.enabled = true;
        if (r.upwardCone)
        {
            shape.shapeType = ParticleSystemShapeType.Cone;
            shape.angle = 35f;
            shape.radius = r.radius;
            go.transform.localRotation = Quaternion.Euler(-90f, 0f, 0f);
        }
        else
        {
            shape.shapeType = ParticleSystemShapeType.Sphere;
            shape.radius = r.radius;
        }

        ParticleSystem.LimitVelocityOverLifetimeModule limit = ps.limitVelocityOverLifetime;
        limit.enabled = r.trailRate <= 0f;
        limit.limit = 1.5f;
        limit.dampen = 0.12f;

        // Stepped alpha (Fixed gradient): the palette shader turns it into an ordered dither.
        ParticleSystem.ColorOverLifetimeModule col = ps.colorOverLifetime;
        col.enabled = true;
        var gradient = new Gradient { mode = GradientMode.Fixed };
        gradient.SetKeys(
            new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
            new[]
            {
                new GradientAlphaKey(1f, 0.55f), new GradientAlphaKey(0.66f, 0.72f),
                new GradientAlphaKey(0.33f, 0.88f), new GradientAlphaKey(0f, 1f)
            });
        col.color = new ParticleSystem.MinMaxGradient(gradient);

        ParticleSystem.TextureSheetAnimationModule sheetAnim = ps.textureSheetAnimation;
        sheetAnim.enabled = true;
        sheetAnim.mode = ParticleSystemAnimationMode.Grid;
        sheetAnim.numTilesX = sheet.frames;
        sheetAnim.numTilesY = 1;
        sheetAnim.animation = ParticleSystemAnimationType.WholeSheet;
        if (r.randomFrame)
        {
            // two constants: each particle keeps one random tile for its whole life
            sheetAnim.frameOverTime = new ParticleSystem.MinMaxCurve(0f, 0.999f);
            sheetAnim.startFrame = 0f;
        }
        else
        {
            sheetAnim.frameOverTime = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.Linear(0f, 0f, 1f, 1f));
            sheetAnim.startFrame = 0f;
            sheetAnim.cycleCount = 1;
        }

        var psr = go.GetComponent<ParticleSystemRenderer>();
        psr.renderMode = ParticleSystemRenderMode.Billboard;
        psr.alignment = ParticleSystemRenderSpace.View;
        psr.sharedMaterial = material;
        psr.shadowCastingMode = ShadowCastingMode.Off;
        psr.receiveShadows = false;
        psr.lightProbeUsage = LightProbeUsage.Off;
        psr.reflectionProbeUsage = ReflectionProbeUsage.Off;
        psr.minParticleSize = 0f;
        psr.maxParticleSize = 1f;
        psr.sortingFudge = -1f;
    }

    // ------------------------------------------------------------------ legacy prefabs (GUIDs kept)

    private static void RebuildLegacyPrefabs()
    {
        foreach (Strip strip in LoadStrips().Where(s => s.source != null && s.source.StartsWith("prefab:", StringComparison.Ordinal)))
        {
            string prefabName = strip.source.Substring("prefab:".Length);
            string path = $"{LegacyPrefabDir}/{prefabName}.prefab";
            if (AssetDatabase.LoadAssetAtPath<GameObject>(path) == null)
            {
                Log("MISSING legacy prefab " + path);
                continue;
            }

            // A legacy impact gets its type's pixel particles; casts, slashes and bolts stay sprite-only.
            string typeTag = strip.id.EndsWith("_legacy_impact", StringComparison.Ordinal)
                ? strip.id.Substring(4, strip.id.IndexOf("_legacy", StringComparison.Ordinal) - 4)
                : null;
            var asImpact = new Strip
            {
                id = strip.id, path = strip.path, folder = strip.folder, cellW = strip.cellW, cellH = strip.cellH,
                frames = strip.frames, fps = strip.fps, loop = false, sequence = strip.sequence, source = strip.source,
                kind = typeTag != null ? "impact" : strip.id == "vfx_sig_flame_charge" ? "projectile" : "legacy",
                tag = typeTag ?? (strip.id == "vfx_sig_flame_charge" ? "burned" : ""),
            };
            BuildPrefab(asImpact, path);
        }
    }

    // ------------------------------------------------------------------ post-FX cues

    private static Color Hex(string hex)
    {
        ColorUtility.TryParseHtmlString("#" + hex, out Color c);
        return c;
    }

    private static void AuthorPostFx()
    {
        EnsureFolder(PostFxDir);
        foreach (string type in TypeKeys)
        {
            string label = char.ToUpperInvariant(type[0]) + type.Substring(1);
            string profilePath = $"{PostFxDir}/CombatFX_Hit_{label}.asset";
            string cuePath = $"{PostFxDir}/PostFxCue_Hit_{label}.asset";
            var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(profilePath);
            if (profile == null)
            {
                profile = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(profile, profilePath);
            }

            foreach (VolumeComponent existing in profile.components.ToList())
            {
                profile.components.Remove(existing);
                UnityEngine.Object.DestroyImmediate(existing, true);
            }

            (string dark, string light) tones = TypeTones[type];
            var vignette = profile.Add<Vignette>(true);
            vignette.color.Override(Hex(tones.dark));
            vignette.intensity.Override(0.34f);
            vignette.smoothness.Override(0.45f);
            var bloom = profile.Add<Bloom>(true);
            bloom.threshold.Override(0.9f);
            bloom.intensity.Override(0.35f);
            bloom.scatter.Override(0.55f);
            bloom.tint.Override(Hex(tones.light));
            var chroma = profile.Add<ChromaticAberration>(true);
            chroma.intensity.Override(type == "glitched" ? 0.6f : 0.12f);
            foreach (VolumeComponent component in profile.components)
            {
                component.name = component.GetType().Name;
                component.hideFlags = HideFlags.HideInInspector | HideFlags.HideInHierarchy;
                AssetDatabase.AddObjectToAsset(component, profile);
            }

            EditorUtility.SetDirty(profile);
            AssetDatabase.SaveAssetIfDirty(profile);

            var cue = AssetDatabase.LoadAssetAtPath<CombatPostFxCueSO>(cuePath);
            if (cue == null)
            {
                cue = ScriptableObject.CreateInstance<CombatPostFxCueSO>();
                AssetDatabase.CreateAsset(cue, cuePath);
            }

            cue.profile = profile;
            cue.peakWeight = 0.7f;
            cue.fadeInSeconds = 0.03f;
            cue.holdSeconds = 0.1f;
            cue.fadeOutSeconds = 0.3f;
            EditorUtility.SetDirty(cue);
            AssetDatabase.SaveAssetIfDirty(cue);
            Log("post fx " + cuePath);
        }
    }

    private static CombatPostFxCueSO HitCue(string type)
    {
        string label = char.ToUpperInvariant(type[0]) + type.Substring(1);
        return AssetDatabase.LoadAssetAtPath<CombatPostFxCueSO>($"{PostFxDir}/PostFxCue_Hit_{label}.asset");
    }

    // ------------------------------------------------------------------ library recipe

    private static GameObject Prefab(string id)
    {
        if (id.StartsWith("Assets/", StringComparison.Ordinal))
            return AssetDatabase.LoadAssetAtPath<GameObject>(id);
        Strip strip = FindStrip(LoadStripsCached(), id);
        string path = PrefabPathFor(strip);
        var go = AssetDatabase.LoadAssetAtPath<GameObject>(path);
        if (go == null)
            throw new Exception("prefab missing (run Prefabs): " + path);
        return go;
    }

    private static List<Strip> _stripCache;

    private static List<Strip> LoadStripsCached() => _stripCache ??= LoadStrips();

    private static string TypeKey(ChainlingType type) => type == ChainlingType.None ? "none" : type.ToString().ToLowerInvariant();

    private static string Group(string typeKey) => typeKey == "none" ? "shared" : typeKey;

    private static CombatVFXLibrary.VFXPhaseConfig Phase(
        string prefabId,
        CombatVFXLibrary.VFXAnchor anchor,
        CombatVFXLibrary.VFXAttachPolicy attach,
        Vector3 offset,
        float scale = 1f,
        CombatPostFxCueSO cue = null)
    {
        var config = new CombatVFXLibrary.VFXPhaseConfig
        {
            enabled = true,
            vfxPrefab = Prefab(prefabId),
            anchor = anchor,
            attachPolicy = attach,
            spawnDelay = 0f,
            scaleMultiplier = scale,
            phaseScaleCurve = AnimationCurve.Linear(0f, 1f, 1f, 1f),
            spawnOffset = offset,
            cameraDepthOffset = 0.35f,
            sortingOrderOffset = 100,
            persistent = false,
            postFxCue = cue,
            travel = new CombatVFXLibrary.VFXTravelConfig(),
        };
        config.EnsureDefaults();
        return config;
    }

    private static CombatVFXLibrary.VFXPhaseConfig Off()
    {
        var config = new CombatVFXLibrary.VFXPhaseConfig { enabled = false };
        config.EnsureDefaults();
        return config;
    }

    private static readonly Vector3 BodyOffset = new Vector3(0f, 2f, 0f);
    private static readonly Vector3 AuraOffset = new Vector3(0f, 1.4f, 0f);

    private static CombatVFXLibrary.VFXPhaseConfig ImpactPhase(string id, float scale = 1f, CombatPostFxCueSO cue = null) =>
        Phase(id, CombatVFXLibrary.VFXAnchor.TargetImpact, CombatVFXLibrary.VFXAttachPolicy.World, BodyOffset, scale, cue);

    private static CombatVFXLibrary.VFXPhaseConfig CastPhase(string id, bool ranged, float scale = 1f) =>
        Phase(id,
            ranged ? CombatVFXLibrary.VFXAnchor.AttackerProjectileOrigin : CombatVFXLibrary.VFXAnchor.AttackerCameraFocus,
            CombatVFXLibrary.VFXAttachPolicy.AttachToAttacker, BodyOffset, scale);

    // Effects drawn around the body centre rather than rising from a ground ring.
    private static readonly HashSet<string> BodyCentredEffects = new HashSet<string>(StringComparer.Ordinal)
    {
        "vfx_role_swap", "vfx_role_armor", "vfx_role_apdrain", "vfx_sig_bot_swarm", "vfx_sig_dice",
    };

    /// <summary>Offset that puts a ground-ring effect's ring at the Chainling's feet: tall 64 x 96
    /// canvases (auras, heal, buff, debuff...) need 3.1 above the anchor, 64 px ones 1.4; body-centred
    /// effects sit on the body centre (2.0), like impacts.</summary>
    private static Vector3 GroundedOffset(string id)
    {
        if (BodyCentredEffects.Contains(id))
            return new Vector3(0f, 2f, 0f);
        if (id.StartsWith("Assets/", StringComparison.Ordinal))
            return AuraOffset;
        Strip strip = FindStrip(LoadStripsCached(), id);
        return strip.cellH >= 96 ? new Vector3(0f, 3.1f, 0f) : AuraOffset;
    }

    private static CombatVFXLibrary.VFXPhaseConfig AuraCastPhase(string id) =>
        Phase(id, CombatVFXLibrary.VFXAnchor.AttackerCameraFocus, CombatVFXLibrary.VFXAttachPolicy.AttachToAttacker,
            GroundedOffset(id));

    private static CombatVFXLibrary.VFXPhaseConfig StrikePhase(string id, float scale = 1f) =>
        Phase(id, CombatVFXLibrary.VFXAnchor.TargetImpact, CombatVFXLibrary.VFXAttachPolicy.World,
            new Vector3(-1.5f, 2f, 0f), scale);

    private static CombatVFXLibrary.VFXPhaseConfig ProjectilePhase(string id, float seconds, float arc)
    {
        CombatVFXLibrary.VFXPhaseConfig config = Phase(id, CombatVFXLibrary.VFXAnchor.AttackerProjectileOrigin,
            CombatVFXLibrary.VFXAttachPolicy.World, BodyOffset);
        config.travel.enabled = true;
        config.travel.start.anchor = CombatVFXLibrary.VFXAnchor.AttackerProjectileOrigin;
        config.travel.start.offset = new Vector3(1f, 0f, 0f);
        config.travel.end.anchor = CombatVFXLibrary.VFXAnchor.TargetImpact;
        config.travel.end.offset = Vector3.zero;
        config.travel.durationSource = CombatVFXLibrary.VFXTravelDurationSource.ExplicitSeconds;
        config.travel.explicitDurationSeconds = seconds;
        config.travel.spriteTimingMode = CombatVFXLibrary.VFXTravelSpriteTimingMode.PreservePrefabFps;
        config.travel.worldYArc = arc;
        config.travel.travelProgressCurve = AnimationCurve.Linear(0f, 0f, 1f, 1f);
        return config;
    }

    private static CombatVFXLibrary.VFXPhaseConfig RecipientPhase(string id, bool barrierAnchor = false) =>
        Phase(id, barrierAnchor ? CombatVFXLibrary.VFXAnchor.TargetBarrier : CombatVFXLibrary.VFXAnchor.TargetImpact,
            CombatVFXLibrary.VFXAttachPolicy.World, GroundedOffset(id));

    /// <summary>A Mythic signature at the target (or recipient), not travelling: the canvas is centred on it and lifted
    /// so the art's ground row (MythicGroundPad px above the bottom edge) meets its feet.</summary>
    private static CombatVFXLibrary.VFXPhaseConfig MythicPhase(string id, CombatPostFxCueSO cue)
    {
        Strip strip = FindStrip(LoadStripsCached(), id);
        var library = AssetDatabase.LoadAssetAtPath<CombatVFXLibrary>(LibraryPath);
        float worldScale = library != null ? library.WorldScaleMultiplier : 1.2f;
        var offset = new Vector3(0f, (strip.cellH * 0.5f - MythicGroundPad) * UnitsPerPixel * worldScale, 0f);
        return Phase(id, CombatVFXLibrary.VFXAnchor.TargetImpact, CombatVFXLibrary.VFXAttachPolicy.World, offset, 1f, cue);
    }

    private static CombatVFXLibrary.VFXEntry NewEntry(string moveId)
    {
        return new CombatVFXLibrary.VFXEntry
        {
            moveDefinitionId = moveId,
            isCategoryFallback = false,
            suppressPhaseFill = false,
            impactDelay = -1f,
            castVfx = Off(),
            strikeVfx = Off(),
            projectileVfx = Off(),
            impactVfx = Off(),
        };
    }

    /// <summary>Whole-word match against the display name and the move id's words ("Fork Spray" is not a ray).</summary>
    private static bool NameHas(MoveDefinitionSO move, params string[] words)
    {
        var tokens = new HashSet<string>(
            ((move.displayName ?? "") + " " + (move.moveId ?? "").Replace('_', ' '))
                .ToLowerInvariant()
                .Split(new[] { ' ', '-' }, StringSplitOptions.RemoveEmptyEntries));
        return words.Any(w => tokens.Contains(w));
    }

    private static bool HasTag(MoveDefinitionSO move, string tag) =>
        move.tags != null && move.tags.Any(t => string.Equals(t, tag, StringComparison.OrdinalIgnoreCase));

    private static bool HasEffect(MoveDefinitionSO move, params UtilityEffectType[] types) =>
        move.utilityEffects != null && move.utilityEffects.Any(e => e != null && types.Contains(e.effectType));

    /// <summary>The recipe: type sets the palette and motif, intent (heavy, multi-hit, AoE, priority,
    /// beam, role) picks the variant. Returns the entry and a one-line description for the report.</summary>
    private static CombatVFXLibrary.VFXEntry Recipe(MoveDefinitionSO move, out string note)
    {
        string t = TypeKey(move.baseType);
        string g = Group(t);
        var entry = NewEntry(move.moveId);
        bool damage = move.category == MoveCategory.DamagingMelee || move.category == MoveCategory.DamagingRanged;
        bool ranged = move.category == MoveCategory.DamagingRanged;
        bool multi = move.hitCountMax > 1;
        bool aoe = move.targeting == MoveTargeting.AllEnemies;
        bool heavy = damage && !multi && (move.power >= 50 || move.rarity >= RarityTier.Legendary);
        bool priority = HasTag(move, "PRIO") || HasTag(move, "PRIOR");
        var notes = new List<string> { t };

        if (damage)
        {
            string impactId = multi ? $"vfx_{g}_impact_multi" : heavy ? $"vfx_{g}_impact_heavy" : $"vfx_{g}_impact";
            if (aoe && !heavy && !multi && ClassicImpactPrefab.TryGetValue(t, out string classic))
            {
                impactId = classic;
                notes.Add("aoe-classic");
            }

            entry.impactVfx = ImpactPhase(impactId, 1f, heavy ? HitCue(t) : null);
            if (impactId.StartsWith("Assets/", StringComparison.Ordinal))
                entry.impactVfx.spawnOffset = new Vector3(0f, 3f, 0f); // legacy art bursts up from the bottom of its canvas
            notes.Add(multi ? "multi" : heavy ? "heavy+postfx" : "impact");

            if (ranged)
            {
                bool beam = NameHas(move, "ray", "beam", "rail", "snipe", "laser");
                bool lob = t == "gas" || t == "meme" || NameHas(move, "lob", "toss", "bomb");
                string projectile = beam ? "vfx_sig_rail" : $"vfx_{g}_projectile";
                float seconds = beam ? 0.2f : lob ? 0.42f : 0.3f;
                float arc = beam ? 0f : lob ? 2.2f : 0.35f;
                entry.castVfx = CastPhase($"vfx_{g}_cast", ranged: true);
                entry.projectileVfx = ProjectilePhase(projectile, seconds, arc);
                notes.Add(beam ? "beam" : lob ? "lob" : "shot");
            }
            else
            {
                string strike = $"vfx_{g}_strike";
                if (t == "none")
                {
                    if (NameHas(move, "slam", "check", "crash", "knuckle", "pummel", "rush", "bash", "blow"))
                        strike = "vfx_shared_strike_blunt";
                    else if (NameHas(move, "thrust", "point", "lunge", "pierce"))
                        strike = "vfx_shared_strike_pierce";
                }

                entry.strikeVfx = StrikePhase(strike, multi ? 0.85f : 1f);
                if (priority)
                {
                    entry.castVfx = CastPhase("vfx_shared_dash", ranged: false);
                    notes.Add("priority-dash");
                }
                else if (heavy)
                {
                    entry.castVfx = CastPhase($"vfx_{g}_cast", ranged: false);
                    notes.Add("windup");
                }

                notes.Add(strike.Substring(4));
            }
        }
        else
        {
            MoveVfxRole role = MoveVfxRoleClassifier.Classify(move);
            string roleId;
            bool barrierAnchor = false;
            switch (role)
            {
                case MoveVfxRole.Heal: roleId = "vfx_role_heal"; break;
                case MoveVfxRole.Debuff: roleId = "vfx_role_debuff"; break;
                case MoveVfxRole.Wall: roleId = "vfx_role_wall"; barrierAnchor = true; break;
                case MoveVfxRole.Barrier: roleId = "vfx_role_barrier"; break;
                case MoveVfxRole.Armor: roleId = "vfx_role_armor"; break;
                case MoveVfxRole.ApGain: roleId = "vfx_role_apgain"; break;
                case MoveVfxRole.ApDrain: roleId = "vfx_role_apdrain"; break;
                case MoveVfxRole.Swap: roleId = "vfx_role_swap"; break;
                default: roleId = "vfx_role_buff"; break;
            }

            if (role == MoveVfxRole.Buff && HasEffect(move, UtilityEffectType.Cleanse) &&
                (move.stageChanges == null || move.stageChanges.Count == 0))
                roleId = "vfx_role_cleanse";

            // Self-heal that targets a foe (e.g. Crystal Extraction): the foe's beat is a drain, not a heal.
            bool foeTarget = move.targeting == MoveTargeting.SingleEnemy || move.targeting == MoveTargeting.AllEnemies ||
                             move.targeting == MoveTargeting.RandomEnemy;
            if (foeTarget && role == MoveVfxRole.Heal)
                roleId = "vfx_role_apdrain";

            entry.castVfx = AuraCastPhase($"vfx_{g}_aura");
            entry.impactVfx = RecipientPhase(roleId, barrierAnchor);
            notes.Add(role.ToString().ToLowerInvariant());
            notes.Add(roleId.Substring(4));
        }

        ApplySignature(move, entry, notes);
        note = string.Join(" ", notes);
        return entry;
    }

    private static void ApplySignature(MoveDefinitionSO move, CombatVFXLibrary.VFXEntry entry, List<string> notes)
    {
        if (MythicSignatures.TryGetValue(move.moveId, out var mythic))
        {
            CombatVFXLibrary.VFXPhaseConfig phase = MythicPhase(mythic.strip, mythic.cue != null ? HitCue(mythic.cue) : null);
            switch (mythic.slot)
            {
                case MythicSlot.Strike:
                    entry.strikeVfx = phase;
                    entry.impactDelay = mythic.hitSeconds;
                    break;
                case MythicSlot.Projectile:
                    entry.projectileVfx = phase;
                    entry.impactDelay = mythic.hitSeconds;
                    break;
                default:
                    entry.impactVfx = phase;
                    break;
            }

            notes.Add("mythic-signature");
            return;
        }

        switch (move.moveId)
        {
            case "cryo_ray":
                entry.projectileVfx = ProjectilePhase("vfx_sig_cryo_ray", 0.22f, 0f);
                break;
            case "overdraw_snipe":
            case "baseline_snipe":
                entry.projectileVfx = ProjectilePhase("vfx_sig_rail", 0.18f, 0f);
                break;
            case "hammer_sync":
                entry.strikeVfx = StrikePhase("vfx_sig_hammer");
                entry.strikeVfx.spawnOffset = new Vector3(0f, 2.6f, 0f);
                break;
            case "fork_split":
                entry.impactVfx = ImpactPhase("vfx_sig_fork_storm", 1f, HitCue("forked"));
                entry.impactVfx.spawnOffset = new Vector3(0f, 3f, 0f);
                break;
            case "shard_scatter":
                entry.impactVfx = ImpactPhase("vfx_sig_shard_rain");
                entry.impactVfx.spawnOffset = new Vector3(0f, 3f, 0f);
                break;
            case "civet_beam":
                entry.projectileVfx = ProjectilePhase("vfx_sig_bean_beam", 0.3f, 0.2f);
                break;
            case "bean_sip":
                entry.castVfx = AuraCastPhase("vfx_sig_bean_sip");
                break;
            case "dice_roll":
                entry.castVfx = AuraCastPhase("vfx_sig_dice");
                break;
            case "bot_swarm":
                entry.impactVfx = RecipientPhase("vfx_sig_bot_swarm");
                break;
            default:
                return;
        }

        notes.Add("signature");
    }

    private static List<MoveDefinitionSO> LoadMoves()
    {
        return AssetDatabase.FindAssets("t:MoveDefinitionSO", new[] { MovesDir })
            .Select(guid => AssetDatabase.LoadAssetAtPath<MoveDefinitionSO>(AssetDatabase.GUIDToAssetPath(guid)))
            .Where(m => m != null && !string.IsNullOrEmpty(m.moveId))
            .GroupBy(m => m.moveId)
            .Select(g => g.First())
            .OrderBy(m => m.moveId, StringComparer.Ordinal)
            .ToList();
    }

    private static void FillLibrary()
    {
        var library = AssetDatabase.LoadAssetAtPath<CombatVFXLibrary>(LibraryPath);
        FieldInfo field = typeof(CombatVFXLibrary).GetField("entries", BindingFlags.NonPublic | BindingFlags.Instance);
        var current = (CombatVFXLibrary.VFXEntry[])field.GetValue(library) ?? Array.Empty<CombatVFXLibrary.VFXEntry>();
        var kept = current.Where(e => e != null && (e.isCategoryFallback || HandTunedEntries.Contains(e.moveDefinitionId))).ToList();
        var result = new List<CombatVFXLibrary.VFXEntry>(kept);
        int added = 0;
        foreach (MoveDefinitionSO move in LoadMoves())
        {
            if (move.category == MoveCategory.Passive || HandTunedEntries.Contains(move.moveId))
                continue;
            CombatVFXLibrary.VFXEntry entry = Recipe(move, out string note);
            result.Add(entry);
            added++;
            Log($"{move.moveId,-26} {note}");
        }

        field.SetValue(library, result.ToArray());
        EditorUtility.SetDirty(library);
        AssetDatabase.SaveAssetIfDirty(library);
        Log($"library: kept {kept.Count} hand-tuned, wrote {added} recipe entries");
    }

    /// <summary>Rebuilds only the given moves' recipe entries in place; every other entry is left as it is.</summary>
    private static void FillLibraryFor(ICollection<string> moveIds)
    {
        var library = AssetDatabase.LoadAssetAtPath<CombatVFXLibrary>(LibraryPath);
        FieldInfo field = typeof(CombatVFXLibrary).GetField("entries", BindingFlags.NonPublic | BindingFlags.Instance);
        List<CombatVFXLibrary.VFXEntry> entries =
            ((CombatVFXLibrary.VFXEntry[])field.GetValue(library) ?? Array.Empty<CombatVFXLibrary.VFXEntry>()).ToList();
        int replaced = 0, added = 0;
        foreach (MoveDefinitionSO move in LoadMoves().Where(m => moveIds.Contains(m.moveId)))
        {
            if (move.category == MoveCategory.Passive || HandTunedEntries.Contains(move.moveId))
                continue;
            CombatVFXLibrary.VFXEntry entry = Recipe(move, out string note);
            int index = entries.FindIndex(e => e != null && !e.isCategoryFallback && e.moveDefinitionId == move.moveId);
            if (index >= 0)
            {
                entries[index] = entry;
                replaced++;
            }
            else
            {
                entries.Add(entry);
                added++;
            }

            Log($"{move.moveId,-26} {note}");
        }

        field.SetValue(library, entries.ToArray());
        EditorUtility.SetDirty(library);
        AssetDatabase.SaveAssetIfDirty(library);
        Log($"library: replaced {replaced}, added {added}");
    }

    // ------------------------------------------------------------------ fallbacks

    private static void FillFallbacks()
    {
        var fallbacks = AssetDatabase.LoadAssetAtPath<CombatVFXFallbacks>(FallbacksPath);
        fallbacks.NormalizeTypedRows();
        foreach (ChainlingType type in Enum.GetValues(typeof(ChainlingType)))
        {
            if (type == ChainlingType.None)
                continue; // the typeless rows are hand-authored (QuickLunge / QuickJab / ImpactBurst + sounds)
            string t = TypeKey(type);
            var melee = NewEntry(null);
            melee.strikeVfx = StrikePhase($"vfx_{t}_strike");
            melee.impactVfx = ImpactPhase($"vfx_{t}_impact");
            fallbacks.SetTyped(type, MoveCategory.DamagingMelee, melee);

            var ranged = NewEntry(null);
            ranged.castVfx = CastPhase($"vfx_{t}_cast", ranged: true);
            ranged.projectileVfx = ProjectilePhase($"vfx_{t}_projectile", t == "gas" || t == "meme" ? 0.42f : 0.3f,
                t == "gas" || t == "meme" ? 2.2f : 0.35f);
            ranged.impactVfx = ImpactPhase($"vfx_{t}_impact");
            fallbacks.SetTyped(type, MoveCategory.DamagingRanged, ranged);
            Log("typed " + t);
        }

        void Role(MoveVfxRole role, string id, bool barrier = false)
        {
            var e = NewEntry(null);
            e.castVfx = AuraCastPhase("vfx_shared_aura");
            e.impactVfx = RecipientPhase(id, barrier);
            fallbacks.SetRole(role, e);
            Log("role " + role + " -> " + id);
        }

        Role(MoveVfxRole.Heal, "vfx_role_heal");
        Role(MoveVfxRole.Buff, "vfx_role_buff");
        Role(MoveVfxRole.Debuff, "vfx_role_debuff");
        Role(MoveVfxRole.Wall, "vfx_role_wall", barrier: true);
        Role(MoveVfxRole.Barrier, "vfx_role_barrier");
        Role(MoveVfxRole.Armor, "vfx_role_armor");
        Role(MoveVfxRole.ApGain, "vfx_role_apgain");
        Role(MoveVfxRole.ApDrain, "vfx_role_apdrain");
        Role(MoveVfxRole.Swap, "vfx_role_swap");

        var globalMelee = NewEntry(null);
        globalMelee.strikeVfx = StrikePhase("vfx_shared_strike");
        globalMelee.impactVfx = ImpactPhase("vfx_shared_impact");
        fallbacks.SetGlobal(MoveCategory.DamagingMelee, globalMelee);
        var globalRanged = NewEntry(null);
        globalRanged.castVfx = CastPhase("vfx_shared_cast", ranged: true);
        globalRanged.projectileVfx = ProjectilePhase("vfx_shared_projectile", 0.3f, 0.35f);
        globalRanged.impactVfx = ImpactPhase("vfx_shared_impact");
        fallbacks.SetGlobal(MoveCategory.DamagingRanged, globalRanged);
        var globalUtility = NewEntry(null);
        globalUtility.castVfx = AuraCastPhase("vfx_shared_aura");
        globalUtility.impactVfx = RecipientPhase("vfx_role_utility");
        fallbacks.SetGlobal(MoveCategory.StatusUtility, globalUtility);
        Log("globals filled");

        fallbacks.MarkChanged();
        var warnings = new List<string>();
        fallbacks.CollectValidationWarnings(warnings);
        foreach (string w in warnings)
            Log("WARN " + w);
        EditorUtility.SetDirty(fallbacks);
        AssetDatabase.SaveAssetIfDirty(fallbacks);
    }

    // ------------------------------------------------------------------ report

    private static void WriteReport()
    {
        var library = AssetDatabase.LoadAssetAtPath<CombatVFXLibrary>(LibraryPath);
        int none = 0;
        int total = 0;
        var tiers = new Dictionary<VfxResolveTier, int>();
        foreach (MoveDefinitionSO move in LoadMoves())
        {
            if (move.category == MoveCategory.Passive)
                continue;
            total++;
            VfxResolution r = CombatVfxResolver.Resolve(VfxMoveKey.From(move), library.Entries, library.Fallbacks);
            tiers[r.tier] = tiers.TryGetValue(r.tier, out int n) ? n + 1 : 1;
            if (r.tier == VfxResolveTier.None || r.PhaseTier(CombatVFXLibrary.VFXPhase.Impact) == VfxResolveTier.None &&
                r.PhaseTier(CombatVFXLibrary.VFXPhase.Cast) == VfxResolveTier.None)
            {
                none++;
                Log("NO VFX " + move.moveId);
            }
        }

        Log($"moves {total}, without VFX {none}; tiers: " +
            string.Join(", ", tiers.Select(kv => kv.Key + "=" + kv.Value)));
        Log("library entries: " + library.Entries.Count);
    }
}
