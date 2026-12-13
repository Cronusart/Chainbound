using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation.Editor.Tests
{
    public sealed class RamShopViewAuthoringTests
    {
        [Test]
        public void PlayerMenuRoot_KeepsTheEmbeddedRamShopWithoutAMenuButton()
        {
            GameObject root = PrefabUtility.LoadPrefabContents("Assets/Prefabs/UI/PlayerMenu/PlayerMenuRoot.prefab");
            try
            {
                PlayerMenuController controller = root.GetComponent<PlayerMenuController>();
                Assert.NotNull(controller);
                Assert.AreEqual(5, controller.GetTabDefinitions().Length);
                Assert.AreEqual(5, controller.GetTabScreenCount());
                Assert.IsFalse(controller.GetTabDefinitions().Any(definition =>
                    definition != null && (definition.TabId == "ram_shop" || definition.TabId == "colosseum")));
                Assert.IsNull(root.GetComponentsInChildren<Transform>(true)
                    .FirstOrDefault(item => item.name == "RamShopTabButton" || item.name == "colosseumTabButton"));

                RamShopScreen shop = root.GetComponentsInChildren<RamShopScreen>(true).Single();
                Assert.AreEqual("ram_shop", shop.ScreenId);
                Assert.IsTrue(shop.HasEmbeddedLayout);
                Assert.IsEmpty(shop.GetComponentsInChildren<Canvas>(true), "Shop must reuse the Player Menu root Canvas.");

                RectTransform primary = shop.GetComponentsInChildren<RectTransform>(true).Single(item => item.name == "PrimaryCenter");
                Assert.AreEqual(new Vector2(0.206f, 0.014f), primary.anchorMin);
                Assert.AreEqual(new Vector2(0.794f, 0.951f), primary.anchorMax);

                Button[] buttons = shop.GetComponentsInChildren<Button>(true);
                Assert.IsTrue(buttons.Any(button => button.name == "Tender_SOL"));
                Assert.IsTrue(buttons.Any(button => button.name == "ConfirmButton"));
                Assert.IsTrue(buttons.Any(button => button.name == "CancelConfirmButton"));
                AssertBundleCards(shop.gameObject);
                foreach (Button button in buttons)
                {
                    LayoutElement layout = button.GetComponent<LayoutElement>();
                    if (layout != null && layout.preferredHeight >= 0f)
                        Assert.GreaterOrEqual(layout.preferredHeight, 60f, button.name);
                }
            }
            finally
            {
                PrefabUtility.UnloadPrefabContents(root);
            }
        }

        [Test]
        public void Shop_BuildsOneCardPerCatalogPackWithComputedValue()
        {
            GameObject view = (GameObject)PrefabUtility.InstantiatePrefab(
                AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/UI/PlayerMenu/RamShopView.prefab"));
            try
            {
                var catalog = new Chainbound.Combat.RamCatalog { checkoutAvailable = true };
                (string sku, int ram, long cents)[] tiers =
                {
                    ("ram_t1", 100, 99), ("ram_t2", 525, 499), ("ram_t3", 1100, 999), ("ram_t4", 2300, 1999), ("ram_t5", 6250, 4999),
                };
                foreach (var tier in tiers)
                {
                    var bundle = new Chainbound.Combat.RamBundle { sku = tier.sku, displayName = tier.sku, ramAmount = tier.ram.ToString(), usdPriceCents = tier.cents };
                    bundle.prices.Add(new Chainbound.Combat.RamTender { tender = "SOL", atomicAmount = (tier.cents * 66667).ToString(), decimals = 9, indicative = true });
                    catalog.bundles.Add(bundle);
                }

                RamShopScreen screen = view.GetComponent<RamShopScreen>();
                screen.PreviewCatalog(catalog);

                RamBundleCardPresenter[] shown = view.GetComponentsInChildren<RamBundleCardPresenter>(false);
                Assert.AreEqual(5, shown.Length, "one card per pack: the last authored cell is cloned");
                Assert.That(shown.Select(card => card.Sku), Is.EqualTo(tiers.Select(tier => tier.sku)));
                Assert.That(shown.Single(card => card.Featured).Sku, Is.EqualTo("ram_t5"), "best value leads");

                RamBundleCardPresenter t2 = shown[1];
                Assert.AreEqual("525 RAM", Text(t2, "RamAmountLabel"));
                Assert.AreEqual("$4.99", Text(t2, "PriceLabel"));
                StringAssert.StartsWith(RamShopCardModels.Approx, Text(t2, "PriceNoteLabel"));
                Assert.AreEqual("500 " + RamBundleCardPresenter.PlusMark + " 25 BONUS", Text(t2, "ValueLabel"));
                Assert.IsTrue(Part(t2, "DiscountRibbon").gameObject.activeSelf);
                Assert.AreEqual(RamBundleCardPresenter.RibbonText(5), Text(t2, "DiscountRibbon"));
                Assert.IsFalse(Part(shown[0], "DiscountRibbon").gameObject.activeSelf, "the entry pack claims no bonus");
                Assert.IsTrue(Part(shown[4], "Badge").gameObject.activeSelf);
                Assert.AreEqual(RamShopCardModels.BestValueBadge, Text(shown[4], "Badge"));

                TMPro.TMP_Text rate = new SerializedObject(screen).FindProperty("rateLabel").objectReferenceValue as TMPro.TMP_Text;
                StringAssert.Contains("100 RAM PER $1", rate.text);
            }
            finally
            {
                Object.DestroyImmediate(view);
            }
        }

        private static string Text(RamBundleCardPresenter card, string part)
        {
            return Part(card, part).GetComponentInChildren<TMPro.TMP_Text>(true).text;
        }

        private static readonly string[] CardParts =
        {
            "TierLabel", "ValueLabel", "RamAmountLabel", "PriceLabel", "PriceNoteLabel", "DiscountRibbon", "Badge", "CoversStamp", "Shine",
        };

        private static void AssertBundleCards(GameObject shop)
        {
            RamBundleCardPresenter[] cards = shop.GetComponentsInChildren<RamBundleCardPresenter>(true);
            Assert.GreaterOrEqual(cards.Length, 3, "authored cells; the shop clones the last one for each extra pack");
            foreach (RamBundleCardPresenter card in cards)
                AssertCard(card);
            Assert.IsNull(shop.GetComponentsInChildren<Transform>(true).FirstOrDefault(item => item.name == "BundleGrid"));

            // Discounts are never authored: ribbons, bonuses and badges come from the catalog's real prices at runtime.
            foreach (TMPro.TMP_Text text in shop.GetComponentsInChildren<TMPro.TMP_Text>(true))
                StringAssert.DoesNotContain("% OFF", text.text, text.name);

            RamShopScreen screen = shop.GetComponent<RamShopScreen>();
            var serializedScreen = new SerializedObject(screen);
            foreach (string field in new[] { "presentation", "fx", "bundleRow", "rateLabel", "requestBanner", "tenderRail", "confirmBackdrop", "quoteTimerFill", "quoteTimerLabel" })
                Assert.NotNull(serializedScreen.FindProperty(field).objectReferenceValue, "RamShopScreen." + field);
        }

        private static void AssertCard(RamBundleCardPresenter card)
        {
            string name = card.name;
            SerializedObject serialized = new SerializedObject(card);
            Assert.AreEqual(1.03f, serialized.FindProperty("pulseScale").floatValue, 0.0001f);
            Assert.NotNull(serialized.FindProperty("revealRoot").objectReferenceValue, name);
            Assert.NotNull(serialized.FindProperty("revealGroup").objectReferenceValue, name);
            Assert.NotNull(serialized.FindProperty("selectionGlow").objectReferenceValue, name);
            Assert.NotNull(serialized.FindProperty("priceLabel").objectReferenceValue as TMPro.TMP_Text, name);
            SerializedProperty frames = serialized.FindProperty("frames");
            Assert.AreEqual(8, frames.arraySize);
            for (int i = 0; i < frames.arraySize; i++)
            {
                Sprite sprite = frames.GetArrayElementAtIndex(i).objectReferenceValue as Sprite;
                Assert.NotNull(sprite, name);
                TextureImporter importer = AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(sprite)) as TextureImporter;
                Assert.NotNull(importer);
                Assert.AreEqual(TextureImporterType.Sprite, importer.textureType);
                Assert.AreEqual(FilterMode.Point, importer.filterMode);
            }

            foreach (string part in CardParts)
                Assert.NotNull(Part(card, part), name + " has " + part);

            // Badges, Rog's stamp and the shine show only when a bound pack calls for them.
            foreach (string part in new[] { "Badge", "CoversStamp", "Shine" })
                Assert.IsFalse(Part(card, part).gameObject.activeSelf, name + " " + part + " starts hidden");
        }

        private static Transform Part(RamBundleCardPresenter card, string part)
        {
            return card.GetComponentsInChildren<Transform>(true).FirstOrDefault(item => item.name == part);
        }

        [Test]
        public void PlayerMenuRoot_RamIconTracksTheValueWidth()
        {
            GameObject root = PrefabUtility.LoadPrefabContents("Assets/Prefabs/UI/PlayerMenu/PlayerMenuRoot.prefab");
            try
            {
                Transform value = root.GetComponentsInChildren<Transform>(true).Single(item => item.name == "RamValue");
                Transform icon = root.GetComponentsInChildren<Transform>(true).Single(item => item.name == "RamIcon");
                Assert.AreEqual(value.parent, icon.parent);
                Assert.Greater(icon.GetSiblingIndex(), value.GetSiblingIndex());

                HorizontalLayoutGroup row = value.parent.GetComponent<HorizontalLayoutGroup>();
                Assert.NotNull(row);
                Assert.IsTrue(row.childControlWidth);
                Assert.IsFalse(row.childForceExpandWidth);

                LayoutElement iconLayout = icon.GetComponent<LayoutElement>();
                Assert.NotNull(iconLayout);
                Assert.AreEqual(0f, iconLayout.flexibleWidth);
                Assert.Greater(iconLayout.preferredWidth, 0f);

                PlayerMenuOverviewPanel overview = root.GetComponentInChildren<PlayerMenuOverviewPanel>(true);
                SerializedObject serialized = new SerializedObject(overview);
                Assert.AreEqual(value.GetComponent<TMPro.TMP_Text>(), serialized.FindProperty("ramValueLabel").objectReferenceValue);
            }
            finally
            {
                PrefabUtility.UnloadPrefabContents(root);
            }
        }

        [TestCase("1", 9, "0.000000001")]
        [TestCase("1000000", 6, "1")]
        [TestCase("1234500", 6, "1.2345")]
        [TestCase("18446744073709551615", 9, "18446744073.709551615")]
        public void AtomicFormatter_PreservesExactDecimalStrings(string amount, int decimals, string expected)
        {
            Assert.AreEqual(expected, Chainbound.Combat.RamAtomicAmountFormatter.Format(amount, decimals));
        }
    }
}
