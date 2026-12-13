using System.Collections.Generic;
using System.Reflection;
using Chainbound.Combat;
using NUnit.Framework;
using SignalJam.UI.MenuNavigation;

public sealed class ChainlingCaptureDossierFallbackTests
{
    [Test]
    public void HydratedRow_TakesTheMoveAtCaptureOnlyWhenItHoldsThatMove()
    {
        MethodInfo fill = typeof(ChainlingCaptureDossierPresenter).GetMethod(
            "FillMoveAtCapture",
            BindingFlags.Static | BindingFlags.NonPublic);
        Assert.NotNull(fill);
        var capture = new ChainlingSnapshot { knownMoveId = " focus_shot " };

        var holds = new ChainlingSnapshot { moveIds = new List<string> { "focus_shot", "" } };
        fill.Invoke(null, new object[] { holds, capture });
        Assert.AreEqual("focus_shot", holds.knownMoveId, "The server row holds the capture's move, so the reveal names it.");

        var other = new ChainlingSnapshot { moveIds = new List<string> { "baseline_jab" } };
        fill.Invoke(null, new object[] { other, capture });
        Assert.IsTrue(string.IsNullOrEmpty(other.knownMoveId), "A row without that move never names it.");

        var recorded = new ChainlingSnapshot { knownMoveId = "baseline_jab", moveIds = new List<string> { "focus_shot" } };
        fill.Invoke(null, new object[] { recorded, capture });
        Assert.AreEqual("baseline_jab", recorded.knownMoveId, "A row that records its own move keeps it.");

        var noMove = new ChainlingSnapshot { moveIds = new List<string> { "focus_shot" } };
        fill.Invoke(null, new object[] { noMove, new ChainlingSnapshot() });
        Assert.IsTrue(string.IsNullOrEmpty(noMove.knownMoveId), "A capture that rolled no move names none.");
    }

    [Test]
    public void ProvisionalEntry_RetainsCommittedIdentityAndPartyPlacement()
    {
        var request = new CaptureDossierRequest
        {
            chainlingId = "captured-chainling-id",
            fallbackDisplayName = "Rattlestake",
            addedToParty = true,
            fallbackSnapshot = new ChainlingSnapshot
            {
                speciesId = "rattlestake",
            },
        };
        var roster = new PlayerRosterSnapshot { partyCount = 1 };
        roster.chainlings.Add(new PlayerRosterEntry
        {
            snapshot = new ChainlingSnapshot { speciesId = "existing-party-member" },
            isPartyMember = true,
            partySlot = 0,
        });

        MethodInfo method = typeof(ChainlingCaptureDossierPresenter).GetMethod(
            "BuildProvisionalEntry",
            BindingFlags.Static | BindingFlags.NonPublic);
        Assert.NotNull(method);

        var entry = method.Invoke(null, new object[] { request, roster }) as PlayerRosterEntry;

        Assert.NotNull(entry);
        Assert.AreEqual("captured-chainling-id", entry.snapshot.backendChainlingId);
        Assert.AreEqual("Rattlestake", entry.snapshot.displayName);
        Assert.IsTrue(entry.isPartyMember);
        Assert.AreEqual(1, entry.partySlot);
    }
}
