using System;
using UnityEngine;

namespace SignalJam.UI.MenuNavigation
{
    public enum ArenaKind
    {
        Casual,
        Cup,
        Ranked,
        Tournament,
    }

    [Serializable]
    public sealed class ArenaKindStyle
    {
        public string kind = "casual";
        public string badge = "Play now";
        public Color accent = new Color(1f, 0.58f, 0.16f, 1f);
    }

    [Serializable]
    public sealed class ArenaModeTagline
    {
        public string modeId = "casual";
        public string tagline = "Open battles. Any one to three chainlings. No rating.";
    }

    [Serializable]
    public sealed class ArenaLockedPreview
    {
        public string kind = "ranked";
        public string displayName = "Ranked";
        public string summary = "A rated season ladder. Coming soon.";
    }

    /// <summary>
    /// Client-only presentation for the arena menu. It does not change the matchmaking hash.
    /// </summary>
    [CreateAssetMenu(fileName = "ArenaEntryConfig", menuName = "Chainbound/UI/Arena Entry Config")]
    public sealed class ArenaEntryConfigSO : ScriptableObject
    {
        public float leaveGraceSeconds = 8f;
        public ArenaKindStyle[] kinds = Array.Empty<ArenaKindStyle>();
        public ArenaModeTagline[] taglines = Array.Empty<ArenaModeTagline>();
        public ArenaLockedPreview[] locked = Array.Empty<ArenaLockedPreview>();

        public static ArenaEntryConfigSO CreateRuntimeDefault()
        {
            var config = CreateInstance<ArenaEntryConfigSO>();
            config.hideFlags = HideFlags.HideAndDontSave;
            config.ApplyDefaults();
            return config;
        }

        private void OnEnable()
        {
            if (locked == null || locked.Length == 0 || kinds == null || kinds.Length == 0)
                ApplyDefaults();
        }

        public void ApplyDefaults()
        {
            leaveGraceSeconds = leaveGraceSeconds > 0f ? leaveGraceSeconds : 8f;
            kinds = new[]
            {
                new ArenaKindStyle { kind = "casual", badge = "Play now", accent = new Color(1f, 0.58f, 0.16f, 1f) },
                new ArenaKindStyle { kind = "cup", badge = "Event", accent = new Color(0.95f, 0.45f, 0.22f, 1f) },
                new ArenaKindStyle { kind = "ranked", badge = "Coming soon", accent = new Color(0.45f, 0.48f, 0.52f, 1f) },
                new ArenaKindStyle { kind = "tournament", badge = "Coming soon", accent = new Color(0.45f, 0.48f, 0.52f, 1f) },
            };
            if (taglines == null || taglines.Length == 0)
            {
                taglines = new[]
                {
                    new ArenaModeTagline(),
                };
            }
            locked = new[]
            {
                new ArenaLockedPreview(),
                new ArenaLockedPreview
                {
                    kind = "tournament",
                    displayName = "Tournament",
                    summary = "Bracket events. Coming soon.",
                },
            };
        }

        public ArenaKindStyle StyleFor(string kind)
        {
            if (kinds != null)
            {
                for (int i = 0; i < kinds.Length; i++)
                {
                    if (kinds[i] != null && string.Equals(kinds[i].kind, kind, StringComparison.OrdinalIgnoreCase))
                        return kinds[i];
                }
            }
            return new ArenaKindStyle();
        }

        public string TaglineFor(string modeId, string fallback)
        {
            if (taglines != null)
            {
                for (int i = 0; i < taglines.Length; i++)
                {
                    if (taglines[i] != null && string.Equals(taglines[i].modeId, modeId, StringComparison.Ordinal))
                        return taglines[i].tagline;
                }
            }
            return fallback ?? string.Empty;
        }
    }
}
