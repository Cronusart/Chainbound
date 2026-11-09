#!/usr/bin/env python3
"""Re-verify CURRENT code and data claims against the unzipped snapshot.

PROPOSAL support script. Prints PASS/FAIL per claim with file:line or CSV row.
Does not edit the snapshot or the git repo.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

SNAP = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/cb_analysis/snapshot")
PASS = 0
FAIL = 0
ROWS = []


def find_line(path: Path, pattern: str):
    if not path.exists():
        return None, None
    rx = re.compile(pattern)
    for i, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if rx.search(line):
            return i, line.strip()
    return None, None


def check(cid: str, ok: bool, where: str, detail: str):
    global PASS, FAIL
    status = "PASS" if ok else "FAIL"
    if ok:
        PASS += 1
    else:
        FAIL += 1
    ROWS.append((status, cid, where, detail))
    print(f"{status}\t{cid}\t{where}\t{detail}")


def need(cid: str, rel: str, pattern: str, note: str = ""):
    path = SNAP / rel
    line, text = find_line(path, pattern)
    where = f"{rel}:{line}" if line else rel
    detail = note or (text or "pattern not found")
    check(cid, line is not None, where, detail[:180])
    return line, text or ""


def csv_row(rel: str, id_key: str, want: str):
    path = SNAP / rel
    line_no = None
    row = None
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    header = None
    for i, line in enumerate(lines, 1):
        if not line.strip() or line.startswith("#"):
            continue
        if header is None:
            header = line
            continue
        parsed = next(csv.DictReader([header, line]))
        if (parsed.get(id_key) or "").strip() == want:
            line_no = i
            row = parsed
            break
    return line_no, row


def main():
    print(f"snapshot {SNAP}")
    # Damage formula and constants
    need("C-DMG-ORDER-POWER", "Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs",
         r"baseDamage = power \* \(atk / def\) \* levelFactor \* randomRoll \+ damageTuning.additiveDamageConstant")
    need("C-DMG-CHEM-AFTER-BASE", "Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs",
         r"baseDamage \*= chemMult")
    need("C-DMG-FLOOR", "Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs",
         r"float minDamage = power \* \(atk / def\) \* levelFactor \* mitigationFloor")
    need("C-DMG-FLOOR-CONST", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"MITIGATION_FLOOR = 0.10f")
    need("C-PROG-FACTOR", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"PROGRESSION_DAMAGE_FACTOR = 1f")
    need("C-CHEM-ADV", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"CHEMISTRY_ADVANTAGE_FACTOR = 1.2f")
    need("C-CHEM-DIS", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"CHEMISTRY_DISADVANTAGE_FACTOR = 0.8f")
    need("C-CRIT-MULT", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"CRIT_MULTIPLIER_DEFAULT = 1.5f")
    need("C-CRIT-CHANCE", "Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs",
         r"0\.0625f;")
    need("C-ROLL", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"RANDOM_ROLL_MIN = 0.85f")
    need("C-ROLL-MAX", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"RANDOM_ROLL_MAX = 1.0f")
    need("C-ADDITIVE", "Assets/Scripts/Combat/Runtime/Data/MoveResolveProfile.cs",
         r"additiveDamageConstant = 1f")
    need("C-MIN-FINAL", "Assets/Scripts/Combat/Runtime/Data/MoveResolveProfile.cs",
         r"minimumFinalDamage = 1")
    need("C-STAB-OFF", "Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs",
         r"enableStab = false")
    need("C-EXPLOIT", "Assets/Scripts/Combat/Runtime/Data/MoveResolveProfile.cs",
         r"exploitMarkDamageMultiplier = 1.15f")
    need("C-EXPOSED-BODY", "Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs",
         r"Exposed \(Signature Glitched\) shares Exploit Mark")
    need("C-STAGE", "Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs",
         r"return \(2f \+ stage\) / 2f")
    need("C-STAGE-NEG", "Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs",
         r"return 2f / \(2f \+ Math.Abs\(stage\)\)")
    need("C-STAGE-INT", "Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs",
         r"\(int\)\(preStage \* stageMult")
    need("C-AP-PER", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"AP_PER_TURN = 2")
    need("C-AP-CAP", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"AP_CAP = 10")
    need("C-ONE-ACTION", "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
         r"one action per active slot")
    need("C-AP-START", "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs",
         r"TurnRegen")
    need("C-SHATTER-STAGE", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"SHATTERED_DEFENSE_STAGES = -1")
    need("C-SHATTER-CHIP", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"SHATTERED_CURRENT_HP_DAMAGE = 0.08f")
    need("C-SHATTER-SAME", "Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs",
         r"ApplyOwnedStage\(defender, CoreStat.MeleeDef, _resolverConfig.shatteredDefenseStages\)")
    need("C-CHEM-BEFORE-DMG", "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
         r"ChemistryResult chemResult = _chemistry.Resolve")
    dmg_line, _ = find_line(SNAP / "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
                            r"int damage = DamageCalculator.CalculateDamageDetailed")
    chem_line, _ = find_line(SNAP / "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
                             r"ChemistryResult chemResult = _chemistry.Resolve")
    check("C-CHEM-LINE-BEFORE-DMG",
          chem_line is not None and dmg_line is not None and chem_line < dmg_line,
          f"CombatResolver.cs:{chem_line}->{dmg_line}",
          "Resolve runs before CalculateDamageDetailed on the same hit")
    need("C-SIG-EXPOSED", "Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs",
         r"ChainlingType.Glitched: output = Output\(StatusId.Exposed")
    need("C-SIG-SHATTER", "Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs",
         r"ChainlingType.Shard: output = Output\(StatusId.Shattered")
    need("C-SIG-MODE-DEFAULT", "Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs",
         r"chemistryOutputMode = ChemistryOutputMode.Legacy")
    need("C-KINDLED", "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs",
         r"ApplyEndOfTurnDamage\(chainling, kindled, 0.06f")
    need("C-LEAK", "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
         r"EffectiveMaxHP \* 0.10f")
    need("C-DRIP", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"DRIP_HEAL_PERCENT_MAX_HP = 0.06f")
    need("C-CASCADE", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"CASCADE_FAILURE_MAX_HP_DAMAGE = 0.25f")
    need("C-DRAIN-CUT", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"SIGNATURE_DRAINED_REGEN_CUT = 1")
    need("C-SPLINTER-065", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"SPLINTER_DAMAGE_MULTIPLIER = 0.65f")
    need("C-SPLINTER-115", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"SPLINTER_SINGLE_TARGET_DAMAGE_MULTIPLIER = 1.15f")
    need("C-STAMP-MAX", "Assets/Scripts/Combat/Runtime/Services/MoveModifierGenerator.cs",
         r"requestedModifierCount > 2")
    need("C-STAMP-RARITY-INDEPENDENT", "Assets/Scripts/Combat/Runtime/Services/MoveModifierGenerator.cs",
         r"if \(minimumRarity > rolledRarity\)")
    need("C-CANAPPLY-NO-MOVE-RARITY", "Assets/Scripts/Combat/Runtime/Services/ModifierValidationService.cs",
         r"return ModifierValidationResult.Valid")
    need("C-CYCLE-HP", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"CYCLE_AUTO_HP_PERCENT = 0.05f")
    need("C-CYCLE-PICK-HP", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"CYCLE_PICK_HP_PERCENT = 0.05f")
    need("C-CYCLE-STAT", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"CYCLE_AUTO_STAT_FLAT = 1")
    need("C-CYCLE-PICK-STAT", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"CYCLE_PICK_STAT_FLAT = 1")
    need("C-REBIRTH-MAX", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"REBIRTH_MAX = 5")
    need("C-IV", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"IV_MAX = 5")
    need("C-STARS-SCALE", "Assets/Scripts/Combat/Runtime/Data/ChainlingProgressionUtility.cs",
         r"return 1f")
    need("C-PROG-ASSET-HP", "Assets/Data/Combat/Config/ProgressionConfig_Default.asset",
         r"cycleAutoHpPercent: 0.05")
    need("C-PROG-ASSET-STAT", "Assets/Data/Combat/Config/ProgressionConfig_Default.asset",
         r"cycleAutoStatFlat: 1")
    need("C-LEARN-WEIGHTS", "Assets/Data/Combat/Config/ProgressionConfig_Default.asset",
         r"- 1000")
    need("C-LEDGER", "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
         r"defId == \"immutable_ledger\"")
    need("C-LEDGER-20", "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
         r"mitigation = 0.20f")
    need("C-PATIENCE-HEAL", "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
         r"int heal = Math.Max\(1, \(int\)\(chainling.EffectiveMaxHP \* 0.05f\)\)")
    need("C-ICE-HITBUDGET", "Assets/Scripts/Combat/Editor/Importers/Combat2DataImporter.cs",
         r"effect.hitBudget = 1")
    need("C-MEME-NO-SIG", "Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs",
         r"default:")
    need("C-ACTIVE-2", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"ACTIVE_PER_TEAM = 2")

    # CSV rows
    moves = {
        "seam_cut": {"Power": "46", "APCost": "2", "Rarity": "Rare"},
        "partition_shot": {"Power": "47", "APCost": "2", "Rarity": "Rare"},
        "ore_strike": {"Power": "47", "APCost": "2"},
        "risk_marker": {"APCost": "1", "Rarity": "Rare", "Targeting": "AllEnemies"},
        "mev_extract": {"APCost": "2", "Rarity": "Rare"},
        "fork_spray": {"Power": "17", "APCost": "2", "Rarity": "Common"},
        "split_volley": {"APCost": "3", "Rarity": "Uncommon"},
        "chain_arc": {"Power": "28", "APCost": "3", "Rarity": "Rare"},
        "proof_shield": {"APCost": "2", "Rarity": "Uncommon"},
        "ice_wall": {"APCost": "2"},
        "blockade": {"APCost": "3"},
        "all_in": {"Rarity": "Mythic"},
        "bug_payoff": {"Rarity": "Epic", "Power": "52", "APCost": "2"},
    }
    for mid, expect in moves.items():
        line, row = csv_row("Docs/Specs/Combat/Data/Moves.csv", "MoveId", mid)
        if row is None:
            check(f"C-MOVE-{mid}", False, "Moves.csv", "row missing")
            continue
        bad = [f"{k}={row.get(k)}" for k, v in expect.items() if (row.get(k) or "").strip() != v]
        check(f"C-MOVE-{mid}", not bad, f"Docs/Specs/Combat/Data/Moves.csv:{line}",
              "ok" if not bad else "; ".join(bad))

    # Species bases the census uses
    species_expect = {
        "keyper": "102", "forkrook": "104", "deghoul": "106", "marrowhead": "108",
        "crackett": "112", "kodiax": "124", "balloom": "130", "blockwyrm": "168",
        "ghost": "0", "cofi_lootwak": "168",
    }
    folder = SNAP / "Assets/Data/Combat/ChainlingSpecies"
    found = {}
    for path in folder.glob("*.asset"):
        text = path.read_text(encoding="utf-8", errors="replace")
        sid = re.search(r"^\s*speciesId:\s*(.*)$", text, re.M)
        hp = re.search(r"^\s*baseMaxHP:\s*(.*)$", text, re.M)
        if sid and hp:
            found[sid.group(1).strip()] = hp.group(1).strip()
    playable = [s for s, hp in found.items() if s not in ("ghost", "cofi_lootwak") and int(hp or 0) > 0]
    check("C-PLAYABLE-17", len(playable) == 17, "Assets/Data/Combat/ChainlingSpecies",
          f"n={len(playable)} {sorted(playable)}")
    for sid, hp in species_expect.items():
        check(f"C-HP-{sid}", found.get(sid) == hp, f"ChainlingSpecies/{sid}",
              f"baseMaxHP={found.get(sid)}")
    hps = sorted(int(found[s]) for s in playable)
    check("C-HP-MEDIAN-124", hps[len(hps)//2] == 124, "ChainlingSpecies",
          f"sorted median index {len(hps)//2} = {hps[len(hps)//2]}")
    check("C-HP-MIN-KEYPER", min(hps) == 102 and max(hps) == 168, "ChainlingSpecies",
          f"min {min(hps)} max {max(hps)}")

    # Meme cells: attacker type 14 should not appear
    matrix = (SNAP / "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset").read_text(encoding="utf-8", errors="replace")
    meme_cells = len(re.findall(r"attackerType: 14\b", matrix)) + len(re.findall(r"defenderType: 14\b", matrix))
    check("C-MEME-CELLS-0", meme_cells == 0, "TypeChemistryMatrix.asset", f"meme type fields {meme_cells}")
    cell_n = len(re.findall(r"attackerType:", matrix))
    check("C-MATRIX-CELLS", cell_n == 57, "TypeChemistryMatrix.asset", f"cells {cell_n}")

    # Pools do not contain withdrawn names
    pools = (SNAP / "Docs/Specs/Combat/Data/SpeciesMovePools.csv").read_text(encoding="utf-8", errors="replace")
    withdrawn = ["partner_beacon", "relay_dividend", "node_beacon", "link_pulse", "open_line", "cinder_idle", "scorch_echo"]
    present = [w for w in withdrawn if w in pools]
    check("C-WITHDRAWN-POOLS", not present, "SpeciesMovePools.csv", f"present {present}")
    check("C-POOL-HEADER", "strictly the highest rarity" in pools.splitlines()[1],
          "SpeciesMovePools.csv:2", "learn-pool rarity header")

    # CanApply does not mention MinRarity. The stamp pool filters on rolled rarity only.
    can = (SNAP / "Assets/Scripts/Combat/Runtime/Services/ModifierValidationService.cs").read_text(encoding="utf-8", errors="replace")
    check("C-CANAPPLY-IGNORES-MINRARITY", "minRarity" not in can and "MinRarity" not in can,
          "ModifierValidationService.cs", "no move-rarity gate in CanApply")

    # HP sim divergence: multiple casts per turn
    hp = SNAP / "Docs/Combat/Design/hp_survivability_v1_sim.py"
    hp_text = hp.read_text(encoding="utf-8", errors="replace") if hp.exists() else ""
    check("C-HP-SIM-MULTICAST", "while ap >= ap_cost" in hp_text, "hp_survivability_v1_sim.py",
          "earlier soak allows more than one cast in a turn; the resolver does not")

    # Audit check script is stale vs the asset weights
    audit = (SNAP / "Docs/Combat/Design/rarity_power_audit_check.py").read_text(encoding="utf-8", errors="replace")
    asset = (SNAP / "Assets/Data/Combat/Config/ProgressionConfig_Default.asset").read_text(encoding="utf-8", errors="replace")
    check("C-AUDIT-WEIGHTS-STALE",
          "[1, 0.72, 0.48, 0.28, 0.14, 0.06]" in audit and "- 1000" in asset,
          "rarity_power_audit_check.py",
          "check still expects the pre-RV2-D5 curve; the asset is the 1000-scale curve")

    print(f"\nTALLY pass={PASS} fail={FAIL} total={PASS+FAIL}")
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/opt/cursor/artifacts/burst_ceiling_v1_check_tally.txt")
    out.write_text("\n".join(f"{a}\t{b}\t{c}\t{d}" for a, b, c, d in ROWS) + f"\nTALLY pass={PASS} fail={FAIL}\n", encoding="utf-8")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
