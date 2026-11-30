#!/usr/bin/env python3
"""Re-check AI decision quality v3 claims against the snapshot and the sim JSON.

Usage:
  python3 ai_decision_quality_v3_check.py

CB_SNAP defaults to /tmp/cb_snap.
CB_JSON defaults to the sim results beside this script's artifact dir,
or /opt/cursor/artifacts/ai_decision_quality_v3_results.json.
CB_DOC defaults to AI_DECISION_QUALITY_V3_ANALYSIS.md in that same directory.
"""
from __future__ import annotations

import json
import os
import re
import sys

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap")
HERE = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.environ.get("CB_JSON", os.path.join(HERE, "ai_decision_quality_v3_results.json"))
DOC_PATH = os.environ.get("CB_DOC", os.path.join(HERE, "AI_DECISION_QUALITY_V3_ANALYSIS.md"))


class Claims:
    def __init__(self):
        self.rows = []

    def add(self, cid, ok, detail, evidence):
        self.rows.append({
            "id": cid,
            "ok": bool(ok),
            "detail": detail,
            "evidence": evidence,
        })
        status = "PASS" if ok else "FAIL"
        print(f"{status} {cid} {detail} [{evidence}]")
        return ok

    def tally(self):
        passed = sum(1 for r in self.rows if r["ok"])
        failed = sum(1 for r in self.rows if not r["ok"])
        return passed, failed, len(self.rows)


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


def grab_asset(text, key):
    match = re.search(rf"^{re.escape(key)}: (.+)$", text, re.M)
    return match.group(1).strip() if match else ""


def main():
    claims = Claims()
    matrix = read("Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs")
    config = read("Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs")
    helpers = read("Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs")
    chem_ai = read("Assets/Scripts/Combat/Runtime/AI/AIChemistryContext.cs")
    agg = read("Assets/Scripts/Combat/Runtime/AI/AggressiveAI.cs")
    util = read("Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs")
    defs = read("Assets/Scripts/Combat/Runtime/AI/DefensiveAI.cs")
    dumb = read("Assets/Scripts/Combat/Runtime/AI/DumbAI.cs")
    evaluator = read("Assets/Scripts/Combat/Runtime/AI/CombatStateEvaluator.cs")
    controller = read("Assets/Scripts/Combat/Runtime/Presentation/CombatBattleController.cs")
    resolver = read("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs")
    snapshots = read("Assets/Scripts/Combat/Runtime/Services/BattleSnapshots.cs")
    auth = read("Assets/Scripts/Combat/Runtime/Services/AuthoritativeBattleEncounterProvider.cs")
    slots = read("Assets/Scripts/Combat/Runtime/Data/MoveLoadoutSlotRules.cs")
    clock = read("Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs")
    processor = read("Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs")
    chemistry = read("Assets/Scripts/Combat/Runtime/Engine/ChemistryResolver.cs")
    pools = read("Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    moves = read("Docs/Specs/Combat/Data/Moves.csv")
    asset_cfg = read("Assets/Data/Combat/Config/CombatResolverConfig_Default.asset")
    cofi = read("Assets/Data/Combat/BattleProviders/CofiLootwak_Encounter.asset")
    intro = read("Assets/Data/Combat/BattleProviders/IntroFirstCreature_Encounter.asset")
    manual = read("Assets/Data/Combat/BattleProviders/ManualEncounterProvider.asset")

    sigs = re.findall(
        r"case ChainlingType\.(\w+): output = Output\(StatusId\.(\w+), ChemistryRecipient\.(\w+), (\d+)\); return true;",
        matrix,
    )
    claims.add("C-SIG-13", len(sigs) == 13, f"{len(sigs)} signature cases",
               f"TypeChemistryMatrixSO.cs:{line_of(matrix, 'case ChainlingType.Node:')}")
    expected = {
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
    got = {name: (status, who, dur) for name, status, who, dur in sigs}
    claims.add("C-SIG-BODIES", got == expected, "one output per attacking type matches the decision",
               "TypeChemistryMatrixSO.cs SignatureChemistryRules")
    claims.add("C-NO-MODE", "ChemistryOutputMode" not in config and "chemistryOutputMode" not in config,
               "resolver config has no chemistry mode",
               "CombatResolverConfigSO.cs")
    claims.add("C-NO-WALL", "TryGetWallBreaker" not in matrix and "ForkedAnchor" not in matrix,
               "override helpers are gone",
               "TypeChemistryMatrixSO.cs")
    claims.add(
        "C-BACKLASH",
        "cell.statusId == StatusId.BacklashType" in matrix and "ChemistryRuleException.Retired" in matrix,
        "Backlash returns Retired and does not apply the cell output",
        f"TypeChemistryMatrixSO.cs:{line_of(matrix, 'cell.statusId == StatusId.BacklashType')}",
    )
    claims.add(
        "C-SIG-CALL",
        "SignatureChemistryRules.TryGetSignature(attacker, out output);" in matrix,
        "advantage cells take the signature, not the asset output",
        f"TypeChemistryMatrixSO.cs:{line_of(matrix, 'SignatureChemistryRules.TryGetSignature(attacker, out output);')}",
    )
    claims.add("C-MARKS", "enableChainMarks = false" in config, "chain marks default off",
               f"CombatResolverConfigSO.cs:{line_of(config, 'enableChainMarks = false')}")
    claims.add("C-STAB", "enableStab: 0" in asset_cfg, "STAB off",
               "CombatResolverConfig_Default.asset")
    claims.add("C-ADV", "chemistryAdvantageFactor: 1.2" in asset_cfg, "advantage 1.2",
               "CombatResolverConfig_Default.asset")

    set_line = line_of(controller, "AIChemistryContext.Set(_resolver.Chemistry);")
    gate = controller.splitlines()[set_line - 2] if set_line else ""
    claims.add(
        "C-AI-SET",
        set_line > 0 and "Chemistry != null" in gate and "IsSignature" not in gate and "chemistryOutputMode" not in controller,
        "preview is set whenever the resolver has chemistry",
        f"CombatBattleController.cs:{set_line}",
    )
    claims.add("C-NO-SIG-GATE", "IsSignatureChemistry" not in helpers and "ForkedAnchor" not in chem_ai,
               "AI files have no signature gate and no override bonus",
               "AIHelpers.cs AIChemistryContext.cs")
    est = line_of(helpers, "return insc.basePower * (atk / 100f) * avgHits * accFactor;")
    claims.add("C-ESTIMATE", est > 0 and "Chemistry" not in helpers.split("EstimateDamage")[1].split("DamagePerAP")[0],
               "EstimateDamage is power times atk/100 times hits times accuracy",
               f"AIHelpers.cs:{est}")
    dpa = line_of(helpers, "if (insc.apCost <= 0) return 0f;")
    claims.add("C-DPA-ZERO", dpa > 0, "DamagePerAP returns 0 at cost 0",
               f"AIHelpers.cs:{dpa}")
    bank = line_of(helpers, "if (mitigation <= 0.5f || move.apCost <= CombatConstants.AP_PER_TURN || actor.currentAP >= move.apCost)")
    claims.add("C-BANK", bank > 0, "bank requires mitigation above 0.5 and cost above 2",
               f"AIHelpers.cs:{bank}")
    focus = line_of(helpers, "HasLiveStatus(actor, StatusId.Anchored) ||")
    claims.add("C-FOCUS", focus > 0 and "IsSignature" not in helpers, "Focus or Anchored picks a primary with no mode gate",
               f"AIHelpers.cs:{focus}")
    per_target = line_of(helpers, "CombatAction.UseMove(teamIndex, moveIndex, enemyTeam.teamIndex, slot)")
    untargeted = line_of(helpers, "CombatAction.UseMove(teamIndex, i),")
    claims.add("C-TARGET", per_target > 0 and untargeted > 0,
               "damaging moves get a slot only inside the chemistry branch; other moves stay untargeted",
               f"AIHelpers.cs:{per_target} and :{untargeted}")
    score_mult = line_of(chem_ai, "float score = (preview.damageMultiplier - 1f) * perAp * 2f;")
    claims.add("C-CHEM-SCORE", score_mult > 0 and "WouldApply" in chem_ai,
               "chemistry score is the multiplier gap times damage per AP, then +4 or +6 if the reaction would apply",
               f"AIChemistryContext.cs:{score_mult}")
    claims.add("C-CHEM-TAX", "StatusId.Taxed" in chemistry and "AlreadyTaxed" in chemistry,
               "preview blocks a second Tax",
               f"ChemistryResolver.cs:{line_of(chemistry, 'ChemistryPreviewBlock.AlreadyTaxed')}")
    claims.add(
        "C-UTILITY-OPCODE",
        all(token not in util for token in ("StealAP", "DrainAP", "GainAP", "BlockWindow"))
        and "NextMoveAPSurcharge" in util,
        "Utility names NextMoveAPSurcharge only as a self cost; it does not name Steal, Drain, Gain, or BlockWindow",
        f"UtilityStatusAI.cs:{line_of(util, 'NextMoveAPSurcharge')}",
    )
    claims.add("C-UTILITY-CHEM", "score += sa.score;" in util and line_of(util, "score += sa.score;") > line_of(util, "else if (AIHelpers.IsDamaging(move))"),
               "the chemistry helper is added in the damaging branch; blocks return their own score",
               f"UtilityStatusAI.cs:{line_of(util, 'score += sa.score;')}")
    claims.add("C-BOSS-60", "score += 60f;" in util, "boss-only moves get +60 when affordable",
               f"UtilityStatusAI.cs:{line_of(util, 'score += 60f;')}")
    claims.add("C-AGG-NO-PASS", "ShouldBankForGreaterBlock" not in agg and "score = 0.1f;" in agg,
               "Aggressive has no bank and scores non-damage at 0.1",
               f"AggressiveAI.cs:{line_of(agg, 'score = 0.1f;')}")
    claims.add("C-AGG-DPA", "AIHelpers.DamagePerAP(c, move) * 10f + sa.score" in agg,
               "Aggressive ranks by damage per AP times 10 plus the helper score",
               f"AggressiveAI.cs:{line_of(agg, 'DamagePerAP(c, move) * 10f')}")
    claims.add("C-LETHAL-EST", "AIHelpers.EstimateDamage(actor, move)" in defs and "weakestEnemy.currentHP" in defs,
               "Defensive lethal test uses the estimate against the lowest HP foe",
               f"DefensiveAI.cs:{line_of(defs, 'estDmg >= weakestEnemy.currentHP')}")
    claims.add("C-SWAP-FIRST", "legalActions[i].action.actionType == CombatActionType.Swap" in defs,
               "Defensive takes the first legal swap under 20% HP",
               f"DefensiveAI.cs:{line_of(defs, 'SWAP_HP_THRESHOLD')}")
    claims.add("C-DUMB", "AIHelpers.IsDamaging(insc)" in dumb, "Dumb takes the first damaging action",
               f"DumbAI.cs:{line_of(dumb, 'IsDamaging')}")
    ai_blob = helpers + chem_ai + agg + util + defs + dumb
    claims.add("C-DIFF", "EncounterDifficulty" not in ai_blob, "no AI reads encounter difficulty",
               "Assets/Scripts/Combat/Runtime/AI")
    claims.add("C-EVAL", "CombatStateEvaluator.Evaluate" not in ai_blob and "public static float Evaluate" in evaluator,
               "Evaluate is unused by the chooser",
               f"CombatStateEvaluator.cs:{line_of(evaluator, 'public static float Evaluate')}")
    claims.add("C-AUTH", "aiPersonality = AIPersonality.Aggressive" in auth, "authoritative battles are Aggressive",
               f"AuthoritativeBattleEncounterProvider.cs:{line_of(auth, 'aiPersonality = AIPersonality.Aggressive')}")
    claims.add("C-DEFAULT", "aiPersonality = AIPersonality.Aggressive" in snapshots, "snapshot default is Aggressive",
               f"BattleSnapshots.cs:{line_of(snapshots, 'aiPersonality = AIPersonality.Aggressive')}")
    # The serialized field is cpuAI. The instance is _cpuAI. The field is never read.
    field_reads = re.findall(r"(?<![_A-Za-z])cpuAI\b", controller)
    claims.add("C-CPUAI", field_reads == ["cpuAI"] or (len(field_reads) == 1),
               f"serialized cpuAI occurrences that are not the instance: {field_reads}",
               f"CombatBattleController.cs:{line_of(controller, 'private AIPersonality cpuAI')}")
    claims.add("C-CREATE", "CreateAI(cpuPersonality)" in controller and "encounter.aiPersonality" in controller,
               "the CPU personality comes from the encounter",
               f"CombatBattleController.cs:{line_of(controller, 'CreateAI(cpuPersonality)')}")
    claims.add("C-COFI", "aiPersonality: 3" in cofi and "difficulty: 2" in cofi
               and "bean_sip" in cofi and "civet_beam" in cofi and "grind_tax" in cofi,
               "Cofi is Utility, Boss, kit sip / beam / grind",
               "CofiLootwak_Encounter.asset")
    claims.add("C-INTRO", "aiPersonality: 1" in intro, "intro encounter is Aggressive",
               "IntroFirstCreature_Encounter.asset")
    claims.add("C-MANUAL", "aiPersonality: 4" in manual, "manual provider is Random",
               "ManualEncounterProvider.asset")
    providers = ""
    for root, _dirs, files in os.walk(os.path.join(SNAP, "Assets/Data/Combat/BattleProviders")):
        for name in files:
            if name.endswith(".asset"):
                providers += open(os.path.join(root, name), encoding="utf-8", errors="replace").read()
    claims.add("C-NO-DEF-ASSET", "aiPersonality: 2" not in providers, "no checked-in encounter selects Defensive",
               "Assets/Data/Combat/BattleProviders")
    hammer = re.search(r"^hammer_sync,.*,(\d+),(\d+),", moves, re.M)
    # CSV: Power is before AP. Match the known columns via split.
    hammer_row = next(r for r in moves.splitlines() if r.startswith("hammer_sync,"))
    cinder_row = next(r for r in moves.splitlines() if r.startswith("cinder_burst,"))
    risk_row = next(r for r in moves.splitlines() if r.startswith("risk_marker,"))
    hcols = hammer_row.split(",")
    ccols = cinder_row.split(",")
    rcols = risk_row.split(",")
    # MoveId,DisplayName,Category,BaseType,Rarity,Targeting,ContactType,Power,APCost
    claims.add("C-HAMMER", hcols[7] == "80" and hcols[8] == "3", f"Hammer Sync power {hcols[7]} AP {hcols[8]}",
               f"Moves.csv:{line_of(moves, 'hammer_sync,')}")
    claims.add("C-CINDER", ccols[7] == "15" and ccols[8] == "3", f"Cinder Burst power {ccols[7]} AP {ccols[8]}",
               f"Moves.csv:{line_of(moves, 'cinder_burst,')}")
    claims.add("C-RISK", rcols[5] == "AllEnemies" and rcols[8] == "1" and "NextMoveAPSurcharge:1" in risk_row,
               "risk_marker is AllEnemies, 1 AP, foe surcharge",
               f"Moves.csv:{line_of(moves, 'risk_marker,')}")
    claims.add("C-NO-SKIM-POOL", "packet_skim" not in pools, "packet_skim is in no learn pool",
               "SpeciesMovePools.csv")
    claims.add("C-SLOTS", "BaseMoveSlots = 4" in slots and "SlotsPerRebirth = 1" in slots and "MaxMoveSlots = 9" in slots,
               "4 slots plus 1 per rebirth, cap 9",
               f"MoveLoadoutSlotRules.cs:{line_of(slots, 'BaseMoveSlots = 4')}")
    claims.add("C-BENCH", "TickRechargeWhileBenched" in processor and "Recharging" in processor,
               "recharge ticks on the bench",
               f"StatusProcessor.cs:{line_of(processor, 'void TickRechargeWhileBenched')}")
    claims.add("C-DRAIN-CUT", "statusId == StatusId.Drained" in clock, "Drained cuts turn-start regen",
               f"StatusClock.cs:{line_of(clock, 'statusId == StatusId.Drained')}")
    tell = line_of(resolver, "EmitBossPayoffTell(state, actingTeam, actor);")
    spend = line_of(resolver, "TrySpendCost")
    claims.add("C-TELL", tell > 0 and (spend == 0 or tell < spend),
               "boss tell is the first call in ResolveAction, before the spend",
               f"CombatResolver.cs:{tell}")
    claims.add("C-GLITCH", "AIHelpers.GetLegalActions" in resolver and "BuildRandomLegalMisAct" in resolver,
               "Glitched Mind draws from the legal list",
               f"CombatResolver.cs:{line_of(resolver, 'BuildRandomLegalMisAct')}")
    claims.add("C-FOCUS-15", "splinterSingleTargetDamageMultiplier" in resolver, "Focus uses the 1.15 multiplier",
               f"CombatResolver.cs:{line_of(resolver, 'splinterSingleTargetDamageMultiplier')}")
    # 0.65 legacy splinter branch should be gone.
    claims.add("C-NO-065", "splinterDamageMultiplier" not in resolver[resolver.find("Focus:"):resolver.find("Focus:") + 2500]
               if "Focus:" in resolver else False,
               "the live focus block does not multiply a spread by 0.65",
               f"CombatResolver.cs:{line_of(resolver, 'Focus:')}")

    # Sim JSON and the written report.
    if not os.path.exists(JSON_PATH):
        claims.add("C-JSON", False, "sim results missing", JSON_PATH)
    else:
        data = json.load(open(JSON_PATH, encoding="utf-8"))
        formula = data["verify"]["formula"]
        claims.add("C-FORMULA", formula.get("ok") is True and [formula["bare"], formula["advantage"], formula["exposed"], formula["shattered_def"], formula["shattered_hit"]] == [48, 58, 66, 34, 88],
                   "mean-roll identity 48/58/66/34/88", "sim verify.formula")
        claims.add("C-PLAYABLE", len(data["playable"]) == 17, f"{len(data['playable'])} playable", "sim playable")
        grids = data["grids"]
        doc = open(DOC_PATH, encoding="utf-8").read() if os.path.exists(DOC_PATH) else ""
        claims.add("C-DOC", bool(doc), "analysis doc present", DOC_PATH)
        num_re = re.compile(r"<!-- NUM (\S+) (\S+) ([0-9.]+) -->")
        nums = num_re.findall(doc)
        claims.add("C-NUMS-PRESENT", len(nums) >= 12, f"{len(nums)} numeric anchors", DOC_PATH)
        bad = []
        for key, field, raw in nums:
            if key == "bulwark" and field in data.get("bulwark", {}):
                got_v = data["bulwark"][field]
            elif key == "full_hp" and field in data.get("full_hp_type_split", {}):
                got_v = data["full_hp_type_split"][field]
            elif key == "split" and field in data.get("split_target", {}):
                got_v = data["split_target"][field]
            elif key == "risk" and field in data.get("risk_marker_probe", {}):
                got_v = data["risk_marker_probe"][field]
            elif key == "heavy":
                absent_species = sum(1 for row in data["quiet_heavy_absent"].values() if row["absent"])
                clicked = sum(len(row["clicked"]) for row in data["quiet_heavy_absent"].values())
                absent_moves = sum(len(row["absent"]) for row in data["quiet_heavy_absent"].values())
                got_v = {"species": absent_species, "moves": absent_moves, "clicked": clicked}[field]
            elif key == "pace" and field in data.get("greedy_pace_mid_1v1_live", {}):
                got_v = data["greedy_pace_mid_1v1_live"][field]
            elif key in grids and field in grids[key]:
                got_v = grids[key][field]
            else:
                bad.append(f"missing {key} {field}")
                continue
            if isinstance(got_v, float):
                ok = abs(got_v - float(raw)) < 1e-9
            else:
                ok = str(got_v) == raw or (isinstance(got_v, (int, float)) and abs(float(got_v) - float(raw)) < 1e-9)
            if not ok:
                bad.append(f"{key} {field} doc {raw} json {got_v}")
        claims.add("C-NUMS", not bad, "all doc anchors match the sim JSON" if not bad else "; ".join(bad[:8]),
                   JSON_PATH)
        # Independent Bulwark estimate: power 50, atk 60, acc 0.90.
        est = 50 * (60 / 100.0) * 0.90
        claims.add("C-BULWARK-EST", abs(est - data["bulwark"]["estimate"]) < 0.05 and data["bulwark"]["attacker_mdef"] == 88,
                   f"estimate {est} json {data['bulwark']['estimate']} mdef {data['bulwark']['attacker_mdef']}",
                   "Moves.csv hammer/bulwark and sim bulwark")
        # risk utility flat score on a taxed board is 30 - 1 = 29.
        claims.add("C-RISK-29", data["risk_marker_probe"]["utility_risk"] == 29.0
                   and data["risk_marker_probe"]["utility_risk"] > data["risk_marker_probe"]["utility_spray"],
                   f"utility risk {data['risk_marker_probe']['utility_risk']} spray {data['risk_marker_probe']['utility_spray']}",
                   "sim risk_marker_probe")

    passed, failed, total = claims.tally()
    print(f"SUMMARY {passed} PASS / {failed} FAIL / {total} checked")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
