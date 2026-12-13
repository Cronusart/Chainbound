using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Chainbound.Combat;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Chainbound.Hub
{
    public sealed class HarborRegatta : MonoBehaviour
    {
        [Serializable] private class Command { public string player_profile_id,action,race,mode; public int turn,seq; public bool trim; }
        [Serializable] private class Buoy { public float x,z; }
        [Serializable] private class Boat : Buoy { public bool mine; public ShipLook look; public int lane,gate,finished_ms; public float heading; }
        [Serializable] private class Heat { public bool success,started;public string race,mode,error; public int best_ms,seq; public float elapsed; public Boat[] boats; public Buoy[] course; }
        private static HarborRegatta active;
        private string profile,mode="",race="";
        private Heat heat;
        private bool sending,trim,closed,finished;
        private float next;
        private int touchTurn,sequence;
        private RectTransform safe;
        private TMP_Text status;
        private Transform studio;
        private Camera lens;
        private RenderTexture texture;
        private readonly Dictionary<int,ShipModel> boats=new();
        private readonly List<GameObject> marks=new();
        private InputLockHandle movement;
        public static void Open()
        {
            if(active||ShipwrightPanel.IsOpen||ShipProfile.Current?.stage!=4)return;
            active=new GameObject("Harbor regatta",typeof(RectTransform),typeof(Canvas),typeof(CanvasScaler),typeof(GraphicRaycaster)).AddComponent<HarborRegatta>();
            active.Setup();
        }
        private void Setup()
        {
            profile=ShipProfile.ProfileId;
            movement=InputLockService.Instance.AcquireLock("Regatta helm",InputLockChannel.All,this);
            var canvas=GetComponent<Canvas>();canvas.renderMode=RenderMode.ScreenSpaceOverlay;canvas.sortingOrder=650;
            var scale=GetComponent<CanvasScaler>();scale.uiScaleMode=CanvasScaler.ScaleMode.ScaleWithScreenSize;scale.referenceResolution=new Vector2(1280,576);scale.matchWidthOrHeight=.5f;
            safe=ShipwrightPanel.Box(transform,"Harbor",0,0,1,1);
            safe.gameObject.AddComponent<Image>().color=new Color(.035f,.10f,.13f,.99f);
            safe.gameObject.AddComponent<Chainbound.Combat.SafeAreaAdapter>();
            status=ShipwrightPanel.Text(ShipwrightPanel.Box(safe,"Race board",.21f,.78f,.79f,.98f),"Harbor regatta\nRound the lit buoys in order.",24);
            var trial=Button("Solo time trial",.24f,.45f,.49f,.62f,()=>Join("trial"));
            Button("Four-player regatta",.51f,.45f,.76f,.62f,()=>Join("regatta"));
            Button("Leave",.81f,.79f,.97f,.92f,Close);
            if(EventSystem.current)EventSystem.current.SetSelectedGameObject(trial.gameObject);
        }

        private Button Button(string title,float x,float y,float r,float t,Action click)
        {
            var rect=ShipwrightPanel.Box(safe,title,x,y,r,t);
            var image=rect.gameObject.AddComponent<Image>();image.color=new Color(.2f,.42f,.45f);
            var button=rect.gameObject.AddComponent<Button>();button.onClick.AddListener(()=>click());
            ShipwrightPanel.Text(ShipwrightPanel.Box(rect,"Title",0,0,1,1),title,20);
            return button;
        }
        private async void Join(string choice)
        {
            if(sending||race.Length!=0)return;
            mode=choice;sending=true;
            try {
                var result=await Call("join",null);
                if(!this||closed){ _=LeaveQuietly(result.race);return; }
                race=result.race; sequence=result.seq;
                foreach(string name in new[]{"Solo time trial","Four-player regatta"})safe.Find(name).gameObject.SetActive(false);
                BuildView();Apply(result);
            }catch(Exception e){if(this)status.text=e.Message;}
            finally{sending=false;}
        }
        private async Task<Heat> Call(string action,string id)
        {
            var pad=Gamepad.current; var key=Keyboard.current;
            float stick=pad?.leftStick.x.ReadValue()??0;
            // Course north is screen-up. Turning left increases the world-space heading.
            int turn=touchTurn;
            if(Mathf.Abs(stick)>.25f)turn=stick<0?1:-1;
            if(key?.leftArrowKey.isPressed==true || pad?.dpad.left.isPressed==true)turn=1;
            if(key?.rightArrowKey.isPressed==true || pad?.dpad.right.isPressed==true)turn=-1;
            var request=new Command{player_profile_id=profile,mode=mode,action=action,race=id,seq=++sequence,turn=turn,trim=trim};
            var answer=await SupabaseClient.PostJsonAsync(PlatformContext.ResolveSupabaseConfig(),"harbor_regatta",JsonUtility.ToJson(request));
            var result=string.IsNullOrEmpty(answer.body)?null:JsonUtility.FromJson<Heat>(answer.body);
            if(result?.success!=true)throw new InvalidOperationException((result?.error??"Race service unavailable").Replace('_',' '));
            return result;
        }
        private void BuildView()
        {
            studio=new GameObject("Buoy course").transform;UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(studio.gameObject,gameObject.scene);studio.position=new Vector3(0,-10000,0);
            var camera=new GameObject("Regatta chart camera");camera.transform.SetParent(studio,false);camera.transform.localPosition=new Vector3(0,42,1);
            camera.transform.localRotation=Quaternion.Euler(90,0,0);
            lens=camera.AddComponent<Camera>();lens.orthographic=true;lens.orthographicSize=17; lens.farClipPlane=60;
            lens.backgroundColor=new Color(.07f,.26f,.32f);lens.clearFlags=CameraClearFlags.SolidColor;
            texture=new RenderTexture(768,448,16);lens.targetTexture=texture;
            ShipwrightPanel.Box(safe,"Chart",.218f,.245f,.782f,.77f).gameObject.AddComponent<RawImage>().texture=texture;
            var left=Button("Port",.22f,.10f,.39f,.225f,()=>{});
            left.gameObject.AddComponent<HelmHold>().Set(value=>touchTurn=value?1:0);
            var right=Button("Starboard",.61f,.10f,.78f,.225f,()=>{});
            right.gameObject.AddComponent<HelmHold>().Set(value=>touchTurn=value?-1:0);
            var trimButton=Button("Trim sail",.41f,.10f,.59f,.225f,()=>trim=!trim);
            if(EventSystem.current)EventSystem.current.SetSelectedGameObject(trimButton.gameObject);
        }
        private async void Update()
        {
            if(closed)return;
            if(profile!=ShipProfile.ProfileId || Gamepad.current?.buttonEast.wasPressedThisFrame==true || Keyboard.current?.escapeKey.wasPressedThisFrame==true){Close();return;}
            if(heat==null)return;
            if(Gamepad.current?.rightShoulder.wasPressedThisFrame==true || Keyboard.current?.spaceKey.wasPressedThisFrame==true)trim=!trim;
            foreach(var boat in heat.boats){
                if(!boats.TryGetValue(boat.lane,out var model))continue;
                model.transform.localPosition=Vector3.Lerp(model.transform.localPosition,new Vector3(boat.x,.2f,boat.z),1-Mathf.Exp(-13*Time.unscaledDeltaTime));
                model.transform.localRotation=Quaternion.Lerp(model.transform.localRotation,Quaternion.Euler(0,-boat.heading*Mathf.Rad2Deg,0),1-Mathf.Exp(-13*Time.unscaledDeltaTime));
            }
            if(sending||Time.unscaledTime<next || (finished && heat.mode=="trial"))return;
            next=Time.unscaledTime+(finished?1f:.35f);sending=true;
            try {var result=await Call("helm",race);if(this && !closed)Apply(result);}
            catch(Exception e){if(this){status.text=e.Message;next=Time.unscaledTime+2;}}
            finally{sending=false;}
        }
        private void Apply(Heat value)
        {
            heat=value;
            while(marks.Count<value.course.Length){
                var point=value.course[marks.Count];
                marks.Add(ShipModel.Block(studio,new Vector3(point.x,0,point.z),new Vector3(.85f,1,.85f),Color.white));
            }
            var mine=value.boats.First(b=>b.mine);
            for(int i=0;i<marks.Count;i++)ShipModel.Tint(marks[i].GetComponent<Renderer>(),i==mine.gate?Color.yellow:new Color(.5f,.71f,.70f));
            foreach(var entry in boats)entry.Value.gameObject.SetActive(value.boats.Any(b=>b.lane==entry.Key));
            foreach(var boat in value.boats){
                if(!boats.TryGetValue(boat.lane,out var model)){
                    model=ShipModel.Create(studio);boats.Add(boat.lane,model);model.transform.localScale=Vector3.one*.7f;
                    model.transform.localPosition=new Vector3(boat.x,.2f,boat.z);
                }
                model.Show(boat.look);
            }
            string modeName=value.mode=="trial"?"Time trial":"Regatta";
            if(mine.finished_ms>0){
                int rank=1+value.boats.Count(b=>b.finished_ms>0 && b.finished_ms<mine.finished_ms);
                status.text=$"{modeName} â€¢ {mine.finished_ms/1000f:0.00}s â€¢ Best {value.best_ms/1000f:0.00}s"+
                    (value.mode=="regatta"?$" â€¢ Place {rank} â€¢ Regatta pennant earned":"");
                if(!finished){finished=true;_=ShipProfile.Read();}
            } else if(!value.started)status.text=$"Regatta grid â€¢ {value.boats.Length}/4 skippers";
            else if(value.elapsed<0)status.text=$"Starting in {Mathf.CeilToInt(-value.elapsed)}";
            else status.text=$"{modeName} â€¢ {value.elapsed:0.0}s â€¢ Buoy {mine.gate+1}/{marks.Count} â€¢ {(trim?"Sail trimmed":"Sail eased")}\nTrim on northâ€“south legs. Steer with the stick or hold port/starboard.";
        }
        private async Task LeaveQuietly(string id){try{await Call("leave",id);}catch(Exception){ /* The server expires disconnected crews. */ }}
        private void Close(){if(closed)return;closed=true;Destroy(gameObject);}
        private void OnDestroy(){closed=true;if(!string.IsNullOrEmpty(race))_=LeaveQuietly(race);movement.Release();if(studio)Destroy(studio.gameObject);if(lens)lens.targetTexture=null;if(texture){texture.Release();Destroy(texture);}if(active==this)active=null;}
    }
    public sealed class HelmHold : MonoBehaviour,IPointerDownHandler,IPointerUpHandler
    {
        private Action<bool> change;
        public void Set(Action<bool> callback)=>change=callback;
        public void OnPointerDown(PointerEventData e)=>change?.Invoke(true);
        public void OnPointerUp(PointerEventData e)=>change?.Invoke(false);
    }
}
