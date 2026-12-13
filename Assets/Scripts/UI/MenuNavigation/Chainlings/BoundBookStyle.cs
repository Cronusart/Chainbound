using System;
using UnityEngine;

namespace SignalJam.UI.MenuNavigation
{
    // The resource name is always selected from the shipped catalog. A recorded
    // cover address is a lookup key only, never a path or a gameplay condition.
    [Serializable]
    internal sealed class BoundBookStyle
    {
        public string id = "Tome";
        public int width = 82, height = 114, pageWidth = 78, pageHeight = 106, depth = 24;
        public string leather = "89344b";
        public string[] colors;
        [NonSerialized] private Color32[] palette;
        [NonSerialized] private Color32 board;

        internal float PanelCenter => (width - 2) * .5f;
        internal float PanelRadius => Mathf.Min((width - 26) * .5f, height * .5f - 20);
        internal float ReadScale => Mathf.Min(.91f, Mathf.Min(.99f * pageWidth / width, .99f * pageHeight / height));

        internal static int Slot(Vector2 uv)
        {
            // Interiors start at (860,20), with a 4 px gutter on each side.
            int col = Mathf.FloorToInt((uv.x*1024 - 856) / 40);
            int row = Mathf.FloorToInt(((1-uv.y)*512 - 16) / 48);
            return col >= 0 && col < 4 && row >= 0 && row < 10 ? row * 4 + col : -1;
        }

        private static Color32 Parse(string hex)
        {
            return ColorUtility.TryParseHtmlString("#" + hex, out var c) ? (Color32)c : new Color32(255,255,255,255);
        }

        internal Color32 Tint(Vector2 uv)
        {
            return Trim(Slot(uv));
        }

        internal Color32 Trim(int index)
        {
            if (palette == null)
            {
                board = Parse(leather);
                palette = Array.ConvertAll(colors ?? Array.Empty<string>(),Parse);
            }
            return index < 0 ? board : index < palette.Length ? palette[index] : (Color32)Color.white;
        }

        internal bool Usable => !string.IsNullOrEmpty(id) && width >= 48 && height >= 64 &&
            depth > 0 && pageWidth > 0 && pageHeight > 0 && pageWidth <= width && pageHeight <= height &&
            colors != null && colors.Length == 40;
    }

    [Serializable]
    internal sealed class BoundBookCatalog
    {
        [Serializable]
        internal sealed class Assignment
        {
            public string cluster, cover, style;
        }

        public BoundBookStyle[] styles;
        public Assignment[] assignments;
        private static BoundBookCatalog loaded;

        internal static BoundBookCatalog Current
        {
            get
            {
                if (loaded != null) return loaded;
                var source = Resources.Load<TextAsset>("BoundTome/BookStyles");
                if (source) loaded = JsonUtility.FromJson<BoundBookCatalog>(source.text);
                return loaded ??= new BoundBookCatalog();
            }
        }

        internal BoundBookStyle Resolve(string fallback, string cluster = null, string cover = null)
        {
            string key = fallback;
            if (assignments != null && !string.IsNullOrEmpty(cluster) && !string.IsNullOrEmpty(cover))
                foreach (var entry in assignments)
                    if (entry != null && entry.cluster == cluster && entry.cover == cover)
                    {
                        key = entry.style;
                        break;
                    }
            BoundBookStyle first = null;
            if (styles != null)
                foreach (var style in styles)
                {
                    if (style == null || !style.Usable) continue;
                    first ??= style;
                    if (style.id == key) return style;
                }
            return first ?? new BoundBookStyle();
        }
    }
}
