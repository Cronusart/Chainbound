using Chainbound.Combat;
using UnityEngine;

/// <summary>True when the player's RAM balance (the shared balance store) is at least an amount or a variable's value.</summary>
[CreateAssetMenu(fileName = "Condition_RamBalanceAtLeast", menuName = "Chainbound/Narrative/Conditions/RAM Balance At Least")]
public class ConditionRamBalanceAtLeast : SequenceCondition
{
    [SerializeField] private int amount;
    [Tooltip("Optional sequence variable with the amount (e.g. offer_price); wins over the number above.")]
    [SerializeField] private string amountVariable = "";

    public override bool Evaluate(SequenceContext context)
    {
        long needed = amount;
        if (!string.IsNullOrWhiteSpace(amountVariable) && context != null && context.HasVariable(amountVariable))
        {
            object value = context.GetVariable(amountVariable);
            if (value != null && long.TryParse(value.ToString(), out long fromVariable))
                needed = fromVariable;
        }

        return Balance() >= needed;
    }

    public static long Balance()
    {
        GameSessionContext session = GameSessionContext.Instance;
        string profileId = session != null ? session.PlayerProfileId : "";
        return !string.IsNullOrWhiteSpace(profileId) && PlayerRamBalanceStore.TryGet(profileId, out long balance) ? balance : 0L;
    }
}
