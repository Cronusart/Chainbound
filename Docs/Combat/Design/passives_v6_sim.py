#!/usr/bin/env python3
"""Passives v6 fight clock. PROPOSAL arms on the package-N body.

Reproduces the published package-N by-turn-2 counts, then measures pooled
passive contribution and the proposal arms. The drain clock is the existing
speed-and-priority fight with hostile drains. It is not the N ceiling.

  CB_SNAP=/tmp/cb_snap_r61 python3 passives_v6_sim.py
"""

from __future__ import annotations

import inspect
import os
import statistics
import sys
import time
import zlib
from collections import Counter

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap_r61")
os.environ["CB_SNAP"] = SNAP
os.environ["CB_SNAPSHOT"] = SNAP
sys.path.insert(0, os.path.join(SNAP, "Docs/Combat/Design"))

import passives_statuses_v4_sim as m  # noqa: E402
import hp_no_caps_sim as hp  # noqa: E402
import drain_guard_zero_ap_sim as dg  # noqa: E402

PUBLISHED = {
    ("1v1", "early"): 104,
    ("1v1", "mid"): 90,
    ("1v1", "late"): 52,
    ("2v2", "early"): 240,
    ("2v2", "mid"): 232,
    ("2v2", "late"): 202,
}
BANDS = (("early", "C0"), ("mid", "C2"), ("late", "late"))
GATED = (("1v1", "mid"), ("1v1", "late"), ("2v2", "mid"), ("2v2", "late"))
MEAN_SLACK = 0.02
SEEDS = (20261127, 20261128, 20261129, 20261130)
POOLED = {
    "uplink": "validape",
    "kindling": "cinislug",
    "streamlined_flow": "humpacked",
    "parallel_passive": "crackett",
    "immutable_ledger": "blockwyrm",
    "patience_passive": "hopoch",
    "status_resistance": "hopoch",
}

FLAGS = {
    "honest": False,
    "deep": "",
    "jitter": None,
    "count": False,
    "trig": False,
    "ledger_full": False,
    "dsg_cost": False,
    "gecko": False,
}
COUNT = Counter()


def patch_burst_gate() -> None:
    """The drain clock still opens Low AP Burst at 2 AP. Live data is 1."""
    src = inspect.getsource(dg.turn_start)
    old = 'if "low_ap_burst" in u.passives and u.ap <= 2:'
    new = 'if "low_ap_burst" in u.passives and u.ap <= 1:'
    if old not in src:
        print("SIM burst_patch skipped")
        return
    exec(compile(src.replace(old, new, 1), "turn_start_burst1", "exec"), dg.__dict__)
    print("SIM burst_patch live gate is APAtMost 1; no arm equips low_ap_burst")


patch_burst_gate()
ORIG_END = m.end_unit
ORIG_CAST = m.cast_move
ORIG_RAW = m.raw_hit
ORIG_REGEN = m.regen
ORIG_TURN = dg.turn_start
ORIG_DRAIN = dg.hostile_drain
ORIG_PICK = dg.pick


def raw_hit(att, dfn, move, cells, mode, soften):
    dmg, rel = ORIG_RAW(att, dfn, move, cells, mode, soften)
    if "bedrock" in dfn.passives:
        dmg *= 0.90
    if "defensive_reflex" in dfn.passives:
        dmg *= 0.80
    if FLAGS["ledger_full"] and "immutable_ledger" in dfn.passives and not dfn.ledger_used:
        dmg *= 0.80
    if FLAGS["jitter"] is not None:
        key = (
            f"{FLAGS['jitter']}|{att.sid}|{getattr(att, 'slot', 0)}|{dfn.sid}|"
            f"{getattr(dfn, 'slot', 0)}|{move.get('id')}|{int(att.hp)}|{int(dfn.hp)}|{int(att.ap)}"
        )
        roll = (zlib.adler32(key.encode("utf-8")) & 0xFFFFFFFF) % 10000 / 10000.0
        dmg *= 1.0 + (roll * 2.0 - 1.0) * 0.03
    return dmg, rel


def cast_move(att, foes, ally, move, cells, mode, soften, riders, chem_on=True):
    before = att.stages["mdef"]
    before_ledger = {id(foe): foe.ledger_used for foe in foes}
    if FLAGS["count"]:
        if move.get("stages") or move.get("statuses"):
            COUNT["riders"] += 1
        if move.get("prior"):
            COUNT["priority_casts"] += 1
    if FLAGS["trig"] and "streamlined_flow" in att.passives and att.hp > 0.70 * att.maxhp:
        COUNT["flow_above"] += 1
    ORIG_CAST(att, foes, ally, move, cells, mode, soften, riders, chem_on=chem_on)
    if FLAGS["trig"]:
        if "streamlined_flow" in att.passives and att.stages["mdef"] < before:
            COUNT["flow_drops"] += 1
        for foe in foes:
            if "immutable_ledger" in foe.passives and foe.ledger_used and not before_ledger.get(id(foe), False):
                COUNT["ledger_first"] += 1
    if FLAGS["honest"] and "streamlined_flow" in att.passives and move.get("ap", 0) <= 1:
        if att.stages["mdef"] < before:
            att.stages["mdef"] = before
    if FLAGS["gecko"]:
        for unit in [att, *foes]:
            if (
                "gecko_guard" in unit.passives
                and not getattr(unit, "gecko_used", False)
                and unit.alive
                and unit.hp > 0
                and unit.hp <= 0.50 * unit.maxhp
            ):
                unit.gecko_used = True
                unit.add_stage("mdef", 2)
                unit.add_stage("spd", 1)


def end_unit(u, mode):
    if FLAGS["trig"] and "patience_passive" in u.passives and u.alive:
        COUNT["patience_holders"] += 1
    before = u.stages["mdef"] if u.alive else 0
    if u.alive and u.hp > 0 and "zero_balance" in u.passives and u.ap <= 0:
        anchor = getattr(u, "core", u.maxhp)
        u.hp = min(u.maxhp, u.hp + max(1, int(anchor * 0.04)))
    if u.alive and u.hp > 0 and "deep_sustain" in u.passives:
        anchor = getattr(u, "core", u.maxhp)
        if FLAGS["deep"] == "live":
            u.hp = min(u.maxhp, u.hp + max(1, int(anchor * 0.03)))
        elif FLAGS["deep"] == "low" and u.hp < 0.50 * u.maxhp:
            u.hp = min(u.maxhp, u.hp + max(1, int(anchor * 0.05)))
    ORIG_END(u, mode)
    if FLAGS["trig"] and "patience_passive" in u.passives and u.alive and u.stages["mdef"] > before:
        COUNT["patience_raises"] += 1


def regen(u, mode):
    ORIG_REGEN(u, mode)
    if "turn_start_ap_gain" in u.passives:
        u.ap = min(m.AP_CAP, u.ap + 1)


def turn_start(a, b, stats, turn):
    touched = []
    if FLAGS["dsg_cost"]:
        for unit in list(a) + list(b):
            if getattr(unit, "tax_next", False):
                unit.regen_base = max(0, unit.regen_base - 1)
                unit.tax_next = False
                touched.append(unit)
    ORIG_TURN(a, b, stats, turn)
    for unit in touched:
        unit.regen_base += 1


def hostile_drain(unit, amount, stats, source):
    room = None
    ap_before = 0
    if unit is not None and getattr(unit, "allowance", None) is not None:
        room = max(0, unit.allowance - unit.drain_taken)
        ap_before = unit.ap
    taken = ORIG_DRAIN(unit, amount, stats, source)
    if FLAGS["dsg_cost"] and unit is not None and room is not None and amount > room and ap_before > room:
        unit.tax_next = True
    return taken


def pick(u, foes, allies, cells, turn):
    act = ORIG_PICK(u, foes, allies, cells, turn)
    if "dry_fire" in u.passives and getattr(u, "started_zero", False) and act.get("kind") != "pass":
        act = dict(act)
        act["prior"] = True
    return act


m.raw_hit = raw_hit
m.cast_move = cast_move
m.end_unit = end_unit
m.regen = regen
dg.turn_start = turn_start
dg.hostile_drain = hostile_drain
dg.pick = pick


def summarize(turns):
    n = len(turns)
    by2 = sum(1 for turn in turns if turn <= 2)
    return {
        "n": n,
        "by2": by2,
        "share": round(by2 / n, 4) if n else 0,
        "mean": round(sum(turns) / n, 4) if n else 0,
        "median": statistics.median(turns) if turns else 0,
        "past7": round(sum(1 for turn in turns if turn > 7) / n, 4) if n else 0,
    }


def emit(arm, out, baseline=None):
    for fmt, band in (("1v1", "early"), ("1v1", "mid"), ("1v1", "late"),
                      ("2v2", "early"), ("2v2", "mid"), ("2v2", "late")):
        rec = out[(fmt, band)]
        pub = PUBLISHED[(fmt, band)]
        base = baseline[(fmt, band)]["by2"] if baseline else pub
        delta_base = rec["by2"] - base
        delta_pub = rec["by2"] - pub
        gated = (fmt, band) in GATED
        gate = "report"
        if gated and baseline is not None:
            short_mean = rec["mean"] < baseline[(fmt, band)]["mean"] - MEAN_SLACK
            gate = "FAIL" if delta_base > 0 or short_mean else "pass"
        elif gated:
            gate = "pass" if delta_pub == 0 else "FAIL"
        print(
            f"SIM {arm} {fmt} {band} by2={rec['by2']}/{rec['n']} share={rec['share']} "
            f"mean={rec['mean']} median={rec['median']} past7={rec['past7']} "
            f"published={pub} d_pub={delta_pub:+d} d_base={delta_base:+d} gate={gate}",
            flush=True,
        )


def grid_n(playable, cells, lo, hi, holders=()):
    out = {}
    hold = {sid: {"n": 0, "w": 0} for sid in holders}
    first0 = 0
    fights = 0
    for band, build in BANDS:
        hp.CTX["build"] = build
        FLAGS["trig"] = False
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            FLAGS["trig"] = band == "mid" and fmt == "1v1" and FLAGS["count"]
            turns = []
            for ka, kb in hp.pairs(playable):
                turn, killer, first, _tie = m.fight(
                    ka, kb, "mid", "live", "signature", "current", cells, lo, hi, copies)
                turns.append(turn)
                fights += 1
                if first == 0:
                    first0 += 1
                if fmt == "1v1" and band == "mid":
                    sid = ka["sp"]["id"]
                    if sid in hold:
                        hold[sid]["n"] += 1
                        if killer == 0:
                            hold[sid]["w"] += 1
            out[(fmt, band)] = summarize(turns)
    FLAGS["trig"] = False
    return out, hold, first0, fights


def grid_dg(playable, cells):
    out = {}
    for band, build in BANDS:
        hp.CTX["build"] = build
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            turns = []
            for ka, kb in hp.pairs(playable):
                turn, _killer, _stats = dg.fight(ka, kb, cells, copies, Counter())
                turns.append(turn)
            out[(fmt, band)] = summarize(turns)
    return out


def grid_n_gated(playable, cells, lo, hi, wanted):
    out = {}
    for band, build in BANDS:
        hp.CTX["build"] = build
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            if (fmt, band) not in wanted:
                continue
            turns = []
            for ka, kb in hp.pairs(playable):
                turn, _k, _f, _t = m.fight(
                    ka, kb, "mid", "live", "signature", "current", cells, lo, hi, copies)
                turns.append(turn)
            out[(fmt, band)] = summarize(turns)
    return out


def grid_dg_gated(playable, cells, wanted):
    out = {}
    for band, build in BANDS:
        hp.CTX["build"] = build
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            if (fmt, band) not in wanted:
                continue
            turns = []
            for ka, kb in hp.pairs(playable):
                turn, _k, _s = dg.fight(ka, kb, cells, copies, Counter())
                turns.append(turn)
            out[(fmt, band)] = summarize(turns)
    return out


def cloned(playable):
    return [dg.clone_kit(kit) for kit in playable]


def grant(kits, pid, types=None, drop="status_resistance"):
    for kit in kits:
        if types is not None and kit["sp"]["type"] not in types:
            continue
        if pid in kit["passives"]:
            continue
        if len(kit["passives"]) >= 2:
            if drop in kit["passives"]:
                kit["passives"].remove(drop)
            else:
                continue
        kit["passives"].append(pid)


def clear_flags():
    FLAGS["honest"] = False
    FLAGS["deep"] = ""
    FLAGS["jitter"] = None
    FLAGS["count"] = False
    FLAGS["trig"] = False
    FLAGS["ledger_full"] = False
    FLAGS["dsg_cost"] = False
    FLAGS["gecko"] = False


def judge(name, arm, baseline, jitter_max=None):
    fails = []
    for key in GATED:
        reasons = []
        if arm[key]["by2"] > baseline[key]["by2"]:
            reasons.append(f"by2 {arm[key]['by2']}>{baseline[key]['by2']}")
        if arm[key]["mean"] < baseline[key]["mean"] - MEAN_SLACK:
            reasons.append(f"mean {arm[key]['mean']:.4f}<{baseline[key]['mean'] - MEAN_SLACK:.4f}")
        if jitter_max and key in jitter_max and arm[key]["by2"] > jitter_max[key]:
            reasons.append(f"by2 {arm[key]['by2']}>jitter_ceiling {jitter_max[key]}")
        if reasons:
            fails.append(f"{key[0]} {key[1]}: {'; '.join(reasons)}")
    if not fails:
        print(f"GATE {name} D02 PASS", flush=True)
    else:
        print(f"GATE {name} D02 FAIL " + " | ".join(fails), flush=True)


def jitter_n(name, playable, cells, lo, hi, baseline, seed_base):
    """A seed fails only when it is shorter than that same seed's baseline."""
    fails = []
    for seed in SEEDS:
        FLAGS["jitter"] = seed
        row = grid_n_gated(playable, cells, lo, hi, set(GATED))
        bits = []
        for key in GATED:
            delta = row[key]["by2"] - seed_base[seed][key]
            bits.append(f"{key[0]}_{key[1]}={row[key]['by2']}({delta:+d})")
            if delta > 0:
                fails.append(f"{seed} {key[0]} {key[1]} {delta:+d}")
        print(f"JITTER {name} {seed} " + " ".join(bits), flush=True)
    FLAGS["jitter"] = None
    print(f"GATE {name} SEEDS {'PASS' if not fails else 'FAIL ' + ', '.join(fails)}", flush=True)


def main() -> int:
    t0 = time.perf_counter()
    world = dg.prepare_world()
    playable = world["playable"]
    cells = world["cells"]
    lo, hi = hp.CTX["lo"], hp.CTX["hi"]
    print(
        f"SIM species {len(playable)} pairs {len(playable) * (len(playable) - 1)} "
        f"hp_lo {lo} hp_hi {hi} opt {hp.CTX['opt']}",
        flush=True,
    )
    FLAGS["count"] = True
    base, hold, first0, fights = grid_n(playable, cells, lo, hi, holders=set(POOLED.values()))
    FLAGS["count"] = False
    emit("baseline", base)
    matched = all(base[key]["by2"] == PUBLISHED[key] for key in PUBLISHED)
    print(
        f"BASE match={str(matched).lower()} published=104/90/52 240/232/202 "
        f"first_team0={first0}/{fights} riders={COUNT['riders']} priority_casts={COUNT['priority_casts']}",
        flush=True,
    )
    print(
        f"TRIG mid1v1 patience_holders={COUNT['patience_holders']} patience_raises={COUNT['patience_raises']} "
        f"flow_above={COUNT['flow_above']} flow_drops={COUNT['flow_drops']} ledger_first={COUNT['ledger_first']}",
        flush=True,
    )
    if not matched:
        print("SIM baseline did not reproduce the published package-N counts", flush=True)
        return 1

    print(
        "SIM jitter baseline envelope",
        flush=True,
    )
    jitter_max = {key: base[key]["by2"] for key in GATED}
    seed_base = {}
    for seed in SEEDS:
        FLAGS["jitter"] = seed
        row = grid_n_gated(playable, cells, lo, hi, set(GATED))
        seed_base[seed] = {key: row[key]["by2"] for key in GATED}
        bits = []
        for key in GATED:
            jitter_max[key] = max(jitter_max[key], row[key]["by2"])
            bits.append(f"{key[0]}_{key[1]}={row[key]['by2']}")
        print(f"JITTER baseline {seed} " + " ".join(bits), flush=True)
    FLAGS["jitter"] = None
    print(
        "SIM jitter_ceiling "
        + " ".join(f"{key[0]}_{key[1]}={jitter_max[key]}" for key in GATED),
        flush=True,
    )

    for pid, sid in POOLED.items():
        kits = cloned(playable)
        for kit in kits:
            if pid in kit["passives"]:
                kit["passives"].remove(pid)
        arm, arm_hold, _f, _n = grid_n(kits, cells, lo, hi, holders=(sid,))
        base_w = hold[sid]
        now = arm_hold[sid]
        for key in GATED:
            print(
                f"CONTRIB strip {pid} {key[0]} {key[1]} by2={arm[key]['by2']} "
                f"d_by2={arm[key]['by2'] - base[key]['by2']:+d} "
                f"d_mean={arm[key]['mean'] - base[key]['mean']:+.4f}",
                flush=True,
            )
        print(
            f"CONTRIB holder {pid} {sid} 1v1 mid base_w={base_w['w']}/{base_w['n']} "
            f"stripped_w={now['w']}/{now['n']}",
            flush=True,
        )

    def run_n(name, kits, **flags):
        clear_flags()
        FLAGS.update(flags)
        started = time.perf_counter()
        arm, _h, _f, _n = grid_n(kits, cells, lo, hi)
        emit(name, arm, base)
        judge(name, arm, base, jitter_max)
        print(f"SIM elapsed {name} {time.perf_counter() - started:.1f}s", flush=True)
        return arm

    run_n("honest_flow", playable, honest=True)
    jitter_n("honest_flow", playable, cells, lo, hi, base, seed_base)

    deep_kits = cloned(playable)
    grant(deep_kits, "deep_sustain")
    run_n("deep_live", deep_kits, deep="live")
    run_n("deep_low", deep_kits, deep="low")
    jitter_n("deep_low", deep_kits, cells, lo, hi, base, seed_base)

    mined = cloned(playable)
    grant(mined, "bedrock", types=(8,))
    run_n("bedrock", mined)
    jitter_n("bedrock", mined, cells, lo, hi, base, seed_base)

    zeros = cloned(playable)
    grant(zeros, "zero_balance")
    run_n("zero_balance", zeros)
    jitter_n("zero_balance", zeros, cells, lo, hi, base, seed_base)

    gift = cloned(playable)
    grant(gift, "turn_start_ap_gain")
    run_n("ap_gift", gift)

    reflex = cloned(playable)
    grant(reflex, "defensive_reflex")
    run_n("reflex", reflex)

    clear_flags()
    FLAGS["ledger_full"] = True
    run_n("ledger_full", playable, ledger_full=True)

    gecko = cloned(playable)
    grant(gecko, "gecko_guard", types=(6,))
    run_n("gecko_live", gecko, gecko=True)

    clear_flags()
    print("SIM drain_clock control is speed plus priority plus pool drains, not the N ceiling", flush=True)
    started = time.perf_counter()
    drain_base = grid_dg(playable, cells)
    emit("drain_control", drain_base, base)
    print(f"SIM elapsed drain_control {time.perf_counter() - started:.1f}s", flush=True)

    dsg = cloned(playable)
    grant(dsg, "double_spend_guard")
    clear_flags()
    dsg_out = grid_dg(dsg, cells)
    emit("dsg", dsg_out, base)
    judge("dsg", dsg_out, base, jitter_max)
    for key in GATED:
        print(
            f"CONTRIB dsg_vs_drain {key[0]} {key[1]} by2={dsg_out[key]['by2']} "
            f"d_drain={dsg_out[key]['by2'] - drain_base[key]['by2']:+d} "
            f"d_mean={dsg_out[key]['mean'] - drain_base[key]['mean']:+.4f}",
            flush=True,
        )

    clear_flags()
    FLAGS["dsg_cost"] = True
    cost_out = grid_dg(dsg, cells)
    emit("dsg_cost", cost_out, base)
    judge("dsg_cost", cost_out, base, jitter_max)
    for key in GATED:
        print(
            f"CONTRIB dsg_cost_vs_drain {key[0]} {key[1]} by2={cost_out[key]['by2']} "
            f"d_drain={cost_out[key]['by2'] - drain_base[key]['by2']:+d}",
            flush=True,
        )
    FLAGS["dsg_cost"] = False

    dry = cloned(playable)
    grant(dry, "dry_fire", types=(11,))
    dry_out = grid_dg(dry, cells)
    emit("dry_fire", dry_out, base)
    judge("dry_fire", dry_out, base, jitter_max)
    for key in GATED:
        print(
            f"CONTRIB dry_fire_vs_drain {key[0]} {key[1]} d_drain="
            f"{dry_out[key]['by2'] - drain_base[key]['by2']:+d}",
            flush=True,
        )

    zero_d = cloned(playable)
    grant(zero_d, "zero_balance")
    zero_d_out = grid_dg(zero_d, cells)
    emit("zero_balance_drain", zero_d_out, base)
    judge("zero_balance_drain", zero_d_out, base, jitter_max)

    # Jitter the two drain arms that can give AP back. Gated cells only.
    for name, kits, cost in (("dsg", dsg, False), ("dsg_cost", dsg, True)):
        seed_fail = []
        for seed in SEEDS:
            FLAGS["jitter"] = seed
            FLAGS["dsg_cost"] = cost
            row = grid_dg_gated(kits, cells, set(GATED))
            bits = []
            for key in GATED:
                delta = row[key]["by2"] - base[key]["by2"]
                bits.append(f"{key[0]}_{key[1]}={row[key]['by2']}({delta:+d})")
                if delta > 0:
                    seed_fail.append(f"{seed} {key[0]} {key[1]} {delta:+d}")
            print(f"JITTER {name} {seed} " + " ".join(bits), flush=True)
        FLAGS["jitter"] = None
        FLAGS["dsg_cost"] = False
        print(f"GATE {name} SEEDS {'PASS' if not seed_fail else 'FAIL ' + ', '.join(seed_fail)}", flush=True)

    print(f"SIM total_s {time.perf_counter() - t0:.1f}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
