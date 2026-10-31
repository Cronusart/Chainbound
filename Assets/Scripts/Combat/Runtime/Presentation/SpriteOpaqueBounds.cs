using System.Collections.Generic;
using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>
    /// Where a sprite's art actually ends: the topmost row with visible pixels, as a fraction of the
    /// sprite rect's height. Chainling frames are 64 px but most art stops well below the top, so the
    /// targeting arrow uses this to sit on the head instead of the frame edge. Measured once per sprite
    /// (one small GPU readback when the texture is not CPU-readable) and cached.
    /// </summary>
    public static class SpriteOpaqueBounds
    {
        private const byte AlphaThreshold = 26; // ~10%: ignores soft shadow fringes
        private static readonly Dictionary<Sprite, float> TopFractions = new Dictionary<Sprite, float>();

        public static bool TryGetTopFraction(Sprite sprite, out float fraction)
        {
            fraction = 1f;
            if (sprite == null || sprite.texture == null)
                return false;
            if (TopFractions.TryGetValue(sprite, out fraction))
                return true;

            Color32[] pixels = ReadSpritePixels(sprite, out int width, out int height);
            if (pixels == null || width <= 0 || height <= 0)
            {
                fraction = 1f;
                return false;
            }

            fraction = 1f;
            for (int y = height - 1; y >= 0; y--)
            {
                int rowStart = y * width;
                bool opaque = false;
                for (int x = 0; x < width && !opaque; x++)
                    opaque = pixels[rowStart + x].a >= AlphaThreshold;
                if (opaque)
                {
                    fraction = (y + 1f) / height;
                    break;
                }
            }
            TopFractions[sprite] = fraction;
            return true;
        }

        private static Color32[] ReadSpritePixels(Sprite sprite, out int width, out int height)
        {
            Texture2D texture = sprite.texture;
            Rect rect = sprite.textureRect;
            width = Mathf.RoundToInt(rect.width);
            height = Mathf.RoundToInt(rect.height);
            int x = Mathf.RoundToInt(rect.x);
            int y = Mathf.RoundToInt(rect.y);

            if (texture.isReadable)
            {
                Color32[] all = texture.GetPixels32();
                var region = new Color32[width * height];
                for (int row = 0; row < height; row++)
                    System.Array.Copy(all, (y + row) * texture.width + x, region, row * width, width);
                return region;
            }

            // No GPU (batch mode): callers fall back to the authored anchor.
            if (SystemInfo.graphicsDeviceType == UnityEngine.Rendering.GraphicsDeviceType.Null)
                return null;

            RenderTexture rt = RenderTexture.GetTemporary(texture.width, texture.height, 0,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear);
            RenderTexture previous = RenderTexture.active;
            Texture2D readback = null;
            try
            {
                Graphics.Blit(texture, rt);
                RenderTexture.active = rt;
                readback = new Texture2D(width, height, TextureFormat.RGBA32, false, true);
                readback.ReadPixels(new Rect(x, y, width, height), 0, 0, false);
                return readback.GetPixels32();
            }
            finally
            {
                RenderTexture.active = previous;
                RenderTexture.ReleaseTemporary(rt);
                if (readback != null)
                {
                    if (Application.isPlaying)
                        Object.Destroy(readback);
                    else
                        Object.DestroyImmediate(readback);
                }
            }
        }
    }
}
