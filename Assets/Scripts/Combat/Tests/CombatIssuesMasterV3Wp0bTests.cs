using System;
using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    public sealed class CombatIssuesMasterV3Wp0bTests
    {
        private readonly List<UnityEngine.Object> _createdAssets = new List<UnityEngine.Object>();

        [TearDown]
        public void TearDown()
        {
            for (int i = 0; i < _createdAssets.Count; i++)
            {
                if (_createdAssets[i] != null)
                    UnityEngine.Object.DestroyImmediate(_createdAssets[i]);
            }
            _createdAssets.Clear();
        }

        [Test]
        public void SpeciesHpTaper_MatchesFormula_BossesExcluded()
        {
            SpeciesDefinitionSO[] species = AssetDatabase.FindAssets(
                    "t:SpeciesDefinitionSO",
                    new[] { "Assets/Data/Combat/ChainlingSpecies" })
                .Select(AssetDatabase.GUIDToAssetPath)
                .Select(AssetDatabase.LoadAssetAtPath<SpeciesDefinitionSO>)
                .Where(definition => definition != null)
                .ToArray();

            Assert.That(species, Has.Length.EqualTo(19));
            Assert.That(species.Single(x => x.speciesId == "keyper").baseMaxHP, Is.EqualTo(120));
            Assert.That(species.Single(x => x.speciesId == "blockwyrm").baseMaxHP, Is.EqualTo(192));
            Assert.That(species.Single(x => x.speciesId == "cofi_lootwak").baseMaxHP, Is.EqualTo(168));
            Assert.That(species.Single(x => x.speciesId == "ghost").baseMaxHP, Is.Zero);

            int playableCount = 0;
            foreach (SpeciesDefinitionSO definition in species)
            {
                if (definition.speciesId == "ghost" || definition.speciesId == "cofi_lootwak")
                    continue;

                playableCount++;
                float position = Mathf.InverseLerp(102f, 168f, definition.rawBaseMaxHP);
                float taper = Mathf.Lerp(0.18f, 0.14f, position);
                int expected = (int)Math.Round(
                    definition.rawBaseMaxHP * (1d + taper),
                    MidpointRounding.ToEven);
                Assert.That(definition.baseMaxHP, Is.EqualTo(expected), definition.speciesId);
            }
            Assert.That(playableCount, Is.EqualTo(17));
        }

        [Test]
        public void OptionNNumericBreakpoints_MatchAcceptedHpTotals()
        {
            ChainlingInstance keyperLate = OptionNBody(raw: 102, tapered: 120, hpPicks: 2);
            ChainlingInstance blockLate = OptionNBody(raw: 168, tapered: 192, hpPicks: 2);
            ChainlingInstance keyperWall = OptionNBody(raw: 102, tapered: 120, hpPicks: 5);
            ChainlingInstance blockWall = OptionNBody(raw: 168, tapered: 192, hpPicks: 5);

            Assert.That(keyperLate.EffectiveMaxHP, Is.EqualTo(157));
            Assert.That(blockLate.EffectiveMaxHP, Is.EqualTo(249));
            Assert.That(keyperWall.EffectiveMaxHP, Is.EqualTo(166));
            Assert.That(blockWall.EffectiveMaxHP, Is.EqualTo(264));

            blockWall.passiveMaxHpBonus = 54;
            Assert.That(blockWall.CoreMaxHP, Is.EqualTo(239));
            Assert.That(blockWall.EffectiveMaxHP, Is.EqualTo(318));
            Assert.That((int)(blockWall.CoreMaxHP * 0.05f), Is.EqualTo(11), "Patience");
            Assert.That((int)Math.Round(blockWall.CoreMaxHP * 0.06f), Is.EqualTo(14), "Drip");
            Assert.That((int)(blockWall.CoreMaxHP * 0.08f), Is.EqualTo(19), "Patch Kit");
            Assert.That((int)(blockWall.CoreMaxHP * 0.15f), Is.EqualTo(35), "threshold barrier");
        }

        [Test]
        public void CoreMaxHP_ExcludesPicksAndDur_AndAppliesRulesetMutator()
        {
            ChainlingInstance body = OptionNBody(raw: 168, tapered: 192, hpPicks: 5);
            body.passiveMaxHpBonus = 54;
            Assert.That(body.CoreMaxHP, Is.EqualTo(239));
            Assert.That(body.EffectiveMaxHP, Is.EqualTo(318));

            CombatRulesetSO ruleset = CreateAsset<CombatRulesetSO>();
            ruleset.statMutators.Add(new RulesetStatMutator
            {
                stat = CoreStat.MaxHP,
                multiplier = 0.5f,
            });
            body.battleRuleset = ruleset;

            Assert.That(body.CoreMaxHP, Is.EqualTo(120));
            Assert.That(body.EffectiveMaxHP, Is.EqualTo(159));
        }

        [Test]
        public void SustainUsesCoreHp_WhilePercentDamageUsesFullMaxHp()
        {
            CombatResolverConfigSO config = CreateAsset<CombatResolverConfigSO>();
            config.ResetToDefaults();
            config.sustainAnchor = SustainAnchor.Core;

            StatusDefinitionSO dripDefinition = CreateAsset<StatusDefinitionSO>();
            dripDefinition.statusId = StatusId.Drip;
            dripDefinition.statusClass = StatusClass.Duration;
            dripDefinition.origin = StatusOrigin.ChemistryOnly;
            dripDefinition.defaultDuration = 3;
            dripDefinition.isBuff = true;
            StatusCatalogSO catalog = CreateAsset<StatusCatalogSO>();
            catalog.definitions.Add(dripDefinition);
            catalog.BuildLookup();
            var processor = new StatusProcessor(catalog, new CombatEventLog(41), resolverConfig: config);

            ChainlingInstance dripTarget = OptionNBody(raw: 168, tapered: 192, hpPicks: 5);
            dripTarget.passiveMaxHpBonus = 54;
            dripTarget.currentHP = 100;
            dripTarget.statuses.Add(new StatusInstance(
                StatusId.Drip, StatusClass.Duration, StatusOrigin.ChemistryOnly, 3, "test"));
            processor.ProcessEndOfTurn(dripTarget, 1);
            Assert.That(dripTarget.currentHP, Is.EqualTo(114));

            ChainlingInstance burned = OptionNBody(raw: 168, tapered: 192, hpPicks: 5);
            burned.passiveMaxHpBonus = 54;
            burned.currentHP = burned.EffectiveMaxHP;
            burned.statuses.Add(new StatusInstance(
                StatusId.Kindled, StatusClass.Duration, StatusOrigin.General, 1, "test"));
            processor.ProcessEndOfTurn(burned, 1);
            Assert.That(burned.currentHP, Is.EqualTo(299), "6% damage remains anchored to 318 Max HP");

            Assert.That(SustainHpUtility.ResolveAnchor(burned, config), Is.EqualTo(239));
            config.sustainAnchor = SustainAnchor.Max;
            Assert.That(SustainHpUtility.ResolveAnchor(burned, config), Is.EqualTo(318));
        }

        [Test]
        public void DurabilityLockedRoll_RetainsNormalizedLegacyPosition()
        {
            Assert.That(DurabilityEffectValueUtility.RemapLegacyLockedValue("8.1-a", 5f), Is.EqualTo(3f));
            Assert.That(DurabilityEffectValueUtility.RemapLegacyLockedValue("8.1-a", 8f), Is.EqualTo(4f));
            Assert.That(DurabilityEffectValueUtility.RemapLegacyLockedValue("8.1-c", 15f), Is.EqualTo(7.5f));
            Assert.That(DurabilityEffectValueUtility.RemapLegacyLockedValue("8.1-e", 29f), Is.EqualTo(14f));
            Assert.That(DurabilityEffectValueUtility.RemapLegacyLockedValue("8.1-e", 16f), Is.EqualTo(16f));
        }

        [Test]
        public void DurabilityUsesRawPreTaperBase_WithoutLegacyClamp()
        {
            ChainlingInstance body = OptionNBody(raw: 168, tapered: 192, hpPicks: 5);
            body.moves.Add(DurabilityPassive("dur_a", "8.1-e", 16f));
            body.moves.Add(DurabilityPassive("dur_b", "8.1-e", 16f));

            ModifierCatalogSO catalog = CreateAsset<ModifierCatalogSO>();
            ModifierDefinitionSO titan = CreateAsset<ModifierDefinitionSO>();
            titan.sectionId = "8.1-e";
            titan.category = ModifierCategory.DUR;
            titan.scope = ModifierScope.Passive;
            titan.slotType = ModifierSlotType.Durability;
            titan.effectMin = 12f;
            titan.effectMax = 16f;
            titan.allowedCategories = new[] { MoveCategory.Passive };
            catalog.modifiers.Add(titan);
            catalog.BuildLookup();

            Assert.That(PassiveMaxHpUtility.ComputeFlatBonus(body, catalog), Is.EqualTo(54));
        }

        [Test]
        public void SustainAnchor_ChangesResolverBalanceHash()
        {
            CombatResolverConfigSO config = CreateAsset<CombatResolverConfigSO>();
            config.ResetToDefaults();
            config.sustainAnchor = SustainAnchor.Core;
            string coreHash = config.ComputeConfigHash();
            config.sustainAnchor = SustainAnchor.Max;
            Assert.That(config.ComputeConfigHash(), Is.Not.EqualTo(coreHash));
        }

        [Test]
        public void ImportedOptionNConfigAndDurabilityRanges_AreCanonical()
        {
            ProgressionConfigSO progression = AssetDatabase.LoadAssetAtPath<ProgressionConfigSO>(
                "Assets/Data/Combat/Config/ProgressionConfig_Default.asset");
            CombatResolverConfigSO resolver = AssetDatabase.LoadAssetAtPath<CombatResolverConfigSO>(
                "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset");
            Assert.That(progression.cyclePickHpPercent, Is.EqualTo(0.03f));
            Assert.That(resolver.sustainAnchor, Is.EqualTo(SustainAnchor.Core));

            float[,] expected =
            {
                { 3f, 4f }, { 4f, 6f }, { 6f, 9f }, { 9f, 12f }, { 12f, 16f },
            };
            for (int i = 0; i < 5; i++)
            {
                string suffix = ((char)('a' + i)).ToString();
                ModifierDefinitionSO modifier = AssetDatabase.LoadAssetAtPath<ModifierDefinitionSO>(
                    $"Assets/Data/Combat/Modifiers/Modifier_8_1-{suffix}.asset");
                Assert.That(modifier, Is.Not.Null);
                Assert.That(modifier.effectMin, Is.EqualTo(expected[i, 0]), modifier.sectionId);
                Assert.That(modifier.effectMax, Is.EqualTo(expected[i, 1]), modifier.sectionId);
                StringAssert.Contains("Core HP", modifier.effectDescription);
            }
        }

        [Test]
        public void LoadoutValidators_RejectThirdPassiveAndSecondDurability()
        {
            ModifierCatalogSO catalog = AssetDatabase.LoadAssetAtPath<ModifierCatalogSO>(
                "Assets/Data/Combat/Modifiers/Catalog/ModifierCatalog.asset");
            Assert.That(catalog, Is.Not.Null);

            var threePassives = new ChainlingLoadout();
            threePassives.equipped.Add(StampedMove("p1", MoveCategory.Passive));
            threePassives.equipped.Add(StampedMove("p2", MoveCategory.Passive));
            threePassives.equipped.Add(StampedMove("p3", MoveCategory.Passive));
            Assert.That(ModifierValidationService.ValidateLoadout(threePassives, catalog).isValid, Is.False);

            MoveInstance doubleDur = StampedMove("double_dur", MoveCategory.Passive);
            doubleDur.modifier1SectionId = "8.1-a";
            doubleDur.modifier2SectionId = "8.1-b";
            var durabilityLoadout = new ChainlingLoadout();
            durabilityLoadout.equipped.Add(doubleDur);
            Assert.That(ModifierValidationService.ValidateLoadout(durabilityLoadout, catalog).isValid, Is.False);

            var ranked = new ChainlingInstance();
            ranked.moves.Add(doubleDur);
            LoadoutValidationResult rankedResult = RankedLoadoutValidator.ValidateForRanked(ranked);
            Assert.That(rankedResult.isValid, Is.False);
            Assert.That(rankedResult.error, Is.EqualTo(LoadoutValidationError.ModifierStackingViolation));

            ranked.moves.Clear();
            ranked.moves.AddRange(threePassives.equipped);
            rankedResult = RankedLoadoutValidator.ValidateForRanked(ranked);
            Assert.That(rankedResult.isValid, Is.False);
            Assert.That(rankedResult.error, Is.EqualTo(LoadoutValidationError.PassivePerChainlingLimit));
        }

        private static ChainlingInstance OptionNBody(int raw, int tapered, int hpPicks)
        {
            var body = new ChainlingInstance
            {
                rawBaseMaxHP = raw,
                baseMaxHP = tapered,
                ivMaxHP = 5,
                rebirthCount = 5,
                rebirthIvBonuses = new[] { hpPicks, 0, 0, 0, 0, 0 },
                currentHP = 1,
                isAlive = true,
            };
            return body;
        }

        private static MoveInstance DurabilityPassive(string id, string sectionId, float value)
        {
            MoveInstance move = StampedMove(id, MoveCategory.Passive);
            move.modifier1SectionId = sectionId;
            move.modifiers.Add(new ModifierInstance
            {
                definitionSectionId = sectionId,
                category = ModifierCategory.DUR,
                scope = ModifierScope.Passive,
                effectValue = value,
                effectValueLocked = true,
            });
            return move;
        }

        private static MoveInstance StampedMove(string id, MoveCategory category)
        {
            return new MoveInstance
            {
                definitionId = id,
                displayName = id,
                tier = MoveTier.Stamped,
                category = category,
                hitCount = 1,
                hitCountMax = 1,
            };
        }

        private T CreateAsset<T>() where T : ScriptableObject
        {
            T asset = ScriptableObject.CreateInstance<T>();
            _createdAssets.Add(asset);
            return asset;
        }
    }
}
