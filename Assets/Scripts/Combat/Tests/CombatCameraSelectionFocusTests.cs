using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using NUnit.Framework;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    public sealed class CombatCameraSelectionFocusTests
    {
        private readonly List<Object> created = new List<Object>();

        [TearDown]
        public void TearDown()
        {
            for (int i = created.Count - 1; i >= 0; i--)
            {
                if (created[i] != null)
                    Object.DestroyImmediate(created[i]);
            }

            created.Clear();
        }

        [Test]
        public void SelectionPreview_FollowsCursorTarget_ThenReturnsToActorWhenCleared()
        {
            GameObject presenterObject = CreateObject("Presenter");
            Combat2BattlefieldPresenter presenter = presenterObject.AddComponent<Combat2BattlefieldPresenter>();
            Combat2ChainlingView actor = CreateView("actor", new Vector3(-4f, 0f, 0f));
            Combat2ChainlingView firstTarget = CreateView("first-target", new Vector3(3f, 0f, 0f));
            Combat2ChainlingView secondTarget = CreateView("second-target", new Vector3(5f, 0f, 0f));

            IDictionary viewLookup = GetField<IDictionary>(presenter, "_viewById");
            viewLookup.Add("actor", actor);
            viewLookup.Add("first-target", firstTarget);
            viewLookup.Add("second-target", secondTarget);

            presenter.SetSelectionPreview("actor", "first-target");
            AssertFocus(presenter, "SelectionTarget", firstTarget.CameraFocus);

            presenter.SetSelectionPreview("actor", "second-target");
            AssertFocus(presenter, "SelectionTarget", secondTarget.CameraFocus);

            presenter.ClearSelectionPreview();
            AssertFocus(presenter, "SelectionActor", actor.CameraFocus);
        }

        private Combat2ChainlingView CreateView(string instanceId, Vector3 position)
        {
            GameObject gameObject = CreateObject(instanceId);
            gameObject.transform.position = position;
            Combat2ChainlingView view = gameObject.AddComponent<Combat2ChainlingView>();
            SetField(view, "_instanceId", instanceId);
            return view;
        }

        private GameObject CreateObject(string name)
        {
            var gameObject = new GameObject(name);
            created.Add(gameObject);
            return gameObject;
        }

        private static void AssertFocus(Combat2BattlefieldPresenter presenter, string expectedMode, Transform expectedAnchor)
        {
            object mode = GetField<object>(presenter, "_cameraFocusMode");
            Transform anchor = GetField<Transform>(presenter, "_focusPrimaryAnchor");
            Assert.AreEqual(expectedMode, mode.ToString());
            Assert.AreSame(expectedAnchor, anchor);
        }

        private static T GetField<T>(object target, string fieldName)
        {
            FieldInfo field = target.GetType().GetField(fieldName, BindingFlags.Instance | BindingFlags.NonPublic);
            Assert.IsNotNull(field, fieldName);
            return (T)field.GetValue(target);
        }

        private static void SetField(object target, string fieldName, object value)
        {
            FieldInfo field = target.GetType().GetField(fieldName, BindingFlags.Instance | BindingFlags.NonPublic);
            Assert.IsNotNull(field, fieldName);
            field.SetValue(target, value);
        }
    }
}
