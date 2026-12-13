#if UNITY_EDITOR
using System.Reflection;
using Chainbound.Combat;
using NUnit.Framework;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

public sealed class CombatPostBattleFlowAuthoringTests
{
    private const string PrefabPath = "Assets/Prefabs/Combat/CombatPostBattleReport.prefab";
    private const string HarnessPath = "Assets/Scenes/Combat2_TestHarness.unity";

    [Test]
    public void ReportPrefab_HasBannerReportAndRewardsSurfaces()
    {
        GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath);
        Assert.That(prefab, Is.Not.Null);
        Assert.That(FindDeep(prefab.transform, "BannerSurface"), Is.Not.Null);
        Assert.That(FindDeep(prefab.transform, "BannerCard"), Is.Not.Null);
        Assert.That(FindDeep(prefab.transform, "BannerContents"), Is.Not.Null);
        Assert.That(FindDeep(prefab.transform, "ReportSurface"), Is.Not.Null);
        Assert.That(FindDeep(prefab.transform, "RewardsSurface"), Is.Not.Null);
        Assert.That(FindDeep(prefab.transform, "BannerTitle"), Is.Not.Null);
        Assert.That(FindDeep(prefab.transform, "XpRows"), Is.Not.Null);
        Transform rowTemplate = FindDeep(prefab.transform, "XpRowTemplate");
        Assert.That(rowTemplate, Is.Not.Null, "XP row chrome is authored so runtime clones it instead of building a new row.");
        Assert.That(rowTemplate.gameObject.activeSelf, Is.True, "The rewards row must be visible on the prefab.");
        Assert.That(rowTemplate.GetComponent<CombatPostBattleXpRowView>(), Is.Not.Null);
        Assert.That(FindDeep(rowTemplate, "StarRowLayout"), Is.Not.Null, "Star icons are authored on the row, not built when rewards open.");
        Assert.That(FindDeep(prefab.transform, "ReportSurface").gameObject.activeSelf, Is.False);
        Assert.That(FindDeep(prefab.transform, "BannerSurface").gameObject.activeSelf, Is.False);
        Assert.That(FindDeep(prefab.transform, "RewardsSurface").gameObject.activeSelf, Is.True);
        Assert.That(FindDeep(prefab.transform, "RewardsIntroPlate"), Is.Null);
        Assert.That(FindDeep(prefab.transform, "RewardsSpoilsPlate"), Is.Null);
        Assert.That(FindDeep(prefab.transform, "RewardsListViewport"), Is.Null);
        Assert.That(FindDeep(prefab.transform, "LogOverflowFade"), Is.Null);
        Assert.That(FindDeep(prefab.transform, "RamLabel"), Is.Not.Null);

        Transform report = FindDeep(prefab.transform, "ReportSurface");
        Assert.That(report.GetComponent<CombatUiScanlineBackground>(), Is.Not.Null);
        Transform continueButton = FindDeep(prefab.transform, "ContinueButton");
        Assert.That(continueButton.GetComponent<CombatUiSelectableButtonVisual>(), Is.Not.Null);
        RectTransform continueRect = continueButton as RectTransform;
        Assert.That(continueRect.sizeDelta.x, Is.GreaterThan(200f));
        Assert.That(continueRect.sizeDelta.y, Is.GreaterThan(40f));
        RectTransform rewardsContinue = FindDeep(prefab.transform, "RewardsContinueButton") as RectTransform;
        Assert.That(rewardsContinue.sizeDelta.x, Is.GreaterThan(200f));
        Assert.That(rewardsContinue.sizeDelta.y, Is.GreaterThan(40f));
    }

    [Test]
    public void Report_RuntimeLeavesAuthoredHierarchyAlone()
    {
        GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath);
        GameObject host = Object.Instantiate(prefab);
        try
        {
            CombatPostBattleReportController report = host.AddComponent<CombatPostBattleReportController>();
            report.BindAuthoredVisuals(
                host,
                FindDeep(host.transform, "Title").GetComponent<TMP_Text>() as TextMeshProUGUI,
                FindDeep(host.transform, "Content").GetComponent<TMP_Text>() as TextMeshProUGUI,
                FindDeep(host.transform, "SummaryTab").GetComponent<Button>(),
                FindDeep(host.transform, "BattleLogTab").GetComponent<Button>(),
                FindDeep(host.transform, "ContinueButton").GetComponent<Button>(),
                FindDeep(host.transform, "Viewport").GetComponent<ScrollRect>());

            Invoke(report, "EnsureRewardPlates");
            Invoke(report, "EnsureRewardsListScroll");
            Invoke(report, "EnsureLogOverflowFade");

            Assert.That(FindDeep(host.transform, "RewardsIntroPlate"), Is.Null);
            Assert.That(FindDeep(host.transform, "RewardsSpoilsPlate"), Is.Null);
            Assert.That(FindDeep(host.transform, "RewardsListViewport"), Is.Null);
            Assert.That(FindDeep(host.transform, "LogOverflowFade"), Is.Null);
            Assert.That(FindDeep(host.transform, "RewardsOverflowFade"), Is.Null);
            Assert.That(FindDeep(host.transform, "XpRows").parent.name, Is.EqualTo("RewardsSurface"));
        }
        finally
        {
            Object.DestroyImmediate(host);
        }
    }

    [Test]
    public void ReportPrefab_HasLogReadingAndSpoilsChrome()
    {
        GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath);
        Transform report = FindDeep(prefab.transform, "ReportSurface");
        Assert.That(FindDeep(report, "LogHint"), Is.Not.Null, "The report page shows a control hint under the battle log.");
        Assert.That(FindDeep(report, "LogScrollTrack"), Is.Not.Null, "The battle log shows how far it has scrolled.");
        Assert.That(FindDeep(report, "LogScrollThumb"), Is.Not.Null);
        TMP_Text content = FindDeep(report, "Content").GetComponent<TMP_Text>();
        Assert.That(content.margin.y, Is.GreaterThan(0f), "Log text no longer touches the top of its frame.");

        Transform spoils = FindDeep(prefab.transform, "RAMandLoot");
        Assert.That(FindDeep(spoils, "SpoilsTitle"), Is.Not.Null, "The spoils panel has a heading.");
        Assert.That(FindDeep(spoils, "RamLabel"), Is.Not.Null);
        Assert.That(FindDeep(spoils, "LootLabel"), Is.Not.Null);

        Transform rowTemplate = FindDeep(prefab.transform, "XpRowTemplate");
        Assert.That(
            rowTemplate.Find(CombatPostBattleXpRowView.XpGainLabelName),
            Is.Not.Null,
            "Each XP row shows the XP it gained under the type icon.");
        TMP_Text rewardsContinue = FindDeep(FindDeep(prefab.transform, "RewardsContinueButton"), "Label").GetComponent<TMP_Text>();
        Assert.AreEqual("CONTINUE", rewardsContinue.text);
    }

    [Test]
    public void BattleLog_ConfirmOpensReadingModeAndBackClosesIt()
    {
        GameObject host = InstantiateBoundReport(out CombatPostBattleReportController report);
        try
        {
            Button log = FindDeep(host.transform, "BattleLogTab").GetComponent<Button>();
            TMP_Text label = FindDeep(log.transform, "Label").GetComponent<TMP_Text>();
            TMP_Text hint = FindDeep(host.transform, "LogHint").GetComponent<TMP_Text>();
            Image frame = FindDeep(host.transform, "ViewportFrame").GetComponent<Image>();
            Color restFrame = frame.color;

            log.onClick.Invoke();
            Assert.IsTrue(GetField<bool>(report, "_readingLog"), "Confirm on BATTLE LOG opens the log for reading.");
            Assert.AreEqual(PostBattleRewardsCopy.LogButtonClose, label.text);
            Assert.That(hint.text, Is.EqualTo(PostBattleRewardsCopy.HintReadingScroll).Or.EqualTo(PostBattleRewardsCopy.HintReadingStatic));
            Assert.AreNotEqual(restFrame, frame.color, "The log outline lights up while reading.");

            // A key press reaches the button through UI submit and the page's own confirm read in one frame.
            log.onClick.Invoke();
            Assert.IsTrue(GetField<bool>(report, "_readingLog"), "A second toggle in the same frame is ignored.");

            Invoke(report, "ExitLogReading");
            Assert.IsFalse(GetField<bool>(report, "_readingLog"));
            Assert.AreEqual(PostBattleRewardsCopy.LogButtonOpen, label.text);
            Assert.AreEqual(restFrame, frame.color);
            Assert.AreEqual(PostBattleRewardsCopy.HintLogFocused, hint.text, "Back leaves focus on BATTLE LOG, so Down reaches CONTINUE.");
        }
        finally
        {
            Object.DestroyImmediate(host);
        }
    }

    [Test]
    public void Rewards_SpoilsPanelStaysVisibleWithoutLootAndHeadlineIsGameCopy()
    {
        GameObject host = InstantiateBoundReport(out CombatPostBattleReportController report);
        try
        {
            var result = new BattleResult { winnerTeamIndex = 0, battleType = BattleType.PvE, turnCount = 2 };
            report.SetPreparedRewards(new PreparedBattleRewards { result = result, summary = new BattleRewardSummary() });
            SetField(report, "_result", result);
            SetField(report, "_outcome", BattleOutcomePresentation.Resolve(result));
            GameObject spoils = FindDeep(host.transform, "RAMandLoot").gameObject;
            spoils.SetActive(false);

            Invoke(report, "BindRewards");

            Assert.IsTrue(spoils.activeSelf, "The spoils panel no longer hides when nothing dropped.");
            StringAssert.Contains(PostBattleRewardsCopy.NothingFound, FindDeep(host.transform, "LootLabel").GetComponent<TMP_Text>().text);
            Assert.AreEqual(PostBattleRewardsCopy.SpoilsTitle, FindDeep(host.transform, "SpoilsTitle").GetComponent<TMP_Text>().text);
            string headline = FindText(FindDeep(host.transform, "RewardsBody"), "RewardsBody").text;
            StringAssert.Contains("BATTLE REWARDS", headline);
            StringAssert.DoesNotContain("XP fills live", headline);
            StringAssert.DoesNotContain("Confirm", headline);
        }
        finally
        {
            Object.DestroyImmediate(host);
        }
    }

    [Test]
    public void BannerStripMotion_UsesSevenPercentYScale()
    {
        Vector3 strip = CombatBannerStripMotion.StripScale(Vector3.one, CombatBannerStripMotion.DefaultStripScaleY);
        Assert.AreEqual(1f, strip.x);
        Assert.AreEqual(0.07f, strip.y, 0.0001f);
    }

    [Test]
    public void BannerStripMotion_PostBattleUsesAThinSliver()
    {
        CombatBannerStripMotion.Settings settings = CombatBannerStripMotion.Settings.PostBattle;
        Vector3 strip = CombatBannerStripMotion.StripScale(Vector3.one, settings.stripScaleY);
        Assert.AreEqual(1f, strip.x);
        Assert.AreEqual(CombatBannerStripMotion.PostBattleStripScaleY, strip.y, 0.0001f);
        Assert.Less(settings.stripScaleY, CombatBannerStripMotion.DefaultStripScaleY);
        Assert.Greater(settings.overshootScale, 1.2f);
        Assert.Less(settings.slideInDuration, 0.2f);
    }

    [Test]
    public void TestHarness_HasNoCombatOutcomePopupController()
    {
        Scene scene = EditorSceneManager.OpenScene(HarnessPath, OpenSceneMode.Additive);
        try
        {
            MonoBehaviour[] behaviours = Object.FindObjectsByType<MonoBehaviour>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            for (int i = 0; i < behaviours.Length; i++)
            {
                if (behaviours[i] == null)
                    continue;
                Assert.That(
                    behaviours[i].GetType().Name,
                    Is.Not.EqualTo("CombatOutcomePopupController"),
                    "Combat2_TestHarness still has CombatOutcomePopupController.");
                Assert.That(behaviours[i].gameObject.name, Is.Not.EqualTo("OutcomePopup"));
            }
        }
        finally
        {
            if (scene.IsValid() && scene.isLoaded && SceneManager.sceneCount > 1)
                EditorSceneManager.CloseScene(scene, true);
        }
    }

    [Test]
    public void LastWildCapture_IsCaptureNotDraw()
    {
        BattleOutcomePresentation presentation = BattleOutcomePresentation.Resolve(new BattleResult
        {
            winnerTeamIndex = -1,
            completionReason = BattleCompletionReason.Captured,
            captureAttempted = true,
            captureSucceeded = true,
        });

        Assert.AreEqual(BattleOutcomeKind.Capture, presentation.Kind);
        Assert.AreEqual("CAPTURE", presentation.ReportTitle);
        Assert.IsTrue(presentation.ShowRewardsPage);
        Assert.That(CombatNarrationComposer.ComposeBattleResult(
            new BattleResult
            {
                winnerTeamIndex = -1,
                turnCount = 4,
                completionReason = BattleCompletionReason.Captured,
                captureAttempted = true,
                captureSucceeded = true,
            },
            null,
            0).text, Does.Not.Contain("draw"));
    }

    [Test]
    public void KoAfterPriorCapture_IsVictoryWithCaptureFlag()
    {
        var result = new BattleResult
        {
            winnerTeamIndex = 0,
            turnCount = 6,
            captureAttempted = true,
            captureSucceeded = true,
            capturedBackendChainlingId = "abc",
        };
        result.playerParticipants.Add(new BattleParticipant { backendChainlingId = "abc", displayName = "Kitsauto" });

        BattleOutcomePresentation presentation = BattleOutcomePresentation.Resolve(result);
        Assert.AreEqual(BattleOutcomeKind.Victory, presentation.Kind);
        Assert.IsTrue(presentation.DidCapture);
        Assert.That(CombatNarrationComposer.ComposeBattleResult(result, null, 0).text, Does.Contain("Kitsauto"));
    }

    [Test]
    public void FleeAndTrueDraw_ResolveExpectedKinds()
    {
        Assert.AreEqual(BattleOutcomeKind.Withdrawn, BattleOutcomePresentation.Resolve(new BattleResult
        {
            winnerTeamIndex = 1,
            wasFled = true,
        }).Kind);
        Assert.AreEqual(BattleOutcomeKind.Draw, BattleOutcomePresentation.Resolve(new BattleResult
        {
            winnerTeamIndex = -2,
        }).Kind);
        Assert.IsFalse(BattleOutcomePresentation.Resolve(new BattleResult
        {
            winnerTeamIndex = 1,
            wasFled = true,
        }).ShowRewardsPage);
    }

    [Test]
    public void CaptureTerminal_DoesNotApplyRamPenalty()
    {
        PostBattleRewardsConfigSO config = PostBattleRewardsConfigSO.CreateRuntimeDefault();
        try
        {
            config.capturedReceivesXp = true;
            var result = new BattleResult
            {
                battleType = BattleType.PvE,
                winnerTeamIndex = -1,
                completionReason = BattleCompletionReason.Captured,
                captureAttempted = true,
                captureSucceeded = true,
                totalEnemyKOs = 1,
            };
            result.playerParticipants.Add(new BattleParticipant { displayName = "Validape", speciesId = "validape", masteryXp = 0 });
            BattleRewardSummary summary = new StandardBattleRewardCalculator(config).Calculate(result);

            Assert.AreEqual(0, summary.ramPenalty);
            Assert.Greater(summary.chainlingRewards.Count, 0);
        }
        finally
        {
            Object.DestroyImmediate(config);
        }
    }

    [Test]
    public void ReportPrefab_AuthoredLayoutIsNotOverwrittenByStarArtOrCanvasInstance()
    {
        const string canvasPath = "Assets/Prefabs/Combat/CombatBattleCanvas.prefab";
        GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath);
        VerticalLayoutGroup rowsLayout = FindDeep(prefab.transform, "XpRows").GetComponent<VerticalLayoutGroup>();
        Assert.That(rowsLayout.spacing, Is.EqualTo(32f));
        Assert.That(rowsLayout.padding.left, Is.EqualTo(16));
        Assert.That(rowsLayout.padding.right, Is.EqualTo(16));

        Transform rewardsBody = FindDeep(prefab.transform, "RewardsBody");
        Assert.That(rewardsBody.GetComponent<Image>(), Is.Not.Null, "The rewards plate stays the authored image.");
        TMP_Text rewardsText = null;
        for (int i = 0; i < rewardsBody.childCount; i++)
        {
            Transform child = rewardsBody.GetChild(i);
            if (child.name == "RewardsBody")
                rewardsText = child.GetComponent<TMP_Text>();
        }
        Assert.That(rewardsText, Is.Not.Null);

        GameObject host = Object.Instantiate(prefab);
        CompactStarRatingArtSO art = ScriptableObject.CreateInstance<CompactStarRatingArtSO>();
        try
        {
            SerializedObject artData = new SerializedObject(art);
            artData.FindProperty("cellSize").floatValue = 9f;
            artData.FindProperty("spacing").floatValue = 1f;
            artData.FindProperty("fillRightToLeft").boolValue = false;
            artData.ApplyModifiedPropertiesWithoutUndo();

            CompactStarRatingDisplay stars = FindDeep(host.transform, "StarRowLayout")
                .GetComponentInParent<CompactStarRatingDisplay>(true);
            Assert.That(new SerializedObject(stars).FindProperty("applyArtLayoutOverrides").boolValue, Is.False);

            stars.Configure(art);
            stars.SetRating(3, true, false);

            HorizontalLayoutGroup row = FindDeep(host.transform, "StarRowLayout").GetComponent<HorizontalLayoutGroup>();
            Assert.That(row.spacing, Is.EqualTo(6f));
            Assert.That(row.childAlignment, Is.EqualTo(TextAnchor.MiddleRight));
            LayoutElement cell = row.transform.GetChild(0).GetComponent<LayoutElement>();
            Assert.That(cell.minWidth, Is.EqualTo(42f));
            Assert.That(cell.minHeight, Is.EqualTo(42f));
        }
        finally
        {
            Object.DestroyImmediate(art);
            Object.DestroyImmediate(host);
        }

        GameObject canvas = PrefabUtility.LoadPrefabContents(canvasPath);
        try
        {
            Transform report = FindDeep(canvas.transform, "CombatPostBattleReport");
            PropertyModification[] modifications = PrefabUtility.GetPropertyModifications(report.gameObject);
            Assert.That(modifications, Is.Not.Null);
            for (int i = 0; i < modifications.Length; i++)
            {
                UnityEngine.Object target = modifications[i].target;
                if (target == null)
                    continue;
                Assert.That(target.name, Is.EqualTo("CombatPostBattleReport"), modifications[i].propertyPath);
            }
        }
        finally
        {
            PrefabUtility.UnloadPrefabContents(canvas);
        }
    }

    private static void Invoke(object target, string methodName)
    {
        MethodInfo method = target.GetType().GetMethod(methodName, BindingFlags.Instance | BindingFlags.NonPublic);
        Assert.That(method, Is.Not.Null, methodName);
        method.Invoke(target, null);
    }

    /// <summary>The authored prefab with a report controller bound to it, active (binding hides the overlay).</summary>
    private static GameObject InstantiateBoundReport(out CombatPostBattleReportController report)
    {
        GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath);
        GameObject host = Object.Instantiate(prefab);
        report = host.AddComponent<CombatPostBattleReportController>();
        report.BindAuthoredVisuals(
            host,
            FindDeep(host.transform, "Title").GetComponent<TMP_Text>() as TextMeshProUGUI,
            FindDeep(host.transform, "Content").GetComponent<TMP_Text>() as TextMeshProUGUI,
            FindDeep(host.transform, "SummaryTab").GetComponent<Button>(),
            FindDeep(host.transform, "BattleLogTab").GetComponent<Button>(),
            FindDeep(host.transform, "ContinueButton").GetComponent<Button>(),
            FindDeep(host.transform, "Viewport").GetComponent<ScrollRect>());
        host.SetActive(true);
        FindDeep(host.transform, "ReportSurface").gameObject.SetActive(true);
        FindDeep(host.transform, "RewardsSurface").gameObject.SetActive(true);
        return host;
    }

    private static T GetField<T>(object target, string name)
    {
        FieldInfo field = target.GetType().GetField(name, BindingFlags.Instance | BindingFlags.NonPublic);
        Assert.That(field, Is.Not.Null, name);
        return (T)field.GetValue(target);
    }

    private static void SetField(object target, string name, object value)
    {
        FieldInfo field = target.GetType().GetField(name, BindingFlags.Instance | BindingFlags.NonPublic);
        Assert.That(field, Is.Not.Null, name);
        field.SetValue(target, value);
    }

    private static TMP_Text FindText(Transform root, string name)
    {
        TMP_Text[] texts = root.GetComponentsInChildren<TMP_Text>(true);
        for (int i = 0; i < texts.Length; i++)
        {
            if (string.Equals(texts[i].name, name, System.StringComparison.OrdinalIgnoreCase))
                return texts[i];
        }

        return null;
    }

    private static Transform FindDeep(Transform root, string name)
    {
        if (root == null)
            return null;
        if (string.Equals(root.name, name, System.StringComparison.OrdinalIgnoreCase))
            return root;
        for (int i = 0; i < root.childCount; i++)
        {
            Transform found = FindDeep(root.GetChild(i), name);
            if (found != null)
                return found;
        }
        return null;
    }
}
#endif
