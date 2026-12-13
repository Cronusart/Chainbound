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
        internal enum Layer { Case, Illustration, Foil, Leaf }
        internal Layer part;
        internal BoundBookPresenter owner;
        private VertexHelper mesh;
        private Rect area;
        private Quaternion pose;
        private float scale, hinge, cosine, sine, lift;
        private Vector2 offset;

        public override Texture mainTexture =>
            part == Layer.Illustration && owner && owner.Art ? owner.Art.texture : Texture2D.whiteTexture;

        private static readonly Color32 Ink = new Color32(47, 21, 36, 255);
        private static readonly Color32 Gold = new Color32(232, 163, 68, 255);
        private static readonly Color32 Light = new Color32(255, 226, 148, 255);
        private static readonly Color32 Paper = new Color32(247, 226, 180, 255);
        private static readonly Color32 Edge = new Color32(169, 108, 74, 255);
        private static readonly Color32 Steel = new Color32(152, 146, 163, 255);

        protected override void OnPopulateMesh(VertexHelper vh)
        {
            vh.Clear();
            if (!owner) return;
            mesh = vh;
            area = rectTransform.rect;
            float open = owner.OpenAmount;
            float rest = Mathf.Min(area.width / 181f, area.height / 148f);
            scale = Mathf.Lerp(rest * owner.Zoom, Mathf.Min(area.width / 170, area.height / 128), open);
            offset = area.center + owner.Pan * (1 - open);
            hinge = -40 * (1 - open);
            pose = Quaternion.Slerp(Quaternion.Euler(owner.Tilt.y, owner.Tilt.x, -6), Quaternion.identity, open);
            cosine = Mathf.Cos(open * Mathf.PI);
            sine = Mathf.Sin(open * Mathf.PI);
            lift = owner.Settings.thickness * (1 - open);
            if (part == Layer.Leaf) { DrawLeaf(); return; }
            if (part == Layer.Illustration) { DrawArt(); return; }
            if (part == Layer.Foil) { DrawFoil(); return; }
            DrawCase(open);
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
            return offset + new Vector2(p.x, p.y) * scale;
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

        private void DrawCase(float open)
        {
            Color32 hide = owner.Settings.leather;
            Face(-2,-57,84,114,-3,Ink,false);
            Face(-1,-56,82,112,-2,hide,false);
            // The page block keeps its bottom board planted while the spine settles.
            for (int i = 0; i < 18; i++)
            {
                float z = lift * i / 18f;
                Face(0,-53 + i % 3,78 - i % 2,106 - i % 3,z,i % 4 == 0 ? Edge : Paper,false);
            }
            Face(0,-53,78,106,lift,Paper,false);
            for (int i = 0; i < 2; i++)
            {
                float x = 14 + 11*i;
                Color32 ribbon = i == 0 ? new Color32(33,158,149,255) : new Color32(180,44,61,255);
                Face(x,-62+i*3,8,10-i*3,0,Ink,false);
                Face(x+1,-62+i*3,6,10-i*3,0,ribbon,false);
                Face(x,-64+i*3,3,3,0,ribbon,false);
                Face(x+5,-64+i*3,3,3,0,ribbon,false);
            }
            for (int i = 0; i <= 16; i++)
            {
                float z = lift*i/16;
                Face(-4,-56,6,112,z,hide,false);
                for (int j = 0; j < 5; j++)
                {
                    float y = j*24-51;
                    Face(-6,y,9,6,z,Ink,false);
                    Face(-6,y+2,9,3,z,hide,false);
                    Face(-6,y+4,9,1,z,Gold,false);
                }
            }
            Face(0,-57,82,114,0,Ink);
            Face(0,-56,81,112,1,hide);
            if (cosine < 0)
            {
                Face(0,-53,78,106,0,Paper);
                Face(0,-53,2,106,0,Edge);
                return;
            }
            Face(2,-55,1,110,2,Ink);
            Face(4,-55,1,110,2,Edge);
            for (int i = 0; i < 5; i++)
            {
                int y = i*24-51;
                Face(-5,y,12,6,2,Ink);
                Face(-5,y+1,11,4,3,hide);
                Face(-5,y+4,11,1,3,Gold);
            }
            for (int i = 0; i < 25; i++)
            {
                Face(9,i*4-49,1,2,2,Edge);
                Face(76,i*4-49,1,2,2,Edge);
                Face(11 + i*13%62, i%2 == 0 ? 39+i%12 : -48+i%10, 1+i%3,1,2,Edge);
            }
            for (int i = 0; i < 4; i++)
            {
                bool right = i%2 != 0;
                bool upper = i >= 2;
                for (int k = 0; k < 14; k++)
                    Face(right ? 68+k : 7, upper ? 56-k : -57+k, 14-k,1,3,
                        k == 0 ? Ink : k == 1 ? Light : Steel);
                Face(right ? 75 : 11, upper ? 49 : -53,3,3,4,Ink);
                Face(right ? 75 : 11, upper ? 50 : -52,2,2,4,Gold);
            }
            Face(11,-33,64,66,2,Ink);
            Face(12,-32,62,64,2,Gold);
            Face(13,-31,60,62,2,Ink);
            for (int i = -1; i <= 1; i+=2)
            {
                Face(26,i*43,34,1,2,Gold);
                for(int j=-4;j<=4;j++)
                    Face(39+Mathf.Abs(j),i*43+j,9-2*Mathf.Abs(j),1,2,j>0?Light:Gold);
                Face(42,i*43-1,3,3,2,Ink);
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
            Quad(Point(43-x,-y,2,true),Point(43-x,y,2,true),Point(43+x,y,2,true),
                Point(43+x,-y,2,true),Color.white,Rect.MinMaxRect(uv.x,uv.y,uv.z,uv.w));
        }

        private void DrawFoil()
        {
            if (owner.Settings.foilStrength <= 0 || cosine <= 0 || !owner.Art) return;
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
                    Face(left,row,3,2,2,shade);
                }
            }
        }

        private void DrawLeaf()
        {
            float t = owner.Turn;
            if (t <= 0 || t >= 1) return;
            const int strips = 28;
            float previous = 0, height = 0;
            for (int i=1; i<=strips; i++)
            {
                float angle = Mathf.PI*t + Mathf.Sin(Mathf.PI*t)*(.5f - (i-.5f)/strips)*1.25f;
                float next = previous + owner.Direction * Mathf.Cos(angle)*78/strips;
                float peak = height + Mathf.Sin(angle)*78/strips;
                // Slight perspective on the raised edge, zero displacement at rest.
                float a = 53 + height*.07f, b = 53 + peak*.07f;
                Color shade = Color.Lerp(Paper, Edge, .4f*Mathf.Sin(angle));
                // Expose the live ink at the ends instead of flashing a blank half-sheet.
                shade.a = Mathf.SmoothStep(0,1,Mathf.Min(t,1-t)*5);
                Quad(Point(previous,-a,height),Point(previous,a,height),Point(next,b,peak),
                    Point(next,-b,peak),shade);
                previous = next;
                height = peak;
            }
        }
    }
}
