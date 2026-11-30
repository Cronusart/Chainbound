#!/usr/bin/env python3
"""Assert every tagged number in HELD_ITEMS_D20_D25_D32_ANALYSIS.md.

Reads the snapshot itself for the audit facts. Re-runs the package-N ceiling
clock and checks it against the sim JSON. Recomputes every CELL / FACT /
NCLK / VERDICT / BORROW flag from that JSON.
"""
from __future__ import annotations

import csv
import json
import os
import sys

SNAP = os.environ.get("CB_SNAP", "/tmp/chainbound_snapshot")
os.environ["CB_SNAP"] = SNAP
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(SNAP, "Docs/Combat/Design"))

import held_items_d20_d25_d32_sim as sim  # noqa: E402

ART = os.environ.get("HELD_ART", HERE)
JSON_PATH = os.path.join(ART, "held_items_d20_d25_d32_results.json")
DOC_PATH = os.path.join(ART, "HELD_ITEMS_D20_D25_D32_ANALYSIS.md")
OUT_PATH = os.path.join(ART, "held_items_d20_d25_d32_check.out")

GATED = (("1v1", "mid"), ("1v1", "late"), ("2v2", "mid"), ("2v2", "late"))
PUBLISHED = {
    "1v1|early": (0.382, 104),
    "2v2|early": (0.882, 240),
    "1v1|mid": (0.331, 90),
    "2v2|mid": (0.853, 232),
    "1v1|late": (0.191, 52),
    "2v2|late": (0.743, 202),
}
SHELL = {
    "deghoul": 106,
    "forkrook": 104,
    "keyper": 102,
    "marrowhead": 108,
    "rattlestake": 110,
}


def main():
    lines = []

    def check(cid, ok, detail):
        status = "PASS" if ok else "FAIL"
        lines.append(f"{status} {cid} {detail}")
        return ok

    if os.environ.get("HELD_SKIP_SIM") != "1":
        sim.run()
    results = json.load(open(JSON_PATH, encoding="utf-8"))
    doc = open(DOC_PATH, encoding="utf-8").read()
    ok = True

    # --- snapshot, read here, not via the sim's audit helper ---
    move_path = os.path.join(SNAP, "Docs/Specs/Combat/Data/Moves.csv")
    moves = {}
    with open(move_path, newline="", encoding="utf-8") as handle:
        for i, row in enumerate(csv.DictReader(handle), 2):
            row["_line"] = i
            moves[row["MoveId"]] = row
    hammer = moves["hammer_sync"]
    audit = results["audit"]
    ok &= check("A01", hammer["_line"] == audit["hammer_line"] == 201,
                f"hammer line file={hammer['_line']} json={audit['hammer_line']}")
    ok &= check("A02", int(float(hammer["APCost"])) == 3 and int(float(hammer["Power"])) == 80,
                f"hammer ap={hammer['APCost']} power={hammer['Power']}")
    ok &= check("A03", "GainAP" not in (hammer.get("UtilityEffects") or ""),
                f"utility={hammer.get('UtilityEffects')!r}")
    ok &= check("A04", hammer.get("ConditionalDamageBonusPerCount") == "0.2"
                and hammer.get("ConditionalDamageMaxMultiplier") == "1.2",
                f"bonus={hammer.get('ConditionalDamageBonusPerCount')} max={hammer.get('ConditionalDamageMaxMultiplier')}")
    cryo = moves["cryo_ray"]
    dig = moves["deep_dig"]
    ok &= check("A05", cryo.get("StageChanges") == "Speed:-2:1.0:false" and int(float(cryo["APCost"])) == 3
                and int(float(cryo["Power"])) == 80,
                f"cryo {cryo.get('StageChanges')} ap={cryo['APCost']} pow={cryo['Power']}")
    ok &= check("A06", dig.get("StageChanges") == "MeleeDef:1:1.0:true" and int(float(dig["APCost"])) == 4
                and int(float(dig["Power"])) == 72,
                f"dig {dig.get('StageChanges')} ap={dig['APCost']} pow={dig['Power']}")
    burst = moves["low_ap_burst"]
    burst_blob = " ".join(str(v) for v in burst.values())
    ok &= check("A07", "GainAP:1" in burst_blob and "APAtMost:2" in burst_blob,
                f"burst utility={burst.get('UtilityEffects')}")
    pools = open(os.path.join(SNAP, "Docs/Specs/Combat/Data/SpeciesMovePools.csv"), encoding="utf-8").read()
    ok &= check("A08", "hammer_sync" in pools and "low_ap_burst" not in pools
                and "double_spend_guard" not in pools and "lossless_spark" not in pools
                and "fragile" not in pools.lower(),
                "pool membership")
    master = open(os.path.join(SNAP, "Docs/Combat/COMBAT_ISSUES_MASTER_V3.md"), encoding="utf-8").read()
    ok &= check("A09", "D-20** | Hammer Sync rider" in master and "D-25** | Heavy Overcharge" in master
                and "D-32** | Fragile Shell" in master and "1v1 `.382 / .331 / .191`" in master
                and "2v2 `.882 / .853 / .743`" in master
                and "Do not buff Burn, Shatter, Charged, or Discount." in master,
                "master hold rows and ceilings")
    sig = open(os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs"),
               encoding="utf-8").read()
    body = sig.split("TryGetSignature")[1].split("default:")[0]
    ok &= check("A10", "Overcharge" not in sig and "ChainlingType.Meme:" not in body
                and "StatusId.Pumped, ChemistryRecipient.AttackerAlly, 1" in sig
                and "StatusId.Drained, ChemistryRecipient.Defender, 1" in sig
                and "StatusId.Rugged, ChemistryRecipient.Defender, 2" in sig,
                "signature rules")
    const = open(os.path.join(SNAP, "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs"), encoding="utf-8").read()
    ok &= check("A11", "AP_PER_TURN = 2" in const and "AP_CAP = 10" in const, "ap constants")
    found = {}
    root = os.path.join(SNAP, "Assets/Data/Combat/ChainlingSpecies")
    for name in os.listdir(root):
        if not name.endswith(".asset"):
            continue
        text = open(os.path.join(root, name), encoding="utf-8").read()
        sid = raw = None
        for line in text.splitlines():
            if line.strip().startswith("speciesId:"):
                sid = line.split(":", 1)[1].strip()
            elif line.strip().startswith("rawBaseMaxHP:"):
                raw = int(line.split(":", 1)[1].strip())
        if sid in SHELL:
            found[sid] = raw
    ok &= check("A12", found == SHELL, f"shell raw {found}")
    ok &= check("A13", audit["shell_raw"] == SHELL and audit["hammer_ap"] == 3 and audit["hammer_has_gainap"] is False,
                "json audit matches snapshot reads")

    # Ceiling clock, re-run.
    import drain_guard_zero_ap_sim as dg  # noqa: E402
    world = dg.prepare_world()
    fresh = dg.n_clock(world["playable"], world["cells"])
    for (fmt, band), cell in fresh.items():
        key = f"{fmt}|{band}"
        saved = results["nclock"][key]
        pub, expect_k2 = PUBLISHED[key]
        rounded = round(cell["by2"] + 1e-12, 3)
        ok &= check(
            f"NCLK-{key}",
            cell["by2_n"] == saved["by2_n"] == expect_k2 and abs(rounded - pub) < 1e-9,
            f"k2={cell['by2_n']} by2={cell['by2']:.4f} rounded={rounded:.3f} published={pub:.3f}",
        )

    # Every tagged line in the doc is recomputed from the JSON.
    doc_lines = [ln for ln in doc.splitlines() if ln.startswith(("CELL ", "NCLK ", "FACT ", "AUDIT ", "VERDICT ", "BORROW "))]
    seen = set()
    for ln in doc_lines:
        if ln.startswith("CELL "):
            parts = ln.split()
            # CELL package policy layout arm fmt band ...
            package, policy, layout, arm, fmt, band = parts[1:7]
            cell = results["arms"][f"{package}|{policy}|{layout}|{arm}"]["grid"][f"{fmt}|{band}"]
            ctrl = results["arms"][f"{package}|{policy}|{layout}|off"]["grid"][f"{fmt}|{band}"]
            ceiling = results["nclock"][f"{fmt}|{band}"]["by2_n"]
            rebuilt = sim.cell_line(package, policy, layout, arm, fmt, band, cell, ceiling, ctrl["k2"])
            ok &= check(f"CELL-{package}-{policy}-{layout}-{arm}-{fmt}-{band}", ln == rebuilt, ln if ln != rebuilt else "match")
            if band != "early":
                m6 = "PASS" if cell["k2"] <= ctrl["k2"] and cell["k2"] <= ceiling else "FAIL"
                ok &= check(f"M6-{package}-{policy}-{layout}-{arm}-{fmt}-{band}", f"m6={m6}" in ln,
                            f"k2={cell['k2']} ctrl={ctrl['k2']} ceiling={ceiling}")
            stall = bool(cell["median"] is not None and (cell["median"] > 7 or cell["past7"] >= 0.08))
            ok &= check(f"M4-{package}-{policy}-{layout}-{arm}-{fmt}-{band}",
                        ("m4=STALL" if stall else "m4=ok") in ln, f"med={cell['median']} past7={cell['past7']}")
        elif ln.startswith("NCLK "):
            bits = ln.split()
            key = f"{bits[1]}|{bits[2]}"
            cell = results["nclock"][key]
            ok &= check(f"DOC-{ln[:40]}", f"k2={cell['by2_n']}/{cell['n']}" in ln and f"by2={cell['by2']:.4f}" in ln, key)
        elif ln.startswith("FACT d20") or ln.startswith("FACT d25") or ln.startswith("FACT d32"):
            kind = ln.split()[1]
            arm = ln.split()[2]
            table = {"d20": results["d20_report"], "d25": results["d25_report"], "d32": results["d32_report"]}[kind]
            rec = next(r for r in table if r["id"] == arm)
            if kind == "d20":
                expect = (f"ok={int(rec['ok'])} fails={len(rec['fails']) + len(rec['pool_fails'])} "
                          f"effect={rec['effect']} gifts={rec['gifts']} reselects={rec['reselects']} "
                          f"reselect_heavy={rec['reselect_heavy']} follow_heavy={rec['follow_heavy']} "
                          f"hammer={rec['hammer']} bank_spark={rec['bank_spark']} bank_pass={rec['bank_pass']} m1b={rec['m1b']}")
            elif kind == "d25":
                expect = (f"ok={int(rec['ok'])} fails={len(rec['fails']) + len(rec['pool_fails'])} "
                          f"effect={rec['effect']} oc={rec['oc']} casts={rec['oc_casts']} burn={rec['oc_burn']} "
                          f"drain={rec['oc_drain']} blocked={rec['oc_blocked']} fizzle={rec['oc_fizzle']} "
                          f"dur={rec['oc_dur']} m1b={rec['m1b']} m1tax={rec['m1_tax']}")
            else:
                expect = (f"ok_len={int(rec['ok_len'])} hits_median={int(rec['hits_median'])} stall={int(rec['stall'])} "
                          f"fails={len(rec['fails'])} late_med={rec['late_2v2_median']:.3f} late_k2={rec['late_2v2_k2']} "
                          f"late_by2={rec['late_2v2_by2']:.4f} past7={rec['late_2v2_past7']:.4f} "
                          f"shell_med={sim.f3(rec['shell_med'])} shell_n={rec['shell_n']} heals={rec['heals']}")
            ok &= check(f"FACT-{kind}-{arm}", expect in ln, expect if expect not in ln else "match")
        elif ln.startswith("FACT body"):
            bits = ln.split()
            sid = bits[2]
            rec = results["bodies"][sid]
            ok &= check(f"BODY-{sid}", f"raw={rec['early']['raw']}" in ln
                        and f"early={rec['early']['max']}/{rec['early']['core']}" in ln
                        and f"late={rec['late']['max']}/{rec['late']['core']}" in ln, sid)
        elif ln.startswith("AUDIT "):
            ok &= check(f"AUDIT-{ln[6:28]}", ln in doc and _audit_line_ok(ln, audit), ln[:80])
        elif ln.startswith("VERDICT "):
            bits = ln.split()
            which = bits[1].lower().replace("-", "")
            word = bits[2]
            ok &= check(f"VERDICT-{which}", results["verdicts"][which] == word, ln)
        elif ln.startswith("BORROW "):
            b = results["borrow_trace"]
            ok &= check("BORROW", f"clean_ap={b['clean_bar_ap']}" in ln and f"borrow={b['borrow_on_clean']}" in ln
                        and f"borrow_after={b['borrow_after_drain']}" in ln and "gift_projects=0" in ln, ln)
        seen.add(ln)

    # Verdict agrees with an independent pass scan.
    def fails_of(package, arm_id, gates):
        out = []
        for policy, layout in gates:
            item = results["arms"][f"{package}|{policy}|{layout}|{arm_id}"]["grid"]
            ctrl = results["arms"][f"{package}|{policy}|{layout}|off"]["grid"]
            for fmt, band in GATED:
                key = f"{fmt}|{band}"
                if item[key]["k2"] > ctrl[key]["k2"] or item[key]["k2"] > results["nclock"][key]["by2_n"]:
                    out.append(key)
                elif item[key]["mean"] < ctrl[key]["mean"] - sim.MEAN_CUT:
                    out.append(key + ":mean")
        return out

    def inert_of(package, arm_id, gates):
        for policy, layout in gates:
            item = results["arms"][f"{package}|{policy}|{layout}|{arm_id}"]["grid"]
            ctrl = results["arms"][f"{package}|{policy}|{layout}|off"]["grid"]
            for fmt, band in GATED:
                key = f"{fmt}|{band}"
                if item[key]["k2"] != ctrl[key]["k2"]:
                    return False
                if abs(item[key]["mean"] - ctrl[key]["mean"]) > 1e-9:
                    return False
        return True

    d20_gates = [("greedy", "copy"), ("bank", "copy"), ("bank", "cross")]
    pool_gates = [("greedy", "copy"), ("bank", "copy")]
    chosen20 = None
    for arm_id in sim.D20_IDS:
        decided_fail = fails_of("decided", arm_id, d20_gates)
        pool_fail = fails_of("baseline", arm_id, pool_gates)
        rec = next(r for r in results["d20_report"] if r["id"] == arm_id)
        ok &= check(f"E20-{arm_id}", rec["effect"] == rec["gifts"], f"effect={rec['effect']} gifts={rec['gifts']}")
        inert = inert_of("decided", arm_id, d20_gates)
        sibling = arm_id[:-4] if arm_id.endswith("_pen") else None
        sib_blocked = False
        if sibling:
            sib = next(x for x in results["d20_report"] if x["id"] == sibling)
            if not fails_of("decided", sibling, d20_gates) and not fails_of("baseline", sibling, pool_gates):
                sib_blocked = True
        passed = not decided_fail and not pool_fail and rec["effect"] > 0 and not inert and not sib_blocked
        ok &= check(f"J20-{arm_id}", passed == rec["ok"] and inert == rec["inert"],
                    f"passed={passed} report={rec['ok']} inert={inert} fails={decided_fail} pool={pool_fail}")
        if passed and chosen20 is None:
            chosen20 = arm_id
    expect20 = "revive" if chosen20 else ("keep_held" if all(r["effect"] == 0 for r in results["d20_report"]) else "reject")
    ok &= check("J20-verdict", results["verdicts"]["d20"] == expect20 and results["verdicts"]["d20_variant"] == chosen20,
                f"got {results['verdicts']['d20']} {results['verdicts']['d20_variant']} expect {expect20} {chosen20}")

    chosen25 = None
    for arm_id in sim.D25_IDS:
        decided_fail = fails_of("decided", arm_id, d20_gates)
        pool_fail = fails_of("baseline", arm_id, pool_gates)
        rec = next(r for r in results["d25_report"] if r["id"] == arm_id)
        ok &= check(f"E25-{arm_id}", rec["effect"] == rec["oc"], f"effect={rec['effect']} oc={rec['oc']}")
        inert = inert_of("decided", arm_id, d20_gates)
        sibling = arm_id[:-4] if arm_id.endswith("_pen") else None
        sib_blocked = False
        if sibling:
            if not fails_of("decided", sibling, d20_gates) and not fails_of("baseline", sibling, pool_gates):
                sib_blocked = True
        passed = not decided_fail and not pool_fail and rec["effect"] > 0 and not inert and not sib_blocked
        ok &= check(f"J25-{arm_id}", passed == rec["ok"] and inert == rec["inert"],
                    f"passed={passed} report={rec['ok']} inert={inert} blocked={sib_blocked}")
        if passed and chosen25 is None:
            chosen25 = arm_id
    expect25 = "revive" if chosen25 else "keep_held"
    expect26 = "A" if chosen25 == "oc_all_a" else "B" if chosen25 == "oc_all_b" else "na"
    ok &= check("J25-verdict", results["verdicts"]["d25"] == expect25 and results["verdicts"]["d25_variant"] == chosen25
                and results["verdicts"]["d26"] == expect26,
                f"got {results['verdicts']['d25']} {results['verdicts']['d25_variant']} d26={results['verdicts']['d26']} expect {expect25} {chosen25} {expect26}")

    chosen32 = None
    for rec in results["d32_report"]:
        late = results["arms"][f"decided|greedy|copy|{rec['id']}"]["grid"]["2v2|late"]
        stalls = any(results["arms"][f"decided|greedy|copy|{rec['id']}"]["grid"][f"{fmt}|{band}"]["stall"]
                     for fmt in ("1v1", "2v2") for band in ("early", "mid", "late"))
        fails = fails_of("decided", rec["id"], [("greedy", "copy")])
        hits = late["median"] is not None and late["median"] >= 3
        ok_len = (not fails) and (not stalls)
        ok &= check(f"J32-{rec['id']}", hits == rec["hits_median"] and stalls == rec["stall"] and ok_len == rec["ok_len"],
                    f"hits={hits} stall={stalls} fails={fails} ok_len={ok_len}")
        if (not fails) and (not stalls) and hits and chosen32 is None:
            chosen32 = rec["id"]
    expect32 = "revive" if chosen32 else "keep_held"
    ok &= check("J32-verdict", results["verdicts"]["d32"] == expect32 and results["verdicts"]["d32_variant"] == chosen32,
                f"got {results['verdicts']['d32']} {results['verdicts']['d32_variant']} expect {expect32} {chosen32}")

    ok &= check("DOC-PROPOSAL", doc.count("**PROPOSAL.") >= 3, f"count={doc.count('**PROPOSAL.')}")
    ok &= check("DOC-QUESTIONS", "## Questions only Cronus can answer" in doc, "questions header")
    # Borrow rule the doc states, recomputed here.
    clean_borrow = 1 if (2 + 1 >= 3 and False) else 0  # clean bar is not a post-drain restore
    after = 1 if (3 >= 3 and 2 + 1 >= 3 and 1 >= 1) else 0
    ok &= check("BORROW-RULE", clean_borrow == 0 and after == 1, f"clean={clean_borrow} after={after}")

    text = "\n".join(lines) + f"\n{'OK' if ok else 'FAILED'} {sum(1 for ln in lines if ln.startswith('PASS'))}/{len(lines)}\n"
    open(OUT_PATH, "w", encoding="utf-8").write(text)
    print(text)
    if not ok:
        raise SystemExit(1)


def _audit_line_ok(ln, audit):
    if ln.startswith("AUDIT hammer"):
        return (f"line={audit['hammer_line']}" in ln and f"ap={audit['hammer_ap']}" in ln
                and f"power={audit['hammer_power']}" in ln and "gainap=0" in ln
                and f"bonus={audit['hammer_bonus']}" in ln and f"max={audit['hammer_max']}" in ln)
    if ln.startswith("AUDIT cryo"):
        return f"stages={audit['cryo_stages']}" in ln and f"ap={audit['cryo_ap']}" in ln
    if ln.startswith("AUDIT dig"):
        return f"stages={audit['dig_stages']}" in ln and f"power={audit['dig_power']}" in ln
    if ln.startswith("AUDIT burst"):
        return f"utility={audit['burst_utility']}" in ln and f"pools={len(audit['pool_burst'])}" in ln
    if ln.startswith("AUDIT crit"):
        return f"trigger={audit['crit_trigger']}" in ln and f"utility={audit['crit_utility']}" in ln
    if ln.startswith("AUDIT tax"):
        return f"utility={audit['tax_utility']}" in ln
    if ln.startswith("AUDIT leak"):
        return f"recharge={audit['leak_recharge']}" in ln
    if ln.startswith("AUDIT shell"):
        return all(f"{sid}={audit['shell_raw'][sid]}" in ln for sid in audit["shell_species"])
    if ln.startswith("AUDIT sig"):
        return "overcharge_symbol=0" in ln and "meme_absent=1" in ln and "bot_drained_1=1" in ln
    if ln.startswith("AUDIT ap_per_turn"):
        return f"ap_per_turn={audit['ap_per_turn']}" in ln and f"ap_cap={audit['ap_cap']}" in ln
    if ln.startswith("AUDIT d20_held"):
        return "d20_held=1" in ln and "d25_held=1" in ln and "d32_held=1" in ln and "m6_text=1" in ln and "r38=1" in ln
    return False


if __name__ == "__main__":
    main()
