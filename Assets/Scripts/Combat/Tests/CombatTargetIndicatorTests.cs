using System.Collections.Generic;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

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
