using System;
using System.Reflection;
using System.Threading.Tasks;
using NUnit.Framework;

namespace Chainbound.Combat.Tests
{
    public sealed class SolanaRpcServiceMainThreadTests
    {
        [Test]
        public void AuthenticatedProxy_GenesisProbeUsesPublicClusterRpc()
        {
            var credentials = new SolanaRpcProxyCredentials(
                "publishable-key",
                "https://project.supabase.co/functions/v1");
            const string proxy = "https://project.supabase.co/functions/v1/solana_rpc_proxy";

            Assert.AreEqual(
                SolanaRpcService.DevnetPublicRpcEndpoint,
                SolanaRpcService.ResolveGenesisProbeEndpoint(proxy, "devnet", credentials));
            Assert.AreEqual(
                SolanaRpcService.MainnetPublicRpcEndpoint,
                SolanaRpcService.ResolveGenesisProbeEndpoint(proxy, " MAINNET-BETA ", credentials));
            Assert.AreEqual(
                SolanaRpcService.DevnetPublicRpcEndpoint,
                SolanaRpcService.ResolveGenesisProbeEndpoint(
                    SolanaRpcService.DevnetPublicRpcEndpoint,
                    "devnet",
                    credentials));

            const string foreignProxy = "https://evil.example/functions/v1/solana_rpc_proxy";
            Assert.AreEqual(
                foreignProxy,
                SolanaRpcService.ResolveGenesisProbeEndpoint(foreignProxy, "devnet", credentials));
        }

        [Test]
        public void CredentialsConstructor_DoesNotLoadUnityAssetsOffMainThread()
        {
            Task.Run(() =>
            {
                using (var rpc = new SolanaRpcService(
                    "https://api.devnet.solana.com",
                    new SolanaRpcProxyCredentials(
                        "publishable-key",
                        "https://example.supabase.co/functions/v1")))
                {
                    Assert.NotNull(rpc);
                }
            }).GetAwaiter().GetResult();
        }

        [Test]
        public void ProxyCredentials_StillFailClosedOffMainThread()
        {
            string previous = ReadAccessToken();
            try
            {
                WriteAccessToken("");
                InvalidOperationException missingSession = Assert.Throws<InvalidOperationException>(() =>
                    Task.Run(async () =>
                    {
                        using (var rpc = new SolanaRpcService(
                            "https://project.supabase.co/functions/v1/solana_rpc_proxy",
                            new SolanaRpcProxyCredentials(
                                "publishable-key",
                                "https://project.supabase.co/functions/v1")))
                            await rpc.GetGenesisHashAsync().ConfigureAwait(false);
                    }).GetAwaiter().GetResult());
                StringAssert.Contains("Authenticated profile session is required", missingSession.Message);
                StringAssert.DoesNotContain("main thread", missingSession.Message);

                WriteAccessToken("session-token");
                InvalidOperationException missingKey = Assert.Throws<InvalidOperationException>(() =>
                    Task.Run(async () =>
                    {
                        using (var rpc = new SolanaRpcService(
                            "https://project.supabase.co/functions/v1/solana_rpc_proxy",
                            new SolanaRpcProxyCredentials(
                                "   ",
                                "https://project.supabase.co/functions/v1")))
                            await rpc.GetGenesisHashAsync().ConfigureAwait(false);
                    }).GetAwaiter().GetResult());
                StringAssert.Contains("publishable key is unavailable", missingKey.Message);
                StringAssert.DoesNotContain("main thread", missingKey.Message);
            }
            finally
            {
                WriteAccessToken(previous);
            }
        }

        private static string ReadAccessToken()
        {
            return (string)AccessTokenProperty().GetValue(null);
        }

        private static void WriteAccessToken(string value)
        {
            MethodInfo setter = AccessTokenProperty().GetSetMethod(true);
            Assert.NotNull(setter, "SupabaseAuthSessionContext.AccessToken setter was not found.");
            setter.Invoke(null, new object[] { value ?? "" });
        }

        private static PropertyInfo AccessTokenProperty()
        {
            PropertyInfo property = typeof(SupabaseAuthSessionContext).GetProperty(
                "AccessToken",
                BindingFlags.Public | BindingFlags.Static);
            Assert.NotNull(property);
            return property;
        }
    }
}
