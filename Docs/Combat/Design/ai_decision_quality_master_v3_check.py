#!/usr/bin/env python3
"""Re-check AI decision quality claims against the snapshot, the checkout CSV,
and ai_decision_quality_v3_sim.py.

Usage:
  python3 ai_decision_quality_v3_check.py

CB_SNAP defaults to /tmp/cb (flat code/ and Docs_Combat/ from the uploaded zip).
CB_MOVES defaults to the GitHub checkout Moves.csv. That sheet is older than
the snapshot tests; the check records the split instead of scoring from it.
CB_DOC defaults to AI_DECISION_QUALITY_V3_ANALYSIS.md beside this script.
"""
from __future__ import annotations

import csv
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SNAP = os.environ.get("CB_SNAP", "/tmp/cb")
MOVES = os.environ.get(
    "CB_MOVES",
    "/agent/repos/Chainbound/Docs/Specs/Combat/Data/Moves.csv",
)
DOC = os.environ.get("CB_DOC", os.path.join(HERE, "AI_DECISION_QUALITY_V3_ANALYSIS.md"))


class Claims:
    def __init__(self):
        self.rows = []

    def add(self, cid, ok, detail):
        self.rows.append((cid, bool(ok), detail))
        print(f"{'PASS' if ok else 'FAIL'} {cid} {detail}")
        return ok

    def tally(self):
        passed = sum(1 for _, ok, _ in self.rows if ok)
        return passed, len(self.rows) - passed, len(self.rows)


def read(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def line_of(text, needle):
    for i, line in enumerate(text.splitlines(), 1):
        if needle in line:
            return i
    return 0


def load_sim():
    path = os.path.join(HERE, "ai_decision_quality_v3_sim.py")
    spec = importlib.util.spec_from_file_location("ai_decision_quality_v3_sim", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def csv_map(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return {row["MoveId"]: row for row in csv.DictReader(fh)}


def main():
    claims = Claims()
    sim = load_sim()
    result = sim.build()
    code = os.path.join(SNAP, "code")
    agg = read(os.path.join(code, "AggressiveAI.cs"))
    util = read(os.path.join(code, "UtilityStatusAI.cs"))
    defense = read(os.path.join(code, "DefensiveAI.cs"))
    helpers = read(os.path.join(code, "AIHelpers.cs"))
    chem = read(os.path.join(code, "AIChemistryContext.cs"))
    elig = read(os.path.join(code, "CombatActionEligibilityService.cs"))
    resolver = read(os.path.join(code, "CombatResolver.cs"))
    status = read(os.path.join(code, "StatusProcessor.cs"))
    controller = read(os.path.join(code, "CombatBattleController.cs"))
    master = read(os.path.join(SNAP, "Docs_Combat", "COMBAT_ISSUES_MASTER_V3.md"))
    curve = read(os.path.join(SNAP, "Docs_Combat", "Design", "MOVE_COST_CURVE_V4_ANALYSIS.md"))
    wp1 = read(os.path.join(code, "CombatIssuesMasterV3Wp1Tests.cs"))
    wp2 = read(os.path.join(code, "CombatIssuesMasterV3Wp2Tests.cs"))
    wp3 = read(os.path.join(code, "CombatIssuesMasterV3Wp3aTests.cs"))
    sheet = csv_map(MOVES)
    doc = read(DOC) if os.path.exists(DOC) else ""

    est = helpers[helpers.find("public static float EstimateDamage("):helpers.find("public static float DamagePerAP")]
    dpa = helpers[helpers.find("public static float DamagePerAP("):helpers.find("public static float ScoreBlockValue")]

    claims.add("C01", "target.GetEffectiveStat" in est and "return 0f" in est,
               f"EstimateDamage divides by the target defense and returns 0 at power <= 0 (AIHelpers.cs:{line_of(helpers, 'basePower <= 0')})")
    claims.add("C02", "apCost <= 0) return 0f" in dpa,
               f"DamagePerAP is 0 when printed apCost is 0 (AIHelpers.cs:{line_of(helpers, 'apCost <= 0')})")
    claims.add("C03", "Wall" not in est and "mitigation" not in est.lower(),
               "the damage estimate does not read a wall")
    claims.add("C04", "DamagePerAP(c, target, move) * 10f" in agg and "score += 50f" in agg and "score = 0.1f" in agg and "score = 0.05f" in agg,
               f"Aggressive weights are x10, lethal +50, non-damage 0.1, swap 0.05 (AggressiveAI.cs:{line_of(agg, 'score += 50f')})")
    claims.add("C05", "ShouldBankForGreaterBlock" not in agg and "ShouldBankForGreaterBlock" in defense and "ShouldBankForGreaterBlock" in util,
               "only Defensive and Utility pass to bank a block; Aggressive never does")
    claims.add("C06", "score += 30f" in util and "GainAP" not in util and "DrainAP" not in util and "TransferAP" not in util,
               f"Utility still adds a flat 30 and does not read Gain, Drain, Steal, or Transfer (UtilityStatusAI.cs:{line_of(util, 'score += 30f')})")
    claims.add("C07", "move.apCost<=0?Math.Max(0,adjusted)" in elig.replace(" ", ""),
               f"a 0-cost move still adds Taxed before the floor (CombatActionEligibilityService.cs:{line_of(elig, 'move.apCost <= 0')})")
    claims.add("C08", "startedTurnAtZeroAp" not in elig and "SelfStartedTurnAtZeroAp" not in elig,
               "the 0 AP gate is not in the eligibility service")
    zero_hits = []
    for name in os.listdir(code):
        if name.endswith(".cs") and "startedTurnAtZeroAp" in read(os.path.join(code, name)):
            zero_hits.append(name)
    claims.add("C09", zero_hits == [], f"startedTurnAtZeroAp is absent from code/ ({zero_hits or 'none'})")
    claims.add("C10", "TickBenchedRecharge" in resolver and "TickRechargeWhileBenched" in status,
               f"recharge ticks on the bench (CombatResolver.cs:{line_of(resolver, 'TickBenchedRecharge')})")
    claims.add("C11", "Recharging" not in agg and "rechargeTurns" not in agg and "rechargeTurns" not in util,
               "neither Aggressive nor Utility scores a recharge timer")
    claims.add("C12", "executionOrder.AddRange(priorityBlock)" in resolver and "HasPriorTag" in resolver,
               f"priority resolves before the speed block (CombatResolver.cs:{line_of(resolver, 'executionOrder.AddRange(priorityBlock)')})")
    claims.add("C13", "HighestApLivingActive" in resolver and "OnTargeted" in resolver,
               "Fee Collector picks the highest-AP foe, and OnTargeted exists for Automated Pressure")
    claims.add("C14", "AIChemistryContext.Set" in controller and "cpuPersonality = encounter.aiPersonality" in controller,
               f"live battles turn chemistry scoring on and take the encounter personality (CombatBattleController.cs:{line_of(controller, 'AIChemistryContext.Set')})")
    claims.add("C15", "GetFirstAliveActive" in resolver,
               "an untargeted hit resolves to the first living slot")
    claims.add("C16", "perAp * 2f" in chem and "(preview.damageMultiplier - 1f)" in chem,
               "chemistry adds (multiplier - 1) times per-AP, on top of a damage term that is not itself multiplied")
    claims.add("C17", "definition.rechargeTurns, Is.EqualTo(2)" in wp1 and "1-turn recharge" in wp1,
               "snapshot WP1 test requires Memory Leak recharge 2")
    claims.add("C18", "Target loses 1 AP." in wp2 and "StealAP" in wp2 and "Is.False" in wp2,
               "snapshot WP2 test requires Transaction Tax to drain 1 and not steal")
    claims.add("C19", "definition.apCost, Is.EqualTo(1)" in wp3 and "e.apGain == 2" in wp3,
               "snapshot WP3a test requires AP Router at 1 AP giving 2")
    claims.add("C20", "OnTargeted" in wp2 and "automated_pressure" in wp2,
               "snapshot WP2 test requires Automated Pressure on OnTargeted")

    leak = sheet["memory_leak"]
    claims.add("C21", leak["RechargeTurns"] == "0" and leak["APCost"] == "2",
               f"GitHub Memory Leak is AP {leak['APCost']} recharge {leak['RechargeTurns']}")
    tax = sheet["transaction_tax"]
    claims.add("C22", "gain it" in tax["Description"] and tax["Rarity"] == "Common",
               f"GitHub Transaction Tax text is still a steal and rarity is {tax['Rarity']}")
    pressure = sheet["automated_pressure"]
    claims.add("C23", pressure["TriggerCondition"] == "EndOfTurn" and "RandomStageChange" in pressure["UtilityEffects"],
               "GitHub Automated Pressure is still the end-of-turn random stage drop")
    focus = sheet["crystal_focus"]
    claims.add("C24", focus["APCost"] == "0" and focus["SelectionPolicy"] == "" and focus["HealPercentMaxHP"] == "10",
               "GitHub Crystal Focus is 0 AP, ungated, heal 10")
    router = sheet["ap_router"]
    claims.add("C25", router["APCost"] == "2" and router["RechargeTurns"] == "0",
               f"GitHub AP Router is AP {router['APCost']} recharge {router['RechargeTurns']}")
    claims.add("C26", sheet["lean_hit"]["Power"] == "46" and sheet["deep_dig"]["APCost"] == "3",
               f"GitHub Lean Hit power {sheet['lean_hit']['Power']}, Deep Dig AP {sheet['deep_dig']['APCost']}")
    claims.add("C27", "Deep Dig is 72 / 4 AP" in curve and "Memory Leak recharges 2" in curve and "Hammer Sync is 80 / 3 AP" in curve,
               "curve v4 records the local sheet the probes use")
    claims.add("C28", "Keyper is 120 from 102" in curve or "round(102 * 1.18)" in curve or sim.taper_hp(102) == 120,
               f"half taper sends Keyper 102 to {sim.taper_hp(102)} and Blockwyrm 168 to {sim.taper_hp(168)}")
    claims.add("C29", ".382 / .331 / .191" in master and ".882 / .853 / .743" in master,
               "the published N by-turn-2 ceilings are the master's; this round does not re-grid them")

    h = result["zero_headline"]
    claims.add("S01", h["neutral_no_bench_aggressive"] == "trickle_charge" and h["neutral_utility"] == "trickle_charge",
               "neutral 0 AP bar, Aggressive clicks trickle_charge (score 0.1) over lossless_spark (score 0)")
    claims.add("S02", h["spark_or_swap"] == "swap",
               "Spark alone with a bench, Aggressive swaps (score 0.05)")
    claims.add("S03", h["taxed_current_spark_legal"] is False and h["taxed_current_pick"] == "none" and h["taxed_decided_spark_legal"] is True,
               "Taxed at 0 AP under today's cost, Spark is illegal and the click is none")
    claims.add("S04", h["taxed_decided_utility"] == "trickle_charge",
               "after the decided 0 cost, Utility still clicks trickle_charge over Spark")
    claims.add("S05", h["advantage_aggressive"] == "lossless_spark",
               "an advantage multiplier is enough for Aggressive to take Spark; Utility's 40 still does not")
    claims.add("S06", h["full_ap_utility"] == "crystal_focus" and h["full_ap_aggressive"] == "gas_bump",
               "Utility at 2 AP with Crystal Focus ungated clicks crystal_focus (score 40) over gas_bump")
    claims.add("S07", h["spark_vs_jab_aggressive"] == "baseline_jab",
               "foe at 20 HP, Spark's mean hit KOs and Aggressive clicks baseline_jab")
    bar = result["dpa_bar"]
    claims.add("S08", bar["aggressive"]["turns"] == 7 and bar["greedy"]["turns"] == 5 and bar["extra_turns"] == 2
               and bar["lean_mean"] == 25 and bar["gas_mean"] == 36,
               "Lean Hit dummy KO in 7 turns, Gas Bump greedy KO in 5")
    drill = result["drill"]
    claims.add("S09", drill["drill_oracle"] == 23 and drill["lean_oracle"] == 14 and drill["aggressive_pick"] == "lean_hit_ref"
               and drill["drill_ai_estimate"] == 0.0,
               "late Blockwyrm drill 23, Lean Hit 14, Aggressive clicks lean_hit_ref")
    pri = result["priority"]
    claims.add("S10", pri["aggressive_pick"] == "gas_bump" and pri["jab_kos"] and pri["jab_mean"] == 16 and pri["chip_mean"] == 36,
               "slower Quick Jab KOs at 16 and Aggressive clicks gas_bump")
    claims.add("S11", result["targeting_misses"] == 4 and result["targeting_boards"] == 5,
               "targeting misses 4 of 5")
    denial = {(f["personality"], f["recharge_authored"]): f for f in result["denial"]["fights"]}
    lock = denial[("utility", 0)]
    paced = denial[("utility", 2)]
    chip = denial[("aggressive", 2)]
    claims.add("S12", lock["casts"]["memory_leak"] == 10 and lock["casts"]["chip"] == 0 and lock["ko"] is False,
               "Utility Leak recharge 0 deals 0 damage across 10 turns")
    claims.add("S13", paced["ko"] and paced["turns"] == 10 and paced["casts"]["memory_leak"] == 5 and paced["casts"]["chip"] == 5
               and chip["ko"] and chip["turns"] == 5 and chip["casts"]["memory_leak"] == 0,
               "Utility Leak recharge 2 KOs on turn 10; Aggressive chips to a KO on turn 5")
    taper = result["taper"]
    claims.add("S14", taper["keyper_taper"] == 120 and taper["blockwyrm_taper"] == 192
               and taper["turns_old"] == 4 and taper["turns_n"] == 5,
               "Keyper taper 120 from 102; Blockwyrm taper 192 from 168; gas clock 4 turns to 5")
    lethal = result["false_lethal"]
    claims.add("S15", lethal["false_hp_min"] == 31 and lethal["false_hp_count"] == 1 and lethal["swing"]["false_lethal_changes_pick"],
               "false lethal band is HP 31 only, and the +50 then beats Quick Jab")
    wall = next(t for t in result["targeting"] if t["name"] == "walled_slot0")
    slot = next(t for t in result["targeting"] if t["name"] == "ko_in_slot1_neutral_live")
    claims.add("S16", wall["resolved_target"] == "walled" and wall["oracle_on_resolved"] == 18 and wall["oracle_on_oracle_target"] == 36,
               "a 50% wall on slot 0 is ignored: 18 lands, 36 was on the open foe")
    claims.add("S17", slot["resolved_target"] == "slot0" and slot["resolved_is_ko"] is False and slot["oracle_target"] == "slot1",
               "live neutral chemistry ties to slot 0, so a 20 HP foe in slot 1 is not the KO")
    claims.add("S18", result["toll"]["pressure_ai_target"] == "pressure" and result["toll"]["guard_utility_pick"] == "transaction_tax"
               and result["toll"]["guard_aggressive_pick"] == "gas_bump",
               "Pressure holder is the click; the guard does not change Utility off Tax or Aggressive off Gas Bump")
    claims.add("S19", result["defense_split"]["disagrees"] and result["defense_split"]["real_ranged"] == 35
               and result["defense_split"]["real_melee"] == 18,
               "Defensive's defense-100 attack score picks the 18 melee hit over the 35 ranged hit")
    claims.add("S20", result["lookahead"]["aggressive"]["turns"] == 6 and result["lookahead"]["lookahead"]["turns"] == 6
               and result["lookahead"]["aggressive"]["heavy_casts"] == 2 and result["lookahead"]["lookahead"]["heavy_casts"] == 0,
               "jab-jab-Deep Dig ties a 2-turn striker lookahead at 6 turns on 157 HP")

    required = [
        "neutral 0 AP bar, Aggressive clicks trickle_charge (score 0.1) over lossless_spark (score 0)",
        "Spark alone with a bench, Aggressive swaps (score 0.05)",
        "Taxed at 0 AP under today's cost, Spark is illegal and the click is none",
        "Utility at 2 AP with Crystal Focus ungated clicks crystal_focus (score 40) over gas_bump",
        "Lean Hit dummy KO in 7 turns, Gas Bump greedy KO in 5",
        "late Blockwyrm drill 23, Lean Hit 14, Aggressive clicks lean_hit_ref",
        "slower Quick Jab KOs at 16 and Aggressive clicks gas_bump",
        "targeting misses 4 of 5",
        "Utility Leak recharge 0 deals 0 damage across 10 turns",
        "Utility Leak recharge 2 KOs on turn 10; Aggressive chips to a KO on turn 5",
        "Keyper taper 120 from 102; Blockwyrm taper 192 from 168",
        "false lethal band is HP 31 only",
        "GitHub Lean Hit power is 46",
        "GitHub Memory Leak recharge is 0",
        "a 50% wall on slot 0 is ignored",
    ]
    missing = [line for line in required if line not in doc]
    claims.add("D01", not missing, "analysis contains every checked sentence" if not missing else "missing: " + " | ".join(missing))

    passed, failed, total = claims.tally()
    print(f"\n{passed} pass, {failed} fail, {total} claims")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
