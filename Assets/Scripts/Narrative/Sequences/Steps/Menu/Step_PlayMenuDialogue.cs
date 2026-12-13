using System;
using System.Collections;
using SignalJam.UI.MenuNavigation;
using UnityEngine;

/// <summary>
/// Plays a dialogue's lines on the Player Menu's overlay while the menu stays open (world dialogue would close it).
/// A or a tap advances; the menu's buttons don't react meanwhile. If the menu closes mid-dialogue the step ends there,
/// or jumps to <see cref="closedLabel"/>, so the beat never hangs.
/// </summary>
[CreateAssetMenu(fileName = "Step_PlayMenuDialogue", menuName = "Chainbound/Narrative/Steps/Menu/Play Menu Dialogue")]
public sealed class Step_PlayMenuDialogue : SequenceStep
{
    [SerializeField] private DialogueSequenceSO dialogue;
    [Tooltip("Label to jump to when the menu closes before the last line. Empty: just finish.")]
    [SerializeField] private string closedLabel = "";

    public override IEnumerator Execute(SequenceContext context, Action<StepOutcome> onComplete)
    {
        if (dialogue == null || dialogue.LineCount == 0)
        {
            onComplete?.Invoke(StepOutcome.Failed("Step_PlayMenuDialogue: no dialogue."));
            yield break;
        }

        MenuNarrativeOverlay overlay = PlayerMenuSteps.FindOverlay();
        if (overlay == null || !PlayerMenuSteps.IsMenuOpen())
        {
            // Never stall: without an open menu the line is skipped.
            onComplete?.Invoke(StepOutcome.Success("Menu not open; menu dialogue skipped."));
            yield break;
        }

        for (int i = 0; i < dialogue.LineCount; i++)
        {
            DialogueLine line = dialogue.GetLine(i);
            if (line == null || string.IsNullOrWhiteSpace(line.text))
                continue;

            overlay.Say(line.speakerName, DialogueTextTokens.Resolve(line.text));
            while (overlay.IsSpeaking)
            {
                if (!PlayerMenuSteps.IsMenuOpen())
                {
                    overlay.EndSpeech();
                    if (PlayerMenuSteps.Jump(context, closedLabel))
                        onComplete?.Invoke(StepOutcome.Success("Menu closed mid-dialogue; jumped to " + closedLabel + "."));
                    else
                        onComplete?.Invoke(StepOutcome.Success("Menu closed mid-dialogue."));
                    yield break;
                }

                yield return null;
            }
        }

        onComplete?.Invoke(StepOutcome.Success());
    }

    public override bool Validate()
    {
        if (dialogue == null)
        {
            Debug.LogWarning($"[Step_PlayMenuDialogue] Step '{GetStepName()}' has no dialogue.");
            return false;
        }

        return base.Validate();
    }
}
