using System;
using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// Ordered pool of dialogue sequences played one per interaction, wrapping around.
/// Entries can be limited to time-of-day segments; ineligible entries are skipped in place.
/// Progress is stored per rotation through <see cref="DialogueRoundRobin"/>.
/// </summary>
[CreateAssetMenu(
    fileName = "DialogueRotation",
    menuName = "Chainbound/Narrative/Dialogue/Dialogue Rotation")]
public class DialogueRotationSO : ScriptableObject
{
    public const string PrefKeyPrefix = "SignalJam_DialogueRotation_v1_";

    [Serializable]
    public class Entry
    {
        public DialogueSequenceSO dialogue;

        [Tooltip("Optional time-of-day filter. Empty means the entry is always eligible.")]
        public TimeOfDayPredicate timeOfDay = new TimeOfDayPredicate();
    }

    [Tooltip("Stable key the rotation's progress is saved under (for example the NPC id).")]
    [SerializeField] private string storageKey = "";

    [SerializeField] private List<Entry> entries = new List<Entry>();

    public string StorageKey => storageKey != null ? storageKey.Trim() : "";
    public IReadOnlyList<Entry> Entries => entries;
    public string PrefKey => PrefKeyPrefix + StorageKey;

    public DialogueSequenceSO PickNext(ITimeOfDayService timeOfDayService)
    {
        if (string.IsNullOrEmpty(StorageKey))
        {
            Debug.LogWarning($"[DialogueRotationSO] '{name}' has no storage key; rotation cannot be saved.", this);
            return null;
        }

        int picked = DialogueRoundRobin.PickNextIndex(
            entries.Count,
            PrefKey,
            candidate => IsEligible(entries[candidate], timeOfDayService));
        return picked >= 0 ? entries[picked].dialogue : null;
    }

    public void ResetProgress()
    {
        DialogueRoundRobin.Reset(PrefKey);
    }

    private static bool IsEligible(Entry entry, ITimeOfDayService timeOfDayService)
    {
        return entry != null &&
               entry.dialogue != null &&
               TimeOfDayPredicateUtility.Matches(entry.timeOfDay, timeOfDayService);
    }

    private void OnValidate()
    {
        if (string.IsNullOrWhiteSpace(storageKey))
            Debug.LogWarning($"[DialogueRotationSO] '{name}' needs a storage key.", this);
    }
}
