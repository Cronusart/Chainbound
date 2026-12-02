using NUnit.Framework;
using SignalJam.UI.MenuNavigation;
using UnityEditor;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    public sealed class ProfileShareCardRendererTests
    {
        private GameObject canvasObject;
        private AcademyIdCardView card;

        [SetUp]
        public void SetUp()
        {
            canvasObject = new GameObject("ProfileShareCardRendererTests", typeof(RectTransform), typeof(Canvas));
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/UI/PlayerMenu/AcademyIdCard.prefab");
            card = Object.Instantiate(prefab, canvasObject.transform, false).GetComponent<AcademyIdCardView>();
        }

        [TearDown]
        public void TearDown()
        {
            Object.DestroyImmediate(canvasObject);
        }

        [Test]
        public void Scale_IsAnIntegerThatKeepsTheImageUnderTheCap()
        {
            var size = new Vector2(1440f, 960f);
            Assert.That(ProfileShareCardRenderer.ResolveScale(size, 2), Is.EqualTo(2));
            Assert.That(ProfileShareCardRenderer.ResolveScale(size, 3), Is.EqualTo(2), "4320 px would pass the 3200 px cap");
            Assert.That(ProfileShareCardRenderer.ResolveScale(size, 0), Is.EqualTo(1));
        }

        [Test]
        public void Render_IsTheCardAloneAtTwiceItsSize()
        {
            ProfileCardModel model = ProfileCardModelBuilder.Build(new ProfileCardInputs { SessionName = "Noor", Guest = false });
            card.ShowBack(true, false);

            Texture2D image = ProfileShareCardRenderer.Render(card, model, new ProfileCardArt(), 2);
            try
            {
                Assert.That(image, Is.Not.Null);
                Assert.That(image.width, Is.EqualTo(2880));
                Assert.That(image.height, Is.EqualTo(1920));
                Assert.That(image.GetPixel(1, 1).a, Is.EqualTo(0f).Within(0.01f), "the rounded corner stays transparent");
                Assert.That(image.GetPixel(image.width / 2, image.height / 2).a, Is.EqualTo(1f).Within(0.01f), "the card is opaque");
            }
            finally
            {
                Object.DestroyImmediate(image);
            }

            Assert.That(card.ShowingBack, Is.True, "the card on screen keeps its side");
            Assert.That(GameObject.Find("ProfileShareRender"), Is.Null, "the render rig is cleaned up");
        }
    }
}
