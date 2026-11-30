using System;
using System.Text;
using System.Threading.Tasks;
using UnityEngine;

namespace Chainbound.Combat
{
    public class EditorMockWalletProvider : MonoBehaviour, IWalletProvider, IWalletSignInProvider, IEditorOnlyAccountProvider
    {
        [SerializeField] private WalletProviderType providerType = WalletProviderType.Phantom;
        [SerializeField] private string mockPublicKey = "11111111111111111111111111111111";
        [SerializeField] private bool available = true;
        [Tooltip("Answer New Game with one mock Sign-In With Solana approval instead of connect + sign.")]
        [SerializeField] private bool supportsSignIn;

        public WalletProviderType ProviderType => providerType;
        public bool IsAvailable => available && Application.isEditor;
        public bool IsConnected { get; private set; }
        public string PublicKey { get; private set; } = "";
        public bool SupportsSignIn => supportsSignIn && IsAvailable;
        public string SignInDomain => "localhost";

        public event Action<WalletConnectResult> OnWalletConnected;
        public event Action OnWalletDisconnected;

        public Task<WalletConnectResult> ConnectAsync()
        {
            IsConnected = true;
            PublicKey = mockPublicKey;
            var result = new WalletConnectResult
            {
                success = true,
                providerType = providerType,
                walletPublicKey = PublicKey,
            };
            OnWalletConnected?.Invoke(result);
            return Task.FromResult(result);
        }

        public Task<WalletSignInResult> SignInAsync(WalletSignInRequest request)
        {
            IsConnected = true;
            PublicKey = mockPublicKey;
            string message = SiwsMessage.Build(request, PublicKey);
            OnWalletConnected?.Invoke(new WalletConnectResult
            {
                success = true,
                providerType = providerType,
                walletPublicKey = PublicKey,
            });
            return Task.FromResult(new WalletSignInResult
            {
                success = true,
                providerType = providerType,
                walletPublicKey = PublicKey,
                signedMessage = message,
                signature = MockSignature(Encoding.UTF8.GetBytes(message)),
            });
        }

        public Task DisconnectAsync()
        {
            IsConnected = false;
            PublicKey = "";
            OnWalletDisconnected?.Invoke();
            return Task.CompletedTask;
        }

        public Task<byte[]> SignMessageAsync(byte[] messageBytes)
        {
            return Task.FromResult(MockSignature(messageBytes));
        }

        private static byte[] MockSignature(byte[] messageBytes)
        {
            string payload = Convert.ToBase64String(messageBytes ?? Array.Empty<byte>());
            return Encoding.UTF8.GetBytes("editor_mock_signature:" + payload);
        }
    }
}
