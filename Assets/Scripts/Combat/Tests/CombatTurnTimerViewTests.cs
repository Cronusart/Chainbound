using NUnit.Framework;
using UnityEngine;
using Chainbound.Combat;

namespace Chainbound.Combat.Tests
{
    public class CombatTurnTimerViewTests
    {
        private GameObject _canvas;

        [TearDown]
        public void TearDown()
        {
            if (_canvas != null)
                Object.DestroyImmediate(_canvas);
        }

        [Test]
        public void FormatSecondsRoundsUpAndNeverGoesNegative()
        {
            Assert.AreEqual("1:00", CombatTurnTimerViewUGUI.FormatSeconds(60f));
            Assert.AreEqual("0:42", CombatTurnTimerViewUGUI.FormatSeconds(41.2f));
            Assert.AreEqual("0:01", CombatTurnTimerViewUGUI.FormatSeconds(0.3f));
            Assert.AreEqual("0:00", CombatTurnTimerViewUGUI.FormatSeconds(0f));
            Assert.AreEqual("0:00", CombatTurnTimerViewUGUI.FormatSeconds(-4f));
        }

        [Test]
        public void UrgencyEscalatesAtTenAndFiveSeconds()
        {
            Assert.AreEqual(CombatTurnTimerViewUGUI.Urgency.Calm, CombatTurnTimerViewUGUI.UrgencyFor(30f));
            Assert.AreEqual(CombatTurnTimerViewUGUI.Urgency.Warning, CombatTurnTimerViewUGUI.UrgencyFor(10f));
            Assert.AreEqual(CombatTurnTimerViewUGUI.Urgency.Warning, CombatTurnTimerViewUGUI.UrgencyFor(5.5f));
            Assert.AreEqual(CombatTurnTimerViewUGUI.Urgency.Critical, CombatTurnTimerViewUGUI.UrgencyFor(5f));
        }

        [Test]
        public void StatusLineWarnsBeforeTheForfeitingTimeout()
        {
            Assert.AreEqual(string.Empty, CombatTurnTimerViewUGUI.BuildStatusLine(0, 0, 3));
            Assert.AreEqual("Time ran out: you rested (1/3).", CombatTurnTimerViewUGUI.BuildStatusLine(1, 0, 3));
            Assert.AreEqual(
                "Time ran out: you rested (2/3). One more forfeits the match.",
                CombatTurnTimerViewUGUI.BuildStatusLine(2, 0, 3));
            Assert.AreEqual("Opponent ran out of time (2/3).", CombatTurnTimerViewUGUI.BuildStatusLine(0, 2, 3));
            Assert.AreEqual("Time ran out: you rested.", CombatTurnTimerViewUGUI.BuildStatusLine(1, 1, 0));
        }

        [Test]
        public void FindOrCreateBuildsOneHiddenNonBlockingView()
        {
            _canvas = new GameObject("TimerTestCanvas", typeof(RectTransform), typeof(Canvas));
            var root = _canvas.GetComponent<RectTransform>();

            CombatTurnTimerViewUGUI first = CombatTurnTimerViewUGUI.FindOrCreate(root, null);
            CombatTurnTimerViewUGUI second = CombatTurnTimerViewUGUI.FindOrCreate(root, null);

            Assert.IsNotNull(first);
            Assert.AreSame(first, second);
            CanvasGroup[] groups = first.GetComponentsInChildren<CanvasGroup>(true);
            Assert.AreEqual(2, groups.Length);
            for (int i = 0; i < groups.Length; i++)
            {
                Assert.AreEqual(0f, groups[i].alpha);
                Assert.IsFalse(groups[i].blocksRaycasts);
            }

            UnityEngine.UI.Graphic[] graphics = first.GetComponentsInChildren<UnityEngine.UI.Graphic>(true);
            for (int i = 0; i < graphics.Length; i++)
                Assert.IsFalse(graphics[i].raycastTarget, graphics[i].name);
        }
    }
}
