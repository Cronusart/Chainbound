using UnityEngine;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// Button frame sprites for rows built after the prefab is saved.
    /// </summary>
    public sealed class ArenaEntryChrome : MonoBehaviour
    {
        public static Sprite Frame { get; private set; }
        public static Sprite Idle { get; private set; }

        [SerializeField] private Sprite frame;
        [SerializeField] private Sprite idle;

        private void OnEnable()
        {
            if (frame != null)
                Frame = frame;
            if (idle != null)
                Idle = idle;
        }
    }
}
