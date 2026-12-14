using System;
using UnityEngine;

namespace SignalJam.UI.MenuNavigation
{
    // The resource name is always selected from the shipped catalog. A recorded
    // cover address is a lookup key only, never a path or a gameplay condition.
    [Serializable]
    internal sealed class BoundBookStyle
    {
        public string id = "Tome", title;
        public int width = 82, height = 114, pageWidth = 78, pageHeight = 106, depth = 24;
        public string leather = "7a3045";
        public string[] colors;
        [NonSerialized] private Color32[] palette;
        [NonSerialized] private Color32 board;

        internal float PanelCenter => (width - 2) * .5f;
        internal float PanelRadius => Mathf.Min((width - 26) * .5f, height * .5f - 20);
        internal float ReadScale => Mathf.Min(.91f, Mathf.Min(.99f * pageWidth / width, .99f * pageHeight / height));

        private static Color32 Parse(string hex)
        {
            return ColorUtility.TryParseHtmlString("#" + hex, out var c) ? (Color32)c : new Color32(255,255,255,255);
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
            public string cluster, cover, style, artist, title;
        }

        public BoundBookStyle[] styles;
        public string[] palette;
        [NonSerialized] private System.Collections.Generic.HashSet<int> allowed;

        internal bool Accepts(Color32 pixel)
        {
            if (allowed == null)
            {
                allowed = new System.Collections.Generic.HashSet<int>();
                foreach (var hex in palette ?? Array.Empty<string>())
                    if (int.TryParse(hex,System.Globalization.NumberStyles.HexNumber,
                        System.Globalization.CultureInfo.InvariantCulture,out int rgb)) allowed.Add(rgb);
            }
            return pixel.a == 255 && allowed.Contains((pixel.r << 16) | (pixel.g << 8) | pixel.b);
        }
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

        internal Assignment FindCover(string cluster, string cover)
        {
            if (assignments != null && !string.IsNullOrEmpty(cluster) && !string.IsNullOrEmpty(cover))
                foreach (var entry in assignments)
                    if (entry != null && entry.cluster == cluster && entry.cover == cover) return entry;
            return null;
        }

        internal BoundBookStyle Resolve(string fallback, string cluster = null, string cover = null)
        {
            string key = FindCover(cluster,cover)?.style ?? fallback;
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
