using System;
using System.Reflection;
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
        Assert.That(material.GetTexture("_BaseMap").height,Is.EqualTo(512));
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
        var wrap = new Texture2D(1024,512);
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
        Assert.That(Resolve(host,"devnet",key),Does.EndWith("/covers/v2/devnet/"+key+".png"));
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
        var mesh = Resources.Load<GameObject>("BoundTome/"+(id=="missing" ? "Tome" : id)+"Body")
            .GetComponentInChildren<MeshFilter>().sharedMesh;
        Assert.That(mesh.bounds.size.z*16, Is.EqualTo(depth+3).Within(.01f));
    }
}
