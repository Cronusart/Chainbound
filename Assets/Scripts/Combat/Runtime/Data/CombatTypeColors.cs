using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// One colour per type, for tinting buff/debuff arrows and matchup chevrons. Defaults are taken from
    /// the tile colour of each type icon (Sprites/UI/*_type.png), lifted so they read on the dark HUD
    /// strip. A <see cref="TypeIconPaletteSO"/> entry with a non-transparent colour overrides the default.
    /// </summary>
    public static class CombatTypeColors
    {
        public static readonly Color Typeless = new Color32(0xE6, 0xE9, 0xEE, 0xFF);

        public static Color GetDefault(ChainlingType type)
        {
            switch (type)
            {
                case ChainlingType.Node: return new Color32(0xC9, 0xAE, 0x8C, 0xFF);
                case ChainlingType.Gas: return new Color32(0x31, 0xDD, 0xB7, 0xFF);
                case ChainlingType.Block: return new Color32(0xD0, 0x6A, 0x52, 0xFF);
                case ChainlingType.Encrypted: return new Color32(0x8C, 0x86, 0xE0, 0xFF);
                case ChainlingType.Burned: return new Color32(0xFF, 0x52, 0x46, 0xFF);
                case ChainlingType.Frozen: return new Color32(0x8F, 0xD3, 0xFF, 0xFF);
                case ChainlingType.Forked: return new Color32(0xEB, 0xEF, 0x79, 0xFF);
                case ChainlingType.Mined: return new Color32(0xA8, 0x96, 0xAC, 0xFF);
                case ChainlingType.Staked: return new Color32(0x74, 0xC2, 0x8A, 0xFF);
                case ChainlingType.Compressed: return new Color32(0xE0, 0x6A, 0x9A, 0xFF);
                case ChainlingType.Bot: return new Color32(0xB4, 0x80, 0xD6, 0xFF);
                case ChainlingType.Glitched: return new Color32(0x5F, 0xB0, 0xFF, 0xFF);
                case ChainlingType.Shard: return new Color32(0xC4, 0xD4, 0xDC, 0xFF);
                case ChainlingType.Meme: return new Color32(0xF0, 0x82, 0x4A, 0xFF);
                default: return Typeless;
            }
        }

        public static Color Resolve(ChainlingType type, TypeIconPaletteSO palette)
        {
            if (palette != null && palette.TryGetColor(type, out Color authored))
                return authored;
            return GetDefault(type);
        }
    }
}
