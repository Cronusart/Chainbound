using System;
using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// Material grades on screen and on paper, all Resurrect 64 inks, shared by the Inventory and the post-battle
    /// spoils. Grade is also shown by pip count or by name (<see cref="Rank"/>, <see cref="Label"/>), so it never
    /// relies on colour alone.
    /// </summary>
    public static class EquipmentGradeStyle
    {
        public static readonly string[] Order = { "raw", "refined", "pristine", "resonant" };

        /// <summary>1 raw, 2 refined, 3 pristine, 4 resonant; 0 for an unknown grade.</summary>
        public static int Rank(string grade)
        {
            string key = (grade ?? "").Trim().ToLowerInvariant();
            return Array.IndexOf(Order, key) + 1;
        }

        public static string Label(string grade)
        {
            switch (Rank(grade))
            {
                case 1: return "Raw";
                case 2: return "Refined";
                case 3: return "Pristine";
                case 4: return "Resonant";
                default: return Readable(grade);
            }
        }

        /// <summary>Ink on the dark menu panels: #9BABB2, #1EBC73, #4D9BE6, #A884F3.</summary>
        public static Color32 ScreenInk(string grade)
        {
            switch (Rank(grade))
            {
                case 2: return new Color32(0x1E, 0xBC, 0x73, 0xFF);
                case 3: return new Color32(0x4D, 0x9B, 0xE6, 0xFF);
                case 4: return new Color32(0xA8, 0x84, 0xF3, 0xFF);
                default: return new Color32(0x9B, 0xAB, 0xB2, 0xFF);
            }
        }

        /// <summary>Ink on the dossier's paper: #374E4A, #239063, #4D65B4, #6B3E75.</summary>
        public static Color32 PaperInk(string grade)
        {
            switch (Rank(grade))
            {
                case 2: return new Color32(0x23, 0x90, 0x63, 0xFF);
                case 3: return new Color32(0x4D, 0x65, 0xB4, 0xFF);
                case 4: return new Color32(0x6B, 0x3E, 0x75, 0xFF);
                default: return new Color32(0x37, 0x4E, 0x4A, 0xFF);
            }
        }

        /// <summary>"some_grade" → "Some Grade", for a grade the client doesn't know yet.</summary>
        private static string Readable(string grade)
        {
            string[] words = (grade ?? "").Trim().Replace('_', ' ').Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
            for (int i = 0; i < words.Length; i++)
                words[i] = char.ToUpperInvariant(words[i][0]) + words[i].Substring(1).ToLowerInvariant();
            return string.Join(" ", words);
        }
    }
}
