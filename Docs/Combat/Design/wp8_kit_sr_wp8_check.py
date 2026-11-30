#!/usr/bin/env python3
"""SR-WP8 factual checks against the combat snapshot.

Every claim about CURRENT code or data is re-read from the snapshot.
PASS/FAIL is per claim. This script does not modify the snapshot or the repo.
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap")
OUT = os.environ.get(
    "WP8_CHECK_OUT",
    "/opt/cursor/artifacts/wp8_checks.json",
)

CLAIMS = []


def add(cid, ok, detail):
    CLAIMS.append({"id": cid, "result": "PASS" if ok else "FAIL", "ok": bool(ok), "detail": detail})


def lines(rel):
    path = os.path.join(SNAP, rel)
    if not os.path.isfile(path):
        return None, path
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read().splitlines(), path


def find(rel, needle, nth=1):
    body, path = lines(rel)
    if body is None:
        return None, None, path
    seen = 0
    for i, line in enumerate(body, 1):
        if needle in line:
            seen += 1
            if seen == nth:
                return i, line.strip(), path
    return None, None, path


def main():
    # --- master spec ---
    master = "Docs/Combat/COMBAT_ISSUES_MASTER_V3.md"
    n, line, path = find(master, "waits only on SR-WP8")
    add("C01", n is not None, f"{master}:{n} {line}" if n else f"missing SR-WP8 wait text in {path}")

    n, line, path = find(master, "1v1 `.382 / .331 / .191`")
    add("C02", n is not None and "2v2 `.882 / .853 / .743`" in (line or ""),
        f"{master}:{n} {line}" if n else f"M6 ceilings missing in {path}")

    n, line, _ = find(master, "**M6 Fight-length neutrality")
    add("C03", n is not None, f"{master}:{n} M6 row present" if n else "M6 row missing")

    n, line, _ = find(master, "**M2 Zero-AP exposure")
    add("C04", n is not None, f"{master}:{n} M2 is a report, threshold set in SR-WP8" if n else "M2 row missing")

    n, line, _ = find(master, "**M4 Stall**")
    add("C05", n is not None and "0.08" in (line or ""), f"{master}:{n} {line}" if n else "M4 row missing")

    n, line, _ = find(master, "**M1 No post-selection fizzle")
    add("C06", n is not None, f"{master}:{n} M1 row" if n else "M1 row missing")

    n, line, _ = find(master, "18.92")
    add("C07", n is not None and "20.60" in (line or ""),
        f"{master}:{n} 2 AP medians cited" if n else "2 AP median text missing")

    n, line, _ = find(master, "lossless_spark` and `trickle_charge` are measured and reported")
    if n is None:
        n, line, _ = find(master, "not gated")
    add("C08", n is not None, f"{master}:{n} spark/trickle reported not gated" if n else "report-only sentence missing")

    n, line, _ = find(master, "No fallback levers for Lossless Spark")
    if n is None:
        n, line, _ = find(master, "no fallback levers for Lossless Spark")
    add("C09", n is not None, f"{master}:{n} no spark/trickle fallback levers" if n else "no-fallback sentence missing")

    n, line, _ = find(master, "| **D-16** |")
    add("C10", n is not None and "Held" in (line or ""), f"{master}:{n} D-16 held" if n else "D-16 row missing")

    n, line, _ = find(master, "one action per active slot")
    # that phrase is in CombatResolver; master may say it differently
    n2, line2, _ = find("Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs", "one action per active slot")
    add("C11", n2 is not None, f"Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs:{n2} {line2}" if n2 else "one-action sentence missing")

    n, line, _ = find("Docs/Combat/Design/passives_statuses_v4_sim.py", "One action per active Chainling per turn")
    add("C12", n is not None, f"Docs/Combat/Design/passives_statuses_v4_sim.py:{n} {line}" if n else "clock one-action line missing")

    # --- live move rows ---
    moves_path = os.path.join(SNAP, "Docs/Specs/Combat/Data/Moves.csv")
    with open(moves_path, newline="", encoding="utf-8") as f:
        move_rows = list(csv.DictReader(f))
    by_id = {}
    for i, row in enumerate(move_rows, start=2):
        by_id[row["MoveId"]] = (i, row)

    def move_claim(cid, mid, pred, text):
        if mid not in by_id:
            add(cid, False, f"Docs/Specs/Combat/Data/Moves.csv missing {mid}")
            return
        ln, row = by_id[mid]
        ok = pred(row)
        add(cid, ok, f"Docs/Specs/Combat/Data/Moves.csv:{ln} {mid} {text} ok={ok} "
            f"ap={row.get('APCost')} pwr={row.get('Power')} rech={row.get('RechargeTurns')} "
            f"type={row.get('BaseType')} cat={row.get('Category')}")

    move_claim("C13", "baseline_jab", lambda r: r["Power"] == "16" and r["APCost"] == "1" and r["BaseType"] == "None",
               "Quick Jab 16/1 typeless")
    move_claim("C14", "rapid_strike", lambda r: r["Power"] == "24" and r["APCost"] == "1" and r["BaseType"] == "Forked",
               "Rapid Strike 24/1 Forked")
    move_claim("C15", "lean_hit", lambda r: r["Power"] == "25" and r["APCost"] == "1" and r["BaseType"] == "Compressed",
               "Lean Hit 25/1 Compressed")
    move_claim("C16", "memory_leak", lambda r: r["RechargeTurns"] == "0" and r["APCost"] == "2" and "-2" in (r.get("UtilityEffects") or ""),
               "Memory Leak recharge 0, AP 2, window -2")
    move_claim("C17", "transaction_tax", lambda r: "StealAP" in (r.get("UtilityEffects") or "") and r["APCost"] == "1",
               "Transaction Tax still StealAP")
    move_claim("C18", "ap_router", lambda r: r["APCost"] == "2", "AP Router still 2 AP")
    move_claim("C19", "low_ap_burst", lambda r: "Speed:3" in (r.get("UtilityEffects") or ""),
               "Low AP Burst utility is still Speed +3")
    # APAtMost may live in a later column. Check the raw line.
    ln, row = by_id["low_ap_burst"]
    raw_body, _ = lines("Docs/Specs/Combat/Data/Moves.csv")
    raw = raw_body[ln - 1]
    add("C20", "Speed:3" in raw and "APAtMost:1" in raw,
        f"Docs/Specs/Combat/Data/Moves.csv:{ln} low_ap_burst raw has Speed:3 and APAtMost:1")
    move_claim("C21", "defensive_reflex", lambda r: "DrainAP:1:100%:Self" in (r.get("UtilityEffects") or "") and "20%" in (r.get("UtilityEffects") or ""),
               "Defensive Reflex still self-drain plus 20% mit")
    move_claim("C22", "automated_pressure", lambda r: r.get("TriggerCondition") == "EndOfTurn",
               "Automated Pressure still EndOfTurn")
    move_claim("C23", "fee_collector", lambda r: (r.get("TriggerCondition") or "") in ("", "None"),
               "Fee Collector trigger is not TurnStart")
    move_claim("C24", "crystal_focus", lambda r: r["APCost"] == "0" and r["BaseType"] == "Frozen" and r["Rarity"] == "Common"
               and (r.get("HealPercentMaxHP") or "") == "10"
               and not (r.get("SelectionPolicy") or "").strip()
               and not (r.get("ActiveConditionType") or "").strip(),
               "Crystal Focus 0 AP ungated heal 10")
    move_claim("C25", "on_crit_bonus", lambda r: "GainAP:1" in (r.get("UtilityEffects") or ""),
               "WP0a On Crit Bonus GainAP:1 is in the tree")
    move_claim("C26", "ap_boost", lambda r: r["APCost"] == "0", "ap_boost authored 0 AP")
    move_claim("C27", "fuel_surge", lambda r: r["APCost"] == "0", "fuel_surge authored 0 AP")
    move_claim("C28", "ap_reserve", lambda r: r["APCost"] == "0", "ap_reserve authored 0 AP")

    wp8_ids = [
        "packed_shot", "ember_flick", "splinter_shot", "stake_tap", "quick_shot", "twin_tap",
        "core_drill", "double_spend_guard", "keepalive", "lossless_spark", "trickle_charge",
        "backtrace", "power_save", "backpressure", "last_spark", "drain_firewall",
    ]
    present = [i for i in wp8_ids if i in by_id]
    add("C29", not present, f"Docs/Specs/Combat/Data/Moves.csv WP8 ids present={present or 'none'}")

    pools_path = os.path.join(SNAP, "Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    pool_text = open(pools_path, encoding="utf-8").read()
    pool_hits = [i for i in wp8_ids if i in pool_text]
    add("C30", not pool_hits, f"Docs/Specs/Combat/Data/SpeciesMovePools.csv WP8 ids present={pool_hits or 'none'}")

    # damaging 1 AP count
    dmg_1 = [r["MoveId"] for r in move_rows if r["Category"] in ("DamagingMelee", "DamagingRanged") and r["APCost"] == "1" and int(float(r["Power"] or 0)) > 0]
    add("C31", sorted(dmg_1) == ["baseline_jab", "lean_hit", "rapid_strike"],
        f"damaging 1 AP moves with power>0: {sorted(dmg_1)}")

    # --- constants and services ---
    n, line, _ = find("Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs", "CYCLE_PICK_HP_PERCENT")
    add("C32", n is not None and "0.05f" in (line or ""), f"Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs:{n} {line}" if n else "HP pick constant missing")
    n, line, _ = find("Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs", "MAX_PASSIVE_MAX_HP_BONUS_PERCENT")
    add("C33", n is not None and "0.50f" in (line or ""), f"Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs:{n} {line}" if n else "DUR clamp missing")
    n, line, _ = find("Assets/Data/Combat/Config/ProgressionConfig_Default.asset", "cyclePickHpPercent:")
    add("C34", n is not None and "0.05" in (line or ""), f"Assets/Data/Combat/Config/ProgressionConfig_Default.asset:{n} {line}" if n else "progression pick missing")

    n, line, _ = find("Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs", "public int GetEffectiveApCost")
    body, _ = lines("Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs")
    window = "\n".join(body[n - 1:n + 14]) if n and body else ""
    add("C35", "move.apCost <= 0 ? Math.Max(0, adjusted)" in window and "surcharge" in window,
        f"Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs:{n} 0-cost floor is after surcharge, so Taxed raises a 0-cost move")

    n, line, _ = find("Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs", "target.currentAP = Math.Max(0, target.currentAP - amount)")
    add("C36", n is not None, f"Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs:{n} Drain floors at 0" if n else "Drain floor missing")

    n, line, _ = find("Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs", "public bool TrySpendCost")
    add("C37", n is not None, f"Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs:{n} TrySpendCost exists" if n else "TrySpendCost missing")

    # equip rule
    n, line, _ = find("Assets/Scripts/Combat/Runtime/Data/SpeciesMoveEquipRules.cs", "TypeIncompatible")
    add("C38", n is not None, f"Assets/Scripts/Combat/Runtime/Data/SpeciesMoveEquipRules.cs:{n} {line}" if n else "equip reject missing")
    n_meme, line_meme, _ = find("Assets/Scripts/Combat/Runtime/Data/SpeciesMoveEquipRules.cs", "Meme")
    add("C39", n_meme is not None, f"Assets/Scripts/Combat/Runtime/Data/SpeciesMoveEquipRules.cs:{n_meme} Meme equip branch" if n_meme else "Meme branch missing")

    # species secondary types
    spec_dir = os.path.join(SNAP, "Assets/Data/Combat/ChainlingSpecies")
    assets = [fn for fn in os.listdir(spec_dir) if fn.endswith(".asset")]
    nonzero = []
    for fn in assets:
        text = open(os.path.join(spec_dir, fn), encoding="utf-8", errors="replace").read()
        m = re.search(r"secondaryType:\s*(\d+)", text)
        if not m or m.group(1) != "0":
            nonzero.append(fn)
    add("C40", len(assets) == 19 and not nonzero,
        f"Assets/Data/Combat/ChainlingSpecies {len(assets)} assets, nonzero secondaryType={nonzero or 'none'}")

    # tests and git status
    wp0a = "Assets/Scripts/Combat/Tests/CombatIssuesMasterV3Wp0aTests.cs"
    add("C41", os.path.isfile(os.path.join(SNAP, wp0a)), f"{wp0a} exists")
    test_dir = os.path.join(SNAP, "Assets/Scripts/Combat/Tests")
    later = [fn for fn in os.listdir(test_dir) if re.search(r"Wp(0b|[1-8])", fn, re.I)]
    add("C42", not later, f"later WP test files in Assets/Scripts/Combat/Tests: {later or 'none'}")

    status_lines, status_path = lines("_meta/git_status.txt")
    status_text = "\n".join(status_lines or [])
    add("C43", "CombatIssuesMasterV3Wp0aTests.cs" in status_text,
        "_meta/git_status.txt lists CombatIssuesMasterV3Wp0aTests.cs")
    add("C44", "Docs/Specs/Combat/Data/Moves.csv" in status_text and "CombatResolver.cs" in status_text,
        "_meta/git_status.txt shows Moves.csv and CombatResolver.cs modified")
    add("C45", "CombatIssuesMasterV3Wp8" not in status_text and "Wp8Tests" not in status_text,
        "_meta/git_status.txt has no WP8 test file; pre-WP8 master backups are docs only")

    # partner borrow symbol
    script_root = os.path.join(SNAP, "Assets/Scripts")
    borrow_hits = []
    for dirpath, _, files in os.walk(script_root):
        for fn in files:
            if not fn.endswith(".cs"):
                continue
            p = os.path.join(dirpath, fn)
            try:
                text = open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            if "PartnerBorrow" in text or "partner_borrow" in text:
                borrow_hits.append(os.path.relpath(p, SNAP))
                if len(borrow_hits) > 5:
                    break
    add("C46", not borrow_hits, f"Assets/Scripts PartnerBorrow hits={borrow_hits or 'none'}")

    # known pool absent from this slim snapshot
    pool_gen = os.path.join(SNAP, "Supabase/functions/_shared/known_pool.generated.ts")
    add("C47", not os.path.isfile(pool_gen),
        "Supabase/functions/_shared/known_pool.generated.ts is not in this slim snapshot, so the master 135-count is not re-counted here")

    # learn-pool plan exists, not under GameTheory
    plan = "_plans/learn_pool_rarity_6d7ff36f.plan.md"
    add("C48", os.path.isfile(os.path.join(SNAP, plan)), f"{plan} present")

    # damaging move count in pools with no 1 AP is reported by the sim; here just confirm the three ids are the only powered 1 AP rows
    add("C49", all(mid in by_id for mid in ("baseline_jab", "rapid_strike", "lean_hit")),
        "the three live powered 1 AP moves are in Moves.csv")

    # D-11 recharge semantics still described as authored 2
    n, line, _ = find(master, "RechargeTurns = 2")
    add("C50", n is not None, f"{master}:{n} authored RechargeTurns = 2 is the 1-turn skip" if n else "recharge sentence missing")

    # crystal focus text still says At 0 AP while ungated
    ln, row = by_id["crystal_focus"]
    add("C51", "At 0 AP" in (row.get("Description") or ""),
        f"Docs/Specs/Combat/Data/Moves.csv:{ln} crystal_focus description says At 0 AP and SelectionPolicy is blank")

    # no double_spend in scripts
    ds_hits = []
    for dirpath, _, files in os.walk(os.path.join(SNAP, "Assets")):
        for fn in files:
            if not fn.endswith((".cs", ".csv", ".asset")):
                continue
            p = os.path.join(dirpath, fn)
            try:
                text = open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            if "double_spend_guard" in text or "lossless_spark" in text or "core_drill" in text:
                ds_hits.append(os.path.relpath(p, SNAP))
                if len(ds_hits) > 8:
                    break
    add("C52", not ds_hits, f"snapshot Assets contain no double_spend_guard / lossless_spark / core_drill ({ds_hits or 'none'})")

    passed = sum(1 for c in CLAIMS if c["ok"])
    failed = len(CLAIMS) - passed
    payload = {
        "snap": SNAP,
        "passed": passed,
        "failed": failed,
        "total": len(CLAIMS),
        "claims": CLAIMS,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print(f"CHECKS {passed} PASS / {failed} FAIL / {len(CLAIMS)} total")
    for c in CLAIMS:
        if not c["ok"]:
            print(f"  FAIL {c['id']} {c['detail']}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
