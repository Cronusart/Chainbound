using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using Chainbound.Combat;
using SignalJam.UI.MenuNavigation.PartyTab;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// STYLE page of the Chainling dossier: cosmetics only. A live photo preview, then one row per style slot grouped as
    /// APPEARANCE and IN BATTLE. Pressing a row (A or a tap) files the next option the player owns; the arrow ends of a
    /// row step back and forth by touch. SAVE files the look to the player's profile, REVERT drops unsaved changes, and
    /// the stamp on the photo says whether the look on the page is ON FILE or UNSAVED.
    /// The layout is authored in ChainlingDetailView.prefab (StylePage/Content); this fills it in.
    /// </summary>
    [DisallowMultipleComponent]
    public class ChainlingStylePanel : MonoBehaviour
    {
        private const int PageNumber = 4;

        private enum StyleSlot
        {
            Variant,
            Aura,
            HudCard,
            PartyColumn,
            IdleLoop,
            IdleFlourish,
            Melee,
            Ranged,
            Hit,
            SwapOut,
            Ko,
            Victory,
            SwapIn,
        }

        private struct StyleOption
        {
            public string id;
            public string label;
            public bool free;
        }

        private static readonly StyleSlot[] AppearanceSlots =
        {
            StyleSlot.Variant,
            StyleSlot.Aura,
            StyleSlot.PartyColumn,
            StyleSlot.HudCard,
        };

        private static readonly StyleSlot[] BattleSlots =
        {
            StyleSlot.IdleLoop,
            StyleSlot.IdleFlourish,
            StyleSlot.Melee,
            StyleSlot.Ranged,
            StyleSlot.Hit,
            StyleSlot.SwapIn,
            StyleSlot.SwapOut,
            StyleSlot.Ko,
            StyleSlot.Victory,
        };

        [Header("Services")]
        [SerializeField] private SupabaseConfigSO supabaseConfig;
        [SerializeField] private MonoBehaviour cosmeticInventoryServiceBehaviour;
        [SerializeField] private MonoBehaviour visualIdentityServiceBehaviour;

        [Header("Data")]
        [SerializeField] private CombatVisualDatabaseSO visualDatabase;
        [SerializeField] private ChainlingVisualIdentityDatabaseSO identityDatabase;
        [SerializeField] private SpeciesDatabaseSO speciesDatabase;
        [SerializeField] private ChainlingPartyTypeChromePaletteSO typeChrome;

        [Header("File header")]
        [SerializeField] private TMP_Text fileLabel;

        [Header("Preview")]
        [SerializeField] private DossierPortrait preview;
        [SerializeField] private Image previewStage;
        [SerializeField] private Image previewPedestal;
        [SerializeField] private TMP_Text previewCaption;
        [Tooltip("ON FILE when the page matches the saved look, UNSAVED otherwise.")]
        [SerializeField] private DossierStamp fileStamp;

        [Header("Options")]
        [SerializeField] private RectTransform appearanceRoot;
        [SerializeField] private RectTransform battleRoot;
        [Tooltip("Inactive option row cloned once per style slot.")]
        [SerializeField] private DossierRowView optionTemplate;

        [Header("Actions")]
        [SerializeField] private Button saveButton;
        [SerializeField] private Button revertButton;
        [SerializeField] private TMP_Text statusLabel;

        [Header("Inks")]
        [SerializeField] private Color onFileInk = new Color(0.329f, 0.494f, 0.392f, 1f);
        [SerializeField] private Color unsavedInk = new Color(0.702f, 0.220f, 0.192f, 1f);

        private readonly List<DossierRowView> rows = new List<DossierRowView>();
        private readonly List<string> ownedCosmeticIds = new List<string>();
        private PlayerRosterSnapshot rosterCache;
        private PlayerRosterEntry entry;
        private ChainlingVisualIdentity editingIdentity;
        private ChainlingVisualIdentity savedIdentity;
        private bool isSaving;
        private bool listenersBound;
        private ICosmeticInventoryService cosmeticInventoryService;
        private IMenuVisualIdentityService visualIdentityService;

        public event Action<ChainlingVisualIdentity> PreviewIdentityChanged;
        public event Action<ChainlingVisualIdentity> Saved;

        private string CurrentSpeciesId => entry != null && entry.snapshot != null ? entry.snapshot.speciesId : string.Empty;

        /// <summary>True while the page shows a look that has not been saved yet.</summary>
        public bool HasUnsavedChanges => editingIdentity != null && savedIdentity != null && !SameLook(editingIdentity, savedIdentity);

        /// <summary>The authored prefab carries the layout; nothing is built at runtime.</summary>
        public void BuildDefaultLayoutForEditor()
        {
        }

        private void OnEnable()
        {
            EnsureButtonListeners();
        }

        /// <summary>SAVE and REVERT listeners, once; Bind calls this too so a bind before OnEnable still wires them.</summary>
        private void EnsureButtonListeners()
        {
            if (listenersBound)
                return;
            if (saveButton != null)
                saveButton.onClick.AddListener(HandleSaveClicked);
            if (revertButton != null)
                revertButton.onClick.AddListener(HandleRevertClicked);
            listenersBound = true;
        }

        private void OnDisable()
        {
            if (!listenersBound)
                return;
            if (saveButton != null)
                saveButton.onClick.RemoveListener(HandleSaveClicked);
            if (revertButton != null)
                revertButton.onClick.RemoveListener(HandleRevertClicked);
            listenersBound = false;
        }

        public void Configure(
            SupabaseConfigSO config,
            CombatVisualDatabaseSO combatVisualDatabase,
            ChainlingVisualIdentityDatabaseSO chainlingIdentityDatabase,
            MonoBehaviour cosmeticInventoryServiceSource,
            MonoBehaviour visualIdentityServiceSource = null,
            SpeciesDatabaseSO speciesDb = null)
        {
            if (config != null)
                supabaseConfig = config;
            if (combatVisualDatabase != null)
                visualDatabase = combatVisualDatabase;
            if (chainlingIdentityDatabase != null)
                identityDatabase = chainlingIdentityDatabase;
            if (speciesDb != null)
                speciesDatabase = speciesDb;
            if (cosmeticInventoryServiceSource != null)
            {
                cosmeticInventoryServiceBehaviour = cosmeticInventoryServiceSource;
                cosmeticInventoryService = null;
            }

            if (visualIdentityServiceSource != null)
            {
                visualIdentityServiceBehaviour = visualIdentityServiceSource;
                visualIdentityService = null;
            }
        }

        public void Bind(PlayerRosterEntry rosterEntry, PlayerRosterSnapshot cache)
        {
            EnsureButtonListeners();
            entry = rosterEntry;
            rosterCache = cache;
            savedIdentity = ChainlingVisualIdentity.CloneForPlayerSave(entry != null && entry.snapshot != null
                ? entry.snapshot.visualIdentity
                : null);
            editingIdentity = ChainlingVisualIdentity.CloneForPlayerSave(savedIdentity);
            isSaving = false;

            if (fileLabel != null)
                fileLabel.text = DossierCopy.FileLine(DossierCopy.ResolveSpeciesNumber(speciesDatabase, CurrentSpeciesId), PageNumber);
            SpeciesDefinitionSO species = speciesDatabase != null ? speciesDatabase.GetById(CurrentSpeciesId) : null;
            ChainlingType type = species != null ? species.primaryType : ChainlingType.None;
            if (previewStage != null && typeChrome != null)
                previewStage.color = typeChrome.ResolveBackgroundColor(type);
            if (previewPedestal != null && typeChrome != null)
                previewPedestal.color = typeChrome.ResolvePedestalColor(type);

            EnsureRows();
            SetStatus("");
            _ = RefreshOwnershipAsync();
            RefreshRows();
            RefreshPreview();
        }

        public void RefreshCosmeticOwnership()
        {
            cosmeticInventoryService = ResolveCosmeticInventoryService();
            if (cosmeticInventoryService is ICosmeticInventoryProvenanceService provenanceService)
                provenanceService.ClearCosmeticCache();

            _ = RefreshOwnershipAsync();
        }

        private async Task RefreshOwnershipAsync()
        {
            cosmeticInventoryService = ResolveCosmeticInventoryService();
            if (cosmeticInventoryService == null)
            {
                ownedCosmeticIds.Clear();
                RefreshRows();
                return;
            }

            var session = GameSessionContext.Instance;
            IReadOnlyList<string> owned = await cosmeticInventoryService.FetchOwnedCosmeticIdsAsync(
                session != null ? session.PlayerProfileId : "",
                session != null ? session.WalletAddress : "");
            if (this == null)
                return;

            ownedCosmeticIds.Clear();
            if (owned != null)
                ownedCosmeticIds.AddRange(owned);
            RefreshRows();
        }

        private void EnsureRows()
        {
            if (rows.Count > 0 || optionTemplate == null)
                return;

            optionTemplate.gameObject.SetActive(false);
            for (int i = 0; i < AppearanceSlots.Length; i++)
                rows.Add(CreateRow(AppearanceSlots[i], appearanceRoot));
            for (int i = 0; i < BattleSlots.Length; i++)
                rows.Add(CreateRow(BattleSlots[i], battleRoot));
        }

        private DossierRowView CreateRow(StyleSlot slot, RectTransform parent)
        {
            DossierRowView row = Instantiate(optionTemplate, parent != null ? parent : optionTemplate.transform.parent);
            row.name = $"Style_{slot}";
            row.gameObject.SetActive(true);
            row.Payload = slot;
            if (row.Button != null)
                row.Button.onClick.AddListener(() => Step(slot, 1));
            if (row.PreviousArrow != null)
                row.PreviousArrow.Clicked += step => Step(slot, step);
            if (row.NextArrow != null)
                row.NextArrow.Clicked += step => Step(slot, step);
            return row;
        }

        private void RefreshRows()
        {
            if (editingIdentity == null)
                editingIdentity = ChainlingVisualIdentity.CreateDefault();

            for (int i = 0; i < rows.Count; i++)
            {
                DossierRowView row = rows[i];
                if (row == null || !(row.Payload is StyleSlot slot))
                    continue;

                List<StyleOption> options = BuildOptions(slot);
                int current = IndexOf(options, GetCurrentId(slot));
                int available = 0;
                int ownedIndex = 0;
                for (int o = 0; o < options.Count; o++)
                {
                    if (!IsOptionAvailable(options[o]))
                        continue;
                    if (o == current)
                        ownedIndex = available;
                    available++;
                }

                int locked = options.Count - available;
                row.SetTitle(SlotLabel(slot));
                row.SetValue(current >= 0 ? options[current].label : "Default");
                row.SetMeta(DossierCopy.OptionMeta(ownedIndex, available, locked));
                row.SetArrowsVisible(available > 1);
                row.SetLocked(available <= 1 && locked > 0);
                bool changed = savedIdentity != null &&
                               !string.Equals(GetId(savedIdentity, slot), GetCurrentId(slot), StringComparison.Ordinal);
                row.SetChip(changed ? "CHANGED" : "", unsavedInk);
            }

            RefreshFileStamp();
        }

        /// <summary>Steps the slot to the next (or previous) option the player owns and previews it.</summary>
        private void Step(StyleSlot slot, int direction)
        {
            if (isSaving || editingIdentity == null)
                return;

            List<StyleOption> options = BuildOptions(slot);
            if (options.Count == 0)
                return;

            int current = Mathf.Max(0, IndexOf(options, GetCurrentId(slot)));
            int step = direction < 0 ? -1 : 1;
            for (int i = 1; i <= options.Count; i++)
            {
                int candidate = ((current + step * i) % options.Count + options.Count) % options.Count;
                if (candidate == current)
                    break;
                if (!IsOptionAvailable(options[candidate]))
                    continue;

                SetCurrentId(slot, options[candidate].id);
                editingIdentity = ChainlingVisualIdentity.CloneForPlayerSave(editingIdentity);
                SetStatus("");
                RefreshRows();
                RefreshPreview();
                return;
            }

            int locked = 0;
            for (int i = 0; i < options.Count; i++)
            {
                if (!IsOptionAvailable(options[i]))
                    locked++;
            }

            SetStatus(locked > 0
                ? $"The other {SlotLabel(slot).ToLowerInvariant()} options are locked."
                : $"Only one {SlotLabel(slot).ToLowerInvariant()} option so far.");
        }

        private void HandleRevertClicked()
        {
            if (isSaving)
                return;
            if (!HasUnsavedChanges)
            {
                SetStatus("Nothing to revert.");
                return;
            }

            editingIdentity = ChainlingVisualIdentity.CloneForPlayerSave(savedIdentity);
            SetStatus("Back to the look on file.");
            RefreshRows();
            RefreshPreview();
        }

        private async void HandleSaveClicked()
        {
            if (isSaving || entry == null || entry.snapshot == null)
                return;
            if (!HasUnsavedChanges)
            {
                SetStatus("This look is already on file.");
                return;
            }

            IMenuVisualIdentityService service = ResolveVisualIdentityService();
            if (service == null)
            {
                SetStatus("Style saving is offline.");
                return;
            }

            isSaving = true;
            SetStatus("Filing the new look…");
            var session = GameSessionContext.Instance;
            IReadOnlyDictionary<string, string> cosmeticAssetIdsByCosmeticId = null;
            cosmeticInventoryService = ResolveCosmeticInventoryService();
            if (cosmeticInventoryService is ICosmeticInventoryProvenanceService provenanceService)
                cosmeticAssetIdsByCosmeticId = provenanceService.GetAssetIdsByCosmeticId();

            VisualIdentityMutationResult result = await service.SaveVisualIdentityAsync(
                session != null ? session.PlayerProfileId : "",
                session != null ? session.WalletAddress : "",
                session != null ? session.AuthUserId : "",
                entry.snapshot.backendChainlingId,
                editingIdentity,
                ownedCosmeticIds,
                rosterCache,
                identityDatabase,
                entry.snapshot.speciesId,
                cosmeticAssetIdsByCosmeticId);
            if (this == null)
                return;

            isSaving = false;
            if (result == null || !result.success)
            {
                SetStatus(result != null && !string.IsNullOrWhiteSpace(result.error) ? result.error : "The look didn't save.");
                return;
            }

            editingIdentity = ChainlingVisualIdentity.CloneForPlayerSave(result.visualIdentity);
            savedIdentity = ChainlingVisualIdentity.CloneForPlayerSave(editingIdentity);
            entry.snapshot.visualIdentity = ChainlingVisualIdentity.CloneForPlayerSave(editingIdentity);
            SetStatus("New look filed.");
            RefreshRows();
            RefreshPreview();
            Saved?.Invoke(editingIdentity);
            RefreshCosmeticOwnership();
        }

        private void RefreshPreview()
        {
            ChainlingSnapshot snapshot = entry != null ? entry.snapshot : null;
            CombatVisualProfileSO profile = null;
            if (visualDatabase != null && snapshot != null)
            {
                ChainlingType entangledType = snapshot.isEntangled ? snapshot.entangledType : ChainlingType.None;
                profile = visualDatabase.GetProfile(
                    snapshot.speciesId,
                    editingIdentity != null ? editingIdentity.visualVariantId : ChainlingVisualIdentity.BaseVariantId,
                    entangledType);
            }

            if (preview != null)
                preview.Show(profile);
            if (previewCaption != null)
            {
                List<StyleOption> variants = BuildOptions(StyleSlot.Variant);
                int index = IndexOf(variants, GetCurrentId(StyleSlot.Variant));
                previewCaption.text = (index >= 0 ? variants[index].label : "Base Variant").ToUpperInvariant();
            }

            RefreshFileStamp();
            PreviewIdentityChanged?.Invoke(ChainlingVisualIdentity.CloneForPlayerSave(editingIdentity));
        }

        private void RefreshFileStamp()
        {
            if (fileStamp == null)
                return;
            bool dirty = HasUnsavedChanges;
            fileStamp.Show(dirty ? "UNSAVED" : "ON FILE", dirty ? unsavedInk : onFileInk);
        }

        private List<StyleOption> BuildOptions(StyleSlot slot)
        {
            var options = new List<StyleOption>();
            switch (slot)
            {
                case StyleSlot.Variant:
                    options.Add(new StyleOption { id = ChainlingVisualIdentity.BaseVariantId, label = "Base Variant", free = true });
                    if (visualDatabase != null && entry != null && entry.snapshot != null)
                    {
                        var entries = visualDatabase.GetEntriesForSpecies(entry.snapshot.speciesId);
                        for (int i = 0; i < entries.Count; i++)
                        {
                            var visual = entries[i];
                            string id = ChainlingVisualIdentity.NormalizeId(visual.visualVariantId, ChainlingVisualIdentity.BaseVariantId);
                            AddUnique(options, id, visual.profile != null && !string.IsNullOrWhiteSpace(visual.profile.displayName)
                                ? visual.profile.displayName
                                : id, IsFreeId(id));
                        }
                    }
                    break;
                case StyleSlot.Aura:
                    options.Add(new StyleOption { id = ChainlingVisualIdentity.NoneId, label = "No Aura", free = true });
                    AddDefinitions(options, identityDatabase != null ? identityDatabase.Auras : null);
                    break;
                case StyleSlot.HudCard:
                    options.Add(new StyleOption { id = ChainlingVisualIdentity.DefaultId, label = "Default HUD Card", free = true });
                    AddDefinitions(options, identityDatabase != null ? identityDatabase.HudCardVariants : null);
                    break;
                case StyleSlot.PartyColumn:
                    options.Add(new StyleOption { id = ChainlingVisualIdentity.DefaultId, label = "Default Party Card", free = true });
                    AddDefinitions(options, identityDatabase != null ? identityDatabase.PartyColumnVariants : null);
                    break;
                case StyleSlot.IdleLoop:
                    options.Add(new StyleOption { id = ChainlingVisualIdentity.NoneId, label = "Default Idle", free = true });
                    AddDefinitions(options, identityDatabase != null ? identityDatabase.IdleStyles : null);
                    break;
                case StyleSlot.IdleFlourish:
                    options.Add(new StyleOption { id = ChainlingVisualIdentity.NoneId, label = "No Flourish", free = true });
                    AddDefinitions(options, identityDatabase != null ? identityDatabase.IdleFlourishes : null);
                    break;
                case StyleSlot.Melee:
                    options.Add(new StyleOption { id = ChainlingVisualIdentity.NoneId, label = "Default Melee", free = true });
                    AddDefinitions(options, identityDatabase != null ? identityDatabase.MeleeAttackStyles : null);
                    break;
                case StyleSlot.Ranged:
                    options.Add(new StyleOption { id = ChainlingVisualIdentity.NoneId, label = "Default Ranged", free = true });
                    AddDefinitions(options, identityDatabase != null ? identityDatabase.RangedAttackStyles : null);
                    break;
                case StyleSlot.Hit:
                    options.Add(new StyleOption { id = ChainlingVisualIdentity.NoneId, label = "Default Hit", free = true });
                    AddDefinitions(options, identityDatabase != null ? identityDatabase.HitReactionStyles : null);
                    break;
                case StyleSlot.SwapOut:
                    options.Add(new StyleOption { id = ChainlingVisualIdentity.DefaultId, label = "Default Swap Out", free = true });
                    AddDefinitions(options, identityDatabase != null ? identityDatabase.SwapOutFx : null);
                    break;
                case StyleSlot.Ko:
                    options.Add(new StyleOption { id = ChainlingVisualIdentity.NoneId, label = "Default KO", free = true });
                    AddDefinitions(options, identityDatabase != null ? identityDatabase.KoFx : null);
                    break;
                case StyleSlot.Victory:
                    options.Add(new StyleOption { id = ChainlingVisualIdentity.DefaultId, label = "Default Victory", free = true });
                    AddDefinitions(options, identityDatabase != null ? identityDatabase.VictoryPoses : null);
                    break;
                case StyleSlot.SwapIn:
                    options.Add(new StyleOption { id = ChainlingVisualIdentity.DefaultId, label = "Default Swap In", free = true });
                    AddDefinitions(options, identityDatabase != null ? identityDatabase.SwapInFx : null);
                    break;
            }

            return options;
        }

        private void AddDefinitions<T>(List<StyleOption> options, IReadOnlyList<T> definitions)
            where T : ChainlingVisualDefinitionSO
        {
            if (definitions == null)
                return;

            for (int i = 0; i < definitions.Count; i++)
            {
                T def = definitions[i];
                if (def == null)
                    continue;
                if (!def.IsCompatibleWith(CurrentSpeciesId, editingIdentity != null ? editingIdentity.visualVariantId : ChainlingVisualIdentity.BaseVariantId))
                    continue;

                AddUnique(options, def.Id, def.DisplayName, IsFreeId(def.Id));
            }
        }

        private static void AddUnique(List<StyleOption> options, string id, string label, bool free)
        {
            if (string.IsNullOrWhiteSpace(id))
                return;

            for (int i = 0; i < options.Count; i++)
            {
                if (string.Equals(options[i].id, id, StringComparison.Ordinal))
                    return;
            }

            options.Add(new StyleOption { id = id, label = string.IsNullOrWhiteSpace(label) ? id : label, free = free });
        }

        private static int IndexOf(List<StyleOption> options, string id)
        {
            for (int i = 0; i < options.Count; i++)
            {
                if (string.Equals(options[i].id, id, StringComparison.Ordinal))
                    return i;
            }

            return string.IsNullOrWhiteSpace(id) && options.Count > 0 ? 0 : -1;
        }

        private bool IsOptionAvailable(StyleOption option)
        {
            if (option.free || IsFreeId(option.id))
                return true;
            for (int i = 0; i < ownedCosmeticIds.Count; i++)
            {
                if (string.Equals(ownedCosmeticIds[i], option.id, StringComparison.Ordinal))
                    return true;
            }

            return false;
        }

        private string GetCurrentId(StyleSlot slot)
        {
            return GetId(editingIdentity, slot);
        }

        private static string GetId(ChainlingVisualIdentity identity, StyleSlot slot)
        {
            if (identity == null)
                return "";
            switch (slot)
            {
                case StyleSlot.Variant: return identity.visualVariantId;
                case StyleSlot.Aura: return identity.auraId;
                case StyleSlot.HudCard: return identity.hudCardVariantId;
                case StyleSlot.PartyColumn: return identity.partyColumnVariantId;
                case StyleSlot.IdleLoop: return identity.idleStyleId;
                case StyleSlot.IdleFlourish: return identity.idleFlourishId;
                case StyleSlot.Melee: return identity.meleeAttackStyleId;
                case StyleSlot.Ranged: return identity.rangedAttackStyleId;
                case StyleSlot.Hit: return identity.hitReactionStyleId;
                case StyleSlot.SwapOut: return identity.swapOutFxId;
                case StyleSlot.Ko: return identity.koFxId;
                case StyleSlot.Victory: return identity.victoryPoseId;
                case StyleSlot.SwapIn: return identity.swapInFxId;
                default: return "";
            }
        }

        private static bool SameLook(ChainlingVisualIdentity a, ChainlingVisualIdentity b)
        {
            foreach (StyleSlot slot in (StyleSlot[])Enum.GetValues(typeof(StyleSlot)))
            {
                if (!string.Equals(GetId(a, slot) ?? "", GetId(b, slot) ?? "", StringComparison.Ordinal))
                    return false;
            }

            return string.Equals(a.attackerKoStyleId ?? "", b.attackerKoStyleId ?? "", StringComparison.Ordinal);
        }

        private void SetCurrentId(StyleSlot slot, string id)
        {
            switch (slot)
            {
                case StyleSlot.Variant:
                    editingIdentity.visualVariantId = id;
                    ResetVariantIncompatibleAnimationCosmetics();
                    break;
                case StyleSlot.Aura: editingIdentity.auraId = id; break;
                case StyleSlot.HudCard: editingIdentity.hudCardVariantId = id; break;
                case StyleSlot.PartyColumn: editingIdentity.partyColumnVariantId = id; break;
                case StyleSlot.IdleLoop: editingIdentity.idleStyleId = id; break;
                case StyleSlot.IdleFlourish: editingIdentity.idleFlourishId = id; break;
                case StyleSlot.Melee: editingIdentity.meleeAttackStyleId = id; break;
                case StyleSlot.Ranged: editingIdentity.rangedAttackStyleId = id; break;
                case StyleSlot.Hit: editingIdentity.hitReactionStyleId = id; break;
                case StyleSlot.SwapOut: editingIdentity.swapOutFxId = id; break;
                case StyleSlot.Ko: editingIdentity.koFxId = id; break;
                case StyleSlot.Victory: editingIdentity.victoryPoseId = id; break;
                case StyleSlot.SwapIn: editingIdentity.swapInFxId = id; break;
            }
        }

        private static string SlotLabel(StyleSlot slot)
        {
            switch (slot)
            {
                case StyleSlot.Variant: return "VARIANT";
                case StyleSlot.Aura: return "AURA";
                case StyleSlot.HudCard: return "HUD CARD";
                case StyleSlot.PartyColumn: return "PARTY CARD";
                case StyleSlot.IdleLoop: return "IDLE";
                case StyleSlot.IdleFlourish: return "FLOURISH";
                case StyleSlot.Melee: return "MELEE";
                case StyleSlot.Ranged: return "RANGED";
                case StyleSlot.Hit: return "HIT";
                case StyleSlot.SwapOut: return "SWAP OUT";
                case StyleSlot.Ko: return "KO";
                case StyleSlot.Victory: return "VICTORY";
                case StyleSlot.SwapIn: return "SWAP IN";
                default: return "STYLE";
            }
        }

        private void ResetVariantIncompatibleAnimationCosmetics()
        {
            if (editingIdentity == null || identityDatabase == null)
                return;

            string speciesId = CurrentSpeciesId;
            string variantId = editingIdentity.visualVariantId;

            if (!IsCompatible(identityDatabase.GetSwapInFx(editingIdentity.swapInFxId), speciesId, variantId))
                editingIdentity.swapInFxId = ChainlingVisualIdentity.DefaultId;
            if (!IsCompatible(identityDatabase.GetSwapOutFx(editingIdentity.swapOutFxId), speciesId, variantId))
                editingIdentity.swapOutFxId = ChainlingVisualIdentity.DefaultId;
            if (!IsCompatible(identityDatabase.GetKoFx(editingIdentity.koFxId), speciesId, variantId))
                editingIdentity.koFxId = ChainlingVisualIdentity.NoneId;
            if (!IsCompatible(identityDatabase.GetIdleStyle(editingIdentity.idleStyleId), speciesId, variantId))
                editingIdentity.idleStyleId = ChainlingVisualIdentity.NoneId;
            if (!IsCompatible(identityDatabase.GetIdleFlourish(editingIdentity.idleFlourishId), speciesId, variantId))
                editingIdentity.idleFlourishId = ChainlingVisualIdentity.NoneId;
            if (!IsCompatible(identityDatabase.GetMeleeAttackStyle(editingIdentity.meleeAttackStyleId), speciesId, variantId))
                editingIdentity.meleeAttackStyleId = ChainlingVisualIdentity.NoneId;
            if (!IsCompatible(identityDatabase.GetRangedAttackStyle(editingIdentity.rangedAttackStyleId), speciesId, variantId))
                editingIdentity.rangedAttackStyleId = ChainlingVisualIdentity.NoneId;
            if (!IsCompatible(identityDatabase.GetHitReactionStyle(editingIdentity.hitReactionStyleId), speciesId, variantId))
                editingIdentity.hitReactionStyleId = ChainlingVisualIdentity.NoneId;
            if (!IsCompatible(identityDatabase.GetAttackerKoStyle(editingIdentity.attackerKoStyleId), speciesId, variantId))
                editingIdentity.attackerKoStyleId = ChainlingVisualIdentity.NoneId;
        }

        private static bool IsCompatible(ChainlingVisualDefinitionSO definition, string speciesId, string visualVariantId)
        {
            return definition == null || definition.IsCompatibleWith(speciesId, visualVariantId);
        }

        private void SetStatus(string value)
        {
            if (statusLabel != null)
                statusLabel.text = value ?? "";
        }

        private ICosmeticInventoryService ResolveCosmeticInventoryService()
        {
            if (cosmeticInventoryService != null)
                return cosmeticInventoryService;
            if (cosmeticInventoryServiceBehaviour is ICosmeticInventoryService assigned)
                return assigned;

            MonoBehaviour[] behaviours = FindObjectsByType<MonoBehaviour>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            for (int i = 0; i < behaviours.Length; i++)
            {
                if (behaviours[i] is ICosmeticInventoryService service)
                    return service;
            }

            return null;
        }

        private IMenuVisualIdentityService ResolveVisualIdentityService()
        {
            if (visualIdentityService != null)
                return visualIdentityService;
            if (visualIdentityServiceBehaviour is IMenuVisualIdentityService assigned)
            {
                visualIdentityService = assigned;
                return visualIdentityService;
            }

            MonoBehaviour[] behaviours = FindObjectsByType<MonoBehaviour>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            for (int i = 0; i < behaviours.Length; i++)
            {
                if (behaviours[i] is IMenuVisualIdentityService service)
                {
                    visualIdentityService = service;
                    return visualIdentityService;
                }
            }

            return null;
        }

        private static bool IsFreeId(string id)
        {
            return string.IsNullOrWhiteSpace(id) ||
                   string.Equals(id, ChainlingVisualIdentity.NoneId, StringComparison.Ordinal) ||
                   string.Equals(id, ChainlingVisualIdentity.DefaultId, StringComparison.Ordinal) ||
                   string.Equals(id, ChainlingVisualIdentity.BaseVariantId, StringComparison.Ordinal) ||
                   string.Equals(id, ChainlingVisualIdentity.EntangledVariantId, StringComparison.Ordinal);
        }
    }
}
