using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using Chainbound.Combat;
using SignalJam.VisualFx;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering.Universal;

/// <summary>
/// Play Mode probe for combat VFX colour fidelity, run in Combat2_TestHarness once a battle is up:
///   unity command run_script --file AgentScripts/ProbeCombatVfxPalette.cs --entry ProbeCombatVfxPalette.Measure
/// Renders the combat camera into a 1280x720 sRGB RenderTexture with test quads (old additive
/// preset vs the palette preset, same frames) and without them, then counts how many changed
/// pixels are Resurrect 64 colours, with post-processing on (world grade + combat volume) and off.
/// Gallery renders new prefabs over the four slots for a visual check.
/// Results: Temp/probe_combat_vfx.txt and Temp/probe_vfx_*.png
/// </summary>
public static class ProbeCombatVfxPalette
{
    private const string OutputPath = "Temp/probe_combat_vfx.txt";

    private static readonly string[] Palette =
    {
        "2e222f", "3e3546", "625565", "966c6c", "ab947a", "694f62", "7f708a", "9babb2", "c7dcd0", "ffffff",
        "6e2727", "b33831", "ea4f36", "f57d4a", "ae2334", "e83b3b", "fb6b1d", "f79617", "f9c22b",
        "7a3045", "9e4539", "cd683d", "e6904e", "fbb954", "4c3e24", "676633", "a2a947", "d5e04b", "fbff86",
        "165a4c", "239063", "1ebc73", "91db69", "cddf6c", "313638", "374e4a", "547e64", "92a984", "b2ba90",
        "0b5e65", "0b8a8f", "0eaf9b", "30e1b9", "8ff8e2", "323353", "484a77", "4d65b4", "4d9be6", "8fd3ff",
        "45293f", "6b3e75", "905ea9", "a884f3", "eaaded", "753c54", "a24b6f", "cf657f", "ed8099",
        "831c5d", "c32454", "f04f78", "f68181", "fca790", "fdcbb0",
    };

    private static Color32[] _palette;
    private static StringBuilder _log;

    public static string Measure()
    {
        _log = new StringBuilder();
        try
        {
            RunMeasure();
        }
        catch (Exception e)
        {
            _log.AppendLine("ERROR " + e);
        }

        File.WriteAllText(OutputPath, _log.ToString());
        return _log.ToString();
    }

    public static string Gallery()
    {
        _log = new StringBuilder();
        try
        {
            RunGallery();
        }
        catch (Exception e)
        {
            _log.AppendLine("ERROR " + e);
        }

        File.AppendAllText(OutputPath, _log.ToString());
        return _log.ToString();
    }

    private static Camera CombatCamera()
    {
        var presenter = UnityEngine.Object.FindFirstObjectByType<Combat2BattlefieldPresenter>();
        if (presenter != null)
        {
            var field = typeof(Combat2BattlefieldPresenter).GetField("combatCamera", BindingFlags.NonPublic | BindingFlags.Instance);
            if (field?.GetValue(presenter) is Camera cam && cam != null)
                return cam;
        }

        return Camera.main;
    }

    private static Texture2D Render(Camera cam, bool post)
    {
        var data = cam.GetUniversalAdditionalCameraData();
        bool oldPost = data.renderPostProcessing;
        RenderTexture oldTarget = cam.targetTexture;
        var rt = new RenderTexture(1280, 720, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
        try
        {
            data.renderPostProcessing = post;
            cam.targetTexture = rt;
            cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(1280, 720, TextureFormat.RGBA32, false, false);
            tex.ReadPixels(new Rect(0, 0, 1280, 720), 0, 0);
            tex.Apply();
            return tex;
        }
        finally
        {
            RenderTexture.active = null;
            cam.targetTexture = oldTarget;
            data.renderPostProcessing = oldPost;
            rt.Release();
            UnityEngine.Object.DestroyImmediate(rt);
        }
    }

    private static int PaletteDistance(Color32 c)
    {
        _palette ??= Palette.Select(h =>
        {
            ColorUtility.TryParseHtmlString("#" + h, out Color col);
            return (Color32)col;
        }).ToArray();
        int best = int.MaxValue;
        foreach (Color32 p in _palette)
        {
            int d = Mathf.Max(Mathf.Abs(c.r - p.r), Mathf.Max(Mathf.Abs(c.g - p.g), Mathf.Abs(c.b - p.b)));
            if (d < best)
                best = d;
        }

        return best;
    }

    private sealed class Probe
    {
        public string label;
        public GameObject go;
        public Rect screen;
    }

    private static GameObject MakeQuad(string label, Material material, PixelBattleVfxPresetSO preset, Sprite frame,
        Vector3 position, Camera cam, float size)
    {
        var go = GameObject.CreatePrimitive(PrimitiveType.Quad);
        go.name = "VfxProbe_" + label;
        UnityEngine.Object.DestroyImmediate(go.GetComponent<Collider>());
        go.transform.position = position;
        go.transform.rotation = cam.transform.rotation;
        go.transform.localScale = new Vector3(size, size * frame.rect.height / frame.rect.width, 1f);
        var renderer = go.GetComponent<MeshRenderer>();
        renderer.sharedMaterial = material;
        var block = new MaterialPropertyBlock();
        preset.ApplyStyleTo(block, material);
        block.SetTexture("_MainTex", frame.texture);
        block.SetVector("_MainTex_ST", PixelBattleVfxSourceTextureUtility.ResolveTextureSt(frame, Vector2Int.zero));
        block.SetVector("_PixelCanvasSize", new Vector4(frame.rect.width, frame.rect.height, 0f, 0f));
        renderer.SetPropertyBlock(block);
        return go;
    }

    private static Sprite LegacyFrame(string folder, string file) =>
        AssetDatabase.LoadAssetAtPath<Sprite>($"Assets/Sprites/Combat/Moves/{folder}/{file}");

    private static Sprite StripFrame(string path, int index) =>
        AssetDatabase.LoadAllAssetRepresentationsAtPath(path).OfType<Sprite>().OrderBy(s => s.name, StringComparer.Ordinal)
            .ElementAt(index);

    private static Rect ScreenRect(Camera cam, GameObject go)
    {
        Bounds b = go.GetComponent<Renderer>().bounds;
        Vector3[] corners =
        {
            b.min, b.max, new Vector3(b.min.x, b.min.y, b.max.z), new Vector3(b.min.x, b.max.y, b.min.z),
            new Vector3(b.max.x, b.min.y, b.min.z), new Vector3(b.max.x, b.max.y, b.min.z),
            new Vector3(b.min.x, b.max.y, b.max.z), new Vector3(b.max.x, b.min.y, b.max.z)
        };
        float sx = 1280f / cam.pixelWidth;
        float sy = 720f / cam.pixelHeight;
        var pts = corners.Select(c => cam.WorldToScreenPoint(c)).ToArray();
        float xMin = pts.Min(p => p.x) * sx, xMax = pts.Max(p => p.x) * sx;
        float yMin = pts.Min(p => p.y) * sy, yMax = pts.Max(p => p.y) * sy;
        return Rect.MinMaxRect(Mathf.Max(0, xMin), Mathf.Max(0, yMin), Mathf.Min(1280, xMax), Mathf.Min(720, yMax));
    }

    private static void RunMeasure()
    {
        Camera cam = CombatCamera();
        if (cam == null)
            throw new Exception("no combat camera (enter Play Mode in Combat2_TestHarness first)");
        float oldScale = Time.timeScale;
        Time.timeScale = 0f;
        var probes = new List<Probe>();
        try
        {
            var additive = AssetDatabase.LoadAssetAtPath<Material>("Assets/Data/Combat/VFX/PixelBattle/Materials/M_PixelBattle_Additive.mat");
            var palette = AssetDatabase.LoadAssetAtPath<Material>("Assets/Data/Combat/VFX/PixelBattle/Materials/M_PixelBattle_Palette.mat");
            var typeColor = AssetDatabase.LoadAssetAtPath<PixelBattleVfxPresetSO>("Assets/Data/Combat/VFX/PixelBattle/Presets/TypeColor_VFX.asset");
            var blastPreset = AssetDatabase.LoadAssetAtPath<PixelBattleVfxPresetSO>("Assets/Data/Combat/VFX/PixelBattle/Presets/PixelBattle_ImpactBlast.asset");
            var palettePreset = AssetDatabase.LoadAssetAtPath<PixelBattleVfxPresetSO>("Assets/Data/Combat/VFX/PixelBattle/Presets/PixelBattle_Palette.asset");

            Transform t = cam.transform;
            Vector3 focus = t.position + t.forward * 34f;
            Vector3 right = t.right;
            Vector3 up = t.up;
            float size = 6f;
            void Add(string label, GameObject go) => probes.Add(new Probe { label = label, go = go });
            // The old per-frame folders were removed on 2026-11-25; restore Assets/Sprites/Combat/Moves from git to compare.
            Sprite oldBurned = LegacyFrame("impact_burned_fallback", "impact_burned_fallback5.png");
            Sprite oldBlast = LegacyFrame("impact_l_blast", "l_blast4.png");
            if (oldBurned != null)
                Add("old_additive_burned", MakeQuad("old_burned", additive, typeColor, oldBurned, focus - right * 10f + up * 3f, cam, size));
            else
                _log.AppendLine("skip old_additive_burned: legacy frames removed (restore Assets/Sprites/Combat/Moves from git)");
            Add("new_palette_burned", MakeQuad("new_burned", palette, palettePreset,
                StripFrame("Assets/Sprites/Combat/VFX/Types/Burned/vfx_burned_legacy_impact.png", 4), focus - right * 3.5f + up * 3f, cam, size));
            if (oldBlast != null)
                Add("old_additive_blast", MakeQuad("old_blast", additive, blastPreset, oldBlast, focus + right * 3.5f + up * 3f, cam, size));
            else
                _log.AppendLine("skip old_additive_blast: legacy frames removed (restore Assets/Sprites/Combat/Moves from git)");
            Add("new_palette_blast", MakeQuad("new_blast", palette, palettePreset,
                StripFrame("Assets/Sprites/Combat/VFX/Shared/vfx_shared_legacy_blast_l.png", 3), focus + right * 10f + up * 3f, cam, size));
            Add("new_palette_frozen_heavy", MakeQuad("new_frozen", palette, palettePreset,
                StripFrame("Assets/Sprites/Combat/VFX/Types/Frozen/vfx_frozen_impact_heavy.png", 2), focus - right * 6.5f - up * 3.5f, cam, size));
            Add("new_palette_meme", MakeQuad("new_meme", palette, palettePreset,
                StripFrame("Assets/Sprites/Combat/VFX/Types/Meme/vfx_meme_impact.png", 1), focus + right * 6.5f - up * 3.5f, cam, size));

            foreach (bool post in new[] { false, true })
            {
                foreach (Probe p in probes)
                    p.go.SetActive(true);
                Texture2D with = Render(cam, post);
                foreach (Probe p in probes)
                    p.go.SetActive(false);
                Texture2D without = Render(cam, post);
                File.WriteAllBytes($"Temp/probe_vfx_{(post ? "post" : "raw")}.png", with.EncodeToPNG());
                File.WriteAllBytes($"Temp/probe_vfx_{(post ? "post" : "raw")}_bg.png", without.EncodeToPNG());
                Color32[] a = with.GetPixels32();
                Color32[] b = without.GetPixels32();
                _log.AppendLine($"--- post-processing {(post ? "ON (world grade + combat volume)" : "OFF")}");
                foreach (Probe p in probes)
                {
                    p.go.SetActive(true);
                    Rect r = ScreenRect(cam, p.go);
                    p.go.SetActive(false);
                    int changed = 0, exact = 0, close = 0;
                    var offColours = new Dictionary<string, int>();
                    for (int y = (int)r.yMin; y < (int)r.yMax; y++)
                    {
                        for (int x = (int)r.xMin; x < (int)r.xMax; x++)
                        {
                            int i = y * 1280 + x;
                            Color32 ca = a[i], cb = b[i];
                            if (Mathf.Abs(ca.r - cb.r) + Mathf.Abs(ca.g - cb.g) + Mathf.Abs(ca.b - cb.b) <= 6)
                                continue;
                            changed++;
                            int d = PaletteDistance(ca);
                            if (d <= 2)
                                exact++;
                            else if (d <= 12)
                                close++;
                            else
                            {
                                string key = ColorUtility.ToHtmlStringRGB(ca);
                                offColours[key] = offColours.TryGetValue(key, out int n) ? n + 1 : 1;
                            }
                        }
                    }

                    float pct = changed > 0 ? 100f * exact / changed : 0f;
                    float pctClose = changed > 0 ? 100f * (exact + close) / changed : 0f;
                    string top = string.Join(" ", offColours.OrderByDescending(kv => kv.Value).Take(5).Select(kv => kv.Key + "x" + kv.Value));
                    _log.AppendLine($"{p.label,-26} vfx px {changed,6}  palette-exact {pct,5:0.0}%  within 12 {pctClose,5:0.0}%  off: {top}");
                }

                UnityEngine.Object.DestroyImmediate(with);
                UnityEngine.Object.DestroyImmediate(without);
            }

            var volume = UnityEngine.Object.FindObjectsByType<UnityEngine.Rendering.Volume>(FindObjectsSortMode.None);
            foreach (var v in volume)
                _log.AppendLine($"volume {v.name} global={v.isGlobal} weight={v.weight:0.##} priority={v.priority} profile={(v.sharedProfile != null ? v.sharedProfile.name : "none")} layer={LayerMask.LayerToName(v.gameObject.layer)}");
            var data = cam.GetUniversalAdditionalCameraData();
            _log.AppendLine($"camera {cam.name} post={data.renderPostProcessing} volumeMask={data.volumeLayerMask.value} hdr={cam.allowHDR} aa={data.antialiasing}");
        }
        finally
        {
            foreach (Probe p in probes)
                if (p.go != null)
                    UnityEngine.Object.DestroyImmediate(p.go);
            Time.timeScale = oldScale;
        }
    }

    private static void RunGallery()
    {
        Camera cam = CombatCamera();
        if (cam == null)
            throw new Exception("no combat camera");
        float oldScale = Time.timeScale;
        Time.timeScale = 0f;
        var spawned = new List<GameObject>();
        try
        {
            var presenter = UnityEngine.Object.FindFirstObjectByType<Combat2BattlefieldPresenter>();
            var slots = new List<Transform>();
            foreach (string field in new[] { "team0Slot0", "team0Slot1", "team1Slot0", "team1Slot1" })
            {
                var f = typeof(Combat2BattlefieldPresenter).GetField(field, BindingFlags.NonPublic | BindingFlags.Instance);
                if (f?.GetValue(presenter) is Combat2ChainlingView view && view != null)
                    slots.Add(view.transform);
            }

            string[][] sets =
            {
                new[] { "Types/Burned/PF_VFX_Burned_Impact", "Types/Frozen/PF_VFX_Frozen_ImpactHeavy", "Types/Meme/PF_VFX_Meme_Impact", "Types/Shard/PF_VFX_Shard_Impact" },
                new[] { "Roles/PF_VFX_Role_Heal", "Types/Forked/PF_VFX_Forked_Aura", "Roles/PF_VFX_Role_Debuff", "Types/Glitched/PF_VFX_Glitched_Impact" },
                new[] { "Types/Bot/PF_VFX_Bot_Strike", "Types/Encrypted/PF_VFX_Encrypted_Impact", "Signature/PF_VFX_Sig_Jackpot", "Types/Gas/PF_VFX_Gas_ImpactHeavy" },
            };
            float[] times = { 0.12f, 0.3f, 0.16f };
            for (int s = 0; s < sets.Length; s++)
            {
                foreach (GameObject g in spawned)
                    UnityEngine.Object.DestroyImmediate(g);
                spawned.Clear();
                for (int i = 0; i < sets[s].Length && i < slots.Count; i++)
                {
                    var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Prefabs/Combat/VFX/{sets[s][i]}.prefab");
                    if (prefab == null)
                    {
                        _log.AppendLine("missing " + sets[s][i]);
                        continue;
                    }

                    bool aura = sets[s][i].Contains("Aura") || sets[s][i].Contains("Role");
                    Vector3 pos = slots[i].position + Vector3.up * (aura ? 2.4f : 3f);
                    pos += (cam.transform.position - pos).normalized * 0.35f;
                    GameObject go = UnityEngine.Object.Instantiate(prefab, pos, Quaternion.identity);
                    go.transform.localScale = Vector3.one * 1.2f;
                    spawned.Add(go);
                    var vfx = go.GetComponent<CombatMoveVFX>();
                    vfx.SetAutoDestroy(false);
                    vfx.SetMirrorX(slots[i].position.x > 0f);
                    vfx.SetBillboardCamera(cam);
                    vfx.StepPlayback(times[s]);
                    foreach (var ps in go.GetComponentsInChildren<ParticleSystem>())
                        ps.Simulate(times[s] + 0.1f, true, true);
                }

                Texture2D shot = Render(cam, true);
                File.WriteAllBytes($"Temp/probe_vfx_gallery_{s}.png", shot.EncodeToPNG());
                UnityEngine.Object.DestroyImmediate(shot);
                _log.AppendLine($"gallery {s}: {spawned.Count} effects");
            }
        }
        finally
        {
            foreach (GameObject g in spawned)
                if (g != null)
                    UnityEngine.Object.DestroyImmediate(g);
            Time.timeScale = oldScale;
        }
    }
}
