using System.Linq;
using NUnit.Framework;

namespace Chainbound.Combat.Tests
{
    /// <summary>
    /// Tiered narration: causes are named when they count, taught once, then left to popups and the log.
    /// Kodiax and Hopoch are the player's side; Enemy Validape is the foe.
    /// </summary>
    public sealed class CombatNarrationSalienceTests
    {
        [Test]
        public void OwnPassive_IsTaughtOnceThenGoesToTheLog()
        {
            CombatEventLog log = NewLog();
            CombatNarrationMemory memory = NewMemory();

            int from = log.EventCount;
            LogPatience(log);
            CombatNarrationActionPlan first = Compose(log, from, memory);
            StringAssert.Contains("Kodiax's Patience raised its Melee Def by 1.", first.consequencePage.text);

            from = log.EventCount;
            LogPatience(log);
            CombatNarrationActionPlan second = Compose(log, from, memory);
            Assert.That(second.consequencePage, Is.Null, "A taught passive is popup-only.");
            Assert.That(second.transcriptEntries.Any(e => e.text.Contains("Kodiax's Patience raised its Melee Def by 1.")), Is.True,
                "It still lands in the battle log.");
        }

        [Test]
        public void FoePassive_IsNamedOnFirstImpactOnly()
        {
            CombatEventLog log = NewLog();
            CombatNarrationMemory memory = NewMemory();

            int from = log.EventCount;
            LogFeeCollector(log);
            CombatNarrationActionPlan first = Compose(log, from, memory);
            StringAssert.Contains("Enemy Validape's Fee Collector drained 1 AP from Kodiax.", first.consequencePage.text);

            from = log.EventCount;
            LogFeeCollector(log);
            CombatNarrationActionPlan second = Compose(log, from, memory);
            Assert.That(second.consequencePage, Is.Null);
        }

        [Test]
        public void AllyPassiveEffect_IsNarratedEveryTime()
        {
            CombatEventLog log = NewLog();
            CombatNarrationMemory memory = NewMemory();

            for (int round = 0; round < 2; round++)
            {
                int from = log.EventCount;
                log.Log(new CombatEvent
                {
                    eventType = CombatEventType.PassiveTriggered,
                    sourceId = "hopoch",
                    targetId = "kodiax",
                    moveId = "uplink_i",
                    causeKind = CombatCauseKind.Passive,
                    causeId = "uplink",
                    causeOwnerId = "hopoch",
                });
                using (log.PushCause(CombatCauseKind.Passive, "uplink", "hopoch"))
                    log.LogAP(1, CombatEventType.APGained, "kodiax", 1, 3, CombatApMutationSource.Gain);
                CombatNarrationActionPlan plan = Compose(log, from, memory);
                StringAssert.Contains("Hopoch's Uplink gave Kodiax 1 AP.", plan.consequencePage.text, $"Round {round + 1}");
            }
        }

        [Test]
        public void BurnTick_TeachesItsRuleThenPromotesOnKo()
        {
            CombatEventLog log = NewLog();
            CombatNarrationMemory memory = NewMemory();

            int from = log.EventCount;
            LogBurnTick(log);
            CombatNarrationActionPlan first = Compose(log, from, memory);
            StringAssert.Contains("Burn dealt 12 damage to Kodiax (burn 6%, re-hit 12%).", first.resolutionPage.text);

            from = log.EventCount;
            LogBurnTick(log);
            CombatNarrationActionPlan quiet = Compose(log, from, memory);
            Assert.That(quiet.resolutionPage, Is.Null, "A taught Burn tick is popup-only.");

            from = log.EventCount;
            LogBurnTick(log);
            log.LogKO(1, "kodiax");
            CombatNarrationActionPlan ko = Compose(log, from, memory);
            StringAssert.Contains("Burn dealt 12 damage to Kodiax.", ko.resolutionPage.text);
            StringAssert.Contains("Kodiax was knocked out!", ko.resolutionPage.text);
        }

        [Test]
        public void StatusTeach_AddsTheGlossaryRuleOnce()
        {
            CombatEventLog log = NewLog();
            CombatNarrationMemory memory = NewMemory();

            int from = log.EventCount;
            LogStatus(log, StatusId.Drained, CombatEventType.ChemistryStatusApplied);
            CombatNarrationActionPlan first = Compose(log, from, memory);
            StringAssert.Contains("Enemy Validape became Drained (next regen cut to +1).", first.consequencePage.text);

            from = log.EventCount;
            LogStatus(log, StatusId.Drained, CombatEventType.ChemistryStatusApplied);
            CombatNarrationActionPlan second = Compose(log, from, memory);
            Assert.That(second.consequencePage, Is.Null);
        }

        [Test]
        public void GatingStatus_IsAlwaysLive()
        {
            CombatEventLog log = NewLog();
            CombatNarrationMemory memory = NewMemory();

            for (int round = 0; round < 2; round++)
            {
                int from = log.EventCount;
                LogStatus(log, StatusId.EncryptedSeal, CombatEventType.StatusApplied);
                CombatNarrationActionPlan plan = Compose(log, from, memory);
                StringAssert.Contains("Enemy Validape became Sealed.", plan.consequencePage.text, $"Round {round + 1}");
            }
        }

        [Test]
        public void ConsequencePage_KeepsThreeLinesAndLogsTheRest()
        {
            CombatEventLog log = NewLog();
            CombatNarrationMemory memory = NewMemory();
            int from = log.EventCount;
            log.Log(new CombatEvent { eventType = CombatEventType.MoveUsed, sourceId = "kodiax", targetId = "enemy", moveId = "move" });
            StatusId[] statuses = { StatusId.Corroded, StatusId.Slowed, StatusId.Jammed, StatusId.Exposed, StatusId.Taxed };
            for (int i = 0; i < statuses.Length; i++)
                LogStatus(log, statuses[i], CombatEventType.StatusApplied);

            CombatNarrationActionPlan plan = Compose(log, from, memory);

            int live = plan.consequencePage.text.Split(new[] { ". " }, System.StringSplitOptions.None).Length;
            Assert.That(live, Is.EqualTo(3), "Three cause lines at most.");
            Assert.That(plan.transcriptEntries.Count(e => e.kind == CombatNarrationPageKind.System), Is.EqualTo(2));
        }

        [Test]
        public void AllyWall_NamesItsCasterAndWhoItGuarded()
        {
            CombatEventLog log = NewLog();
            int from = log.EventCount;
            log.Log(new CombatEvent { eventType = CombatEventType.MoveUsed, sourceId = "enemy", targetId = "kodiax", moveId = "move" });
            WallInterceptPayload payload = WallInterceptPayload.Create(
                1, 1, WallInterceptMode.WallBlocked, true, false, false, string.Empty,
                ContactType.Contact, MoveCategory.DamagingMelee, 1f, 20, 0, true, 0, 1, true, false,
                "blockade", damageAbsorbed: 20);
            payload.wallCasterId = "hopoch";
            log.LogBarrierBlocked(1, "enemy", "kodiax", "move", payload.ToJson());

            CombatNarrationActionPlan plan = Compose(log, from, NewMemory());

            StringAssert.Contains("Hopoch's Blockade blocked all 20 damage for Kodiax.", plan.resolutionPage.text);
        }

        [Test]
        public void WithoutMemory_PassiveLineNamesThePassive()
        {
            CombatEventLog log = NewLog();
            LogPatience(log);

            CombatNarrationActionPlan plan = CombatNarrationComposer.ComposeAction(log, 0, log.EventCount, null, 1, 0);

            StringAssert.Contains("Kodiax's Patience activated.", plan.consequencePage.text);
        }

        [Test]
        public void SamePassiveOnTwoFoes_SharesOneLine()
        {
            CombatEventLog log = NewLog();
            CombatNarrationMemory memory = NewMemory();
            int from = log.EventCount;
            LogPatience(log, "enemy");
            LogPatience(log, "enemy2");

            CombatNarrationActionPlan plan = Compose(log, from, memory);

            Assert.AreEqual("Enemy Validape and Enemy Minefolk gained Melee Def +1 from Patience.", plan.consequencePage.text);
        }

        [Test]
        public void SamePassiveOnAnotherTarget_SharesOneLineWithEach()
        {
            CombatEventLog log = NewLog();
            CombatNarrationMemory memory = NewMemory();
            int from = log.EventCount;
            LogFeeCollector(log, "enemy", "kodiax");
            LogFeeCollector(log, "enemy2", "kodiax");

            CombatNarrationActionPlan plan = Compose(log, from, memory);

            Assert.AreEqual("Enemy Validape and Enemy Minefolk drained 1 AP each from Kodiax with Fee Collector.",
                plan.consequencePage.text);
        }

        [Test]
        public void SamePassiveWithDifferentResults_KeepsSeparateLines()
        {
            CombatEventLog log = NewLog();
            CombatNarrationMemory memory = NewMemory();
            int from = log.EventCount;
            LogFeeCollector(log, "enemy", "kodiax");
            LogFeeCollector(log, "enemy2", "hopoch");

            CombatNarrationActionPlan plan = Compose(log, from, memory);

            StringAssert.Contains("Enemy Validape's Fee Collector drained 1 AP from Kodiax.", plan.consequencePage.text);
            StringAssert.Contains("Enemy Minefolk's Fee Collector drained 1 AP from Hopoch.", plan.consequencePage.text);
        }

        [Test]
        public void SamePassiveOnBothSides_KeepsOneLinePerSide()
        {
            CombatEventLog log = NewLog();
            CombatNarrationMemory memory = NewMemory();
            int from = log.EventCount;
            LogPatience(log, "hopoch");
            LogPatience(log, "enemy");
            LogPatience(log, "enemy2");

            CombatNarrationActionPlan plan = Compose(log, from, memory);

            StringAssert.Contains("Hopoch's Patience raised its Melee Def by 1.", plan.consequencePage.text);
            StringAssert.Contains("Enemy Validape and Enemy Minefolk gained Melee Def +1 from Patience.", plan.consequencePage.text);
        }

        [Test]
        public void Memory_FollowsTheLocalSeat()
        {
            var memory = new CombatNarrationMemory { PlayerTeamIndex = 1 };
            memory.RegisterSide("mine", 1);
            memory.RegisterSide("theirs", 0);

            Assert.That(memory.IsPlayerSide("mine"), Is.True);
            Assert.That(memory.IsPlayerSide("theirs"), Is.False);
        }

        [Test]
        public void BattleLogPanel_ShowsTheLastTwoTurnsGroupedByTurn()
        {
            var transcript = new System.Collections.Generic.List<CombatNarrationTranscriptEntry>();
            for (int turn = 1; turn <= 3; turn++)
            {
                transcript.Add(new CombatNarrationTranscriptEntry { turnIndex = turn, text = $"Line from turn {turn}." });
                transcript.Add(new CombatNarrationTranscriptEntry
                {
                    turnIndex = turn,
                    kind = CombatNarrationPageKind.System,
                    text = $"Logged cause {turn}.",
                });
            }

            string text = CombatBattleLogPanelUGUI.BuildText(transcript);

            StringAssert.DoesNotContain("TURN 1", text);
            StringAssert.Contains("TURN 2" + "\n" + "Line from turn 2." + "\n" + "Logged cause 2.", text);
            StringAssert.Contains("TURN 3" + "\n" + "Line from turn 3.", text);
            Assert.That(CombatBattleLogPanelUGUI.BuildText(null), Is.EqualTo("Nothing has happened yet."));
        }

        private static CombatNarrationActionPlan Compose(CombatEventLog log, int from, CombatNarrationMemory memory)
        {
            return CombatNarrationComposer.ComposeAction(log, from, log.EventCount, null, 1, 0, true, memory);
        }

        private static void LogPatience(CombatEventLog log, string owner = "kodiax", int stages = 1)
        {
            log.Log(new CombatEvent
            {
                eventType = CombatEventType.PassiveTriggered,
                sourceId = owner,
                moveId = "patience_i",
                causeKind = CombatCauseKind.Passive,
                causeId = "patience_passive",
                causeOwnerId = owner,
            });
            using (log.PushCause(CombatCauseKind.Passive, "patience_passive", owner))
                log.LogStageChange(1, owner, CoreStat.MeleeDef, stages, stages, owner);
        }

        private static void LogFeeCollector(CombatEventLog log, string owner = "enemy", string target = "kodiax")
        {
            log.Log(new CombatEvent
            {
                eventType = CombatEventType.PassiveTriggered,
                sourceId = owner,
                targetId = target,
                moveId = "fee_i",
                causeKind = CombatCauseKind.Passive,
                causeId = "fee_collector",
                causeOwnerId = owner,
            });
            using (log.PushCause(CombatCauseKind.Passive, "fee_collector", owner))
                log.LogAP(1, CombatEventType.APSpent, target, -1, 1, CombatApMutationSource.Drain);
        }

        private static void LogBurnTick(CombatEventLog log)
        {
            log.Log(new CombatEvent
            {
                eventType = CombatEventType.HPDotDamage,
                sourceId = "kodiax",
                targetId = "kodiax",
                statusId = StatusId.Rugged,
                intValue = 12,
                intValue2 = 1,
                causeKind = CombatCauseKind.Status,
                causeId = nameof(StatusId.Rugged),
                message = "Burn scorches Kodiax for 12",
            });
        }

        private static void LogStatus(CombatEventLog log, StatusId statusId, CombatEventType type)
        {
            log.Log(new CombatEvent { eventType = type, sourceId = "kodiax", targetId = "enemy", statusId = statusId });
        }

        private static CombatEventLog NewLog()
        {
            var log = new CombatEventLog(7);
            log.RegisterName("kodiax", "Kodiax");
            log.RegisterName("hopoch", "Hopoch");
            log.RegisterName("enemy", "Enemy Validape");
            log.RegisterName("enemy2", "Enemy Minefolk");
            log.RegisterName("move", "Snap Strike");
            log.RegisterName("patience_i", "Patience");
            log.RegisterName("fee_i", "Fee Collector");
            log.RegisterName("uplink_i", "Uplink");
            log.RegisterName("blockade", "Blockade");
            return log;
        }

        private static CombatNarrationMemory NewMemory()
        {
            var memory = new CombatNarrationMemory { PlayerTeamIndex = 0 };
            memory.RegisterSide("kodiax", 0);
            memory.RegisterSide("hopoch", 0);
            memory.RegisterSide("enemy", 1);
            memory.RegisterSide("enemy2", 1);
            return memory;
        }
    }
}
