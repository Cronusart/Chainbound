#!/usr/bin/env python3
"""Re-check every factual claim in STATUS_PRIME_SURGE_GUIDE_V1 against the snapshot.

Usage: python3 status_prime_surge_v1_check.py [snapshot_dir] [guide_md] [sim_json]
Default snapshot is /tmp/chainbound_snapshot.
Prints PASS/FAIL per claim with file:line or CSV row. Exit 0 only when all pass.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SNAP = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/chainbound_snapshot")
GUIDE = Path(sys.argv[2] if len(sys.argv) > 2 else Path(__file__).with_name("STATUS_PRIME_SURGE_GUIDE_V1.md"))
SIM = Path(sys.argv[3] if len(sys.argv) > 3 else Path(__file__).with_name("status_prime_surge_v1_sim.json"))

results = []


def add(cid, ok, where, detail):
    results.append((cid, bool(ok), where, detail))


def read(rel):
    path = SNAP / rel
    text = path.read_text(encoding="utf-8", errors="replace")
    return path, text


def find_line(text, needle, start=1):
    for i, line in enumerate(text.splitlines(), 1):
        if needle in line:
            return i
    return 0


def claim_contains(cid, rel, needle, note):
    path, text = read(rel)
    line = find_line(text, needle)
    add(cid, line > 0, f"{rel}:{line}" if line else rel, note if line else f"missing {needle!r}")


def main():
    # --- Prime and Surge are chain marks, not statuses ---
    _, status_id = read("Assets/Scripts/Combat/Runtime/Data/StatusId.cs")
    names = re.findall(r"^\s+([A-Za-z0-9]+)\s*=\s*\d+", status_id, re.M)
    names = [n for n in names if n != "None"]
    add("C-NO-STATUS-PRIME", "Prime" not in names and "Surge" not in names,
        "Assets/Scripts/Combat/Runtime/Data/StatusId.cs",
        f"enum names include Surging and MemeSurge, not Prime or Surge ({len(names)} ids)")
    claim_contains("C-SURGING-ID", "Assets/Scripts/Combat/Runtime/Data/StatusId.cs",
                   "Surging             = 306", "Surging is the +25% next-move status")
    claim_contains("C-MEMESURGE-ID", "Assets/Scripts/Combat/Runtime/Data/StatusId.cs",
                   "MemeSurge           = 213", "MemeSurge is a different, unauthored id")

    inst = "Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs"
    claim_contains("C-PRIME-FIELDS", inst, "public ChainlingType chainPrimeType", "prime type field")
    claim_contains("C-SURGE-TURN", inst, "public int chainSurgeTurn", "once-per-turn stamp")
    claim_contains("C-HAS-PRIME", inst, "public bool HasChainPrime => chainPrimeType != ChainlingType.None",
                   "a prime is any type other than None")
    _, inst_text = read(inst)
    expire = find_line(inst_text, "public void ExpireStaleChainPrime")
    window = "\n".join(inst_text.splitlines()[expire - 1:expire + 4])
    add("C-PRIME-LIFETIME", "turn > chainPrimeTurn" in window and "ClearChainPrime" in window,
        f"{inst}:{expire}", "prime clears when the turn is later than the turn it landed")

    cfg = "Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs"
    claim_contains("C-FLAG-DEFAULT", cfg, "public bool enableChainMarks = false", "chain marks default off")
    claim_contains("C-MODE-DEFAULT", cfg, "public ChemistryOutputMode chemistryOutputMode = ChemistryOutputMode.Legacy",
                   "shipped mode is Legacy")
    claim_contains("C-RESET-FLAGS", cfg, "enableChainMarks = false", "reset keeps chain marks off")
    asset = "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset"
    _, asset_text = read(asset)
    add("C-ASSET-OMITS-FLAGS",
        "enableChainMarks" not in asset_text and "chemistryOutputMode" not in asset_text,
        asset, "the saved asset does not override the code defaults")
    claim_contains("C-STAB-OFF", asset, "enableStab: 0", "STAB is off")
    claim_contains("C-AP-PER-TURN", asset, "apPerTurn: 2", "2 AP at each turn start")

    resolver = "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs"
    _, res_text = read(resolver)
    det = find_line(res_text, "public static bool CanDetonateChainPrime")
    det_body = "\n".join(res_text.splitlines()[det - 1:det + 8])
    add("C-DETONATE-RULES",
        all(s in det_body for s in (
            "relation != ChemistryRelation.Resisted",
            "chainPrimeSourceId != attacker.instanceId",
            "chainPrimeType != attackType",
            "chainSurgeTurn != turn",
        )),
        f"{resolver}:{det}",
        "different Chainling, different type, not resisted, once per foe per turn")
    mark = find_line(res_text, "private void ResolveChainMark")
    mark_body = "\n".join(res_text.splitlines()[mark - 1:mark + 24])
    gain_at = mark_body.find("ChainSurge")
    stamp_at = mark_body.find("relation == ChemistryRelation.Advantage")
    add("C-SURGE-THEN-STAMP",
        "ClearChainPrime()" in mark_body and gain_at > 0 and stamp_at > gain_at
        and 'Gain(attacker, 1,' in mark_body,
        f"{resolver}:{mark}",
        "spend the mark for +1 AP, then an advantage hit writes a new one")
    claim_contains("C-SWAP-CLEARS", resolver, "outgoing?.ClearChainPrime()", "switching out clears the mark")
    claim_contains("C-ONE-ACTION", resolver, "one action per active slot", "one action per Chainling per turn")
    leak = find_line(res_text, "private bool ApplyLeakedActionTax")
    leak_body = "\n".join(res_text.splitlines()[leak - 1:leak + 25])
    add("C-LEAK-SIDE", "HasStatus(actives[i], StatusId.Leaked)" in leak_body and "0.10f" in leak_body,
        f"{resolver}:{leak}", "if anyone on the side is Leaked, the actor loses 10% max HP")

    chem = "Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs"
    claim_contains("C-PREVIEW-SURGE", chem, "preview.wouldSurge = _resolverConfig.enableChainMarks",
                   "the SURGE pill exists only while the flag is on")
    claim_contains("C-BACKLASH-RETIRED", chem, "Retired cells (Backlash) keep their advantage damage and apply nothing.",
                   "Backlash cells deal advantage damage and apply nothing")

    rules = "Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs"
    _, rules_text = read(rules)
    sig = find_line(rules_text, "case ChainlingType.Node:")
    sig_body = "\n".join(rules_text.splitlines()[sig - 1:sig + 16])
    expected_sigs = {
        "Node": "Pumped", "Gas": "Taxed", "Block": "Anchored", "Encrypted": "Jammed",
        "Burned": "Rugged", "Frozen": "Slowed", "Forked": "Splinter", "Mined": "Pumped",
        "Staked": "Drip", "Compressed": "Discount", "Bot": "Drained", "Glitched": "Exposed",
        "Shard": "Shattered",
    }
    missing = [f"{t}->{s}" for t, s in expected_sigs.items() if f"ChainlingType.{t}:" not in sig_body or f"StatusId.{s}" not in sig_body]
    add("C-SIGNATURE-TABLE", not missing, f"{rules}:{sig}",
        "13 signatures" if not missing else "missing " + ", ".join(missing))
    add("C-MEME-NO-CHEM", "ChainlingType.Meme" not in sig_body, f"{rules}:{sig}",
        "Meme has no signature row")
    claim_contains("C-FORKED-ANCHOR", rules, "defender == ChainlingType.Forked", "any advantage into Forked Anchors it")
    claim_contains("C-WALL-GAS", rules, "defender == ChainlingType.Staked && (attacker == ChainlingType.Gas || attacker == ChainlingType.Burned)",
                   "Gas or Burned into Staked applies Isolated")
    claim_contains("C-MODE-ENUM", rules, "Legacy = 0", "Legacy is the zero value")

    clock = "Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs"
    _, clock_text = read(clock)
    add("C-CLOCK-HOLD", "duration == 1 || (target != null && target.hasActedThisTurn)" in clock_text
        and "IsEndStepTickStatus" in clock_text,
        f"{clock}:{find_line(clock_text, 'return duration == 1')}",
        "duration 1, or a target who already moved, skips the grant-turn end tick unless the effect is an end-step tick")
    claim_contains("C-REGEN-CUT", clock, "statusId == StatusId.Drained || statusId == StatusId.MEVExtracted",
                   "signature Drained and MEV cut the next regen")

    proc = "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs"
    _, proc_text = read(proc)
    kindled = find_line(proc_text, "Kindled burns")
    rugged = find_line(proc_text, "signatureBurn")
    add("C-KINDLED-FIRST", kindled > 0 and rugged > kindled, f"{proc}:{kindled}",
        "Kindled ticks before the other end-step statuses")
    claim_contains("C-BURN-TIERS", proc, "SIGNATURE_BURN_TIER_TWO_PERCENT", "signature burn is 6% then 12%")
    claim_contains("C-PRIME-EXPIRES-EOT", proc, "chainling.ExpireStaleChainPrime(turn)",
                   "the mark fades at the end step")
    start = find_line(proc_text, "_apService.Gain(chainling, Math.Max(0, _resolverConfig.apPerTurn - regenCut)")
    add("C-REGEN-MATH", start > 0, f"{proc}:{start}", "turn-start AP is 2 minus the regen cut")

    # Pending statuses apply before that Gain.
    team_start = find_line(res_text, "ApplyPendingTurnStartStatusesForTeam(team, turn);")
    gain_call = find_line(res_text, "_statusProcessor.ProcessStartOfTurn(c, turn, _rng);")
    add("C-THREADLOCK-BEFORE-REGEN", 0 < team_start < gain_call, f"{resolver}:{team_start}",
        "Thread Lock and Frozen Assets land before turn-start AP")
    ap = "Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs"
    claim_contains("C-THREADLOCK-BLOCKS-GAIN", ap, "HasActiveStatus(target, StatusId.ThreadLock)",
                   "Thread Lock blocks AP gain")

    chip = "Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs"
    _, chip_text = read(chip)
    claim_contains("C-CHIP-PRIMED-WORD", chip, 'text = $"PRIMED {chainling.chainPrimeType.ToString().ToUpperInvariant()}"',
                   "the chain mark chip says PRIMED plus the type")
    claim_contains("C-CHIP-SURGING", chip, 'case StatusId.Surging: text = "PRIMED +25%"',
                   "Surging also uses the word PRIMED")
    claim_contains("C-CHIP-SURGE-PILL", chip, 'Wrap(" · SURGE +1 AP"', "preview adds SURGE +1 AP")
    claim_contains("C-TONE-AMBER", chip, 'PrimedOwn: return "FFC24A"', "your next-move chip is amber")
    claim_contains("C-TONE-RED", chip, 'PrimedFoe: return "FF6B5E"', "their next-move chip is red")
    claim_contains("C-TONE-AP", chip, 'Ap: return "7FB2FF"', "AP chips are blue")
    claim_contains("C-DRAINED-PLUS", chip, 'word = signature ? "DRAINED · REGEN +1" : "DRAINED -1 AP"',
                   "signature Drained chip uses a plus")
    glyphs = "Assets/Scripts/Combat/Runtime/Presentation/CombatEffectGlyphs.cs"
    claim_contains("C-GLYPHS", glyphs, 'ArrowPath = "Combat/EffectGlyphs/effect_arrow"',
                   "only an arrow and a shield glyph are loaded")
    pngs = list(SNAP.rglob("effect_arrow*")) + list(SNAP.rglob("effect_shield*"))
    add("C-GLYPH-PNG-ABSENT", len(pngs) == 0, "snapshot", "this slim snapshot has no glyph PNG bytes")

    # Status rows
    csv_path = SNAP / "Docs/Specs/Combat/Data/Statuses.csv"
    csv_lines = csv_path.read_text(encoding="utf-8").splitlines()
    header = csv_lines[0].split(",")
    rows = {}
    for n, line in enumerate(csv_lines[1:], 2):
        if not line.strip():
            continue
        key = line.split(",")[0]
        rows[key] = n
    assets = list((SNAP / "Assets/Data/Combat/StatusDef").glob("StatusDef_*.asset"))
    orphans = ["Reinforced", "DustStorm", "BridgedOut", "ForkedChain", "CompressedData", "MemeSurge", "NodeRelay"]
    missing_csv = [n for n in orphans if n not in rows]
    missing_asset = [n for n in orphans if not (SNAP / f"Assets/Data/Combat/StatusDef/StatusDef_{n}.asset").exists()]
    add("C-ORPHAN-SEVEN", missing_csv == orphans and missing_asset == orphans,
        "Docs/Specs/Combat/Data/Statuses.csv",
        f"csv rows {len(rows)}, assets {len(assets)}, orphans missing from both: {missing_csv}")
    add("C-ENUM-COUNT", len(names) == 68, "Assets/Scripts/Combat/Runtime/Data/StatusId.cs",
        f"{len(names)} ids besides None")

    # FiftyOne summary vs payload
    fifty = (SNAP / "Assets/Data/Combat/StatusDef/StatusDef_FiftyOnePercentAttacked.asset").read_text(encoding="utf-8")
    add("C-FIFTYONE-SUMMARY", "Speed and accuracy down" in fifty, 
        "Assets/Data/Combat/StatusDef/StatusDef_FiftyOnePercentAttacked.asset:18",
        "summary still says accuracy")
    add("C-FIFTYONE-SPEED-ONLY", "stages: -1" in fifty and "stat: 5" in fifty and "usesCombatStage: 0" in fifty,
        "Assets/Data/Combat/StatusDef/StatusDef_FiftyOnePercentAttacked.asset:25",
        "the only stage is CoreStat speed -1")

    immov = (SNAP / "Assets/Data/Combat/StatusDef/StatusDef_Immovable.asset").read_text(encoding="utf-8")
    add("C-IMMOVABLE-DEF", "stages: 2" in immov and "stat: 2" in immov,
        "Assets/Data/Combat/StatusDef/StatusDef_Immovable.asset:24",
        "Immovable is melee defense +2")
    swap_hits = [ln for ln in res_text.splitlines() if "Immovable" in ln]
    add("C-IMMOVABLE-NO-SWAP-CHECK", len(swap_hits) == 0, resolver,
        "CombatResolver never reads Immovable, so it does not block a switch")

    # Constants used by the sim
    const = "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs"
    for cid, needle in (
        ("C-CONST-ADV", "CHEMISTRY_ADVANTAGE_FACTOR = 1.2f"),
        ("C-CONST-RES", "CHEMISTRY_DISADVANTAGE_FACTOR = 0.8f"),
        ("C-CONST-ROLL", "RANDOM_ROLL_MIN = 0.85f"),
        ("C-CONST-BURN1", "SIGNATURE_BURN_TIER_ONE_PERCENT = 0.06f"),
        ("C-CONST-BURN2", "SIGNATURE_BURN_TIER_TWO_PERCENT = 0.12f"),
        ("C-CONST-SHATTER", "SHATTERED_CURRENT_HP_DAMAGE = 0.08f"),
        ("C-CONST-SPLINTER", "SPLINTER_DAMAGE_MULTIPLIER = 0.65f"),
        ("C-CONST-FOCUS", "SPLINTER_SINGLE_TARGET_DAMAGE_MULTIPLIER = 1.15f"),
    ):
        claim_contains(cid, const, needle, needle)

    claim_contains("C-STAGE-MULT", inst, "return (2f + stage) / 2f;", "positive stage multiplier")
    claim_contains("C-STAGE-MULT-NEG", inst, "return 2f / (2f + Math.Abs(stage));", "negative stage multiplier")
    prog = "Assets/Data/Combat/Config/ProgressionConfig_Default.asset"
    claim_contains("C-CYCLE-HP", prog, "cycleAutoHpPercent: 0.05", "5% max HP per Cycle")
    claim_contains("C-CYCLE-FLAT", prog, "cycleAutoStatFlat: 1", "+1 to each stat per Cycle")
    claim_contains("C-CYCLE-STAT-PCT", prog, "cycleAutoStatPercent: 0", "no percent on non-HP stats")
    claim_contains("C-SCALE-ONE", "Assets/Scripts/Combat/Runtime/Data/ChainlingProgressionUtility.cs",
                   "return 1f;", "stars do not multiply stats")

    matrix = (SNAP / "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset").read_text(encoding="utf-8")
    cells = re.findall(r"attackerType:\s*(\d+)", matrix)
    add("C-MATRIX-57", len(cells) == 57, "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset",
        f"{len(cells)} advantage cells")
    backlash = len(re.findall(r"statusId:\s*118\b", matrix))
    add("C-BACKLASH-CELLS", backlash == 2, "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset",
        f"{backlash} cells still name Backlash")

    claim_contains("C-TEST-CHAIN", "Assets/Scripts/Combat/Tests/CombatEffectsV2StreamlineTests.cs",
                   "ChainMarks_OnlyADifferentAttackerOfADifferentTypeSurgesOncePerTurn",
                   "the chain-mark test")
    claim_contains("C-HARNESS-TOOLTIP", "Assets/Scripts/Combat/Runtime/Combat2TestHarness.cs",
                   "Prime and Surge prototype", "harness tooltip")

    # Catalog sizes
    long_cat = (SNAP / "Assets/Data/Combat/StatusDef/Catalog/StatusCatalog.asset").read_text(encoding="utf-8")
    short_cat = (SNAP / "Assets/Data/Combat/StatusDef/StatusCatalog.asset").read_text(encoding="utf-8")
    long_n = len(re.findall(r"guid: [0-9a-f]{32}, type: 2", long_cat))
    short_n = len(re.findall(r"guid: [0-9a-f]{32}, type: 2", short_cat))
    add("C-CATALOG-61", long_n == 61, "Assets/Data/Combat/StatusDef/Catalog/StatusCatalog.asset",
        f"{long_n} entries")
    add("C-CATALOG-51", short_n == 51, "Assets/Data/Combat/StatusDef/StatusCatalog.asset",
        f"{short_n} entries in the shorter catalog")

    # Guide tags and sim pins
    guide = GUIDE.read_text(encoding="utf-8") if GUIDE.exists() else ""
    add("C-NO-GAMETHEORY", "Docs/GameTheory/" not in guide and "GameTheory" not in guide,
        str(GUIDE.name), "guide does not cite Docs/GameTheory")
    sim = json.loads(SIM.read_text(encoding="utf-8")) if SIM.exists() else {}

    def r2(value):
        return f"{value:.2f}"

    # Pull the player table. A row looks like: | S | Immovable | 125.04 | 124.69 |
    table_rows = re.findall(
        r"^\|\s*([SABCD])\s*\|\s*([A-Za-z0-9 +/%-]+?)\s*\|\s*(-?\d+\.\d{2})\s*\|\s*(-?\d+\.\d{2})\s*\|",
        guide, re.M)
    scores = {(s["name"], s["mode"], s["band"]): s for s in sim.get("scores", [])}
    specials = {
        "Firewall": ("FirewallProjectile", "legacy"),
        "Anchored": None,  # anchor_scores
        "Cascade Failure": None,
        "One Surge": None,
        "Kept Surge": None,
    }
    checked_rows = 0
    for tier, name, mid_s, late_s in table_rows:
        key = name.strip()
        if key in ("One Surge", "Kept Surge"):
            band_mid = sim["prime"]["mid_2v2_once" if key == "One Surge" else "mid_2v2_sustain"]["swing"]
            band_late = sim["prime"]["late_2v2_once" if key == "One Surge" else "late_2v2_sustain"]["swing"]
            ok = r2(band_mid) == mid_s and r2(band_late) == late_s
            add(f"C-SIM-{key.replace(' ', '')}", ok, "status_prime_surge_v1_sim.json",
                f"guide {mid_s}/{late_s} json {r2(band_mid)}/{r2(band_late)}")
            checked_rows += 1
            continue
        if key == "Anchored":
            ok = r2(sim["anchor_scores"]["mid"]["total"]) == mid_s and r2(sim["anchor_scores"]["late"]["total"]) == late_s
            add("C-SIM-Anchored", ok, "status_prime_surge_v1_sim.json",
                f"guide {mid_s}/{late_s}")
            checked_rows += 1
            continue
        if key == "Cascade Failure":
            ok = r2(sim["cascade"]["mid"]["per_stack"]) == mid_s and r2(sim["cascade"]["late"]["per_stack"]) == late_s
            add("C-SIM-Cascade", ok, "status_prime_surge_v1_sim.json", f"guide {mid_s}/{late_s}")
            checked_rows += 1
            continue
        mode = "signature" if key in ("Taxed", "Discount", "Exposed") else "legacy"
        sname = "FirewallProjectile" if key == "Firewall" else key.replace(" ", "")
        # table uses display names for a few
        alias = {
            "Bot Swarm": "BotSwarm", "Thread Lock": "ThreadLock", "Burned Tokens": "BurnedTokens",
            "Exploit Mark": "ExploitMark", "Gas Spike": "GasSpike", "Glitched Mind": "GlitchedMind",
            "Sear Field": "SearField", "51% Attacked": "FiftyOnePercentAttacked",
            "Shard Partition": "ShardPartition", "MEV Extracted": "MEVExtracted",
        }
        sname = alias.get(key, sname)
        mid = scores.get((sname, mode, "mid"))
        late = scores.get((sname, mode, "late"))
        if key == "Firewall":
            mid = scores.get(("FirewallProjectile", "legacy", "mid"))
            late = scores.get(("FirewallProjectile", "legacy", "late"))
        ok = mid is not None and late is not None and r2(mid["v2"]) == mid_s and r2(late["v2"]) == late_s
        add(f"C-SIM-{sname}", ok, "status_prime_surge_v1_sim.json",
            f"{key} guide {mid_s}/{late_s} json {None if not mid else r2(mid['v2'])}/{None if not late else r2(late['v2'])}")
        checked_rows += 1
    add("C-SIM-TABLE", checked_rows >= 30, str(GUIDE.name), f"{checked_rows} tier rows checked")

    # Every claim id is tagged in the guide.
    untagged = []
    for cid, ok, where, detail in results:
        if cid.startswith("C-SIM-") and cid != "C-SIM-TABLE":
            continue
        if f"[{cid}]" not in guide:
            untagged.append(cid)
    add("C-GUIDE-TAGS", not untagged, str(GUIDE.name),
        "all claim ids tagged" if not untagged else "untagged " + ", ".join(untagged[:12]))

    passed = sum(1 for _, ok, _, _ in results if ok)
    failed = sum(1 for _, ok, _, _ in results if not ok)
    for cid, ok, where, detail in results:
        print(f"{'PASS' if ok else 'FAIL'} {cid} {where} — {detail}")
    print(f"Tally: {passed} PASS / {failed} FAIL / {len(results)} claims")
    # The guide's own tally line must match.
    tally = f"{passed} PASS / {failed} FAIL / {len(results)} claims"
    # This claim is not part of `results` so it cannot change the tally it checks.
    guide_ok = tally in guide
    print(f"{'PASS' if guide_ok else 'FAIL'} C-GUIDE-TALLY {GUIDE.name} — guide contains the tally line")
    if not guide_ok:
        failed += 1
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
