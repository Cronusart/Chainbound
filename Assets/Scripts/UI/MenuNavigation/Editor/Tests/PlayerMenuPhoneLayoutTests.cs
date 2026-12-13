using System.Collections.Generic;
using System.Linq;
using Chainbound.Combat;
using NUnit.Framework;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation.Editor.Tests
{
    /// <summary>
    /// Player Menu screens at phone shapes, in canvas units after the menu's scaler (2670x1200, match 0.5):
    /// 20:9 2670x1200, 16:9 1920x1080 (2387x1342) and 21:9 2560x1080 (2756x1163). The controller HUD stretches with the
    /// screen, so its slots are fixed fractions; anything sized in fixed units has to be checked at each shape.
    /// </summary>
    public sealed class PlayerMenuPhoneLayoutTests
    {
        private const string InventoryPath = "Assets/Prefabs/UI/PlayerMenu/InventoryView.prefab";
        private const string ShopPath = "Assets/Prefabs/UI/PlayerMenu/RamShopView.prefab";
        // The HUD's top-centre notch: content under it ends at this fraction of the screen height.
        private const float NotchBottom = 0.889f;
        private const string ListArea = "SafeContent/ListPanel/ItemListArea";
        private const string DetailFrame = "SafeContent/ListPanel/ItemDetailArea/ItemDescriptionFrame";
        private static readonly Vector2[] PhoneCanvases = { new Vector2(2670f, 1200f), new Vector2(2387f, 1342f), new Vector2(2756f, 1163f) };

        [Test]
        public void InventorySectionFrames_NeverOverlapAtAnyPhoneShape()
        {
            foreach (Vector2 size in PhoneCanvases)
            {
                GameObject host = Place(size, out RectTransform hostRect, out GameObject view);
                try
                {
                    Rect category = RectIn(hostRect, view.transform.Find("CategorySectionFrame"));
                    Rect list = RectIn(hostRect, view.transform.Find("ListSectionFrame"));
                    Rect actions = RectIn(hostRect, view.transform.Find("ActionsSectionFrame"));
                    Assert.That(list.xMin, Is.GreaterThanOrEqualTo(category.xMax), size + ": the list frame clears the category rail");
                    Assert.That(list.xMax, Is.LessThanOrEqualTo(actions.xMin), size + ": the list frame clears the actions panel");

                    Rect listPanel = RectIn(hostRect, view.transform.Find("SafeContent/ListPanel"));
                    Assert.That(list.Contains(listPanel.min) && list.Contains(listPanel.max), Is.True,
                        size + ": the list frame surrounds the list it frames");
                }
                finally
                {
                    Object.DestroyImmediate(host);
                }
            }
        }

        [Test]
        public void InventoryEmptyLabel_FitsItsListAtAnyPhoneShape()
        {
            foreach (Vector2 size in PhoneCanvases)
            {
                GameObject host = Place(size, out _, out GameObject view);
                try
                {
                    var label = view.transform.Find(ListArea + "/ItemRowsViewport/EmptyListLabel").GetComponent<TMP_Text>();
                    label.gameObject.SetActive(true);
                    label.ForceMeshUpdate();
                    Assert.That(label.textBounds.size.x, Is.LessThanOrEqualTo(label.rectTransform.rect.width + 0.5f),
                        size + ": '" + label.text.Replace("\n", " / ") + "' fits across its list");
                }
                finally
                {
                    Object.DestroyImmediate(host);
                }
            }
        }

        /// <summary>
        /// The list area once mixed fixed offsets with proportional anchors: at 16:9 its scrollbar got a negative width,
        /// the rows sat in a fixed-height box at the bottom, and a dead band opened beside the detail area.
        /// </summary>
        [Test]
        public void InventoryListArea_FillsItsPanelAtAnyPhoneShape()
        {
            foreach (Vector2 size in PhoneCanvases)
            {
                GameObject host = Place(size, out RectTransform hostRect, out GameObject view);
                try
                {
                    Rect area = RectIn(hostRect, view.transform.Find(ListArea));
                    Rect viewport = RectIn(hostRect, view.transform.Find(ListArea + "/ItemRowsViewport"));
                    Rect scrollbar = RectIn(hostRect, view.transform.Find(ListArea + "/ItemRowsScrollbar"));
                    Rect detail = RectIn(hostRect, view.transform.Find("SafeContent/ListPanel/ItemDetailArea"));

                    Assert.That(scrollbar.width, Is.GreaterThanOrEqualTo(48f), size + ": the scrollbar keeps its width");
                    Assert.That(Inside(area, scrollbar) && Inside(area, viewport), Is.True, size + ": scrollbar and rows stay in the list area");
                    Assert.That(scrollbar.xMax, Is.LessThanOrEqualTo(viewport.xMin), size + ": the scrollbar clears the rows");
                    Assert.That(area.yMax - viewport.yMax, Is.LessThanOrEqualTo(40f), size + ": the rows start at the top of the list area");
                    Assert.That(viewport.yMin - area.yMin, Is.LessThanOrEqualTo(40f), size + ": and run to its bottom");
                    Assert.That(area.xMax, Is.LessThanOrEqualTo(detail.xMin), size + ": the list clears the detail area");
                    Assert.That(detail.xMin - area.xMax, Is.LessThanOrEqualTo(24f), size + ": with no dead band between them");
                }
                finally
                {
                    Object.DestroyImmediate(host);
                }
            }
        }

        /// <summary>Every bag item, wearable and material name fits its row and the detail header without the ellipsis.</summary>
        [Test]
        public void InventoryNames_FitTheirRowAndDetailAtAnyPhoneShape()
        {
            List<string> names = LongestNames();
            foreach (Vector2 size in PhoneCanvases)
            {
                GameObject host = Place(size, out _, out GameObject view);
                try
                {
                    Transform template = view.transform.Find(ListArea + "/ItemRowsViewport/Rows/ItemRowTemplate");
                    template.gameObject.SetActive(true);
                    LayoutRebuilder.ForceRebuildLayoutImmediate((RectTransform)template.parent);
                    var labels = new[]
                    {
                        template.Find("NameLabel").GetComponent<TMP_Text>(),
                        view.transform.Find(DetailFrame + "/DetailName").GetComponent<TMP_Text>(),
                    };
                    var cut = new List<string>();
                    foreach (TMP_Text label in labels)
                    {
                        Assert.That(label.overflowMode, Is.Not.EqualTo(TextOverflowModes.Overflow), label.name + " stays inside its box");
                        foreach (string name in names)
                        {
                            label.text = name;
                            label.ForceMeshUpdate();
                            if (label.isTextTruncated)
                                cut.Add(label.name + " '" + name + "'");
                        }
                    }

                    Assert.That(cut, Is.Empty, size + ": cut off: " + string.Join(", ", cut));
                }
                finally
                {
                    Object.DestroyImmediate(host);
                }
            }
        }

        /// <summary>
        /// The RAM shop with the five-tier USD ladder and Rog's request: the five cards sit side by side inside their row
        /// without overlapping, the featured card is the widest, and every label on every card fits without being cut.
        /// </summary>
        [Test]
        public void RamShop_FivePacksAndTheirTextFitAtAnyPhoneShape()
        {
            foreach (Vector2 size in PhoneCanvases)
            {
                GameObject host = PlaceShop(size, out RectTransform hostRect, out RamShopScreen shop);
                try
                {
                    shop.ApplyOpenRequest(new RamShopOpenRequest { TargetRam = 1000, SpeakerName = "Rog", ReasonLine = "VARIANT FOR KITSAUTO" });
                    shop.PreviewCatalog(LadderCatalog());
                    var row = (RectTransform)shop.transform.GetComponentsInChildren<Transform>(true).Single(t => t.name == "BundleRow");
                    LayoutRebuilder.ForceRebuildLayoutImmediate(row);

                    RamBundleCardPresenter[] cards = row.GetComponentsInChildren<RamBundleCardPresenter>(false);
                    Assert.That(cards.Length, Is.EqualTo(5), size + ": one card per pack");
                    Rect rowRect = RectIn(hostRect, row);
                    var rects = cards.Select(card => RectIn(hostRect, card.transform)).ToList();
                    for (int i = 0; i < rects.Count; i++)
                    {
                        Assert.That(Inside(rowRect, rects[i]), Is.True, size + " " + cards[i].Sku + " inside the row");
                        for (int j = i + 1; j < rects.Count; j++)
                            Assert.That(rects[i].Overlaps(rects[j]), Is.False, size + " " + cards[i].Sku + " overlaps " + cards[j].Sku);
                    }

                    int featured = System.Array.FindIndex(cards, card => card.Featured);
                    Assert.That(rects[featured].width, Is.GreaterThan(rects[(featured + 1) % rects.Count].width), size + ": the featured card is wider");
                    Assert.That(cards.Single(card => card.Model.CoversRequest).Sku, Is.EqualTo("ram_t3"));

                    var cut = new List<string>();
                    foreach (RamBundleCardPresenter card in cards)
                    {
                        foreach (TMP_Text label in card.GetComponentsInChildren<TMP_Text>(false))
                        {
                            if (string.IsNullOrEmpty(label.text)) continue;
                            label.ForceMeshUpdate();
                            if (label.isTextTruncated || label.isTextOverflowing)
                                cut.Add(card.Sku + "/" + label.name + " '" + label.text + "'");
                        }
                    }

                    Assert.That(cut, Is.Empty, size + ": cut off: " + string.Join(", ", cut));
                }
                finally
                {
                    Object.DestroyImmediate(host);
                }
            }
        }

        /// <summary>The shop's header and signal bar end below the HUD's top-centre notch at every phone shape.</summary>
        [Test]
        public void RamShop_HeaderClearsTheNotchAtAnyPhoneShape()
        {
            foreach (Vector2 size in PhoneCanvases)
            {
                GameObject host = PlaceShop(size, out RectTransform hostRect, out RamShopScreen shop);
                try
                {
                    float limit = hostRect.rect.yMin + NotchBottom * hostRect.rect.height + 0.5f;
                    foreach (string part in new[] { "RamHeader", "TopSignal" })
                    {
                        Transform node = shop.GetComponentsInChildren<Transform>(true).Single(t => t.name == part);
                        Assert.That(RectIn(hostRect, node).yMax, Is.LessThanOrEqualTo(limit), size + ": " + part + " under the notch");
                    }
                }
                finally
                {
                    Object.DestroyImmediate(host);
                }
            }
        }

        private static RamCatalog LadderCatalog()
        {
            var catalog = new RamCatalog { checkoutAvailable = true, authoritativeBalance = "0" };
            (string sku, int ram, long cents)[] tiers =
            {
                ("ram_t1", 100, 99), ("ram_t2", 525, 499), ("ram_t3", 1100, 999), ("ram_t4", 2300, 1999), ("ram_t5", 6250, 4999),
            };
            foreach (var tier in tiers)
            {
                var bundle = new RamBundle { sku = tier.sku, displayName = tier.sku, ramAmount = tier.ram.ToString(), usdPriceCents = tier.cents };
                // Indicative SOL at a long-tail price (~$15): the longest note the shop will show.
                bundle.prices.Add(new RamTender { tender = "SOL", atomicAmount = (tier.cents * 666667L).ToString(), decimals = 9, indicative = true });
                catalog.bundles.Add(bundle);
            }

            return catalog;
        }

        private static GameObject PlaceShop(Vector2 size, out RectTransform hostRect, out RamShopScreen shop)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(ShopPath);
            Assert.That(prefab, Is.Not.Null, ShopPath);
            var host = new GameObject("PhoneCanvas", typeof(RectTransform), typeof(Canvas));
            host.GetComponent<Canvas>().renderMode = RenderMode.WorldSpace;
            hostRect = (RectTransform)host.transform;
            hostRect.sizeDelta = size;
            GameObject view = Object.Instantiate(prefab, hostRect, false);
            var viewRect = (RectTransform)view.transform;
            viewRect.anchorMin = Vector2.zero;
            viewRect.anchorMax = Vector2.one;
            viewRect.offsetMin = viewRect.offsetMax = Vector2.zero;
            shop = view.GetComponent<RamShopScreen>();
            return host;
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
        }

        private static List<string> LongestNames()
        {
            var names = new List<string>();
            foreach (PlayerItemDefinition item in PlayerItemCatalogSeed.All)
                names.Add(item.displayName);
            var catalog = JsonUtility.FromJson<CatalogRecipes>(Resources.Load<TextAsset>("Equipment/Catalog").text);
            Assert.That(catalog.recipes, Is.Not.Empty);
            foreach (CatalogRecipe recipe in catalog.recipes)
                names.Add(recipe.name);
            foreach (EquipmentFamily family in EquipmentWorkbench.Catalog.families)
                foreach (string grade in new[] { "raw", "refined", "pristine", "resonant" })
                    names.Add(family.name + " · " + EquipmentGradeStyle.Label(grade)); // as MaterialsCategorySource names a row
            names.RemoveAll(string.IsNullOrEmpty);
            return names;
        }

        /// <summary>
        /// The Inventory view stretched over a host the size of a phone's canvas. The host is a world-space Canvas: TMP
        /// lays text out only under a canvas, and a screen-space one would take the Game view's size instead.
        /// </summary>
        private static GameObject Place(Vector2 size, out RectTransform hostRect, out GameObject view)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(InventoryPath);
            Assert.That(prefab, Is.Not.Null, InventoryPath);
            var host = new GameObject("PhoneCanvas", typeof(RectTransform), typeof(Canvas));
            host.GetComponent<Canvas>().renderMode = RenderMode.WorldSpace;
            hostRect = (RectTransform)host.transform;
            hostRect.sizeDelta = size;
            view = Object.Instantiate(prefab, hostRect, false);
            var viewRect = (RectTransform)view.transform;
            viewRect.anchorMin = Vector2.zero;
            viewRect.anchorMax = Vector2.one;
            viewRect.offsetMin = viewRect.offsetMax = Vector2.zero;
            return host;
        }

        private static bool Inside(Rect outer, Rect inner) =>
            inner.xMin >= outer.xMin - 0.5f && inner.yMin >= outer.yMin - 0.5f && inner.xMax <= outer.xMax + 0.5f && inner.yMax <= outer.yMax + 0.5f;

        /// <summary>A child's rect in the host's space, computed from anchors (Edit Mode runs no layout pass).</summary>
        private static Rect RectIn(RectTransform host, Transform node)
        {
            Assert.That(node, Is.Not.Null);
            var corners = new Vector3[4];
            ((RectTransform)node).GetWorldCorners(corners);
            Vector3 min = host.InverseTransformPoint(corners[0]);
            Vector3 max = host.InverseTransformPoint(corners[2]);
            return Rect.MinMaxRect(min.x, min.y, max.x, max.y);
        }
    }
}
