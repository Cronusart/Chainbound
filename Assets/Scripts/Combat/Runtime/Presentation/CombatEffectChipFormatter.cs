using System;
using System.Collections.Generic;
using System.Text;

namespace Chainbound.Combat
{
    public enum CombatEffectChipKind
    {
        Shield,
        Primed,
        Stat,
        Keyword,
    }

    /// <summary>Colour role from the Effects v2 colour language (V3 §3).</summary>
    public enum CombatEffectChipTone
    {
        Shield,
        PrimedOwn,
        PrimedFoe,
        StatUp,
        StatDown,
        Ailment,
        Boon,
        Gate,
        Ap,
    }

    public struct CombatEffectChip
    {
        public CombatEffectChipKind kind;
        public CombatEffectChipTone tone;
        public string text;
        /// <summary>Turns left, or 0 for a next-action chip or a permanent stage.</summary>
        public int turns;
        /// <summary>Good for the holder: drawn as an up arrow. False draws a down arrow.</summary>
        public bool positive;
        /// <summary>Type that caused it, for the arrow tint. None falls back to the tone colour.</summary>
        public ChainlingType sourceType;
        /// <summary>Plain rule shown beside the arrow in the details view. May be empty.</summary>
        public string rule;
        /// <summary>Spent by the holder's next move instead of a turn clock.</summary>
        public bool nextAction;

        public string Label => turns > 0 ? $"{text} · {turns}T" : text;
    }

    /// <summary>
    /// One formatter for the Effects v2 umbrella: HUD chips, float bodies, and the target preview pill.
    /// Statuses that are only a stat bundle never get their own chip; their stages show as stat chips.
    /// </summary>
    public static class CombatEffectChipFormatter
    {
        public const int DefaultMaxChips = 5;

        private static readonly CombatStageStat[] StageOrder =
        {
            CombatStageStat.MeleeAtk,
            CombatStageStat.RangedAtk,
            CombatStageStat.MeleeDef,
            CombatStageStat.RangedDef,
            CombatStageStat.Speed,
            CombatStageStat.Accuracy,
            CombatStageStat.Evasion,
            CombatStageStat.CritRate,
        };

        public static ChemistryOutputMode CurrentMode
        {
            get
            {
                CombatResolverConfigSO config = BalanceConfigRuntime.ResolverConfig;
                return config != null ? config.chemistryOutputMode : ChemistryOutputMode.Legacy;
            }
        }

        public static List<CombatEffectChip> BuildChips(ChainlingInstance chainling, ChemistryOutputMode mode)
        {
            var chips = new List<CombatEffectChip>(8);
            if (chainling == null)
                return chips;

            AddShieldChips(chainling, chips);
            AddPrimedChips(chainling, mode, chips);
            AddKeywordChips(chainling, mode, chips);
            if (chainling.HasChainPrime)
            {
                chips.Add(new CombatEffectChip
                {
                    kind = CombatEffectChipKind.Keyword,
                    tone = CombatEffectChipTone.Ap,
                    text = $"PRIMED {chainling.chainPrimeType.ToString().ToUpperInvariant()}",
                    positive = true,
                    sourceType = chainling.chainPrimeType,
                    rule = "A DIFFERENT TYPE HIT SURGES +1 AP",
                });
            }
            AddStatChips(chainling, chips);
            return chips;
        }

        /// <summary>TMP rich-text row for the HUD card. Extra chips collapse into "+N".</summary>
        public static string FormatRichRow(ChainlingInstance chainling, ChemistryOutputMode mode, int maxChips = DefaultMaxChips)
        {
            List<CombatEffectChip> chips = BuildChips(chainling, mode);
            if (chips.Count == 0)
                return string.Empty;

            var sb = new StringBuilder(160);
            int shown = Math.Min(chips.Count, Math.Max(1, maxChips));
            for (int i = 0; i < shown; i++)
            {
                if (i > 0)
                    sb.Append("  ");
                // <nobr> keeps a chip and its turn count on one line; wraps fall between chips.
                sb.Append("<nobr>");
                AppendColored(sb, chips[i].Label, chips[i].tone);
                sb.Append("</nobr>");
            }

            if (chips.Count > shown)
                sb.Append("  +").Append(chips.Count - shown);
            return sb.ToString();
        }

        public static string FormatPlainRow(ChainlingInstance chainling, ChemistryOutputMode mode)
        {
            List<CombatEffectChip> chips = BuildChips(chainling, mode);
            var parts = new string[chips.Count];
            for (int i = 0; i < chips.Count; i++)
                parts[i] = chips[i].Label;
            return string.Join("  ", parts);
        }

        /// <summary>
        /// Target preview pill: damage factor, then what the reaction does and who gets it.
        /// Example: "x1.2 · DRAINED · 1T", "x1.2 · ALLY CHARGED +1 AP", "x0.8 RESISTED".
        /// </summary>
        public static string FormatPreviewPill(ChemistryPreviewResult preview, bool richText = true)
        {
            string pill = FormatPreviewPillCore(preview, richText);
            return preview.wouldSurge ? pill + Wrap(" · SURGE +1 AP", CombatEffectChipTone.Ap, richText) : pill;
        }

        private static string FormatPreviewPillCore(ChemistryPreviewResult preview, bool richText)
        {
            string factor = $"x{preview.damageMultiplier:0.0#}";
            if (preview.relation == ChemistryRelation.Resisted)
                return Wrap($"{factor} RESISTED", CombatEffectChipTone.Gate, richText, dim: true);
            if (preview.relation != ChemistryRelation.Advantage || !preview.hasReaction)
                return Wrap(factor, preview.relation == ChemistryRelation.Advantage ? CombatEffectChipTone.Boon : CombatEffectChipTone.Gate, richText, dim: preview.relation != ChemistryRelation.Advantage);

            string effect = DescribeStatus(preview.statusId, preview.mode, includeNumbers: true);
            string who = preview.recipientKind == ChemistryRecipient.AttackerAlly
                ? "ALLY "
                : preview.recipientKind == ChemistryRecipient.Attacker ? "YOU " : string.Empty;
            string text = $"{factor} · {who}{effect}";
            if (preview.duration > 0 && !StatusInstance.IsNextActionStatus(preview.statusId) &&
                preview.statusId != StatusId.CascadeFailure && preview.statusId != StatusId.Shattered)
                text += $" · {preview.duration}T";

            if (preview.exception == ChemistryRuleException.ForkedAnchor)
                text += " (PINS FORKED)";
            else if (preview.exception == ChemistryRuleException.WallBreaker)
                text += " (WALL BREAK)";

            switch (preview.blockedReason)
            {
                case ChemistryPreviewBlock.Sealed:
                    return Wrap($"{factor} · SEALED: {effect} FAILS", CombatEffectChipTone.Gate, richText);
                case ChemistryPreviewBlock.Locked:
                    return Wrap($"{factor} · LOCKED: {effect} FAILS", CombatEffectChipTone.Gate, richText);
                case ChemistryPreviewBlock.AlreadyTaxed:
                    return Wrap($"{factor} · ALREADY TAXED", CombatEffectChipTone.Gate, richText);
            }

            CombatEffectChipTone tone = ChemistryStatusRules.IsAttackerSideRecipient(preview.recipientKind)
                ? CombatEffectChipTone.Boon
                : CombatEffectChipTone.Ailment;
            return Wrap(text, tone, richText);
        }

        /// <summary>
        /// Plain rule for a status: the body of float text and tooltips. Every live status has one.
        /// </summary>
        public static string GetPlainRule(StatusId statusId, ChemistryOutputMode mode)
        {
            bool signature = mode == ChemistryOutputMode.Signature;
            switch (statusId)
            {
                case StatusId.Pumped: return signature ? "+1 AP AT END STEP" : "+1 AP EACH END STEP";
                case StatusId.Yield: return "+1 AP EACH END STEP";
                case StatusId.Drained:
                case StatusId.MEVExtracted: return signature ? "NEXT REGEN +1" : "-1 AP EACH END STEP";
                case StatusId.ThreadLock: return "NO AP GAIN";
                case StatusId.Rugged: return signature ? "BURN 6%, RE-HIT 12%" : "ESCALATING BURN";
                case StatusId.Kindled: return "6% BURN";
                case StatusId.FOMO: return "M.ATK +1, SELF BURN";
                case StatusId.Leaked: return "LEAK 10% ON ACTION";
                case StatusId.Defueled: return "CLEANED ONE REACTION";
                case StatusId.Jammed: return "ACC -1";
                case StatusId.Siphoned: return "HEAL 25% OF DMG DEALT";
                case StatusId.Anchored: return "NEXT HIT SINGLE-TARGET";
                case StatusId.Dusted: return "SPD -3, EVA -3";
                case StatusId.Corroded: return "DEF -1 EACH END STEP";
                case StatusId.Reinforced: return "DEF +3";
                case StatusId.CascadeFailure: return "3 = 25% MAXHP";
                case StatusId.Isolated: return "NO ALLY SUPPORT";
                case StatusId.Firewall: return "PROJECTILE -30%";
                case StatusId.Slowed: return "SPD -2";
                case StatusId.Shattered: return "8% HP CHIP, M.DEF -1";
                case StatusId.Drip: return "REGEN 6%";
                case StatusId.Splinter: return signature ? "FOCUS +15% ON SPREAD" : "65% SPREAD / +15% SOLO";
                case StatusId.Exposed:
                case StatusId.ExploitMark: return "+15% DMG TAKEN";
                case StatusId.Taxed: return "NEXT MOVE +1 AP";
                case StatusId.Discount: return "NEXT MOVE -1 AP";
                case StatusId.Amplified: return "NEXT MOVE x2";
                case StatusId.Rekt: return "MAY LOSE ACTION";
                case StatusId.Offline: return "ASLEEP";
                case StatusId.GlitchedMind: return "MAY MIS-ACT";
                case StatusId.FUD: return "M.ATK, M.DEF, SPD -1";
                case StatusId.HODLed: return "M.DEF +1 EACH END STEP";
                case StatusId.FiftyOnePercentAttacked: return "SPD -1";
                case StatusId.BotSwarm: return "M.ATK -1, M.DEF -1";
                case StatusId.ShardPartition: return "SPD +1";
                case StatusId.EncryptedSeal: return "DEBUFFS FAIL";
                case StatusId.BurnedTokens: return "M.ATK -1";
                case StatusId.FrozenAssets: return "CANNOT SWITCH";
                case StatusId.GasSpike: return "M.ATK +2, M.DEF -2";
                case StatusId.Broadcast: return "NEXT HIT SPREADS";
                case StatusId.Immovable: return "M.DEF +2";
                case StatusId.Staggered: return "NEXT MOVE -10%";
                case StatusId.Surging: return "NEXT MOVE +25%";
                case StatusId.DamageIntercept: return "GUARDS ALLY";
                case StatusId.SearField: return "M.ATK -1";
                case StatusId.CipherLocked: return "NO BUFFS";
                case StatusId.CompressedData: return "EVA +2, SPD -1";
                default: return string.Empty;
            }
        }

        /// <summary>Statuses whose whole effect is a stage bundle: drawn as stat chips, never as words.</summary>
        public static bool IsStatBundleStatus(StatusId statusId)
        {
            switch (statusId)
            {
                case StatusId.SearField:
                case StatusId.FUD:
                case StatusId.BotSwarm:
                case StatusId.GasSpike:
                case StatusId.Immovable:
                case StatusId.HODLed:
                case StatusId.ShardPartition:
                case StatusId.Jammed:
                case StatusId.Dusted:
                case StatusId.Slowed:
                case StatusId.Corroded:
                case StatusId.Shattered:
                case StatusId.FiftyOnePercentAttacked:
                case StatusId.BurnedTokens:
                case StatusId.Reinforced:
                case StatusId.CompressedData:
                case StatusId.DustStorm:
                case StatusId.MemeSurge:
                    return true;
                default:
                    return false;
            }
        }

        private static void AddShieldChips(ChainlingInstance chainling, List<CombatEffectChip> chips)
        {
            if (chainling.mitigationSources != null)
            {
                for (int i = chainling.mitigationSources.Count - 1; i >= 0; i--)
                {
                    MitigationSource source = chainling.mitigationSources[i];
                    if (source == null || source.blockKind == BlockKind.None ||
                        source.turnsRemaining <= 0 || source.hitsRemaining == 0)
                        continue;
                    int percent = Math.Max(0, (int)Math.Round(source.mitigation * 100f));
                    int hits = Math.Max(1, source.hitsRemaining);
                    chips.Add(new CombatEffectChip
                    {
                        kind = CombatEffectChipKind.Shield,
                        tone = CombatEffectChipTone.Shield,
                        text = $"{source.blockKind.ToString().ToUpperInvariant()} {percent}% · {hits}H",
                        turns = Math.Max(1, source.turnsRemaining),
                        positive = true,
                        rule = $"BLOCKS {percent}% FOR {hits} HIT{(hits == 1 ? string.Empty : "S")}",
                    });
                    break;
                }
            }

            for (int i = 0; chainling.statuses != null && i < chainling.statuses.Count; i++)
            {
                StatusInstance status = chainling.statuses[i];
                if (status == null || status.IsExpired)
                    continue;
                if (status.statusId == StatusId.Firewall)
                    chips.Add(new CombatEffectChip { kind = CombatEffectChipKind.Shield, tone = CombatEffectChipTone.Shield, text = "FIREWALL 30%", turns = status.turnsRemaining, positive = true, sourceType = status.sourceType, rule = GetPlainRule(status.statusId, ChemistryOutputMode.Legacy) });
                else if (status.statusId == StatusId.DamageIntercept)
                    chips.Add(new CombatEffectChip { kind = CombatEffectChipKind.Shield, tone = CombatEffectChipTone.Shield, text = "GUARDING", positive = true, sourceType = status.sourceType, rule = GetPlainRule(status.statusId, ChemistryOutputMode.Legacy) });
            }
        }

        private static void AddPrimedChips(ChainlingInstance chainling, ChemistryOutputMode mode, List<CombatEffectChip> chips)
        {
            if (chainling.nextMoveApSurcharge > 0)
            {
                chips.Add(new CombatEffectChip
                {
                    kind = CombatEffectChipKind.Primed,
                    tone = CombatEffectChipTone.PrimedFoe,
                    text = $"TAXED +{chainling.nextMoveApSurcharge} AP",
                    sourceType = FindStatusSourceType(chainling, StatusId.Taxed),
                    rule = $"NEXT MOVE COSTS +{chainling.nextMoveApSurcharge} AP",
                    nextAction = true,
                });
            }

            if (chainling.nextMoveApDiscount > 0)
            {
                chips.Add(new CombatEffectChip
                {
                    kind = CombatEffectChipKind.Primed,
                    tone = CombatEffectChipTone.PrimedOwn,
                    text = $"DISCOUNT -{chainling.nextMoveApDiscount} AP",
                    positive = true,
                    sourceType = FindStatusSourceType(chainling, StatusId.Discount),
                    rule = $"NEXT MOVE COSTS -{chainling.nextMoveApDiscount} AP",
                    nextAction = true,
                });
            }

            for (int i = 0; chainling.statuses != null && i < chainling.statuses.Count; i++)
            {
                StatusInstance status = chainling.statuses[i];
                if (status == null || status.IsExpired)
                    continue;

                string text;
                CombatEffectChipTone tone = CombatEffectChipTone.PrimedOwn;
                switch (status.statusId)
                {
                    case StatusId.Surging: text = "PRIMED +25%"; break;
                    case StatusId.Amplified: text = "PRIMED x2"; break;
                    case StatusId.Staggered: text = "PRIMED -10%"; tone = CombatEffectChipTone.PrimedFoe; break;
                    case StatusId.Broadcast: text = "SPREAD"; break;
                    case StatusId.Splinter: text = mode == ChemistryOutputMode.Signature ? "FOCUS +15%" : "SPREAD"; break;
                    case StatusId.Anchored: text = "ANCHORED"; tone = CombatEffectChipTone.PrimedFoe; break;
                    default: continue;
                }

                chips.Add(new CombatEffectChip
                {
                    kind = CombatEffectChipKind.Primed,
                    tone = tone,
                    text = text,
                    positive = tone != CombatEffectChipTone.PrimedFoe,
                    sourceType = status.sourceType,
                    rule = GetPlainRule(status.statusId, mode),
                    nextAction = true,
                });
            }
        }

        private static void AddKeywordChips(ChainlingInstance chainling, ChemistryOutputMode mode, List<CombatEffectChip> chips)
        {
            for (int i = 0; chainling.statuses != null && i < chainling.statuses.Count; i++)
            {
                StatusInstance status = chainling.statuses[i];
                if (status == null || status.IsExpired || IsStatBundleStatus(status.statusId))
                    continue;
                if (!TryGetKeyword(status, mode, out string word, out CombatEffectChipTone tone))
                    continue;

                bool duplicate = false;
                for (int c = 0; c < chips.Count; c++)
                {
                    if (chips[c].kind == CombatEffectChipKind.Keyword && chips[c].text == word)
                    {
                        duplicate = true;
                        if (status.turnsRemaining > chips[c].turns)
                        {
                            CombatEffectChip longer = chips[c];
                            longer.turns = status.turnsRemaining;
                            chips[c] = longer;
                        }
                        break;
                    }
                }

                if (duplicate)
                    continue;

                int turns = status.statusClass == StatusClass.Duration ? Math.Max(0, status.turnsRemaining) : 0;
                chips.Add(new CombatEffectChip
                {
                    kind = CombatEffectChipKind.Keyword,
                    tone = tone,
                    text = word,
                    turns = turns,
                    positive = IsPositiveKeyword(status.statusId),
                    sourceType = status.sourceType,
                    rule = GetPlainRule(status.statusId, mode),
                });
            }
        }

        /// <summary>Maps a live status to its glossary keyword (Burn, Drained, Charged, Regen, Exposed, ...).</summary>
        public static bool TryGetKeyword(StatusInstance status, ChemistryOutputMode mode, out string word, out CombatEffectChipTone tone)
        {
            word = null;
            tone = CombatEffectChipTone.Ailment;
            if (status == null)
                return false;

            bool signature = mode == ChemistryOutputMode.Signature;
            switch (status.statusId)
            {
                case StatusId.Rugged:
                    word = signature
                        ? (status.counterValue >= CombatConstants.SIGNATURE_BURN_MAX_TIER ? "BURN 12%" : "BURN 6%")
                        : "BURN+";
                    return true;
                case StatusId.Kindled:
                case StatusId.FOMO:
                    word = "BURN 6%";
                    return true;
                case StatusId.Drained:
                case StatusId.MEVExtracted:
                    word = signature ? "DRAINED · REGEN +1" : "DRAINED -1 AP";
                    tone = CombatEffectChipTone.Ap;
                    return true;
                case StatusId.ThreadLock:
                    word = "NO AP GAIN";
                    tone = CombatEffectChipTone.Ap;
                    return true;
                case StatusId.Pumped:
                case StatusId.Yield:
                    word = "CHARGED +1 AP";
                    tone = CombatEffectChipTone.Ap;
                    return true;
                case StatusId.Drip:
                case StatusId.Siphoned:
                    word = "REGEN";
                    tone = CombatEffectChipTone.Boon;
                    return true;
                case StatusId.Exposed:
                case StatusId.ExploitMark:
                    word = "EXPOSED +15%";
                    return true;
                case StatusId.Isolated:
                    word = "ISOLATED";
                    return true;
                case StatusId.FrozenAssets:
                    word = "TRAPPED";
                    return true;
                case StatusId.GlitchedMind:
                    word = "GLITCHED";
                    return true;
                case StatusId.EncryptedSeal:
                    word = "SEALED";
                    tone = CombatEffectChipTone.Gate;
                    return true;
                case StatusId.CipherLocked:
                    word = "LOCKED";
                    tone = CombatEffectChipTone.Gate;
                    return true;
                case StatusId.Leaked:
                    word = "LEAK";
                    return true;
                case StatusId.CascadeFailure:
                    word = $"CASCADE {Math.Max(0, status.counterValue)}/{Math.Max(1, status.counterThreshold)}";
                    return true;
                case StatusId.Rekt:
                    word = "REKT";
                    return true;
                case StatusId.Offline:
                    word = "OFFLINE";
                    return true;
                default:
                    return false;
            }
        }

        private static void AddStatChips(ChainlingInstance chainling, List<CombatEffectChip> chips)
        {
            for (int i = 0; i < StageOrder.Length; i++)
            {
                CombatStageStat stat = StageOrder[i];
                int value = chainling.GetCombatStage(stat);
                if (value == 0)
                    continue;

                chips.Add(new CombatEffectChip
                {
                    kind = CombatEffectChipKind.Stat,
                    tone = value > 0 ? CombatEffectChipTone.StatUp : CombatEffectChipTone.StatDown,
                    text = $"{StageLabel(stat)} {(value > 0 ? "+" : string.Empty)}{value}",
                    turns = ResolveTimedStageTurns(chainling, stat, value),
                    positive = value > 0,
                    sourceType = ResolveStageSourceType(chainling, stat),
                    rule = $"{StageLongName(stat)} x{ChainlingInstance.StageMultiplier(value):0.##}",
                });
            }
        }

        /// <summary>
        /// Turns left on a stage when timed statuses own all of it; 0 when part of it is a permanent
        /// StageChanges write, so the chip never promises a stage will fall off when it will not.
        /// </summary>
        private static int ResolveTimedStageTurns(ChainlingInstance chainling, CombatStageStat stat, int value)
        {
            if (chainling.statuses == null)
                return 0;

            int owned = 0;
            int turns = 0;
            for (int i = 0; i < chainling.statuses.Count; i++)
            {
                StatusInstance status = chainling.statuses[i];
                if (status == null || status.IsExpired)
                    continue;

                int delta = 0;
                if (status.ownedStageDeltas != null)
                {
                    for (int d = 0; d < status.ownedStageDeltas.Count; d++)
                    {
                        if (ToCombatStage(status.ownedStageDeltas[d].stat) == stat)
                            delta += status.ownedStageDeltas[d].delta;
                    }
                }

                if (status.ownedCombatStageDeltas != null)
                {
                    for (int d = 0; d < status.ownedCombatStageDeltas.Count; d++)
                    {
                        if (status.ownedCombatStageDeltas[d].stat == stat)
                            delta += status.ownedCombatStageDeltas[d].delta;
                    }
                }

                if (status.hasTemporaryStageDelta && ToCombatStage(status.temporaryStageStat) == stat)
                    delta += status.temporaryStageDelta;

                if (delta == 0)
                    continue;
                owned += delta;
                turns = Math.Max(turns, Math.Max(0, status.turnsRemaining));
            }

            return owned == value ? turns : 0;
        }

        /// <summary>Keywords that help their holder draw an up arrow; the rest draw down.</summary>
        private static bool IsPositiveKeyword(StatusId statusId)
        {
            switch (statusId)
            {
                case StatusId.Pumped:
                case StatusId.Yield:
                case StatusId.Drip:
                case StatusId.Siphoned:
                case StatusId.EncryptedSeal:
                    return true;
                default:
                    return false;
            }
        }

        private static ChainlingType FindStatusSourceType(ChainlingInstance chainling, StatusId statusId)
        {
            for (int i = 0; chainling.statuses != null && i < chainling.statuses.Count; i++)
            {
                StatusInstance status = chainling.statuses[i];
                if (status != null && status.statusId == statusId && !status.IsExpired)
                    return status.sourceType;
            }
            return ChainlingType.None;
        }

        /// <summary>
        /// Type behind a stage: the timed status that owns the most of it, else the last move or
        /// reaction that wrote it.
        /// </summary>
        private static ChainlingType ResolveStageSourceType(ChainlingInstance chainling, CombatStageStat stat)
        {
            ChainlingType best = ChainlingType.None;
            int bestDelta = 0;
            for (int i = 0; chainling.statuses != null && i < chainling.statuses.Count; i++)
            {
                StatusInstance status = chainling.statuses[i];
                if (status == null || status.IsExpired || status.sourceType == ChainlingType.None)
                    continue;
                int delta = Math.Abs(OwnedStageDelta(status, stat));
                if (delta > bestDelta)
                {
                    bestDelta = delta;
                    best = status.sourceType;
                }
            }
            return best != ChainlingType.None ? best : chainling.GetStageSourceType(stat);
        }

        private static int OwnedStageDelta(StatusInstance status, CombatStageStat stat)
        {
            int delta = 0;
            if (status.ownedStageDeltas != null)
            {
                for (int d = 0; d < status.ownedStageDeltas.Count; d++)
                {
                    if (ToCombatStage(status.ownedStageDeltas[d].stat) == stat)
                        delta += status.ownedStageDeltas[d].delta;
                }
            }
            if (status.ownedCombatStageDeltas != null)
            {
                for (int d = 0; d < status.ownedCombatStageDeltas.Count; d++)
                {
                    if (status.ownedCombatStageDeltas[d].stat == stat)
                        delta += status.ownedCombatStageDeltas[d].delta;
                }
            }
            if (status.hasTemporaryStageDelta && ToCombatStage(status.temporaryStageStat) == stat)
                delta += status.temporaryStageDelta;
            return delta;
        }

        private static string StageLongName(CombatStageStat stat)
        {
            switch (stat)
            {
                case CombatStageStat.MeleeAtk: return "MELEE ATK";
                case CombatStageStat.MeleeDef: return "MELEE DEF";
                case CombatStageStat.RangedAtk: return "RANGED ATK";
                case CombatStageStat.RangedDef: return "RANGED DEF";
                case CombatStageStat.Speed: return "SPEED";
                case CombatStageStat.Accuracy: return "ACCURACY";
                case CombatStageStat.Evasion: return "EVASION";
                case CombatStageStat.CritRate: return "CRIT RATE";
                default: return stat.ToString().ToUpperInvariant();
            }
        }

        private static CombatStageStat ToCombatStage(CoreStat stat)
        {
            switch (stat)
            {
                case CoreStat.MeleeAtk: return CombatStageStat.MeleeAtk;
                case CoreStat.MeleeDef: return CombatStageStat.MeleeDef;
                case CoreStat.RangedAtk: return CombatStageStat.RangedAtk;
                case CoreStat.RangedDef: return CombatStageStat.RangedDef;
                case CoreStat.Speed: return CombatStageStat.Speed;
                default: return (CombatStageStat)(-1);
            }
        }

        private static string StageLabel(CombatStageStat stat)
        {
            switch (stat)
            {
                case CombatStageStat.MeleeAtk: return "M.ATK";
                case CombatStageStat.MeleeDef: return "M.DEF";
                case CombatStageStat.RangedAtk: return "R.ATK";
                case CombatStageStat.RangedDef: return "R.DEF";
                case CombatStageStat.Speed: return "SPD";
                case CombatStageStat.Accuracy: return "ACC";
                case CombatStageStat.Evasion: return "EVA";
                case CombatStageStat.CritRate: return "CRIT";
                default: return stat.ToString().ToUpperInvariant();
            }
        }

        /// <summary>Keyword or primed wording for a status that has not landed yet (preview).</summary>
        private static string DescribeStatus(StatusId statusId, ChemistryOutputMode mode, bool includeNumbers)
        {
            switch (statusId)
            {
                case StatusId.Pumped: return "CHARGED +1 AP";
                case StatusId.Taxed: return "TAXED +1 AP";
                case StatusId.Discount: return "DISCOUNT -1 AP";
                case StatusId.Anchored: return "ANCHORED";
                case StatusId.Splinter: return mode == ChemistryOutputMode.Signature ? "FOCUS +15%" : "SPREAD";
                case StatusId.Shattered: return "8% CHIP, M.DEF -1";
                case StatusId.Slowed: return "SPD -2";
                case StatusId.Jammed: return "ACC -1";
                case StatusId.Dusted: return "SPD -3, EVA -3";
                case StatusId.Corroded: return "M.DEF -1/END STEP";
                case StatusId.FOMO: return "M.ATK +1, SELF BURN";
                case StatusId.CascadeFailure: return "CASCADE +1";
                case StatusId.Defueled: return "CLEANSE 1 REACTION";
                case StatusId.Firewall: return "FIREWALL 30%";
                case StatusId.Siphoned: return "LIFESTEAL 25%";
            }

            var probe = new StatusInstance(statusId, StatusClass.Duration, StatusOrigin.ChemistryOnly, 1) { counterValue = 1 };
            if (TryGetKeyword(probe, mode, out string word, out _))
                return word;
            string rule = GetPlainRule(statusId, mode);
            return string.IsNullOrEmpty(rule) ? statusId.ToString().ToUpperInvariant() : rule;
        }

        private static string Wrap(string text, CombatEffectChipTone tone, bool richText, bool dim = false)
        {
            if (!richText)
                return text;
            var sb = new StringBuilder(text.Length + 24);
            AppendColored(sb, text, tone, dim);
            return sb.ToString();
        }

        private static void AppendColored(StringBuilder sb, string text, CombatEffectChipTone tone, bool dim = false)
        {
            sb.Append("<color=#").Append(dim ? "9AA3AD" : ToneHex(tone)).Append('>').Append(text).Append("</color>");
        }

        public static string ToneHex(CombatEffectChipTone tone)
        {
            switch (tone)
            {
                case CombatEffectChipTone.Shield: return "6FE3FF";
                case CombatEffectChipTone.PrimedOwn: return "FFC24A";
                case CombatEffectChipTone.PrimedFoe: return "FF6B5E";
                case CombatEffectChipTone.StatUp: return "6FA8FF";
                case CombatEffectChipTone.StatDown: return "FF9A3C";
                case CombatEffectChipTone.Ailment: return "FF5A5A";
                case CombatEffectChipTone.Boon: return "5BE38C";
                case CombatEffectChipTone.Gate: return "F2D25C";
                case CombatEffectChipTone.Ap: return "7FB2FF";
                default: return "FFFFFF";
            }
        }
    }
}
