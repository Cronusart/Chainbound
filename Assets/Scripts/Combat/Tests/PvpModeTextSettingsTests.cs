using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;

namespace Chainbound.Combat.Tests
{
    public sealed class PvpModeTextSettingsTests
    {
        [Test]
        public void MatchSettingsNameTheBoardAndRefuseWagers()
        {
            PvpModeDefinition mode = PvpModeDefinition.DefaultCasual("pvp_casual");
            MatchmakingConfigSO board = ScriptableObject.CreateInstance<MatchmakingConfigSO>();
            board.turnActionTimeLimitSeconds = 60;
            board.turnForfeitMissedTurns = 3;
            board.queueTimeoutSeconds = 120;

            List<string> lines = PvpModeText.DescribeMatchSettings(mode, board);
            string text = string.Join("\n", lines);

            Assert.That(text, Does.Contain("Turn timer: 60s"));
            Assert.That(text, Does.Contain("Forfeit after 3 missed turns"));
            Assert.That(text, Does.Contain("Search up to 2:00"));
            Assert.That(text, Does.Contain("No rating"));
            Assert.That(text, Does.Contain("No wager"));
            Object.DestroyImmediate(board);
        }

        [Test]
        public void CountdownUsesAClockUntilAnHour()
        {
            Assert.AreEqual(string.Empty, PvpModeText.Countdown(1_000, 0));
            Assert.AreEqual("Ended", PvpModeText.Countdown(2_000, 1_000));
            Assert.AreEqual("1:05", PvpModeText.Countdown(1_000, 1_065));
            Assert.AreEqual("1h 0m", PvpModeText.Countdown(0, 3600));
        }
    }
}
