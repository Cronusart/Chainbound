using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation
{
    /// <summary>
    /// The Profile's share image: a copy of the ID card bound to the same model, rendered offscreen by its own camera
    /// at an integer scale. The menu, HUD and world never appear in it, nothing is squashed to a screen aspect, the
    /// worn gear is included, and the corners stay transparent.
    /// </summary>
    public static class ProfileShareCardRenderer
    {
        public const int DefaultScale = 2;

        /// <summary>Largest side of the image; the scale steps down to stay under it (readback memory on phones).</summary>
        public const int MaxSide = 3200;

        public static int ResolveScale(Vector2 cardSize, int requested)
        {
            int scale = Mathf.Max(1, requested);
            while (scale > 1 && Mathf.Max(cardSize.x, cardSize.y) * scale > MaxSide)
                scale--;
            return scale;
        }

        /// <summary>Renders the card's front at <paramref name="scale"/>; the caller destroys the texture.</summary>
        public static Texture2D Render(AcademyIdCardView source, ProfileCardModel model, ProfileCardArt art, int scale)
        {
            if (source == null)
                return null;
            Vector2 cardSize = source.Rect.rect.size;
            if (cardSize.x < 1f || cardSize.y < 1f)
                return null;
            scale = ResolveScale(cardSize, scale);
            int width = Mathf.RoundToInt(cardSize.x * scale);
            int height = Mathf.RoundToInt(cardSize.y * scale);
            int uiLayer = LayerMask.NameToLayer("UI");

            var rig = new GameObject("ProfileShareRender") { hideFlags = HideFlags.HideAndDontSave };
            rig.transform.position = new Vector3(0f, -20000f, 0f);
            var target = new RenderTexture(width, height, 24, RenderTextureFormat.ARGB32)
            {
                filterMode = FilterMode.Point,
                hideFlags = HideFlags.HideAndDontSave,
            };
            RenderTexture previous = RenderTexture.active;
            try
            {
                var eyeObject = new GameObject("Camera", typeof(Camera)) { hideFlags = HideFlags.HideAndDontSave };
                eyeObject.transform.SetParent(rig.transform, false);
                Camera eye = eyeObject.GetComponent<Camera>();
                eye.enabled = false;
                eye.orthographic = true;
                eye.clearFlags = CameraClearFlags.SolidColor;
                eye.backgroundColor = new Color(0f, 0f, 0f, 0f);
                eye.cullingMask = 1 << uiLayer;
                eye.nearClipPlane = 0.1f;
                eye.farClipPlane = 10f;
                eye.targetTexture = target;

                var canvasObject = new GameObject("Canvas", typeof(RectTransform), typeof(Canvas), typeof(CanvasScaler))
                {
                    layer = uiLayer,
                    hideFlags = HideFlags.HideAndDontSave,
                };
                canvasObject.transform.SetParent(rig.transform, false);
                var canvas = canvasObject.GetComponent<Canvas>();
                canvas.renderMode = RenderMode.ScreenSpaceCamera;
                canvas.worldCamera = eye;
                canvas.planeDistance = 1f;
                var scaler = canvasObject.GetComponent<CanvasScaler>();
                scaler.uiScaleMode = CanvasScaler.ScaleMode.ConstantPixelSize;
                scaler.scaleFactor = scale;

                GameObject copy = Object.Instantiate(source.gameObject, canvasObject.transform, false);
                copy.hideFlags = HideFlags.HideAndDontSave;
                var rect = (RectTransform)copy.transform;
                rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(0.5f, 0.5f);
                rect.anchoredPosition = Vector2.zero;
                rect.sizeDelta = cardSize;
                rect.localScale = Vector3.one;
                rect.localRotation = Quaternion.identity;
                var view = copy.GetComponent<AcademyIdCardView>();
                view.Bind(model, art);
                view.ShowBack(false, false);

                Canvas.ForceUpdateCanvases();
                eye.Render();
                RenderTexture.active = target;
                var image = new Texture2D(width, height, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point };
                image.ReadPixels(new Rect(0, 0, width, height), 0, 0);
                image.Apply(false, false);
                return image;
            }
            finally
            {
                RenderTexture.active = previous;
                Object.DestroyImmediate(rig);
                target.Release();
                Object.DestroyImmediate(target);
            }
        }

        public static byte[] RenderPng(AcademyIdCardView source, ProfileCardModel model, ProfileCardArt art, int scale)
        {
            Texture2D image = Render(source, model, art, scale);
            if (image == null)
                return null;
            try
            {
                return image.EncodeToPNG();
            }
            finally
            {
                Object.DestroyImmediate(image);
            }
        }
    }
}
