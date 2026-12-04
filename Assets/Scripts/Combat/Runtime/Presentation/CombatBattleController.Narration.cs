using System.Collections;
using UnityEngine;

namespace Chainbound.Combat
{
    public partial class CombatBattleController
    {
        [Header("Combat Narration")]
        [Tooltip("Optional copy and pacing policy. When unset, built-in defaults are used.")]
        [SerializeField] private CombatNarrationProfileSO narrationProfile;

        public CombatNarrationProfileSO NarrationPolicy => narrationProfile;

        // Per-battle memory for tiered narration: what has been taught and which foe causes are revealed.
        private readonly CombatNarrationMemory _narrationMemory = new CombatNarrationMemory();

        // Species this wild battle shows the player for the first time, for the NEW SIGHTING page after the opening.
        private System.Collections.Generic.List<string> _firstSightings;

        /// <summary>Narration lines composed so far this battle (the in-battle log reads the last turns).</summary>
        public System.Collections.Generic.IReadOnlyList<CombatNarrationTranscriptEntry> NarrationTranscript =>
            _replayData?.narrationTranscript;

        private void ResetNarrationMemory(CombatState state)
        {
            _narrationMemory.Reset();
            _narrationMemory.PlayerTeamIndex = LocalControlledTeamIndex;
            if (state == null)
                return;
            _narrationMemory.RegisterTeam(state.team0);
            _narrationMemory.RegisterTeam(state.team1);
            ApplyLocalSeatNames(state);
        }

        /// <summary>
        /// The resolver names team 1 as the opponent. In casual PvP the second seat plays team 1, so its own
        /// Chainlings get bare names and the other seat's get the Enemy prefix.
        /// </summary>
        private void ApplyLocalSeatNames(CombatState state)
        {
            int localTeam = LocalControlledTeamIndex;
            if (localTeam == 0 || _resolver?.Log == null)
                return;
            RegisterSeatNames(state.team0, localTeam);
            RegisterSeatNames(state.team1, localTeam);
        }

        private void RegisterSeatNames(TeamState team, int localTeam)
        {
            if (team?.chainlings == null)
                return;
            for (int i = 0; i < team.chainlings.Count; i++)
            {
                ChainlingInstance chainling = team.chainlings[i];
                if (chainling != null)
                    _resolver.Log.RegisterName(chainling.instanceId, CombatNarrationNaming.FormatChainlingName(team, chainling, localTeam));
            }
        }

        private void ComposeAndQueueTurnStartNarration(int fromEventIndex, int toEventExclusive)
        {
            if (_resolver?.Log == null || toEventExclusive <= fromEventIndex)
                return;

            CombatUiPresentationMode uiMode = CurrentEncounter?.EffectiveUiMode ?? CombatUiPresentationMode.Full;
            CombatNarrationProfileSO effectiveProfile = narrationProfile != null
                ? narrationProfile
                : presenter != null ? presenter.NarrationProfile : null;
            CombatNarrationActionPlan plan = CombatNarrationComposer.ComposeAction(
                _resolver.Log,
                fromEventIndex,
                toEventExclusive,
                effectiveProfile,
                _turnCount,
                -1,
                uiMode != CombatUiPresentationMode.Hidden,
                _narrationMemory);
            if (plan == null)
                return;

            _replayData?.AppendNarration(plan.transcriptEntries);
            presenter?.QueueStandaloneNarration(plan);
        }

        private void QueueBattleStartNarrationOnce()
        {
            if (_battleStartNarrationQueued)
                return;

            _battleStartNarrationQueued = true;
            ComposeAndQueueNarration(
                _battleStartNarrationFrom,
                _battleStartNarrationTo,
                0,
                -1);
            QueueFirstSightingNarration();
        }

        /// <summary>
        /// A wild battle showing species the player has never met: one page naming them with their register numbers
        /// ("New sighting! No. 012 Kreechank is in your species register."), kept in the transcript too.
        /// </summary>
        private void QueueFirstSightingNarration()
        {
            System.Collections.Generic.List<string> sightings = _firstSightings;
            _firstSightings = null;
            if (sightings == null || sightings.Count == 0)
                return;

            var named = new System.Collections.Generic.List<string>();
            foreach (string speciesId in sightings)
            {
                SpeciesDefinitionSO species = speciesDatabase != null ? speciesDatabase.GetById(speciesId) : null;
                string name = species != null && !string.IsNullOrWhiteSpace(species.displayName) ? species.displayName : speciesId;
                named.Add(ChainlingDexCopy.Species(SpeciesDexNumbers.Resolve(speciesDatabase, speciesId), name));
            }

            string text = ChainlingDexCopy.NewSighting(named);
            if (string.IsNullOrWhiteSpace(text))
                return;

            var page = new CombatNarrationPage
            {
                kind = CombatNarrationPageKind.System,
                text = text,
                minimumDisplaySeconds = 1.2f,
            };
            var plan = new CombatNarrationActionPlan { turnIndex = 0, actionIndex = -1, actionPage = page };
            plan.transcriptEntries.Add(new CombatNarrationTranscriptEntry
            {
                turnIndex = 0,
                actionIndex = -1,
                kind = CombatNarrationPageKind.System,
                text = text,
            });
            _replayData?.AppendNarration(plan.transcriptEntries);
            presenter?.QueueStandaloneNarration(plan);
        }

        private bool ComposeAndQueueNarration(
            int fromEventIndex,
            int toEventExclusive,
            int turnIndex,
            int actionIndex)
        {
            if (_resolver?.Log == null || toEventExclusive <= fromEventIndex)
                return false;

            CombatUiPresentationMode uiMode = CurrentEncounter?.EffectiveUiMode ?? CombatUiPresentationMode.Full;
            bool liveEnabled = uiMode != CombatUiPresentationMode.Hidden;
            CombatNarrationProfileSO effectiveProfile = narrationProfile != null
                ? narrationProfile
                : presenter != null ? presenter.NarrationProfile : null;
            presenter?.SetNarrationProfile(effectiveProfile);
            CombatNarrationActionPlan plan = CombatNarrationComposer.ComposeAction(
                _resolver.Log,
                fromEventIndex,
                toEventExclusive,
                effectiveProfile,
                turnIndex,
                actionIndex,
                liveEnabled,
                _narrationMemory);
            if (plan == null)
                return false;

            _replayData?.AppendNarration(plan.transcriptEntries);
            return presenter != null && presenter.QueueActionNarration(plan);
        }

        private void AppendAndQueueBattleResultNarration(BattleResult result)
        {
            if (result == null)
                return;

            CombatNarrationProfileSO effectiveProfile = narrationProfile != null
                ? narrationProfile
                : presenter != null ? presenter.NarrationProfile : null;
            presenter?.SetNarrationProfile(effectiveProfile);
            int sequenceIndex = _replayData?.narrationTranscript?.Count ?? 0;
            CombatNarrationTranscriptEntry entry = CombatNarrationComposer.ComposeBattleResult(
                result,
                effectiveProfile,
                sequenceIndex);
            if (entry == null)
                return;

            _replayData?.AppendNarration(new[] { entry });
            CombatUiPresentationMode mode = CurrentEncounter?.EffectiveUiMode ?? CombatUiPresentationMode.Full;
            if (mode == CombatUiPresentationMode.Hidden || presenter == null)
                return;

            presenter.QueueBattleResultNarration(new CombatNarrationPage
            {
                kind = CombatNarrationPageKind.BattleResult,
                speaker = entry.speaker,
                text = entry.text,
                minimumDisplaySeconds = effectiveProfile != null
                    ? effectiveProfile.PrimaryResolutionSeconds
                    : 0.70f,
            });
        }

        private void RouteRewardsAfterPostBattlePresentation(BattleResult result)
        {
            if (!(rewardsRouterOverride is ICombatRewardsRouter router))
                return;
            CombatPostBattleReportController report = FindFirstObjectByType<CombatPostBattleReportController>(FindObjectsInactive.Include);
            if (report == null || !report.WillPresentBattleReport)
            {
                router.RouteToRewards(result);
                return;
            }
            StartCoroutine(RouteRewardsAfterPostBattlePresentationRoutine(router, result, report));
        }

        private void PrepareRewardsBeforePostBattlePresentation(BattleResult result)
        {
            if (result != null && result.casualSpineMatch)
                return;
            if (rewardsRouterOverride is ICombatRewardPreparation preparation)
                preparation.PrepareRewards(result);
        }

        private static IEnumerator RouteRewardsAfterPostBattlePresentationRoutine(
            ICombatRewardsRouter router,
            BattleResult result,
            CombatPostBattleReportController report)
        {
            yield return report.WaitForCompletion();
            router.RouteToRewards(result);
        }
    }
}
