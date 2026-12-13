using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    // Replay only the selected sheet's canvas meshes. No screenshots of other
    // UI, duplicate panels, extra EventSystem, or per-frame render camera.
    internal sealed class BoundSheetCapture
    {
        private readonly List<Graphic> graphics = new List<Graphic>(128);
        private readonly Vector3[] corners = new Vector3[4];
        private MaterialPropertyBlock properties;

        internal RenderTexture Snapshot(RectTransform page)
        {
            if (!page) return null;
            properties ??= new MaterialPropertyBlock();
            int mainTex = Shader.PropertyToID("_MainTex");
            Canvas.ForceUpdateCanvases();
            var canvas = page.GetComponentInParent<Canvas>();
            Rect r = page.rect;
            if (!canvas || r.width < 1 || r.height < 1) return null;
            float scale = Mathf.Min(canvas.rootCanvas.scaleFactor, 1536f / Mathf.Max(r.width,r.height));
            int w = Mathf.Max(2,Mathf.RoundToInt(r.width*scale));
            int h = Mathf.Max(2,Mathf.RoundToInt(r.height*scale));
            var target = RenderTexture.GetTemporary(w,h,24,RenderTextureFormat.ARGB32);
            target.wrapMode = TextureWrapMode.Clamp;
            target.filterMode = FilterMode.Bilinear;
            try
            {
                using var cmd = new CommandBuffer { name = "Bound / print dossier leaf" };
                cmd.SetRenderTarget(target);
                cmd.ClearRenderTarget(true,true,new Color32(247,226,180,255));
                cmd.SetViewProjectionMatrices(Matrix4x4.identity,
                    Matrix4x4.Ortho(r.xMin,r.xMax,r.yMin,r.yMax,-2048,2048));
                page.GetComponentsInChildren(false,graphics);
                var toPage = page.worldToLocalMatrix;
                bool drew = false;
                foreach (var graphic in graphics)
                {
                    if (!graphic.isActiveAndEnabled || graphic.GetComponent<Mask>()) continue;
                    var renderer = graphic.canvasRenderer;
                    if (renderer.cull || renderer.materialCount == 0) continue;
                    var mesh = renderer.GetMesh();
                    if (!mesh || mesh.vertexCount == 0) continue;
                    // CanvasRenderer owns its mesh. Use the base material (no
                    // inherited stencil reference); clip scroll view bounds here.
                    var mat = graphic.material;
                    if (!mat) continue;
                    Rect clip = r;
                    for (Transform p=graphic.transform.parent; p && p!=page.parent; p=p.parent)
                    {
                        bool masked = p.TryGetComponent<RectMask2D>(out var mask) && mask.isActiveAndEnabled;
                        masked |= p.TryGetComponent<Mask>(out var stencil) && stencil.isActiveAndEnabled;
                        if (!masked || !(p is RectTransform viewport)) continue;
                        viewport.GetWorldCorners(corners);
                        var lo = toPage.MultiplyPoint3x4(corners[0]);
                        var hi = toPage.MultiplyPoint3x4(corners[2]);
                        clip = Rect.MinMaxRect(Mathf.Max(clip.xMin,lo.x),Mathf.Max(clip.yMin,lo.y),
                            Mathf.Min(clip.xMax,hi.x),Mathf.Min(clip.yMax,hi.y));
                    }
                    if (clip.width <= 0 || clip.height <= 0) continue;
                    properties.Clear();
                    properties.SetTexture(mainTex,graphic.mainTexture ? graphic.mainTexture : Texture2D.whiteTexture);
                    cmd.EnableScissorRect(new Rect((clip.xMin-r.xMin)*w/r.width,(clip.yMin-r.yMin)*h/r.height,
                        clip.width*w/r.width,clip.height*h/r.height));
                    cmd.DrawMesh(mesh,toPage * graphic.transform.localToWorldMatrix,mat,0,0,properties);
                    drew = true;
                    cmd.DisableScissorRect();
                }
                if (!drew)
                {
                    RenderTexture.ReleaseTemporary(target);
                    return null;
                }
                Graphics.ExecuteCommandBuffer(cmd);
                return target;
            }
            catch
            {
                RenderTexture.ReleaseTemporary(target);
                throw;
            }
            finally { graphics.Clear(); }
        }
    }
}
