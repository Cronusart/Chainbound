using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    public sealed class PostBattleRewardsCopyTests
    {
        [Test]
        public void RewardsIntro_NamesEveryChainlingThatGainedExperience()
        {
            Assert.AreEqual("Monke and Gecko gained experience!", Intro(BattleOutcomeKind.Victory, Reward("Monke", 40), Reward("Gecko", 20)));
            Assert.AreEqual(
                "Monke, Gecko and Keyper gained experience!",
                Intro(BattleOutcomeKind.Victory, Reward("Monke", 40), Reward("Gecko", 20), Reward("Keyper", 20)));
            Assert.AreEqual("Gecko gained experience!", Intro(BattleOutcomeKind.Victory, Reward("Monke", 0), Reward("Gecko", 20)));
        }

        [Test]
        public void RewardsIntro_CoversWinsWithoutExperienceDrawsAndCaptures()
        {
            Assert.AreEqual("The win is yours, but no experience this time.", Intro(BattleOutcomeKind.Victory));
            Assert.AreEqual("Neither side gave ground. No experience this time.", Intro(BattleOutcomeKind.Draw));

            var summary = new BattleRewardSummary();
            summary.chainlingRewards.Add(Reward("Monke", 30));
            Assert.AreEqual(
                "Kitsauto joined your Chainlings! Monke gained experience.",
                PostBattleRewardsCopy.RewardsIntro(true, BattleOutcomeKind.Capture, "Kitsauto", summary));
            Assert.AreEqual(
                "The wild Chainling joined your Chainlings!",
                PostBattleRewardsCopy.RewardsIntro(true, BattleOutcomeKind.Capture, "the wild Chainling", new BattleRewardSummary()));
        }

        [Test]
        public void RewardsTitle_MatchesTheOutcome()
        {
            Assert.AreEqual("BATTLE REWARDS", PostBattleRewardsCopy.RewardsTitle(BattleOutcomeKind.Victory));
            Assert.AreEqual("CAPTURED!", PostBattleRewardsCopy.RewardsTitle(BattleOutcomeKind.Capture));
            Assert.AreEqual("REGROUP", PostBattleRewardsCopy.RewardsTitle(BattleOutcomeKind.Defeat));
            Assert.AreEqual("STALEMATE", PostBattleRewardsCopy.RewardsTitle(BattleOutcomeKind.Draw));
        }

        [Test]
        public void GearBonusLine_ListsOnlyBonusesThatApplied()
        {
            Assert.AreEqual(string.Empty, PostBattleRewardsCopy.GearBonusLine(0, 0));
            Assert.AreEqual("Gear bonus: Party XP +5%", PostBattleRewardsCopy.GearBonusLine(5, 0));
            Assert.AreEqual("Gear bonus: Party XP +5%  ·  Bench training +3%", PostBattleRewardsCopy.GearBonusLine(5, 3));
        }

        [Test]
        public void SpoilsLines_GroupMaterialsRarestFirstWithCatalogNames()
        {
            var receipt = new EquipmentDropReceipt
            {
                materials = new[]
                {
                    new EquipmentMaterial { affinity = "gas", grade = "raw", quantity = 1 },
                    new EquipmentMaterial { affinity = "gas", grade = "refined", quantity = 1 },
                    new EquipmentMaterial { affinity = "gas", grade = "raw", quantity = 1 },
                    new EquipmentMaterial { affinity = "mined", grade = "pristine", quantity = 1 },
                },
                picks = 1,
                eligible_defeats = 2,
            };

            List<PostBattleRewardsCopy.SpoilsLine> lines = PostBattleRewardsCopy.BuildSpoilsLines(
                receipt,
                Catalog(),
                new[] { "Small Patch" });

            Assert.AreEqual(5, lines.Count);
            Assert.AreEqual("Unstitching Pick  ×1", lines[0].ToString());
            Assert.AreEqual("Pristine Ore Flake  ×1", lines[1].ToString());
            Assert.AreEqual("Refined Float Membrane  ×1", lines[2].ToString());
            Assert.AreEqual("Raw Float Membrane  ×2", lines[3].ToString());
            Assert.AreEqual("Small Patch  ×1", lines[4].ToString());
            Assert.AreEqual((Color)EquipmentGradeStyle.ScreenInk("pristine"), lines[1].Color, "the Inventory's grade ink");
            Assert.AreEqual((Color)EquipmentGradeStyle.ScreenInk("raw"), lines[3].Color);
            Assert.AreEqual("material_mined", lines[1].Icon);
            Assert.AreEqual("", lines[0].Icon, "picks and items have no material portrait");
            Assert.AreEqual("", lines[4].Icon);
        }

        [Test]
        public void SpoilsList_DrawsAMaterialPortraitOnlyWhenTheSpriteExists()
        {
            var lines = new List<PostBattleRewardsCopy.SpoilsLine>
            {
                new PostBattleRewardsCopy.SpoilsLine("Refined Float Membrane", 1, Color.white, "material_gas"),
                new PostBattleRewardsCopy.SpoilsLine("Small Patch", 1, Color.white),
            };

            string withIcons = PostBattleRewardsCopy.FormatSpoilsList(lines, false, name => name == "material_gas");
            StringAssert.StartsWith("<sprite=\"MaterialIcons\" name=\"material_gas\"><color=#FFFFFF>Refined Float Membrane", withIcons);
            Assert.AreEqual(1, CountOf(withIcons, "<sprite"), "items carry no portrait");

            Assert.AreEqual(0, CountOf(PostBattleRewardsCopy.FormatSpoilsList(lines, false), "<sprite"), "no check, no tag");
            Assert.AreEqual(0, CountOf(PostBattleRewardsCopy.FormatSpoilsList(lines, false, _ => false), "<sprite"),
                "a missing sprite would print as text");
            Assert.AreEqual("material_gas", PostBattleRewardsCopy.MaterialIconName(" Gas "));
        }

        private static int CountOf(string text, string part)
        {
            int count = 0;
            for (int at = text.IndexOf(part, System.StringComparison.Ordinal); at >= 0; at = text.IndexOf(part, at + 1, System.StringComparison.Ordinal))
                count++;
            return count;
        }

        [Test]
        public void SpoilsList_ShowsPendingAndEmptyStates()
        {
            string pending = PostBattleRewardsCopy.FormatSpoilsList(new List<PostBattleRewardsCopy.SpoilsLine>(), true);
            StringAssert.Contains(PostBattleRewardsCopy.MaterialsPending, pending);
            StringAssert.DoesNotContain(PostBattleRewardsCopy.NothingFound, pending);

            string empty = PostBattleRewardsCopy.FormatSpoilsList(null, false);
            StringAssert.Contains(PostBattleRewardsCopy.NothingFound, empty);

            var lines = new List<PostBattleRewardsCopy.SpoilsLine>
            {
                new PostBattleRewardsCopy.SpoilsLine("Raw Float Membrane", 2, Color.white),
            };
            string found = PostBattleRewardsCopy.FormatSpoilsList(lines, false);
            StringAssert.Contains("Raw Float Membrane  ×2", found);
            StringAssert.DoesNotContain(PostBattleRewardsCopy.NothingFound, found);
        }

        [Test]
        public void RareSpoils_AreDetectedForPristineResonantAndPicks()
        {
            Assert.IsFalse(PostBattleRewardsCopy.HasRareSpoils(Receipt("raw")));
            Assert.IsTrue(PostBattleRewardsCopy.HasRareSpoils(Receipt("pristine")));
            Assert.IsTrue(PostBattleRewardsCopy.HasRareSpoils(Receipt("resonant")));
            Assert.IsTrue(PostBattleRewardsCopy.HasRareSpoils(new EquipmentDropReceipt { picks = 1 }));
            Assert.IsFalse(PostBattleRewardsCopy.HasAnySpoils(new EquipmentDropReceipt { eligible_defeats = 1 }));
            Assert.IsFalse(PostBattleRewardsCopy.HasAnySpoils(null));
        }

        [Test]
        public void FamilyName_FallsBackWhenTheCatalogIsMissing()
        {
            Assert.AreEqual("Float Membrane", PostBattleRewardsCopy.FamilyName(Catalog(), "gas"));
            Assert.AreEqual("Gas Material", PostBattleRewardsCopy.FamilyName(null, "gas"));
        }

        [Test]
        public void BattleLog_DropsTheRepeatedNarratorAndKeepsTurnHeaders()
        {
            var entries = new List<CombatNarrationTranscriptEntry>
            {
                Entry(1, "BATTLE LINK", "Monke used Quick Jab!"),
                Entry(1, "BATTLE LINK", "Wild Keyper took 29 damage."),
                Entry(2, "BATTLE LINK", "Gecko used Cipher Shot!"),
                Entry(2, "Prof Charker", "Nice timing!"),
                new CombatNarrationTranscriptEntry
                {
                    turnIndex = 2,
                    kind = CombatNarrationPageKind.BattleResult,
                    speaker = "BATTLE LINK",
                    text = "Victory!",
                },
            };

            string log = PostBattleRewardsCopy.BattleLog(entries);

            StringAssert.DoesNotContain("BATTLE LINK", log);
            StringAssert.Contains("TURN 1", log);
            StringAssert.Contains("TURN 2", log);
            StringAssert.Contains("Monke used Quick Jab!", log);
            StringAssert.Contains("<b>Prof Charker:</b> Nice timing!", log);
            StringAssert.Contains("<b>Victory!</b>", log);
            Assert.AreEqual(PostBattleRewardsCopy.EmptyBattleLog, PostBattleRewardsCopy.BattleLog(null));
        }

        [Test]
        public void Summary_ShowsTurnsTimeAndFoes()
        {
            string summary = PostBattleRewardsCopy.Summary(
                new BattleResult { turnCount = 4, durationSeconds = 52.4f, totalEnemyKOs = 2 },
                false);

            StringAssert.Contains("Turns<pos=38%>4", summary);
            StringAssert.Contains("Battle time<pos=38%>0:52", summary);
            StringAssert.Contains("Foes defeated<pos=38%>2", summary);
            StringAssert.DoesNotContain("transcript", summary);
            Assert.AreEqual("1:05", PostBattleRewardsCopy.FormatBattleTime(65f));
        }

        private static string Intro(BattleOutcomeKind kind, params ChainlingXpReward[] rewards)
        {
            var summary = new BattleRewardSummary();
            summary.chainlingRewards.AddRange(rewards);
            return PostBattleRewardsCopy.RewardsIntro(false, kind, string.Empty, summary);
        }

        private static ChainlingXpReward Reward(string name, int xp)
        {
            return new ChainlingXpReward { displayName = name, xpEarned = xp };
        }

        private static EquipmentDropReceipt Receipt(string grade)
        {
            return new EquipmentDropReceipt
            {
                materials = new[] { new EquipmentMaterial { affinity = "gas", grade = grade, quantity = 1 } },
            };
        }

        private static CombatNarrationTranscriptEntry Entry(int turn, string speaker, string text)
        {
            return new CombatNarrationTranscriptEntry
            {
                turnIndex = turn,
                kind = CombatNarrationPageKind.Action,
                speaker = speaker,
                text = text,
            };
        }

        private static EquipmentCatalog Catalog()
        {
            return new EquipmentCatalog
            {
                families = new[]
                {
                    new EquipmentFamily { id = "gas", name = "Float Membrane" },
                    new EquipmentFamily { id = "mined", name = "Ore Flake" },
                },
            };
        }
    }
}
