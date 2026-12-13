using System.Collections.Generic;
using DG.Tweening;
using NUnit.Framework;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;

namespace Chainbound.Combat.Tests
{
    /// <summary>
    /// Post-battle star-up: the summary built from a prepared reward (each roll with its own star's odds), its
    /// player-facing copy, the shared Cycle names, the star-up panel rolling on the player's press, and the library card
    /// printing with its labelled move details beside it.
    /// </summary>
    public sealed class StarUpPresentationTests
    {
        private const string StarUpPanelPrefabPath = "Assets/Prefabs/Combat/StarUpPanel.prefab";
        private const string MoveDetailsPrefabPath = "Assets/Prefabs/Combat/MoveDetailsPanel.prefab";
        private const string ReportPrefabPath = "Assets/Prefabs/Combat/CombatPostBattleReport.prefab";
        private readonly List<Object> _created = new List<Object>();

        [TearDown]
        public void TearDown()
        {
            foreach (Object o in _created)
            {
                if (o != null)
                    Object.DestroyImmediate(o);
            }

            _created.Clear();
        }

        [Test]
        public void Summary_ListsEachStarReachedWithItsRoll()
        {
            ChainlingXpReward reward = Reward(1, 3, 750, 2600, 2, 3);
            reward.progressionGrants.Add(Grant(2, ProgressionGrantOutcome.FolioIssued, 20, "flame_charge", "Flame Charge", 1));
            reward.progressionGrants.Add(Grant(3, ProgressionGrantOutcome.NoFolioIssued, 30));

            StarUpSummary summary = Build(reward);

            Assert.That(summary.rolls.Count, Is.EqualTo(2));
            Assert.That(summary.rolls[0].starIndex, Is.EqualTo(2));
            Assert.That(summary.rolls[0].learned, Is.True);
            Assert.That(summary.rolls[0].gatePassed, Is.True);
            Assert.That(summary.rolls[0].moveName, Is.EqualTo("Flame Charge"));
            Assert.That(summary.rolls[0].gatePercent, Is.EqualTo(20), "star 2's roll uses star 2's chance");
            Assert.That(summary.rolls[0].MissPercent, Is.EqualTo(80));
            Assert.That(summary.rolls[0].CanReveal, Is.True);
            Assert.That(summary.rolls[1].learned, Is.False);
            Assert.That(summary.rolls[1].gatePassed, Is.False);
            Assert.That(summary.rolls[1].CanReveal, Is.True, "a miss is revealed too");
            Assert.That(summary.rolls[1].outcome, Is.EqualTo(ProgressionGrantOutcome.NoFolioIssued));
            Assert.That(summary.StarsGained, Is.EqualTo(2));
            Assert.That(summary.LearnedCount, Is.EqualTo(1));
            Assert.That(summary.ReachedMaxStars, Is.False);

            Assert.That(StarUpCopy.Title(summary), Is.EqualTo("STAR UP!"));
            Assert.That(StarUpCopy.Subtitle(summary), Is.EqualTo("Reached 3 stars!"));
            Assert.That(StarUpCopy.RollLabel(summary.rolls[0]), Is.EqualTo("STAR 2"));
            Assert.That(StarUpCopy.RollHeader(summary.rolls[0]), Is.EqualTo("MOVE ROLL  ·  STAR 2"));
            Assert.That(StarUpCopy.HitCaption(summary.rolls[0]), Is.EqualTo("NEW MOVE  20%"));
            Assert.That(StarUpCopy.MissCaption(summary.rolls[0]), Is.EqualTo("NO MOVE  80%"));
            Assert.That(StarUpCopy.RollResult(summary.rolls[0]), Is.EqualTo("NEW MOVE!"));
            Assert.That(StarUpCopy.LearnedMoveLine(summary.rolls[0]), Is.EqualTo("Flame Charge"));
            Assert.That(StarUpCopy.RollResult(summary.rolls[1]), Is.EqualTo("NO NEW MOVE"));
            Assert.That(StarUpCopy.CycleHeader(summary), Is.Empty, "no next-star preview below five stars");
            Assert.That(StarUpCopy.CycleNote(summary), Is.Empty);
            Assert.That(StarUpCopy.HasUnconfirmedRoll(summary), Is.False);
        }

        [Test]
        public void Summary_FifthStarIsTheMaxForTheCycle()
        {
            ChainlingXpReward reward = Reward(4, 5, 5800, 6800, 5);
            reward.progressionGrants.Add(Grant(5, ProgressionGrantOutcome.IssuanceError, 50));

            StarUpSummary summary = Build(reward);

            Assert.That(summary.ReachedMaxStars, Is.True);
            Assert.That(summary.AtMaxStars, Is.True);
            Assert.That(summary.IsMaxCycle, Is.False);
            Assert.That(summary.nextCycleRamCost, Is.EqualTo(1000));
            Assert.That(summary.masteryXpPerCycle, Is.EqualTo(3000));

            Assert.That(StarUpCopy.Title(summary), Is.EqualTo("MAX STARS!"));
            Assert.That(StarUpCopy.Subtitle(summary), Is.EqualTo("Max stars for Cycle I!"));
            Assert.That(StarUpCopy.CycleHeader(summary), Is.EqualTo("NEXT CYCLE"));
            Assert.That(StarUpCopy.CycleNote(summary),
                Is.EqualTo("Begin Cycle II on its GROWTH page for 1,000 RAM: stars reset and its stats rise for good."));
            Assert.That(summary.rolls[0].CanReveal, Is.True, "the roll passed; only saving its move failed");
            Assert.That(StarUpCopy.RollResult(summary.rolls[0]), Is.EqualTo("COULDN'T CONFIRM"));
            Assert.That(StarUpCopy.IsUnconfirmed(summary.rolls[0]), Is.True);
            Assert.That(StarUpCopy.HasUnconfirmedRoll(summary), Is.True);
        }

        [Test]
        public void Summary_AtMaxCycleIsFullyGrown()
        {
            ChainlingXpReward reward = Reward(4, 5, 13000, 15000, 5);
            reward.rebirthCount = CombatConstants.REBIRTH_MAX;

            StarUpSummary summary = Build(reward);

            Assert.That(summary.IsMaxCycle, Is.True);
            Assert.That(summary.nextCycleRamCost, Is.EqualTo(0));
            Assert.That(StarUpCopy.Subtitle(summary), Is.EqualTo("Fully grown!"));
            Assert.That(StarUpCopy.CycleHeader(summary), Is.EqualTo("MASTERY"));
            Assert.That(StarUpCopy.CycleNote(summary), Does.StartWith("Its final Cycle is done."));
        }

        [Test]
        public void Summary_MasteryCyclesMatchTheirOwnGrants()
        {
            ChainlingXpReward reward = Reward(5, 5, 9000, 12500);
            reward.masteryCyclesCompleted.Add(2);
            reward.progressionGrants.Add(MasteryGrant(1, ProgressionGrantOutcome.NoFolioIssued));
            ProgressionGrantResult second = MasteryGrant(2, ProgressionGrantOutcome.FolioIssued);
            second.moveId = "quick_jab";
            second.moveName = "Quick Jab";
            second.ownedCopyCount = 2;
            reward.progressionGrants.Add(second);

            StarUpSummary summary = Build(reward);

            Assert.That(summary.rolls.Count, Is.EqualTo(1));
            Assert.That(summary.rolls[0].IsMastery, Is.True);
            Assert.That(summary.rolls[0].masteryCycleIndex, Is.EqualTo(2));
            Assert.That(summary.rolls[0].learned, Is.True, "matched to its own cycle, not the first mastery grant");
            Assert.That(StarUpCopy.Title(summary), Is.EqualTo("MASTERY UP!"));
            Assert.That(StarUpCopy.Subtitle(summary), Is.EqualTo("Mastery cycle complete!"));
            Assert.That(StarUpCopy.RollLabel(summary.rolls[0]), Is.EqualTo("MASTERY"));
            Assert.That(StarUpCopy.RollHeader(summary.rolls[0]), Is.EqualTo("MOVE ROLL  ·  MASTERY"));
            Assert.That(StarUpCopy.LearnedMoveLine(summary.rolls[0]), Is.EqualTo("Quick Jab  ·  Owned ×2"));
        }

        [Test]
        public void Summary_StarWithoutARollStillShows()
        {
            StarUpSummary summary = Build(Reward(0, 1, 300, 500, 1));

            Assert.That(summary.rolls.Count, Is.EqualTo(1));
            Assert.That(summary.rolls[0].hasRoll, Is.False);
            Assert.That(summary.rolls[0].CanReveal, Is.False, "nothing to roll");
            Assert.That(StarUpCopy.RollResult(summary.rolls[0]), Is.EqualTo("NO MOVE ROLL"));
            Assert.That(StarUpCopy.Subtitle(summary), Is.EqualTo("Reached 1 star!"));
        }

        [Test]
        public void Summary_EachRollShowsItsOwnStarsOdds()
        {
            MoveDefinitionSO common = Move("move_a", "Move A", RarityTier.Common);
            MoveDefinitionSO rare = Move("move_b", "Move B", RarityTier.Rare);
            var species = ScriptableObject.CreateInstance<SpeciesDefinitionSO>();
            _created.Add(species);
            species.speciesId = "monke";
            species.displayName = "Monke";
            species.progressionMovePool = new List<SpeciesProgressionMoveEntry>
            {
                new SpeciesProgressionMoveEntry { move = common, weight = 23 },
                new SpeciesProgressionMoveEntry { move = rare, weight = 8 },
            };

            ChainlingXpReward reward = Reward(1, 3, 750, 2600, 2, 3);
            reward.knownMoveIds.Add("move_a");
            reward.progressionGrants.Add(Grant(2, ProgressionGrantOutcome.FolioIssued, 20, "move_b", "Move B", 3));
            reward.progressionGrants.Add(Grant(3, ProgressionGrantOutcome.NoFolioIssued, 30));

            StarUpSummary summary = StarUpSummaryBuilder.Build(reward, species, null, Config(), Tables(), null);

            StarUpRoll first = summary.rolls[0];
            Assert.That(first.odds.Count, Is.EqualTo(2));
            Assert.That(first.odds[0].moveId, Is.EqualTo("move_a"), "best odds first");
            Assert.That(first.odds[0].learnPercent + first.odds[1].learnPercent, Is.EqualTo(20f).Within(0.01f),
                "the move list adds up to the chance on the bar");
            Assert.That(StarUpCopy.OddsPercent(first.odds[0]), Is.EqualTo("18%"));
            Assert.That(StarUpCopy.OddsOwned(first.odds[0]), Is.EqualTo("Owned ×1"));
            Assert.That(first.odds[1].ownedCopyCount, Is.EqualTo(0), "the move this roll teaches is not shown as owned before it rolls");
            Assert.That(first.PickedOddsIndex, Is.EqualTo(1));

            StarUpRoll second = summary.rolls[1];
            Assert.That(second.odds[0].learnPercent + second.odds[1].learnPercent, Is.EqualTo(30f).Within(0.01f),
                "star 3's roll uses star 3's chance");
            Assert.That(StarUpCopy.OddsPercent(second.odds[0]), Is.EqualTo("27%"));
            Assert.That(second.odds[1].ownedCopyCount, Is.EqualTo(3), "the copy the first roll taught, at its saved count");
            Assert.That(second.PickedOddsIndex, Is.EqualTo(-1), "a miss picks no move");
        }

        [Test]
        public void Contrast_LightensOnlyTextThatWouldNotRead()
        {
            Color plate = new Color32(0x37, 0x4C, 0x47, 0xFF);
            Color rare = LibraryCardRarityColors.For(RarityTier.Rare);
            Assert.That(UiContrast.Ratio(rare, plate), Is.LessThan(4.5f), "the rare blue is too dark on the plate as it is");
            Color readable = UiContrast.Readable(rare, plate);
            Assert.That(UiContrast.Ratio(readable, plate), Is.GreaterThanOrEqualTo(4.5f));
            Assert.That(readable.b, Is.GreaterThanOrEqualTo(readable.r), "still reads as blue");

            Color cream = new Color(0.851f, 0.910f, 0.871f, 0.4f);
            Assert.That(UiContrast.Readable(cream, plate), Is.EqualTo(cream), "a colour that already reads is kept, alpha included");
            Assert.That(UiContrast.Ratio(Color.white, Color.black), Is.EqualTo(21f).Within(0.01f));
        }

        [Test]
        public void Copy_RowTagsButtonsAndChanceLabel()
        {
            Assert.That(StarUpCopy.RowTag(ProgressionGrantEventType.StarUp, 3), Is.EqualTo("STAR UP!"));
            Assert.That(StarUpCopy.RowTag(ProgressionGrantEventType.StarUp, 5), Is.EqualTo("MAX STARS!"));
            Assert.That(StarUpCopy.RowTag(ProgressionGrantEventType.MasteryCycle, 5), Is.EqualTo("MASTERY!"));
            Assert.That(StarUpCopy.MoveChanceLabel(30), Is.EqualTo("Move chance: 30%"));
            Assert.That(StarUpCopy.MoveChanceLabel(130), Is.EqualTo("Move chance: 100%"));
            Assert.That(StarUpCopy.Stars(1), Is.EqualTo("1 star"));
            Assert.That(StarUpCopy.Stars(4), Is.EqualTo("4 stars"));
            Assert.That(StarUpCopy.RollCounter(0, 1), Is.Empty);
            Assert.That(StarUpCopy.RollCounter(1, 2), Is.EqualTo("ROLL 2 OF 2"));
            Assert.That(StarUpCopy.ButtonLabel(true, true), Is.EqualTo("ROLL FOR MOVE"));
            Assert.That(StarUpCopy.ButtonLabel(false, true), Is.EqualTo("NEXT ROLL"));
            Assert.That(StarUpCopy.ButtonLabel(false, false), Is.EqualTo("CONTINUE"));
            Assert.That(StarUpCopy.MoreOdds(2), Is.EqualTo("+2 more"));
            Assert.That(StarUpCopy.RollPrompt(new StarUpSummary { chainlingName = "Gecko" }, new StarUpRoll { hasRoll = true }),
                Is.EqualTo("Will Gecko learn a new move?"));
        }

        [Test]
        public void Copy_MoveDetailsLabelEachPrintedThing()
        {
            MoveDefinitionSO move = Move("snap_strike", "Snap Strike", RarityTier.Uncommon);
            move.baseType = ChainlingType.Node;
            move.category = MoveCategory.DamagingMelee;
            move.targeting = MoveTargeting.SingleEnemy;
            move.power = 40;
            move.accuracy = 95;
            move.apCost = 2;
            move.description = "Strikes one foe.";
            var grant = new ProgressionGrantResult { chainlingDisplayName = "Monke", ownedCopyCount = 2 };

            List<MoveDetailLine> lines = MoveDetailsCopy.Build(move, grant);

            Assert.That(MoveDetailsCopy.Header(grant), Is.EqualTo("Monke learned a new move!"));
            Assert.That(lines.Count, Is.EqualTo(7));
            AssertLine(lines[0], MoveDetailKind.Type, MoveDetailBeat.Type, "TYPE", "Node");
            AssertLine(lines[1], MoveDetailKind.Rarity, MoveDetailBeat.Rarity, "RARITY", "Uncommon");
            AssertLine(lines[2], MoveDetailKind.Move, MoveDetailBeat.Name, "MOVE", "Snap Strike");
            AssertLine(lines[3], MoveDetailKind.Role, MoveDetailBeat.Name, "ROLE", "Damaging Melee  ·  Single Enemy");
            AssertLine(lines[4], MoveDetailKind.Stats, MoveDetailBeat.Name, "STATS", "Power 40  ·  Accuracy 95%  ·  AP 2");
            AssertLine(lines[5], MoveDetailKind.Effect, MoveDetailBeat.Name, "EFFECT", "Strikes one foe.");
            AssertLine(lines[6], MoveDetailKind.Owned, MoveDetailBeat.Name, "OWNED", "2 copies");

            move.category = MoveCategory.Support;
            move.accuracy = 0;
            Assert.That(MoveDetailsCopy.Stats(move), Is.EqualTo("AP 2"), "no power or accuracy for a move that never rolls to hit");
            Assert.That(MoveDetailsCopy.Owned(new ProgressionGrantResult { ownedCopyCount = 1 }), Is.EqualTo("First copy"));
        }

        [Test]
        public void CycleTerms_NameEachCycle()
        {
            Assert.That(ChainlingCycleTerms.FormatCycleLabel(0), Is.EqualTo("Cycle I"));
            Assert.That(ChainlingCycleTerms.FormatCycleLabel(4), Is.EqualTo("Cycle V"));
            Assert.That(ChainlingCycleTerms.FormatCycleLabel(5), Is.EqualTo("Max Cycle"));
            Assert.That(ChainlingCycleTerms.FormatCycleLabel(9), Is.EqualTo("Max Cycle"));
            Assert.That(ChainlingCycleTerms.FormatCycleNumeral(1), Is.EqualTo("II"));
            Assert.That(ChainlingCycleTerms.IsMaxCycle(4), Is.False);
        }

        [Test]
        public void Panel_ShowsTheOddsThenRollsOnThePress()
        {
            var overlay = new GameObject("Overlay", typeof(RectTransform));
            _created.Add(overlay);
            ((RectTransform)overlay.transform).sizeDelta = new Vector2(2966f, 1333f);
            CombatStarUpPanelView panel = CombatStarUpPanelView.Create(overlay.transform, new StarUpPanelStyle());
            Assert.That(panel.gameObject.activeSelf, Is.False, "built hidden");

            ChainlingXpReward reward = Reward(1, 3, 750, 2600, 2, 3);
            reward.progressionGrants.Add(Grant(2, ProgressionGrantOutcome.FolioIssued, 20, "flame_charge", "Flame Charge", 1));
            reward.progressionGrants.Add(Grant(3, ProgressionGrantOutcome.NoFolioIssued, 30));
            Tween intro = panel.Play(Build(reward), default);
            // The panel's own copy of the rays material exists once it plays.
            RawImage rays = Find(panel.transform, "Rays").GetComponent<RawImage>();
            Assert.That(rays.material.hideFlags & HideFlags.HideAndDontSave, Is.EqualTo(HideFlags.HideAndDontSave), "a runtime copy, not a shared material");
            _created.Add(rays.material);

            Assert.That(intro, Is.Not.Null);
            Assert.That(panel.gameObject.activeSelf, Is.True);
            Assert.That(panel.IsPlayingIntro, Is.True);
            Assert.That(panel.AwaitingInput, Is.False, "the button waits for the intro");
            Assert.That(Text(panel, "StarUpTitle"), Is.EqualTo("STAR UP!"));
            Assert.That(Text(panel, "ChainlingName"), Is.EqualTo("Monke"), "shown in capitals by the text style");
            Assert.That(Text(panel, "Subtitle"), Is.EqualTo("Reached 3 stars!"));
            Assert.That(Text(panel, "RollHeader"), Is.EqualTo("MOVE ROLL  ·  STAR 2"));
            Assert.That(Text(panel, "RollCounter"), Is.EqualTo("ROLL 1 OF 2"));
            Assert.That(Text(panel, "HitCaption"), Is.EqualTo("NEW MOVE  20%"));
            Assert.That(Text(panel, "MissCaption"), Is.EqualTo("NO MOVE  80%"));
            Assert.That(Text(panel, "RollPrompt"), Is.EqualTo("Will Monke learn a new move?"));
            Assert.That(Text(panel, "ResultTitle"), Is.Empty, "no result before the roll");
            Assert.That(Find(panel.transform, "ErrorNote").gameObject.activeSelf, Is.False);
            Assert.That(Find(panel.transform, "NextLine"), Is.Null, "no next-star preview");
            Assert.That(Find(panel.transform, "Next").gameObject.activeSelf, Is.False, "the Cycle note shows only at five stars");
            Color plate = Find(panel.transform, "RollPlate").GetComponent<Image>().color;
            foreach (string name in new[] { "RollCounter", "OddsHeader", "MissCaption", "RollPrompt" })
            {
                Color color = Find(panel.transform, name).GetComponent<TextMeshProUGUI>().color;
                Assert.That(UiContrast.Ratio(color, plate), Is.GreaterThanOrEqualTo(4.5f), name + " reads on the roll plate");
            }

            intro.Complete(true);
            Assert.That(panel.AwaitingRoll, Is.True);
            Assert.That(panel.ContinueButton, Is.Not.Null);
            Assert.That(panel.ContinueButton.interactable, Is.True);
            Assert.That(panel.ContinueButton.navigation.mode, Is.EqualTo(Navigation.Mode.None), "focus cannot wander to the page behind");
            Assert.That(ButtonLabel(panel), Is.EqualTo("ROLL FOR MOVE"));

            Tween roll = panel.Advance();
            Assert.That(roll, Is.Not.Null);
            Assert.That(panel.IsRolling, Is.True);
            Assert.That(panel.ContinueButton.interactable, Is.False, "no button while the roll plays");
            roll.Complete(true);
            Assert.That(panel.Phase, Is.EqualTo(StarUpPanelPhase.ShowingCard), "a learned move prints its card next");
            Assert.That(Text(panel, "ResultTitle"), Is.EqualTo("NEW MOVE!"));
            Assert.That(Text(panel, "ResultDetail"), Is.EqualTo("Flame Charge"));
            StarUpRoll card = panel.TakePendingCard();
            Assert.That(card, Is.Not.Null);
            Assert.That(card.moveId, Is.EqualTo("flame_charge"));
            Assert.That(panel.TakePendingCard(), Is.Null, "handed over once");

            panel.ResumeAfterCard();
            Assert.That(panel.Phase, Is.EqualTo(StarUpPanelPhase.AwaitingNext));
            Assert.That(ButtonLabel(panel), Is.EqualTo("NEXT ROLL"));

            Tween next = panel.Advance();
            Assert.That(next, Is.Not.Null);
            next.Complete(true);
            Assert.That(panel.AwaitingRoll, Is.True);
            Assert.That(panel.RollIndex, Is.EqualTo(1));
            Assert.That(Text(panel, "RollHeader"), Is.EqualTo("MOVE ROLL  ·  STAR 3"));
            Assert.That(Text(panel, "RollCounter"), Is.EqualTo("ROLL 2 OF 2"));
            Assert.That(Text(panel, "HitCaption"), Is.EqualTo("NEW MOVE  30%"));
            Assert.That(Text(panel, "ResultTitle"), Is.Empty, "the last result is cleared before the next roll");

            Tween second = panel.Advance();
            second.Complete(true);
            Assert.That(panel.AwaitingContinue, Is.True);
            Assert.That(panel.TakePendingCard(), Is.Null, "a miss prints no card");
            Assert.That(Text(panel, "ResultTitle"), Is.EqualTo("NO NEW MOVE"));
            Assert.That(ButtonLabel(panel), Is.EqualTo("CONTINUE"));

            Tween close = panel.Advance();
            Assert.That(close, Is.Not.Null);
            Assert.That(panel.ConfirmContinue(), Is.Null, "a second press is ignored");
            close.Complete(true);
            Assert.That(panel.gameObject.activeSelf, Is.False);
            Assert.That(panel.IsOpen, Is.False);
        }

        [Test]
        public void Prefab_IsAuthoredAndNestedHiddenInTheReport()
        {
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(StarUpPanelPrefabPath);
            Assert.That(prefab, Is.Not.Null, "run Tools/Chainbound/Combat/Author Star-Up Panel Prefab");
            var view = prefab.GetComponent<CombatStarUpPanelView>();
            Assert.That(view, Is.Not.Null);
            var serialized = new SerializedObject(view);
            foreach (string field in new[]
                     {
                         "typePalette", "cyclePalette", "typeChromePalette", "raysMaterial", "presentation", "card", "titlePanel",
                         "title", "nameBar", "typeIcon", "nameLabel", "cycleIcon", "portraitStage", "rays", "portrait", "stars",
                         "subtitle", "rollHeader", "chanceBar", "hitFill", "missFill", "needle", "hitCaption", "missCaption",
                         "oddsRowTemplate", "rollPrompt", "resultTitle", "resultDetail", "nextHeader", "cycleNote",
                         "continueButton", "continueLabel", "portraitFrame", "starsPlate", "rollPlate",
                     })
                Assert.That(serialized.FindProperty(field).objectReferenceValue, Is.Not.Null, field);
            Assert.That(serialized.FindProperty("typeChromePalette").objectReferenceValue, Is.InstanceOf<IChainlingTypeChromePalette>(),
                "the Chainlings tab's type colours");

            Transform stage = prefab.transform.Find("Card/PortraitStage");
            Assert.That(stage.GetComponent<Mask>(), Is.Not.Null, "the rays stay inside the card's rounded shape");
            Assert.That(prefab.transform.Find("Card/NameBar/ChainlingName"), Is.Not.Null, "the name sits in the bar with the type and Cycle");
            Assert.That(prefab.transform.Find("Card/TitlePanel/Plate"), Is.Not.Null, "a plain panel, not the encounter banner");
            Image namePlate = prefab.transform.Find("Card/NameBar/Plate").GetComponent<Image>();
            foreach (string path in new[] { "Card/StarsPlate", "Card/RollPlate" })
            {
                Image plate = prefab.transform.Find(path).GetComponent<Image>();
                Assert.That(plate.sprite, Is.EqualTo(namePlate.sprite), path + " has the name bar's shape");
                Assert.That(plate.color, Is.EqualTo(namePlate.color), path + " has the name bar's colour");
            }

            Image frame = prefab.transform.Find("Card/PortraitFrame").GetComponent<Image>();
            Assert.That(frame.color, Is.EqualTo(namePlate.color), "the portrait frame is the name bar's colour");
            Assert.That(frame.rectTransform.sizeDelta - ((RectTransform)stage).sizeDelta, Is.EqualTo(new Vector2(14f, 14f)), "seven units all round, like the frame lines");
            Assert.That(frame.transform.GetSiblingIndex(), Is.LessThan(stage.GetSiblingIndex()), "behind the card");
            Image missFill = prefab.transform.Find("Card/Details/Roll/ChanceBar/FillArea/MissFill").GetComponent<Image>();
            Assert.That(ColorUtility.ToHtmlStringRGB(missFill.color), Is.EqualTo("B33831"), "NO MOVE in the palette red");
            Assert.That(prefab.transform.Find("Card/Details/Next/NextLine"), Is.Null, "no next-star preview");
            Image divider = prefab.transform.Find("Card/Divider").GetComponent<Image>();
            Assert.That(ColorUtility.ToHtmlStringRGB(divider.color), Is.EqualTo("B2BA90"), "the frame's green");
            Assert.That(divider.rectTransform.sizeDelta.x, Is.EqualTo(7f).Within(0.5f), "as thick as the frame line");
            foreach (TextMeshProUGUI text in prefab.GetComponentsInChildren<TextMeshProUGUI>(true))
                Assert.That((text.fontStyle & FontStyles.UpperCase) != 0, Is.True, text.name + " is uppercase");
            Assert.That(((TextMeshProUGUI)serialized.FindProperty("continueLabel").objectReferenceValue).text, Is.EqualTo("ROLL FOR MOVE"));

            GameObject details = AssetDatabase.LoadAssetAtPath<GameObject>(MoveDetailsPrefabPath);
            Assert.That(details, Is.Not.Null, "the move details panel is a prefab too");
            var detailsView = details.GetComponent<CombatMoveDetailsPanelView>();
            Assert.That(detailsView, Is.Not.Null);
            var detailsSerialized = new SerializedObject(detailsView);
            foreach (string field in new[] { "group", "header", "linesRoot", "lineTemplate" })
                Assert.That(detailsSerialized.FindProperty(field).objectReferenceValue, Is.Not.Null, "details " + field);

            GameObject report = AssetDatabase.LoadAssetAtPath<GameObject>(ReportPrefabPath);
            Transform nested = report.transform.Find(CombatStarUpPanelView.ObjectName);
            Assert.That(nested, Is.Not.Null, "the report finds the panel by name");
            Assert.That(nested.gameObject.activeSelf, Is.False, "hidden until a star-up plays");
            Assert.That(PrefabUtility.GetCorrespondingObjectFromSource(nested.gameObject), Is.EqualTo(prefab), "an instance of the prefab, so edits to it carry over");
            Transform nestedDetails = report.transform.Find(CombatMoveDetailsPanelView.ObjectName);
            Assert.That(nestedDetails, Is.Not.Null, "the report finds the details panel by name");
            Assert.That(nestedDetails.gameObject.activeSelf, Is.False);
            Assert.That(PrefabUtility.GetCorrespondingObjectFromSource(nestedDetails.gameObject), Is.EqualTo(details));
        }

        [Test]
        public void FolioCard_ShowsOneContinueInThePageStyleOverThePageButton()
        {
            var overlay = new GameObject("Overlay", typeof(RectTransform));
            _created.Add(overlay);
            ((RectTransform)overlay.transform).sizeDelta = new Vector2(2966f, 1333f);
            Button pageButton = PageButton(overlay.transform, out RectTransform pageRect);

            ProgressionFolioPresentationSO profile = ProgressionFolioPresentationSO.CreateRuntimeDefault();
            _created.Add(profile);
            CombatProgressionFolioRevealView folio = CombatProgressionFolioRevealView.Create(overlay.transform, null);
            folio.UseContinueStyle(pageButton);
            folio.UseContinueStyle(pageButton);
            Tween print = folio.Play(IssuedGrant(), null, null, profile);
            Assert.That(folio.GetComponent<Image>().color, Is.EqualTo(profile.backdropColor), "the profile's backdrop dims the page");

            print.Complete(true);
            Assert.That(folio.AwaitingContinue, Is.True);
            var continues = new List<Button>();
            foreach (Button button in folio.GetComponentsInChildren<Button>(true))
            {
                if (button.name == "ContinueButton")
                    continues.Add(button);
            }

            Assert.That(continues.Count, Is.EqualTo(1), "the paper Continue is replaced, not doubled, even when styled twice");
            Button shown = continues[0];
            Assert.That(shown.gameObject.activeInHierarchy, Is.True);
            Assert.That(shown.interactable, Is.True, "the copy is live even though the page's button is not");
            Assert.That(Vector3.Distance(shown.transform.position, pageRect.position), Is.LessThan(0.01f), "it sits exactly over the page's Continue");
            Assert.That(((RectTransform)shown.transform).rect.size, Is.EqualTo(pageRect.rect.size));

            folio.ConfirmContinue();
            Assert.That(folio.gameObject.activeSelf, Is.False);
        }

        [Test]
        public void FolioCard_LabelsEachPrintedThingBesideTheCard()
        {
            var overlay = new GameObject("Overlay", typeof(RectTransform));
            _created.Add(overlay);
            ((RectTransform)overlay.transform).sizeDelta = new Vector2(2966f, 1333f);
            ProgressionFolioPresentationSO profile = ProgressionFolioPresentationSO.CreateRuntimeDefault();
            _created.Add(profile);
            CombatProgressionFolioRevealView folio = CombatProgressionFolioRevealView.Create(overlay.transform, null);
            CombatMoveDetailsPanelView details = CombatMoveDetailsPanelView.Create(overlay.transform, new StarUpPanelStyle());
            folio.UseDetailsPanel(details);
            folio.UseDetailsPanel(details);
            Assert.That(details.transform.parent, Is.EqualTo(folio.transform), "the panel moves under the card overlay");
            Assert.That(details.gameObject.activeSelf, Is.False);

            MoveDefinitionSO move = Move("hub_heal", "Hub Heal", RarityTier.Uncommon);
            move.baseType = ChainlingType.Node;
            move.category = MoveCategory.Support;
            move.targeting = MoveTargeting.AllAllies;
            move.apCost = 3;
            move.description = "Heal all allies for 15% of core HP.";
            ProgressionGrantResult grant = IssuedGrant();
            grant.chainlingDisplayName = "Monke";
            grant.ownedCopyCount = 2;

            Tween print = folio.Play(grant, move, null, profile);
            Assert.That(details.gameObject.activeSelf, Is.True);
            Assert.That(Text(details, "Header"), Is.EqualTo("Monke learned a new move!"));
            Assert.That(Find(folio.transform, "LibraryCardRoot").GetComponent<RectTransform>().anchoredPosition.x, Is.LessThan(0f), "the card moves left");
            Assert.That(((RectTransform)details.transform).anchoredPosition.x, Is.GreaterThan(0f), "the panel sits on its right");
            Assert.That(Find(details.transform, "Line0").GetComponent<CanvasGroup>().alpha, Is.EqualTo(0f), "each line waits for its ink");

            print.Complete(true);
            Assert.That(Text(details, "Line0/Content/Value"), Is.EqualTo("Node"));
            Assert.That(Text(details, "Line1/Content/Value"), Is.EqualTo("Uncommon"));
            Assert.That(Text(details, "Line2/Content/Value"), Is.EqualTo("Hub Heal"));
            Assert.That(Text(details, "Line3/Content/Value"), Is.EqualTo("Support  ·  All Allies"));
            Assert.That(Text(details, "Line4/Content/Value"), Is.EqualTo("AP 3"));
            Assert.That(Text(details, "Line5/Content/Value"), Is.EqualTo("Heal all allies for 15% of core HP."));
            Assert.That(Text(details, "Line6/Content/Value"), Is.EqualTo("2 copies"));
            for (int i = 0; i < 7; i++)
                Assert.That(Find(details.transform, "Line" + i).GetComponent<CanvasGroup>().alpha, Is.EqualTo(1f).Within(0.001f), "line " + i + " shown");

            folio.ConfirmContinue();
            Assert.That(details.gameObject.activeSelf, Is.False);
        }

        private StarUpSummary Build(ChainlingXpReward reward)
        {
            return StarUpSummaryBuilder.Build(reward, null, null, Config(), Tables(), null);
        }

        private ProgressionConfigSO Config()
        {
            ProgressionConfigSO config = ProgressionConfigSO.CreateRuntimeDefault();
            _created.Add(config);
            return config;
        }

        private ChainlingProgressionRewardTablesSO Tables()
        {
            ChainlingProgressionRewardTablesSO tables = ChainlingProgressionRewardTablesSO.CreateRuntimeDefault();
            _created.Add(tables);
            return tables;
        }

        private MoveDefinitionSO Move(string id, string name, RarityTier rarity)
        {
            var move = ScriptableObject.CreateInstance<MoveDefinitionSO>();
            _created.Add(move);
            move.moveId = id;
            move.displayName = name;
            move.rarity = rarity;
            return move;
        }

        private static Button PageButton(Transform parent, out RectTransform pageRect)
        {
            var pageButtonGo = new GameObject("RewardsContinueButton", typeof(RectTransform), typeof(Image), typeof(Button));
            pageButtonGo.transform.SetParent(parent, false);
            var pageButton = pageButtonGo.GetComponent<Button>();
            pageRect = (RectTransform)pageButtonGo.transform;
            pageRect.anchorMin = pageRect.anchorMax = new Vector2(0.5f, 0f);
            pageRect.anchoredPosition = new Vector2(0f, 180f);
            pageRect.sizeDelta = new Vector2(400f, 88f);
            var label = new GameObject("Label", typeof(RectTransform), typeof(TextMeshProUGUI));
            label.transform.SetParent(pageButtonGo.transform, false);
            label.GetComponent<TextMeshProUGUI>().text = "CONTINUE";
            pageButton.interactable = false;
            return pageButton;
        }

        private static ProgressionGrantResult IssuedGrant()
        {
            return new ProgressionGrantResult
            {
                outcome = ProgressionGrantOutcome.FolioIssued,
                eventType = ProgressionGrantEventType.StarUp,
                starIndex = 2,
                gatePassed = true,
                grantSucceeded = true,
                moveId = "hub_heal",
                moveName = "Hub Heal",
            };
        }

        private static ChainlingXpReward Reward(int previousStars, int newStars, int previousXp, int newXp, params int[] crossed)
        {
            return new ChainlingXpReward
            {
                displayName = "Monke",
                speciesId = "monke",
                instanceId = "inst-1",
                previousStars = previousStars,
                newStars = newStars,
                previousMasteryXp = previousXp,
                newMasteryXp = newXp,
                xpEarned = newXp - previousXp,
                starsCrossed = new List<int>(crossed),
            };
        }

        private static ProgressionGrantResult Grant(
            int star,
            ProgressionGrantOutcome outcome,
            int gatePercent,
            string moveId = null,
            string moveName = null,
            int copies = 0)
        {
            return new ProgressionGrantResult
            {
                eventType = ProgressionGrantEventType.StarUp,
                starIndex = star,
                gatePercent = gatePercent,
                outcome = outcome,
                gatePassed = outcome != ProgressionGrantOutcome.NoFolioIssued,
                grantSucceeded = outcome == ProgressionGrantOutcome.FolioIssued,
                moveId = moveId,
                moveName = moveName,
                ownedCopyCount = copies,
            };
        }

        private static ProgressionGrantResult MasteryGrant(int cycle, ProgressionGrantOutcome outcome)
        {
            return new ProgressionGrantResult
            {
                eventType = ProgressionGrantEventType.MasteryCycle,
                starIndex = CombatConstants.STAR_MAX,
                masteryCycleIndex = cycle,
                gatePercent = 50,
                outcome = outcome,
                gatePassed = outcome != ProgressionGrantOutcome.NoFolioIssued,
                grantSucceeded = outcome == ProgressionGrantOutcome.FolioIssued,
            };
        }

        private static void AssertLine(MoveDetailLine line, MoveDetailKind kind, MoveDetailBeat beat, string label, string value)
        {
            Assert.That(line.kind, Is.EqualTo(kind), label);
            Assert.That(line.beat, Is.EqualTo(beat), label + " beat");
            Assert.That(line.label, Is.EqualTo(label));
            Assert.That(line.value, Is.EqualTo(value), label + " value");
        }

        private static string ButtonLabel(CombatStarUpPanelView panel)
        {
            return panel.ContinueButton.GetComponentInChildren<TextMeshProUGUI>(true).text;
        }

        private static string Text(Component root, string path)
        {
            Transform found = Find(root.transform, path);
            Assert.That(found, Is.Not.Null, path);
            return found.GetComponent<TextMeshProUGUI>().text;
        }

        private static Transform Find(Transform root, string path)
        {
            string[] parts = path.Split('/');
            Transform current = FindDeep(root, parts[0]);
            for (int i = 1; i < parts.Length && current != null; i++)
                current = current.Find(parts[i]);
            return current;
        }

        private static Transform FindDeep(Transform root, string name)
        {
            if (root == null)
                return null;
            if (root.name == name)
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
}
