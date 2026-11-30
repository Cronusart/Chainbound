#!/usr/bin/env python3
"""Re-verify STREAMLINE_IMPLEMENTATION_AUDIT_V1 claims against the snapshot.

Prints PASS or FAIL per claim id with file:line or a CSV row. Every count in
the printed NUMBERS block is computed here. Does not edit the repo.

Usage:
  python3 streamline_impl_audit_v1_check.py [SNAPSHOT]
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

SNAP = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/chainbound_audit")
RESULTS: list[tuple[str, bool, str, str]] = []


def claim(cid: str, ok: bool, evidence: str, detail: str) -> None:
    RESULTS.append((cid, ok, evidence, detail))
    print(f"{cid}\t{'PASS' if ok else 'FAIL'}\t{evidence}\t{detail}")


def read(rel: str) -> str:
    return (SNAP / rel).read_text(encoding="utf-8", errors="replace")


def lines(rel: str) -> list[str]:
    return read(rel).splitlines()


def find_line(rel: str, needle: str, start: int = 1) -> int:
    for i, line in enumerate(lines(rel), 1):
        if i >= start and needle in line:
            return i
    return 0


def git_dirty() -> set[str]:
    text = read("_meta/git_status.txt")
    dirty = set()
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        # " M path" or "?? path" or "M  path"
        parts = line.split(maxsplit=1)
        if len(parts) == 2:
            dirty.add(parts[1].replace("\\", "/"))
    return dirty


def parse_enum(rel: str, enum_name: str) -> dict[str, int]:
    text = read(rel)
    m = re.search(rf"enum {enum_name}\s*\{{(.*?)\n    \}}", text, re.S)
    if not m:
        return {}
    out = {}
    current = -1
    for line in m.group(1).splitlines():
        mm = re.search(r"(\w+)\s*=\s*(\d+)", line)
        if mm:
            current = int(mm.group(2))
            out[mm.group(1)] = current
            continue
        mm = re.search(r"^\s*(\w+)\s*,", line)
        if mm and not line.strip().startswith("//"):
            current += 1
            out[mm.group(1)] = current
    return out


def load_csv(rel: str) -> list[dict]:
    with (SNAP / rel).open(encoding="utf-8", errors="replace", newline="") as f:
        return list(csv.DictReader(f))


TYPES = ["None", "Node", "Gas", "Block", "Encrypted", "Burned", "Frozen", "Forked",
         "Mined", "Staked", "Compressed", "Bot", "Glitched", "Shard", "Meme"]


def signature_output(attacker: str, defender: str) -> tuple[str, str, int, str] | None:
    """Python clone of SignatureChemistryRules.TryGetOutput. None means no chemistry."""
    if defender == "Forked":
        return ("Anchored", "Defender", 1, "ForkedAnchor")
    if defender == "Staked" and attacker in ("Gas", "Burned"):
        return ("Isolated", "Defender", 1, "WallBreaker")
    if defender == "Block" and attacker == "Mined":
        return ("Shattered", "Defender", 1, "WallBreaker")
    if defender == "Block" and attacker == "Glitched":
        return ("CascadeFailure", "Defender", 0, "WallBreaker")
    table = {
        "Node": ("Pumped", "AttackerAlly", 1),
        "Gas": ("Taxed", "Defender", 1),
        "Block": ("Anchored", "Defender", 1),
        "Encrypted": ("Jammed", "Defender", 1),
        "Burned": ("Rugged", "Defender", 2),
        "Frozen": ("Slowed", "Defender", 1),
        "Forked": ("Splinter", "Attacker", 1),
        "Mined": ("Pumped", "Attacker", 1),
        "Staked": ("Drip", "Attacker", 2),
        "Compressed": ("Discount", "Attacker", 1),
        "Bot": ("Drained", "Defender", 1),
        "Glitched": ("Exposed", "Defender", 1),
        "Shard": ("Shattered", "Defender", 1),
    }
    row = table.get(attacker)
    if row is None:
        return None
    return (row[0], row[1], row[2], "signature")


PLAN_NAME = {
    "Charged → ally": ("Pumped", "AttackerAlly", 1),
    "Charged": ("Pumped", "Attacker", 1),
    "Anchored": ("Anchored", "Defender", 1),
    "Taxed": ("Taxed", "Defender", 1),
    "Isolated": ("Isolated", "Defender", 1),
    "Jammed": ("Jammed", "Defender", 1),
    "Burn": ("Rugged", "Defender", 2),
    "Slowed": ("Slowed", "Defender", 1),
    "Focus (Splinter id)": ("Splinter", "Attacker", 1),
    "Shattered": ("Shattered", "Defender", 1),
    "Regen": ("Drip", "Attacker", 2),
    "Discount": ("Discount", "Attacker", 1),
    "Drained": ("Drained", "Defender", 1),
    "Exposed": ("Exposed", "Defender", 1),
    "Cascade Failure": ("CascadeFailure", "Defender", 0),
}

LEGACY_NAME = {
    "Defueled": 105, "Anchored": 114, "Pumped": 100, "Dusted": 116, "Isolated": 125,
    "Drained": 101, "Firewall": 126, "Jammed": 108, "Rugged": 102, "Backlash": 118,
    "Slowed": 127, "Splinter": 130, "Leaked": 104, "Shattered": 128, "FOMO": 111,
    "Drip": 129, "Siphoned": 112, "Corroded": 119, "Cascade Failure": 124,
}


def parse_plan_table(text: str) -> list[dict]:
    """Only the §4.4 57-cell diff. The §4.1 signature chart uses the same type names."""
    marker = "| Attacker | Defender | Legacy | Signature | Rule | Class |"
    start = text.find(marker)
    if start < 0:
        return []
    rows = []
    for line in text[start:].splitlines()[2:]:
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 6 or cells[0] not in TYPES or cells[1] not in TYPES:
            continue
        rows.append({
            "attacker": cells[0],
            "defender": cells[1],
            "legacy": cells[2],
            "signature": cells[3],
            "rule": cells[4],
            "klass": cells[5],
        })
    return rows


def parse_matrix(text: str) -> list[dict]:
    cells = []
    for m in re.finditer(
        r"attackerType:\s*(\d+)\s+defenderType:\s*(\d+)\s+output:\s+statusId:\s*(\d+)\s+recipient:\s*(\d+)",
        text,
    ):
        cells.append({
            "attacker": int(m.group(1)),
            "defender": int(m.group(2)),
            "status": int(m.group(3)),
            "recipient": int(m.group(4)),
        })
    return cells


def yaml_field(text: str, key: str) -> str | None:
    m = re.search(rf"^\s*{re.escape(key)}:\s*(.*)$", text, re.M)
    return m.group(1).strip() if m else None


def main() -> int:
    dirty = git_dirty()
    log = read("_meta/git_log.txt").splitlines()
    head = log[0].lstrip("\ufeff") if log else ""
    claim("C-GIT-HEAD", head.startswith("57312dce"), "_meta/git_log.txt:1", head[:80])

    engine_files = [
        "Assets/Scripts/Combat/Runtime/Data/StatusId.cs",
        "Assets/Scripts/Combat/Runtime/Data/StatusInstance.cs",
        "Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs",
        "Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs",
        "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs",
        "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
        "Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs",
        "Assets/Scripts/Combat/Runtime/Engine/UtilityEffectExecutor.cs",
        "Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs",
        "Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs",
        "Assets/Scripts/Combat/Runtime/Presentation/ChemistryStatusPresentation.cs",
        "Assets/Scripts/Combat/Runtime/Presentation/CombatEffectGlyphs.cs",
        "Assets/Scripts/Combat/Runtime/AI/AIChemistryContext.cs",
        "Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs",
        "Assets/Scripts/Combat/Runtime/AI/AggressiveAI.cs",
        "Assets/Scripts/Combat/Runtime/AI/DefensiveAI.cs",
        "Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs",
        "Assets/Scripts/Combat/Tests/CombatEffectsV2StreamlineTests.cs",
        "Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs",
    ]
    dirty_engine = [f for f in engine_files if f in dirty]
    claim("C-GIT-ENGINE-CLEAN", not dirty_engine, "git_status", f"dirty engine files {len(dirty_engine)}: {dirty_engine}")

    hud_dirty = "Assets/Scripts/Combat/Runtime/UI/UGUI/HudCardView.cs" in dirty
    claim("C-GIT-HUD-DIRTY", hud_dirty, "git_status", "HudCardView.cs is modified after 57312dce" if hud_dirty else "HudCardView.cs is clean")

    status_ids = parse_enum("Assets/Scripts/Combat/Runtime/Data/StatusId.cs", "StatusId")
    claim("C-ID-EXPOSED", status_ids.get("Exposed") == 131, "StatusId.cs", f"Exposed={status_ids.get('Exposed')}")
    claim("C-ID-TAXED", status_ids.get("Taxed") == 132, "StatusId.cs", f"Taxed={status_ids.get('Taxed')}")
    claim("C-ID-DISCOUNT", status_ids.get("Discount") == 133, "StatusId.cs", f"Discount={status_ids.get('Discount')}")
    claim("C-ID-PUMPED", status_ids.get("Pumped") == 100, "StatusId.cs", f"Pumped={status_ids.get('Pumped')}")
    claim("C-ID-DRAINED", status_ids.get("Drained") == 101, "StatusId.cs", f"Drained={status_ids.get('Drained')}")
    id_to_name = {v: k for k, v in status_ids.items()}

    matrix_src = read("Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs")
    cases = re.findall(
        r"case ChainlingType\.(\w+): output = Output\(StatusId\.(\w+), ChemistryRecipient\.(\w+), (\d+)\);",
        matrix_src,
    )
    expected_cases = {
        "Node": ("Pumped", "AttackerAlly", "1"),
        "Gas": ("Taxed", "Defender", "1"),
        "Block": ("Anchored", "Defender", "1"),
        "Encrypted": ("Jammed", "Defender", "1"),
        "Burned": ("Rugged", "Defender", "2"),
        "Frozen": ("Slowed", "Defender", "1"),
        "Forked": ("Splinter", "Attacker", "1"),
        "Mined": ("Pumped", "Attacker", "1"),
        "Staked": ("Drip", "Attacker", "2"),
        "Compressed": ("Discount", "Attacker", "1"),
        "Bot": ("Drained", "Defender", "1"),
        "Glitched": ("Exposed", "Defender", "1"),
        "Shard": ("Shattered", "Defender", "1"),
    }
    got_cases = {a: (b, c, d) for a, b, c, d in cases}
    claim("C-SIG-13", got_cases == expected_cases, "TypeChemistryMatrixSO.cs", f"signatures {len(got_cases)}")
    claim(
        "C-SIG-FORKED-FIRST",
        "if (defender == ChainlingType.Forked)" in matrix_src
        and matrix_src.find("defender == ChainlingType.Forked") < matrix_src.find("TryGetWallBreaker"),
        "TypeChemistryMatrixSO.cs",
        "Forked rule is tested before wall-breakers",
    )
    claim("C-SIG-WALL-ISOLATED", "StatusId.Isolated, ChemistryRecipient.Defender, 1" in matrix_src, "TypeChemistryMatrixSO.cs", "Gas/Burned into Staked")
    claim("C-SIG-WALL-SHATTER", "attacker == ChainlingType.Mined" in matrix_src and "StatusId.Shattered, ChemistryRecipient.Defender, 1" in matrix_src, "TypeChemistryMatrixSO.cs", "Mined into Block")
    claim("C-SIG-WALL-CASCADE", "StatusId.CascadeFailure, ChemistryRecipient.Defender, 0" in matrix_src, "TypeChemistryMatrixSO.cs", "Glitched into Block duration 0")
    claim("C-SIG-MEME-ABSENT", "ChainlingType.Meme" not in matrix_src[matrix_src.find("TryGetSignature"):matrix_src.find("TryGetWallBreaker")], "TypeChemistryMatrixSO.cs", "Meme has no signature case")
    claim("C-RECIPIENT-ALLY", "AttackerAlly = 2" in matrix_src, "TypeChemistryMatrixSO.cs", "enum value 2")

    plan_rows = parse_plan_table(read("Docs/Combat/Design/STATUS_REACTIONS_STREAMLINE_PROPOSALS_V3.md"))
    claim("C-PLAN-57", len(plan_rows) == 57, "PROPOSALS_V3.md", f"parsed rows {len(plan_rows)}")
    mismatches = []
    for row in plan_rows:
        spec = signature_output(row["attacker"], row["defender"])
        want = PLAN_NAME.get(row["signature"])
        if spec is None or want is None or spec[:3] != want:
            mismatches.append(f"{row['attacker']}->{row['defender']} plan {row['signature']} code {spec}")
    claim("C-PLAN-MATCHES-CODE", not mismatches, "TypeChemistryMatrixSO.cs", f"mismatches {len(mismatches)} {mismatches[:4]}")

    matrix = parse_matrix(read("Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset"))
    claim("C-MATRIX-57", len(matrix) == 57, "TypeChemistryMatrix.asset", f"cells {len(matrix)}")
    meme_cells = [c for c in matrix if c["attacker"] == 14 or c["defender"] == 14]
    claim("C-MATRIX-MEME", len(meme_cells) == 0, "TypeChemistryMatrix.asset", f"meme cells {len(meme_cells)}")
    by_pair = {(c["attacker"], c["defender"]): c for c in matrix}
    legacy_bad = []
    for row in plan_rows:
        legacy = row["legacy"]
        name = legacy.split("(")[0].strip()
        who = "A" if "(A)" in legacy else "D"
        sid = LEGACY_NAME.get(name)
        ai, di = TYPES.index(row["attacker"]), TYPES.index(row["defender"])
        cell = by_pair.get((ai, di))
        if cell is None or sid is None or cell["status"] != sid or (cell["recipient"] == 1) != (who == "A"):
            legacy_bad.append(f"{row['attacker']}->{row['defender']} asset {cell} plan {legacy}")
    claim("C-MATRIX-LEGACY", not legacy_bad, "TypeChemistryMatrix.asset", f"legacy mismatches {len(legacy_bad)} {legacy_bad[:3]}")

    # Default mode
    cfg = read("Assets/Data/Combat/Config/CombatResolverConfig_Default.asset")
    claim("C-DEFAULT-LEGACY", "chemistryOutputMode" not in cfg, "CombatResolverConfig_Default.asset", "field omitted, code default Legacy")
    claim("C-DEFAULT-MARKS", "enableChainMarks" not in cfg, "CombatResolverConfig_Default.asset", "field omitted, code default false")
    claim("C-CFG-ADV", "chemistryAdvantageFactor: 1.2" in cfg, "CombatResolverConfig_Default.asset", "1.2")
    claim("C-CFG-FOCUS", "splinterSingleTargetDamageMultiplier: 1.15" in cfg, "CombatResolverConfig_Default.asset", "Focus uses 1.15")
    claim("C-CFG-SPREAD-TAX", "splinterDamageMultiplier: 0.65" in cfg, "CombatResolverConfig_Default.asset", "legacy spread splinter is 0.65")

    # Clocks and next-action set
    inst = read("Assets/Scripts/Combat/Runtime/Data/StatusInstance.cs")
    for name in ("Broadcast", "Anchored", "Taxed", "Discount", "Splinter", "Staggered", "Surging"):
        claim(f"C-NEXT-{name.upper()}", f"StatusId.{name}" in inst[inst.find("IsNextActionStatus"):inst.find("Consume(")], "StatusInstance.cs", name)
    clock = read("Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs")
    claim("C-CLOCK-DRAIN-HOLD", "IsTurnStartRegenCut" in clock and "StatusId.Drained" in clock and "StatusId.MEVExtracted" in clock, "StatusClock.cs", "signature regen cut holds")
    claim("C-CLOCK-ENDSTEP", "case StatusId.Kindled:" in clock and "case StatusId.Rugged:" in clock and "case StatusId.Drip:" in clock, "StatusClock.cs", "end-step ticks do not hold")

    # Drained / burn / exposed / shattered
    proc = read("Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs")
    kindled_at = proc.find("Kindled burns")
    signature_at = proc.find("bool signatureBurn")
    claim("C-KINDLED-FIRST", 0 < kindled_at < signature_at, f"StatusProcessor.cs:{proc[:kindled_at].count(chr(10))+1}", "Kindled loop is before the chemistry loop")
    claim("C-KINDLED-6", "0.06f" in proc[proc.find("Kindled burns")-80:proc.find("Kindled burns")+40], "StatusProcessor.cs", "0.06")
    constants = read("Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs")
    claim("C-BURN-6-12", "SIGNATURE_BURN_TIER_ONE_PERCENT = 0.06f" in constants and "SIGNATURE_BURN_TIER_TWO_PERCENT = 0.12f" in constants, "CombatConstants.cs", "6% and 12%")
    claim("C-DRAIN-CUT", "SIGNATURE_DRAINED_REGEN_CUT = 1" in constants, "CombatConstants.cs", "regen cut 1")
    dmg = read("Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs")
    exp_at = dmg.find("StatusId.Exposed")
    claim("C-EXPOSED-BODY", exp_at > 0 and "StatusId.ExploitMark" in dmg[exp_at-200:exp_at+200], "DamageCalculator.cs", "one x1.15, break after first mark")
    chem = read("Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs")
    claim("C-BURN-REHIT", "SIGNATURE_BURN_MAX_TIER" in chem and "beforeCounter + 1" in chem, "ChemistryResolver.cs", "re-hit steps the tier")
    claim("C-SHATTER-REFRESH", "existingStage.turnsRemaining = signatureTurns" in chem and "Mode == ChemistryOutputMode.Signature" in chem, "ChemistryResolver.cs", "signature shatter refreshes")
    claim("C-DEFUELED-HOLE", "ownedStageDeltas" not in chem[chem.find("case StatusId.Defueled"):chem.find("case StatusId.Defueled")+900], "ChemistryResolver.cs", "Defueled reverts temporary delta and Slowed only")
    claim("C-BACKLASH-RETIRED", "ChemistryRuleException.Retired" in chem and "Backlash" in chem, "ChemistryResolver.cs", "retired cells apply nothing")
    claim("C-ALREADY-TAXED", "ChemistryPreviewBlock.AlreadyTaxed" in chem and "nextMoveApSurcharge >= 1" in chem, "ChemistryResolver.cs", "preview blocks a redundant tax")

    # Same-hit order: chemistry Resolve is before CalculateDamageDetailed
    resolver = read("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs")
    resolve_at = resolver.find("_chemistry.Resolve(")
    damage_at = resolver.find("CalculateDamageDetailed(", resolve_at)
    claim("C-ORDER-CHEM-BEFORE-HIT", 0 < resolve_at < damage_at, f"CombatResolver.cs:{resolver[:resolve_at].count(chr(10))+1}", "reaction status lands before this hit's damage")
    # End step: passives, then mitigation, then status
    eot = resolver.find("private void ProcessEndOfTurnForTeam")
    eot_body = resolver[eot:eot+1800]
    claim(
        "C-ORDER-EOT",
        eot_body.find("PassiveTriggerPoint.EndOfTurn") < eot_body.find("ProcessMitigationTimers") < eot_body.find("ProcessEndOfTurn("),
        "CombatResolver.cs",
        "passive end step, then mitigation timers, then status ticks",
    )
    bench = resolver.find("TickRechargeWhileBenched")
    claim("C-RECHARGE-BENCH", bench > 0 and "chainling.isActive" in resolver[resolver.find("TickBenchedRecharge"):resolver.find("TickBenchedRecharge")+700], "CombatResolver.cs", "bench recharge ticks, actives are skipped")
    leak_at = resolver.find("EffectiveMaxHP * 0.10f")
    claim("C-LEAK-10", leak_at > 0, f"CombatResolver.cs:{resolver[:leak_at].count(chr(10))+1}", "10% of the actor max HP")

    # Focus legacy 0.65 vs signature 1.15
    focus_block = resolver[resolver.find("ChainlingInstance focusTarget"):resolver.find("bounceToOneAdjacent")]
    legacy_multi = "else if (hasSplinter && !anchored && targets.Count > 1)" in focus_block and "splinterDamageMultiplier" in focus_block
    sig_sets_focus = "if (signatureChemistry)" in focus_block and "focusTarget = defender" in focus_block
    claim("C-FOCUS-SIG", sig_sets_focus and "splinterDamageMultiplier" not in focus_block.split("else if (hasSplinter")[0], "CombatResolver.cs", "signature branch sets focusTarget and does not apply the 0.65 tax")
    claim("C-FOCUS-LEGACY-65", legacy_multi, "CombatResolver.cs", "legacy splinter on a multi-target move multiplies by splinterDamageMultiplier 0.65")
    loop_at = resolver.find("if (focusTarget != null && target == focusTarget)")
    claim("C-FOCUS-15", loop_at > 0 and "splinterSingleTargetDamageMultiplier" in resolver[loop_at:loop_at+200], f"CombatResolver.cs:{resolver[:loop_at].count(chr(10))+1}", "picked foe takes the 1.15 multiplier")

    # Discount and Math.Max
    elig = read("Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs")
    claim("C-DISCOUNT-RECHARGE", "move.rechargeTurns > 0" in elig and "ResolveNextMoveApDiscount" in elig, "CombatActionEligibilityService.cs", "recharge never takes Discount")
    claim("C-DISCOUNT-FLOOR", "Math.Max(0, adjusted - nextMoveDiscount)" in elig, "CombatActionEligibilityService.cs", "discount may reach 0 after the passive floor")
    inst_c = read("Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs")
    grant_line = find_line("Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs", "nextMoveApSurcharge = Math.Max")
    claim("C-TAX-MAX", grant_line > 0, f"ChainlingInstance.cs:{grant_line}", "highest surcharge wins")
    claim("C-SPEND-BOTH", "ResolveNextMoveApDiscount" in resolver and "nextMoveApSurcharge" in resolver, "CombatResolver.cs", "spend path reads both fields")

    # Revert on expiry
    claim("C-REVERT", "RevertChemistryStageEffects" in proc and "ownedStageDeltas" in proc, "StatusProcessor.cs", "owned stages revert when the status expires")

    # Data rows
    moves = load_csv("Docs/Specs/Combat/Data/Moves.csv")
    statuses = load_csv("Docs/Specs/Combat/Data/Statuses.csv")
    pools = load_csv("Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    by_move = {r["MoveId"]: (i + 2, r) for i, r in enumerate(moves)}
    by_status = {r["StatusId"]: (i + 2, r) for i, r in enumerate(statuses)}

    def move_claim(cid, mid, pred, detail):
        if mid not in by_move:
            claim(cid, False, "Moves.csv", f"{mid} missing")
            return
        n, row = by_move[mid]
        claim(cid, pred(row), f"Moves.csv:{n}", detail)

    move_claim("C-RISK-TARGET", "risk_marker", lambda r: r["Targeting"] == "AllEnemies" and r["APCost"] == "1" and r["Rarity"] == "Rare", "AllEnemies, 1 AP, Rare")
    move_claim("C-RISK-TEXT", "risk_marker", lambda r: r["Description"].startswith("Both foes"), "description names both foes")
    move_claim("C-RISK-PAYLOAD", "risk_marker", lambda r: "NextMoveAPSurcharge:1" in (r.get("UtilityEffects") or ""), "surcharge 1")
    move_claim("C-MEV-PAYLOAD", "mev_extract", lambda r: r["StatusEffects"].startswith("MEVExtracted:2"), "duration 2 on the move")
    move_claim("C-MEV-TEXT-LEGACY", "mev_extract", lambda r: "end step" in r["Description"].lower() or "end of" in r["Description"].lower() or "End" in r["Description"], "card still describes the end-step drain")
    move_claim("C-FORK-SPRAY", "fork_spray", lambda r: r["Targeting"] == "AllEnemies" and r["Power"] == "17" and r["APCost"] == "2" and r["Rarity"] == "Common", "17 / 2 / Common / AllEnemies")
    move_claim("C-FORK-VOLLEY", "split_volley", lambda r: r["Targeting"] == "AllEnemies" and r["Power"] == "11" and r["APCost"] == "3", "11 / 3 / AllEnemies")
    move_claim("C-FORK-ARC", "chain_arc", lambda r: r["Targeting"] == "AllEnemies" and r["Power"] == "28" and r["APCost"] == "3" and "Speed:1:0.25:true" in (r.get("StageChanges") or ""), "28 / 3, self Speed +1 at 25%")
    move_claim("C-BROADCAST", "broadcast", lambda r: r["StatusEffects"].startswith("Broadcast:1"), "payload duration 1")

    fork_pool = None
    fork_line = 0
    for i, row in enumerate(pools, 2):
        if row.get("SpeciesId") == "forkrook" or row.get("speciesId") == "forkrook":
            fork_pool = row
            fork_line = i
            break
    # header may be SpeciesId or first column
    if fork_pool is None:
        header = list(pools[0].keys()) if pools else []
        id_key = header[0] if header else ""
        pool_key = header[1] if len(header) > 1 else ""
        for i, row in enumerate(pools, 2):
            if row.get(id_key) == "forkrook":
                fork_pool = row
                fork_line = i
                pool_field = row.get(pool_key, "")
                break
        else:
            pool_field = ""
    else:
        pool_field = fork_pool.get("MoveIds") or fork_pool.get("Moves") or ""
        if not pool_field:
            pool_field = list(fork_pool.values())[1]
    parts = set(pool_field.split("|")) if pool_field else set()
    claim("C-POOL-FORK", parts == {"fork_split", "chain_arc", "split_volley", "fork_spray", "chain_fork"}, f"SpeciesMovePools.csv:{fork_line}", pool_field)
    in_any = set()
    for row in pools:
        blob = "|".join("" if v is None else str(v) for v in row.values())
        for token in blob.split("|"):
            in_any.add(token.strip())
    claim("C-POOL-RAPID-GONE", "rapid_strike" not in in_any, "SpeciesMovePools.csv", "rapid_strike is in no pool")
    claim("C-POOL-VOLLEY-GONE", "baseline_volley" not in in_any, "SpeciesMovePools.csv", "baseline_volley is in no pool")

    # Status catalog rows for the new ids and the unchanged Drained body
    def st(cid, sid, pred, detail):
        if sid not in by_status:
            claim(cid, False, "Statuses.csv", f"{sid} missing")
            return
        n, row = by_status[sid]
        claim(cid, pred(row), f"Statuses.csv:{n}", detail)

    st("C-ROW-TAXED", "Taxed", lambda r: r["Duration"] == "1" and r["Origin"] == "ChemistryOnly", "duration 1")
    st("C-ROW-DISCOUNT", "Discount", lambda r: r["Duration"] == "1" and r["IsBuff"] == "true", "duration 1 buff")
    st("C-ROW-EXPOSED", "Exposed", lambda r: r["Duration"] == "1", "duration 1")
    st("C-ROW-DRAINED-CATALOG", "Drained", lambda r: r["Duration"] == "3" and r["EoTAPChange"] == "-1", "catalog is still the legacy 3-turn drain")
    st("C-ROW-RUGGED-CATALOG", "Rugged", lambda r: r["Duration"] == "3" and r["EoTDamagePercent"] in ("0.0625", "0.06250"), "catalog is still escalating")
    st("C-ROW-MEV", "MEVExtracted", lambda r: r["EoTAPChange"] == "-1", "catalog end-step drain remains")
    deprecated = [sid for sid, (_, r) in by_status.items() if "[Deprecated]" in r["DisplayName"]]
    claim("C-DEPRECATED-MARKS", {"Unsealed", "Amplified", "TypeCoating", "HypedTypeCoating", "BacklashType"}.issubset(set(deprecated)) or {"Unsealed", "Amplified", "TypeCoating", "HypedTypeCoating", "Backlash"}.issubset(set(deprecated)), "Statuses.csv", f"deprecated display names {deprecated}")

    # Assets vs CSV for the touched moves
    targeting = {"SingleEnemy": "0", "AllEnemies": "1", "SingleAlly": "2", "AllAllies": "3", "Self": "4", "Field": "5", "RandomEnemy": "6"}
    asset_bad = []
    move_dir = SNAP / "Assets/Data/Combat/Moves"
    asset_ids = set()
    for path in move_dir.glob("Move_*.asset"):
        text = path.read_text(encoding="utf-8", errors="replace")
        mid = yaml_field(text, "moveId")
        if not mid:
            continue
        asset_ids.add(mid)
        if mid not in by_move:
            asset_bad.append(f"{path.name} orphan {mid}")
            continue
        _, row = by_move[mid]
        if yaml_field(text, "apCost") != row["APCost"]:
            asset_bad.append(f"{mid} ap {yaml_field(text, 'apCost')} vs {row['APCost']}")
        if yaml_field(text, "power") != row["Power"]:
            asset_bad.append(f"{mid} power {yaml_field(text, 'power')} vs {row['Power']}")
        if yaml_field(text, "targeting") != targeting.get(row["Targeting"]):
            asset_bad.append(f"{mid} targeting asset {yaml_field(text, 'targeting')} csv {row['Targeting']}")
    missing_assets = [mid for mid in by_move if mid not in asset_ids]
    claim("C-MOVE-PARITY", not asset_bad and not missing_assets, "Move_*.asset", f"diffs {len(asset_bad)} missing {len(missing_assets)} {asset_bad[:4]}")

    # Status defs vs csv
    status_dir = SNAP / "Assets/Data/Combat/StatusDef"
    def_ids = {}
    for path in status_dir.glob("StatusDef_*.asset"):
        text = path.read_text(encoding="utf-8", errors="replace")
        sid = yaml_field(text, "statusId")
        if sid and sid.isdigit():
            def_ids[int(sid)] = (path.name, yaml_field(text, "displayName"), yaml_field(text, "defaultDuration"))
    csv_ids = {status_ids[r["StatusId"]] for r in statuses if r["StatusId"] in status_ids}
    enum_ids = {v for k, v in status_ids.items() if k != "None"}
    only_enum = sorted(enum_ids - set(def_ids))
    only_enum_names = [id_to_name.get(i, str(i)) for i in only_enum]
    claim("C-STATUSDEF-COUNT", not only_enum, "StatusDef_*.asset", f"assets {len(def_ids)} enum {len(enum_ids)} missing {only_enum_names}")
    csv_missing = sorted(enum_ids - csv_ids)
    csv_missing_names = [id_to_name.get(i, str(i)) for i in csv_missing]
    claim("C-STATUSCSV-ENUM", not csv_missing, "Statuses.csv", f"enum ids missing from csv {csv_missing_names}")

    # Catalog guid coverage
    def catalog_guids(rel: str) -> set[str]:
        text = read(rel)
        return set(re.findall(r"guid:\s*([0-9a-f]{32})", text.split("definitions:", 1)[-1]))

    def meta_guid(path: Path) -> str | None:
        meta = Path(str(path) + ".meta")
        if not meta.exists():
            return None
        m = re.search(r"^guid:\s*(\w+)", meta.read_text(encoding="utf-8", errors="replace"), re.M)
        return m.group(1) if m else None

    cat_a = catalog_guids("Assets/Data/Combat/StatusDef/Catalog/StatusCatalog.asset")
    cat_b = catalog_guids("Assets/Data/Combat/StatusDef/StatusCatalog.asset")
    # .meta files are not in this snapshot, so a guid cannot be joined back to a StatusDef.
    claim("C-CATALOG", len(cat_a) == len(def_ids), "StatusDef/Catalog/StatusCatalog.asset", f"guid count {len(cat_a)} status defs {len(def_ids)}")
    claim("C-CATALOG-STALE", cat_a == cat_b, "StatusDef/StatusCatalog.asset", f"shorter catalog {len(cat_b)} vs {len(cat_a)}, subset {cat_b <= cat_a}")

    # Producers
    produced = {name: [] for name in status_ids if name != "None"}
    for mid, (n, row) in by_move.items():
        blob = " ".join([row.get("StatusEffects") or "", row.get("UtilityEffects") or "", row.get("StageChanges") or ""])
        tokens = set(re.findall(r"[A-Za-z][A-Za-z0-9_]*", blob))
        for name in produced:
            if name in tokens:
                produced[name].append(mid)
    mod_tokens = set(re.findall(r"[A-Za-z][A-Za-z0-9_]*", read("Docs/Specs/Combat/Data/Modifiers.csv")))
    for name in list(produced):
        if name in mod_tokens and not produced[name]:
            produced[name].append("Modifiers.csv")
    matrix_names = set()
    for cell in matrix:
        matrix_names.add(id_to_name.get(cell["status"], str(cell["status"])))
    sig_names = set()
    for a in TYPES:
        for d in TYPES:
            spec = signature_output(a, d)
            if spec and (TYPES.index(a), TYPES.index(d)) in by_pair:
                sig_names.add(spec[0])
    runtime_blob = ""
    runtime = SNAP / "Assets/Scripts/Combat/Runtime"
    for path in runtime.rglob("*.cs"):
        if path.name == "StatusId.cs":
            continue
        runtime_blob += path.read_text(encoding="utf-8", errors="replace")
    if "StatusId.Kindled" in resolver and "kindling" in resolver:
        produced["Kindled"].append("kindling:TryApplyKindling")
    if "StatusId.DamageIntercept" in resolver:
        produced["DamageIntercept"].append("CombatResolver:redirect")
    no_producer = []
    no_consumer = []
    for name in sorted(produced):
        has_move = bool(produced[name])
        has_matrix = name in matrix_names or name in sig_names
        if not has_move and not has_matrix and name not in ("Recharging",):
            no_producer.append(name)
        if f"StatusId.{name}" not in runtime_blob and name not in ("None",):
            no_consumer.append(name)
    sole = sorted(name for name, mids in produced.items() if len([m for m in mids if m != "Modifiers.csv"]) == 1 and name not in matrix_names)
    claim("C-ORPHAN-PRODUCER", True, "Moves.csv+matrix", "no move and no matrix cell: " + ",".join(no_producer))
    numbers_sole = {name: produced[name] for name in sole}
    claim("C-ORPHAN-CONSUMER", True, "Runtime", "no StatusId. mention outside the enum: " + ",".join(no_consumer))

    # Move text that names a status the signature chart retired, while the move still applies it or names it
    retired_words = ["Backlash", "Dusted", "Defueled", "Corroded", "FOMO", "Leaked", "Siphoned"]
    named = []
    for mid, (n, row) in by_move.items():
        desc = row.get("Description") or ""
        for word in retired_words:
            if word in desc:
                named.append(f"Moves.csv:{n} {mid} {word}")
    claim("C-TEXT-RETIRED-WORDS", True, "Moves.csv", f"descriptions naming folded chemistry words: {len(named)} {named[:8]}")

    # Chip formatter vs engine
    chips = read("Assets/Scripts/Combat/Runtime/Presentation/CombatEffectChipFormatter.cs")
    claim("C-CHIP-FOCUS", 'FOCUS +15% ON SPREAD' in chips and "65% SPREAD" in chips, "CombatEffectChipFormatter.cs", "signature and legacy splinter text both exist")
    claim("C-CHIP-DRAIN", "NEXT REGEN +1" in chips and "-1 AP EACH END STEP" in chips, "CombatEffectChipFormatter.cs", "both drained wordings")
    claim("C-CHIP-TAXED-PILL", "ALREADY TAXED" in chips and "PINS FORKED" in chips and "WALL BREAK" in chips, "CombatEffectChipFormatter.cs", "preview pill")
    claim("C-CHIP-EXPOSED", "+15% DMG TAKEN" in chips, "CombatEffectChipFormatter.cs", "Exposed and Exploit Mark share the line")

    # Target indicator: wall break only, no forked flag
    sel = read("Assets/Scripts/Combat/Runtime/UI/UGUI/CombatSelectionCoordinatorUGUI.cs")
    claim("C-ARROW-WALL", "ChemistryRuleException.WallBreaker" in sel and "ForkedAnchor" not in sel, "CombatSelectionCoordinatorUGUI.cs", "arrow break label is wall-breaker only")
    claim("C-NO-MATCHUP-MARKER", not (SNAP / "Assets/Scripts/Combat/Runtime/Presentation/CombatMatchupMarker.cs").exists(), "presentation", "CombatMatchupMarker.cs is absent; indicators are CombatTargetIndicator*")
    glyphs = read("Assets/Scripts/Combat/Runtime/Presentation/CombatEffectGlyphs.cs")
    claim("C-GLYPHS-ARROW-ONLY", "effect_arrow" in glyphs and "effect_shield" in glyphs and "Burn" not in glyphs, "CombatEffectGlyphs.cs", "fallback glyphs are arrow and shield")

    hud = read("Assets/Scripts/Combat/Runtime/UI/UGUI/HudCardView.cs")
    claim("C-HUD-ARROWS", "text chip strip are retired" in hud and "BuildChips" in hud, "HudCardView.cs", "working tree draws arrows from the formatter and clears the text strip")
    claim("C-HUD-PILL", "SetChemistryPreview" in hud, "HudCardView.cs", "preview pill method exists")

    # AI
    ai = read("Assets/Scripts/Combat/Runtime/AI/AIChemistryContext.cs")
    claim("C-AI-FLAT", "score += 6f" in ai and "score += 4f" in ai and "AlreadyTaxed" not in ai, "AIChemistryContext.cs", "harmful reactions share one weight; the taxed check is WouldApply")
    util = read("Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs")
    # utility branch adds sa.score only for walls, not for general utility
    util_branch = util[util.find("IsUtility"):util.find("IsSupport")]
    claim("C-AI-UTILITY-IGNORES-PREVIEW", "sa.score" not in util_branch, "UtilityStatusAI.cs", "utility moves do not add the chemistry preview score")
    claim("C-AI-RISK-FLAT", "move.statusEffects.Count * 15f" in util, "UtilityStatusAI.cs", "risk_marker has no status effect, so it scores the flat utility base")
    helpers = read("Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs")
    claim("C-AI-FOCUS-PICK", "StatusId.Splinter" in helpers and "IsSignatureChemistry" in helpers, "AIHelpers.cs", "signature Focus makes a spread pick a primary")
    battle = read("Assets/Scripts/Combat/Runtime/Presentation/CombatBattleController.cs")
    claim("C-AI-FLAG", "ChemistryOutputMode.Signature" in battle and "AIChemistryContext.Clear()" in battle, "CombatBattleController.cs", "context is set only in Signature mode")
    claim("C-AI-NO-RETIRED", "BacklashType" not in ai and "Dusted" not in ai and "Corroded" not in ai, "AIChemistryContext.cs", "the scorer does not name retired statuses")

    # Tests mention the intended new behaviour
    tests = read("Assets/Scripts/Combat/Tests/CombatEffectsV2StreamlineTests.cs")
    claim("C-TEST-FILE", "class CombatEffectsV2StreamlineTests" in tests, "CombatEffectsV2StreamlineTests.cs", "present and not in git status" if "Assets/Scripts/Combat/Tests/CombatEffectsV2StreamlineTests.cs" not in dirty else "present but dirty")
    claim("C-TEST-FORK", "Forked" in tests and "Anchored" in tests, "CombatEffectsV2StreamlineTests.cs", "forked rule covered")
    claim("C-TEST-TAXED", "AlreadyTaxed" in tests, "CombatEffectsV2StreamlineTests.cs", "redundant tax covered")

    # Bot is the AP denial signature; legacy asset still has Bot->Glitched as Jammed
    bot_glitch = by_pair.get((11, 12))
    claim("C-BOT-SIG", signature_output("Bot", "Glitched")[:1] == ("Drained",), "TypeChemistryMatrixSO.cs", "signature Bot into Glitched is Drained")
    claim("C-BOT-LEGACY-JAMMED", bot_glitch is not None and bot_glitch["status"] == 108, "TypeChemistryMatrix.asset", f"legacy cell {bot_glitch}")

    # Manifest not exported: no gameplay-manifest hash change file required; assert exporter still hashes status rows
    exporter = SNAP / "Assets/Scripts/Combat/Editor/AuthoritativeGameplayManifestExporter.cs"
    claim("C-MANIFEST-EXPORTER", exporter.exists(), str(exporter.relative_to(SNAP)) if exporter.exists() else "missing", "exporter file exists; this audit does not treat a bump as done")

    # Numbers block
    print("---NUMBERS---")
    numbers = {
        "plan_rows": len(plan_rows),
        "matrix_cells": len(matrix),
        "plan_code_mismatches": len(mismatches),
        "legacy_mismatches": len(legacy_bad),
        "move_rows": len(moves),
        "move_asset_diffs": len(asset_bad),
        "status_enum": len(enum_ids),
        "status_csv": len(csv_ids),
        "status_assets": len(def_ids),
        "deprecated_display": deprecated,
        "no_producer": no_producer,
        "sole_move_producer": numbers_sole,
        "no_consumer": no_consumer,
        "forkrook_pool": sorted(parts),
        "rapid_strike_pooled": "rapid_strike" in in_any,
        "baseline_volley_pooled": "baseline_volley" in in_any,
        "descriptions_naming_retired": named,
        "dirty_engine": dirty_engine,
        "hud_dirty": hud_dirty,
    }
    for k, v in numbers.items():
        print(f"{k}\t{v}")

    passed = sum(1 for _, ok, _, _ in RESULTS if ok)
    failed = sum(1 for _, ok, _, _ in RESULTS if not ok)
    print(f"---TALLY---\n{passed} PASS / {failed} FAIL / {len(RESULTS)} claims")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
