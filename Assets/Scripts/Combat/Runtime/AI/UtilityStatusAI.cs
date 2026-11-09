using System;
using System.Collections.Generic;

namespace Chainbound.Combat
{
    /// <summary>
    /// Utility/Status AI: prioritizes disruption and status control.
    /// - Leads with debuff/status moves to cripple opponents
    /// - Prefers moves with status effects attached over raw damage
    /// - Targets enemies with the fewest existing debuffs (spread control)
    /// - Falls back to highest-power attack when no utility options remain
    /// Good for control-oriented species like Glitched, Encrypted, Gas types.
    /// </summary>
    public class UtilityStatusAI : ICombatAI
    {
        public string PersonalityName => "Utility/Status";

        public List<CombatAction> GenerateActions(CombatState state, int teamIndex, CombatRng rng)
        {
            var myTeam = state.GetTeam(teamIndex);
            var enemyTeam = state.GetOpposingTeam(teamIndex);
            var actions = new List<CombatAction>();
            var queuedBySlot = new Dictionary<int, CombatAction>();

            for (int slot = 0; slot < myTeam.activeIndices.Count; slot++)
            {
                var c = myTeam.GetActiveInSlot(slot);
                if (c == null || !c.isAlive)
                {
                    actions.Add(CombatAction.Pass(teamIndex));
                    continue;
                }

                var legalActions = AIHelpers.GetLegalActions(
                    c, myTeam, enemyTeam, teamIndex, state, queuedBySlot: queuedBySlot, actorSlot: slot);
                legalActions = ExpandApPayloadTargets(c, legalActions, myTeam, enemyTeam, teamIndex);

                if (AIHelpers.ShouldBankForGreaterBlock(c, myTeam, enemyTeam, state, queuedBySlot, slot))
                {
                    CombatAction bank = CombatAction.Pass(teamIndex);
                    actions.Add(bank);
                    queuedBySlot[slot] = bank;
                    continue;
                }

                // Score every action by disruption value
                float bestScore = -1f;
                CombatAction bestAction = CombatAction.Pass(teamIndex);

                for (int i = 0; i < legalActions.Count; i++)
                {
                    var sa = legalActions[i];
                    float score = ScoreAction(c, sa, myTeam, enemyTeam);

                    if (score > bestScore)
                    {
                        bestScore = score;
                        bestAction = sa.action;
                    }
                }

                actions.Add(bestAction);
                queuedBySlot[slot] = bestAction;
            }

            return actions;
        }

        private float ScoreAction(ChainlingInstance actor, ScoredAction sa,
            TeamState myTeam, TeamState enemyTeam)
        {
            if (sa.action.actionType == CombatActionType.Swap)
                return 1f; // Low priority â€” only swap if nothing else is good

            if (sa.action.actionType == CombatActionType.Pass)
                return 0f;

            if (sa.action.actionType != CombatActionType.UseMove)
                return 0f;

            var move = actor.moves[sa.action.moveIndex];
            if (CombatWallStateUtility.MovePlacesBlock(move))
                return sa.score;
            float score = 0f;
            int effectiveCost = ResolveScoringCost(actor, move);

            // AI-03 (D-30): AP moves score the AP they actually move, in place of the category bonus.
            if (!AIHelpers.IsDamaging(move) &&
                TryScoreApPayload(actor, sa.action, move, effectiveCost, myTeam, enemyTeam, out float apScore))
            {
                score += apScore;
                score += move.statusEffects.Count * 15f;
                for (int s = 0; s < move.stageChanges.Count; s++)
                {
                    if (move.stageChanges[s].stages < 0 && !move.stageChanges[s].targetsSelf)
                        score += Math.Abs(move.stageChanges[s].stages) * 10f;
                }

                // A heal keeps the Support branch's hurt-ally value; only the flat category bonus is replaced.
                if (move.healPercentMaxHP > 0)
                    score += CountHurtAllies(myTeam) * 10f;
            }

            // â”€â”€ Status/Utility moves get high base priority â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
            else if (AIHelpers.IsUtility(move))
            {
                score += 30f;

                // Bonus for status effects that target enemies
                score += move.statusEffects.Count * 15f;

                // Bonus for debuff stage changes
                for (int s = 0; s < move.stageChanges.Count; s++)
                {
                    if (move.stageChanges[s].stages < 0 && !move.stageChanges[s].targetsSelf)
                        score += Math.Abs(move.stageChanges[s].stages) * 10f;
                }

                // Bonus for targeting enemies with fewer debuffs (spread control)
                var target = FindLeastDebuffedEnemy(enemyTeam);
                if (target != null && target.statuses.Count == 0)
                    score += 10f; // Extra incentive to debuff a clean target
            }

            // â”€â”€ Support/heal moves get medium priority â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
            else if (AIHelpers.IsSupport(move))
            {
                score += 15f;

                // More valuable if allies are hurt
                score += CountHurtAllies(myTeam) * 10f;

                if (HasEquippedPassive(actor, "uplink") && BuffsAnAlly(move))
                    score += 12f;
            }

            // â”€â”€ Damaging moves with status riders get bonus â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
            else if (AIHelpers.IsDamaging(move))
            {
                // Base score from damage efficiency
                ChainlingInstance damageTarget = FindLeastDebuffedEnemy(enemyTeam);
                score += effectiveCost > 0
                    ? AIHelpers.EstimateDamage(actor, damageTarget, move) / effectiveCost * 2f
                    : 0f;

                // BIG bonus if the move also applies statuses
                score += move.statusEffects.Count * 20f;

                // Bonus for debuff stage changes on hit
                for (int s = 0; s < move.stageChanges.Count; s++)
                {
                    if (move.stageChanges[s].stages < 0 && !move.stageChanges[s].targetsSelf)
                        score += Math.Abs(move.stageChanges[s].stages) * 8f;
                }

                if (HasEquippedPassive(actor, "kindling"))
                    score += ExpectedKindlingChip(enemyTeam);

                // Chemistry preview for this target (0 unless AIChemistryContext is set).
                score += sa.score;
            }

            // AP efficiency penalty â€” this AI is willing to spend more AP for control
            if (effectiveCost > 0)
                score -= effectiveCost * 1f; // Mild penalty, not heavy

            if (MoveAvailability.IsBossOnly(move) && actor.currentAP >= effectiveCost)
                score += 60f;

            return score;
        }

        /// <summary>
        /// Value of 1 AP denied when the drain or Tax does not blank the foe's next hit. PROPOSAL knob,
        /// matched to the non-blanking deny value in ai_decision_quality_v3_sim's oracle.
        /// </summary>
        private const float ApCarryValue = 4f;

        /// <summary>
        /// Single-target AP moves come from <see cref="AIHelpers.GetLegalActions"/> untargeted, so the
        /// resolver would pick the first foe. Give each live foe (or partner, for gifts) its own action.
        /// </summary>
        private static List<ScoredAction> ExpandApPayloadTargets(
            ChainlingInstance actor,
            List<ScoredAction> legalActions,
            TeamState myTeam,
            TeamState enemyTeam,
            int teamIndex)
        {
            var expanded = new List<ScoredAction>(legalActions.Count);
            for (int i = 0; i < legalActions.Count; i++)
            {
                ScoredAction sa = legalActions[i];
                MoveInstance move = sa.action.actionType == CombatActionType.UseMove &&
                                    sa.action.targetSlotIndex < 0
                    ? actor.moves[sa.action.moveIndex]
                    : null;
                TeamState targetTeam = null;
                if (move != null && !AIHelpers.IsDamaging(move) && HasApPayload(move))
                {
                    if (move.targeting == MoveTargeting.SingleEnemy)
                        targetTeam = enemyTeam;
                    else if (move.targeting == MoveTargeting.SingleAlly)
                        targetTeam = myTeam;
                }

                bool added = false;
                for (int slot = 0; targetTeam?.activeIndices != null && slot < targetTeam.activeIndices.Count; slot++)
                {
                    ChainlingInstance target = targetTeam.GetActiveInSlot(slot);
                    if (target == null || !target.isAlive || target == actor)
                        continue;
                    expanded.Add(new ScoredAction(
                        CombatAction.UseMove(teamIndex, sa.action.moveIndex, targetTeam.teamIndex, slot),
                        sa.score,
                        $"{move.displayName} -> {target.displayName}"));
                    added = true;
                }

                if (!added)
                    expanded.Add(sa);
            }
            return expanded;
        }

        private static bool HasApPayload(MoveInstance move)
        {
            if (move?.utilityEffects == null)
                return false;
            for (int i = 0; i < move.utilityEffects.Count; i++)
            {
                UtilityEffectPayload effect = move.utilityEffects[i];
                if (effect == null)
                    continue;
                switch (effect.effectType)
                {
                    case UtilityEffectType.GainAP:
                    case UtilityEffectType.DrainAP:
                    case UtilityEffectType.StealAP:
                    case UtilityEffectType.TransferAP:
                    case UtilityEffectType.BankAPUntilNextTurn:
                        return true;
                    case UtilityEffectType.NextMoveAPSurcharge:
                        if (effect.targetOverride != MoveTargeting.Self)
                            return true;
                        break;
                }
            }
            return false;
        }

        /// <summary>
        /// Scores GainAP, DrainAP, StealAP, TransferAP and a foe Tax by the hit they unlock or blank.
        /// A drain or Tax that blanks the foe's cheapest ready attack is worth that foe's best hit;
        /// otherwise each AP removed is worth <see cref="ApCarryValue"/>. A drain on an empty bar and a
        /// Tax on a foe that is already Taxed are worth 0. AP gained is worth the bigger hit it makes
        /// affordable; a self gain also counts the boss-only hit it unlocks next turn
        /// (<see cref="BossMoveLookaheadValue"/>). Banking (AP Reserve) moves no AP and scores 0. The total is put on the same scale
        /// as a 2 AP hit's damage-efficiency score.
        /// </summary>
        private static bool TryScoreApPayload(
            ChainlingInstance actor,
            CombatAction action,
            MoveInstance move,
            int cost,
            TeamState myTeam,
            TeamState enemyTeam,
            out float score)
        {
            score = 0f;
            if (!HasApPayload(move))
                return false;

            var eligibility = new CombatActionEligibilityService();
            List<ChainlingInstance> foes = ResolvePayloadFoes(action, move, enemyTeam);
            int actorApAfter = Math.Max(0, actor.currentAP - cost);
            float value = 0f;
            for (int i = 0; i < move.utilityEffects.Count; i++)
            {
                UtilityEffectPayload effect = move.utilityEffects[i];
                if (effect == null)
                    continue;
                float chance = effect.chance <= 0f ? 1f : Math.Min(1f, effect.chance);
                int amount = ResolvePayloadAmount(effect);
                float weight = move.targeting == MoveTargeting.RandomEnemy && foes.Count > 0 ? 1f / foes.Count : 1f;
                switch (effect.effectType)
                {
                    case UtilityEffectType.DrainAP:
                    case UtilityEffectType.StealAP:
                        for (int f = 0; f < foes.Count; f++)
                        {
                            value += chance * weight * DenyValue(eligibility, actor, foes[f], amount, 0);
                            if (effect.effectType == UtilityEffectType.StealAP)
                            {
                                int stolen = Math.Min(amount, foes[f].currentAP);
                                value += chance * weight * UnlockValue(eligibility, actor, actorApAfter, stolen, enemyTeam);
                            }
                        }
                        break;

                    case UtilityEffectType.NextMoveAPSurcharge:
                        if (effect.targetOverride == MoveTargeting.Self)
                            break;
                        for (int f = 0; f < foes.Count; f++)
                        {
                            if (!IsTaxed(foes[f]))
                                value += chance * weight * DenyValue(eligibility, actor, foes[f], 0, amount);
                        }
                        break;

                    case UtilityEffectType.GainAP:
                    {
                        ChainlingInstance recipient = effect.targetOverride == MoveTargeting.SingleAlly
                            ? ResolvePayloadAlly(actor, action, myTeam) ?? actor
                            : actor;
                        int apBefore = recipient == actor ? actorApAfter : recipient.currentAP;
                        value += chance * UnlockValue(eligibility, recipient, apBefore, amount, enemyTeam);
                        if (recipient == actor)
                            value += chance * BossMoveLookaheadValue(eligibility, actor, actorApAfter, amount, enemyTeam);
                        break;
                    }

                    case UtilityEffectType.TransferAP:
                    {
                        ChainlingInstance recipient = ResolvePayloadAlly(actor, action, myTeam);
                        if (recipient != null)
                        {
                            int gift = CombatActionEligibilityService.ResolveGiftAmount(move, cost);
                            value += chance * UnlockValue(eligibility, recipient, recipient.currentAP, gift, enemyTeam);
                        }
                        break;
                    }
                }
            }

            score = value * 2f / Math.Max(CombatConstants.AP_PER_TURN, cost);
            return true;
        }

        private static int ResolvePayloadAmount(UtilityEffectPayload effect)
        {
            if (effect.apGain > 0)
                return effect.apGain;
            return Math.Max(0, (int)Math.Round(effect.magnitude));
        }

        private static List<ChainlingInstance> ResolvePayloadFoes(CombatAction action, MoveInstance move, TeamState enemyTeam)
        {
            var foes = new List<ChainlingInstance>();
            if (enemyTeam == null)
                return foes;
            if (move.targeting == MoveTargeting.SingleEnemy)
            {
                ChainlingInstance picked = action.targetTeamIndex == enemyTeam.teamIndex && action.targetSlotIndex >= 0
                    ? enemyTeam.GetActiveInSlot(action.targetSlotIndex)
                    : null;
                if (picked == null || !picked.isAlive)
                {
                    List<ChainlingInstance> live = enemyTeam.GetActiveChainlings();
                    picked = live.Count > 0 ? live[0] : null;
                }
                if (picked != null)
                    foes.Add(picked);
                return foes;
            }
            if (move.targeting == MoveTargeting.AllEnemies || move.targeting == MoveTargeting.RandomEnemy)
                foes.AddRange(enemyTeam.GetActiveChainlings());
            return foes;
        }

        private static ChainlingInstance ResolvePayloadAlly(ChainlingInstance actor, CombatAction action, TeamState myTeam)
        {
            if (myTeam == null)
                return null;
            if (action.targetTeamIndex == myTeam.teamIndex && action.targetSlotIndex >= 0)
            {
                ChainlingInstance picked = myTeam.GetActiveInSlot(action.targetSlotIndex);
                if (picked != null && picked.isAlive)
                    return picked;
            }
            List<ChainlingInstance> live = myTeam.GetActiveChainlings();
            for (int i = 0; i < live.Count; i++)
            {
                if (live[i] != actor)
                    return live[i];
            }
            return null;
        }

        /// <summary>
        /// A drain blanks the foe's next hit only if this actor moves first. A Tax lands on the foe's
        /// next move whenever it comes, so it blanks if the foe's AP at that move can't cover the cheapest
        /// ready attack plus the surcharge.
        /// </summary>
        private static float DenyValue(
            CombatActionEligibilityService eligibility,
            ChainlingInstance actor,
            ChainlingInstance foe,
            int drain,
            int surcharge)
        {
            if (foe == null || !foe.isAlive)
                return 0f;
            int removed = Math.Min(drain, Math.Max(0, foe.currentAP));
            if (removed <= 0 && surcharge <= 0)
                return 0f;

            int cheapest = CheapestReadyAttackCost(eligibility, foe);
            if (cheapest < 0)
                return (removed + surcharge) * ApCarryValue;

            bool actsFirst = actor.GetEffectiveStat(CoreStat.Speed) > foe.GetEffectiveStat(CoreStat.Speed);
            bool blanks;
            if (surcharge > 0)
            {
                int apAtNextMove = actsFirst
                    ? foe.currentAP
                    : Math.Max(0, foe.currentAP - cheapest) + CombatConstants.AP_PER_TURN;
                blanks = apAtNextMove < cheapest + surcharge;
            }
            else
            {
                blanks = actsFirst && foe.currentAP - removed < cheapest;
            }

            return blanks
                ? BestAffordableHit(eligibility, foe, foe.currentAP, actor)
                : (removed + surcharge) * ApCarryValue;
        }

        /// <summary>The bigger hit an AP gain makes affordable on the recipient's next move.</summary>
        private static float UnlockValue(
            CombatActionEligibilityService eligibility,
            ChainlingInstance recipient,
            int apBefore,
            int gain,
            TeamState enemyTeam)
        {
            if (recipient == null || !recipient.isAlive)
                return 0f;
            int gained = Math.Min(gain, CombatConstants.AP_CAP - apBefore);
            if (gained <= 0)
                return 0f;
            List<ChainlingInstance> foes = enemyTeam != null ? enemyTeam.GetActiveChainlings() : null;
            ChainlingInstance target = foes != null && foes.Count > 0 ? foes[0] : null;
            return Math.Max(0f,
                BestAffordableHit(eligibility, recipient, apBefore + gained, target) -
                BestAffordableHit(eligibility, recipient, apBefore, target));
        }

        /// <summary>
        /// A self AP gain is spent next turn, after regen. It is worth the boss-only hit it makes affordable
        /// then that regen alone would not, less the best hit affordable without the gain. PROPOSAL: restores
        /// the boss save-up ramp (Cofi's Bean Sip into Grind Tax) that WP0a and WP7 scoring had dropped.
        /// </summary>
        private static float BossMoveLookaheadValue(
            CombatActionEligibilityService eligibility,
            ChainlingInstance actor,
            int apAfter,
            int gain,
            TeamState enemyTeam)
        {
            if (actor?.moves == null || !actor.isAlive)
                return 0f;
            int gained = Math.Min(gain, CombatConstants.AP_CAP - apAfter);
            if (gained <= 0)
                return 0f;
            int nextWithout = Math.Min(CombatConstants.AP_CAP, apAfter + CombatConstants.AP_PER_TURN);
            int nextWith = Math.Min(CombatConstants.AP_CAP, apAfter + gained + CombatConstants.AP_PER_TURN);
            List<ChainlingInstance> foes = enemyTeam != null ? enemyTeam.GetActiveChainlings() : null;
            ChainlingInstance target = foes != null && foes.Count > 0 ? foes[0] : null;

            float best = 0f;
            for (int i = 0; i < actor.moves.Count; i++)
            {
                MoveInstance move = actor.moves[i];
                if (move == null || !MoveAvailability.IsBossOnly(move) || !AIHelpers.IsDamaging(move) ||
                    CombatActionEligibilityService.IsMoveRecharging(actor, move))
                    continue;
                int cost = eligibility.GetEffectiveApCost(actor, move);
                if (cost <= apAfter + gained || cost <= nextWithout || cost > nextWith)
                    continue;
                best = Math.Max(best, AIHelpers.EstimateDamage(actor, target, move));
            }
            if (best <= 0f)
                return 0f;
            return Math.Max(0f, best - BestAffordableHit(eligibility, actor, nextWithout, target));
        }

        private static int CountHurtAllies(TeamState team)
        {
            int hurt = 0;
            List<ChainlingInstance> actives = team != null ? team.GetActiveChainlings() : null;
            for (int a = 0; actives != null && a < actives.Count; a++)
            {
                float hpFrac = (float)actives[a].currentHP / Math.Max(1, actives[a].EffectiveMaxHP);
                if (hpFrac < 0.5f)
                    hurt++;
            }
            return hurt;
        }

        private static float BestAffordableHit(
            CombatActionEligibilityService eligibility,
            ChainlingInstance attacker,
            int ap,
            ChainlingInstance target)
        {
            float best = 0f;
            for (int i = 0; attacker?.moves != null && i < attacker.moves.Count; i++)
            {
                MoveInstance move = attacker.moves[i];
                if (move == null || !AIHelpers.IsDamaging(move) ||
                    CombatActionEligibilityService.IsMoveRecharging(attacker, move) ||
                    eligibility.GetEffectiveApCost(attacker, move) > ap)
                    continue;
                best = Math.Max(best, AIHelpers.EstimateDamage(attacker, target, move));
            }
            return best;
        }

        private static int CheapestReadyAttackCost(CombatActionEligibilityService eligibility, ChainlingInstance attacker)
        {
            int cheapest = -1;
            for (int i = 0; attacker?.moves != null && i < attacker.moves.Count; i++)
            {
                MoveInstance move = attacker.moves[i];
                if (move == null || !AIHelpers.IsDamaging(move) ||
                    CombatActionEligibilityService.IsMoveRecharging(attacker, move))
                    continue;
                int cost = eligibility.GetEffectiveApCost(attacker, move);
                cheapest = cheapest < 0 ? cost : Math.Min(cheapest, cost);
            }
            return cheapest;
        }

        private static bool IsTaxed(ChainlingInstance chainling)
        {
            return chainling != null &&
                   (chainling.nextMoveApSurcharge > 0 || HasStatus(chainling, StatusId.Taxed));
        }

        private static int ResolveScoringCost(ChainlingInstance actor, MoveInstance move)
        {
            if (move == null)
                return 0;
            if (move.tags != null)
            {
                for (int i = 0; i < move.tags.Count; i++)
                {
                    if (string.Equals(move.tags[i], "SpendRemainingAp", StringComparison.OrdinalIgnoreCase))
                        return Math.Max(0, actor != null ? actor.currentAP : move.apCost);
                }
            }
            int cost = new CombatActionEligibilityService().GetEffectiveApCost(actor, move);
            if (move.utilityEffects != null)
            {
                for (int i = 0; i < move.utilityEffects.Count; i++)
                {
                    UtilityEffectPayload effect = move.utilityEffects[i];
                    if (effect == null || effect.effectType != UtilityEffectType.NextMoveAPSurcharge ||
                        effect.targetOverride != MoveTargeting.Self)
                        continue;
                    float chance = effect.chance <= 0f ? 1f : Math.Min(1f, effect.chance);
                    cost += Math.Max(0, (int)Math.Ceiling(effect.magnitude * chance));
                }
            }
            return cost;
        }

        private static bool HasEquippedPassive(ChainlingInstance chainling, string definitionId)
        {
            if (chainling?.moves == null)
                return false;
            for (int i = 0; i < chainling.moves.Count; i++)
            {
                MoveInstance move = chainling.moves[i];
                if (move != null &&
                    move.category == MoveCategory.Passive &&
                    string.Equals(move.definitionId, definitionId, StringComparison.OrdinalIgnoreCase))
                    return true;
            }
            return false;
        }

        private static bool BuffsAnAlly(MoveInstance move)
        {
            if (move == null)
                return false;
            if (move.targeting == MoveTargeting.SingleAlly || move.targeting == MoveTargeting.AllAllies)
                return true;
            if (move.utilityEffects != null)
            {
                for (int i = 0; i < move.utilityEffects.Count; i++)
                {
                    UtilityEffectType type = move.utilityEffects[i].effectType;
                    if (type == UtilityEffectType.ExtendBuff || type == UtilityEffectType.RaiseLowestStage)
                        return true;
                }
            }
            return false;
        }

        private static float ExpectedKindlingChip(TeamState enemyTeam)
        {
            if (enemyTeam == null)
                return 0f;
            var foes = enemyTeam.GetActiveChainlings();
            for (int i = 0; i < foes.Count; i++)
            {
                ChainlingInstance foe = foes[i];
                if (foe == null || !foe.isAlive || HasStatus(foe, StatusId.Kindled))
                    continue;
                return Math.Max(1f, foe.EffectiveMaxHP * 0.06f);
            }
            return 0f;
        }

        private static bool HasStatus(ChainlingInstance chainling, StatusId statusId)
        {
            if (chainling?.statuses == null)
                return false;
            for (int i = 0; i < chainling.statuses.Count; i++)
            {
                if (chainling.statuses[i] != null &&
                    chainling.statuses[i].statusId == statusId &&
                    !chainling.statuses[i].IsExpired)
                    return true;
            }
            return false;
        }

        /// <summary>Find the active enemy with the fewest debuff statuses (to spread control).</summary>
        private ChainlingInstance FindLeastDebuffedEnemy(TeamState enemyTeam)
        {
            var targets = enemyTeam.GetActiveChainlings();
            if (targets.Count == 0) return null;
            if (targets.Count == 1) return targets[0];

            int minDebuffs = int.MaxValue;
            ChainlingInstance best = targets[0];

            for (int i = 0; i < targets.Count; i++)
            {
                int debuffCount = 0;
                for (int s = 0; s < targets[i].statuses.Count; s++)
                {
                    // Count non-buff statuses as debuffs
                    if (targets[i].statuses[s].origin == StatusOrigin.General ||
                        targets[i].statuses[s].origin == StatusOrigin.ChemistryOnly)
                        debuffCount++;
                }

                if (debuffCount < minDebuffs)
                {
                    minDebuffs = debuffCount;
                    best = targets[i];
                }
            }

            return best;
        }
    }
}
