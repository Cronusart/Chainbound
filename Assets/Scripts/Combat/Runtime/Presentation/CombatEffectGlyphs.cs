using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// Fallback white glyphs for the HUD effect arrows, tinted at runtime: the buff/debuff arrow (down =
    /// the same arrow rotated 180) and the wall shield. Used only when the HUD card's EffectArrows object
    /// in CombatBattleCanvas has no sprite assigned.
    /// </summary>
    public static class CombatEffectGlyphs
    {
        public const string ArrowPath = "Combat/EffectGlyphs/effect_arrow";
        public const string ShieldPath = "Combat/EffectGlyphs/effect_shield";

        private static Sprite _arrow;
        private static Sprite _shield;

        public static Sprite Arrow => Load(ref _arrow, ArrowPath);
        public static Sprite Shield => Load(ref _shield, ShieldPath);

        private static Sprite Load(ref Sprite cache, string path)
        {
            if (cache != null)
                return cache;

            cache = Resources.Load<Sprite>(path);
            if (cache == null)
            {
                Texture2D texture = Resources.Load<Texture2D>(path);
                if (texture != null)
                {
                    cache = Sprite.Create(texture, new Rect(0f, 0f, texture.width, texture.height),
                        new Vector2(0.5f, 0.5f), texture.width);
                    cache.name = texture.name;
                }
            }
            return cache;
        }
    }
}
