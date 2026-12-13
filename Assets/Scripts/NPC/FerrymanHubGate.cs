using UnityEngine;
namespace Chainbound.Hub
{
    [DisallowMultipleComponent]
    public sealed class FerrymanHubGate : MonoBehaviour
    {
        public const string HubSceneName="SocialLobby", OverworldSceneName="Loomville";
        public void Talk() => ShipwrightPanel.Open(gameObject.scene.name==HubSceneName?"chart":"ferryman");
    }
}
