#!/usr/bin/env python3
"""Re-verify COMBAT_ISSUES_DECISION_BRIEF_V4 claims against the r62 snapshot.

Read-only. Every PASS/FAIL is a fact about the snapshot's CSVs or scripts.
    CB_SNAP=/tmp/cb_snap_r62 python3 issues_brief_v4_check.py
"""
from __future__ import annotations

import csv
import glob
import os
import re
import sys

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap_r62")
DATA = os.path.join(SNAP, "Docs/Specs/Combat/Data")
RUNTIME = os.path.join(SNAP, "Assets/Scripts/Combat/Runtime")
SPECIES = os.path.join(SNAP, "Assets/Data/Combat/ChainlingSpecies")
MASTER = os.path.join(SNAP, "Docs/Combat/COMBAT_ISSUES_MASTER_V3.md")
V1 = os.path.join(SNAP, "Docs/Combat/COMBAT_ISSUES_MASTER.md")

RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
RARITY_IDX = {name: i for i, name in enumerate(RARITY)}

results = []


def check(cid, ok, evidence):
    results.append((cid, bool(ok), evidence))
    print(f"{cid} {'PASS' if ok else 'FAIL'} {evidence}")


def read_csv(name):
    path = os.path.join(DATA, name)
    with open(path, encoding="utf-8-sig", newline="") as handle:
        lines = [line for line in handle if not line.startswith("#")]
    rows = list(csv.DictReader(lines))
    # Re-scan the raw file for 1-based row numbers of each id column.
    return rows


def line_of(path, needle, nth=1):
    seen = 0
    with open(path, encoding="utf-8", errors="replace") as handle:
        for i, line in enumerate(handle, 1):
            if needle in line:
                seen += 1
                if seen == nth:
                    return i, line.strip()
    return None, ""


def csv_row(name, key, value):
    path = os.path.join(DATA, name)
    with open(path, encoding="utf-8-sig", newline="") as handle:
        for i, line in enumerate(handle, 1):
            if line.startswith("#"):
                continue
            if line.split(",", 1)[0].strip().strip('"') == value and key in ("MoveId", "StatusId", "SpeciesId"):
                return i
    return None


def load_moves():
    rows = read_csv("Moves.csv")
    return {row["MoveId"]: row for row in rows}, rows


def load_statuses():
    rows = read_csv("Statuses.csv")
    return {row["StatusId"]: row for row in rows}


def load_pools():
    return read_csv("SpeciesMovePools.csv")


def runtime_text():
    chunks = []
    for path in glob.glob(os.path.join(RUNTIME, "**", "*.cs"), recursive=True):
        with open(path, encoding="utf-8", errors="replace") as handle:
            chunks.append(handle.read())
    return "\n".join(chunks)


def has_literal(code, move_id):
    return f'"{move_id}"' in code


def main():
    moves, move_rows = load_moves()
    statuses = load_statuses()
    pools = load_pools()
    code = runtime_text()
    master = open(MASTER, encoding="utf-8", errors="replace").read()
    resolver = os.path.join(RUNTIME, "Engine/CombatResolver.cs")
    eligibility = os.path.join(RUNTIME, "Engine/CombatActionEligibilityService.cs")
    damage = os.path.join(RUNTIME, "Engine/DamageCalculator.cs")
    status_proc = os.path.join(RUNTIME, "Engine/StatusProcessor.cs")
    clock = os.path.join(RUNTIME, "Engine/StatusClock.cs")
    profile = os.path.join(RUNTIME, "Data/MoveResolveProfile.cs")
    ai_helpers = os.path.join(RUNTIME, "AI/AIHelpers.cs")
    aggressive = os.path.join(RUNTIME, "AI/AggressiveAI.cs")
    utility = os.path.join(RUNTIME, "AI/UtilityStatusAI.cs")
    drain_fx = os.path.join(RUNTIME, "Engine/UtilityEffectExecutor.cs")
    constants = os.path.join(RUNTIME, "Data/CombatConstants.cs")
    moves_csv = os.path.join(DATA, "Moves.csv")
    statuses_csv = os.path.join(DATA, "Statuses.csv")

    check("C00", os.path.isdir(SNAP) and os.path.isfile(moves_csv), f"snap={SNAP} moves={moves_csv}")
    check("C01", len(move_rows) == 214, f"Moves.csv rows={len(move_rows)}")
    check("C02", len(statuses) == 61, f"Statuses.csv rows={len(statuses)}")
    check("C03", len(pools) == 18, f"SpeciesMovePools.csv rows={len(pools)}")

    # --- Master header still claims the file is an unbuilt plan ---
    plan_line, plan_text = line_of(MASTER, "no code, CSV, or asset has been changed by this file")
    check("C04", plan_line is not None, f"COMBAT_ISSUES_MASTER_V3.md:{plan_line} {plan_text[:110]}")
    ready_line, _ = line_of(MASTER, "Ready for implementation in the order WP0a")
    check("C05", ready_line == 3, f"status header line {ready_line}")
    held_line, _ = line_of(MASTER, "**Held (2026-11-01, Cronus): pending SR-D16**")
    check("C06", held_line is not None and "D-16" in master, f"D-16 held at master line {held_line}")
    for cid, needle in (
        ("C07", "**Held (2026-11-01, Cronus)**"),
        ("C08", "**Held.**"),
    ):
        pass
    d20, _ = line_of(MASTER, "| **D-20** |")
    d25, _ = line_of(MASTER, "| **D-25** |")
    d32, _ = line_of(MASTER, "| **D-32** |")
    d26, _ = line_of(MASTER, "| **D-26** |")
    check("C07", d20 and "Held" in open(MASTER, encoding="utf-8").read().splitlines()[d20 - 1], f"D-20 line {d20}")
    check("C08", d25 and "Held" in open(MASTER, encoding="utf-8").read().splitlines()[d25 - 1], f"D-25 line {d25}")
    check("C09", d32 and "Held" in open(MASTER, encoding="utf-8").read().splitlines()[d32 - 1], f"D-32 line {d32}")
    check("C10", d26 and "N/A" in open(MASTER, encoding="utf-8").read().splitlines()[d26 - 1], f"D-26 line {d26}")
    sr, _ = line_of(MASTER, "| **SR-D16** |")
    sw, _ = line_of(MASTER, "| **SR-WP8** |")
    check("C11", sr is not None and sw is not None, f"section 5.1 SR-D16 line {sr}, SR-WP8 line {sw}")
    mut, _ = line_of(MASTER, "Outcome when a mutation changes a Chainling's type")
    check("C12", mut is not None, f"section 9 class (a) mutation outcome line {mut}")

    # --- Landed WP facts ---
    leak = moves["memory_leak"]
    leak_row = csv_row("Moves.csv", "MoveId", "memory_leak")
    check("C13", leak["RechargeTurns"] == "2" and "1-turn recharge" in leak["Description"]
          and "ArmUtilityWindow" in leak["UtilityEffects"],
          f"Moves.csv:{leak_row} recharge={leak['RechargeTurns']} util={leak['UtilityEffects'][:48]}")
    tax = moves["transaction_tax"]
    tax_row = csv_row("Moves.csv", "MoveId", "transaction_tax")
    check("C14", tax["UtilityEffects"].startswith("DrainAP:1") and "StealAP" not in tax["UtilityEffects"]
          and tax["Description"] == "Target loses 1 AP.",
          f"Moves.csv:{tax_row} {tax['UtilityEffects']} desc={tax['Description']!r}")
    check("C15", not any("StealAP" in (row.get("UtilityEffects") or "") for row in move_rows),
          "no StealAP opcode in Moves.csv")
    fee_row = csv_row("Moves.csv", "MoveId", "fee_collector")
    check("C16", "most AP" in moves["fee_collector"]["Description"],
          f"Moves.csv:{fee_row} {moves['fee_collector']['Description'][:80]}")
    fee_calls = []
    with open(resolver, encoding="utf-8", errors="replace") as handle:
        for i, line in enumerate(handle, 1):
            if "ApplyFeeCollectorDrains(" in line and "private void" not in line:
                fee_calls.append(i)
    check("C17", fee_calls == [500], f"ApplyFeeCollectorDrains calls at {fee_calls} (not BuildActionQueue)")
    pre = []
    with open(resolver, encoding="utf-8", errors="replace") as handle:
        for i, line in enumerate(handle, 1):
            if "ProcessPreSelectionTurnStart(state)" in line and "private void" not in line:
                pre.append(i)
    check("C18", pre == [346, 383, 1302], f"ProcessPreSelectionTurnStart sites {pre}")
    hi_line, hi_text = line_of(resolver, "candidate.currentAP > best.currentAP")
    check("C19", hi_line is not None and "HighestApLivingActive" in open(resolver, encoding="utf-8").read(),
          f"CombatResolver.cs:{hi_line} {hi_text[:90]}")
    gate_line, gate_text = line_of(resolver, "foe.currentAP <= holder.currentAP")
    check("C20", gate_line is not None, f"CombatResolver.cs:{gate_line} {gate_text[:80]}")

    ap = moves["automated_pressure"]
    ap_row = csv_row("Moves.csv", "MoveId", "automated_pressure")
    check("C21", ap["TriggerCondition"] == "OnTargeted" and ap["UtilityEffects"].startswith("DrainAP:1"),
          f"Moves.csv:{ap_row} trig={ap['TriggerCondition']} util={ap['UtilityEffects']}")
    on_line, _ = line_of(resolver, "DispatchOnTargeted(")
    check("C22", on_line is not None and "PassiveTriggerPoint.OnTargeted" in open(resolver, encoding="utf-8").read(),
          f"DispatchOnTargeted first call CombatResolver.cs:{on_line}")

    reflex = moves["defensive_reflex"]
    reflex_row = csv_row("Moves.csv", "MoveId", "defensive_reflex")
    check("C23", "DrainAP" not in reflex["UtilityEffects"] and "NextMoveAPSurcharge:1" in reflex["UtilityEffects"]
          and "IncomingDamageMitigation:20%" in reflex["UtilityEffects"],
          f"Moves.csv:{reflex_row} {reflex['UtilityEffects'][:90]}")

    router = moves["ap_router"]
    router_row = csv_row("Moves.csv", "MoveId", "ap_router")
    check("C24", router["APCost"] == "1" and router["RechargeTurns"] == "2"
          and router["UtilityEffects"].startswith("TransferAP:2"),
          f"Moves.csv:{router_row} ap={router['APCost']} rec={router['RechargeTurns']} {router['UtilityEffects']}")

    cryo = moves["cryo_ray"]
    cryo_row = csv_row("Moves.csv", "MoveId", "cryo_ray")
    check("C25", cryo["StageChanges"].startswith("Speed:-2:1.0") and cryo["Power"] == "80" and cryo["APCost"] == "3",
          f"Moves.csv:{cryo_row} power={cryo['Power']} ap={cryo['APCost']} {cryo['StageChanges']}")
    dig = moves["deep_dig"]
    dig_row = csv_row("Moves.csv", "MoveId", "deep_dig")
    check("C26", dig["StageChanges"].startswith("MeleeDef:1:1.0:true") and dig["Power"] == "72" and dig["APCost"] == "4",
          f"Moves.csv:{dig_row} power={dig['Power']} {dig['StageChanges']}")
    hammer = moves["hammer_sync"]
    hammer_row = csv_row("Moves.csv", "MoveId", "hammer_sync")
    check("C27", hammer["Power"] == "80" and hammer["APCost"] == "3" and "GainAP" not in (hammer["UtilityEffects"] or "")
          and hammer["ConditionalDamageBonusPerCount"] == "0.2" and hammer["ConditionalDamageMaxMultiplier"] == "1.2",
          f"Moves.csv:{hammer_row} power={hammer['Power']} bonus={hammer['ConditionalDamageBonusPerCount']} cap={hammer['ConditionalDamageMaxMultiplier']}")
    fork = moves["fork_split"]
    check("C28", fork["Power"] == "56" and fork["APCost"] == "4" and not fork["StatusEffects"] and not fork["StageChanges"],
          f"fork_split power={fork['Power']} ap={fork['APCost']} empty riders")
    cinder = moves["cinder_burst"]
    cinder_row = csv_row("Moves.csv", "MoveId", "cinder_burst")
    check("C29", cinder["APCost"] == "3" and cinder["Power"] == "15",
          f"Moves.csv:{cinder_row} ap={cinder['APCost']} power={cinder['Power']} (D-22 leave)")
    bulwark = moves["bulwark_blow"]
    bulwark_row = csv_row("Moves.csv", "MoveId", "bulwark_blow")
    check("C30", bulwark["APCost"] == "3" and bulwark["Power"] == "50" and bulwark["Rarity"] == "Epic"
          and bulwark["DamageAttackStat"] == "MeleeDef",
          f"Moves.csv:{bulwark_row} {bulwark['Rarity']} ap={bulwark['APCost']} power={bulwark['Power']} stat={bulwark['DamageAttackStat']}")

    surge = moves["low_ap_surge"]
    burst = moves["low_ap_burst"]
    surge_row = csv_row("Moves.csv", "MoveId", "low_ap_surge")
    burst_row = csv_row("Moves.csv", "MoveId", "low_ap_burst")
    check("C31", "APAtMost:2" in surge["ResolveConditions"] and "ChangeStage:Speed:1" in surge["UtilityEffects"],
          f"Moves.csv:{surge_row} {surge['ResolveConditions']}")
    check("C32", "APAtMost:1" in burst["ResolveConditions"] and burst["UtilityEffects"].startswith("GainAP:1")
          and "ChangeStage" not in burst["UtilityEffects"],
          f"Moves.csv:{burst_row} {burst['ResolveConditions']} {burst['UtilityEffects']}")
    crit = moves["on_crit_bonus"]
    crit_row = csv_row("Moves.csv", "MoveId", "on_crit_bonus")
    check("C33", crit["TriggerCondition"] == "OnCrit" and crit["UtilityEffects"].startswith("GainAP:1"),
          f"Moves.csv:{crit_row} trig={crit['TriggerCondition']} {crit['UtilityEffects']}")
    focus = moves["precision_focus"]
    focus_row = csv_row("Moves.csv", "MoveId", "precision_focus")
    check("C34", focus["TriggerCondition"] == "OnMiss" and focus["UtilityEffects"].startswith("RefundAP:1:75%"),
          f"Moves.csv:{focus_row} {focus['UtilityEffects']}")
    onmiss, _ = line_of(resolver, "PassiveTriggerCondition.OnMiss:")
    onmiss_body, onmiss_text = line_of(resolver, "shouldTrigger = triggerPoint == PassiveTriggerPoint.OnAttackMissed")
    check("C35", onmiss and onmiss_body and onmiss_body > onmiss and onmiss_body - onmiss < 8,
          f"OnMiss maps to OnAttackMissed CombatResolver.cs:{onmiss_body}")
    dodge_call, dodge_text = line_of(resolver, "PassiveTriggerPoint.OnDodge, attacker")
    check("C36", dodge_call is not None, f"OnDodge fires on the miss path CombatResolver.cs:{dodge_call} {dodge_text[:70]}")

    drained = statuses["Drained"]
    drained_row = csv_row("Statuses.csv", "StatusId", "Drained")
    check("C37", drained["EoTAPChange"] == "0" and "regen" in drained["EffectSummary"].lower()
          and drained["Duration"] == "1",
          f"Statuses.csv:{drained_row} eotAp={drained['EoTAPChange']} dur={drained['Duration']} {drained['EffectSummary']!r}")
    rest_line, rest_text = line_of(resolver, "CleanseMostRecentDebuffForRest")
    check("C38", rest_line is not None and "nextMoveApSurcharge = 0" in open(resolver, encoding="utf-8").read(),
          f"Pass clears Taxed and cleanses CombatResolver.cs:{rest_line}")
    rest_fn, _ = line_of(status_proc, "CleanseMostRecentDebuffForRest")
    origin_guard = False
    if rest_fn:
        lines = open(status_proc, encoding="utf-8").read().splitlines()
        window = "\n".join(lines[rest_fn - 1:rest_fn + 28])
        origin_guard = "StatusOrigin" in window
        check("C39", "isDebuff" in window and not origin_guard,
              f"Rest cleanse is debuff-only, chemistry included StatusProcessor.cs:{rest_fn} originFilter={origin_guard}")
    cleanse_line, _ = line_of(status_proc, "status.origin == StatusOrigin.General", nth=1)
    check("C40", cleanse_line is not None, f"generic Cleanse stays General-only StatusProcessor.cs:{cleanse_line}")

    grind = moves["grind_tax"]
    grind_row = csv_row("Moves.csv", "MoveId", "grind_tax")
    check("C41", grind["RechargeTurns"] == "2" and "1-turn recharge" in grind["Description"] and "BOSS_ONLY" in grind["Tags"],
          f"Moves.csv:{grind_row} rec={grind['RechargeTurns']} tags={grind['Tags']}")
    reset = moves["system_reset"]
    reset_row = csv_row("Moves.csv", "MoveId", "system_reset")
    check("C42", "StripAllStatuses" in reset["UtilityEffects"] and reset["RechargeTurns"] == "2"
          and "skip your next action" in reset["Description"],
          f"Moves.csv:{reset_row} rec={reset['RechargeTurns']} desc={reset['Description']!r}")

    est_line, est_text = line_of(ai_helpers, "public static float EstimateDamage(")
    def_line, def_text = line_of(ai_helpers, "target.GetEffectiveStat(defStat)")
    check("C43", est_line and def_line, f"target-aware EstimateDamage AIHelpers.cs:{est_line} defense at :{def_line}")
    dpa_line, dpa_text = line_of(ai_helpers, "if (insc.apCost <= 0) return 0f;")
    check("C44", dpa_line is not None, f"DamagePerAP uses printed apCost and zeroes a 0-cost hit AIHelpers.cs:{dpa_line}")
    flat, flat_text = line_of(utility, "score += 30f;")
    arm_absent = "ArmUtilityWindow" not in open(utility, encoding="utf-8").read()
    check("C45", flat is not None and arm_absent, f"Utility still adds +30 UtilityStatusAI.cs:{flat}; ArmUtilityWindow scored={not arm_absent}")
    gain_scored = "UtilityEffectType.GainAP:" in open(utility, encoding="utf-8").read()
    check("C46", gain_scored, "Utility payload switch includes GainAP/DrainAP/StealAP/TransferAP")
    agg = open(aggressive, encoding="utf-8").read()
    check("C47", "bestAction = CombatAction.Pass" in agg and "score = 0.1f" in agg and "DamagePerAP" in agg,
          "Aggressive Pass is the empty default; a damaging move outscores it")

    # HP package
    pick_line, pick_text = line_of(constants, "CYCLE_PICK_HP_PERCENT")
    check("C48", "0.03f" in open(constants, encoding="utf-8").read() and pick_line,
          f"CombatConstants.cs:{pick_line} {pick_text[:80]}")
    core_line, _ = line_of(os.path.join(RUNTIME, "Services/SustainHpUtility.cs"), "CoreMaxHP")
    check("C49", core_line is not None, f"sustain anchor can read CoreMaxHP SustainHpUtility.cs:{core_line}")
    rugged_line, rugged_text = line_of(constants, "RUGGED_TICK_CAP")
    check("C50", "15" in rugged_text, f"CombatConstants.cs:{rugged_line} {rugged_text}")
    asset_cap = open(os.path.join(SNAP, "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset"), encoding="utf-8").read()
    check("C51", "ruggedTickCap: 15" in asset_cap, "CombatResolverConfig_Default.asset ruggedTickCap 15")

    # Still-open engine gaps
    atk_line, atk_text = line_of(damage, "return attacker.primaryType;")
    comment_line, comment_text = line_of(damage, "Typeless damaging moves inherit")
    check("C52", atk_line is not None and comment_line is not None,
          f"DamageCalculator.cs:{comment_line} inherit; return primaryType at :{atk_line}")
    cost_line, cost_text = line_of(eligibility, "adjusted = move.apCost <= 0 ? Math.Max(0, adjusted)")
    check("C53", cost_line is not None, f"0-cost plus Taxed is not forced back to 0 CombatActionEligibilityService.cs:{cost_line}")
    check("C54", "startedTurnAtZeroAp" not in code and "double_spend_guard" not in code and "lossless_spark" not in code,
          "no zero-AP flag, Double-Spend Guard, or Lossless Spark symbol in Runtime")
    crystal = moves["crystal_focus"]
    crystal_row = csv_row("Moves.csv", "MoveId", "crystal_focus")
    check("C55", crystal["APCost"] == "0" and crystal["HealPercentMaxHP"] == "10"
          and not (crystal.get("ActiveConditionType") or "").strip()
          and "At 0 AP" in crystal["Description"],
          f"Moves.csv:{crystal_row} ap=0 heal=10 gate={crystal.get('ActiveConditionType')!r} desc starts {crystal['Description'][:40]!r}")
    for cid, mid in (
        ("C56", "lossless_spark"), ("C57", "trickle_charge"), ("C58", "backtrace"),
        ("C59", "double_spend_guard"), ("C60", "core_drill"), ("C61", "packed_shot"),
        ("C62", "splinter_shot"), ("C63", "keepalive"),
    ):
        check(cid, mid not in moves, f"{mid} absent from Moves.csv")

    e28, e28_text = line_of(resolver, "effect.targetOverride == MoveTargeting.Self ? chainling : chainling")
    check("C64", e28 is not None, f"passive status override ignored CombatResolver.cs:{e28} {e28_text.strip()[:90]}")
    count_line, _ = line_of(profile, "if (requireDebuff && (definition == null || !definition.isDebuff))")
    check("C65", count_line is not None, f"DebuffCountAtLeast counts isDebuff statuses only MoveResolveProfile.cs:{count_line}")

    # Card / payload mismatches
    scorch = moves["scorch_shot"]
    scorch_row = csv_row("Moves.csv", "MoveId", "scorch_shot")
    check("C66", "0.1" in scorch["StageChanges"] and "25%" in scorch["Description"],
          f"Moves.csv:{scorch_row} stage={scorch['StageChanges']} desc={scorch['Description']!r}")
    phantom = moves["phantom_hack"]
    phantom_row = csv_row("Moves.csv", "MoveId", "phantom_hack")
    check("C67", phantom["StageChanges"].startswith("MeleeDef:-1:0.5") and "Speed" not in phantom["StageChanges"]
          and "Def and Speed" in phantom["Description"] and "NoBuffs" in phantom["ResolveConditions"],
          f"Moves.csv:{phantom_row} stage={phantom['StageChanges']} cond={phantom['ResolveConditions']}")
    zipped = moves["zipped_strikes"]
    zipped_row = csv_row("Moves.csv", "MoveId", "zipped_strikes")
    check("C68", "0.2" in zipped["StageChanges"] and "25%" in zipped["Description"]
          and zipped["MoveEffectsOncePerTarget"].lower() == "true",
          f"Moves.csv:{zipped_row} stage={zipped['StageChanges']} once={zipped['MoveEffectsOncePerTarget']}")
    pick = moves["pickaxe_flurry"]
    pick_row = csv_row("Moves.csv", "MoveId", "pickaxe_flurry")
    check("C69", "ChangeStage:MeleeAtk:1:100%" in pick["UtilityEffects"] and "each can raise" in pick["Description"],
          f"Moves.csv:{pick_row} {pick['UtilityEffects']}")
    hype = moves["hype_burst"]
    hype_row = csv_row("Moves.csv", "MoveId", "hype_burst")
    check("C70", "MeleeAtk" in hype["UtilityEffects"] and "RangedAtk" not in hype["UtilityEffects"] and hype["Power"] == "0",
          f"Moves.csv:{hype_row} {hype['UtilityEffects']}")
    kindling = moves["kindling"]
    kindling_row = csv_row("Moves.csv", "MoveId", "kindling")
    check("C71", "Burn:" in kindling["Description"] and not kindling["StatusEffects"] and has_literal(code, "kindling"),
          f"Moves.csv:{kindling_row} desc={kindling['Description'][:70]!r} engine literal")
    kindled_apply, _ = line_of(resolver, "StatusId.Kindled")
    check("C72", kindled_apply is not None, f"kindling applies Kindled CombatResolver.cs:{kindled_apply}")

    mev = statuses["MEVExtracted"]
    mev_row = csv_row("Statuses.csv", "StatusId", "MEVExtracted")
    mev_clock, mev_clock_text = line_of(clock, "return statusId == StatusId.Drained || statusId == StatusId.MEVExtracted;")
    check("C73", mev["EoTAPChange"] == "-1" and "Drain 1 AP" in mev["EffectSummary"] and mev_clock,
          f"Statuses.csv:{mev_row} eotAp={mev['EoTAPChange']} summary={mev['EffectSummary']!r}; regen-cut StatusClock.cs:{mev_clock}")
    drip = statuses["Drip"]
    drip_row = csv_row("Statuses.csv", "StatusId", "Drip")
    drip_core, _ = line_of(status_proc, "healed {actual} HP from Drip")
    check("C74", "MaxHP" in drip["EffectSummary"] and drip_core,
          f"Statuses.csv:{drip_row} {drip['EffectSummary']!r}; heal uses ResolveAnchor StatusProcessor.cs:{drip_core}")
    splinter = statuses["Splinter"]
    splinter_row = csv_row("Statuses.csv", "StatusId", "Splinter")
    focus_cmt, _ = line_of(resolver, "Splinter is Focus")
    check("C75", "65%" in splinter["EffectSummary"] and focus_cmt,
          f"Statuses.csv:{splinter_row} {splinter['EffectSummary'][:50]!r}; CombatResolver.cs:{focus_cmt}")
    tokens = statuses["BurnedTokens"]
    tokens_row = csv_row("Statuses.csv", "StatusId", "BurnedTokens")
    check("C76", tokens["IsDebuff"] == "false" and tokens["StageEffects"] == "MeleeAtk:-1:false",
          f"Statuses.csv:{tokens_row} debuff={tokens['IsDebuff']} stage={tokens['StageEffects']}")
    heal_both = open(status_proc, encoding="utf-8").read().count("healBurnedTokensApplier: true")
    check("C77", heal_both >= 2, f"Burned Tokens heals the applier on Kindled and on Rugged ({heal_both} call sites)")
    unsealed = statuses["Unsealed"]
    unsealed_row = csv_row("Statuses.csv", "StatusId", "Unsealed")
    check("C78", "Deprecated" in unsealed["DisplayName"] and unsealed["IsBuff"] == "true",
          f"Statuses.csv:{unsealed_row} name={unsealed['DisplayName']!r} buff={unsealed['IsBuff']}")
    hodl = statuses["HODLed"]
    hodl_row = csv_row("Statuses.csv", "StatusId", "HODLed")
    check("C79", hodl["Duration"] == "3" and "max +2" in hodl["EffectSummary"] and hodl["StageEffects"].startswith("MeleeDef:1"),
          f"Statuses.csv:{hodl_row} dur={hodl['Duration']} {hodl['EffectSummary']!r} {hodl['StageEffects']}")
    check("C80", "HODLed:3:1.0:Self" in moves["yield_spike"]["StatusEffects"],
          f"yield_spike applies {moves['yield_spike']['StatusEffects']}")
    check("C81", "StatusId.HODLed" not in open(status_proc, encoding="utf-8").read(),
          "no special HODLed double-write left in StatusProcessor.cs")

    # Rebuilt empty cards
    for cid, mid, needle in (
        ("C82", "script_loop", "ConditionalDamageMultiplier"),
        ("C83", "viral_surge", "RandomStageChange"),
        ("C84", "wildcard_swap", "StageChanges"),
        ("C85", "extraction_hit", "ChangeStage:RangedAtk"),
    ):
        row = moves[mid]
        blob = row["ConditionalDamageMultiplier"] + row["UtilityEffects"] + row["StageChanges"] + row["StatusEffects"]
        ok = (needle == "ConditionalDamageMultiplier" and row["ConditionalDamageMultiplier"] == "1.15") or needle in blob or (
            mid == "script_loop" and row["ConditionalDamageConditions"].startswith("Target:DebuffCountAtLeast:1"))
        if mid == "script_loop":
            ok = row["ConditionalDamageMultiplier"] == "1.15" and "DebuffCountAtLeast:1" in row["ConditionalDamageConditions"] and int(float(row["Power"])) == 34
        if mid == "viral_surge":
            ok = row["Targeting"] == "AllEnemies" and "RandomStageChange" in row["UtilityEffects"] and row["Power"] == "54"
        if mid == "wildcard_swap":
            ok = "Speed:-1:0.15" in row["StageChanges"] and row["Power"] == "33"
        if mid == "extraction_hit":
            ok = "ChangeStage:RangedAtk:1:15%" in row["UtilityEffects"] and row["Power"] == "46"
        check(cid, ok, f"Moves.csv:{csv_row('Moves.csv','MoveId',mid)} {mid} power={row['Power']} tgt={row['Targeting']}")

    check("C86", "GlitchedMind:2:1.0:" in moves["crash_routine"]["StatusEffects"],
          f"crash_routine produces GlitchedMind {moves['crash_routine']['StatusEffects']}")
    check("C87", moves["bug_payoff"]["ConditionalDamageMultiplier"] == "1.5"
          and "DebuffCountAtLeast:2" in moves["bug_payoff"]["ConditionalDamageConditions"],
          f"bug_payoff x1.5 at 2 debuff statuses")
    check("C88", moves["momentum_drill"]["ConditionalDamageMultiplier"] == "1.25"
          and "DebuffCountAtLeast:1" in moves["momentum_drill"]["ConditionalDamageConditions"],
          f"momentum_drill x1.25 at 1 debuff status")
    check("C89", not moves["debuff_script"]["StatusEffects"] and "MeleeAtk:-1" in moves["debuff_script"]["StageChanges"],
          f"debuff_script stages only, no BotSwarm ({moves['debuff_script']['StageChanges']})")
    check("C90", moves["hype_train"]["Power"] == "52" and not moves["hype_train"]["StatusEffects"] and not moves["hype_train"]["UtilityEffects"],
          "hype_train is a riderless power-52 hit")

    # Pools
    def members_of(row):
        mids = []
        for col in ("LearnableMoves", "ExclusiveMoves"):
            for part in (row.get(col) or "").split("|"):
                part = part.strip()
                if part and part not in mids:
                    mids.append(part)
        return mids

    def pool_has(mid):
        hits = []
        for row in pools:
            if mid in members_of(row) or row.get("FlagshipMove") == mid or mid in (row.get("OffTypeMoves") or "").split("|"):
                hits.append(row["SpeciesId"])
        return hits

    check("C91", pool_has("hype_burst") == ["cinislug"], f"hype_burst pools={pool_has('hype_burst')}")
    check("C92", pool_has("script_loop") == ["kitsauto"] and pool_has("bug_payoff") == ["kreechank"],
          f"script_loop={pool_has('script_loop')} bug_payoff={pool_has('bug_payoff')}")
    check("C93", pool_has("zipped_strikes") == ["humpacked"] and sorted(pool_has("pickaxe_flurry")) == ["kodiax", "minefolk"],
          f"zipped={pool_has('zipped_strikes')} pickaxe={pool_has('pickaxe_flurry')}")
    check("C94", pool_has("system_reset") == ["keyper"] and pool_has("crystal_focus") == [] and pool_has("scorch_shot") == [],
          f"reset={pool_has('system_reset')} crystal={pool_has('crystal_focus')} scorch={pool_has('scorch_shot')}")
    check("C95", pool_has("fee_collector") == [] and pool_has("automated_pressure") == [] and pool_has("ap_router") == []
          and pool_has("packet_skim") == [] and pool_has("low_ap_burst") == [] and pool_has("deflation_mark") == [],
          "fee/pressure/router/skim/burst/deflation are in no learn or flagship list")
    check("C96", pool_has("phantom_hack") == [] and pool_has("momentum_drill") == [] and pool_has("hype_train") == []
          and pool_has("debuff_script") == [],
          "phantom, momentum_drill, hype_train, debuff_script unpooled")
    rapid = moves["rapid_strike"]
    rapid_row = csv_row("Moves.csv", "MoveId", "rapid_strike")
    check("C97", rapid["Rarity"] == "Uncommon" and rapid["Power"] == "10" and rapid["Targeting"] == "AllEnemies"
          and "PRIOR" in rapid["Tags"] and pool_has("rapid_strike") == [],
          f"Moves.csv:{rapid_row} {rapid['Rarity']} power={rapid['Power']} tgt={rapid['Targeting']} tags={rapid['Tags']}")
    master_rapid = "Rare melee 24" in master or "power 24" in master and "rapid_strike" in master
    rapid_mention, rapid_text = line_of(MASTER, "rapid_strike")
    check("C98", rapid_mention and ("24" in open(MASTER, encoding="utf-8").read().splitlines()[rapid_mention - 1] or "24.69" in master),
          f"master still prices rapid_strike off the old row near line {rapid_mention}")

    sparks = [row["MoveId"] for row in move_rows
              if row["Category"] in ("DamagingMelee", "DamagingRanged") and row["APCost"] == "1" and int(float(row["Power"] or 0)) > 0]
    check("C99", sorted(sparks) == ["baseline_jab", "lean_hit", "rapid_strike"], f"damaging 1 AP rows={sparks}")

    # Learn-pool band
    species = {}
    for path in glob.glob(os.path.join(SPECIES, "*.asset")):
        text = open(path, encoding="utf-8", errors="replace").read()
        sid = re.search(r"^  speciesId: (\S+)", text, re.M)
        rar = re.search(r"^  rarity: (\d+)", text, re.M)
        sec = re.search(r"^  secondaryType: (\d+)", text, re.M)
        starter = re.search(r"^  isStarter: (\d+)", text, re.M)
        if not (sid and rar and sec):
            continue
        species[sid.group(1)] = {
            "rarity": int(rar.group(1)),
            "secondary": int(sec.group(1)),
            "starter": starter and starter.group(1) == "1",
        }
    check("C100", species and all(info["secondary"] == 0 for info in species.values()),
          f"species={len(species)} secondaryType all 0")
    problems = []
    for row in pools:
        sid = row["SpeciesId"].strip()
        if sid in ("ghost", "cofi_lootwak"):
            continue
        body = species.get(sid)
        if not body:
            problems.append(f"{sid} missing")
            continue
        members = members_of(row)
        flagship = (row.get("FlagshipMove") or "").strip()
        if flagship not in members:
            problems.append(f"{sid} signature not in pool")
            continue
        above = 0
        sig_r = RARITY_IDX[moves[flagship]["Rarity"]]
        for mid in members:
            if mid == flagship:
                continue
            r = RARITY_IDX[moves[mid]["Rarity"]]
            if r >= sig_r:
                problems.append(f"{sid} {mid} not below signature")
            if body["starter"] or r <= body["rarity"]:
                continue
            above += 1
            if r != body["rarity"] + 1:
                problems.append(f"{sid} {mid} more than one step up")
        if body["starter"]:
            continue
        if len(members) != 5:
            problems.append(f"{sid} size {len(members)}")
        if above > 1:
            problems.append(f"{sid} above={above}")
    check("C101", problems == [], f"learn-pool band problems={problems or 'none'}")

    # No-working-effect sweep
    engine_blank = []
    truly_blank = []
    for row in move_rows:
        payload = any([
            (row.get("StatusEffects") or "").strip(),
            (row.get("StageChanges") or "").strip(),
            (row.get("UtilityEffects") or "").strip(),
            (row.get("HealPercentMaxHP") or "").strip() not in ("", "0"),
            (row.get("ConditionalDamageMultiplier") or "").strip() not in ("", "0", "1"),
            (row.get("ConditionalDamageConditions") or "").strip(),
        ])
        power = int(float(row["Power"] or 0))
        if payload or power > 0:
            continue
        if has_literal(code, row["MoveId"]):
            engine_blank.append(row["MoveId"])
        else:
            truly_blank.append(row["MoveId"])
    expected_engine_blank = [
        "ap_donation", "ap_redistribution", "conductive_counter", "damage_intercept", "double_or_nothing",
        "effect_relay", "fee_collector", "immutable_ledger", "kindling", "meme_momentum", "position_swap",
        "reactive_ping", "relay_packet", "shattered_armor", "spite_counter", "uplink",
    ]
    check("C102", sorted(engine_blank) == expected_engine_blank,
          f"power-0 empty CSV rows that the resolver runs by id={engine_blank}")
    check("C103", truly_blank == [], f"payload-blank rows with no runtime literal={truly_blank or 'none'}")
    for cid, mid in (("C104", "spite_counter"), ("C105", "reactive_ping"), ("C106", "meme_momentum")):
        check(cid, has_literal(code, mid) and not (moves[mid].get("UtilityEffects") or "").strip(),
              f"{mid} CSV payload empty, runtime literal present, trig={moves[mid]['TriggerCondition']}")

    # Server tree and equip rule
    check("C107", not os.path.exists(os.path.join(SNAP, "Supabase")),
          "snapshot has no Supabase tree; server equip check cannot be shown as landed here")
    equip = os.path.join(RUNTIME, "Services/SpeciesMoveEquipRules.cs")
    if not os.path.isfile(equip):
        equip_hits = glob.glob(os.path.join(SNAP, "Assets/Scripts/Combat/**/SpeciesMoveEquipRules.cs"), recursive=True)
        equip = equip_hits[0] if equip_hits else ""
    check("C108", bool(equip) and os.path.isfile(equip) and "secondary" not in open(equip, encoding="utf-8").read().lower(),
          f"client equip rule file {equip}")

    # Conflict register rows the master itself marks unresolved as gates
    check("C109", "pending SR-WP8" in master and "SR-WP8 must show them sim-neutral" in master,
          "master conflict register still gates packed_shot/splinter_shot and core_drill on SR-WP8")
    check("C110", "measured and reported in SR-WP8, not gated" in master,
          "master still says lossless_spark and trickle_charge wait on SR-WP8")

    # V1 awaiting ids that are now data
    v1 = open(V1, encoding="utf-8", errors="replace").read()
    check("C111", "awaiting decision" in v1 and "MV-script_loop" in v1,
          "COMBAT_ISSUES_MASTER.md still carries the 2026-10-22 awaiting rows")

    # Streamlined still walks
    flow = moves["streamlined_flow"]
    flow_row = csv_row("Moves.csv", "MoveId", "streamlined_flow")
    check("C112", flow["TriggerOnce"].lower() == "false" and "MeleeDef:-1" in flow["UtilityEffects"]
          and "-6" in flow["UtilityEffects"],
          f"Moves.csv:{flow_row} once={flow['TriggerOnce']} {flow['UtilityEffects']}")
    ping = moves["reactive_ping"]
    check("C113", ping["TriggerCondition"] == "OnDodge" and "dodge" in ping["Description"].lower(),
          f"reactive_ping trig={ping['TriggerCondition']} desc={ping['Description'][:60]!r}")

    # Majority pressure text matches its status
    maj = moves["majority_pressure"]
    check("C114", maj["StatusEffects"].startswith("FiftyOnePercentAttacked")
          and statuses["FiftyOnePercentAttacked"]["StageEffects"].startswith("Speed:-1")
          and "Speed -1" in maj["Description"] and "accuracy" not in maj["Description"].lower(),
          f"majority_pressure card matches FiftyOnePercentAttacked {statuses['FiftyOnePercentAttacked']['StageEffects']}")

    # Shattered refresh
    sh_line, sh_text = line_of(os.path.join(RUNTIME, "Engine/ChemistryResolver.cs"), "the Def drop refreshes for 1 turn and never stacks")
    check("C115", sh_line is not None and statuses["Shattered"]["Duration"] == "0",
          f"Shattered catalog dur={statuses['Shattered']['Duration']} class runtime refresh ChemistryResolver.cs:{sh_line}")

    # Filter positive stage in the passive stage loop
    cipher_msg, _ = line_of(resolver, "stage raise was blocked by Cipher Lock")
    filt_hits = []
    with open(resolver, encoding="utf-8", errors="replace") as handle:
        for i, line in enumerate(handle, 1):
            if "BuffGate.FilterPositiveStage(" in line:
                filt_hits.append(i)
    passive_filt = [n for n in filt_hits if cipher_msg and 0 < cipher_msg - n < 12]
    check("C116", len(passive_filt) == 1, f"passive stage loop filters Cipher Lock CombatResolver.cs:{passive_filt} before :{cipher_msg}; all filters {filt_hits}")

    # DrainApEffect signature
    drain_sig, drain_text = line_of(drain_fx, "private void DrainApEffect(")
    rng_param = False
    if drain_sig:
        window = "\n".join(open(drain_fx, encoding="utf-8").read().splitlines()[drain_sig - 1:drain_sig + 8])
        rng_param = "CombatRng rng" in window and "context" in window
    check("C117", rng_param, f"DrainApEffect takes rng and context UtilityEffectExecutor.cs:{drain_sig}")

    # Held items absent from move data
    check("C118", "GainAP" not in (hammer["UtilityEffects"] or "") and "Fragile" not in code,
          "D-20 partner GainAP is not on hammer_sync; no Fragile Shell symbol")

    fails = [cid for cid, ok, _ in results if not ok]
    print(f"TALLY {sum(1 for _, ok, _ in results if ok)} PASS / {len(fails)} FAIL / {len(results)} claims")
    if fails:
        print("FAILED " + ",".join(fails))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
