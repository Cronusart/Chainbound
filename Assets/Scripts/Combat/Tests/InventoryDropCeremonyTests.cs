using NUnit.Framework;
using SignalJam.UI.MenuNavigation;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Chainbound.Combat.Tests
{
    public sealed class InventoryDropCeremonyTests
    {
        private GameObject host;
        private InventoryItemUsePopupController popup;
        private int confirms;
        private int cancels;
        private int lastQuantity;
        private bool held;

        [SetUp]
        public void SetUp()
        {
            host = new GameObject("InventoryDropCeremonyTests", typeof(RectTransform));
            popup = host.AddComponent<InventoryItemUsePopupController>();
            popup.EnsureDefaultLayout(host.GetComponent<RectTransform>());
            confirms = cancels = lastQuantity = 0;
            held = false;
            popup.UseRequested += () => confirms++;
            popup.CancelRequested += () => cancels++;
            popup.DropQuantityChanged += quantity => lastQuantity = quantity;
        }

        [TearDown]
        public void TearDown()
        {
            Object.DestroyImmediate(host);
        }

        private void Open(int max, bool needsHold) =>
            popup.OpenDrop(new InventoryItemCeremonyContext { ItemDisplayName = "Signal Orb" }, 1, max, needsHold, () => held);

        private Transform DropBody => host.transform.Find("UsePopupRoot/UsePopupPanel/DropBody");

        private Button Stepper(string name) => DropBody.Find(name).GetComponent<Button>();

        private string Line(string name) => DropBody.Find(name).GetComponent<TMP_Text>().text;

        [Test]
        public void TouchSteppers_StepAndMaxTakesTheWholeStack()
        {
            Open(12, false);
            Button minus = Stepper("DropMinus");
            Button plus = Stepper("DropPlus");
            Button max = Stepper("DropMax");

            Assert.That(minus.interactable, Is.False, "already at one");
            plus.onClick.Invoke();
            Assert.That(popup.DropQuantity, Is.EqualTo(2));
            max.onClick.Invoke();
            Assert.That(popup.DropQuantity, Is.EqualTo(12));
            Assert.That(lastQuantity, Is.EqualTo(12), "the screen re-checks the rules for the new quantity");
            Assert.That(plus.interactable || max.interactable, Is.False, "nothing past the stack");
            minus.onClick.Invoke();
            Assert.That(popup.DropQuantity, Is.EqualTo(11));
            foreach (Button stepper in new[] { minus, plus, max })
            {
                Assert.That(stepper.navigation.mode, Is.EqualTo(Navigation.Mode.None), "pointer only, so A never submits it");
                Vector2 size = ((RectTransform)stepper.transform).sizeDelta;
                Assert.That(Mathf.Min(size.x, size.y), Is.GreaterThanOrEqualTo(84f), stepper.name + " is a thumb-sized target");
            }
        }

        [Test]
        public void DropBody_ShowsQuantityAndHint_AndASingleUnitHasNoSteppers()
        {
            Open(12, true);

            Assert.That(DropBody.gameObject.activeSelf, Is.True);
            Assert.That(host.transform.Find("UsePopupRoot/UsePopupPanel/SelfConfirmBody").gameObject.activeSelf, Is.False);
            Assert.That(Line("DropQuantity"), Is.EqualTo("1"));
            Assert.That(Line("DropOf"), Is.EqualTo(InventoryDropCopy.OfMax(12)));
            Assert.That(Line("DropStepHint"), Is.EqualTo(InventoryDropCopy.StepHint));
            Assert.That(Line("DropHoldHint"), Is.EqualTo(InventoryDropCopy.HoldHint));
            popup.TryHandleSubmit();
            Assert.That(Line("DropHoldHint"), Does.StartWith(InventoryDropCopy.KeepHolding));

            popup.Close();
            Open(1, false);
            Assert.That(Stepper("DropPlus").gameObject.activeSelf, Is.False);
            Assert.That(Stepper("DropMax").gameObject.activeSelf, Is.False);
            Assert.That(DropBody.Find("DropStepHint").gameObject.activeSelf, Is.False);
            Assert.That(Line("DropOf"), Is.EqualTo(InventoryDropCopy.JustOne));
            Assert.That(Line("DropHoldHint"), Is.EqualTo(InventoryDropCopy.PressHint));
        }

        [Test]
        public void DropBody_IsHiddenForOtherCeremonies()
        {
            Open(12, false);
            popup.ShowNotice("Dropped", "Dropped 1 × Signal Orb.");

            Assert.That(DropBody.gameObject.activeSelf, Is.False);
        }

        [Test]
        public void Stepper_ClampsToOneAndTheMaximum()
        {
            Open(12, false);

            Assert.That(popup.Mode, Is.EqualTo(InventoryItemUsePopupMode.DropConfirm));
            Assert.That(popup.ActiveCeremony, Is.EqualTo(InventoryItemCeremonyId.DropConfirm));
            Assert.That(popup.DropQuantity, Is.EqualTo(1));
            Assert.That(popup.TryStepDrop(-1), Is.False, "never below one");
            Assert.That(popup.TryStepDrop(10), Is.True);
            Assert.That(lastQuantity, Is.EqualTo(11));
            Assert.That(popup.TryStepDrop(10), Is.True);
            Assert.That(popup.DropQuantity, Is.EqualTo(12), "a big step stops at the maximum");
            Assert.That(popup.TryStepDrop(1), Is.False);
        }

        [Test]
        public void SingleUnit_HasNoStepper()
        {
            Open(1, false);

            Assert.That(popup.TryStepDrop(1), Is.False);
            Assert.That(popup.DropQuantity, Is.EqualTo(1));
        }

        [Test]
        public void PressConfirms_WhenNoHoldIsNeeded()
        {
            Open(12, false);

            Assert.That(popup.TryHandleSubmit(), Is.True);
            Assert.That(confirms, Is.EqualTo(1));
        }

        [Test]
        public void Hold_ConfirmsOnlyAfterTheFullHoldAndALetGoCancels()
        {
            Open(12, true);

            popup.TryHandleSubmit();
            Assert.That(confirms, Is.EqualTo(0), "a press only starts the hold");
            Assert.That(popup.DropHolding, Is.True);

            held = true;
            popup.AdvanceDropHold(InventoryItemUsePopupController.DropHoldSeconds * 0.5f);
            Assert.That(popup.DropHoldProgress, Is.EqualTo(0.5f).Within(0.01f));
            Assert.That(confirms, Is.EqualTo(0));

            held = false;
            popup.AdvanceDropHold(0.05f);
            Assert.That(popup.DropHolding, Is.False, "letting go cancels");
            Assert.That(popup.DropHoldProgress, Is.EqualTo(0f));

            popup.TryHandleSubmit();
            held = true;
            popup.AdvanceDropHold(InventoryItemUsePopupController.DropHoldSeconds);
            Assert.That(confirms, Is.EqualTo(1));
            popup.AdvanceDropHold(InventoryItemUsePopupController.DropHoldSeconds);
            Assert.That(confirms, Is.EqualTo(1), "one hold confirms once");
        }

        [Test]
        public void Refusal_KeepsTheDropConfirmForARetry()
        {
            Open(12, true);

            popup.ShowInvalidMessage("Connect to drop Workbench materials and gear.");

            Assert.That(popup.Mode, Is.EqualTo(InventoryItemUsePopupMode.DropConfirm));
            popup.TryHandleSubmit();
            Assert.That(confirms, Is.EqualTo(0), "a retry of a held drop still needs the hold");
            Assert.That(popup.TryStepDrop(1), Is.True, "the stepper still works");
        }

        [Test]
        public void Notice_ShowsItsTitleAndContinuesOnAOrB()
        {
            int continues = 0;
            popup.ContinueRequested += () => continues++;

            popup.ShowNotice("Dropped", "Dropped 5 × Chainling Patch.");

            Assert.That(popup.Mode, Is.EqualTo(InventoryItemUsePopupMode.Result));
            Assert.That(popup.IsOpen, Is.True);
            popup.TryHandleSubmit();
            popup.TryHandleCancel();
            Assert.That(continues, Is.EqualTo(2));
        }

        [Test]
        public void HoldRule_FollowsTheQuantityAndCancelCloses()
        {
            Open(12, false);
            popup.SetDropNeedsHold(true);

            popup.TryHandleSubmit();
            Assert.That(confirms, Is.EqualTo(0), "the last units now need a hold");

            Assert.That(popup.TryHandleCancel(), Is.True);
            Assert.That(cancels, Is.EqualTo(1));
        }
    }
}
