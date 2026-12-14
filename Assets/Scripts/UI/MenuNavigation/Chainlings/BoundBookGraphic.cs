using UnityEngine;
using System.Collections.Generic;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// Orthographic, grid-authored book in canvas space. The board and leaf share
    /// the same hinge. Inspection uses a shared depth target for both imported parts.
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
                    if (part == Layer.Case && owner.InspectionSurface) return owner.InspectionSurface;
                    if ((part == Layer.Case || part == Layer.Board) && local != null) return owner.Atlas;
                    if (part == Layer.Illustration && owner.Art) return owner.Art.texture;
                    if (inkTexture) return inkTexture;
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
            scale = Mathf.Lerp(rest * owner.Zoom, area.width*Style.ReadScale*.5f/Style.pageWidth, open);
            vertical = Mathf.Lerp(rest * owner.Zoom, area.height*Style.ReadScale/Style.pageHeight, open);
            offset = area.center + owner.Pan * (1 - open);
            hinge = -Style.width * .5f * (1 - open);
            pose = Quaternion.Slerp(Quaternion.Euler(owner.Tilt.y, owner.Tilt.x, -6), Quaternion.identity, open);
            cosine = Mathf.Cos(open * Mathf.PI);
            sine = Mathf.Sin(open * Mathf.PI);
            lift = Style.depth * (1 - open);
            if ((int)part >= (int)Layer.Leaf)
            {
                if (ink != null) DrawInk();
                return;
            }
            if (part == Layer.Illustration) { DrawArt(); return; }
            if (part == Layer.Foil) { DrawFoil(); return; }
            if (part == Layer.Frame) { DrawFrame(); return; }
            if (owner.InspectionSurface)
            {
                if (part == Layer.Case)
                    Quad(area.min,new Vector2(area.xMin,area.yMax),area.max,
                        new Vector2(area.xMax,area.yMin),Color.white,new Rect(0,0,1,1));
                return;
            }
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
            uv = source.uv;
            if (uv.Length != source.vertexCount || !owner.HasAtlas) return;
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

        internal int SurfaceCount => local?.Length ?? 0;

        internal void AppendSurface(List<Vector2> texcoords,List<int> triangles)
        {
            int start=texcoords.Count;
            texcoords.AddRange(uv);
            foreach (int i in indices) triangles.Add(i+start);
        }

        internal void ProjectClosed(Vector3[] points,int start,Quaternion tilt,Vector2 factor,Vector2 pan)
        {
            bool front=part==Layer.Board;
            float half=Style.height*.5f;
            var center=new Vector3(-Style.width*.5f,0,(front ? .5f : -.5f)*Style.depth);
            for (int i=0;i<local.Length;i++)
            {
                var v=local[i];
                if (!front)
                {
                    v=SeatSpine(v,Style.depth);
                    if (v.y < -half) v=owner.Cloth.Bend(v,half,Style.pageWidth);
                }
                var p=tilt*(v+center);
                points[start+i]=new Vector3(p.x*factor.x+pan.x,p.y*factor.y+pan.y,.5f-p.z/512f);
            }
        }

        // The stock body stops at the top of the page block. The hinge
        // bands sit on the upper surface of the 3-tick board. Extend only
        // the binding. Its inner lip ends at x=1; seat it at x=0 so it
        // meets the board without a coplanar overlap. Paper starts at x=0.
        internal static Vector3 SeatSpine(Vector3 p,float depth)
        {
            if ((p.x<-.001f || Mathf.Abs(p.x-1)<.001f) && Mathf.Abs(p.z-depth)<.001f)
            {
                p.x=Mathf.Min(0,p.x);
                p.z+=3;
            }
            return p;
        }

        private void DrawModel(bool board)
        {
            if (local == null)
            {
                DrawBackupCase(board);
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
                if (!board) p=SeatSpine(p,Style.depth);
                float z = board ? p.z : p.z*lift/Style.depth;
                mesh.AddVert(Point(p.x,p.y,z,board),Color.white,uv[i]);
            }
            for (int j=0; j<order.Length; j++)
            {
                int k=order[facing < 0 ? order.Length-1-j : j];
                mesh.AddTriangle(indices[k],indices[k+1],indices[k+2]);
            }
        }

        // Even if an external OBJ is unreadable, keep matching boards,
        // a page block with depth, raised ribs and the moving hinge.
        private void DrawBackupCase(bool board)
        {
            float h=Style.height*.5f, w=Style.width;
            float p=Style.pageHeight*.5f, edge=Style.pageWidth;
            if (board)
            {
                Face(0,-h,w,2*h,0,Style.Trim(-1));
                if (cosine<0) { Face(0,-p,edge,2*p,-1,Paper); return; }
                Face(2,-h,3,2*h,1,Style.Trim(2));
                for (int i=0;i<4;i++)
                {
                    float x=i<2 ? 6 : w-8, y=i%2==0 ? h-8 : -h;
                    Face(x,y,8,8,2,Style.Trim(13));
                    Face(x+2,y+2,3,3,3,Style.Trim(14));
                }
                return;
            }
            Face(0,-h,w,2*h,0,Style.Trim(-1),false);
            for (int side=0; side<2; ++side)
            {
                float y=side==0 ? -p : p;
                Quad(Point(0,y,0),Point(0,y,lift),Point(edge,y,lift),Point(edge,y,0),Style.Trim(5));
                float x=side==0 ? 0 : edge;
                Quad(Point(x,-p,0),Point(x,p,0),Point(x,p,lift),Point(x,-p,lift),Style.Trim(6));
            }
            Face(0,-p,edge,2*p,lift,Paper,false);
            Quad(Point(-4,-h,0),Point(-4,h,0),Point(-4,h,lift),Point(-4,-h,lift),Style.Trim(2));
            Face(-4,-h,5,2*h,lift,Style.Trim(18),false);
            for (int i=0; i<5; ++i)
                Face(-6,(i-2)*h*.4f,8,3,lift,Style.Trim(17),false);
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

        // u runs from the sewn edge to the free edge; v from tail to head.
        // The lower outer corner moves first. Each strip retains its arc
        // length as the bend travels toward the spine, then flattens.
        internal static float RollAngle(float t, float u, float v)
        {
            float delay = .55f*(1-u) + .23f*v*u;
            return Mathf.PI * Mathf.SmoothStep(0,1,(t-delay)/.45f);
        }

        // Each batch has a single source texture/material, including TMP font
        // atlases. Positions are normalized from the gutter to the fore-edge.
        private Texture inkTexture;
        private List<UIVertex> ink;
        private Vector2[] grid;

        internal void SetInk(List<UIVertex> vertices, Material source, Texture texture)
        {
            ink = vertices;
            inkTexture = texture;
            material = source;
            SetAllDirty();
        }

        private void DrawInk()
        {
            bool left = part == Layer.IndexLeft;
            bool back = part == Layer.Reverse;
            bool rolling = part == Layer.Leaf || back;
            // In inspection the case already includes the front board. The
            // index is drawn after that composite but before the hinged board.
            // Keep it underneath until the hinge actually leaves its seat.
            if (part == Layer.IndexRight && owner.OpenAmount <= 0) return;
            if (left && cosine >= 0) return;
            float w = Style.pageWidth, h = Style.pageHeight;
            if (rolling)
            {
                grid ??= new Vector2[33*13];
                // Both sides use identical grid positions. Only the outward
                // face for a given strip contributes its original ink.
                for (int row=0; row<=12; row++)
                {
                    float v = row/12f;
                    int j = row*33;
                    grid[j] = new Vector2(0,(v-.5f)*h);
                    for (int col=0; col<32; col++)
                    {
                        float angle = RollAngle(owner.Turn,(col+.5f)/32,v);
                        grid[j+1] = grid[j] + new Vector2(owner.Direction*Mathf.Cos(angle),
                            .105f*(1-.65f*v)*Mathf.Sin(angle))*(w/32);
                        ++j;
                    }
                }
            }
            for (int i=0; i<ink.Count; i+=3)
            {
                int first = mesh.currentVertCount;
                if (rolling)
                {
                    var mid = (ink[i].position+ink[i+1].position+ink[i+2].position)/3;
                    // Use the same facing decision for paper, text and icons,
                    // irrespective of the tessellation of each side.
                    int cell = Mathf.Clamp((int)(mid.y*12),0,11)*33 + Mathf.Clamp((int)(mid.x*32),0,31);
                    float dx = grid[cell+1].x-grid[cell].x + grid[cell+34].x-grid[cell+33].x;
                    if ((dx*owner.Direction < 0) != back) continue;
                }
                for (int n=i; n<i+3; ++n)
                {
                    var vertex = ink[n];
                    float u = Mathf.Clamp01(vertex.position.x), v = Mathf.Clamp01(vertex.position.y);
                    if (rolling)
                    {
                        float x = u*32, y = v*12;
                        int col = Mathf.Min(31,(int)x), row = Mathf.Min(11,(int)y);
                        int j = row*33+col;
                        Vector2 p = Vector2.Lerp(Vector2.Lerp(grid[j],grid[j+1],x-col),
                            Vector2.Lerp(grid[j+33],grid[j+34],x-col),y-row);
                        vertex.position = Point(p.x,p.y,0);
                        float shade = 1-.3f*Mathf.Sin(RollAngle(owner.Turn,u,v));
                        vertex.color = (Color)vertex.color * new Color(shade,shade,shade,1);
                    }
                    else
                    {
                        float side = part == Layer.Stationary ? -owner.Direction : 1;
                        vertex.position = Point(side*w*u,(v-.5f)*h,left ? -1 : lift,left);
                    }
                    mesh.AddVert(vertex);
                }
                mesh.AddTriangle(first,first+1,first+2);
            }
        }
    }
}