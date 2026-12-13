using Unity.Netcode;
using UnityEngine;

namespace Chainbound.Hub
{
    /// <summary>
    /// Keeps a local walker in the hub until a session is up, then hides it for the networked copy.
    /// The persistent overworld player is parked while the hub is open, so it does not fall
    /// through the hub or answer its input, and it comes back where it boarded the ferry.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class HubLobbyDirector : MonoBehaviour
    {
        public static HubLobbyDirector Instance { get; private set; }

        [SerializeField] private GameObject avatarPrefab;
        [SerializeField] private GameObject networkPrefab;
        [SerializeField] private Transform spawnPoint;
        [Tooltip("The lobby's own follow camera. During arrival the overworld rig can still resolve as the gameplay camera.")]
        [SerializeField] private TopDownCameraController3D lobbyCamera;

        private static bool quitting;

        private GameObject soloAvatar;
        private GameObject parkedPlayer;

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(this);
                return;
            }

            Instance = this;
            Application.quitting -= MarkQuitting;
            Application.quitting += MarkQuitting;
        }

        private string admittedProfile;
        private bool validating;
        private bool Admitted => !string.IsNullOrEmpty(admittedProfile) && admittedProfile == ShipProfile.ProfileId;

        private void Start() => ValidateEntry();
        private void OnApplicationPause(bool paused) { if (!paused) ValidateEntry(); }
        private void Update() { if (admittedProfile!=null && !Admitted) RejectEntry(); }
        private async void ValidateEntry()
        {
            if(validating) return;
            validating=true;
            var profile=ShipProfile.ProfileId;
            try
            {
                var config=await HubConfigClient.RefreshAsync();
                if(!this) return;
                if(!HubBuild.Enabled || config?.QueueOpen!=true || profile!=ShipProfile.ProfileId) {RejectEntry();return;}
                var ship=await ShipProfile.Read();
                if(!this) return;
                if(ship.stage!=4 || profile!=ShipProfile.ProfileId){RejectEntry();return;}
                bool first=!Admitted;
                admittedProfile=profile;
                if(first){ParkOverworldPlayer();HubSessionService.Ensure(networkPrefab);ShowSolo();}
            } catch(System.Exception){if(this)RejectEntry();}
            finally {validating=false;}
        }
        private void RejectEntry()
        {
            admittedProfile=null;
            if(soloAvatar)soloAvatar.SetActive(false);
            var world=FindFirstObjectByType<ShipWorld>();
            if(world)world.ReturnSafely();
        }
        private void RefreshSoloBoat()
        {
            if(Admitted && soloAvatar && soloAvatar.activeSelf)HubBerths.Active?.Display(0,this,ShipProfile.Current);
        }
        private void OnEnable()=>ShipProfile.Changed+=RefreshSoloBoat;
        private void OnDisable()=>ShipProfile.Changed-=RefreshSoloBoat;

        private void OnDestroy()
        {
            if (Instance == this)
                Instance = null;
            if (parkedPlayer != null && !quitting)
                parkedPlayer.SetActive(true);
        }

        private static void MarkQuitting() => quitting = true;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetRuntimeState() => quitting = false;

        private void ParkOverworldPlayer()
        {
            // Hub avatars move with PlayerMovement3D too; only the overworld player is parked.
            PlayerMovement3D[] movements = FindObjectsByType<PlayerMovement3D>(FindObjectsInactive.Exclude, FindObjectsSortMode.None);
            for (int i = 0; i < movements.Length; i++)
            {
                if (movements[i].GetComponent<HubAvatar>() != null)
                    continue;

                parkedPlayer = movements[i].gameObject;
                parkedPlayer.SetActive(false);
                return;
            }
        }

        public static void ShowSolo()
        {
            if (Instance != null)
                Instance.ShowSoloInstance();
        }

        public static void HideSolo()
        {
            if (Instance != null && Instance.soloAvatar != null) {
                Instance.soloAvatar.SetActive(false);
                HubBerths.Active?.Vacate(0,Instance);
            }
        }

        public void Configure(GameObject prefab, Transform spawn)
        {
            avatarPrefab = prefab;
            spawnPoint = spawn;
        }

        /// <summary>
        /// Points the lobby camera and the interaction range at the avatar this player drives.
        /// </summary>
        public static void FollowLocal(Transform avatar)
        {
            if (avatar == null)
                return;

            TopDownCameraController3D follow = Instance != null && Instance.lobbyCamera != null
                ? Instance.lobbyCamera
                : SceneCameraResolver.ResolveGameplayCameraController();
            if (follow != null)
            {
                follow.SetTarget(avatar);
                follow.SetPauseFollowPosition(false);
                follow.SnapToTarget();
                // During arrival the overworld rig can still resolve as the gameplay camera;
                // moves are read relative to the camera that shows the avatar.
                if (avatar.TryGetComponent(out PlayerMovement3D movement))
                    movement.SetCameraController(follow);
            }

            InteractableRegistry.Instance.SetPlayerTransform(avatar);
        }

        private void ShowSoloInstance()
        {
            if (!Admitted) return;
            if (soloAvatar != null)
            {
                soloAvatar.SetActive(true);
                Place(soloAvatar.transform);
                RefreshSoloBoat();
                FollowLocal(soloAvatar.transform);
                return;
            }

            if (avatarPrefab == null)
                return;

            Vector3 position = spawnPoint != null ? spawnPoint.position : transform.position;
            Quaternion rotation = spawnPoint != null ? spawnPoint.rotation : transform.rotation;
            soloAvatar = Instantiate(avatarPrefab, position, rotation);
            soloAvatar.name = "HubSoloAvatar";
            DisableNetworking(soloAvatar);
            RefreshSoloBoat();
            FollowLocal(soloAvatar.transform);
        }

        private void Place(Transform avatar)
        {
            if (spawnPoint == null)
                return;

            avatar.SetPositionAndRotation(spawnPoint.position, spawnPoint.rotation);
        }

        private static void DisableNetworking(GameObject avatar)
        {
            NetworkObject networkObject = avatar.GetComponent<NetworkObject>();
            if (networkObject != null)
                networkObject.enabled = false;

            // HubAvatar stays on: unspawned it is the local driver and animates the sprite.
            NetworkBehaviour[] behaviours = avatar.GetComponents<NetworkBehaviour>();
            for (int i = 0; i < behaviours.Length; i++)
                behaviours[i].enabled = behaviours[i] is HubAvatar;
        }
    }
}
