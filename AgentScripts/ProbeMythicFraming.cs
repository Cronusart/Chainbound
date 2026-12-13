using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using Chainbound.Combat;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

/// <summary>
/// EditMode framing check for the ten Mythic signatures (combat_vfx/fx_mythic.py). Builds a preview scene (nothing is
/// added to the open scene) with the combat camera's idle pose, a floor at y 0, real species at the front slots
/// (billboard at +0.4 and scale 1.2, as in Combat2Battlefield.prefab) and each move's library phase placed the way
/// Combat2BattlefieldPresenter.SpawnPhaseVfxNow places it: impact anchor (CameraFocus, 1 unit up), spawnOffset,
/// cameraDepthOffset toward the camera, library phase scale, billboarded to the camera. Each prefab is stepped to the
/// frames below and shot.
///
/// Run: unity command run_script --file AgentScripts/ProbeMythicFraming.cs --entry ProbeMythicFraming.&lt;Entry&gt;
/// Entries: A and B (first and last five moves, idle shot, front slots), PunchA and PunchB (fov x 0.91, the Signature
/// hit punch), BackA and BackB (the back slots at x +-15, where a 16:9 view is tight and Keep In View moves the effect).
/// Writes Temp/mythic_probe/&lt;idle|punch&gt;_&lt;move&gt;_fNN.png (a crop around the recipient), a sheet per entry
/// (rows = moves, columns = frames) and a .txt with, per move, where the canvas ground row lands against the
/// Chainling's feet and how many art px above it stay in view, and per frame the rows left free above the effect and the
/// effect pixels in the top two rows (more than 0 means the camera cuts it).
/// </summary>
public static class ProbeMythicFraming
{
    private const string LibraryPath = "Assets/Data/Combat/VFX/Registry/CombatVFXLibrary.asset";
    private const string ChainlingMaterialPath = "Assets/Sprites/Materials/DepthWriteChainlingOutline.mat";
    private const string MovesDir = "Assets/Data/Combat/Moves";
    private const string OutDir = "Temp/mythic_probe";
    private const int W = 960, H = 540, CropW = 440;
    private const float UnitsPerPixel = 5f / 64f;
    private const int GroundPad = 18; // fx_mythic.GROUND_PAD

    // The combat camera in a live Combat2_TestHarness battle (MockCombatVfxBattle log, 2026-11-26): it slides about 1
    // unit sideways toward the acting side and pulls back about 1 unit during moves; pitch and fov stay fixed.
    private static readonly Vector3 CamPos = new Vector3(0f, 13.79f, -54.51f);
    private const float CamPitch = 16f, CamFov = 32.57f;
    private static readonly Vector3 UserSlot = new Vector3(-11f, 0f, -7.5f);
    private static readonly Vector3 FoeSlot = new Vector3(11f, 0f, -7.5f);
    private static readonly Vector3 UserBackSlot = new Vector3(-15f, 0f, -17.5f);
    private static readonly Vector3 FoeBackSlot = new Vector3(15f, 0f, -17.5f);
    private static readonly Vector3 AnchorLift = new Vector3(0f, 1f, 0f);
    private static readonly Vector3 BillboardLocal = new Vector3(0f, 0.4f, 0f);
    private static readonly Color32 Sky = new Color32(46, 34, 47, 255);
    private static readonly Color Floor = new Color32(62, 53, 70, 255);

    private static readonly HashSet<string> MythicPrefabs = new HashSet<string>(StringComparer.Ordinal)
    {
        "PF_VFX_Sig_Fuel_Surge", "PF_VFX_Sig_Voltage_Rush", "PF_VFX_Sig_Leverage_Up", "PF_VFX_Sig_Chaos_Strike",
        "PF_VFX_Sig_Data_Scramble", "PF_VFX_Sig_Bit_Rot", "PF_VFX_Sig_Viral_Surge", "PF_VFX_Sig_Jackpot_Slots",
        "PF_VFX_Sig_All_In", "PF_VFX_Sig_Finish_Burn",
    };

    // Move id and the frames to shoot (build-up, climax, aftermath).
    private static readonly (string move, int[] frames)[] Moves =
    {
        ("fuel_surge", new[] { 2, 9, 14, 20 }),
        ("voltage_rush", new[] { 2, 6, 13, 18 }),
        ("risk_spike", new[] { 6, 12, 18, 21 }),
        ("chaos_strike", new[] { 3, 8, 12, 18 }),
        ("data_scramble", new[] { 4, 12, 18, 22 }),
        ("glitch_barrage", new[] { 0, 2, 7, 12 }),
        ("viral_surge", new[] { 0, 2, 8, 14 }),
        ("jackpot_shot", new[] { 2, 12, 16, 20 }),
        ("all_in", new[] { 6, 9, 12, 18 }),
        ("finish_burn", new[] { 2, 6, 12, 19 }),
    };

    public static string UserProfilePath = "Assets/Data/Combat/ChainlingSpecies/Visual/Validape/Visual_Validape.asset";
    public static string FoeProfilePath = "Assets/Data/Combat/ChainlingSpecies/Visual/Kodiax/Visual_Kodiax.asset";

    public static string A() => Run(0, 5, 1f, "idle");
    public static string B() => Run(5, 5, 1f, "idle");
    public static string PunchA() => Run(0, 5, 0.91f, "punch");
    public static string PunchB() => Run(5, 5, 0.91f, "punch");
    public static string BackA() => Run(0, 5, 1f, "back", back: true);
    public static string BackB() => Run(5, 5, 1f, "back", back: true);

    private static string Run(int start, int count, float fovScale, string tag, bool back = false)
    {
        Vector3 userSlot = back ? UserBackSlot : UserSlot;
        Vector3 foeSlot = back ? FoeBackSlot : FoeSlot;
        var log = new StringBuilder();
        Scene active = SceneManager.GetActiveScene();
        bool wasDirty = active.isDirty;
        Scene preview = EditorSceneManager.NewPreviewScene();
        var created = new List<Object>();
        var sheetRows = new List<List<Color32[]>>();
        RenderTexture rt = null;
        try
        {
            Directory.CreateDirectory(OutDir);
            var library = AssetDatabase.LoadAssetAtPath<CombatVFXLibrary>(LibraryPath);
            var chainlingMaterial = AssetDatabase.LoadAssetAtPath<Material>(ChainlingMaterialPath);
            var userProfile = AssetDatabase.LoadAssetAtPath<CombatVisualProfileSO>(UserProfilePath);
            var foeProfile = AssetDatabase.LoadAssetAtPath<CombatVisualProfileSO>(FoeProfilePath);
            if (library == null || chainlingMaterial == null || userProfile == null || foeProfile == null)
                return "missing library, material or profile";
            log.AppendLine($"profiles {userProfile.name} / {foeProfile.name}, fov x{fovScale}");

            Camera cam = MakeCamera(preview, created, fovScale);
            rt = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            rt.Create();
            cam.targetTexture = rt;

            MakeFloor(preview, created);
            Color32[] stage = Shoot(cam, rt);
            MakeChainling(preview, created, userSlot, userProfile, chainlingMaterial, cam);
            MakeChainling(preview, created, foeSlot, foeProfile, chainlingMaterial, cam);
            Color32[] background = Shoot(cam, rt);

            Dictionary<string, MoveDefinitionSO> moves = AssetDatabase.FindAssets("t:MoveDefinitionSO", new[] { MovesDir })
                .Select(g => AssetDatabase.LoadAssetAtPath<MoveDefinitionSO>(AssetDatabase.GUIDToAssetPath(g)))
                .Where(m => m != null && !string.IsNullOrEmpty(m.moveId))
                .GroupBy(m => m.moveId)
                .ToDictionary(g => g.Key, g => g.First());

            float screenPxPerArtPx = ScreenPixelsPerArtPixel(cam, foeSlot + AnchorLift, library.WorldScaleMultiplier);
            log.AppendLine($"screen px per art px at the {(back ? "back" : "front")} slot: {screenPxPerArtPx:0.00}");

            for (int m = start; m < Mathf.Min(Moves.Length, start + count); m++)
            {
                (string moveId, int[] frames) = Moves[m];
                CombatVFXLibrary.VFXEntry entry = library.GetEntry(moveId);
                CombatVFXLibrary.VFXPhaseConfig config = entry == null ? null : FindMythicPhase(entry);
                if (config == null)
                {
                    log.AppendLine(moveId + ": no Mythic phase");
                    continue;
                }

                // Foe-targeted moves play on the foe's front slot, the rest on the user's.
                bool foe = moves.TryGetValue(moveId, out MoveDefinitionSO move) &&
                           move.targeting.ToString().IndexOf("Enem", StringComparison.Ordinal) >= 0; // SingleEnemy, AllEnemies, RandomEnemy
                Vector3 slot = foe ? foeSlot : userSlot;
                int cropX0 = Mathf.Clamp(Mathf.RoundToInt(cam.WorldToScreenPoint(slot).x - CropW * 0.5f), 0, W - CropW);
                int feetY = LowestDiffRow(background, stage, cropX0, CropW);

                var fx = (GameObject)PrefabUtility.InstantiatePrefab(config.vfxPrefab, preview);
                foreach (Transform t in fx.GetComponentsInChildren<Transform>(true))
                    t.gameObject.hideFlags = HideFlags.HideAndDontSave;
                created.Add(fx);
                Vector3 raw = slot + AnchorLift + config.spawnOffset;
                fx.transform.position = raw + (cam.transform.position - raw).normalized * config.cameraDepthOffset;
                fx.transform.rotation = Quaternion.identity;

                var vfx = fx.GetComponent<CombatMoveVFX>();
                Invoke(vfx, "Awake");
                vfx.SetAutoDestroy(false);
                vfx.SetMirrorX(false);
                vfx.SetBillboardCamera(cam);
                float phaseScale = library.GetEffectivePhaseScaleMultiplier(config);
                vfx.ConfigurePhaseScale(phaseScale, vfx.GetAuthoredEffectLifetimeDuration(), config.phaseScaleCurve);
                Invoke(vfx, "OnEnable");

                int cellH = vfx.SpriteCanvasSize.y;
                Vector3 groundWorld = fx.transform.position -
                                      cam.transform.up * ((cellH * 0.5f - GroundPad) * UnitsPerPixel * phaseScale);
                float groundScreenY = cam.WorldToScreenPoint(groundWorld).y;
                int visibleRows = 0;
                for (int r = 0; r <= cellH; r++)
                {
                    if (cam.WorldToScreenPoint(groundWorld + cam.transform.up * (r * UnitsPerPixel * phaseScale)).y > H)
                        break;
                    visibleRows = r;
                }

                int hiddenBelow = 0;
                for (int r = 1; r <= GroundPad; r++)
                {
                    if ((groundWorld - cam.transform.up * (r * UnitsPerPixel * phaseScale)).y < 0f)
                        break;
                    hiddenBelow = r;
                }

                float half = vfx.KeepInViewHalfWidthPixels * UnitsPerPixel * phaseScale;
                float artLeft = cam.WorldToViewportPoint(fx.transform.position - cam.transform.right * half).x;
                float artRight = cam.WorldToViewportPoint(fx.transform.position + cam.transform.right * half).x;
                log.AppendLine($"{moveId}: keep-in-view shift {vfx.KeepInViewShift.x:+0.00;-0.00} units, art (95%) across the view " +
                               $"{artLeft:0.000}..{artRight:0.000}");
                log.AppendLine($"{moveId} ({config.vfxPrefab.name}, {(foe ? "foe" : "user")} slot): ground row " +
                               $"{(groundScreenY - feetY) / screenPxPerArtPx:+0.0;-0.0} art px vs the Chainling's lowest pixel; " +
                               $"in view up to {visibleRows} art px above it (canvas {cellH - GroundPad}); " +
                               $"{hiddenBelow} rows under it draw above the floor (pad {GroundPad})");

                var row = new List<Color32[]>();
                foreach (int k in frames)
                {
                    int guard = 0;
                    while (vfx.CurrentSpriteFrame < k && guard++ < 20000)
                        vfx.StepPlayback(1f / 480f);
                    Color32[] shot = Shoot(cam, rt);
                    Stats(shot, background, out int topGap, out int clipPx, out int fxPx);
                    log.AppendLine($"  f{k} (frame {vfx.CurrentSpriteFrame}): fx px {fxPx}, rows free above {topGap}, " +
                                   $"px in top 2 rows {clipPx}");
                    Color32[] crop = Crop(shot, cropX0);
                    row.Add(crop);
                    File.WriteAllBytes(Path.Combine(OutDir, $"{tag}_{moveId}_f{k:00}.png"), Png(crop, CropW, H));
                }

                sheetRows.Add(row);
                created.Remove(fx);
                Object.DestroyImmediate(fx);
            }

            if (sheetRows.Count > 0)
            {
                string sheet = Path.Combine(OutDir, $"{tag}_{start}.png");
                File.WriteAllBytes(sheet, Sheet(sheetRows));
                log.AppendLine("sheet " + sheet);
            }
        }
        catch (Exception e)
        {
            log.AppendLine("ERROR " + e);
        }
        finally
        {
            foreach (Object o in created)
            {
                if (o != null)
                    Object.DestroyImmediate(o);
            }

            if (rt != null)
            {
                rt.Release();
                Object.DestroyImmediate(rt);
            }

            EditorSceneManager.ClosePreviewScene(preview);
        }

        log.AppendLine("active scene " + active.name + " dirty before=" + wasDirty + " after=" + SceneManager.GetActiveScene().isDirty);
        File.WriteAllText(Path.Combine(OutDir, $"{tag}_{start}.txt"), log.ToString());
        return log.ToString();
    }

    private static CombatVFXLibrary.VFXPhaseConfig FindMythicPhase(CombatVFXLibrary.VFXEntry entry)
    {
        foreach (CombatVFXLibrary.VFXPhaseConfig config in new[] { entry.strikeVfx, entry.projectileVfx, entry.impactVfx })
        {
            if (config != null && config.enabled && config.vfxPrefab != null && MythicPrefabs.Contains(config.vfxPrefab.name))
                return config;
        }

        return null;
    }

    private static Camera MakeCamera(Scene preview, List<Object> created, float fovScale)
    {
        GameObject camGo = EditorUtility.CreateGameObjectWithHideFlags("MythicProbeCam", HideFlags.HideAndDontSave, typeof(Camera));
        SceneManager.MoveGameObjectToScene(camGo, preview);
        created.Add(camGo);
        var cam = camGo.GetComponent<Camera>();
        cam.scene = preview;
        cam.orthographic = false;
        cam.fieldOfView = CamFov * fovScale;
        cam.aspect = (float)W / H;
        cam.transform.SetPositionAndRotation(CamPos, Quaternion.Euler(CamPitch, 0f, 0f));
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = Sky;
        cam.allowHDR = false;
        cam.allowMSAA = false;
        cam.nearClipPlane = 0.3f;
        cam.farClipPlane = 400f;
        return cam;
    }

    private static void MakeFloor(Scene preview, List<Object> created)
    {
        GameObject go = EditorUtility.CreateGameObjectWithHideFlags("MythicProbeFloor", HideFlags.HideAndDontSave, typeof(MeshFilter), typeof(MeshRenderer));
        SceneManager.MoveGameObjectToScene(go, preview);
        created.Add(go);
        go.GetComponent<MeshFilter>().sharedMesh = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
        var material = new Material(Shader.Find("Universal Render Pipeline/Unlit")) { hideFlags = HideFlags.HideAndDontSave };
        material.SetColor("_BaseColor", Floor);
        created.Add(material);
        go.GetComponent<MeshRenderer>().sharedMaterial = material;
        go.transform.SetPositionAndRotation(new Vector3(0f, 0f, 40f), Quaternion.Euler(90f, 0f, 0f));
        go.transform.localScale = new Vector3(300f, 300f, 1f);
    }

    private static void MakeChainling(Scene preview, List<Object> created, Vector3 slot, CombatVisualProfileSO profile,
        Material material, Camera cam)
    {
        GameObject go = EditorUtility.CreateGameObjectWithHideFlags("MythicProbeChainling", HideFlags.HideAndDontSave, typeof(MeshFilter), typeof(MeshRenderer));
        SceneManager.MoveGameObjectToScene(go, preview);
        created.Add(go);
        go.transform.position = slot + BillboardLocal;
        go.transform.rotation = Quaternion.LookRotation(cam.transform.forward, cam.transform.up);
        go.transform.localScale = Vector3.one * 1.2f;
        go.GetComponent<MeshRenderer>().sharedMaterial = material;
        var visual = go.AddComponent<CombatChainlingVisual>();
        typeof(CombatChainlingVisual).GetField("depthWriteMaterial", BindingFlags.Instance | BindingFlags.NonPublic).SetValue(visual, material);
        visual.ApplyProfile(profile);
        visual.StepPlayback(0f);
    }

    private static void Invoke(object target, string method)
    {
        MethodInfo info = target.GetType().GetMethod(method, BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public);
        info?.Invoke(target, null);
    }

    private static float ScreenPixelsPerArtPixel(Camera cam, Vector3 at, float worldScale)
    {
        float step = UnitsPerPixel * worldScale * 10f;
        float a = cam.WorldToScreenPoint(at).y;
        float b = cam.WorldToScreenPoint(at + cam.transform.up * step).y;
        return Mathf.Abs(b - a) / 10f;
    }

    private static Color32[] Shoot(Camera cam, RenderTexture rt)
    {
        var request = new RenderPipeline.StandardRequest { destination = rt };
        if (RenderPipeline.SupportsRenderRequest(cam, request))
            RenderPipeline.SubmitRenderRequest(cam, request);
        else
            cam.Render();
        RenderTexture previous = RenderTexture.active;
        RenderTexture.active = rt;
        var tex = new Texture2D(rt.width, rt.height, TextureFormat.RGBA32, false);
        tex.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0);
        tex.Apply();
        RenderTexture.active = previous;
        Color32[] pixels = tex.GetPixels32();
        Object.DestroyImmediate(tex);
        return pixels;
    }

    private static bool Same(Color32 a, Color32 b) => a.r == b.r && a.g == b.g && a.b == b.b;

    /// <summary>Lowest row (0 = bottom) inside the crop where two shots differ, or -1.</summary>
    private static int LowestDiffRow(Color32[] a, Color32[] b, int x0, int width)
    {
        for (int y = 0; y < H; y++)
        {
            for (int x = x0; x < x0 + width; x++)
            {
                if (!Same(a[y * W + x], b[y * W + x]))
                    return y;
            }
        }

        return -1;
    }

    private static void Stats(Color32[] shot, Color32[] background, out int topGap, out int clipPx, out int fxPx)
    {
        int highest = -1;
        clipPx = 0;
        fxPx = 0;
        for (int y = 0; y < H; y++)
        {
            for (int x = 0; x < W; x++)
            {
                if (Same(shot[y * W + x], background[y * W + x]))
                    continue;
                fxPx++;
                highest = Mathf.Max(highest, y);
                if (y >= H - 2)
                    clipPx++;
            }
        }

        topGap = highest < 0 ? H : H - 1 - highest;
    }

    private static Color32[] Crop(Color32[] shot, int x0)
    {
        var pixels = new Color32[CropW * H];
        for (int y = 0; y < H; y++)
            Array.Copy(shot, y * W + x0, pixels, y * CropW, CropW);
        return pixels;
    }

    private static byte[] Png(Color32[] pixels, int width, int height)
    {
        var tex = new Texture2D(width, height, TextureFormat.RGBA32, false);
        tex.SetPixels32(pixels);
        tex.Apply();
        byte[] png = tex.EncodeToPNG();
        Object.DestroyImmediate(tex);
        return png;
    }

    private static byte[] Sheet(List<List<Color32[]>> rows)
    {
        int cols = rows.Max(r => r.Count);
        var tex = new Texture2D(cols * CropW, rows.Count * H, TextureFormat.RGBA32, false);
        var blank = Enumerable.Repeat(new Color32(12, 10, 14, 255), cols * CropW * rows.Count * H).ToArray();
        tex.SetPixels32(blank);
        for (int r = 0; r < rows.Count; r++)
        {
            for (int c = 0; c < rows[r].Count; c++)
                tex.SetPixels32(c * CropW, (rows.Count - 1 - r) * H, CropW, H, rows[r][c]);
        }

        tex.Apply();
        byte[] png = tex.EncodeToPNG();
        Object.DestroyImmediate(tex);
        return png;
    }
}
