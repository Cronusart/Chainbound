using System;
using System.Collections.Generic;
using System.Linq;
using Chainbound.Combat;
using NUnit.Framework;
using SignalJam.UI.MenuNavigation;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

public sealed class ChainlingDossierCopyTests
{
    [TestCase(5, "S")]
    [TestCase(4, "A")]
    [TestCase(3, "B")]
    [TestCase(2, "B")]
    [TestCase(1, "C")]
    [TestCase(0, "C")]
    [TestCase(-1, "C")]
    [TestCase(-2, "D")]
    [TestCase(-3, "D")]
    [TestCase(-4, "F")]
    [TestCase(-5, "F")]
    public void Grade_FollowsTheReportCardBands(int iv, string grade)
    {
        Assert.That(DossierCopy.Grade(iv), Is.EqualTo(grade));
    }

    [Test]
    public void OverallGrade_GradesTheIvTotal()
    {
        Assert.That(DossierCopy.OverallGrade(new[] { 5, 5, 5, 5, 5, 5 }), Is.EqualTo("S"), "Only a perfect roll is an overall S.");
        Assert.That(DossierCopy.OverallGrade(new[] { 5, 5, 5, 5, 5, 4 }), Is.EqualTo("A"));
        Assert.That(DossierCopy.OverallGrade(new[] { 5, 5, 5, 5, 0, 0 }), Is.EqualTo("A"));
        Assert.That(DossierCopy.OverallGrade(new[] { 5, 5, 5, 5, 5 }), Is.EqualTo("A"), "Five stats can't make a perfect nature.");
        Assert.That(DossierCopy.OverallGrade(new[] { 2, 2, 2, 2, 2, 2 }), Is.EqualTo("A"));
        Assert.That(DossierCopy.OverallGrade(new[] { 2, 2, 2, 2, 2, 1 }), Is.EqualTo("B"));
        Assert.That(DossierCopy.OverallGrade(new[] { 1, 1, 1, 1, 1, 0 }), Is.EqualTo("B"));
        Assert.That(DossierCopy.OverallGrade(new[] { 0, 0, 0, 0, 0, 4 }), Is.EqualTo("C"));
        Assert.That(DossierCopy.OverallGrade(new[] { -1, -1, -1, -1, 0, 0 }), Is.EqualTo("C"));
        Assert.That(DossierCopy.OverallGrade(new[] { -2, -1, -1, -1, 0, 0 }), Is.EqualTo("D"));
        Assert.That(DossierCopy.OverallGrade(new[] { -2, -2, -2, -2, -2, -2 }), Is.EqualTo("F"));
        Assert.That(DossierCopy.OverallGrade(null), Is.EqualTo("C"));
    }

    [Test]
    public void SGrade_IsAMaxRollInPrizeBlue()
    {
        Assert.That(DossierCopy.Grade(CombatConstants.IV_MAX), Is.EqualTo("S"), "Only a max roll is an S.");
        Assert.That(DossierCopy.Grade(CombatConstants.IV_MAX - 1), Is.EqualTo("A"));
        Assert.That(DossierInk.ForGrade("S"), Is.EqualTo(DossierInk.Blue));
        Assert.That(DossierCopy.GradeVerdict("S"), Is.EqualTo("Top of the class"));
    }

    [Test]
    public void FileLine_PadsTheSpeciesNumberAndCountsPages()
    {
        Assert.That(DossierCopy.FileLine(7, 2), Is.EqualTo("NO. 007  ·  PG 2/5"));
        Assert.That(DossierCopy.FileLine(0, 3), Is.EqualTo("PG 3/5"));
    }

    [Test]
    public void XpToNext_NamesTheNextStarOrMastery()
    {
        Assert.That(DossierCopy.XpToNext(3, 120, false), Is.EqualTo("120 XP TO STAR 4"));
        Assert.That(DossierCopy.XpToNext(CombatConstants.STAR_MAX, 40, false), Is.EqualTo("40 XP TO MASTERY"));
        Assert.That(DossierCopy.XpToNext(CombatConstants.STAR_MAX, 0, true), Does.StartWith("MASTERED"));
    }

    [Test]
    public void NextSlotNote_StopsOnceEverySlotIsOpen()
    {
        Assert.That(DossierCopy.NextSlotNote(0), Does.StartWith("+1 SLOT AT CYCLE"));
        int cyclesToMax = MoveLoadoutSlotRules.MaxMoveSlots - MoveLoadoutSlotRules.BaseMoveSlots;
        Assert.That(DossierCopy.NextSlotNote(cyclesToMax), Is.Empty);
    }

    [Test]
    public void DontFitNote_IsEmptySingularOrPlural()
    {
        Assert.That(DossierCopy.DontFitNote(0, ChainlingType.Frozen), Is.Empty);
        Assert.That(DossierCopy.DontFitNote(1, ChainlingType.Frozen), Does.StartWith("+1 more owned move doesn't"));
        Assert.That(DossierCopy.DontFitNote(3, ChainlingType.Frozen), Does.StartWith("+3 more owned moves don't"));
    }

    [Test]
    public void OptionMeta_CountsOwnedOptionsAndLockedOnes()
    {
        Assert.That(DossierCopy.OptionMeta(0, 1, 0), Is.EqualTo("ONLY OPTION"));
        Assert.That(DossierCopy.OptionMeta(1, 3, 0), Is.EqualTo("2/3"));
        Assert.That(DossierCopy.OptionMeta(0, 1, 2), Is.EqualTo("+2 LOCKED"));
        Assert.That(DossierCopy.OptionMeta(0, 2, 1), Is.EqualTo("1/2  ·  +1 LOCKED"));
    }

    [Test]
    public void OwnerChip_ShortensLongNames()
    {
        Assert.That(DossierCopy.OwnerChip("Kai"), Is.EqualTo("ON KAI"));
        Assert.That(DossierCopy.OwnerChip("Supercalifragilistic"), Is.EqualTo("ON SUPERCALI…"));
        Assert.That(DossierCopy.OwnerChip(""), Is.EqualTo("ON ANOTHER"));
    }
}

/// <summary>
/// Opens the authored dossier against the Chainlings test harness in a temporary scene and checks what each redesigned
/// page shows: Summary grades, the Moves fit filter, the Learn odds, and Style cycling with revert.
/// </summary>
public sealed class ChainlingDossierPagesTests
{
    private const string DossierPath = "Assets/Prefabs/UI/PlayerMenu/ChainlingDetailView.prefab";

    private Scene previousScene;
    private Scene tempScene;
    private bool createdScene;
    private ChainlingsMenuTestHarness harness;
    private GameObject dossier;
    private SpeciesDatabaseSO speciesDb;
    private MoveDatabaseSO moveDb;

    [SetUp]
    public void SetUp()
    {
        // Work in an untitled scratch scene. A second untitled scene would make Unity ask to save the open scenes,
        // so an existing one (a runner's own scratch scene) is reused.
        previousScene = SceneManager.GetActiveScene();
        tempScene = FindUntitledScene();
        createdScene = !tempScene.IsValid();
        if (createdScene)
            tempScene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Additive);
        SceneManager.SetActiveScene(tempScene);

        speciesDb = Load<SpeciesDatabaseSO>("t:SpeciesDatabaseSO");
        moveDb = Load<MoveDatabaseSO>("t:MoveDatabaseSO");
        var visualDb = Load<CombatVisualDatabaseSO>("t:CombatVisualDatabaseSO");
        var identityDb = Load<ChainlingVisualIdentityDatabaseSO>("t:ChainlingVisualIdentityDatabaseSO");
        ProgressionConfigSO progression = BalanceConfigRuntime.Progression;

        harness = new GameObject("Harness").AddComponent<ChainlingsMenuTestHarness>();
        harness.Configure(speciesDb, visualDb, identityDb, moveDb, progression);
        harness.ApplyGenerationSettings(1337, 8, 3, 24, false, true, true, true);
        harness.RegenerateTestRoster();

        dossier = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(DossierPath));
        var screen = dossier.GetComponent<ChainlingDetailScreen>();
        // Production screens refuse harness providers; the harness scenes switch the screen to Harness mode.
        screen.SetDataSourceMode(ChainlingsDataSourceMode.Harness);
        screen.Configure(null, speciesDb, visualDb, identityDb, moveDb, progression, harness, harness, harness, harness, harness);
    }

    [TearDown]
    public void TearDown()
    {
        if (dossier != null)
            Object.DestroyImmediate(dossier);
        if (harness != null)
            Object.DestroyImmediate(harness.gameObject);
        if (previousScene.IsValid())
            SceneManager.SetActiveScene(previousScene);
        if (createdScene && tempScene.IsValid())
            EditorSceneManager.CloseScene(tempScene, true);
    }

    private static Scene FindUntitledScene()
    {
        for (int i = 0; i < SceneManager.sceneCount; i++)
        {
            Scene scene = SceneManager.GetSceneAt(i);
            if (scene.IsValid() && scene.isLoaded && string.IsNullOrEmpty(scene.path))
                return scene;
        }

        return default;
    }

    [Test]
    public void SummaryPage_GradesTheNatureAndListsTheLoadout()
    {
        PlayerRosterEntry entry = Open(e => e.snapshot.ivs != null && e.snapshot.ivs.Length >= 6 && !string.IsNullOrWhiteSpace(e.snapshot.displayName));
        var overview = dossier.GetComponentInChildren<ChainlingOverviewPanel>(true);
        var so = new SerializedObject(overview);

        SerializedProperty grades = so.FindProperty("gradeLabels");
        for (int i = 0; i < 6; i++)
        {
            var label = (TMP_Text)grades.GetArrayElementAtIndex(i).objectReferenceValue;
            Assert.That(label.text, Is.EqualTo(DossierCopy.Grade(entry.snapshot.ivs[i])), DossierCopy.StatName(i));
        }

        var overall = (TMP_Text)so.FindProperty("overallGradeLabel").objectReferenceValue;
        Assert.That(overall.text, Is.EqualTo(DossierCopy.OverallGrade(entry.snapshot.ivs)));
        var name = (TMP_Text)so.FindProperty("nameLabel").objectReferenceValue;
        Assert.That(name.text, Is.EqualTo(entry.snapshot.displayName.Trim()));

        var grid = (RectTransform)so.FindProperty("loadoutRoot").objectReferenceValue;
        int chips = Rows(grid).Length;
        int equipped = entry.snapshot.moveIds.Count(id => !string.IsNullOrWhiteSpace(id));
        Assert.That(chips, Is.EqualTo(equipped), "One loadout chip per equipped move.");

        Assert.That(((GameObject)so.FindProperty("fieldNotesCard").objectReferenceValue).activeSelf, Is.True);
        Assert.That(((GameObject)so.FindProperty("captureMoveCard").objectReferenceValue).activeSelf, Is.False,
            "Outside a capture reveal the field notes stay and the move-at-capture card is hidden.");
    }

    [Test]
    public void SummaryPage_CaptureRevealShowsTheDrawLikeTheReportCard()
    {
        // A wild whose capture drew a Rare-or-better move from its species pool, stamped in that rarity's ink.
        PlayerRosterSnapshot roster = harness.CachedRoster;
        ChainlingSnapshot wild = null;
        MoveDefinitionSO drawn = null;
        foreach (PlayerRosterEntry candidate in roster.chainlings)
        {
            SpeciesDefinitionSO pool = candidate?.snapshot != null ? speciesDb.GetById(candidate.snapshot.speciesId) : null;
            int starIndex = ProgressionKnownMoveRoll.ResolveStarIndex(candidate?.snapshot != null ? candidate.snapshot.stars : 0);
            SpeciesProgressionMoveEntry rare = pool?.progressionMovePool?.FirstOrDefault(e =>
                e?.move != null && e.move.rarity >= RarityTier.Rare && MoveAvailability.IsPlayerObtainable(e.move) &&
                e.weight > 0 && e.minStar <= starIndex && (e.maxStar <= 0 || e.maxStar >= starIndex));
            if (rare == null)
                continue;
            wild = candidate.snapshot;
            drawn = rare.move;
            break;
        }

        if (wild == null)
            Assert.Inconclusive("No harness species has a Rare-or-better move in its pool.");

        wild.knownMoveId = drawn.moveId;
        ChainlingSnapshot captured = Capture(wild);
        OpenCaptureReveal(captured, roster);

        var overview = dossier.GetComponentInChildren<ChainlingOverviewPanel>(true);
        var so = new SerializedObject(overview);
        Assert.That(((GameObject)so.FindProperty("fieldNotesCard").objectReferenceValue).activeSelf, Is.False);
        Assert.That(((GameObject)so.FindProperty("captureMoveCard").objectReferenceValue).activeSelf, Is.True);
        Assert.That(Text(so, "captureMoveName"), Is.EqualTo(DossierCopy.MoveName(drawn, drawn.moveId).ToUpperInvariant()));
        Assert.That(Text(so, "captureNoteLabel"), Is.EqualTo(DossierCopy.CaptureSlotLine(0)), "It is equipped in slot 1.");

        var stamp = (DossierStamp)so.FindProperty("captureRarityStamp").objectReferenceValue;
        Assert.That(stamp.gameObject.activeSelf, Is.True);
        Assert.That(stamp.Label.text, Is.EqualTo(DossierCopy.RarityStamp(drawn.rarity)));
        Color ink = DossierInk.ForRarity(drawn.rarity);
        Assert.That(stamp.Label.color.r, Is.EqualTo(ink.r).Within(0.01f), "Stamped in its rarity ink.");
        Assert.That(stamp.Label.color.b, Is.EqualTo(ink.b).Within(0.01f));
        Assert.That(stamp.GetComponentsInChildren<UnityEngine.UI.Image>(true).Any(i => i.sprite != null && i.sprite.name.StartsWith("dossier_pencil")),
            Is.False, "Only the report card is circled in red pencil.");

        var tables = (ChainlingProgressionRewardTablesSO)so.FindProperty("progressionRewardTables").objectReferenceValue;
        SpeciesDefinitionSO species = speciesDb.GetById(captured.speciesId);
        float percent = ProgressionKnownMoveRoll.GetMovePercent(
            species, captured.stars, captured.isEntangled, drawn.moveId, tables, BalanceConfigRuntime.Progression);
        Assert.That(percent, Is.GreaterThan(0f), "The drawn move is in its species pool.");
        Assert.That(Text(so, "captureChanceLabel"), Is.EqualTo(DossierCopy.CaptureMoveChance(percent)));
    }

    [Test]
    public void SummaryPage_CaptureSlamPlaysOnlyOnTheFirstOpen()
    {
        PlayerRosterSnapshot roster = harness.CachedRoster;
        ChainlingSnapshot wild = roster.chainlings.First(e => e?.snapshot?.moveIds != null && e.snapshot.moveIds.Count > 0).snapshot;
        wild.knownMoveId = wild.moveIds[0];
        OpenCaptureReveal(Capture(wild), roster);

        var screen = dossier.GetComponent<ChainlingDetailScreen>();
        var so = new SerializedObject(dossier.GetComponentInChildren<ChainlingOverviewPanel>(true));
        RectTransform grade = ((TMP_Text)so.FindProperty("overallGradeLabel").objectReferenceValue).rectTransform;
        var gradeRing = (DossierPencilMark)so.FindProperty("overallGradeCircle").objectReferenceValue;
        var stamp = (RectTransform)((DossierStamp)so.FindProperty("captureRarityStamp").objectReferenceValue).transform;
        Assert.That(Alpha(grade), Is.EqualTo(0f), "The grade waits for SUMMARY to open.");
        Assert.That(gradeRing.IsShown, Is.False, "So does its red pencil circle.");
        Assert.That(Alpha(stamp), Is.EqualTo(0f), "So does the move's rarity stamp.");

        screen.UnlockCaptureIndex();
        OpenPage(screen, "Summary");
        Assert.That(grade.localScale.x, Is.GreaterThan(1.5f), "The grade starts its drop when SUMMARY first opens.");
        Assert.That(stamp.localScale.x, Is.GreaterThan(1.5f), "So does the rarity stamp.");
        Assert.That(gradeRing.IsShown, Is.False, "The circle is drawn only once the grade has landed.");
        DossierSlam.Rest(grade, gradeRing);
        DossierSlam.Rest(stamp, null);
        Assert.That(grade.localScale.x, Is.EqualTo(1f).Within(0.001f));
        Assert.That(Alpha(grade), Is.EqualTo(1f));
        Assert.That(Alpha(stamp), Is.EqualTo(1f));
        Assert.That(gradeRing.IsShown, Is.True, "The red pencil circle is drawn in.");
        Assert.That(gradeRing.GetComponent<UnityEngine.UI.Image>().sprite, Is.SameAs(gradeRing.Frames[gradeRing.Frames.Count - 1]),
            "It ends on the finished circle.");

        ReturnToIndex(screen);
        OpenPage(screen, "Summary");
        Assert.That(grade.localScale.x, Is.EqualTo(1f).Within(0.001f), "Turning back to SUMMARY doesn't replay it.");
        Assert.That(stamp.localScale.x, Is.EqualTo(1f).Within(0.001f));

        Open(e => true);
        OpenPage(screen, "Summary");
        Assert.That(grade.localScale.x, Is.EqualTo(1f).Within(0.001f), "The Player Menu never slams.");
        Assert.That(Alpha(grade), Is.EqualTo(1f));
    }

    [Test]
    public void SummaryPage_CaptureRevealWithNoMoveSaysSoWithTheOdds()
    {
        PlayerRosterSnapshot roster = harness.CachedRoster;
        ChainlingSnapshot wild = roster.chainlings.First(e => e?.snapshot != null).snapshot;
        wild.knownMoveId = "";
        ChainlingSnapshot captured = Capture(wild);
        OpenCaptureReveal(captured, roster);

        var so = new SerializedObject(dossier.GetComponentInChildren<ChainlingOverviewPanel>(true));
        Assert.That(((GameObject)so.FindProperty("captureMoveCard").objectReferenceValue).activeSelf, Is.True);
        Assert.That(Text(so, "captureMoveName"), Is.EqualTo(DossierCopy.NoMoveAtCapture));
        Assert.That(((UnityEngine.UI.Image)so.FindProperty("captureMoveIcon").objectReferenceValue).gameObject.activeSelf, Is.False);
        var stamp = (DossierStamp)so.FindProperty("captureRarityStamp").objectReferenceValue;
        Assert.That(stamp.Label.text, Is.EqualTo(DossierCopy.NoMoveStamp));

        var tables = (ChainlingProgressionRewardTablesSO)so.FindProperty("progressionRewardTables").objectReferenceValue;
        int anyMove = ProgressionKnownMoveRoll.GetAnyMovePercent(
            speciesDb.GetById(captured.speciesId), captured.stars, captured.isEntangled, tables, BalanceConfigRuntime.Progression);
        Assert.That(Text(so, "captureNoteLabel"),
            Is.EqualTo(DossierCopy.CaptureAnyMoveChance(anyMove, ProgressionKnownMoveRoll.ResolveStarIndex(captured.stars))));
        Assert.That(Text(so, "captureChanceLabel"), Is.Empty);
    }

    [Test]
    public void MovesPage_ListsOnlyOwnedMovesThatFitAndCountsTheRest()
    {
        PlayerRosterEntry entry = Open(e => true);
        var panel = dossier.GetComponentInChildren<ChainlingMoveEquipPanel>(true);
        Assert.That(panel.Inventory, Is.Not.Null, "The harness move inventory loads synchronously.");

        SpeciesDefinitionSO species = speciesDb.GetById(entry.snapshot.speciesId);
        ChainlingType entangled = entry.snapshot.isEntangled ? entry.snapshot.entangledType : ChainlingType.None;
        var fitNames = new List<string>();
        int notFit = 0;
        int equippedHere = 0;
        foreach (MenuMoveItem move in panel.Inventory.moves)
        {
            if (string.Equals(move.equippedChainlingId, entry.snapshot.backendChainlingId, StringComparison.Ordinal))
            {
                equippedHere++;
                continue;
            }

            MoveDefinitionSO def = moveDb.GetById(move.moveId);
            bool fits = def != null && SpeciesMoveEquipRules.Evaluate(
                species, entry.snapshot.isEntangled, entangled, def.moveId, def.baseType, speciesDb).isValid;
            if (fits)
                fitNames.Add(DossierCopy.MoveName(def, move.moveId));
            else
                notFit++;
        }

        Transform rows = panel.transform.Find("Content/Viewport/Rows");
        DossierRowView[] listed = Rows(rows.Find("FitRows"));
        Assert.That(listed.Length, Is.EqualTo(fitNames.Count));
        for (int i = 0; i < listed.Length; i++)
            Assert.That(fitNames, Does.Contain(listed[i].Title.text));

        TMP_Text more = rows.Find("MoreNote").GetComponent<TMP_Text>();
        Assert.That(more.text, Is.EqualTo(DossierCopy.DontFitNote(notFit, species.primaryType)));

        int slots = Rows(rows.Find("LoadoutSlots")).Length;
        Assert.That(slots, Is.GreaterThanOrEqualTo(equippedHere));
        Assert.That(slots, Is.LessThanOrEqualTo(MoveLoadoutSlotRules.ResolveMaxMoveSlots(entry.snapshot.rebirthCount)));
    }

    [Test]
    public void MovesPage_UnfiledCaptureKeepsAndStampsItsMoveAtCapture()
    {
        // A practice capture, or a grant whose id hasn't arrived, has no server id. Unequipped inventory moves also
        // carry an empty owner id, so they must not be read as this Chainling's loadout.
        PlayerRosterSnapshot roster = harness.CachedRoster;
        ChainlingSnapshot wild = roster.chainlings.First(e => e?.snapshot?.moveIds != null && e.snapshot.moveIds.Count > 0).snapshot;
        wild.knownMoveId = wild.moveIds[0];
        ChainlingSnapshot captured = Capture(wild);
        Assert.That(captured.knownMoveId, Is.Not.Empty, "The capture keeps one known move.");
        OpenCaptureReveal(captured, roster);

        var panel = dossier.GetComponentInChildren<ChainlingMoveEquipPanel>(true);
        Assert.That(panel.Inventory, Is.Not.Null, "The harness move inventory loads synchronously.");
        Assert.That(panel.Inventory.moves.Any(move => string.IsNullOrEmpty(move.equippedChainlingId)), Is.True,
            "The harness owns unequipped moves, which is what used to fill the unfiled capture's slots.");

        Transform rows = panel.transform.Find("Content/Viewport/Rows");
        DossierRowView[] filled = Rows(rows.Find("LoadoutSlots")).Where(row => row.Title.text != "EMPTY SLOT").ToArray();
        Assert.That(filled.Length, Is.EqualTo(1), "Only its move at capture is in the loadout.");
        string cardName = Text(new SerializedObject(dossier.GetComponentInChildren<ChainlingOverviewPanel>(true)), "captureMoveName");
        Assert.That(cardName, Is.EqualTo(filled[0].Title.text.ToUpperInvariant()), "The Moves page and the Summary's card agree.");
        DossierStamp stamp = StampOf(filled[0]);
        Assert.That(stamp.gameObject.activeSelf, Is.True, "Its slot is stamped.");
        Assert.That(stamp.Label.text, Is.EqualTo(DossierCopy.MoveAtCaptureStamp));

        filled[0].OnSelect(null);
        var footer = (TMP_Text)new SerializedObject(panel).FindProperty("detailHint").objectReferenceValue;
        Assert.That(footer.text, Does.StartWith(DossierCopy.MoveAtCaptureNote), "Its card says so.");

        int max = MoveLoadoutSlotRules.ResolveMaxMoveSlots(captured.rebirthCount);
        var summary = (TMP_Text)new SerializedObject(panel).FindProperty("slotSummaryLabel").objectReferenceValue;
        Assert.That(summary.text, Is.EqualTo(DossierCopy.SlotSummary(1, max)).Or.EqualTo(DossierCopy.SlotSummary(2, max)));

        SpeciesDefinitionSO species = speciesDb.GetById(captured.speciesId);
        ChainlingType entangled = captured.isEntangled ? captured.entangledType : ChainlingType.None;
        int fitting = panel.Inventory.moves.Count(move =>
        {
            MoveDefinitionSO def = moveDb.GetById(move.moveId);
            return def != null && SpeciesMoveEquipRules.Evaluate(species, captured.isEntangled, entangled, def.moveId, def.baseType, speciesDb).isValid;
        });
        Assert.That(Rows(rows.Find("FitRows")).Length, Is.EqualTo(fitting), "Every owned move that fits is listed.");
    }

    [Test]
    public void MovesPage_StampsOnlyTheSlotHoldingItsMoveAtCapture()
    {
        // A filed Chainling whose record names its move at capture, as an authoritative capture reveal's row does once
        // the presenter fills it in. The move sits in its second slot, so the stamp follows the move, not slot 1.
        PlayerRosterEntry entry = null;
        MenuMoveItem secondSlot = null;
        var panel = dossier.GetComponentInChildren<ChainlingMoveEquipPanel>(true);
        foreach (PlayerRosterEntry candidate in harness.CachedRoster.chainlings)
        {
            if (string.IsNullOrWhiteSpace(candidate?.snapshot?.backendChainlingId))
                continue;
            dossier.GetComponent<ChainlingDetailScreen>().Open(candidate, harness.CachedRoster);
            secondSlot = panel.Inventory?.moves
                .Where(move => string.Equals(move.equippedChainlingId, candidate.snapshot.backendChainlingId, StringComparison.Ordinal))
                .OrderBy(move => move.equippedSlot)
                .Skip(1)
                .FirstOrDefault();
            if (secondSlot != null)
            {
                entry = candidate;
                break;
            }
        }

        if (entry == null)
            Assert.Inconclusive("No filed harness Chainling has two moves equipped.");

        entry.snapshot.knownMoveId = secondSlot.moveId;
        dossier.GetComponent<ChainlingDetailScreen>().Open(entry, harness.CachedRoster);

        string moveName = DossierCopy.MoveName(moveDb.GetById(secondSlot.moveId), secondSlot.moveId);
        DossierRowView[] stamped = Rows(panel.transform.Find("Content/Viewport/Rows/LoadoutSlots"))
            .Where(row => StampOf(row).gameObject.activeSelf)
            .ToArray();
        Assert.That(stamped.Length, Is.EqualTo(1), "One slot carries the AT CAPTURE stamp.");
        Assert.That(stamped[0].Title.text, Is.EqualTo(moveName));
    }

    [Test]
    public void LearnPage_ShowsTheSameOddsAsTheProgressionPreview()
    {
        PlayerRosterEntry entry = Open(e => true);
        var learn = dossier.GetComponentInChildren<ChainlingLearnableMovesPanel>(true);
        var moves = dossier.GetComponentInChildren<ChainlingMoveEquipPanel>(true);
        var so = new SerializedObject(learn);
        var tables = (ChainlingProgressionRewardTablesSO)so.FindProperty("progressionRewardTables").objectReferenceValue;
        var catalog = (ChainlingProgressionEventCatalogSO)so.FindProperty("progressionEventCatalog").objectReferenceValue;

        SpeciesDefinitionSO species = speciesDb.GetById(entry.snapshot.speciesId);
        IReadOnlyList<MenuMoveItem> inventory = moves.Inventory != null ? moves.Inventory.moves : null;
        List<MoveLearnPreviewRow> preview = MoveLearnPreviewUtility.BuildPreviewRows(
            species,
            ChainlingProgressionUtility.NormalizeStars(entry.snapshot.stars),
            ChainlingProgressionIdentityUtility.IsEntangled(entry.snapshot),
            tables,
            catalog,
            ChainlingProgressionOwnedMovesUtility.CollectFromSnapshotAndInventory(entry.snapshot, inventory),
            ChainlingProgressionOwnedMovesUtility.CountFromSnapshotAndInventory(entry.snapshot, inventory))
            .Where(row => row != null && !string.IsNullOrWhiteSpace(row.moveId))
            .ToList();

        DossierRowView[] rows = Rows(learn.transform.Find("Content/Viewport/Rows"));
        Assert.That(rows.Length, Is.EqualTo(preview.Count));
        for (int i = 0; i < rows.Length; i++)
        {
            TMP_Text chance = rows[i].transform.Find("Chance").GetComponent<TMP_Text>();
            if (preview[i].learnPercent > 0f)
                Assert.That(chance.text, Is.EqualTo(MoveLearnPreviewUtility.FormatPercent(preview[i].learnPercent)), preview[i].moveName);
            TMP_Text chip = rows[i].transform.Find("Chip/Label").GetComponent<TMP_Text>();
            Assert.That(chip.text, Is.EqualTo(preview[i].learned ? "OWNED" : "NEW"), preview[i].moveName);
        }
    }

    [Test]
    public void StylePage_CyclesAnOwnedOptionAndRevertsIt()
    {
        Open(e => true);
        var style = dossier.GetComponentInChildren<ChainlingStylePanel>(true);
        DossierRowView[] rows = Rows(style.transform)
            .Where(row => row.name.StartsWith("Style_", StringComparison.Ordinal))
            .ToArray();
        Assert.That(rows.Length, Is.EqualTo(13), "One row per style slot.");
        Assert.That(style.HasUnsavedChanges, Is.False);

        DossierRowView cyclable = rows.FirstOrDefault(row => row.NextArrow != null && row.NextArrow.gameObject.activeSelf);
        if (cyclable == null)
            Assert.Inconclusive("The harness roster owns no second option for any style slot.");

        TMP_Text stamp = style.transform.Find("Content/PreviewColumn/Photo/Print/FileStamp/Text").GetComponent<TMP_Text>();
        Assert.That(stamp.text, Is.EqualTo("ON FILE"));
        cyclable.Button.onClick.Invoke();
        Assert.That(style.HasUnsavedChanges, Is.True);
        Assert.That(stamp.text, Is.EqualTo("UNSAVED"));

        var revert = (UnityEngine.UI.Button)new SerializedObject(style).FindProperty("revertButton").objectReferenceValue;
        revert.onClick.Invoke();
        Assert.That(style.HasUnsavedChanges, Is.False);
        Assert.That(stamp.text, Is.EqualTo("ON FILE"));
    }

    /// <summary>
    /// The rows a page is showing. Pages that are not in front have their content switched off by the dossier, so
    /// rows count by their own active state, which is what the page sets.
    /// </summary>
    private static DossierRowView[] Rows(Transform root)
    {
        return root.GetComponentsInChildren<DossierRowView>(true).Where(row => row.gameObject.activeSelf).ToArray();
    }

    /// <summary>The capture's own snapshot, as the capture flow builds it: only the move it was caught with, no server id.</summary>
    private ChainlingSnapshot Capture(ChainlingSnapshot wild)
    {
        ChainlingSnapshot captured = JsonUtility.FromJson<ChainlingSnapshot>(JsonUtility.ToJson(wild));
        CaptureDossierLoadout.ApplyOwnedMove(captured, wild, moveDb);
        captured.backendChainlingId = "";
        return captured;
    }

    private void OpenCaptureReveal(ChainlingSnapshot captured, PlayerRosterSnapshot roster)
    {
        var screen = dossier.GetComponent<ChainlingDetailScreen>();
        screen.Open(new PlayerRosterEntry { snapshot = captured, partySlot = -1 }, roster);
        screen.SetCapturePresentation(null);
    }

    private static string Text(SerializedObject so, string property)
    {
        return ((TMP_Text)so.FindProperty(property).objectReferenceValue).text;
    }

    private static float Alpha(RectTransform mark)
    {
        CanvasGroup group = mark.GetComponent<CanvasGroup>();
        return group != null ? group.alpha : 1f;
    }

    /// <summary>Opens an index page the way the dossier does in Edit Mode (no sheet turn).</summary>
    private static void OpenPage(ChainlingDetailScreen screen, string page)
    {
        Type panelType = typeof(ChainlingDetailScreen).GetNestedType("DetailPanel", System.Reflection.BindingFlags.NonPublic);
        typeof(ChainlingDetailScreen)
            .GetMethod("OpenIndexPage", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic)
            .Invoke(screen, new[] { Enum.Parse(panelType, page) });
    }

    private static void ReturnToIndex(ChainlingDetailScreen screen)
    {
        typeof(ChainlingDetailScreen)
            .GetMethod("ReturnToIndex", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic)
            .Invoke(screen, null);
    }

    private static DossierStamp StampOf(DossierRowView row)
    {
        var stamp = (DossierStamp)new SerializedObject(row).FindProperty("stamp").objectReferenceValue;
        Assert.That(stamp, Is.Not.Null, row.name + " has a stamp");
        return stamp;
    }

    private PlayerRosterEntry Open(Func<PlayerRosterEntry, bool> filter)
    {
        PlayerRosterSnapshot roster = harness.CachedRoster;
        Assert.That(roster, Is.Not.Null);
        PlayerRosterEntry entry = roster.chainlings.FirstOrDefault(e => e?.snapshot != null && filter(e));
        Assert.That(entry, Is.Not.Null, "The harness roster has a Chainling to open.");
        dossier.GetComponent<ChainlingDetailScreen>().Open(entry, roster);
        return entry;
    }

    private static T Load<T>(string filter) where T : Object
    {
        foreach (string guid in AssetDatabase.FindAssets(filter))
        {
            var asset = AssetDatabase.LoadAssetAtPath<T>(AssetDatabase.GUIDToAssetPath(guid));
            if (asset != null)
                return asset;
        }

        return null;
    }
}
