using UnityEngine;
using System.Collections.Generic;

namespace Chainbound.Hub
{
    // Local-space bow points along +X, matching the existing harbor galleys.
    public sealed class ShipModel : MonoBehaviour
    {
        public static readonly string[] Slots = { "Hull", "Sail", "Bow", "Deck", "Pennant" };
        private static Mesh cutter, shoal, canvas;
        private static readonly Color Wood = new Color32(97,58,42,255), Rail = new Color32(223,175,112,255);
        private static readonly Color Teal = new Color32(38,147,149,255), Ivory = new Color32(246,228,184,255);
        private Transform pieces;
        private string signature;

        public static ShipModel Create(Transform parent)
        {
            var model=new GameObject("Personal ship").AddComponent<ShipModel>();
            model.transform.SetParent(parent,false);
            return model;
        }

        public void Show(ShipLook look, int stage=4, string highlight="")
        {
            if (look==null) { gameObject.SetActive(false); return; }
            gameObject.SetActive(true);
            string key=string.Join("|",look.hull,look.sail,look.pennant,stage,highlight);
            if (key==signature) return;
            signature=key;
            if (pieces!=null) { pieces.gameObject.SetActive(false); ReleaseVisual(pieces.gameObject); }
            pieces=new GameObject("Fittings").transform;
            pieces.SetParent(transform,false);
            var sockets=new Transform[Slots.Length];
            for (int i=0;i<Slots.Length;i++) {
                sockets[i]=new GameObject(Slots[i]).transform;
                sockets[i].SetParent(pieces,false);
            }
            if (stage<2) return;
            bool shallow=look.hull=="shoalrunner";
            Color paint=shallow?Teal:Wood;
            if (!cutter) cutter=Hull(false);
            if (!shoal) shoal=Hull(true);
            MeshPart(sockets[0],shallow?shoal:cutter,Focus(paint,highlight,"Hull"));
            for(int i=-2;i<=2;i++) {
                float x=i*0.84f;
                Block(sockets[0],new Vector3(x,.45f,0),new Vector3(.78f,.13f,1.6f-Mathf.Abs(i)*.17f),shallow?Rail:Color.Lerp(Wood,Rail,(i+2)*.18f),shallow?0:i*1.8f);
            }
            Block(sockets[2],new Vector3(2.45f,.7f,0),new Vector3(.65f,.22f,.25f),Focus(Rail,highlight,"Bow"),-18);
            Block(sockets[3],new Vector3(-1.55f,.68f,0),new Vector3(.68f,.4f,.64f),Focus(Wood,highlight,"Deck"));
            if (stage<3) return;
            Block(sockets[1],new Vector3(.12f,1.6f,0),new Vector3(.13f,2.6f,.13f),Rail,shallow?0:5);
            Block(sockets[1],new Vector3(.12f,2.62f,0),new Vector3(.11f,.12f,2.35f),Wood);
            if (!canvas) canvas=SailMesh();
            Color cloth=look.sail switch { "tide"=>Teal,"ember"=>new Color32(198,86,64,255),"moss"=>new Color32(121,155,89,255),_=>Ivory };
            MeshPart(sockets[1],canvas,Focus(cloth,highlight,"Sail"));
            if (!shallow) {
                Block(sockets[1],new Vector3(.48f,1.86f,.49f),new Vector3(.09f,.43f,.52f),Color.Lerp(cloth,Wood,.55f),5);
                Block(sockets[1],new Vector3(.15f,.83f,0),new Vector3(.24f,.14f,.24f),Wood);
                foreach(int side in new[]{-1,1})
                    Block(sockets[0],new Vector3(-.85f,.26f,side*.92f),new Vector3(.33f,.32f,.12f),Color.gray,12);
            }
            if (look.pennant!="bare" && !string.IsNullOrEmpty(look.pennant)) {
                Block(sockets[4],new Vector3(-.31f,2.98f,0),new Vector3(.94f,.34f,.07f),Focus(look.pennant=="regatta"?new Color32(229,155,49,255):Teal,highlight,"Pennant"));
                Block(sockets[4],new Vector3(-.22f,2.98f,0),new Vector3(.18f,.22f,.085f),Ivory,45);
            }
        }

        private static Color Focus(Color color,string selected,string slot) =>
            selected==slot ? Color.Lerp(color,Color.white,.24f) : color;

        public static GameObject Block(Transform parent,Vector3 at,Vector3 size,Color color,float tilt=0)
        {
            var go=GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.transform.SetParent(parent,false);
            go.transform.localPosition=at; go.transform.localScale=size;
            go.transform.localRotation=Quaternion.Euler(0,0,tilt);
            var collider=go.GetComponent<Collider>(); collider.enabled=false; ReleaseVisual(collider);
            Tint(go.GetComponent<Renderer>(),color);
            return go;
        }
        internal static void ReleaseVisual(Object visual)
        {
            if(Application.isPlaying) Destroy(visual);
            else DestroyImmediate(visual);
        }
        public static void Tint(Renderer r, Color color)
        {
            var block=new MaterialPropertyBlock();
            block.SetColor("_BaseColor",color); block.SetColor("_Color",color); r.SetPropertyBlock(block);
        }
        private static void MeshPart(Transform parent,Mesh mesh,Color color)
        {
            var go=Block(parent,Vector3.zero,Vector3.one,color);
            go.GetComponent<MeshFilter>().sharedMesh=mesh;
        }
        private static Mesh Hull(bool shallow)
        {
            var vertices=new List<Vector3>(); var triangles=new List<int>();
            float[] stations={-2.65f,-1.75f,.6f,1.8f,2.8f};
            float[] widths={.35f,.95f,1.05f,.78f,.035f};
            for(int i=0;i<stations.Length;i++) {
                float x=stations[i], w=widths[i]*(shallow?1.1f:1), lip=.5f+(i==0||i==4?.27f:0);
                vertices.Add(new Vector3(x,lip,-w)); vertices.Add(new Vector3(x,-.04f,-w*.77f));
                vertices.Add(new Vector3(x,shallow?-.14f:-.45f,0)); vertices.Add(new Vector3(x,-.04f,w*.77f));
                vertices.Add(new Vector3(x,lip,w));
            }
            for(int i=0;i<4;i++) for(int j=0;j<5;j++) {
                int a=5*i+j,b=5*i+(j+1)%5;
                triangles.AddRange(new[]{a,a+5,b+5,a,b+5,b});
            }
            for(int j=1;j<4;j++) triangles.AddRange(new[]{0,j,j+1,20,21+j,20+j});
            return MakeMesh(vertices.ToArray(),triangles.ToArray());
        }
        private static Mesh SailMesh()
        {
            var points=new List<Vector3>(); var indices=new List<int>();
            for(int y=0;y<3;y++) for(int z=0;z<3;z++) {
                points.Add(new Vector3(.13f+(y==1?.32f:0)+(z==1?.17f:0),1.19f+y*.69f,(z-1)*(.81f+y*.13f)));
                if(y>0 && z>0){ int n=points.Count-1; indices.AddRange(new[]{n-4,n-3,n,n-4,n,n-1,n,n-3,n-4,n-1,n,n-4}); }
            }
            return MakeMesh(points.ToArray(),indices.ToArray());
        }
        private static Mesh MakeMesh(Vector3[] points,int[] indices)
        {
            var mesh=new Mesh { vertices=points, triangles=indices }; mesh.RecalculateNormals(); mesh.RecalculateBounds(); return mesh;
        }
    }
}
