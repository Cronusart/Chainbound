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
}
