using System;
using System.Collections;
using SignalJam.UI.MenuNavigation;
using UnityEngine;

/// <summary>
/// Opens the RAM shop for a reason, e.g. Rog's variant: the shop lands on the cheapest pack that covers the target
/// (minus what the player has), stamps it "COVERS IT" and shows a banner. B or CLOSE in a shop opened this way closes
/// the whole menu, so the sequence can carry on after a Step_WaitForPlayerMenu (Closed).
/// </summary>
[CreateAssetMenu(fileName = "Step_OpenRamShop", menuName = "Chainbound/Narrative/Steps/Menu/Open RAM Shop")]
public sealed class Step_OpenRamShop : SequenceStep
{
    [Tooltip("RAM the player is trying to reach. Ignored when the variable below holds a number.")]
    [SerializeField] private int targetRam;
    [Tooltip("Optional sequence variable holding the target (e.g. offer_price).")]
    [SerializeField] private string targetRamVariable = "";
    [Tooltip("Catalog SKU to land on instead of the covering pack. Usually empty.")]
    [SerializeField] private string preselectSku = "";
    [Tooltip("Banner line; dialogue tokens such as {starterSpecies} resolve.")]
    [SerializeField] private string reasonLine = "";
    [SerializeField] private string speakerName = "";
    [Tooltip("Label to jump to when the shop can't open (locked, or the menu is blocked here). Empty: the step fails.")]
    [SerializeField] private string failedLabel = "";

    public override IEnumerator Execute(SequenceContext context, Action<StepOutcome> onComplete)
    {
        PlayerMenuController menu = PlayerMenuSteps.FindMenu();
        int target = targetRam;
        if (!string.IsNullOrWhiteSpace(targetRamVariable) && context != null && context.HasVariable(targetRamVariable))
        {
            object value = context.GetVariable(targetRamVariable);
            if (value != null && int.TryParse(value.ToString(), out int fromVariable))
                target = fromVariable;
        }

        if (menu != null)
        {
            menu.OpenRamShop(new RamShopOpenRequest
            {
                Source = RamShopOpenRequest.SourceNarrative,
                TargetRam = Mathf.Max(0, target),
                PreselectSku = preselectSku ?? "",
                ReasonLine = DialogueTextTokens.Resolve(reasonLine ?? ""),
                SpeakerName = speakerName ?? "",
            });
        }

        float waited = 0f;
        while (!PlayerMenuSteps.IsScreenShowing(RamShopScreen.RamShopScreenId) && waited < 1.5f)
        {
            waited += Time.unscaledDeltaTime;
            yield return null;
        }

        if (PlayerMenuSteps.IsScreenShowing(RamShopScreen.RamShopScreenId))
        {
            onComplete?.Invoke(StepOutcome.Success("RAM shop open."));
            yield break;
        }

        if (PlayerMenuSteps.Jump(context, failedLabel))
        {
            onComplete?.Invoke(StepOutcome.Success("RAM shop couldn't open; jumped to " + failedLabel + "."));
            yield break;
        }

        onComplete?.Invoke(StepOutcome.Failed("The RAM shop couldn't open."));
    }
}
