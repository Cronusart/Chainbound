using UnityEngine;

namespace Chainbound.Hub
{
    /// <summary>
    /// The hub's berths: one dock spot per player, each beside the galley that player arrives on.
    /// The host gives every approved connection its own berth to spawn at (see HubBerthBook).
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class HubBerths : MonoBehaviour
    {
        [SerializeField] private Transform[] berths = new Transform[0];

        private Transform[] moorings;
        private ShipDockPoint[] plaques;
        private readonly System.Collections.Generic.Dictionary<int,(object owner, ShipModel ship)> displays = new();

        private void Awake()
        {
            moorings = new Transform[Count];
            plaques = new ShipDockPoint[Count];
            var scenery = new System.Collections.Generic.List<Transform>();
            foreach (var root in gameObject.scene.GetRootGameObjects())
                foreach (Transform t in root.GetComponentsInChildren<Transform>(true))
                    if (t.name == "Lobby_Galley" && t.parent != null && t.parent.name == "Berths") scenery.Add(t);
            for (int i=0;i<Count;i++)
            {
                if (!TryGet(i,out var berth)) continue;
                Transform anchor=berth.Find("Mooring");
                // Older authored harbors store these poses on the eight scenery instances.
                Transform nearest=null;
                float distance=float.PositiveInfinity;
                foreach (var t in scenery) {
                    float d=(t.position-berth.position).sqrMagnitude;
                    if(d<distance){ nearest=t; distance=d; }
                }
                if (nearest!=null) {
                    if (!anchor) {
                        anchor=new GameObject("Mooring").transform;
                        anchor.SetParent(berth,false);
                        anchor.SetPositionAndRotation(nearest.position,nearest.rotation);
                    }
                    nearest.gameObject.SetActive(false);
                    scenery.Remove(nearest);
                }
                moorings[i]=anchor;
                var sign = new GameObject("Berth plaque");
                sign.transform.SetParent(berth,false);
                sign.transform.localPosition=Vector3.right*1.2f;
                plaques[i]=sign.AddComponent<ShipDockPoint>();
                plaques[i].Configure("inspect","Inspect ship");
                sign.SetActive(false);
            }
        }

        public void Display(int index, object owner, ShipLook look, string skipper = null)
        {
            if (index<0 || index>=Count || !moorings[index] || look==null) return;
            if (!displays.TryGetValue(index,out var entry) || !ReferenceEquals(entry.owner,owner)) {
                if(entry.ship) { entry.ship.gameObject.SetActive(false); ShipModel.ReleaseVisual(entry.ship.gameObject); }
                entry=(owner,ShipModel.Create(moorings[index]));
                entry.ship.transform.localScale=Vector3.one*4.6f;
                displays[index]=entry;
            }
            entry.ship.Show(look);
            plaques[index].Describe(look,skipper);
            plaques[index].gameObject.SetActive(true);
        }

        public void Vacate(int index, object owner)
        {
            if (!displays.TryGetValue(index,out var entry) || !ReferenceEquals(entry.owner,owner)) return;
            if(entry.ship) { entry.ship.gameObject.SetActive(false); ShipModel.ReleaseVisual(entry.ship.gameObject); }
            displays.Remove(index);
            plaques[index].gameObject.SetActive(false);
        }

        public static HubBerths Active { get; private set; }

        public int Count => berths.Length;

        private void OnEnable() => Active = this;

        private void OnDisable()
        {
            if (Active == this)
                Active = null;
        }

        public bool TryGet(int index, out Transform berth)
        {
            berth = index >= 0 && index < berths.Length ? berths[index] : null;
            return berth != null;
        }
    }
}
