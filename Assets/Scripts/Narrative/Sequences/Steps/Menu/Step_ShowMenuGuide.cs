using System;
using System.Collections;
using SignalJam.UI.MenuNavigation;
using UnityEngine;

/// <summary>
/// Points at a spot in the Player Menu (a MenuGuideAnchor id such as hub.ram_shop) with a pulsing frame and a caption,
/// or hides the pointer. The pointer follows the anchor and only shows while it is on screen; it never blocks input.
/// </summary>
[CreateAssetMenu(fileName = "Step_ShowMenuGuide", menuName = "Chainbound/Narrative/Steps/Menu/Show Menu Guide")]
public sealed class Step_ShowMenuGuide : SequenceStep
{
    [SerializeField] private bool show = true;
    [SerializeField] private string anchorId = "hub.ram_shop";
    [Tooltip("Short caption beside the pointer, e.g. RAM SHOP. Dialogue tokens resolve.")]
    [SerializeField] private string caption = "";

    public override IEnumerator Execute(SequenceContext context, Action<StepOutcome> onComplete)
    {
        MenuNarrativeOverlay overlay = PlayerMenuSteps.FindOverlay();
        if (overlay == null)
        {
            // A missing overlay must never stall a tutorial; the beat still works without the pointer.
            onComplete?.Invoke(StepOutcome.Success("No menu overlay; guide skipped."));
            yield break;
        }

        if (show)
            overlay.ShowGuide(anchorId, DialogueTextTokens.Resolve(caption ?? ""));
        else
            overlay.HideGuide();
        onComplete?.Invoke(StepOutcome.Success(show ? "Guide on " + anchorId + "." : "Guide hidden."));
        yield return null;
    }
}
