using System;
using System.Collections.Generic;
using System.Text;
using System.Threading.Tasks;
using NUnit.Framework;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    /// <summary>
    /// New Game wallet proof: one Sign-In With Solana approval when the wallet supports
    /// it, connect + sign message otherwise.
    /// </summary>
    public sealed class WalletSignInFlowTests
    {
        private const string SignedInWallet = "9xQeWvG816bUx9EPjHmaT23yvVM2ZWbrrpZb9PusVFin";
        private const string Domain = "chainbound-pub.chainboundsolana.workers.dev";

        private GameObject root;

        [TearDown]
        public void TearDown()
        {
            if (root != null)
                UnityEngine.Object.DestroyImmediate(root);
        }

        [Test]
        public async Task NewGame_SignInWallet_UsesOneApprovalAndSubmitsSignedSiwsMessage()
        {
            AccountSessionService service = CreateService(out SignInWalletProvider wallet, out FakeGateway gateway);

            PlayerAccountSession session = await service.CreateWalletProfileAsync("siws-test");

            Assert.IsTrue(session.hasSession, session.errorMessage);
            Assert.IsFalse(session.fetchError, session.errorMessage);
            Assert.AreEqual(1, wallet.SignInCalls);
            Assert.AreEqual(0, wallet.ConnectCalls, "Sign-in must not open a separate connect approval.");
            Assert.AreEqual(0, wallet.SignMessageCalls, "Sign-in must not open a separate signature approval.");

            Assert.AreEqual(1, gateway.ChallengeRequests.Count);
            AccountWalletAuthChallengeRequest challenge = gateway.ChallengeRequests[0];
            Assert.AreEqual("siws", challenge.proofFormat);
            Assert.AreEqual(Domain, challenge.domain);
            Assert.IsTrue(string.IsNullOrEmpty(challenge.walletPublicKey), "The wallet is unknown until it signs in.");

            AccountWalletVerifiedConnectRequest verified = gateway.VerifiedRequest;
            Assert.NotNull(verified);
            Assert.AreEqual(WalletConnectMode.Create, verified.mode);
            Assert.AreEqual("nonce-siws", verified.nonceId);
            Assert.AreEqual(SignedInWallet, verified.walletPublicKey);
            Assert.AreEqual(SiwsMessage.Build(gateway.IssuedSignIn, SignedInWallet), verified.signedMessage);
            Assert.AreEqual(Convert.ToBase64String(wallet.Signature), verified.signature);
            Assert.AreEqual(SignedInWallet, service.LastWalletConnection.walletPublicKey);
            Assert.IsTrue(service.HasVerifiedWalletConnection);
        }

        [Test]
        public async Task NewGame_WalletWithoutSignIn_KeepsConnectionAndAsksOnlyForSignature()
        {
            AccountSessionService service = CreateService(out SignInWalletProvider wallet, out FakeGateway gateway);
            wallet.ReportUnsupported = true;

            PlayerAccountSession session = await service.CreateWalletProfileAsync("siws-fallback-test");

            Assert.IsTrue(session.hasSession, session.errorMessage);
            Assert.AreEqual(1, wallet.SignInCalls);
            Assert.AreEqual(0, wallet.ConnectCalls, "The connection made during sign-in is reused.");
            Assert.AreEqual(1, wallet.SignMessageCalls);
            Assert.AreEqual(2, gateway.ChallengeRequests.Count);
            Assert.AreEqual(SignedInWallet, gateway.ChallengeRequests[1].walletPublicKey);
            Assert.AreEqual(Domain, gateway.ChallengeRequests[1].domain);
            Assert.AreEqual("nonce-two-step", gateway.VerifiedRequest.nonceId);
            Assert.AreEqual(gateway.TwoStepMessage, gateway.VerifiedRequest.signedMessage);
        }

        [Test]
        public async Task NewGame_ServerWithoutSiws_FallsBackToConnectAndSign()
        {
            AccountSessionService service = CreateService(out SignInWalletProvider wallet, out FakeGateway gateway);
            gateway.OffersSignIn = false;

            PlayerAccountSession session = await service.CreateWalletProfileAsync("old-server-test");

            Assert.IsTrue(session.hasSession, session.errorMessage);
            Assert.AreEqual(0, wallet.SignInCalls);
            Assert.AreEqual(1, wallet.ConnectCalls);
            Assert.AreEqual(1, wallet.SignMessageCalls);
            Assert.AreEqual("nonce-two-step", gateway.VerifiedRequest.nonceId);
        }

        [Test]
        public async Task NewGame_WalletWithoutSignInCapability_UsesTwoApprovals()
        {
            root = new GameObject("TwoStepWalletFlowTests");
            AccountSessionService service = root.AddComponent<AccountSessionService>();
            SignInWalletProvider wallet = root.AddComponent<SignInWalletProvider>();
            wallet.Capable = false;
            FakeGateway gateway = root.AddComponent<FakeGateway>();
            service.Configure(accountWalletProvider: wallet, gateway: gateway);
            service.SetSession(PlayerAccountSession.FromGuest("profile-1", BuildPlatform.Editor));

            PlayerAccountSession session = await service.CreateWalletProfileAsync("two-step-test");

            Assert.IsTrue(session.hasSession, session.errorMessage);
            Assert.AreEqual(0, wallet.SignInCalls);
            Assert.AreEqual(1, wallet.ConnectCalls);
            Assert.AreEqual(1, wallet.SignMessageCalls);
            Assert.AreEqual(1, gateway.ChallengeRequests.Count);
            Assert.IsTrue(string.IsNullOrEmpty(gateway.ChallengeRequests[0].proofFormat));
        }

        [Test]
        public async Task NewGame_SignInCancelled_StopsWithoutFallbackOrVerification()
        {
            AccountSessionService service = CreateService(out SignInWalletProvider wallet, out FakeGateway gateway);
            wallet.Cancel = true;

            PlayerAccountSession session = await service.CreateWalletProfileAsync("cancel-test");

            Assert.IsTrue(session.fetchError);
            Assert.AreEqual(0, wallet.ConnectCalls);
            Assert.AreEqual(0, wallet.SignMessageCalls);
            Assert.IsNull(gateway.VerifiedRequest);
            Assert.IsTrue(service.LastWalletConnection.userCancelled);
        }

        [Test]
        public async Task LinkMode_SignInWithDifferentWallet_IsRejectedBeforeVerification()
        {
            AccountSessionService service = CreateService(out SignInWalletProvider wallet, out FakeGateway gateway);
            PlayerAccountSession linked = PlayerAccountSession.FromGuest("profile-1", BuildPlatform.Editor);
            linked.walletIdentity = new WalletIdentityRef
            {
                isActive = true,
                walletProviderType = WalletProviderType.Phantom,
                walletPublicKey = "11111111111111111111111111111111",
            };
            linked.accountLinkState = AccountLinkState.Linked;
            service.SetSession(linked);

            PlayerAccountSession result = await service.ConnectWalletAndResolveSessionAsync("wrong-wallet-siws");

            Assert.IsTrue(result.fetchError);
            StringAssert.Contains("wallet_mismatch_for_profile", result.errorMessage);
            Assert.IsNull(gateway.VerifiedRequest);
            Assert.AreEqual(1, wallet.DisconnectCalls);
            Assert.AreEqual("11111111111111111111111111111111", service.CurrentSession.WalletPublicKey);
        }

        [Test]
        public void SiwsMessage_MatchesServerReferenceLayout()
        {
            var request = new WalletSignInRequest
            {
                domain = Domain,
                statement = "Sign in to Chainbound. This proves you own this wallet and costs nothing.",
                uri = "https://" + Domain,
                version = "1",
                chainId = "solana:devnet",
                nonce = "abc123def456",
                issuedAt = "2026-10-26T11:59:00.000Z",
                expirationTime = "2026-10-26T12:04:00.000Z",
            };

            // Same text as "SIWS text matches the wallet-standard reference layout" in siws_test.ts.
            string expected = string.Join("\n",
                Domain + " wants you to sign in with your Solana account:",
                SignedInWallet,
                "",
                request.statement,
                "",
                "URI: https://" + Domain,
                "Version: 1",
                "Chain ID: solana:devnet",
                "Nonce: abc123def456",
                "Issued At: 2026-10-26T11:59:00.000Z",
                "Expiration Time: 2026-10-26T12:04:00.000Z");
            Assert.AreEqual(expected, SiwsMessage.Build(request, SignedInWallet));
        }

        private AccountSessionService CreateService(out SignInWalletProvider wallet, out FakeGateway gateway)
        {
            root = new GameObject("WalletSignInFlowTests");
            AccountSessionService service = root.AddComponent<AccountSessionService>();
            wallet = root.AddComponent<SignInWalletProvider>();
            gateway = root.AddComponent<FakeGateway>();
            service.Configure(accountWalletProvider: wallet, gateway: gateway);
            service.SetSession(PlayerAccountSession.FromGuest("profile-1", BuildPlatform.Editor));
            return service;
        }

        private sealed class SignInWalletProvider : MonoBehaviour, IWalletProvider, IWalletSignInProvider
        {
            public byte[] Signature = new byte[64];
            public bool Capable = true;
            public bool ReportUnsupported;
            public bool Cancel;
            public int SignInCalls { get; private set; }
            public int ConnectCalls { get; private set; }
            public int SignMessageCalls { get; private set; }
            public int DisconnectCalls { get; private set; }

            public WalletProviderType ProviderType => WalletProviderType.Phantom;
            public bool IsAvailable => true;
            public bool IsConnected { get; private set; }
            public string PublicKey => IsConnected ? SignedInWallet : "";
            public bool SupportsSignIn => Capable;
            public string SignInDomain => Domain;
            public event Action<WalletConnectResult> OnWalletConnected;
            public event Action OnWalletDisconnected;

            public Task<WalletSignInResult> SignInAsync(WalletSignInRequest request)
            {
                SignInCalls++;
                if (Cancel)
                    throw new WalletUserCancelledException("User rejected the sign-in request.");

                IsConnected = true;
                if (ReportUnsupported)
                    return Task.FromResult(WalletSignInResult.Unsupported(SignedInWallet, ProviderType));

                return Task.FromResult(new WalletSignInResult
                {
                    success = true,
                    providerType = ProviderType,
                    walletPublicKey = SignedInWallet,
                    signedMessage = SiwsMessage.Build(request, SignedInWallet),
                    signature = Signature,
                });
            }

            public Task<WalletConnectResult> ConnectAsync()
            {
                ConnectCalls++;
                IsConnected = true;
                var result = new WalletConnectResult
                {
                    success = true,
                    providerType = ProviderType,
                    walletPublicKey = SignedInWallet,
                };
                OnWalletConnected?.Invoke(result);
                return Task.FromResult(result);
            }

            public Task DisconnectAsync()
            {
                DisconnectCalls++;
                IsConnected = false;
                OnWalletDisconnected?.Invoke();
                return Task.CompletedTask;
            }

            public Task<byte[]> SignMessageAsync(byte[] messageBytes)
            {
                SignMessageCalls++;
                Assert.AreEqual(FakeGateway.StaticTwoStepMessage, Encoding.UTF8.GetString(messageBytes));
                return Task.FromResult(Signature);
            }
        }

        private sealed class FakeGateway : MonoBehaviour, IPlayerProfileGateway
        {
            public const string StaticTwoStepMessage = "two-step SIWS text";
            public string TwoStepMessage => StaticTwoStepMessage;
            public bool OffersSignIn = true;
            public readonly List<AccountWalletAuthChallengeRequest> ChallengeRequests = new List<AccountWalletAuthChallengeRequest>();
            public WalletSignInRequest IssuedSignIn { get; private set; }
            public AccountWalletVerifiedConnectRequest VerifiedRequest { get; private set; }

            public Task<WalletAuthChallengeResult> RequestWalletAuthChallengeAsync(AccountWalletAuthChallengeRequest request)
            {
                ChallengeRequests.Add(request);
                if (request.proofFormat == "siws")
                {
                    // An older server rejects a challenge request without a wallet.
                    if (!OffersSignIn)
                        return Task.FromResult(WalletAuthChallengeResult.Failed("invalid_wallet_public_key"));

                    IssuedSignIn = new WalletSignInRequest
                    {
                        domain = request.domain,
                        statement = "Sign in to Chainbound.",
                        uri = "https://" + request.domain,
                        version = "1",
                        chainId = "solana:devnet",
                        nonce = "0123456789abcdef0123456789abcdef",
                        issuedAt = "2026-10-26T11:59:00.000Z",
                        expirationTime = "2026-10-26T12:04:00.000Z",
                    };
                    return Task.FromResult(new WalletAuthChallengeResult
                    {
                        success = true,
                        nonceId = "nonce-siws",
                        proofFormat = "siws",
                        signIn = IssuedSignIn,
                    });
                }

                return Task.FromResult(new WalletAuthChallengeResult
                {
                    success = true,
                    nonceId = "nonce-two-step",
                    walletPublicKey = request.walletPublicKey,
                    message = StaticTwoStepMessage,
                });
            }

            public Task<PlayerAccountSession> ConnectVerifiedWalletAsync(AccountWalletVerifiedConnectRequest request)
            {
                VerifiedRequest = request;
                PlayerAccountSession session = PlayerAccountSession.FromGuest("profile-1", BuildPlatform.Editor);
                session.isGuestSession = false;
                session.isWalletConnected = true;
                session.accountLinkState = AccountLinkState.Linked;
                session.walletProofVerifiedAt = DateTime.UtcNow.ToString("O");
                session.walletProofExpiresAt = DateTime.UtcNow.AddMinutes(15).ToString("O");
                session.walletResolutionStatus = request.mode == WalletConnectMode.Create ? "profile_created" : "profile_found";
                session.walletIdentity = new WalletIdentityRef
                {
                    isActive = true,
                    walletProviderType = WalletProviderType.Phantom,
                    walletPublicKey = request.walletPublicKey,
                };
                return Task.FromResult(session);
            }

            public Task<AccountLinkResult> LinkWalletAsync(AccountLinkWalletRequest request) => Task.FromResult(AccountLinkResult.Failed(AccountLinkError.Unknown, "unused"));
            public Task<PlayerAccountSession> StartGuestAsync(AccountStartGuestRequest request) => Task.FromResult(PlayerAccountSession.Empty());
            public Task<PlayerAccountSession> BeginGameAsync(AccountBeginGameRequest request) => Task.FromResult(PlayerAccountSession.Empty());
            public Task<PlayerAccountSession> SetOnboardingStateAsync(AccountOnboardingStateRequest request) => Task.FromResult(PlayerAccountSession.Empty());
            public Task<PlayerAccountSession> RestoreIdentityAsync(AccountRestoreIdentityRequest request) => Task.FromResult(PlayerAccountSession.Empty());
            public Task<PlayerAccountSession> GetSessionAsync(AccountGetSessionRequest request) => Task.FromResult(PlayerAccountSession.Empty());
            public Task<AccountLinkResult> LinkIdentityAsync(AccountLinkIdentityRequest request) => Task.FromResult(AccountLinkResult.Failed(AccountLinkError.Unknown, "unused"));
            public Task<AccountLinkResult> UnlinkWalletAsync(AccountUnlinkWalletRequest request) => Task.FromResult(AccountLinkResult.Failed(AccountLinkError.Unknown, "unused"));
            public Task<PlayerAccountSession> RestoreWalletProfileAsync(AccountWalletVerifiedConnectRequest request) => Task.FromResult(PlayerAccountSession.Empty());
        }
    }
}
