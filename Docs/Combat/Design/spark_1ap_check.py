#!/usr/bin/env python3
"""PROPOSAL audit for D-10 1 AP sparks.

Reads the snapshot at CB_SNAP (default /tmp/chainbound_snap). Prints tagged
lines. Does not modify the snapshot. Fight-length lines come from
spark_1ap_sim.py, which this script runs at the end.
"""
from __future__ import annotations

import csv
import math
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

SNAP = Path(os.environ.get("CB_SNAP", "/tmp/chainbound_snap"))
os.environ["CB_SNAP"] = str(SNAP)
sys.path.insert(0, str(SNAP / "Docs/Combat/Design"))

import move_cost_curve_v3_check as v3  # noqa: E402
import move_cost_curve_v4_check as v4  # noqa: E402

TYPES = ["None", "Node", "Gas", "Block", "Encrypted", "Burned", "Frozen", "Forked",
         "Mined", "Staked", "Compressed", "Bot", "Glitched", "Shard", "Meme"]
RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
RANK = {name: i for i, name in enumerate(RARITY)}

# PROPOSAL ship list. Shape is the decided D-10 roster. Numbers are PROPOSAL.
SHIP = [
    # id, name, type, rarity, cat, power, hits, acc, prior, pct, contact note
    ("packed_shot", "Packed Shot", "Compressed", "Uncommon", "DamagingRanged", 19, 1, 95, False, 0.0),
    ("ember_flick", "Ember Flick", "Burned", "Common", "DamagingRanged", 17, 1, 95, False, 0.0),
    ("splinter_shot", "Splinter Shot", "Shard", "Uncommon", "DamagingRanged", 19, 1, 95, False, 0.0),
    ("stake_tap", "Stake Tap", "Staked", "Common", "DamagingMelee", 17, 1, 95, False, 0.0),
    ("quick_shot", "Quick Shot", "None", "Common", "DamagingRanged", 16, 1, 95, False, 0.0),
    ("twin_tap", "Twin Tap", "None", "Common", "DamagingMelee", 8, 2, 95, False, 0.0),
    ("core_drill", "Core Drill", "Mined", "Epic", "DamagingMelee", 0, 1, 95, False, 0.10),
]
COSTED = {
    "packed_shot": 16, "ember_flick": 16, "splinter_shot": 16, "stake_tap": 16,
    "quick_shot": 16, "twin_tap": 8,
}
# If pools are reopened. Each row replaces one filled move. PROPOSAL, not the ship set.
SWAPS = [
    ("cinislug", "baseline_shot", "ember_flick"),
    ("rattlestake", "baseline_thrust", "stake_tap"),
    ("marrowhead", "baseline_snipe", "splinter_shot"),
    ("humpacked", "zipped_strikes", "packed_shot"),
    ("minefolk", "baseline_shot", "core_drill"),
    ("kodiax", "baseline_slam", "core_drill"),
]


def find_line(path: Path, needle: str):
    text = path.read_text(encoding="utf-8", errors="replace").splitlines()
    for i, line in enumerate(text, 1):
        if needle in line:
            return i
    return None


def num(row, key):
    try:
        return float(row.get(key) or 0)
    except ValueError:
        return 0.0


def load_moves():
    path = SNAP / "Docs/Specs/Combat/Data/Moves.csv"
    out = {}
    with path.open(newline="", encoding="utf-8") as handle:
        for i, row in enumerate(csv.DictReader(handle), start=2):
            mid = (row.get("MoveId") or "").strip()
            if not mid or mid.startswith("#"):
                continue
            row["_line"] = i
            out[mid] = row
    return out


def load_pools():
    path = SNAP / "Docs/Specs/Combat/Data/SpeciesMovePools.csv"
    pools = {}
    with path.open(newline="", encoding="utf-8") as handle:
        for i, row in enumerate(csv.DictReader(handle), start=2):
            sid = (row.get("SpeciesId") or "").strip()
            if not sid or sid.startswith("#"):
                continue

            def spl(key):
                return [p for p in (row.get(key) or "").split("|") if p]

            pools[sid] = {
                "learn": spl("LearnableMoves"),
                "excl": spl("ExclusiveMoves"),
                "flag": (row.get("FlagshipMove") or "").strip(),
                "off": spl("OffTypeMoves"),
                "line": i,
            }
    return pools


def load_species():
    return {s["id"]: s for s in v4.load_species(SNAP)}


def blank(row):
    return (
        num(row, "Power") <= 0
        and not (row.get("StatusEffects") or "").strip()
        and not (row.get("StageChanges") or "").strip()
        and not (row.get("UtilityEffects") or "").strip()
        and not (row.get("HealPercentMaxHP") or "").strip()
        and not (row.get("DamageOverrideAttackStat") or "").strip()
        and num(row, "ConditionalDamageMultiplier") == 0
    )


def holders_of(pools):
    hold = defaultdict(list)
    for sid, pool in pools.items():
        for mid in pool["learn"]:
            role = "flag" if mid == pool["flag"] else "learn"
            hold[mid].append(f"{sid}:{role}")
        for mid in pool["excl"]:
            if mid not in pool["learn"]:
                role = "flag" if mid == pool["flag"] else "excl"
                hold[mid].append(f"{sid}:{role}")
    return hold


def round_half_up(x):
    return int(math.floor(x + 0.5))


def drill_hit(hp, pct=0.10, acc=95, mitigation=0.0):
    raw = pct * hp
    mitigated = raw * (1.0 - mitigation)
    landed = max(1, round_half_up(mitigated))
    return landed, landed * (acc / 100.0)


def price_power(power, cat, board, hits, acc):
    move = {
        "cat": cat,
        "contact": "Contact" if cat == "DamagingMelee" else "Projectile",
        "override": False,
        "atk_stat": "",
    }
    atk, defn = v3.attack_pair(move, board)
    one = v3.expected_one_hit(power, atk, defn, acc)
    per_cast = one * hits
    return per_cast, per_cast / 1.0, atk, defn


def band_check(species, moves, pools, sid, ids, flag):
    """Wild 3+1+strict-signature. ids is the five-move learn list."""
    sp = species[sid]
    body = sp["rarity"]
    if sp["id"] in ("ghost", "cofi_lootwak"):
        return "skip", "outside the band"
    ranks = []
    missing = []
    for mid in ids:
        row = moves.get(mid)
        if row is None:
            missing.append(mid)
            continue
        ranks.append((RANK[row["Rarity"]], mid, row["Rarity"], row["BaseType"]))
    if missing:
        return False, "missing " + ",".join(missing)
    if sp["starter"]:
        # The signature is often exclusive, so it is not in the learn list.
        # The starter rule is unique top rarity across learn + exclusive.
        extra = []
        for mid in pools[sid]["excl"]:
            if mid not in ids:
                extra.append(mid)
        for mid in extra:
            row = moves.get(mid)
            if row is None:
                missing.append(mid)
                continue
            ranks.append((RANK[row["Rarity"]], mid, row["Rarity"], row["BaseType"]))
        if missing:
            return False, "missing " + ",".join(missing)
        top = max(r for r, *_ in ranks)
        tops = [m_ for r, m_, *_ in ranks if r == top]
        ok = len(tops) == 1 and tops[0] == flag
        return ok, f"starter unique-top flag={flag} tops={tops} rank={RARITY[top]}"
    if len(ranks) != 5:
        return False, f"count {len(ranks)} != 5"
    sig = [t for t in ranks if t[1] == flag]
    if len(sig) != 1:
        return False, f"flag {flag} not in learn list"
    nonsig = [t for t in ranks if t[1] != flag]
    sig_rank = sig[0][0]
    sig_ok = sig_rank > max(t[0] for t in nonsig)
    low = [t[1] for t in nonsig if t[0] <= body]
    step = [t[1] for t in nonsig if t[0] == body + 1]
    high = [t[1] for t in nonsig if t[0] > body + 1]
    ok = sig_ok and not high and len(low) >= 3 and len(step) <= 1 and len(nonsig) == 4
    return ok, (
        f"body={RARITY[body]} sig={sig[0][2]} sig_ok={sig_ok} "
        f"low={len(low)} step={step or '-'} high={high or '-'}"
    )


def proposed_rank(mid):
    for row in SHIP:
        if row[0] == mid:
            return RANK[row[3]], row[3]
    return None


def ap_ladder():
    """One action, regen +2, cap 10, start at 0. PROPOSAL arithmetic, not a fight."""
    ap = 0
    ends = []
    for _turn in range(1, 11):
        ap = min(10, ap + 2)
        ap -= 1
        ends.append(ap)
    return ends


def engine_facts():
    root = SNAP
    facts = [
        ("DamageCalculator.cs", "float baseDamage = power * (atk / def)", "formula"),
        ("DamageCalculator.cs", "float critRate = tuning.baseCritChanceOverride > 0f", "crit_override"),
        ("DamageCalculator.cs", ": 0.0625f;", "crit_base"),
        ("CombatConstants.cs", "AP_PER_TURN = 2", "regen"),
        ("CombatConstants.cs", "AP_CAP = 10", "cap"),
        ("CombatConstants.cs", "CRIT_MULTIPLIER_DEFAULT = 1.5f", "crit_mult"),
        ("CombatConstants.cs", "SIGNATURE_DRAINED_REGEN_CUT = 1", "drained_cut"),
        ("CombatResolverConfig_Default.asset", "randomRollMin: 0.85", "roll_min"),
        ("CombatResolverConfig_Default.asset", "randomRollMax: 1", "roll_max"),
        ("CombatResolverConfig_Default.asset", "enableStab: 0", "stab"),
        ("CombatResolverConfig_Default.asset", "mitigationFloor: 0.1", "floor"),
        ("CombatResolverConfig_Default.asset", "chemistryAdvantageFactor: 1.2", "chem_adv"),
        ("CombatApService.cs", "target.currentAP = Math.Max(0, target.currentAP - amount);", "drain_floor"),
        ("CombatActionEligibilityService.cs", "adjusted = move.apCost <= 0 ? Math.Max(0, adjusted) : Math.Max(1, adjusted);", "cost_floor"),
        ("CombatResolver.cs", "Execution order: swaps → priority block → normal combat → capture", "phase_order"),
        ("CombatResolver.cs", "return b.speed.CompareTo(a.speed);", "speed_desc"),
        ("ChainlingInstance.cs", "return (2f + stage) / 2f;", "stage_up"),
        ("StatusProcessor.cs", "public void TickRechargeWhileBenched", "bench_recharge"),
        ("TypeChemistryMatrixSO.cs", "case ChainlingType.Bot: output = Output(StatusId.Drained", "bot_sig"),
        ("TypeChemistryMatrixSO.cs", "Returns false for Meme and unknown types", "meme_none"),
        ("TypeChemistryMatrixSO.cs", "case ChainlingType.Mined: output = Output(StatusId.Pumped, ChemistryRecipient.Attacker", "mined_sig"),
        ("TypeChemistryMatrixSO.cs", "case ChainlingType.Burned: output = Output(StatusId.Rugged", "burned_sig"),
        ("TypeChemistryMatrixSO.cs", "case ChainlingType.Gas: output = Output(StatusId.Taxed", "gas_sig"),
        ("TypeChemistryMatrixSO.cs", "case ChainlingType.Frozen: output = Output(StatusId.Slowed", "frozen_sig"),
        ("TypeChemistryMatrixSO.cs", "case ChainlingType.Glitched: output = Output(StatusId.Exposed", "glitch_sig"),
        ("TypeChemistryMatrixSO.cs", "case ChainlingType.Staked: output = Output(StatusId.Drip", "staked_sig"),
        ("TypeChemistryMatrixSO.cs", "case ChainlingType.Compressed: output = Output(StatusId.Discount", "compressed_sig"),
    ]
    roots = {
        "DamageCalculator.cs": root / "Assets/Scripts/Combat/Runtime/Engine/DamageCalculator.cs",
        "CombatConstants.cs": root / "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs",
        "CombatResolverConfig_Default.asset": root / "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset",
        "CombatApService.cs": root / "Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs",
        "CombatActionEligibilityService.cs": root / "Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs",
        "CombatResolver.cs": root / "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs",
        "ChainlingInstance.cs": root / "Assets/Scripts/Combat/Runtime/Data/ChainlingInstance.cs",
        "StatusProcessor.cs": root / "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs",
        "TypeChemistryMatrixSO.cs": root / "Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs",
    }
    for fname, needle, tag in facts:
        line = find_line(roots[fname], needle)
        print(f"ENGINE {tag} {fname}:{line} ok={line is not None}")


def inventory():
    moves = load_moves()
    pools = load_pools()
    species = load_species()
    hold = holders_of(pools)
    print(f"AUDIT moves={len(moves)} pools={len(pools)} species={len(species)}")

    damaging_1 = []
    ap0 = []
    ap1 = []
    for row in moves.values():
        ap = int(num(row, "APCost"))
        if ap == 0:
            ap0.append(row)
        elif ap == 1:
            ap1.append(row)
        if row["Category"] in ("DamagingMelee", "DamagingRanged") and ap == 1 and num(row, "Power") > 0:
            damaging_1.append(row)
    print(f"AUDIT ap0={len(ap0)} ap1={len(ap1)} damaging_1ap={len(damaging_1)}")
    for row in sorted(damaging_1, key=lambda r: r["MoveId"]):
        prior = "PRIOR" if "PRIOR" in (row.get("Tags") or "") or "PRIO" in (row.get("Tags") or "") else "no"
        where = ",".join(hold.get(row["MoveId"], ["CANDY"]))
        print(
            f"AUDIT_DMG1 L{row['_line']} {row['MoveId']} {row['BaseType']} {row['Rarity']} "
            f"pwr={int(num(row, 'Power'))} acc={int(num(row, 'Accuracy'))} "
            f"hits={row['HitMin']}-{row['HitMax']} {prior} {where}"
        )

    by_type = defaultdict(lambda: {"0": 0, "1": 0, "dmg1": 0})
    for row in ap0:
        by_type[row["BaseType"]]["0"] += 1
    for row in ap1:
        by_type[row["BaseType"]]["1"] += 1
        if row["Category"] in ("DamagingMelee", "DamagingRanged") and num(row, "Power") > 0:
            by_type[row["BaseType"]]["dmg1"] += 1
    for t in TYPES:
        rec = by_type[t]
        print(f"AUDIT_TYPE {t} ap0={rec['0']} ap1={rec['1']} damaging_1ap={rec['dmg1']}")

    blanks = [r for r in moves.values() if blank(r)]
    dmg_blank = [r for r in blanks if r["Category"] in ("DamagingMelee", "DamagingRanged")]
    print(f"AUDIT blank_payload={len(blanks)} blank_damaging={len(dmg_blank)}")
    for row in sorted(blanks, key=lambda r: (r["Category"], r["MoveId"])):
        where = ",".join(hold.get(row["MoveId"], ["CANDY"]))
        print(
            f"AUDIT_BLANK L{row['_line']} {row['MoveId']} {row['Category']} {row['BaseType']} "
            f"{row['Rarity']} ap={int(num(row, 'APCost'))} {where}"
        )

    # Pools and the rarity band.
    for sid in sorted(pools):
        sp = species[sid]
        pool = pools[sid]
        ok, note = band_check(species, moves, pools, sid, pool["learn"], pool["flag"])
        print(
            f"BAND {sid} type={TYPES[sp['type_i']]} body={RARITY[sp['rarity']]} "
            f"starter={int(sp['starter'])} n={len(pool['learn'])} flag={pool['flag']} "
            f"ok={ok} {note}"
        )
        for mid in pool["learn"]:
            row = moves.get(mid)
            if not row:
                continue
            typed = row["BaseType"] not in ("None", TYPES[sp["type_i"]])
            if typed:
                print(f"BAND_OFFTYPE {sid} {mid} moveType={row['BaseType']} speciesType={TYPES[sp['type_i']]}")
        has_dmg1 = False
        for mid in pool["learn"] + pool["excl"]:
            row = moves.get(mid)
            if not row:
                continue
            if row["Category"] in ("DamagingMelee", "DamagingRanged") and int(num(row, "APCost")) == 1 and num(row, "Power") > 0:
                has_dmg1 = True
        if sid not in ("ghost",):
            print(f"POOL_DMG1 {sid} has={has_dmg1}")

    # Proposed swaps against the band. PROPOSAL only.
    for sid, drop, add in SWAPS:
        ids = list(pools[sid]["learn"])
        if drop not in ids:
            print(f"SWAP {sid} drop={drop} add={add} ok=False reason=drop_missing")
            continue
        ids = [add if i == drop else i for i in ids]
        # Temporarily inject the proposal into a fake move map.
        fake = dict(moves)
        pr = proposed_rank(add)
        if add not in fake and pr is not None:
            rarity_name = RARITY[pr[0]]
            type_name = next(r[2] for r in SHIP if r[0] == add)
            fake[add] = {
                "Rarity": rarity_name, "BaseType": type_name, "MoveId": add,
                "Category": "DamagingMelee", "APCost": "1", "Power": "1",
            }
        ok, note = band_check(species, fake, pools, sid, ids, pools[sid]["flag"])
        print(f"SWAP {sid} drop={drop} add={add} ok={ok} {note}")

    return moves, pools, species


def pricing(species):
    playable = [s for s in species.values() if s["id"] not in ("ghost", "cofi_lootwak") and s["hp"] > 0]
    board_mid = v4.median_board(playable, "mid")
    board_late = v4.median_board(playable, "late")
    print(
        "BOARD mid "
        + " ".join(f"{k}={board_mid[k]}" for k in ("hp", "core", "ma", "md", "ra", "rd", "spd"))
    )
    print(
        "BOARD late "
        + " ".join(f"{k}={board_late[k]}" for k in ("hp", "core", "ma", "md", "ra", "rd", "spd"))
    )
    moves = load_moves()
    pools = load_pools()
    in_pool = set()
    for pool in pools.values():
        in_pool.update(pool["learn"])
        in_pool.update(pool["excl"])

    priced = []
    for row in moves.values():
        if row["Category"] not in ("DamagingMelee", "DamagingRanged"):
            continue
        power = num(row, "Power")
        ap = num(row, "APCost")
        if power <= 0 or ap <= 0:
            continue
        hits = (num(row, "HitMin") + num(row, "HitMax")) / 2.0
        acc = num(row, "Accuracy") or 100
        per, _vpa, atk, defn = price_power(power, row["Category"], board_mid, hits, acc)
        foes = 2.0 if row["Targeting"] in ("AllEnemies", "Field") else 1.0
        gross = per * foes
        vpa = gross / ap
        learn = row["MoveId"] in in_pool and row["BaseType"] not in ("None", "Meme")
        priced.append((row, per, gross, vpa, learn, atk, defn))
        if int(ap) == 1:
            print(
                f"PRICE_LIVE {row['MoveId']} per_cast={per:.2f} gross={gross:.2f} "
                f"vpa={vpa:.2f} learn_typed={learn} atk={atk:.0f} def={defn:.0f}"
            )

    def med(pred):
        vals = [vpa for row, per, gross, vpa, learn, *_ in priced if pred(row, learn)]
        if not vals:
            return None, 0
        vals.sort()
        return vals[len(vals) // 2], len(vals)

    for ap in (1, 2, 3, 4):
        k, n = med(lambda row, learn, ap=ap: learn and int(num(row, "APCost")) == ap)
        print(f"MEDIAN learnable_typed ap={ap} vpa={k} n={n}")
    k2, n2 = med(lambda row, learn: learn and int(num(row, "APCost")) == 2)
    print(f"MEDIAN_2AP {k2} n={n2}")

    for spec in SHIP:
        mid, name, typ, rar, cat, power, hits, acc, _prior, pct = spec
        if pct:
            landed, expect = drill_hit(board_mid["hp"], pct, acc)
            landed_l, expect_l = drill_hit(board_late["hp"], pct, acc)
            ice, ice_e = drill_hit(board_mid["hp"], pct, acc, 0.40)
            ember, ember_e = drill_hit(board_mid["hp"], pct, acc, 0.50)
            print(
                f"PRICE_SHIP {mid} pct={pct} mid_hp={board_mid['hp']} hit={landed} "
                f"expect={expect:.2f} late_hp={board_late['hp']} hit={landed_l} expect={expect_l:.2f} "
                f"ice40_expect={ice_e:.2f} ember50_expect={ember_e:.2f}"
            )
            continue
        per, vpa, atk, defn = price_power(power, cat, board_mid, hits, acc)
        per_c = per
        if mid in COSTED and COSTED[mid] != power:
            per_c, vpa_c, _, _ = price_power(COSTED[mid], cat, board_mid, hits, acc)
        else:
            vpa_c = vpa
        flag = "over_2ap_median" if k2 and vpa > k2 + 1e-9 else "at_or_under_2ap_median"
        print(
            f"PRICE_SHIP {mid} {typ} {rar} per_cast={per:.2f} vpa={vpa:.2f} "
            f"costed_vpa={vpa_c:.2f} vs_2ap={flag} atk={atk:.0f} def={defn:.0f}"
        )

    # Named bodies, package N, for the drill comparison.
    for sid in ("keyper", "blockwyrm", "humpacked"):
        for band, label in (("mid", "C2"), ("late", "late")):
            st = v4.body_stats(species[sid], "late" if band == "late" else "mid")
            jab, _, _, _ = price_power(16, "DamagingMelee", {"ma": st["ma"], "md": st["md"], "ra": st["ra"], "rd": st["rd"]}, 1, 95)
            # price_power uses attack_pair which needs cat. board keys ma/md. jab used melee.
            lean, _, _, _ = price_power(25, "DamagingMelee", {"ma": st["ma"], "md": st["md"], "ra": st["ra"], "rd": st["rd"]}, 1, 95)
            strike, _, _, _ = price_power(30, "DamagingMelee", {"ma": st["ma"], "md": st["md"], "ra": st["ra"], "rd": st["rd"]}, 1, 95)
            d_hit, d_exp = drill_hit(st["hp"], 0.10, 95)
            print(
                f"BODY {sid} {label} hp={st['hp']} core={st['core']} "
                f"ma={st['ma']} md={st['md']} ra={st['ra']} rd={st['rd']} spd={st['spd']} "
                f"jab_cast={jab:.2f} lean_cast={lean:.2f} striker_cast={strike:.2f} "
                f"drill10_hit={d_hit} drill10_expect={d_exp:.2f}"
            )

    ends = ap_ladder()
    print("LADDER always_spark_end_ap " + " ".join(str(x) for x in ends))
    print("LADDER note one_action regen=2 cost=1 cap=10 start=0 first_end=" + str(ends[0]))
    # Taxed: 1 AP move becomes max(1, 1+1)=2. 0 AP becomes max(0, 0+1)=1. From the cost line.
    print("LADDER taxed_on_1ap_cost=2 taxed_on_0ap_cost=1 decided_0ap_exemption_not_in_cost_line")
    # Leak arithmetic, turn start, bar was 0 at end of previous turn.
    print("LADDER leak_full regen2_minus2=0 spark_needs_1 illegal")
    print("LADDER leak_guard regen2_minus1=1 spark_legal")
    print("LADDER faster_tax bar2_minus1=1 selected_spark_still_pays selected_2ap_fizzles")


def main():
    print(f"SNAP {SNAP}")
    engine_facts()
    _moves, _pools, species = inventory()
    pricing(species)
    print("SIM_BEGIN")
    import spark_1ap_sim
    spark_1ap_sim.main()
    print("SIM_END")


if __name__ == "__main__":
    main()
