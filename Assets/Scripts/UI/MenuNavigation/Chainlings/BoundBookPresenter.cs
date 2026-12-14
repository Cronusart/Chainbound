using System;
using UnityEngine;
using System.Collections.Generic;
using CommandBuffer = UnityEngine.Rendering.CommandBuffer;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    [Serializable]
    public sealed class BoundBookSettings
    {
        public bool enabled = true;
        public bool motionTilt;
        [Range(0,1.5f)] public float bookmarkSway = 1;
        [Range(0, 1)] public float foilStrength = .32f;
        [Range(1.25f, 4)] public float maximumZoom = 2.7f;
        [Range(0.2f, 1.5f)] public float openSeconds = .74f;
        [Range(.25f, 1.5f)] public float turnSeconds = .72f;
        [Tooltip("BookStyles id for the Play Mode preview. Production uses the recorded cover assignment.")]
        public string previewStyle = "Tome";
        public Vector2 inspectionAngle = new Vector2(23, -19);
        [Tooltip("Optional local proof, used only by the Play Mode context menu.")]
        public Sprite previewArt;
        public string previewArtist;
        [Tooltip("Optional full 1024 x 1024 wrap, takes priority over Preview Art in Play Mode.")]
        public Texture2D previewAtlas;
    }

    /// <summary>Adapter to the verified archive cache. Never look up the burned input in wallet inventory.</summary>
    public interface IBoundCoverSource
    {
        Sprite FindCoverForArchive(string archiveAddress);
    }

    /// <summary>
    /// A sibling of DossierPageStack, never a sheet. All positions are local to
    /// the same Profile A rectangle so touch does not depend on canvas DPI.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class BoundBookPresenter : MonoBehaviour, IPointerDownHandler, IPointerUpHandler,
        IDragHandler, IScrollHandler, ISubmitHandler, IInitializePotentialDragHandler
    {
        internal BoundBookSettings Settings { get; private set; }
        internal BoundBookStyle Style { get; private set; }
        internal Sprite Art { get; private set; }
        internal float OpenAmount { get; private set; }
        internal float Turn { get; private set; }
        internal int Direction { get; private set; }
        internal Vector2 Tilt { get; private set; }
        internal float Zoom { get; private set; } = 1;
        internal Vector2 Pan { get; private set; }
        internal bool Closed => OpenAmount <= 0 && !busy;

        private RectTransform rect;
        internal Selectable CoverFocus { get; private set; }
        private Vector2 stackHome;
        // Profile A leaves 7 rows at the top. The center HUD tab extends
        // through row 16. Leave 18 above and 16 below (including BACK).
        private const float Fit = (144f - 18 - 16) / 135;
        internal Vector3 ReadingScale => new Vector3(Style.ReadScale,Style.ReadScale*Fit,1);
        private CanvasGroup pages;
        private BoundBookGraphic binding, board, frame, artwork, foil, leaf, reverse, stationary, indexRight, indexLeft;
        private readonly BoundSheetCapture capture = new BoundSheetCapture();
        internal readonly BoundBookmarkMotion Cloth = new BoundBookmarkMotion();
        private Material bookMaterial;
        private Texture atlas;
        internal bool HasAtlas => atlas != null;
        internal Texture Atlas => atlas ? atlas : Texture2D.whiteTexture;
        internal bool HasWrap { get; private set; }

        private void LoadBinding()
        {
            // The OBJ importer can supply a default material without _BaseMap.
            // Geometry and UV0 never depend on successful shader remapping.
            atlas = Resources.Load<Texture2D>("BoundTome/" + Style.id + "Trim");
            var source = Resources.Load<Material>("BoundTome/TomeTrim");
            if (source && source.HasProperty("_BaseMap"))
            {
                bookMaterial = new Material(source) { hideFlags = HideFlags.HideAndDontSave };
                if (atlas) bookMaterial.SetTexture("_BaseMap",atlas);
                else atlas = bookMaterial.GetTexture("_BaseMap");
            }
        }

        // Overlay canvases have no per-object depth. Render both solids into
        // one isolated depth attachment; the HUD still sees a masked UI quad.
        private Mesh solid;
        private Material surface;
        private CommandBuffer commands;
        private RenderTexture target;
        private Vector3[] projected;
        private bool dirtySurface=true, unsupported, surfaceReady;
        internal RenderTexture InspectionSurface => OpenAmount==0 && surfaceReady ? target : null;

        private void RenderInspection()
        {
            if (unsupported || !binding || !board || !HasAtlas || OpenAmount!=0 ||
                binding.SurfaceCount==0 || board.SurfaceCount==0) return;
            var area=rect.rect;
            if (area.width<=0 || area.height<=0) return;
            if (!solid)
            {
                var shader=Resources.Load<Shader>("BoundTome/BoundSurface");
                if (!shader || !shader.isSupported) { unsupported=true; return; }
                surface=new Material(shader) {hideFlags=HideFlags.HideAndDontSave};
                solid=new Mesh {name="Bound case",hideFlags=HideFlags.HideAndDontSave};
                solid.MarkDynamic();
                var uv=new List<Vector2>();
                var indices=new List<int>();
                binding.AppendSurface(uv,indices);
                board.AppendSurface(uv,indices);
                projected=new Vector3[uv.Count];
                solid.vertices=projected;
                solid.SetUVs(0,uv);
                solid.SetTriangles(indices,0,false);
                solid.bounds=new Bounds(Vector3.zero,Vector3.one*20);
                commands=new CommandBuffer {name="Bound inspection"};
            }
            int width=Mathf.Clamp(Mathf.RoundToInt(area.width),512,1280);
            int height=Mathf.Clamp(Mathf.RoundToInt(width*area.height/area.width),256,1024);
            if (!target || target.width!=width || target.height!=height || !target.IsCreated())
            {
                if (target) RenderTexture.ReleaseTemporary(target);
                target=RenderTexture.GetTemporary(width,height,24,RenderTextureFormat.ARGB32);
                target.filterMode=FilterMode.Point;
                target.wrapMode=TextureWrapMode.Clamp;
                dirtySurface=true;
            }
            if (!dirtySurface) return;
            float scale=Mathf.Min(area.width/(Style.width+Style.depth+38),area.height/(Style.height+48))*Zoom;
            Vector2 ndc=new Vector2(2/area.width,2/area.height);
            var pose=Quaternion.Euler(Tilt.y,Tilt.x,-6);
            var pan=Vector2.Scale(Pan,ndc);
            binding.ProjectClosed(projected,0,pose,ndc*scale,pan);
            board.ProjectClosed(projected,binding.SurfaceCount,pose,ndc*scale,pan);
            solid.vertices=projected;
            surface.mainTexture=Atlas;
            commands.Clear();
            commands.SetRenderTarget(target);
            commands.ClearRenderTarget(true,true,Color.clear);
            commands.DrawMesh(solid,Matrix4x4.identity,surface,0,0);
            Graphics.ExecuteCommandBuffer(commands);
            surfaceReady=true;
            dirtySurface=false;
            binding.SetAllDirty();
            board.SetVerticesDirty();
        }

        private void DropSurface()
        {
            if (target) RenderTexture.ReleaseTemporary(target);
            target=null;
            surfaceReady=false;
            dirtySurface=true;
        }

        private void OnDestroy()
        {
            capture.Dispose();
            DropSurface();
            commands?.Release();
            if (solid) { if (Application.isPlaying) Destroy(solid); else DestroyImmediate(solid); }
            if (surface) { if (Application.isPlaying) Destroy(surface); else DestroyImmediate(surface); }
            if (!bookMaterial) return;
            if (Application.isPlaying) Destroy(bookMaterial);
            else DestroyImmediate(bookMaterial);
        }

        internal void SetAtlas(Texture2D atlas)
        {
            if (!atlas || atlas.width != 1024 || atlas.height != 1024) return;
            this.atlas = atlas;
            if (bookMaterial) bookMaterial.SetTexture("_BaseMap",atlas);
            dirtySurface=true;
            HasWrap = true;
            Art = null;
            binding.SetAllDirty();
            board.SetAllDirty();
            frame.SetAllDirty();
            artwork.SetAllDirty();
            foil.SetAllDirty();
        }

        internal bool Print(RectTransform sheet, bool outgoing)
        {
            pages.alpha = 1;
            try
            {
                if (outgoing) return capture.Print(sheet,stationary,leaf);
                if (capture.Turning) return capture.Print(sheet,null,reverse);
                return capture.Print(sheet,indexLeft,indexRight);
            }
            catch (Exception error)
            {
                Debug.LogException(error,this);
                return false;
            }
            finally
            {
                // Capture briefly needs a visible Canvas. Never leave the live
                // stack over a closed cover, even if printing failed.
                if (!outgoing && !capture.Turning)
                    pages.alpha = capture.Ready ? 0 : Mathf.SmoothStep(0,1,Mathf.InverseLerp(.76f,1,OpenAmount));
            }
        }

        internal void ClearPrint() => capture.Clear();
        private Action open;
        private bool busy, moved;
        private int first, second, count;
        private Vector2 a, b, down;
        private Vector2 startPan, startTilt;
        private float startZoom;
        private int focusDelay;
        private AttitudeSensor sensor;
        private bool enabledHere, calibrated;
        private Quaternion neutral;
        private Vector2 origin;
        private ScreenOrientation orientation;

        private void StopMotion()
        {
            if (enabledHere && sensor != null && sensor.added)
                InputSystem.DisableDevice(sensor);
            sensor = null;
            enabledHere = calibrated = false;
        }

        private void OnDisable()
        {
            DropSurface();
            count = 0;
            StopMotion();
            ClearPrint();
        }

        private void SampleMotion()
        {
            if (!Settings.motionTilt || Zoom > 1.01f || !Application.isFocused)
            {
                if (sensor != null) StopMotion();
                return;
            }
            if (sensor != AttitudeSensor.current)
            {
                StopMotion();
                sensor = AttitudeSensor.current;
                if (sensor != null && !sensor.enabled)
                {
                    InputSystem.EnableDevice(sensor);
                    enabledHere = true;
                }
            }
            if (sensor == null || !sensor.wasUpdatedThisFrame) return;
            Quaternion sample = sensor.attitude.ReadValue();
            if (Quaternion.Dot(sample,sample) < .9f) return;
            if (!calibrated || orientation != Screen.orientation)
            {
                neutral = sample;
                origin = Tilt;
                orientation = Screen.orientation;
                calibrated = true;
            }
            Vector3 delta = (Quaternion.Inverse(neutral)*sample).eulerAngles;
            var target = new Vector2(Mathf.Clamp(origin.x + Mathf.DeltaAngle(0,delta.y),-57,57),
                Mathf.Clamp(origin.y + Mathf.DeltaAngle(0,delta.x),-40,40));
            if ((target-Tilt).sqrMagnitude < .4f) return;
            Tilt = Vector2.Lerp(Tilt,target,1-Mathf.Exp(-12*Time.unscaledDeltaTime));
            Repaint();
        }

        internal static BoundBookPresenter Create(CanvasGroup stack, BoundBookSettings settings,
            Sprite cover, Action onOpen) =>
            CreateStyled(stack,settings,cover,onOpen,BoundBookCatalog.Current.Resolve(settings.previewStyle));

        internal static BoundBookPresenter CreateStyled(CanvasGroup stack, BoundBookSettings settings,
            Sprite cover, Action onOpen, BoundBookStyle style)
        {
            RectTransform source = (RectTransform)stack.transform;
            var root = new GameObject("Bound encyclopedia", typeof(RectTransform), typeof(RectMask2D));
            root.layer = source.gameObject.layer;
            var r = (RectTransform)root.transform;
            r.SetParent(source.parent, false);
            r.SetSiblingIndex(source.GetSiblingIndex());
            r.anchorMin = source.anchorMin;
            r.anchorMax = source.anchorMax;
            r.pivot = source.pivot;
            r.sizeDelta = source.sizeDelta;
            r.anchoredPosition = source.anchoredPosition;
            float span = source.anchorMax.y-source.anchorMin.y;
            r.anchorMin += Vector2.up * (span * 14/135);
            r.anchorMax -= Vector2.up * (span * 11/135);

            var view = root.AddComponent<BoundBookPresenter>();
            view.rect = r;
            view.pages = stack;
            view.stackHome = source.anchoredPosition;
            // The menu input router requires a usable Selectable even for a
            // custom submit handler. A Button would also click after a drag.
            view.CoverFocus = root.AddComponent<Selectable>();
            view.CoverFocus.transition = Selectable.Transition.None;
            view.CoverFocus.navigation = new Navigation { mode = Navigation.Mode.None };
            view.Settings = settings;
            view.Style = style;
            view.LoadBinding();
            view.Art = cover;
            view.open = onOpen;
            view.binding = view.Graphic(BoundBookGraphic.Layer.Case, r);
            view.indexRight = view.Graphic(BoundBookGraphic.Layer.IndexRight,r);
            view.board = view.Graphic(BoundBookGraphic.Layer.Board,r);
            view.frame = view.Graphic(BoundBookGraphic.Layer.Frame,r);
            view.indexLeft = view.Graphic(BoundBookGraphic.Layer.IndexLeft,r);
            view.artwork = view.Graphic(BoundBookGraphic.Layer.Illustration, r);
            view.foil = view.Graphic(BoundBookGraphic.Layer.Foil, r);
            BoundBookGraphic Overlay(BoundBookGraphic.Layer layer, int order)
            {
                var g = view.Graphic(layer,source.parent);
                var overlay = g.rectTransform;
                overlay.anchorMin = r.anchorMin;
                overlay.anchorMax = r.anchorMax;
                overlay.pivot = r.pivot;
                overlay.sizeDelta = r.sizeDelta;
                overlay.anchoredPosition = r.anchoredPosition;
                overlay.SetSiblingIndex(source.GetSiblingIndex()+order);
                return g;
            }
            view.stationary = Overlay(BoundBookGraphic.Layer.Stationary,1);
            view.leaf = Overlay(BoundBookGraphic.Layer.Leaf,2);
            view.reverse = Overlay(BoundBookGraphic.Layer.Reverse,3);
            view.Inspect();
            return view;
        }

        private BoundBookGraphic Graphic(BoundBookGraphic.Layer part, Transform parent)
        {
            GameObject go = new GameObject(part.ToString(), typeof(RectTransform));
            go.layer = gameObject.layer;
            var r = (RectTransform)go.transform;
            r.SetParent(parent,false);
            r.anchorMin = Vector2.zero;
            r.anchorMax = Vector2.one;
            r.offsetMin = r.offsetMax = Vector2.zero;
            var g = go.AddComponent<BoundBookGraphic>();
            g.owner = this;
            g.part = part;
            g.Initialize();
            g.raycastTarget = part == BoundBookGraphic.Layer.Case;
            return g;
        }

        internal void Inspect()
        {
            ClearPrint();
            busy = false;
            count = 0;
            OpenAmount = 0;
            Zoom = 1;
            Pan = Vector2.zero;
            Tilt = Settings.inspectionAngle;
            Cloth.Reset(Tilt);
            pages.alpha = 0;
            pages.blocksRaycasts = pages.interactable = false;
            CoverFocus.interactable = true;
            binding.raycastTarget = true;
            if (EventSystem.current) EventSystem.current.SetSelectedGameObject(gameObject);
            focusDelay = 2;
            Repaint();
        }

        internal void BeginMotion()
        {
            CoverFocus.interactable = false;
            StopMotion();
            busy = true;
            count = 0;
            focusDelay = 0;
            startPan = Pan;
            startTilt = Tilt;
            startZoom = Zoom;
            pages.blocksRaycasts = false;
        }

        internal void Hinge(float time, bool opening)
        {
            if (opening)
            {
                float settle = Mathf.SmoothStep(0,1,time/.28f);
                Tilt = Vector2.Lerp(startTilt,Vector2.zero,settle);
                Zoom = Mathf.Lerp(startZoom,1,settle);
                Pan = startPan * (1-settle);
                OpenAmount = Mathf.SmoothStep(0,1,Mathf.InverseLerp(.22f,1,time));
            }
            else
            {
                OpenAmount = 1-Mathf.SmoothStep(0,1,time/.8f);
                Tilt = Settings.inspectionAngle * Mathf.SmoothStep(0,1,Mathf.InverseLerp(.74f,1,time));
            }
            if (OpenAmount>0 && surfaceReady)
            {
                DropSurface();
                binding.SetMaterialDirty();
            }
            float reveal = Mathf.SmoothStep(0,1,Mathf.InverseLerp(.76f,1,OpenAmount));
            pages.alpha = capture.Ready ? 0 : reveal;
            capture.Refresh();
            pages.transform.localScale = ReadingScale;
            Repaint();
        }

        internal void Curl(float progress, int direction)
        {
            Turn = progress;
            Direction = direction;
            capture.Refresh();
        }

        internal void Read()
        {
            ClearPrint();
            busy = false;
            binding.raycastTarget = false;
            pages.transform.localScale = ReadingScale;
            pages.alpha = 1;
            pages.blocksRaycasts = pages.interactable = true;
            Curl(0,1);
        }

        internal void Release()
        {
            gameObject.SetActive(false);
            ClearPrint();
            capture.Dispose();
            foreach (var overlay in new[] {leaf, reverse, stationary})
            {
                if (!overlay) continue;
                overlay.gameObject.SetActive(false);
                Destroy(overlay.gameObject);
            }
            if (pages)
            {
                pages.alpha = 1;
                pages.blocksRaycasts = pages.interactable = true;
                pages.transform.localScale = Vector3.one;
                ((RectTransform)pages.transform).anchoredPosition = stackHome;
            }
            Destroy(gameObject);
        }

        private void Repaint()
        {
            dirtySurface=true;
            binding.SetVerticesDirty();
            board.SetVerticesDirty();
            frame.SetVerticesDirty();
            artwork.SetVerticesDirty();
            foil.SetVerticesDirty();
        }

        private void OnApplicationFocus(bool active)
        {
            if (!active) { count = 0; StopMotion(); Cloth.Reset(Tilt); }
        }

        private void LateUpdate()
        {
            // Keep the authored layout size: only move the stack to the
            // inset slot's center. Re-evaluate after a canvas resize.
            if (rect && pages && rect.parent is RectTransform parent)
            {
                var source = (RectTransform)pages.transform;
                Vector2 target = stackHome + Vector2.up *
                    ((source.anchorMax.y-source.anchorMin.y)*parent.rect.height*1.5f/135);
                if (source.anchoredPosition != target) source.anchoredPosition = target;
            }
            // Sample the final pose after touch, attitude and analog stick updates.
            if (Closed && binding && Application.isFocused &&
                Cloth.Step(Tilt,Time.unscaledDeltaTime,Settings.bookmarkSway))
            {
                dirtySurface=true;
                binding.SetVerticesDirty();
            }
            RenderInspection();
        }

        private void Update()
        {
            if (!Closed) return;
            if (focusDelay > 0 && --focusDelay == 0 && EventSystem.current)
                EventSystem.current.SetSelectedGameObject(gameObject);
            if (count == 0 && EventSystem.current && EventSystem.current.currentSelectedGameObject == gameObject) SampleMotion();
            var pad = Gamepad.current;
            if (count != 0 || pad == null || !EventSystem.current ||
                EventSystem.current.currentSelectedGameObject != gameObject) return;
            float dt = Mathf.Min(.05f,Time.unscaledDeltaTime);
            float factor = pad.rightTrigger.ReadValue() - pad.leftTrigger.ReadValue();
            if (Mathf.Abs(factor) > .05f) Magnify(Vector2.zero,Vector2.zero,1+factor*dt);
            Vector2 stick = pad.rightStick.ReadValue();
            if (stick.sqrMagnitude > .01f) Move(stick * (dt * rect.rect.height * .65f));
        }

        private Vector2 Local(PointerEventData e)
        {
            RectTransformUtility.ScreenPointToLocalPointInRectangle(rect,e.position,e.pressEventCamera,out var p);
            return p - rect.rect.center;
        }

        private void Move(Vector2 delta)
        {
            calibrated = false;
            if (Zoom > 1.01f) Pan = ClampPan(Pan+delta);
            else
            {
                Vector2 next = Tilt + new Vector2(-delta.x,delta.y)*(130/Mathf.Max(1,rect.rect.height));
                Tilt = new Vector2(Mathf.Clamp(next.x,-57,57),Mathf.Clamp(next.y,-40,40));
            }
            Repaint();
        }

        private Vector2 ClampPan(Vector2 p)
        {
            Vector2 limit = rect.rect.size * ((Zoom-1)*.34f);
            return Vector2.Max(-limit,Vector2.Min(p,limit));
        }

        private void Magnify(Vector2 from, Vector2 to, float ratio)
        {
            float old = Zoom;
            Zoom = Mathf.Clamp(old*ratio,1,Mathf.Max(1,Settings.maximumZoom));
            Pan = ClampPan(to + (Pan-from)*(Zoom/old));
            Repaint();
        }

        public void OnInitializePotentialDrag(PointerEventData e) => e.useDragThreshold = false;

        public void OnPointerDown(PointerEventData e)
        {
            if (!Closed || e.button != PointerEventData.InputButton.Left) return;
            if (count == 0)
            {
                calibrated = false;
                first = e.pointerId;
                a = down = Local(e);
                moved = false;
                count = 1;
                if (EventSystem.current) EventSystem.current.SetSelectedGameObject(gameObject);
            }
            else if (count == 1 && e.pointerId != first)
            {
                second = e.pointerId;
                b = Local(e);
                moved = true;
                count = 2;
            }
        }

        public void OnDrag(PointerEventData e)
        {
            if (!Closed || count == 0) return;
            if (count == 1 && e.pointerId == first)
            {
                Vector2 next = Local(e);
                moved |= (next-down).magnitude > Mathf.Max(4,rect.rect.height*.012f);
                if (moved) Move(next-a);
                a = next;
            }
            else if (count == 2 && (e.pointerId == first || e.pointerId == second))
            {
                float distance = Vector2.Distance(a,b);
                Vector2 mid = (a+b)*.5f;
                if (e.pointerId == first) a = Local(e); else b = Local(e);
                if (distance > 2) Magnify(mid,(a+b)*.5f,Vector2.Distance(a,b)/distance);
            }
        }

        public void OnPointerUp(PointerEventData e)
        {
            if (!Closed || count == 0) return;
            if (count == 2 && (e.pointerId == first || e.pointerId == second))
            {
                if (e.pointerId == first) { first = second; a = b; }
                count = 1;
            }
            else if (count == 1 && e.pointerId == first)
            {
                count = 0;
                if (!moved && RectTransformUtility.RectangleContainsScreenPoint(rect,e.position,e.pressEventCamera))
                    open();
            }
        }

        public void OnScroll(PointerEventData e)
        {
            if (!Closed || count != 0) return;
            Vector2 point = Local(e);
            Magnify(point,point,Mathf.Pow(1.16f,Mathf.Clamp(e.scrollDelta.y,-1,1)));
        }

        public void OnSubmit(BaseEventData e)
        {
            if (Closed && count == 0) open();
        }
    }
}
