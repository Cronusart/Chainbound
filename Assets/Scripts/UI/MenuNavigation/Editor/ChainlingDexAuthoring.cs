#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using Object = UnityEngine.Object;

namespace SignalJam.UI.MenuNavigation.Editor
{
    /// <summary>
    /// Builds the species register (ChainlingRegister.prefab: the grid page and the species page) and puts it on the
    /// Database tab of PlayerMenuRoot. Add-if-missing only: an existing node keeps its layout, art and wording, so hand
    /// edits survive a re-run. Work happens in a temporary scene, never in the scene open in the Editor. Same kit as
    /// the Academy ID card (dossier frames at PPU 2.4, photo frames at 1.25, dashed frames Tiled).
    /// </summary>
    public static class ChainlingDexAuthoring
    {
        public const string RegisterPrefabPath = "Assets/Prefabs/UI/PlayerMenu/ChainlingRegister.prefab";
        public const string MenuRootPath = "Assets/Prefabs/UI/PlayerMenu/PlayerMenuRoot.prefab";
        public const string SilhouetteMaterialPath = "Assets/Sprites/Shaders/UISilhouetteFill.mat";
        public const string SilhouetteShaderName = "SignalJam/UI/SilhouetteFill";

        /// <summary>Loaded by StarterSelectionUI as Resources "UI/Dossier/RegisterNewEntryStamp".</summary>
        public const string NewEntryStampPath = "Assets/Resources/UI/Dossier/RegisterNewEntryStamp.prefab";
        public static readonly Vector2 FolderSize = new Vector2(1500f, 1000f);

        /// <summary>The register grid: 6 columns by 3 rows of index cards.</summary>
        public const int Columns = 6;
        public const int Rows = 3;
        public static readonly Vector2 CardSize = new Vector2(228f, 224f);
        private const float CardGap = 14f;
        private const float GridTop = 262f;

        /// <summary>The control prompt along the folder's foot: x and y from the folder's top-left, then width and height.</summary>
        public static readonly Rect PromptRect = new Rect(440f, 964f, 620f, 32f);

        /// <summary>
        /// The seen-only page's CLASSIFIED stamp before its -8° turn, in folder coordinates like <see cref="PromptRect"/>:
        /// centred in the file's right column, clear of the BASE STATS caption above it.
        /// </summary>
        public static readonly Rect ClassifiedStampRect = new Rect(656f, 525f, 660f, 150f);
        public const float ClassifiedStampAngle = -8f;
        public const float ClassifiedFontSize = 76f;

        private const string Kit = "Assets/Sprites/UI/Dossier/";
        private const string FontDir = "Assets/Resources/TextMesh Pro/Fonts/";
        private const float StampFrameScale = 2.4f;
        private const float PhotoFrameScale = 1.25f;

        private static readonly Color Green = Hex(0x547E64);
        private static readonly Color Teal = Hex(0x374E4A);
        private static readonly Color Dark = Hex(0x2E222F);
        private static readonly Color Red = Hex(0xB33831);
        private static readonly Color Sage = Hex(0x92A984);
        private static readonly Color Mint = Hex(0xC7DCD0);
        private static readonly Color Paper = Hex(0xB2BA90);
        private static readonly Color Orange = Hex(0xFB6B1D);

        private sealed class Art
        {
            public Sprite Blank, Outline, PhotoFrame, StampFrame, Dashed, Pedestal, Button;
            public Sprite[] Pencil = new Sprite[0];
            public TMP_FontAsset Sans, Mono;
            public Material Stamp, Typed;
        }

        [MenuItem("Tools/Chainbound/UI/Player Menu Dev/Ensure Species Register", priority = 65)]
        public static void EnsureMenu()
        {
            Debug.Log("[ChainlingDexAuthoring] " + EnsureSilhouetteMaterial() + " | " + EnsureRegisterPrefab() + " | " + EnsureDatabaseStage() +
                      " | " + EnsureNewEntryStamp());
        }

        /// <summary>
        /// The NEW ENTRY stamp a capture portrait slams the first time a species is filed: red on a paper slip, the
        /// register number on a second line. StarterSelectionUI is built in code, so it loads this from Resources.
        /// Add-if-missing, like the register.
        /// </summary>
        public static string EnsureNewEntryStamp()
        {
            return InTempScene(() =>
            {
                Art art = LoadArt();
                bool exists = AssetDatabase.LoadAssetAtPath<GameObject>(NewEntryStampPath) != null;
                GameObject root = exists
                    ? PrefabUtility.LoadPrefabContents(NewEntryStampPath)
                    : new GameObject("RegisterNewEntryStamp", typeof(RectTransform));
                try
                {
                    var added = new List<string>();
                    var rect = (RectTransform)root.transform;
                    if (!exists)
                    {
                        root.layer = LayerMask.NameToLayer("UI");
                        rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(0.5f, 0.5f);
                        rect.sizeDelta = new Vector2(330f, 124f);
                        rect.localEulerAngles = new Vector3(0f, 0f, -8f);
                    }

                    if (New(rect, "Backing", added, out RectTransform backing))
                    {
                        Fill(backing, 3f);
                        Img(backing, null, Paper, Image.Type.Simple, 1f);
                    }

                    if (New(rect, "Frame", added, out RectTransform frame))
                    {
                        Fill(frame, 0f);
                        Img(frame, art.StampFrame, Red, Image.Type.Sliced, StampFrameScale);
                    }

                    if (New(rect, "Label", added, out RectTransform label))
                    {
                        Fill(label, 16f, 8f, 16f, 8f);
                        TMP_Text text = Text(label, art, true, 44f, Red, TextAlignmentOptions.Center,
                            Chainbound.Combat.ChainlingDexCopy.NewEntry + "\n<size=62%>NO. 012</size>");
                        text.enableAutoSizing = true;
                        text.fontSizeMin = 18f;
                        text.fontSizeMax = 44f;
                        text.lineSpacing = -8f;
                    }

                    DossierStamp stamp = Comp<DossierStamp>(rect);
                    var so = new SerializedObject(stamp);
                    SetRef(so, "frame", frame.GetComponent<Image>());
                    SetRef(so, "label", label.GetComponent<TMP_Text>());
                    so.ApplyModifiedPropertiesWithoutUndo();

                    EnsureFolder("Assets/Resources/UI/Dossier");
                    if (PrefabUtility.SaveAsPrefabAsset(root, NewEntryStampPath) == null)
                        return "NEW ENTRY stamp NOT saved (see the console)";
                    return (exists ? "updated " : "created ") + NewEntryStampPath +
                           (added.Count > 0 ? " (added " + string.Join(", ", added) + ")" : " (nothing missing)");
                }
                finally
                {
                    if (exists)
                        PrefabUtility.UnloadPrefabContents(root);
                    else
                        Object.DestroyImmediate(root);
                }
            });
        }

        private static void EnsureFolder(string path)
        {
            if (AssetDatabase.IsValidFolder(path))
                return;
            int slash = path.LastIndexOf('/');
            string parent = path.Substring(0, slash);
            EnsureFolder(parent);
            AssetDatabase.CreateFolder(parent, path.Substring(slash + 1));
        }

        [MenuItem("Tools/Chainbound/UI/Player Menu Dev/Rebuild Species Register (discards edits)", priority = 66)]
        public static void RebuildMenu()
        {
            if (!EditorUtility.DisplayDialog("Rebuild species register",
                    "Regenerate " + RegisterPrefabPath + " from scratch? Every hand edit to the register prefab is lost, and " +
                    "the Database tab's nested copy must be re-wired.", "Rebuild", "Cancel"))
                return;
            Debug.Log("[ChainlingDexAuthoring] " + EnsureRegisterPrefab(rebuild: true));
        }

        /// <summary>The material the register draws seen species with (SignalJam/UI/SilhouetteFill, ink #2E222F).</summary>
        public static string EnsureSilhouetteMaterial()
        {
            if (AssetDatabase.LoadAssetAtPath<Material>(SilhouetteMaterialPath) != null)
                return "silhouette material present";
            Shader shader = Shader.Find(SilhouetteShaderName);
            if (shader == null)
                return "shader " + SilhouetteShaderName + " not found";
            var material = new Material(shader) { name = "UISilhouetteFill" };
            material.SetColor("_FillColor", Dark);
            AssetDatabase.CreateAsset(material, SilhouetteMaterialPath);
            AssetDatabase.SaveAssetIfDirty(material);
            return "created " + SilhouetteMaterialPath;
        }

        /// <summary>
        /// Creates ChainlingRegister.prefab, or adds whatever nodes it is missing. <paramref name="rebuild"/> regenerates
        /// it under the same GUID (hand edits are lost; the menu entry asks first).
        /// </summary>
        public static string EnsureRegisterPrefab(bool rebuild = false)
        {
            return InTempScene(() =>
            {
                Art art = LoadArt();
                bool exists = AssetDatabase.LoadAssetAtPath<GameObject>(RegisterPrefabPath) != null;
                bool fresh = rebuild || !exists;
                GameObject root = fresh
                    ? new GameObject("ChainlingRegister", typeof(RectTransform))
                    : PrefabUtility.LoadPrefabContents(RegisterPrefabPath);
                try
                {
                    var added = new List<string>();
                    if (fresh)
                    {
                        root.layer = LayerMask.NameToLayer("UI");
                        var rect = (RectTransform)root.transform;
                        rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(0.5f, 0.5f);
                        rect.sizeDelta = FolderSize;
                    }

                    BuildRegister(root.transform, art, added);
                    PrefabUtility.SaveAsPrefabAsset(root, RegisterPrefabPath);
                    return (fresh ? (exists ? "rebuilt " : "created ") : "updated ") + RegisterPrefabPath +
                           (added.Count > 0 ? " (added " + added.Count + " nodes)" : " (nothing missing)");
                }
                finally
                {
                    if (fresh)
                        Object.DestroyImmediate(root);
                    else
                        PrefabUtility.UnloadPrefabContents(root);
                }
            });
        }

        // ------------------------------------------------------------------ register

        private static void BuildRegister(Transform root, Art art, List<string> added)
        {
            ChainlingRegisterView view = Comp<ChainlingRegisterView>(root);
            var so = new SerializedObject(view);

            RectTransform grid = Node(root, "GridPage", added, out bool newGrid);
            if (newGrid)
                Fill(grid, 0f);
            BuildFace(grid, art, added, "Species Register", "Chainbound Academy");
            BuildGridPage(grid, art, added, so);

            RectTransform page = Node(root, "FilePage", added, out bool newPage);
            if (newPage)
            {
                Fill(page, 0f);
                page.gameObject.SetActive(false);
            }

            BuildFace(page, art, added, "No. ---", "Species File");
            BuildFilePage(page, art, added, so);

            // The control prompt is the folder's footer on both pages: under the cards, and between the page buttons on a
            // file. Next ends at x 440 and Dossier starts at x 1222, so a 620-wide line centred on the folder clears both.
            if (New(root, "Prompt", added, out RectTransform prompt))
            {
                Place(prompt, PromptRect.x, PromptRect.y, PromptRect.width, PromptRect.height);
                TMP_Text line = Text(prompt, art, false, 20f, Teal, TextAlignmentOptions.Center, "");
                line.enableAutoSizing = true;
                line.fontSizeMin = 16f;
                line.fontSizeMax = 20f;
            }

            SetRef(so, "promptLine", prompt.GetComponent<TMP_Text>());
            SetRef(so, "gridPage", grid);
            SetRef(so, "filePage", page);
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        /// <summary>The folder stock both pages share: paper, a teal border and the header band.</summary>
        private static void BuildFace(RectTransform face, Art art, List<string> added, string title, string tag)
        {
            if (New(face, "Paper", added, out RectTransform paper))
            {
                Fill(paper, 0f);
                Img(paper, art.Blank, Paper, Image.Type.Sliced, 0.2f);
            }

            if (New(face, "Border", added, out RectTransform border))
            {
                Fill(border, 0f);
                Img(border, art.Outline, Teal, Image.Type.Sliced, 0.2f);
            }

            if (New(face, "HeaderBand", added, out RectTransform band))
            {
                band.anchorMin = new Vector2(0f, 1f);
                band.anchorMax = new Vector2(1f, 1f);
                band.pivot = new Vector2(0.5f, 1f);
                band.offsetMin = new Vector2(18f, -128f);
                band.offsetMax = new Vector2(-18f, -18f);
                Img(band, art.Blank, Teal, Image.Type.Sliced, 0.2f);
            }

            if (New(band, "Title", added, out RectTransform titleRect))
            {
                Fill(titleRect, 34f, 0f, 420f, 0f);
                Text(titleRect, art, true, 46f, Mint, TextAlignmentOptions.MidlineLeft, title);
            }

            if (New(band, "Tag", added, out RectTransform tagRect))
            {
                Fill(tagRect, 700f, 0f, 34f, 0f);
                Text(tagRect, art, true, 34f, Paper, TextAlignmentOptions.MidlineRight, tag);
            }
        }

        private static void BuildGridPage(RectTransform grid, Art art, List<string> added, SerializedObject so)
        {
            if (New(grid, "CountsLine", added, out RectTransform counts))
            {
                Place(counts, 40f, 140f, 820f, 56f);
                Text(counts, art, false, 32f, Dark, TextAlignmentOptions.MidlineLeft, "SEEN 0/18  ·  CAUGHT 0/18");
            }

            SetRef(so, "countsLine", counts.GetComponent<TMP_Text>());
            SetRef(so, "filedStamp", BuildStamp(grid, "FiledStamp", 1210f, 146f, 240f, 52f, 3f, Teal, "0% Filed", art, added));

            // Filters: tappable words, the active one underlined; L/R on a pad steps through them. Each word's touch area
            // is 84 tall: it reaches up behind the counts line (plain text, which takes no touches).
            RectTransform filters = Node(grid, "Filters", added, out bool newFilters);
            if (newFilters)
                Place(filters, 40f, 172f, 700f, 84f);
            var buttons = new List<Button>();
            var labels = new List<TMP_Text>();
            var marks = new List<Image>();
            string[] words = { "All", "Seen", "Caught", "Missing" };
            for (int i = 0; i < words.Length; i++)
            {
                if (New(filters, "Filter_" + words[i], added, out RectTransform tab))
                {
                    Place(tab, i * 170f, 0f, 160f, 84f);
                    Image hit = Img(tab, art.Blank, new Color(Paper.r, Paper.g, Paper.b, 0f), Image.Type.Sliced, 0.2f);
                    hit.raycastTarget = true;
                    Button button = tab.gameObject.AddComponent<Button>();
                    button.navigation = new Navigation { mode = Navigation.Mode.None };
                    button.transition = Selectable.Transition.None;
                }

                if (New(tab, "Label", added, out RectTransform label))
                {
                    Fill(label, 0f, 8f, 0f, 32f);
                    Text(label, art, true, 26f, Teal, TextAlignmentOptions.Center, words[i]);
                }

                if (New(tab, "Mark", added, out RectTransform mark))
                {
                    mark.anchorMin = new Vector2(0.15f, 0f);
                    mark.anchorMax = new Vector2(0.85f, 0f);
                    mark.pivot = new Vector2(0.5f, 0f);
                    mark.offsetMin = new Vector2(0f, 2f);
                    mark.offsetMax = new Vector2(0f, 8f);
                    Img(mark, art.Blank, Dark, Image.Type.Sliced, 0.2f).enabled = i == 0;
                }

                buttons.Add(tab.GetComponent<Button>());
                labels.Add(label.GetComponent<TMP_Text>());
                marks.Add(mark.GetComponent<Image>());
            }

            SetArray(so, "filterButtons", buttons);
            SetArray(so, "filterLabels", labels);
            SetArray(so, "filterMarks", marks);

            // Milestones: 5, 9, 14 filed and the whole register.
            var milestones = new List<DossierStamp>();
            string[] steps = { "5 Filed", "9 Filed", "14 Filed", "All 18" };
            for (int i = 0; i < steps.Length; i++)
                milestones.Add(BuildStamp(grid, "Milestone_" + (i + 1), 812f + i * 160f, 206f, 148f, 48f, i % 2 == 0 ? -3f : 3f,
                    Green, steps[i], art, added));
            SetArray(so, "milestones", milestones);

            RectTransform cellsRoot = Node(grid, "Cells", added, out bool newCells);
            if (newCells)
                Place(cellsRoot, 0f, 0f, FolderSize.x, FolderSize.y);
            float gridWidth = Columns * CardSize.x + (Columns - 1) * CardGap;
            float left = (FolderSize.x - gridWidth) * 0.5f;
            var cells = new List<ChainlingRegisterCellView>();
            for (int i = 0; i < Columns * Rows; i++)
            {
                int column = i % Columns;
                int row = i / Columns;
                cells.Add(BuildCell(cellsRoot, "Cell_" + (i + 1).ToString("00"), left + column * (CardSize.x + CardGap),
                    GridTop + row * (CardSize.y + CardGap), art, added));
            }

            SetArray(so, "cells", cells);

            if (New(grid, "EmptyLine", added, out RectTransform empty))
            {
                Place(empty, 40f, 560f, FolderSize.x - 80f, 60f);
                Text(empty, art, false, 30f, Teal, TextAlignmentOptions.Center, "");
                empty.gameObject.SetActive(false);
            }

            SetRef(so, "emptyLine", empty.GetComponent<TMP_Text>());
        }

        private static ChainlingRegisterCellView BuildCell(RectTransform parent, string name, float x, float y, Art art, List<string> added)
        {
            if (New(parent, name, added, out RectTransform cell))
            {
                Place(cell, x, y, CardSize.x, CardSize.y);
                Image hit = Img(cell, art.Blank, Mint, Image.Type.Sliced, 0.2f);
                hit.raycastTarget = true;
                Button button = cell.gameObject.AddComponent<Button>();
                button.navigation = new Navigation { mode = Navigation.Mode.None };
                button.transition = Selectable.Transition.None;
                button.targetGraphic = hit;
            }

            if (New(cell, "Border", added, out RectTransform border))
            {
                Fill(border, 0f);
                Img(border, art.Outline, Teal, Image.Type.Sliced, 0.2f);
            }

            if (New(cell, "Selection", added, out RectTransform selection))
            {
                Fill(selection, -6f);
                Img(selection, art.Outline, Orange, Image.Type.Sliced, 0.15f).enabled = false;
            }

            if (New(cell, "Number", added, out RectTransform number))
            {
                Place(number, 20f, 12f, 140f, 28f);
                Text(number, art, false, 20f, Teal, TextAlignmentOptions.MidlineLeft, "NO. ---");
            }

            if (New(cell, "Pedestal", added, out RectTransform pedestal))
            {
                Place(pedestal, 34f, 112f, 160f, 64f);
                Img(pedestal, art.Pedestal, Sage, Image.Type.Simple, 1f).preserveAspect = false;
            }

            if (New(cell, "DashedPlot", added, out RectTransform plot))
            {
                Place(plot, 44f, 44f, 140f, 128f);
                Img(plot, art.Dashed, Teal, Image.Type.Tiled, StampFrameScale);
            }

            if (New(cell, "Unknown", added, out RectTransform unknown))
            {
                Place(unknown, 44f, 44f, 140f, 128f);
                Text(unknown, art, true, 72f, Teal, TextAlignmentOptions.Center, "?");
            }

            if (New(cell, "Portrait", added, out RectTransform portrait))
            {
                Place(portrait, 44f, 40f, 140f, 132f);
                Image image = Img(portrait, null, Color.white, Image.Type.Simple, 1f);
                image.preserveAspect = true;
                image.enabled = false;
                DossierPortrait photo = portrait.gameObject.AddComponent<DossierPortrait>();
                var photoSo = new SerializedObject(photo);
                SetRef(photoSo, "image", image);
                photoSo.ApplyModifiedPropertiesWithoutUndo();
            }

            if (New(cell, "Name", added, out RectTransform nameRect))
            {
                Place(nameRect, 8f, 180f, CardSize.x - 16f, 36f);
                TMP_Text label = Text(nameRect, art, false, 22f, Dark, TextAlignmentOptions.Center, "???");
                label.overflowMode = TextOverflowModes.Ellipsis;
                label.enableAutoSizing = true;
                label.fontSizeMin = 16f;
                label.fontSizeMax = 22f;
            }

            DossierStamp filed = BuildStamp(cell, "FiledStamp", 128f, 6f, 94f, 32f, -8f, Green, "Filed", art, added);
            if (added.Contains("FiledStamp"))
                filed.gameObject.SetActive(false);

            // The NEW ring circles the portrait, clear of the number above and the name below.
            if (New(cell, "NewRing", added, out RectTransform ring))
            {
                Place(ring, 26f, 26f, 176f, 154f);
                Image image = Img(ring, art.Pencil.Length > 0 ? art.Pencil[art.Pencil.Length - 1] : null, Color.white, Image.Type.Simple, 1f);
                image.enabled = false;
                DossierPencilMark mark = ring.gameObject.AddComponent<DossierPencilMark>();
                var markSo = new SerializedObject(mark);
                SetSpriteArray(markSo, "frames", art.Pencil);
                markSo.ApplyModifiedPropertiesWithoutUndo();
            }

            ChainlingRegisterCellView view = Comp<ChainlingRegisterCellView>(cell);
            var so = new SerializedObject(view);
            SetRef(so, "button", cell.GetComponent<Button>());
            SetRef(so, "card", cell.GetComponent<Image>());
            SetRef(so, "selection", selection.GetComponent<Image>());
            SetRef(so, "numberLabel", number.GetComponent<TMP_Text>());
            SetRef(so, "nameLabel", nameRect.GetComponent<TMP_Text>());
            SetRef(so, "pedestal", pedestal.GetComponent<Image>());
            SetRef(so, "dashedPlot", plot.GetComponent<Image>());
            SetRef(so, "unknownMark", unknown.GetComponent<TMP_Text>());
            SetRef(so, "portrait", portrait.GetComponent<DossierPortrait>());
            SetRef(so, "portraitImage", portrait.GetComponent<Image>());
            SetRef(so, "filedStamp", filed);
            SetRef(so, "newRing", ring.GetComponent<DossierPencilMark>());
            so.ApplyModifiedPropertiesWithoutUndo();
            return view;
        }

        private static void BuildFilePage(RectTransform page, Art art, List<string> added, SerializedObject so)
        {
            ChainlingSpeciesFileView file = Comp<ChainlingSpeciesFileView>(page);
            var fileSo = new SerializedObject(file);
            SetRef(fileSo, "title", page.Find("HeaderBand/Title").GetComponent<TMP_Text>());

            // Photo: the species on its type's pedestal (a silhouette while only seen, a "?" while unknown).
            if (New(page, "Photo", added, out RectTransform photo))
            {
                Place(photo, 48f, 152f, 420f, 370f);
                Img(photo, art.PhotoFrame, Mint, Image.Type.Sliced, PhotoFrameScale);
            }

            if (New(photo, "Pedestal", added, out RectTransform pedestal))
            {
                Place(pedestal, 50f, 230f, 320f, 110f);
                Img(pedestal, art.Pedestal, Sage, Image.Type.Simple, 1f);
            }

            if (New(photo, "DashedPlot", added, out RectTransform plot))
            {
                Place(plot, 60f, 40f, 300f, 290f);
                Img(plot, art.Dashed, Teal, Image.Type.Tiled, StampFrameScale);
            }

            if (New(photo, "Unknown", added, out RectTransform unknown))
            {
                Place(unknown, 60f, 40f, 300f, 290f);
                Text(unknown, art, true, 150f, Teal, TextAlignmentOptions.Center, "?");
            }

            if (New(photo, "Portrait", added, out RectTransform portrait))
            {
                Place(portrait, 70f, 30f, 280f, 290f);
                Image image = Img(portrait, null, Color.white, Image.Type.Simple, 1f);
                image.preserveAspect = true;
                image.enabled = false;
                DossierPortrait dossierPortrait = portrait.gameObject.AddComponent<DossierPortrait>();
                var portraitSo = new SerializedObject(dossierPortrait);
                SetRef(portraitSo, "image", image);
                portraitSo.ApplyModifiedPropertiesWithoutUndo();
            }

            SetRef(fileSo, "photo", photo);
            SetRef(fileSo, "pedestal", pedestal.GetComponent<Image>());
            SetRef(fileSo, "dashedPlot", plot.GetComponent<Image>());
            SetRef(fileSo, "unknownMark", unknown.GetComponent<TMP_Text>());
            SetRef(fileSo, "portrait", portrait.GetComponent<DossierPortrait>());
            SetRef(fileSo, "portraitImage", portrait.GetComponent<Image>());

            // Identity, under the photo.
            SetRef(fileSo, "typesLine", Line(page, "Types", 48f, 534f, 420f, 40f, 28f, Dark, art, added));
            SetRef(fileSo, "rarityStamp", BuildStamp(page, "RarityStamp", 48f, 582f, 200f, 56f, -4f, Teal, "Common", art, added));
            SetRef(fileSo, "roleLine", Line(page, "Role", 48f, 650f, 420f, 36f, 24f, Teal, art, added));
            SetRef(fileSo, "moveLine", Line(page, "Move", 48f, 690f, 420f, 36f, 24f, Teal, art, added));
            // Seen only: the sighting takes the rarity stamp's place (no rarity until filed).
            SetRef(fileSo, "sightedLine", Line(page, "Sighted", 48f, 586f, 420f, 36f, 24f, Dark, art, added));

            // The file, on the right. Its section captions hide on an unknown species' page, which has nothing under them.
            const float right = 520f;
            const float width = 932f;
            var captions = new List<GameObject> { Caption(page, "HabitatCaption", right, 152f, "Habitat", art, added) };
            TMP_Text habitat = Line(page, "Habitat", right, 184f, width, 70f, 24f, Dark, art, added);
            habitat.textWrappingMode = TextWrappingModes.Normal;
            SetRef(fileSo, "habitatLine", habitat);

            captions.Add(Caption(page, "NotesCaption", right, 264f, "Field notes", art, added));
            TMP_Text notes = Line(page, "Notes", right, 296f, width, 126f, 24f, Dark, art, added);
            notes.textWrappingMode = TextWrappingModes.Normal;
            notes.overflowMode = TextOverflowModes.Ellipsis;
            notes.alignment = TextAlignmentOptions.TopLeft;
            SetRef(fileSo, "notesLine", notes);

            captions.Add(Caption(page, "StatsCaption", right, 432f, "Base stats", art, added));
            SetArray(fileSo, "fileCaptions", captions);
            var labels = new List<TMP_Text>();
            var fills = new List<Image>();
            var values = new List<TMP_Text>();
            for (int i = 0; i < ChainlingRegisterCopy.StatLabels.Length; i++)
            {
                float y = 464f + i * 40f;
                labels.Add(Line(page, "StatLabel_" + i, right, y, 230f, 34f, 22f, Teal, art, added));
                if (New(page, "StatTrack_" + i, added, out RectTransform track))
                {
                    Place(track, right + 240f, y + 8f, 560f, 20f);
                    Img(track, art.Blank, Sage, Image.Type.Sliced, 0.2f);
                }

                if (New(track, "Fill", added, out RectTransform fill))
                {
                    fill.anchorMin = Vector2.zero;
                    fill.anchorMax = new Vector2(0.5f, 1f);
                    fill.offsetMin = fill.offsetMax = Vector2.zero;
                    Img(fill, art.Blank, Green, Image.Type.Sliced, 0.2f);
                }

                fills.Add(fill.GetComponent<Image>());
                TMP_Text value = Line(page, "StatValue_" + i, right + 812f, y, 120f, 34f, 22f, Dark, art, added);
                value.alignment = TextAlignmentOptions.MidlineRight;
                values.Add(value);
            }

            SetArray(fileSo, "statLabels", labels);
            SetArray(fileSo, "statFills", fills);
            SetArray(fileSo, "statValues", values);
            SetRef(fileSo, "dropsLine", Line(page, "Drops", right, 712f, width, 34f, 24f, Dark, art, added));

            if (New(page, "Record", added, out RectTransform record))
                Place(record, right, 756f, width, 148f);
            Caption(record, "RecordCaption", 0f, 0f, "Your record", art, added);
            SetRef(fileSo, "recordBlock", record);
            SetRef(fileSo, "firstCaughtLine", Line(record, "FirstCaught", 0f, 34f, width, 34f, 24f, Dark, art, added));
            SetRef(fileSo, "onFileLine", Line(record, "OnFile", 0f, 70f, width, 34f, 24f, Dark, art, added));
            SetRef(fileSo, "bestStarsLine", Line(record, "BestStars", 0f, 106f, width, 34f, 24f, Dark, art, added));

            // Seen only: the section captions stay over empty space, under one big CLASSIFIED stamp.
            Rect classifiedAt = ClassifiedStampRect;
            DossierStamp classified = BuildStamp(page, "ClassifiedStamp", classifiedAt.x, classifiedAt.y, classifiedAt.width,
                classifiedAt.height, ClassifiedStampAngle, Red, "Classified", art, added, centredPivot: true);
            if (added.Contains("ClassifiedStamp"))
            {
                classified.gameObject.SetActive(false);
                classified.Label.fontSize = ClassifiedFontSize;
                classified.Label.fontSizeMax = ClassifiedFontSize;
                classified.Label.fontSizeMin = 24f;
            }

            SetRef(fileSo, "classifiedStamp", classified);

            // Unknown: nothing to read but a rumour, at the top of the empty file.
            SetRef(fileSo, "noTraceLine", Line(page, "NoTrace", right, 160f, width, 56f, 34f, Teal, art, added));
            TMP_Text rumour = Line(page, "Rumour", right, 226f, width, 80f, 26f, Dark, art, added);
            rumour.textWrappingMode = TextWrappingModes.Normal;
            SetRef(fileSo, "rumourLine", rumour);

            // The one-time FILED slam: the pencil circles the photo, and the stamp lands on the photo's upper corner, over
            // the pencil line, where the paper behind it is light for every type (a red stamp over a Burned species' red
            // pedestal would not read).
            if (New(page, "FiledRing", added, out RectTransform ring))
            {
                Place(ring, 24f, 136f, 470f, 402f);
                Image image = Img(ring, art.Pencil.Length > 0 ? art.Pencil[art.Pencil.Length - 1] : null, Color.white, Image.Type.Simple, 1f);
                image.enabled = false;
                DossierPencilMark mark = ring.gameObject.AddComponent<DossierPencilMark>();
                var markSo = new SerializedObject(mark);
                SetSpriteArray(markSo, "frames", art.Pencil);
                markSo.ApplyModifiedPropertiesWithoutUndo();
            }

            SetRef(fileSo, "filedRing", ring.GetComponent<DossierPencilMark>());
            DossierStamp slam = BuildStamp(page, "FiledSlam", 60f, 170f, 220f, 72f, 8f, Red, "Filed", art, added, centredPivot: true);
            if (added.Contains("FiledSlam"))
                slam.gameObject.SetActive(false);
            SetRef(fileSo, "filedSlam", slam);
            fileSo.ApplyModifiedPropertiesWithoutUndo();
            SetRef(so, "file", file);

            // Touch controls along the foot of the page (a pad uses left/right, A and B).
            SetRef(so, "previousButton", PageButton(page, "PreviousButton", 48f, "<  Prev", art, added));
            SetRef(so, "nextButton", PageButton(page, "NextButton", 250f, "Next  >", art, added));
            SetRef(so, "dossierButton", PageButton(page, "DossierButton", FolderSize.x - 48f - 230f, "Dossier", art, added, 230f));
        }

        private static Button PageButton(RectTransform page, string name, float x, string wording, Art art, List<string> added, float width = 190f)
        {
            if (New(page, name, added, out RectTransform rect))
            {
                Place(rect, x, 908f, width, 84f);
                Img(rect, art.Button, new Color(1f, 1f, 1f, 0.94f), Image.Type.Sliced, 0.2f).raycastTarget = true;
                Button button = rect.gameObject.AddComponent<Button>();
                button.navigation = new Navigation { mode = Navigation.Mode.None };
                ColorBlock colors = ColorBlock.defaultColorBlock;
                colors.pressedColor = new Color(0.78f, 0.78f, 0.78f, 1f);
                button.colors = colors;
            }

            if (New(rect, "Label", added, out RectTransform label))
            {
                Fill(label, 8f, 6f, 8f, 6f);
                TMP_Text text = Text(label, art, true, 28f, Dark, TextAlignmentOptions.Center, wording);
                text.fontStyle = FontStyles.Bold | FontStyles.UpperCase;
            }

            return rect.GetComponent<Button>();
        }

        private static GameObject Caption(RectTransform parent, string name, float x, float y, string wording, Art art, List<string> added)
        {
            if (New(parent, name, added, out RectTransform caption))
            {
                Place(caption, x, y, 420f, 30f);
                Text(caption, art, true, 22f, Green, TextAlignmentOptions.MidlineLeft, wording);
            }

            return caption.gameObject;
        }

        private static TMP_Text Line(RectTransform parent, string name, float x, float y, float w, float h, float size, Color ink, Art art,
            List<string> added)
        {
            if (New(parent, name, added, out RectTransform rect))
            {
                Place(rect, x, y, w, h);
                TMP_Text text = Text(rect, art, false, size, ink, TextAlignmentOptions.MidlineLeft, "");
                text.overflowMode = TextOverflowModes.Ellipsis;
            }

            return rect.GetComponent<TMP_Text>();
        }

        /// <summary>
        /// A stamp at (x, y, w, h) before rotation. <paramref name="centredPivot"/> turns and slams it about its centre
        /// (a slam's drop scales toward the pivot); otherwise it turns about its top-left corner.
        /// </summary>
        private static DossierStamp BuildStamp(RectTransform parent, string name, float x, float y, float w, float h,
            float angle, Color ink, string wording, Art art, List<string> added, bool centredPivot = false)
        {
            if (New(parent, name, added, out RectTransform stamp))
            {
                Place(stamp, x, y, w, h);
                if (centredPivot)
                {
                    stamp.pivot = new Vector2(0.5f, 0.5f);
                    stamp.anchoredPosition = new Vector2(x + w * 0.5f, -(y + h * 0.5f));
                }

                stamp.localEulerAngles = new Vector3(0f, 0f, angle);
            }

            if (New(stamp, "Frame", added, out RectTransform frame))
            {
                Fill(frame, 0f);
                Img(frame, art.StampFrame, ink, Image.Type.Sliced, StampFrameScale);
            }

            if (New(stamp, "Label", added, out RectTransform label))
            {
                Fill(label, 14f, 0f, 14f, 0f);
                TMP_Text text = Text(label, art, true, Mathf.Clamp(h * 0.42f, 16f, 34f), ink, TextAlignmentOptions.Center, wording);
                text.enableAutoSizing = true;
                text.fontSizeMin = 12f;
                text.fontSizeMax = Mathf.Clamp(h * 0.42f, 16f, 34f);
            }

            DossierStamp view = Comp<DossierStamp>(stamp);
            var so = new SerializedObject(view);
            SetRef(so, "frame", frame.GetComponent<Image>());
            SetRef(so, "label", label.GetComponent<TMP_Text>());
            so.ApplyModifiedPropertiesWithoutUndo();
            return view;
        }

        // ------------------------------------------------------------------ the Database tab

        /// <summary>
        /// Puts the register on the Database tab of PlayerMenuRoot: a stage in the unified-dossier centre slot, a mount
        /// (the screen sets its fit-to-slot scale) and the nested ChainlingRegister. The old zone list panels are turned
        /// off, not deleted; the sandbox menu keeps them.
        /// </summary>
        public static string EnsureDatabaseStage()
        {
            return InTempScene(() =>
            {
                GameObject registerPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(RegisterPrefabPath);
                if (registerPrefab == null)
                    return "build the register first";
                GameObject root = PrefabUtility.LoadPrefabContents(MenuRootPath);
                try
                {
                    ChainlingDatabaseScreen screen = root.GetComponentInChildren<ChainlingDatabaseScreen>(true);
                    if (screen == null)
                        return "no Database screen in " + MenuRootPath;

                    var added = new List<string>();
                    RectTransform stage = Node(screen.transform, "RegisterStage", added, out bool newStage);
                    if (newStage)
                    {
                        // PrimaryCenter, starting below the controller HUD's top-centre notch (its two menu buttons hang
                        // down to 0.889 across x 0.397-0.603), so the folder's header never runs under it.
                        stage.anchorMin = new Vector2(0.206f, 0.014f);
                        stage.anchorMax = new Vector2(0.794f, 0.889f);
                        stage.offsetMin = stage.offsetMax = Vector2.zero;
                    }

                    if (New(stage, "RegisterMount", added, out RectTransform mount))
                    {
                        mount.anchorMin = mount.anchorMax = new Vector2(0.5f, 1f);
                        mount.pivot = new Vector2(0.5f, 1f);
                        mount.anchoredPosition = new Vector2(0f, -14f);
                        mount.sizeDelta = FolderSize;
                    }

                    Transform register = mount.Find("ChainlingRegister");
                    if (register == null)
                    {
                        var instance = (GameObject)PrefabUtility.InstantiatePrefab(registerPrefab, mount);
                        instance.name = "ChainlingRegister";
                        var rect = (RectTransform)instance.transform;
                        rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(0.5f, 0.5f);
                        rect.anchoredPosition = Vector2.zero;
                        register = instance.transform;
                        added.Add("ChainlingRegister");
                    }

                    var retired = new List<string>();
                    foreach (string old in new[] { "TopLeft", "TopCenter", "TopRight", "DialogueLowerCenter", "DatabaseSheet" })
                    {
                        Transform panel = screen.transform.Find(old);
                        if (panel != null && panel.gameObject.activeSelf)
                        {
                            panel.gameObject.SetActive(false);
                            retired.Add(old);
                        }
                    }

                    // The old zone list's rows carry components whose script reference was lost long ago (m_Script
                    // fileID 0, only an "index" field left). Unity refuses to save a prefab holding them, so they go;
                    // there is no script left to run them. Only under this tab, and only scriptless components.
                    int scriptless = 0;
                    foreach (Transform node in screen.GetComponentsInChildren<Transform>(true))
                        scriptless += GameObjectUtility.RemoveMonoBehavioursWithMissingScript(node.gameObject);
                    if (scriptless > 0)
                        retired.Add(scriptless + " scriptless components on the old rows");

                    var so = new SerializedObject(screen);
                    SetRef(so, "registerView", register.GetComponent<ChainlingRegisterView>());
                    SetRef(so, "registerMount", mount);
                    SetRefIfMissing(so, "silhouetteMaterial", AssetDatabase.LoadAssetAtPath<Material>(SilhouetteMaterialPath));
                    SetRefIfMissing(so, "typeChrome", FirstAsset<SignalJam.UI.MenuNavigation.PartyTab.ChainlingPartyTypeChromePaletteSO>());
                    SetRefIfMissing(so, "visualDatabase", FirstAsset<Chainbound.Combat.CombatVisualDatabaseSO>());
                    so.ApplyModifiedPropertiesWithoutUndo();

                    if (PrefabUtility.SaveAsPrefabAsset(root, MenuRootPath) == null)
                        return "Database tab NOT saved (see the console)";
                    return "Database tab: " + (added.Count > 0 ? "added " + string.Join(", ", added) : "nothing missing") +
                           (retired.Count > 0 ? "; turned off / removed " + string.Join(", ", retired) : "");
                }
                finally
                {
                    PrefabUtility.UnloadPrefabContents(root);
                }
            });
        }

        // ------------------------------------------------------------------ helpers (the ID card's kit)

        private static string InTempScene(Func<string> work)
        {
            Scene original = SceneManager.GetActiveScene();
            Scene temp = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Additive);
            SceneManager.SetActiveScene(temp);
            try
            {
                return work();
            }
            finally
            {
                if (original.IsValid())
                    SceneManager.SetActiveScene(original);
                EditorSceneManager.CloseScene(temp, true);
            }
        }

        private static Art LoadArt()
        {
            var art = new Art
            {
                Blank = Sub("Assets/Sprites/UI/PlayerMenu/9sliceborder_blank.png"),
                Outline = Sub("Assets/Sprites/UI/PlayerMenu/9sliceborder_outline.png"),
                PhotoFrame = Sub(Kit + "dossier_photo_frame.png"),
                StampFrame = Sub(Kit + "dossier_stamp_frame.png"),
                Dashed = Sub(Kit + "dossier_dashed_frame.png"),
                Pedestal = Sub("Assets/Sprites/UI/PlayerMenu/pedestal_dither.png"),
                Button = Sub("Assets/Sprites/UI/MainMenu/Buttons/gray_button_slice.png"),
                Sans = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FontDir + "PixeloidSans SDF.asset"),
                Mono = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FontDir + "PixeloidMono SDF.asset"),
                Stamp = AssetDatabase.LoadAssetAtPath<Material>(FontDir + "PixeloidSans_Stamp.mat"),
                Typed = AssetDatabase.LoadAssetAtPath<Material>(FontDir + "PixeloidMono_Typed.mat"),
            };
            var pencil = new List<Sprite>();
            for (int i = 1; i <= 6; i++)
            {
                Sprite frame = Sub(Kit + "dossier_pencil_anim/dossier_pencil_circle_anim" + i + ".png");
                if (frame != null)
                    pencil.Add(frame);
            }

            art.Pencil = pencil.ToArray();
            return art;
        }

        private static Sprite Sub(string path)
        {
            Sprite first = null;
            foreach (Object asset in AssetDatabase.LoadAllAssetsAtPath(path))
            {
                if (asset is Sprite sprite && (first == null || sprite.name.EndsWith("_0", StringComparison.Ordinal)))
                    first = sprite;
            }

            return first;
        }

        private static T FirstAsset<T>() where T : Object
        {
            string[] guids = AssetDatabase.FindAssets("t:" + typeof(T).Name);
            return guids.Length > 0 ? AssetDatabase.LoadAssetAtPath<T>(AssetDatabase.GUIDToAssetPath(guids[0])) : null;
        }

        private static T Comp<T>(Component owner) where T : Component
        {
            return owner.TryGetComponent(out T found) ? found : owner.gameObject.AddComponent<T>();
        }

        private static RectTransform Node(Transform parent, string name, List<string> added, out bool created)
        {
            Transform found = parent.Find(name);
            created = found == null;
            if (!created)
                return (RectTransform)found;
            var go = new GameObject(name, typeof(RectTransform));
            go.layer = LayerMask.NameToLayer("UI");
            go.transform.SetParent(parent, false);
            added?.Add(name);
            return (RectTransform)go.transform;
        }

        private static bool New(Transform parent, string name, List<string> added, out RectTransform rect)
        {
            rect = Node(parent, name, added, out bool created);
            return created;
        }

        /// <summary>Top-left placement inside the parent: x right, y down, in canvas units.</summary>
        private static void Place(RectTransform rect, float x, float y, float w, float h)
        {
            rect.anchorMin = rect.anchorMax = new Vector2(0f, 1f);
            rect.pivot = new Vector2(0f, 1f);
            rect.anchoredPosition = new Vector2(x, -y);
            rect.sizeDelta = new Vector2(w, h);
        }

        private static void Fill(RectTransform rect, float inset)
        {
            Fill(rect, inset, inset, inset, inset);
        }

        private static void Fill(RectTransform rect, float left, float bottom, float right, float top)
        {
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.pivot = new Vector2(0.5f, 0.5f);
            rect.offsetMin = new Vector2(left, bottom);
            rect.offsetMax = new Vector2(-right, -top);
        }

        private static Image Img(RectTransform rect, Sprite sprite, Color color, Image.Type type, float ppuMultiplier)
        {
            Image image = Comp<Image>(rect);
            image.sprite = sprite;
            image.color = color;
            image.type = sprite != null ? type : Image.Type.Simple;
            image.pixelsPerUnitMultiplier = ppuMultiplier;
            image.raycastTarget = false;
            return image;
        }

        private static TMP_Text Text(RectTransform rect, Art art, bool stamp, float size, Color color, TextAlignmentOptions align, string value)
        {
            TextMeshProUGUI text = Comp<TextMeshProUGUI>(rect);
            TMP_FontAsset font = stamp ? art.Sans : art.Mono;
            if (font != null)
                text.font = font;
            Material material = stamp ? art.Stamp : art.Typed;
            if (material != null)
                text.fontSharedMaterial = material;
            text.fontSize = size;
            text.color = color;
            text.alignment = align;
            text.fontStyle = stamp ? FontStyles.UpperCase : FontStyles.Normal;
            text.textWrappingMode = TextWrappingModes.NoWrap;
            text.raycastTarget = false;
            text.text = value;
            return text;
        }

        private static void SetRef(SerializedObject so, string field, Object value)
        {
            SerializedProperty property = so.FindProperty(field);
            if (property != null)
                property.objectReferenceValue = value;
        }

        private static void SetRefIfMissing(SerializedObject so, string field, Object value)
        {
            SerializedProperty property = so.FindProperty(field);
            if (property != null && property.objectReferenceValue == null)
                property.objectReferenceValue = value;
        }

        private static void SetArray<T>(SerializedObject so, string field, List<T> values) where T : Object
        {
            SerializedProperty property = so.FindProperty(field);
            if (property == null)
                return;
            property.arraySize = values.Count;
            for (int i = 0; i < values.Count; i++)
                property.GetArrayElementAtIndex(i).objectReferenceValue = values[i];
        }

        private static void SetSpriteArray(SerializedObject so, string field, Sprite[] sprites)
        {
            SerializedProperty property = so.FindProperty(field);
            if (property == null)
                return;
            property.arraySize = sprites.Length;
            for (int i = 0; i < sprites.Length; i++)
                property.GetArrayElementAtIndex(i).objectReferenceValue = sprites[i];
        }

        private static Color Hex(int rgb)
        {
            return new Color(((rgb >> 16) & 0xFF) / 255f, ((rgb >> 8) & 0xFF) / 255f, (rgb & 0xFF) / 255f, 1f);
        }
    }
}
#endif
