using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// Text contrast against the plate it sits on, by the WCAG relative-luminance ratio (colours read as sRGB, as they
    /// are authored). <see cref="Readable"/> lightens a text colour only as far as it needs to reach the ratio, so a colour
    /// that already reads (or was tuned by hand in a prefab) is left alone.
    /// </summary>
    public static class UiContrast
    {
        /// <summary>The ratio small text needs (WCAG AA).</summary>
        public const float SmallText = 4.5f;

        public static float Ratio(Color a, Color b)
        {
            float la = Luminance(a);
            float lb = Luminance(b);
            return (Mathf.Max(la, lb) + 0.05f) / (Mathf.Min(la, lb) + 0.05f);
        }

        /// <summary><paramref name="text"/>, lightened toward white in small steps until it reads at <paramref name="ratio"/>:1 on <paramref name="background"/>. Alpha is kept.</summary>
        public static Color Readable(Color text, Color background, float ratio = SmallText)
        {
            Color result = text;
            for (int i = 0; i < 24 && Ratio(result, background) < ratio; i++)
                result = Color.Lerp(result, Color.white, 0.08f);
            result.a = text.a;
            return result;
        }

        public static float Luminance(Color color)
        {
            return (0.2126f * Linear(color.r)) + (0.7152f * Linear(color.g)) + (0.0722f * Linear(color.b));
        }

        private static float Linear(float channel)
        {
            return channel <= 0.04045f ? channel / 12.92f : Mathf.Pow((channel + 0.055f) / 1.055f, 2.4f);
        }
    }
}
