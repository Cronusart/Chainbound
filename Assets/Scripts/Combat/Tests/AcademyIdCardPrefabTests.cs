using System.Collections.Generic;
using NUnit.Framework;
using SignalJam.UI.MenuNavigation;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;

namespace Chainbound.Combat.Tests
{
    /// <summary>The ID card and its Profile stage as authored: wiring, bounds, type, palette and touch targets.</summary>
    public sealed class AcademyIdCardPrefabTests
    {
        private const string CardPath = "Assets/Prefabs/UI/PlayerMenu/AcademyIdCard.prefab";
        private const string ProfilePath = "Assets/Prefabs/UI/PlayerMenu/ProfileView.prefab";

        private GameObject canvasObject;
        private AcademyIdCardView card;

        [SetUp]
        public void SetUp()
        {
            canvasObject = new GameObject("AcademyIdCardPrefabTests", typeof(RectTransform), typeof(Canvas));
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(CardPath);
            Assert.That(prefab, Is.Not.Null, CardPath);
            GameObject instance = Object.Instantiate(prefab, canvasObject.transform, false);
            card = instance.GetComponent<AcademyIdCardView>();
            card.Bind(ProfileCardModelBuilder.Build(new ProfileCardInputs()), new ProfileCardArt());
            Canvas.ForceUpdateCanvases();
        }

        [TearDown]
        public void TearDown()
        {
            Object.DestroyImmediate(canvasObject);
        }

        [Test]
        public void Card_IsFullyWired()
        {
            var so = new SerializedObject(card);
            var missing = new List<string>();
            SerializedProperty property = so.GetIterator();
            for (bool more = property.NextVisible(true); more; more = property.NextVisible(false))
            {
                if (property.propertyType == SerializedPropertyType.ObjectReference && property.name != "m_Script" &&
                    property.objectReferenceValue == null)
                    missing.Add(property.propertyPath);
                if (property.isArray && property.propertyType == SerializedPropertyType.Generic)
                {
                    for (int i = 0; i < property.arraySize; i++)
                    {
                        SerializedProperty element = property.GetArrayElementAtIndex(i);
                        if (element.propertyType == SerializedPropertyType.ObjectReference && element.objectReferenceValue == null)
                            missing.Add(element.propertyPath);
                    }
                }
            }

            Assert.That(missing, Is.Empty, "unwired: " + string.Join(", ", missing));
            Assert.That(card.AchievementSlots, Is.EqualTo(8));
            Assert.That(so.FindProperty("careerLabels").arraySize, Is.EqualTo(ProfileCardFormatter.CareerLabels.Length));
        }

        [Test]
        public void FrontAndBack_StayOnTheCard()
        {
            foreach (bool back in new[] { false, true })
            {
                card.ShowBack(back, false);
                Canvas.ForceUpdateCanvases();
                Rect bounds = WorldRect(card.Rect);
                bounds.xMin -= 2f;
                bounds.yMin -= 2f;
                bounds.xMax += 2f;
                bounds.yMax += 2f;
                var outside = new List<string>();
                foreach (Graphic graphic in card.GetComponentsInChildren<Graphic>(false))
                {
                    Rect rect = WorldRect(graphic.rectTransform);
                    if (!bounds.Contains(rect.min) || !bounds.Contains(rect.max))
                        outside.Add(graphic.name);
                }

                Assert.That(outside, Is.Empty, (back ? "back" : "front") + " pokes off the card: " + string.Join(", ", outside));
            }
        }

        [Test]
        public void Type_IsTheDossiersStampAndTypewriter()
        {
            foreach (TMP_Text label in card.GetComponentsInChildren<TMP_Text>(true))
            {
                string font = label.font != null ? label.font.name : "";
                string material = label.fontSharedMaterial != null ? label.fontSharedMaterial.name : "";
                bool stamp = font == "PixeloidSans SDF" && material.StartsWith("PixeloidSans_Stamp");
                bool typed = font == "PixeloidMono SDF" && material.StartsWith("PixeloidMono_Typed");
                Assert.That(stamp || typed, Is.True, $"{label.name}: {font} / {material}");
            }
        }

        [Test]
        public void Inks_AreOnTheResurrect64Palette()
        {
            var offPalette = new List<string>();
            foreach (Graphic graphic in card.GetComponentsInChildren<Graphic>(true))
            {
                Color32 ink = graphic.color;
                ink.a = 255;
                if (!Resurrect64Palette.Contains(ink))
                    offPalette.Add(graphic.name + " #" + ColorUtility.ToHtmlStringRGB(graphic.color));
            }

            Assert.That(offPalette, Is.Empty, string.Join(", ", offPalette));
        }

        [Test]
        public void ProfileStage_SitsInTheCentreSlotWithThumbSizedTouchButtons()
        {
            var view = AssetDatabase.LoadAssetAtPath<GameObject>(ProfilePath);
            Assert.That(view, Is.Not.Null, ProfilePath);
            var stage = (RectTransform)view.transform.Find("IdCardStage");
            Assert.That(stage, Is.Not.Null, "IdCardStage");
            Assert.That(stage.anchorMin.x, Is.GreaterThanOrEqualTo(0.206f - 0.001f));
            Assert.That(stage.anchorMax.x, Is.LessThanOrEqualTo(0.794f + 0.001f));
            Assert.That(stage.anchorMin.y, Is.GreaterThanOrEqualTo(0.014f - 0.001f));
            Assert.That(stage.anchorMax.y, Is.LessThanOrEqualTo(0.889f + 0.001f),
                "below the controller HUD's top-centre notch, so the card's header never runs under it");
            Assert.That(stage.GetComponentInChildren<AcademyIdCardView>(true), Is.Not.Null);

            foreach (string name in new[] { "ShareButton", "TurnOverButton" })
            {
                Transform node = stage.Find("Controls/" + name);
                Assert.That(node, Is.Not.Null, name);
                Button button = node.GetComponent<Button>();
                Assert.That(button.navigation.mode, Is.EqualTo(Navigation.Mode.None), name + " is touch only");
                Vector2 size = ((RectTransform)node).sizeDelta;
                Assert.That(Mathf.Min(size.x, size.y), Is.GreaterThanOrEqualTo(84f), name);
            }

            Transform oldSheet = view.transform.Find("ProfileSheet");
            Assert.That(oldSheet == null || !oldSheet.gameObject.activeSelf, Is.True, "the old career sheet stays off");
            var screen = view.GetComponent<ProfileMenuScreen>();
            Assert.That(screen.HasEmbeddedLayout, Is.True);
        }

        [Test]
        public void EquipHighlight_StaysThroughLaterBindsWithoutTurningTheCard()
        {
            var stamp = (Component)new SerializedObject(card).FindProperty("newStamp").objectReferenceValue;
            card.PlayEquipHighlight("head");
            Assert.That(card.HighlightedSlot, Is.EqualTo("head"));
            Assert.That(stamp.gameObject.activeSelf, Is.True, "NEW is stamped on the head chip");

            // The player turns the card over, then stats or gear arrive and the screen binds again.
            card.ShowBack(true, false);
            card.Bind(ProfileCardModelBuilder.Build(new ProfileCardInputs { SessionName = "Noor" }), new ProfileCardArt());
            Assert.That(card.ShowingBack, Is.True, "a rebind doesn't turn the card back to its front");
            Assert.That(stamp.gameObject.activeSelf, Is.True, "and the stamp stays where it landed");

            card.ClearEquipHighlight();
            Assert.That(card.HighlightedSlot, Is.Empty);
            Assert.That(stamp.gameObject.activeSelf, Is.False);
            card.Bind(ProfileCardModelBuilder.Build(new ProfileCardInputs()), new ProfileCardArt());
            Assert.That(stamp.gameObject.activeSelf, Is.False, "an ordinary visit binds with no stamp");
        }

        [Test]
        public void PartnerName_ShrinksToFitTheLongestNickname()
        {
            var label = (TMP_Text)new SerializedObject(card).FindProperty("partnerName").objectReferenceValue;
            Assert.That(label.enableAutoSizing, Is.True);
            Assert.That(label.fontSizeMax, Is.EqualTo(28f));
            Assert.That(label.fontSizeMin, Is.LessThanOrEqualTo(22f));
            Assert.That(label.overflowMode, Is.EqualTo(TextOverflowModes.Ellipsis));

            label.text = new string('W', ChainlingDisplayNameRules.MaximumLength);
            label.ForceMeshUpdate();
            Assert.That(label.isTextTruncated, Is.False, "a full-length nickname fits without the ellipsis");
        }

        [Test]
        public void GearChips_FitEveryCatalogWearableAndEffect()
        {
            var chip = (ProfileGearChipView)new SerializedObject(card).FindProperty("bodyChip").objectReferenceValue;
            var chipSo = new SerializedObject(chip);
            var caption = (TMP_Text)chipSo.FindProperty("slotLabel").objectReferenceValue;
            var name = (TMP_Text)chipSo.FindProperty("nameLabel").objectReferenceValue;
            var effect = (TMP_Text)chipSo.FindProperty("detailLabel").objectReferenceValue;

            var catalog = JsonUtility.FromJson<CatalogRecipes>(Resources.Load<TextAsset>("Equipment/Catalog").text);
            Assert.That(catalog.recipes, Is.Not.Empty);
            var cut = new List<string>();
            foreach (CatalogRecipe recipe in catalog.recipes)
            {
                foreach (string effectId in recipe.effects)
                {
                    int strongest = EquipmentWorkbench.FindEffect(effectId)?.cap ?? 0;
                    chip.Bind(new ProfileGearChip
                    {
                        Slot = recipe.slot,
                        IsEmpty = false,
                        Name = recipe.name,
                        Rarity = char.ToUpperInvariant(recipe.rarity[0]) + recipe.rarity.Substring(1),
                        Effect = EquipmentWorkbench.DisplayEffect(effectId, strongest),
                    }, null);

                    foreach (TMP_Text label in new[] { name, effect })
                    {
                        label.ForceMeshUpdate();
                        if (label.isTextTruncated && !cut.Contains(label.text))
                            cut.Add(label.text);
                    }

                    float captionWidth = caption.GetPreferredValues(caption.text, float.PositiveInfinity, float.PositiveInfinity).x;
                    if (captionWidth > caption.rectTransform.rect.width && !cut.Contains(caption.text))
                        cut.Add(caption.text);
                }
            }

            Assert.That(cut, Is.Empty, "cut off on the gear chip: " + string.Join(", ", cut));
        }

        [System.Serializable]
        private sealed class CatalogRecipes
        {
            public CatalogRecipe[] recipes;
        }

        [System.Serializable]
        private sealed class CatalogRecipe
        {
            public string name;
            public string slot;
            public string rarity;
            public string[] effects;
        }

        [Test]
        public void PartyLead_IsTheLowestFilledSlot()
        {
            var roster = new PlayerRosterSnapshot
            {
                chainlings = new List<PlayerRosterEntry>
                {
                    new PlayerRosterEntry { isPartyMember = false, partySlot = -1, snapshot = new ChainlingSnapshot { speciesId = "a" } },
                    new PlayerRosterEntry { isPartyMember = true, partySlot = 2, snapshot = new ChainlingSnapshot { speciesId = "b" } },
                    new PlayerRosterEntry { isPartyMember = true, partySlot = 0, snapshot = new ChainlingSnapshot { speciesId = "c" } },
                },
            };

            Assert.That(ProfileMenuScreen.PartyLead(roster).snapshot.speciesId, Is.EqualTo("c"));
            Assert.That(ProfileMenuScreen.PartyLead(new PlayerRosterSnapshot()), Is.Null);
            Assert.That(ProfileMenuScreen.PartyLead(null), Is.Null);
        }

        private static Rect WorldRect(RectTransform rect)
        {
            var corners = new Vector3[4];
            rect.GetWorldCorners(corners);
            float minX = Mathf.Min(corners[0].x, corners[1].x, corners[2].x, corners[3].x);
            float maxX = Mathf.Max(corners[0].x, corners[1].x, corners[2].x, corners[3].x);
            float minY = Mathf.Min(corners[0].y, corners[1].y, corners[2].y, corners[3].y);
            float maxY = Mathf.Max(corners[0].y, corners[1].y, corners[2].y, corners[3].y);
            return Rect.MinMaxRect(minX, minY, maxX, maxY);
        }
    }
}
