using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using Chainbound.Combat;
using Chainbound.Combat.Core;
using SignalJam.UI.MenuNavigation.PartyTab;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// The Profile tab: the player's Chainbound Academy student ID (<see cref="AcademyIdCardView"/>) in the
    /// unified-dossier centre slot, with the focus line, TURN OVER and SHARE under it (outside the card, so never in the
    /// shared image). Left/right turns the card over, A shares it, B goes back. The card binds from
    /// <see cref="IPlayerStatsProvider"/>, the Workbench (worn gear), the capture loadout (utility gear) and the party
    /// lead; a switch from the Inventory's equip names the piece and stamps its slot NEW.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class ProfileMenuScreen : MenuScreen, IPlayerMenuTabRequestReceiver, IMenuContentInputHandler
    {
        public const string ProfileScreenId = "profile";

        [Header("Services")]
        [Tooltip("Optional MonoBehaviour implementing IPlayerStatsProvider.")]
        [SerializeField] private MonoBehaviour playerStatsProviderBehaviour;
        [SerializeField] private SupabaseConfigSO supabaseConfig;
        [SerializeField] private ProfileShareCopySO shareCopy;

        [Header("Academy ID card")]
        [SerializeField] private AcademyIdCardView idCard;
        [Tooltip("Holds the fit-to-slot scale; the card's own scale belongs to the flip.")]
        [SerializeField] private RectTransform cardMount;
        [SerializeField] private TMP_Text focusLine;
        [SerializeField] private Button shareButton;
        [SerializeField] private Button turnOverButton;
        [SerializeField, Min(1)] private int shareScale = ProfileShareCardRenderer.DefaultScale;

        [Header("Card data")]
        [SerializeField] private ProfileTitleCatalogSO titleCatalog;
        [SerializeField] private EquipmentPresentationCatalogSO equipmentPresentation;
        [SerializeField] private InventoryItemPresentationCatalogSO itemPresentation;
        [SerializeField] private ChainlingPartyTypeChromePaletteSO typeChrome;
        [SerializeField] private CombatVisualDatabaseSO visualDatabase;
        [SerializeField] private SpeciesDatabaseSO speciesDatabase;

        private IPlayerStatsProvider statsProvider;
        private MenuInputContextController activeInputContext;
        private int statsRequestVersion;
        private int loadoutRequestVersion;
        private int rosterRequestVersion;
        private int lastRefreshFrame = -1;
        private bool buttonsWired;
        private bool sharing;
        private PlayerStatsSnapshot lastStats;
        private CaptureLoadoutSnapshot lastLoadout;
        private PlayerRosterEntry lastLead;
        private PlayerMenuTabRequest pendingRequest;
        private string highlightSlot = "";

        public bool HasEmbeddedLayout
        {
            get
            {
                ResolveAuthoredReferencesFromHierarchy();
                return idCard != null;
            }
        }

        public AcademyIdCardView IdCard => idCard;
        public ProfileCardModel CurrentModel { get; private set; }

        public void ConfigureServices(
            SupabaseConfigSO config,
            MonoBehaviour statsProviderSource = null,
            ProfileShareCopySO copy = null)
        {
            if (config != null)
                supabaseConfig = config;
            if (statsProviderSource != null)
                playerStatsProviderBehaviour = statsProviderSource;
            if (copy != null)
                shareCopy = copy;

            statsProvider = null;
        }

        public void ReceiveTabRequest(PlayerMenuTabRequest request)
        {
            pendingRequest = request;
        }

        public override void Show()
        {
            EquipmentWorkbench.Changed -= HandleEquipmentChanged;
            EquipmentWorkbench.Changed += HandleEquipmentChanged;
            ResolveAuthoredReferencesFromHierarchy();
            WireButtons();
            FitCard();

            PlayerMenuTabRequest request = pendingRequest;
            pendingRequest = null;
            highlightSlot = request != null && request.Reason == PlayerMenuTabRequest.ReasonEquipped
                ? (request.Slot ?? "").Trim().ToLowerInvariant()
                : "";
            idCard?.ShowBack(false, false);
            if (highlightSlot.Length == 0)
                idCard?.ClearEquipHighlight();

            base.Show();
            Refresh();
            ShowFocusLine(request != null ? request.FocusLine : "");
            // Once per visit: stats, gear and the partner arriving later rebind the card without slamming it again.
            if (highlightSlot.Length > 0)
                idCard?.PlayEquipHighlight(highlightSlot);
        }

        /// <summary>
        /// Re-reads stats, capture gear and the partner. Show refreshes, and the menu refreshes the tab it opens right
        /// after; the second call in the same frame is skipped so the stats are fetched once.
        /// </summary>
        public override void Refresh()
        {
            if (Application.isPlaying && lastRefreshFrame == Time.frameCount)
                return;
            lastRefreshFrame = Time.frameCount;
            ResolveAuthoredReferencesFromHierarchy();
            BindCard();
            EquipmentWorkbench.SessionStarted();
            _ = RefreshStatsAsync(++statsRequestVersion);
            _ = RefreshCaptureLoadoutAsync(++loadoutRequestVersion);
            _ = RefreshPartnerAsync(++rosterRequestVersion);
        }

        public override void Hide()
        {
            EquipmentWorkbench.Changed -= HandleEquipmentChanged;
            if (activeInputContext != null)
                activeInputContext.ReleaseContentInputHandler(this);
            activeInputContext = null;
            base.Hide();
        }

        private void OnDestroy() => EquipmentWorkbench.Changed -= HandleEquipmentChanged;

        public override void ConfigureInputContext(MenuInputContextController context)
        {
            base.ConfigureInputContext(context);
            activeInputContext = context;
            if (activeInputContext != null)
                activeInputContext.SetContentInputHandler(this);
        }

        protected override void CollectNavigationSelectables(List<Selectable> order)
        {
            // SHARE and TURN OVER are touch buttons: A shares and left/right turns the card (TryHandleSubmit/Move), so
            // nothing on this tab takes D-pad focus and A never presses a button twice.
        }

        // A switch from another tab hands this screen input before the swap shows it: until the card is on screen,
        // presses are swallowed rather than turning or sharing a card the player can't see.
        public bool TryHandleMove(Vector2 move)
        {
            if (!IsVisible)
                return true;
            if (Mathf.Abs(move.x) < 0.5f || Mathf.Abs(move.x) < Mathf.Abs(move.y))
                return false;
            TurnOver();
            return true;
        }

        public bool TryHandleSubmit()
        {
            if (IsVisible)
                ShareCard();
            return true;
        }

        public override bool TryHandleCancel()
        {
            return false;
        }

        public void TurnOver()
        {
            if (idCard == null)
                return;
            idCard.ShowBack(!idCard.ShowingBack, true);
            ShowFocusLine(idCard.ShowingBack ? "Career record. Turn over for the ID." : "");
        }

        public void ShareCard()
        {
            if (sharing || idCard == null)
                return;

            sharing = true;
            try
            {
                if (CurrentModel == null)
                    BindCard();
                byte[] png = ProfileShareCardRenderer.RenderPng(idCard, CurrentModel, BuildArt(), shareScale);
                if (png == null)
                {
                    ShowFocusLine("Couldn't make the card image. Try again.");
                    return;
                }

                string path = ProfileCardNativeShare.WritePng(png);
                string text = ProfileCardFormatter.FormatShareCopy(
                    shareCopy != null ? shareCopy.Template : ProfileCardFormatter.DefaultShareTemplate,
                    CurrentModel != null ? CurrentModel.DisplayName : "");
                if (!ProfileCardNativeShare.TrySharePng(path, text, out string error) && !string.IsNullOrWhiteSpace(error))
                {
                    Debug.Log($"[ProfileMenuScreen] Card saved to {path} ({error}).", this);
                    ShowFocusLine("Card image saved.");
                }
            }
            catch (Exception exception)
            {
                Debug.LogWarning($"[ProfileMenuScreen] Share failed: {exception.Message}", this);
                ShowFocusLine("Couldn't share the card. Try again.");
            }
            finally
            {
                sharing = false;
            }
        }

        public void ShowFocusLine(string line)
        {
            if (focusLine == null)
                return;
            focusLine.text = string.IsNullOrWhiteSpace(line) ? "" : line.Trim();
        }

        /// <summary>Scales the card down (never up) so it fits the centre slot above the controls on narrower screens.</summary>
        private void FitCard()
        {
            if (cardMount == null || !(cardMount.parent is RectTransform stage))
                return;
            Vector2 card = AcademyIdCardSize;
            Vector2 room = stage.rect.size - new Vector2(24f, 140f);
            if (room.x <= 0f || room.y <= 0f)
                return;
            float scale = Mathf.Min(1f, room.x / card.x, room.y / card.y);
            cardMount.localScale = new Vector3(scale, scale, 1f);
        }

        private Vector2 AcademyIdCardSize => idCard != null && idCard.Rect.rect.width > 1f
            ? idCard.Rect.rect.size
            : new Vector2(1440f, 960f);

        private void HandleEquipmentChanged()
        {
            BindCard();
        }

        private void BindCard()
        {
            if (idCard == null)
                return;

            GameSessionContext session = GameSessionContext.Instance;
            CurrentModel = ProfileCardModelBuilder.Build(new ProfileCardInputs
            {
                Stats = lastStats,
                SessionName = session != null ? session.DisplayName : "",
                Guest = session == null || session.IsGuestSession,
                ProfileId = session != null ? session.PlayerProfileId : "",
                Equipment = EquipmentWorkbench.Current,
                UtilityHeadItemId = lastLoadout != null ? lastLoadout.HeadItemId ?? "" : "",
                UtilityBodyItemId = lastLoadout != null ? lastLoadout.BodyItemId ?? "" : "",
                PartnerEntry = lastLead,
                // The register's filed count once the server sends it; older servers fall back to unique captures.
                DexFiled = lastStats != null && lastStats.dexAvailable ? lastStats.dexFiledCount : (int?)null,
                SpeciesTotal = speciesDatabase != null && speciesDatabase.species != null && speciesDatabase.species.Count > 0
                    ? speciesDatabase.species.Count
                    : ProfileCardModelBuilder.DefaultSpeciesTotal,
                Titles = titleCatalog != null ? titleCatalog.Titles : null,
                HighlightSlot = highlightSlot,
                SpeciesName = SpeciesName,
                ItemName = ItemName,
                DescribeEffect = EquipmentWorkbench.DisplayEffect,
            });
            idCard.Bind(CurrentModel, BuildArt());
        }

        private ProfileCardArt BuildArt()
        {
            return new ProfileCardArt
            {
                WearableIcon = id => equipmentPresentation != null ? equipmentPresentation.WearableIcon(id) : null,
                ItemIcon = ItemIcon,
                PartnerVisual = PartnerVisual,
                PartnerStage = snapshot => typeChrome != null ? typeChrome.ResolveBackgroundColor(TypeOf(snapshot)) : Color.gray,
                PartnerPedestal = snapshot => typeChrome != null ? typeChrome.ResolvePedestalColor(TypeOf(snapshot)) : Color.gray,
            };
        }

        private string SpeciesName(string speciesId)
        {
            SpeciesDefinitionSO species = speciesDatabase != null ? speciesDatabase.GetById(speciesId) : null;
            return species != null ? species.displayName : "";
        }

        private static string ItemName(string itemId)
        {
            return PlayerItemCatalogSeed.TryGet(itemId, out PlayerItemDefinition definition) && definition != null
                ? definition.displayName
                : "";
        }

        private Sprite ItemIcon(string itemId)
        {
            return itemPresentation != null && itemPresentation.TryResolve(itemId, out InventoryItemPresentationEntry entry) && entry != null
                ? entry.rowIcon
                : null;
        }

        private ChainlingType TypeOf(ChainlingSnapshot snapshot)
        {
            SpeciesDefinitionSO species = snapshot != null && speciesDatabase != null ? speciesDatabase.GetById(snapshot.speciesId) : null;
            return species != null ? species.primaryType : ChainlingType.None;
        }

        private CombatVisualProfileSO PartnerVisual(ChainlingSnapshot snapshot)
        {
            if (visualDatabase == null || snapshot == null)
                return null;
            ChainlingVisualIdentity identity = ChainlingVisualIdentity.CloneOrDefault(snapshot.visualIdentity);
            return visualDatabase.GetProfile(
                snapshot.speciesId,
                identity != null ? identity.visualVariantId : ChainlingVisualIdentity.BaseVariantId,
                snapshot.isEntangled ? snapshot.entangledType : ChainlingType.None);
        }

        private async Task RefreshStatsAsync(int requestVersion)
        {
            IPlayerStatsProvider provider = ResolveStatsProvider();
            if (provider == null)
            {
                BindCard();
                return;
            }

            try
            {
                GameSessionContext session = GameSessionContext.Instance;
                PlayerStatsSnapshot stats = await provider.FetchStatsAsync(
                    session != null ? session.PlayerProfileId : "",
                    session != null ? session.WalletAddress : "");
                if (requestVersion != statsRequestVersion)
                    return;
                lastStats = stats;
            }
            catch (Exception exception)
            {
                if (requestVersion != statsRequestVersion)
                    return;
                Debug.LogWarning($"[ProfileMenuScreen] Failed to refresh profile stats: {exception.Message}", this);
            }

            BindCard();
        }

        private async Task RefreshCaptureLoadoutAsync(int requestVersion)
        {
            AuthoritativeCombatSessionService service = FindFirstObjectByType<AuthoritativeCombatSessionService>(FindObjectsInactive.Include);
            if (service == null || !service.IsRolloutEnabled)
                return;

            try
            {
                CaptureLoadoutSnapshot snapshot = await service.FetchAsync();
                if (requestVersion != loadoutRequestVersion)
                    return;
                lastLoadout = snapshot;
                BindCard();
            }
            catch (Exception exception)
            {
                if (requestVersion == loadoutRequestVersion)
                    Debug.LogWarning($"[ProfileMenuScreen] Failed to refresh capture loadout: {exception.Message}", this);
            }
        }

        /// <summary>The partner is the party lead: the cached roster first, then a fresh read when nothing is cached.</summary>
        private async Task RefreshPartnerAsync(int requestVersion)
        {
            GameSessionContext session = GameSessionContext.Instance;
            string profileId = session != null ? session.PlayerProfileId : "";
            string wallet = session != null ? session.WalletAddress : "";
            PlayerProfileReadStore store = PlayerProfileReadStore.ResolveOrCreate();
            if (!store.TryGetRoster(profileId, wallet, out PlayerRosterSnapshot roster) || roster == null)
            {
                IPlayerRosterProvider provider = FindRosterProvider();
                if (provider == null)
                    return;
                try
                {
                    roster = await store.RefreshRosterAsync(provider, profileId, wallet);
                }
                catch (Exception exception)
                {
                    Debug.LogWarning($"[ProfileMenuScreen] Failed to read the party: {exception.Message}", this);
                    return;
                }
            }

            if (requestVersion != rosterRequestVersion)
                return;
            lastLead = PartyLead(roster);
            BindCard();
        }

        public static PlayerRosterEntry PartyLead(PlayerRosterSnapshot roster)
        {
            PlayerRosterEntry lead = null;
            if (roster?.chainlings == null)
                return null;
            foreach (PlayerRosterEntry entry in roster.chainlings)
            {
                if (entry == null || !entry.isPartyMember || entry.snapshot == null)
                    continue;
                if (lead == null || (entry.partySlot >= 0 && (lead.partySlot < 0 || entry.partySlot < lead.partySlot)))
                    lead = entry;
            }

            return lead;
        }

        private static IPlayerRosterProvider FindRosterProvider()
        {
            foreach (MonoBehaviour behaviour in FindObjectsByType<MonoBehaviour>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (behaviour is IPlayerRosterProvider provider)
                    return provider;
            }

            return null;
        }

        private IPlayerStatsProvider ResolveStatsProvider()
        {
            if (statsProvider != null)
                return statsProvider;

            if (playerStatsProviderBehaviour is IPlayerStatsProvider assigned)
                return statsProvider = assigned;

            foreach (MonoBehaviour behaviour in GetComponentsInChildren<MonoBehaviour>(true))
            {
                if (behaviour is IPlayerStatsProvider local)
                    return statsProvider = local;
            }

            foreach (MonoBehaviour behaviour in FindObjectsByType<MonoBehaviour>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (behaviour is IPlayerStatsProvider found)
                    return statsProvider = found;
            }

            if (supabaseConfig == null)
                return null;

            SupabasePlayerStatsProvider supabaseProvider = gameObject.AddComponent<SupabasePlayerStatsProvider>();
            supabaseProvider.Configure(supabaseConfig);
            playerStatsProviderBehaviour = supabaseProvider;
            return statsProvider = supabaseProvider;
        }

        private void WireButtons()
        {
            if (buttonsWired)
                return;
            if (shareButton != null)
            {
                shareButton.onClick.RemoveListener(ShareCard);
                shareButton.onClick.AddListener(ShareCard);
            }

            if (turnOverButton != null)
            {
                turnOverButton.onClick.RemoveListener(TurnOver);
                turnOverButton.onClick.AddListener(TurnOver);
            }

            buttonsWired = true;
        }

        private void ResolveAuthoredReferencesFromHierarchy()
        {
            if (cardMount == null)
                cardMount = transform.Find("IdCardStage/CardMount") as RectTransform;
            if (idCard == null && cardMount != null)
                idCard = cardMount.GetComponentInChildren<AcademyIdCardView>(true);
            if (focusLine == null)
                focusLine = FindChildComponent<TMP_Text>("IdCardStage/Controls/FocusLine");
            if (shareButton == null)
                shareButton = FindChildComponent<Button>("IdCardStage/Controls/ShareButton");
            if (turnOverButton == null)
                turnOverButton = FindChildComponent<Button>("IdCardStage/Controls/TurnOverButton");
        }

        private T FindChildComponent<T>(string path) where T : Component
        {
            Transform child = transform.Find(path);
            return child != null ? child.GetComponent<T>() : null;
        }
    }
}
