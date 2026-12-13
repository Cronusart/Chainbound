using System;
using System.Collections;
using UnityEngine;
using UnityEngine.Networking;

namespace SignalJam.UI.MenuNavigation
{
    // A single-entry cache owned by one detail screen. Keys are from the authenticated
    // roster, never arbitrary metadata URLs. The cover atlas is a separately approved PNG.
    internal sealed class BoundCoverCache : IDisposable
    {
        private const int Limit = 4 * 1024 * 1024;
        private const string Alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz";
        private UnityWebRequest pending;
        private Texture2D atlas;
        private string cachedUrl;

        internal static string AtlasUrl(string project, string cluster, string address)
        {
            if (!Uri.TryCreate(project, UriKind.Absolute, out var uri) || uri.Scheme != "https" ||
                uri.UserInfo.Length != 0 || !uri.IsDefaultPort ||
                (cluster != "mainnet-beta" && cluster != "devnet") ||
                string.IsNullOrEmpty(address) || address.Length < 32 || address.Length > 44) return null;
            foreach (char c in address) if (Alphabet.IndexOf(c) < 0) return null;
            return uri.GetLeftPart(UriPartial.Authority) +
                "/storage/v1/object/public/chainbound-ownership-metadata/covers/v1/" +
                cluster + "/" + address + ".png";
        }

        internal IEnumerator Resolve(string url, Action<Texture2D> apply)
        {
            if (string.IsNullOrEmpty(url)) yield break;
            if (atlas && cachedUrl == url)
            {
                apply(atlas);
                yield break;
            }

            var sink = new AtlasBuffer();
            var request = new UnityWebRequest(url, "GET", sink, null);
            pending = request;
            request.redirectLimit = 0;
            request.timeout = 8;
            try
            {
                yield return request.SendWebRequest();
                if (request != pending || request.result != UnityWebRequest.Result.Success ||
                    !string.Equals(request.GetResponseHeader("Content-Type")?.Split(';')[0].Trim(),
                        "image/png", StringComparison.OrdinalIgnoreCase)) yield break;
                byte[] bytes = sink.Finish();
                if (!ValidHeader(bytes)) yield break;
                var image = new Texture2D(2, 2, TextureFormat.RGBA32, false)
                    { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
                if (!ImageConversion.LoadImage(image, bytes, true))
                {
                    UnityEngine.Object.Destroy(image);
                    yield break;
                }
                Evict();
                atlas = image;
                cachedUrl = url;
                apply(atlas);
            }
            finally
            {
                if (pending == request)
                {
                    pending = null;
                    request.Dispose();
                }
            }
        }

        internal static bool ValidHeader(byte[] bytes)
        {
            if (bytes == null || bytes.Length < 33 || bytes.Length > Limit) return false;
            byte[] header = {137,80,78,71,13,10,26,10,0,0,0,13,73,72,68,82};
            for (int i=0; i<header.Length; i++) if (bytes[i] != header[i]) return false;
            for (int i=16; i<=20; i+=4)
            {
                int dimension = bytes[i+2]*256 + bytes[i+3];
                if (bytes[i]!=0 || bytes[i+1]!=0 || dimension != (i == 16 ? 1024 : 512)) return false;
            }
            return bytes[24] == 8 && bytes[25] == 2;
        }

        internal void Cancel()
        {
            var request = pending;
            pending = null;
            if (request == null) return;
            request.Abort();
            request.Dispose();
        }

        private void Evict()
        {
            if (atlas) UnityEngine.Object.Destroy(atlas);
            atlas = null;
        }

        public void Dispose() { Cancel(); Evict(); }

        private sealed class AtlasBuffer : DownloadHandlerScript
        {
            private readonly System.IO.MemoryStream bytes = new System.IO.MemoryStream();
            public AtlasBuffer() : base(new byte[32768]) {}
            protected override bool ReceiveData(byte[] data, int length)
            {
                if (data == null || length < 0 || bytes.Length + length > Limit) return false;
                bytes.Write(data,0,length);
                return true;
            }
            internal byte[] Finish() => bytes.ToArray();
        }
    }
}
