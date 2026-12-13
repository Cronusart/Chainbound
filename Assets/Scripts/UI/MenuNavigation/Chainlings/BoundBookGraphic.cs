using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// Orthographic, grid-authored book in canvas space. The board and leaf share
    /// the same hinge. UI/Default has no depth buffer: emit far surfaces first.
    /// Coordinates are in binding pixels, +X towards the fore-edge, +Y up.
    /// </summary>
    [RequireComponent(typeof(CanvasRenderer))]
    public sealed class BoundBookGraphic : MaskableGraphic
    {
        internal enum Layer { Case, Board, Latch, Illustration, Foil, Leaf, Reverse, Stationary, IndexLeft, IndexRight }
        internal Layer part;
        internal BoundBookPresenter owner;
        private VertexHelper mesh;
        private Rect area;
        private Quaternion pose;
        private float scale, vertical, hinge, cosine, sine, lift;
        private Vector2 offset;

        public override Texture mainTexture
        {
            get
            {
                if (owner)
                {
                    if ((part == Layer.Case || part == Layer.Board) && local != null) return owner.Atlas;
                    if (part == Layer.Illustration && owner.Art) return owner.Art.texture;
                    if ((part == Layer.Leaf || part == Layer.Stationary) && owner.Outgoing) return owner.Outgoing;
                    if ((part == Layer.Reverse || part == Layer.IndexLeft || part == Layer.IndexRight)
                        && owner.Incoming) return owner.Incoming;
                }
                return Texture2D.whiteTexture;
            }
        }

        private static readonly Color32 Ink = new Color32(47, 21, 36, 255);
        private static readonly Color32 Gold = new Color32(232, 163, 68, 255);
        private static readonly Color32 Paper = new Color32(247, 226, 180, 255);
        private static readonly Color32 Steel = new Color32(152, 146, 163, 255);

        protected override void OnPopulateMesh(VertexHelper vh)
        {
            vh.Clear();
            if (!owner) return;
            mesh = vh;
            area = rectTransform.rect;
            if (area.width <= 0 || area.height <= 0) return;
            float open = owner.OpenAmount;
            float rest = Mathf.Min(area.width / 181f, area.height / 148f);
            scale = Mathf.Lerp(rest * owner.Zoom, area.width*.455f/78, open);
            vertical = Mathf.Lerp(rest * owner.Zoom, area.height*.455f/53, open);
            offset = area.center + owner.Pan * (1 - open);
            hinge = -40 * (1 - open);
            pose = Quaternion.Slerp(Quaternion.Euler(owner.Tilt.y, owner.Tilt.x, -6), Quaternion.identity, open);
            cosine = Mathf.Cos(open * Mathf.PI);
            sine = Mathf.Sin(open * Mathf.PI);
            lift = owner.Settings.thickness * (1 - open);
            if (part == Layer.Leaf || part == Layer.Reverse) { DrawLeaf(); return; }
            if (part == Layer.IndexLeft || part == Layer.IndexRight || part == Layer.Stationary)
            {
                DrawPrintedHalf();
                return;
            }
            if (part == Layer.Illustration) { DrawArt(); return; }
            if (part == Layer.Foil) { DrawFoil(); return; }
            if (part == Layer.Latch) { DrawLatch(open); return; }
            DrawModel(part == Layer.Board);
        }

        private Vector2 Point(float x, float y, float z, bool board = false)
        {
            if (board)
            {
                float dx = x * cosine - z * sine;
                z = x * sine + z * cosine + lift;
                x = dx;
            }
            Vector3 p = pose * new Vector3(x + hinge, y, z - lift * .5f);
            return offset + new Vector2(p.x * scale, p.y * vertical);
        }

        private void Quad(Vector2 a, Vector2 b, Vector2 c, Vector2 d, Color32 shade, Rect uv = default)
        {
            int i = mesh.currentVertCount;
            mesh.AddVert(a, shade, uv.min);
            mesh.AddVert(b, shade, new Vector2(uv.xMin, uv.yMax));
            mesh.AddVert(c, shade, uv.max);
            mesh.AddVert(d, shade, new Vector2(uv.xMax, uv.yMin));
            mesh.AddTriangle(i, i + 1, i + 2);
            mesh.AddTriangle(i, i + 2, i + 3);
        }

        private void Face(float x, float y, float w, float h, float z, Color32 shade, bool board = true)
        {
            Quad(Point(x,y,z,board), Point(x,y+h,z,board),
                Point(x+w,y+h,z,board), Point(x+w,y,z,board), shade);
        }

        private Vector3[] local;
        private Vector2[] uv;
        private int[] indices, order;

        // Keep the imported UV0 and independent rigid board. Project into the
        // masked HUD slot without a second scene camera or runtime colliders.
        internal void Initialize()
        {
            if (part != Layer.Board && part != Layer.Case) return;
            bool board = part == Layer.Board;
            var model = Resources.Load<GameObject>(board ? "BoundTome/TomeBoard" : "BoundTome/TomeBody");
            var filter = model ? model.GetComponentInChildren<MeshFilter>() : null;
            if (!filter || !filter.sharedMesh || !filter.sharedMesh.isReadable) return;
            var source = filter.sharedMesh;
            var material = filter.GetComponent<MeshRenderer>();
            if (!material || !material.sharedMaterial) return;
            if (!owner.UseBinding(material.sharedMaterial)) return;
            uv = source.uv;
            if (uv.Length != source.vertexCount) return;
            indices = source.triangles;
            local = source.vertices;
            // OBJ handedness varies by importer. The long end is always +X.
            float sign = source.bounds.center.x < 0 ? -1 : 1;
            for (int i=0; i<local.Length; i++)
            {
                local[i] *= 16;
                local[i].x *= sign;
            }
            order = new int[indices.Length/3];
            var depths = new float[order.Length];
            for (int j=0; j<order.Length; j++)
            {
                int k=j*3;
                order[j]=k;
                depths[j]=local[indices[k]].z+local[indices[k+1]].z+local[indices[k+2]].z;
            }
            System.Array.Sort(depths,order);
        }

        private void DrawModel(bool board)
        {
            if (local == null)
            {
                if (board) Face(0,-57,82,114,0,cosine<0 ? Paper : owner.Settings.leather);
                else Face(0,-53,78,106,lift,Paper,false);
                return;
            }
            // Sort along the part's LOCAL depth, so small raised details on a
            // tilted board never disappear behind its much larger backing quad.
            float facing = board ? (pose * new Vector3(-sine,0,cosine)).z : 1;
            for (int i=0;i<local.Length;i++)
            {
                Vector3 p = local[i];
                float z = board ? p.z : p.z*lift/24;
                var shade = !owner.HasWrap && uv[i].x < .83f ? owner.Settings.leather : (Color32)Color.white;
                mesh.AddVert(Point(p.x,p.y,z,board),shade,uv[i]);
            }
            for (int j=0; j<order.Length; j++)
            {
                int k=order[facing < 0 ? order.Length-1-j : j];
                mesh.AddTriangle(indices[k],indices[k+1],indices[k+2]);
            }
        }

        private void DrawLatch(float open)
        {
            if (cosine < 0) return;
            if (owner.Art)
            {
                Face(11,-33,64,66,3,Gold);
                Face(13,-31,60,62,4,Ink);
            }
            float latch = 74 + 7 * Mathf.Clamp01(open * 6);
            Face(latch,-8,11,16,3,Ink);
            Face(latch+1,-7,9,14,4,Steel);
            Face(latch+1,-5,8,10,5,Gold);
            Face(latch+3,0,4,3,5,Ink);
            Face(latch+4,-3,2,4,5,Ink);
        }

        private void DrawArt()
        {
            var sprite = owner.Art;
            if (!sprite || cosine <= 0) return;
            // Only rectangular, non-rotated panel artwork uses this UV path.
            Vector4 uv = UnityEngine.Sprites.DataUtility.GetOuterUV(sprite);
            float fit = 58 / Mathf.Max(sprite.rect.width, sprite.rect.height);
            float x = sprite.rect.width * fit * .5f, y = sprite.rect.height * fit * .5f;
            Quad(Point(43-x,-y,4,true),Point(43-x,y,4,true),Point(43+x,y,4,true),
                Point(43+x,-y,4,true),Color.white,Rect.MinMaxRect(uv.x,uv.y,uv.z,uv.w));
        }

        private void DrawFoil()
        {
            if (owner.Settings.foilStrength <= 0 || cosine <= 0 || (!owner.Art && !owner.HasWrap)) return;
            float stripe = 43 + owner.Tilt.x*1.1f + owner.Tilt.y*.5f;
            for (int row=-29; row<29; row+=2)
            {
                int x = Mathf.RoundToInt(stripe + row*.5f);
                for (int j=-2;j<=2;j++)
                {
                    int left = x+j*3;
                    if (left<14 || left>69) continue;
                    Color shade = Color.Lerp(new Color(.4f,1,.85f),new Color(1,.68f,.94f),(j+2)/4f);
                    shade.a = owner.Settings.foilStrength * (1-Mathf.Abs(j)*.4f);
                    Face(left,row,3,2,4,shade);
                }
            }
        }

        private void DrawPrintedHalf()
        {
            bool still = part == Layer.Stationary;
            if (still ? !owner.Outgoing : (!owner.Incoming || owner.Outgoing)) return;
            bool left = still ? owner.Direction > 0 : part == Layer.IndexLeft;
            if (!still && left && cosine >= 0) return;
            const float w = 78, h = 53;
            float side = left ? -1 : 1;
            // On opening, the right half stays on the block, the left rides
            // the inner board. At rest both match the actual .91-scale canvas.
            bool moving = left && !still;
            float edge = moving ? w : w*side;
            float z = moving ? -1 : lift;
            Quad(Point(0,-h,z,moving),Point(0,h,z,moving),Point(edge,h,z,moving),
                Point(edge,-h,z,moving),Color.white,new Rect(.5f,0,.5f*side,1));
        }

        private void DrawLeaf()
        {
            if (!owner.Outgoing || !owner.Incoming) return;
            float t = owner.Turn;
            bool back = part == Layer.Reverse;
            const int strips = 32;
            const float halfWidth = 78;
            const float halfHeight = 53;
            float previous = 0, height = 0;
            for (int i=1; i<=strips; i++)
            {
                float angle = Mathf.PI*t + Mathf.Sin(Mathf.PI*t)*(.5f - (i-.5f)/strips)*1.25f;
                float next = previous + owner.Direction * Mathf.Cos(angle)*halfWidth/strips;
                float peak = height + Mathf.Sin(angle)*halfWidth/strips;
                if ((Mathf.Cos(angle) < 0) == back)
                {
                    float a = halfHeight + height*.045f, b = halfHeight + peak*.045f;
                    float tint = 1 - .25f*Mathf.Sin(angle);
                    float step = owner.Direction*(back ? -.5f : .5f)/strips;
                    Quad(Point(previous,-a,height),Point(previous,a,height),Point(next,b,peak),
                        Point(next,-b,peak),new Color(tint,tint,tint,1),new Rect(.5f+(i-1)*step,0,step,1));
                }
                previous = next;
                height = peak;
            }
        }
    }
}
