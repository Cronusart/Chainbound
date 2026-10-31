using System;
using System.Collections.Generic;

namespace Chainbound.Combat
{
    /// <summary>
    /// Resolves type chemistry interactions when a damaging hit lands.
    /// Chemistry outputs are ONLY produced here (Spec 01 Â§5, 03A Â§5).
    /// </summary>
    public class ChemistryResolver
    {
        private readonly TypeChemistryMatrixSO _matrix;
        private readonly StatusCatalogSO _statusCatalog;
        private readonly CombatEventLog _log;
        private readonly bool _strictMode;
        private readonly CombatResolverConfigSO _resolverConfig;

        public ChemistryResolver(TypeChemistryMatrixSO matrix, StatusCatalogSO statusCatalog,
            CombatEventLog log, bool strictMode = true, CombatResolverConfigSO resolverConfig = null)
        {
            _matrix = matrix;
            _statusCatalog = statusCatalog;
            _log = log;
            _strictMode = strictMode;
            _resolverConfig = resolverConfig != null
                ? resolverConfig
                : BalanceConfigRuntime.ResolverConfig;
        }

        /// <summary>
        /// Resolve stackless chemistry for a single hit. Dual-type matches collapse
        /// to one Advantage, Neutral, or Resisted relation, and at most one reaction
        /// is applied. Callers may suppress repeat reaction application while still
        /// resolving the relation for subsequent hits in the same action.
        /// </summary>
        public ChemistryResult Resolve(
            ChainlingType attackType,
            ChainlingInstance attacker,
            ChainlingInstance defender,
            int turn,
            CombatRng rng,
            bool captureDetails,
            out ChemistryResolvedPayload forensicPayload,
            bool allowAttackerReaction = true,
            bool allowDefenderReaction = true,
            ChainlingInstance attackerAlly = null)
        {
            // Presentation tag: statuses this reaction builds remember the attack type (HUD arrow tint).
            using CombatEffectSource.Scope sourceScope = CombatEffectSource.Push(attackType);
            var result = new ChemistryResult
            {
                advantageFactor = _resolverConfig.chemistryAdvantageFactor,
                disadvantageFactor = _resolverConfig.chemistryDisadvantageFactor,
            };
            if (defender == null)
            {
                forensicPayload = null;
                return result;
            }

            var defenderTypes = defender.GetResolvedTypes();
            forensicPayload = null;

            if (captureDetails)
            {
                var targetNames = new string[defenderTypes.Length];
                for (int i = 0; i < defenderTypes.Length; i++)
                    targetNames[i] = CombatLogTypeNames.GetTypeName(defenderTypes[i]);
                forensicPayload = new ChemistryResolvedPayload
                {
                    moveType = attackType,
                    moveTypeName = CombatLogTypeNames.GetTypeName(attackType),
                    coatingType = defender.coatingType,
                    targetTypes = defenderTypes,
                    targetTypeNames = targetNames,
                };
            }

            result.relation = EvaluateRelation(
                attackType,
                defenderTypes,
                out bool hasSelectedReaction,
                out ChemistryOutput selectedOutput,
                out ChainlingType selectedDefenderType,
                out ChemistryRuleException selectedException);

            if (result.relation == ChemistryRelation.Advantage && hasSelectedReaction &&
                selectedException == ChemistryRuleException.Retired)
            {
                // Retired cells (Backlash) keep their advantage damage and apply nothing.
                if (forensicPayload != null)
                {
                    forensicPayload.reactions.Add(new ChemistryReactionDecisionPayload
                    {
                        attackType = attackType,
                        targetType = selectedDefenderType,
                        statusId = selectedOutput.statusId,
                        parameterType = selectedOutput.parameterType,
                        recipient = selectedOutput.recipient,
                        applied = false,
                        blockedReason = "RetiredReaction",
                    });
                }
            }
            else if (result.relation == ChemistryRelation.Advantage && hasSelectedReaction)
            {
                bool attackerSide = ChemistryStatusRules.IsAttackerSideRecipient(selectedOutput.recipient);
                bool allowed = attackerSide ? allowAttackerReaction : allowDefenderReaction;
                if (allowed)
                {
                    ChainlingInstance recipient = ResolveRecipient(selectedOutput.recipient, attacker, defender, attackerAlly);
                    ProcessOutput(
                        attackType,
                        selectedDefenderType,
                        selectedOutput,
                        recipient,
                        attacker != null ? attacker.instanceId : string.Empty,
                        turn,
                        rng,
                        forensicPayload,
                        ref result);
                }
                else if (forensicPayload != null)
                {
                    forensicPayload.reactions.Add(new ChemistryReactionDecisionPayload
                    {
                        attackType = attackType,
                        targetType = selectedDefenderType,
                        statusId = selectedOutput.statusId,
                        parameterType = selectedOutput.parameterType,
                        recipient = selectedOutput.recipient,
                        applied = false,
                        blockedReason = "OncePerActionLimit",
                    });
                }
            }

            if (forensicPayload != null)
            {
                forensicPayload.relation = result.relation;
                forensicPayload.chemAdv = result.chemAdvCount;
                forensicPayload.chemDis = result.chemDisCount;
                forensicPayload.exponent = result.NetChemistry;
                forensicPayload.chemistryMultiplier = result.DamageMultiplier;
            }

            return result;
        }

        public ChemistryOutputMode Mode => _resolverConfig != null
            ? _resolverConfig.chemistryOutputMode
            : ChemistryOutputMode.Legacy;

        /// <summary>
        /// Shared by <see cref="Resolve"/> and <see cref="PreviewReaction"/> so the preview cannot drift.
        /// The primary defender type is evaluated first and owns the reaction when both types are weak.
        /// </summary>
        private ChemistryRelation EvaluateRelation(
            ChainlingType attackType,
            ChainlingType[] defenderTypes,
            out bool hasSelectedReaction,
            out ChemistryOutput selectedOutput,
            out ChainlingType selectedDefenderType,
            out ChemistryRuleException selectedException)
        {
            int relationScore = 0;
            hasSelectedReaction = false;
            selectedOutput = default;
            selectedDefenderType = ChainlingType.None;
            selectedException = ChemistryRuleException.None;
            ChemistryOutputMode mode = Mode;

            for (int t = 0; defenderTypes != null && t < defenderTypes.Length; t++)
            {
                ChainlingType defenderType = defenderTypes[t];
                if (_matrix != null && _matrix.TryGetReaction(
                        attackType, defenderType, mode, out ChemistryOutput forwardOutput, out ChemistryRuleException exception))
                {
                    relationScore++;
                    if (!hasSelectedReaction)
                    {
                        selectedOutput = forwardOutput;
                        selectedDefenderType = defenderType;
                        selectedException = exception;
                        hasSelectedReaction = true;
                    }
                    continue;
                }

                if (_matrix != null && _matrix.TryGetReaction(defenderType, attackType, out _))
                    relationScore--;
            }

            return relationScore > 0
                ? ChemistryRelation.Advantage
                : relationScore < 0
                    ? ChemistryRelation.Resisted
                    : ChemistryRelation.Neutral;
        }

        private static ChainlingInstance ResolveRecipient(
            ChemistryRecipient recipient,
            ChainlingInstance attacker,
            ChainlingInstance defender,
            ChainlingInstance attackerAlly)
        {
            switch (recipient)
            {
                case ChemistryRecipient.Attacker:
                    return attacker;
                case ChemistryRecipient.AttackerAlly:
                    return attackerAlly != null && attackerAlly != attacker && attackerAlly.isAlive
                        ? attackerAlly
                        : attacker;
                default:
                    return defender;
            }
        }

        /// <summary>
        /// Read-only target preview (V3 Invariant 2): what this hit would do, without applying,
        /// refreshing, or logging anything. The AI and the target-select pill share it.
        /// </summary>
        public ChemistryPreviewResult PreviewReaction(
            ChainlingType attackType,
            ChainlingInstance attacker,
            ChainlingInstance defender,
            ChainlingInstance attackerAlly = null)
        {
            var preview = new ChemistryPreviewResult
            {
                relation = ChemistryRelation.Neutral,
                damageMultiplier = 1f,
                mode = Mode,
            };
            if (defender == null)
                return preview;

            var result = new ChemistryResult
            {
                advantageFactor = _resolverConfig.chemistryAdvantageFactor,
                disadvantageFactor = _resolverConfig.chemistryDisadvantageFactor,
            };
            result.relation = EvaluateRelation(
                attackType,
                defender.GetResolvedTypes(),
                out bool hasReaction,
                out ChemistryOutput output,
                out _,
                out ChemistryRuleException exception);
            preview.relation = result.relation;
            preview.damageMultiplier = result.DamageMultiplier;
            preview.wouldSurge = _resolverConfig.enableChainMarks &&
                                 CombatResolver.CanDetonateChainPrime(attacker, defender, attackType, result.relation, int.MinValue);
            if (result.relation != ChemistryRelation.Advantage || !hasReaction)
                return preview;

            preview.exception = exception;
            if (exception == ChemistryRuleException.Retired)
                return preview;

            preview.hasReaction = true;
            preview.statusId = output.statusId;
            preview.recipientKind = output.recipient;
            preview.recipient = ResolveRecipient(output.recipient, attacker, defender, attackerAlly);
            StatusDefinitionSO def = _statusCatalog != null ? _statusCatalog.Get(output.statusId) : null;
            preview.duration = output.durationOverride > 0
                ? output.durationOverride
                : def != null ? def.defaultDuration : 0;

            ChainlingInstance recipient = preview.recipient;
            if (def != null && def.isDebuff && FindActiveStatus(recipient, StatusId.EncryptedSeal) != null)
                preview.blockedReason = ChemistryPreviewBlock.Sealed;
            else if (def != null && def.isBuff && BuffGate.IsCipherLocked(recipient))
                preview.blockedReason = ChemistryPreviewBlock.Locked;
            else if (output.statusId == StatusId.Taxed && recipient != null && recipient.nextMoveApSurcharge >= 1)
                preview.blockedReason = ChemistryPreviewBlock.AlreadyTaxed;
            return preview;
        }

        private int ResolveOutputDuration(ChemistryOutput output, StatusDefinitionSO statusDef)
        {
            return output.durationOverride > 0 ? output.durationOverride : statusDef.defaultDuration;
        }

        private void ProcessOutput(
            ChainlingType attackType,
            ChainlingType defenderType,
            ChemistryOutput output,
            ChainlingInstance recipient,
            string attackerId,
            int turn,
            CombatRng rng,
            ChemistryResolvedPayload forensicPayload,
            ref ChemistryResult result)
        {
            var decision = forensicPayload != null
                ? new ChemistryReactionDecisionPayload
                {
                    attackType = attackType,
                    targetType = defenderType,
                    statusId = output.statusId,
                    parameterType = output.parameterType,
                    recipient = output.recipient,
                }
                : null;

            if (recipient == null)
            {
                BlockDecision(decision, forensicPayload, "MissingRecipient");
                return;
            }

            if (_strictMode && !ChemistryStatusRules.IsRecipientValid(output.statusId, output.recipient))
            {
                _log.LogMessage(CombatEventType.ValidationError,
                    $"CHEMISTRY RECIPIENT VIOLATION: {output.statusId} cannot target {output.recipient}.", turn);
                BlockDecision(decision, forensicPayload, "InvalidRecipient");
                return;
            }

            // Validate this is a chemistry-only status
            if (_strictMode && !_statusCatalog.IsChemistryOnly(output.statusId))
            {
                _log.LogMessage(CombatEventType.ValidationError,
                    $"CHEMISTRY VIOLATION: {output.statusId} is not ChemistryOnly!", turn);
                if (decision != null)
                {
                    decision.blockedReason = "NonChemistryStatusInMatrix";
                    forensicPayload.reactions.Add(decision);
                }
                _log.LogForensic(
                    CombatForensicEventType.StatusBlocked,
                    new StatusEventPayload
                    {
                        targetDisplayName = recipient.displayName,
                        statusId = output.statusId.ToString(),
                        origin = StatusOrigin.ChemistryOnly.ToString(),
                        durationBefore = 0,
                        durationAfter = 0,
                        blockReason = "NonChemistryStatusInMatrix",
                        sourceId = attackerId,
                    },
                    attackerId,
                    new List<string> { recipient.instanceId },
                    turn);
                return;
            }

            var statusDef = _statusCatalog.Get(output.statusId);
            if (statusDef == null)
            {
                _log.LogMessage(CombatEventType.ValidationError,
                    $"Unknown status in chemistry matrix: {output.statusId}", turn);
                if (decision != null)
                {
                    decision.blockedReason = "UnknownStatus";
                    forensicPayload.reactions.Add(decision);
                }
                _log.LogForensic(
                    CombatForensicEventType.StatusBlocked,
                    new StatusEventPayload
                    {
                        targetDisplayName = recipient.displayName,
                        statusId = output.statusId.ToString(),
                        origin = StatusOrigin.ChemistryOnly.ToString(),
                        durationBefore = 0,
                        durationAfter = 0,
                        blockReason = "UnknownStatus",
                        sourceId = attackerId,
                    },
                    attackerId,
                    new List<string> { recipient.instanceId },
                    turn);
                return;
            }

            if (statusDef.isDebuff && FindActiveStatus(recipient, StatusId.EncryptedSeal) != null)
            {
                _log.LogStatus(turn, CombatEventType.StatusImmune,
                    recipient.instanceId, output.statusId, 0, attackerId);
                _log.LogForensic(
                    CombatForensicEventType.StatusBlocked,
                    new StatusEventPayload
                    {
                        targetDisplayName = recipient.displayName,
                        statusId = output.statusId.ToString(),
                        origin = StatusOrigin.ChemistryOnly.ToString(),
                        durationBefore = 0,
                        durationAfter = 0,
                        blockReason = "EncryptedSeal",
                        sourceId = attackerId,
                    },
                    attackerId,
                    new List<string> { recipient.instanceId },
                    turn);
                BlockDecision(decision, forensicPayload, "EncryptedSeal");
                return;
            }

            if (!BuffGate.AllowsBuffStatus(recipient, statusDef, attackerId, turn))
            {
                _log.LogMessage(
                    CombatEventType.BuffBlocked,
                    $"Cipher Lock blocked {statusDef.displayName} on {recipient.displayName}.",
                    turn);
                BlockDecision(decision, forensicPayload, "CipherLocked");
                return;
            }

            // Every matrix cell applies exactly one reaction.
            int duration = ResolveOutputDuration(output, statusDef);
            bool signature = Mode == ChemistryOutputMode.Signature;
            if (output.statusId == StatusId.TypeCoating || output.statusId == StatusId.HypedTypeCoating)
            {
                ApplyCoating(recipient, output.parameterType, duration, turn, attackerId);
                MarkApplied(decision, forensicPayload, output.recipient, ref result);
                return;
            }

            if (statusDef.statusClass == StatusClass.Instant)
            {
                ApplyInstantChemistry(output.statusId, recipient, statusDef, turn, attackerId, duration);
                MarkApplied(decision, forensicPayload, output.recipient, ref result);
                return;
            }

            if (statusDef.statusClass == StatusClass.Counter)
            {
                ApplyCounterChemistry(output.statusId, recipient, statusDef, turn, attackerId, decision);
                MarkApplied(decision, forensicPayload, output.recipient, ref result);
                return;
            }

            if (output.statusId == StatusId.Rugged)
            {
                StatusInstance rugged = FindActiveStatus(recipient, StatusId.Rugged);
                if (rugged != null)
                {
                    int beforeCounter = Math.Max(1, rugged.counterValue);
                    rugged.turnsRemaining = signature
                        ? duration
                        : Math.Max(rugged.turnsRemaining, duration);
                    rugged.StampSourceType();
                    // Signature Burn: a re-hit refreshes both ticks and steps to tier II, capped (D12).
                    if (signature)
                        rugged.counterValue = Math.Min(CombatConstants.SIGNATURE_BURN_MAX_TIER, beforeCounter + 1);
                    if (decision != null)
                    {
                        decision.counterBefore = beforeCounter;
                        decision.counterAfter = Math.Max(1, rugged.counterValue);
                    }
                    _log.LogStatus(turn, CombatEventType.StatusRefreshed,
                        recipient.instanceId, output.statusId, rugged.turnsRemaining, attackerId);
                }
                else
                {
                    var newRugged = new StatusInstance(output.statusId, statusDef.statusClass,
                        StatusOrigin.ChemistryOnly, duration, attackerId)
                    {
                        counterValue = 1,
                    };
                    recipient.statuses.Add(newRugged);
                    if (decision != null)
                    {
                        decision.counterBefore = 0;
                        decision.counterAfter = 1;
                    }
                    _log.LogStatus(turn, CombatEventType.ChemistryStatusApplied,
                        recipient.instanceId, output.statusId, duration, attackerId);
                }
                MarkApplied(decision, forensicPayload, output.recipient, ref result);
                return;
            }

            var instance = new StatusInstance(
                output.statusId,
                statusDef.statusClass,
                StatusOrigin.ChemistryOnly,
                duration,
                attackerId)
            {
                parameterType = output.parameterType,
            };
            bool holdThroughGrant = StatusClock.ShouldHoldThroughGrant(
                output.statusId, statusDef, statusDef.statusClass, duration, recipient, Mode);
            if (holdThroughGrant)
                instance.HoldThroughGrantTurn(turn);

            bool refreshed = false;
            for (int s = 0; s < recipient.statuses.Count; s++)
            {
                if (recipient.statuses[s].statusId == output.statusId && !recipient.statuses[s].IsExpired)
                {
                    int before = recipient.statuses[s].turnsRemaining;
                    recipient.statuses[s].turnsRemaining = duration;
                    recipient.statuses[s].StampSourceType();
                    if (holdThroughGrant)
                        recipient.statuses[s].HoldThroughGrantTurn(turn);
                    refreshed = true;
                    _log.LogStatus(turn, CombatEventType.StatusRefreshed,
                        recipient.instanceId, output.statusId, duration, attackerId);
                    _log.LogForensic(
                        CombatForensicEventType.StatusRefreshed,
                        new StatusEventPayload
                        {
                            targetDisplayName = recipient.displayName,
                            statusId = output.statusId.ToString(),
                            origin = StatusOrigin.ChemistryOnly.ToString(),
                            durationBefore = before,
                            durationAfter = duration,
                            blockReason = string.Empty,
                            sourceId = attackerId,
                        },
                        attackerId,
                        new List<string> { recipient.instanceId },
                        turn);
                    break;
                }
            }

            if (!refreshed)
            {
                recipient.statuses.Add(instance);
                _log.LogStatus(turn, CombatEventType.ChemistryStatusApplied,
                    recipient.instanceId, output.statusId, duration, attackerId);
                _log.LogForensic(
                    CombatForensicEventType.StatusApplied,
                    new StatusEventPayload
                    {
                        targetDisplayName = recipient.displayName,
                        statusId = output.statusId.ToString(),
                        origin = StatusOrigin.ChemistryOnly.ToString(),
                        durationBefore = 0,
                        durationAfter = duration,
                        blockReason = string.Empty,
                        sourceId = attackerId,
                    },
                    attackerId,
                    new List<string> { recipient.instanceId },
                    turn);

                StatusProcessor.ApplyApplyOnceStages(recipient, instance, statusDef, _log, turn);
            }

            if (output.statusId == StatusId.Firewall && !refreshed)
            {
                recipient.AddMitigationSource(
                    _resolverConfig.firewallProjectileMitigation,
                    1,
                    1,
                    "Chemistry.Firewall",
                    "Chemistry.Firewall",
                    0,
                    UtilityContactFilter.Projectile);
            }

            if (output.statusId == StatusId.Slowed && !refreshed)
            {
                int oldSpeed = recipient.GetStage(CoreStat.Speed);
                int requested = _resolverConfig.slowedSpeedStages;
                recipient.SetStage(CoreStat.Speed, oldSpeed + requested);
                instance.hasTemporaryStageDelta = true;
                instance.temporaryStageStat = CoreStat.Speed;
                instance.temporaryStageDelta = recipient.GetStage(CoreStat.Speed) - oldSpeed;
                _log.LogStageChange(turn, recipient.instanceId, CoreStat.Speed,
                    recipient.GetStage(CoreStat.Speed) - oldSpeed, recipient.GetStage(CoreStat.Speed));
            }

            // Taxed and Discount ride the next-move AP fields; the status is the visible record.
            if (output.statusId == StatusId.Taxed)
                recipient.GrantNextMoveApSurcharge(1, turn);
            else if (output.statusId == StatusId.Discount)
                recipient.GrantNextMoveApDiscount(1, turn);

            MarkApplied(decision, forensicPayload, output.recipient, ref result);
        }

        private static void BlockDecision(
            ChemistryReactionDecisionPayload decision,
            ChemistryResolvedPayload forensicPayload,
            string reason)
        {
            if (decision == null || forensicPayload == null)
                return;
            decision.applied = false;
            decision.blockedReason = reason;
            forensicPayload.reactions.Add(decision);
        }

        private static void MarkApplied(
            ChemistryReactionDecisionPayload decision,
            ChemistryResolvedPayload forensicPayload,
            ChemistryRecipient recipient,
            ref ChemistryResult result)
        {
            if (ChemistryStatusRules.IsAttackerSideRecipient(recipient))
                result.attackerReactionApplied = true;
            else
                result.defenderReactionApplied = true;

            if (decision == null || forensicPayload == null)
                return;
            decision.applied = true;
            forensicPayload.reactions.Add(decision);
        }

        private void ApplyCoating(ChainlingInstance defender, ChainlingType coatType,
            int duration, int turn, string sourceId)
        {
            defender.coatingType = coatType;

            // Remove existing coating status, add new one
            defender.statuses.RemoveAll(s =>
                s.statusId == StatusId.TypeCoating || s.statusId == StatusId.HypedTypeCoating);

            defender.statuses.Add(new StatusInstance(
                StatusId.TypeCoating, StatusClass.Duration, StatusOrigin.ChemistryOnly, duration, sourceId)
            {
                parameterType = coatType
            });

            _log.LogMessage(CombatEventType.CoatingApplied,
                $"{defender.instanceId} coated to {coatType}", turn);
        }

        private void ApplyInstantChemistry(StatusId id, ChainlingInstance defender,
            StatusDefinitionSO def, int turn, string sourceId, int duration)
        {
            switch (id)
            {
                case StatusId.Shattered:
                    int requestedHpLoss = Math.Max(1, (int)(defender.currentHP * _resolverConfig.shatteredCurrentHpDamage));
                    int hpLoss = Math.Min(Math.Max(0, defender.currentHP - 1), requestedHpLoss);
                    defender.currentHP -= hpLoss;
                    _log.LogMessage(CombatEventType.HPDotDamage,
                        $"Shattered: {defender.instanceId} lost {hpLoss} HP", turn);
                    if (Mode == ChemistryOutputMode.Signature)
                    {
                        // R05 fix: the Def drop refreshes for 1 turn and never stacks.
                        int signatureTurns = Math.Max(1, duration);
                        StatusInstance existingStage = FindActiveStatus(defender, StatusId.Shattered);
                        if (existingStage != null)
                        {
                            existingStage.turnsRemaining = signatureTurns;
                            existingStage.StampSourceType();
                            existingStage.HoldThroughGrantTurn(turn);
                            _log.LogStatus(turn, CombatEventType.StatusRefreshed,
                                defender.instanceId, StatusId.Shattered, signatureTurns, sourceId);
                            break;
                        }

                        var signatureStage = new StatusInstance(
                            StatusId.Shattered, StatusClass.Duration, StatusOrigin.ChemistryOnly, signatureTurns, sourceId);
                        signatureStage.HoldThroughGrantTurn(turn);
                        defender.statuses.Add(signatureStage);
                        int oldSignatureDef = defender.GetStage(CoreStat.MeleeDef);
                        signatureStage.ApplyOwnedStage(defender, CoreStat.MeleeDef, _resolverConfig.shatteredDefenseStages);
                        _log.LogStageChange(turn, defender.instanceId, CoreStat.MeleeDef,
                            defender.GetStage(CoreStat.MeleeDef) - oldSignatureDef, defender.GetStage(CoreStat.MeleeDef));
                        break;
                    }

                    var shatteredStage = new StatusInstance(
                        StatusId.Shattered, StatusClass.Duration, StatusOrigin.ChemistryOnly, 2, sourceId);
                    defender.statuses.Add(shatteredStage);
                    int oldDef = defender.GetStage(CoreStat.MeleeDef);
                    shatteredStage.ApplyOwnedStage(defender, CoreStat.MeleeDef, _resolverConfig.shatteredDefenseStages);
                    _log.LogStageChange(turn, defender.instanceId, CoreStat.MeleeDef,
                        defender.GetStage(CoreStat.MeleeDef) - oldDef, defender.GetStage(CoreStat.MeleeDef));
                    break;

                case StatusId.Defueled:
                    // Cleanse exactly one harmful chemistry reaction from self.
                    for (int i = defender.statuses.Count - 1; i >= 0; i--)
                    {
                        StatusInstance status = defender.statuses[i];
                        if (status == null || status.origin != StatusOrigin.ChemistryOnly ||
                            ChemistryStatusRules.GetPolarity(status.statusId) != ChemistryStatusPolarity.Harmful)
                            continue;

                        _log.LogStatus(turn, CombatEventType.StatusCleansed,
                            defender.instanceId, status.statusId, 0, sourceId);
                        if (status.hasTemporaryStageDelta)
                        {
                            int beforeStage = defender.GetStage(status.temporaryStageStat);
                            defender.SetStage(status.temporaryStageStat, beforeStage - status.temporaryStageDelta);
                            _log.LogStageChange(turn, defender.instanceId, status.temporaryStageStat,
                                defender.GetStage(status.temporaryStageStat) - beforeStage,
                                defender.GetStage(status.temporaryStageStat));
                        }
                        else if (status.statusId == StatusId.Slowed)
                        {
                            int beforeStage = defender.GetStage(CoreStat.Speed);
                            defender.SetStage(CoreStat.Speed, beforeStage - _resolverConfig.slowedSpeedStages);
                            _log.LogStageChange(turn, defender.instanceId, CoreStat.Speed,
                                defender.GetStage(CoreStat.Speed) - beforeStage,
                                defender.GetStage(CoreStat.Speed));
                        }
                        defender.statuses.RemoveAt(i);
                        break;
                    }
                    break;

                default:
                    _log.LogMessage(CombatEventType.SystemMessage,
                        $"Instant chemistry status {id} applied to {defender.instanceId}", turn);
                    break;
            }
        }

        private void ApplyCounterChemistry(StatusId id, ChainlingInstance defender,
            StatusDefinitionSO def, int turn, string sourceId, ChemistryReactionDecisionPayload decision)
        {
            // Find existing counter
            for (int i = 0; i < defender.statuses.Count; i++)
            {
                if (defender.statuses[i].statusId == id)
                {
                    int beforeCounter = defender.statuses[i].counterValue;
                    bool triggered = defender.statuses[i].IncrementCounter();
                    if (decision != null)
                    {
                        decision.counterBefore = beforeCounter;
                        decision.counterAfter = triggered ? 0 : defender.statuses[i].counterValue;
                    }
                    if (triggered)
                    {
                        // Cascade Failure: the third application deals 25% MaxHP and can KO only if HP reaches 0.
                        if (id == StatusId.CascadeFailure)
                        {
                            int damage = Math.Max(1, (int)(defender.EffectiveMaxHP * _resolverConfig.cascadeFailureMaxHpDamage));
                            defender.currentHP = Math.Max(0, defender.currentHP - damage);
                            _log.LogMessage(CombatEventType.HPDotDamage,
                                $"Cascade Failure: {defender.instanceId} lost {damage} HP", turn);
                            if (defender.currentHP <= 0)
                            {
                                defender.isAlive = false;
                                _log.LogKO(turn, defender.instanceId);
                            }
                        }
                        defender.statuses.RemoveAt(i);
                    }
                    else
                    {
                        _log.LogStatus(turn, CombatEventType.ChemistryStatusApplied,
                            defender.instanceId, id, defender.statuses[i].counterValue, sourceId);
                    }
                    return;
                }
            }

            // New counter
            var instance = new StatusInstance(id, StatusClass.Counter, StatusOrigin.ChemistryOnly, -1, sourceId);
            instance.counterThreshold = def.counterThreshold > 0 ? def.counterThreshold : 3;
            instance.IncrementCounter();
            if (decision != null)
            {
                decision.counterBefore = 0;
                decision.counterAfter = instance.counterValue;
            }
            defender.statuses.Add(instance);
            _log.LogStatus(turn, CombatEventType.ChemistryStatusApplied,
                defender.instanceId, id, 1, sourceId);
        }

        private static StatusInstance FindActiveStatus(ChainlingInstance defender, StatusId id)
        {
            if (defender?.statuses == null)
                return null;
            for (int i = 0; i < defender.statuses.Count; i++)
            {
                StatusInstance status = defender.statuses[i];
                if (status != null && status.statusId == id && !status.IsExpired)
                    return status;
            }
            return null;
        }
    }

    /// <summary>Why a previewed reaction would not land, or would add nothing.</summary>
    public enum ChemistryPreviewBlock
    {
        None = 0,
        Sealed = 1,
        Locked = 2,
        AlreadyTaxed = 3,
    }

    /// <summary>Side-effect-free answer to "what does this hit do to that target".</summary>
    public struct ChemistryPreviewResult
    {
        public ChemistryOutputMode mode;
        public ChemistryRelation relation;
        public float damageMultiplier;
        public bool hasReaction;
        public StatusId statusId;
        public ChemistryRecipient recipientKind;
        public ChainlingInstance recipient;
        public int duration;
        public ChemistryRuleException exception;
        public ChemistryPreviewBlock blockedReason;
        /// <summary>Harness-only: this hit would spend the target's prime for +1 AP.</summary>
        public bool wouldSurge;

        public bool WouldApply => hasReaction && blockedReason == ChemistryPreviewBlock.None;
    }

    /// <summary>
    /// Result of chemistry resolution for a single hit.
    /// </summary>
    public struct ChemistryResult
    {
        public ChemistryRelation relation;
        public bool attackerReactionApplied;
        public bool defenderReactionApplied;

        /// <summary>Legacy-facing binary projection of the stackless relation.</summary>
        public int chemAdvCount => relation == ChemistryRelation.Advantage ? 1 : 0;

        /// <summary>Legacy-facing binary projection of the stackless relation.</summary>
        public int chemDisCount => relation == ChemistryRelation.Resisted ? 1 : 0;

        /// <summary>
        /// Advantage factor used by <see cref="DamageMultiplier"/>.
        /// 0 falls back to <see cref="CombatConstants.CHEMISTRY_ADVANTAGE_FACTOR"/>.
        /// </summary>
        public float advantageFactor;

        /// <summary>
        /// Disadvantage factor used by <see cref="DamageMultiplier"/>.
        /// 0 falls back to <see cref="CombatConstants.CHEMISTRY_DISADVANTAGE_FACTOR"/>.
        /// </summary>
        public float disadvantageFactor;

        /// <summary>Net chemistry delta (ChemAdv - ChemDis).</summary>
        public int NetChemistry => (int)relation;

        /// <summary>Chemistry damage multiplier: adv^ChemAdv × dis^ChemDis.</summary>
        public float DamageMultiplier
        {
            get
            {
                float advFactor = advantageFactor > 0f
                    ? advantageFactor
                    : CombatConstants.CHEMISTRY_ADVANTAGE_FACTOR;
                float disFactor = disadvantageFactor > 0f
                    ? disadvantageFactor
                    : CombatConstants.CHEMISTRY_DISADVANTAGE_FACTOR;

                if (relation == ChemistryRelation.Advantage)
                    return advFactor;
                if (relation == ChemistryRelation.Resisted)
                    return disFactor;
                return 1f;
            }
        }
    }
}
