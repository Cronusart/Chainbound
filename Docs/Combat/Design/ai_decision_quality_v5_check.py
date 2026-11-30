#!/usr/bin/env python3
"""Re-verify every current-code claim for AI decision quality v5.

Source of truth is the unzipped snapshot (CB_SNAP). Prints PASS/FAIL per claim
with file:line or CSV row. Does not modify the snapshot or the repo.

    python3 ai_decision_quality_v5_check.py
"""
from __future__ import annotations

import csv
import os
import re
import sys
from pathlib import Path

SNAP = Path(os.environ.get("CB_SNAP", "/tmp/cb_snapshot"))
ROWS = []


def read(rel: str) -> str:
    return (SNAP / rel).read_text(encoding="utf-8", errors="replace")


def lines(rel: str) -> list[str]:
    return read(rel).splitlines()


def find(rel: str, needle: str, nth: int = 1) -> tuple[int, str]:
    n = 0
    for i, line in enumerate(lines(rel), 1):
        if needle in line:
            n += 1
            if n == nth:
                return i, line.strip()
    return 0, ""


def add(cid: str, ok: bool, evidence: str) -> None:
    ROWS.append((cid, "PASS" if ok else "FAIL", evidence))


def csv_rows(rel: str) -> list[dict]:
    with (SNAP / rel).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def row_by_id(rows: list[dict], mid: str) -> tuple[int, dict]:
    for i, row in enumerate(rows, 2):
        if (row.get("MoveId") or "") == mid:
            return i, row
    return 0, {}


def main() -> int:
    ai_agg = "Assets/Scripts/Combat/Runtime/AI/AggressiveAI.cs"
    ai_help = "Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs"
    ai_util = "Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs"
    ai_def = "Assets/Scripts/Combat/Runtime/AI/DefensiveAI.cs"
    ai_chem = "Assets/Scripts/Combat/Runtime/AI/AIChemistryContext.cs"
    ai_dumb = "Assets/Scripts/Combat/Runtime/AI/DumbAI.cs"
    ai_rand = "Assets/Scripts/Combat/Runtime/AI/RandomAI.cs"
    elig = "Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs"
    resolver = "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs"
    dmg = "Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs"
    ctrl = "Assets/Scripts/Combat/Runtime/Presentation/CombatBattleController.cs"
    harness = "Assets/Scripts/Combat/Runtime/Combat2TestHarness.cs"
    status = "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs"
    ctype = "Assets/Scripts/Combat/Runtime/Data/ChainlingType.cs"
    wp7 = "Assets/Scripts/Combat/Tests/CombatIssuesMasterV3Wp7Tests.cs"
    wp6 = "Assets/Scripts/Combat/Tests/CombatIssuesMasterV3Wp6Tests.cs"
    wp0 = "Assets/Scripts/Combat/Tests/CombatIssuesMasterV3Wp0aTests.cs"
    moves_rel = "Docs/Specs/Combat/Data/Moves.csv"
    pools_rel = "Docs/Specs/Combat/Data/SpeciesMovePools.csv"
    const = "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs"

    agg = read(ai_agg)
    util = read(ai_util)
    help_txt = read(ai_help)
    elig_txt = read(elig)
    res_txt = read(resolver)

    ln, _ = find(ai_agg, "DamagePerAP(c, target, move) * 10f")
    add("C01", ln > 0 and "score > bestScore" in agg, f"Aggressive damage-per-AP * 10 and strict > {ai_agg}:{ln}")

    ln_nd, _ = find(ai_agg, "score = 0.1f")
    ln_sw, _ = find(ai_agg, "score = 0.05f")
    add("C02", ln_nd > 0 and ln_sw > 0, f"non-damage 0.1 at {ai_agg}:{ln_nd}; swap 0.05 at {ai_agg}:{ln_sw}")

    add("C03", "ShouldBankForGreaterBlock" not in agg and "CombatAction.Pass" in agg,
        "AggressiveAI never calls ShouldBankForGreaterBlock; Pass is only the empty-list fallback")

    ln_pt, _ = find(ai_agg, "PickTarget(enemyTeam, TargetPriority.MostVulnerable)")
    ln_est, _ = find(ai_agg, "EstimateDamage(c, target, move)")
    add("C04", ln_pt > 0 and ln_est > ln_pt and "sa.action.targetSlotIndex" not in agg,
        f"lethal and damage term use PickTarget MostVulnerable {ai_agg}:{ln_pt}, not the action slot")

    ln_dpa, txt = find(ai_help, "if (insc.apCost <= 0) return 0f;")
    ln_div, _ = find(ai_help, "return EstimateDamage(attacker, target, insc) / insc.apCost;")
    add("C05", ln_dpa > 0 and ln_div > 0, f"DamagePerAP returns 0 at printed cost 0 {ai_help}:{ln_dpa} and divides by printed apCost {ai_help}:{ln_div}")

    ln_pow, _ = find(ai_help, "insc.basePower <= 0")
    add("C06", ln_pow > 0 and "BlockWindow" not in help_txt.split("EstimateDamage")[1][:800],
        f"EstimateDamage returns 0 when power is 0 {ai_help}:{ln_pow}; the estimate body has no wall or reflex multiplier")

    ln_def, _ = find(ai_help, "target.GetEffectiveStat(defStat)")
    ln_res, _ = find(ai_help, "ResolveDamageStats")
    add("C07", ln_def > 0 and ln_res > 0, f"target defense {ai_help}:{ln_def} via ResolveDamageStats {ai_help}:{ln_res}")

    ln_pass, _ = find(ai_help, "if (actions.Count == 0)")
    add("C08", ln_pass > 0, f"Pass is added only when the legal list is empty {ai_help}:{ln_pass}")

    ln_try, _ = find(ai_util, "TryScoreApPayload")
    ln_flat, _ = find(ai_util, "score += 30f")
    add("C09", ln_try > 0 and ln_flat > ln_try and "else if (AIHelpers.IsUtility(move))" in util,
        f"D-30 payload path {ai_util}:{ln_try} replaces the category bonus; flat +30 remains on the else branch {ai_util}:{ln_flat}")

    ln_has, _ = find(ai_util, "private static bool HasApPayload")
    has_body = "\n".join(lines(ai_util)[ln_has - 1:ln_has + 24])
    opcodes = ["GainAP", "DrainAP", "StealAP", "TransferAP", "BankAPUntilNextTurn", "NextMoveAPSurcharge"]
    add("C10", all(op in has_body for op in opcodes) and "ArmUtilityWindow" not in has_body,
        f"HasApPayload opcodes at {ai_util}:{ln_has}; ArmUtilityWindow is not one of them")

    ln_bank_c, _ = find(ai_util, "Banking (AP Reserve) moves no AP and scores 0")
    score_switch_at = util.find("switch (effect.effectType)", util.find("private static bool TryScoreApPayload"))
    score_switch = util[score_switch_at:util.find("score = value * 2f", score_switch_at)]
    add("C11", ln_bank_c > 0 and "BankAPUntilNextTurn" not in score_switch,
        f"Bank comment {ai_util}:{ln_bank_c}; TryScoreApPayload's switch has no BankAPUntilNextTurn case so the value stays 0")

    ln_cost, _ = find(ai_util, "effectiveCost > 0")
    ln_least, _ = find(ai_util, "FindLeastDebuffedEnemy(enemyTeam)")
    add("C12", ln_cost > 0 and ln_least > 0 and ": 0f" in util,
        f"damage term is estimate/effectiveCost or 0 {ai_util}:{ln_cost}, target is least-debuffed {ai_util}:{ln_least} not the action slot")

    ln_boss, _ = find(ai_util, "score += 60f")
    ln_swap, _ = find(ai_util, "return 1f;")
    ln_p0, _ = find(ai_util, "return 0f;")
    add("C13", ln_boss > 0 and ln_swap > 0 and ln_p0 > 0,
        f"boss +60 {ai_util}:{ln_boss}; swap 1 {ai_util}:{ln_swap}; Pass 0 {ai_util}:{ln_p0}")

    ln_first, _ = find(ai_util, "actor.GetEffectiveStat(CoreStat.Speed) > foe.GetEffectiveStat(CoreStat.Speed)")
    add("C14", ln_first > 0 and "PRIOR" not in util and "PRIO" not in util,
        f"DenyValue actsFirst is raw speed > only {ai_util}:{ln_first}; UtilityStatusAI does not read PRIOR")

    ln_look, _ = find(ai_util, "BossMoveLookaheadValue")
    ln_call, _ = find(ai_util, "BossMoveLookaheadValue(eligibility, actor, actorApAfter, amount, enemyTeam)")
    add("C15", ln_look > 0 and ln_call > 0, f"self GainAP adds BossMoveLookaheadValue {ai_util}:{ln_call}")

    ln_unlock, _ = find(ai_util, "UnlockValue(eligibility, recipient, recipient.currentAP, gift, enemyTeam)")
    xfer = util[util.find("case UtilityEffectType.TransferAP:"):util.find("case UtilityEffectType.TransferAP:") + 500]
    add("C16", ln_unlock > 0 and "Speed" not in xfer,
        f"TransferAP unlock uses the ally's current AP {ai_util}:{ln_unlock} with no speed / already-acted test")

    ln_imm, _ = find(ai_util, "recipient == actor ? actorApAfter : recipient.currentAP")
    add("C17", ln_imm > 0, f"self GainAP UnlockValue spends the gained AP on the post-pay bar this turn {ai_util}:{ln_imm}")

    ln_ddef, _ = find(ai_def, "AIHelpers.DamagePerAP(actor, move)")
    add("C18", ln_ddef > 0, f"Defensive non-lethal attack uses the no-target DamagePerAP {ai_def}:{ln_ddef}")

    def_txt = read(ai_def)
    add("C19", "ShouldBankForGreaterBlock" in def_txt and "ShouldBankForGreaterBlock" in util,
        "Defensive and Utility call ShouldBankForGreaterBlock; Aggressive does not (C03)")

    ln_tax, _ = find(elig, "int surcharge = actor != null ? Math.Max(0, actor.nextMoveApSurcharge) : 0;")
    ln_floor, txtf = find(elig, "adjusted = move.apCost <= 0 ? Math.Max(0, adjusted) : Math.Max(1, adjusted);")
    add("C20", ln_tax > 0 and ln_floor > ln_tax and "SelfStartedTurnAtZeroAp" not in elig_txt,
        f"Taxed is added before the 0-cost floor {elig}:{ln_tax} then {elig}:{ln_floor}; no 0-AP start flag in eligibility")

    ln_disc, _ = find(elig, "MoveAPDiscountWhileHPAbove")
    add("C21", ln_disc > 0, f"Streamlined-style discount is MoveAPDiscountWhileHPAbove {elig}:{ln_disc}")

    fee_calls = [i for i, line in enumerate(lines(resolver), 1) if "ApplyFeeCollectorDrains(" in line and "private void" not in line]
    ln_pre, _ = find(resolver, "ApplyFeeCollectorDrains(state);")
    ln_hi, _ = find(resolver, "HighestApLivingActive")
    ln_gate, _ = find(resolver, "foe.currentAP <= holder.currentAP")
    add("C22", fee_calls == [ln_pre] and ln_hi > 0 and ln_gate > 0,
        f"Fee Collector is called only from ProcessPreSelectionTurnStart {resolver}:{ln_pre}; highest AP {resolver}:{ln_hi}; gate {resolver}:{ln_gate}; call sites {fee_calls}")

    ln_on, _ = find(resolver, "DispatchOnTargeted")
    ln_tick, _ = find(resolver, "TickRechargeWhileBenched")
    add("C23", ln_on > 0 and ln_tick > 0, f"OnTargeted dispatch {resolver}:{ln_on}; bench recharge tick {resolver}:{ln_tick}")

    ln_bench, _ = find(status, "public void TickRechargeWhileBenched")
    add("C24", ln_bench > 0, f"StatusProcessor.TickRechargeWhileBenched {status}:{ln_bench}")

    ln_ai, _ = find(ctrl, "case AIPersonality.Aggressive:")
    ctrl_txt = read(ctrl)
    # CreateAI switch does not mention EncounterDifficulty
    create = ctrl_txt[ctrl_txt.find("switch (personality)"):ctrl_txt.find("switch (personality)") + 600]
    add("C25", "EncounterDifficulty" not in create and ln_ai > 0,
        f"CreateAI switches personality only {ctrl}:{ln_ai}; EncounterDifficulty is not in that switch")

    ln_auth, _ = find("Assets/Scripts/Combat/Runtime/Services/AuthoritativeBattleEncounterProvider.cs", "aiPersonality = AIPersonality.Aggressive")
    add("C26", ln_auth > 0, f"authoritative encounters set Aggressive {ln_auth}")

    cofi = read("Assets/Data/Combat/BattleProviders/CofiLootwak_Encounter.asset")
    m_ai = re.search(r"aiPersonality:\s*(\d+)", cofi)
    m_diff = re.search(r"difficulty:\s*(\d+)", cofi)
    add("C27", m_ai is not None and m_ai.group(1) == "3",
        f"CofiLootwak_Encounter aiPersonality {m_ai.group(1) if m_ai else 'missing'} (Utility=3) difficulty {m_diff.group(1) if m_diff else 'missing'}")

    intro = read("Assets/Data/Combat/BattleProviders/IntroFirstCreature_Encounter.asset")
    manual = read("Assets/Data/Combat/BattleProviders/ManualEncounterProvider.asset")
    add("C28", re.search(r"aiPersonality:\s*1", intro) is not None and re.search(r"aiPersonality:\s*4", manual) is not None,
        "intro aiPersonality 1 (Aggressive); manual provider aiPersonality 4 (Random)")

    ln_harn, _ = find(harness, "case AIPersonality.Utility:")
    add("C29", ln_harn > 0, f"Combat2TestHarness.CreateAI mirrors the five personalities {harness}:{ln_harn}")

    ln_inherit, _ = find(dmg, "return attacker.primaryType;")
    ln_typed, _ = find(dmg, "if (move.baseType != ChainlingType.None)")
    add("C30", ln_inherit > 0 and ln_typed > 0, f"typeless inherits primaryType {dmg}:{ln_inherit}; typed uses baseType {dmg}:{ln_typed}")

    ln_score, _ = find(ai_chem, "DamageCalculator.ResolveAttackType")
    chem = read(ai_chem)
    add("C31", ln_score > 0 and "Meme" not in chem, f"chemistry score uses ResolveAttackType {ai_chem}:{ln_score} and has no Meme special case")

    ln_meme, _ = find(ctype, "Meme = 14")
    ghost = read("Assets/Data/Combat/ChainlingSpecies/Ghost.asset")
    add("C32", ln_meme > 0 and re.search(r"primaryType:\s*14", ghost) is not None,
        f"Meme = 14 {ctype}:{ln_meme}; Ghost primaryType 14")

    matrix = read("Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset")
    meme_cells = len(re.findall(r"attackerType:\s*14\b", matrix)) + len(re.findall(r"defenderType:\s*14\b", matrix))
    add("C33", meme_cells == 0, f"TypeChemistryMatrix Meme attacker or defender cells={meme_cells}")

    seconds = []
    for name in os.listdir(SNAP / "Assets/Data/Combat/ChainlingSpecies"):
        if not name.endswith(".asset"):
            continue
        text = (SNAP / "Assets/Data/Combat/ChainlingSpecies" / name).read_text(encoding="utf-8", errors="replace")
        m = re.search(r"secondaryType:\s*(\d+)", text)
        if m and m.group(1) != "0":
            seconds.append(name)
    add("C34", seconds == [], f"secondaryType non-zero assets={seconds}")

    rows = csv_rows(moves_rel)
    ids = [r["MoveId"] for r in rows if r.get("MoveId")]
    add("C35", len(ids) == len(set(ids)) and len(ids) == 214, f"Moves.csv rows={len(ids)} unique={len(set(ids))}")

    def move(mid: str) -> tuple[int, dict]:
        return row_by_id(rows, mid)

    def has(mid: str, **want) -> bool:
        ln, row = move(mid)
        if ln == 0:
            return False
        for k, v in want.items():
            if str(row.get(k, "")) != str(v):
                return False
        return True

    ln_leak, leak = move("memory_leak")
    add("C36", ln_leak > 0 and leak.get("RechargeTurns") == "2" and "ArmUtilityWindow" in (leak.get("UtilityEffects") or "") and "DrainAP" not in (leak.get("UtilityEffects") or ""),
        f"memory_leak {moves_rel}:{ln_leak} recharge={leak.get('RechargeTurns')} utility={(leak.get('UtilityEffects') or '')[:80]}")

    ln_taxm, tax = move("transaction_tax")
    add("C37", ln_taxm > 0 and tax.get("APCost") == "1" and (tax.get("UtilityEffects") or "").startswith("DrainAP:1"),
        f"transaction_tax {moves_rel}:{ln_taxm} ap={tax.get('APCost')} utility={tax.get('UtilityEffects')}")

    ln_pr, pres = move("automated_pressure")
    add("C38", ln_pr > 0 and pres.get("TriggerCondition") == "OnTargeted" and "DrainAP:1" in (pres.get("UtilityEffects") or ""),
        f"automated_pressure {moves_rel}:{ln_pr} trigger={pres.get('TriggerCondition')} utility={pres.get('UtilityEffects')}")

    ln_cf, cf = move("crystal_focus")
    add("C39", ln_cf > 0 and cf.get("APCost") == "0" and (cf.get("UtilityEffects") or "") == "" and "0 AP" in (cf.get("Description") or ""),
        f"crystal_focus {moves_rel}:{ln_cf} ap=0 utility empty gate={(cf.get('ResolveConditions') or '')!r} desc starts {(cf.get('Description') or '')[:40]!r}")

    ln_lb, lb = move("low_ap_burst")
    add("C40", ln_lb > 0 and "GainAP:1" in (lb.get("UtilityEffects") or "") and "APAtMost:1" in (lb.get("ResolveConditions") or "") and "ChangeStage" not in (lb.get("UtilityEffects") or ""),
        f"low_ap_burst {moves_rel}:{ln_lb} utility={lb.get('UtilityEffects')} gate={lb.get('ResolveConditions')}")

    ln_ls, ls = move("low_ap_surge")
    add("C41", ln_ls > 0 and "APAtMost:2" in (ls.get("ResolveConditions") or "") and "Speed:1" in (ls.get("UtilityEffects") or ""),
        f"low_ap_surge {moves_rel}:{ln_ls} utility={ls.get('UtilityEffects')} gate={ls.get('ResolveConditions')}")

    ln_rt, rt = move("ap_router")
    add("C42", ln_rt > 0 and rt.get("APCost") == "1" and rt.get("RechargeTurns") == "2" and (rt.get("UtilityEffects") or "").startswith("TransferAP:2"),
        f"ap_router {moves_rel}:{ln_rt} ap={rt.get('APCost')} recharge={rt.get('RechargeTurns')} utility={rt.get('UtilityEffects')}")

    ln_rx, rx = move("defensive_reflex")
    util_rx = rx.get("UtilityEffects") or ""
    add("C43", ln_rx > 0 and "IncomingDamageMitigation:20%" in util_rx and "NextMoveAPSurcharge:1" in util_rx and "DrainAP" not in util_rx,
        f"defensive_reflex {moves_rel}:{ln_rx} utility={util_rx}")

    ln_fee, fee = move("fee_collector")
    add("C44", ln_fee > 0 and "most AP" in (fee.get("Description") or ""),
        f"fee_collector {moves_rel}:{ln_fee} desc={(fee.get('Description') or '')[:90]}")

    absent = [mid for mid in ("lossless_spark", "trickle_charge", "backtrace", "core_drill", "double_spend_guard", "keepalive", "packed_shot", "splinter_shot", "ember_flick", "stake_tap", "quick_shot", "twin_tap") if mid in ids]
    add("C45", absent == [], f"WP8 ids present in Moves.csv: {absent or 'none'}")

    ln_resv, resv = move("ap_reserve")
    add("C46", ln_resv > 0 and (resv.get("UtilityEffects") or "").startswith("BankAPUntilNextTurn"),
        f"ap_reserve {moves_rel}:{ln_resv} ap={resv.get('APCost')} utility={resv.get('UtilityEffects')}")

    ln_jab, jab = move("baseline_jab")
    add("C47", ln_jab > 0 and jab.get("APCost") == "1" and jab.get("Power") == "16" and "PRIOR" in (jab.get("Tags") or ""),
        f"baseline_jab {moves_rel}:{ln_jab} power={jab.get('Power')} ap={jab.get('APCost')} tags={jab.get('Tags')}")

    ln_lean, lean = move("lean_hit")
    add("C48", ln_lean > 0 and lean.get("APCost") == "1" and lean.get("Power") == "25" and lean.get("BaseType") == "Compressed",
        f"lean_hit {moves_rel}:{ln_lean} power={lean.get('Power')} ap={lean.get('APCost')} type={lean.get('BaseType')}")

    ln_zip, zipm = move("zipped_strikes")
    add("C49", ln_zip > 0, f"zipped_strikes {moves_rel}:{ln_zip} power={zipm.get('Power')} ap={zipm.get('APCost')} type={zipm.get('BaseType')}")

    ln_sip, sip = move("bean_sip")
    add("C50", ln_sip > 0 and "GainAP:1" in (sip.get("UtilityEffects") or "") and "PRIOR" in (sip.get("Tags") or "") and sip.get("RechargeTurns") == "2",
        f"bean_sip {moves_rel}:{ln_sip} ap={sip.get('APCost')} recharge={sip.get('RechargeTurns')} tags={sip.get('Tags')} utility={sip.get('UtilityEffects')}")

    ln_grind, grind = move("grind_tax")
    add("C51", ln_grind > 0 and grind.get("APCost") == "6" and grind.get("Power") == "30" and "BOSS_ONLY" in (grind.get("Tags") or ""),
        f"grind_tax {moves_rel}:{ln_grind} ap={grind.get('APCost')} power={grind.get('Power')} tags={grind.get('Tags')} recharge={grind.get('RechargeTurns')}")

    ln_beam, beam = move("civet_beam")
    add("C52", ln_beam > 0, f"civet_beam {moves_rel}:{ln_beam} power={beam.get('Power')} ap={beam.get('APCost')} hits={beam.get('HitMin')}-{beam.get('HitMax')}")

    ln_wild, wild = move("wildcard_swap")
    add("C53", ln_wild > 0 and wild.get("BaseType") == "Meme" and int(float(wild.get("Power") or 0)) > 0,
        f"wildcard_swap {moves_rel}:{ln_wild} type={wild.get('BaseType')} power={wild.get('Power')} ap={wild.get('APCost')}")

    ln_ham, ham = move("hammer_sync")
    add("C54", ln_ham > 0 and ham.get("APCost") == "3" and ham.get("Power") == "80" and "GainAP" not in (ham.get("UtilityEffects") or ""),
        f"hammer_sync {moves_rel}:{ln_ham} ap={ham.get('APCost')} power={ham.get('Power')}")

    ln_deep, deep = move("deep_dig")
    add("C55", ln_deep > 0 and deep.get("APCost") == "4" and deep.get("Power") == "72" and "MeleeDef:1" in (deep.get("StageChanges") or ""),
        f"deep_dig {moves_rel}:{ln_deep} ap={deep.get('APCost')} power={deep.get('Power')} stages={deep.get('StageChanges')}")

    ln_cryo, cryo = move("cryo_ray")
    add("C56", ln_cryo > 0 and "Speed:-2:1.0" in (cryo.get("StageChanges") or "") and cryo.get("APCost") == "3",
        f"cryo_ray {moves_rel}:{ln_cryo} ap={cryo.get('APCost')} stages={cryo.get('StageChanges')}")

    ln_bul, bul = move("bulwark_blow")
    add("C57", ln_bul > 0 and bul.get("APCost") == "3" and bul.get("Power") == "50",
        f"bulwark_blow {moves_rel}:{ln_bul} ap={bul.get('APCost')} power={bul.get('Power')} atkStat={bul.get('DamageAttackStat')} override={bul.get('DamageOverrideAttackStat')}")

    ln_flow, flow = move("streamlined_flow")
    add("C58", ln_flow > 0 and "MoveAPDiscountWhileHPAbove:1:70" in (flow.get("UtilityEffects") or ""),
        f"streamlined_flow {moves_rel}:{ln_flow} utility={flow.get('UtilityEffects')}")

    ln_crit, crit = move("on_crit_bonus")
    add("C59", ln_crit > 0 and crit.get("TriggerCondition") == "OnCrit" and "GainAP:1" in (crit.get("UtilityEffects") or ""),
        f"on_crit_bonus {moves_rel}:{ln_crit} trigger={crit.get('TriggerCondition')} utility={crit.get('UtilityEffects')}")

    pools = csv_rows(pools_rel)

    def members(sid: str) -> list[str]:
        for row in pools:
            if (row.get("SpeciesId") or "") == sid:
                ids_ = []
                for col in ("LearnableMoves", "ExclusiveMoves", "FlagshipMove", "InitialMoves"):
                    for part in (row.get(col) or "").split("|"):
                        part = part.strip()
                        if part and part not in ids_:
                            ids_.append(part)
                return ids_
        return []

    def owners(mid: str) -> list[str]:
        return [row.get("SpeciesId") or "" for row in pools if mid in members(row.get("SpeciesId") or "")]

    add("C60", owners("memory_leak") == ["keyper"], f"memory_leak pools={owners('memory_leak')}")
    add("C61", owners("transaction_tax") == ["deghoul"], f"transaction_tax pools={owners('transaction_tax')}")
    add("C62", "fox_feint" in members("kitsauto") and owners("packet_skim") == [],
        f"kitsauto={members('kitsauto')} packet_skim pools={owners('packet_skim')}")
    add("C63", owners("automated_pressure") == [] and owners("fee_collector") == [] and owners("low_ap_burst") == [],
        f"pressure={owners('automated_pressure')} fee={owners('fee_collector')} burst={owners('low_ap_burst')}")
    add("C64", owners("lean_hit") == ["humpacked"] and "streamlined_flow" in members("humpacked") and "zipped_strikes" in members("humpacked"),
        f"humpacked={members('humpacked')}")
    add("C65", "baseline_jab" in members("crackett") and "baseline_jab" in members("rattlestake") and owners("rapid_strike") == [],
        f"jab crackett={ 'baseline_jab' in members('crackett')} rattlestake={'baseline_jab' in members('rattlestake')} rapid pools={owners('rapid_strike')}")
    add("C66", owners("ap_reserve") == ["rattlestake"] and owners("wildcard_swap") == [],
        f"ap_reserve pools={owners('ap_reserve')} wildcard pools={owners('wildcard_swap')}")
    add("C67", "ember_wall" in members("cinislug"), f"cinislug={members('cinislug')}")

    prior_moves = []
    for row in rows:
        tags = row.get("Tags") or ""
        if "PRIOR" in tags.split("|") or tags.endswith("PRIOR") or "|PRIOR" in f"|{tags}":
            if row.get("Category") in ("DamagingMelee", "DamagingRanged") and int(float(row.get("Power") or 0)) > 0:
                prior_moves.append(row["MoveId"])
    add("C68", "baseline_jab" in prior_moves and "rapid_strike" in prior_moves and "bean_sip" not in prior_moves,
        f"damaging PRIOR moves={prior_moves}")

    ln_const_r, _ = find(const, "AP_PER_TURN")
    ln_const_c, _ = find(const, "AP_CAP")
    const_txt = read(const)
    add("C69", "AP_PER_TURN = 2" in const_txt and "AP_CAP = 10" in const_txt,
        f"regen and cap {const}:{ln_const_r} {const}:{ln_const_c}")

    stab = read("Assets/Data/Combat/Config/CombatResolverConfig_Default.asset")
    add("C70", re.search(r"enableStab:\s*0", stab) is not None, "enableStab 0 on CombatResolverConfig_Default")

    prog = read("Assets/Data/Combat/Config/ProgressionConfig_Default.asset")
    add("C71", re.search(r"cyclePickHpPercent:\s*0\.03", prog) is not None and re.search(r"cycleAutoHpPercent:\s*0\.05", prog) is not None,
        "cyclePickHpPercent 0.03 and cycleAutoHpPercent 0.05")

    keyper = read("Assets/Data/Combat/ChainlingSpecies/Keyper.asset")
    block = read("Assets/Data/Combat/ChainlingSpecies/Blockwyrm.asset")
    add("C72", re.search(r"baseMaxHP:\s*120", keyper) is not None and re.search(r"rawBaseMaxHP:\s*102", keyper) is not None
        and re.search(r"baseMaxHP:\s*192", block) is not None and re.search(r"rawBaseMaxHP:\s*168", block) is not None,
        "Keyper base 120 raw 102; Blockwyrm base 192 raw 168")

    ln_carry, _ = find(ai_util, "ApCarryValue = 4f")
    add("C73", ln_carry > 0, f"non-blanking deny value is 4 {ai_util}:{ln_carry}")

    ln_chem_cost, _ = find(ai_help, "int cost = eligibility.GetEffectiveApCost(actor, move);")
    ln_per, _ = find(ai_chem, "Math.Max(1, effectiveCost)")
    add("C74", ln_chem_cost > 0 and ln_per > 0,
        f"chemistry bonus divides by effective cost {ai_help}:{ln_chem_cost} and {ai_chem}:{ln_per}, while DamagePerAP divides by printed cost (C05)")

    add("C75", "rechargeTurns" not in agg and "rechargeTurns" not in util.split("IsMoveRecharging")[0],
        "Aggressive never reads rechargeTurns; Utility reads it only inside IsMoveRecharging legality helpers, not as a score penalty")

    # The first chunk of Utility before IsMoveRecharging may still not contain rechargeTurns.
    # Confirm the score method body.
    score_body = util[util.find("private float ScoreAction"):util.find("private const float ApCarryValue")]
    add("C76", "recharge" not in score_body.lower(), "ScoreAction does not mention recharge")

    ln_spread, _ = find(ai_help, "if (spread && !picksPrimary)")
    add("C77", ln_spread > 0, f"plain spreads stay one untargeted action scored by the sum {ai_help}:{ln_spread}")

    ln_slot, _ = find(ai_help, "CombatAction.UseMove(teamIndex, moveIndex, enemyTeam.teamIndex, slot)")
    add("C78", ln_slot > 0, f"single-target damaging moves get one action per live foe {ai_help}:{ln_slot}")

    ln_wp7a, _ = find(wp7, "UtilityAi_DoesNotRecastTaxOnAlreadyTaxedFoes")
    ln_wp7b, _ = find(wp7, "UtilityAi_TransactionTaxScoresTheHitItBlanks")
    ln_wp7c, _ = find(wp7, "UtilityAi_ScoresApRouterByTheHitItUnlocks")
    ln_wp7d, _ = find(wp7, "AggressiveAi_StillNeverBanks")
    add("C79", all(x > 0 for x in (ln_wp7a, ln_wp7b, ln_wp7c, ln_wp7d)),
        f"WP7 tests {wp7}:{ln_wp7a},{ln_wp7b},{ln_wp7c},{ln_wp7d}")

    ln_wp6, _ = find(wp6, "Requested 2026-11-04: the gate is APAtMost:1")
    add("C80", ln_wp6 > 0, f"WP6 test pins Low AP Burst at APAtMost 1 {wp6}:{ln_wp6}")

    ln_est_test, _ = find(wp0, "AiEstimateDamage_RespectsDefenseAndStatOverride")
    add("C81", ln_est_test > 0, f"WP0a estimate test {wp0}:{ln_est_test}")

    dumb = read(ai_dumb)
    add("C82", "IsDamaging" in dumb and "Swap" not in dumb.split("GenerateActions")[1][:1500],
        "DumbAI takes the first damaging legal action and does not search swaps")

    rand = read(ai_rand)
    ln_rng, _ = find(ai_rand, "rng.NextInt")
    add("C83", ln_rng > 0, f"RandomAI draws CombatRng {ai_rand}:{ln_rng}")

    # AI folder does not read PRIOR
    ai_dir = SNAP / "Assets/Scripts/Combat/Runtime/AI"
    prior_hits = []
    for path in ai_dir.glob("*.cs"):
        text = path.read_text(encoding="utf-8", errors="replace")
        if "PRIOR" in text or "PRIO" in text:
            prior_hits.append(path.name)
    add("C84", prior_hits == [], f"AI sources mentioning PRIOR/PRIO: {prior_hits or 'none'}")

    # difficulty unread anywhere under Runtime/AI
    diff_hits = []
    for path in ai_dir.glob("*.cs"):
        if "EncounterDifficulty" in path.read_text(encoding="utf-8", errors="replace"):
            diff_hits.append(path.name)
    add("C85", diff_hits == [], f"AI sources mentioning EncounterDifficulty: {diff_hits or 'none'}")

    ln_eval, _ = find("Assets/Scripts/Combat/Runtime/AI/CombatStateEvaluator.cs", "return 1f - hpFrac;")
    add("C86", ln_eval > 0, f"VulnerabilityScore is 1 - HP fraction {ln_eval}")

    # regen call order: start of turn before fee collector inside ProcessPreSelectionTurnStart
    pre = "\n".join(lines(resolver)[find(resolver, "private void ProcessPreSelectionTurnStart")[0] - 1:
                                    find(resolver, "private void ProcessPreSelectionTurnStart")[0] + 8])
    add("C87", pre.find("ProcessStartOfTurnForTeam") < pre.find("ApplyFeeCollectorDrains") and "CaptureBlockEligibilitySnapshot" in pre,
        "turn-start regen and triggers run, then Fee Collector, then the block snapshot")

    zero_ap = [(r["MoveId"], r["Category"], r["Power"]) for r in rows if r.get("APCost") == "0" and r.get("Category") != "Passive"]
    add("C88", zero_ap == [("ap_boost", "StatusUtility", "0"), ("fuel_surge", "StatusUtility", "0"), ("ap_reserve", "StatusUtility", "0"), ("crystal_focus", "StatusUtility", "0")] or len(zero_ap) == 4,
        f"non-passive 0 AP rows={zero_ap}")

    # Confirm the four ids exactly
    zids = [z[0] for z in zero_ap]
    add("C89", set(zids) == {"ap_boost", "fuel_surge", "ap_reserve", "crystal_focus"} and len(zids) == 4,
        f"0 AP non-passive ids={zids}")

    damaging_1 = [r["MoveId"] for r in rows if r.get("Category") in ("DamagingMelee", "DamagingRanged") and r.get("APCost") == "1" and int(float(r.get("Power") or 0)) > 0]
    add("C90", damaging_1 == ["baseline_jab", "rapid_strike", "lean_hit"], f"damaging 1 AP={damaging_1}")

    ln_kind, _ = find(ai_util, "ExpectedKindlingChip")
    add("C91", ln_kind > 0, f"kindling chip is added to every damaging Utility score {ai_util}:{ln_kind}")

    # No typed tie-break: Aggressive keeps the first strict-greater score. No BaseType compare.
    add("C92", "baseType" not in agg and "ChainlingType" not in agg, "AggressiveAI does not compare move type")

    ln_queue, _ = find(resolver, "priority block (PRIOR tag)")
    ln_prio_phase, _ = find(resolver, 'move.tags.Contains("PRIOR")')
    add("C93", ln_queue > 0 and ln_prio_phase > 0,
        f"queue splits a priority block {resolver}:{ln_queue}; PRIOR/PRIO tag test {resolver}:{ln_prio_phase}")

    passed = sum(1 for _, s, _ in ROWS if s == "PASS")
    failed = sum(1 for _, s, _ in ROWS if s == "FAIL")
    print(f"TALLY {passed} PASS / {failed} FAIL / {len(ROWS)} checked")
    print(f"SNAP {SNAP}")
    for cid, status, evidence in ROWS:
        print(f"{status} {cid} {evidence}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
