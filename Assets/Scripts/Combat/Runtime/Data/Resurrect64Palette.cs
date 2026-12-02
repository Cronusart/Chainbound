using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// The project's pixel-art palette (Resurrect 64). Creature sprites and the combat VFX strips are drawn on it.
    /// <see cref="Snap"/> moves any colour to the nearest entry (RGB distance), so effects that paint one flat
    /// colour, such as the Chainling hit flash, never leave the palette.
    /// </summary>
    public static class Resurrect64Palette
    {
        private static readonly Color32[] Entries =
        {
            Hex(0x2e222f), Hex(0x3e3546), Hex(0x625565), Hex(0x966c6c), Hex(0xab947a), Hex(0x694f62), Hex(0x7f708a), Hex(0x9babb2), Hex(0xc7dcd0), Hex(0xffffff),
            Hex(0x6e2727), Hex(0xb33831), Hex(0xea4f36), Hex(0xf57d4a), Hex(0xae2334), Hex(0xe83b3b), Hex(0xfb6b1d), Hex(0xf79617), Hex(0xf9c22b),
            Hex(0x7a3045), Hex(0x9e4539), Hex(0xcd683d), Hex(0xe6904e), Hex(0xfbb954), Hex(0x4c3e24), Hex(0x676633), Hex(0xa2a947), Hex(0xd5e04b), Hex(0xfbff86),
            Hex(0x165a4c), Hex(0x239063), Hex(0x1ebc73), Hex(0x91db69), Hex(0xcddf6c), Hex(0x313638), Hex(0x374e4a), Hex(0x547e64), Hex(0x92a984), Hex(0xb2ba90),
            Hex(0x0b5e65), Hex(0x0b8a8f), Hex(0x0eaf9b), Hex(0x30e1b9), Hex(0x8ff8e2), Hex(0x323353), Hex(0x484a77), Hex(0x4d65b4), Hex(0x4d9be6), Hex(0x8fd3ff),
            Hex(0x45293f), Hex(0x6b3e75), Hex(0x905ea9), Hex(0xa884f3), Hex(0xeaaded), Hex(0x753c54), Hex(0xa24b6f), Hex(0xcf657f), Hex(0xed8099),
            Hex(0x831c5d), Hex(0xc32454), Hex(0xf04f78), Hex(0xf68181), Hex(0xfca790), Hex(0xfdcbb0),
        };

        /// <summary>Number of palette entries (64).</summary>
        public static int Count => Entries.Length;

        /// <summary>The opaque palette entry at <paramref name="index"/>.</summary>
        public static Color32 Get(int index)
        {
            return Entries[index];
        }

        /// <summary>True when the colour's RGB is exactly a palette entry. Alpha is ignored.</summary>
        public static bool Contains(Color32 color)
        {
            for (int i = 0; i < Entries.Length; i++)
            {
                Color32 entry = Entries[i];
                if (entry.r == color.r && entry.g == color.g && entry.b == color.b)
                    return true;
            }

            return false;
        }

        /// <summary>The palette entry nearest to <paramref name="color"/> by RGB distance, opaque.</summary>
        public static Color32 Snap(Color color)
        {
            Color32 source = color;
            Color32 best = Entries[0];
            int bestDistance = int.MaxValue;
            for (int i = 0; i < Entries.Length; i++)
            {
                Color32 entry = Entries[i];
                int dr = entry.r - source.r;
                int dg = entry.g - source.g;
                int db = entry.b - source.b;
                int distance = dr * dr + dg * dg + db * db;
                if (distance >= bestDistance)
                    continue;

                bestDistance = distance;
                best = entry;
                if (distance == 0)
                    break;
            }

            return best;
        }

        private static Color32 Hex(int rgb)
        {
            return new Color32((byte)((rgb >> 16) & 0xFF), (byte)((rgb >> 8) & 0xFF), (byte)(rgb & 0xFF), 0xFF);
        }
    }
}
