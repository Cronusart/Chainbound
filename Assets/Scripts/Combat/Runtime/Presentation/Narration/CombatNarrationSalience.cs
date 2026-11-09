using System;
using System.Collections.Generic;
using System.Text;

namespace Chainbound.Combat
{
    /// <summary>
    /// How a narration line is delivered. See Docs/Combat/Combat_Narration_And_Battle_Report.md (disclosure model).
    /// </summary>
    public enum CombatNarrationTier
    {
        /// <summary>Narrated every time (KOs, blocks, failed actions, first reveals, cross-unit effects).</summary>
        Live = 0,
        /// <summary>Narrated the first time per battle with its rule, then popup only.</summary>
        TeachOnce = 1,
        /// <summary>No sentence live; the popup and HUD carry it. Kept in the battle log.</summary>
        PopupOnly = 2,
        /// <summary>Battle log only.</summary>
        LogOnly = 3,
    }

    /// <summary>
    /// Per-battle narration memory: what has been taught, which opposing passives and modifiers have been
    /// revealed, and which side each Chainling is on. Owned by the battle controller; reset each battle.
    /// </summary>
    public sealed class CombatNarrationMemory
    {
        private readonly HashSet<string> _taught = new HashSet<string>(StringComparer.Ordinal);
        private readonly HashSet<string> _revealed = new HashSet<string>(StringComparer.Ordinal);
        private readonly Dictionary<string, int> _sideById = new Dictionary<string, int>(StringComparer.Ordinal);

        /// <summary>The team index the player controls. Team 0 in every current mode.</summary>
        public int PlayerTeamIndex { get; set; }

        public void Reset()
        {
            _taught.Clear();
            _revealed.Clear();
            _sideById.Clear();
        }

        public void RegisterTeam(TeamState team)
        {
            if (team?.chainlings == null)
                return;
            for (int i = 0; i < team.chainlings.Count; i++)
            {
                ChainlingInstance chainling = team.chainlings[i];
                if (chainling != null && !string.IsNullOrEmpty(chainling.instanceId))
                    _sideById[chainling.instanceId] = team.teamIndex;
            }
        }

        public void RegisterSide(string instanceId, int teamIndex)
        {
            if (!string.IsNullOrEmpty(instanceId))
                _sideById[instanceId] = teamIndex;
        }

        /// <summary>True when the id is on the player's side, or when sides are unknown.</summary>
        public bool IsPlayerSide(string instanceId)
        {
            return string.IsNullOrEmpty(instanceId) ||
                   !_sideById.TryGetValue(instanceId, out int side) ||
                   side == PlayerTeamIndex;
        }

        /// <summary>True when both ids are known and on the same team.</summary>
        public bool SameSide(string a, string b)
        {
            return !string.IsNullOrEmpty(a) && !string.IsNullOrEmpty(b) &&
                   _sideById.TryGetValue(a, out int sideA) &&
                   _sideById.TryGetValue(b, out int sideB) &&
                   sideA == sideB;
        }

        public bool IsTaught(string key) => !string.IsNullOrEmpty(key) && _taught.Contains(key);
        public void MarkTaught(string key)
        {
            if (!string.IsNullOrEmpty(key))
                _taught.Add(key);
        }

        public bool IsRevealed(string key) => !string.IsNullOrEmpty(key) && _revealed.Contains(key);
        public void MarkRevealed(string key)
        {
            if (!string.IsNullOrEmpty(key))
                _revealed.Add(key);
        }
    }

    /// <summary>What a consequence line is about, so its tier can be decided once the action is read.</summary>
    internal enum CombatNarrationBeatKind
    {
        Other,
        StatusApplied,
        StatusRefreshed,
        StatusBlocked,
        StatusConsumed,
        Stage,
        Modifier,
        Recharge,
    }

    internal sealed class CombatNarrationBeat
    {
        public CombatNarrationBeatKind kind;
        public CombatEvent evt;
        public ModifierOutcomePayload modifier;
    }

    /// <summary>
    /// Folds events that share a cause (one passive firing, one status ticking) into one sentence, and decides
    /// each line's tier from <see cref="CombatNarrationMemory"/>. Used by <see cref="CombatNarrationComposer"/>
    /// only when a memory is supplied, so standalone composition keeps its older, everything-live behaviour.
    /// </summary>
    internal sealed class CombatNarrationSalience
    {
        /// <summary>Most cause lines the consequence page shows; the rest go to the battle log.</summary>
        public const int MaxLiveConsequenceLines = 3;

        private sealed class Phrase
        {
            public CombatEvent evt;
            public string key;
            public string ownerId;
            public bool statusSubject;
            public string fixedText;
            public int amount;
        }

        private sealed class CauseGroup
        {
            public CombatCauseKind kind;
            public string causeId;
            public string ownerId;
            public string causeMoveId;
            public StatusId statusId;
            public int burnTier;
            public int order;
            public bool hpGroup;
            public readonly List<Phrase> phrases = new List<Phrase>();
            public readonly List<string> targets = new List<string>();
        }

        private readonly CombatNarrationMemory _memory;
        private readonly CombatEventLog _log;
        private readonly Dictionary<string, CauseGroup> _groups = new Dictionary<string, CauseGroup>(StringComparer.Ordinal);
        private readonly List<CauseGroup> _groupOrder = new List<CauseGroup>();

        public CombatNarrationSalience(CombatNarrationMemory memory, CombatEventLog log)
        {
            _memory = memory;
            _log = log;
        }

        /// <summary>
        /// Takes events whose cause is a passive or a status into a cause group. Returns true when the
        /// composer should not narrate the event on its own.
        /// </summary>
        public bool TryAbsorb(CombatEvent evt)
        {
            if (evt.eventType == CombatEventType.PassiveTriggered)
            {
                string causeId = !string.IsNullOrEmpty(evt.causeId) ? evt.causeId : evt.moveId;
                CauseGroup group = GetGroup(CombatCauseKind.Passive, causeId, evt.sourceId, StatusId.None);
                if (string.IsNullOrEmpty(group.causeMoveId))
                    group.causeMoveId = evt.moveId;
                if (evt.boolValue && evt.intValue > 0)
                    AddFixedPhrase(group, evt, $"cut the hit by {evt.intValue}%");
                else if (!string.IsNullOrEmpty(evt.targetId))
                    NoteTarget(group, evt.targetId);
                return true;
            }

            if (evt.eventType == CombatEventType.BuffBlocked || evt.eventType == CombatEventType.ChainlingKO)
                return false;

            if (evt.causeKind == CombatCauseKind.Passive && !string.IsNullOrEmpty(evt.causeId))
            {
                if (DescribeEffect(evt, evt.causeOwnerId, false, Math.Abs(evt.intValue)) == null)
                    return IsQuietEffect(evt);
                CauseGroup group = GetGroup(CombatCauseKind.Passive, evt.causeId, evt.causeOwnerId, StatusId.None);
                AddPhrase(group, evt, evt.causeOwnerId, false);
                return true;
            }

            StatusId tickStatus = ResolveTickStatus(evt);
            if (tickStatus != StatusId.None)
            {
                if (DescribeEffect(evt, string.Empty, true, Math.Abs(evt.intValue)) == null)
                    return false;
                CauseGroup group = GetGroup(CombatCauseKind.Status, tickStatus.ToString(), evt.causeOwnerId, tickStatus);
                if (tickStatus == StatusId.Rugged && evt.eventType == CombatEventType.HPDotDamage)
                    group.burnTier = Math.Max(group.burnTier, evt.intValue2);
                group.hpGroup |= evt.eventType == CombatEventType.HPDotDamage || evt.eventType == CombatEventType.HealApplied;
                AddPhrase(group, evt, string.Empty, true);
                return true;
            }

            return false;
        }

        /// <summary>Renders each cause group and splits the lines into live HP lines, live cause lines and log lines.</summary>
        public void EmitGroups(
            ICollection<string> koTargets,
            List<string> liveResolution,
            List<string> liveConsequence,
            List<string> logOnly)
        {
            var tiers = new CombatNarrationTier[_groupOrder.Count];
            var keys = new string[_groupOrder.Count];
            for (int i = 0; i < _groupOrder.Count; i++)
            {
                keys[i] = GroupKey(_groupOrder[i]);
                tiers[i] = ClassifyGroup(_groupOrder[i], keys[i], InvolvesKo(_groupOrder[i], koTargets));
            }

            var merged = new bool[_groupOrder.Count];
            for (int i = 0; i < _groupOrder.Count; i++)
            {
                if (merged[i])
                    continue;
                CauseGroup group = _groupOrder[i];
                // No effect left to describe: the status had nothing to say, or every effect of the passive was
                // blocked, and the block line (Cipher Lock, Seal) already names it.
                if (group.phrases.Count == 0)
                    continue;

                // Holders of the same passive that did the same thing in this beat share one line.
                var cluster = new List<int> { i };
                for (int j = i + 1; group.kind == CombatCauseKind.Passive && j < _groupOrder.Count; j++)
                {
                    if (!merged[j] && IsLive(tiers[j]) == IsLive(tiers[i]) && CanMerge(group, _groupOrder[j]) &&
                        _memory.SameSide(group.ownerId, _groupOrder[j].ownerId))
                    {
                        cluster.Add(j);
                        merged[j] = true;
                    }
                }

                string sentence = cluster.Count > 1
                    ? RenderMergedPassive(cluster)
                    : RenderGroup(group, tiers[i] == CombatNarrationTier.TeachOnce);
                if (string.IsNullOrWhiteSpace(sentence))
                    continue;

                if (!IsLive(tiers[i]))
                {
                    logOnly.Add(sentence);
                    continue;
                }

                for (int c = 0; c < cluster.Count; c++)
                {
                    CauseGroup member = _groupOrder[cluster[c]];
                    _memory.MarkTaught(keys[cluster[c]]);
                    if (member.kind == CombatCauseKind.Passive)
                        _memory.MarkRevealed(RevealKey(member.ownerId, member.causeId));
                }
                (group.hpGroup ? liveResolution : liveConsequence).Add(sentence);
            }
        }

        private static bool IsLive(CombatNarrationTier tier)
        {
            return tier == CombatNarrationTier.Live || tier == CombatNarrationTier.TeachOnce;
        }

        /// <summary>
        /// Two holders' firings of one passive merge when every effect matches: same kind, stat, status and
        /// amount, landing on the holder itself or on the same other Chainling. Holders must also be on the same
        /// side (checked by the caller), so a shared line never hides that both teams gained.
        /// </summary>
        private static bool CanMerge(CauseGroup a, CauseGroup b)
        {
            if (b.kind != CombatCauseKind.Passive ||
                !string.Equals(a.causeId, b.causeId, StringComparison.Ordinal) ||
                string.Equals(a.ownerId, b.ownerId, StringComparison.Ordinal) ||
                a.hpGroup != b.hpGroup ||
                a.phrases.Count == 0 ||
                a.phrases.Count != b.phrases.Count)
                return false;

            for (int i = 0; i < a.phrases.Count; i++)
            {
                if (!string.Equals(MergeSignature(a.phrases[i], a.ownerId), MergeSignature(b.phrases[i], b.ownerId), StringComparison.Ordinal))
                    return false;
            }
            return true;
        }

        private static string MergeSignature(Phrase phrase, string ownerId)
        {
            if (phrase.fixedText != null)
                return "fixed|" + phrase.fixedText;
            CombatEvent evt = phrase.evt;
            string target = string.Equals(evt.targetId, ownerId, StringComparison.Ordinal) ? "<self>" : evt.targetId;
            return evt.eventType + "|" + target + "|" + evt.coreStat + "|" + evt.statusId + "|" + Math.Sign(evt.intValue) +
                   "|" + evt.boolValue + "|" + evt.floatValue + "|" + phrase.amount;
        }

        /// <summary>
        /// "Wild Minefolk and Wild Hopoch gained Melee Def +1 from Patience." Effects on the holders read as gains
        /// ("from"); effects on someone else read as actions ("with"), with "each" on shared amounts.
        /// </summary>
        private string RenderMergedPassive(List<int> cluster)
        {
            CauseGroup first = _groupOrder[cluster[0]];
            var owners = new List<string>(cluster.Count);
            for (int i = 0; i < cluster.Count; i++)
                owners.Add(Name(_groupOrder[cluster[i]].ownerId));

            bool allSelf = true;
            var parts = new List<string>(first.phrases.Count);
            for (int i = 0; i < first.phrases.Count; i++)
            {
                Phrase phrase = first.phrases[i];
                bool self = phrase.fixedText == null &&
                            string.Equals(phrase.evt.targetId, first.ownerId, StringComparison.Ordinal);
                allSelf &= self;
                string text = phrase.fixedText ?? DescribeSharedEffect(phrase.evt, phrase.amount, self);
                if (!string.IsNullOrEmpty(text) && !parts.Contains(text))
                    parts.Add(text);
            }
            if (parts.Count == 0)
                return string.Empty;

            string preposition = allSelf ? "from" : "with";
            return $"{JoinWords(owners)} {JoinWords(parts)} {preposition} {CauseName(first)}.";
        }

        /// <summary>One shared effect with a plural subject: the holders gained it, or did it to someone else.</summary>
        private string DescribeSharedEffect(CombatEvent evt, int amount, bool self)
        {
            string target = Name(evt.targetId);
            switch (evt.eventType)
            {
                case CombatEventType.StageChanged:
                {
                    if (evt.intValue == 0)
                        return null;
                    string stat = CombatEffectGlossary.StageSentenceWord(evt);
                    string delta = (evt.intValue > 0 ? "+" : "-") + amount;
                    return self
                        ? $"gained {stat} {delta}"
                        : $"{(evt.intValue > 0 ? "raised" : "lowered")} {target}'s {stat} by {amount} each";
                }

                case CombatEventType.APGained:
                case CombatEventType.APCapped:
                case CombatEventType.APRefunded:
                case CombatEventType.APTransferred:
                    return amount <= 0 ? null : self ? $"gained {amount} AP" : $"gave {target} {amount} AP each";

                case CombatEventType.APSpent:
                    return amount <= 0 ? null : self ? $"spent {amount} AP" : $"drained {amount} AP each from {target}";

                case CombatEventType.HealApplied:
                    return amount <= 0 ? null : self ? $"restored {amount} HP" : $"restored {amount} HP each to {target}";

                case CombatEventType.StatusApplied:
                case CombatEventType.ChemistryStatusApplied:
                case CombatEventType.StatusRefreshed:
                {
                    string status = CombatEffectGlossary.StatusName(evt.statusId);
                    if (string.IsNullOrEmpty(status))
                        return null;
                    return self ? $"gained {status}" : $"put {status} on {target}";
                }

                case CombatEventType.PassiveDamageDealt:
                case CombatEventType.HPDotDamage:
                    return amount <= 0 ? null : $"dealt {amount} damage each to {target}";

                default:
                    return null;
            }
        }

        private static string JoinWords(List<string> words)
        {
            if (words.Count == 1)
                return words[0];
            var sb = new StringBuilder();
            for (int i = 0; i < words.Count; i++)
            {
                if (i > 0)
                    sb.Append(i == words.Count - 1 ? " and " : ", ");
                sb.Append(words[i]);
            }
            return sb.ToString();
        }

        /// <summary>The tier of one composed consequence line. Marks memory when the line goes live.</summary>
        public CombatNarrationTier ClassifyBeat(CombatNarrationBeat beat, ICollection<string> koTargets, out bool appendRule)
        {
            appendRule = false;
            if (beat == null)
                return CombatNarrationTier.Live;

            CombatEvent evt = beat.evt;
            switch (beat.kind)
            {
                case CombatNarrationBeatKind.StatusApplied:
                {
                    if (IsGatingStatus(evt.statusId) || (koTargets != null && koTargets.Contains(evt.targetId)))
                        return CombatNarrationTier.Live;
                    if (evt.causeKind == CombatCauseKind.Chemistry && IsCrossUnit(evt.causeOwnerId, evt.targetId))
                        return CombatNarrationTier.Live;
                    string key = "status-applied:" + evt.statusId;
                    if (_memory.IsTaught(key))
                        return CombatNarrationTier.PopupOnly;
                    _memory.MarkTaught(key);
                    appendRule = !string.IsNullOrEmpty(CombatEffectGlossary.StatusRule(evt.statusId));
                    return CombatNarrationTier.TeachOnce;
                }

                case CombatNarrationBeatKind.StatusRefreshed:
                    return IsGatingStatus(evt.statusId) ? CombatNarrationTier.Live : CombatNarrationTier.PopupOnly;

                case CombatNarrationBeatKind.StatusConsumed:
                {
                    if (evt.statusId != StatusId.Taxed && evt.statusId != StatusId.Discount)
                        return CombatNarrationTier.LogOnly;
                    string key = "status-used:" + evt.statusId;
                    if (_memory.IsTaught(key))
                        return CombatNarrationTier.PopupOnly;
                    _memory.MarkTaught(key);
                    return CombatNarrationTier.TeachOnce;
                }

                case CombatNarrationBeatKind.Stage:
                {
                    bool atCap = evt.intValue != 0 &&
                                 (evt.intValue2 >= CombatConstants.STAGE_MAX || evt.intValue2 <= CombatConstants.STAGE_MIN);
                    if (!atCap)
                        return CombatNarrationTier.PopupOnly;
                    string key = $"stage-cap:{evt.targetId}:{CombatEffectGlossary.StageWord(evt)}:{Math.Sign(evt.intValue2)}";
                    if (_memory.IsTaught(key))
                        return CombatNarrationTier.PopupOnly;
                    _memory.MarkTaught(key);
                    return CombatNarrationTier.Live;
                }

                case CombatNarrationBeatKind.Modifier:
                {
                    ModifierOutcomePayload payload = beat.modifier;
                    if (payload == null)
                        return CombatNarrationTier.Live;
                    string owner = payload.sourceChainlingId;
                    string revealKey = RevealKey(owner, payload.sectionId);
                    string key = "modifier:" + revealKey;
                    bool live = (!_memory.IsPlayerSide(owner) && !_memory.IsRevealed(revealKey)) ||
                                IsCrossUnit(owner, payload.targetChainlingId) ||
                                (koTargets != null && koTargets.Contains(payload.targetChainlingId));
                    _memory.MarkRevealed(revealKey);
                    if (live)
                    {
                        _memory.MarkTaught(key);
                        return CombatNarrationTier.Live;
                    }
                    if (_memory.IsTaught(key))
                        return CombatNarrationTier.PopupOnly;
                    _memory.MarkTaught(key);
                    return CombatNarrationTier.TeachOnce;
                }

                case CombatNarrationBeatKind.Recharge:
                {
                    string key = "recharge:" + evt.moveId;
                    if (_memory.IsTaught(key))
                        return CombatNarrationTier.PopupOnly;
                    _memory.MarkTaught(key);
                    return CombatNarrationTier.TeachOnce;
                }

                default:
                    return CombatNarrationTier.Live;
            }
        }

        /// <summary>Ranks a live line for the page budget: lower comes first.</summary>
        public int Rank(CombatNarrationTier tier, CombatNarrationBeat beat, ICollection<string> koTargets)
        {
            int rank = tier == CombatNarrationTier.Live ? 0 : 10;
            if (beat != null && koTargets != null && koTargets.Contains(beat.evt.targetId))
                rank -= 5;
            if (beat != null && !_memory.IsPlayerSide(beat.evt.targetId))
                rank += 1;
            return rank;
        }

        public static bool IsGatingStatus(StatusId statusId)
        {
            switch (statusId)
            {
                case StatusId.EncryptedSeal:
                case StatusId.CipherLocked:
                case StatusId.FrozenAssets:
                case StatusId.Offline:
                case StatusId.Rekt:
                case StatusId.ThreadLock:
                case StatusId.GlitchedMind:
                case StatusId.Isolated:
                    return true;
                default:
                    return false;
            }
        }

        private bool IsCrossUnit(string ownerId, string targetId)
        {
            return !string.IsNullOrEmpty(ownerId) && !string.IsNullOrEmpty(targetId) &&
                   !string.Equals(ownerId, targetId, StringComparison.Ordinal) &&
                   _memory.SameSide(ownerId, targetId);
        }

        private CombatNarrationTier ClassifyGroup(CauseGroup group, string key, bool ko)
        {
            if (ko)
                return CombatNarrationTier.Live;

            if (group.kind == CombatCauseKind.Passive)
            {
                for (int i = 0; i < group.targets.Count; i++)
                {
                    if (IsCrossUnit(group.ownerId, group.targets[i]))
                        return CombatNarrationTier.Live;
                }

                if (!_memory.IsPlayerSide(group.ownerId) && !_memory.IsRevealed(RevealKey(group.ownerId, group.causeId)))
                    return CombatNarrationTier.Live;
            }

            return _memory.IsTaught(key) ? CombatNarrationTier.PopupOnly : CombatNarrationTier.TeachOnce;
        }

        private static string GroupKey(CauseGroup group)
        {
            if (group.kind == CombatCauseKind.Passive)
                return "passive:" + RevealKey(group.ownerId, group.causeId);
            if (group.statusId == StatusId.Rugged && group.burnTier >= CombatConstants.SIGNATURE_BURN_MAX_TIER)
                return "status:Rugged:tier2";
            return "status:" + group.causeId;
        }

        private static string RevealKey(string ownerId, string causeId)
        {
            return (ownerId ?? string.Empty) + "|" + (causeId ?? string.Empty);
        }

        private static bool InvolvesKo(CauseGroup group, ICollection<string> koTargets)
        {
            if (koTargets == null || koTargets.Count == 0)
                return false;
            if (!string.IsNullOrEmpty(group.ownerId) && group.kind == CombatCauseKind.Passive && koTargets.Contains(group.ownerId))
                return false;
            for (int i = 0; i < group.targets.Count; i++)
            {
                if (koTargets.Contains(group.targets[i]))
                    return true;
            }
            return false;
        }

        private string RenderGroup(CauseGroup group, bool teach)
        {
            string phrases = JoinPhrases(group.phrases);
            if (group.kind == CombatCauseKind.Passive)
            {
                string owner = Name(group.ownerId);
                string passive = CauseName(group);
                return string.IsNullOrEmpty(phrases)
                    ? $"{owner}'s {passive} activated."
                    : $"{owner}'s {passive} {phrases}.";
            }

            if (string.IsNullOrEmpty(phrases))
                return string.Empty;
            string subject = CombatEffectGlossary.StatusName(group.statusId);
            string rule = teach ? CombatEffectGlossary.StatusRule(group.statusId) : string.Empty;
            return string.IsNullOrEmpty(rule)
                ? $"{subject} {phrases}."
                : $"{subject} {phrases} ({rule}).";
        }

        private string CauseName(CauseGroup group)
        {
            if (!string.IsNullOrEmpty(group.causeMoveId) && _log.HasName(group.causeMoveId))
                return _log.Name(group.causeMoveId);
            if (!string.IsNullOrEmpty(group.causeId) && _log.HasName(group.causeId))
                return _log.Name(group.causeId);
            return TitleCase(group.causeId);
        }

        private string Name(string id)
        {
            return string.IsNullOrEmpty(id) ? "the target" : _log.Name(id);
        }

        private CauseGroup GetGroup(CombatCauseKind kind, string causeId, string ownerId, StatusId statusId)
        {
            string key = kind + "|" + (causeId ?? string.Empty) + "|" + (kind == CombatCauseKind.Passive ? ownerId ?? string.Empty : string.Empty);
            if (_groups.TryGetValue(key, out CauseGroup group))
                return group;
            group = new CauseGroup
            {
                kind = kind,
                causeId = causeId ?? string.Empty,
                ownerId = ownerId ?? string.Empty,
                statusId = statusId,
                order = _groupOrder.Count,
            };
            _groups.Add(key, group);
            _groupOrder.Add(group);
            return group;
        }

        private static void NoteTarget(CauseGroup group, string targetId)
        {
            if (!string.IsNullOrEmpty(targetId) && !group.targets.Contains(targetId))
                group.targets.Add(targetId);
        }

        private static void AddFixedPhrase(CauseGroup group, CombatEvent evt, string text)
        {
            NoteTarget(group, evt.targetId);
            group.phrases.Add(new Phrase { evt = evt, key = "fixed:" + text, fixedText = text });
        }

        /// <summary>Adds an effect, summing it into an earlier one of the same kind on the same target.</summary>
        private static void AddPhrase(CauseGroup group, CombatEvent evt, string ownerId, bool statusSubject)
        {
            NoteTarget(group, evt.targetId);
            string key = evt.eventType + "|" + evt.targetId + "|" + evt.coreStat + "|" + evt.statusId + "|" +
                         Math.Sign(evt.intValue) + "|" + evt.apMutationSource + "|" + evt.boolValue + "|" + evt.floatValue;
            for (int i = 0; i < group.phrases.Count; i++)
            {
                if (string.Equals(group.phrases[i].key, key, StringComparison.Ordinal))
                {
                    group.phrases[i].amount += Math.Abs(evt.intValue);
                    return;
                }
            }
            group.phrases.Add(new Phrase
            {
                evt = evt,
                key = key,
                ownerId = ownerId,
                statusSubject = statusSubject,
                amount = Math.Abs(evt.intValue),
            });
        }

        private string JoinPhrases(List<Phrase> phrases)
        {
            var parts = new List<string>(phrases.Count);
            for (int i = 0; i < phrases.Count; i++)
            {
                Phrase phrase = phrases[i];
                string text = phrase.fixedText ?? DescribeEffect(phrase.evt, phrase.ownerId, phrase.statusSubject, phrase.amount);
                if (!string.IsNullOrEmpty(text) && !parts.Contains(text))
                    parts.Add(text);
            }
            if (parts.Count == 0)
                return string.Empty;
            if (parts.Count == 1)
                return parts[0];
            var sb = new StringBuilder();
            for (int i = 0; i < parts.Count; i++)
            {
                if (i > 0)
                    sb.Append(i == parts.Count - 1 ? " and " : ", ");
                sb.Append(parts[i]);
            }
            return sb.ToString();
        }

        /// <summary>The status that produced a tick, regen cut or status-owned stage change; None otherwise.</summary>
        private static StatusId ResolveTickStatus(CombatEvent evt)
        {
            if (evt.eventType == CombatEventType.HPDotDamage && evt.statusId != StatusId.None)
                return evt.statusId;
            if (evt.causeKind != CombatCauseKind.Status || string.IsNullOrEmpty(evt.causeId))
                return StatusId.None;
            switch (evt.eventType)
            {
                case CombatEventType.HPDotDamage:
                case CombatEventType.HealApplied:
                case CombatEventType.APGained:
                case CombatEventType.APCapped:
                case CombatEventType.APSpent:
                case CombatEventType.StageChanged:
                    return Enum.TryParse(evt.causeId, out StatusId parsed) ? parsed : StatusId.None;
                default:
                    return StatusId.None;
            }
        }

        /// <summary>Events a passive logs that are bookkeeping, not an effect worth a phrase.</summary>
        private static bool IsQuietEffect(CombatEvent evt)
        {
            switch (evt.eventType)
            {
                case CombatEventType.HPHealed:
                case CombatEventType.SystemMessage:
                    return true;
                default:
                    return false;
            }
        }

        /// <summary>One effect as a verb phrase, from the cause's point of view ("raised its Melee Def by 1").</summary>
        private string DescribeEffect(CombatEvent evt, string ownerId, bool statusSubject, int amount)
        {
            bool self = !statusSubject && string.Equals(evt.targetId, ownerId, StringComparison.Ordinal);
            string target = Name(evt.targetId);
            switch (evt.eventType)
            {
                case CombatEventType.StageChanged:
                {
                    if (evt.intValue == 0 || string.IsNullOrEmpty(evt.targetId))
                        return null;
                    string verb = evt.intValue > 0 ? "raised" : "lowered";
                    string whose = self ? "its" : target + "'s";
                    return $"{verb} {whose} {CombatEffectGlossary.StageSentenceWord(evt)} by {amount}";
                }

                case CombatEventType.APGained:
                case CombatEventType.APCapped:
                case CombatEventType.APRefunded:
                case CombatEventType.APTransferred:
                    if (amount <= 0)
                        return null;
                    if (statusSubject && string.Equals(evt.apMutationSource, CombatApMutationSource.TurnRegen, StringComparison.Ordinal))
                        return $"cut {target}'s regen to +{amount} AP";
                    return self ? $"gained {amount} AP" : $"gave {target} {amount} AP";

                case CombatEventType.APSpent:
                    if (amount <= 0)
                        return null;
                    return self ? $"cost it {amount} AP" : $"drained {amount} AP from {target}";

                case CombatEventType.HealApplied:
                    if (amount <= 0)
                        return null;
                    return self ? $"restored {amount} HP" : $"restored {amount} HP to {target}";

                case CombatEventType.StatusApplied:
                case CombatEventType.ChemistryStatusApplied:
                case CombatEventType.StatusRefreshed:
                {
                    string status = CombatEffectGlossary.StatusName(evt.statusId);
                    if (string.IsNullOrEmpty(status))
                        return null;
                    return self ? $"gave it {status}" : $"put {status} on {target}";
                }

                case CombatEventType.PassiveDamageDealt:
                case CombatEventType.HPDotDamage:
                    if (amount <= 0)
                        return null;
                    return $"dealt {amount} damage to {target}";

                default:
                    return null;
            }
        }

        private static string TitleCase(string id)
        {
            if (string.IsNullOrWhiteSpace(id))
                return "passive";
            string[] words = id.Replace('_', ' ').Replace('-', ' ').Split(' ');
            var sb = new StringBuilder(id.Length);
            for (int i = 0; i < words.Length; i++)
            {
                if (words[i].Length == 0)
                    continue;
                if (sb.Length > 0)
                    sb.Append(' ');
                sb.Append(char.ToUpperInvariant(words[i][0]));
                if (words[i].Length > 1)
                    sb.Append(words[i].Substring(1));
            }
            return sb.ToString();
        }
    }
}
