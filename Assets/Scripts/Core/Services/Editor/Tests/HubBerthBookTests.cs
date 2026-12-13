#if UNITY_EDITOR
using Chainbound.Hub;
using NUnit.Framework;

/// <summary>
/// Every player in the hub gets a berth of their own, keeps it while connected, and frees it on leaving.
/// </summary>
[TestFixture]
public sealed class HubBerthBookTests
{
    [Test]
    public void PlayersTakeTheLowestFreeBerthInTurn()
    {
        var book = new HubBerthBook();
        Assert.AreEqual(0, book.Claim(0, 8), "the host starts at the first berth");
        Assert.AreEqual(1, book.Claim(5, 8));
        Assert.AreEqual(2, book.Claim(9, 8));
    }

    [Test]
    public void APlayerKeepsTheirBerthAndFreesItOnLeaving()
    {
        var book = new HubBerthBook();
        book.Claim(0, 8);
        book.Claim(1, 8);
        Assert.AreEqual(1, book.Claim(1, 8), "asking again keeps the same berth");
        book.Release(0);
        Assert.AreEqual(0, book.Claim(7, 8), "a newcomer takes the berth the leaver freed");
        book.Clear();
        Assert.AreEqual(0, book.Claim(1, 8));
    }

    [Test]
    public void FullHarborDeclinesNewArrivals()
    {
        var book = new HubBerthBook();
        for (ulong id = 0; id < 2; id++)
            book.Claim(id, 2);
        int extra = book.Claim(2, 2);
        Assert.AreEqual(-1, extra);
        Assert.AreEqual(-1, book.Claim(3, 0), "no berths in the scene: fall back to HubSpawn");
    }
}
#endif
