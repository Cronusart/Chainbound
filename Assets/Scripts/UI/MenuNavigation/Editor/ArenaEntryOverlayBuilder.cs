using System;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;

namespace SignalJam.UI.MenuNavigation.Editor
{
    public static class ArenaEntryOverlayBuilder
    {
        public const string PrefabPath = "Assets/Prefabs/UI/PlayerMenu/ArenaEntryOverlay.prefab";

        [MenuItem("Tools/Chainbound/UI/Build Arena Entry Overlay")]
        public static void BuildFromMenu()
        {
            Build();
        }

        public static ArenaEntryScreen Build()
        {
            Directory.CreateDirectory(Path.GetDirectoryName(PrefabPath) ?? "Assets/Prefabs/UI/PlayerMenu");
            // Rebuild inside the prefab's own preview scene: the open scene is not dirtied, and the root
            // keeps its file IDs, so the Colosseum's reference to the overlay survives.
            bool loaded = File.Exists(PrefabPath);
            GameObject root = loaded
                ? PrefabUtility.LoadPrefabContents(PrefabPath)
                : new GameObject("ArenaEntryOverlay", typeof(RectTransform));
            try
            {
                for (int i = root.transform.childCount - 1; i >= 0; i--)
                    UnityEngine.Object.DestroyImmediate(root.transform.GetChild(i).gameObject);
                ArenaEntryScreen screen = root.GetComponent<ArenaEntryScreen>();
                if (screen == null)
                    screen = root.AddComponent<ArenaEntryScreen>();
                screen.BuildShell();
                ApplySprites(root);
                AddChrome(root);
                AddMotion(root);
                PrefabUtility.SaveAsPrefabAsset(root, PrefabPath);
            }
            finally
            {
                if (loaded)
                    PrefabUtility.UnloadPrefabContents(root);
                else
                    UnityEngine.Object.DestroyImmediate(root);
            }
            return AssetDatabase.LoadAssetAtPath<ArenaEntryScreen>(PrefabPath);
        }

        static void ApplySprites(GameObject root)
        {
            Sprite frame = AssetDatabase.LoadAssetAtPath<Sprite>("Assets/Sprites/UI/PlayerMenu/9sliceborder_orange.png");
            Sprite idle = AssetDatabase.LoadAssetAtPath<Sprite>("Assets/Sprites/UI/PlayerMenu/9sliceborder_blank.png");
            Texture scan = AssetDatabase.LoadAssetAtPath<Texture>("Assets/Sprites/Combat/BattleDevice/SCANLINE_FRAME_PMROOT.png");
            Image[] images = root.GetComponentsInChildren<Image>(true);
            for (int i = 0; i < images.Length; i++)
            {
                if (images[i].GetComponent<Button>() == null)
                    continue;
                images[i].sprite = images[i].color == ArenaEntryLayout.Orange ? frame : idle;
                if (images[i].sprite != null)
                    images[i].type = Image.Type.Sliced;
            }
            RawImage[] raw = root.GetComponentsInChildren<RawImage>(true);
            for (int i = 0; i < raw.Length; i++)
            {
                raw[i].raycastTarget = false;
                if (scan != null && raw[i].texture == null)
                    raw[i].texture = scan;
            }
        }

        static void AddChrome(GameObject root)
        {
            ArenaEntryChrome chrome = root.GetComponent<ArenaEntryChrome>();
            if (chrome == null)
                chrome = root.AddComponent<ArenaEntryChrome>();
            var serialized = new SerializedObject(chrome);
            serialized.FindProperty("frame").objectReferenceValue =
                AssetDatabase.LoadAssetAtPath<Sprite>("Assets/Sprites/UI/PlayerMenu/9sliceborder_orange.png");
            serialized.FindProperty("idle").objectReferenceValue =
                AssetDatabase.LoadAssetAtPath<Sprite>("Assets/Sprites/UI/PlayerMenu/9sliceborder_blank.png");
            serialized.ApplyModifiedPropertiesWithoutUndo();
            var config = new SerializedObject(root.GetComponent<ArenaEntryScreen>());
            config.FindProperty("config").objectReferenceValue =
                AssetDatabase.LoadAssetAtPath<ArenaEntryConfigSO>("Assets/Data/UI/ArenaEntry_Default.asset");
            config.ApplyModifiedPropertiesWithoutUndo();
        }

        static void AddMotion(GameObject root)
        {
            Type motion = null;
            var assemblies = AppDomain.CurrentDomain.GetAssemblies();
            for (int i = 0; i < assemblies.Length && motion == null; i++)
                motion = assemblies[i].GetType("UiSelectableMotion");
            if (motion == null)
                return;
            Button[] buttons = root.GetComponentsInChildren<Button>(true);
            for (int i = 0; i < buttons.Length; i++)
            {
                if (buttons[i].GetComponent(motion) == null)
                    buttons[i].gameObject.AddComponent(motion);
            }
        }
    }
}
