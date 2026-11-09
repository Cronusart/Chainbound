#!/usr/bin/env python3
"""AP economy v4 fact check against the combat snapshot.

Every PASS/FAIL is a re-read of the snapshot. Numbers in the detail lines
are computed here (CSV parse, line search, and the snapshot's v3/v5 pricer
imported read-only). Does not modify the snapshot or the repo.

Usage:
  CB_SNAP=/tmp/cb_snap python3 ap_economy_v4_check.py
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

SNAP = Path(os.environ.get("CB_SNAP", "/tmp/cb_snap"))
DESIGN = SNAP / "Docs/Combat/Design"
WP8 = [
    "packed_shot", "ember_flick", "splinter_shot", "stake_tap", "quick_shot",
    "twin_tap", "core_drill", "lossless_spark", "trickle_charge", "backtrace",
    "double_spend_guard", "keepalive", "power_save", "backpressure", "last_spark",
    "drain_firewall", "nonce_lock",
]
RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]


def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Ledger:
    def __init__(self):
        self.rows = []

    def add(self, cid, ok, detail):
        self.rows.append((cid, "PASS" if ok else "FAIL", detail))
        print(f"CHECK {cid} {'PASS' if ok else 'FAIL'} {detail}", flush=True)

    def tally(self):
        p = sum(1 for _, s, _ in self.rows if s == "PASS")
        f = sum(1 for _, s, _ in self.rows if s == "FAIL")
        print(f"TALLY pass={p} fail={f} total={p + f}")
        return p, f


def text(rel):
    return (SNAP / rel).read_text(encoding="utf-8", errors="replace")


def find_line(rel, pattern, nth=1):
    rx = re.compile(pattern)
    seen = 0
    for i, ln in enumerate(text(rel).splitlines(), 1):
        if rx.search(ln):
            seen += 1
            if seen == nth:
                return i, ln.strip()
    return None, ""


def main():
    L = Ledger()
    if not SNAP.is_dir():
        L.add("C00", False, f"snapshot missing at {SNAP}")
        L.tally()
        return 1

    v5 = load_mod("apv4_v5", DESIGN / "move_cost_curve_v5_check.py")
    v3 = v5.load_v3(SNAP)

    # --- code map ---
    checks = [
        ("C-AP-REGEN", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"AP_PER_TURN = 2"),
        ("C-AP-CAP", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"AP_CAP = 10"),
        ("C-AP-DMG-MAX", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"AP_COST_DAMAGING_MAX = 5"),
        ("C-AP-UTIL-MAX", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"AP_COST_UTILITY_MAX = 2"),
        ("C-PICK-HP", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
         r"CYCLE_PICK_HP_PERCENT = 0\.03f"),
        ("C-START", "Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs",
         r"public int currentAP;"),
        ("C-CLAMP", "Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs",
         r"currentAP = Math\.Max\(0, Math\.Min\("),
        ("C-SPEND-FAIL", "Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs",
         r"if \(actor\.currentAP < cost\)"),
        ("C-DRAIN-FLOOR", "Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs",
         r"target\.currentAP = Math\.Max\(0, target\.currentAP - amount\)"),
        ("C-GAIN-CAP", "Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs",
         r"target\.currentAP = Math\.Min\(apCap, target\.currentAP \+ amount\)"),
        ("C-THREADLOCK", "Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs",
         r"HasActiveStatus\(target, StatusId\.ThreadLock\)"),
        ("C-REGEN-CALL", "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs",
         r'_apService\.Gain\(chainling, Math\.Max\(0, _resolverConfig\.apPerTurn - regenCut\), turn, "TurnRegen"\)'),
        ("C-REGEN-ACTIVE", "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
         r"team\.GetActiveInSlot\(s\)"),
        ("C-BENCH-TICK", "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs",
         r"void TickRechargeWhileBenched"),
        ("C-BENCH-CALL", "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
         r"TickRechargeWhileBenched\(chainling, turn\)"),
        ("C-SWAP", "Assets/Scripts/Combat/Runtime/Data/TeamState.cs",
         r"replacement\.currentAP = inheritedAp"),
        ("C-SWAP-SLOT", "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
         r"newActive\.currentAP = slotAp"),
        ("C-FEE-AFTER", "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
         r"ApplyFeeCollectorDrains\(state\)"),
        ("C-FEE-GATE", "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
         r"foe == null \|\| foe\.currentAP <= holder\.currentAP"),
        ("C-FEE-TIE", "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
         r"candidate\.currentAP == best\.currentAP && speed > bestSpeed"),
        ("C-ONTARGET", "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
         r"PassiveTriggerPoint\.OnTargeted"),
        ("C-ZERO-BLOCK", "Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs",
         r"if \(GetEffectiveApCost\(actor, move\) > availableAp\)"),
        ("C-TAXED-ZERO", "Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs",
         r"adjusted = move\.apCost <= 0 \? Math\.Max\(0, adjusted\) : Math\.Max\(1, adjusted\)"),
        ("C-AGG-01", "Assets/Scripts/Combat/Runtime/AI/AggressiveAI.cs",
         r"score = 0\.1f"),
        ("C-AGG-DPA", "Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs",
         r"return EstimateDamage\(attacker, target, insc\) / insc\.apCost"),
        ("C-AGG-ZERO-DPA", "Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs",
         r"if \(insc\.apCost <= 0\) return 0f;"),
        ("C-BANK-BLOCK", "Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs",
         r"mitigation <= 0\.5f \|\| move\.apCost <= CombatConstants\.AP_PER_TURN"),
        ("C-UTIL-DRAIN", "Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs",
         r"case UtilityEffectType\.DrainAP:"),
        ("C-STAB", "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset",
         r"enableStab: 0"),
    ]
    for cid, rel, pat in checks:
        line, ln = find_line(rel, pat)
        L.add(cid, line is not None, f"{rel}:{line} {ln}" if line else f"{rel} missing /{pat}/")

    # Order: regen team, triggers, then fee. ProcessPreSelectionTurnStart.
    pre = text("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs")
    mpre = re.search(
        r"private void ProcessPreSelectionTurnStart[\s\S]{0,500}?CaptureBlockEligibilitySnapshot",
        pre,
    )
    block = mpre.group(0) if mpre else ""
    fee_at = block.find("ApplyFeeCollectorDrains")
    trig_at = block.find("ProcessStartOfTurnTriggersForTeam")
    start_at = block.find("ProcessStartOfTurnForTeam")
    L.add(
        "C-FEE-ORDER",
        start_at >= 0 and trig_at > start_at and fee_at > trig_at,
        f"ProcessPreSelectionTurnStart start={start_at} triggers={trig_at} fee={fee_at}",
    )

    elig = text("Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs")
    L.add(
        "C-NO-ZERO-FLAG",
        "startedTurnAtZeroAp" not in elig and "startedTurnAtZeroAp" not in pre,
        "startedTurnAtZeroAp absent from eligibility service and CombatResolver",
    )
    ap_svc = text("Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs")
    L.add(
        "C-NO-GLOBAL-CAP",
        "perTurn" not in ap_svc and "drainCap" not in ap_svc and "DoubleSpend" not in ap_svc,
        "CombatApService.Drain floors at 0 and has no per-turn cap and no guard",
    )
    util = text("Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs")
    has = util[util.find("bool HasApPayload"):util.find("bool TryScoreApPayload")]
    L.add(
        "C-UTIL-NO-ARM",
        "ArmUtilityWindow" not in has,
        "HasApPayload lists Gain/Drain/Steal/Transfer/Bank and foe Tax, not ArmUtilityWindow",
    )
    agg = text("Assets/Scripts/Combat/Runtime/AI/AggressiveAI.cs")
    L.add(
        "C-AGG-NOBANK",
        "ShouldBank" not in agg and "Pass" in agg,
        "AggressiveAI never calls ShouldBankForGreaterBlock; Pass is the empty-slot fallback",
    )

    # --- moves ---
    rows, line_of = v5.read_moves(SNAP)
    moves = [v3.parse_move(r, line_of.get(r["MoveId"], 0)) for r in rows]
    by_id = {m["id"]: m for m in moves}
    L.add("C-ROWS", len(moves) == len(by_id) and len(moves) > 200,
          f"Moves.csv rows={len(moves)} unique={len(by_id)}")

    absent = [i for i in WP8 if i in by_id]
    L.add("C-WP8-ABSENT", not absent, f"WP8 ids present in Moves.csv: {absent or 'none'}")

    def row(mid):
        return by_id[mid]

    leak = row("memory_leak")
    L.add(
        "C-LEAK",
        leak["ap"] == 2 and leak["recharge"] == 2 and "ArmUtilityWindow" in leak["utility"]
        and "-2" in leak["utility"] and "StealAP" not in leak["utility"]
        and "1-turn recharge" in leak["desc"],
        f"memory_leak line={leak['line']} ap={leak['ap']} recharge={leak['recharge']} "
        f"skipped={leak['skipped']} util={leak['utility']} desc={leak['desc'][:80]}",
    )
    tax = row("transaction_tax")
    L.add(
        "C-TAX",
        tax["ap"] == 1 and tax["recharge"] == 0 and tax["utility"].startswith("DrainAP:1")
        and "StealAP" not in tax["utility"] and "loses 1 AP" in tax["desc"],
        f"transaction_tax line={tax['line']} util={tax['utility']} desc={tax['desc']}",
    )
    pressure = row("automated_pressure")
    L.add(
        "C-PRESSURE",
        pressure["cat"] == "Passive" and "OnTargeted" in (pressure.get("utility") or "")
        or ("OnTargeted" in text("Docs/Specs/Combat/Data/Moves.csv").split("automated_pressure", 1)[-1][:400]),
        f"automated_pressure line={pressure['line']} trigger-in-desc={pressure['desc'][:90]} util={pressure['utility']}",
    )
    # Trigger column is not in parse_move. Re-read the raw row.
    raw_pressure = next(r for r in rows if r["MoveId"] == "automated_pressure")
    L.add(
        "C-PRESSURE-TRIG",
        raw_pressure.get("TriggerCondition") == "OnTargeted"
        and "DrainAP:1" in (raw_pressure.get("UtilityEffects") or "")
        and "first foe to target" in (raw_pressure.get("Description") or ""),
        f"TriggerCondition={raw_pressure.get('TriggerCondition')} util={raw_pressure.get('UtilityEffects')}",
    )
    fee = row("fee_collector")
    raw_fee = next(r for r in rows if r["MoveId"] == "fee_collector")
    L.add(
        "C-FEE-TEXT",
        fee["cat"] == "Passive" and not (fee["utility"] or "").strip()
        and "most AP" in fee["desc"] and "faster" in fee["desc"],
        f"fee_collector line={fee['line']} util_empty={not (fee['utility'] or '').strip()} "
        f"trigger={raw_fee.get('TriggerCondition')} desc={fee['desc']}",
    )
    burst = row("low_ap_burst")
    raw_burst = next(r for r in rows if r["MoveId"] == "low_ap_burst")
    L.add(
        "C-BURST",
        "GainAP:1" in burst["utility"] and "APAtMost:1" in (raw_burst.get("ResolveConditions") or "")
        and "Speed" not in burst["utility"],
        f"low_ap_burst line={burst['line']} util={burst['utility']} "
        f"cond={raw_burst.get('ResolveConditions')}",
    )
    focus = row("crystal_focus")
    raw_focus = next(r for r in rows if r["MoveId"] == "crystal_focus")
    L.add(
        "C-FOCUS-UNGATED",
        focus["ap"] == 0 and focus["heal"] == 10
        and not (raw_focus.get("ActiveConditionType") or "").strip()
        and not (focus["utility"] or "").strip()
        and "0 AP" in focus["desc"],
        f"crystal_focus line={focus['line']} ap={focus['ap']} heal={focus['heal']} "
        f"active={raw_focus.get('ActiveConditionType')!r} util={focus['utility']!r} "
        f"desc={focus['desc']}",
    )
    reflex = row("defensive_reflex")
    L.add(
        "C-REFLEX",
        "DrainAP" not in reflex["utility"] and "NextMoveAPSurcharge:1" in reflex["utility"]
        and "20%" in reflex["desc"] and "Taxed" in reflex["desc"],
        f"defensive_reflex line={reflex['line']} util={reflex['utility']}",
    )
    router = row("ap_router")
    L.add(
        "C-ROUTER",
        router["ap"] == 1 and router["recharge"] == 2 and "TransferAP:2" in router["utility"],
        f"ap_router line={router['line']} ap={router['ap']} recharge={router['recharge']} util={router['utility']}",
    )
    cryo = row("cryo_ray")
    L.add(
        "C-CRYO",
        cryo["ap"] == 3 and cryo["power"] == 80 and "Speed:-2:1.0" in cryo["stages"],
        f"cryo_ray line={cryo['line']} ap={cryo['ap']} power={cryo['power']} stages={cryo['stages']}",
    )
    dig = row("deep_dig")
    L.add(
        "C-DIG",
        dig["ap"] == 4 and dig["power"] == 72 and "MeleeDef:1:1.0" in dig["stages"],
        f"deep_dig line={dig['line']} ap={dig['ap']} power={dig['power']} stages={dig['stages']}",
    )
    gas = row("volatile_shot")
    L.add(
        "C-GASWAR",
        gas["name"] == "Gas War" and gas["ap"] == 4 and gas["power"] == 72
        and "NextMoveAPSurcharge:1" in gas["utility"],
        f"volatile_shot display={gas['name']} line={gas['line']} ap={gas['ap']} power={gas['power']} util={gas['utility']}",
    )
    bul = row("bulwark_blow")
    L.add(
        "C-BULWARK",
        bul["ap"] == 3 and bul["power"] == 50 and bul["override"] and bul["atk_stat"] == "MeleeDef",
        f"bulwark_blow line={bul['line']} ap={bul['ap']} power={bul['power']} atk={bul['atk_stat']}",
    )
    reset = row("system_reset")
    L.add(
        "C-RESET-TEXT",
        reset["ap"] == 3 and reset["recharge"] == 2 and "skip your next action" in reset["desc"].lower()
        and "StripAllStatuses" in reset["utility"],
        f"system_reset line={reset['line']} desc={reset['desc']}",
    )
    reserve = row("ap_reserve")
    L.add(
        "C-RESERVE",
        reserve["ap"] == 0 and "BankAPUntilNextTurn" in reserve["utility"],
        f"ap_reserve line={reserve['line']} ap={reserve['ap']} util={reserve['utility']}",
    )
    boost = row("ap_boost")
    L.add(
        "C-BOOST",
        boost["ap"] == 0 and boost["recharge"] == 3 and "GainAP:2" in boost["utility"],
        f"ap_boost line={boost['line']} ap={boost['ap']} recharge={boost['recharge']} util={boost['utility']}",
    )

    hist = defaultdict(int)
    dmg_over = []
    util_over = []
    zero_active = []
    one_dmg = []
    opcodes = defaultdict(list)
    for m in moves:
        if m["cat"] != "Passive":
            hist[m["ap"]] += 1
        if m["damaging"] and m["power"] > 0 and m["ap"] > 5:
            dmg_over.append(f"{m['id']}:{m['ap']}")
        if m["cat"] in ("StatusUtility", "Support") and m["ap"] > 2:
            util_over.append(f"{m['id']}:{m['ap']}")
        if m["cat"] != "Passive" and m["ap"] == 0:
            zero_active.append(m["id"])
        if m["damaging"] and m["power"] > 0 and m["ap"] == 1:
            one_dmg.append(f"{m['id']}:{m['type']}:{m['rarity']}:p{m['power']}")
        for token in ("DrainAP", "StealAP", "GainAP", "TransferAP", "BankAPUntilNextTurn", "ArmUtilityWindow"):
            if token in (m["utility"] or ""):
                opcodes[token].append(m["id"])
    L.add("C-HIST", hist[5] == 0 and "grind_tax" in [x.split(":")[0] for x in dmg_over],
          "non-passive AP census " + ", ".join(f"{k}:{hist[k]}" for k in sorted(hist)))
    L.add("C-CONST-GAP", len(dmg_over) > 0 or len(util_over) > 0,
          f"above damaging-max-5: {dmg_over or 'none'}; above utility-max-2: {util_over}")
    L.add("C-ZERO-ACTIVE", "ap_boost" in zero_active and "crystal_focus" in zero_active,
          f"0 AP non-passive ({len(zero_active)}): {', '.join(sorted(zero_active))}")
    L.add("C-SPARKS-NOW",
          sorted(x.split(":")[0] for x in one_dmg) == ["baseline_jab", "lean_hit", "rapid_strike"],
          "damaging 1 AP: " + ", ".join(one_dmg))
    L.add("C-NO-STEAL", opcodes["StealAP"] == [],
          "StealAP rows=" + (", ".join(opcodes["StealAP"]) or "none")
          + "; DrainAP=" + ",".join(sorted(opcodes["DrainAP"])))
    for token, ids in sorted(opcodes.items()):
        print(f"OPCODE {token} {','.join(sorted(ids))}")

    assets = v5.load_assets(SNAP)
    bad = []
    for mid in ("memory_leak", "transaction_tax", "low_ap_burst", "ap_router", "cryo_ray",
                "deep_dig", "bulwark_blow", "crystal_focus", "lean_hit", "baseline_jab"):
        a = assets.get(mid)
        m = by_id[mid]
        if not a or a["ap"] != m["ap"] or a["power"] != m["power"] or a["recharge"] != m["recharge"]:
            bad.append(mid)
    L.add("C-ASSET-AP", not bad, f"asset vs CSV ap/power/recharge mismatches among AP keys: {bad or 'none'}")

    # --- pools and rarity ---
    pools = v5.load_pools(SNAP)
    species = v5.load_species(SNAP)
    species_by = {s["id"]: s for s in species}
    playable = [s for s in species if s["id"] not in ("ghost", "cofi_lootwak") and s["hp"] > 0]
    breaks = v5.pool_breaks(pools, species_by, by_id)
    L.add("C-POOL-BAND", len(breaks) == 0, f"learn-pool rarity breaks={len(breaks)} {breaks[:6]}")
    L.add("C-PLAY", len(playable) == 17, f"playable={len(playable)} {[s['id'] for s in playable]}")
    L.add("C-DUAL", all(s["sec_i"] == 0 for s in species),
          "secondaryType nonzero: " + ",".join(s["id"] for s in species if s["sec_i"] != 0) or "none")

    holders = defaultdict(list)
    for sid, pool in pools.items():
        for mid in pool["members"]:
            holders[mid].append(sid)

    def pooled(mid):
        return holders.get(mid, [])

    L.add("C-LEAK-POOL", pooled("memory_leak") == ["keyper"], f"memory_leak pools={pooled('memory_leak')}")
    L.add("C-TAX-POOL", pooled("transaction_tax") == ["deghoul"], f"transaction_tax pools={pooled('transaction_tax')}")
    L.add("C-SKIM-OUT", not pooled("packet_skim"), f"packet_skim pools={pooled('packet_skim')}")
    L.add("C-PRESSURE-OUT", not pooled("automated_pressure"), f"automated_pressure pools={pooled('automated_pressure')}")
    L.add("C-FEE-OUT", not pooled("fee_collector"), f"fee_collector pools={pooled('fee_collector')}")
    L.add("C-BURST-OUT", not pooled("low_ap_burst"), f"low_ap_burst pools={pooled('low_ap_burst')}")
    L.add("C-FOCUS-OUT", not pooled("crystal_focus"), f"crystal_focus pools={pooled('crystal_focus')}")
    L.add("C-ROUTER-OUT", not pooled("ap_router"), f"ap_router pools={pooled('ap_router')}")
    L.add("C-REFLEX-OUT", not pooled("defensive_reflex"), f"defensive_reflex pools={pooled('defensive_reflex')}")
    L.add("C-BOOST-OUT", not pooled("ap_boost"), f"ap_boost pools={pooled('ap_boost')}")
    L.add("C-FUEL-OUT", not pooled("fuel_surge"), f"fuel_surge pools={pooled('fuel_surge')}")
    L.add("C-RAPID-OUT", not pooled("rapid_strike"), f"rapid_strike pools={pooled('rapid_strike')}")
    kits = pools["kitsauto"]["members"]
    L.add(
        "C-KITS",
        set(kits) == {"multi_thread_shot", "script_loop", "refined_striker", "fox_feint", "blade_flurry"}
        and "packet_skim" not in kits,
        f"kitsauto={kits}",
    )
    L.add("C-RESERVE-IN", "rattlestake" in pooled("ap_reserve"), f"ap_reserve pools={pooled('ap_reserve')}")

    spark_rows = []
    no_spark = []
    for s in playable:
        members = pools[s["id"]]["members"]
        sparks = []
        for mid in members:
            mv = by_id.get(mid)
            if mv and mv["damaging"] and mv["power"] > 0 and mv["ap"] == 1:
                sparks.append(mid)
        spark_rows.append((s["id"], s["type"], RARITY[s["rarity"]], sparks))
        if not sparks:
            no_spark.append(s["id"])
        print(f"POOL {s['id']} type={s['type']} body={RARITY[s['rarity']]} starter={s['starter']} "
              f"spark={','.join(sparks) or '-'} members={','.join(members)}")
    L.add("C-SPARK-GAPS", len(no_spark) == 14, f"playable pools with no damaging 1 AP ({len(no_spark)}): {', '.join(no_spark)}")

    types_with = defaultdict(list)
    for m in moves:
        if m["damaging"] and m["power"] > 0 and m["ap"] == 1:
            types_with[m["type"]].append(m["id"])
    missing_types = [t for t in [
        "Node", "Gas", "Block", "Encrypted", "Burned", "Frozen", "Bot", "Glitched", "Meme",
        "Forked", "Mined", "Staked", "Compressed", "Shard", "None",
    ] if t not in types_with]
    print("SPARK_TYPES " + ", ".join(f"{t}:{','.join(types_with[t])}" for t in sorted(types_with)))
    L.add("C-SPARK-TYPES",
          set(missing_types) >= {"Node", "Gas", "Block", "Encrypted", "Frozen", "Bot", "Glitched", "Meme"},
          f"types with no damaging 1 AP catalog row: {missing_types}")

    # Drained card vs code.
    statuses = v5.load_statuses(SNAP)
    drained = statuses.get("Drained", {})
    clock = text("Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs") if (SNAP / "Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs").exists() else ""
    if not clock:
        # find the file
        hits = list((SNAP / "Assets/Scripts/Combat").rglob("StatusClock.cs"))
        clock = hits[0].read_text(encoding="utf-8", errors="replace") if hits else ""
        clock_rel = str(hits[0].relative_to(SNAP)) if hits else "StatusClock.cs"
    else:
        clock_rel = "Assets/Scripts/Combat/Runtime/Engine/StatusClock.cs"
    L.add(
        "C-DRAINED-CARD",
        "reduced by 1" in (drained.get("EffectSummary") or "")
        and "IsTurnStartRegenCut" in clock,
        f"Drained summary={drained.get('EffectSummary')!r} duration={drained.get('Duration')} "
        f"IsTurnStartRegenCut in {clock_rel}",
    )

    # --- VPA via the snapshot pricer (same board as v5) ---
    board_mid = v5.median_board(playable, "mid")
    L.add("C-BOARD-MID", board_mid["hp"] == 157 and board_mid["core"] == 157,
          f"mid median board {board_mid}")
    chem_text = (SNAP / "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset").read_text(
        encoding="utf-8", errors="replace")
    blocks = re.findall(r"attackerType: (\d+)\s+defenderType: (\d+)\s+output:\s+statusId: (\d+)", chem_text)
    cells = {}
    types = v5.TYPES
    for a, d, st in blocks:
        cells[(types[int(a)], types[int(d)])] = int(st)
    L.add("C-CELLS", len(cells) == 57, f"advantage cells={len(cells)}")
    meme_cells = sum(1 for (a, d) in cells if a == "Meme" or d == "Meme")
    L.add("C-MEME", meme_cells == 0, f"Meme chemistry cells={meme_cells}")

    playable_ids = [s["id"] for s in playable]
    learn_ids = set()
    for sid in playable_ids:
        learn_ids.update(pools[sid]["members"])
    speed_of = {s["id"]: v5.body_stats(s, "mid")["spd"] for s in playable}

    def price_board(board):
        samples = []
        for m in moves:
            if m["id"] not in learn_ids or not m["damaging"] or m["ap"] != 2:
                continue
            if m["targeting"] != "SingleEnemy" or m["power"] <= 0:
                continue
            priced = v3.price_move(m, board, 1.0, 1.0, cells, statuses)
            samples.append(priced["per_target"])
        chip = v5.median(samples) or 1.0
        R = chip / 2.0
        priced_rows = []
        for m in moves:
            if m["boss"]:
                continue
            priced = v3.price_move(m, board, chip, R, cells, statuses)
            per_target = priced["per_target"] or 0.0
            prem, _p = v5.priority_premium(m, holders, playable_ids, speed_of, chip, per_target)
            gross_p = (priced["gross"] or 0.0) + prem
            eff = priced["eff_ap"]
            tempo = None if not eff else gross_p / eff
            d08 = 2 if m["ap"] >= 2 else 0
            exposed = None if not eff else eff + d08
            exposed_vpa = None if not exposed else gross_p / exposed
            priced_rows.append({
                "id": m["id"], "rarity": m["rarity"], "type": m["type"], "ap": m["ap"],
                "power": m["power"], "learn": m["id"] in learn_ids, "damaging": m["damaging"],
                "tempo_vpa_p": None if tempo is None else round(tempo, 2),
                "exposed_vpa": None if exposed_vpa is None else round(exposed_vpa, 2),
                "gross": priced["gross"] or 0.0,
                "gross_p": round(gross_p, 2),
            })
        return chip, priced_rows

    chip, priced = price_board(board_mid)
    L.add("C-CHIP", chip > 0, f"learnable 2 AP single chip mid={chip:.2f}")
    learn_typed = [r for r in priced if r["learn"] and r["damaging"] and r["type"] not in ("None", "Meme") and r["power"] > 0]
    by_ap = {}
    for ap in (1, 2, 3, 4):
        band = [r["tempo_vpa_p"] for r in learn_typed if r["tempo_vpa_p"] and (r["ap"] == ap if ap < 4 else r["ap"] >= 4)]
        med = v5.median(band)
        by_ap[ap] = None if med is None else round(med, 2)
        print(f"VPA_AP ap={ap} n={len(band)} median={by_ap[ap]}")
    L.add("C-VPA-AP", by_ap[2] is not None and by_ap[1] is not None,
          f"learnable typed tempo-VPA median by AP 1/2/3/4+ = {by_ap[1]}/{by_ap[2]}/{by_ap[3]}/{by_ap[4]}")

    fit = {rar: v5.fit_rows([r for r in learn_typed if r["rarity"] == rar], "tempo_vpa_p") for rar in RARITY}
    watch = [
        "cipher_burst", "volatile_shot", "chain_arc", "yield_spike", "bulwark_blow", "lean_hit",
        "baseline_jab", "rapid_strike", "deep_dig", "hammer_sync", "fork_split", "cryo_ray",
        "cinder_burst", "baseline_striker",
    ]
    priced_by = {r["id"]: r for r in priced}
    outlier_notes = []
    for mid in watch:
        r = priced_by.get(mid)
        if not r or not r["tempo_vpa_p"]:
            print(f"VPA_ROW {mid} missing")
            continue
        k = fit.get(r["rarity"], {}).get("k")
        ratio = None if not k else round(r["tempo_vpa_p"] / k, 3)
        exposed_ratio = None
        if r["rarity"] == "Rare" and fit["Rare"]["k"] and r["exposed_vpa"]:
            exposed_ratio = round(r["exposed_vpa"] / fit["Rare"]["k"], 3)
        print(
            f"VPA_ROW {mid} rarity={r['rarity']} type={r['type']} ap={r['ap']} power={r['power']} "
            f"learn={r['learn']} tempo={r['tempo_vpa_p']} k={k} ratio={ratio} "
            f"exposed={r['exposed_vpa']} exposed_ratio={exposed_ratio}"
        )
        if ratio is not None and abs(ratio - 1) > 0.15 and r["learn"]:
            outlier_notes.append(f"{mid}:{ratio}")
    L.add("C-OUTLIERS", len(outlier_notes) >= 3,
          f"learnable typed |ratio-1|>0.15 among watched: {outlier_notes}")
    lean = priced_by["lean_hit"]
    rare_exp = v5.fit_rows(
        [r for r in learn_typed if r["rarity"] == "Rare" and r["ap"] >= 2], "exposed_vpa")
    rare_k = rare_exp["k"]
    rare_tempo = fit["Rare"]["k"]
    lean_x = round(lean["exposed_vpa"] / rare_k, 3) if rare_k and lean["exposed_vpa"] else None
    bul = priced_by["bulwark_blow"]
    bul_vs_rare = round(bul["tempo_vpa_p"] / rare_tempo, 3) if rare_tempo else None
    print(f"VPA_VS_RARE bulwark_blow ratio={bul_vs_rare} rare_tempo_k={rare_tempo}")
    print(f"VPA_EXPOSED lean_hit ratio={lean_x} rare_exposed_k={rare_k} n={rare_exp['n']}")
    L.add("C-LEAN-EXPOSED", lean_x is not None and lean_x > 1.5,
          f"lean_hit exposed_vpa={lean['exposed_vpa']} rare_exposed_k_ap_ge_2={rare_k} "
          f"exposed_ratio={lean_x} tempo={lean['tempo_vpa_p']}")
    L.add("C-BULWARK-RARE", bul_vs_rare is not None and bul_vs_rare < 0.75,
          f"bulwark tempo={bul['tempo_vpa_p']} / rare tempo k {rare_tempo} = {bul_vs_rare}")

    for rar in RARITY:
        fr = fit[rar]
        names = ",".join(f"{o['id']}:{o['ratio']}" for o in fr["outliers"])
        print(f"VPA_RARITY {rar} n={fr['n']} k={fr['k']} outliers={len(fr['outliers'])} {names}")

    # resolver config ap numbers
    cfg = text("Assets/Data/Combat/Config/CombatResolverConfig_Default.asset")
    ap_turn = re.search(r"apPerTurn: (\d+)", cfg)
    ap_cap = re.search(r"apCap: (\d+)", cfg)
    L.add("C-CFG", ap_turn and ap_turn.group(1) == "2" and ap_cap and ap_cap.group(1) == "10",
          f"resolver asset apPerTurn={ap_turn.group(1) if ap_turn else None} apCap={ap_cap.group(1) if ap_cap else None}")

    facts = {
        "rows": len(moves),
        "hist": {str(k): hist[k] for k in sorted(hist)},
        "no_spark_pools": no_spark,
        "vpa_by_ap": {str(k): by_ap[k] for k in by_ap},
        "chip": round(chip, 2),
        "lean_exposed_ratio": lean_x,
        "board_mid_hp": board_mid["hp"],
        "zero_active": sorted(zero_active),
        "one_dmg": one_dmg,
    }
    print("FACTS_JSON " + json.dumps(facts, sort_keys=True))
    p, f = L.tally()
    return 0 if f == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
