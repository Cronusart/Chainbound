using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using Chainbound.Combat;
using SignalJam.UI.MenuNavigation.PartyTab;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// MOVES page of the Chainling dossier: the loadout slots on top (4 plus one per Cycle, up to 9), then only the owned
    /// moves this Chainling can equip, and a details card for whatever has focus. A on a filled slot removes the move, A
    /// on a free move files it into the first open slot, and when every slot is full it asks which slot to swap out.
    /// Moves that don't fit are counted in one line instead of listed. Read-only during a capture reveal. The slot holding
    /// the move the Chainling had when it was caught gets an AT CAPTURE stamp, and its card says so.
    /// The layout is authored in ChainlingDetailView.prefab (MovesPage/Content); this fills it from the move inventory.
    /// </summary>
    [DisallowMultipleComponent]
    public class ChainlingMoveEquipPanel : MonoBehaviour
    {
        private const int PageNumber = 2;

        private enum RowKind
        {
            FilledSlot,
            EmptySlot,
            Move,
        }

        private sealed class RowData
        {
            public RowKind kind;
            public int slot = -1;
            public MenuMoveItem move;
            public LoadoutValidationResult validation;
            /// <summary>A filled slot holding the move the Chainling had when it was caught.</summary>
            public bool atCapture;
        }

        [Header("Services")]
        [SerializeField] private MonoBehaviour moveInventoryProviderBehaviour;
        [SerializeField] private MonoBehaviour moveEquipServiceBehaviour;

        [Header("Data")]
        [SerializeField] private SpeciesDatabaseSO speciesDatabase;
        [SerializeField] private MoveDatabaseSO moveDatabase;
        [SerializeField] private TypeIconPaletteSO typeIcons;
        [SerializeField] private PartyTabMoveRarityPaletteSO rarityPalette;

        [Header("File header")]
        [SerializeField] private TMP_Text fileLabel;
        [SerializeField] private TMP_Text slotSummaryLabel;

        [Header("Loadout slots")]
        [SerializeField] private RectTransform loadoutRoot;
        [Tooltip("Inactive slot row cloned once per open or filled slot.")]
        [SerializeField] private DossierRowView slotTemplate;
        [SerializeField] private TMP_Text nextSlotNote;

        [Header("Moves that fit")]
        [Tooltip("The scroll content (Content/Viewport/Rows).")]
        [SerializeField] private RectTransform moveRowsRoot;
        [SerializeField] private RectTransform fitRoot;
        [Tooltip("Inactive move row cloned once per move that fits.")]
        [SerializeField] private DossierRowView moveRowTemplate;
        [SerializeField] private TMP_Text fitHeading;
        [SerializeField] private TMP_Text moreNote;
        [Tooltip("Shown instead of move rows while loading or when nothing fits.")]
        [SerializeField] private TMP_Text emptyStateLabel;

        [Header("Details card")]
        [SerializeField] private Image detailIcon;
        [SerializeField] private Image detailPip;
        [SerializeField] private TMP_Text detailName;
        [SerializeField] private TMP_Text detailMeta;
        [SerializeField] private TMP_Text detailStats;
        [SerializeField] private TMP_Text detailEffect;
        [SerializeField] private TMP_Text detailHint;
        [SerializeField] private TMP_Text statusLabel;

        [Header("Chip inks")]
        [SerializeField] private Color freeInk = new Color(0.216f, 0.306f, 0.290f, 1f);
        [SerializeField] private Color takenInk = new Color(0.384f, 0.333f, 0.396f, 1f);
        [SerializeField] private Color swapInk = new Color(0.702f, 0.220f, 0.192f, 1f);

        private readonly List<DossierRowView> slotRows = new List<DossierRowView>();
        private readonly List<DossierRowView> moveRows = new List<DossierRowView>();
        private readonly List<MenuMoveItem> equippedMoves = new List<MenuMoveItem>();
        private readonly List<MenuMoveItem> fittingMoves = new List<MenuMoveItem>();
        private PlayerRosterEntry entry;
        private MoveInventorySnapshot inventory;
        private MenuMoveItem pendingSwap;
        private int hiddenCount;
        private int bindVersion;
        private bool isBusy;
        private bool loadFailed;
        private bool readOnly;

        public event Action LoadoutChanged;
        internal event Action BoundSummaryChanged;
        internal string BookOwned => inventory?.moves == null ? "—" : inventory.moves.Count.ToString();
        internal string BookLoadout { get; private set; }
        internal string BookSlots { get; private set; }
        public event Action NavigationChanged;
        /// <summary>The account's move inventory as last loaded (null when it failed).</summary>
        public event Action<MoveInventorySnapshot> InventoryLoaded;

        public MoveInventorySnapshot Inventory => inventory;

        /// <summary>
        /// False for a capture that has no server id yet (a practice capture, or a grant whose id hasn't arrived).
        /// Such a Chainling has no server loadout, so its slots come from the snapshot and nothing can be filed on it.
        /// </summary>
        private bool IsFiled => entry?.snapshot != null && !string.IsNullOrWhiteSpace(entry.snapshot.backendChainlingId);

        public void SetReadOnly(bool value)
        {
            readOnly = value;
            pendingSwap = null;
            RefreshRows();
        }

        /// <summary>The authored prefab carries the layout; nothing is built at runtime.</summary>
        public void BuildDefaultLayoutForEditor()
        {
        }

        public void Configure(
            SpeciesDatabaseSO speciesDb,
            MoveDatabaseSO moveDb,
            MonoBehaviour moveInventoryProviderSource,
            MonoBehaviour moveEquipServiceSource)
        {
            if (speciesDb != null)
                speciesDatabase = speciesDb;
            if (moveDb != null)
                moveDatabase = moveDb;
            if (moveInventoryProviderSource != null)
                moveInventoryProviderBehaviour = moveInventoryProviderSource;
            if (moveEquipServiceSource != null)
                moveEquipServiceBehaviour = moveEquipServiceSource;
        }

        public void Bind(PlayerRosterEntry rosterEntry)
        {
            entry = rosterEntry;
            inventory = null;
            pendingSwap = null;
            loadFailed = false;
            bindVersion++;
            if (slotTemplate != null)
                slotTemplate.gameObject.SetActive(false);
            if (moveRowTemplate != null)
                moveRowTemplate.gameObject.SetActive(false);

            SpeciesDefinitionSO species = ResolveSpecies();
            if (fileLabel != null)
                fileLabel.text = DossierCopy.FileLine(
                    DossierCopy.ResolveSpeciesNumber(speciesDatabase, entry?.snapshot != null ? entry.snapshot.speciesId : ""),
                    PageNumber);
            if (fitHeading != null)
                fitHeading.text = species != null
                    ? $"MOVES THAT FIT  ·  {MoveSelectDisplayUtility.FormatTypeName(species.primaryType).ToUpperInvariant()}"
                    : "MOVES THAT FIT";

            RebuildLists();
            RefreshRows();
            ShowDetails(null);
            _ = RefreshInventoryAsync(bindVersion);
        }

        private async Task RefreshInventoryAsync(int version)
        {
            if (entry == null || entry.snapshot == null)
            {
                SetStatus("");
                return;
            }

            IMoveInventoryProvider provider = ResolveMoveInventoryProvider();
            if (provider == null)
            {
                SetStatus("Move inventory is offline.");
                return;
            }

            isBusy = true;
            SetStatus("Opening the move file…");
            var session = GameSessionContext.Instance;
            MoveInventorySnapshot loaded = await provider.FetchMoveInventoryAsync(
                session != null ? session.PlayerProfileId : "",
                session != null ? session.WalletAddress : "");
            if (this == null || version != bindVersion)
                return;

            isBusy = false;
            inventory = loaded;
            loadFailed = inventory == null;
            SetStatus(loadFailed ? "The move file didn't load. Try again later." : "");
            RebuildLists();
            RefreshRows();
            InventoryLoaded?.Invoke(inventory);
        }

        private void HandleRowPressed(DossierRowView row)
        {
            if (row == null || !(row.Payload is RowData data))
                return;

            if (isBusy)
            {
                SetStatus("One moment, the file is still updating.");
                return;
            }

            if (readOnly || !IsFiled)
            {
                SetStatus(DossierCopy.ReadOnlyMoves);
                return;
            }

            if (inventory == null)
            {
                SetStatus("The move file isn't open yet.");
                return;
            }

            switch (data.kind)
            {
                case RowKind.FilledSlot:
                    if (pendingSwap != null)
                        SwapInto(data);
                    else
                        UnequipMove(data.move);
                    break;
                case RowKind.EmptySlot:
                    if (pendingSwap != null)
                    {
                        MenuMoveItem pending = pendingSwap;
                        pendingSwap = null;
                        EquipMove(pending);
                    }
                    else
                    {
                        SelectFirstFreeMove();
                    }
                    break;
                case RowKind.Move:
                    HandleMovePressed(data);
                    break;
            }
        }

        private void HandleMovePressed(RowData data)
        {
            MenuMoveItem move = data.move;
            if (pendingSwap != null && ReferenceEquals(pendingSwap, move))
            {
                pendingSwap = null;
                SetStatus("Swap cancelled.");
                RefreshRows();
                return;
            }

            string blocked = BlockedReason(move);
            if (!string.IsNullOrEmpty(blocked))
            {
                SetStatus(blocked);
                return;
            }

            if (data.validation.isValid)
            {
                EquipMove(move);
                return;
            }

            if (data.validation.error == LoadoutValidationError.NoSlotsAvailable && equippedMoves.Count > 0)
            {
                pendingSwap = move;
                SetStatus(DossierCopy.SlotsFullHint);
                RefreshRows();
                SelectSlotRow(0);
                return;
            }

            SetStatus(data.validation.message);
        }

        private async void EquipMove(MenuMoveItem move)
        {
            if (move == null || entry?.snapshot == null)
                return;

            ChainlingLoadout loadout = BuildLoadout(null);
            LoadoutValidationResult validation = loadout.CanEquip(move.ToMoveInstance(moveDatabase));
            if (!validation.isValid)
            {
                SetStatus(validation.message);
                return;
            }

            int slot = FindFirstFreeSlot(loadout.MaxSlots);
            if (slot < 0)
            {
                SetStatus("No open slot.");
                return;
            }

            await PersistMoveMutation(slot, move.moveItemId, $"Filing {GetMoveName(move)}…", $"{GetMoveName(move)} filed in slot {slot + 1}.");
        }

        private async void UnequipMove(MenuMoveItem move)
        {
            if (move == null || entry?.snapshot == null)
                return;

            string locked = LockReason(move);
            if (!string.IsNullOrEmpty(locked))
            {
                SetStatus(locked);
                return;
            }

            LoadoutValidationResult validation = BuildLoadout(null).CanUnequip(move.ToMoveInstance(moveDatabase));
            if (!validation.isValid)
            {
                SetStatus(validation.message);
                return;
            }

            int slot = move.equippedSlot >= 0 ? move.equippedSlot : FindSlotForMove(move.moveItemId);
            if (slot < 0)
            {
                SetStatus("Couldn't find that move's slot.");
                return;
            }

            await PersistMoveMutation(slot, "", $"Removing {GetMoveName(move)}…", $"{GetMoveName(move)} removed from slot {slot + 1}.");
        }

        private async void SwapInto(RowData slotRow)
        {
            MenuMoveItem incoming = pendingSwap;
            MenuMoveItem outgoing = slotRow.move;
            if (incoming == null || outgoing == null)
                return;

            string locked = LockReason(outgoing);
            if (!string.IsNullOrEmpty(locked))
            {
                SetStatus(locked);
                return;
            }

            LoadoutValidationResult validation = BuildLoadout(outgoing).CanEquip(incoming.ToMoveInstance(moveDatabase));
            if (!validation.isValid)
            {
                SetStatus(validation.message);
                return;
            }

            pendingSwap = null;
            int slot = outgoing.equippedSlot >= 0 ? outgoing.equippedSlot : FindSlotForMove(outgoing.moveItemId);
            await PersistMoveMutation(
                slot,
                incoming.moveItemId,
                $"Swapping in {GetMoveName(incoming)}…",
                $"{GetMoveName(incoming)} replaced {GetMoveName(outgoing)}.");
        }

        private async Task PersistMoveMutation(int slot, string moveItemId, string busyMessage, string doneMessage)
        {
            IMenuMoveEquipService service = ResolveMoveEquipService();
            if (service == null)
            {
                SetStatus("Move changes are offline.");
                return;
            }

            var session = GameSessionContext.Instance;
            string chainlingId = entry?.snapshot != null ? entry.snapshot.backendChainlingId : "";
            int version = bindVersion;
            isBusy = true;
            SetStatus(busyMessage);
            MenuMutationResult result = await service.EquipMoveAsync(
                session != null ? session.PlayerProfileId : "",
                session != null ? session.WalletAddress : "",
                chainlingId,
                slot,
                moveItemId);
            if (this == null || version != bindVersion)
                return;

            isBusy = false;
            if (result == null || !result.success)
            {
                SetStatus(result != null && !string.IsNullOrWhiteSpace(result.error) ? result.error : "That change didn't go through.");
                return;
            }

            LoadoutChanged?.Invoke();
            await RefreshInventoryAsync(version);
            SetStatus(doneMessage);
        }

        private void RebuildLists()
        {
            equippedMoves.Clear();
            fittingMoves.Clear();
            hiddenCount = 0;
            if (entry?.snapshot == null)
                return;
            // An unfiled capture shares the empty id with every unequipped inventory move, so matching on it would
            // pull the whole free list into this Chainling's slots and drop its move at capture.
            bool filed = IsFiled;
            if (inventory?.moves == null || !filed)
                AddSnapshotPlaceholders();
            if (inventory?.moves == null)
                return;

            string chainlingId = entry.snapshot.backendChainlingId;
            SpeciesDefinitionSO species = ResolveSpecies();
            for (int i = 0; i < inventory.moves.Count; i++)
            {
                MenuMoveItem move = inventory.moves[i];
                if (move == null)
                    continue;
                if (filed && string.Equals(move.equippedChainlingId, chainlingId, StringComparison.Ordinal))
                {
                    equippedMoves.Add(move);
                    continue;
                }

                if (Fits(move, species))
                    fittingMoves.Add(move);
                else
                    hiddenCount++;
            }

            equippedMoves.Sort((a, b) => a.equippedSlot.CompareTo(b.equippedSlot));
            fittingMoves.Sort(CompareFittingMoves);
        }

        /// <summary>Until the inventory arrives, the slots show the moves the snapshot says are equipped.</summary>
        private void AddSnapshotPlaceholders()
        {
            List<string> ids = entry.snapshot.moveIds;
            for (int i = 0; ids != null && i < ids.Count; i++)
            {
                if (string.IsNullOrWhiteSpace(ids[i]))
                    continue;
                equippedMoves.Add(new MenuMoveItem
                {
                    moveId = ids[i].Trim(),
                    equippedSlot = i,
                    equippedChainlingId = entry.snapshot.backendChainlingId,
                    equippedChainlingName = entry.snapshot.displayName,
                });
            }
        }

        private bool Fits(MenuMoveItem move, SpeciesDefinitionSO species)
        {
            MoveDefinitionSO def = moveDatabase != null ? moveDatabase.GetById(move.moveId) : null;
            if (species == null || def == null)
                return false;
            ChainlingSnapshot snapshot = entry.snapshot;
            return SpeciesMoveEquipRules.Evaluate(
                species,
                snapshot.isEntangled,
                snapshot.isEntangled ? snapshot.entangledType : ChainlingType.None,
                def.moveId,
                def.baseType,
                speciesDatabase).isValid;
        }

        /// <summary>Free moves first (the ones a press can file), then sealed or escrowed ones, then moves on other Chainlings.</summary>
        private int CompareFittingMoves(MenuMoveItem left, MenuMoveItem right)
        {
            int leftGroup = ListGroup(left);
            int rightGroup = ListGroup(right);
            if (leftGroup != rightGroup)
                return leftGroup.CompareTo(rightGroup);

            MoveDefinitionSO leftDef = moveDatabase != null ? moveDatabase.GetById(left.moveId) : null;
            MoveDefinitionSO rightDef = moveDatabase != null ? moveDatabase.GetById(right.moveId) : null;
            int rarity = (rightDef != null ? (int)rightDef.rarity : -1).CompareTo(leftDef != null ? (int)leftDef.rarity : -1);
            if (rarity != 0)
                return rarity;
            return string.Compare(GetMoveName(left), GetMoveName(right), StringComparison.OrdinalIgnoreCase);
        }

        private static int ListGroup(MenuMoveItem move)
        {
            if (!string.IsNullOrWhiteSpace(move.equippedChainlingId))
                return 2;
            return string.IsNullOrEmpty(LockReason(move)) ? 0 : 1;
        }

        private void RefreshRows()
        {
            ChainlingSnapshot snapshot = entry?.snapshot;
            ChainlingLoadout loadout = BuildLoadout(null);
            BookLoadout = inventory == null ? "—" : equippedMoves.Count.ToString();
            BookSlots = inventory == null ? "—" : $"{loadout.UsedSlots}/{loadout.MaxSlots}";
            BoundSummaryChanged?.Invoke();
            int maxSlots = loadout.MaxSlots;
            if (slotSummaryLabel != null)
                slotSummaryLabel.text = DossierCopy.SlotSummary(loadout.UsedSlots, maxSlots);
            if (nextSlotNote != null)
            {
                string note = snapshot != null ? DossierCopy.NextSlotNote(snapshot.rebirthCount) : "";
                nextSlotNote.text = note;
                nextSlotNote.gameObject.SetActive(!string.IsNullOrEmpty(note));
            }

            var slots = new List<RowData>();
            int openCapacity = Mathf.Max(0, loadout.AvailableSlots);
            bool captureStamped = false;
            for (int slot = 0; slot < maxSlots; slot++)
            {
                MenuMoveItem occupant = FindEquippedInSlot(slot);
                if (occupant != null)
                {
                    bool atCapture = !captureStamped && IsMoveAtCapture(occupant);
                    captureStamped |= atCapture;
                    slots.Add(new RowData { kind = RowKind.FilledSlot, slot = slot, move = occupant, atCapture = atCapture });
                }
                else if (openCapacity-- > 0)
                {
                    slots.Add(new RowData { kind = RowKind.EmptySlot, slot = slot });
                }
            }

            EnsureRows(slotRows, slotTemplate, loadoutRoot, slots.Count, "Slot");
            for (int i = 0; i < slotRows.Count; i++)
            {
                bool active = i < slots.Count;
                slotRows[i].gameObject.SetActive(active);
                if (active)
                    BindSlotRow(slotRows[i], slots[i]);
            }

            var moves = new List<RowData>();
            for (int i = 0; i < fittingMoves.Count; i++)
            {
                MenuMoveItem move = fittingMoves[i];
                moves.Add(new RowData
                {
                    kind = RowKind.Move,
                    move = move,
                    validation = loadout.CanEquip(move.ToMoveInstance(moveDatabase)),
                });
            }

            EnsureRows(moveRows, moveRowTemplate, fitRoot, moves.Count, "Move");
            for (int i = 0; i < moveRows.Count; i++)
            {
                bool active = i < moves.Count;
                moveRows[i].gameObject.SetActive(active);
                if (active)
                    BindMoveRow(moveRows[i], moves[i]);
            }

            if (emptyStateLabel != null)
            {
                emptyStateLabel.gameObject.SetActive(moves.Count == 0);
                emptyStateLabel.text = inventory != null
                    ? "No other owned moves fit this Chainling."
                    : loadFailed
                        ? "The move file isn't available right now."
                        : "Opening the move file…";
            }

            if (moreNote != null)
            {
                SpeciesDefinitionSO species = ResolveSpecies();
                string note = DossierCopy.DontFitNote(hiddenCount, species != null ? species.primaryType : ChainlingType.None);
                moreNote.text = note;
                moreNote.gameObject.SetActive(!string.IsNullOrEmpty(note));
            }

            RestoreSelection();
            NavigationChanged?.Invoke();
        }

        private void BindSlotRow(DossierRowView row, RowData data)
        {
            row.Payload = data;
            row.SetValue($"SLOT {data.slot + 1}");
            if (data.kind == RowKind.EmptySlot)
            {
                row.SetTitle(pendingSwap != null ? $"FILE {GetMoveName(pendingSwap).ToUpperInvariant()} HERE" : "EMPTY SLOT");
                row.SetMeta(pendingSwap != null ? "" : "Pick a move below");
                row.SetIcon(null);
                row.SetPip(null);
                row.SetChip("", freeInk);
                row.SetStamp("");
                row.SetLocked(false);
                return;
            }

            MoveDefinitionSO def = moveDatabase != null ? moveDatabase.GetById(data.move.moveId) : null;
            row.SetTitle(GetMoveName(data.move));
            row.SetMeta(BuildMeta(def, data.move));
            row.SetIcon(def != null && typeIcons != null ? typeIcons.GetIcon(def.baseType) : null);
            row.SetPip(def != null && rarityPalette != null ? rarityPalette.ResolveRarityColor(def.rarity, false) : (Color?)null);
            row.SetStamp(data.atCapture ? DossierCopy.MoveAtCaptureStamp : "");
            bool sealedOrEscrowed = data.move.bindSealed || data.move.escrowLocked || data.move.locked;
            row.SetLocked(sealedOrEscrowed);
            if (pendingSwap != null)
                row.SetChip("SWAP", swapInk);
            else
                row.SetChip(ChainlingLoadout.GetSlotCost(data.move.ToMoveInstance(moveDatabase)) > 1 ? "2 SLOTS" : "", takenInk);
        }

        private void BindMoveRow(DossierRowView row, RowData data)
        {
            row.Payload = data;
            MenuMoveItem move = data.move;
            MoveDefinitionSO def = moveDatabase != null ? moveDatabase.GetById(move.moveId) : null;
            row.SetTitle(GetMoveName(move));
            row.SetMeta(BuildMeta(def, move));
            row.SetValue("");
            row.SetIcon(def != null && typeIcons != null ? typeIcons.GetIcon(def.baseType) : null);
            row.SetPip(def != null && rarityPalette != null ? rarityPalette.ResolveRarityColor(def.rarity, false) : (Color?)null);
            row.SetLocked(move.bindSealed || move.escrowLocked || move.locked);

            if (pendingSwap != null && ReferenceEquals(pendingSwap, move))
                row.SetChip("SWAPPING", swapInk);
            else if (!string.IsNullOrWhiteSpace(move.equippedChainlingId))
                row.SetChip(DossierCopy.OwnerChip(move.equippedChainlingName), takenInk);
            else if (move.bindSealed)
                row.SetChip("SEALED", takenInk);
            else if (move.escrowLocked || move.locked)
                row.SetChip("ESCROW", takenInk);
            else if (data.validation.error == LoadoutValidationError.DuplicateMove)
                row.SetChip("IN LOADOUT", takenInk);
            else if (data.validation.isValid || data.validation.error == LoadoutValidationError.NoSlotsAvailable)
                row.SetChip("FREE", freeInk);
            else
                row.SetChip("CAN'T FILE", takenInk);
        }

        private void HandleRowFocused(DossierRowView row)
        {
            ShowDetails(row != null ? row.Payload as RowData : null);
        }

        private void ShowDetails(RowData data)
        {
            MenuMoveItem move = data?.move;
            MoveDefinitionSO def = move != null && moveDatabase != null ? moveDatabase.GetById(move.moveId) : null;
            if (data != null && data.kind == RowKind.EmptySlot)
            {
                SetDetail(null, null, $"SLOT {data.slot + 1}  ·  OPEN", "", "", "An open slot. Any move from the list below can go here.", pendingSwap != null
                    ? $"Press to file {GetMoveName(pendingSwap)} here."
                    : "Press to jump to the moves that fit.");
                return;
            }

            if (move == null)
            {
                SetDetail(null, null, "MOVE CARD", "", "", "Highlight a slot or a move to read its card.", "");
                return;
            }

            Sprite icon = def != null && typeIcons != null ? typeIcons.GetIcon(def.baseType) : null;
            Color? pip = def != null && rarityPalette != null ? rarityPalette.ResolveRarityColor(def.rarity, false) : (Color?)null;
            string effect = def != null && !string.IsNullOrWhiteSpace(def.description) ? def.description.Trim() : "";
            SetDetail(icon, pip, GetMoveName(move).ToUpperInvariant(), DossierCopy.MoveCardMeta(def), def != null ? MoveDetailsCopy.Stats(def) : "", effect, BuildFooter(data));
        }

        /// <summary>The card's footer: the move-at-capture line when it applies, then what a press does here.</summary>
        private string BuildFooter(RowData data)
        {
            string hint = BuildHint(data);
            if (!data.atCapture)
                return hint;
            return string.IsNullOrEmpty(hint) ? DossierCopy.MoveAtCaptureNote : $"{DossierCopy.MoveAtCaptureNote}\n{hint}";
        }

        private string BuildHint(RowData data)
        {
            if (readOnly || !IsFiled)
                return "Read only while the capture is filed.";
            MenuMoveItem move = data.move;
            if (data.kind == RowKind.FilledSlot)
            {
                string locked = LockReason(move);
                if (!string.IsNullOrEmpty(locked))
                    return locked;
                if (pendingSwap != null)
                    return $"Press to swap in {GetMoveName(pendingSwap)}.";
                return inventory == null ? "" : "Press to remove it from the loadout.";
            }

            if (pendingSwap != null && ReferenceEquals(pendingSwap, move))
                return "Press again to cancel the swap.";
            string blocked = BlockedReason(move);
            if (!string.IsNullOrEmpty(blocked))
                return blocked;
            if (data.validation.isValid)
                return "Press to file it in the next open slot.";
            if (data.validation.error == LoadoutValidationError.NoSlotsAvailable)
                return "Press, then pick a slot to swap out.";
            return data.validation.message;
        }

        private void SetDetail(Sprite icon, Color? pip, string name, string meta, string stats, string effect, string hint)
        {
            if (detailIcon != null)
            {
                detailIcon.sprite = icon;
                detailIcon.enabled = icon != null;
            }

            if (detailPip != null)
            {
                detailPip.enabled = pip.HasValue;
                if (pip.HasValue)
                    detailPip.color = pip.Value;
            }

            if (detailName != null) detailName.text = name ?? "";
            if (detailMeta != null) detailMeta.text = meta ?? "";
            if (detailStats != null) detailStats.text = stats ?? "";
            if (detailEffect != null) detailEffect.text = effect ?? "";
            if (detailHint != null) detailHint.text = hint ?? "";
        }

        private string BuildMeta(MoveDefinitionSO def, MenuMoveItem move)
        {
            string meta = DossierCopy.MoveMeta(def);
            if (move != null && move.tier == MoveTier.Stamped)
                meta = string.IsNullOrEmpty(meta) ? "Stamped" : $"{meta}  ·  Stamped";
            return meta;
        }

        /// <summary>Why a move can't change slots at all (archive seal or PvP escrow); empty when it can.</summary>
        private static string LockReason(MenuMoveItem move)
        {
            if (move == null)
                return "";
            if (move.bindSealed)
                return "Sealed in the archive, so it can't be moved.";
            if (move.escrowLocked || move.locked)
                return "Held in PvP escrow, so it can't be moved.";
            return "";
        }

        /// <summary>Why a listed move can't be filed here: locked, or equipped on another Chainling.</summary>
        private static string BlockedReason(MenuMoveItem move)
        {
            string locked = LockReason(move);
            if (!string.IsNullOrEmpty(locked))
                return locked;
            if (move != null && !string.IsNullOrWhiteSpace(move.equippedChainlingId))
            {
                string owner = string.IsNullOrWhiteSpace(move.equippedChainlingName) ? "another Chainling" : move.equippedChainlingName.Trim();
                return $"Equipped on {owner}. Remove it there first.";
            }

            return "";
        }

        private void SelectFirstFreeMove()
        {
            for (int i = 0; i < moveRows.Count; i++)
            {
                DossierRowView row = moveRows[i];
                if (row != null && row.gameObject.activeInHierarchy && row.Payload is RowData data &&
                    string.IsNullOrWhiteSpace(data.move?.equippedChainlingId) &&
                    (data.validation.isValid || data.validation.error == LoadoutValidationError.NoSlotsAvailable))
                {
                    Select(row);
                    SetStatus("Pick a move to file in that slot.");
                    return;
                }
            }

            SetStatus("No free move fits this Chainling right now.");
        }

        private void SelectSlotRow(int index)
        {
            if (index >= 0 && index < slotRows.Count && slotRows[index].gameObject.activeInHierarchy)
                Select(slotRows[index]);
        }

        private static void Select(DossierRowView row)
        {
            if (row != null && EventSystem.current != null)
                EventSystem.current.SetSelectedGameObject(row.gameObject);
        }

        /// <summary>Keeps gamepad focus on a live row when a refresh hides the row that had it.</summary>
        private void RestoreSelection()
        {
            EventSystem events = EventSystem.current;
            GameObject selected = events != null ? events.currentSelectedGameObject : null;
            if (selected == null || selected.activeInHierarchy || !selected.transform.IsChildOf(transform))
            {
                if (selected != null && selected.activeInHierarchy && selected.GetComponent<DossierRowView>() is DossierRowView live)
                    HandleRowFocused(live);
                return;
            }

            DossierRowView fallback = LastActive(moveRows) ?? LastActive(slotRows);
            if (fallback != null)
                Select(fallback);
        }

        private static DossierRowView LastActive(List<DossierRowView> rows)
        {
            for (int i = rows.Count - 1; i >= 0; i--)
            {
                if (rows[i] != null && rows[i].gameObject.activeSelf)
                    return rows[i];
            }

            return null;
        }

        private void EnsureRows(List<DossierRowView> rows, DossierRowView template, RectTransform parent, int count, string prefix)
        {
            if (template == null || parent == null)
                return;

            while (rows.Count < count)
            {
                DossierRowView row = Instantiate(template, parent);
                row.name = $"{prefix}_{rows.Count:D2}";
                row.gameObject.SetActive(true);
                row.Focused += HandleRowFocused;
                if (row.Button != null)
                {
                    DossierRowView captured = row;
                    row.Button.onClick.AddListener(() => HandleRowPressed(captured));
                }

                rows.Add(row);
            }
        }

        private MenuMoveItem FindEquippedInSlot(int slot)
        {
            for (int i = 0; i < equippedMoves.Count; i++)
            {
                if (equippedMoves[i] != null && equippedMoves[i].equippedSlot == slot)
                    return equippedMoves[i];
            }

            return null;
        }

        private ChainlingLoadout BuildLoadout(MenuMoveItem without)
        {
            SpeciesDefinitionSO species = ResolveSpecies();
            ChainlingSnapshot snapshot = entry?.snapshot;
            var loadout = new ChainlingLoadout
            {
                speciesId = snapshot != null ? snapshot.speciesId : "",
                speciesDefinition = species,
                speciesDatabase = speciesDatabase,
                primaryType = species != null ? species.primaryType : ChainlingType.None,
                secondaryType = species != null ? species.secondaryType : ChainlingType.None,
                isEntangled = snapshot != null && snapshot.isEntangled,
                entangledType = snapshot != null ? snapshot.entangledType : ChainlingType.None,
                evolutionStage = snapshot != null && snapshot.evolutionStage > 0 ? snapshot.evolutionStage : 1,
                rebirthCount = snapshot != null ? snapshot.rebirthCount : 0,
            };

            for (int i = 0; i < equippedMoves.Count; i++)
            {
                MenuMoveItem move = equippedMoves[i];
                if (move != null && !ReferenceEquals(move, without))
                    loadout.equipped.Add(move.ToMoveInstance(moveDatabase));
            }

            return loadout;
        }

        private int FindFirstFreeSlot(int maxSlots)
        {
            for (int slot = 0; slot < maxSlots; slot++)
            {
                if (FindEquippedInSlot(slot) == null)
                    return slot;
            }

            return -1;
        }

        private int FindSlotForMove(string moveItemId)
        {
            if (inventory?.loadouts == null || entry?.snapshot == null)
                return -1;

            for (int i = 0; i < inventory.loadouts.Count; i++)
            {
                MenuMoveLoadoutSlot slot = inventory.loadouts[i];
                if (slot != null &&
                    string.Equals(slot.chainlingId, entry.snapshot.backendChainlingId, StringComparison.Ordinal) &&
                    string.Equals(slot.moveItemId, moveItemId, StringComparison.Ordinal))
                    return slot.slot;
            }

            return -1;
        }

        private string GetMoveName(MenuMoveItem move)
        {
            if (move == null)
                return "Unknown move";
            MoveDefinitionSO def = moveDatabase != null ? moveDatabase.GetById(move.moveId) : null;
            return DossierCopy.MoveName(def, move.moveId);
        }

        private SpeciesDefinitionSO ResolveSpecies()
        {
            if (speciesDatabase == null || entry?.snapshot == null)
                return null;
            return speciesDatabase.GetById(entry.snapshot.speciesId);
        }

        /// <summary>
        /// True for the move this Chainling had when it was caught (<see cref="ChainlingSnapshot.knownMoveId"/>). Only
        /// capture reveals know it: server roster rows don't carry it yet.
        /// </summary>
        private bool IsMoveAtCapture(MenuMoveItem move)
        {
            string captureMoveId = entry?.snapshot?.knownMoveId;
            return move != null && !string.IsNullOrWhiteSpace(move.moveId) && !string.IsNullOrWhiteSpace(captureMoveId) &&
                   string.Equals(move.moveId.Trim(), captureMoveId.Trim(), StringComparison.Ordinal);
        }

        private void SetStatus(string value)
        {
            if (statusLabel != null)
                statusLabel.text = value ?? "";
        }

        private IMoveInventoryProvider ResolveMoveInventoryProvider()
        {
            if (moveInventoryProviderBehaviour is IMoveInventoryProvider assigned)
                return assigned;

            MonoBehaviour[] behaviours = FindObjectsByType<MonoBehaviour>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            for (int i = 0; i < behaviours.Length; i++)
            {
                if (behaviours[i] is IMoveInventoryProvider service)
                    return service;
            }

            return null;
        }

        private IMenuMoveEquipService ResolveMoveEquipService()
        {
            if (moveEquipServiceBehaviour is IMenuMoveEquipService assigned)
                return assigned;

            MonoBehaviour[] behaviours = FindObjectsByType<MonoBehaviour>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            for (int i = 0; i < behaviours.Length; i++)
            {
                if (behaviours[i] is IMenuMoveEquipService service)
                    return service;
            }

            return null;
        }
    }
}
