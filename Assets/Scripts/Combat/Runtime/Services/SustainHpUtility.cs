namespace Chainbound.Combat
{
    public static class SustainHpUtility
    {
        public static int ResolveAnchor(
            ChainlingInstance chainling,
            CombatResolverConfigSO config = null)
        {
            if (chainling == null)
                return 0;

            config = config != null ? config : BalanceConfigRuntime.ResolverConfig;
            return config != null && config.sustainAnchor == SustainAnchor.Max
                ? chainling.EffectiveMaxHP
                : chainling.CoreMaxHP;
        }
    }
}
