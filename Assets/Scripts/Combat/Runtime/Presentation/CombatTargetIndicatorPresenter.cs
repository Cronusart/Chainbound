using System.Collections.Generic;
using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// Targeting arrows over the battlefield. Sits on the TargetIndicators object in Combat2Battlefield:
    /// the flipbook frames, frame rates, placement offset and open/confirm timings are edited here, and the
    /// inactive Template child is the layout every arrow is cloned from.
    /// </summary>
    [DisallowMultipleComponent]
    public class CombatTargetIndicatorPresenter : MonoBehaviour
    {
        /// <summary>Where one arrow goes: the anchor it follows and what it shows.</summary>
        public struct Placement
        {
            public CombatTargetIndicatorRequest request;
            /// <summary>Followed every frame; when null the arrow stays at fallbackPosition.</summary>
            public Transform anchor;
            public Vector3 fallbackPosition;
            /// <summary>When set and Fit To Sprite Top is on, the arrow's height follows this Chainling's art.</summary>
            public CombatChainlingVisual fitVisual;
        }

        [Header("Template")]
        [Tooltip("Inactive child cloned for each targeted Chainling. Edit its Arrow / Matchup / BreakLabel children to change the layout.")]
        [SerializeField] private CombatTargetIndicatorView template;

        [Header("Arrow Flipbooks")]
        [Tooltip("Red: damaging moves.")]
        [SerializeField] private Sprite[] damageArrowFrames = new Sprite[0];
        [Tooltip("Green: moves that restore HP to the target.")]
        [SerializeField] private Sprite[] healArrowFrames = new Sprite[0];
        [Tooltip("Yellow: buffs, debuffs, walls and other utility.")]
        [SerializeField] private Sprite[] utilityArrowFrames = new Sprite[0];
        [Tooltip("Ghost: targets hit indirectly (spread around a Focus pick, a bounce).")]
        [SerializeField] private Sprite[] splashArrowFrames = new Sprite[0];
        [SerializeField, Min(0f)] private float arrowFramesPerSecond = 10f;

        [Header("Matchup Flipbooks")]
        [Tooltip("Above a damage arrow when the attack is strong against the target.")]
        [SerializeField] private Sprite[] strongMatchupFrames = new Sprite[0];
        [Tooltip("Above a damage arrow when the target resists the attack.")]
        [SerializeField] private Sprite[] weakMatchupFrames = new Sprite[0];
        [SerializeField, Min(0f)] private float matchupFramesPerSecond = 10f;

        [Header("Placement")]
        [Tooltip("On: the arrow sits just above the top of the Chainling's visible art (its first idle frame), so short species don't get a gap. Off: it sits on the slot's TargetIndicatorAnchor.")]
        [SerializeField] private bool fitToSpriteTop = true;
        [Tooltip("Gap between the top of the art and the arrow when fitting, in world units.")]
        [SerializeField] private float spriteTopPadding = 0.3f;
        [Tooltip("World offset added after placement. Per-slot positions live on each slot's TargetIndicatorAnchor.")]
        [SerializeField] private Vector3 anchorOffset = Vector3.zero;

        [Header("Motion")]
        [SerializeField] private CombatTargetIndicatorMotion motion = new CombatTargetIndicatorMotion();

        private readonly Dictionary<string, CombatTargetIndicatorView> _live = new Dictionary<string, CombatTargetIndicatorView>(4);
        private readonly Stack<CombatTargetIndicatorView> _pool = new Stack<CombatTargetIndicatorView>(4);
        private readonly HashSet<string> _wanted = new HashSet<string>();
        private readonly List<string> _scratch = new List<string>(4);

        public CombatTargetIndicatorMotion Motion => motion;
        public int LiveCount => _live.Count;

        private void Awake()
        {
            if (template != null)
                template.gameObject.SetActive(false);
        }

        /// <summary>
        /// Show exactly these arrows. New targets open with the drop-in tween; targets that drop out fade
        /// away; a target whose colour changes keeps its arrow and gets a scale punch.
        /// </summary>
        public void Sync(IReadOnlyList<Placement> placements, Camera camera)
        {
            _wanted.Clear();
            if (placements != null)
            {
                for (int i = 0; i < placements.Count; i++)
                {
                    if (!string.IsNullOrEmpty(placements[i].request.instanceId))
                        _wanted.Add(placements[i].request.instanceId);
                }
            }

            _scratch.Clear();
            foreach (KeyValuePair<string, CombatTargetIndicatorView> pair in _live)
            {
                if (!_wanted.Contains(pair.Key))
                    _scratch.Add(pair.Key);
            }
            for (int i = 0; i < _scratch.Count; i++)
                Release(_scratch[i], confirm: false);

            if (placements == null || template == null)
                return;

            int opened = 0;
            for (int i = 0; i < placements.Count; i++)
            {
                Placement placement = placements[i];
                CombatTargetIndicatorRequest request = placement.request;
                if (string.IsNullOrEmpty(request.instanceId))
                    continue;

                Sprite[] matchupFrames = ResolveMatchupFrames(request);
                bool hasMatchup = matchupFrames != null && matchupFrames.Length > 0;
                if (_live.TryGetValue(request.instanceId, out CombatTargetIndicatorView view) && view != null)
                {
                    bool intentChanged = view.Intent != request.intent;
                    bool matchupAppeared = hasMatchup && view.Relation != request.relation;
                    view.Bind(placement.anchor, placement.fallbackPosition, anchorOffset, camera,
                        fitToSpriteTop ? placement.fitVisual : null, spriteTopPadding);
                    view.SetVisuals(request, ResolveArrowFrames(request.intent), arrowFramesPerSecond,
                        matchupFrames, matchupFramesPerSecond);
                    if (intentChanged)
                        view.PlaySwapPunch(motion);
                    if (matchupAppeared)
                        view.PlayMatchupOpen(motion, 0f);
                    continue;
                }

                view = Acquire();
                view.Bind(placement.anchor, placement.fallbackPosition, anchorOffset, camera,
                        fitToSpriteTop ? placement.fitVisual : null, spriteTopPadding);
                view.SetVisuals(request, ResolveArrowFrames(request.intent), arrowFramesPerSecond,
                    matchupFrames, matchupFramesPerSecond);
                view.PlayOpen(motion, opened * motion.openStagger, hasMatchup);
                _live[request.instanceId] = view;
                opened++;
            }
        }

        /// <summary>Target(s) confirmed: every open arrow bounces, then closes.</summary>
        public void ConfirmAll()
        {
            _scratch.Clear();
            _scratch.AddRange(_live.Keys);
            for (int i = 0; i < _scratch.Count; i++)
                Release(_scratch[i], confirm: true);
        }

        /// <summary>Fade out every open arrow. Arrows already playing their confirm bounce finish it.</summary>
        public void HideAll(bool instant = false)
        {
            _scratch.Clear();
            _scratch.AddRange(_live.Keys);
            for (int i = 0; i < _scratch.Count; i++)
            {
                if (instant && _live.TryGetValue(_scratch[i], out CombatTargetIndicatorView view) && view != null)
                {
                    _live.Remove(_scratch[i]);
                    Return(view);
                    continue;
                }
                Release(_scratch[i], confirm: false);
            }
        }

        public Sprite[] ResolveArrowFrames(CombatTargetIntent intent)
        {
            switch (intent)
            {
                case CombatTargetIntent.Damage: return damageArrowFrames;
                case CombatTargetIntent.Heal: return healArrowFrames;
                case CombatTargetIntent.Splash: return splashArrowFrames;
                default: return utilityArrowFrames;
            }
        }

        private Sprite[] ResolveMatchupFrames(CombatTargetIndicatorRequest request)
        {
            if (request.intent != CombatTargetIntent.Damage && request.intent != CombatTargetIntent.Splash)
                return null;
            switch (request.relation)
            {
                case ChemistryRelation.Advantage: return strongMatchupFrames;
                case ChemistryRelation.Resisted: return weakMatchupFrames;
                default: return null;
            }
        }

        private void Release(string id, bool confirm)
        {
            if (!_live.TryGetValue(id, out CombatTargetIndicatorView view))
                return;
            _live.Remove(id);
            if (view == null)
                return;

            if (confirm)
                view.PlayConfirm(motion, () => Return(view));
            else
                view.PlayHide(motion, () => Return(view));
        }

        private CombatTargetIndicatorView Acquire()
        {
            while (_pool.Count > 0)
            {
                CombatTargetIndicatorView pooled = _pool.Pop();
                if (pooled != null)
                    return pooled;
            }

            CombatTargetIndicatorView clone = Instantiate(template, transform);
            clone.name = "TargetIndicator";
            return clone;
        }

        private void Return(CombatTargetIndicatorView view)
        {
            if (view == null)
                return;
            view.ResetToRest();
            _pool.Push(view);
        }
    }
}
