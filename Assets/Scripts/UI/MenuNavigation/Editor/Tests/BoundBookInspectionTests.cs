using System;
using System.Reflection;
using System.Collections.Generic;
using UnityEngine.UI;
using NUnit.Framework;
using SignalJam.UI.MenuNavigation;
using UnityEngine;
using UnityEngine.EventSystems;

public sealed class BoundBookInspectionTests
{
    private GameObject root;
    private BoundBookPresenter view;
    private CanvasGroup stack;
    private EventSystem events;
    private int opens;
    private const BindingFlags Private = BindingFlags.NonPublic | BindingFlags.Instance;

    [SetUp]
    public void SetUp()
    {
        opens = 0;
        root = new GameObject("test",typeof(RectTransform),typeof(Canvas),typeof(EventSystem));
        events = root.GetComponent<EventSystem>();
        var go = new GameObject("stack",typeof(RectTransform),typeof(CanvasGroup));
        go.transform.SetParent(root.transform,false);
        ((RectTransform)go.transform).sizeDelta = new Vector2(1000,700);
        stack = go.GetComponent<CanvasGroup>();
        var create = typeof(BoundBookPresenter).GetMethod("Create",BindingFlags.Static|BindingFlags.NonPublic);
        view = (BoundBookPresenter)create.Invoke(null,new object[]
            {stack,new BoundBookSettings(),null,(Action)(() => opens++)});
    }

    [TearDown]
    public void TearDown() => UnityEngine.Object.DestroyImmediate(root);

    private PointerEventData Finger(int id,float x) =>
        new PointerEventData(events) {pointerId = id, position = (Vector2)view.transform.position + Vector2.right*x};

    private float Value(string name) =>
        (float)typeof(BoundBookPresenter).GetProperty(name,Private).GetValue(view);

    [TestCase(1)]
    [TestCase(2)]
    public void PinchClampsAndNeverOpensAfterEitherReleaseOrder(int released)
    {
        view.OnPointerDown(Finger(1,-30));
        view.OnPointerDown(Finger(2,30));
        view.OnDrag(Finger(2,280));
        Assert.That(Value("Zoom"),Is.EqualTo(2.7f).Within(.001f));
        view.OnPointerUp(Finger(released,0));
        view.OnPointerUp(Finger(3-released,0));
        Assert.That(opens,Is.Zero);
        view.OnPointerDown(Finger(1,0));
        view.OnPointerUp(Finger(1,0));
        Assert.That(opens,Is.EqualTo(1));
    }

    [Test]
    public void MenuSubmitHasUsableTargetOnlyDuringInspection()
    {
        var focus = view.GetComponent<UnityEngine.UI.Selectable>();
        Assert.That(focus && focus.IsInteractable(), Is.True);
        ExecuteEvents.Execute(view.gameObject,new BaseEventData(events),ExecuteEvents.submitHandler);
        Assert.That(opens, Is.EqualTo(1));
        typeof(BoundBookPresenter).GetMethod("BeginMotion",Private).Invoke(view,null);
        Assert.That(focus.IsInteractable(), Is.False);
        ExecuteEvents.Execute(view.gameObject,new BaseEventData(events),ExecuteEvents.submitHandler);
        Assert.That(opens, Is.EqualTo(1));
    }

    [Test]
    public void RollStartsAtTailCornerAndFinishesFlat()
    {
        var roll = typeof(BoundBookGraphic).GetMethod("RollAngle",BindingFlags.NonPublic|BindingFlags.Static);
        float Angle(float t,float u,float v) => (float)roll.Invoke(null,new object[] { t,u,v });
        Assert.That(Angle(.12f,1,0), Is.GreaterThan(.2f));
        Assert.That(Angle(.12f,1,1), Is.Zero);
        Assert.That(Angle(.12f,.5f,0), Is.Zero);
        Assert.That(Angle(.5f,1,0), Is.GreaterThan(Angle(.5f,.5f,0)));
        Assert.That(Angle(.5f,.5f,0), Is.GreaterThan(Angle(.5f,0,0)));
        foreach (float u in new[] {0,.5f,1})
            foreach (float v in new[] {0,.5f,1})
            {
                Assert.That(Angle(0,u,v),Is.Zero);
                Assert.That(Angle(1,u,v),Is.EqualTo(Mathf.PI).Within(.00001f));
            }
    }

    [Test]
    public void OpeningRecentersAndOnlyReturnsInputAfterSettling()
    {
        view.OnScroll(new PointerEventData(events){scrollDelta=Vector2.up});
        Assert.That(Value("Zoom"),Is.GreaterThan(1));
        void Call(string name,params object[] args) =>
            typeof(BoundBookPresenter).GetMethod(name,Private).Invoke(view,args);
        Call("BeginMotion");
        Call("Hinge",.5f,true);
        Assert.That(Value("OpenAmount"),Is.InRange(.01f,.99f));
        Assert.That(stack.blocksRaycasts,Is.False);
        Call("Hinge",1f,true);
        Call("Read");
        Assert.That(Value("Zoom"),Is.EqualTo(1));
        Assert.That(stack.blocksRaycasts && stack.interactable,Is.True);
        Assert.That(stack.transform.childCount,Is.Zero);
    }

    [TestCase("BookPage","INDEX",null,"DossierTabs")]
    [TestCase("SummaryPage","SUMMARY","Content/Body/PhotoColumn","Content/Body/RecordColumn")]
    [TestCase("MovesPage","MOVES","Content/DetailColumn","Content/Viewport")]
    [TestCase("LearnablePage","LEARN","Content/NoteColumn","Content/Viewport")]
    [TestCase("StylePage","STYLE","Content/PreviewColumn","Content/Viewport")]
    [TestCase("GrowthPage","GROWTH","Content/LeftColumn","Content/RightColumn")]
    public void BoundSpreadUsesBothLeavesAndRestoresDossier(string sheetName,string section,string left,string right)
    {
        var prefab = UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>(
            "Assets/Prefabs/UI/PlayerMenu/ChainlingDetailView.prefab");
        var source = prefab.transform.Find("DossierPageStack/"+sheetName);
        var page = (RectTransform)UnityEngine.Object.Instantiate(source,stack.transform,false);
        page.gameObject.SetActive(true);
        foreach (Transform child in page) child.gameObject.SetActive(true);
        var paper = page.GetComponent<UnityEngine.UI.Graphic>();
        var rows = page.Find(section=="INDEX" ? "DossierTabs" : "Content");
        int count = page.childCount;
        var face = page.GetComponentInChildren<TMPro.TMP_Text>(true).font;
        var type = typeof(BoundBookPresenter).Assembly.GetType("SignalJam.UI.MenuNavigation.BoundBookSpread");
        var accent=new Color32(122,48,69,255);
        var target=(RectTransform)page.Find(right);
        var original=target.anchorMin;
        using (var lease=(IDisposable)Activator.CreateInstance(type,Private,null,new object[]{page,face,section,accent},null))
        {
            Assert.That(paper.enabled,Is.False);
            Assert.That(target.anchorMin.x,Is.GreaterThan(.5f));
            if (left!=null)
            {
                type.GetMethod("BindSection",Private).Invoke(lease,new object[]{"Validape"});
                Assert.That(((RectTransform)page.Find(left)).anchorMax.x,Is.LessThan(.5f));
                Assert.That(page.Find("PunchHoles").gameObject.activeSelf,Is.False);
                foreach (Transform child in page.GetComponentsInChildren<Transform>())
                    Assert.That(child.name,Does.Not.Match("^(Tape.*|Staple|Paperclip|CoffeeRing)$"));
                if (section=="SUMMARY" || section=="STYLE")
                    Assert.That(page.Find(left).GetComponentInChildren<DossierPortrait>(true),Is.Not.Null);
            }
            if (section=="SUMMARY")
            {
                var grades=target.Find("Cards/ReportCard/Grades");
                Assert.That(grades.childCount,Is.EqualTo(6));
                foreach (RectTransform row in grades)
                {
                    Assert.That(row.Find("Stat").GetComponent<TMPro.TMP_Text>().fontSizeMin,Is.GreaterThanOrEqualTo(25));
                    Assert.That(((RectTransform)row.Find("Grade")).anchorMin.x,
                        Is.GreaterThan(((RectTransform)row.Find("Stat")).anchorMax.x));
                }
            }
            if (section=="GROWTH")
            {
                var radar=target.Find("AttributeRadar").GetComponent<SignalJam.UI.MenuNavigation.PartyTab.PartyTabAttributeRadarGraphic>();
                var icons=radar.transform.Find("StatIcons");
                Assert.That(icons.childCount,Is.EqualTo(5));
                for (int axis=0;axis<5;axis++)
                {
                    var icon=(RectTransform)icons.Find("Icon_"+axis);
                    var image=icon.GetComponent<Image>();
                    Assert.That(image.sprite,Is.Not.Null);
                    Assert.That((Color32)image.color,Is.EqualTo(accent));
                    var point=radar.GetAxisPoint(axis,radar.OuterRadius);
                    Assert.That(Vector2.Dot(icon.anchoredPosition-point,point.normalized),
                        Is.GreaterThan(icon.rect.width*.5f));
                }
            }
            if (section=="STYLE")
                CheckStyleFocus(type,lease,page);
            if (section=="INDEX")
            {
                Assert.That(page.Find("DossierHeader").gameObject.activeSelf,Is.False);
                Assert.That(rows.GetComponentsInChildren<UnityEngine.UI.Button>(true).Length,Is.EqualTo(5));
                var index=rows.GetComponentInChildren<ChainlingIndexRow>(true);
                foreach (var entry in rows.GetComponentsInChildren<ChainlingIndexRow>(true))
                {
                    var dots=(RectTransform)entry.transform.Find("Leader");
                    Assert.That(dots.GetComponent<TMPro.TMP_Text>().alignment,Is.EqualTo(TMPro.TextAlignmentOptions.Center));
                    Assert.That(dots.anchorMin.x+dots.anchorMax.x,Is.EqualTo(1.2f).Within(.001f));
                }
                index.ApplyInstant(true);
                Assert.That((Color32)index.SelectorRect.GetComponent<UnityEngine.UI.Image>().color,Is.EqualTo(accent));
                index.ApplyInstant(false);
                // Exercise both print paths, including ink on the reverse.
                object Call(string method,params object[] args) =>
                    typeof(BoundBookPresenter).GetMethod(method,Private).Invoke(view,args);
                Call("BeginMotion");
                Assert.That(Call("Print",page,false),Is.True);
                // Closed settle frames use a composite case underneath IndexRight.
                // The printed index must not cover the board in either direction.
                var rightInk=view.transform.Find("IndexRight").GetChild(0).GetComponent<BoundBookGraphic>();
                int PrintedVertices()
                {
                    using var mesh=new VertexHelper();
                    typeof(BoundBookGraphic).GetMethod("OnPopulateMesh",Private,null,new[]{typeof(VertexHelper)},null)
                        .Invoke(rightInk,new object[]{mesh});
                    return mesh.currentVertCount;
                }
                Call("Hinge",.1f,true);
                Assert.That(PrintedVertices(),Is.Zero);
                Call("Hinge",.55f,true);
                Assert.That(PrintedVertices(),Is.GreaterThan(0));
                Call("Hinge",.94f,false);
                Assert.That(PrintedVertices(),Is.Zero);
                Call("Hinge",1f,true);
                Call("Read");
                Call("Curl",0f,1);
                Assert.That(Call("Print",page,true),Is.True);
                Assert.That(Call("Print",page,false),Is.True);
                foreach (var layer in new[]{"Stationary","Leaf","Reverse"})
                {
                    var side = root.transform.Find(layer);
                    Assert.That(side.childCount,Is.GreaterThan(0));
                    Assert.That(Array.Exists(side.GetComponentsInChildren<BoundBookGraphic>(),
                        g => g.mainTexture==face.atlasTexture && g.material.shader.name=="Hidden/Chainbound/BoundInk"),Is.True,layer+" is missing text");
                }
                Call("Read");
            }
        }
        Assert.That(paper.enabled,Is.True);
        Assert.That(page.childCount,Is.EqualTo(count));
        Assert.That(rows.parent,Is.SameAs(page));
        Assert.That(target.anchorMin,Is.EqualTo(original));
        if (left!=null) Assert.That(page.Find("PunchHoles").gameObject.activeSelf,Is.True);
        if (section=="SUMMARY") Assert.That(rows.Find("Body/RecordColumn/Fields")!=null,Is.True);
        Assert.That(page.Find("Bound paper")==null,Is.True);
    }

    private static void CheckStyleFocus(Type type,IDisposable lease,RectTransform page)
    {
        var actions=page.Find("Content/PreviewColumn/Actions");
        var save=actions.Find("SaveButton").GetComponent<Button>();
        var revert=actions.Find("RevertButton").GetComponent<Button>();
        var template=page.Find("Content/Viewport/Rows/Appearance/OptionTemplate").GetComponent<DossierRowView>();
        DossierRowView Option(string name)
        {
            var row=UnityEngine.Object.Instantiate(template,template.transform.parent,false);
            row.name=name;
            row.gameObject.SetActive(true);
            return row;
        }
        var first=Option("Style_Variant");
        var second=Option("Style_Aura");
        type.GetMethod("BindSection",Private).Invoke(lease,new object[]{"Validape"});
        var controls=new List<Selectable>{first.Button,second.Button,save,revert};
        type.GetMethod("ConnectLeaves",Private).Invoke(lease,new object[]{controls,null});
        second.OnSelect(null);
        Assert.That(second.Button.navigation.selectOnLeft,Is.SameAs(revert));
        Assert.That(revert.navigation.selectOnLeft,Is.SameAs(save));
        Assert.That(save.navigation.selectOnRight,Is.SameAs(revert));
        Assert.That(revert.navigation.selectOnRight,Is.SameAs(second.Button));
        Assert.That(second.Button.navigation.selectOnUp,Is.SameAs(first.Button));
        Assert.That(save.navigation.selectOnLeft,Is.Null);
        Assert.That(second.Button.navigation.selectOnRight,Is.Null);
    }

    [TestCase(-57f,40f)]
    [TestCase(57f,-40f)]
    public void TiltUsesOneDepthSurfaceAndReleasesItOnOpen(float yaw,float pitch)
    {
        if (SystemInfo.graphicsDeviceType==UnityEngine.Rendering.GraphicsDeviceType.Null)
            Assert.Ignore("Requires a graphics device");
        var type=typeof(BoundBookPresenter);
        type.GetProperty("Tilt",Private).SetValue(view,new Vector2(yaw,pitch));
        type.GetMethod("RenderInspection",Private).Invoke(view,null);
        var texture=type.GetProperty("InspectionSurface",Private);
        var rt=(RenderTexture)texture.GetValue(view);
        Assert.That(rt,Is.Not.Null);
        Assert.That(rt.depth,Is.GreaterThanOrEqualTo(16));
        var previous=RenderTexture.active;
        var pixel=new Texture2D(1,1);
        try
        {
            RenderTexture.active=rt;
            pixel.ReadPixels(new Rect(rt.width/2,rt.height/2,1,1),0,0);
            Assert.That(pixel.GetPixel(0,0).a,Is.GreaterThan(.95f),"Book center was not drawn");
        }
        finally
        {
            RenderTexture.active=previous;
            UnityEngine.Object.DestroyImmediate(pixel);
        }
        type.GetMethod("BeginMotion",Private).Invoke(view,null);
        type.GetMethod("Hinge",Private).Invoke(view,new object[]{.6f,true});
        Assert.That(texture.GetValue(view),Is.Null);
    }

    private static System.Collections.IEnumerable BookParts()
    {
        foreach (var stem in new[] { "Tome", "Field", "Oak", "Star", "Iron", "Tide", "Silk", "Ember" })
        {
            yield return stem + "Body";
            yield return stem + "Board";
        }
    }

    [TestCaseSource(nameof(BookParts))]
    public void BindingImportsWithReadableUvAndDedicatedTrim(string part)
    {
        var model = Resources.Load<GameObject>("BoundTome/" + part);
        Assert.That(model,Is.Not.Null);
        var mesh = model.GetComponentInChildren<MeshFilter>().sharedMesh;
        Assert.That(mesh.isReadable,Is.True);
        Assert.That(mesh.uv.Length,Is.EqualTo(mesh.vertexCount));
        var material = model.GetComponentInChildren<MeshRenderer>().sharedMaterial;
        Assert.That(material.name,Is.EqualTo("TomeTrim"));
        Assert.That(material.GetTexture("_BaseMap").width,Is.EqualTo(1024));
        Assert.That(material.GetTexture("_BaseMap").height,Is.EqualTo(1024));
    }

    [Test]
    public void PreviewWrapIsPerBookAndRejectsFrontOnlyTextures()
    {
        var other = (BoundBookPresenter)typeof(BoundBookPresenter)
            .GetMethod("Create",BindingFlags.Static|BindingFlags.NonPublic)
            .Invoke(null,new object[]{stack,new BoundBookSettings(),null,(Action)(() => {})});
        var atlas = typeof(BoundBookPresenter).GetProperty("Atlas",Private);
        var set = typeof(BoundBookPresenter).GetMethod("SetAtlas",Private);
        var original = atlas.GetValue(other);
        var wrap = new Texture2D(1024,1024);
        try
        {
            set.Invoke(view,new object[]{Texture2D.blackTexture});
            Assert.That(atlas.GetValue(view),Is.SameAs(original));
            set.Invoke(view,new object[]{wrap});
            Assert.That(atlas.GetValue(view),Is.SameAs(wrap));
            Assert.That(atlas.GetValue(other),Is.SameAs(original));
        }
        finally { UnityEngine.Object.DestroyImmediate(wrap); }
    }

    [Test]
    public void CoverRequestRequiresKnownClusterAddressAndAtlasDimensions()
    {
        var cache = typeof(BoundBookPresenter).Assembly.GetType("SignalJam.UI.MenuNavigation.BoundCoverCache");
        var url = cache.GetMethod("AtlasUrl",BindingFlags.Static|BindingFlags.NonPublic);
        var header = cache.GetMethod("ValidHeader",BindingFlags.Static|BindingFlags.NonPublic);
        const string host = "https://example.invalid";
        string key = new string('1',32);
        string Resolve(string project,string cluster,string address) =>
            (string)url.Invoke(null,new object[]{project,cluster,address});
        Assert.That(Resolve(host,"devnet",key),Does.EndWith("/covers/v3/devnet/"+key+".png"));
        Assert.That(Resolve(host,"other",key),Is.Null);
        Assert.That(Resolve(host,"devnet","../"+key),Is.Null);
        Assert.That(Resolve("http://example.invalid","devnet",key),Is.Null);
        var bytes = System.IO.File.ReadAllBytes("Assets/Resources/BoundTome/TomeTrim.png");
        Assert.That(header.Invoke(null,new object[]{bytes}),Is.True);
        bytes[18] = 2;
        Assert.That(header.Invoke(null,new object[]{bytes}),Is.False);
    }

    [TestCase("Tome",78,106,24)]
    [TestCase("Field",65,88,10)]
    [TestCase("Oak",90,100,28)]
    [TestCase("Star",74,116,18)]
    [TestCase("Iron",84,108,36)]
    [TestCase("Tide",96,90,20)]
    [TestCase("Silk",68,100,14)]
    [TestCase("Ember",80,104,32)]
    [TestCase("missing",78,106,24)]
    public void PreviewSelectsExpectedPageBlock(string id,int width,int height,int depth)
    {
        var book = (BoundBookPresenter)typeof(BoundBookPresenter)
            .GetMethod("Create",BindingFlags.Static|BindingFlags.NonPublic)
            .Invoke(null,new object[]{stack,new BoundBookSettings {previewStyle=id},null,(Action)(() => {})});
        object style = typeof(BoundBookPresenter).GetProperty("Style",Private).GetValue(book);
        int Dimension(string field) => (int)style.GetType().GetField(field).GetValue(style);
        Assert.That(Dimension("pageWidth"),Is.EqualTo(width));
        Assert.That(Dimension("pageHeight"),Is.EqualTo(height));
        Assert.That(Dimension("depth"),Is.EqualTo(depth));
        Assert.That(style.GetType().GetField("id").GetValue(style),Is.EqualTo(id=="missing" ? "Tome" : id));
        var wrap = Resources.Load<Texture2D>("BoundTome/"+(id=="missing" ? "Tome" : id)+"Trim");
        Assert.That(wrap.filterMode,Is.EqualTo(FilterMode.Point));
        Assert.That(wrap.mipmapCount,Is.EqualTo(1));
        Assert.That(typeof(BoundBookPresenter).GetProperty("Atlas",Private).GetValue(book),Is.SameAs(wrap));
        var mesh = Resources.Load<GameObject>("BoundTome/"+(id=="missing" ? "Tome" : id)+"Body")
            .GetComponentInChildren<MeshFilter>().sharedMesh;
        foreach (var part in new[] {"Case","Board"})
        {
            var graphic = book.transform.Find(part).GetComponent<BoundBookGraphic>();
            Assert.That(graphic.mainTexture,Is.SameAs(wrap));
            var vertices = (Vector3[])typeof(BoundBookGraphic).GetField("local",Private).GetValue(graphic);
            Assert.That(vertices,Is.Not.Null,part+" fell back to placeholder geometry");
            Assert.That(vertices.Length,Is.GreaterThan(8));
        }
        Assert.That(mesh.bounds.size.z*16, Is.EqualTo(depth+3).Within(.01f));
    }

    [TestCase(30)]
    [TestCase(60)]
    [TestCase(120)]
    public void BookmarkTrailsTiltWithPinnedRootAndSettles(int fps)
    {
        object cloth = typeof(BoundBookPresenter).GetField("Cloth",Private).GetValue(view);
        var type = cloth.GetType();
        var step = type.GetMethod("Step",Private);
        Vector3 Bend(Vector3 point) => (Vector3)type.GetMethod("Bend",Private)
            .Invoke(cloth,new object[]{point,57f,78f});
        type.GetMethod("Reset",Private).Invoke(cloth,new object[]{Vector2.zero});
        var rootPoint = new Vector3(26,-57,12);
        var end = new Vector3(26,-69,12);
        for (int i=1; i<=fps*2; ++i)
        {
            float t = i/(float)fps;
            step.Invoke(cloth,new object[]{new Vector2(Mathf.Min(45,180*t),0),1f/fps,1f});
            Assert.That(Bend(rootPoint),Is.EqualTo(rootPoint));
            if (i == fps/4) Assert.That(Bend(end).x,Is.LessThan(end.x-.1f));
        }
        Assert.That(Vector3.Distance(Bend(end),end),Is.LessThan(.02f));
    }

    [Test]
    public void WrapPaletteRejectsOneChannelDriftAndTransparency()
    {
        var type = typeof(BoundBookPresenter).Assembly.GetType("SignalJam.UI.MenuNavigation.BoundBookCatalog");
        var catalog = type.GetProperty("Current",BindingFlags.NonPublic|BindingFlags.Static).GetValue(null);
        bool Accept(Color32 color) => (bool)type.GetMethod("Accepts",Private).Invoke(catalog,new object[]{color});
        Assert.That(Accept(new Color32(46,34,47,255)),Is.True);
        Assert.That(Accept(new Color32(46,34,48,255)),Is.False);
        Assert.That(Accept(new Color32(46,34,47,254)),Is.False);
    }
}
