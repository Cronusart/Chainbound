using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    /// <summary>
    /// Combat Effects v2 and Signature chemistry (STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3, D1-D17).
    /// </summary>
    public sealed class CombatEffectsV2StreamlineTests
    {
        private const string MatrixPath = "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset";
        private readonly List<Object> _createdAssets = new List<Object>();

        [TearDown]
        public void TearDown()
        {
            for (int i = 0; i < _createdAssets.Count; i++)
            {
                if (_createdAssets[i] != null)
                    Object.DestroyImmediate(_createdAssets[i]);
            }
            _createdAssets.Clear();
        }

        [Test]
        public void SignatureChart_OneOutputPerType()
        {
            TypeChemistryMatrixSO matrix = AssetDatabase.LoadAssetAtPath<TypeChemistryMatrixSO>(MatrixPath);
            Assert.That(matrix, Is.Not.Null);
            Assert.That(matrix.reactions.Count, Is.EqualTo(57));

            int retired = 0;
            foreach (ChemistryReaction cell in matrix.reactions)
            {
                string pair = $"{cell.attackerType}->{cell.defenderType}";
                Assert.IsTrue(matrix.TryGetReaction(cell.attackerType, cell.defenderType,
                    out ChemistryOutput output, out ChemistryRuleException exception), pair);
                if (exception == ChemistryRuleException.Retired)
                {
                    retired++;
                    Assert.That(cell.output.statusId, Is.EqualTo(StatusId.BacklashType), pair);
                    Assert.That(output.statusId, Is.EqualTo(StatusId.None), pair + " applies nothing");
                    continue;
                }

                Assert.That(exception, Is.EqualTo(ChemistryRuleException.None), pair);
                Assert.IsTrue(SignatureChemistryRules.TryGetSignature(cell.attackerType, out ChemistryOutput signature), pair);
                Assert.That(output.statusId, Is.EqualTo(signature.statusId), pair);
                Assert.That(output.recipient, Is.EqualTo(signature.recipient), pair);
                Assert.IsTrue(ChemistryStatusRules.IsRecipientValid(output.statusId, output.recipient),
                    $"{pair} {output.statusId} to {output.recipient}");
            }

            Assert.That(retired, Is.EqualTo(2));
            AssertRetired(matrix, ChainlingType.Burned, ChainlingType.Bot);
            AssertRetired(matrix, ChainlingType.Bot, ChainlingType.Mined);

            // The four former pair overrides now read the attacker's signature.
            AssertCell(matrix, ChainlingType.Node, ChainlingType.Forked, StatusId.Pumped, ChemistryRecipient.AttackerAlly);
            AssertCell(matrix, ChainlingType.Gas, ChainlingType.Staked, StatusId.Taxed, ChemistryRecipient.Defender);
            AssertCell(matrix, ChainlingType.Burned, ChainlingType.Staked, StatusId.Rugged, ChemistryRecipient.Defender);
            AssertCell(matrix, ChainlingType.Mined, ChainlingType.Block, StatusId.Pumped, ChemistryRecipient.Attacker);
            AssertCell(matrix, ChainlingType.Glitched, ChainlingType.Block, StatusId.Exposed, ChemistryRecipient.Defender);
            AssertCell(matrix, ChainlingType.Block, ChainlingType.Forked, StatusId.Anchored, ChemistryRecipient.Defender);
        }

        [Test]
        public void Signature_NodeFeedsTheAttackersAlly()
        {
            CombatResolverConfigSO config = Config();
            StatusCatalogSO catalog = CreateCatalog(Status(StatusId.Pumped, StatusClass.Duration, 3, eotAp: 1));
            ChemistryResolver chemistry = Resolver(Cell(ChainlingType.Node, ChainlingType.Mined, StatusId.Pumped), catalog, config);
            ChainlingInstance node = Chainling("node", ChainlingType.Node);
            ChainlingInstance ally = Chainling("ally", ChainlingType.Bot);
            ChainlingInstance foe = Chainling("foe", ChainlingType.Mined);

            ChemistryResult result = chemistry.Resolve(ChainlingType.Node, node, foe, 1, new CombatRng(1), false, out _,
                attackerAlly: ally);

            Assert.IsTrue(result.attackerReactionApplied);
            Assert.IsTrue(Has(ally, StatusId.Pumped));
            Assert.IsFalse(Has(node, StatusId.Pumped));
            Assert.That(ally.statuses.Single().turnsRemaining, Is.EqualTo(1));

            ChainlingInstance solo = Chainling("solo", ChainlingType.Node);
            chemistry.Resolve(ChainlingType.Node, solo, foe, 1, new CombatRng(1), false, out _);
            Assert.IsTrue(Has(solo, StatusId.Pumped), "With no living ally Node feeds itself.");
        }

        [Test]
        public void Signature_GasTaxesOnceAndTheTaxExpiresAfterTheNextTurn()
        {
            CombatResolverConfigSO config = Config();
            StatusCatalogSO catalog = CreateCatalog(Status(StatusId.Taxed, StatusClass.Consumed, 1));
            ChemistryResolver chemistry = Resolver(Cell(ChainlingType.Gas, ChainlingType.Node, StatusId.Jammed), catalog, config);
            ChainlingInstance gas = Chainling("gas", ChainlingType.Gas);
            ChainlingInstance foe = Chainling("foe", ChainlingType.Node);

            chemistry.Resolve(ChainlingType.Gas, gas, foe, 1, new CombatRng(2), false, out _);
            chemistry.Resolve(ChainlingType.Gas, gas, foe, 1, new CombatRng(2), false, out _);
            Assert.IsTrue(Has(foe, StatusId.Taxed));
            Assert.That(foe.nextMoveApSurcharge, Is.EqualTo(1), "Taxes never stack (highest wins, D15).");

            ChemistryPreviewResult preview = chemistry.PreviewReaction(ChainlingType.Gas, gas, foe);
            Assert.That(preview.blockedReason, Is.EqualTo(ChemistryPreviewBlock.AlreadyTaxed));

            StatusProcessor processor = new StatusProcessor(catalog, new CombatEventLog(2), resolverConfig: config);
            processor.ProcessEndOfTurn(foe, 1);
            Assert.That(foe.nextMoveApSurcharge, Is.EqualTo(1));
            processor.ProcessEndOfTurn(foe, 2);
            Assert.That(foe.nextMoveApSurcharge, Is.EqualTo(0));
            Assert.IsFalse(Has(foe, StatusId.Taxed));
        }

        [Test]
        public void Signature_DrainedCutsOnlyTheNextTurnStartRegen()
        {
            CombatResolverConfigSO config = Config();
            StatusCatalogSO catalog = CreateCatalog(Status(StatusId.Drained, StatusClass.Duration, 3, eotAp: -1));
            ChemistryResolver chemistry = Resolver(Cell(ChainlingType.Bot, ChainlingType.Node, StatusId.Drained), catalog, config);
            StatusProcessor processor = new StatusProcessor(catalog, new CombatEventLog(3), resolverConfig: config);
            ChainlingInstance bot = Chainling("bot", ChainlingType.Bot);
            ChainlingInstance foe = Chainling("foe", ChainlingType.Node);
            foe.currentAP = 0;
            foe.hasActedThisTurn = true;

            chemistry.Resolve(ChainlingType.Bot, bot, foe, 1, new CombatRng(3), false, out _);
            processor.ProcessEndOfTurn(foe, 1);
            Assert.That(foe.currentAP, Is.EqualTo(0), "Signature Drained does not drain at the end step.");

            processor.ProcessStartOfTurn(foe, 2);
            Assert.That(foe.currentAP, Is.EqualTo(1), "Next turn regen is +1 instead of +2.");
            processor.ProcessEndOfTurn(foe, 2);
            Assert.IsFalse(Has(foe, StatusId.Drained));

            processor.ProcessStartOfTurn(foe, 3);
            Assert.That(foe.currentAP, Is.EqualTo(3));
        }

        [Test]
        public void Signature_BurnTicksTwiceAndARehitStepsToTierTwo()
        {
            CombatResolverConfigSO config = Config();
            StatusCatalogSO catalog = CreateCatalog(Status(StatusId.Rugged, StatusClass.Duration, 3, eotDamage: 0.0625f));
            ChemistryResolver chemistry = Resolver(Cell(ChainlingType.Burned, ChainlingType.Gas, StatusId.Rugged), catalog, config);
            StatusProcessor processor = new StatusProcessor(catalog, new CombatEventLog(4), resolverConfig: config);
            ChainlingInstance burned = Chainling("burned", ChainlingType.Burned);
            ChainlingInstance foe = Chainling("foe", ChainlingType.Gas, 100);

            int tierOne = Mathf.Max(1, (int)(foe.EffectiveMaxHP * 0.06f));
            int tierTwo = Mathf.Max(1, (int)(foe.EffectiveMaxHP * 0.12f));
            int start = foe.currentHP;
            chemistry.Resolve(ChainlingType.Burned, burned, foe, 1, new CombatRng(4), false, out _);
            processor.ProcessEndOfTurn(foe, 1);
            Assert.That(foe.currentHP, Is.EqualTo(start - tierOne));
            processor.ProcessEndOfTurn(foe, 2);
            Assert.That(foe.currentHP, Is.EqualTo(start - 2 * tierOne));
            Assert.IsFalse(Has(foe, StatusId.Rugged), "Burn lasts exactly two ticks.");

            ChainlingInstance second = Chainling("second", ChainlingType.Gas, 100);
            chemistry.Resolve(ChainlingType.Burned, burned, second, 1, new CombatRng(4), false, out _);
            chemistry.Resolve(ChainlingType.Burned, burned, second, 1, new CombatRng(4), false, out _);
            chemistry.Resolve(ChainlingType.Burned, burned, second, 1, new CombatRng(4), false, out _);
            int secondStart = second.currentHP;
            processor.ProcessEndOfTurn(second, 1);
            Assert.That(second.currentHP, Is.EqualTo(secondStart - tierTwo), "Tier II is 12% and caps there.");
        }

        [Test]
        public void Signature_ShatteredRefreshesAndNeverStacks()
        {
            CombatResolverConfigSO config = Config();
            StatusCatalogSO catalog = CreateCatalog(Status(StatusId.Shattered, StatusClass.Instant, 0));
            ChemistryResolver chemistry = Resolver(Cell(ChainlingType.Shard, ChainlingType.Encrypted, StatusId.Shattered), catalog, config);
            StatusProcessor processor = new StatusProcessor(catalog, new CombatEventLog(5), resolverConfig: config);
            ChainlingInstance shard = Chainling("shard", ChainlingType.Shard);
            ChainlingInstance foe = Chainling("foe", ChainlingType.Encrypted);

            chemistry.Resolve(ChainlingType.Shard, shard, foe, 1, new CombatRng(5), false, out _);
            chemistry.Resolve(ChainlingType.Shard, shard, foe, 1, new CombatRng(5), false, out _);
            Assert.That(foe.stageMeleeDef, Is.EqualTo(-1));

            processor.ProcessEndOfTurn(foe, 1);
            Assert.That(foe.stageMeleeDef, Is.EqualTo(-1), "1 turn covers the next turn.");
            processor.ProcessEndOfTurn(foe, 2);
            Assert.That(foe.stageMeleeDef, Is.EqualTo(0));
        }

        [Test]
        public void NodeIntoForked_ChargesTheAlly()
        {
            CombatResolverConfigSO config = Config();
            StatusCatalogSO catalog = CreateCatalog(
                Status(StatusId.Pumped, StatusClass.Duration, 3, eotAp: 1),
                Status(StatusId.Anchored, StatusClass.Consumed, 3));
            // The authored cell output is historical data: only the advantage is read.
            ChemistryResolver chemistry = Resolver(Cell(ChainlingType.Node, ChainlingType.Forked, StatusId.Anchored), catalog, config);
            ChainlingInstance node = Chainling("node", ChainlingType.Node);
            ChainlingInstance ally = Chainling("ally", ChainlingType.Bot);
            ChainlingInstance forked = Chainling("forked", ChainlingType.Forked);

            ChemistryPreviewResult preview = chemistry.PreviewReaction(ChainlingType.Node, node, forked, ally);
            Assert.That(preview.exception, Is.EqualTo(ChemistryRuleException.None));
            Assert.That(preview.statusId, Is.EqualTo(StatusId.Pumped));

            chemistry.Resolve(ChainlingType.Node, node, forked, 1, new CombatRng(6), false, out _, attackerAlly: ally);
            Assert.IsTrue(Has(ally, StatusId.Pumped));
            Assert.IsFalse(Has(forked, StatusId.Anchored));
            Assert.That(forked.statuses, Is.Empty);
        }

        [Test]
        public void Backlash_AdvantageAndNoStatus()
        {
            CombatResolverConfigSO config = Config();
            StatusCatalogSO catalog = CreateCatalog(Status(StatusId.BacklashType, StatusClass.Duration, 3));
            ChemistryResolver chemistry = Resolver(Cell(ChainlingType.Burned, ChainlingType.Bot, StatusId.BacklashType), catalog, config);
            ChainlingInstance burned = Chainling("burned", ChainlingType.Burned);
            ChainlingInstance bot = Chainling("bot", ChainlingType.Bot);

            ChemistryResult result = chemistry.Resolve(ChainlingType.Burned, burned, bot, 1, new CombatRng(7), false, out _);

            Assert.That(result.relation, Is.EqualTo(ChemistryRelation.Advantage));
            Assert.IsFalse(result.defenderReactionApplied);
            Assert.That(bot.statuses, Is.Empty);
        }

        [Test]
        public void Discount_CanReachZeroButSkipsRechargeMoves()
        {
            var eligibility = new CombatActionEligibilityService();
            ChainlingInstance actor = Chainling("actor", ChainlingType.Compressed);
            MoveInstance cheap = Move("cheap", 1);
            MoveInstance recharge = Move("recharge", 2);
            recharge.rechargeTurns = 2;

            actor.GrantNextMoveApDiscount(1, 1);
            Assert.That(eligibility.GetEffectiveApCost(actor, cheap), Is.EqualTo(0));
            Assert.That(eligibility.GetEffectiveApCost(actor, recharge), Is.EqualTo(2));

            actor.GrantNextMoveApSurcharge(1, 1);
            Assert.That(eligibility.GetEffectiveApCost(actor, cheap), Is.EqualTo(1), "Taxed and Discount cancel.");
        }

        [Test]
        public void Exposed_SharesExploitMarksBodyAndNeverStacksWithIt()
        {
            CombatResolverConfigSO config = Config();
            ChainlingInstance attacker = Chainling("attacker", ChainlingType.Meme);
            MoveInstance move = Move("hit", 2);
            int Damage(params StatusId[] marks)
            {
                ChainlingInstance target = Chainling("target", ChainlingType.Meme);
                foreach (StatusId mark in marks)
                    target.statuses.Add(new StatusInstance(mark, StatusClass.Duration, StatusOrigin.General, 2));
                return DamageCalculator.CalculateDamageDetailed(
                    attacker, target, move, new ChemistryResult(), false, new CombatRng(9), null, config, out _);
            }

            int plain = Damage();
            int exploit = Damage(StatusId.ExploitMark);
            Assert.Greater(exploit, plain);
            Assert.That(Damage(StatusId.Exposed), Is.EqualTo(exploit));
            Assert.That(Damage(StatusId.Exposed, StatusId.ExploitMark), Is.EqualTo(exploit));
        }

        [Test]
        public void Preview_MatchesResolveAndChangesNothing()
        {
            CombatResolverConfigSO config = Config();
            StatusCatalogSO catalog = CreateCatalog(Status(StatusId.Drained, StatusClass.Duration, 3, eotAp: -1));
            ChemistryResolver chemistry = Resolver(Cell(ChainlingType.Bot, ChainlingType.Node, StatusId.Drained), catalog, config);
            ChainlingInstance bot = Chainling("bot", ChainlingType.Bot);
            ChainlingInstance foe = Chainling("foe", ChainlingType.Node);

            ChemistryPreviewResult preview = chemistry.PreviewReaction(ChainlingType.Bot, bot, foe);
            Assert.That(foe.statuses, Is.Empty);
            Assert.That(preview.relation, Is.EqualTo(ChemistryRelation.Advantage));
            Assert.That(preview.duration, Is.EqualTo(1));
            Assert.IsTrue(preview.WouldApply);
            StringAssert.Contains("DRAINED", CombatEffectChipFormatter.FormatPreviewPill(preview, richText: false));

            chemistry.Resolve(ChainlingType.Bot, bot, foe, 1, new CombatRng(8), false, out _);
            Assert.IsTrue(Has(foe, preview.statusId));

            ChemistryPreviewResult resisted = chemistry.PreviewReaction(ChainlingType.Node, foe, bot);
            Assert.That(resisted.relation, Is.EqualTo(ChemistryRelation.Resisted));
            StringAssert.Contains("RESISTED", CombatEffectChipFormatter.FormatPreviewPill(resisted, richText: false));
        }

        [Test]
        public void Clock_OneTurnModifierCoversTheNextTurnAndEndStepTicksDoNot()
        {
            CombatResolverConfigSO config = Config();
            StatusDefinitionSO jammed = Status(StatusId.Jammed, StatusClass.Duration, 2);
            jammed.origin = StatusOrigin.General;
            StatusDefinitionSO kindled = Status(StatusId.Kindled, StatusClass.Duration, 1, eotDamage: 0.06f);
            kindled.origin = StatusOrigin.General;
            StatusCatalogSO catalog = CreateCatalog(jammed, kindled);
            StatusProcessor processor = new StatusProcessor(catalog, new CombatEventLog(10), resolverConfig: config);
            ChainlingInstance target = Chainling("target", ChainlingType.Meme, 100);

            int burn = Mathf.Max(1, (int)(target.EffectiveMaxHP * 0.06f));
            int start = target.currentHP;
            processor.ApplyStatus(target, StatusId.Jammed, 1, "test", 1, bypassChemistryCheck: true);
            processor.ApplyStatus(target, StatusId.Kindled, 1, "test", 1);
            processor.ProcessEndOfTurn(target, 1);
            Assert.IsTrue(Has(target, StatusId.Jammed), "A 1-turn modifier survives the grant turn's end step.");
            Assert.IsFalse(Has(target, StatusId.Kindled), "A 1-tick burn ticks once and ends.");
            Assert.That(target.currentHP, Is.EqualTo(start - burn));
            processor.ProcessEndOfTurn(target, 2);
            Assert.IsFalse(Has(target, StatusId.Jammed));

            ChainlingInstance acted = Chainling("acted", ChainlingType.Meme);
            acted.hasActedThisTurn = true;
            processor.ApplyStatus(acted, StatusId.Jammed, 2, "test", 1, bypassChemistryCheck: true);
            processor.ProcessEndOfTurn(acted, 1);
            processor.ProcessEndOfTurn(acted, 2);
            Assert.IsTrue(Has(acted, StatusId.Jammed), "Applied after the target acted: N counts its next N turns.");
        }

        [Test]
        public void Formatter_DrawsStatBundlesAsStatChipsAndTaxFromTheField()
        {
            ChainlingInstance target = Chainling("target", ChainlingType.Meme);
            var sear = new StatusInstance(StatusId.SearField, StatusClass.Duration, StatusOrigin.General, 2);
            target.statuses.Add(sear);
            sear.ApplyOwnedStage(target, CoreStat.MeleeAtk, -1);
            target.GrantNextMoveApSurcharge(1, 1);
            target.statuses.Add(new StatusInstance(StatusId.EncryptedSeal, StatusClass.Duration, StatusOrigin.General, 1));

            string row = CombatEffectChipFormatter.FormatPlainRow(target);

            StringAssert.Contains("M.ATK -1 · 2T", row);
            StringAssert.Contains("TAXED +1 AP", row);
            StringAssert.Contains("SEALED", row);
            StringAssert.DoesNotContain("SEAR", row);
            StringAssert.Contains("SPD -2", ChemistryStatusPresentation.FormatCombatLabel(null, StatusId.Slowed));
        }

        [Test]
        public void ChainMarks_DefaultOff()
        {
            CombatResolverConfigSO config = CombatResolverConfigSO.CreateRuntimeDefault();
            _createdAssets.Add(config);
            Assert.IsFalse(config.enableChainMarks);
        }

        [Test]
        public void ResolverConfig_HasNoChemistryMode()
        {
            const System.Reflection.BindingFlags all = System.Reflection.BindingFlags.Instance |
                System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic;
            Assert.IsNull(typeof(CombatResolverConfigSO).GetField("chemistryOutputMode", all));
        }

        [Test]
        public void ChainMarks_OnlyADifferentAttackerOfADifferentTypeSurgesOncePerTurn()
        {
            ChainlingInstance primer = Chainling("primer", ChainlingType.Frozen);
            ChainlingInstance partner = Chainling("partner", ChainlingType.Bot);
            ChainlingInstance target = Chainling("target", ChainlingType.Gas);
            target.chainPrimeType = ChainlingType.Frozen;
            target.chainPrimeSourceId = primer.instanceId;
            target.chainPrimeTurn = 1;

            Assert.IsFalse(CombatResolver.CanDetonateChainPrime(primer, target, ChainlingType.Bot, ChemistryRelation.Neutral, 1), "Own prime");
            Assert.IsFalse(CombatResolver.CanDetonateChainPrime(partner, target, ChainlingType.Frozen, ChemistryRelation.Neutral, 1), "Same type");
            Assert.IsFalse(CombatResolver.CanDetonateChainPrime(partner, target, ChainlingType.Bot, ChemistryRelation.Resisted, 1), "Resisted");
            Assert.IsTrue(CombatResolver.CanDetonateChainPrime(partner, target, ChainlingType.Bot, ChemistryRelation.Neutral, 1));
            target.chainSurgeTurn = 1;
            Assert.IsFalse(CombatResolver.CanDetonateChainPrime(partner, target, ChainlingType.Bot, ChemistryRelation.Neutral, 1), "Once per turn");

            target.ExpireStaleChainPrime(1);
            Assert.IsTrue(target.HasChainPrime, "A prime lasts through the turn after it lands.");
            target.ExpireStaleChainPrime(2);
            Assert.IsFalse(target.HasChainPrime);
        }

        [Test]
        public void ChemistryAwareAI_TargetsTheWeakFoeWithAnExplicitTarget()
        {
            CombatResolverConfigSO config = Config();
            StatusCatalogSO catalog = CreateCatalog(Status(StatusId.Drained, StatusClass.Duration, 3, eotAp: -1));
            ChemistryResolver chemistry = Resolver(Cell(ChainlingType.Bot, ChainlingType.Node, StatusId.Drained), catalog, config);
            ChainlingInstance bot = Chainling("bot", ChainlingType.Bot);
            bot.moves.Add(Move("hit", 1));
            bot.moves[0].baseType = ChainlingType.Bot;
            bot.currentAP = 4;
            var myTeam = new TeamState(0, "A");
            myTeam.chainlings.Add(bot);
            myTeam.activeIndices.Add(0);
            var enemyTeam = new TeamState(1, "B");
            enemyTeam.chainlings.Add(Chainling("meme", ChainlingType.Meme));
            enemyTeam.chainlings.Add(Chainling("node", ChainlingType.Node));
            enemyTeam.activeIndices.Add(0);
            enemyTeam.activeIndices.Add(1);

            try
            {
                AIChemistryContext.Set(chemistry);
                List<ScoredAction> actions = AIHelpers.GetLegalActions(bot, myTeam, enemyTeam, 0, null);
                List<ScoredAction> hits = actions.Where(a => a.action.actionType == CombatActionType.UseMove).ToList();
                Assert.That(hits.Count, Is.EqualTo(2), "One explicit-target action per live foe.");
                ScoredAction best = hits.OrderByDescending(a => a.score).First();
                Assert.That(best.action.targetSlotIndex, Is.EqualTo(1), "The Node foe is weak to Bot.");
            }
            finally
            {
                AIChemistryContext.Clear();
            }

            List<ScoredAction> blind = AIHelpers.GetLegalActions(bot, myTeam, enemyTeam, 0, null);
            Assert.That(blind.Count(a => a.action.actionType == CombatActionType.UseMove), Is.EqualTo(1),
                "Without the context, AI scoring is unchanged.");
        }

        [Test]
        public void EffectArrows_StatusesAndStagesRememberTheTypeThatCausedThem()
        {
            ChainlingInstance target = Chainling("target", ChainlingType.Meme);
            Assert.That(new StatusInstance(StatusId.Jammed, StatusClass.Duration, StatusOrigin.General, 1).sourceType,
                Is.EqualTo(ChainlingType.None), "Outside a scope nothing is tagged.");

            using (CombatEffectSource.Push(ChainlingType.Burned))
            {
                using (CombatEffectSource.Push(ChainlingType.Frozen))
                    target.SetCombatStage(CombatStageStat.Speed, -1);
                target.SetCombatStage(CombatStageStat.MeleeAtk, 2);
                target.statuses.Add(new StatusInstance(StatusId.Kindled, StatusClass.Duration, StatusOrigin.ChemistryOnly, 2));
            }
            Assert.IsFalse(CombatEffectSource.IsActive, "Scopes unwind fully.");

            List<CombatEffectChip> chips = CombatEffectChipFormatter.BuildChips(target);
            CombatEffectChip attack = chips.Single(c => c.kind == CombatEffectChipKind.Stat && c.text.StartsWith("M.ATK"));
            CombatEffectChip speed = chips.Single(c => c.kind == CombatEffectChipKind.Stat && c.text.StartsWith("SPD"));
            CombatEffectChip burn = chips.Single(c => c.text == "BURN 6%");

            Assert.IsTrue(attack.positive);
            Assert.That(attack.sourceType, Is.EqualTo(ChainlingType.Burned));
            Assert.IsFalse(speed.positive);
            Assert.That(speed.sourceType, Is.EqualTo(ChainlingType.Frozen), "The inner scope wins.");
            Assert.IsFalse(burn.positive);
            Assert.That(burn.sourceType, Is.EqualTo(ChainlingType.Burned));
            Assert.That(burn.rule, Is.EqualTo("6% BURN"));
        }

        [Test]
        public void EffectArrows_ChemistryTagsTheAttackTypeAndBoonsPointUp()
        {
            CombatResolverConfigSO config = Config();
            StatusCatalogSO catalog = CreateCatalog(Status(StatusId.Pumped, StatusClass.Duration, 3, eotAp: 1));
            ChemistryResolver chemistry = Resolver(Cell(ChainlingType.Node, ChainlingType.Mined, StatusId.Pumped), catalog, config);
            ChainlingInstance node = Chainling("node", ChainlingType.Node);
            ChainlingInstance ally = Chainling("ally", ChainlingType.Bot);
            ChainlingInstance foe = Chainling("foe", ChainlingType.Mined);

            using (CombatEffectSource.Push(ChainlingType.Bot))
                chemistry.Resolve(ChainlingType.Node, node, foe, 1, new CombatRng(1), false, out _, attackerAlly: ally);

            Assert.That(ally.statuses.Single().sourceType, Is.EqualTo(ChainlingType.Node),
                "A reaction is tagged with the attack type, not the outer move scope.");
            CombatEffectChip charged = CombatEffectChipFormatter.BuildChips(ally).Single();
            Assert.IsTrue(charged.positive);
            Assert.That(charged.sourceType, Is.EqualTo(ChainlingType.Node));
        }

        [Test]
        public void EffectArrows_TypeColoursUseThePaletteOnlyWhenAuthored()
        {
            TypeIconPaletteSO palette = CreateAsset<TypeIconPaletteSO>();
            Assert.That(CombatTypeColors.Resolve(ChainlingType.Burned, palette), Is.EqualTo(CombatTypeColors.GetDefault(ChainlingType.Burned)));
            Assert.That(CombatTypeColors.Resolve(ChainlingType.None, null), Is.EqualTo(CombatTypeColors.Typeless));

            var serialized = new SerializedObject(palette);
            SerializedProperty entries = serialized.FindProperty("entries");
            entries.arraySize = 2;
            entries.GetArrayElementAtIndex(0).FindPropertyRelative("type").intValue = (int)ChainlingType.Burned;
            entries.GetArrayElementAtIndex(0).FindPropertyRelative("color").colorValue = Color.magenta;
            entries.GetArrayElementAtIndex(1).FindPropertyRelative("type").intValue = (int)ChainlingType.Gas;
            entries.GetArrayElementAtIndex(1).FindPropertyRelative("color").colorValue = new Color(0f, 0f, 0f, 0f);
            serialized.ApplyModifiedPropertiesWithoutUndo();

            Assert.That(CombatTypeColors.Resolve(ChainlingType.Burned, palette), Is.EqualTo(Color.magenta));
            Assert.That(CombatTypeColors.Resolve(ChainlingType.Gas, palette), Is.EqualTo(CombatTypeColors.GetDefault(ChainlingType.Gas)),
                "A transparent entry keeps the built-in default.");
        }

        private CombatResolverConfigSO Config()
        {
            CombatResolverConfigSO config = CreateAsset<CombatResolverConfigSO>();
            config.ResetToDefaults();
            config.randomRollMin = 1f;
            config.randomRollMax = 1f;
            return config;
        }

        private static void AssertRetired(TypeChemistryMatrixSO matrix, ChainlingType attacker, ChainlingType defender)
        {
            Assert.IsTrue(matrix.TryGetReaction(attacker, defender, out _, out ChemistryRuleException exception));
            Assert.That(exception, Is.EqualTo(ChemistryRuleException.Retired), $"{attacker}->{defender}");
        }

        private static void AssertCell(TypeChemistryMatrixSO matrix, ChainlingType attacker, ChainlingType defender,
            StatusId status, ChemistryRecipient recipient)
        {
            Assert.IsTrue(matrix.TryGetReaction(attacker, defender, out ChemistryOutput output, out _), $"{attacker}->{defender}");
            Assert.That(output.statusId, Is.EqualTo(status), $"{attacker}->{defender}");
            Assert.That(output.recipient, Is.EqualTo(recipient), $"{attacker}->{defender}");
        }

        private ChemistryResolver Resolver(TypeChemistryMatrixSO matrix, StatusCatalogSO catalog, CombatResolverConfigSO config)
        {
            return new ChemistryResolver(matrix, catalog, new CombatEventLog(1), true, config);
        }

        private StatusCatalogSO CreateCatalog(params StatusDefinitionSO[] definitions)
        {
            StatusCatalogSO catalog = CreateAsset<StatusCatalogSO>();
            catalog.definitions.AddRange(definitions);
            catalog.BuildLookup();
            return catalog;
        }

        private StatusDefinitionSO Status(StatusId id, StatusClass statusClass, int duration,
            float eotDamage = 0f, int eotAp = 0)
        {
            StatusDefinitionSO definition = CreateAsset<StatusDefinitionSO>();
            definition.statusId = id;
            definition.displayName = id.ToString();
            definition.statusClass = statusClass;
            definition.origin = StatusOrigin.ChemistryOnly;
            definition.defaultDuration = duration;
            definition.hasEndOfTurnDamage = eotDamage > 0f;
            definition.endOfTurnDamagePercent = eotDamage;
            definition.hasEndOfTurnAP = eotAp != 0;
            definition.endOfTurnAPChange = eotAp;
            ChemistryStatusPolarity polarity = ChemistryStatusRules.GetPolarity(id);
            definition.isBuff = polarity == ChemistryStatusPolarity.Beneficial;
            definition.isDebuff = polarity == ChemistryStatusPolarity.Harmful || id == StatusId.Kindled;
            if (id == StatusId.Jammed)
            {
                definition.stageEffects = new[]
                {
                    new StatusStageEffect { usesCombatStage = true, combatStage = CombatStageStat.Accuracy, stages = -1, applyOnce = true },
                };
            }
            return definition;
        }

        private TypeChemistryMatrixSO Cell(ChainlingType attacker, ChainlingType defender, StatusId legacyStatus)
        {
            TypeChemistryMatrixSO matrix = CreateAsset<TypeChemistryMatrixSO>();
            ChemistryStatusPolarity polarity = ChemistryStatusRules.GetPolarity(legacyStatus);
            matrix.reactions.Add(new ChemistryReaction
            {
                attackerType = attacker,
                defenderType = defender,
                output = new ChemistryOutput
                {
                    statusId = legacyStatus,
                    recipient = polarity == ChemistryStatusPolarity.Harmful || legacyStatus == StatusId.BacklashType
                        ? ChemistryRecipient.Defender
                        : ChemistryRecipient.Attacker,
                },
            });
            return matrix;
        }

        private static ChainlingInstance Chainling(string id, ChainlingType type, int maxHp = 100)
        {
            var chainling = new ChainlingInstance
            {
                instanceId = id,
                speciesId = id,
                displayName = id,
                primaryType = type,
                stars = 1,
                baseMaxHP = maxHp,
                currentHP = maxHp,
                baseMeleeAtk = 50,
                baseMeleeDef = 50,
                baseRangedAtk = 50,
                baseRangedDef = 50,
                baseSpeed = 20,
                maxSlots = 4,
                isAlive = true,
            };
            chainling.SyncDisplayVitals();
            return chainling;
        }

        private static MoveInstance Move(string id, int apCost)
        {
            return new MoveInstance
            {
                instanceId = id,
                definitionId = id,
                displayName = id,
                category = MoveCategory.DamagingMelee,
                targeting = MoveTargeting.SingleEnemy,
                contactType = ContactType.Contact,
                basePower = 40,
                baseAccuracy = 100,
                hitCount = 1,
                hitCountMax = 1,
                apCost = apCost,
                rarity = RarityTier.Common,
            };
        }

        private static bool Has(ChainlingInstance chainling, StatusId statusId)
        {
            return chainling.statuses.Any(s => s.statusId == statusId && !s.IsExpired && !s.isConsumed);
        }

        private T CreateAsset<T>() where T : ScriptableObject
        {
            T asset = ScriptableObject.CreateInstance<T>();
            _createdAssets.Add(asset);
            return asset;
        }
    }
}
