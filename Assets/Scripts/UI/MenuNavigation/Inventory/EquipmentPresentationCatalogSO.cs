using System;
using System.Collections.Generic;
using Chainbound.Combat;
using UnityEngine;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// Art for workbench things in the Inventory: a 64×64 portrait per material family, a grade overlay drawn on the
    /// same grid, a pip the UI tints by grade, and an icon per wearable. Paths follow
    /// Assets/Sprites/UI/PlayerMenu/Inventory/{Materials,Materials/Grades,Wearables}.
    /// </summary>
    [CreateAssetMenu(fileName = "EquipmentPresentationCatalog", menuName = "Chainbound/UI/Equipment Presentation Catalog")]
    public sealed class EquipmentPresentationCatalogSO : ScriptableObject
    {
        [Serializable]
        public sealed class FamilyArt
        {
            public string affinity = "";
            public Sprite portrait;
        }

        [Serializable]
        public sealed class GradeArt
        {
            public string grade = "";
            public Sprite overlay;
        }

        [Serializable]
        public sealed class WearableArt
        {
            public string definitionId = "";
            public Sprite icon;
        }

        [SerializeField] private List<FamilyArt> families = new List<FamilyArt>();
        [SerializeField] private List<GradeArt> grades = new List<GradeArt>();
        [SerializeField] private List<WearableArt> wearables = new List<WearableArt>();
        [SerializeField] private Sprite gradePip;

        public IReadOnlyList<FamilyArt> Families => families;
        public IReadOnlyList<GradeArt> Grades => grades;
        public IReadOnlyList<WearableArt> Wearables => wearables;
        public Sprite GradePip => gradePip;

        public Sprite FamilyPortrait(string affinity)
        {
            foreach (FamilyArt art in families)
            {
                if (art != null && Same(art.affinity, affinity))
                    return art.portrait;
            }

            return null;
        }

        public Sprite GradeOverlay(string grade)
        {
            foreach (GradeArt art in grades)
            {
                if (art != null && Same(art.grade, grade))
                    return art.overlay;
            }

            return null;
        }

        public Sprite WearableIcon(string definitionId)
        {
            foreach (WearableArt art in wearables)
            {
                if (art != null && Same(art.definitionId, definitionId))
                    return art.icon;
            }

            return null;
        }

#if UNITY_EDITOR
        /// <summary>Editor authoring: replaces the art lists.</summary>
        public void SetArt(List<FamilyArt> familyArt, List<GradeArt> gradeArt, List<WearableArt> wearableArt, Sprite pip)
        {
            families = familyArt ?? new List<FamilyArt>();
            grades = gradeArt ?? new List<GradeArt>();
            wearables = wearableArt ?? new List<WearableArt>();
            gradePip = pip;
        }
#endif

        private static bool Same(string a, string b) =>
            string.Equals((a ?? "").Trim(), (b ?? "").Trim(), StringComparison.OrdinalIgnoreCase);
    }
}
