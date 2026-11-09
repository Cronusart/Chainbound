using System.Collections.Generic;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;

namespace Chainbound.Combat.Tests
{
    /// <summary>
    /// Targeting arrows (red damage, green heal, yellow utility, ghost splash) with the strong/weak mark,
    /// and the prefab-authored HUD effect arrows.
    /// </summary>
    public sealed class CombatTargetIndicatorTests
    {
        private const string BattlefieldPrefabPath = "Assets/Prefabs/Combat/Combat2Battlefield.prefab";
        private const string BattleCanvasPrefabPath = "Assets/Prefabs/Combat/CombatBattleCanvas.prefab";
        private readonly List<Object> _created = new List<Object>();

        [TearDown]
        public void TearDown()
        {
            for (int i = 0; i < _created.Count; i++)
            {
                if (_created[i] != null)
                    Object.DestroyImmediate(_created[i]);
            }
            _created.Clear();
        }

        [Test]
        public void ArrowColour_FollowsWhatTheMoveDoesToTheTarget()
        {
            Assert.AreEqual(CombatTargetIntent.Damage, CombatTargetIndicatorRules.ResolveIntent(Move(MoveCategory.DamagingMelee)));
            Assert.AreEqual(CombatTargetIntent.Damage, CombatTargetIndicatorRules.ResolveIntent(Move(MoveCategory.DamagingRanged)));

            // Damage beats heal: a lifesteal hit is red on the foe.
            MoveInstance drainHit = Move(MoveCategory.DamagingMelee);
            drainHit.healPercentMaxHP = 20;
            Assert.AreEqual(CombatTargetIntent.Damage, CombatTargetIndicatorRules.ResolveIntent(drainHit));

            // Heals are green whatever the category says.
            MoveInstance supportHeal = Move(MoveCategory.Support);
            supportHeal.healPercentMaxHP = 25;
            Assert.AreEqual(CombatTargetIntent.Heal, CombatTargetIndicatorRules.ResolveIntent(supportHeal));
            MoveInstance utilityHeal = Move(MoveCategory.StatusUtility);
            utilityHeal.tags.Add("HEAL");
            Assert.AreEqual(CombatTargetIntent.Heal, CombatTargetIndicatorRules.ResolveIntent(utilityHeal));

            // Support without a heal (a plain buff) is utility, like debuffs and walls.
            Assert.AreEqual(CombatTargetIntent.Utility, CombatTargetIndicatorRules.ResolveIntent(Move(MoveCategory.Support)));
            Assert.AreEqual(CombatTargetIntent.Utility, CombatTargetIndicatorRules.ResolveIntent(Move(MoveCategory.StatusUtility)));
        }

        [Test]
        public void Bounce_OnlyOnSingleTargetDamageWithTheBounceModifier()
        {
            MoveInstance bounce = Move(MoveCategory.DamagingRanged);
            bounce.modifier1SectionId = " 4.2-A ";
            Assert.IsTrue(CombatTargetIndicatorRules.HasBounce(bounce));

            MoveInstance runtimeBounce = Move(MoveCategory.DamagingMelee);
            runtimeBounce.modifiers = new List<ModifierInstance> { new ModifierInstance { definitionSectionId = "4.2-a" } };
            Assert.IsTrue(CombatTargetIndicatorRules.HasBounce(runtimeBounce));

            MoveInstance spread = Move(MoveCategory.DamagingRanged);
            spread.targeting = MoveTargeting.AllEnemies;
            spread.modifier1SectionId = "4.2-a";
            Assert.IsFalse(CombatTargetIndicatorRules.HasBounce(spread), "Bounce needs a single-target hit.");

            MoveInstance other = Move(MoveCategory.DamagingRanged);
            other.modifier1SectionId = "4.1-a";
            Assert.IsFalse(CombatTargetIndicatorRules.HasBounce(other));
        }

        [Test]
        public void Battlefield_PrefabAuthorsTheIndicatorTemplateAndEveryFlipbook()
        {
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(BattlefieldPrefabPath);
            Assert.IsNotNull(prefab, BattlefieldPrefabPath);
            var indicators = prefab.GetComponentInChildren<CombatTargetIndicatorPresenter>(true);
            Assert.IsNotNull(indicators, "Combat2Battlefield needs a TargetIndicators object.");

            var so = new SerializedObject(indicators);
            Assert.IsNotNull(so.FindProperty("template").objectReferenceValue, "Indicator template is unassigned.");
            foreach (string field in new[]
                     {
                         "damageArrowFrames", "healArrowFrames", "utilityArrowFrames", "splashArrowFrames",
                         "strongMatchupFrames", "weakMatchupFrames",
                     })
            {
                SerializedProperty frames = so.FindProperty(field);
                Assert.AreEqual(8, frames.arraySize, field);
                for (int i = 0; i < frames.arraySize; i++)
                    Assert.IsNotNull(frames.GetArrayElementAtIndex(i).objectReferenceValue, $"{field}[{i}]");
            }

            foreach (Combat2ChainlingView view in prefab.GetComponentsInChildren<Combat2ChainlingView>(true))
            {
                var viewSo = new SerializedObject(view);
                Assert.IsNotNull(viewSo.FindProperty("targetIndicatorAnchor").objectReferenceValue,
                    $"{view.name} has no TargetIndicatorAnchor.");
            }
        }

        [Test]
        public void BattleCanvas_EveryHudCardAuthorsItsEffectArrows()
        {
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(BattleCanvasPrefabPath);
            Assert.IsNotNull(prefab, BattleCanvasPrefabPath);
            HudCardView[] cards = prefab.GetComponentsInChildren<HudCardView>(true);
            Assert.GreaterOrEqual(cards.Length, 4);
            foreach (HudCardView card in cards)
            {
                var arrows = (HudCardEffectArrowsView)new SerializedObject(card).FindProperty("effectArrows").objectReferenceValue;
                Assert.IsNotNull(arrows, $"{card.name} has no EffectArrows.");
                Assert.IsTrue(arrows.IsAuthored, $"{card.name} EffectArrows is missing its row, templates or details.");
                var arrowsSo = new SerializedObject(arrows);
                Assert.IsNotNull(arrowsSo.FindProperty("buffArrowSprite").objectReferenceValue, $"{card.name} buff sprite");
                Assert.IsNotNull(arrowsSo.FindProperty("shieldSprite").objectReferenceValue, $"{card.name} shield sprite");
                var cell = (HudCardEffectCellView)arrowsSo.FindProperty("cellTemplate").objectReferenceValue;
                Assert.IsNotNull(cell.Glyph, $"{card.name} cell has no glyph");
                Assert.AreNotSame(cell.GlyphOutline, cell.Glyph, $"{card.name}: the tint must target the fill, not the outline");
                var detail = (HudCardEffectCellView)arrowsSo.FindProperty("detailTemplate").objectReferenceValue;
                Assert.IsNotNull(detail.Glyph, $"{card.name} detail row has no glyph");
                Assert.AreNotSame(detail.GlyphOutline, detail.Glyph, $"{card.name}: detail tint must target the fill");
                Assert.IsNotNull(detail.Turns, $"{card.name} detail row has no turns text");
                Assert.IsNotNull(detail.Label, $"{card.name} detail row has no label");
            }
        }

        [Test]
        public void HudArrows_RowClonesTheTemplateAndDetailsSwapIn()
        {
            var canvasGo = new GameObject("Canvas", typeof(RectTransform), typeof(Canvas));
            _created.Add(canvasGo);
            var card = new GameObject("Card", typeof(RectTransform)).GetComponent<RectTransform>();
            card.SetParent(canvasGo.transform, false);
            card.sizeDelta = new Vector2(280f, 96f);
            var arrowsGo = new GameObject(HudCardEffectArrowsView.DefaultObjectName, typeof(RectTransform));
            arrowsGo.transform.SetParent(card, false);
            var arrows = arrowsGo.AddComponent<HudCardEffectArrowsView>();
            arrows.Configure(card, null, null);
            Assert.IsTrue(arrows.IsAuthored);

            var chips = new List<CombatEffectChip>();
            for (int i = 0; i < 7; i++)
                chips.Add(new CombatEffectChip { kind = CombatEffectChipKind.Stat, text = "ATK", turns = 2, positive = i % 2 == 0 });
            arrows.SetEffects(chips);

            Transform row = arrowsGo.transform.Find("Row");
            int activeCells = 0;
            foreach (Transform child in row)
            {
                if (child.gameObject.activeSelf && child.GetComponent<HudCardEffectCellView>() != null)
                    activeCells++;
            }
            Assert.AreEqual(HudCardEffectArrowsView.DefaultMaxArrows, activeCells);
            Assert.IsTrue(row.Find("Overflow").gameObject.activeSelf, "Two effects past the cap collapse into +2.");
            Assert.IsFalse(row.Find("CellTemplate").gameObject.activeSelf, "The template itself stays hidden.");

            arrows.SetDetailsVisible(true);
            Assert.IsFalse(row.gameObject.activeSelf);
            Transform details = arrowsGo.transform.Find("Details");
            Assert.IsTrue(details.gameObject.activeSelf);
            Assert.AreEqual(chips.Count + 1, details.childCount, "One row per effect plus the template.");
        }

        [Test]
        public void HudArrows_NewEffectsPopRefreshesPunchAndTicksStayQuiet()
        {
            HudCardEffectArrowsView arrows = BuildArrows();
            var burn = new CombatEffectChip { kind = CombatEffectChipKind.Keyword, text = "BURN 6%", turns = 2, positive = false };
            var atk = new CombatEffectChip { kind = CombatEffectChipKind.Stat, text = "M.ATK +1", turns = 2, positive = true };

            arrows.SetEffects(new List<CombatEffectChip> { burn }, "a");
            Assert.AreEqual(HudCardEffectArrowsView.EffectChange.None, arrows.Changes[0], "First bind for an owner never animates.");

            arrows.SetEffects(new List<CombatEffectChip> { burn, atk }, "a");
            Assert.AreEqual(HudCardEffectArrowsView.EffectChange.None, arrows.Changes[0]);
            Assert.AreEqual(HudCardEffectArrowsView.EffectChange.Applied, arrows.Changes[1]);

            burn.turns = 1;
            atk.text = "M.ATK +2";
            arrows.SetEffects(new List<CombatEffectChip> { burn, atk }, "a");
            Assert.AreEqual(HudCardEffectArrowsView.EffectChange.None, arrows.Changes[0], "A turn ticking down is not a refresh.");
            Assert.AreEqual(HudCardEffectArrowsView.EffectChange.Refreshed, arrows.Changes[1], "A bigger stage is a refresh.");

            burn.turns = 3;
            atk.text = "M.ATK -1";
            atk.positive = false;
            arrows.SetEffects(new List<CombatEffectChip> { burn, atk }, "a");
            Assert.AreEqual(HudCardEffectArrowsView.EffectChange.Refreshed, arrows.Changes[0], "Re-applied with more turns.");
            Assert.AreEqual(HudCardEffectArrowsView.EffectChange.Applied, arrows.Changes[1], "Flipping to a debuff is a new arrow.");

            arrows.SetEffects(new List<CombatEffectChip> { burn, atk }, "b");
            Assert.AreEqual(HudCardEffectArrowsView.EffectChange.None, arrows.Changes[0], "A different Chainling starts fresh.");
        }

        [Test]
        public void HudArrows_TurnsReadAsLowercaseMultiplier()
        {
            HudCardEffectArrowsView arrows = BuildArrows();
            Assert.AreEqual("x3", arrows.FormatTurns(new CombatEffectChip { turns = 3 }));
            Assert.AreEqual("x1", arrows.FormatTurns(new CombatEffectChip { nextAction = true }));
            Assert.AreEqual(string.Empty, arrows.FormatTurns(new CombatEffectChip()), "Permanent effects show no count.");
        }

        [Test]
        public void HudArrows_DetailsFitTheirRowsAndLeaveTurnsToThePlate()
        {
            HudCardEffectArrowsView arrows = BuildArrows();
            var chips = new List<CombatEffectChip>
            {
                new CombatEffectChip { kind = CombatEffectChipKind.Keyword, text = "BURN 6%", turns = 2 },
                new CombatEffectChip { kind = CombatEffectChipKind.Stat, text = "SPD -1", positive = false },
                new CombatEffectChip { kind = CombatEffectChipKind.Primed, text = "TAXED +1 AP", nextAction = true },
            };
            arrows.SetEffects(chips, "a");
            arrows.SetDetailsVisible(true);

            var details = (RectTransform)arrows.transform.Find("Details");
            var layout = details.GetComponent<VerticalLayoutGroup>();
            float expected = layout.padding.top + layout.padding.bottom + layout.spacing * (chips.Count - 1);
            int rows = 0;
            foreach (Transform child in details)
            {
                if (!child.gameObject.activeSelf)
                    continue;
                expected += LayoutUtility.GetPreferredHeight((RectTransform)child);
                rows++;
            }
            Assert.AreEqual(chips.Count, rows, "One active row per effect; the template stays hidden.");
            Assert.AreEqual(expected, details.sizeDelta.y, 0.01f, "Panel height follows the laid-out rows.");

            HudCardEffectCellView burnRow = details.GetChild(1).GetComponent<HudCardEffectCellView>();
            StringAssert.DoesNotContain("2T", burnRow.Label.text, "Turns show on the plate, not in the wording.");
            Assert.AreEqual("x2", burnRow.Turns.text);

            arrows.SetDetailsVisible(false);
            Assert.IsFalse(details.gameObject.activeSelf);
            Assert.IsTrue(arrows.transform.Find("Row").gameObject.activeSelf);
        }

        [Test]
        public void HudArrows_HandPlacedDetailsKeepTheirAnchorsAndOnlyFitHeight()
        {
            HudCardEffectArrowsView arrows = BuildArrows();
            var so = new SerializedObject(arrows);
            so.FindProperty("growDetailsTowardScreenCenter").boolValue = false;
            so.ApplyModifiedPropertiesWithoutUndo();

            // Authored like an enemy card: anchored to the right edge, padded on the right.
            var details = (RectTransform)arrows.transform.Find("Details");
            details.anchorMin = details.anchorMax = new Vector2(1f, 1f);
            details.pivot = new Vector2(0f, 1f);
            details.anchoredPosition = new Vector2(-350f, 4f);
            details.GetComponent<VerticalLayoutGroup>().padding.right = 380;

            arrows.SetEffects(new List<CombatEffectChip>
            {
                new CombatEffectChip { kind = CombatEffectChipKind.Keyword, text = "BURN 6%", turns = 2 },
            }, "a");
            arrows.SetDetailsVisible(true);

            Assert.AreEqual(new Vector2(1f, 1f), details.anchorMin);
            Assert.AreEqual(new Vector2(0f, 1f), details.pivot);
            Assert.AreEqual(new Vector2(-350f, 4f), details.anchoredPosition);
            Assert.AreEqual(380, details.GetComponent<VerticalLayoutGroup>().padding.right);
            Assert.Greater(details.sizeDelta.y, 0f, "Height is still fitted to the rows.");
        }

        [Test]
        public void HudArrows_RightSideRowsMirrorTheirAlignment()
        {
            Assert.AreEqual(TextAnchor.MiddleRight, HudCardEffectArrowsView.MirrorHorizontally(TextAnchor.MiddleLeft));
            Assert.AreEqual(TextAnchor.UpperLeft, HudCardEffectArrowsView.MirrorHorizontally(TextAnchor.UpperRight));
            Assert.AreEqual(TextAnchor.MiddleCenter, HudCardEffectArrowsView.MirrorHorizontally(TextAnchor.MiddleCenter));
        }

        private HudCardEffectArrowsView BuildArrows()
        {
            var canvasGo = new GameObject("Canvas", typeof(RectTransform), typeof(Canvas));
            _created.Add(canvasGo);
            var card = new GameObject("Card", typeof(RectTransform)).GetComponent<RectTransform>();
            card.SetParent(canvasGo.transform, false);
            card.sizeDelta = new Vector2(280f, 96f);
            var arrowsGo = new GameObject(HudCardEffectArrowsView.DefaultObjectName, typeof(RectTransform));
            arrowsGo.transform.SetParent(card, false);
            var arrows = arrowsGo.AddComponent<HudCardEffectArrowsView>();
            arrows.Configure(card, null, null);
            return arrows;
        }

        private static MoveInstance Move(MoveCategory category)
        {
            return new MoveInstance
            {
                category = category,
                targeting = MoveTargeting.SingleEnemy,
                tags = new List<string>(),
            };
        }
    }
}
