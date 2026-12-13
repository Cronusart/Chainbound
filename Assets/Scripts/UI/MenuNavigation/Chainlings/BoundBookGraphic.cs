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
        internal enum Layer { Case, Board, Frame, Illustration, Foil, Leaf, Reverse, Stationary, IndexLeft, IndexRight }
        internal Layer part;
        internal BoundBookPresenter owner;
        private BoundBookStyle Style => owner.Style;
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

        private static readonly Color32 Paper = new Color32(253, 203, 176, 255);

        protected override void OnPopulateMesh(VertexHelper vh)
        {
            vh.Clear();
            if (!owner) return;
            mesh = vh;
            area = rectTransform.rect;
            if (area.width <= 0 || area.height <= 0) return;
            float open = owner.OpenAmount;
            // Reserve the longer tail drop before applying tilt. Retract the
            // hanging portion into the page block as the reading pose settles.
            float rest = Mathf.Min(area.width / (Style.width + Style.depth + 38),
                area.height / (Style.height + 48));
            scale = Mathf.Lerp(rest * owner.Zoom, area.width*owner.ReadingScale*.5f/Style.pageWidth, open);
            vertical = Mathf.Lerp(rest * owner.Zoom, area.height*Style.ReadScale/Style.pageHeight, open);
            offset = area.center + owner.Pan * (1 - open);
            hinge = -Style.width * .5f * (1 - open);
            pose = Quaternion.Slerp(Quaternion.Euler(owner.Tilt.y, owner.Tilt.x, -6), Quaternion.identity, open);
            cosine = Mathf.Cos(open * Mathf.PI);
            sine = Mathf.Sin(open * Mathf.PI);
            lift = Style.depth * (1 - open);
            if (part == Layer.Leaf || part == Layer.Reverse) { DrawLeaf(); return; }
            if (part == Layer.IndexLeft || part == Layer.IndexRight || part == Layer.Stationary)
            {
                DrawPrintedHalf();
                return;
            }
            if (part == Layer.Illustration) { DrawArt(); return; }
            if (part == Layer.Foil) { DrawFoil(); return; }
            if (part == Layer.Frame) { DrawFrame(); return; }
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
            var model = Resources.Load<GameObject>("BoundTome/" + Style.id + (board ? "Board" : "Body"));
            var filter = model ? model.GetComponentInChildren<MeshFilter>() : null;
            if (!filter || !filter.sharedMesh || !filter.sharedMesh.isReadable)
            {
                Debug.LogWarning("Missing or unreadable book mesh: " + Style.id + " / " + part, this);
                return;
            }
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
                if (board) Face(0,-Style.height*.5f,Style.width,Style.height,0,cosine<0 ? Paper : Style.Trim(-1));
                else Face(0,-Style.pageHeight*.5f,Style.pageWidth,Style.pageHeight,lift,Paper,false);
                return;
            }
            // Sort along the part's LOCAL depth, so small raised details on a
            // tilted board never disappear behind its much larger backing quad.
            float facing = board ? (pose * new Vector3(-sine,0,cosine)).z : 1;
            for (int i=0;i<local.Length;i++)
            {
                Vector3 p = local[i];
                if (!board && p.y < -Style.height*.5f)
                {
                    p = owner.Cloth.Bend(p,Style.height*.5f,Style.pageWidth);
                    p.y = Mathf.Lerp(p.y,-Style.height*.5f,owner.OpenAmount);
                }
                float z = board ? p.z : p.z*lift/Style.depth;
                mesh.AddVert(Point(p.x,p.y,z,board),Color.white,uv[i]);
            }
            for (int j=0; j<order.Length; j++)
            {
                int k=order[facing < 0 ? order.Length-1-j : j];
                mesh.AddTriangle(indices[k],indices[k+1],indices[k+2]);
            }
        }

        private void DrawFrame()
        {
            if (cosine <= 0 || !owner.Art) return;
            float r = Style.PanelRadius;
            float x = Style.PanelCenter;
            Face(x-r-2,-r-2,2*r+4,2*r+4,3,Style.Trim(37));
            Face(x-r-1,-r-1,2*r+2,2*r+2,4,Style.Trim(36));
        }

        private void DrawArt()
        {
            var sprite = owner.Art;
            if (!sprite || cosine <= 0) return;
            // Only rectangular, non-rotated panel artwork uses this UV path.
            Vector4 uv = UnityEngine.Sprites.DataUtility.GetOuterUV(sprite);
            float center = Style.PanelCenter;
            float fit = 2 * Style.PanelRadius / Mathf.Max(sprite.rect.width, sprite.rect.height);
            float x = sprite.rect.width * fit * .5f, y = sprite.rect.height * fit * .5f;
            Quad(Point(center-x,-y,4,true),Point(center-x,y,4,true),Point(center+x,y,4,true),
                Point(center+x,-y,4,true),Color.white,Rect.MinMaxRect(uv.x,uv.y,uv.z,uv.w));
        }

        private void DrawFoil()
        {
            if (owner.Settings.foilStrength <= 0 || cosine <= 0 || (!owner.Art && !owner.HasWrap)) return;
            int radius = Mathf.FloorToInt(Style.PanelRadius);
            float stripe = Style.PanelCenter + owner.Tilt.x*1.1f + owner.Tilt.y*.5f;
            for (int row=-radius; row<radius; row+=2)
            {
                int x = Mathf.RoundToInt(stripe + row*.5f);
                for (int j=-2;j<=2;j++)
                {
                    int left = x+j*3;
                    if (left<Style.PanelCenter-radius || left+3>Style.PanelCenter+radius) continue;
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
            float w = Style.pageWidth, h = Style.pageHeight*.5f;
            float side = left ? -1 : 1;
            // On opening, the right half stays on the block, the left rides
            // the inner board. At rest both match the live dossier canvas.
            bool moving = left && !still;
            float edge = moving ? w : w*side;
            float z = moving ? -1 : lift;
            Quad(Point(0,-h,z,moving),Point(0,h,z,moving),Point(edge,h,z,moving),
                Point(edge,-h,z,moving),Color.white,new Rect(.5f,0,.5f*side,1));
        }

        // u runs from the sewn edge to the free edge; v from tail to head.
        // The lower outer corner moves first. Each strip retains its arc
        // length as the bend travels toward the spine, then flattens.
        internal static float RollAngle(float t, float u, float v)
        {
            float delay = .55f*(1-u) + .23f*v*u;
            return Mathf.PI * Mathf.SmoothStep(0,1,(t-delay)/.45f);
        }

        private void DrawLeaf()
        {
            if (!owner.Outgoing || !owner.Incoming) return;
            float t = owner.Turn;
            bool back = part == Layer.Reverse;
            const int strips = 32, rows = 12;
            float halfWidth = Style.pageWidth;
            float halfHeight = Style.pageHeight*.5f;
            float dx = owner.Direction * halfWidth / strips;
            float step = owner.Direction*(back ? -.5f : .5f)/strips;
            for (int row=0; row<rows; row++)
            {
                float v = (float)row/rows;
                float y = (2*v-1)*halfHeight;
                Vector2 low = new Vector2(0,y);
                Vector2 high = new Vector2(0,y+2*halfHeight/rows);
                for (int col=0; col<strips; col++)
                {
                    float u = (col+.5f)/strips;
                    float a = RollAngle(t,u,v), b = RollAngle(t,u,(row+1f)/rows);
                    float ca = Mathf.Cos(a), cb = Mathf.Cos(b);
                    float sa = Mathf.Sin(a), sb = Mathf.Sin(b);
                    float rise = halfWidth*.105f/strips;
                    // Ease the projected rise near the head to keep the
                    // turning corner below the HUD even on the widest style.
                    Vector2 nextLow = low + new Vector2(dx*ca,rise*sa*(1-.65f*v));
                    Vector2 nextHigh = high + new Vector2(dx*cb,rise*sb*(1-.65f*((row+1f)/rows)));
                    if ((ca+cb < 0) == back)
                    {
                        float tint = 1-.16f*(sa+sb);
                        Quad(Point(low.x,low.y,0),Point(high.x,high.y,0),
                            Point(nextHigh.x,nextHigh.y,0),Point(nextLow.x,nextLow.y,0),
                            new Color(tint,tint,tint,1),new Rect(.5f+col*step,v,step,1f/rows));
                    }
                    low = nextLow;
                    high = nextHigh;
                }
            }
        }
    }
}
