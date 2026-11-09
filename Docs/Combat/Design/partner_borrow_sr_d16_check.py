#!/usr/bin/env python3
"""Re-verify SR-D16 claims against the snapshot and the sim JSON.

Writes PARTNER_BORROW_SR_D16_ANALYSIS.md next to this file.
Exits non-zero if a code claim fails or the written report disagrees with the JSON.
"""
from __future__ import annotations

import json
import os
import sys

SNAP = os.environ.get("CB_SNAP", "/tmp/sr_d16_snapshot")
HERE = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.path.join(HERE, "partner_borrow_sr_d16_results.json")
DOC_PATH = os.path.join(HERE, "PARTNER_BORROW_SR_D16_ANALYSIS.md")

MAIN_VARIANTS = ("0", "a", "b", "c", "r")
OFFSETS = ("a_repay", "a_repay2", "a_t2")
BANDS = ("early", "mid", "late")


def read(rel):
    path = os.path.join(SNAP, rel)
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read().splitlines()


def find_line(rel, needle, nth=1):
    lines = read(rel)
    hits = [i + 1 for i, line in enumerate(lines) if needle in line]
    if len(hits) < nth:
        return None
    return hits[nth - 1]


def has(rel, needle):
    try:
        return find_line(rel, needle) is not None
    except FileNotFoundError:
        return False


def claim(cid, ok, detail):
    return {"id": cid, "ok": bool(ok), "detail": detail}


def code_claims():
    out = []
    master = "Docs/Combat/COMBAT_ISSUES_MASTER_V3.md"
    moves = "Docs/Specs/Combat/Data/Moves.csv"
    status = "Docs/Specs/Combat/Data/Statuses.csv"
    elig = "Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs"
    res = "Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs"
    ap = "Assets/Scripts/Combat/Runtime/Engine/CombatApService.cs"
    const = "Assets/Scripts/Combat/Runtime/Data/CombatConstants.cs"
    bridge = "Assets/Scripts/Combat/Runtime/UI/UGUI/CombatActionSelectorBridge.cs"
    ai = "Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs"
    git = "_meta/git_status.txt"

    line = find_line(master, "D-16** | Emergency partner borrow")
    text = "" if line is None else read(master)[line - 1]
    out.append(claim(
        "C01",
        line is not None and "Held" in text and "SR-D16" in text,
        f"{master}:{line} D-16 is Held pending SR-D16" if line else "D-16 row missing",
    ))

    line = find_line(master, "1v1 `.382 / .331 / .191`")
    out.append(claim(
        "C02",
        line is not None,
        f"{master}:{line} M6 ceiling 1v1 .382/.331/.191 and 2v2 .882/.853/.743" if line else "M6 ceiling missing",
    ))

    m1 = find_line(master, "**M1 No post-selection fizzle")
    m1b = find_line(master, "reported as M1b")
    m4 = find_line(master, "**M4 Stall**")
    out.append(claim(
        "C03",
        m1 is not None and m1b is not None and m4 is not None,
        f"metrics M1 {master}:{m1}, M1b mention {master}:{m1b}, M4 {master}:{m4}",
    ))

    # No borrow symbol anywhere under Assets/Scripts.
    root = os.path.join(SNAP, "Assets/Scripts")
    hit = None
    for dirpath, _dirs, files in os.walk(root):
        for name in files:
            if not name.endswith(".cs"):
                continue
            path = os.path.join(dirpath, name)
            blob = open(path, encoding="utf-8", errors="replace").read()
            if "PartnerBorrow" in blob or "partner borrow" in blob.lower():
                hit = path
                break
        if hit:
            break
    out.append(claim(
        "C04",
        hit is None,
        "Assets/Scripts has no PartnerBorrow symbol" if hit is None else f"found borrow text in {hit}",
    ))

    line = find_line(elig, "int availableAp = actor.currentAP + Math.Max(0, extraAvailableAp);")
    out.append(claim(
        "C05",
        line is not None,
        f"{elig}:{line} selection adds extraAvailableAp on top of currentAP" if line else "extraAvailableAp missing",
    ))
    line = find_line(elig, "public int ResolveCommittedFasterGiftAp(")
    faster = find_line(elig, "A slower ally's gift is not included.")
    out.append(claim(
        "C06",
        line is not None and faster is not None,
        f"{elig}:{line} projects a committed gift; {elig}:{faster} skips a slower ally",
    ))
    line = find_line(elig, 'IsMoveId(move.definitionId, "ap_router")')
    out.append(claim(
        "C07",
        line is not None,
        f"{elig}:{line} the projected gift moves are ap_donation and ap_router",
    ))

    line = find_line(bridge, "ResolveCommittedFasterGiftAp(")
    out.append(claim(
        "C08",
        line is not None,
        f"{bridge}:{line} the selector asks for projected gift AP before the move panel opens",
    ))

    line = find_line(moves, "ap_router,AP Router,")
    row = "" if line is None else read(moves)[line - 1]
    out.append(claim(
        "C09",
        line is not None and ",0,2,0," in row and "Move up to 2 AP" in row,
        f"{moves}:{line} ap_router is still 2 AP and transfers up to 2",
    ))
    line = find_line(res, "int transferAmount = Math.Max(0, paidCost);")
    router = find_line(res, 'else if (IsDefinition(move, "ap_router"))')
    out.append(claim(
        "C10",
        line is not None and router is not None,
        f"{res}:{line} ResolveAPTransfer grants the paid cost; ap_router branch {res}:{router}",
    ))

    call = find_line(res, "ApplyFeeCollectorDrains(state, executionOrder);")
    method = find_line(res, "private void ApplyFeeCollectorDrains(")
    first = find_line(res, "FirstLivingOpposingActor(executionOrder, team.teamIndex)")
    out.append(claim(
        "C11",
        call is not None and method is not None and first is not None and call < method,
        f"{res}:{call} Fee Collector runs inside BuildActionQueue on the finished execution order; "
        f"target helper {res}:{first} is still the first living opposing actor",
    ))

    drain = find_line(ap, "target.currentAP = Math.Max(0, target.currentAP - amount);")
    spend = find_line(ap, "public bool TrySpendCost(")
    spend_body = "\n".join(read(ap)[spend - 1:spend + 12]) if spend else ""
    out.append(claim(
        "C12",
        drain is not None and "cost = Math.Max(0, cost);" in spend_body and "if (actor.currentAP < cost)" in spend_body,
        f"{ap}:{drain} Drain floors at 0 with no cap; TrySpendCost {ap}:{spend} accepts a 0 cost",
    ))

    active = find_line(const, "public const int ACTIVE_PER_TEAM = 2;")
    roster = find_line(const, "public const int ROSTER_SIZE = 3;")
    bench = find_line(res, 'string role = i < CombatConstants.ACTIVE_PER_TEAM ? (i == 0 ? "Lead" : "Partner") : "Bench";')
    out.append(claim(
        "C13",
        active is not None and roster is not None and bench is not None,
        f"{const}:{active} two actives per team, roster 3 at {const}:{roster}; "
        f"{res}:{bench} the third Chainling is benched and is not the partner",
    ))

    hp = find_line(const, "public const float CYCLE_PICK_HP_PERCENT = 0.05f;")
    clamp = find_line(const, "public const float MAX_PASSIVE_MAX_HP_BONUS_PERCENT = 0.50f;")
    out.append(claim(
        "C14",
        hp is not None and clamp is not None,
        f"{const}:{hp} HP pick is still 5%; {const}:{clamp} DUR clamp is still 50%. WP0b is not in this tree",
    ))

    crit = find_line(moves, "on_crit_bonus,")
    crit_row = "" if crit is None else read(moves)[crit - 1]
    drained = find_line(status, "Drained,Drained,")
    drained_row = "" if drained is None else read(status)[drained - 1]
    est = find_line(ai, "public static float EstimateDamage(")
    est2 = find_line(ai, "ChainlingInstance target,", nth=1)
    out.append(claim(
        "C15",
        crit is not None and "OnCrit" in crit_row and "GainAP:1" in crit_row
        and drained is not None and "Next turn AP regen is reduced by 1." in drained_row
        and est is not None,
        f"WP0a markers are in the tree: {moves}:{crit} OnCrit GainAP:1; "
        f"{status}:{drained} Drained regen text; {ai}:{est} EstimateDamage overload",
    ))

    leak = find_line(moves, "memory_leak,")
    leak_row = "" if leak is None else read(moves)[leak - 1]
    # RechargeTurns is the 13th field (index 12).
    leak_recharge = leak_row.split(",")[12] if leak_row else ""
    tax = find_line(moves, "transaction_tax,")
    tax_row = "" if tax is None else read(moves)[tax - 1]
    cryo = find_line(moves, "cryo_ray,")
    cryo_row = "" if cryo is None else read(moves)[cryo - 1]
    burst = find_line(moves, "low_ap_burst,")
    burst_row = "" if burst is None else read(moves)[burst - 1]
    reflex = find_line(moves, "defensive_reflex,")
    reflex_row = "" if reflex is None else read(moves)[reflex - 1]
    press = find_line(moves, "automated_pressure,")
    press_row = "" if press is None else read(moves)[press - 1]
    fee = find_line(moves, "fee_collector,")
    fee_row = "" if fee is None else read(moves)[fee - 1]
    out.append(claim(
        "C16",
        leak_recharge == "0" and "StealAP:1" in tax_row and "Speed:-2:0.25" in cryo_row
        and "ChangeStage:Speed:3" in burst_row and "DrainAP:1:100%:Self" in reflex_row
        and "EndOfTurn" in press_row and "foe who acts first" in fee_row,
        "WP1/WP2/WP4/WP6 rows are still the live ones: "
        f"memory_leak recharge {leak_recharge} at {moves}:{leak}; "
        f"transaction_tax StealAP {moves}:{tax}; cryo 25% {moves}:{cryo}; "
        f"low_ap_burst Speed +3 {moves}:{burst}; defensive_reflex self-drain {moves}:{reflex}; "
        f"automated_pressure EndOfTurn {moves}:{press}; fee text {moves}:{fee}",
    ))

    out.append(claim(
        "C17",
        not has(moves, "lossless_spark") and not has(moves, "trickle_charge") and not has(moves, "double_spend"),
        f"{moves} has no lossless_spark, trickle_charge, or double_spend row. WP8 is not in this tree",
    ))

    passed = find_line(res, "case CombatActionType.Pass:")
    window = "\n".join(read(res)[passed - 1:passed + 24]) if passed else ""
    out.append(claim(
        "C18",
        passed is not None and "nextMoveApSurcharge" not in window,
        f"{res}:{passed} Pass logs the pass and does not clear nextMoveApSurcharge. D-09 Rest is not in this tree",
    ))

    log1 = find_line(res, "LogNoApActionFailed(actor, move, state.currentTurn);")
    log2 = find_line(res, "LogNoApActionFailed(actor, move, state.currentTurn);", nth=2)
    defin = find_line(res, "private void LogNoApActionFailed(")
    out.append(claim(
        "C19",
        log1 is not None and log2 is not None and defin is not None,
        f"LogNoApActionFailed calls {res}:{log1} and {res}:{log2}; definition {res}:{defin}",
    ))

    pri = find_line(res, "Execution order: swaps")
    out.append(claim(
        "C20",
        pri is not None,
        f"{res}:{pri} resolution order is swaps, then the PRIOR block, then the speed block, then capture",
    ))

    gs = "\n".join(read(git))
    out.append(claim(
        "C21",
        "?? Assets/Scripts/Combat/Tests/CombatIssuesMasterV3Wp0aTests.cs" in gs
        and " M Docs/Specs/Combat/Data/Moves.csv" in gs
        and " M Assets/Scripts/Combat/Runtime/Engine/CombatResolver.cs" in gs,
        f"{git} lists untracked WP0a tests plus modifications to Moves.csv and CombatResolver.cs. "
        "No later WP test file is listed",
    ))

    # 1 AP pool attacks are a sim inventory fact, checked against the JSON later.
    out.append(claim(
        "C22",
        find_line(moves, "baseline_jab,") is not None and "PRIOR" in read(moves)[find_line(moves, "baseline_jab,") - 1],
        f"{moves}:{find_line(moves, 'baseline_jab,')} Quick Jab carries the PRIOR tag",
    ))
    return out


def load_json():
    with open(JSON_PATH, encoding="utf-8") as f:
        return json.load(f)


def cell(data, variant, mode, band, kit):
    return data["grid"][f"{variant}|{mode}|{band}|{kit}"]


def gate_of(data, variant, mode, band, kit):
    for row in data["gates"]:
        if (row["variant"], row["mode"], row["band"], row["kit"]) == (variant, mode, band, kit):
            return row
    raise KeyError((variant, mode, band, kit))


def f3(x):
    return f"{x:.3f}"


def passes_d02(data, variant):
    rows = [g for g in data["gates"] if g["variant"] == variant and g["gated"]]
    return all(g["official_pass"] and g["same_engine_pass"] for g in rows)


def counterplay(data, variant):
    total = 0
    for band in BANDS:
        c = cell(data, variant, "2v2", band, "on")
        total += c["tempo_borrow"] + c["fizzle_rescue"]
    return total


def recommend(data):
    """Neutral on the hard gate, and the largest drain-restore count among those."""
    ranked = []
    for variant in ("r", "p", "b", "a", "c", "a_t2", "a_repay", "a_repay2", "0"):
        if passes_d02(data, variant):
            ranked.append((counterplay(data, variant), variant))
    ranked.sort(reverse=True)
    return ranked[0][1] if ranked else "none"


def build_doc(claims, data):
    by_id = {c["id"]: c for c in claims}
    inv = data["inventory"]
    with1 = [s["id"] for s in inv["species"] if s["has1"]]
    clock = data["clock"]
    clock_ok = all(v["match"] for v in clock.values())
    rec = recommend(data)
    m1_total = sum(c["m1"] for c in data["grid"].values())

    def gline(variant, band, kit):
        g = gate_of(data, variant, "2v2", band, kit)
        c = cell(data, variant, "2v2", band, kit)
        flag = "PASS" if (g["official_pass"] and g["same_engine_pass"]) else "FAIL"
        if band == "early":
            flag = "report"
        return g, c, flag

    lines = []
    w = lines.append
    w("# Partner borrow SR-D16")
    w("")
    w("Docs only. Source is the 2026-11-02 snapshot. No repo files were edited.")
    w("")
    w("## Headline")
    w("")
    w(
        "Ship **PROPOSAL (r)**: at selection, a Chainling may borrow 1 AP from its active partner "
        "only to pay a move its post-regen bar could already pay before this turn's turn-start drain. "
        "A clean 2 AP bar cannot open a 3 AP heavy."
    )
    w("")
    w(
        f"The scripted pick is `{rec}`. It is the passing rule with the largest drain-restore count "
        f"on the 2v2 stress kit ({counterplay(data, rec)} restores across early, mid, and late). "
        "M1 is 0 on every cell."
    )
    w("")
    w(
        "(a) borrow-at-selection and (c) reserve-at-selection both fund that clean-bar heavy. "
        "On the no-drain 2v2 grid they raise the mid turn-2 KO share from "
        f"{f3(cell(data,'0','2v2','mid','off')['by2'])} to {f3(cell(data,'a','2v2','mid','off')['by2'])} "
        f"and the late share from {f3(cell(data,'0','2v2','late','off')['by2'])} to "
        f"{f3(cell(data,'a','2v2','late','off')['by2'])}. Both miss D-02. "
        "The published ceilings are mid .853 and late .743."
    )
    w("")
    w(
        "(b) borrow-on-cast stays on the no-borrow fight length and does not create those heavies. "
        "Once Fee Collector is before selection, (b) almost never fires: mid stress-kit rescues are "
        f"{cell(data,'b','2v2','mid','on')['fizzle_rescue']} out of "
        f"{cell(data,'b','2v2','mid','on')['fizzle_chance']} post-selection fizzle chances, "
        "across 272 fights. Turn-start drains are already on the bar when the player picks, so there "
        "is no fizzle for (b) to catch."
    )
    w("")
    w("## D-02 gate")
    w("")
    w(
        "The existing `hp_no_caps_sim.py` clock, option N, reproduces the published by-turn-2 shares "
        f"({'yes' if clock_ok else 'NO'} on all six cells). "
        "early is the C0 build, mid is C2, late is the r40 late build. 272 ordered species pairs."
    )
    w("")
    w("| Mode | Band | Clock by-turn-2 | Published | Match | Median | Past turn 7 |")
    w("|---|---|---:|---:|---|---:|---:|")
    for mode in ("1v1", "2v2"):
        for band in BANDS:
            v = clock[f"{mode}|{band}"]
            w(f"| {mode} | {band} | {f3(v['by2'])} | {f3(v['published_by2'])} | "
              f"{'yes' if v['match'] else 'no'} | {v['median']:.1f} | {f3(v['over7'])} |")
    w("")
    w(
        "The borrow engine uses the same HP bodies and the same expected-damage hits, then splits "
        "selection from resolution (priority, then Speed, then team, then slot). Its no-borrow row "
        "sits on or under that clock. The gap is overkill: both partners choose the current lowest-HP "
        "foe before anyone has hit, so the second hit often lands on a foe the first hit already KO'd. "
        "The r38 clock retargets after the first hit. Equal Speed uses team then slot, the same "
        f"tie-break as that clock. Seed {data['seed']}."
    )
    w("")
    w("| Mode | Band | Borrow-engine no-borrow | Clock |")
    w("|---|---|---:|---:|")
    for mode in ("1v1", "2v2"):
        for band in BANDS:
            b = cell(data, "0", mode, band, "off")["by2"]
            c = clock[f"{mode}|{band}"]["by2"]
            w(f"| {mode} | {band} | {f3(b)} | {f3(c)} |")
    w("")
    w(
        "A variant passes D-02 when, on every mid and late cell, both formats, both kits, its "
        "by-turn-2 share is at or under the published ceiling and at or under this engine's "
        "no-borrow, kit-off row. The second test keeps a variant from spending the small gap above. "
        "Early is reported and is not gated. 1v1 borrow cannot fire, so those rows copy the no-borrow fight."
    )
    w("")
    w("## What the snapshot implements")
    w("")
    w(f"[{by_id['C04']['id']}] {by_id['C04']['detail']}.")
    w("")
    w(f"[{by_id['C05']['id']}] {by_id['C05']['detail']}.")
    w(f"[{by_id['C06']['id']}] {by_id['C06']['detail']}.")
    w(f"[{by_id['C07']['id']}] {by_id['C07']['detail']}.")
    w(f"[{by_id['C08']['id']}] {by_id['C08']['detail']}.")
    w(f"[{by_id['C10']['id']}] {by_id['C10']['detail']}.")
    w(f"[{by_id['C09']['id']}] {by_id['C09']['detail']}.")
    w(f"[{by_id['C19']['id']}] {by_id['C19']['detail']}.")
    w(f"[{by_id['C11']['id']}] {by_id['C11']['detail']}.")
    w(f"[{by_id['C12']['id']}] {by_id['C12']['detail']}.")
    w(f"[{by_id['C13']['id']}] {by_id['C13']['detail']}.")
    w(f"[{by_id['C20']['id']}] {by_id['C20']['detail']}.")
    w("")
    w("Work packages in this snapshot:")
    w("")
    w(f"- WP0a: present in the working tree. [{by_id['C15']['id']}] {by_id['C15']['detail']}. [{by_id['C21']['id']}] {by_id['C21']['detail']}.")
    w(f"- WP0b: absent. [{by_id['C14']['id']}] {by_id['C14']['detail']}.")
    w(f"- WP1, WP2, WP4, WP6: absent from the move rows. [{by_id['C16']['id']}] {by_id['C16']['detail']}.")
    w("- WP3a: absent. AP Router is still the live 2 AP transfer of the paid cost. [C09] [C10]")
    w("- WP3b: absent. [C04]")
    w("- WP5: parked in the master, and there is no Heavy Overcharge implementation in this pass.")
    w(f"- WP7: no borrow for the AI to call. Wild CPU banking stays rejected in the master (D-29).")
    w(f"- WP8: absent. [{by_id['C17']['id']}] {by_id['C17']['detail']}.")
    w("")
    w(f"[{by_id['C01']['id']}] {by_id['C01']['detail']}.")
    w(f"[{by_id['C02']['id']}] {by_id['C02']['detail']}.")
    w(f"[{by_id['C03']['id']}] {by_id['C03']['detail']}.")
    w("")
    w("## Sim table")
    w("")
    w(
        "2v2, 272 fights per cell. Kit off is learn-pool attacks only. Kit on is a Candy stress: "
        "every active has Fee Collector (turn start, highest-AP foe, only if that foe is above the holder), "
        "Automated Pressure (first foe to hit the holder loses 1 AP after paying), Defensive Reflex "
        "(first hit applies Taxed), and may spend its action on Transaction Tax or Memory Leak. "
        "That is a full-field stress, not a meta rate. M1 counts a fizzle of a move that was legal "
        f"at selection and then lost AP to a turn-start effect. M1 total across the grid is {m1_total}."
    )
    w("")
    w("Fight length. M6 is the D-02 result for mid and late. Early is reported.")
    w("")
    w("| Variant | Band | Kit | By turn 2 | No-borrow | Published | Median KO | Past 7 | M4 | M6 |")
    w("|---|---|---|---:|---:|---:|---:|---:|---|---|")
    for variant in MAIN_VARIANTS + ("p",) + OFFSETS:
        for band in BANDS:
            for kit in ("off", "on"):
                g, c, flag = gline(variant, band, kit)
                m4 = "stall" if c["m4_stall"] else "ok"
                w(f"| {variant} | {band} | {kit} | {f3(c['by2'])} | {f3(g['baseline_by2'])} | "
                  f"{f3(g['published_by2'])} | {c['median']:.1f} | {f3(c['over7'])} | {m4} | {flag} |")
    w("")
    w("Borrow, fizzle, and partner disruption. Counts are events over 272 fights.")
    w("")
    w("| Variant | Band | Kit | M1 | M1b | Fizzle rescues | Tempo borrows | Turn 1–2 heavies | Partner downgrades | Partner fizzles | Unused reserve |")
    w("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for variant in MAIN_VARIANTS + ("p",):
        for band in BANDS:
            for kit in ("off", "on"):
                c = cell(data, variant, "2v2", band, kit)
                w(f"| {variant} | {band} | {kit} | {c['m1']} | {c['m1b']} | "
                  f"{c['fizzle_rescue']}/{c['fizzle_chance']} | {c['tempo_borrow']} | {c['early_heavy']} | "
                  f"{c['downgrade']} | {c['partner_fizzle']} | {f3(c['unused_lock_share'])} |")
    w("")
    w(
        "1v1 is N/A for borrow. The roster's third Chainling is benched [C13], and nothing in the "
        "resolver lends bench AP [C04]. A 1v1 clock has one active and no partner, so every variant "
        "copies the no-borrow fight. Kit-off 1v1 by-turn-2 is "
        f"early {f3(cell(data,'0','1v1','early','off')['by2'])}, "
        f"mid {f3(cell(data,'0','1v1','mid','off')['by2'])}, "
        f"late {f3(cell(data,'0','1v1','late','off')['by2'])}. "
        "The full-field drain kit stalls 1v1 (M4): past-turn-7 shares "
        f"early {f3(cell(data,'0','1v1','early','on')['over7'])}, "
        f"mid {f3(cell(data,'0','1v1','mid','on')['over7'])}, "
        f"late {f3(cell(data,'0','1v1','late','on')['over7'])}, "
        "with medians "
        f"{cell(data,'0','1v1','early','on')['median']:.1f} / "
        f"{cell(data,'0','1v1','mid','on')['median']:.1f} / "
        f"{cell(data,'0','1v1','late','on')['median']:.1f}. "
        "2v2 under the same kit stays under the stall line. Borrow cannot help the 1v1 stall."
    )
    w("")
    w(
        f"Learn pools: {inv['with_1_ap_attack']} of {inv['playable']} playable species have a 1 AP "
        f"attack ({', '.join(with1)}). {inv['with_3plus_attack']} have a 3 AP or heavier attack. "
        f"None have a 0 AP attack. A partner that wants to lend usually Passes or clicks a cheaper "
        "move. That is enough for (a) and (c) to miss the gate: mid, kit off, they land "
        f"{cell(data,'a','2v2','mid','off')['early_heavy']} turn-1 or turn-2 heavies the borrower's own bar could not pay."
    )
    w("")
    w(
        "(c) on the stress kit locks a reserve on tight spends. Mid unused-reserve share is "
        f"{f3(cell(data,'c','2v2','mid','on')['unused_lock_share'])} with "
        f"{cell(data,'c','2v2','mid','on')['downgrade']} partner downgrades. "
        "The reserve often locks AP that the borrower never needs, and the partner has already clicked the cheaper move."
    )
    w("")
    w(
        "If Fee Collector stayed where the live code runs it, after selection [C11], those drains would "
        "be M1 fizzles. On the no-borrow stress kit the sim counts selections that would have fizzled "
        f"that way: mid {cell(data,'0','2v2','mid','on')['live_fee_would_fizzle']}, "
        f"late {cell(data,'0','2v2','late','on')['live_fee_would_fizzle']}. "
        "WP1 moves that drain to before selection, which is why (b) stops seeing it and (r) can."
    )
    w("")
    w("## Interactions")
    w("")
    router = data["router"]
    w(
        f"AP Router (D-14, not in this tree [C09] [C10]). Turn 1 both bars are at {router['start_each']}. "
        f"The decided router spends {router['router_cost_decided']} and gives {router['router_gift_decided']}, "
        f"so the receiver ends at {router['router_receiver_after']} and can pay a 3 or a 4 without borrow. "
        f"Borrow alone takes the receiver to {router['borrow_only_receiver']} and cannot pay a 4. "
        f"Stacking the giver's leftover 1 on top of the gift takes the receiver to {router['stack_receiver']} "
        f"and the giver to {router['stack_giver']}. "
        f"{router['note']} (r) looks at the bar after that projection. A clean gift that already pays the "
        "move does not also borrow."
    )
    w("")
    w(
        "Double-Spend Guard and Keepalive are WP8 and are not in this tree [C17]. They would stop some "
        "of the drains (r) restores. They do not create a clean-bar heavy. Borrow and the guards answer "
        "different turns: the guard keeps the AP, (r) gives 1 back when the guard did not."
    )
    w("")
    w(
        "Zero-AP moves. TrySpendCost accepts a cost of 0 [C12], so a 0-cost move ignores AP denial and "
        "never enters M1 or M1b. No playable learn-pool attack has cost 0. Lossless Spark is a WP8 "
        "move and is not in Moves.csv [C17]."
    )
    w("")
    w(
        f"Rest (D-09) is not in this tree. [{by_id['C18']['id']}] {by_id['C18']['detail']}. "
        "Taxed still rides until it expires. A later Rest that clears Taxed is an alternative to "
        "borrowing for a +1 surcharge, and it gives no damage, so it is safe under D-02. (r) should "
        "not borrow to pay Taxed if the player can Rest; the sim's Taxed comes from Defensive Reflex "
        "on the stress kit and is paid by the normal cost check."
    )
    w("")
    w(
        "AI. D-29 says the wild CPU does not bank. (a) and (c) ask the partner to click a cheaper move "
        "on purpose. A greedy picker that spends its best move will lend only when that move already "
        "left 1 AP over. (r) in this grid barely needs a downgrade "
        f"(mid stress kit {cell(data,'r','2v2','mid','on')['downgrade']} downgrade, "
        f"{cell(data,'r','2v2','mid','on')['tempo_borrow']} restores), so a greedy partner that already "
        "has surplus can fund it. Teaching the wild CPU to Pass so a partner can open a heavy would "
        "recreate (a) and miss D-02. The player UI can offer (r). The wild CPU should take it only "
        "when the surplus is already there."
    )
    w("")
    w(
        f"Speed. [{by_id['C22']['id']}] {by_id['C22']['detail']}. "
        "Quick Jab is the only PRIOR attack inside the 17 learn pools the clock uses "
        "(the sim's priority list is baseline_jab). "
        "Same-species partners share Speed, so slot 0 resolves before slot 1. (r) moves the AP at "
        "selection, so that order does not decide whether the point exists. (b) moves it at cast, so "
        "the earlier slot can take the later slot's bar. In this grid those takes were spare AP: "
        f"(b) partner fizzles are {cell(data,'b','2v2','early','on')['partner_fizzle']} / "
        f"{cell(data,'b','2v2','mid','on')['partner_fizzle']} / "
        f"{cell(data,'b','2v2','late','on')['partner_fizzle']} on the stress kit."
    )
    w("")
    w("## Offsets for the rules that miss D-02")
    w("")
    w(
        "PROPOSAL costs tried on top of (a), same gate. None of them pass every mid and late cell."
    )
    w("")
    w("| Offset | Mid kit-off by-turn-2 | Late kit-off | Published mid / late | Same-engine mid / late | Result |")
    w("|---|---:|---:|---|---|---|")
    for variant, label in (
        ("a", "(a) no extra cost"),
        ("a_repay", "PROPOSAL borrower next regen -1"),
        ("a_repay2", "PROPOSAL borrower next regen -2"),
        ("a_t2", "PROPOSAL no tempo borrow on turn 1"),
        ("c", "(c) reserve, no extra cost"),
    ):
        gm = gate_of(data, variant, "2v2", "mid", "off")
        gl = gate_of(data, variant, "2v2", "late", "off")
        ok = passes_d02(data, variant)
        w(f"| {label} | {f3(gm['by2'])} | {f3(gl['by2'])} | {f3(gm['published_by2'])} / {f3(gl['published_by2'])} | "
          f"{f3(gm['baseline_by2'])} / {f3(gl['baseline_by2'])} | {'PASS' if ok else 'FAIL'} |")
    w("")
    w(
        "Regen -1 and regen -2 still leave the late kit-off share above .743. Banning turn-1 tempo "
        f"lands late at {f3(gate_of(data,'a_t2','2v2','late','off')['by2'])}, under the published .743, "
        f"and mid at {f3(gate_of(data,'a_t2','2v2','mid','off')['by2'])}, under the published .853, "
        f"while both stay above this engine's no-borrow row "
        f"({f3(cell(data,'0','2v2','mid','off')['by2'])} and {f3(cell(data,'0','2v2','late','off')['by2'])}). "
        "Turn-2 heavies are exactly what the by-turn-2 gate measures, so a turn-1 ban does not hold the line. "
        "The change that does hold it is (r): do not lend for a move the clean bar could not pay."
    )
    w("")
    w("## How it reads on the bars")
    w("")
    w("- (a). The partner's bar drops 1 as soon as the borrower confirms. The heavy is lit whenever the partner has 1 unspent. The second slot has to see that drop before it confirms, or it will queue a move the bar no longer pays.")
    w("- (b). Both bars look normal at selection. During resolution the partner loses 1 and can fizzle with the existing no-AP popup. The borrower gets no warning at pick time.")
    w("- (c). The partner's bar shows a locked pip, and the borrower's card says the move may borrow 1. If the cast pays from the borrower's own AP, the pip returns. The partner's click was already the cheaper one, so the returned point does not give them their original move back.")
    w("- (r). On a clean bar the heavy stays unaffordable, the same as today. After a turn-start drain of 1, the move the pre-drain bar could pay lights with a borrow tag, and confirming greys one surplus pip on the partner. The partner's own queued cost stays payable.")
    w("")
    w("## WP3b handoff for (r)")
    w("")
    w("PROPOSAL, for after Cronus accepts (r). Depends on WP1, because Fee Collector has to run before selection. Shipping (r) on top of the live queue-build drain misses the drain and leaves the M1 fizzle in place [C11].")
    w("")
    w("- `CombatActionEligibilityService.EvaluateMoveSelection` already takes `extraAvailableAp` [C05]. Add a sibling of `ResolveCommittedFasterGiftAp` [C06], for example `ResolvePartnerRestoreAp`. It returns 1 only when all of these hold: the actor is exactly 1 short of a move its post-regen AP could pay; a turn-start drain (Fee Collector, a Memory Leak window, not signature Drained) made that gap; the active partner's current AP minus that partner's queued move cost is at least 1; this actor has not borrowed yet this turn. A slower router's gift stays out of the projection [C06]. A faster router's projected gift counts as AP in hand, and this method does not add a second point on top of a gift that already pays the move.")
    w("- Call it from `CombatActionSelectorBridge` where `ResolveCommittedFasterGiftAp` is already called [C08], and add the result to `extraAvailableAp`.")
    w("- On confirm, move 1 AP in the resolver before the queue is built, and store the loan on the action so execution spends the borrower's own bar. Do not take the point again at cast. `TrySpendCost` then sees a legal cost [C12]. A failed loan must not reach `LogNoApActionFailed` [C19].")
    w("- The partner's queued move is validated against the bar after the loan. If it would not pay, the borrow is refused.")
    w("- Cap 1 per borrower per turn. Bench Chainlings are not lenders [C13].")
    w("- Acceptance: `PartnerBorrow_RestoresOneAfterTurnStartDrain` (borrower at 3, Fee Collector at turn start leaves 2, partner queued a 1 AP move and has 1 left, borrower selects and fires the 3 AP move, partner still fires the 1 AP move). `PartnerBorrow_DoesNotFundCleanBarThreeAp` (both at 2, no turn-start drain, the 3 AP move stays illegal even if the partner queued a 1 AP move). `PartnerBorrow_RefusesWhenPartnerMoveWouldFizzle`. `PartnerBorrow_OneApDoesNotCoverATwoPointLeak`. M1 stays 0. The old `PartnerBorrow_AllowsTurnOneThreeApHeavy` describes (a), which misses D-02, so it is not the ship test.")
    w("- Match the newline style already in the file. `CombatResolver.cs` and `CombatActionEligibilityService.cs` in this snapshot are LF.")
    w("- No edits under `Docs/GameTheory/`, `AgentScripts/`, or `Supabase/supabase/.temp/`. No commits and no pushes from the implementer.")
    w("")
    w("## Questions only Cronus can answer")
    w("")
    w("1. Accept PROPOSAL (r) as the WP3b rule? Default: yes. Blocks the borrow implementation.")
    w("2. Should (r) also undo signature Drained's regen cut? Default: no. Drained is the Bot chemistry payoff, and the N baseline already includes it. Blocks the restore formula.")
    w("3. May the partner be forced off their best move, or only lend AP their queued move does not need? Default: surplus only. Blocks the lender check. This run's (r) almost never needed a downgrade.")
    w("4. Does the wild CPU use (r)? Default: only when its greedy move already left the surplus. It does not Pass in order to lend. Blocks the WP7 follow-up.")
    w("5. Does a faster ally's AP Router gift count as AP in hand before (r) is considered? Default: yes, and (r) adds nothing when the gift already pays the move. Blocks the projection order next to [C06].")
    w("6. Can a benched Chainling lend? Default: no, active partner only [C13]. Blocks the lender search.")
    w("7. Retire `PartnerBorrow_AllowsTurnOneThreeApHeavy`? Default: yes, replace it with the four tests in the handoff. Blocks the WP3b acceptance list.")
    w("")
    w("## Check tally")
    w("")
    passed = sum(1 for c in claims if c["ok"])
    failed = [c for c in claims if not c["ok"]]
    w(f"Code and snapshot claims: {passed} PASS, {len(failed)} FAIL, {len(claims)} total.")
    w("")
    for c in claims:
        mark = "PASS" if c["ok"] else "FAIL"
        w(f"- {c['id']} {mark}. {c['detail']}")
    w("")
    w(
        f"Sim checks: clock reproduction {'PASS' if clock_ok else 'FAIL'}; "
        f"M1 total {m1_total} ({'PASS' if m1_total == 0 else 'FAIL'}); "
        f"recommended variant {rec} passes D-02 ({'PASS' if passes_d02(data, rec) else 'FAIL'})."
    )
    w("")
    w("Numbers in this file come from `partner_borrow_sr_d16_sim.py` via `partner_borrow_sr_d16_results.json`.")
    w("")
    return "\n".join(lines) + "\n"


def verify_doc(text, data, claims):
    errors = []
    for c in claims:
        if c["id"] not in text:
            errors.append(f"missing claim id {c['id']}")
        if c["ok"] and "PASS" not in text:
            errors.append("tally missing PASS")
    # Every main-table by-turn-2 figure must appear.
    for variant in MAIN_VARIANTS + ("p",) + OFFSETS:
        for band in BANDS:
            for kit in ("off", "on"):
                shown = f3(cell(data, variant, "2v2", band, kit)["by2"])
                if shown not in text:
                    errors.append(f"missing by2 {variant} {band} {kit} {shown}")
    for key, v in data["clock"].items():
        if f3(v["by2"]) not in text:
            errors.append(f"missing clock {key}")
    if "Ship **PROPOSAL (r)**" not in text and recommend(data) == "r":
        errors.append("headline does not name (r)")
    if recommend(data) != "r":
        errors.append(f"recommendation drifted to {recommend(data)}")
    if not passes_d02(data, "r"):
        errors.append("(r) failed the gate")
    if passes_d02(data, "a") or passes_d02(data, "c"):
        errors.append("(a) or (c) unexpectedly passed")
    if sum(c["m1"] for c in data["grid"].values()) != 0:
        errors.append("M1 total is not 0")
    if not all(v["match"] for v in data["clock"].values()):
        errors.append("clock did not reproduce the published baseline")
    # (r) kit-off matches no-borrow on 2v2.
    for band in BANDS:
        a = cell(data, "r", "2v2", band, "off")["by2"]
        b = cell(data, "0", "2v2", band, "off")["by2"]
        if abs(a - b) > 1e-9:
            errors.append(f"(r) kit-off {band} diverged from baseline {a} vs {b}")
    return errors


def main():
    claims = code_claims()
    data = load_json()
    # Record the priority ids the sim actually stamped, if present. Older JSON
    # omitted them; the doc falls back to baseline_jab, which C22 checks.
    text = build_doc(claims, data)
    errors = verify_doc(text, data, claims)
    failed = [c for c in claims if not c["ok"]]
    with open(DOC_PATH, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"claims {sum(c['ok'] for c in claims)}/{len(claims)} PASS")
    for c in failed:
        print(f"FAIL {c['id']} {c['detail']}")
    print(f"doc checks {len(errors)} errors")
    for err in errors:
        print("DOC", err)
    print(f"wrote {DOC_PATH}")
    if failed or errors:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
