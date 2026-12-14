using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    // Freeze actual Canvas geometry before the dossier switches its active
    // sheet. No offscreen camera, command buffer, readback or blank RT.
    internal sealed class BoundSheetCapture
    {
        private sealed class Batch
        {
            public BoundBookGraphic graphic;
            public Material material;
            public Texture texture;
            public readonly List<UIVertex> vertices = new List<UIVertex>();
        }

        private readonly List<Batch> pool = new List<Batch>();
        private readonly List<Graphic> sources = new List<Graphic>();
        private readonly List<Vector3> positions = new List<Vector3>();
        private readonly List<Vector3> normals = new List<Vector3>();
        private readonly List<Vector4> tangents = new List<Vector4>();
        private readonly List<Color32> colors = new List<Color32>();
        private readonly List<Vector4> uv = new List<Vector4>(), uv1 = new List<Vector4>();
        private readonly List<Vector4> uv2 = new List<Vector4>(), uv3 = new List<Vector4>();
        private readonly List<int> indices = new List<int>();
        private readonly UIVertex[] triangle = new UIVertex[3];
        private readonly Vector3[] corners = new Vector3[4];
        private readonly UIVertex[] a = new UIVertex[12], b = new UIVertex[12];
        private int used;
        private Material distanceInk, bitmapInk;
        private Material InkMaterial(bool distance)
        {
            var existing=distance ? distanceInk : bitmapInk;
            if (existing) return existing;
            var shader=Resources.Load<Shader>("BoundTome/BoundInk");
            if (!shader || !shader.isSupported) return null;
            var print=new Material(shader) {hideFlags=HideFlags.HideAndDontSave};
            print.SetFloat("_DistanceField",distance ? 1 : 0);
            if (distance) distanceInk=print; else bitmapInk=print;
            return print;
        }
        public bool Turning { get; private set; }
        public bool Ready => used > 0;

        public void Clear()
        {
            for (int i=0; i<used; ++i)
            {
                var part = pool[i];
                if (part.graphic)
                {
                    part.graphic.gameObject.SetActive(false);
                    part.graphic.SetInk(null,null,null);
                }
                part.vertices.Clear();
                part.material = null;
                part.texture = null;
            }
            used = 0;
            Turning = false;
        }

        public void Dispose()
        {
            Clear();
            // Batches are children of the presenter's owned graphics.
            pool.Clear();
            foreach (var ink in new[] {distanceInk,bitmapInk})
            {
                if (!ink) continue;
                if (Application.isPlaying) Object.Destroy(ink);
                else Object.DestroyImmediate(ink);
            }
            distanceInk=bitmapInk=null;
        }

        public void Refresh()
        {
            for (int i=0; i<used; ++i)
                if (pool[i].graphic) pool[i].graphic.SetVerticesDirty();
        }

        private Batch Acquire(BoundBookGraphic parent, Material material, Texture texture)
        {
            if (used == pool.Count) pool.Add(new Batch());
            var part = pool[used++];
            if (!part.graphic)
            {
                var go = new GameObject("Page ink",typeof(RectTransform));
                go.layer = parent.gameObject.layer;
                part.graphic = go.AddComponent<BoundBookGraphic>();
                part.graphic.raycastTarget = false;
            }
            var ink = part.graphic;
            var rect = ink.rectTransform;
            rect.SetParent(parent.transform,false);
            rect.SetAsLastSibling();
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.offsetMin = rect.offsetMax = Vector2.zero;
            ink.owner = parent.owner;
            ink.part = parent.part;
            part.material = material;
            part.texture = texture;
            ink.SetInk(part.vertices,material,texture);
            ink.gameObject.SetActive(true);
            return part;
        }

        // First call for a turn captures the old stationary half and front;
        // second captures only the landing half, printed on the reverse.
        public bool Print(RectTransform page, BoundBookGraphic first, BoundBookGraphic second)
        {
            if (!page || !second) return false;
            if (first) Turning = first.part == BoundBookGraphic.Layer.Stationary;
            bool firstLeft = !Turning || second.owner.Direction > 0;
            LayoutRebuilder.ForceRebuildLayoutImmediate(page);
            Canvas.ForceUpdateCanvases();
            Rect r = page.rect;
            if (r.width <= 0 || r.height <= 0) return false;
            page.GetComponentsInChildren(false,sources);
            try
            {
                if (first && !CopySide(page,r,first,firstLeft)) return false;
                return CopySide(page,r,second,first ? !firstLeft : firstLeft);
            }
            finally { sources.Clear(); }
        }

        private bool CopySide(RectTransform page, Rect r, BoundBookGraphic parent, bool left)
        {
            var toPage = page.worldToLocalMatrix;
            Batch batch = null;
            bool hasText = false;
            bool rolling = parent.part == BoundBookGraphic.Layer.Leaf || parent.part == BoundBookGraphic.Layer.Reverse;
            foreach (var source in sources)
            {
                if (!source.isActiveAndEnabled || source.GetComponent<Mask>()) continue;
                var renderer = source.canvasRenderer;
                var label = source as TMP_Text;
                if (label && string.IsNullOrEmpty(label.text)) continue;
                if (label && label.havePropertiesChanged) label.ForceMeshUpdate();
                var mesh = label ? label.mesh : renderer.GetMesh();
                if (!mesh || mesh.vertexCount == 0) continue;
                var tint = renderer.GetColor();
                // The outer stack may have been invisible during inspection.
                // Only local groups belong to the print.
                for (var t=source.transform; t && t!=page.parent; t=t.parent)
                    if (t.TryGetComponent<CanvasGroup>(out var group) && group.enabled)
                        tint.a *= group.alpha;
                if (tint.a <= .001f) continue;
                Rect clip = r;
                if (left) clip.xMax = r.center.x;
                else clip.xMin = r.center.x;
                for (var p=source.transform.parent; p && p!=page.parent; p=p.parent)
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
                var local = toPage * source.transform.localToWorldMatrix;
                float U(float x) => (left ? -2 : 2)*(x-r.center.x)/r.width;
                float V(float y) => (y-r.yMin)/r.height;
                float minU = U(left ? clip.xMax : clip.xMin), maxU = U(left ? clip.xMin : clip.xMax);
                float minV = V(clip.yMin), maxV = V(clip.yMax);
                // TMP and custom Graphics may omit entire vertex channels.
                // Read indexed streams without assuming a complete UI mesh.
                if (mesh.subMeshCount == 0) continue;
                mesh.GetTriangles(indices,0);
                mesh.GetVertices(positions);
                mesh.GetColors(colors);
                mesh.GetNormals(normals);
                mesh.GetTangents(tangents);
                mesh.GetUVs(0,uv); mesh.GetUVs(1,uv1);
                mesh.GetUVs(2,uv2); mesh.GetUVs(3,uv3);
                var material = source.material;
                var texture = source.mainTexture;
                // TMP's flat Canvas shader expects object scale and packed
                // glyph attributes that a generic UI batch cannot reproduce.
                // Use the actual alpha atlas and glyph UVs, including fallbacks.
                var sub=source as TMP_SubMeshUI;
                bool glyph=label || (sub && sub.fontAsset && !sub.spriteAsset);
                if (glyph)
                {
                    var original=label ? label.fontSharedMaterial : sub.sharedMaterial;
                    var font=label ? label.font : sub.fontAsset;
                    texture=original && original.mainTexture ? original.mainTexture :
                        font ? font.atlasTexture : null;
                    material=InkMaterial(original && original.HasProperty("_GradientScale"));
                    if (!texture || !material || uv.Count!=positions.Count) return false;
                }
                for (int i=0; i<indices.Count; i+=3)
                {
                    float x0=1,x1=0,y0=1,y1=0;
                    for (int k=0; k<3; ++k)
                    {
                        int index = indices[i+k];
                        var vertex = UIVertex.simpleVert;
                        if (index<colors.Count) vertex.color=colors[index];
                        if (index<normals.Count) vertex.normal=normals[index];
                        if (index<tangents.Count) vertex.tangent=tangents[index];
                        if (index<uv.Count) vertex.uv0=uv[index];
                        if (index<uv1.Count) vertex.uv1=uv1[index];
                        if (index<uv2.Count) vertex.uv2=uv2[index];
                        if (index<uv3.Count) vertex.uv3=uv3[index];
                        var pos = local.MultiplyPoint3x4(positions[index]);
                        float u = U(pos.x), v = V(pos.y);
                        x0 = Mathf.Min(x0,u); x1 = Mathf.Max(x1,u);
                        y0 = Mathf.Min(y0,v); y1 = Mathf.Max(y1,v);
                        vertex.position = new Vector3(u,v,0);
                        vertex.color = (Color)vertex.color*tint;
                        triangle[k] = vertex;
                    }
                    x0=Mathf.Max(minU,x0); x1=Mathf.Min(maxU,x1);
                    y0=Mathf.Max(minV,y0); y1=Mathf.Min(maxV,y1);
                    if (x0>=x1 || y0>=y1) continue;
                    int cols = rolling ? 32 : 1, rows = rolling ? 12 : 1;
                    for (int y=(int)(y0*rows); y<y1*rows; ++y)
                    for (int x=(int)(x0*cols); x<x1*cols; ++x)
                    {
                        a[0]=triangle[0]; a[1]=triangle[1]; a[2]=triangle[2];
                        int count=Clip(a,b,3,0,Mathf.Max(x0,(float)x/cols),true);
                        count=Clip(b,a,count,0,Mathf.Min(x1,(x+1f)/cols),false);
                        count=Clip(a,b,count,1,Mathf.Max(y0,(float)y/rows),true);
                        count=Clip(b,a,count,1,Mathf.Min(y1,(y+1f)/rows),false);
                        if (count<3) continue;
                        if (batch == null || batch.material != material || batch.texture != texture ||
                            batch.vertices.Count > 60000) batch = Acquire(parent,material,texture);
                        if (glyph) hasText = true;
                        for (int k=2; k<count; ++k)
                        {
                            batch.vertices.Add(a[0]);
                            batch.vertices.Add(a[k-1]);
                            batch.vertices.Add(a[k]);
                        }
                    }
                }
            }
            return hasText;
        }

        // Sutherland-Hodgman, preserving TMP distance-field coordinates.
        private static int Clip(UIVertex[] src, UIVertex[] dst, int count, int axis, float bound, bool min)
        {
            if (count<3) return 0;
            var prev = src[count-1];
            int written=0;
            for (int i=0; i<count; ++i)
            {
                var next = src[i];
                float p = prev.position[axis]-bound, q = next.position[axis]-bound;
                if (p*q < 0)
                {
                    float t = p/(p-q);
                    var v = prev;
                    v.position = Vector3.Lerp(prev.position,next.position,t);
                    v.color = Color32.Lerp(prev.color,next.color,t);
                    v.uv0 = Vector4.Lerp(prev.uv0,next.uv0,t);
                    v.uv1 = Vector4.Lerp(prev.uv1,next.uv1,t);
                    v.uv2 = Vector4.Lerp(prev.uv2,next.uv2,t);
                    v.uv3 = Vector4.Lerp(prev.uv3,next.uv3,t);
                    dst[written++]=v;
                }
                if (min ? q>=0 : q<=0) dst[written++]=next;
                prev=next;
            }
            return written;
        }
    }
}