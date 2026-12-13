#if UNITY_EDITOR
using System.Linq;
using Chainbound.Combat;
using SignalJam.UI.MenuNavigation.PartyTab;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;
using Object = UnityEngine.Object;

namespace SignalJam.UI.MenuNavigation.Editor
{
    /// <summary>
    /// Authors the four player-facing Chainling dossier pages (SUMMARY, MOVES, LEARN, STYLE) into
    /// ChainlingDetailView.prefab as plain GameObjects, so every element stays hand-editable in the prefab afterwards.
    /// The look is a recovered academy field file: typed headers and form names, double rules, punch holes, tape,
    /// paperclips, index cards, a sticky note, rubber stamps and red pencil, all from Assets/Sprites/UI/Dossier.
    /// The index sheet and the GROWTH page content are left as they are (GROWTH only gets the same punch holes).
    /// Re-running replaces the four pages' children, so hand edits to them are lost; the menu item asks first.
    /// </summary>
    public static class ChainlingDossierPagesAuthoring
    {
        public const string DetailPrefabPath = "Assets/Prefabs/UI/PlayerMenu/ChainlingDetailView.prefab";

        private const string KitDir = "Assets/Sprites/UI/Dossier/";
        private const string FontDir = "Assets/Resources/TextMesh Pro/Fonts/";
        private const float ArtPixel = 6f;
        private const float HeaderHeight = 88f;
        private const float BodyTop = 100f;
        private const float LeftColumnMax = 0.335f;
        private const float RightColumnMin = 0.365f;

        private static readonly Vector4 ContentInset = new Vector4(100f, 240f, 100f, 120f);
        private static readonly Color InkGreen = Hex(0x547E64);
        private static readonly Color InkTeal = Hex(0x374E4A);
        private static readonly Color InkDark = Hex(0x2E222F);
        private static readonly Color InkRed = Hex(0xB33831);
        private static readonly Color InkPlum = Hex(0x625565);
        private static readonly Color InkBlue = Hex(0x4D65B4);
        private static readonly Color Sage = Hex(0x92A984);
        private static readonly Color Mint = Hex(0xC7DCD0);
        private static readonly Color BarTrack = Hex(0x474F38);
        private static readonly Color BarFill = Hex(0xFAF061);
        private static readonly Color FocusInk = new Color(1f, 0.52f, 0.22f, 0.98f);

        private sealed class Kit
        {
            public TMP_FontAsset sans;
            public TMP_FontAsset mono;
            public Material stampInk;
            public Material typedInk;
            public Sprite tapeShort;
            public Sprite tapeLong;
            public Sprite paperclip;
            public Sprite punchHole;
            public Sprite stampFrame;
            public Sprite coffeeRing;
            public Sprite photoCorner;
            public Sprite pencilCircle;
            /// <summary>The report card's pencil circle drawn in, stroke by stroke; the last frame is the finished circle.</summary>
            public Sprite[] pencilCircleFrames;
            public Sprite indexCard;
            public Sprite stickyNote;
            public Sprite photoFrame;
            public Sprite dashedFrame;
            public Sprite padlock;
            public Sprite chevronLeft;
            public Sprite chevronRight;
            public Sprite vignette;
            public Sprite ruleDotted;
            public Sprite staple;
            public Sprite row;
            public Sprite outline;
            public Sprite bar;
            public Sprite barOutline;
            public Sprite pedestal;
            public Sprite orangeButton;
            public Sprite grayButton;
            public TypeIconPaletteSO typeIcons;
            public PartyTabMoveRarityPaletteSO rarity;
            public ChainlingPartyTypeChromePaletteSO typeChrome;
            public ChainlingProgressionRewardTablesSO rewardTables;
            public ChainlingProgressionEventCatalogSO eventCatalog;
            public SpeciesDatabaseSO species;
            public MoveDatabaseSO moves;
            public CombatVisualDatabaseSO visuals;
            public ChainlingVisualIdentityDatabaseSO identities;
            public SupabaseConfigSO supabase;

            public static Kit Load()
            {
                return new Kit
                {
                    sans = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FontDir + "PixeloidSans SDF.asset"),
                    mono = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FontDir + "PixeloidMono SDF.asset"),
                    stampInk = AssetDatabase.LoadAssetAtPath<Material>(FontDir + "PixeloidSans_Stamp.mat"),
                    typedInk = AssetDatabase.LoadAssetAtPath<Material>(FontDir + "PixeloidMono_Typed.mat"),
                    tapeShort = SpriteAt(KitDir + "dossier_tape_short.png"),
                    tapeLong = SpriteAt(KitDir + "dossier_tape_long.png"),
                    paperclip = SpriteAt(KitDir + "dossier_paperclip.png"),
                    punchHole = SpriteAt(KitDir + "dossier_punch_hole.png"),
                    stampFrame = SpriteAt(KitDir + "dossier_stamp_frame.png"),
                    coffeeRing = SpriteAt(KitDir + "dossier_coffee_ring.png"),
                    photoCorner = SpriteAt(KitDir + "dossier_photo_corner.png"),
                    pencilCircle = SpriteAt(KitDir + "dossier_pencil_circle.png"),
                    pencilCircleFrames = FramesIn(KitDir + "dossier_pencil_anim"),
                    indexCard = SpriteAt(KitDir + "dossier_index_card.png"),
                    stickyNote = SpriteAt(KitDir + "dossier_sticky_note.png"),
                    photoFrame = SpriteAt(KitDir + "dossier_photo_frame.png"),
                    dashedFrame = SpriteAt(KitDir + "dossier_dashed_frame.png"),
                    padlock = SpriteAt(KitDir + "dossier_padlock.png"),
                    chevronLeft = SpriteAt(KitDir + "dossier_chevron_left.png"),
                    chevronRight = SpriteAt(KitDir + "dossier_chevron_right.png"),
                    vignette = SpriteAt(KitDir + "dossier_photo_vignette.png"),
                    ruleDotted = SpriteAt(KitDir + "dossier_rule_dotted.png"),
                    staple = SpriteAt(KitDir + "dossier_staple.png"),
                    row = SpriteAt("Assets/Sprites/UI/PlayerMenu/9sliceborder_blank.png"),
                    outline = SpriteAt("Assets/Sprites/UI/PlayerMenu/9sliceborder_outline.png"),
                    bar = SpriteAt("Assets/Sprites/UI/PlayerMenu/bar_sliced.png"),
                    barOutline = SpriteAt("Assets/Sprites/UI/PlayerMenu/bar_sliced_outline2.png"),
                    pedestal = SpriteAt("Assets/Sprites/UI/PlayerMenu/pedestal_dither.png"),
                    orangeButton = SpriteAt("Assets/Sprites/UI/MainMenu/Buttons/orange_button_slice.png"),
                    grayButton = SpriteAt("Assets/Sprites/UI/MainMenu/Buttons/gray_button_slice.png"),
                    typeIcons = AssetDatabase.LoadAssetAtPath<TypeIconPaletteSO>("Assets/Data/Combat/Type/Icons/Type_Icons.asset"),
                    rarity = AssetDatabase.LoadAssetAtPath<PartyTabMoveRarityPaletteSO>("Assets/Data/UI/PartyTabMoveRarityPalette.asset"),
                    typeChrome = AssetDatabase.LoadAssetAtPath<ChainlingPartyTypeChromePaletteSO>("Assets/Data/UI/PartyTab/ChainlingPartyTypeChromePalette.asset"),
                    rewardTables = AssetDatabase.LoadAssetAtPath<ChainlingProgressionRewardTablesSO>("Assets/Data/Combat/ChainlingProgressionRewardTables.asset"),
                    eventCatalog = AssetDatabase.LoadAssetAtPath<ChainlingProgressionEventCatalogSO>("Assets/Data/Combat/ProgressionEvents/ChainlingProgressionEventCatalog.asset"),
                    species = AssetDatabase.LoadAssetAtPath<SpeciesDatabaseSO>("Assets/Data/Combat/ChainlingSpecies/Database/SpeciesDatabase.asset"),
                    moves = AssetDatabase.LoadAssetAtPath<MoveDatabaseSO>("Assets/Data/Combat/Moves/Database/MoveDatabase.asset"),
                    visuals = AssetDatabase.LoadAssetAtPath<CombatVisualDatabaseSO>("Assets/Data/Combat/ChainlingSpecies/Visual/Database/CombatVisualDatabase.asset"),
                    identities = AssetDatabase.LoadAssetAtPath<ChainlingVisualIdentityDatabaseSO>("Assets/Data/Combat/ChainlingSpecies/Visual/Cosmetics/ChainlingVisualIdentityDatabase.asset"),
                    supabase = AssetDatabase.LoadAssetAtPath<SupabaseConfigSO>("Assets/Data/Supabase/SupabaseConfig.asset"),
                };
            }

            public string Missing()
            {
                var missing = new System.Collections.Generic.List<string>();
                if (sans == null) missing.Add("PixeloidSans SDF");
                if (mono == null) missing.Add("PixeloidMono SDF");
                if (stampInk == null) missing.Add("PixeloidSans_Stamp.mat");
                if (typedInk == null) missing.Add("PixeloidMono_Typed.mat");
                if (indexCard == null || stampFrame == null || photoFrame == null || stickyNote == null) missing.Add("dossier sprites");
                if (row == null || outline == null || bar == null) missing.Add("player menu sprites");
                return string.Join(", ", missing);
            }
        }

        [MenuItem("Tools/Chainbound/UI/Player Menu Dev/Rebuild Dossier Pages (Summary, Moves, Learn, Style)", priority = 48)]
        public static void RebuildFromMenu()
        {
            if (!EditorUtility.DisplayDialog(
                    "Rebuild dossier pages?",
                    "Replaces the SUMMARY, MOVES, LEARN and STYLE pages in ChainlingDetailView.prefab with the authored dossier layout. " +
                    "Hand edits to those four pages are lost. The index sheet and the GROWTH page are kept.",
                    "Rebuild",
                    "Cancel"))
                return;

            Debug.Log("[ChainlingDossierPagesAuthoring] " + Rebuild());
        }

        /// <summary>Rebuilds the four pages in the saved prefab and returns a short report.</summary>
        public static string Rebuild()
        {
            GameObject root = PrefabUtility.LoadPrefabContents(DetailPrefabPath);
            try
            {
                string report = BuildPages(root);
                PrefabUtility.SaveAsPrefabAsset(root, DetailPrefabPath);
                return report;
            }
            finally
            {
                PrefabUtility.UnloadPrefabContents(root);
            }
        }

        /// <summary>Builds the four pages on a loaded ChainlingDetailView hierarchy.</summary>
        public static string BuildPages(GameObject root)
        {
            Kit kit = Kit.Load();
            string missing = kit.Missing();
            if (!string.IsNullOrEmpty(missing))
                return "Missing assets: " + missing;

            Transform stack = root.transform.Find("DossierPageStack");
            if (stack == null)
                return "DossierPageStack not found.";

            Transform growth = stack.Find("GrowthPage");
            Transform footer = root.transform.Find("DossierFooter");
            BuildSummary(stack.Find("SummaryPage"), growth, kit);
            BuildMoves(stack.Find("MovesPage"), kit);
            BuildLearn(stack.Find("LearnablePage"), kit);
            BuildStyle(stack.Find("StylePage"), footer, kit);
            FrameFooterFocus(footer, kit);
            AddGrowthPunchHoles(growth, kit);
            return "Rebuilt SUMMARY, MOVES, LEARN and STYLE.";
        }

        // ── SUMMARY ─────────────────────────────────────────────────────────────

        private static void BuildSummary(Transform page, Transform growth, Kit kit)
        {
            if (page == null)
                return;

            RectTransform content = PrepareSheet(page, kit);
            Image ring = Img("CoffeeRing", page, kit.coffeeRing, new Color(1f, 1f, 1f, 0.8f));
            Place(ring.rectTransform, new Vector2(1f, 1f), new Vector2(0.5f, 0.5f), new Vector2(-250f, -205f), Pixels(kit.coffeeRing));
            ring.rectTransform.localRotation = Quaternion.Euler(0f, 0f, 18f);
            ring.transform.SetSiblingIndex(0);

            TMP_Text file = BuildHeader(content, "SUMMARY", "SPECIMEN RECORD  ·  FORM A-1", kit);
            RectTransform viewport = BuildSummaryViewport(content);
            RectTransform body = Node("Body", content);
            Stretch(body, 0f, 0f, 0f, BodyTop);
            ConfigureScroll(content, viewport, body);

            // Photo column: the print, where it lives, stars and Cycle, XP to the next star.
            RectTransform left = Node("PhotoColumn", body);
            SetAnchors(left, 0f, 0f, LeftColumnMax, 1f);
            Vlg(left.gameObject, 10f, new RectOffset(6, 6, 0, 0), TextAnchor.UpperCenter);

            RectTransform photoSlot = Node("Photo", left);
            Le(photoSlot.gameObject, prefH: 372f);
            PhotoParts photo = BuildPhoto(photoSlot, kit, tape: true);
            RectTransform stampSlot = Node("StampSlot", left);
            Le(stampSlot.gameObject, prefH: 50f);
            DossierStamp placement = BuildStamp(stampSlot, "PlacementStamp", "IN PARTY  ·  SLOT 1", InkTeal, 19f, -4f, 0.95f, kit);
            Place((RectTransform)placement.transform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 2f), Vector2.zero);

            Transform growthRank = growth != null ? growth.Find("Content/LeftColumn/RankRow") : null;
            PartyTabStarRatingDisplay stars = null;
            PartyTabCycleProgressDisplay cycle = null;
            if (growthRank != null)
            {
                GameObject rank = Object.Instantiate(growthRank.gameObject, left);
                rank.name = "RankRow";
                Le(rank, prefH: 80f, flexW: 1f);
                stars = rank.GetComponentInChildren<PartyTabStarRatingDisplay>(true);
                cycle = rank.GetComponentInChildren<PartyTabCycleProgressDisplay>(true);
            }

            Image xpFill = BuildBar(left, "XpBar", kit, 24f);
            TMP_Text xpLabel = Label("XpLabel", left, "0 XP TO STAR 1", true, 17f, InkTeal, TextAlignmentOptions.Center, kit);
            Le(xpLabel.gameObject, prefH: 24f);
            DossierStamp recovered = BuildStamp(left, "RecoveredStamp", "RECOVERED", InkRed, 26f, -10f, 0.36f, kit);
            Place((RectTransform)recovered.transform, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(-6f, -4f), Vector2.zero);

            // Record column: name and species, form fields, field notes, report card, loadout.
            RectTransform right = Node("RecordColumn", body);
            SetAnchors(right, RightColumnMin, 0f, 1f, 1f);
            Vlg(right.gameObject, 12f, new RectOffset(0, 0, 0, 0), TextAnchor.UpperLeft);

            RectTransform nameBlock = Node("NameBlock", right);
            Le(nameBlock.gameObject, prefH: 112f);
            TMP_Text nameTag = Label("NameTag", nameBlock, "SPECIMEN NAME", true, 15f, InkGreen, TextAlignmentOptions.TopLeft, kit);
            TopBand(nameTag.rectTransform, 0f, 20f);
            TMP_Text nameLabel = Label("Name", nameBlock, "Unnamed", false, 46f, InkDark, TextAlignmentOptions.BottomLeft, kit, FontStyles.Bold);
            TopBand(nameLabel.rectTransform, 18f, 56f, 0f, 250f);
            AutoSize(nameLabel, 28f, 46f);
            Image nameRule = Img("NameRule", nameBlock, null, InkGreen);
            TopBand(nameRule.rectTransform, 78f, 3f);
            TMP_Text speciesLabel = Label("Species", nameBlock, "Species  ·  Common species", true, 19f, InkTeal, TextAlignmentOptions.TopLeft, kit);
            TopBand(speciesLabel.rectTransform, 86f, 24f);
            DossierStamp trait = BuildStamp(nameBlock, "TraitStamp", "ENTANGLED  ·  GAS", InkBlue, 17f, 6f, 0.88f, kit);
            Place((RectTransform)trait.transform, new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(-8f, -22f), Vector2.zero);

            RectTransform fields = Node("Fields", right);
            Le(fields.gameObject, prefH: 128f);
            Vlg(fields.gameObject, 8f, new RectOffset(0, 0, 0, 0), TextAnchor.UpperLeft);
            RectTransform fieldRowA = Node("RowA", fields);
            Le(fieldRowA.gameObject, prefH: 60f);
            Hlg(fieldRowA.gameObject, 28f, new RectOffset(0, 0, 0, 0), TextAnchor.UpperLeft, expandW: true);
            TMP_Text typeValue = Field(fieldRowA, "Type", "TYPE", kit, out Image typeIcon, withIcon: true);
            TMP_Text roleValue = Field(fieldRowA, "Role", "ROLE", kit, out _);
            RectTransform fieldRowB = Node("RowB", fields);
            Le(fieldRowB.gameObject, prefH: 60f);
            Hlg(fieldRowB.gameObject, 28f, new RectOffset(0, 0, 0, 0), TextAnchor.UpperLeft, expandW: true);
            TMP_Text signatureValue = Field(fieldRowB, "Signature", "SIGNATURE MOVE", kit, out _);

            RectTransform cards = Node("Cards", right);
            Le(cards.gameObject, minH: 210f, flexH: 1f);
            Hlg(cards.gameObject, 18f, new RectOffset(0, 0, 10, 0), TextAnchor.UpperLeft, expandW: true, expandH: true);

            Image notesCard = Img("FieldNotesCard", cards, kit.indexCard, Color.white, Image.Type.Sliced);
            Le(notesCard.gameObject, flexW: 1.05f);
            TMP_Text notesTitle = Label("Title", notesCard.transform, "FIELD NOTES", false, 20f, InkGreen, TextAlignmentOptions.TopLeft, kit, FontStyles.Bold);
            TopBand(notesTitle.rectTransform, 40f, 26f, 24f, 22f);
            TMP_Text notes = Label("Notes", notesCard.transform, DossierCopy.NoFieldNotes, true, 18f, InkTeal, TextAlignmentOptions.TopLeft, kit, wrap: true);
            Stretch(notes.rectTransform, 24f, 18f, 20f, 74f);
            AutoSize(notes, 13f, 18f);
            Image clip = Img("Paperclip", notesCard.transform, kit.paperclip, Color.white);
            Place(clip.rectTransform, new Vector2(1f, 1f), new Vector2(0.5f, 0.5f), new Vector2(-42f, -24f), Pixels(kit.paperclip, 4f));
            clip.rectTransform.localRotation = Quaternion.Euler(0f, 0f, 8f);
            CaptureCardParts capture = BuildCaptureMoveCard(cards, kit);

            Image reportCard = Img("ReportCard", cards, kit.indexCard, Color.white, Image.Type.Sliced);
            Le(reportCard.gameObject, flexW: 1f);
            TMP_Text reportTitle = Label("Title", reportCard.transform, "REPORT CARD", false, 20f, InkGreen, TextAlignmentOptions.TopLeft, kit, FontStyles.Bold);
            TopBand(reportTitle.rectTransform, 40f, 26f, 24f, 22f);
            TMP_Text reportSub = Label("Subtitle", reportCard.transform, "GRADED ON NATURE", true, 13f, InkGreen, TextAlignmentOptions.TopRight, kit);
            TopBand(reportSub.rectTransform, 46f, 20f, 24f, 22f);
            RectTransform grades = Node("Grades", reportCard.transform);
            Stretch(grades, 24f, 52f, 132f, 74f);
            Vlg(grades.gameObject, 0f, new RectOffset(0, 0, 0, 0), TextAnchor.UpperLeft, expandH: true);
            var gradeLabels = new TMP_Text[6];
            for (int stat = 0; stat < gradeLabels.Length; stat++)
            {
                RectTransform cell = Node(DossierCopy.StatName(stat).Replace(" ", ""), grades);
                Hlg(cell.gameObject, 8f, new RectOffset(0, 0, 0, 0), TextAnchor.MiddleLeft);
                TMP_Text statName = Label("Stat", cell, DossierCopy.StatName(stat), true, 14f, InkTeal, TextAlignmentOptions.MidlineLeft, kit);
                Le(statName.gameObject, prefH: 20f);
                Image leader = Img("Leader", cell, kit.ruleDotted, new Color(InkGreen.r, InkGreen.g, InkGreen.b, 0.75f), Image.Type.Tiled, 2f);
                Le(leader.gameObject, prefH: 6f, flexW: 1f);
                TMP_Text grade = Label("Grade", cell, "C", false, 21f, InkTeal, TextAlignmentOptions.MidlineRight, kit, FontStyles.Bold);
                Le(grade.gameObject, prefW: 22f, prefH: 26f);
                grade.overflowMode = TextOverflowModes.Overflow;
                gradeLabels[stat] = grade;
            }

            TMP_Text overallTag = Label("OverallTag", reportCard.transform, "OVERALL", true, 13f, InkGreen, TextAlignmentOptions.Center, kit);
            Place(overallTag.rectTransform, new Vector2(1f, 1f), new Vector2(0.5f, 1f), new Vector2(-64f, -80f), new Vector2(110f, 18f));
            TMP_Text overall = Label("OverallGrade", reportCard.transform, "C", false, 56f, InkTeal, TextAlignmentOptions.Center, kit, FontStyles.Bold);
            Place(overall.rectTransform, new Vector2(1f, 1f), new Vector2(0.5f, 0.5f), new Vector2(-64f, -134f), new Vector2(110f, 80f));
            overall.overflowMode = TextOverflowModes.Overflow;
            Image pencil = Img("PencilCircle", reportCard.transform, kit.pencilCircle, Color.white);
            Place(pencil.rectTransform, new Vector2(1f, 1f), new Vector2(0.5f, 0.5f), new Vector2(-64f, -134f), new Vector2(128f, 76f));
            pencil.rectTransform.localRotation = Quaternion.Euler(0f, 0f, -5f);
            // On a capture reveal the circle draws itself in after the grade slams down.
            DossierPencilMark pencilMark = PencilMark(pencil, kit.pencilCircleFrames);
            TMP_Text verdict = Label("Verdict", reportCard.transform, "AVERAGE NATURE", true, 14f, InkTeal, TextAlignmentOptions.BottomLeft, kit);
            BottomBand(verdict.rectTransform, 18f, 22f, 24f, 22f);
            TMP_Text maxHp = Label("MaxHp", reportCard.transform, "MAX HP  --", true, 14f, InkDark, TextAlignmentOptions.BottomRight, kit);
            BottomBand(maxHp.rectTransform, 18f, 22f, 24f, 22f);

            RectTransform loadout = Node("Loadout", right);
            Vlg(loadout.gameObject, 6f, new RectOffset(0, 0, 4, 0), TextAnchor.UpperLeft);
            TMP_Text loadoutHeading = Label("Heading", loadout, "LOADOUT  0/4", false, 20f, InkGreen, TextAlignmentOptions.MidlineLeft, kit, FontStyles.Bold);
            Le(loadoutHeading.gameObject, prefH: 28f);
            RectTransform grid = Node("Moves", loadout);
            GridLayoutGroup gridLayout = grid.gameObject.AddComponent<GridLayoutGroup>();
            gridLayout.cellSize = new Vector2(238f, 42f);
            gridLayout.spacing = new Vector2(12f, 8f);
            gridLayout.constraint = GridLayoutGroup.Constraint.FixedColumnCount;
            gridLayout.constraintCount = 3;
            gridLayout.childAlignment = TextAnchor.UpperLeft;
            DossierRowView chip = BuildLoadoutChip(grid, kit);
            TMP_Text loadoutEmpty = Label("Empty", loadout, "No moves on file yet.", true, 16f, InkPlum, TextAlignmentOptions.MidlineLeft, kit);
            Le(loadoutEmpty.gameObject, prefH: 24f);

            var panel = page.GetComponent<ChainlingOverviewPanel>();
            var so = new SerializedObject(panel);
            Set(so, "typeIcons", kit.typeIcons);
            Set(so, "rarityPalette", kit.rarity);
            Set(so, "typeChrome", kit.typeChrome);
            Set(so, "visualDatabase", kit.visuals);
            Set(so, "fileLabel", file);
            Set(so, "portrait", photo.portrait);
            Set(so, "photoStage", photo.stage);
            Set(so, "photoPedestal", photo.pedestal);
            Set(so, "placementStamp", placement);
            Set(so, "starRating", stars);
            Set(so, "cycleProgress", cycle);
            Set(so, "xpFill", xpFill);
            Set(so, "xpLabel", xpLabel);
            Set(so, "nameLabel", nameLabel);
            Set(so, "speciesLabel", speciesLabel);
            Set(so, "typeIcon", typeIcon);
            Set(so, "typeValue", typeValue);
            Set(so, "roleValue", roleValue);
            Set(so, "signatureValue", signatureValue);
            Set(so, "traitStamp", trait);
            Set(so, "fieldNotesLabel", notes);
            SetArray(so, "gradeLabels", gradeLabels);
            Set(so, "overallGradeLabel", overall);
            Set(so, "overallGradeCircle", pencilMark);
            Set(so, "verdictLabel", verdict);
            Set(so, "maxHpLabel", maxHp);
            Set(so, "loadoutHeading", loadoutHeading);
            Set(so, "loadoutRoot", grid);
            Set(so, "loadoutTemplate", chip);
            Set(so, "loadoutEmptyLabel", loadoutEmpty);
            WireCaptureMoveCard(so, notesCard.gameObject, capture, kit);
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        private sealed class CaptureCardParts
        {
            public Image card;
            public Image icon;
            public TMP_Text name;
            public TMP_Text meta;
            public DossierStamp stamp;
            public TMP_Text note;
            public TMP_Text chance;
        }

        /// <summary>
        /// The move-at-capture card: the report card's twin for the capture's other roll. Title and LUCK OF THE DRAW, the
        /// move with its type icon, a rarity stamp, and a footer for the slot and the odds. It is stapled on, sits beside
        /// the field notes card in the Cards row and starts hidden; the panel swaps it in for the field notes during a
        /// capture reveal.
        /// </summary>
        private static CaptureCardParts BuildCaptureMoveCard(Transform cards, Kit kit)
        {
            var parts = new CaptureCardParts();
            parts.card = Img("CaptureMoveCard", cards, kit.indexCard, Color.white, Image.Type.Sliced);
            Le(parts.card.gameObject, flexW: 1.05f);
            Transform card = parts.card.transform;

            TMP_Text title = Label("Title", card, DossierCopy.MoveAtCaptureLabel, false, 20f, InkGreen, TextAlignmentOptions.TopLeft, kit, FontStyles.Bold);
            TopBand(title.rectTransform, 40f, 26f, 24f, 22f);
            TMP_Text subtitle = Label("Subtitle", card, DossierCopy.CaptureDrawSubtitle, true, 13f, InkGreen, TextAlignmentOptions.TopRight, kit);
            TopBand(subtitle.rectTransform, 46f, 20f, 24f, 22f);

            RectTransform nameRow = Node("NameRow", card);
            TopBand(nameRow, 74f, 40f, 24f, 22f);
            Hlg(nameRow.gameObject, 10f, new RectOffset(0, 0, 0, 0), TextAnchor.MiddleLeft);
            parts.icon = Img("TypeIcon", nameRow, null, Color.white);
            parts.icon.preserveAspect = true;
            Le(parts.icon.gameObject, prefW: 36f, prefH: 36f);
            parts.name = Label("Name", nameRow, "MOVE", false, 24f, InkDark, TextAlignmentOptions.MidlineLeft, kit, FontStyles.Bold);
            Le(parts.name.gameObject, flexW: 1f, prefH: 40f);
            AutoSize(parts.name, 16f, 24f);
            parts.meta = Label("Meta", card, "", true, 14f, InkGreen, TextAlignmentOptions.TopLeft, kit, wrap: true);
            TopBand(parts.meta.rectTransform, 118f, 40f, 24f, 22f);

            // The rarity stamp is the card's grade, as the circled letter is the report card's. Only the report card is
            // circled in pencil.
            parts.stamp = BuildStamp(card, "RarityStamp", "COMMON", InkTeal, 26f, -7f, 0.95f, kit);
            Place((RectTransform)parts.stamp.transform, new Vector2(0.5f, 0f), new Vector2(0.5f, 0.5f), new Vector2(14f, 94f), Vector2.zero);

            parts.note = Label("Note", card, "EQUIPPED IN SLOT 1", true, 14f, InkTeal, TextAlignmentOptions.BottomLeft, kit);
            BottomBand(parts.note.rectTransform, 18f, 22f, 24f, 22f);
            AutoSize(parts.note, 11f, 14f);
            parts.chance = Label("Chance", card, "", true, 14f, InkDark, TextAlignmentOptions.BottomRight, kit);
            BottomBand(parts.chance.rectTransform, 18f, 22f, 24f, 22f);

            Image staple = Img("Staple", card, kit.staple, Color.white);
            Place(staple.rectTransform, new Vector2(0f, 1f), new Vector2(0.5f, 0.5f), new Vector2(48f, -14f), Pixels(kit.staple));
            parts.card.gameObject.SetActive(false);
            return parts;
        }

        private static void WireCaptureMoveCard(SerializedObject so, GameObject notesCard, CaptureCardParts capture, Kit kit)
        {
            Set(so, "fieldNotesCard", notesCard);
            Set(so, "captureMoveCard", capture.card.gameObject);
            Set(so, "captureMoveIcon", capture.icon);
            Set(so, "captureMoveName", capture.name);
            Set(so, "captureMoveMeta", capture.meta);
            Set(so, "captureRarityStamp", capture.stamp);
            Set(so, "captureNoteLabel", capture.note);
            Set(so, "captureChanceLabel", capture.chance);
            Set(so, "progressionRewardTables", kit.rewardTables);
        }

        // ── MOVES ───────────────────────────────────────────────────────────────

        private static void BuildMoves(Transform page, Kit kit)
        {
            if (page == null)
                return;

            RectTransform content = PrepareSheet(page, kit);
            TMP_Text file = BuildHeader(content, "MOVES", "MOVE REQUISITION  ·  FORM M-2", kit);
            RectTransform viewport = BuildViewport(content, out RectTransform rows);
            ConfigureScroll(content, viewport, rows);

            RectTransform loadoutHeader = Node("LoadoutHeader", rows);
            Le(loadoutHeader.gameObject, prefH: 36f);
            TMP_Text loadoutTitle = Label("Title", loadoutHeader, "LOADOUT", false, 24f, InkGreen, TextAlignmentOptions.MidlineLeft, kit, FontStyles.Bold);
            Stretch(loadoutTitle.rectTransform, 0f, 0f, 0f, 0f);
            TMP_Text slotSummary = Label("SlotSummary", loadoutHeader, "0 OF 4 SLOTS FILLED", true, 16f, InkTeal, TextAlignmentOptions.MidlineRight, kit);
            Stretch(slotSummary.rectTransform, 0f, 0f, 0f, 0f);

            RectTransform slots = Node("LoadoutSlots", rows);
            Vlg(slots.gameObject, 8f, new RectOffset(0, 0, 0, 0), TextAnchor.UpperLeft);
            DossierRowView slotTemplate = BuildSlotRow(slots, kit);

            TMP_Text nextSlot = Label("NextSlotNote", rows, "+1 SLOT AT CYCLE II", true, 15f, InkGreen, TextAlignmentOptions.MidlineRight, kit);
            Le(nextSlot.gameObject, prefH: 24f);

            RectTransform fitHeader = Node("FitHeader", rows);
            Le(fitHeader.gameObject, prefH: 44f);
            TMP_Text fitHeading = Label("Title", fitHeader, "MOVES THAT FIT", false, 24f, InkGreen, TextAlignmentOptions.BottomLeft, kit, FontStyles.Bold);
            Stretch(fitHeading.rectTransform, 0f, 0f, 0f, 0f);

            RectTransform fit = Node("FitRows", rows);
            Vlg(fit.gameObject, 8f, new RectOffset(0, 0, 0, 0), TextAnchor.UpperLeft);
            DossierRowView moveTemplate = BuildMoveRow(fit, "RowTemplate", kit, stampColumn: false, valueColumn: false);

            TMP_Text emptyState = Label("EmptyState", rows, "Opening the move file…", true, 17f, InkPlum, TextAlignmentOptions.MidlineLeft, kit);
            Le(emptyState.gameObject, prefH: 40f);
            TMP_Text moreNote = Label("MoreNote", rows, "", true, 15f, InkPlum, TextAlignmentOptions.MidlineLeft, kit, wrap: true);
            Le(moreNote.gameObject, prefH: 44f);

            RectTransform left = Node("DetailColumn", content);
            SetAnchors(left, 0f, 0f, LeftColumnMax, 1f);
            left.offsetMax = new Vector2(0f, -BodyTop);
            Image card = Img("MoveCard", left, kit.indexCard, Color.white, Image.Type.Sliced);
            SetAnchors(card.rectTransform, 0f, 0.17f, 1f, 1f);
            card.rectTransform.offsetMin = new Vector2(4f, 0f);
            card.rectTransform.offsetMax = new Vector2(-4f, -16f);
            DetailParts detail = BuildDetailCard(card.transform, kit, "MOVE CARD", "Highlight a slot or a move to read its card.");
            Image clip = Img("Paperclip", card.transform, kit.paperclip, Color.white);
            Place(clip.rectTransform, new Vector2(1f, 1f), new Vector2(0.5f, 0.5f), new Vector2(-46f, 4f), Pixels(kit.paperclip, 5f));
            clip.rectTransform.localRotation = Quaternion.Euler(0f, 0f, 6f);
            TMP_Text status = Label("Status", left, "", true, 16f, InkRed, TextAlignmentOptions.TopLeft, kit, wrap: true);
            SetAnchors(status.rectTransform, 0f, 0f, 1f, 0.16f);
            status.rectTransform.offsetMin = new Vector2(8f, 0f);
            status.rectTransform.offsetMax = new Vector2(-8f, -8f);

            var panel = page.GetComponent<ChainlingMoveEquipPanel>();
            var so = new SerializedObject(panel);
            Set(so, "speciesDatabase", kit.species);
            Set(so, "moveDatabase", kit.moves);
            Set(so, "typeIcons", kit.typeIcons);
            Set(so, "rarityPalette", kit.rarity);
            Set(so, "fileLabel", file);
            Set(so, "slotSummaryLabel", slotSummary);
            Set(so, "loadoutRoot", slots);
            Set(so, "slotTemplate", slotTemplate);
            Set(so, "nextSlotNote", nextSlot);
            Set(so, "moveRowsRoot", rows);
            Set(so, "fitRoot", fit);
            Set(so, "moveRowTemplate", moveTemplate);
            Set(so, "fitHeading", fitHeading);
            Set(so, "moreNote", moreNote);
            Set(so, "emptyStateLabel", emptyState);
            Set(so, "detailIcon", detail.icon);
            Set(so, "detailPip", detail.pip);
            Set(so, "detailName", detail.name);
            Set(so, "detailMeta", detail.meta);
            Set(so, "detailStats", detail.stats);
            Set(so, "detailEffect", detail.effect);
            Set(so, "detailHint", detail.footer);
            Set(so, "statusLabel", status);
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        // ── LEARN ───────────────────────────────────────────────────────────────

        private static void BuildLearn(Transform page, Kit kit)
        {
            if (page == null)
                return;

            RectTransform content = PrepareSheet(page, kit);
            TMP_Text file = BuildHeader(content, "LEARN", "CURRICULUM  ·  FORM L-3", kit);
            RectTransform viewport = BuildViewport(content, out RectTransform rows);
            ConfigureScroll(content, viewport, rows);

            RectTransform listHeader = Node("ListHeader", rows);
            Le(listHeader.gameObject, prefH: 36f);
            TMP_Text listTitle = Label("Title", listHeader, "MOVES IT CAN LEARN", false, 24f, InkGreen, TextAlignmentOptions.MidlineLeft, kit, FontStyles.Bold);
            Stretch(listTitle.rectTransform, 0f, 0f, 0f, 0f);
            TMP_Text knownCount = Label("KnownCount", listHeader, "KNOWS 0 OF 0", true, 16f, InkTeal, TextAlignmentOptions.MidlineRight, kit);
            Stretch(knownCount.rectTransform, 0f, 0f, 0f, 0f);
            TMP_Text columnCaption = Label("ColumnCaption", rows, "CHANCE ON THE NEXT ROLL", true, 13f, InkGreen, TextAlignmentOptions.MidlineRight, kit);
            Le(columnCaption.gameObject, prefH: 20f);
            columnCaption.margin = new Vector4(0f, 0f, 118f, 0f);

            DossierRowView template = BuildMoveRow(rows, "RowTemplate", kit, stampColumn: true, valueColumn: true);
            TMP_Text empty = Label("EmptyLabel", rows, "No curriculum is on file for this species yet.", true, 17f, InkPlum, TextAlignmentOptions.MidlineLeft, kit);
            Le(empty.gameObject, prefH: 40f);

            RectTransform left = Node("NoteColumn", content);
            SetAnchors(left, 0f, 0f, LeftColumnMax, 1f);
            left.offsetMax = new Vector2(0f, -BodyTop);

            Image note = Img("NextRollNote", left, kit.stickyNote, Color.white, Image.Type.Sliced);
            SetAnchors(note.rectTransform, 0f, 0.56f, 1f, 1f);
            note.rectTransform.offsetMin = new Vector2(10f, 0f);
            note.rectTransform.offsetMax = new Vector2(-10f, -14f);
            note.rectTransform.localRotation = Quaternion.Euler(0f, 0f, -1.5f);
            Image tape = Img("Tape", note.transform, kit.tapeShort, Color.white);
            Place(tape.rectTransform, new Vector2(1f, 1f), new Vector2(0.5f, 0.5f), new Vector2(-14f, -6f), Pixels(kit.tapeShort));
            tape.rectTransform.localRotation = Quaternion.Euler(0f, 0f, -34f);
            TMP_Text rollHeading = Label("Heading", note.transform, "STAR 1 ROLL", false, 22f, InkTeal, TextAlignmentOptions.TopLeft, kit, FontStyles.Bold);
            TopBand(rollHeading.rectTransform, 34f, 28f, 26f, 26f);
            TMP_Text rollChance = Label("Chance", note.transform, "0%", false, 62f, InkRed, TextAlignmentOptions.Center, kit, FontStyles.Bold);
            Place(rollChance.rectTransform, new Vector2(0f, 1f), new Vector2(0.5f, 0.5f), new Vector2(119f, -104f), new Vector2(180f, 84f));
            rollChance.overflowMode = TextOverflowModes.Overflow;
            Image pencil = Img("PencilCircle", note.transform, kit.pencilCircle, Color.white);
            Place(pencil.rectTransform, new Vector2(0f, 1f), new Vector2(0.5f, 0.5f), new Vector2(119f, -104f), new Vector2(206f, 104f));
            pencil.rectTransform.localRotation = Quaternion.Euler(0f, 0f, 4f);
            TMP_Text rollCaption = Label("Caption", note.transform, "CHANCE TO LEARN A MOVE", true, 15f, InkTeal, TextAlignmentOptions.TopLeft, kit);
            TopBand(rollCaption.rectTransform, 158f, 22f, 26f, 26f);
            Image rollFill = BuildBar(note.transform, "XpBar", kit, 22f);
            TopBand((RectTransform)rollFill.transform.parent.parent, 190f, 22f, 26f, 26f);
            TMP_Text rollXp = Label("XpLabel", note.transform, "0 XP TO STAR 1", true, 15f, InkTeal, TextAlignmentOptions.TopLeft, kit);
            TopBand(rollXp.rectTransform, 220f, 22f, 26f, 26f);

            Image card = Img("MoveCard", left, kit.indexCard, Color.white, Image.Type.Sliced);
            SetAnchors(card.rectTransform, 0f, 0.075f, 1f, 0.535f);
            card.rectTransform.offsetMin = new Vector2(4f, 0f);
            card.rectTransform.offsetMax = new Vector2(-4f, 0f);
            DetailParts detail = BuildDetailCard(card.transform, kit, "MOVE CARD", "Highlight a move to read its card and its odds.");
            Image staple = Img("Staple", card.transform, kit.staple, Color.white);
            Place(staple.rectTransform, new Vector2(0f, 1f), new Vector2(0.5f, 0.5f), new Vector2(48f, -14f), Pixels(kit.staple));
            staple.rectTransform.localRotation = Quaternion.Euler(0f, 0f, -12f);

            TMP_Text footnote = Label("Footnote", left, DossierCopy.RollFootnote, true, 14f, InkGreen, TextAlignmentOptions.TopLeft, kit, wrap: true);
            SetAnchors(footnote.rectTransform, 0f, 0f, 1f, 0.07f);
            footnote.rectTransform.offsetMin = new Vector2(8f, 0f);
            footnote.rectTransform.offsetMax = new Vector2(-8f, 0f);

            var panel = page.GetComponent<ChainlingLearnableMovesPanel>();
            var so = new SerializedObject(panel);
            Set(so, "progressionRewardTables", kit.rewardTables);
            Set(so, "progressionEventCatalog", kit.eventCatalog);
            Set(so, "speciesDatabase", kit.species);
            Set(so, "moveDatabase", kit.moves);
            Set(so, "typeIcons", kit.typeIcons);
            Set(so, "rarityPalette", kit.rarity);
            Set(so, "fileLabel", file);
            Set(so, "knownCountLabel", knownCount);
            Set(so, "rollHeading", rollHeading);
            Set(so, "rollChance", rollChance);
            Set(so, "rollCaption", rollCaption);
            Set(so, "rollXpFill", rollFill);
            Set(so, "rollXpLabel", rollXp);
            Set(so, "rowsRoot", rows);
            Set(so, "rowTemplate", template);
            Set(so, "emptyLabel", empty);
            Set(so, "detailIcon", detail.icon);
            Set(so, "detailPip", detail.pip);
            Set(so, "detailName", detail.name);
            Set(so, "detailMeta", detail.meta);
            Set(so, "detailStats", detail.stats);
            Set(so, "detailEffect", detail.effect);
            Set(so, "detailOdds", detail.footer);
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        // ── STYLE ───────────────────────────────────────────────────────────────

        private static void BuildStyle(Transform page, Transform footer, Kit kit)
        {
            if (page == null)
                return;

            RectTransform content = PrepareSheet(page, kit);
            TMP_Text file = BuildHeader(content, "STYLE", "PORTRAIT SITTING  ·  FORM S-4", kit);
            RectTransform viewport = BuildViewport(content, out RectTransform rows);
            ConfigureScroll(content, viewport, rows);

            TMP_Text appearanceTitle = Label("AppearanceHeader", rows, "APPEARANCE", false, 22f, InkGreen, TextAlignmentOptions.BottomLeft, kit, FontStyles.Bold);
            Le(appearanceTitle.gameObject, prefH: 34f);
            RectTransform appearance = Node("Appearance", rows);
            Vlg(appearance.gameObject, 8f, new RectOffset(0, 0, 0, 0), TextAnchor.UpperLeft);
            DossierRowView optionTemplate = BuildOptionRow(appearance, kit);
            TMP_Text battleTitle = Label("BattleHeader", rows, "IN BATTLE", false, 22f, InkGreen, TextAlignmentOptions.BottomLeft, kit, FontStyles.Bold);
            Le(battleTitle.gameObject, prefH: 44f);
            RectTransform battle = Node("Battle", rows);
            Vlg(battle.gameObject, 8f, new RectOffset(0, 0, 0, 0), TextAnchor.UpperLeft);

            RectTransform left = Node("PreviewColumn", content);
            SetAnchors(left, 0f, 0f, LeftColumnMax, 1f);
            left.offsetMax = new Vector2(0f, -BodyTop);
            RectTransform photoSlot = Node("Photo", left);
            SetAnchors(photoSlot, 0f, 0.37f, 1f, 1f);
            photoSlot.offsetMin = new Vector2(30f, 0f);
            photoSlot.offsetMax = new Vector2(-30f, -8f);
            PhotoParts photo = BuildPhoto(photoSlot, kit, tape: false);
            DossierStamp fileStamp = BuildStamp(photo.frame, "FileStamp", "ON FILE", InkTeal, 22f, -8f, 0.95f, kit, backing: true);
            Place((RectTransform)fileStamp.transform, new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(22f, -16f), Vector2.zero);

            TMP_Text caption = Label("Caption", left, "BASE VARIANT", true, 19f, InkTeal, TextAlignmentOptions.Center, kit);
            SetAnchors(caption.rectTransform, 0f, 0.305f, 1f, 0.36f);
            TMP_Text cosmeticNote = Label("Note", left, "COSMETIC ONLY  ·  NO EFFECT ON STATS", true, 13f, InkGreen, TextAlignmentOptions.Center, kit);
            SetAnchors(cosmeticNote.rectTransform, 0f, 0.26f, 1f, 0.305f);

            RectTransform actions = Node("Actions", left);
            SetAnchors(actions, 0f, 0.125f, 1f, 0.25f);
            actions.offsetMin = new Vector2(12f, 0f);
            actions.offsetMax = new Vector2(-12f, 0f);
            Hlg(actions.gameObject, 18f, new RectOffset(0, 0, 0, 0), TextAnchor.MiddleCenter, expandW: true, expandH: true);
            Transform back = footer != null ? footer.Find("ContinueButton") : null;
            Button save = BuildActionButton(actions, back, "SaveButton", "SAVE", kit.orangeButton, kit);
            Button revert = BuildActionButton(actions, back, "RevertButton", "REVERT", kit.grayButton, kit);

            TMP_Text status = Label("Status", left, "", true, 15f, InkTeal, TextAlignmentOptions.Top, kit, wrap: true);
            SetAnchors(status.rectTransform, 0f, 0f, 1f, 0.115f);
            status.rectTransform.offsetMin = new Vector2(8f, 0f);
            status.rectTransform.offsetMax = new Vector2(-8f, 0f);

            var panel = page.GetComponent<ChainlingStylePanel>();
            var so = new SerializedObject(panel);
            Set(so, "supabaseConfig", kit.supabase);
            Set(so, "visualDatabase", kit.visuals);
            Set(so, "identityDatabase", kit.identities);
            Set(so, "speciesDatabase", kit.species);
            Set(so, "typeChrome", kit.typeChrome);
            Set(so, "fileLabel", file);
            Set(so, "preview", photo.portrait);
            Set(so, "previewStage", photo.stage);
            Set(so, "previewPedestal", photo.pedestal);
            Set(so, "previewCaption", caption);
            Set(so, "fileStamp", fileStamp);
            Set(so, "appearanceRoot", appearance);
            Set(so, "battleRoot", battle);
            Set(so, "optionTemplate", optionTemplate);
            Set(so, "saveButton", save);
            Set(so, "revertButton", revert);
            Set(so, "statusLabel", status);
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        // ── Shared page parts ───────────────────────────────────────────────────

        /// <summary>Clears a page sheet down to its paper, punches the binder holes, and adds an empty Content.</summary>
        private static RectTransform PrepareSheet(Transform page, Kit kit)
        {
            for (int i = page.childCount - 1; i >= 0; i--)
                Object.DestroyImmediate(page.GetChild(i).gameObject);
            foreach (LayoutGroup group in page.GetComponents<LayoutGroup>())
                Object.DestroyImmediate(group);
            ContentSizeFitter fitter = page.GetComponent<ContentSizeFitter>();
            if (fitter != null)
                Object.DestroyImmediate(fitter);

            AddPunchHoles(page, kit);
            RectTransform content = Node("Content", page);
            SetAnchors(content, 0f, 0f, 1f, 1f);
            content.offsetMin = new Vector2(ContentInset.x, ContentInset.y);
            content.offsetMax = new Vector2(-ContentInset.z, -ContentInset.w);
            return content;
        }

        private static void AddGrowthPunchHoles(Transform growth, Kit kit)
        {
            if (growth == null)
                return;
            for (int i = growth.childCount - 1; i >= 0; i--)
            {
                Transform child = growth.GetChild(i);
                if (child.name == "PunchHoles")
                    Object.DestroyImmediate(child.gameObject);
            }

            AddPunchHoles(growth, kit);
        }

        private static void AddPunchHoles(Transform page, Kit kit)
        {
            RectTransform holes = Node("PunchHoles", page);
            SetAnchors(holes, 0f, 0f, 0f, 1f);
            holes.sizeDelta = new Vector2(120f, 0f);
            holes.pivot = new Vector2(0f, 0.5f);
            holes.anchoredPosition = Vector2.zero;
            float[] heights = { 0.22f, 0.5f, 0.78f };
            for (int i = 0; i < heights.Length; i++)
            {
                Image hole = Img("Hole" + (i + 1), holes, kit.punchHole, Color.white);
                Place(hole.rectTransform, new Vector2(0f, heights[i]), new Vector2(0.5f, 0.5f), new Vector2(60f, 0f), Pixels(kit.punchHole));
            }

            holes.SetSiblingIndex(0);
        }

        /// <summary>Typed archive line, stamped page title, form name, file number, and a double rule.</summary>
        private static TMP_Text BuildHeader(RectTransform content, string title, string form, Kit kit)
        {
            RectTransform header = Node("Header", content);
            TopBand(header, 0f, HeaderHeight);

            TMP_Text archive = Label("ArchiveLine", header, DossierCopy.ArchiveLine, true, 16f, InkGreen, TextAlignmentOptions.TopLeft, kit);
            TopBand(archive.rectTransform, 0f, 22f, 0f, 0f);
            archive.rectTransform.anchorMax = new Vector2(0.62f, 1f);
            TMP_Text titleLabel = Label("Title", header, title, false, 36f, InkGreen, TextAlignmentOptions.BottomLeft, kit, FontStyles.Bold);
            TopBand(titleLabel.rectTransform, 24f, 46f, 0f, 0f);
            titleLabel.rectTransform.anchorMax = new Vector2(0.5f, 1f);
            titleLabel.characterSpacing = 4f;

            TMP_Text file = Label("FileNo", header, DossierCopy.FileLine(0, 1), true, 16f, InkGreen, TextAlignmentOptions.TopRight, kit);
            TopBand(file.rectTransform, 0f, 22f, 0f, 0f);
            file.rectTransform.anchorMin = new Vector2(0.5f, 1f);
            TMP_Text formLabel = Label("FormName", header, form, true, 16f, InkTeal, TextAlignmentOptions.BottomRight, kit);
            TopBand(formLabel.rectTransform, 44f, 24f, 0f, 0f);
            formLabel.rectTransform.anchorMin = new Vector2(0.42f, 1f);

            Image thick = Img("RuleThick", header, null, InkGreen);
            TopBand(thick.rectTransform, 76f, 4f);
            Image thin = Img("RuleThin", header, null, InkGreen);
            TopBand(thin.rectTransform, 84f, 2f);
            return file;
        }

        private static RectTransform BuildViewport(RectTransform content, out RectTransform rows)
        {
            RectTransform viewport = Node("Viewport", content);
            SetAnchors(viewport, RightColumnMin, 0f, 1f, 1f);
            viewport.offsetMax = new Vector2(0f, -BodyTop);
            viewport.gameObject.AddComponent<RectMask2D>();
            Image catcher = viewport.gameObject.AddComponent<Image>();
            catcher.color = new Color(1f, 1f, 1f, 0f);
            catcher.raycastTarget = true;

            rows = Node("Rows", viewport);
            rows.anchorMin = new Vector2(0f, 1f);
            rows.anchorMax = new Vector2(1f, 1f);
            rows.pivot = new Vector2(0.5f, 1f);
            rows.anchoredPosition = Vector2.zero;
            rows.sizeDelta = Vector2.zero;
            Vlg(rows.gameObject, 10f, new RectOffset(10, 12, 8, 18), TextAnchor.UpperLeft);
            ContentSizeFitter fit = rows.gameObject.AddComponent<ContentSizeFitter>();
            fit.verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            return viewport;
        }

        /// <summary>
        /// SUMMARY fits on its page and never scrolls, but keeps the pages' ScrollRect. Its viewport is the body's own area
        /// under the header: with the whole page as the viewport, the ScrollRect centres the shorter body in Play Mode and
        /// lifts it into the header.
        /// </summary>
        private static RectTransform BuildSummaryViewport(RectTransform content)
        {
            RectTransform viewport = Node("Viewport", content);
            Stretch(viewport, 0f, 0f, 0f, BodyTop);
            return viewport;
        }

        /// <summary>
        /// BACK / CONTINUE gets the outline focus frame SAVE and REVERT have. Without one, MenuSelectableFocusVisual makes a
        /// solid frame at runtime that hides the label whenever the button has focus, as it does on SUMMARY, which has
        /// nothing else to select.
        /// </summary>
        private static void FrameFooterFocus(Transform footer, Kit kit)
        {
            Transform back = footer != null ? footer.Find("ContinueButton") : null;
            MenuSelectableFocusVisual visual = back != null ? back.GetComponent<MenuSelectableFocusVisual>() : null;
            if (visual == null)
                return;

            Transform oldFrame = back.Find("FocusFrame");
            if (oldFrame != null)
                Object.DestroyImmediate(oldFrame.gameObject);
            Image focus = Img("FocusFrame", back, kit.outline, FocusInk, Image.Type.Sliced, 0.35f);
            Stretch(focus.rectTransform, -7f, -7f, -7f, -7f);
            focus.enabled = false;
            var so = new SerializedObject(visual);
            Set(so, "focusFrame", focus);
            so.FindProperty("focusColor").colorValue = FocusInk;
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        private static void ConfigureScroll(RectTransform content, RectTransform viewport, RectTransform scrollContent)
        {
            ScrollRect scroll = content.gameObject.AddComponent<ScrollRect>();
            scroll.viewport = viewport;
            scroll.content = scrollContent;
            scroll.horizontal = false;
            scroll.vertical = true;
            scroll.movementType = ScrollRect.MovementType.Clamped;
            scroll.scrollSensitivity = 32f;
            scroll.inertia = true;
            ChainlingDossierFocusScroll focus = content.gameObject.AddComponent<ChainlingDossierFocusScroll>();
            var so = new SerializedObject(focus);
            Set(so, "scrollRect", scroll);
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        private struct PhotoParts
        {
            public RectTransform frame;
            public Image stage;
            public Image pedestal;
            public DossierPortrait portrait;
        }

        /// <summary>A photo print: frame, type-coloured backdrop with a vignette and pedestal, the idle loop, tape or corners.</summary>
        private static PhotoParts BuildPhoto(RectTransform slot, Kit kit, bool tape)
        {
            RectTransform frame = Node("Print", slot);
            frame.anchorMin = new Vector2(0.5f, 0.5f);
            frame.anchorMax = new Vector2(0.5f, 0.5f);
            frame.sizeDelta = new Vector2(360f, 360f);
            AspectRatioFitter aspect = frame.gameObject.AddComponent<AspectRatioFitter>();
            aspect.aspectMode = AspectRatioFitter.AspectMode.FitInParent;
            aspect.aspectRatio = 1f;

            Image stage = Img("Stage", frame, null, InkBlue);
            Stretch(stage.rectTransform, 24f, 24f, 24f, 24f);
            Image vignette = Img("Vignette", frame, kit.vignette, Color.white);
            Stretch(vignette.rectTransform, 24f, 24f, 24f, 24f);
            Image pedestal = Img("Pedestal", frame, kit.pedestal, Color.white);
            SetAnchors(pedestal.rectTransform, 0.2f, 0f, 0.8f, 0f);
            pedestal.rectTransform.pivot = new Vector2(0.5f, 0f);
            pedestal.rectTransform.anchoredPosition = new Vector2(0f, 46f);
            pedestal.rectTransform.sizeDelta = new Vector2(0f, 40f);
            Image portraitImage = Img("Portrait", frame, null, Color.white);
            SetAnchors(portraitImage.rectTransform, 0.1f, 0.12f, 0.9f, 0.92f);
            portraitImage.preserveAspect = true;
            DossierPortrait portrait = portraitImage.gameObject.AddComponent<DossierPortrait>();
            var portraitSo = new SerializedObject(portrait);
            Set(portraitSo, "image", portraitImage);
            portraitSo.ApplyModifiedPropertiesWithoutUndo();

            Image border = Img("Border", frame, kit.photoFrame, Color.white, Image.Type.Sliced, 1.25f);
            Stretch(border.rectTransform, 0f, 0f, 0f, 0f);

            if (tape)
            {
                Image tapeLeft = Img("TapeLeft", frame, kit.tapeShort, Color.white);
                Place(tapeLeft.rectTransform, new Vector2(0f, 1f), new Vector2(0.5f, 0.5f), new Vector2(22f, -18f), Pixels(kit.tapeShort));
                tapeLeft.rectTransform.localRotation = Quaternion.Euler(0f, 0f, 40f);
                Image tapeRight = Img("TapeRight", frame, kit.tapeShort, Color.white);
                Place(tapeRight.rectTransform, new Vector2(1f, 1f), new Vector2(0.5f, 0.5f), new Vector2(-22f, -18f), Pixels(kit.tapeShort));
                tapeRight.rectTransform.localRotation = Quaternion.Euler(0f, 0f, -40f);
            }
            else
            {
                Vector2[] anchors = { new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(0f, 0f), new Vector2(1f, 0f) };
                Vector3[] flips = { new Vector3(1f, 1f, 1f), new Vector3(-1f, 1f, 1f), new Vector3(1f, -1f, 1f), new Vector3(-1f, -1f, 1f) };
                string[] names = { "CornerTL", "CornerTR", "CornerBL", "CornerBR" };
                for (int i = 0; i < anchors.Length; i++)
                {
                    Image corner = Img(names[i], frame, kit.photoCorner, Color.white);
                    Place(corner.rectTransform, anchors[i], new Vector2(0f, 1f), new Vector2(anchors[i].x > 0f ? 6f : -6f, anchors[i].y > 0f ? 6f : -6f), Pixels(kit.photoCorner));
                    corner.rectTransform.pivot = new Vector2(0f, 1f);
                    corner.rectTransform.localScale = flips[i];
                }
            }

            return new PhotoParts { frame = frame, stage = stage, pedestal = pedestal, portrait = portrait };
        }

        private struct DetailParts
        {
            public Image icon;
            public Image pip;
            public TMP_Text name;
            public TMP_Text meta;
            public TMP_Text stats;
            public TMP_Text effect;
            public TMP_Text footer;
        }

        /// <summary>An index-card move details card: type icon and name, type and role, stats, effect, and a footer line.</summary>
        private static DetailParts BuildDetailCard(Transform card, Kit kit, string placeholderName, string placeholderEffect)
        {
            var parts = new DetailParts();
            parts.icon = Img("TypeIcon", card, null, Color.white);
            Place(parts.icon.rectTransform, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(22f, -46f), new Vector2(42f, 42f));
            parts.name = Label("Name", card, placeholderName, false, 24f, InkDark, TextAlignmentOptions.MidlineLeft, kit, FontStyles.Bold);
            TopBand(parts.name.rectTransform, 46f, 42f, 74f, 44f);
            AutoSize(parts.name, 16f, 24f);
            parts.pip = Img("RarityPip", card, null, Color.white);
            Place(parts.pip.rectTransform, new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(-24f, -60f), new Vector2(14f, 14f));
            parts.meta = Label("Meta", card, "", true, 15f, InkGreen, TextAlignmentOptions.TopLeft, kit);
            TopBand(parts.meta.rectTransform, 96f, 22f, 22f, 22f);
            parts.stats = Label("Stats", card, "", true, 15f, InkTeal, TextAlignmentOptions.TopLeft, kit);
            TopBand(parts.stats.rectTransform, 122f, 22f, 22f, 22f);
            Image rule = Img("Rule", card, kit.ruleDotted, new Color(InkGreen.r, InkGreen.g, InkGreen.b, 0.8f), Image.Type.Tiled, 2f);
            TopBand(rule.rectTransform, 152f, 6f, 22f, 22f);
            parts.effect = Label("Effect", card, placeholderEffect, true, 17f, InkTeal, TextAlignmentOptions.TopLeft, kit, wrap: true);
            Stretch(parts.effect.rectTransform, 22f, 66f, 22f, 166f);
            AutoSize(parts.effect, 12f, 17f);
            parts.footer = Label("Footer", card, "", false, 16f, InkGreen, TextAlignmentOptions.BottomLeft, kit, FontStyles.Bold, wrap: true);
            BottomBand(parts.footer.rectTransform, 16f, 46f, 22f, 22f);
            AutoSize(parts.footer, 12f, 16f);
            return parts;
        }

        /// <summary>A Growth-style XP bar (track, fill, outline) laid out as a row; returns the fill image.</summary>
        private static Image BuildBar(Transform parent, string name, Kit kit, float height)
        {
            RectTransform holder = Node(name, parent);
            Le(holder.gameObject, prefH: height);
            RectTransform track = Img("Track", holder, kit.bar, BarTrack, Image.Type.Sliced, 0.2f).rectTransform;
            Stretch(track, 10f, 0f, 10f, 0f);
            Image fill = Img("Fill", track, kit.bar, BarFill, Image.Type.Sliced, 0.2f);
            Stretch(fill.rectTransform, 0f, 0f, 0f, 0f);
            fill.rectTransform.anchorMax = new Vector2(0.35f, 1f);
            Image outline = Img("Outline", holder, kit.barOutline, Sage, Image.Type.Sliced, 0.2f);
            Stretch(outline.rectTransform, 2f, -8f, 2f, -8f);
            return fill;
        }

        // ── Rows ────────────────────────────────────────────────────────────────

        /// <summary>
        /// A loadout slot: an index card with its slot number, the move, an AT CAPTURE stamp for the move the Chainling
        /// had when it was caught, and a chip (SWAP, 2 SLOTS).
        /// </summary>
        private static DossierRowView BuildSlotRow(Transform parent, Kit kit)
        {
            RowParts row = BeginRow(parent, "SlotTemplate", kit.indexCard, Color.white, 1.5f, 84f, new RectOffset(16, 14, 20, 6));
            row.value = Label("Slot", row.root, "SLOT 1", true, 15f, InkGreen, TextAlignmentOptions.MidlineLeft, kit);
            Le(row.value.gameObject, prefW: 70f, prefH: 40f);
            AddPip(row);
            AddIcon(row, 40f);
            AddTextStack(row, kit, 21f, 14f);
            RectTransform stampSlot = Node("StampSlot", row.root);
            Le(stampSlot.gameObject, prefW: 150f, prefH: 44f);
            row.stamp = BuildStamp(stampSlot, "AtCapture", DossierCopy.MoveAtCaptureStamp, InkBlue, 14f, -4f, 0.95f, kit);
            // Nudged left: with the chip hidden this column ends at the card's edge.
            Place((RectTransform)row.stamp.transform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-10f, 0f), Vector2.zero);
            row.stamp.gameObject.SetActive(false);
            AddChip(row, kit, 112f);
            AddLock(row, kit);
            return FinishRow(row, kit);
        }

        /// <summary>A move row on sage, like the Growth rows; LEARN adds a signature stamp column and a chance column.</summary>
        private static DossierRowView BuildMoveRow(Transform parent, string name, Kit kit, bool stampColumn, bool valueColumn)
        {
            RowParts row = BeginRow(parent, name, kit.row, Sage, 0.2f, 72f, new RectOffset(16, 14, 6, 6));
            AddPip(row);
            AddIcon(row, 40f);
            AddTextStack(row, kit, 21f, 14f);
            if (stampColumn)
            {
                RectTransform slot = Node("StampSlot", row.root);
                Le(slot.gameObject, prefW: 150f, prefH: 44f);
                row.stamp = BuildStamp(slot, "Signature", "SIGNATURE", InkRed, 14f, -6f, 0.95f, kit);
                Place((RectTransform)row.stamp.transform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, Vector2.zero);
            }

            if (valueColumn)
            {
                row.value = Label("Chance", row.root, "0%", false, 24f, InkDark, TextAlignmentOptions.MidlineRight, kit, FontStyles.Bold);
                Le(row.value.gameObject, prefW: 92f, prefH: 40f);
            }

            AddChip(row, kit, valueColumn ? 100f : 128f);
            AddLock(row, kit);
            return FinishRow(row, kit);
        }

        /// <summary>A style option row: slot name, arrow ends for touch, the option filed now, its counter and a CHANGED chip.</summary>
        private static DossierRowView BuildOptionRow(Transform parent, Kit kit)
        {
            RowParts row = BeginRow(parent, "OptionTemplate", kit.row, Sage, 0.2f, 64f, new RectOffset(16, 12, 4, 4));
            row.title = Label("Slot", row.root, "VARIANT", false, 18f, InkDark, TextAlignmentOptions.MidlineLeft, kit, FontStyles.Bold);
            Le(row.title.gameObject, prefW: 150f, prefH: 40f);
            row.previous = AddArrow(row, kit, kit.chevronLeft, "Previous", -1);
            row.value = Label("Option", row.root, "Default", false, 20f, InkDark, TextAlignmentOptions.Center, kit);
            Le(row.value.gameObject, flexW: 1f, prefH: 40f);
            AutoSize(row.value, 14f, 20f);
            row.next = AddArrow(row, kit, kit.chevronRight, "Next", 1);
            row.meta = Label("Counter", row.root, "ONLY OPTION", true, 13f, InkDark, TextAlignmentOptions.MidlineRight, kit);
            Le(row.meta.gameObject, prefW: 190f, prefH: 40f);
            AddChip(row, kit, 108f);
            AddLock(row, kit);
            return FinishRow(row, kit);
        }

        /// <summary>A loadout chip on the Summary page: type icon, move name, rarity pip. Display only.</summary>
        private static DossierRowView BuildLoadoutChip(Transform parent, Kit kit)
        {
            Image background = Img("ChipTemplate", parent, kit.row, Mint, Image.Type.Sliced, 0.32f);
            GameObject root = background.gameObject;
            Hlg(root, 8f, new RectOffset(10, 10, 4, 4), TextAnchor.MiddleLeft);
            Image icon = Img("TypeIcon", root.transform, null, Color.white);
            Le(icon.gameObject, prefW: 28f, prefH: 28f);
            icon.preserveAspect = true;
            TMP_Text title = Label("Name", root.transform, "Move", false, 17f, InkDark, TextAlignmentOptions.MidlineLeft, kit);
            Le(title.gameObject, flexW: 1f, prefH: 30f);
            AutoSize(title, 12f, 17f);
            Image pip = Img("RarityPip", root.transform, null, Color.white);
            Le(pip.gameObject, prefW: 10f, prefH: 10f);
            DossierRowView view = root.AddComponent<DossierRowView>();
            var so = new SerializedObject(view);
            Set(so, "background", background);
            Set(so, "icon", icon);
            Set(so, "pip", pip);
            Set(so, "title", title);
            so.ApplyModifiedPropertiesWithoutUndo();
            root.SetActive(false);
            return view;
        }

        private sealed class RowParts
        {
            public RectTransform root;
            public Image background;
            public Button button;
            public Image icon;
            public Image pip;
            public TMP_Text title;
            public TMP_Text meta;
            public TMP_Text value;
            public TMP_Text chip;
            public Image chipBackground;
            public DossierStamp stamp;
            public GameObject lockMark;
            public DossierArrowZone previous;
            public DossierArrowZone next;
        }

        private static RowParts BeginRow(Transform parent, string name, Sprite sprite, Color color, float ppm, float height, RectOffset padding)
        {
            Image background = Img(name, parent, sprite, color, Image.Type.Sliced, ppm);
            background.raycastTarget = true;
            GameObject root = background.gameObject;
            Button button = root.AddComponent<Button>();
            button.transition = Selectable.Transition.None;
            button.targetGraphic = background;
            button.navigation = new Navigation { mode = Navigation.Mode.Explicit };
            Le(root, minH: Mathf.Min(64f, height), prefH: height, flexW: 1f);
            Hlg(root, 12f, padding, TextAnchor.MiddleLeft);
            return new RowParts { root = background.rectTransform, background = background, button = button };
        }

        private static void AddIcon(RowParts row, float size)
        {
            row.icon = Img("TypeIcon", row.root, null, Color.white);
            row.icon.preserveAspect = true;
            Le(row.icon.gameObject, prefW: size, prefH: size);
        }

        private static void AddTextStack(RowParts row, Kit kit, float titleSize, float metaSize)
        {
            RectTransform stack = Node("Text", row.root);
            Le(stack.gameObject, flexW: 1f, prefH: 52f);
            Vlg(stack.gameObject, 0f, new RectOffset(0, 0, 0, 0), TextAnchor.MiddleLeft);
            row.title = Label("Title", stack, "Move", false, titleSize, InkDark, TextAlignmentOptions.BottomLeft, kit);
            Le(row.title.gameObject, prefH: 28f);
            AutoSize(row.title, 14f, titleSize);
            row.meta = Label("Meta", stack, "Melee  ·  Common", true, metaSize, InkTeal, TextAlignmentOptions.TopLeft, kit);
            Le(row.meta.gameObject, prefH: 20f);
        }

        private static void AddPip(RowParts row)
        {
            row.pip = Img("RarityPip", row.root, null, Color.white);
            Le(row.pip.gameObject, prefW: 12f, prefH: 12f);
        }

        private static void AddChip(RowParts row, Kit kit, float width)
        {
            Image back = Img("Chip", row.root, kit.row, InkTeal, Image.Type.Sliced, 0.3f);
            Le(back.gameObject, prefW: width, prefH: 32f);
            row.chipBackground = back;
            row.chip = Label("Label", back.transform, "FREE", false, 15f, Mint, TextAlignmentOptions.Center, kit, FontStyles.Bold);
            Stretch(row.chip.rectTransform, 6f, 2f, 6f, 2f);
            AutoSize(row.chip, 10f, 15f);
        }

        private static void AddLock(RowParts row, Kit kit)
        {
            Image padlock = Img("Lock", row.root, kit.padlock, InkPlum);
            Le(padlock.gameObject, prefW: 20f, prefH: 25f);
            padlock.preserveAspect = true;
            row.lockMark = padlock.gameObject;
            padlock.gameObject.SetActive(false);
        }

        private static DossierArrowZone AddArrow(RowParts row, Kit kit, Sprite sprite, string name, int step)
        {
            Image arrow = Img(name, row.root, sprite, InkDark);
            arrow.raycastTarget = true;
            arrow.preserveAspect = true;
            Le(arrow.gameObject, prefW: 30f, prefH: 44f);
            DossierArrowZone zone = arrow.gameObject.AddComponent<DossierArrowZone>();
            var so = new SerializedObject(zone);
            so.FindProperty("step").intValue = step;
            so.ApplyModifiedPropertiesWithoutUndo();
            return zone;
        }

        private static DossierRowView FinishRow(RowParts row, Kit kit)
        {
            Image focus = Img("FocusFrame", row.root, kit.outline, FocusInk, Image.Type.Sliced, 0.35f);
            Le(focus.gameObject, ignore: true);
            Stretch(focus.rectTransform, -6f, -6f, -6f, -6f);
            focus.enabled = false;
            MenuSelectableFocusVisual visual = row.root.gameObject.AddComponent<MenuSelectableFocusVisual>();
            var focusSo = new SerializedObject(visual);
            Set(focusSo, "focusFrame", focus);
            focusSo.FindProperty("focusColor").colorValue = FocusInk;
            focusSo.ApplyModifiedPropertiesWithoutUndo();

            DossierRowView view = row.root.gameObject.AddComponent<DossierRowView>();
            var so = new SerializedObject(view);
            Set(so, "button", row.button);
            Set(so, "background", row.background);
            Set(so, "icon", row.icon);
            Set(so, "pip", row.pip);
            Set(so, "title", row.title);
            Set(so, "meta", row.meta);
            Set(so, "value", row.value);
            Set(so, "chip", row.chip);
            Set(so, "chipBackground", row.chipBackground);
            Set(so, "stamp", row.stamp);
            Set(so, "lockMark", row.lockMark);
            Set(so, "previousArrow", row.previous);
            Set(so, "nextArrow", row.next);
            so.ApplyModifiedPropertiesWithoutUndo();
            row.root.gameObject.SetActive(false);
            return view;
        }

        /// <summary>A footer-style button cloned from BACK so SAVE and REVERT match it, with an outline focus frame.</summary>
        private static Button BuildActionButton(Transform parent, Transform back, string name, string label, Sprite sprite, Kit kit)
        {
            GameObject go;
            if (back != null)
            {
                go = Object.Instantiate(back.gameObject, parent);
                MenuSelectableFocusVisual old = go.GetComponent<MenuSelectableFocusVisual>();
                if (old != null)
                    Object.DestroyImmediate(old);
                Transform oldFrame = go.transform.Find("FocusFrame");
                if (oldFrame != null)
                    Object.DestroyImmediate(oldFrame.gameObject);
            }
            else
            {
                Image image = Img(name, parent, sprite, Color.white, Image.Type.Sliced, 0.2f);
                go = image.gameObject;
                go.AddComponent<Button>().targetGraphic = image;
                Label("Label", go.transform, label, false, 30f, InkDark, TextAlignmentOptions.Center, kit, FontStyles.Bold);
            }

            go.name = name;
            Image background = go.GetComponent<Image>();
            if (background != null && sprite != null)
                background.sprite = sprite;
            TMP_Text text = go.GetComponentInChildren<TMP_Text>(true);
            if (text != null)
            {
                text.text = label;
                text.fontSize = 30f;
                if (text.font == kit.sans)
                    text.fontSharedMaterial = kit.stampInk;
            }

            LayoutElement element = go.GetComponent<LayoutElement>() ?? go.AddComponent<LayoutElement>();
            element.preferredHeight = 68f;
            element.minHeight = 64f;
            element.flexibleWidth = 1f;
            Button button = go.GetComponent<Button>();
            button.navigation = new Navigation { mode = Navigation.Mode.Explicit };
            button.onClick.RemoveAllListeners();

            Image focus = Img("FocusFrame", go.transform, kit.outline, FocusInk, Image.Type.Sliced, 0.35f);
            Stretch(focus.rectTransform, -7f, -7f, -7f, -7f);
            focus.enabled = false;
            MenuSelectableFocusVisual visual = go.AddComponent<MenuSelectableFocusVisual>();
            var so = new SerializedObject(visual);
            Set(so, "focusFrame", focus);
            so.FindProperty("focusColor").colorValue = FocusInk;
            so.ApplyModifiedPropertiesWithoutUndo();
            return button;
        }

        // ── Stamps and fields ───────────────────────────────────────────────────

        /// <summary>
        /// A rubber stamp: double-ruled frame around stamped text, sized to the text, at an angle. With a backing it is
        /// stamped on a small paper label, so it stays readable over a photo.
        /// </summary>
        private static DossierStamp BuildStamp(Transform parent, string name, string text, Color ink, float fontSize, float angle, float alpha, Kit kit, bool backing = false)
        {
            Color faded = new Color(ink.r, ink.g, ink.b, alpha);
            RectTransform root = Node(name, parent);
            if (backing)
            {
                Image paper = Img("Backing", root, kit.row, Mint, Image.Type.Sliced, 0.3f);
                Le(paper.gameObject, ignore: true);
                Stretch(paper.rectTransform, 2f, 2f, 2f, 2f);
            }

            // At 2.4x the double rule is 10 units deep, so the padding keeps the wording clear of it.
            Image frame = Img("Frame", root, kit.stampFrame, faded, Image.Type.Sliced, 2.4f);
            Le(frame.gameObject, ignore: true);
            Stretch(frame.rectTransform, 0f, 0f, 0f, 0f);
            int padX = Mathf.RoundToInt(16f + fontSize * 0.5f);
            int padY = Mathf.RoundToInt(13f + fontSize * 0.15f);
            Hlg(root.gameObject, 0f, new RectOffset(padX, padX, padY, padY), TextAnchor.MiddleCenter);
            ContentSizeFitter fitter = root.gameObject.AddComponent<ContentSizeFitter>();
            fitter.horizontalFit = ContentSizeFitter.FitMode.PreferredSize;
            fitter.verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            Le(root.gameObject, ignore: true);
            TMP_Text label = Label("Text", root, text, false, fontSize, faded, TextAlignmentOptions.Center, kit, FontStyles.Bold);
            label.characterSpacing = 6f;
            root.localRotation = Quaternion.Euler(0f, 0f, angle);
            DossierStamp stamp = root.gameObject.AddComponent<DossierStamp>();
            var so = new SerializedObject(stamp);
            Set(so, "frame", frame);
            Set(so, "label", label);
            so.ApplyModifiedPropertiesWithoutUndo();
            return stamp;
        }

        /// <summary>A form field: small typed label, the value, and a dotted line under it.</summary>
        private static TMP_Text Field(Transform parent, string name, string label, Kit kit, out Image icon, bool withIcon = false)
        {
            RectTransform field = Node(name, parent);
            Le(field.gameObject, flexW: 1f, prefH: 60f);
            TMP_Text tag = Label("Label", field, label, true, 14f, InkGreen, TextAlignmentOptions.TopLeft, kit);
            TopBand(tag.rectTransform, 0f, 18f);
            icon = null;
            float valueLeft = 0f;
            if (withIcon)
            {
                icon = Img("Icon", field, null, Color.white);
                icon.preserveAspect = true;
                Place(icon.rectTransform, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(0f, -20f), new Vector2(32f, 32f));
                valueLeft = 40f;
            }

            TMP_Text value = Label("Value", field, "—", false, 22f, InkDark, TextAlignmentOptions.MidlineLeft, kit);
            TopBand(value.rectTransform, 20f, 32f, valueLeft, 0f);
            AutoSize(value, 14f, 22f);
            Image rule = Img("Rule", field, kit.ruleDotted, new Color(InkGreen.r, InkGreen.g, InkGreen.b, 0.85f), Image.Type.Tiled, 2f);
            TopBand(rule.rectTransform, 54f, 6f);
            return value;
        }

        // ── Low-level helpers ───────────────────────────────────────────────────

        private static RectTransform Node(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.layer = parent.gameObject.layer;
            go.transform.SetParent(parent, false);
            return (RectTransform)go.transform;
        }

        private static Image Img(string name, Transform parent, Sprite sprite, Color color, Image.Type type = Image.Type.Simple, float ppm = 1f)
        {
            RectTransform rect = Node(name, parent);
            rect.gameObject.AddComponent<CanvasRenderer>();
            Image image = rect.gameObject.AddComponent<Image>();
            image.sprite = sprite;
            image.color = color;
            image.type = sprite != null ? type : Image.Type.Simple;
            image.pixelsPerUnitMultiplier = ppm;
            image.raycastTarget = false;
            return image;
        }

        private static TMP_Text Label(
            string name,
            Transform parent,
            string text,
            bool typed,
            float size,
            Color color,
            TextAlignmentOptions alignment,
            Kit kit,
            FontStyles style = FontStyles.Normal,
            bool wrap = false)
        {
            RectTransform rect = Node(name, parent);
            rect.gameObject.AddComponent<CanvasRenderer>();
            TextMeshProUGUI label = rect.gameObject.AddComponent<TextMeshProUGUI>();
            label.font = typed ? kit.mono : kit.sans;
            label.fontSharedMaterial = typed ? kit.typedInk : kit.stampInk;
            label.text = text ?? "";
            label.fontSize = size;
            label.color = color;
            label.alignment = alignment;
            label.fontStyle = style;
            label.textWrappingMode = wrap ? TextWrappingModes.Normal : TextWrappingModes.NoWrap;
            // PixeloidSans has no glyph TMP accepts for an ellipsis (it warns and truncates), so only typed labels use one.
            label.overflowMode = !wrap && typed ? TextOverflowModes.Ellipsis : TextOverflowModes.Truncate;
            label.raycastTarget = false;
            label.richText = true;
            return label;
        }

        private static void AutoSize(TMP_Text label, float min, float max)
        {
            label.enableAutoSizing = true;
            label.fontSizeMin = min;
            label.fontSizeMax = max;
        }

        private static void SetAnchors(RectTransform rect, float minX, float minY, float maxX, float maxY)
        {
            rect.anchorMin = new Vector2(minX, minY);
            rect.anchorMax = new Vector2(maxX, maxY);
            rect.pivot = new Vector2(0.5f, 0.5f);
            rect.offsetMin = Vector2.zero;
            rect.offsetMax = Vector2.zero;
        }

        /// <summary>Fills the parent, inset by left, bottom, right, top.</summary>
        private static void Stretch(RectTransform rect, float left, float bottom, float right, float top)
        {
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.pivot = new Vector2(0.5f, 0.5f);
            rect.offsetMin = new Vector2(left, bottom);
            rect.offsetMax = new Vector2(-right, -top);
        }

        /// <summary>A band across the top of the parent, <paramref name="top"/> down, <paramref name="height"/> tall.</summary>
        private static void TopBand(RectTransform rect, float top, float height, float left = 0f, float right = 0f)
        {
            rect.anchorMin = new Vector2(0f, 1f);
            rect.anchorMax = new Vector2(1f, 1f);
            rect.pivot = new Vector2(0.5f, 1f);
            rect.offsetMin = new Vector2(left, -top - height);
            rect.offsetMax = new Vector2(-right, -top);
        }

        private static void BottomBand(RectTransform rect, float bottom, float height, float left = 0f, float right = 0f)
        {
            rect.anchorMin = new Vector2(0f, 0f);
            rect.anchorMax = new Vector2(1f, 0f);
            rect.pivot = new Vector2(0.5f, 0f);
            rect.offsetMin = new Vector2(left, bottom);
            rect.offsetMax = new Vector2(-right, bottom + height);
        }

        private static void Place(RectTransform rect, Vector2 anchor, Vector2 pivot, Vector2 position, Vector2 size)
        {
            rect.anchorMin = anchor;
            rect.anchorMax = anchor;
            rect.pivot = pivot;
            rect.anchoredPosition = position;
            if (size != Vector2.zero)
                rect.sizeDelta = size;
        }

        /// <summary>A kit sprite's size at the dossier pixel scale (or a custom canvas-units-per-pixel).</summary>
        private static Vector2 Pixels(Sprite sprite, float unitsPerPixel = ArtPixel)
        {
            return sprite != null ? sprite.rect.size * unitsPerPixel : new Vector2(40f, 40f);
        }

        private static LayoutElement Le(
            GameObject go,
            float prefH = -1f,
            float prefW = -1f,
            float flexW = -1f,
            float flexH = -1f,
            float minH = -1f,
            bool ignore = false)
        {
            LayoutElement element = go.GetComponent<LayoutElement>() ?? go.AddComponent<LayoutElement>();
            element.preferredHeight = prefH;
            element.preferredWidth = prefW;
            element.flexibleWidth = flexW;
            element.flexibleHeight = flexH;
            element.minHeight = minH;
            element.ignoreLayout = ignore;
            return element;
        }

        private static VerticalLayoutGroup Vlg(GameObject go, float spacing, RectOffset padding, TextAnchor alignment, bool expandH = false)
        {
            VerticalLayoutGroup group = go.AddComponent<VerticalLayoutGroup>();
            group.spacing = spacing;
            group.padding = padding;
            group.childAlignment = alignment;
            group.childControlWidth = true;
            group.childControlHeight = true;
            group.childForceExpandWidth = true;
            group.childForceExpandHeight = expandH;
            return group;
        }

        private static HorizontalLayoutGroup Hlg(GameObject go, float spacing, RectOffset padding, TextAnchor alignment, bool expandW = false, bool expandH = false)
        {
            HorizontalLayoutGroup group = go.AddComponent<HorizontalLayoutGroup>();
            group.spacing = spacing;
            group.padding = padding;
            group.childAlignment = alignment;
            group.childControlWidth = true;
            group.childControlHeight = true;
            group.childForceExpandWidth = expandW;
            group.childForceExpandHeight = expandH;
            return group;
        }

        private static void Set(SerializedObject so, string property, Object value)
        {
            SerializedProperty prop = so.FindProperty(property);
            if (prop == null)
            {
                Debug.LogWarning($"[ChainlingDossierPagesAuthoring] {so.targetObject.GetType().Name} has no field '{property}'.");
                return;
            }

            prop.objectReferenceValue = value;
        }

        private static void SetArray(SerializedObject so, string property, Object[] values)
        {
            SerializedProperty prop = so.FindProperty(property);
            if (prop == null)
                return;
            prop.arraySize = values.Length;
            for (int i = 0; i < values.Length; i++)
                prop.GetArrayElementAtIndex(i).objectReferenceValue = values[i];
        }

        private static Sprite SpriteAt(string path)
        {
            return AssetDatabase.LoadAllAssetsAtPath(path).OfType<Sprite>().FirstOrDefault();
        }

        /// <summary>An animation folder's sprites in frame order, by the number that ends each file name.</summary>
        private static Sprite[] FramesIn(string folder)
        {
            return AssetDatabase.FindAssets("t:Sprite", new[] { folder })
                .Select(guid => AssetDatabase.GUIDToAssetPath(guid))
                .Distinct()
                .OrderBy(FrameNumber)
                .ThenBy(path => path, System.StringComparer.Ordinal)
                .Select(SpriteAt)
                .Where(sprite => sprite != null)
                .ToArray();
        }

        private static int FrameNumber(string path)
        {
            string name = System.IO.Path.GetFileNameWithoutExtension(path);
            int start = name.Length;
            while (start > 0 && char.IsDigit(name[start - 1]))
                start--;
            return start < name.Length && int.TryParse(name.Substring(start), out int number) ? number : int.MaxValue;
        }

        /// <summary>
        /// Makes a pencil mark draw itself in from <paramref name="frames"/>. The image shows the last frame, the finished
        /// mark, so the prefab looks as the page does at rest.
        /// </summary>
        private static DossierPencilMark PencilMark(Image image, Sprite[] frames)
        {
            var mark = image.gameObject.AddComponent<DossierPencilMark>();
            var so = new SerializedObject(mark);
            SetArray(so, "frames", frames);
            so.ApplyModifiedPropertiesWithoutUndo();
            if (frames.Length > 0)
                image.sprite = frames[frames.Length - 1];
            return mark;
        }

        private static Color Hex(int rgb)
        {
            return new Color(((rgb >> 16) & 0xFF) / 255f, ((rgb >> 8) & 0xFF) / 255f, (rgb & 0xFF) / 255f, 1f);
        }
    }
}
#endif
