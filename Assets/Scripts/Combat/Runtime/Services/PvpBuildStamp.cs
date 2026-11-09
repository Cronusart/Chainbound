using System;
using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// Pairing stamp shared by the Editor and device builds. It is a SHA-256 content hash over the
    /// casual ruleset, the move, species, status, chemistry and modifier data the resolver reads,
    /// and the resolver source (see PvpBuildStampGenerator in the Combat Editor assembly).
    /// The Editor computes it live. A player build reads the copy the generator writes to
    /// Resources just before every build, so both sides hash the same tree the same way.
    /// Application.buildGUID is not used: it is a new value on every player build.
    /// </summary>
    public static class PvpBuildStamp
    {
        /// <summary>Resources path of the copy a player build ships.</summary>
        public const string ResourcePath = "Combat/PvpBuildStamp";

        /// <summary>Returned when no content hash is available. Matchmaking refuses to queue with it.</summary>
        public const string Missing = "unstamped";

#if UNITY_EDITOR
        /// <summary>Set by the Combat Editor assembly on load. Returns the live content hash.</summary>
        public static Func<string> EditorContentHash;
#endif

        private static string baked;

        public static string Current
        {
            get
            {
#if UNITY_EDITOR
                if (EditorContentHash != null)
                {
                    string live = EditorContentHash();
                    if (IsContentHash(live))
                        return live;
                }
#endif
                if (baked == null)
                {
                    TextAsset asset = Resources.Load<TextAsset>(ResourcePath);
                    string text = asset != null ? asset.text.Trim() : string.Empty;
                    baked = IsContentHash(text) ? text : Missing;
                }

                return baked;
            }
        }

        public static bool IsContentHash(string value)
        {
            if (string.IsNullOrEmpty(value) || value.Length != 64)
                return false;
            for (int i = 0; i < value.Length; i++)
            {
                char c = value[i];
                if ((c < '0' || c > '9') && (c < 'a' || c > 'f'))
                    return false;
            }

            return true;
        }
    }
}
