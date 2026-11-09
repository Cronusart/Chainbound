#!/usr/bin/env python3
"""Re-check AI decision quality v4 claims against the snapshot and the sim JSON.

Usage:
  python3 ai_decision_quality_v4_check.py

CB_SNAP defaults to /tmp/cb_snap.
CB_JSON defaults to ai_decision_quality_v4_results.json beside this script.
CB_DOC defaults to AI_DECISION_QUALITY_V4_ANALYSIS.md beside this script.
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap")
HERE = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.environ.get("CB_JSON", os.path.join(HERE, "ai_decision_quality_v4_results.json"))
DOC_PATH = os.environ.get("CB_DOC", os.path.join(HERE, "AI_DECISION_QUALITY_V4_ANALYSIS.md"))


class Claims:
    def __init__(self):
        self.rows = []

    def add(self, cid, ok, detail, evidence):
        self.rows.append({"id": cid, "ok": bool(ok), "detail": detail, "evidence": evidence})
        print(f"{'PASS' if ok else 'FAIL'} {cid} {detail} [{evidence}]")
        return ok

    def tally(self):
        passed = sum(1 for r in self.rows if r["ok"])
        return passed, len(self.rows) - passed, len(self.rows)


def read(rel):
    path = os.path.join(SNAP, rel)
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def line_of(text, needle, nth=1):
    seen = 0
    for i, line in enumerate(text.splitlines(), 1):
        if needle in line:
            seen += 1
            if seen == nth:
                return i
    return 0


def between(text, start, end):
    a = text.find(start)
    b = text.find(end, a + len(start) if a >= 0 else 0)
    if a < 0 or b < 0:
        return ""
    return text[a:b]


def csv_row(text, move_id):
    reader = csv.DictReader(text.splitlines())
    for row in reader:
        if row.get("MoveId") == move_id:
            return row
    return None


def main():
    claims = Claims()
    helpers = read("Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs")
    chem = read("Assets/Scripts/Combat/Runtime/AI/AIChemistryContext.cs")
    agg = read("Assets/Scripts/Combat/Runtime/AI/AggressiveAI.cs")
    util = read("Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs")
    evaluator = read("Assets/Scripts/Combat/Runtime/AI/CombatStateEvaluator.cs")
    controller = read("Assets/Scripts/Combat/Runtime/Presentation/CombatBattleController.cs")
    auth = read("Assets/Scripts/Combat/Runtime/Services/AuthoritativeBattleEncounterProvider.cs")
    eligibility = read("Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs")
    resolver = read("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs")
    constants = read("Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs")
    pools = read("Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    moves = read("Docs/Specs/Combat/Data/Moves.csv")
    master = read("Docs/Combat/COMBAT_ISSUES_MASTER_V3.md")
    cofi = read("Assets/Data/Combat/BattleProviders/CofiLootwak_Encounter.asset")
    intro = read("Assets/Data/Combat/BattleProviders/IntroFirstCreature_Encounter.asset")
    manual = read("Assets/Data/Combat/BattleProviders/ManualEncounterProvider.asset")
    ai_dir = os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/AI")
    ai_blob = "\n".join(read("Assets/Scripts/Combat/Runtime/AI/" + name) for name in os.listdir(ai_dir) if name.endswith(".cs"))
    scripts_root = os.path.join(SNAP, "Assets/Scripts")
    script_blob_names = []
    has_zero = False
    has_ontarget = False
    has_dsg = False
    for root, _dirs, files in os.walk(scripts_root):
        for name in files:
            if not name.endswith(".cs"):
                continue
            text = open(os.path.join(root, name), encoding="utf-8", errors="replace").read()
            if "startedTurnAtZeroAp" in text:
                has_zero = True
            if "OnTargeted" in text:
                has_ontarget = True
            if "double_spend_guard" in text:
                has_dsg = True

    est = between(helpers, "public static float EstimateDamage(", "public static float DamagePerAP")
    dpa = between(helpers, "public static float DamagePerAP(", "public static float ScoreBlockValue")
    claims.add("C01", "target.GetEffectiveStat" in est and "def" in est, "estimate divides by the target's defense",
               f"AIHelpers.cs:{line_of(helpers, 'target.GetEffectiveStat')}")
    claims.add("C02", "apCost <= 0) return 0f" in dpa, "DamagePerAP is 0 at apCost 0",
               f"AIHelpers.cs:{line_of(helpers, 'apCost <= 0')}")
    claims.add("C03", "DamagePerAP(c, target, move) * 10f" in agg, "Aggressive multiplies damage-per-AP by 10",
               f"AggressiveAI.cs:{line_of(agg, '* 10f')}")
    claims.add("C04", "score += 50f" in agg, "lethal bonus is +50",
               f"AggressiveAI.cs:{line_of(agg, 'score += 50f')}")
    claims.add("C05", "score = 0.1f" in agg, "non-damage scores 0.1",
               f"AggressiveAI.cs:{line_of(agg, 'score = 0.1f')}")
    claims.add("C06", "score = 0.05f" in agg, "swap scores 0.05",
               f"AggressiveAI.cs:{line_of(agg, 'score = 0.05f')}")
    claims.add("C07", "ShouldBank" not in agg, "Aggressive does not bank",
               "AggressiveAI.cs")
    claims.add("C08", "if (score > bestScore)" in agg and "if (score > bestScore)" in util,
               "both choosers use strict greater-than",
               f"AggressiveAI.cs:{line_of(agg, 'score > bestScore')}")
    claims.add("C09", "score += 30f" in util, "Utility flat +30",
               f"UtilityStatusAI.cs:{line_of(util, 'score += 30f')}")
    claims.add("C10", "statusEffects.Count * 15f" in util, "status count times 15",
               f"UtilityStatusAI.cs:{line_of(util, '* 15f')}")
    claims.add("C11", "* 10f" in util and "stages < 0" in util, "debuff stages times 10",
               f"UtilityStatusAI.cs:{line_of(util, '* 10f')}")
    claims.add("C12", "score += 10f" in util and "statuses.Count == 0" in util, "clean target +10",
               f"UtilityStatusAI.cs:{line_of(util, 'statuses.Count == 0')}")
    claims.add("C13", "score += 15f" in util, "support +15",
               f"UtilityStatusAI.cs:{line_of(util, 'score += 15f')}")
    claims.add("C14", "/ effectiveCost * 2f" in util, "damage term is estimate over cost times 2",
               f"UtilityStatusAI.cs:{line_of(util, 'effectiveCost * 2f')}")
    claims.add("C15", "statusEffects.Count * 20f" in util, "damage-move statuses times 20",
               f"UtilityStatusAI.cs:{line_of(util, '* 20f')}")
    claims.add("C16", "score -= effectiveCost * 1f" in util, "cost penalty is 1 per AP",
               f"UtilityStatusAI.cs:{line_of(util, 'effectiveCost * 1f')}")
    claims.add("C17", "score += 60f" in util, "boss-only move +60",
               f"UtilityStatusAI.cs:{line_of(util, 'score += 60f')}")
    claims.add("C18", "return 1f" in util and "CombatActionType.Swap" in util, "swap returns 1",
               f"UtilityStatusAI.cs:{line_of(util, 'return 1f')}")
    claims.add("C19", "actionType == CombatActionType.Pass" in util and "return 0f" in util, "Pass returns 0",
               f"UtilityStatusAI.cs:{line_of(util, 'CombatActionType.Pass')}")
    claims.add("C20", "ShouldBankForGreaterBlock" in util, "Utility banks for a greater block",
               f"UtilityStatusAI.cs:{line_of(util, 'ShouldBankForGreaterBlock')}")
    claims.add("C21", "DrainAP" not in util and "GainAP" not in util and "StealAP" not in util,
               "Utility does not name Gain, Drain, or Steal", "UtilityStatusAI.cs")
    claims.add("C22", "(preview.damageMultiplier - 1f) * perAp * 2f" in chem, "chemistry add is the multiplier gap times 2",
               f"AIChemistryContext.cs:{line_of(chem, 'damageMultiplier - 1f')}")
    cost_fn = between(eligibility, "public int GetEffectiveApCost", "ResolveNextMoveApDiscount")
    claims.add("C23", "move.apCost <= 0 ? Math.Max(0, adjusted)" in cost_fn, "0-cost keeps a positive surcharge",
               f"CombatActionEligibilityService.cs:{line_of(eligibility, 'apCost <= 0')}")
    claims.add("C24", "AIPersonality.Aggressive" in controller and "new UtilityStatusAI()" in controller,
               "CreateAI maps Aggressive and Utility",
               f"CombatBattleController.cs:{line_of(controller, 'new AggressiveAI()')}")
    claims.add("C25", "aiPersonality = AIPersonality.Aggressive" in auth, "authoritative CPU is Aggressive",
               f"AuthoritativeBattleEncounterProvider.cs:{line_of(auth, 'AIPersonality.Aggressive')}")
    claims.add("C26", "aiPersonality: 3" in cofi, "Cofi personality is 3 (Utility)",
               f"CofiLootwak_Encounter.asset:{line_of(cofi, 'aiPersonality:')}")
    claims.add("C27", "aiPersonality: 1" in intro, "intro personality is 1 (Aggressive)",
               f"IntroFirstCreature_Encounter.asset:{line_of(intro, 'aiPersonality:')}")
    claims.add("C28", "aiPersonality: 4" in manual, "manual personality is 4 (Random)",
               f"ManualEncounterProvider.asset:{line_of(manual, 'aiPersonality:')}")
    claims.add("C29", "EncounterDifficulty" not in ai_blob, "no AI file reads EncounterDifficulty",
               "Assets/Scripts/Combat/Runtime/AI/")
    claims.add("C30", "encounter.aiPersonality" in controller and "CreateAI(cpuPersonality)" in controller,
               "the live personality is the encounter field, not the serialized cpuAI default",
               f"CombatBattleController.cs:{line_of(controller, 'encounter.aiPersonality')}")
    leak = csv_row(moves, "memory_leak")
    tax = csv_row(moves, "transaction_tax")
    fee = csv_row(moves, "fee_collector")
    router = csv_row(moves, "ap_router")
    crystal = csv_row(moves, "crystal_focus")
    hammer = csv_row(moves, "hammer_sync")
    jab = csv_row(moves, "baseline_jab")
    reflex = csv_row(moves, "defensive_reflex")
    pressure = csv_row(moves, "automated_pressure")
    low = csv_row(moves, "low_ap_burst")
    crit = csv_row(moves, "on_crit_bonus")
    bulwark = csv_row(moves, "bulwark_blow")
    claims.add("C31", leak is not None and int(float(leak["RechargeTurns"] or 0)) == 0 and int(float(leak["APCost"] or 0)) == 2,
               "Memory Leak recharge is 0 and AP is 2", "Moves.csv memory_leak")
    claims.add("C32", "memory_leak" in pools.split("keyper,")[1].split("\n")[0], "Keyper's pool contains memory_leak",
               "SpeciesMovePools.csv keyper")
    claims.add("C33", "transaction_tax" in pools.split("deghoul,")[1].split("\n")[0], "Deghoul's pool contains transaction_tax",
               "SpeciesMovePools.csv deghoul")
    claims.add("C34", "fee_collector" not in pools, "Fee Collector is in no learn pool",
               "SpeciesMovePools.csv")
    claims.add("C35", "FirstLivingOpposingActor" in resolver, "Fee Collector still targets the first opposing actor",
               f"CombatResolver.cs:{line_of(resolver, 'FirstLivingOpposingActor')}")
    claims.add("C36", not has_zero, "startedTurnAtZeroAp is not in the scripts", "Assets/Scripts")
    claims.add("C37", not has_ontarget, "OnTargeted is not in the scripts", "Assets/Scripts")
    claims.add("C38", bulwark is not None and bulwark["DamageOverrideAttackStat"].strip().lower() == "true" and bulwark["DamageAttackStat"] == "MeleeDef",
               "Bulwark overrides the attack stat to MeleeDef", "Moves.csv bulwark_blow")
    claims.add("C39", "AP_PER_TURN = 2" in constants and "AP_CAP = 10" in constants, "regen is 2 and the cap is 10",
               f"CombatConstants.cs:{line_of(constants, 'AP_PER_TURN')}")
    claims.add("C40", "Wild CPU does not bank AP" in master or "wild CPU does not bank" in master,
               "D-29 says the wild CPU does not bank",
               f"COMBAT_ISSUES_MASTER_V3.md:{line_of(master, 'Wild CPU does not bank') or line_of(master, 'does not bank')}")
    claims.add("C41", "D-30" in master and "GainAP" not in util, "D-30 is decided and Utility still has no GainAP read",
               "COMBAT_ISSUES_MASTER_V3.md / UtilityStatusAI.cs")
    claims.add("C42", crystal is not None and int(float(crystal["APCost"] or 0)) == 0 and "10" in (crystal.get("HealPercentMaxHP") or ""),
               "Crystal Focus costs 0 and heals 10%", "Moves.csv crystal_focus")
    claims.add("C43", ".382" in master and ".331" in master and ".191" in master and ".882" in master and ".853" in master and ".743" in master,
               "the master publishes the six N ceilings",
               f"COMBAT_ISSUES_MASTER_V3.md:{line_of(master, '.382')}")
    claims.add("C44", "mitigation <= 0.5f" in helpers and "AP_PER_TURN" in helpers, "the block bank skips mitigation at or under 50% and costs at or under 2",
               f"AIHelpers.cs:{line_of(helpers, 'mitigation <= 0.5f')}")
    claims.add("C45", "return 1f - hpFrac" in evaluator, "vulnerability is 1 minus the HP fraction",
               f"CombatStateEvaluator.cs:{line_of(evaluator, '1f - hpFrac')}")
    claims.add("C46", "VulnerabilityScore(targets[0]) >=" in helpers, "a vulnerability tie keeps the first target",
               f"AIHelpers.cs:{line_of(helpers, 'VulnerabilityScore(targets[0])')}")
    raw_util = open(os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs"), "rb").read()
    claims.add("C47", b"\r\n" in raw_util, "UtilityStatusAI.cs is CRLF", "UtilityStatusAI.cs")
    claims.add("C48", hammer is not None and int(float(hammer["APCost"])) == 3 and int(float(hammer["Power"])) == 80,
               "Hammer Sync is 3 AP and power 80", "Moves.csv hammer_sync")
    claims.add("C49", jab is not None and "PRIOR" in (jab.get("Tags") or ""), "Quick Jab is tagged PRIOR",
               "Moves.csv baseline_jab")
    claims.add("C50", not has_dsg, "double_spend_guard is not in the scripts", "Assets/Scripts")
    pass_case = between(resolver, "case CombatActionType.Pass:", "case CombatActionType.")
    claims.add("C51", "Cleanse" not in pass_case and "nextMoveApSurcharge" not in pass_case,
               "Pass does not cleanse and does not clear Taxed",
               f"CombatResolver.cs:{line_of(resolver, 'case CombatActionType.Pass:')}")
    claims.add("C52", router is not None and int(float(router["APCost"])) == 2, "AP Router still costs 2",
               "Moves.csv ap_router")
    claims.add("C53", pressure is not None and "RandomStageChange" in (pressure.get("UtilityEffects") or ""),
               "Automated Pressure is still a random stage drop", "Moves.csv automated_pressure")
    claims.add("C54", reflex is not None and "DrainAP" in (reflex.get("UtilityEffects") or "") and "Self" in (reflex.get("UtilityEffects") or ""),
               "Defensive Reflex still drains itself", "Moves.csv defensive_reflex")
    claims.add("C55", "0.925" not in est, "the estimate has no mean-roll factor", "AIHelpers.cs EstimateDamage")
    claims.add("C56", "wall" not in est.lower() and "Wall" not in est, "the estimate does not read a wall",
               "AIHelpers.cs EstimateDamage")
    claims.add("C57", low is not None and "Speed" in (low.get("UtilityEffects") or "") and "GainAP" not in (low.get("UtilityEffects") or ""),
               "Low AP Burst is still a Speed stage, not GainAP", "Moves.csv low_ap_burst")
    claims.add("C58", crit is not None and crit.get("TriggerCondition") == "OnCrit" and "GainAP:1" in (crit.get("UtilityEffects") or ""),
               "on_crit_bonus is already OnCrit GainAP 1", "Moves.csv on_crit_bonus")
    _ = (tax, fee)

    doc = open(DOC_PATH, encoding="utf-8").read()
    data = json.load(open(JSON_PATH, encoding="utf-8"))
    nums = data.get("nums") or {}
    block = between(doc, "<!-- NUMS", "NUMS -->")
    doc_nums = {}
    for line in block.splitlines():
        line = line.strip()
        if not line or line.startswith("<!--"):
            continue
        key, value = line.split(" ", 1)
        doc_nums[key] = value
    missing = [k for k in doc_nums if k not in nums]
    mismatched = [k for k in doc_nums if k in nums and nums[k] != doc_nums[k]]
    claims.add("N-DOC", not missing and not mismatched,
               f"doc numbers match JSON ({len(doc_nums)} keys, missing {len(missing)}, mismatched {len(mismatched)})",
               JSON_PATH)
    base_ok = all(data["baseline"][k]["match"] for k in data["baseline"])
    claims.add("N-BASE", base_ok, "reproduced N shares match the published ceilings", "results baseline")
    claims.add("N-CAL", data["calibration"]["mismatch"] == 0, "immediate loop matches hp.clock on early 1v1",
               "results calibration")

    # Cite check done safely.
    cited_missing = [row["id"] for row in claims.rows if row["id"].startswith("C") and row["id"] not in doc and not row["id"].endswith("-CITE")]
    claims.add("N-CITE", not cited_missing, "every code claim id is in the analysis" if not cited_missing else "missing " + ",".join(cited_missing),
               DOC_PATH)

    passed, failed, total = claims.tally()
    print(f"SUMMARY {passed} PASS / {failed} FAIL / {total} checked")
    text = open(DOC_PATH, encoding="utf-8").read()
    text = text.replace("TALLY_PENDING", f"{passed} PASS / {failed} FAIL / {total} checked", 1)
    with open(DOC_PATH, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
