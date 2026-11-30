using System.Collections.Generic;
using UnityEngine;

namespace Chainbound.Combat
{
    public partial class Combat2BattlefieldPresenter
    {
        [Header("Target Indicators")]
        [Tooltip("Targeting arrows and matchup marks. Found under this prefab when unassigned.")]
        [SerializeField] private CombatTargetIndicatorPresenter targetIndicators;

        private readonly List<CombatTargetIndicatorPresenter.Placement> _targetIndicatorPlacements =
            new List<CombatTargetIndicatorPresenter.Placement>(4);
        private bool _targetIndicatorsSearched;

        /// <summary>
        /// Show one arrow per request over that Chainling, in request order (the open tween staggers in that
        /// order). Chainlings missing from the list lose their arrow.
        /// </summary>
        public void SetTargetIndicators(IReadOnlyList<CombatTargetIndicatorRequest> requests)
        {
            CombatTargetIndicatorPresenter indicators = ResolveTargetIndicators();
            if (indicators == null)
                return;

            _targetIndicatorPlacements.Clear();
            if (requests != null)
            {
                for (int i = 0; i < requests.Count; i++)
                {
                    CombatTargetIndicatorRequest request = requests[i];
                    if (string.IsNullOrEmpty(request.instanceId) ||
                        !_viewById.TryGetValue(request.instanceId, out Combat2ChainlingView view) || view == null)
                        continue;

                    _targetIndicatorPlacements.Add(new CombatTargetIndicatorPresenter.Placement
                    {
                        request = request,
                        anchor = view.TargetIndicatorAnchor,
                        fallbackPosition = view.ResolvePopupWorldPosition(false),
                        fitVisual = view.Visual,
                    });
                }
            }

            Camera cam = combatCamera != null ? combatCamera : Camera.main;
            indicators.Sync(_targetIndicatorPlacements, cam);
        }

        /// <summary>The player confirmed: open arrows bounce and close.</summary>
        public void ConfirmTargetIndicators()
        {
            ResolveTargetIndicators()?.ConfirmAll();
        }

        /// <summary>Fade out open arrows. Arrows mid-confirm finish their bounce.</summary>
        public void ClearTargetIndicators()
        {
            ResolveTargetIndicators()?.HideAll();
        }

        private CombatTargetIndicatorPresenter ResolveTargetIndicators()
        {
            if (targetIndicators != null || _targetIndicatorsSearched)
                return targetIndicators;

            // The presenter usually sits beside the Combat2Battlefield instance rather than above it, so
            // look under this object, then beside the slot views, then anywhere in the loaded scenes.
            _targetIndicatorsSearched = true;
            targetIndicators = GetComponentInChildren<CombatTargetIndicatorPresenter>(true);
            if (targetIndicators == null)
            {
                foreach (Combat2ChainlingView view in _viewById.Values)
                {
                    Transform battlefieldRoot = view != null ? view.transform.parent : null;
                    targetIndicators = battlefieldRoot != null
                        ? battlefieldRoot.GetComponentInChildren<CombatTargetIndicatorPresenter>(true)
                        : null;
                    if (targetIndicators != null)
                        break;
                }
            }
            if (targetIndicators == null)
                targetIndicators = FindFirstObjectByType<CombatTargetIndicatorPresenter>(FindObjectsInactive.Include);
            // Not found before the slot views registered: try again on the next call.
            _targetIndicatorsSearched = targetIndicators != null || _viewById.Count > 0;
            return targetIndicators;
        }
    }
}
