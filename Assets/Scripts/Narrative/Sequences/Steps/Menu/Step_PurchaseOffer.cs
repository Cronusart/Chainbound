using System;
using System.Collections;
using System.Threading.Tasks;
using Chainbound.Combat;
using UnityEngine;

/// <summary>
/// Buys the offer named by a sequence variable through <see cref="OfferRuntime"/> and stores the result in a variable:
/// purchased, insufficient, unavailable or failed. It never fails the sequence: the offer sequence branches on the
/// result (back to the offer, "try later", thanks). Release builds answer "unavailable" until skins can be bought.
/// </summary>
[CreateAssetMenu(fileName = "Step_PurchaseOffer", menuName = "Chainbound/Narrative/Steps/Offers/Purchase Offer")]
public sealed class Step_PurchaseOffer : SequenceStep
{
    public const string ResultVariable = "offer_result";

    [SerializeField] private OfferCatalogSO catalog;
    [SerializeField] private string offerIdVariable = Step_ResolveStarterOffer.OfferIdVariable;
    [SerializeField] private string resultVariable = ResultVariable;
    [SerializeField] private float timeoutSeconds = 30f;

    public override IEnumerator Execute(SequenceContext context, Action<StepOutcome> onComplete)
    {
        OfferCatalogSO.Offer offer = Resolve(context);
        OfferPurchaseResult result = OfferPurchaseResult.Unavailable;
        if (offer != null && OfferRuntime.IsLive(offer))
        {
            Task<OfferPurchaseResult> purchase = OfferRuntime.Purchases.PurchaseAsync(offer);
            float waited = 0f;
            while (!purchase.IsCompleted && waited < timeoutSeconds)
            {
                waited += Time.unscaledDeltaTime;
                yield return null;
            }

            result = !purchase.IsCompleted || purchase.IsFaulted || purchase.IsCanceled
                ? OfferPurchaseResult.Failed
                : purchase.Result;
        }

        string value = result.ToString().ToLowerInvariant();
        context?.SetVariable(resultVariable, value);
        onComplete?.Invoke(StepOutcome.Success("Offer purchase: " + value + "."));
    }

    private OfferCatalogSO.Offer Resolve(SequenceContext context)
    {
        if (catalog == null || context == null || !context.HasVariable(offerIdVariable))
            return null;
        object id = context.GetVariable(offerIdVariable);
        return id != null ? catalog.ById(id.ToString()) : null;
    }
}
