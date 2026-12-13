using System;
using System.Collections;
using System.Collections.Generic;
using System.Threading.Tasks;
using Chainbound.Combat;
using TMPro;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Chainbound.Hub
{
    public sealed class ShipWorld : MonoBehaviour
    {
        [Serializable] private class Location { public string scene,anchor,id,label; public float x,z; }
        [Serializable] private class Locations { public Location[] locations; }
        private ShipModel slip;
        private Vector3 cradle, waterline;
        private bool launching;
        private string profile;
        private bool reading, returning;
        private float nextRead;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        private static void Register()
        {
            SignalJam.UI.MenuNavigation.ArenaEntryScreen.CheckHarborAccess = async () =>
            {
                var profile = ShipProfile.ProfileId;
                var config = await HubConfigClient.RefreshAsync();
                return HubBuild.Enabled && profile == ShipProfile.ProfileId && config?.QueueOpen == true;
            };
            SceneManager.sceneLoaded-=Loaded;
            SceneManager.sceneLoaded+=Loaded;
        }
        private static void Loaded(Scene scene,LoadSceneMode mode)
        {
            if(scene.name!="Loomville" && scene.name!="Sewers" && scene.name!="SocialLobby" && scene.name!="GlasswaterShoals") return;
            var go=new GameObject("Shipyard"); SceneManager.MoveGameObjectToScene(go,scene);
            go.AddComponent<ShipWorld>().Populate(scene);
        }
        private void Populate(Scene scene)
        {
            if(scene.name=="GlasswaterShoals"){BuildLanding();return;}
            var data=Resources.Load<TextAsset>("Ships/DockLocations");
            var anchors=new Dictionary<string,Transform>();
            foreach(var loc in JsonUtility.FromJson<Locations>(data.text).locations)
                if(loc.scene==scene.name) anchors[loc.anchor]=null;
            foreach(var root in scene.GetRootGameObjects())
                foreach(var t in root.GetComponentsInChildren<Transform>(true))
                    if(anchors.ContainsKey(t.name)) anchors[t.name]=t;
            foreach(var loc in JsonUtility.FromJson<Locations>(data.text).locations) {
                if(loc.scene!=scene.name || !anchors.TryGetValue(loc.anchor,out var t) || !t) continue;
                Vector3 at=t.position+new Vector3(loc.x,0,loc.z);
                if(loc.id=="slip"){
                    slip=ShipModel.Create(transform);slip.transform.position=at;slip.transform.localScale=Vector3.one*2.5f;
                    cradle=at;
                    waterline=at+Vector3.down*1.6f+Vector3.forward*2.5f;
                    RefreshSlip();
                } else Mark(at,loc.id,loc.label);
            }
        }
        private void OnEnable()=>ShipProfile.Changed+=RefreshSlip;
        private void OnDisable()=>ShipProfile.Changed-=RefreshSlip;
        private void RefreshSlip()
        {
            var s=ShipProfile.Current;
            if(!slip) return;
            slip.Show(s!=null && s.stage>=2?s:null,s?.stage ?? 0);
            if (s?.stage==4) launching=true;
            else { launching=false; slip.transform.position=cradle; }
        }
        private void Update()
        {
            if(launching && slip) slip.transform.position=Vector3.MoveTowards(slip.transform.position,waterline,Time.deltaTime*3);
            if(profile!=ShipProfile.ProfileId){profile=ShipProfile.ProfileId; RefreshSlip();nextRead=0;}
            if(!reading && !string.IsNullOrEmpty(profile) && ShipProfile.Current==null && Time.unscaledTime>=nextRead)_=Read();
            if(gameObject.scene.name=="GlasswaterShoals" && !returning && ShipProfile.Current!=null &&
                (!ShipProfile.Current.shoalrunner || ShipProfile.Current.port!="shoals")) ReturnSafely();
        }
        private async Task Read()
        {
            reading=true; nextRead=Time.unscaledTime+10;
            try {await ShipProfile.Read();} catch(Exception){if(this && gameObject.scene.name=="GlasswaterShoals") ReturnSafely();}
            finally{reading=false;}
        }

        private void Mark(Vector3 at,string id,string label)
        {
            var marker=new GameObject(label); marker.transform.SetParent(transform,false);marker.transform.position=at;
            marker.AddComponent<ShipDockPoint>().Configure(id,label);
        }
        private void BuildLanding()
        {
            Color sand=new Color32(220,194,143,255),water=new Color32(34,124,143,255);
            Ground("Glasswater",new Vector3(0,-2,0),new Vector3(190,1,180),water,false);
            Ground("Shoal",new Vector3(0,-.55f,0),new Vector3(28,1,21),sand,true);
            Ground("Landing pier",new Vector3(-14,.1f,0),new Vector3(8,.4f,3),new Color32(129,90,55,255),true);
            foreach(var at in new[]{new Vector3(5,.75f,5),new Vector3(8,.65f,4),new Vector3(6,.9f,7)}){
                var stone=Ground("Sea glass",at,new Vector3(1.25f,2,1.15f),new Color32(92,194,177,255),true);
                stone.transform.Rotate(12,34,-15);
            }
            // Clear perimeter keeps the player on dry land.
            foreach(int sign in new[]{-1,1}){
                Barrier(new Vector3(0,2,sign*10.6f),new Vector3(38,6,.4f));
                Barrier(new Vector3(sign*17.8f,2,0),new Vector3(.4f,6,22));
            }
            Ground("West sand shelf",new Vector3(-15,-.55f,0),new Vector3(6,1,21),sand,true);
            Ground("East sand shelf",new Vector3(15,-.55f,0),new Vector3(6,1,21),sand,true);
            var spawn=new GameObject("Glasswater landing");SceneManager.MoveGameObjectToScene(spawn,gameObject.scene);
            spawn.transform.position=new Vector3(-10,1,0);
            var point=spawn.AddComponent<SpawnPoint>();point.ConfigureRuntimeSpawnId("shoals_landing");point.ForceReRegister();
            Mark(new Vector3(-12,.5f,0),"return","Passage to Loomville");
            Mark(new Vector3(6,0,3),"survey","Survey the glasswater beacon");
            var lamp=new GameObject("Island sun");lamp.transform.SetParent(transform,false);
            var light=lamp.AddComponent<Light>();light.type=LightType.Directional;light.intensity=1.25f;lamp.transform.rotation=Quaternion.Euler(48,-35,0);
            if(!Camera.main){
                var go=new GameObject("Shoals camera");go.transform.SetParent(transform,false);go.tag="MainCamera";
                var camera=go.AddComponent<Camera>();camera.orthographic=true;camera.orthographicSize=15;
                go.transform.localPosition=new Vector3(0,33,-28);go.transform.LookAt(Vector3.zero);
            }
        }
        private GameObject Ground(string title,Vector3 at,Vector3 size,Color color,bool solid)
        {
            var go=GameObject.CreatePrimitive(PrimitiveType.Cube);go.name=title;go.transform.SetParent(transform,false);
            go.transform.localPosition=at;go.transform.localScale=size;go.GetComponent<Collider>().enabled=solid;
            ShipModel.Tint(go.GetComponent<Renderer>(),color);return go;
        }
        private void Barrier(Vector3 at,Vector3 size)
        {
            var go=new GameObject("Shore boundary");go.transform.SetParent(transform,false);go.transform.localPosition=at;go.AddComponent<BoxCollider>().size=size;
        }
        public void ReturnSafely(){if(!returning)StartCoroutine(ReturnWhenReady());}
        private IEnumerator ReturnWhenReady()
        {
            returning=true;
            while(SceneLoader.Instance && SceneLoader.Instance.IsTransitioning) yield return null;
            if(!Travel("loomville")) SceneManager.LoadScene("Loomville");
        }
        public static bool Travel(string port)
        {
            string scene=port switch {"harbor"=>"SocialLobby","shoals"=>"GlasswaterShoals",_=>"Loomville"};
            string spawn=port=="loomville"?"harbor_1":port=="shoals"?"shoals_landing":"";
            return SceneLoader.Instance && SceneLoader.Instance.RequestTransition(new SceneTransitionRequest(scene,spawn,sourceId:"Ferryman"));
        }
    }
    public sealed class ShipDockPoint : MonoBehaviour,IInteractable
    {
        private string id,title,feedback,skipper;
        private ShipLook exhibited;
        public void Describe(ShipLook look,string owner){exhibited=look;skipper=owner;}
        private TMP_Text label;
        private Renderer marker;
        private bool inRange,busy;
        private float clearMessage;
        public void Configure(string action,string caption)
        {
            id=action;title=caption;
            var sign=ShipModel.Block(transform,new Vector3(0,.55f,0),new Vector3(1.25f,1,.85f),new Color32(184,134,71,255));
            marker=sign.GetComponent<Renderer>();
            var go=new GameObject("Dock sign");go.transform.SetParent(transform,false);go.transform.localPosition=Vector3.up*2.8f;
            label=go.AddComponent<TextMeshPro>();label.fontSize=3.6f;label.alignment=TextAlignmentOptions.Center;
            label.rectTransform.sizeDelta=new Vector2(18,4);label.text=title;
        }
        public Transform Transform=>transform;
        public bool IsInteractable=>inRange && !busy && !ShipwrightPanel.IsOpen && !InputLockService.Instance.IsInteractionLocked;
        private void Update()
        {
            var s=ShipProfile.Current;
            bool visible=id switch {
                "station" or "return" or "race" or "inspect" =>true,
                "survey"=>s?.port=="shoals",
                _=>s!=null && !s.Has(id)
            };
            var registry=InteractableRegistry.Instance;
            var player=registry.PlayerTransform;
            float distance=player?Vector3.Distance(player.position,transform.position):float.MaxValue;
            bool near=visible && distance<5.5f;
            if(near!=inRange){inRange=near;if(near)registry.Register(this);else registry.Unregister(this);}
            marker.enabled=visible;
            label.enabled=visible && distance<27;
            if(label.enabled && Camera.main)label.transform.rotation=Camera.main.transform.rotation;
            label.text=Time.unscaledTime<clearMessage?feedback:(id=="survey" && s?.surveyed==true?"Glasswater pennant recovered":title);
        }
        private void OnDisable(){if(inRange){inRange=false;InteractableRegistry.Instance.Unregister(this);}}
        public async void Interact()
        {
            if(!IsInteractable)return;
            if(id=="inspect"){ShipwrightPanel.Inspect(exhibited,skipper);return;}
            if(id=="station"){ShipwrightPanel.Open("station");return;}
            if(id=="return"){ShipWorld.Travel("loomville");return;}
            if(id=="race"){HarborRegatta.Open();return;}
            busy=true;
            try { if(id=="survey" && ShipProfile.Current?.surveyed==true) feedback="Pennant owned â€¢ fit it at the Shipwright";
                else {await ShipProfile.Send(id=="survey"?"survey":"collect",id); feedback=id=="survey"?"Glasswater pennant earned":"Recovered";} }
            catch(Exception e){feedback=e.Message;}
            finally{clearMessage=Time.unscaledTime+4;busy=false;}
        }
    }
}
