# RAM shop presentation

How the RAM shop in the Player Menu presents its packs, and the rules behind every number it shows. Checkout itself (quote, wallet signature, settlement, recovery) is in [RAM_SHOP_MANUAL_REVIEW_RUNBOOK.md](RAM_SHOP_MANUAL_REVIEW_RUNBOOK.md) and the R2 handoff.

## Where the shop is

- **Gate.** The shop is locked on a new game. It unlocks with the `ram_shop_unlocked` progression flag (Rog sets it, see [Rog's RAM onboarding](../../Narrative/ROG_RAM_ONBOARDING.md)) or once the `chainbound_intro` quest is complete, so existing players keep it on every device. While locked, `PlayerMenuController.OpenRamShop` plays the Invalid cue and opens nothing.
- **Hub entry.** The RAM row on the hub's right-hand panel (`RamShopHubEntry`). Locked, it is a plain balance row. Unlocked, it shows `SHOP >` under the balance, Right from any tab reaches it, Left goes back to that tab, and a tap opens the shop. The hit area (348 x 108) is larger than the 300 x 50 row.
- **Deep link.** `OpenRamShop(RamShopOpenRequest)` can carry a target (Rog's 1,000 RAM). The shop then lands on the cheapest pack that covers the target minus the balance, stamps it **COVERS IT**, and shows a banner over the tender rail: `ROG · KITSAUTO VARIANT · 1,000 RAM · YOU HAVE 120 RAM`. B or CLOSE in a shop opened this way closes the whole menu, so the narrative step that opened it can continue.

## Cards come from the catalog

- One authored card cell is cloned per catalog pack, smallest first. Nothing about a pack is hardcoded in the prefab.
- `RamShopPresentationSO` (`Assets/Data/UI/RamShopPresentation.asset`) gives each SKU its name, tagline, 8-frame art, accent and an optional POPULAR PICK badge. A SKU it doesn't list still shows, with the catalog name and fallback art.
- A server-approved badge (`ram_shop_bundles.approved_badge`) replaces the presentation badge. BEST VALUE is always computed.
- Without a catalog (offline) the authored cards show greyed with `OFFLINE`; the last catalog of the session shows at once on a reopen while it refreshes. The headline gives the reason (a catalog that didn't load reads "Can't reach the RAM market right now", since no checkout was tried) and the status line under it says "RETRY checks the market again" rather than repeating it.
- Focus always lands on a pack, never the tender: the requested pack, else the featured one, else the first pack showing (an offline shop has no featured card).
- The deep-link banner is upper case throughout, so a species display name ("Kitsauto") reads like the rest of the headline.

## Honest value math

All in `RamShopValueMath`; tests in `RamShopValueMathTests`.

- **Standard rate.** The entry (cheapest) pack's RAM per whole dollar. With store-style prices the entry price rounds up to the dollar: 100 RAM for $0.99 is a standard of **100 RAM per $1**. The rounding applies only when the entry price is within 2% below a whole dollar; otherwise the entry pack's exact rate is the standard.
- **Bonus.** Each pack's standard RAM is the rate times its price, also rounded up to whole dollars ($4.99 counts as $5, so 500). The bonus is what the pack gives beyond that: 525 RAM for $4.99 is `500 + 25 BONUS`, `+5% RAM`. The percentage rounds down. Rounding a pack's price up can only shrink its bonus, so the shop never overstates one; a property test checks this over random ladders.
- **Best value.** The highest RAM per price unit actually paid (unrounded). It is shown only when that pack beats the standard.
- **No USD prices** (today's SOL catalog): bonuses come from the selected tender's atomic amounts against the entry pack's exact rate, with no rounding.
- Nothing on the screen claims cash value. The info strip states the standard: `STANDARD RATE 100 RAM PER $1 · BIGGER PACKS ADD BONUS RAM`.

### The ladder (decision 6; live on devnet)

| SKU | Price | Standard RAM | Bonus | Total |
|---|---|---|---|---|
| `ram_t1` | $0.99 | 100 | none | 100 |
| `ram_t2` | $4.99 | 500 | +5% (25) | 525 |
| `ram_t3` | $9.99 | 1,000 | +10% (100) | 1,100 |
| `ram_t4` | $19.99 | 2,000 | +15% (300) | 2,300 |
| `ram_t5` | $49.99 | 5,000 | +25% (1,250) | 6,250 |

Prices are in USD and paid in SOL at quote time (Pyth SOL/USD, fail closed): see [RAM_SHOP_USD_PRICING.md](RAM_SHOP_USD_PRICING.md). That backend is live on devnet since 2026-12-10, with the five packs below. The old three SOL packs (`ram_5`, `ram_20`, `ram_100`) are disabled but kept, so their orders still resolve.

## What a card shows

`RamBundleCardPresenter.Bind(RamShopCardModel)`:

| Part | Content |
|---|---|
| Badge tab | BEST VALUE, a server-approved badge, or POPULAR PICK |
| Title | The presentation title, in the pack's accent |
| Bonus line | `500 + 25 BONUS`, or the tagline for the entry pack |
| Ribbon | `+5% RAM` over the art's corner; hidden at 0%. The band (0.41 to 1.05 of the card) overhangs the right edge, but its text stops inside the card, so the focused card's frame never crosses it |
| Art | 8 frames at 8 fps with a slight pulse; the halo takes the accent |
| Amount | `525 RAM` |
| Price | `$4.99`, or the tender amount without USD prices |
| Price note | `~0.0333 SOL`: the indicative tender amount, four decimals. The confirm sheet shows the exact locked amount. |
| COVERS IT | Only on the deep link's pack |

The featured card (best value, else the badged pick, else the middle pack) is 1.3x wider and gets a shine sweep every 3.5 s. The pixel font has no `≈` or `▸`, so the copy uses `~` and `>`; the small `+` is drawn at 150% size.

## Layout

- Header and signal bar sit below the HUD's top-centre notch (screen y 0.889) at every phone shape.
- Five cards fit side by side at 20:9, 16:9 and 21:9 with every label inside its box (`PlayerMenuPhoneLayoutTests.RamShop_*`).
- Tender buttons show only for tenders the catalog prices; with SOL alone the rail reads `PAY WITH: SOL`.

## Motion and sound

All DOTween, unscaled, killed on hide (`RamShopFx`, `RamBundleCardPresenter`).

- **Entrance:** the signal bar wipes, the header drops in, the balance pops, the cards rise in order, then each ribbon slams in and counts up and the badges and stamp pop.
- **Confirm sheet:** a backdrop dims the whole shop (taps can't reach the cards) and the sheet slides up. Its countdown shows the real quote lifetime (`PRICE HELD 0:42`); after it runs out, CONFIRM re-quotes.
- **Processing:** the cards dim and stop taking input.
- **Success:** the sheet closes, the bought card pops, RAM chips arc into the balance while it counts up with ticks, a `+1,100 RAM` stamp slams with a jolt, and palette-locked confetti bursts. A or B skips to the end. The shared balance store gets the authoritative total.
- **Failure:** the card shakes and a red stamp lands (`NOT COMPLETED`, or `DECLINED` when the wallet refused; "nothing was charged" appears only then).
- **Sounds** reuse menu cues: Confirm on a pack or tender, Invalid on a pack that can't be bought, HealTick for the count, ReviveComplete for the purchase.

## Files

`RamShopScreen`, `RamBundleCardPresenter`, `RamShopCardModels`, `RamShopValueMath`, `RamShopPresentationSO`, `RamShopFx`, `RamShopHubEntry`, `RamShopOpenRequest` (`Assets/Scripts/UI/MenuNavigation/RamShop/`); `RamShopView.prefab`, `PlayerMenuRoot.prefab`.

## Not done

- USD pricing on the server (migration, Pyth adapter, new catalog version) waits for the price table to be confirmed.
- Art: the $9.99 and $49.99 tiers reuse the 20 and 100 bundle frames until `T3Bundle` and `T5Bundle` exist.
- RAM chips drifting behind the featured card (planned idle effect) were left out; the shine sweep carries the idle motion.
