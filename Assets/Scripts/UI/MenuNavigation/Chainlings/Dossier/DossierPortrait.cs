using Chainbound.Combat;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// The photo print on a dossier page: plays a Chainling's idle frames on unscaled time (menus pause the game), or
    /// shows its portrait when it has no idle loop.
    /// </summary>
    [DisallowMultipleComponent]
    [RequireComponent(typeof(Image))]
    public sealed class DossierPortrait : MonoBehaviour
    {
        [SerializeField] private Image image;
        [Tooltip("Used when the visual profile has no idle frame rate.")]
        [SerializeField, Min(0.5f)] private float fallbackFps = 4f;

        private Sprite[] frames = new Sprite[0];
        private float framesPerSecond;
        private float clock;
        private int frame;

        public bool HasFrames => frames.Length > 0;

        private void Awake()
        {
            if (image == null)
                image = GetComponent<Image>();
        }

        /// <summary>The idle loop of the profile, or its portrait; clears the photo when neither exists.</summary>
        public void Show(CombatVisualProfileSO profile)
        {
            if (image == null)
                image = GetComponent<Image>();

            frames = CollectFrames(profile);
            framesPerSecond = profile != null && profile.idleFPS > 0f ? profile.idleFPS : fallbackFps;
            clock = 0f;
            frame = 0;
            ApplyFrame();
        }

        public void Clear()
        {
            frames = new Sprite[0];
            ApplyFrame();
        }

        private void Update()
        {
            if (frames.Length < 2 || framesPerSecond <= 0f)
                return;

            clock += Time.unscaledDeltaTime;
            float step = 1f / framesPerSecond;
            if (clock < step)
                return;

            clock %= step;
            frame = (frame + 1) % frames.Length;
            ApplyFrame();
        }

        private void ApplyFrame()
        {
            if (image == null)
                return;

            Sprite sprite = frames.Length > 0 ? frames[Mathf.Clamp(frame, 0, frames.Length - 1)] : null;
            image.sprite = sprite;
            image.enabled = sprite != null;
            image.preserveAspect = true;
        }

        private static Sprite[] CollectFrames(CombatVisualProfileSO profile)
        {
            if (profile == null)
                return new Sprite[0];

            SpriteAnimationSequence idle = profile.idleSequence;
            int count = 0;
            for (int i = 0; idle != null && i < idle.Length; i++)
            {
                if (idle[i] != null)
                    count++;
            }

            if (count > 0)
            {
                var result = new Sprite[count];
                int write = 0;
                for (int i = 0; i < idle.Length; i++)
                {
                    if (idle[i] != null)
                        result[write++] = idle[i];
                }

                return result;
            }

            return profile.portrait != null ? new[] { profile.portrait } : new Sprite[0];
        }
    }
}
