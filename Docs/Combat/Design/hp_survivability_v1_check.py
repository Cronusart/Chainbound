#!/usr/bin/env python3
"""Re-verify HP_SURVIVABILITY_V1 claims against the snapshot.

Prints PASS or FAIL per claim id, with file:line or CSV row.
Updates the TALLY line in HP_SURVIVABILITY_V1.md when that file sits
next to this script.

Usage:
  python3 hp_survivability_v1_check.py [SNAPSHOT] [ARTIFACT_DIR]
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

SNAPSHOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/hp_work/snapshot")
ART = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/opt/cursor/artifacts")

sys.path.insert(0, str(ART))
import hp_survivability_v1_sim as sim  # noqa: E402


RESULTS = []


def record(cid, ok, detail):
    RESULTS.append((cid, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'} {cid} {detail}")


def find_line(rel, pattern):
    path = SNAPSHOT / rel
    text = path.read_text(encoding="utf-8", errors="replace")
    for i, line in enumerate(text.splitlines(), start=1):
        if re.search(pattern, line):
            return f"{rel}:{i}", line.strip()
    return f"{rel}:?", ""


def expect_line(cid, rel, pattern, must_contain):
    loc, line = find_line(rel, pattern)
    ok = bool(line) and all(bit in line for bit in must_contain)
    record(cid, ok, f"{loc} :: {line[:160]}")


def main():
    root = SNAPSHOT
    species = sim.parse_species(root)
    moves = sim.parse_moves(root)
    pools = sim.parse_pools(root)
    body = sim.playable(species)
    bosses = [s for s in species if s["boss"]]
    ghosts = [s for s in species if s["ghost"]]

    record("HP-SPECIES-COUNT", len(species) == 19 and len(body) == 17 and len(bosses) == 1 and len(ghosts) == 1,
           f"assets={len(species)} playable={len(body)} bosses={len(bosses)} ghosts={len(ghosts)}")

    by = {s["id"]: s for s in species}
    record("HP-GHOST", by["ghost"]["hp"] == 0 and not by["ghost"]["boss"],
           "Ghost.asset baseMaxHP 0, not flagged boss")
    record("HP-BOSS", by["cofi_lootwak"]["boss"] and by["cofi_lootwak"]["hp"] == 168
           and by["cofi_lootwak"]["id"] == "cofi_lootwak",
           "CofiLootwak.asset HP 168 and boss flag from design text")

    hp_min = min(s["hp"] for s in body)
    hp_max = max(s["hp"] for s in body)
    record("HP-RANGE", hp_min == 102 and hp_max == 168 and by["keyper"]["hp"] == 102 and by["blockwyrm"]["hp"] == 168,
           f"playable HP {hp_min}..{hp_max}")

    # Value taper, independent of sim.bonus_value, written out here.
    def value_pct(hp):
        return 36 - 8 * (hp - hp_min) / (hp_max - hp_min)

    keyper_new = int(round(102 * (1 + value_pct(102) / 100)))
    wyrm_new = int(round(168 * (1 + value_pct(168) / 100)))
    record("HP-TAPER-ENDS", abs(value_pct(102) - 36) < 1e-9 and abs(value_pct(168) - 28) < 1e-9
           and keyper_new == 139 and wyrm_new == 215,
           f"keyper {value_pct(102):.2f}% -> {keyper_new}, blockwyrm {value_pct(168):.2f}% -> {wyrm_new}")

    taper = sim.apply_taper(species, "value", 36, 28)
    tby = {r["id"]: r for r in taper}
    mismatch = [r["id"] for r in taper if r["new_hp"] != int(round(r["hp"] * (1 + value_pct(r["hp"]) / 100)))]
    record("HP-TAPER-ALL", not mismatch and tby["keyper"]["new_hp"] == 139 and tby["blockwyrm"]["new_hp"] == 215,
           f"mismatches={mismatch or 'none'}")

    rank = sim.apply_taper(species, "rank", 36, 28)
    max_abs = max(abs(tby[r["id"]]["new_hp"] - r["new_hp"]) for r in rank)
    record("HP-RANK-DELTA", max_abs <= 3, f"max abs HP delta value-vs-rank = {max_abs}")

    # Cycle HP. 5% of base, round half to even. IV not included.
    record("HP-CYCLE-MATH",
           sim.progressed_hp(100, 1, 0) == 105
           and sim.progressed_hp(100, 3, 0) == 115
           and sim.progressed_hp(120, 3, 0) == 138
           and sim.progressed_hp(100, 3, 3) == 130
           and sim.progressed_stat(50, 3, 0) == 53,
           "cycle auto/pick match ChainlingProgressionUtility tests (100->5, 120*0.05*3=18)")

    # Damage golden, written from the formula, not from hit_damage.
    # floor((46 * 1 * 0.925) + 1) = floor(43.55) = 43
    power, atk, defn, roll = 46, 50.0, 50.0, 0.925
    raw = (power * (atk / defn) * 1.0 * roll) + 1.0
    golden = max(1, math.floor(raw))
    got = sim.hit_damage(power, atk, defn, roll=roll)
    record("HP-FORMULA-GOLDEN", golden == 43 and got == golden,
           f"hand floor({raw:.4f})={golden} sim={got}")

    # Crit multiplies after the +1. floor((46*1 + 1) * 1.5) at roll 1 = floor(70.5) = 70
    raw_c = ((power * 1.0 * 1.0) + 1.0) * 1.5
    golden_c = max(1, math.floor(raw_c))
    got_c = sim.hit_damage(power, atk, defn, roll=1.0, crit=True)
    record("HP-CRIT-GOLDEN", golden_c == 70 and got_c == golden_c,
           f"hand floor({raw_c:.4f})={golden_c} sim={got_c}")

    # 3 hits of 43 into HP 124 is turn 3 for a 2 AP move.
    schedule = sim.casts_schedule(2, 0, max_turns=8)
    ko = sim.ko_from_casts(124, 43, schedule)
    record("HP-TTK-GOLDEN", schedule[:4] == [1, 2, 3, 4] and ko["casts"] == 3 and ko["turn"] == 3 and not ko["one_shot"],
           f"schedule {schedule[:4]} ko {ko}")

    # 4 AP first cast is turn 2.
    schedule4 = sim.casts_schedule(4, 0, max_turns=6)
    record("HP-AP-SCHEDULE", schedule4[:2] == [2, 4], f"4 AP casts on turns {schedule4[:2]}")

    dmg = [m for m in moves if m["cat"] in ("DamagingMelee", "DamagingRanged") and m["power"] > 0 and not m["boss"]]
    record("HP-N-DAMAGING", len(dmg) == 81, f"non-boss damaging moves {len(dmg)}")
    record("HP-BOSS-MOVE", sum(1 for m in moves if m["boss"]) == 1 and any(m["id"] == "grind_tax" and m["boss"] for m in moves),
           "only grind_tax carries BOSS_ONLY")

    hop = pools.get("hopoch", {})
    record("HP-POOL", "status_resistance" in hop.get("learn", []) and "stake_heal" not in hop.get("learn", []),
           f"SpeciesMovePools.csv hopoch learn={hop.get('learn')}")

    # Source lines.
    expect_line("HP-FORMULA", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
                r"PROGRESSION_DAMAGE_FACTOR", ["= 1f"])
    expect_line("HP-STAB-CONST", "Assets/Scripts/Combat/Runtime/ScriptableObjects/CombatResolverConfigSO.cs",
                r"enableStab", ["false"])
    expect_line("HP-CYCLE", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
                r"CYCLE_AUTO_HP_PERCENT", ["0.05f"])
    expect_line("HP-CYCLE-PICK", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
                r"CYCLE_PICK_HP_PERCENT", ["0.05f"])
    expect_line("HP-STARS", "Assets/Scripts/Combat/Runtime/Data/ChainlingProgressionUtility.cs",
                r"return 1f;", [])
    expect_line("HP-EFFECTIVE", "Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs",
                r"EffectiveMaxHP =>", ["ComputeEffectiveStat"])
    expect_line("HP-DUR", "Assets/Scripts/Combat/Runtime/Services/PassiveMaxHpUtility.cs",
                r"baseMaxHP \* clamped", [])
    expect_line("HP-DUR-CAP", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
                r"MAX_PASSIVE_MAX_HP_BONUS_PERCENT", ["0.50f"])
    expect_line("HP-IV", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
                r"IV_MIN", ["-5"])
    expect_line("HP-AP", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
                r"AP_PER_TURN", ["= 2"])
    expect_line("HP-CRIT", "Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs",
                r"0\.0625f", [])
    expect_line("HP-ADDITIVE", "Assets/Scripts/Combat/Runtime/Data/MoveResolveProfile.cs",
                r"additiveDamageConstant", ["1f"])
    expect_line("HP-FLOOR", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
                r"MITIGATION_FLOOR", ["0.10f"])
    expect_line("HP-PCT-KINDLED", "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs",
                r"Kindled burns", ["0.06f"])
    expect_line("HP-PCT-LEAK", "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
                r"EffectiveMaxHP \* 0\.10f", [])
    expect_line("HP-PCT-DRIP", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
                r"DRIP_HEAL_PERCENT_MAX_HP", ["0.06f"])
    expect_line("HP-PCT-CASCADE", "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
                r"CASCADE_FAILURE_MAX_HP_DAMAGE", ["0.25f"])
    expect_line("HP-CAPTURE", "Assets/Scripts/Combat/Runtime/Engine/CaptureRateCalculator.cs",
                r"1\.0f - hpRatio", [])
    expect_line("HP-PASSIVE-PATIENCE", "Docs/Specs/Combat/Data/Moves.csv",
                r"^patience_passive,", ["Def +1"])
    expect_line("HP-PASSIVE-LEDGER", "Docs/Specs/Combat/Data/Moves.csv",
                r"^immutable_ledger,", ["20% less"])
    expect_line("HP-CONFIG-ASSET", "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset",
                r"progressionDamageFactor:", ["1"])
    expect_line("HP-CONFIG-STAB", "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset",
                r"enableStab:", ["0"])

    # Report machine block must match a fresh build of the same functions' headline inputs
    # plus the golden figures above. Full build is the sim; we re-read the block and
    # recompute the cheap identities, then rebuild edges that the block publishes.
    report_path = ART / "HP_SURVIVABILITY_V1.md"
    report = report_path.read_text(encoding="utf-8") if report_path.exists() else ""
    block = {}
    in_block = False
    for line in report.splitlines():
        if line.startswith("```") and in_block:
            break
        if line.strip() == "```" and not in_block:
            # first fence after the machine heading; accept any fence that holds HP- keys
            continue
        if line.startswith("HP-"):
            k, v = line.split("=", 1)
            block[k] = v
    record("HP-REPORT-BLOCK", len(block) >= 10, f"keys={len(block)}")

    data = sim.build(root)
    fresh = {
        "HP-TTK-MIDLATE-BARE-WITHIN2": f"{data['summary']['early|bare|midlate']['within_2']:.4f}",
        "HP-TTK-MIDLATE-POTENCY-WITHIN2": f"{data['summary']['early|potency|midlate']['within_2']:.4f}",
        "HP-TTK-MIDLATE-LOADED-WITHIN2": f"{data['summary']['early|loaded|midlate']['within_2']:.4f}",
        "HP-TTK-EARLY-BARE-WITHIN2": f"{data['summary']['early|bare|early']['within_2']:.4f}",
        "HP-TTK-RARE2-TURN": str(data["alts"]["current"]["rare2"]["median_turn"]),
        "HP-TTK-TAPER-RARE2-TURN": str(data["alts"]["taper_median_pct"]["rare2"]["median_turn"]),
        "HP-TTK-TAPER-MIDLATE-WITHIN2": f"{data['alts']['taper_median_pct']['midlate']['within_2']:.4f}",
        "HP-TTK-DMG67-RARE2-TURN": str(data["damage_scales"]["67"]["rare2"]["median_turn"]),
        "HP-SPECIES-PLAYABLE": str(data["formula"]["n_playable"]),
        "HP-SPECIES-MIN": str(data["focus"]["hp_min"]),
        "HP-SPECIES-MAX": str(data["focus"]["hp_max"]),
        "HP-MEDIAN-HP": str(data["formula"]["median_hp"]),
        "HP-N-DAMAGING": str(data["formula"]["n_damaging"]),
        "HP-BOSS-COUNT": str(len(data["bosses"])),
        "HP-RANK-MAX-ABS-DELTA": str(max(abs(x["hp_delta"]) for x in data["rank_compare"])),
        "HP-TTK-SKEW-BARE-WITHIN2": f"{data['edges']['skew_bare']['midlate']['within_2']:.4f}",
        "HP-TTK-SKEW-LOADED-WITHIN2": f"{data['edges']['skew_loaded']['midlate']['within_2']:.4f}",
        "HP-TTK-CRIT-ONE-SHOTS": str(data["edges"]["median_crit"]["one_shot_n"]),
        "HP-SELF-TURN2": str(data["edges"]["self_turn2"]),
        "HP-SELF-TURN2-AFTER": str(data["edges"]["self_turn2_after"]),
    }
    bad = [k for k, v in fresh.items() if block.get(k) != v]
    record("HP-TTK", not bad, "report machine block matches a fresh build" if not bad else f"drift {bad[:6]}")

    # Median HP identity, independent: sorted playable, middle of 17 is index 8.
    ordered = sorted(s["hp"] for s in body)
    record("HP-MEDIAN", ordered[8] == 124 and int(data["formula"]["median_hp"]) == 124,
           f"sorted[8]={ordered[8]} reported={data['formula']['median_hp']}")

    passed = sum(1 for _, ok, _ in RESULTS if ok)
    failed = sum(1 for _, ok, _ in RESULTS if not ok)
    tally = f"TALLY: {passed} PASS / {failed} FAIL ({passed + failed} claims)"
    print(tally)
    if report_path.exists():
        updated = re.sub(r"TALLY:.*", tally, report)
        if updated == report and "TALLY:" not in report:
            updated = report.rstrip() + "\n\n" + tally + "\n"
        report_path.write_text(updated, encoding="utf-8")
        print(f"wrote tally into {report_path}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
