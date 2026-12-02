using System;
using System.Collections.Generic;
using UnityEngine;

namespace Chainbound.Combat
{
    /// <summary>Composes all supported poses once when the wearer changes clothes.</summary>
    public sealed class EquipmentAppearance : IDisposable
    {
        [Serializable] private class FrameIndex { public int size, columns; public string[] frames; }
        private const string Folder = "Equipment/Appearance/";
        private readonly Dictionary<string, Rect> frameRects = new Dictionary<string, Rect>(StringComparer.Ordinal);
        private readonly Dictionary<Sprite, Sprite> frames = new Dictionary<Sprite, Sprite>();
        private string head = "", body = "";
        private Texture2D sheet;

        public void SetLoadout(string headId, string bodyId)
        {
            headId = headId ?? "";
            bodyId = bodyId ?? "";
            if (head == headId && body == bodyId) return;
            Dispose();
            head = headId;
            body = bodyId;
            if (head.Length == 0 && body.Length == 0) return;
            var indexAsset = Resources.Load<TextAsset>(Folder + "Frames");
            if (!indexAsset) return;
            var index = JsonUtility.FromJson<FrameIndex>(indexAsset.text);
            int width = index.columns * index.size;
            int height = ((index.frames.Length + index.columns - 1) / index.columns) * index.size;
            var basePixels = ReadPixels("Base", width, height);
            if (basePixels == null) return;
            var heads = ReadPixels(head, width, height * 3);
            var bodies = ReadPixels(body, width, height * 3);
            if (heads == null && bodies == null) return;

            int plane = width * height;
            for (int i = 0; i < plane; i++)
            {
                Color32 pixel = default;
                // PNG rows are top-down; GetPixels32 returns them bottom-up.
                Over(ref pixel, bodies, 2 * plane + i);
                Over(ref pixel, heads, 2 * plane + i);
                if (basePixels[i].a != 0) pixel = basePixels[i];
                Over(ref pixel, bodies, plane + i);
                Over(ref pixel, heads, plane + i);
                Over(ref pixel, bodies, i);
                Over(ref pixel, heads, i);
                basePixels[i] = pixel;
            }
            sheet = new Texture2D(width, height, TextureFormat.RGBA32, false) {
                name = "Equipped player", filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp
            };
            sheet.SetPixels32(basePixels);
            sheet.Apply(false, true);
            for (int i = 0; i < index.frames.Length; i++)
            {
                var rect = new Rect((i % index.columns) * index.size,
                    height - (i / index.columns + 1) * index.size, index.size, index.size);
                frameRects.Add(index.frames[i], rect);
            }
        }

        public Sprite Resolve(Sprite original)
        {
            if (original == null || sheet == null) return original;
            // Only registered player frames use this rig. Unknown presentation clips retain their original frame.
            if (frames.TryGetValue(original, out var pose)) return pose;
            if (!frameRects.TryGetValue(original.name, out var rect) &&
                (!original.texture || !frameRects.TryGetValue(original.texture.name, out rect))) return original;
            Rect source = original.rect;
            var pivot = new Vector2(original.pivot.x / source.width, original.pivot.y / source.height);
            pose = Sprite.Create(sheet, rect, pivot, original.pixelsPerUnit, 0, SpriteMeshType.FullRect);
            pose.name = original.name;
            frames.Add(original, pose);
            return pose;
        }

        private static void Over(ref Color32 pixel, Color32[] layer, int index)
        {
            if (layer != null && layer[index].a != 0) pixel = layer[index];
        }

        private static Color32[] ReadPixels(string name, int width, int height)
        {
            if (string.IsNullOrEmpty(name)) return null;
            var source = Resources.Load<TextAsset>(Folder + name);
            if (!source) return null;
            var texture = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            try
            {
                if (!ImageConversion.LoadImage(texture, source.bytes) || texture.width != width || texture.height != height)
                    return null;
                return texture.GetPixels32();
            }
            finally { UnityEngine.Object.Destroy(texture); }
        }

        public void Dispose()
        {
            foreach (var sprite in frames.Values) UnityEngine.Object.Destroy(sprite);
            frames.Clear();
            frameRects.Clear();
            if (sheet) UnityEngine.Object.Destroy(sheet);
            sheet = null;
            head = body = "";
        }
    }
}
