using System.Threading.Tasks;
using TMPro;
using Unity.Collections;
using Unity.Netcode;
using Unity.Netcode.Components;
using UnityEngine;

namespace Chainbound.Hub
{
    /// <summary>
    /// Hub body. The host writes the UGS player id after it verifies the presence ticket.
    /// The owner moves with the overworld player's PlayerMovement3D (walk, sprint, jump) and
    /// publishes its sprite's state and facing. Remote copies are moved by the NetworkTransform
    /// and only show that sprite. Name and cosmetics come from the presence card.
    /// </summary>
    [DisallowMultipleComponent]
    [RequireComponent(typeof(NetworkObject))]
    [RequireComponent(typeof(PlayerMovement3D))]
    public sealed class HubAvatar : NetworkBehaviour
    {
        [SerializeField] private PlayerMovement3D movement;
        [SerializeField] private Animator animator;
        [Tooltip("The overworld player's sprite animation, copied onto the hub avatar's Visual child.")]
        [SerializeField] private PlayerAnimationController3D_Mesh spriteAnimation;
        [SerializeField] private TMP_Text nameLabel;

        private MeshRendererPlayerVisual visual;
        private Rigidbody body;
        private Collider[] colliders;
        private bool? drivingLocally;
        private string publishedHead, publishedBody;
        private uint appliedEquipmentRevision;
        private readonly NetworkVariable<int> berth = new(-1);
        private int publishedShipRevision = -1;
        private readonly NetworkVariable<int> shipRevision = new(0, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
        private bool fetchingCard;
        private string appliedCardId;
        private float nextCardCheck;
        private readonly NetworkVariable<uint> equipmentRevision = new(
            0, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);

        // Sprite state in the high bits, facing in the low two.
        private readonly NetworkVariable<byte> motion = new(
            0,
            NetworkVariableReadPermission.Everyone,
            NetworkVariableWritePermission.Owner);

        private readonly NetworkVariable<FixedString128Bytes> ugsPlayerId = new(
            default,
            NetworkVariableReadPermission.Everyone,
            NetworkVariableWritePermission.Server);

        public string AppliedDisplayName { get; private set; } = "Trainer";

        public string AppliedCosmeticIdsJson { get; private set; } = "[]";

        private void Awake()
        {
            if (movement == null)
                movement = GetComponent<PlayerMovement3D>();
            body = GetComponent<Rigidbody>();
            colliders = GetComponentsInChildren<Collider>(true);
            if (spriteAnimation != null)
                visual = spriteAnimation.GetComponent<MeshRendererPlayerVisual>();
            NetworkTransform networkTransform = GetComponent<NetworkTransform>();
            if (networkTransform != null)
            {
                networkTransform.UseHalfFloatPrecision = true;
                networkTransform.UseQuaternionSynchronization = true;
                networkTransform.UseQuaternionCompression = true;
            }

            EnsureLabel();
        }

        public override void OnNetworkSpawn()
        {
            if(IsServer) berth.Value=HubSessionService.BerthOf(OwnerClientId);
            ugsPlayerId.OnValueChanged += HandleIdChanged;
            if (IsServer && HubSessionService.TryGetApprovedUgsId(OwnerClientId, out string id) && id.Length <= 120)
                ugsPlayerId.Value = new FixedString128Bytes(id);
            DriveLocally(IsOwner);
            if (!IsOwner) visual?.SetRemoteEquipment("", "");
            if (IsOwner)
            {
                Chainbound.Combat.EquipmentWorkbench.Changed += PublishEquipmentChange;
                ShipProfile.Changed += PublishEquipmentChange;
                PublishEquipmentChange();
                HubLobbyDirector.FollowLocal(transform);
            }

            ApplyCard(ugsPlayerId.Value.ToString());
        }

        public override void OnNetworkDespawn()
        {
            ShipProfile.Changed -= PublishEquipmentChange;
            HubBerths.Active?.Vacate(berth.Value,this);
            ugsPlayerId.OnValueChanged -= HandleIdChanged;
            Chainbound.Combat.EquipmentWorkbench.Changed -= PublishEquipmentChange;
        }

        private void PublishEquipmentChange()
        {
            string head = Chainbound.Combat.EquipmentWorkbench.HeadDefinitionId;
            string bodyId = Chainbound.Combat.EquipmentWorkbench.BodyDefinitionId;
            var ship=ShipProfile.Current;
            if(ship?.stage==4) HubBerths.Active?.Display(berth.Value,this,ship);
            if (head == publishedHead && bodyId == publishedBody && (ship?.revision ?? -1)==publishedShipRevision) return;
            publishedShipRevision=ship?.revision ?? -1;
            shipRevision.Value=Mathf.Max(0,publishedShipRevision);
            publishedHead = head;
            publishedBody = bodyId;
            equipmentRevision.Value++;
        }

        private void Update()
        {
            bool localDriver = !IsSpawned || IsOwner;
            DriveLocally(localDriver);
            if (visual == null)
                return;

            // PlayerMovement3D animates the local sprite; remote copies show what the owner shows.
            if (localDriver)
            {
                if (IsSpawned)
                    motion.Value = (byte)(((int)visual.GetAnimationState() << 2) | (int)visual.GetDirection());
            }
            else
            {
                if ((equipmentRevision.Value != appliedEquipmentRevision || string.IsNullOrEmpty(appliedCardId)) && !fetchingCard && Time.unscaledTime >= nextCardCheck)
                    ApplyCard(ugsPlayerId.Value.ToString());
                visual.SetDirection((MeshRendererPlayerVisual.Direction)(motion.Value & 3));
                visual.SetAnimationState((MeshRendererPlayerVisual.AnimationState)(motion.Value >> 2));
            }

            if (animator != null)
            {
                MeshRendererPlayerVisual.AnimationState state = visual.GetAnimationState();
                animator.SetBool("Walking", state == MeshRendererPlayerVisual.AnimationState.Walk ||
                                            state == MeshRendererPlayerVisual.AnimationState.Sprint);
            }
        }

        // A remote copy keeps still for its NetworkTransform and lets the local player pass through it.
        private void DriveLocally(bool local)
        {
            if (drivingLocally == local)
                return;

            drivingLocally = local;
            movement.enabled = local;
            if (body != null)
            {
                body.isKinematic = !local;
                body.useGravity = local;
            }

            for (int i = 0; i < colliders.Length; i++)
            {
                if (colliders[i] != null && !colliders[i].isTrigger)
                    colliders[i].enabled = local;
            }
        }

        private void LateUpdate()
        {
            if (nameLabel == null || Camera.main == null)
                return;

            nameLabel.transform.rotation = Quaternion.LookRotation(
                nameLabel.transform.position - Camera.main.transform.position,
                Vector3.up);
        }

        private void HandleIdChanged(FixedString128Bytes previous, FixedString128Bytes next)
        {
            ApplyCard(next.ToString());
        }

        private void ApplyCard(string id)
        {
            _ = ApplyCardAsync(id);
        }

        private async Task ApplyCardAsync(string id)
        {
            if (string.IsNullOrWhiteSpace(id)) return;
            uint revision = equipmentRevision.Value;
            fetchingCard = true;
            nextCardCheck = Time.unscaledTime + 3f;
            HubPresenceCard card;
            try { card = await HubPresenceClient.FetchAsync(id, !IsOwner && (appliedCardId!=id || revision != appliedEquipmentRevision)); }
            finally { fetchingCard = false; }
            if (this == null || card == null || !card.Success || !IsSpawned || ugsPlayerId.Value.ToString() != id || equipmentRevision.Value != revision)
                return;

            if(!IsOwner && (card.Ship==null || card.Ship.revision<shipRevision.Value)) return;
            appliedCardId=id;
            appliedEquipmentRevision = revision;
            if (!IsOwner && card.Ship!=null) HubBerths.Active?.Display(berth.Value,this,card.Ship,card.DisplayName);
            if (!IsOwner) visual?.SetRemoteEquipment(card.HeadEquipmentId, card.BodyEquipmentId);
            AppliedDisplayName = string.IsNullOrWhiteSpace(card.DisplayName) ? "Trainer" : card.DisplayName;
            AppliedCosmeticIdsJson = string.IsNullOrWhiteSpace(card.CosmeticIdsJson) ? "[]" : card.CosmeticIdsJson;
            if (nameLabel != null)
                nameLabel.text = AppliedDisplayName;
        }

        private void EnsureLabel()
        {
            if (nameLabel != null)
                return;

            var labelObject = new GameObject("Name");
            labelObject.transform.SetParent(transform, false);
            // Just above the 5 unit sprite, whose top sits about 5 above the feet at explore pitch.
            labelObject.transform.localPosition = new Vector3(0f, 5.4f, 0f);
            nameLabel = labelObject.AddComponent<TextMeshPro>();
            nameLabel.alignment = TextAlignmentOptions.Center;
            nameLabel.fontSize = 3f;
            nameLabel.text = "Trainer";
        }
    }
}
