using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using Chainbound.Combat;
using UnityEditor;
using UnityEngine;

/// <summary>
/// Authors the battle cinematics data. Run after any VFX prefab or library rebuild:
///   unity command run_script --file AgentScripts/AuthorCombatCinematics.cs --entry AuthorCombatCinematics.All
/// Entries:
///   Profile - creates or updates Assets/Data/Combat/VFX/Cinematics/CombatCinematicsProfile.asset (screen, dim and
///             victory-ray shaders, the pixel particle sheets and their palette materials, the overlay textures) and
///             assigns it to CombatVFXLibrary.
///   Entries - fixes the hand-tuned library entries: Cipher Shot, Pulse Shot and Flame Charge projectiles fly at body
///             height and land their tip on the target (no centre offsets any more); Quick Jab's strike sits in front
///             of its target like every other strike.
///   Leads   - measures every projectile strip's tip from its PNG and writes CombatMoveVFX.travelLeadPixels.
/// Saves only the assets it changes (SaveAssetIfDirty), never AssetDatabase.SaveAssets.
/// </summary>
public static class AuthorCombatCinematics
{
    private const string LibraryPath = "Assets/Data/Combat/VFX/Registry/CombatVFXLibrary.asset";
    private const string ProfileDir = "Assets/Data/Combat/VFX/Cinematics";
    private const string ProfilePath = ProfileDir + "/CombatCinematicsProfile.asset";
    private const string ParticleMaterialDir = "Assets/Data/Combat/VFX/PixelBattle/Materials/Particles";
    private const string ParticleTextureDir = "Assets/Sprites/Combat/VFX/Particles";
    private const string IntroProfilePath = "Assets/Data/Combat/IntroPresentation/BattleIntroVfx_Standard.asset";

    /// <summary>Body height of every typed projectile and impact (the impact VFX use spawnOffset Y 2).</summary>
    private const float ProjectileHeight = 2.5f;
    private const float FrontDepth = 0.35f;

    public static string All()
    {
        var sb = new StringBuilder();
        sb.AppendLine(Profile());
        sb.AppendLine(Entries());
        sb.AppendLine(Leads());
        File.WriteAllText("Temp/author_combat_cinematics.txt", sb.ToString());
        return sb.ToString();
    }

    /// <summary>Resets every tuning value of the profile asset to the code defaults, then re-assigns its assets.</summary>
    public static string ProfileFromDefaults()
    {
        var profile = AssetDatabase.LoadAssetAtPath<CombatCinematicsProfileSO>(ProfilePath);
        if (profile != null)
        {
            var fresh = ScriptableObject.CreateInstance<CombatCinematicsProfileSO>();
            EditorUtility.CopySerialized(fresh, profile);
            UnityEngine.Object.DestroyImmediate(fresh);
            profile.name = Path.GetFileNameWithoutExtension(ProfilePath); // CopySerialized also copies the empty name
            EditorUtility.SetDirty(profile);
        }

        return "tuning reset to defaults\n" + Profile();
    }

    public static string Profile()
    {
        if (!AssetDatabase.IsValidFolder(ProfileDir))
            AssetDatabase.CreateFolder("Assets/Data/Combat/VFX", "Cinematics");

        var profile = AssetDatabase.LoadAssetAtPath<CombatCinematicsProfileSO>(ProfilePath);
        bool created = profile == null;
        if (created)
        {
            profile = ScriptableObject.CreateInstance<CombatCinematicsProfileSO>();
            AssetDatabase.CreateAsset(profile, ProfilePath);
        }

        var log = new StringBuilder(created ? "profile created\n" : "profile updated\n");
        profile.screenFxShader = Shader.Find("Hidden/Chainbound/CombatScreenFx");
        profile.backgroundDimShader = Shader.Find("Hidden/Chainbound/CombatBackgroundDim");
        profile.victoryRaysShader = Shader.Find("Hidden/Chainbound/UI/VictoryRays");
        log.AppendLine($"shaders: screen={profile.screenFxShader != null} dim={profile.backgroundDimShader != null} rays={profile.victoryRaysShader != null}");

        (string tag, float gravity, float drag)[] specs =
        {
            ("sparks", 1.6f, 0.12f), ("embers", 0.5f, 0.06f), ("dust", -0.05f, 0.2f), ("glints", 0f, 0.05f),
            ("shards", 2.2f, 0.05f), ("bits", 1.2f, 0.08f), ("snow", 0.35f, 0.1f), ("bubbles", -0.35f, 0.1f),
            ("coins", 2.4f, 0.02f), ("confetti", 0.9f, 0.1f),
        };
        var sheets = new List<CombatCinematicsProfileSO.ParticleSheet>();
        foreach (var spec in specs)
        {
            var material = AssetDatabase.LoadAssetAtPath<Material>($"{ParticleMaterialDir}/M_PixelBattle_Particle_{spec.tag}.mat");
            var texture = AssetDatabase.LoadAssetAtPath<Texture2D>($"{ParticleTextureDir}/vfx_particles_{spec.tag}.png");
            if (material == null || texture == null)
            {
                log.AppendLine("missing particle sheet " + spec.tag);
                continue;
            }

            sheets.Add(new CombatCinematicsProfileSO.ParticleSheet
            {
                tag = spec.tag,
                material = material,
                tiles = Mathf.Max(1, texture.width / Mathf.Max(1, texture.height)),
                gravity = spec.gravity,
                drag = spec.drag,
            });
        }

        profile.particleSheets = sheets.ToArray();
        // The VICTORY banner sweeps with the encounter banner's glint frames, at the encounter banner's speed.
        var intro = AssetDatabase.LoadAssetAtPath<BattleIntroVfxProfileSO>(IntroProfilePath);
        if (intro != null && intro.bannerGlintFrames != null && intro.bannerGlintFrames.Count > 0)
        {
            profile.victoryGlintFrames = intro.bannerGlintFrames.ToArray();
            profile.victory.glintFps = intro.bannerGlintFps;
        }
        profile.glintsTexture = AssetDatabase.LoadAssetAtPath<Texture2D>($"{ParticleTextureDir}/vfx_particles_glints.png");
        log.AppendLine($"particle sheets: {sheets.Count}; victory glint frames={profile.victoryGlintFrames.Length} glints={profile.glintsTexture != null}");
        EditorUtility.SetDirty(profile);
        AssetDatabase.SaveAssetIfDirty(profile);

        var library = AssetDatabase.LoadAssetAtPath<CombatVFXLibrary>(LibraryPath);
        if (library == null)
            return log.Append("no library at " + LibraryPath).ToString();

        var so = new SerializedObject(library);
        SerializedProperty cinematics = so.FindProperty("cinematics");
        if (cinematics == null)
            return log.Append("library has no 'cinematics' field (recompile first)").ToString();
        cinematics.objectReferenceValue = profile;
        so.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(library);
        AssetDatabase.SaveAssetIfDirty(library);
        log.AppendLine("library -> " + ProfilePath);
        return log.ToString();
    }

    public static string Entries()
    {
        var library = AssetDatabase.LoadAssetAtPath<CombatVFXLibrary>(LibraryPath);
        if (library == null)
            return "no library";

        var log = new StringBuilder();
        var so = new SerializedObject(library);
        SerializedProperty entries = so.FindProperty("entries");

        // Projectiles land their tip on the target (CombatMoveVFX.travelLeadPixels), so the old centre offsets go.
        foreach (string id in new[] { "cipher_shot", "baseline_shot", "flame_charge" })
        {
            SerializedProperty phase = FindPhase(entries, id, "projectileVfx");
            if (phase == null)
            {
                log.AppendLine(id + ": no projectile phase");
                continue;
            }

            phase.FindPropertyRelative("spawnOffset").vector3Value = new Vector3(0f, ProjectileHeight, 0f);
            phase.FindPropertyRelative("travel.start.offset").vector3Value = Vector3.zero;
            phase.FindPropertyRelative("travel.end.offset").vector3Value = Vector3.zero;
            log.AppendLine($"{id}: projectile spawnOffset (0, {ProjectileHeight}, 0), travel offsets cleared");
        }

        // Quick Jab's strike was the only phase at the target's own depth, so the target's sprite hid it.
        SerializedProperty jab = FindPhase(entries, "baseline_jab", "strikeVfx");
        if (jab != null)
        {
            jab.FindPropertyRelative("cameraDepthOffset").floatValue = FrontDepth;
            jab.FindPropertyRelative("sortingOrderOffset").intValue = 100;
            // It travelled from 4 units behind the user's back; start it at the user instead.
            jab.FindPropertyRelative("travel.start.offset").vector3Value = Vector3.zero;
            log.AppendLine($"baseline_jab: strike cameraDepthOffset {FrontDepth}, sorting +100, travel starts at the user");
        }

        so.ApplyModifiedPropertiesWithoutUndo();
        EditorUtility.SetDirty(library);
        AssetDatabase.SaveAssetIfDirty(library);
        return log.ToString();
    }

    public static string Leads()
    {
        var library = AssetDatabase.LoadAssetAtPath<CombatVFXLibrary>(LibraryPath);
        if (library == null)
            return "no library";

        var log = new StringBuilder();
        var prefabs = new HashSet<GameObject>();
        foreach (CombatVFXLibrary.VFXEntry entry in library.Entries)
        {
            // Only travelling projectiles land a tip; a projectile-phase effect played at the target does not move.
            if (entry != null && entry.projectileVfx != null && entry.projectileVfx.vfxPrefab != null &&
                entry.projectileVfx.travel != null && entry.projectileVfx.travel.enabled)
                prefabs.Add(entry.projectileVfx.vfxPrefab);
        }

        var fallbacks = library.Fallbacks;
        if (fallbacks != null)
        {
            var fso = new SerializedObject(fallbacks);
            SerializedProperty it = fso.GetIterator();
            while (it.NextVisible(true))
            {
                if (it.propertyType == SerializedPropertyType.ObjectReference && it.name == "vfxPrefab" &&
                    it.propertyPath.Contains("projectileVfx") && it.objectReferenceValue is GameObject go)
                    prefabs.Add(go);
            }
        }

        foreach (GameObject prefab in prefabs.OrderBy(p => p.name))
        {
            var vfx = prefab.GetComponent<CombatMoveVFX>();
            if (vfx == null)
                continue;

            var so = new SerializedObject(vfx);
            List<Sprite> frames = ReadFrames(so);
            Vector2Int canvas = vfx.SpriteCanvasSize;
            if (frames.Count == 0 || canvas.x <= 0 || canvas.y <= 0)
            {
                log.AppendLine(prefab.name + ": no frames or canvas, skipped");
                continue;
            }

            if (!TryMeasureLead(frames, canvas, out Vector2 lead, out string detail))
            {
                log.AppendLine(prefab.name + ": " + detail);
                continue;
            }

            so.FindProperty("travelLeadPixels").vector2Value = lead;
            so.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(prefab);
            AssetDatabase.SaveAssetIfDirty(prefab);
            log.AppendLine($"{prefab.name}: lead {lead} ({detail})");
        }

        return log.ToString();
    }

    private static SerializedProperty FindPhase(SerializedProperty entries, string moveId, string phaseName)
    {
        for (int i = 0; i < entries.arraySize; i++)
        {
            SerializedProperty entry = entries.GetArrayElementAtIndex(i);
            if (entry.FindPropertyRelative("moveDefinitionId").stringValue == moveId)
                return entry.FindPropertyRelative(phaseName);
        }

        return null;
    }

    private static List<Sprite> ReadFrames(SerializedObject so)
    {
        var frames = new List<Sprite>();
        SerializedProperty sequence = so.FindProperty("spriteSequence");
        if (sequence == null)
            return frames;

        SerializedProperty it = sequence.Copy();
        SerializedProperty end = sequence.GetEndProperty();
        while (it.NextVisible(true) && !SerializedProperty.EqualContents(it, end))
        {
            if (it.propertyType == SerializedPropertyType.ObjectReference && it.objectReferenceValue is Sprite sprite)
                frames.Add(sprite);
        }

        return frames;
    }

    /// <summary>Median rightmost opaque column across frames and the mean row of those tip pixels, relative to the
    /// canvas centre (x right, y up). A tip row far off-centre (more than 6 px) keeps y at 0.</summary>
    private static bool TryMeasureLead(List<Sprite> frames, Vector2Int canvas, out Vector2 lead, out string detail)
    {
        lead = Vector2.zero;
        string path = AssetDatabase.GetAssetPath(frames[0].texture);
        if (string.IsNullOrEmpty(path) || !File.Exists(path))
        {
            detail = "texture file missing";
            return false;
        }

        var texture = new Texture2D(2, 2, TextureFormat.RGBA32, false);
        try
        {
            if (!texture.LoadImage(File.ReadAllBytes(path)))
            {
                detail = "png load failed";
                return false;
            }

            var heads = new List<int>();
            float rowSum = 0f;
            int rowCount = 0;
            foreach (Sprite frame in frames)
            {
                Rect r = frame.textureRect;
                int x0 = Mathf.RoundToInt(r.x), y0 = Mathf.RoundToInt(r.y);
                int w = Mathf.RoundToInt(r.width), h = Mathf.RoundToInt(r.height);
                int head = -1;
                float rows = 0f;
                int hits = 0;
                for (int x = w - 1; x >= 0 && head < 0; x--)
                {
                    for (int y = 0; y < h; y++)
                    {
                        if (texture.GetPixel(x0 + x, y0 + y).a > 0.5f)
                        {
                            head = x;
                            rows += y;
                            hits++;
                        }
                    }
                }

                if (head < 0)
                    continue;
                heads.Add(head);
                rowSum += rows / hits;
                rowCount++;
            }

            if (heads.Count == 0)
            {
                detail = "empty frames";
                return false;
            }

            heads.Sort();
            int median = heads[heads.Count / 2];
            float leadX = median + 0.5f - canvas.x * 0.5f;
            float leadY = rowCount > 0 ? rowSum / rowCount + 0.5f - canvas.y * 0.5f : 0f;
            if (Mathf.Abs(leadY) > 6f)
                leadY = 0f;
            lead = new Vector2(leadX, Mathf.Round(leadY * 2f) / 2f);
            detail = $"tip column {median} of {canvas.x}, {heads.Count} frames";
            return true;
        }
        finally
        {
            UnityEngine.Object.DestroyImmediate(texture);
        }
    }
}
