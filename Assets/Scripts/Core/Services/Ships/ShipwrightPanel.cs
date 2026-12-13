using System;
using System.Linq;
using System.Threading.Tasks;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace Chainbound.Hub
{
    public sealed class ShipwrightPanel : MonoBehaviour
    {
        private static ShipwrightPanel active;
        private readonly string[] sails={"linen","tide","ember","moss"};
        private InputLockHandle input;
        private RectTransform safe, controls;
        private ShipState state;
        private ShipLook draft;
        private ShipModel preview;
        private Camera previewCamera;
        private GameObject studio;
        private RenderTexture texture;
        private string page, profile, message="", pending="", origin;
        private int slot;
        private float yaw=-35;
        private bool busy, comparing;
        private string skipper;
        private Action confirmed;
        private Button first;

        public static void Open(string page)
        {
            if(active!=null) return;
            var go=new GameObject("Shipwright",typeof(RectTransform),typeof(Canvas),typeof(CanvasScaler),typeof(GraphicRaycaster));
            active=go.AddComponent<ShipwrightPanel>();
            active.Initialize(page);
        }
        public static bool IsOpen => active!=null;
        public static void Inspect(ShipLook ship,string owner)
        {
            if(ship==null || active) return;
            Open("inspect");
            if(active){active.draft=ship.Copy();active.skipper=string.IsNullOrWhiteSpace(owner)?"Harbor ship":owner;}
        }

        private async void Initialize(string entry)
        {
            profile=ShipProfile.ProfileId; origin=gameObject.scene.name; page=entry;
            var canvas=GetComponent<Canvas>(); canvas.renderMode=RenderMode.ScreenSpaceOverlay; canvas.sortingOrder=650;
            var scaler=GetComponent<CanvasScaler>(); scaler.uiScaleMode=CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution=new Vector2(1280,576); scaler.matchWidthOrHeight=.5f;
            input=InputLockService.Instance.AcquireLock("Shipwright",InputLockChannel.All,this);
            var full=Box(transform,"Dock backdrop",0,0,1,1);
            full.gameObject.AddComponent<Image>().color=new Color(.035f,.09f,.12f,.98f);
            safe=Box(full,"Safe area",0,0,1,1);
            safe.gameObject.AddComponent<Chainbound.Combat.SafeAreaAdapter>();
            Refresh();
            await Run(async ()=> {
                state=await ShipProfile.Read();
                if(!this) return;
                if(page!="inspect") draft=state.Copy();
                if(page=="ferryman") page=state.stage==4?"chart":"build";
                if(page=="station") page=state.stage==4?"parts":"build";
                SetupPreview();
            });
        }

        private void SetupPreview()
        {
            if(previewCamera) return;
            texture=new RenderTexture(704,352,16);
            var root=new GameObject("Ship portrait studio");
            studio=root;
            UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(root,gameObject.scene);
            root.transform.position=new Vector3(0,-9000,0);
            preview=ShipModel.Create(root.transform);
            var go=new GameObject("Portrait camera");
            go.transform.SetParent(root.transform,false);
            previewCamera=go.AddComponent<Camera>(); previewCamera.orthographic=true;
            previewCamera.orthographicSize=2.25f; previewCamera.nearClipPlane=.1f; previewCamera.farClipPlane=22;
            previewCamera.backgroundColor=new Color(.08f,.18f,.22f); previewCamera.clearFlags=CameraClearFlags.SolidColor;
            previewCamera.targetTexture=texture; previewCamera.tag="Untagged";
            previewCamera.transform.localPosition=new Vector3(0,3.4f,-7.8f);
            previewCamera.transform.LookAt(root.transform.position+Vector3.up*1.2f);
        }

        private void Update()
        {
            if(profile!=ShipProfile.ProfileId){ Close(); return; }
            if(!busy && (Keyboard.current?.escapeKey.wasPressedThisFrame==true || Gamepad.current?.buttonEast.wasPressedThisFrame==true)){ Back(); return; }
            if(preview && (page=="parts" || page=="build" || page=="inspect")){
                Rotate((Gamepad.current?.rightStick.x.ReadValue() ?? 0)*130*Time.unscaledDeltaTime);
            }
        }
        public void Rotate(float degrees){ yaw+=degrees; if(preview) preview.transform.localRotation=Quaternion.Euler(0,yaw,0); }
        private void Back()
        {
            if(confirmed!=null){confirmed=null; Refresh();} else Close();
        }
        private void Close(){gameObject.SetActive(false); Destroy(gameObject);}
        private void OnDestroy(){ input.Release(); if(studio)Destroy(studio); if(texture){if(previewCamera) previewCamera.targetTexture=null; texture.Release(); Destroy(texture);} if(active==this)active=null; }

        private async Task Run(Func<Task> work)
        {
            if(busy) return;
            busy=true; message=""; Refresh();
            try { await work(); }
            catch(Exception e){
                if(!this) return;
                message=e.Message;
                try {state=await ShipProfile.Read();} catch { }
            }
            finally {if(this){busy=false; Refresh();}}
        }
        private void Mutate(string action,string target="",Action done=null)
        {
            _=Run(async ()=>{
                var next=await ShipProfile.Send(action,target,draft);
                if(!this) return;
                state=next;
                if(action!="track")draft=state.Copy();
                done?.Invoke();
            });
        }
        private void Ask(string question,Action action){pending=question;confirmed=action;Refresh();}
        private void Refresh()
        {
            if(!safe)return;
            if(controls){controls.gameObject.SetActive(false);Destroy(controls.gameObject);}
            controls=Box(safe,"Ship controls",0,0,1,1); first=null;
            Label("SHIPWRIGHT   /   "+(page=="chart"?"HARBOR CHART":page=="parts"?"FITTINGS":"A SHIP OF YOUR OWN"),.21f,.90f,.8f,.995f,23);
            if(busy){Label("Checking the shipâ€™s logâ€¦",.23f,.4f,.77f,.6f,24);return;}
            ButtonAt("Close",.817f,.79f,.976f,.9f,Back);
            if(confirmed!=null){
                Label(pending,.225f,.42f,.775f,.76f,24);
                ButtonAt("Confirm",.27f,.23f,.49f,.37f,()=>{var call=confirmed;confirmed=null;call();});
                ButtonAt("Back",.51f,.23f,.73f,.37f,Back);
            } else if(state==null || !state.repaired){
                Label(state==null?"The shipâ€™s log is unavailable.":"The Ferryman needs the Luminarian repaired before he can lay your keel.",.24f,.4f,.76f,.67f,23);
            } else if(page=="inspect"){
                Picture(4);
                string flag=draft.pennant switch {"glasswater"=>"Glasswater pennant â€¢ earned by surveying the shoals.",
                    "regatta"=>"Regatta pennant â€¢ earned by finishing a four-skipper race.",_=>"Plain mast"};
                Label(skipper+"\n"+draft.hull+" hull â€¢ "+draft.sail+" sail\n"+flag,.24f,.20f,.76f,.48f,22);
            } else if(page=="chart"){Chart();}
            else if(page=="parts"){Parts();}
            else{Build();}
            if(!string.IsNullOrEmpty(message))Label(message,.21f,.012f,.79f,.09f,16);
            if(first && EventSystem.current)EventSystem.current.SetSelectedGameObject(first.gameObject);
        }
        private void Picture(int stage)
        {
            if(!preview)return;
            var rect=Box(controls,"Rotate ship",.22f,.49f,.78f,.895f);
            var image=rect.gameObject.AddComponent<RawImage>(); image.texture=texture;
            rect.gameObject.AddComponent<ShipPreviewDrag>().Panel=this;
            var look=comparing?state:draft;
            preview.Show(look,stage,page=="parts"?ShipModel.Slots[slot]:""); Rotate(0);
            ButtonAt("Turn left",.025f,.76f,.186f,.88f,()=>Rotate(-30));
            ButtonAt("Turn right",.025f,.62f,.186f,.74f,()=>Rotate(30));
            ButtonAt("Reset view",.025f,.48f,.186f,.60f,()=>{yaw=-35;Rotate(0);});
        }
        private string Costs(string recipe)=>string.Join("\n",state.Bill(recipe).Select(i=>$"{i.owned}/{i.quantity} {i.grade} {i.Label}"));
        private void Track(string id)=>Mutate("track",id,()=>message="Tracked at both Shipwright stations.");
        private void Build()
        {
            Picture(Mathf.Max(1,state.stage));
            if(state.stage==0){
                Label("Bring your sewer salvage to the slip. We can brace soaked boards with scrap metal and lash a tarp to the mast.",.22f,.25f,.78f,.48f,20);
                ButtonAt("Accept the Ferrymanâ€™s plans",.27f,.09f,.73f,.22f,()=>Mutate("accept")); return;
            }
            if(state.stage==3){
                Label("Your ship is ready. Inspect the hull and sail, then launch from Loomville.",.22f,.28f,.78f,.48f,21);
                ButtonAt("Launch my ship",.28f,.10f,.72f,.24f,()=>Ask("Launch this ship and open the harbor chart?",()=>Mutate("launch","",()=>page="chart")));return;
            }
            bool hull=state.stage==1; string recipe=hull?"hull":"rig";
            Label(Costs(recipe),.22f,.23f,.78f,.48f,19);
            Label("Search debris in the sewers or finish sewer encounters.",.81f,.46f,.98f,.74f,16);
            bool ready=state.CanPay(recipe);
            if(!hull) ButtonAt("Sail Â· "+draft.sail,.024f,.32f,.186f,.45f,()=>{CycleSail(1);Refresh();});
            ButtonAt(ready?(hull?"Lay the hull":"Rig the sail"):state.tracked==recipe?"Tracking materials":"Track materials",.26f,.09f,.74f,.22f,
              ()=>{if(ready) Ask("Use the following materials\n"+Costs(recipe)+"?",()=>Mutate("deliver",recipe));else Track(recipe);});
        }
        private void Chart()
        {
            if(origin!="SocialLobby")ButtonAt("Social harbor",.25f,.62f,.75f,.77f,()=>Cross("harbor"));
            ButtonAt(state.shoalrunner?"Glasswater Shoals":"Glasswater Shoals Â· Shoalrunner Hull required",.25f,.44f,.75f,.59f,
                ()=>{if(state.shoalrunner)Cross("shoals");else{page="parts";draft.hull="shoalrunner";Refresh();}});
            if(origin!="Loomville")ButtonAt("Return to Loomville",.25f,.26f,.75f,.41f,()=>Cross("loomville"));
            ButtonAt("Ship fittings",.25f,.095f,.75f,.23f,()=>{page="parts";Refresh();});
        }
        private void Cross(string target)
        {
            if(target=="harbor" && !HubBuild.Enabled){message="The social harbor is closed in this build.";Refresh();return;}
            Mutate("cross",target,()=>{ if(ShipWorld.Travel(target))Close();else message="Crossing unavailable. Try again.";});
        }
        private void CycleSail(int step){draft.sail=sails[(Array.IndexOf(sails,draft.sail)+step+sails.Length)%sails.Length];}
        private void Cycle(int step)
        {
            comparing=false;
            if(slot==0)draft.hull=draft.hull=="cutter"?"shoalrunner":"cutter";
            if(slot==1)CycleSail(step);
            if(slot==4){string[] flags={"bare","glasswater","regatta"};draft.pennant=flags[(Array.IndexOf(flags,draft.pennant)+step+flags.Length)%flags.Length];}
            Refresh();
        }
        private void Parts()
        {
            Picture(4);
            string part=ShipModel.Slots[slot];
            ButtonAt("Compare fitted",.816f,.63f,.977f,.755f,()=>{comparing=!comparing;Refresh();});
            ButtonAt("Chart",.816f,.48f,.977f,.60f,()=>{page="chart";Refresh();});
            ButtonAt("â€¹  Part",.22f,.365f,.37f,.475f,()=>SetSlot(-1));
            Label(part,.375f,.366f,.625f,.475f,22);
            ButtonAt("Part  â€º",.63f,.365f,.78f,.475f,()=>SetSlot(1));
            string selected=slot switch {0=>draft.hull,1=>draft.sail,2=>"Carved prow",3=>"Stowage chest",_=>draft.pennant};
            bool build=draft.hull=="shoalrunner" && !state.shoalrunner;
            bool pennantLocked=(draft.pennant=="glasswater" && !state.surveyed) || (draft.pennant=="regatta" && !state.Has("regatta_finish"));
            string benefit=slot switch {0=>draft.hull=="shoalrunner"?"Opens Glasswater Shoals.":"Passage to the social harbor.",
                1=>"Sailcloth dye â€¢ included at launch",2=>"Standard bow fitting",3=>"Standard deck fitting",
                _=>draft.pennant=="glasswater"?"Earned by surveying Glasswater Shoals.":draft.pennant=="regatta"?"Earned by finishing a four-player regatta.":"An unmarked mast."};
            if(slot==0||slot==1||slot==4){
                ButtonAt("â€¹",.22f,.23f,.31f,.35f,()=>Cycle(-1));
                ButtonAt("â€º",.69f,.23f,.78f,.35f,()=>Cycle(1));
            }
            Label((comparing?"Viewing fitted ship\n":"")+selected+" Â· "+benefit,.32f,.216f,.68f,.36f,18);
            if(build)Label(Costs("shoalrunner"),.813f,.24f,.98f,.465f,15);
            string action=pennantLocked?"View requirement":build?(state.CanPay("shoalrunner")?"Build and fit":"Track materials"):"Fit owned parts";
            ButtonAt(action,.28f,.088f,.72f,.205f,()=>{
                if(pennantLocked){message=draft.pennant=="regatta"?"Finish the four-player harbor regatta.":"Find the survey marker on the island.";Refresh();}
                else if(build && !state.CanPay("shoalrunner"))Track("shoalrunner");
                else if(build)Ask("Build the Shoalrunner Hull and fit this selection?\n"+Costs("shoalrunner"),()=>Mutate("build","shoalrunner"));
                else Mutate("fit","",()=>message="Fittings saved.");
            });
        }
        private void SetSlot(int step){slot=(slot+step+ShipModel.Slots.Length)%ShipModel.Slots.Length; yaw=new float[]{-35,-15,-70,40,20}[slot];comparing=false;Refresh();}
        internal static RectTransform Box(Transform parent,string name,float x,float y,float right,float top)
        {
            var rect=(RectTransform)new GameObject(name,typeof(RectTransform)).transform;rect.SetParent(parent,false);
            rect.anchorMin=new Vector2(x,y);rect.anchorMax=new Vector2(right,top);rect.offsetMin=rect.offsetMax=Vector2.zero;return rect;
        }
        internal static TMP_Text Text(RectTransform rect,string value,int size)
        {
            var label=rect.gameObject.AddComponent<TextMeshProUGUI>();label.text=value;label.fontSize=size;label.enableAutoSizing=true;
            label.fontSizeMin=Mathf.Min(size,14);label.fontSizeMax=size;label.alignment=TextAlignmentOptions.Center;label.raycastTarget=false;
            label.color=new Color(.96f,.92f,.81f);return label;
        }
        private void Label(string value,float x,float y,float r,float t,int size)=>Text(Box(controls,"Label",x,y,r,t),value,size);
        private void ButtonAt(string value,float x,float y,float r,float t,Action call)
        {
            var rect=Box(controls,value,x,y,r,t);var bg=rect.gameObject.AddComponent<Image>(); bg.color=Color.white;
            var button=rect.gameObject.AddComponent<Button>();button.targetGraphic=bg;
            var colors=button.colors;colors.normalColor=new Color(.15f,.30f,.34f);colors.selectedColor=new Color(.39f,.47f,.22f);
            colors.highlightedColor=colors.selectedColor;button.colors=colors;button.onClick.AddListener(()=>call());
            Text(Box(rect,"Caption",.025f,.02f,.975f,.98f),value,20);if(!first)first=button;
        }
    }
    public sealed class ShipPreviewDrag : MonoBehaviour, IDragHandler
    {
        public ShipwrightPanel Panel;
        public void OnDrag(PointerEventData eventData)=>Panel.Rotate(eventData.delta.x*240f/Mathf.Max(1,Screen.width));
    }
}
