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
    /// Builds the Academy ID card prefab and puts it on the Profile tab. Add-if-missing only: a node that already
    /// exists keeps its layout, art and wording, so hand edits survive a re-run. Everything is built in a temporary
    /// scene, never in the scene open in the Editor.
    /// </summary>
    public static class AcademyIdCardAuthoring
    {
        public const string CardPrefabPath = "Assets/Prefabs/UI/PlayerMenu/AcademyIdCard.prefab";
        public const string ProfileViewPath = "Assets/Prefabs/UI/PlayerMenu/ProfileView.prefab";
        public static readonly Vector2 CardSize = new Vector2(1440f, 960f);

        private const string Kit = "Assets/Sprites/UI/Dossier/";
        private const string FontDir = "Assets/Resources/TextMesh Pro/Fonts/";

        /// <summary>PPU multipliers the dossier uses: stamp and dashed frames 2.4, photo frames 1.25.</summary>
        private const float StampFrameScale = 2.4f;
        private const float PhotoFrameScale = 1.25f;

        private static readonly Color Green = Hex(0x547E64);
        private static readonly Color Teal = Hex(0x374E4A);
        private static readonly Color Dark = Hex(0x2E222F);
        private static readonly Color Red = Hex(0xB33831);
        private static readonly Color Sage = Hex(0x92A984);
        private static readonly Color Mint = Hex(0xC7DCD0);
        private static readonly Color Paper = Hex(0xB2BA90);

        private sealed class Art
        {
            public Sprite Blank, Outline, PhotoFrame, Tape, StampFrame, Dashed, IndexCard, Rule, Star, Pedestal, Dog;
            public Sprite[] Pencil = new Sprite[0];
            public TMP_FontAsset Sans, Mono;
            public Material Stamp, Typed;
        }

        [MenuItem("Tools/Chainbound/UI/Player Menu Dev/Ensure Academy ID Card", priority = 63)]
        public static void EnsureMenu()
        {
            Debug.Log("[AcademyIdCardAuthoring] " + EnsureCardPrefab() + " | " + EnsureProfileViewStage());
        }

        [MenuItem("Tools/Chainbound/UI/Player Menu Dev/Rebuild Academy ID Card (discards edits)", priority = 64)]
        public static void RebuildMenu()
        {
            if (!EditorUtility.DisplayDialog("Rebuild Academy ID card",
                    "Regenerate " + CardPrefabPath + " from scratch? Every hand edit to the card prefab is lost.", "Rebuild", "Cancel"))
                return;
            Debug.Log("[AcademyIdCardAuthoring] " + EnsureCardPrefab(rebuild: true));
        }

        /// <summary>
        /// Creates AcademyIdCard.prefab, or adds whatever nodes it is missing. <paramref name="rebuild"/> regenerates it
        /// from scratch under the same GUID (hand edits are lost; the menu entry asks first).
        /// </summary>
        public static string EnsureCardPrefab(bool rebuild = false)
        {
            return InTempScene(() =>
            {
                Art art = LoadArt();
                bool exists = AssetDatabase.LoadAssetAtPath<GameObject>(CardPrefabPath) != null;
                bool fresh = rebuild || !exists;
                GameObject root = fresh
                    ? new GameObject("AcademyIdCard", typeof(RectTransform))
                    : PrefabUtility.LoadPrefabContents(CardPrefabPath);
                try
                {
                    var added = new List<string>();
                    if (fresh)
                    {
                        root.layer = LayerMask.NameToLayer("UI");
                        var rect = (RectTransform)root.transform;
                        rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(0.5f, 0.5f);
                        rect.sizeDelta = CardSize;
                    }

                    BuildCard(root.transform, art, added);
                    PrefabUtility.SaveAsPrefabAsset(root, CardPrefabPath);
                    return (fresh ? (exists ? "rebuilt " : "created ") : "updated ") + CardPrefabPath +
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

        // ------------------------------------------------------------------ card

        private static void BuildCard(Transform root, Art art, List<string> added)
        {
            AcademyIdCardView view = Comp<AcademyIdCardView>(root);
            var so = new SerializedObject(view);

            RectTransform front = Node(root, "Front", added, out bool newFront);
            if (newFront)
                Fill(front, 0f);
            BuildFace(front, art, added, "Chainbound Academy", "Student ID");
            BuildFront(front, art, added, so);

            RectTransform back = Node(root, "Back", added, out bool newBack);
            if (newBack)
            {
                Fill(back, 0f);
                back.gameObject.SetActive(false);
            }

            BuildFace(back, art, added, "Career Record", "Chainbound Academy");
            BuildBack(back, art, added, so);

            SetRef(so, "front", front);
            SetRef(so, "back", back);
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        /// <summary>The card stock both faces share: paper, a teal border and the header band.</summary>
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
                Fill(titleRect, 34f, 0f, 400f, 0f);
                Text(titleRect, art, true, 46f, Mint, TextAlignmentOptions.MidlineLeft, title);
            }

            if (New(band, "Tag", added, out RectTransform tagRect))
            {
                Fill(tagRect, 600f, 0f, 34f, 0f);
                Text(tagRect, art, true, 34f, Paper, TextAlignmentOptions.MidlineRight, tag);
            }
        }

        private static void BuildFront(RectTransform front, Art art, List<string> added, SerializedObject so)
        {
            if (New(front, "TypedLine", added, out RectTransform typed))
            {
                Place(typed, 44f, 142f, 1352f, 44f);
                Text(typed, art, false, 28f, Teal, TextAlignmentOptions.MidlineLeft, "No. 0000-0000    ·    Enrolled —");
            }

            SetRef(so, "typedLine", typed.GetComponent<TMP_Text>());
            BuildPhoto(front, art, added, so);

            SetRef(so, "headChip", BuildChip(front, "GearHead", 40f, 666f, art, added));
            SetRef(so, "bodyChip", BuildChip(front, "GearBody", 40f, 798f, art, added));

            if (New(front, "Name", added, out RectTransform name))
            {
                Place(name, 512f, 196f, 888f, 80f);
                TMP_Text label = Text(name, art, false, 64f, Dark, TextAlignmentOptions.MidlineLeft, "$PLAYER");
                label.overflowMode = TextOverflowModes.Ellipsis;
            }

            SetRef(so, "nameLabel", name.GetComponent<TMP_Text>());
            SetRef(so, "titleStamp", BuildStamp(front, "TitleStamp", 512f, 284f, 380f, 70f, -2f, Teal, "Freshman", art, added));
            SetRef(so, "statusStamp", BuildStamp(front, "StatusStamp", 920f, 284f, 240f, 70f, 3f, Green, "Guest", art, added));

            RectTransform stats = Node(front, "Stats", added, out bool newStats);
            if (newStats)
                Place(stats, 512f, 376f, 888f, 140f);
            SetRef(so, "capturesValue", BuildStat(stats, "Captures", 0f, "Captures", art, added));
            SetRef(so, "winsValue", BuildStat(stats, "Wins", 304f, "Wins", art, added));
            SetRef(so, "speciesValue", BuildStat(stats, "Species", 608f, "Species", art, added));
            RectTransform species = (RectTransform)stats.Find("Species");
            if (New(species, "Track", added, out RectTransform track))
            {
                Place(track, 0f, 118f, 260f, 18f);
                Img(track, null, new Color(Teal.r, Teal.g, Teal.b, 0.3f), Image.Type.Simple, 1f);
            }

            if (New(track, "Fill", added, out RectTransform fill))
            {
                fill.anchorMin = Vector2.zero;
                fill.anchorMax = new Vector2(0f, 1f);
                fill.offsetMin = fill.offsetMax = Vector2.zero;
                Img(fill, null, Green, Image.Type.Simple, 1f);
            }

            SetRef(so, "speciesFill", fill.GetComponent<Image>());
            BuildPartner(front, art, added, so);
            BuildAchievements(front, art, added, so);

            if (New(front, "FinePrint", added, out RectTransform fine))
            {
                Place(fine, 512f, 884f, 888f, 40f);
                Text(fine, art, false, 20f, new Color(Teal.r, Teal.g, Teal.b, 0.6f), TextAlignmentOptions.MidlineRight,
                    "Property of Chainbound Academy · if found, return to the Registrar");
            }

            // The equip highlight's stamp and ring; code moves them onto the chip they mark.
            DossierStamp newStamp = BuildStamp(front, "NewStamp", 0f, 0f, 120f, 56f, -8f, Red, "New", art, added);
            if (newStamp != null && added.Contains("NewStamp"))
                newStamp.gameObject.SetActive(false);
            SetRef(so, "newStamp", newStamp);
            if (New(front, "NewRing", added, out RectTransform ring))
            {
                Place(ring, 0f, 0f, 200f, 100f);
                Image image = Img(ring, art.Pencil.Length > 0 ? art.Pencil[art.Pencil.Length - 1] : null, Color.white, Image.Type.Simple, 1f);
                image.enabled = false;
                DossierPencilMark mark = ring.gameObject.AddComponent<DossierPencilMark>();
                var markSo = new SerializedObject(mark);
                SerializedProperty frames = markSo.FindProperty("frames");
                frames.arraySize = art.Pencil.Length;
                for (int i = 0; i < art.Pencil.Length; i++)
                    frames.GetArrayElementAtIndex(i).objectReferenceValue = art.Pencil[i];
                markSo.ApplyModifiedPropertiesWithoutUndo();
            }

            SetRef(so, "newRing", ring.GetComponent<DossierPencilMark>());
        }

        private static void BuildPhoto(RectTransform front, Art art, List<string> added, SerializedObject so)
        {
            if (New(front, "Photo", added, out RectTransform photo))
            {
                Place(photo, 40f, 214f, 432f, 440f);
                Img(photo, art.PhotoFrame, Color.white, Image.Type.Sliced, PhotoFrameScale);
            }

            if (New(photo, "Stage", added, out RectTransform stage))
            {
                Fill(stage, 24f);
                Img(stage, null, Mint, Image.Type.Simple, 1f);
            }

            if (New(photo, "Player", added, out RectTransform player))
            {
                player.anchorMin = player.anchorMax = new Vector2(0.5f, 0f);
                player.pivot = new Vector2(0.5f, 0f);
                player.anchoredPosition = new Vector2(0f, 28f);
                player.sizeDelta = new Vector2(384f, 384f);
                Image body = Img(player, art.Dog, Color.white, Image.Type.Simple, 1f);
                body.preserveAspect = true;
                ProfilePortraitTurntable turntable = player.gameObject.AddComponent<ProfilePortraitTurntable>();
                turntable.SetBody(body, null, null);
                CopyTurntableSequences(turntable);
                var turnSo = new SerializedObject(turntable);
                turnSo.FindProperty("photoMode").boolValue = true;
                turnSo.ApplyModifiedPropertiesWithoutUndo();
            }

            SetRef(so, "playerPhoto", player.GetComponent<ProfilePortraitTurntable>());
            if (New(photo, "TapeLeft", added, out RectTransform tapeLeft))
                Tape(tapeLeft, art, 40f, 22f, 20f);
            if (New(photo, "TapeRight", added, out RectTransform tapeRight))
                Tape(tapeRight, art, 392f, 22f, -20f);
        }

        private static void Tape(RectTransform tape, Art art, float x, float y, float angle)
        {
            tape.anchorMin = tape.anchorMax = new Vector2(0f, 1f);
            tape.pivot = new Vector2(0.5f, 0.5f);
            tape.anchoredPosition = new Vector2(x, -y);
            tape.localEulerAngles = new Vector3(0f, 0f, angle);
            Image image = Img(tape, art.Tape, new Color(1f, 1f, 1f, 0.85f), Image.Type.Simple, 1f);
            image.SetNativeSize();
        }

        private static ProfileGearChipView BuildChip(RectTransform front, string name, float x, float y, Art art, List<string> added)
        {
            if (New(front, name, added, out RectTransform chip))
                Place(chip, x, y, 432f, 124f);
            if (New(chip, "Filled", added, out RectTransform filled))
            {
                Fill(filled, 0f, 0f, 0f, 30f);
                Img(filled, art.StampFrame, Teal, Image.Type.Sliced, StampFrameScale);
            }

            if (New(chip, "Empty", added, out RectTransform empty))
            {
                Fill(empty, 0f, 0f, 0f, 30f);
                Img(empty, art.Dashed, new Color(Teal.r, Teal.g, Teal.b, 0.6f), Image.Type.Tiled, StampFrameScale).enabled = false;
            }

            if (New(chip, "Slot", added, out RectTransform slot))
            {
                Place(slot, 2f, 0f, GearCaptionWidth, 28f);
                Text(slot, art, true, 22f, Green, TextAlignmentOptions.MidlineLeft, "Head");
            }

            if (New(chip, "Icon", added, out RectTransform icon))
            {
                Place(icon, 16f, 48f, 60f, 60f);
                Img(icon, null, Color.white, Image.Type.Simple, 1f).preserveAspect = true;
            }

            if (New(chip, "ItemName", added, out RectTransform itemName))
            {
                Place(itemName, 90f, 44f, 326f, 34f);
                Text(itemName, art, false, 26f, Dark, TextAlignmentOptions.MidlineLeft, ProfileGearChip.NothingOnFile)
                    .overflowMode = TextOverflowModes.Ellipsis;
            }

            if (New(chip, "Detail", added, out RectTransform detail))
            {
                Place(detail, 90f, 80f, 326f, 28f);
                Text(detail, art, false, 20f, Teal, TextAlignmentOptions.MidlineLeft, "")
                    .overflowMode = TextOverflowModes.Ellipsis;
            }

            ApplyGearChipFit(itemName.GetComponent<TMP_Text>(), detail.GetComponent<TMP_Text>());

            ProfileGearChipView view = Comp<ProfileGearChipView>(chip);
            var so = new SerializedObject(view);
            SetRef(so, "slotLabel", slot.GetComponent<TMP_Text>());
            SetRef(so, "icon", icon.GetComponent<Image>());
            SetRef(so, "nameLabel", itemName.GetComponent<TMP_Text>());
            SetRef(so, "detailLabel", detail.GetComponent<TMP_Text>());
            SetRef(so, "filledFrame", filled.GetComponent<Image>());
            SetRef(so, "emptyFrame", empty.GetComponent<Image>());
            so.ApplyModifiedPropertiesWithoutUndo();
            return view;
        }

        private static DossierStamp BuildStamp(RectTransform parent, string name, float x, float y, float w, float h,
            float angle, Color ink, string wording, Art art, List<string> added)
        {
            if (New(parent, name, added, out RectTransform stamp))
            {
                Place(stamp, x, y, w, h);
                stamp.localEulerAngles = new Vector3(0f, 0f, angle);
            }

            if (New(stamp, "Frame", added, out RectTransform frame))
            {
                Fill(frame, 0f);
                Img(frame, art.StampFrame, ink, Image.Type.Sliced, StampFrameScale);
            }

            if (New(stamp, "Label", added, out RectTransform label))
            {
                Fill(label, 16f, 0f, 16f, 0f);
                Text(label, art, true, Mathf.Clamp(h * 0.4f, 18f, 28f), ink, TextAlignmentOptions.Center, wording);
            }

            DossierStamp view = Comp<DossierStamp>(stamp);
            var so = new SerializedObject(view);
            SetRef(so, "frame", frame.GetComponent<Image>());
            SetRef(so, "label", label.GetComponent<TMP_Text>());
            so.ApplyModifiedPropertiesWithoutUndo();
            return view;
        }

        private static TMP_Text BuildStat(RectTransform stats, string name, float x, string caption, Art art, List<string> added)
        {
            if (New(stats, name, added, out RectTransform block))
                Place(block, x, 0f, 280f, 140f);
            if (New(block, "Caption", added, out RectTransform captionRect))
            {
                Place(captionRect, 0f, 0f, 280f, 30f);
                Text(captionRect, art, true, 22f, Green, TextAlignmentOptions.MidlineLeft, caption);
            }

            if (New(block, "Value", added, out RectTransform value))
            {
                Place(value, 0f, 32f, 280f, 80f);
                Text(value, art, true, 64f, Dark, TextAlignmentOptions.MidlineLeft, "0");
            }

            return value.GetComponent<TMP_Text>();
        }

        private static void BuildPartner(RectTransform front, Art art, List<string> added, SerializedObject so)
        {
            if (New(front, "Partner", added, out RectTransform partner))
                Place(partner, 512f, 536f, 420f, 250f);
            if (New(partner, "Caption", added, out RectTransform caption))
            {
                Place(caption, 0f, 0f, 420f, 30f);
                Text(caption, art, true, 22f, Green, TextAlignmentOptions.MidlineLeft, "Partner");
            }

            if (New(partner, "Photo", added, out RectTransform photo))
            {
                Place(photo, 0f, 36f, 206f, 206f);
                Img(photo, art.PhotoFrame, Color.white, Image.Type.Sliced, PhotoFrameScale);
            }

            if (New(photo, "Stage", added, out RectTransform stage))
            {
                Fill(stage, 24f);
                Img(stage, null, Sage, Image.Type.Simple, 1f);
            }

            if (New(photo, "Pedestal", added, out RectTransform pedestal))
            {
                pedestal.anchorMin = pedestal.anchorMax = new Vector2(0.5f, 0f);
                pedestal.pivot = new Vector2(0.5f, 0f);
                pedestal.anchoredPosition = new Vector2(0f, 26f);
                pedestal.sizeDelta = new Vector2(136f, 34f);
                Img(pedestal, art.Pedestal, Teal, Image.Type.Simple, 1f);
            }

            if (New(photo, "Portrait", added, out RectTransform portrait))
            {
                portrait.anchorMin = portrait.anchorMax = new Vector2(0.5f, 0f);
                portrait.pivot = new Vector2(0.5f, 0f);
                portrait.anchoredPosition = new Vector2(0f, 28f);
                portrait.sizeDelta = new Vector2(150f, 150f);
                Image image = Img(portrait, null, Color.white, Image.Type.Simple, 1f);
                image.preserveAspect = true;
                DossierPortrait view = portrait.gameObject.AddComponent<DossierPortrait>();
                var viewSo = new SerializedObject(view);
                SetRef(viewSo, "image", image);
                viewSo.ApplyModifiedPropertiesWithoutUndo();
            }

            if (New(partner, "PartnerName", added, out RectTransform name))
            {
                Place(name, 222f, 52f, 198f, 40f);
                TMP_Text partnerLabel = Text(name, art, false, 28f, Dark, TextAlignmentOptions.MidlineLeft, "");
                partnerLabel.overflowMode = TextOverflowModes.Ellipsis;
                ApplyPartnerNameFit(partnerLabel);
            }

            if (New(partner, "Species", added, out RectTransform species))
            {
                Place(species, 222f, 92f, 198f, 30f);
                Text(species, art, false, 20f, Teal, TextAlignmentOptions.MidlineLeft, "").overflowMode = TextOverflowModes.Ellipsis;
            }

            var stars = new List<Image>();
            for (int i = 0; i < 5; i++)
            {
                if (New(partner, "Star" + (i + 1), added, out RectTransform star))
                {
                    Place(star, 222f + i * 36f, 134f, 32f, 32f);
                    Img(star, art.Star, Dark, Image.Type.Simple, 1f).preserveAspect = true;
                }

                stars.Add(star.GetComponent<Image>());
            }

            if (New(partner, "Empty", added, out RectTransform empty))
            {
                Place(empty, 222f, 52f, 198f, 120f);
                TMP_Text text = Text(empty, art, false, 22f, Teal, TextAlignmentOptions.TopLeft, "No partner on file yet.");
                text.textWrappingMode = TextWrappingModes.Normal;
                empty.gameObject.SetActive(false);
            }

            SetRef(so, "partnerStage", stage.GetComponent<Image>());
            SetRef(so, "partnerPedestal", pedestal.GetComponent<Image>());
            SetRef(so, "partnerPortrait", portrait.GetComponent<DossierPortrait>());
            SetRef(so, "partnerName", name.GetComponent<TMP_Text>());
            SetRef(so, "partnerSpecies", species.GetComponent<TMP_Text>());
            SetRef(so, "partnerEmpty", empty.GetComponent<TMP_Text>());
            SetArray(so, "partnerStars", stars);
        }

        private static void BuildAchievements(RectTransform front, Art art, List<string> added, SerializedObject so)
        {
            if (New(front, "Achievements", added, out RectTransform strip))
                Place(strip, 952f, 536f, 448f, 250f);
            if (New(strip, "Caption", added, out RectTransform caption))
            {
                Place(caption, 0f, 0f, 300f, 30f);
                Text(caption, art, true, 22f, Green, TextAlignmentOptions.MidlineLeft, "Achievements");
            }

            if (New(strip, "Count", added, out RectTransform count))
            {
                Place(count, 300f, 0f, 140f, 30f);
                Text(count, art, true, 22f, Teal, TextAlignmentOptions.MidlineRight, "0/8");
            }

            var cells = new List<ProfileAchievementStampView>();
            float[] tilt = { -4f, 3f, -2f, 5f, 2f, -5f, 4f, -3f };
            for (int i = 0; i < 8; i++)
            {
                string cellName = "Stamp" + (i + 1);
                if (New(strip, cellName, added, out RectTransform cell))
                {
                    Place(cell, (i % 4) * 112f, 40f + (i / 4) * 106f, 104f, 98f);
                    cell.localEulerAngles = new Vector3(0f, 0f, tilt[i]);
                }

                if (New(cell, "Ink", added, out RectTransform ink))
                {
                    Fill(ink, 0f);
                    Img(ink, art.StampFrame, Red, Image.Type.Sliced, StampFrameScale);
                }

                if (New(cell, "Label", added, out RectTransform label))
                {
                    Fill(label, 12f, 10f, 12f, 10f);
                    TMP_Text text = Text(label, art, true, 16f, Red, TextAlignmentOptions.Center, "");
                    text.textWrappingMode = TextWrappingModes.Normal;
                    text.enableAutoSizing = true;
                    text.fontSizeMin = 10f;
                    text.fontSizeMax = 16f;
                }

                if (New(cell, "Dashed", added, out RectTransform dashed))
                {
                    Fill(dashed, 0f);
                    Img(dashed, art.Dashed, new Color(Teal.r, Teal.g, Teal.b, 0.55f), Image.Type.Tiled, StampFrameScale);
                }

                if (New(cell, "Unknown", added, out RectTransform unknown))
                {
                    Fill(unknown, 0f);
                    Text(unknown, art, true, 44f, new Color(Teal.r, Teal.g, Teal.b, 0.55f), TextAlignmentOptions.Center, "?");
                }

                ProfileAchievementStampView view = Comp<ProfileAchievementStampView>(cell);
                var cellSo = new SerializedObject(view);
                SetRef(cellSo, "inkFrame", ink.GetComponent<Image>());
                SetRef(cellSo, "label", label.GetComponent<TMP_Text>());
                SetRef(cellSo, "dashedFrame", dashed.GetComponent<Image>());
                SetRef(cellSo, "questionMark", unknown.GetComponent<TMP_Text>());
                cellSo.ApplyModifiedPropertiesWithoutUndo();
                cells.Add(view);
            }

            SetRef(so, "achievementCount", count.GetComponent<TMP_Text>());
            SetArray(so, "achievementStamps", cells);
        }

        private static void BuildBack(RectTransform back, Art art, List<string> added, SerializedObject so)
        {
            if (New(back, "TypedLine", added, out RectTransform typed))
            {
                Place(typed, 44f, 142f, 1352f, 44f);
                Text(typed, art, false, 28f, Teal, TextAlignmentOptions.MidlineLeft, "$PLAYER    ·    No. 0000-0000");
            }

            SetRef(so, "backTypedLine", typed.GetComponent<TMP_Text>());
            RectTransform career = Node(back, "Career", added, out bool newCareer);
            if (newCareer)
                Place(career, 44f, 200f, 620f, 660f);
            var labels = new List<TMP_Text>();
            var values = new List<TMP_Text>();
            for (int i = 0; i < ProfileCardFormatter.CareerLabels.Length; i++)
            {
                string rowName = "Row" + (i + 1).ToString("00");
                if (New(career, rowName, added, out RectTransform row))
                    Place(row, 0f, i * 58f, 620f, 54f);
                if (New(row, "Rule", added, out RectTransform rule))
                {
                    rule.anchorMin = new Vector2(0f, 0f);
                    rule.anchorMax = new Vector2(1f, 0f);
                    rule.pivot = new Vector2(0.5f, 0f);
                    rule.offsetMin = new Vector2(0f, 4f);
                    rule.offsetMax = new Vector2(0f, 10f);
                    Img(rule, art.Rule, new Color(Teal.r, Teal.g, Teal.b, 0.7f), Image.Type.Tiled, 1f);
                }

                if (New(row, "Label", added, out RectTransform label))
                {
                    Fill(label, 0f, 10f, 200f, 0f);
                    Text(label, art, false, 26f, Teal, TextAlignmentOptions.MidlineLeft, ProfileCardFormatter.CareerLabels[i]);
                }

                if (New(row, "Value", added, out RectTransform value))
                {
                    Fill(value, 420f, 10f, 0f, 0f);
                    Text(value, art, false, 28f, Dark, TextAlignmentOptions.MidlineRight, "0");
                }

                labels.Add(label.GetComponent<TMP_Text>());
                values.Add(value.GetComponent<TMP_Text>());
            }

            if (New(back, "CaptureCard", added, out RectTransform card))
            {
                Place(card, 712f, 200f, 684f, 330f);
                Img(card, art.IndexCard, Color.white, Image.Type.Sliced, 1f);
            }

            if (New(card, "Caption", added, out RectTransform caption))
            {
                Place(caption, 28f, 46f, 628f, 34f);
                Text(caption, art, true, 26f, Green, TextAlignmentOptions.MidlineLeft, "Capture Record");
            }

            if (New(card, "Lines", added, out RectTransform lines))
            {
                Place(lines, 28f, 88f, 628f, 220f);
                TMP_Text text = Text(lines, art, false, 22f, Teal, TextAlignmentOptions.TopLeft, "");
                text.textWrappingMode = TextWrappingModes.Normal;
                text.lineSpacing = 14f;
            }

            if (New(back, "AchievementsCaption", added, out RectTransform achievementsCaption))
            {
                Place(achievementsCaption, 712f, 552f, 684f, 30f);
                Text(achievementsCaption, art, true, 22f, Green, TextAlignmentOptions.MidlineLeft, "Achievements on file");
            }

            if (New(back, "AchievementList", added, out RectTransform list))
            {
                Place(list, 712f, 590f, 684f, 270f);
                TMP_Text text = Text(list, art, false, 22f, Teal, TextAlignmentOptions.TopLeft, "");
                text.textWrappingMode = TextWrappingModes.Normal;
                text.lineSpacing = 10f;
            }

            if (New(back, "FinePrint", added, out RectTransform fine))
            {
                Place(fine, 44f, 884f, 1352f, 40f);
                Text(fine, art, false, 20f, new Color(Teal.r, Teal.g, Teal.b, 0.6f), TextAlignmentOptions.MidlineRight,
                    "Counts are lifetime totals, kept by the Registrar.");
            }

            SetArray(so, "careerLabels", labels);
            SetArray(so, "careerValues", values);
            SetRef(so, "captureRecordLabel", lines.GetComponent<TMP_Text>());
            SetRef(so, "achievementListLabel", list.GetComponent<TMP_Text>());
        }

        /// <summary>The ID card photo uses the Profile's own dog frames, copied from the old portrait stage.</summary>
        private static void CopyTurntableSequences(ProfilePortraitTurntable target)
        {
            var view = AssetDatabase.LoadAssetAtPath<GameObject>(ProfileViewPath);
            ProfilePortraitTurntable source = null;
            if (view != null)
            {
                foreach (ProfilePortraitTurntable candidate in view.GetComponentsInChildren<ProfilePortraitTurntable>(true))
                    if (candidate.GetComponentInParent<AcademyIdCardView>(true) == null)
                        source = candidate;
            }

            if (source == null)
                return;
            var from = new SerializedObject(source);
            var to = new SerializedObject(target);
            foreach (string field in new[] { "upSprites", "rightSprites", "downSprites", "leftSprites", "idleFramesPerSecond" })
                to.CopyFromSerializedProperty(from.FindProperty(field));
            to.ApplyModifiedPropertiesWithoutUndo();
        }

        // ------------------------------------------------------------------ Profile tab

        /// <summary>
        /// Puts the card on ProfileView (an IdCardStage in the unified-dossier centre slot, with the focus line, TURN OVER
        /// and SHARE below the card) and turns the old three-panel sheet off. Nothing is deleted.
        /// </summary>
        public static string EnsureProfileViewStage()
        {
            return InTempScene(() =>
            {
                Art art = LoadArt();
                GameObject cardPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(CardPrefabPath);
                if (cardPrefab == null)
                    return "build the card first";
                GameObject root = PrefabUtility.LoadPrefabContents(ProfileViewPath);
                try
                {
                    var added = new List<string>();
                    ProfileMenuScreen screen = root.GetComponent<ProfileMenuScreen>();
                    RectTransform stage = Node(root.transform, "IdCardStage", added, out bool newStage);
                    if (newStage)
                    {
                        // PrimaryCenter, starting below the controller HUD's top-centre notch (its two menu buttons hang
                        // down to 0.889 across x 0.397-0.603), so the card's header never runs under it.
                        stage.anchorMin = new Vector2(0.206f, 0.014f);
                        stage.anchorMax = new Vector2(0.794f, 0.889f);
                        stage.offsetMin = stage.offsetMax = Vector2.zero;
                    }

                    // The mount holds the fit-to-slot scale (set by the screen); the card's own scale is the flip's.
                    if (New(stage, "CardMount", added, out RectTransform mount))
                    {
                        mount.anchorMin = mount.anchorMax = new Vector2(0.5f, 1f);
                        mount.pivot = new Vector2(0.5f, 1f);
                        mount.anchoredPosition = new Vector2(0f, -14f);
                        mount.sizeDelta = CardSize;
                    }

                    Transform cardTransform = mount.Find("AcademyIdCard");
                    if (cardTransform == null)
                    {
                        var card = (GameObject)PrefabUtility.InstantiatePrefab(cardPrefab, mount);
                        card.name = "AcademyIdCard";
                        var rect = (RectTransform)card.transform;
                        rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(0.5f, 0.5f);
                        rect.anchoredPosition = Vector2.zero;
                        cardTransform = card.transform;
                        added.Add("AcademyIdCard");
                    }

                    if (New(stage, "Controls", added, out RectTransform controls))
                    {
                        controls.anchorMin = new Vector2(0f, 0f);
                        controls.anchorMax = new Vector2(1f, 0f);
                        controls.pivot = new Vector2(0.5f, 0f);
                        controls.offsetMin = new Vector2(30f, 12f);
                        controls.offsetMax = new Vector2(-30f, 110f);
                    }

                    if (New(controls, "FocusLine", added, out RectTransform focus))
                    {
                        Fill(focus, 0f, 0f, 640f, 0f);
                        TMP_Text text = Text(focus, art, false, 26f, Mint, TextAlignmentOptions.MidlineLeft, "");
                        text.textWrappingMode = TextWrappingModes.Normal;
                    }

                    Button turn = ControlButton(controls, "TurnOverButton", -320f, "Turn over", art, added);
                    Button share = ControlButton(controls, "ShareButton", 0f, "Share  [A]", art, added);

                    Transform oldSheet = root.transform.Find("ProfileSheet");
                    bool retired = oldSheet != null && oldSheet.gameObject.activeSelf;
                    if (retired)
                        oldSheet.gameObject.SetActive(false);

                    const string titlePath = "Assets/Data/UI/ProfileTitleCatalog.asset";
                    if (AssetDatabase.LoadAssetAtPath<ProfileTitleCatalogSO>(titlePath) == null)
                    {
                        AssetDatabase.CreateAsset(ScriptableObject.CreateInstance<ProfileTitleCatalogSO>(), titlePath);
                        added.Add("ProfileTitleCatalog.asset");
                    }

                    if (screen != null)
                    {
                        var so = new SerializedObject(screen);
                        SetRef(so, "idCard", cardTransform.GetComponent<AcademyIdCardView>());
                        SetRef(so, "cardMount", mount);
                        SetRef(so, "turnOverButton", turn);
                        SetRef(so, "shareButton", share);
                        SetRef(so, "focusLine", focus.GetComponent<TMP_Text>());
                        SetRefIfMissing(so, "titleCatalog", AssetDatabase.LoadAssetAtPath<ProfileTitleCatalogSO>(titlePath));
                        SetRefIfMissing(so, "equipmentPresentation", AssetDatabase.LoadAssetAtPath<EquipmentPresentationCatalogSO>("Assets/Data/UI/EquipmentPresentationCatalog.asset"));
                        SetRefIfMissing(so, "itemPresentation", AssetDatabase.LoadAssetAtPath<InventoryItemPresentationCatalogSO>("Assets/Data/UI/InventoryItemPresentationCatalog.asset"));
                        SetRefIfMissing(so, "typeChrome", FirstAsset<SignalJam.UI.MenuNavigation.PartyTab.ChainlingPartyTypeChromePaletteSO>());
                        SetRefIfMissing(so, "visualDatabase", FirstAsset<Chainbound.Combat.CombatVisualDatabaseSO>());
                        SetRefIfMissing(so, "speciesDatabase", FirstAsset<Chainbound.Combat.SpeciesDatabaseSO>());
                        so.ApplyModifiedPropertiesWithoutUndo();
                    }

                    PrefabUtility.SaveAsPrefabAsset(root, ProfileViewPath);
                    return "ProfileView: " + (added.Count > 0 ? "added " + string.Join(", ", added) : "nothing missing") +
                           (retired ? "; old ProfileSheet turned off" : "");
                }
                finally
                {
                    PrefabUtility.UnloadPrefabContents(root);
                }
            });
        }

        private static Button ControlButton(RectTransform controls, string name, float x, string wording, Art art, List<string> added)
        {
            if (New(controls, name, added, out RectTransform rect))
            {
                rect.anchorMin = rect.anchorMax = new Vector2(1f, 0.5f);
                rect.pivot = new Vector2(1f, 0.5f);
                rect.anchoredPosition = new Vector2(x, 0f);
                rect.sizeDelta = new Vector2(300f, 92f);
                Img(rect, AssetDatabase.LoadAssetAtPath<Sprite>("Assets/Sprites/UI/MainMenu/Buttons/gray_button_slice.png"),
                    new Color(1f, 1f, 1f, 0.94f), Image.Type.Sliced, 0.2f).raycastTarget = true;
                Button button = rect.gameObject.AddComponent<Button>();
                button.navigation = new Navigation { mode = Navigation.Mode.None };
                ColorBlock colors = ColorBlock.defaultColorBlock;
                colors.pressedColor = new Color(0.78f, 0.78f, 0.78f, 1f);
                button.colors = colors;
            }

            if (New(rect, "Label", added, out RectTransform label))
            {
                Fill(label, 10f, 6f, 10f, 6f);
                TMP_Text text = Text(label, art, true, 32f, Dark, TextAlignmentOptions.Center, wording);
                text.fontStyle = FontStyles.Bold | FontStyles.UpperCase;
            }

            return rect.GetComponent<Button>();
        }

        // ------------------------------------------------------------------ helpers

        private static Art LoadArt()
        {
            var art = new Art
            {
                Blank = Sub("Assets/Sprites/UI/PlayerMenu/9sliceborder_blank.png"),
                Outline = Sub("Assets/Sprites/UI/PlayerMenu/9sliceborder_outline.png"),
                PhotoFrame = Sub(Kit + "dossier_photo_frame.png"),
                Tape = Sub(Kit + "dossier_tape_short.png"),
                StampFrame = Sub(Kit + "dossier_stamp_frame.png"),
                Dashed = Sub(Kit + "dossier_dashed_frame.png"),
                IndexCard = Sub(Kit + "dossier_index_card.png"),
                Rule = Sub(Kit + "dossier_rule_dotted.png"),
                Star = Sub("Assets/Sprites/UI/StarSystem/smol_stars/smol_star.png"),
                Pedestal = Sub("Assets/Sprites/UI/PlayerMenu/pedestal_dither.png"),
                Dog = Sub("Assets/Sprites/player/BONKY_D1.png"),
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
                if (asset is Sprite sprite)
                {
                    if (first == null || sprite.name.EndsWith("_0", StringComparison.Ordinal))
                        first = sprite;
                }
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
            image.type = sprite != null ? type : type == Image.Type.Filled ? Image.Type.Filled : Image.Type.Simple;
            image.pixelsPerUnitMultiplier = ppuMultiplier;
            image.raycastTarget = false;
            return image;
        }

        /// <summary>
        /// Partner nicknames run to 12 characters (ChainlingDisplayNameRules.MaximumLength), about two more than fit at
        /// 28: the label shrinks to 22 before the ellipsis takes over.
        /// </summary>
        public static void ApplyPartnerNameFit(TMP_Text label)
        {
            label.enableAutoSizing = true;
            label.fontSizeMax = 28f;
            label.fontSizeMin = 22f;
        }

        /// <summary>
        /// The gear caption carries the slot and rarity ("Body · Legendary"), short of the corner the NEW stamp lands on.
        /// </summary>
        public const float GearCaptionWidth = 330f;

        /// <summary>
        /// Six of the twenty wearables run past the 17 characters that fit at 26 (the longest, Salvager's High-Collar Coat,
        /// is 27), and effects such as "Daily RAM capacity +10 RAM" outrun the line at 20: both shrink before the ellipsis
        /// takes over.
        /// </summary>
        public static void ApplyGearChipFit(TMP_Text name, TMP_Text effect)
        {
            name.enableAutoSizing = true;
            name.fontSizeMax = 26f;
            name.fontSizeMin = 18f;
            effect.enableAutoSizing = true;
            effect.fontSizeMax = 20f;
            effect.fontSizeMin = 16f;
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

        private static Color Hex(int rgb)
        {
            return new Color(((rgb >> 16) & 0xFF) / 255f, ((rgb >> 8) & 0xFF) / 255f, (rgb & 0xFF) / 255f, 1f);
        }
    }
}
#endif
