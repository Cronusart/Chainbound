using UnityEngine;

/// <summary>
/// Plays the next sequence of a <see cref="DialogueRotationSO"/> on each interaction.
/// Wire <see cref="OnInteract"/> from an InteractableObject or NPCInteractableBinding.
/// </summary>
[DisallowMultipleComponent]
public class DialogueRotationInteraction : MonoBehaviour
{
    [Tooltip("Rotation played by this interaction.")]
    [SerializeField] private DialogueRotationSO rotation;

    [Header("Services (Optional Scene References)")]
    [Tooltip("DialogueService in the scene. Auto-finds if left empty.")]
    [SerializeField] private DialogueService dialogueService;

    [Tooltip("Optional time-of-day source for time-limited entries. Must implement ITimeOfDayService. Auto-resolves TimeOfDayManager when left empty.")]
    [SerializeField] private MonoBehaviour timeOfDaySourceOverride;

    [Tooltip("Optional NPC controller whose interaction behavior runs while the dialogue plays. Auto-finds in parents if left empty.")]
    [SerializeField] private NPCController npcController;

    public DialogueRotationSO Rotation => rotation;

    /// <summary>
    /// Parameterless entry point for UnityEvent wiring.
    /// </summary>
    public void OnInteract()
    {
        if (rotation == null)
        {
            Debug.LogWarning("[DialogueRotationInteraction] No rotation assigned.", this);
            return;
        }

        if (dialogueService == null)
            dialogueService = FindFirstObjectByType<DialogueService>();
        if (npcController == null)
            npcController = GetComponentInParent<NPCController>();

        if (dialogueService == null)
        {
            Debug.LogWarning($"[DialogueRotationInteraction] DialogueService not found; rotation '{rotation.name}' was not played.", this);
            return;
        }

        DialogueSequenceSO dialogue = rotation.PickNext(ResolveTimeOfDayService());
        if (dialogue == null)
            return;

        if (npcController != null && npcController.InteractionBehavior != null)
        {
            NPCInteractionSessionService sessionService = NPCInteractionSessionService.Instance;
            if (sessionService != null)
                sessionService.BeginNormalInteraction(npcController);
        }

        dialogueService.PlayDialogue(dialogue);
    }

    private ITimeOfDayService ResolveTimeOfDayService()
    {
        if (timeOfDaySourceOverride != null)
            return timeOfDaySourceOverride as ITimeOfDayService;

        return TimeOfDayManager.Instance;
    }

    private void OnValidate()
    {
        if (timeOfDaySourceOverride != null && !(timeOfDaySourceOverride is ITimeOfDayService))
        {
            Debug.LogWarning(
                "[DialogueRotationInteraction] Time Of Day Source Override must implement ITimeOfDayService.",
                this);
        }
    }
}
