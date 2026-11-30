using System.Collections.Generic;
using System.Text;

namespace Chainbound.Combat
{
    /// <summary>
    /// Builds the Sign-In With Solana text a wallet signs for a WalletSignInRequest.
    /// Matches createSignInMessageText in @solana/wallet-standard-util and
    /// Supabase/functions/_shared/siws.ts, which parses and verifies it. Real wallets
    /// build this text themselves; the client uses it for editor mocks and tests.
    /// </summary>
    public static class SiwsMessage
    {
        public static string Build(WalletSignInRequest request, string address)
        {
            var message = new StringBuilder();
            message.Append(request.domain).Append(" wants you to sign in with your Solana account:\n");
            message.Append(address ?? "");
            if (!string.IsNullOrEmpty(request.statement))
                message.Append("\n\n").Append(request.statement);

            var fields = new List<string>();
            AddField(fields, "URI", request.uri);
            AddField(fields, "Version", request.version);
            AddField(fields, "Chain ID", request.chainId);
            AddField(fields, "Nonce", request.nonce);
            AddField(fields, "Issued At", request.issuedAt);
            AddField(fields, "Expiration Time", request.expirationTime);
            if (fields.Count > 0)
                message.Append("\n\n").Append(string.Join("\n", fields));

            return message.ToString();
        }

        private static void AddField(List<string> fields, string name, string value)
        {
            if (!string.IsNullOrEmpty(value))
                fields.Add($"{name}: {value}");
        }
    }
}
