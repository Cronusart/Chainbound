using System;
using System.Collections;
using UnityEngine;

/// <summary>
/// Opens the Player Menu (at its hub) or closes it. Opening respects the scene and availability gates; when the menu
/// can't open, the step jumps to <see cref="failedLabel"/> so the beat can carry on without it.
/// </summary>
[CreateAssetMenu(fileName = "Step_SetPlayerMenuOpen", menuName = "Chainbound/Narrative/Steps/Menu/Open or Close Player Menu")]
public sealed class Step_SetPlayerMenuOpen : SequenceStep
{
    [SerializeField] private bool open = true;
    [Tooltip("Open only: label to jump to when the menu can't open here. Empty: the step fails.")]
    [SerializeField] private string failedLabel = "";
    [Tooltip("Seconds to wait for the menu's open or close animation to settle.")]
    [SerializeField] private float settleSeconds = 1.5f;

    public override IEnumerator Execute(SequenceContext context, Action<StepOutcome> onComplete)
    {
        SignalJam.UI.MenuNavigation.PersistentPlayerMenuHost host = PlayerMenuSteps.FindHost();
        SignalJam.UI.MenuNavigation.PlayerMenuController direct = host == null ? PlayerMenuSteps.FindMenu() : null;
        if (open)
        {
            if (host != null) host.OpenMenu();
            else if (direct != null) direct.Open();
        }
        else
        {
            if (host != null) host.CloseMenu();
            else if (direct != null) direct.Close();
        }

        float waited = 0f;
        while (PlayerMenuSteps.IsMenuOpen() != open && waited < settleSeconds)
        {
            waited += Time.unscaledDeltaTime;
            yield return null;
        }

        if (PlayerMenuSteps.IsMenuOpen() == open)
        {
            onComplete?.Invoke(StepOutcome.Success(open ? "Player menu opened." : "Player menu closed."));
            yield break;
        }

        if (open && PlayerMenuSteps.Jump(context, failedLabel))
        {
            onComplete?.Invoke(StepOutcome.Success("Player menu couldn't open; jumped to " + failedLabel + "."));
            yield break;
        }

        onComplete?.Invoke(open
            ? StepOutcome.Failed("The player menu couldn't open here.")
            : StepOutcome.Success("Player menu was not open."));
    }
}
