#!/usr/bin/env python3
"""Audit and sim for drain guards, zero-AP counterplay, and 1 AP sparks.

Parses the 2026-11-03 snapshot at CB_SNAP (default /tmp/chainbound_snapshot).
Does not modify the snapshot, the repo, or gameplay data. Prints one block
per claim and writes drain_guard_zero_ap_results.json next to this file.

Run:
  CB_SNAP=/tmp/chainbound_snapshot python3 drain_guard_zero_ap_check.py
"""
from __future__ import annotations

import csv
import json
import os
import re
import time
from collections import Counter

SNAP = os.environ.get("CB_SNAP", "/tmp/chainbound_snapshot")
os.environ["CB_SNAP"] = SNAP
HERE = os.path.dirname(os.path.abspath(__file__))
import sys
sys.path.insert(0, HERE)

import drain_guard_zero_ap_sim as sim  # noqa: E402

OUT = os.path.join(HERE, "drain_guard_zero_ap_results.json")
PACKAGES = (
    "baseline", "dsg", "ledger2", "cold", "script_cap", "escrow", "keepalive",
    "zero", "zero_plus", "sparks", "sparks_cost", "pool", "pool_drill",
    "decided", "decided_cost", "denial", "denial_counter",
)
DRAIN_SPECIES = ("keyper", "deghoul", "cinislug")


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def moves_table():
    path = os.path.join(SNAP, "Docs/Specs/Combat/Data/Moves.csv")
    rows = []
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row.get("MoveId") and not row["MoveId"].startswith("#"):
                rows.append(row)
    return {r["MoveId"]: r for r in rows}


def pool_rows():
    path = os.path.join(SNAP, "Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    out = []
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            sid = (row.get("SpeciesId") or "").strip()
            if sid and not sid.startswith("#"):
                out.append(row)
    return out


def say(tag, text):
    print(f"{tag} {text}")


def audit():
    moves = moves_table()
    claims = {}

    def put(key, value, detail):
        claims[key] = value
        say("AUDIT", f"{key}={value} | {detail}")

    leak = moves["memory_leak"]
    put("memory_leak_ap", int(float(leak["APCost"])), leak["Description"])
    put("memory_leak_recharge", int(float(leak["RechargeTurns"])), "authored RechargeTurns")
    put("memory_leak_window", leak["UtilityEffects"], "delayed AP window")
    put("memory_leak_speed", leak["StageChanges"], "self speed stage")
    put("memory_leak_is_steal", "StealAP" in (leak["UtilityEffects"] or ""), "must be false")

    tax = moves["transaction_tax"]
    put("transaction_tax_util", tax["UtilityEffects"], tax["Description"])
    put("transaction_tax_is_drain", tax["UtilityEffects"].startswith("DrainAP:1"), "D-12")
    put("transaction_tax_is_steal", "StealAP" in tax["UtilityEffects"], "must be false")
    put("transaction_tax_ap", int(float(tax["APCost"])), f"{tax['Rarity']} {tax['BaseType']}")

    pressure = moves["automated_pressure"]
    put("automated_pressure_trigger", pressure["TriggerCondition"], pressure["Description"])
    put("automated_pressure_util", pressure["UtilityEffects"], "DrainAP 1 on the actor")
    put("automated_pressure_gate", pressure["ResolveConditions"], "first target this turn")

    fee = moves["fee_collector"]
    put("fee_collector_util_empty", (fee["UtilityEffects"] or "") == "", "effect is in CombatResolver")
    put("fee_collector_category", fee["Category"], fee["Description"][:80])

    ember = moves["ember_wall"]
    put("ember_wall_util", ember["UtilityEffects"], f"ap={ember['APCost']} rech={ember['RechargeTurns']} tags={ember['Tags']}")

    skim = moves["packet_skim"]
    put("packet_skim", f"{skim['BaseType']} {skim['Rarity']} ap={skim['APCost']} {skim['UtilityEffects']}", skim["Description"])

    focus = moves["crystal_focus"]
    put("crystal_focus_policy", focus["SelectionPolicy"] or "BLANK", "real gate would be Gate")
    put("crystal_focus_condition", focus["ActiveConditionType"] or "BLANK", "real gate would be SelfStartedTurnAtZeroAp")
    put("crystal_focus_ap", int(float(focus["APCost"])), f"heal%={focus['HealPercentMaxHP']} stage={focus['StageChanges']}")
    put("crystal_focus_text", focus["Description"], "text claims a 0 AP start; fields do not")

    for mid in ("lossless_spark", "trickle_charge", "backtrace", "double_spend_guard",
                "keepalive", "packed_shot", "core_drill", "power_save", "backpressure",
                "ledger_floor", "cold_wallet", "fume_refund", "reboot_ping"):
        put(f"move_present_{mid}", mid in moves, "snapshot Moves.csv")

    one_ap = []
    zero_ap = []
    for mid, row in sorted(moves.items()):
        ap = int(float(row["APCost"] or 0))
        power = float(row["Power"] or 0)
        if row["Category"] in ("DamagingMelee", "DamagingRanged") and ap == 1 and power > 0:
            one_ap.append(f"{mid}:{row['BaseType']}:{row['Rarity']}:p{int(power)}:{row['Tags']}")
        if row["Category"] != "Passive" and ap == 0:
            zero_ap.append(f"{mid}:{row['Category']}:{row['BaseType']}:{row['SelectionPolicy'] or 'BLANK'}")
    put("damaging_1ap", "|".join(one_ap), "count=%d" % len(one_ap))
    put("zero_ap_actives", "|".join(zero_ap), "count=%d" % len(zero_ap))

    # Engine facts.
    elig = read(os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs"))
    apsvc = read(os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs"))
    enums = read(os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Data/MoveEnums.cs"))
    resolver = read(os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs"))
    status = read(os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Engine/StatusProcessor.cs"))
    slots = read(os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Data/MoveLoadoutSlotRules.cs"))
    chem = read(os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs"))
    cfg = read(os.path.join(SNAP, "Assets/Data/Combat/Config/CombatResolverConfig_Default.asset"))

    # Reproduce today's 0-cost + Taxed rule from the source expression.
    # adjusted = apCost + surcharge - discount; if apCost<=0: max(0, adjusted) else max(1, adjusted)
    def effective(ap_cost, surcharge, discount=0):
        adjusted = ap_cost + surcharge - discount
        adjusted = max(0, adjusted) if ap_cost <= 0 else max(1, adjusted)
        return adjusted

    put("zero_cost_taxed_today", effective(0, 1), "GetEffectiveApCost floors a 0-cost move after adding Taxed")
    put("one_cost_taxed_today", effective(1, 1), "a 1 AP move under Taxed")
    put("zero_cost_clean_today", effective(0, 0), "ungated 0-cost with no Taxed")
    put("drain_floors_at_0", "Math.Max(0, target.currentAP - amount)" in apsvc, "CombatApService.Drain")
    put("active_conditions", "SelfStartedTurnAtZeroAp" in enums, "enum has the gate or not")
    put("active_condition_self_hp", "SelfHPBelowPercent" in enums, "the only real condition today")
    put("rest_clears_surcharge", "actor.nextMoveApSurcharge = 0" in resolver, "Pass case")
    put("rest_cleanses", "CleanseMostRecentDebuffForRest" in resolver, "Pass case")
    put("rest_grants_ap_in_pass", "GainAP" in resolver[resolver.find("case CombatActionType.Pass"):resolver.find("case CombatActionType.Pass") + 1200], "must be false")
    put("fee_collector_method", "ApplyFeeCollectorDrains" in resolver, "turn-start drain")
    put("ontargeted_hook", "PassiveTriggerPoint.OnTargeted" in resolver, "Automated Pressure consumer")
    put("ontargeted_before_damage", "Runs after the actor paid and before accuracy" in resolver, "cannot fizzle the payer")
    put("recharge_ticks_on_bench", "TickRechargeWhileBenched" in status, "D-11 bench rule")
    put("max_passive", re.search(r"MaxPassiveMoves = (\d+)", slots).group(1), "MoveLoadoutSlotRules")
    put("base_move_slots", re.search(r"BaseMoveSlots = (\d+)", slots).group(1), "before rebirth")
    put("ap_per_turn", re.search(r"apPerTurn: (\d+)", cfg).group(1), "resolver config")
    put("ap_cap", re.search(r"apCap: (\d+)", cfg).group(1), "resolver config")
    put("stab_off", re.search(r"enableStab: (\d+)", cfg).group(1), "0 means off")
    put("meme_chemistry", "case ChainlingType.Meme" in chem, "Meme has no signature output")
    put("bot_signature_drained", "ChainlingType.Bot: output = Output(StatusId.Drained" in chem, "any advantage Bot hit")
    put("gas_signature_taxed", "ChainlingType.Gas: output = Output(StatusId.Taxed" in chem, "any advantage Gas hit")

    # Name decision vs data.
    master = read(os.path.join(SNAP, "Docs/Combat/COMBAT_ISSUES_MASTER_V3.md"))
    put("doc_names_double_spend_guard", "double_spend_guard" in master, "D-07 final name in the master")
    put("doc_says_name_final", "the name Double-Spend Guard is final" in master or "Name confirmed final" in master, "t120u")
    code_blob = elig + apsvc + enums + resolver
    put("code_has_double_spend", "double_spend" in code_blob or "DoubleSpend" in code_blob, "engine")
    put("code_has_started_zero_flag", "startedTurnAtZeroAp" in code_blob, "engine")

    # Pools and 1 AP coverage.
    pools = pool_rows()
    in_pool = set()
    coverage = []
    for row in pools:
        ids = []
        for col in ("LearnableMoves", "ExclusiveMoves", "FlagshipMove"):
            for part in (row.get(col) or "").split("|"):
                part = part.strip()
                if part:
                    ids.append(part)
                    in_pool.add(part)
        damaging_1 = []
        for mid in ids:
            mv = moves.get(mid)
            if not mv:
                continue
            if mv["Category"] in ("DamagingMelee", "DamagingRanged") and int(float(mv["APCost"] or 0)) == 1 and float(mv["Power"] or 0) > 0:
                damaging_1.append(mid)
        coverage.append(f"{row['SpeciesId']}:{'|'.join(damaging_1) if damaging_1 else 'NONE'}")
    put("pool_1ap_coverage", ";".join(coverage), "damaging 1 AP moves already in each pool")

    tagged_out = []
    candyish = []
    for mid, row in moves.items():
        tags = row.get("Tags") or ""
        if "NO_CANDY" in tags or "BOSS_ONLY" in tags:
            tagged_out.append(mid)
        elif mid not in in_pool:
            candyish.append(mid)
    put("not_in_any_pool", len(candyish), "moves absent from every species list")
    put("no_candy_or_boss_tag", len(tagged_out), ",".join(sorted(tagged_out)))
    put("fee_in_a_pool", "fee_collector" in in_pool, "learn pools")
    put("pressure_in_a_pool", "automated_pressure" in in_pool, "learn pools")
    put("packet_skim_in_a_pool", "packet_skim" in in_pool, "learn pools")
    put("crystal_focus_in_a_pool", "crystal_focus" in in_pool, "learn pools")

    # Empty-payload rows. A row is empty in the CSV when power, utility, status,
    # stage, and heal are all blank. Many of those are still real engine moves.
    scripts_root = os.path.join(SNAP, "Assets/Scripts/Combat")
    script_text = []
    for root, _dirs, files in os.walk(scripts_root):
        for name in files:
            if name.endswith(".cs"):
                script_text.append(read(os.path.join(root, name)))
    blob = "\n".join(script_text)
    empty = []
    for mid, row in sorted(moves.items()):
        if float(row["Power"] or 0) != 0:
            continue
        if (row["UtilityEffects"] or "").strip():
            continue
        if (row["StatusEffects"] or "").strip():
            continue
        if (row["StageChanges"] or "").strip():
            continue
        if float(row["HealPercentMaxHP"] or 0) != 0:
            continue
        mentioned = mid in blob
        empty.append(f"{mid}:{'engine' if mentioned else 'no-cs-hit'}")
    put("csv_empty_payload", len(empty), ";".join(empty))

    # Species raw vs stored base. Stored baseMaxHP is already the tapered value.
    species_line = []
    root = os.path.join(SNAP, "Assets/Data/Combat/ChainlingSpecies")
    for name in sorted(os.listdir(root)):
        if not name.endswith(".asset"):
            continue
        text = read(os.path.join(root, name))
        sid = re.search(r"speciesId: (\S+)", text).group(1)
        base = int(re.search(r"baseMaxHP: (\d+)", text).group(1))
        raw_m = re.search(r"rawBaseMaxHP: (\d+)", text)
        raw = int(raw_m.group(1)) if raw_m else base
        rarity = int(re.search(r"rarity: (\d+)", text).group(1))
        primary = int(re.search(r"primaryType: (\d+)", text).group(1))
        starter = int(re.search(r"isStarter: (\d+)", text).group(1))
        species_line.append(f"{sid}:raw={raw}:base={base}:rarity={rarity}:type={primary}:starter={starter}")
    put("species_hp", ";".join(species_line), "baseMaxHP vs rawBaseMaxHP")

    # Clock expected damage for the proposal powers, melee 60/54 and ranged 56/50,
    # roll 0.925, no crit, no chemistry, then x0.95 accuracy. This is the sim's hit,
    # not the older tempo-VPA table.
    expect = {}
    for label, power, atk, de, hits, acc in (
        ("jab16_melee", 16, 60, 54, 1, 0.95),
        ("typed17_melee", 17, 60, 54, 1, 0.95),
        ("typed17_ranged", 17, 56, 50, 1, 0.95),
        ("uncommon19_ranged", 19, 56, 50, 1, 0.95),
        ("lean25_melee", 25, 60, 54, 1, 0.95),
        ("spark32_melee", 32, 60, 54, 1, 0.95),
        ("twin8x2_melee", 8, 60, 54, 2, 0.95),
        ("reboot14_ranged", 14, 56, 50, 1, 0.95),
    ):
        one = sim.m.math.floor(power * (atk / de) * sim.m.ROLL + 1) if False else None
        import math
        pre = math.floor(power * (atk / de) * 0.925 + 1)
        dealt = max(1, pre) if power > 0 else 0
        expected = dealt * acc * hits
        expect[label] = round(expected, 3)
    put("clock_expected", json.dumps(expect), "per cast before walls and chemistry")

    # core drill on a 136 HP mid board, no wall.
    drill10 = sim.round_half_up(0.10 * 136)
    drill8 = sim.round_half_up(0.08 * 136)
    put("core_drill_136_at_10", round(drill10 * 0.95, 3), "expected after 95 accuracy, no wall")
    put("core_drill_136_at_8", round(drill8 * 0.95, 3), "costed 8 percent")
    put("core_drill_318_at_10", sim.round_half_up(0.10 * 318), "Blockwyrm-scale max, before accuracy")
    return claims


def species_slice(pkg, fmt, band, species_ids):
    rows = pkg["grid"][(fmt, band)]["pairs"]
    want = set(species_ids)
    as_att = {"n": 0, "w": 0, "turns": 0, "zero_note": 0}
    as_def = {"n": 0, "w": 0, "turns": 0}
    for sa, sb, turn, killer in rows:
        if sa in want and sb not in want:
            as_att["n"] += 1
            as_att["turns"] += turn
            if killer == 0:
                as_att["w"] += 1
        if sb in want and sa not in want:
            as_def["n"] += 1
            as_def["turns"] += turn
            if killer == 1:
                as_def["w"] += 1
    def pack(rec):
        if not rec["n"]:
            return {"n": 0, "win": None, "mean": None}
        return {"n": rec["n"], "win": rec["w"] / rec["n"], "mean": rec["turns"] / rec["n"]}
    return {"as_attacker": pack(as_att), "as_defender": pack(as_def)}


def main():
    t0 = time.time()
    claims = audit()
    world = sim.prepare_world()
    say("AUDIT", f"playable={len(world['playable'])} raw_hp_lo={world['lo']} raw_hp_hi={world['hi']}")
    for sid, ok, detail in sim.band_legal(world, sim.POOL_SWAPS):
        say("BAND", f"{sid} ok={ok} {detail}")
    for sid, ok, detail in sim.band_legal(world, sim.POOL_DRILL):
        say("BAND_DRILL", f"{sid} ok={ok} {detail}")

    say("SIM", "n_clock start")
    nclock = sim.n_clock(world["playable"], world["cells"])
    for key, row in nclock.items():
        pub = sim.PUBLISHED_BY2[key]
        say("NCLK", f"{key[0]} {key[1]} n={row['n']} by2={row['by2']:.4f} published={pub:.4f} delta={row['by2']-pub:+.4f} mean={row['mean']:.3f} median={row['median']}")

    results = {"audit_keys": list(claims), "n_clock": {}, "packages": {}}
    for key, row in nclock.items():
        results["n_clock"][f"{key[0]}:{key[1]}"] = {k: row[k] for k in ("n", "by2", "by2_n", "mean", "median")}

    base_pkg = None
    for name in PACKAGES:
        t1 = time.time()
        pkg = sim.run_package(world["playable"], world["cells"], name)
        say("SIM", f"package={name} sec={time.time()-t1:.2f} arches={Counter(pkg['arches'].values())}")
        rows = sim.summarize_delta(pkg, pkg if base_pkg is None else base_pkg)
        if name == "baseline":
            base_pkg = pkg
            rows = sim.summarize_delta(pkg, pkg)
        for row in rows:
            nkey = (row["fmt"], row["band"])
            nby2 = nclock[nkey]["by2"]
            neutral = row["mean_delta"] >= -0.10
            m6 = row["by2"] <= nby2 + 1e-12
            gated = row["band"] in ("mid", "late")
            say(
                "CELL",
                f"{name} {row['fmt']} {row['band']} mean={row['mean']:.3f} base={row['base_mean']:.3f} "
                f"dMean={row['mean_delta']:+.3f} by2={row['by2']:.4f} dBy2={row['by2_delta']:+.4f} "
                f"Nby2={nby2:.4f} m6={'PASS' if m6 else 'FAIL'} neutral={neutral} gated={gated} "
                f"zero={row['zero_rate']:.4f} starve={row['starve_rate']:.4f} "
                f"fizzle={row['fizzle']} blocked={row['guard_blocked_ap']} drained={row['drained_ap']} "
                f"passes={row['passes']} maxZeroRun={row['max_zero_run']}",
            )
        # Species slices on mid 1v1 and mid 2v2.
        slices = {}
        for fmt, band in (("1v1", "mid"), ("2v2", "mid"), ("1v1", "late"), ("2v2", "late")):
            sl = species_slice(pkg, fmt, band, DRAIN_SPECIES)
            slices[f"{fmt}:{band}"] = sl
            att, de = sl["as_attacker"], sl["as_defender"]
            say(
                "SLICE",
                f"{name} {fmt} {band} drain_as_att win={att['win']} n={att['n']} mean={att['mean']} "
                f"drain_as_def win={de['win']} n={de['n']} mean={de['mean']}",
            )
        mus = sim.matchup_table(pkg, "1v1", "mid")
        for rec in mus:
            say("MATCH", f"{name} 1v1 mid {rec['a']}->{rec['b']} n={rec['n']} win_a={rec['win_a']:.3f} mean={rec['mean']:.3f}")
        # Drop pair lists before JSON.
        grid_out = {}
        for key, row in pkg["grid"].items():
            grid_out[f"{key[0]}:{key[1]}"] = {k: row[k] for k in row if k != "pairs"}
        results["packages"][name] = {
            "arches": pkg["arches"],
            "grid": grid_out,
            "slices": slices,
            "match_1v1_mid": mus,
        }
        # Cast totals on 1v1 mid, useful and small.
        casts = {k[2]: v for k, v in pkg["casts"].items() if k[0] == "1v1" and k[1] == "mid" and v}
        say("CASTS", f"{name} 1v1 mid {json.dumps(casts, sort_keys=True)}")
        results["packages"][name]["casts_1v1_mid"] = casts

    # Worked traces. Same bodies, mid build.
    sim.hp.CTX["build"] = "C2"
    traces = {}
    for label, pname in (("baseline", "baseline"), ("dsg", "dsg"), ("decided", "decided"), ("cold", "cold")):
        kits = {k["sp"]["id"]: k for k in sim.apply_package(world["playable"], pname)}
        sim.TRACE = []
        turn, killer, _st = sim.fight(kits["keyper"], kits["humpacked"], world["cells"], 1)
        traces[f"keyper_vs_humpacked_{label}"] = {"turn": turn, "killer": killer, "log": list(sim.TRACE)}
        say("TRACE", f"keyper_vs_humpacked_{label} turn={turn} killer={killer}")
        for line in sim.TRACE:
            say("TRACELOG", f"{label} {line}")
        sim.TRACE = []
        turn, killer, _st = sim.fight(kits["deghoul"], kits["rattlestake"], world["cells"], 1)
        traces[f"deghoul_vs_rattlestake_{label}"] = {"turn": turn, "killer": killer, "log": list(sim.TRACE)}
        say("TRACE", f"deghoul_vs_rattlestake_{label} turn={turn} killer={killer}")
        sim.TRACE = None
    results["traces"] = {k: {"turn": v["turn"], "killer": v["killer"], "log": v["log"]} for k, v in traces.items()}

    results["seconds"] = round(time.time() - t0, 2)
    with open(OUT, "w", encoding="utf-8") as handle:
        json.dump(results, handle)
    say("WROTE", f"{OUT} seconds={results['seconds']}")


if __name__ == "__main__":
    main()
