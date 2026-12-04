using System;
using System.Collections.Generic;
using Chainbound.Combat;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>The species register half of the Database tab (used when a <see cref="ChainlingRegisterView"/> is wired).</summary>
    public partial class ChainlingDatabaseScreen
    {
        const int RegisterColumns = 6;

        ChainlingRegisterFilter registerFilter = ChainlingRegisterFilter.All;
        ChainlingRegisterModel registerModel = new ChainlingRegisterModel();
        readonly List<ChainlingRegisterCell> registerShown = new List<ChainlingRegisterCell>();
        int registerCursor;
        string openSpeciesId = "";
        PlayerRosterSnapshot registerRoster;
        MenuInputContextController registerInput;
        bool registerButtonsWired;

        public bool RegisterMode => registerView != null;
        public ChainlingRegisterView RegisterView => registerView;
        public ChainlingRegisterFilter RegisterFilter => registerFilter;
        public int RegisterCursor => registerCursor;
        public string OpenSpeciesId => openSpeciesId;
        public ChainlingRegisterModel RegisterModel => registerModel;

        /// <summary>Binds the register to given data without the menu, the network or the scene (tests and renders).</summary>
        public void BindRegisterForTests(ChainlingRegisterView view, SpeciesDatabaseSO species, ChainlingDexSnapshot dex,
            PlayerRosterSnapshot roster)
        {
            registerView = view;
            liveFetchArmed = false;
            speciesDatabase = species;
            catalog = EncounterCatalogIndex.Build((EncounterCatalogSourceSO)null);
            dexSnapshot = dex ?? new ChainlingDexSnapshot();
            owned.Clear();
            registerRoster = roster;
            registerFilter = ChainlingRegisterFilter.All;
            registerCursor = 0;
            openSpeciesId = "";
            WireRegisterButtons();
            BindRegister();
        }

        public override void ConfigureInputContext(MenuInputContextController context)
        {
            base.ConfigureInputContext(context);
            if (!RegisterMode || context == null)
                return;
            registerInput = context;
            context.SetContentInputHandler(this);
        }

        protected override void CollectNavigationSelectables(List<Selectable> order)
        {
            // The register moves its own cursor; its cards and buttons are for touch, so none takes D-pad focus.
            if (RegisterMode)
                return;
            base.CollectNavigationSelectables(order);
        }

        public bool TryHandleMove(Vector2 move)
        {
            if (!RegisterMode)
                return false;
            if (!IsVisible)
                return true;

            bool horizontal = Mathf.Abs(move.x) >= 0.5f && Mathf.Abs(move.x) >= Mathf.Abs(move.y);
            bool vertical = !horizontal && Mathf.Abs(move.y) >= 0.5f;
            if (registerView.FileOpen)
            {
                if (horizontal)
                    StepRegisterFile(move.x > 0f ? 1 : -1);
                return true;
            }

            int count = Mathf.Min(registerShown.Count, registerView.CellCount);
            if (count == 0)
                return true;

            int next = registerCursor;
            if (horizontal)
            {
                int column = registerCursor % RegisterColumns + (move.x > 0f ? 1 : -1);
                if (column >= 0 && column < RegisterColumns)
                    next = registerCursor + (move.x > 0f ? 1 : -1);
            }
            else if (vertical)
            {
                next = registerCursor + (move.y > 0f ? -RegisterColumns : RegisterColumns);
                // Down into a short last row lands on its last card.
                if (move.y < 0f && next >= count && registerCursor / RegisterColumns < (count - 1) / RegisterColumns)
                    next = count - 1;
            }

            if (next >= 0 && next < count && next != registerCursor)
            {
                registerCursor = next;
                registerView.SetSelected(registerCursor);
            }

            return true;
        }

        public bool TryHandleSubmit()
        {
            if (!RegisterMode)
                return false;
            if (!IsVisible)
                return true;
            if (registerView.FileOpen)
                OpenRegisterDossier();
            else
                OpenRegisterFile(registerCursor);
            return true;
        }

        void RefreshRegister(int request)
        {
            speciesDatabase = encounterCatalog != null ? encounterCatalog.speciesDatabase : null;
            catalog = EncounterCatalogIndex.Build(encounterCatalog);
            dexSnapshot = LoadDex(request);
            owned.Clear();
            CollectOwned(owned);
            PlayerRosterSnapshot cached = CachedRoster();
            if (cached != null)
                registerRoster = cached;
            WireRegisterButtons();
            FitRegister();
            BindRegister();
            if (Application.isPlaying)
                RefreshRosterAsync(request);
        }

        void BindRegister()
        {
            if (registerView == null)
                return;

            registerModel = ChainlingRegisterModelBuilder.Build(RegisterInputs());
            registerShown.Clear();
            registerShown.AddRange(registerModel.Filtered(registerFilter));
            int count = Mathf.Min(registerShown.Count, registerView.CellCount);
            registerCursor = count > 0 ? Mathf.Clamp(registerCursor, 0, count - 1) : 0;
            ChainlingRegisterArt art = RegisterArt();
            registerView.BindGrid(registerModel, registerFilter, registerShown, art);
            registerView.SetSelected(count > 0 ? registerCursor : -1);

            if (openSpeciesId.Length > 0 && registerModel.Find(openSpeciesId) != null)
                BindOpenFile(markViewed: false);
            else
            {
                openSpeciesId = "";
                registerView.ShowFile(false);
                registerView.SetPrompt(ChainlingRegisterCopy.GridPrompt);
            }
        }

        void OpenRegisterFile(int index)
        {
            if (registerView == null || index < 0 || index >= registerShown.Count)
                return;
            registerCursor = index;
            openSpeciesId = registerShown[index].SpeciesId;
            BindOpenFile(markViewed: true);
        }

        /// <summary>Left/right on an open page: the next or previous file in the current filter, wrapping.</summary>
        void StepRegisterFile(int delta)
        {
            int count = Mathf.Min(registerShown.Count, registerView != null ? registerView.CellCount : 0);
            if (count == 0 || openSpeciesId.Length == 0)
                return;
            OpenRegisterFile(((registerCursor + delta) % count + count) % count);
        }

        void BindOpenFile(bool markViewed)
        {
            ChainlingSpeciesFile page = ChainlingRegisterModelBuilder.BuildFile(RegisterInputs(), registerModel, openSpeciesId);
            // Only opening a page plays its FILED slam; data arriving while it is open just rebinds it.
            if (!markViewed)
                page.PlayFiledSlam = false;
            registerView.BindFile(page, RegisterArt(), Mathf.Min(registerShown.Count, registerView.CellCount) > 1);
            registerView.SetSelected(registerCursor);
            registerView.SetPrompt(ChainlingRegisterCopy.FilePrompt(page.CanOpenDossier));

            ChainlingRegisterState state = page.Cell.State;
            if (markViewed && state != ChainlingRegisterState.Unknown)
            {
                ChainlingDexRecords.MarkViewed(openSpeciesId, state == ChainlingRegisterState.Filed);
                // The cached model predates this opening: mark its card read too, so paging back to it doesn't slam
                // FILED again and the grid drops its NEW circle without waiting for a rebuild.
                ChainlingRegisterCell opened = registerModel.Find(openSpeciesId);
                if (opened != null)
                {
                    opened.IsNew = false;
                    opened.FiledUnopened = false;
                }
            }
        }

        bool TryCloseRegisterFile()
        {
            if (registerView == null || !registerView.FileOpen)
                return false;
            openSpeciesId = "";
            registerView.ShowFile(false);
            BindRegister(); // the page just read loses its NEW circle
            return true;
        }

        void HideRegister()
        {
            openSpeciesId = "";
            if (registerView != null)
                registerView.ShowFile(false);
            if (registerInput != null)
                registerInput.ReleaseContentInputHandler(this);
            registerInput = null;
        }

        void CycleRegisterFilter(int delta)
        {
            if (registerView == null || registerView.FileOpen)
                return;
            int count = Enum.GetValues(typeof(ChainlingRegisterFilter)).Length;
            SetRegisterFilter((ChainlingRegisterFilter)((((int)registerFilter + delta) % count + count) % count));
        }

        void SetRegisterFilter(ChainlingRegisterFilter value)
        {
            if (registerView == null)
                return;
            registerFilter = value;
            registerCursor = 0;
            openSpeciesId = "";
            BindRegister();
        }

        void OpenRegisterDossier()
        {
            ChainlingRegisterCell cell = registerModel != null ? registerModel.Find(openSpeciesId) : null;
            if (cell == null || !cell.Owned)
                return;
            ChainlingsPartyScreen party = FindFirstObjectByType<ChainlingsPartyScreen>(FindObjectsInactive.Include);
            if (party != null)
                party.TryOpenOwnedSpeciesDossier(openSpeciesId);
        }

        /// <summary>Scales the folder down (never up) so it fits the centre slot on narrower screens.</summary>
        void FitRegister()
        {
            if (registerMount == null || !(registerMount.parent is RectTransform stage))
                return;
            Vector2 size = registerMount.rect.width > 1f ? registerMount.rect.size : new Vector2(1500f, 1000f);
            Vector2 room = stage.rect.size - new Vector2(24f, 28f);
            if (room.x <= 0f || room.y <= 0f)
                return;
            float scale = Mathf.Min(1f, room.x / size.x, room.y / size.y);
            registerMount.localScale = new Vector3(scale, scale, 1f);
        }

        void WireRegisterButtons()
        {
            if (registerButtonsWired || registerView == null)
                return;
            registerButtonsWired = true;

            for (int i = 0; i < registerView.CellCount; i++)
            {
                int index = i;
                ChainlingRegisterCellView cell = registerView.Cell(i);
                if (cell != null && cell.Button != null)
                    cell.Button.onClick.AddListener(() => OpenRegisterFile(index));
            }

            foreach (ChainlingRegisterFilter value in Enum.GetValues(typeof(ChainlingRegisterFilter)))
            {
                ChainlingRegisterFilter chosen = value;
                Button button = registerView.FilterButton(value);
                if (button != null)
                    button.onClick.AddListener(() => SetRegisterFilter(chosen));
            }

            if (registerView.PreviousButton != null)
                registerView.PreviousButton.onClick.AddListener(() => StepRegisterFile(-1));
            if (registerView.NextButton != null)
                registerView.NextButton.onClick.AddListener(() => StepRegisterFile(1));
            if (registerView.DossierButton != null)
                registerView.DossierButton.onClick.AddListener(OpenRegisterDossier);
        }

        ChainlingRegisterInputs RegisterInputs()
        {
            return new ChainlingRegisterInputs
            {
                Species = speciesDatabase,
                Dex = dexSnapshot,
                Roster = RegisterRosterEntries(),
                Catalog = catalog,
                IsViewed = ChainlingDexRecords.IsViewed,
                MaterialFor = MaterialFor,
            };
        }

        ChainlingRegisterArt RegisterArt()
        {
            return new ChainlingRegisterArt
            {
                Visual = species => species != null && visualDatabase != null
                    ? visualDatabase.GetProfile(species.speciesId, ChainlingVisualIdentity.BaseVariantId, ChainlingType.None)
                    : null,
                Pedestal = type => typeChrome != null ? typeChrome.ResolvePedestalColor(type) : Color.gray,
                Silhouette = silhouetteMaterial,
            };
        }

        /// <summary>The roster as fetched, plus species owned per the party screen that the fetch didn't list (no stars).</summary>
        List<PlayerRosterEntry> RegisterRosterEntries()
        {
            var entries = new List<PlayerRosterEntry>();
            var listed = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            if (registerRoster != null && registerRoster.chainlings != null)
            {
                foreach (PlayerRosterEntry entry in registerRoster.chainlings)
                {
                    if (entry == null || entry.snapshot == null || string.IsNullOrWhiteSpace(entry.snapshot.speciesId))
                        continue;
                    entries.Add(entry);
                    listed.Add(entry.snapshot.speciesId.Trim());
                }
            }

            foreach (string id in owned)
            {
                if (listed.Add(id))
                    entries.Add(new PlayerRosterEntry { snapshot = new ChainlingSnapshot { speciesId = id } });
            }

            return entries;
        }

        PlayerRosterSnapshot CachedRoster()
        {
            GameSessionContext session = GameSessionContext.Instance;
            if (session == null)
                return null;
            return PlayerProfileReadStore.ResolveOrCreate().TryGetRoster(session.PlayerProfileId, session.WalletAddress, out PlayerRosterSnapshot roster)
                ? roster
                : null;
        }

        /// <summary>The material family a species drops, from the Workbench catalog ("" when none).</summary>
        static string MaterialFor(string speciesId)
        {
            EquipmentFamily[] families = EquipmentWorkbench.Catalog != null ? EquipmentWorkbench.Catalog.families : null;
            if (families == null || string.IsNullOrWhiteSpace(speciesId))
                return "";
            foreach (EquipmentFamily family in families)
            {
                if (family == null || family.species == null)
                    continue;
                foreach (string id in family.species)
                {
                    if (string.Equals(id, speciesId, StringComparison.OrdinalIgnoreCase))
                        return !string.IsNullOrWhiteSpace(family.name) ? family.name : family.id;
                }
            }

            return "";
        }
    }
}
