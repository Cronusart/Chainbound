using System;
using System.Collections.Generic;
using UnityEngine;

namespace Chainbound.Combat
{
    public enum ChemistryRecipient
    {
        Defender = 0,
        Attacker = 1,
        /// <summary>The attacker's living active partner, or the attacker when it has none (Node's Synced).</summary>
        AttackerAlly = 2,
    }

    /// <summary>
    /// Which chart the chemistry resolver reads. Legacy is the authored 57-cell asset.
    /// Signature keeps the asset's advantage graph and reads outputs from <see cref="SignatureChemistryRules"/>.
    /// </summary>
    public enum ChemistryOutputMode
    {
        Legacy = 0,
        Signature = 1,
    }

    /// <summary>Why a cell's output differs from the attacker's signature. Drives the preview badge.</summary>
    public enum ChemistryRuleException
    {
        None = 0,
        /// <summary>Any advantage hit on Forked applies Anchored (D2).</summary>
        ForkedAnchor = 1,
        /// <summary>A kept anti-wall output into Block or Staked.</summary>
        WallBreaker = 2,
        /// <summary>The cell keeps its advantage but applies nothing (Backlash).</summary>
        Retired = 3,
    }

    public enum ChemistryRelation
    {
        Resisted = -1,
        Neutral = 0,
        Advantage = 1,
    }

    public enum ChemistryStatusFamily
    {
        None,
        Liquidity,
        Volatility,
        Latency,
        Structure,
        Exposure,
        Sustain,
        Cleanse,
        Contagion,
        Coatings,
        Setup,
    }

    public enum ChemistryStatusPolarity
    {
        Neutral,
        Beneficial,
        Harmful,
        Hybrid,
    }

    /// <summary>
    /// Authoritative chemistry family and recipient rules shared by runtime,
    /// import validation, and presentation.
    /// </summary>
    public static class ChemistryStatusRules
    {
        public static ChemistryStatusFamily GetFamily(StatusId statusId)
        {
            switch (statusId)
            {
                case StatusId.Pumped:
                case StatusId.Drained:
                case StatusId.LiquidityPump:
                case StatusId.Taxed:
                case StatusId.Discount:
                    return ChemistryStatusFamily.Liquidity;

                case StatusId.Rugged:
                case StatusId.FOMO:
                case StatusId.GasSpike:
                    return ChemistryStatusFamily.Volatility;

                case StatusId.Jammed:
                case StatusId.Halted:
                case StatusId.Slowed:
                case StatusId.Offline:
                case StatusId.Isolated:
                    return ChemistryStatusFamily.Latency;

                case StatusId.Firewall:
                case StatusId.Firewalled:
                case StatusId.Shattered:
                case StatusId.Corroded:
                case StatusId.Dusted:
                case StatusId.Reinforced:
                case StatusId.Anchored:
                    return ChemistryStatusFamily.Structure;

                case StatusId.BacklashType:
                case StatusId.Leaked:
                case StatusId.Kindled:
                case StatusId.Exposed:
                    return ChemistryStatusFamily.Exposure;

                case StatusId.Siphoned:
                case StatusId.Drip:
                    return ChemistryStatusFamily.Sustain;

                case StatusId.Defueled:
                    return ChemistryStatusFamily.Cleanse;

                case StatusId.CascadeFailure:
                case StatusId.Splinter:
                case StatusId.Broadcast:
                    return ChemistryStatusFamily.Contagion;

                case StatusId.TypeCoating:
                case StatusId.HypedTypeCoating:
                    return ChemistryStatusFamily.Coatings;

                case StatusId.Amplified:
                case StatusId.Bridged:
                case StatusId.Narrowcast:
                    return ChemistryStatusFamily.Setup;

                default:
                    return ChemistryStatusFamily.None;
            }
        }

        public static ChemistryStatusPolarity GetPolarity(StatusId statusId)
        {
            switch (statusId)
            {
                case StatusId.Pumped:
                case StatusId.Firewall:
                case StatusId.Reinforced:
                case StatusId.Siphoned:
                case StatusId.Drip:
                case StatusId.Splinter:
                case StatusId.Amplified:
                case StatusId.Defueled:
                case StatusId.Discount:
                    return ChemistryStatusPolarity.Beneficial;

                case StatusId.FOMO:
                    return ChemistryStatusPolarity.Hybrid;

                case StatusId.Drained:
                case StatusId.Rugged:
                case StatusId.Jammed:
                case StatusId.Slowed:
                case StatusId.Isolated:
                case StatusId.Shattered:
                case StatusId.Corroded:
                case StatusId.Dusted:
                case StatusId.Anchored:
                case StatusId.BacklashType:
                case StatusId.Leaked:
                case StatusId.Kindled:
                case StatusId.CascadeFailure:
                case StatusId.Exposed:
                case StatusId.Taxed:
                    return ChemistryStatusPolarity.Harmful;

                default:
                    return ChemistryStatusPolarity.Neutral;
            }
        }

        public static bool IsCoreFamily(ChemistryStatusFamily family)
        {
            return family >= ChemistryStatusFamily.Liquidity &&
                   family <= ChemistryStatusFamily.Contagion;
        }

        public static bool IsRecipientValid(StatusId statusId, ChemistryRecipient recipient)
        {
            ChemistryStatusPolarity polarity = GetPolarity(statusId);
            if (polarity == ChemistryStatusPolarity.Beneficial)
                return IsAttackerSideRecipient(recipient);
            if (polarity == ChemistryStatusPolarity.Hybrid)
                return recipient == ChemistryRecipient.Attacker;
            if (polarity == ChemistryStatusPolarity.Harmful)
                return recipient == ChemistryRecipient.Defender;
            return false;
        }

        /// <summary>Attacker and AttackerAlly both land on the attacker's team and share its reaction cap.</summary>
        public static bool IsAttackerSideRecipient(ChemistryRecipient recipient)
        {
            return recipient == ChemistryRecipient.Attacker || recipient == ChemistryRecipient.AttackerAlly;
        }
    }

    /// <summary>
    /// Signature chart (V3 §4, Cronus decisions D1-D17). The authored matrix still decides
    /// whether a hit is Advantage; this table decides what that hit applies.
    /// Precedence: Forked rule, then wall-breaker, then the attacker's signature.
    /// </summary>
    public static class SignatureChemistryRules
    {
        /// <summary>
        /// Output for an advantage cell under Signature mode. Returns false for Meme and
        /// unknown types, which have no chemistry.
        /// </summary>
        public static bool TryGetOutput(
            ChainlingType attacker,
            ChainlingType defender,
            out ChemistryOutput output,
            out ChemistryRuleException exception)
        {
            exception = ChemistryRuleException.None;
            if (defender == ChainlingType.Forked)
            {
                exception = ChemistryRuleException.ForkedAnchor;
                output = Output(StatusId.Anchored, ChemistryRecipient.Defender, 1);
                return true;
            }

            if (TryGetWallBreaker(attacker, defender, out output))
            {
                exception = ChemistryRuleException.WallBreaker;
                return true;
            }

            return TryGetSignature(attacker, out output);
        }

        public static bool TryGetSignature(ChainlingType attacker, out ChemistryOutput output)
        {
            switch (attacker)
            {
                case ChainlingType.Node: output = Output(StatusId.Pumped, ChemistryRecipient.AttackerAlly, 1); return true;
                case ChainlingType.Gas: output = Output(StatusId.Taxed, ChemistryRecipient.Defender, 1); return true;
                case ChainlingType.Block: output = Output(StatusId.Anchored, ChemistryRecipient.Defender, 1); return true;
                case ChainlingType.Encrypted: output = Output(StatusId.Jammed, ChemistryRecipient.Defender, 1); return true;
                case ChainlingType.Burned: output = Output(StatusId.Rugged, ChemistryRecipient.Defender, 2); return true;
                case ChainlingType.Frozen: output = Output(StatusId.Slowed, ChemistryRecipient.Defender, 1); return true;
                case ChainlingType.Forked: output = Output(StatusId.Splinter, ChemistryRecipient.Attacker, 1); return true;
                case ChainlingType.Mined: output = Output(StatusId.Pumped, ChemistryRecipient.Attacker, 1); return true;
                case ChainlingType.Staked: output = Output(StatusId.Drip, ChemistryRecipient.Attacker, 2); return true;
                case ChainlingType.Compressed: output = Output(StatusId.Discount, ChemistryRecipient.Attacker, 1); return true;
                case ChainlingType.Bot: output = Output(StatusId.Drained, ChemistryRecipient.Defender, 1); return true;
                case ChainlingType.Glitched: output = Output(StatusId.Exposed, ChemistryRecipient.Defender, 1); return true;
                case ChainlingType.Shard: output = Output(StatusId.Shattered, ChemistryRecipient.Defender, 1); return true;
                default:
                    output = default;
                    return false;
            }
        }

        private static bool TryGetWallBreaker(ChainlingType attacker, ChainlingType defender, out ChemistryOutput output)
        {
            if (defender == ChainlingType.Staked && (attacker == ChainlingType.Gas || attacker == ChainlingType.Burned))
            {
                output = Output(StatusId.Isolated, ChemistryRecipient.Defender, 1);
                return true;
            }

            if (defender == ChainlingType.Block && attacker == ChainlingType.Mined)
            {
                output = Output(StatusId.Shattered, ChemistryRecipient.Defender, 1);
                return true;
            }

            if (defender == ChainlingType.Block && attacker == ChainlingType.Glitched)
            {
                output = Output(StatusId.CascadeFailure, ChemistryRecipient.Defender, 0);
                return true;
            }

            output = default;
            return false;
        }

        private static ChemistryOutput Output(StatusId id, ChemistryRecipient recipient, int duration)
        {
            return new ChemistryOutput
            {
                statusId = id,
                recipient = recipient,
                parameterType = ChainlingType.None,
                durationOverride = duration,
            };
        }
    }

    /// <summary>
    /// ScriptableObject holding the type chemistry reaction matrix.
    /// Each attacker/defender cell has exactly one stackless chemistry output.
    /// </summary>
    [CreateAssetMenu(fileName = "TypeChemistryMatrix", menuName = "Chainbound/Combat/Types/Type Chemistry Matrix")]
    public class TypeChemistryMatrixSO : ScriptableObject
    {
        [Tooltip("All chemistry reactions. Keyed by attacker type row, defender type column.")]
        public List<ChemistryReaction> reactions = new List<ChemistryReaction>();

        public bool TryGetReaction(ChainlingType attacker, ChainlingType defender, out ChemistryOutput output)
        {
            for (int i = 0; i < reactions.Count; i++)
            {
                if (reactions[i].attackerType == attacker && reactions[i].defenderType == defender)
                {
                    output = reactions[i].output;
                    return output.statusId != StatusId.None;
                }
            }

            output = default;
            return false;
        }

        /// <summary>
        /// Mode-aware lookup. Returns true when the attacker has an advantage cell into the defender
        /// (the relation never changes between modes). <paramref name="output"/> is what the hit applies;
        /// a Retired cell returns true with <see cref="ChemistryRuleException.Retired"/> and applies nothing.
        /// </summary>
        public bool TryGetReaction(
            ChainlingType attacker,
            ChainlingType defender,
            ChemistryOutputMode mode,
            out ChemistryOutput output,
            out ChemistryRuleException exception)
        {
            exception = ChemistryRuleException.None;
            if (!TryGetReaction(attacker, defender, out ChemistryOutput legacy))
            {
                output = default;
                return false;
            }

            if (mode == ChemistryOutputMode.Signature &&
                SignatureChemistryRules.TryGetOutput(attacker, defender, out output, out exception))
                return true;

            output = legacy;
            if (legacy.statusId == StatusId.BacklashType)
                exception = ChemistryRuleException.Retired;
            return true;
        }
    }

    [Serializable]
    public class ChemistryReaction
    {
        public ChainlingType attackerType;
        public ChainlingType defenderType;
        public ChemistryOutput output;
    }

    [Serializable]
    public struct ChemistryOutput
    {
        public StatusId statusId;

        [Tooltip("Who receives the reaction. Positive and hybrid effects target the attacker; harmful effects target the defender.")]
        public ChemistryRecipient recipient;

        [Tooltip("For parameterized statuses like TypeCoating and BacklashType.")]
        public ChainlingType parameterType;

        [Tooltip("Turns (or end-step ticks) this output lasts. 0 uses the status catalog default.")]
        public int durationOverride;
    }
}
