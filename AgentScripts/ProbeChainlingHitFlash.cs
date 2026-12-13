using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Text;
using Chainbound.Combat;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

/// <summary>
/// EditMode render check for the Chainling hit flash. Run: unity command run_script --file AgentScripts/ProbeChainlingHitFlash.cs
/// --entry ProbeChainlingHitFlash.Main; writes Temp/chainling_hit_flash.png (normal, white, Glitched crit, after) and .txt. Renders a real species with the combat material in a
/// preview scene (no post-processing, nothing added to the open scene) before, during and after a flash and
/// counts how many silhouette pixels are exactly the flash colour.
/// </summary>
public static class ProbeChainlingHitFlash
{
    private const string MaterialPath = "Assets/Sprites/Materials/DepthWriteChainlingOutline.mat";
    private const string OutDir = "Temp";
    private static readonly Color32 Background = new Color32(255, 0, 255, 255);

    public static string Main()
    {
        var log = new StringBuilder();
        Scene active = SceneManager.GetActiveScene();
        bool wasDirty = active.isDirty;
        Scene preview = EditorSceneManager.NewPreviewScene();
        var created = new List<Object>();
        RenderTexture rt = null;
        try
        {
            var material = AssetDatabase.LoadAssetAtPath<Material>(MaterialPath);
            CombatVisualProfileSO profile = PickProfile(out string profilePath);
            if (material == null || profile == null)
                return "missing material or profile";
            log.AppendLine("profile " + profilePath);

            GameObject go = EditorUtility.CreateGameObjectWithHideFlags("ChainlingHitFlashProbe", HideFlags.HideAndDontSave, typeof(MeshFilter), typeof(MeshRenderer));
            SceneManager.MoveGameObjectToScene(go, preview);
            created.Add(go);
            var renderer = go.GetComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            var visual = go.AddComponent<CombatChainlingVisual>();
            typeof(CombatChainlingVisual).GetField("depthWriteMaterial", BindingFlags.Instance | BindingFlags.NonPublic).SetValue(visual, material);
            visual.ApplyProfile(profile);
            visual.StepPlayback(0f);

            GameObject camGo = EditorUtility.CreateGameObjectWithHideFlags("ChainlingHitFlashProbeCam", HideFlags.HideAndDontSave, typeof(Camera));
            SceneManager.MoveGameObjectToScene(camGo, preview);
            created.Add(camGo);
            var cam = camGo.GetComponent<Camera>();
            cam.scene = preview;
            cam.orthographic = true;
            Bounds bounds = renderer.bounds;
            cam.orthographicSize = Mathf.Max(bounds.extents.x, bounds.extents.y) * 1.1f;
            cam.transform.SetPositionAndRotation(bounds.center + new Vector3(0f, 0f, -10f), Quaternion.identity);
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = Background;
            cam.allowHDR = false;
            cam.allowMSAA = false;
            cam.nearClipPlane = 0.1f;
            cam.farClipPlane = 50f;
            rt = new RenderTexture(320, 320, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            rt.Create();
            cam.targetTexture = rt;

            Color32[] normal = Shoot(cam, rt);
            visual.Flash(CombatHitFlashRequest.Neutral());
            Color32[] white = Shoot(cam, rt);
            Color32 whiteFlash = visual.FlashColor;
            visual.StopFlash();
            visual.Flash(CombatHitFlashRequest.ForHit(CombatHitFlashTone.AttackType, ChainlingType.Glitched, critical: true));
            Color32[] toned = Shoot(cam, rt);
            Color32 tonedFlash = visual.FlashColor;
            visual.StopFlash();
            Color32[] after = Shoot(cam, rt);

            log.AppendLine("render path " + RenderPath + ", corner px " + Hex(normal[0]) + " a" + normal[0].a);
            log.AppendLine(Report("normal", normal, normal, null));
            log.AppendLine(Report("white flash " + Hex(whiteFlash), white, normal, whiteFlash));
            log.AppendLine(Report("Glitched crit flash " + Hex(tonedFlash), toned, normal, tonedFlash));
            log.AppendLine("after flash identical to before: " + Identical(normal, after));

            string png = Path.Combine(OutDir, "chainling_hit_flash.png");
            File.WriteAllBytes(png, Sheet(rt.width, rt.height, normal, white, toned, after));
            log.AppendLine("sheet " + png);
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
        File.WriteAllText(Path.Combine(OutDir, "chainling_hit_flash.txt"), log.ToString());
        return log.ToString();
    }

    private static CombatVisualProfileSO PickProfile(out string path)
    {
        foreach (string guid in AssetDatabase.FindAssets("t:CombatVisualProfileSO"))
        {
            path = AssetDatabase.GUIDToAssetPath(guid);
            var profile = AssetDatabase.LoadAssetAtPath<CombatVisualProfileSO>(path);
            if (profile == null || profile.idleSequence == null || profile.idleSequence.Length == 0)
                continue;
            Sprite first = profile.idleSequence[0];
            if (first != null && first.texture != null)
                return profile;
        }

        path = null;
        return null;
    }

    public static string RenderPath = "";

    private static Color32[] Shoot(Camera cam, RenderTexture rt)
    {
        var request = new UnityEngine.Rendering.RenderPipeline.StandardRequest { destination = rt };
        if (UnityEngine.Rendering.RenderPipeline.SupportsRenderRequest(cam, request))
        {
            UnityEngine.Rendering.RenderPipeline.SubmitRenderRequest(cam, request);
            RenderPath = "SubmitRenderRequest";
        }
        else
        {
            cam.Render();
            RenderPath = "Camera.Render";
        }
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

    private static string Report(string label, Color32[] shot, Color32[] reference, Color32? flash)
    {
        int silhouette = 0, exact = 0, onPalette = 0, shapeMismatch = 0;
        for (int i = 0; i < shot.Length; i++)
        {
            bool isBody = !Same(shot[i], Background);
            bool wasBody = !Same(reference[i], Background);
            if (isBody != wasBody)
                shapeMismatch++;
            if (!isBody)
                continue;
            silhouette++;
            if (Resurrect64Palette.Contains(shot[i]))
                onPalette++;
            if (flash.HasValue && Same(shot[i], flash.Value))
                exact++;
        }

        string text = label + ": body px " + silhouette + ", on palette " + onPalette + ", silhouette mismatches vs normal " + shapeMismatch;
        if (flash.HasValue)
            text += ", exactly flash colour " + exact;
        return text;
    }

    private static bool Identical(Color32[] a, Color32[] b)
    {
        for (int i = 0; i < a.Length; i++)
        {
            if (!Same(a[i], b[i]))
                return false;
        }

        return true;
    }

    private static bool Same(Color32 a, Color32 b)
    {
        return a.r == b.r && a.g == b.g && a.b == b.b;
    }

    private static string Hex(Color32 c)
    {
        return c.r.ToString("x2") + c.g.ToString("x2") + c.b.ToString("x2");
    }

    private static byte[] Sheet(int w, int h, params Color32[][] shots)
    {
        var sheet = new Texture2D(w * shots.Length, h, TextureFormat.RGBA32, false);
        for (int s = 0; s < shots.Length; s++)
            sheet.SetPixels32(s * w, 0, w, h, shots[s]);
        sheet.Apply();
        byte[] png = sheet.EncodeToPNG();
        Object.DestroyImmediate(sheet);
        return png;
    }
}
