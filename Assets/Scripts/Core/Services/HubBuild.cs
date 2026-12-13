using Chainbound.Combat;

namespace Chainbound.Hub
{
    public static class HubBuild
    {
        // Online availability and ship ownership are decided by hub_config on this build's backend.
        public static bool Enabled => PlatformContext.ResolveSupabaseConfig() != null;
    }
}
