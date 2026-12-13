using Chainbound.Combat.Core;
using NUnit.Framework;

namespace Chainbound.Combat.Tests
{
    public sealed class CombatPostBattleRamCopyTests
    {
        [Test]
        public void RamLine_Victory_ReportsAppliedReceipt()
        {
            Assert.AreEqual("+12 RAM", PostBattleRewardsCopy.RamLine(false, Settled(12, 12, 12, 100)));
        }

        [Test]
        public void RamLine_ZeroOrDefeat_DoesNotPromiseAGrant()
        {
            Assert.AreEqual("No RAM this time", PostBattleRewardsCopy.RamLine(false, Zero("capture")));
            Assert.AreEqual("No RAM lost", PostBattleRewardsCopy.RamLine(true, Zero("defeat")));
        }

        [Test]
        public void RamLine_DoesNotUseSettlementJargon()
        {
            string copy = PostBattleRewardsCopy.RamLine(false, Settled(5, 5, 5, 100)).ToLowerInvariant();
            StringAssert.DoesNotContain("authoritative", copy);
            StringAssert.DoesNotContain("settlement", copy);
            StringAssert.DoesNotContain("granted", copy);
        }

        [Test]
        public void RamLine_DailyCap_ReportsPartialOrZeroTruthfully()
        {
            string partial = PostBattleRewardsCopy.RamLine(false, Settled(25, 5, 100, 100));
            StringAssert.StartsWith("+5 RAM", partial);
            StringAssert.Contains("Daily limit reached", partial);
            Assert.AreEqual(
                "Daily RAM limit reached",
                PostBattleRewardsCopy.RamLine(false, Settled(5, 0, 100, 100, "daily_cap_reached")));
        }

        [Test]
        public void RamLine_MissingReceipt_DoesNotShowAnAmount()
        {
            string copy = PostBattleRewardsCopy.RamLine(false, null);
            StringAssert.StartsWith("RAM not confirmed", copy);
            StringAssert.DoesNotContain("+", copy);
        }

        [Test]
        public void RamLine_PendingReceipt_SaysItIsSyncing()
        {
            string copy = PostBattleRewardsCopy.RamLine(false, BattleRewardSettlement.Pending("battle-1"));
            StringAssert.StartsWith("RAM syncing", copy);
            StringAssert.DoesNotContain("+", copy);
        }

        [Test]
        public void RewardsIntro_NeverTalksAboutRamOrSaving()
        {
            var summary = new BattleRewardSummary
            {
                ramEarned = 8,
                chainlingRewards = { new ChainlingXpReward { displayName = "Monke", xpEarned = 20 } },
            };

            string copy = PostBattleRewardsCopy.RewardsIntro(false, BattleOutcomeKind.Victory, string.Empty, summary);

            Assert.AreEqual("Monke gained experience!", copy);
            StringAssert.DoesNotContain("RAM", copy);
            StringAssert.DoesNotContain("Confirm", copy);
            StringAssert.DoesNotContain("overworld", copy);
            StringAssert.DoesNotContain("saves", copy);
            StringAssert.DoesNotContain("fills live", copy);
        }

        [Test]
        public void DefeatCopy_PointsToTheRecoveryPointWithoutJargon()
        {
            string intro = PostBattleRewardsCopy.DefeatIntro;
            StringAssert.Contains("recovery point", intro);
            StringAssert.DoesNotContain("Confirm", intro);
            StringAssert.DoesNotContain("client-resolved", intro);
            StringAssert.DoesNotContain("settled", intro);

            Assert.AreEqual(
                "1 knocked-out Chainling was patched up to 50% HP.",
                PostBattleRewardsCopy.RecoveryLine(1, 50));
            Assert.AreEqual(
                "2 knocked-out Chainlings were patched up to 50% HP.",
                PostBattleRewardsCopy.RecoveryLine(2, 50));
            Assert.AreEqual(string.Empty, PostBattleRewardsCopy.RecoveryLine(0, 50));
        }

        private static BattleRewardSettlement Settled(
            long requested,
            long applied,
            long dailyEarned,
            long dailyCap,
            string reason = "granted")
        {
            return new BattleRewardSettlement
            {
                Status = applied > 0 ? BattleRewardStatus.Settled : BattleRewardStatus.Zero,
                RequestedRam = requested,
                AppliedRam = applied,
                DailyEarned = dailyEarned,
                DailyCap = dailyCap,
                BalanceAfter = applied,
                Reason = reason,
            };
        }

        private static BattleRewardSettlement Zero(string reason)
        {
            return new BattleRewardSettlement
            {
                Status = BattleRewardStatus.Zero,
                Reason = reason,
                BalanceAfter = 0,
            };
        }
    }
}
