using System;
using System.Collections;
using System.Globalization;
using System.Threading.Tasks;
using Chainbound.Combat;
using UnityEngine;

/// <summary>
/// Works out which variant offer applies to the player's starter and stores it for the steps and conditions after it:
/// the starter's species id and name, the offer id and its RAM price. Reads the session's starter first, then the
/// intro's starter variable. Refreshes the wallet's cosmetics (briefly, never blocking for long) so "already owned"
/// is current. Jumps to <see cref="noOfferLabel"/> when there is no starter or no offer for it.
/// </summary>
[CreateAssetMenu(fileName = "Step_ResolveStarterOffer", menuName = "Chainbound/Narrative/Steps/Offers/Resolve Starter Offer")]
public sealed class Step_ResolveStarterOffer : SequenceStep
{
    public const string SpeciesVariable = "starter_species";
    public const string SpeciesNameVariable = "starter_species_name";
    public const string OfferIdVariable = "offer_id";
    public const string OfferPriceVariable = "offer_price";

    [SerializeField] private OfferCatalogSO catalog;
    [Tooltip("The intro's starter variable, read when the session has no starter.")]
    [SerializeField] private string introSpeciesVariable = "starter_species_id";
    [Tooltip("Label to jump to when there is no starter or no offer for it. Empty: the step fails.")]
    [SerializeField] private string noOfferLabel = "";
    [SerializeField] private float ownershipTimeoutSeconds = 4f;

    public override IEnumerator Execute(SequenceContext context, Action<StepOutcome> onComplete)
    {
        string species = ResolveSpecies(context);
        OfferCatalogSO.Offer offer = catalog != null ? catalog.ForSpecies(species) : null;
        if (offer == null)
        {
            if (PlayerMenuSteps.Jump(context, noOfferLabel))
                onComplete?.Invoke(StepOutcome.Success("No starter offer; jumped to " + noOfferLabel + "."));
            else
                onComplete?.Invoke(StepOutcome.Failed("No starter offer for species '" + species + "'."));
            yield break;
        }

        if (context != null)
        {
            context.SetVariable(SpeciesVariable, offer.speciesId);
            context.SetVariable(SpeciesNameVariable, SpeciesName(offer.speciesId));
            context.SetVariable(OfferIdVariable, offer.offerId);
            context.SetVariable(OfferPriceVariable, offer.ramPrice.ToString(CultureInfo.InvariantCulture));
        }

        GameSessionContext session = GameSessionContext.Instance;
        string wallet = session != null ? session.WalletAddress : "";
        ICosmeticInventoryService cosmetics = FindFirstObjectByType<CoreCosmeticInventoryService>(FindObjectsInactive.Include);
        if (cosmetics != null && !string.IsNullOrWhiteSpace(wallet))
        {
            Task refresh = OfferRuntime.RefreshOwnershipAsync(cosmetics, session.PlayerProfileId, wallet);
            float waited = 0f;
            while (!refresh.IsCompleted && waited < ownershipTimeoutSeconds)
            {
                waited += Time.unscaledDeltaTime;
                yield return null;
            }
        }

        onComplete?.Invoke(StepOutcome.Success(offer.offerId + " for " + offer.speciesId + "."));
    }

    private string ResolveSpecies(SequenceContext context)
    {
        GameSessionContext session = GameSessionContext.Instance;
        if (session != null && !string.IsNullOrWhiteSpace(session.StarterSpeciesId))
            return session.StarterSpeciesId.Trim();
        if (context != null && !string.IsNullOrWhiteSpace(introSpeciesVariable) && context.HasVariable(introSpeciesVariable))
        {
            object value = context.GetVariable(introSpeciesVariable);
            if (value != null && !string.IsNullOrWhiteSpace(value.ToString()))
                return value.ToString().Trim();
        }

        return "";
    }

    /// <summary>"kitsauto" -> "Kitsauto".</summary>
    public static string SpeciesName(string speciesId)
    {
        if (string.IsNullOrWhiteSpace(speciesId))
            return "";
        string id = speciesId.Trim().Replace('_', ' ');
        return CultureInfo.InvariantCulture.TextInfo.ToTitleCase(id.ToLowerInvariant());
    }
}
