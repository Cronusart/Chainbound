using System;
using System.Collections.Generic;
using System.Globalization;
using System.Threading.Tasks;
using Chainbound.Combat;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    [DisallowMultipleComponent]
    public sealed class RamShopScreen : MenuScreen
    {
        public const string RamShopScreenId = "ram_shop";
        private const int MaxStatusPolls = 20;
        private const string LastOpenOrderKey = "RamShop.LastOpenOrder.v1";

        [Header("Services")]
        [SerializeField] private SupabaseConfigSO supabaseConfig;

        [Header("Readout")]
        [SerializeField] private TMP_Text balanceLabel;
        [SerializeField] private TMP_Text statusLabel;
        [SerializeField] private TMP_Text unavailableLabel;

        [Header("Tender")]
        [SerializeField] private Button solButton;
        [SerializeField] private Button usdcButton;
        [SerializeField] private Button skrButton;

        [Header("Footer")]
        [SerializeField] private Button retryButton;
        [SerializeField] private Button closeButton;

        [Header("Confirmation")]
        [SerializeField] private GameObject confirmSheet;
        [SerializeField] private TMP_Text confirmSummaryLabel;
        [SerializeField] private Button confirmButton;
        [SerializeField] private Button cancelConfirmButton;
        [Tooltip("UiPendingIndicator is kept behind the MonoBehaviour boundary because the legacy visual lives in Assembly-CSharp.")]
        [SerializeField] private MonoBehaviour pendingIndicator;

        [Header("Presentation")]
        [Tooltip("Per-SKU names, art, accents and badges. Prices and bonuses always come from the server catalog.")]
        [SerializeField] private RamShopPresentationSO presentation;
        [Tooltip("Entrance, purchase celebration and failure reactions. Added at runtime when missing.")]
        [SerializeField] private RamShopFx fx;
        [Tooltip("Holds one cell per pack; the last authored cell is cloned when the catalog has more packs.")]
        [SerializeField] private RectTransform bundleRow;
        [Tooltip("States the standard rate under the packs (\"100 RAM PER $1\").")]
        [SerializeField] private TMP_Text rateLabel;
        [Tooltip("Rog's ask while a deep link is open; it sits over the tender rail, which hides meanwhile.")]
        [SerializeField] private GameObject requestBanner;
        [SerializeField] private TMP_Text requestBannerLabel;
        [SerializeField] private RectTransform tenderRail;
        [Tooltip("Dims the whole shop behind the confirm sheet.")]
        [SerializeField] private GameObject confirmBackdrop;
        [SerializeField] private Image quoteTimerFill;
        [SerializeField] private TMP_Text quoteTimerLabel;

        private readonly List<Button> bundleButtons = new List<Button>();
        private readonly List<RamBundleCardPresenter> cards = new List<RamBundleCardPresenter>();
        private readonly HashSet<Button> wiredCards = new HashSet<Button>();
        private List<RamShopCardModel> models = new List<RamShopCardModel>();
        // The last catalog this session saw: a reopened shop shows its packs at once while it refreshes.
        private static RamCatalog lastCatalog;
        private bool revealedThisVisit;
        private long displayedBalance;
        private bool balanceKnown;
        private float quoteSeconds;
        private CanvasGroup bundleRowGroup;
        private MonoBehaviour sfxCache;
        private IRamShopService shop;
        private IChainTxOrchestrator transactions;
        private IWalletService wallet;
        private RamCatalog catalog;
        private RamBundle selectedBundle;
        private RamPurchaseOrder selectedOrder;
        private Button restoreSelection;
        private string selectedTender = "SOL";
        private int refreshVersion;
        private bool busy;
        private bool refreshWhenIdle;
        private RamShopOpenRequest openRequest;
        private bool buttonsWired;
        private bool resumingOrder;

        [Serializable]
        private sealed class LastOpenOrder
        {
            public string orderId;
            public string cluster;
            public string wallet;
            public string reference;
        }

        /// <summary>The authored shop is present: its confirm sheet and at least one bundle card (any count).</summary>
        public bool HasEmbeddedLayout =>
            confirmSheet != null && GetComponentsInChildren<RamBundleCardPresenter>(true).Length > 0;

        protected override void Awake()
        {
            ResolveAuthoredReferences();
            base.Awake();
            WireButtons();
            ApplyExplicitNavigation();
            ResolveServices();
            SetConfirmationVisible(false);
        }

        private void OnEnable()
        {
            ResolveServices();
            PlayerRamBalanceStore.BalanceChanged += HandleBalanceChanged;
            if (wallet != null)
            {
                wallet.OnAccountChanged += HandleWalletChanged;
                wallet.OnConnected += HandleWalletChanged;
                wallet.OnDisconnected += HandleWalletDisconnected;
            }
        }

        private void OnDisable()
        {
            PlayerRamBalanceStore.BalanceChanged -= HandleBalanceChanged;
            if (wallet != null)
            {
                wallet.OnAccountChanged -= HandleWalletChanged;
                wallet.OnConnected -= HandleWalletChanged;
                wallet.OnDisconnected -= HandleWalletDisconnected;
            }
        }

        private void OnApplicationFocus(bool focused)
        {
            if (focused && IsVisible) RefreshWhenIdle();
        }

        /// <summary>
        /// Coming back from the wallet app (or a wallet change) mid-purchase must not start a second refresh: it would
        /// clear `busy`, re-enable Confirm and poll the same order alongside the purchase flow. Refresh once it settles.
        /// </summary>
        private void RefreshWhenIdle()
        {
            if (busy)
            {
                refreshWhenIdle = true;
                return;
            }

            Refresh();
        }

        public override void Show()
        {
            ResolveAuthoredReferences();
            WireButtons();
            ResolveServices();
            revealedThisVisit = false;
            if (catalog == null && lastCatalog != null)
                catalog = lastCatalog;
            ShowLocalBalance();
            base.Show();
            RefreshBundlePriceLabels();
            if (catalog != null)
                PlayEntrance();
            else
                SetCardsShown(false);
            Refresh();
        }

        public override void Refresh()
        {
            _ = RefreshAsync(++refreshVersion);
        }

        public override void Hide()
        {
            // A request (Rog's variant) belongs to one visit; the next plain open lands on the featured pack again.
            openRequest = null;
            if (fx != null) fx.StopAll();
            ShowRequestBanner();
            base.Hide();
        }

        /// <summary>What the current visit was opened for (null for a plain open).</summary>
        public RamShopOpenRequest OpenRequest => openRequest;

        /// <summary>Binds <paramref name="value"/> without fetching: an offline preview for layout tests and editor renders.</summary>
        public void PreviewCatalog(RamCatalog value)
        {
            ResolveAuthoredReferences();
            catalog = value;
            RefreshBundlePriceLabels();
        }

        /// <summary>
        /// Lands this visit on the requested pack: the SKU when it is on sale, else the cheapest pack that covers the
        /// target minus the balance. Applied before the shop shows and again once the catalog has loaded. Null clears it.
        /// </summary>
        public void ApplyOpenRequest(RamShopOpenRequest request)
        {
            openRequest = request;
            if (catalog != null)
                RefreshBundlePriceLabels();
            if (IsVisible)
                FocusRequestedBundle();
            ShowRequestBanner();
        }

        /// <summary>
        /// The cheapest amount in <paramref name="amounts"/> that covers <paramref name="shortfall"/>; the largest when
        /// none does; 0 when there are no amounts. A shortfall of 0 or less picks the cheapest.
        /// </summary>
        public static int CoveringAmount(IEnumerable<int> amounts, long shortfall)
        {
            int best = 0;
            int largest = 0;
            if (amounts == null)
                return 0;
            foreach (int amount in amounts)
            {
                if (amount <= 0)
                    continue;
                largest = Math.Max(largest, amount);
                if (amount >= shortfall && (best == 0 || amount < best))
                    best = amount;
            }

            return best > 0 ? best : largest;
        }

        protected override Selectable ResolveDefaultNavigationSelection(List<Selectable> order)
        {
            if (confirmSheet == null || !confirmSheet.activeSelf)
            {
                // A pack, never the tender: the requested one, else the featured card, else the first pack showing
                // (a catalog that failed to load has no featured card). Unity's == on each: these are component lookups.
                Button pack = RequestedBundleButton();
                if (pack == null) pack = FeaturedBundleButton();
                if (pack == null || !MenuSelectableNavigation.IsUsable(pack)) pack = FirstUsableBundleButton();
                if (pack != null)
                    return pack;
            }

            return base.ResolveDefaultNavigationSelection(order);
        }

        private void FocusRequestedBundle()
        {
            Button pack = RequestedBundleButton();
            if (pack == null || !MenuSelectableNavigation.IsUsable(pack))
                return;
            if (InputContext != null)
                InputContext.Select(pack);
            else
                pack.Select();
            ShowRequestBanner();
        }

        private Button RequestedBundleButton()
        {
            if (openRequest == null || !openRequest.HasTarget)
                return null;
            RamBundleCardPresenter card = cards.Find(item => item != null && item.Model != null && item.Model.CoversRequest);
            return card != null && card.gameObject.activeInHierarchy ? card.GetComponent<Button>() : null;
        }

        private Button FeaturedBundleButton()
        {
            RamBundleCardPresenter card = cards.Find(item => item != null && item.gameObject.activeInHierarchy && item.Featured);
            return card != null ? card.GetComponent<Button>() : null;
        }

        private Button FirstUsableBundleButton()
        {
            foreach (RamBundleCardPresenter card in cards)
            {
                if (card == null || !card.gameObject.activeInHierarchy) continue;
                Button button = card.GetComponent<Button>();
                if (button != null && MenuSelectableNavigation.IsUsable(button))
                    return button;
            }

            return null;
        }

        private void FocusPack(Button pack)
        {
            if (pack == null || !MenuSelectableNavigation.IsUsable(pack))
                return;
            if (InputContext != null)
                InputContext.Select(pack);
            else
                pack.Select();
        }

        private RamBundleCardPresenter CardFor(string sku)
        {
            return string.IsNullOrWhiteSpace(sku)
                ? null
                : cards.Find(item => item != null && string.Equals(item.Sku, sku, StringComparison.OrdinalIgnoreCase));
        }

        private long CurrentBalance()
        {
            if (catalog != null && long.TryParse(catalog.authoritativeBalance, out long fromCatalog))
                return fromCatalog;
            GameSessionContext session = GameSessionContext.Instance;
            string profileId = session != null ? session.PlayerProfileId : "";
            return !string.IsNullOrWhiteSpace(profileId) && PlayerRamBalanceStore.TryGet(profileId, out long stored) ? stored : 0L;
        }

        /// <summary>
        /// Rog's ask on its own banner ("ROG · VARIANT FOR KITSAUTO · 1,000 RAM · YOU HAVE 120"); hidden for a plain open.
        /// Without an authored banner the line goes to the status label.
        /// </summary>
        private void ShowRequestBanner()
        {
            bool show = IsVisible && openRequest != null && openRequest.HasTarget && !string.IsNullOrWhiteSpace(openRequest.ReasonLine);
            if (requestBanner != null && requestBanner.activeSelf != show)
                requestBanner.SetActive(show);
            bool railShown = !show || requestBanner == null;
            if (tenderRail != null && tenderRail.gameObject.activeSelf != railShown)
                tenderRail.gameObject.SetActive(railShown);
            if (!show)
                return;

            // Upper case throughout: the reason line carries a species display name ("Kitsauto"), and the banner is a headline.
            string speaker = string.IsNullOrWhiteSpace(openRequest.SpeakerName) ? "" : openRequest.SpeakerName.Trim().ToUpperInvariant() + "  \u00b7  ";
            string line = $"{speaker}{openRequest.ReasonLine.Trim().ToUpperInvariant()}  \u00b7  YOU HAVE {Count(CurrentBalance())} RAM";
            if (requestBannerLabel != null)
                requestBannerLabel.text = line;
            else
                SetStatus(line);
        }

        /// <summary>
        /// B backs out one level: it skips a celebration, then closes the confirm sheet. A shop opened by a narrative step
        /// (Rog's offer) goes back to whatever opened it, so B closes the whole menu.
        /// </summary>
        public override bool TryHandleCancel()
        {
            if (fx != null && fx.IsCelebrating)
            {
                fx.Skip();
                return true;
            }

            if (confirmSheet != null && confirmSheet.activeSelf)
            {
                CloseConfirmation();
                return true;
            }

            if (openRequest != null && openRequest.Source == RamShopOpenRequest.SourceNarrative)
            {
                PlayerMenuController controller = GetComponentInParent<PlayerMenuController>();
                if (controller != null)
                {
                    controller.Close();
                    return true;
                }
            }

            return false;
        }

        protected override void CollectNavigationSelectables(List<Selectable> order)
        {
            if (confirmSheet != null && confirmSheet.activeSelf)
            {
                if (confirmButton != null && confirmButton.interactable) order.Add(confirmButton);
                if (cancelConfirmButton != null && cancelConfirmButton.interactable) order.Add(cancelConfirmButton);
                return;
            }

            AddIfUsable(order, solButton);
            AddIfUsable(order, usdcButton);
            AddIfUsable(order, skrButton);
            foreach (Button button in bundleButtons) AddIfUsable(order, button);
            if (bundleButtons.Count == 0) AddIfUsable(order, solButton);
            AddIfUsable(order, retryButton);
            AddIfUsable(order, closeButton);
        }

        public void SelectTender(string tender)
        {
            if (busy) return;
            selectedTender = string.IsNullOrWhiteSpace(tender) ? "SOL" : tender.ToUpperInvariant();
            RefreshBundlePriceLabels();
            RefreshTenderSelectionVisuals();
            PlayCue(PlayerMenuSfxCue.Confirm);
            SetStatus($"Paying with {selectedTender}. Pick a pack for a fresh quote.");
        }

        public void Retry()
        {
            if (!busy) Refresh();
        }

        public void CloseShop()
        {
            if (TryHandleCancel()) return;
            GetComponentInParent<PlayerMenuController>()?.Close();
        }

        public void CloseConfirmation()
        {
            SetConfirmationVisible(false);
            if (restoreSelection != null && restoreSelection.gameObject.activeInHierarchy)
                restoreSelection.Select();
        }

        public void ConfirmPurchase()
        {
            if (busy || selectedOrder == null) return;
            if (IsQuoteExpired(selectedOrder))
            {
                _ = RefreshExpiredQuoteAsync();
                return;
            }
            _ = SubmitAndSettleAsync(selectedOrder);
        }

        private async Task RefreshAsync(int version)
        {
            ResolveServices();
            if (shop == null)
            {
                ShowUnavailable("RAM shop service is unavailable.");
                return;
            }

            SetBusy(true, catalog == null ? "Loading RAM packs…" : null);
            try
            {
                RamCatalog loaded = await shop.GetCatalogAsync();
                if (version != refreshVersion) return;
                catalog = loaded;
                lastCatalog = loaded;
                if (long.TryParse(loaded.authoritativeBalance, NumberStyles.Integer, CultureInfo.InvariantCulture, out long balance))
                    SetBalance(balance);
                bool firstReveal = !revealedThisVisit;
                RefreshBundlePriceLabels();
                RefreshTenderSelectionVisuals();
                if (firstReveal)
                    PlayEntrance();
                if (!loaded.checkoutAvailable)
                {
                    ShowUnavailable(string.IsNullOrWhiteSpace(loaded.maintenanceReason)
                        ? "RAM packs are not available yet."
                        : loaded.maintenanceReason);
                    await ResumeLastOpenOrderAsync(version);
                    return;
                }
                if (unavailableLabel != null) unavailableLabel.gameObject.SetActive(false);
                SetStatus("Pick a pack. Your Seeker wallet signs the payment.");
                if (openRequest != null && openRequest.HasTarget)
                    FocusRequestedBundle();
                else if (firstReveal)
                    FocusPack(FeaturedBundleButton());
                await ResumeLastOpenOrderAsync(version);
            }
            catch (Exception ex)
            {
                if (version == refreshVersion)
                {
                    ShowUnavailable(CatalogLoadError(ex));
                    if (!revealedThisVisit)
                    {
                        RefreshBundlePriceLabels();
                        PlayEntrance();
                    }
                }
            }
            finally
            {
                if (version == refreshVersion) SetBusy(false);
            }
        }

        /// <summary>A tap or A on a pack: a fresh quote when it can be bought, else the reason and a shake.</summary>
        private void SelectCard(RamBundleCardPresenter card)
        {
            if (fx != null && fx.IsCelebrating)
            {
                fx.Skip();
                return;
            }

            if (busy || card == null) return;
            RamShopCardModel model = card.Model;
            if (model == null || !model.Purchasable || model.Bundle == null)
            {
                string reason = catalog != null && catalog.checkoutAvailable
                    ? $"{selectedTender} has no verified price for this pack. Pay with SOL from the Seeker wallet."
                    : catalog != null && !string.IsNullOrWhiteSpace(catalog.maintenanceReason)
                        ? ShopperMessage(catalog.maintenanceReason)
                        : "RAM packs are not available yet.";
                SetStatus(reason);
                card.PlayFailureShake();
                PlayCue(PlayerMenuSfxCue.Invalid);
                return;
            }

            PlayCue(PlayerMenuSfxCue.Confirm);
            BeginQuote(model.Bundle, card.GetComponent<Button>());
        }

        private void BeginQuote(RamBundle bundle, Button source)
        {
            if (!busy) _ = BeginQuoteAsync(bundle, source);
        }

        private async Task BeginQuoteAsync(RamBundle bundle, Button source)
        {
            if (wallet == null || !wallet.IsConnected)
            {
                SetStatus("Connect the linked wallet before checkout.");
                return;
            }
            if (transactions == null)
            {
                SetStatus("Transaction recovery service is unavailable.");
                return;
            }
            if (RequiresDeviceSignAndSend && !wallet.SupportsSignAndSend)
            {
                SetStatus("Open this shop on a Seeker and approve the payment in the wallet.");
                return;
            }

            SetBusy(true, "Requesting a fresh server quote…");
            try
            {
                RamPurchaseOrder order = await shop.PrepareAsync(bundle.sku, selectedTender);
                var request = new ChainTxRequest(
                    new ChainTxScope(order.payment.cluster, wallet.PublicKey, null, order.orderId),
                    order.transactionBytes,
                    RequiresDeviceSignAndSend);
                order.payment.simulation = await transactions.SimulateAsync(request);
                if (!order.payment.simulation.success) throw new InvalidOperationException(order.payment.simulation.errorMessage);
                selectedBundle = bundle;
                selectedOrder = order;
                restoreSelection = source;
                SaveLastOpenOrder(order);
                BindConfirmation(order);
                SetConfirmationVisible(true);
            }
            catch (Exception ex)
            {
                SetStatus(ReadableError(ex));
                PendingIndicatorCall("ShowFailure");
            }
            finally
            {
                SetBusy(false);
            }
        }

        private async Task SubmitAndSettleAsync(RamPurchaseOrder order)
        {
            SetBusy(true, "Waiting for wallet approval…");
            try
            {
                var request = new ChainTxRequest(
                    new ChainTxScope(order.payment.cluster, order.payment.feePayer, null, order.orderId),
                    order.transactionBytes,
                    RequiresDeviceSignAndSend);
                TxResult result = await transactions.SubmitAsync(request);
                order.payment.simulation = result.simulation ?? order.payment.simulation;
                if (result.status == TxStatus.Rejected)
                {
                    transactions.ForgetIfUnsubmitted(request.scope);
                    ClearLastOpenOrder();
                    selectedOrder = null;
                    SetStatus("Payment was declined in the wallet. Nothing was charged. Pick the pack again for a fresh quote.");
                    PendingIndicatorCall("ShowFailure");
                    CloseConfirmation();
                    ReactToFailure(order.sku, "DECLINED");
                    return;
                }

                RamPurchaseOrder settled;
                try
                {
                    settled = !string.IsNullOrWhiteSpace(result.txSignature)
                        ? await shop.ConfirmAsync(order.orderId, result.txSignature)
                        : await shop.GetStatusAsync(order.orderId, null, order.payment.reference);
                }
                catch (RamShopServiceException ex)
                {
                    SetStatus(ReadableError(ex) + " Recovery will keep checking Devnet.");
                    settled = order;
                }
                selectedOrder = settled;
                if (settled.state != RamPurchaseState.Settled)
                    settled = await PollStatusAsync(settled);

                selectedOrder = settled;
                if (settled.state == RamPurchaseState.Settled)
                {
                    ClearLastOpenOrder();
                    CloseConfirmation();
                    Celebrate(settled);
                }
                else if (IsTerminal(settled.state))
                {
                    SetStatus(TerminalOrderMessage(settled));
                    PendingIndicatorCall("ShowFailure");
                    ClearLastOpenOrder();
                    CloseConfirmation();
                    ReactToFailure(settled.sku);
                }
                else
                {
                    SetStatus("The Seeker payment was sent. Keep this shop open until devnet finalizes it.");
                }
            }
            catch (Exception ex)
            {
                SetStatus(ReadableError(ex) + " Recovery remains active.");
                PendingIndicatorCall("ShowFailure");
                ReactToFailure(order.sku);
            }
            finally
            {
                SetBusy(false);
            }
        }

        /// <summary>
        /// The purchase landed: the bought card pops, chips fly into the balance while it counts up, a "+1,100 RAM" stamp
        /// slams and confetti bursts. A or B skips to the end. The shared balance store hears the new authoritative total.
        /// </summary>
        private void Celebrate(RamPurchaseOrder settled)
        {
            long.TryParse(settled.ramAmount, NumberStyles.Integer, CultureInfo.InvariantCulture, out long ram);
            long before = balanceKnown ? displayedBalance : CurrentBalance();
            bool hasAfter = long.TryParse(settled.balanceAfter, NumberStyles.Integer, CultureInfo.InvariantCulture, out long after);
            if (!hasAfter)
                after = before + ram;

            SetStatus($"+{Count(ram)} RAM. Receipt verified on Devnet.");
            PendingIndicatorCall("ShowSuccess");
            RamBundleCardPresenter card = CardFor(settled.sku);
            if (fx != null)
            {
                fx.PlaySuccess(card, ram, before, after, SetBalance);
                // The counted balance is the truth; until the count ends the label shows the running number.
                displayedBalance = after;
                balanceKnown = true;
            }
            else
            {
                SetBalance(after);
            }

            // After the count starts, so this screen's balance listener leaves the running number alone.
            string profileId = GameSessionContext.Instance != null ? GameSessionContext.Instance.PlayerProfileId : "";
            if (hasAfter && !string.IsNullOrWhiteSpace(profileId))
                PlayerRamBalanceStore.TryApplyAuthoritative(profileId, after, settled.balanceVersion);
        }

        private void ReactToFailure(string sku, string stamp = "NOT COMPLETED")
        {
            RamBundleCardPresenter card = CardFor(sku);
            if (fx != null)
                fx.PlayFailure(card, stamp);
            else if (card != null)
                card.PlayFailureShake();
            PlayCue(PlayerMenuSfxCue.Invalid);
        }

        private async Task<RamPurchaseOrder> PollStatusAsync(RamPurchaseOrder order)
        {
            RamPurchaseOrder current = order;
            for (int attempt = 0; attempt < MaxStatusPolls && !IsTerminal(current.state); attempt++)
            {
                await Task.Delay(2000);
                try
                {
                    current = await shop.GetStatusAsync(current.orderId, current.paymentSignature, current.payment.reference);
                }
                catch (Exception ex)
                {
                    SetStatus(ReadableError(ex) + " Retrying automatically.");
                    continue;
                }
                if (IsTerminal(current.state))
                    break;
            }
            return current;
        }

        private async Task RefreshExpiredQuoteAsync()
        {
            RamPurchaseOrder expired = selectedOrder;
            RamBundle bundle = selectedBundle;
            Button source = restoreSelection;
            if (expired != null && transactions != null && expired.payment != null)
            {
                transactions.ForgetIfUnsubmitted(new ChainTxScope(
                    expired.payment.cluster,
                    expired.payment.feePayer,
                    null,
                    expired.orderId));
            }
            selectedOrder = null;
            ClearLastOpenOrder();
            SetConfirmationVisible(false);
            SetStatus("That Devnet quote expired. Requesting a fresh one.");
            if (bundle != null) await BeginQuoteAsync(bundle, source);
        }

        private async Task ResumeLastOpenOrderAsync(int version)
        {
            if (resumingOrder || shop == null || transactions == null || wallet == null || !wallet.IsConnected)
                return;
            LastOpenOrder saved = LoadLastOpenOrder();
            if (saved == null || string.IsNullOrWhiteSpace(saved.orderId)) return;
            if (!string.Equals(saved.wallet, wallet.PublicKey, StringComparison.Ordinal) ||
                (catalog != null && !string.IsNullOrWhiteSpace(catalog.cluster) &&
                 !string.Equals(saved.cluster, catalog.cluster, StringComparison.OrdinalIgnoreCase)))
                return;

            resumingOrder = true;
            try
            {
                var scope = new ChainTxScope(saved.cluster, saved.wallet, null, saved.orderId);
                PendingTxRecord pending = transactions.Query(scope);
                RamPurchaseOrder current = await shop.GetStatusAsync(saved.orderId, pending?.signature, saved.reference);
                if (version != refreshVersion) return;
                if (current.state == RamPurchaseState.Quoted && pending == null)
                {
                    ClearLastOpenOrder();
                    return;
                }
                SetStatus("Resuming the previous Devnet RAM payment.");
                current = await PollStatusAsync(current);
                if (version != refreshVersion) return;
                selectedOrder = current;
                if (current.state == RamPurchaseState.Settled)
                {
                    ClearLastOpenOrder();
                    Celebrate(current);
                }
                else if (IsTerminal(current.state))
                {
                    SetStatus(TerminalOrderMessage(current));
                    PendingIndicatorCall("ShowFailure");
                    ClearLastOpenOrder();
                }
                else
                {
                    SetStatus("The Devnet payment is still pending. Recovery remains active.");
                }
            }
            catch (Exception ex)
            {
                if (version == refreshVersion) SetStatus(ReadableError(ex) + " Recovery remains active.");
            }
            finally
            {
                resumingOrder = false;
            }
        }

        private void SaveLastOpenOrder(RamPurchaseOrder order)
        {
            if (order?.payment == null) return;
            PlayerPrefs.SetString(LastOpenOrderKey, JsonUtility.ToJson(new LastOpenOrder
            {
                orderId = order.orderId,
                cluster = order.payment.cluster,
                wallet = order.payment.feePayer,
                reference = order.payment.reference,
            }));
            PlayerPrefs.Save();
        }

        private static LastOpenOrder LoadLastOpenOrder()
        {
            if (!PlayerPrefs.HasKey(LastOpenOrderKey)) return null;
            try
            {
                return JsonUtility.FromJson<LastOpenOrder>(PlayerPrefs.GetString(LastOpenOrderKey));
            }
            catch
            {
                return null;
            }
        }

        private static void ClearLastOpenOrder()
        {
            PlayerPrefs.DeleteKey(LastOpenOrderKey);
            PlayerPrefs.Save();
        }

        private static bool IsQuoteExpired(RamPurchaseOrder order)
        {
            return order == null || !DateTime.TryParse(
                order.quoteExpiresAt,
                null,
                System.Globalization.DateTimeStyles.RoundtripKind,
                out DateTime expiresAt) || expiresAt.ToUniversalTime() <= DateTime.UtcNow;
        }

        private static bool IsTerminal(RamPurchaseState state)
        {
            return state == RamPurchaseState.Settled || state == RamPurchaseState.Rejected ||
                   state == RamPurchaseState.Failed || state == RamPurchaseState.ExpiredUnpaid ||
                   state == RamPurchaseState.ManualReview;
        }

        private static string TerminalOrderMessage(RamPurchaseOrder order)
        {
            switch (order.state)
            {
                case RamPurchaseState.ExpiredUnpaid:
                    return "That quote expired without a verified payment. Choose the bundle again.";
                case RamPurchaseState.ManualReview:
                    return "The payment details did not match the quote. No RAM was credited; support review is required.";
                case RamPurchaseState.Rejected:
                    return "Payment was rejected in the wallet.";
                default:
                    return "The payment did not complete. No RAM was credited.";
            }
        }

        private static bool RequiresDeviceSignAndSend
        {
            get
            {
#if UNITY_EDITOR
                return false;
#else
                return true;
#endif
            }
        }

        /// <summary>Player-facing quote: the pack, the exact locked price, the network fee and where the payment goes.</summary>
        private void BindConfirmation(RamPurchaseOrder order)
        {
            quoteSeconds = SecondsLeft(order);
            if (confirmSummaryLabel == null) return;
            long.TryParse(order.ramAmount, NumberStyles.Integer, CultureInfo.InvariantCulture, out long ram);
            string tender = string.IsNullOrWhiteSpace(order.payment.tender) ? selectedTender : order.payment.tender.ToUpperInvariant();
            string amount = SafeFormat(order.payment.atomicAmount, order.payment.decimals);
            string usd = selectedBundle != null && selectedBundle.usdPriceCents > 0
                ? "  (" + RamShopCardModels.FormatUsd(selectedBundle.usdPriceCents) + ")"
                : "";
            string fee = string.IsNullOrWhiteSpace(order.payment.estimatedFeeLamports)
                ? "a few lamports"
                : RamShopCardModels.Approx + SafeFormat(order.payment.estimatedFeeLamports, 9) + " SOL";
            string name = string.IsNullOrWhiteSpace(order.bundleName) ? "RAM PACK" : order.bundleName.Trim().ToUpperInvariant();
            confirmSummaryLabel.text =
                $"<b>{name}  \u00b7  {Count(ram)} RAM</b>\n" +
                $"Pay <b>{amount} {tender}</b>{usd}\n" +
                $"Network fee {fee}\n" +
                $"To {ShortAddress(order.payment.destination)}  \u00b7  {(order.payment.cluster ?? "devnet").ToUpperInvariant()}\n" +
                "Your wallet shows this exact amount before you sign.";
        }

        private static string SafeFormat(string atomic, int decimals)
        {
            try
            {
                return RamAtomicAmountFormatter.Format(atomic, decimals);
            }
            catch (ArgumentException)
            {
                return "?";
            }
        }

        private static string ShortAddress(string address)
        {
            if (string.IsNullOrWhiteSpace(address)) return "the Chainbound treasury";
            string trimmed = address.Trim();
            return trimmed.Length <= 10 ? trimmed : trimmed.Substring(0, 4) + "\u2026" + trimmed.Substring(trimmed.Length - 4);
        }

        private static float SecondsLeft(RamPurchaseOrder order)
        {
            return order != null && DateTime.TryParse(order.quoteExpiresAt, null, DateTimeStyles.RoundtripKind, out DateTime expiresAt)
                ? Mathf.Max(0f, (float)(expiresAt.ToUniversalTime() - DateTime.UtcNow).TotalSeconds)
                : 0f;
        }

        /// <summary>The confirm sheet's quote countdown: the real quote lifetime, so CONFIRM re-quotes once it runs out.</summary>
        private void Update()
        {
            if (confirmSheet == null || !confirmSheet.activeSelf || selectedOrder == null)
                return;

            float left = SecondsLeft(selectedOrder);
            if (quoteTimerFill != null)
            {
                // The bar shrinks from the right: a plain block, so no sprite is needed for a fill.
                float ratio = quoteSeconds > 0f ? Mathf.Clamp01(left / quoteSeconds) : 0f;
                RectTransform bar = quoteTimerFill.rectTransform;
                bar.anchorMax = new Vector2(ratio, bar.anchorMax.y);
            }
            if (quoteTimerLabel != null)
            {
                int whole = Mathf.CeilToInt(left);
                quoteTimerLabel.text = whole > 0
                    ? $"PRICE HELD {whole / 60}:{whole % 60:00}"
                    : "QUOTE EXPIRED \u00b7 CONFIRM FOR A FRESH ONE";
            }
        }

        private void ApplyExplicitNavigation()
        {
            var tenders = new List<Button>();
            foreach (Button button in new[] { solButton, usdcButton, skrButton })
                if (button != null && button.gameObject.activeSelf) tenders.Add(button);
            var packs = bundleButtons.FindAll(button => button != null && button.gameObject.activeInHierarchy);

            for (int i = 0; i < tenders.Count; i++)
            {
                Navigation navigation = tenders[i].navigation;
                navigation.mode = Navigation.Mode.Explicit;
                navigation.selectOnLeft = tenders[(i + tenders.Count - 1) % tenders.Count];
                navigation.selectOnRight = tenders[(i + 1) % tenders.Count];
                navigation.selectOnDown = packs.Count > 0 ? packs[Mathf.Min(i, packs.Count - 1)] : retryButton;
                tenders[i].navigation = navigation;
            }

            for (int i = 0; i < packs.Count; i++)
            {
                Navigation navigation = packs[i].navigation;
                navigation.mode = Navigation.Mode.Explicit;
                navigation.selectOnLeft = i > 0 ? packs[i - 1] : packs[i];
                navigation.selectOnRight = i + 1 < packs.Count ? packs[i + 1] : packs[i];
                navigation.selectOnUp = tenders.Count > 0 ? tenders[Mathf.Min(i, tenders.Count - 1)] : null;
                navigation.selectOnDown = retryButton != null && retryButton.gameObject.activeInHierarchy ? retryButton : closeButton;
                packs[i].navigation = navigation;
            }
        }

        /// <summary>The header drops in, the balance pops, the cards rise in order, then ribbons slam and count up.</summary>
        private void PlayEntrance()
        {
            revealedThisVisit = true;
            SetCardsShown(true);
            EnsureFx();
            if (fx != null) fx.PlayEntrance();
            int order = 0;
            foreach (RamBundleCardPresenter card in cards)
            {
                if (card == null || !card.gameObject.activeInHierarchy) continue;
                card.SetRevealOrder(order++);
                card.PlayReveal();
            }
        }

        /// <summary>Rebuilds every card from the catalog (or greys them without one) and relinks navigation.</summary>
        private void RefreshBundlePriceLabels()
        {
            ResolveAuthoredReferences();
            decimal standardRate = 0m;
            models = catalog != null
                ? RamShopCardModels.Build(catalog, presentation, selectedTender, openRequest, CurrentBalance(), out standardRate)
                : new List<RamShopCardModel>();

            if (models.Count > 0)
                EnsureCardCount(models.Count);

            for (int i = 0; i < cards.Count; i++)
            {
                RamBundleCardPresenter card = cards[i];
                Transform cell = card.transform.parent;
                bool used = models.Count == 0 || i < models.Count;
                if (cell != null && cell != bundleRow && cell.gameObject.activeSelf != used)
                    cell.gameObject.SetActive(used);
                if (!used) continue;
                RamShopCardModel model = models.Count > 0 ? models[i] : null;
                card.Bind(model);
                if (model != null && Application.isPlaying)
                {
                    card.gameObject.name = "Bundle_" + model.Sku;
                    if (cell != null && cell != bundleRow) cell.gameObject.name = "Bundle_" + model.Sku + "Cell";
                }
                LayoutElement layout = cell != null ? cell.GetComponent<LayoutElement>() : null;
                if (layout != null)
                    layout.flexibleWidth = model != null && model.Featured ? 1.3f : 1f;
            }

            RebuildBundleButtons();
            WireCards();
            RefreshTenderAvailability();
            ApplyExplicitNavigation();
            if (InputContext != null) InputContext.ConfigureNavigation();
            if (rateLabel != null)
                rateLabel.text = standardRate > 0m
                    ? $"STANDARD RATE {standardRate.ToString("0.##", CultureInfo.InvariantCulture)} RAM PER $1  \u00b7  BIGGER PACKS ADD BONUS RAM"
                    : "PICK A PACK  \u00b7  LIVE QUOTE BEFORE YOU SIGN";
            ShowRequestBanner();
        }

        /// <summary>Clones the last authored cell until there is one card per pack.</summary>
        private void EnsureCardCount(int count)
        {
            if (bundleRow == null || cards.Count == 0)
                return;

            while (cards.Count < count)
            {
                RamBundleCardPresenter template = cards[cards.Count - 1];
                Transform cell = template.transform.parent;
                if (cell == null || cell == bundleRow)
                    return;
                GameObject clone = Instantiate(cell.gameObject, bundleRow, false);
                clone.name = $"Bundle_{cards.Count + 1}Cell";
                RamBundleCardPresenter card = clone.GetComponentInChildren<RamBundleCardPresenter>(true);
                card.gameObject.name = $"Bundle_{cards.Count + 1}";
                cards.Add(card);
            }
        }

        private void RebuildBundleButtons()
        {
            bundleButtons.Clear();
            foreach (RamBundleCardPresenter card in cards)
            {
                if (card != null && card.transform.parent != null && card.transform.parent.gameObject.activeSelf)
                {
                    Button button = card.GetComponent<Button>();
                    if (button != null) bundleButtons.Add(button);
                }
            }
        }

        private void WireCards()
        {
            foreach (RamBundleCardPresenter card in cards)
            {
                Button button = card != null ? card.GetComponent<Button>() : null;
                if (button == null || !wiredCards.Add(button)) continue;
                RamBundleCardPresenter target = card;
                button.onClick.AddListener(() => SelectCard(target));
            }
        }

        /// <summary>Tender buttons show only for tenders the catalog prices; with SOL alone the rail reads "PAY WITH SOL".</summary>
        private void RefreshTenderAvailability()
        {
            if (catalog == null)
                return;
            foreach ((Button button, string tender) in new[] { (solButton, "SOL"), (usdcButton, "USDC"), (skrButton, "SKR") })
            {
                if (button == null) continue;
                bool priced = catalog.bundles != null && catalog.bundles.Exists(bundle =>
                    bundle?.prices != null && bundle.prices.Exists(price =>
                        price != null && string.Equals(price.tender, tender, StringComparison.OrdinalIgnoreCase)));
                bool show = priced || string.Equals(selectedTender, tender, StringComparison.OrdinalIgnoreCase);
                if (button.gameObject.activeSelf != show)
                    button.gameObject.SetActive(show);
            }
        }

        private void SetCardsShown(bool shown)
        {
            if (bundleRow == null) return;
            if (bundleRowGroup == null)
            {
                bundleRowGroup = bundleRow.GetComponent<CanvasGroup>();
                if (bundleRowGroup == null)
                    bundleRowGroup = bundleRow.gameObject.AddComponent<CanvasGroup>();
            }
            bundleRowGroup.alpha = shown ? (busy ? 0.6f : 1f) : 0f;
        }

        private void ShowLocalBalance()
        {
            string profileId = GameSessionContext.Instance != null ? GameSessionContext.Instance.PlayerProfileId : "";
            if (!string.IsNullOrWhiteSpace(profileId) && PlayerRamBalanceStore.TryGet(profileId, out long stored))
                SetBalance(stored);
            else if (catalog != null && long.TryParse(catalog.authoritativeBalance, NumberStyles.Integer, CultureInfo.InvariantCulture, out long fromCatalog))
                SetBalance(fromCatalog);
        }

        private void SetBalance(long balance)
        {
            displayedBalance = balance;
            balanceKnown = true;
            if (balanceLabel != null)
                balanceLabel.text = "RAM " + Count(balance);
        }

        private void HandleBalanceChanged(string profileId, long balance)
        {
            string current = GameSessionContext.Instance != null ? GameSessionContext.Instance.PlayerProfileId : "";
            if (!string.Equals(profileId, current, StringComparison.Ordinal) || (fx != null && fx.IsCelebrating))
                return;
            SetBalance(balance);
            ShowRequestBanner();
        }

        private static string Count(long value)
        {
            return value.ToString("N0", CultureInfo.InvariantCulture);
        }

        private void PlayCue(PlayerMenuSfxCue cue)
        {
            PlayerMenuSfxResolver.Resolve(null, ref sfxCache)?.PlayCue(cue);
        }

        private void EnsureFx()
        {
            if (fx != null || !Application.isPlaying)
                return;
            fx = GetComponent<RamShopFx>();
            if (fx == null)
                fx = gameObject.AddComponent<RamShopFx>();
        }

        private void RefreshTenderSelectionVisuals()
        {
            SetTenderSelected(solButton, string.Equals(selectedTender, "SOL", StringComparison.OrdinalIgnoreCase));
            SetTenderSelected(usdcButton, string.Equals(selectedTender, "USDC", StringComparison.OrdinalIgnoreCase));
            SetTenderSelected(skrButton, string.Equals(selectedTender, "SKR", StringComparison.OrdinalIgnoreCase));
        }

        private static void SetTenderSelected(Button button, bool selected)
        {
            if (button == null)
                return;

            Transform marker = button.transform.Find("SelectedMark");
            if (marker != null)
                marker.gameObject.SetActive(selected);
        }

        private void SetConfirmationVisible(bool visible)
        {
            if (confirmBackdrop != null) confirmBackdrop.SetActive(visible);
            if (confirmSheet != null) confirmSheet.SetActive(visible);
            if (visible)
            {
                if (fx != null) fx.PlaySheetIn(confirmSheet != null ? confirmSheet.transform as RectTransform : null, confirmBackdrop);
                Update();
                confirmButton?.Select();
            }
        }

        private void SetBusy(bool value, string message = null)
        {
            busy = value;
            PendingIndicatorCall("SetPending", value);
            if (confirmButton != null) confirmButton.interactable = !value;
            if (retryButton != null) retryButton.interactable = !value;
            if (bundleRowGroup != null && bundleRowGroup.alpha > 0f)
            {
                bundleRowGroup.alpha = value ? 0.6f : 1f;
                bundleRowGroup.interactable = !value;
            }
            if (!string.IsNullOrWhiteSpace(message)) SetStatus(message);
            if (!value && refreshWhenIdle && IsVisible)
            {
                refreshWhenIdle = false;
                Refresh();
            }
        }

        private const string GenericCheckoutError = "RAM checkout could not complete. Please retry.";

        private void ShowUnavailable(string message)
        {
            string readable = ShopperMessage(message);
            if (unavailableLabel != null)
            {
                unavailableLabel.gameObject.SetActive(true);
                unavailableLabel.text = readable;
                // The headline carries the reason; the status line under it says what to do, rather than repeating it.
                SetStatus("RETRY checks the market again.");
                return;
            }
            SetStatus(readable);
        }

        /// <summary>
        /// Why the catalog didn't load. No checkout was attempted, so the generic "checkout could not complete" reads as
        /// "the market can't be reached"; a reason the service named is kept.
        /// </summary>
        private static string CatalogLoadError(Exception error)
        {
            string readable = ReadableError(error);
            return readable == GenericCheckoutError ? "Can't reach the RAM market right now." : readable;
        }

        private static string ShopperMessage(string reason)
        {
            switch ((reason ?? string.Empty).Trim())
            {
                case "linked_wallet_required":
                    return "Link this Seeker wallet to your profile before buying RAM.";
                case "player_profile_not_initialized":
                    return "This wallet needs an on-chain player profile before it can buy RAM.";
                case "ram_reconciliation_required":
                    return "Profile RAM and on-chain RAM do not match yet.";
                case "ram_ledger_audit_pending":
                    return "Checking this wallet against the devnet profile.";
                case "payment_not_finalized":
                    return "Payment was sent and is waiting for Devnet finality.";
                case "solana_rpc_unavailable":
                case "solana_rpc_error":
                case "ram_shop_request_failed":
                    return "Devnet is taking longer than expected to respond.";
                case "catalog_not_configured":
                case "checkout_disabled":
                case "bundle_unpriced":
                case "pricing_mode_invalid":
                    return "RAM checkout is temporarily unavailable.";
                case "price_unavailable":
                    // The server had no trustworthy price (stale, uncertain or unreadable) and made no quote.
                    return "Price unavailable. Try again shortly.";
                case "quote_expired_unpaid":
                case "order_not_confirmable":
                    return "That quote expired. Choose the bundle again for a fresh quote.";
                case "ram_shop_devnet_only":
                case "order_cluster_mismatch":
                case "catalog_cluster_mismatch":
                    return "Switch the connected wallet to Devnet and try again.";
                case "payment_execution_failed":
                    return "The Devnet payment failed. No RAM was credited.";
                case "order_not_found":
                    return "The saved RAM order could not be found. Choose a bundle to start again.";
                default:
                    return string.IsNullOrWhiteSpace(reason)
                        ? GenericCheckoutError
                        : reason.Contains("_")
                            ? GenericCheckoutError
                            : reason;
            }
        }

        private void SetStatus(string message)
        {
            if (statusLabel != null) statusLabel.text = message ?? string.Empty;
        }

        private void WireButtons()
        {
            if (buttonsWired) return;
            Wire(solButton, () => SelectTender("SOL"));
            Wire(usdcButton, () => SelectTender("USDC"));
            Wire(skrButton, () => SelectTender("SKR"));
            Wire(retryButton, Retry);
            Wire(closeButton, CloseShop);
            Wire(confirmButton, ConfirmPurchase);
            Wire(cancelConfirmButton, CloseConfirmation);
            WireCards();
            buttonsWired = true;
        }

        private static void Wire(Button button, UnityEngine.Events.UnityAction action)
        {
            if (button == null) return;
            button.onClick.RemoveListener(action);
            button.onClick.AddListener(action);
        }

        private void ResolveServices()
        {
            if (supabaseConfig == null) supabaseConfig = Resources.Load<SupabaseConfigSO>("SupabaseConfig");
            if (shop == null && supabaseConfig != null) shop = new SupabaseRamShopService(supabaseConfig);
            SolanaServiceBridge bridge = SolanaServiceBridge.Instance;
            transactions = bridge != null ? bridge.TxOrchestrator : null;
            wallet = bridge != null ? bridge.WalletService : null;
        }

        private void ResolveAuthoredReferences()
        {
            balanceLabel ??= Find<TMP_Text>("RamBalanceLabel");
            statusLabel ??= Find<TMP_Text>("StatusLabel");
            unavailableLabel ??= Find<TMP_Text>("UnavailableLabel");
            solButton ??= Find<Button>("Tender_SOL");
            usdcButton ??= Find<Button>("Tender_USDC");
            skrButton ??= Find<Button>("Tender_SKR");
            // Unassigned serialized fields can hold the Editor's fake null, so these use Unity's == rather than ??=.
            if (bundleRow == null) bundleRow = FindTransform("BundleRow") as RectTransform;
            if (rateLabel == null) rateLabel = Find<TMP_Text>("FooterHint");
            if (requestBanner == null) requestBanner = FindTransform("RequestBanner")?.gameObject;
            if (requestBannerLabel == null && requestBanner != null)
                requestBannerLabel = requestBanner.GetComponentInChildren<TMP_Text>(true);
            if (tenderRail == null) tenderRail = FindTransform("TenderRail") as RectTransform;
            if (confirmBackdrop == null) confirmBackdrop = FindTransform("ConfirmBackdrop")?.gameObject;
            if (quoteTimerFill == null) quoteTimerFill = Find<Image>("QuoteTimerFill");
            if (quoteTimerLabel == null) quoteTimerLabel = Find<TMP_Text>("QuoteTimerLabel");
            if (fx == null) fx = GetComponent<RamShopFx>();
            cards.Clear();
            if (bundleRow != null)
            {
                foreach (Transform cell in bundleRow)
                {
                    RamBundleCardPresenter card = cell.GetComponentInChildren<RamBundleCardPresenter>(true);
                    if (card != null) cards.Add(card);
                }
            }
            RebuildBundleButtons();
            retryButton ??= Find<Button>("RetryButton");
            closeButton ??= Find<Button>("CloseButton");
            confirmSheet ??= FindTransform("ConfirmSheet")?.gameObject;
            confirmSummaryLabel ??= Find<TMP_Text>("ConfirmSummaryLabel");
            confirmButton ??= Find<Button>("ConfirmButton");
            cancelConfirmButton ??= Find<Button>("CancelConfirmButton");
            if (pendingIndicator == null)
            {
                MonoBehaviour[] behaviours = GetComponentsInChildren<MonoBehaviour>(true);
                foreach (MonoBehaviour behaviour in behaviours)
                {
                    if (behaviour != null && behaviour.GetType().Name == "UiPendingIndicator")
                    {
                        pendingIndicator = behaviour;
                        break;
                    }
                }
            }
        }

        private T Find<T>(string objectName) where T : Component
        {
            Transform child = FindTransform(objectName);
            return child != null ? child.GetComponent<T>() : null;
        }

        private Transform FindTransform(string objectName)
        {
            Transform[] children = GetComponentsInChildren<Transform>(true);
            foreach (Transform child in children) if (child.name == objectName) return child;
            return null;
        }

        private static void AddIfUsable(List<Selectable> order, Selectable selectable)
        {
            if (selectable != null && MenuSelectableNavigation.IsUsable(selectable)) order.Add(selectable);
        }

        private void HandleWalletChanged(string _) => RefreshWhenIdle();
        private void HandleWalletDisconnected() => RefreshWhenIdle();
        private static string ReadableError(Exception error)
        {
            if (error is RamShopServiceException service) return ShopperMessage(service.ErrorCode);
            return string.IsNullOrWhiteSpace(error?.Message)
                ? GenericCheckoutError
                : error.Message;
        }

        private void PendingIndicatorCall(string method, object value = null)
        {
            if (pendingIndicator == null) return;
            if (value == null)
                pendingIndicator.SendMessage(method, SendMessageOptions.DontRequireReceiver);
            else
                pendingIndicator.SendMessage(method, value, SendMessageOptions.DontRequireReceiver);
        }
    }
}
