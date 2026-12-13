using Chainbound.Combat;
using UnityEngine;

/// <summary>
/// Checks the offer named by a sequence variable (set by Step_ResolveStarterOffer): Owned (the variant is in the
/// wallet's cosmetics) or Live (released, or forced live in a dev build, and something can sell it).
/// </summary>
[CreateAssetMenu(fileName = "Condition_Offer", menuName = "Chainbound/Narrative/Conditions/Offer")]
public class ConditionOffer : SequenceCondition
{
    public enum Check
    {
        Owned = 0,
        Live = 1,
    }

    [SerializeField] private OfferCatalogSO catalog;
    [SerializeField] private string offerIdVariable = Step_ResolveStarterOffer.OfferIdVariable;
    [SerializeField] private Check check = Check.Owned;

    public override bool Evaluate(SequenceContext context)
    {
        if (catalog == null || context == null || !context.HasVariable(offerIdVariable))
            return false;
        object id = context.GetVariable(offerIdVariable);
        OfferCatalogSO.Offer offer = id != null ? catalog.ById(id.ToString()) : null;
        return check == Check.Owned ? OfferRuntime.IsOwned(offer) : OfferRuntime.IsLive(offer);
    }

    public override bool Validate()
    {
        if (catalog == null)
        {
            Debug.LogWarning("[ConditionOffer] No offer catalog.");
            return false;
        }

        return true;
    }
}
