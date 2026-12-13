using System;
using UnityEngine;

/// <summary>
/// Shared round-robin cursor over a pool of dialogue entries.
/// The cursor is stored in PlayerPrefs under the caller's key, so each pool keeps its own place.
/// </summary>
public static class DialogueRoundRobin
{
    /// <summary>
    /// Returns the next eligible index at or after the stored cursor, wrapping around,
    /// and advances the cursor past it. Returns -1 when no entry is eligible.
    /// </summary>
    public static int PickNextIndex(int count, string prefKey, Func<int, bool> isEligible = null)
    {
        if (count <= 0 || string.IsNullOrEmpty(prefKey))
            return -1;

        int index = PlayerPrefs.GetInt(prefKey, 0);
        if (index < 0)
            index = 0;

        for (int i = 0; i < count; i++)
        {
            int candidate = (index + i) % count;
            if (isEligible != null && !isEligible(candidate))
                continue;

            PlayerPrefs.SetInt(prefKey, candidate + 1);
            PlayerPrefs.Save();
            return candidate;
        }

        return -1;
    }

    public static void Reset(string prefKey)
    {
        if (string.IsNullOrEmpty(prefKey))
            return;

        PlayerPrefs.DeleteKey(prefKey);
        PlayerPrefs.Save();
    }
}
