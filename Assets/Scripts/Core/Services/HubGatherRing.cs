using System.Collections.Generic;
using TMPro;
using UnityEngine;

namespace Chainbound.Hub
{
    /// <summary>
    /// A ring of light on the hub floor where players stand together: the party ring at the
    /// labyrinth and the queue ring before the arena gate. Curtains of light rise from it like an
    /// aurora (Environment/AuroraRing) with motes drifting up. It counts the hub avatars standing
    /// inside, shows the count over the ring, and brightens, its motes thicker, while anyone is in
    /// it. What the ring starts is up to the objects beside it (the arena's InteractableObject
    /// opens the queue).
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class HubGatherRing : MonoBehaviour
    {
        private const float CountInterval = 0.25f;
        // Avatars on another level (the porch above the labyrinth's forecourt) are not in the ring.
        private const float MaxRise = 3f;
        private static readonly int Intensity = Shader.PropertyToID("_Intensity");

        [SerializeField] private float radius = 11f;
        [SerializeField] private Renderer glow;
        [SerializeField] private ParticleSystem motes;
        [SerializeField] private string caption = "Party";
        [SerializeField] private float idleGlow = 0.7f;
        [SerializeField] private float occupiedGlow = 1.5f;
        [SerializeField] private float pulseSpeed = 1.6f;
        [SerializeField] private float occupiedMotes = 2.5f;

        private readonly List<Vector3> feet = new List<Vector3>();
        private MaterialPropertyBlock block;
        private TMP_Text label;
        private float nextCount;

        public int Occupants { get; private set; }
        public float Radius => radius;
        public bool Searching { get; private set; }

        /// <summary>True when a foot is inside the ring and on its floor.</summary>
        public static bool IsInside(Vector3 centre, float radius, Vector3 foot)
        {
            Vector3 d = foot - centre;
            return Mathf.Abs(d.y) <= MaxRise && d.x * d.x + d.z * d.z <= radius * radius;
        }

        /// <summary>How many of the feet stand inside a ring of this radius round the centre.</summary>
        public static int CountInside(Vector3 centre, float radius, IReadOnlyList<Vector3> feet)
        {
            int inside = 0;
            for (int i = 0; i < feet.Count; i++)
            {
                if (IsInside(centre, radius, feet[i]))
                    inside++;
            }
            return inside;
        }

        /// <summary>Brighter while this player is queued from the ring.</summary>
        public void SetSearching(bool searching)
        {
            Searching = searching;
        }

        private void Update()
        {
            if (Time.time >= nextCount)
            {
                nextCount = Time.time + CountInterval;
                Recount();
            }

            if (glow == null)
                return;

            float level = Searching ? occupiedGlow * 1.35f : Occupants > 0 ? occupiedGlow : idleGlow;
            block ??= new MaterialPropertyBlock();
            glow.GetPropertyBlock(block);
            block.SetFloat(Intensity, level * (0.85f + 0.15f * Mathf.Sin(Time.time * pulseSpeed)));
            glow.SetPropertyBlock(block);
        }

        private void Recount()
        {
            feet.Clear();
            HubAvatar[] avatars = FindObjectsByType<HubAvatar>(FindObjectsSortMode.None);
            for (int i = 0; i < avatars.Length; i++)
            {
                if (avatars[i].isActiveAndEnabled)
                    feet.Add(avatars[i].transform.position);
            }

            Occupants = CountInside(transform.position, radius, feet);
            if (motes != null)
            {
                ParticleSystem.EmissionModule emission = motes.emission;
                emission.rateOverTimeMultiplier = Searching || Occupants > 0 ? occupiedMotes : 1f;
            }
            EnsureLabel();
            label.text = Occupants > 0 ? $"{caption}: {Occupants}" : caption;
        }

        private void EnsureLabel()
        {
            if (label != null)
                return;

            var labelObject = new GameObject("Count");
            labelObject.transform.SetParent(transform, false);
            labelObject.transform.localPosition = new Vector3(0f, 6f, -radius);
            label = labelObject.AddComponent<TextMeshPro>();
            label.alignment = TextAlignmentOptions.Center;
            label.fontSize = 4f;
        }
    }
}
