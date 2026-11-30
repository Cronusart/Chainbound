#!/usr/bin/env python3
"""Passives v5 fight clock. PROPOSAL arms on the package-N body.

Reproduces the package-N clock (no scripted denial, no priority sort) and
then the turn-order clock (speed, priority block, pool drains, signature
riders). Every printed number is computed here.

  CB_SNAP=/tmp/cb_snap python3 passives_v5_sim.py
"""

from __future__ import annotations

import os
import random
import sys
from collections import Counter

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap")
os.environ["CB_SNAP"] = SNAP
sys.path.insert(0, os.path.join(SNAP, "Docs/Combat/Design"))

import drain_guard_zero_ap_sim as dg  # noqa: E402
import hp_no_caps_sim as hp  # noqa: E402
import passives_statuses_v4_sim as m  # noqa: E402

PUBLISHED = {
    ("1v1", "early"): 0.382,
    ("1v1", "mid"): 0.331,
    ("1v1", "late"): 0.191,
    ("2v2", "early"): 0.882,
    ("2v2", "mid"): 0.853,
    ("2v2", "late"): 0.743,
}
GATED = {("1v1", "mid"), ("1v1", "late"), ("2v2", "mid"), ("2v2", "late")}
MEAN_SLACK = 0.02
SEEDS = (20261104, 20261105, 20261106, 20261107)

# Proposal switches. None of these are live data.
PATIENCE_CAP = None
HONEST_FLOW = False
GECKO = None  # "live" or "speed"
HASHRATE = False
DRY_FIRE = False
DEEP = False
JITTER = None  # seed int, or None

ORIG_END = m.end_unit
ORIG_CAST = m.cast_move
ORIG_RAW = m.raw_hit
ORIG_TURN = dg.turn_start
ORIG_PICK = dg.pick


def restore():
    global PATIENCE_CAP, HONEST_FLOW, GECKO, HASHRATE, DRY_FIRE, JITTER
    PATIENCE_CAP = None
    HONEST_FLOW = False
    GECKO = None
    HASHRATE = False
    DRY_FIRE = False
    DEEP = False
    JITTER = None
    m.end_unit = ORIG_END
    m.cast_move = ORIG_CAST
    m.raw_hit = ORIG_RAW
    dg.turn_start = ORIG_TURN
    dg.pick = ORIG_PICK


def end_unit(u, mode):
    before = u.stages["mdef"]
    ORIG_END(u, mode)
    if PATIENCE_CAP is not None and "patience_passive" in u.passives:
        if u.stages["mdef"] > PATIENCE_CAP and u.stages["mdef"] > before:
            u.stages["mdef"] = max(before, PATIENCE_CAP)
    if DEEP and u.alive and u.hp > 0 and u.hp < 0.50 * u.maxhp and "deep_sustain" in u.passives:
        heal = max(1, int(getattr(u, "core", u.maxhp) * 0.05))
        u.hp = min(u.maxhp, u.hp + heal)


def raw_hit(att, dfn, move, cells, mode, soften):
    dmg, rel = ORIG_RAW(att, dfn, move, cells, mode, soften)
    if JITTER is not None:
        key = (
            f"{JITTER}|{att.sid}|{att.slot}|{dfn.sid}|{dfn.slot}|"
            f"{move.get('id')}|{int(att.hp)}|{int(dfn.hp)}|{int(att.ap)}"
        )
        roll = random.Random(key).random()
        dmg *= 1.0 + (roll * 2.0 - 1.0) * 0.03
    return dmg, rel


def turn_start(a, b, stats, turn):
    ORIG_TURN(a, b, stats, turn)
    for u in list(a) + list(b):
        u.hash_used = False


def pick(u, foes, allies, cells, turn):
    act = ORIG_PICK(u, foes, allies, cells, turn)
    if DRY_FIRE and "dry_fire" in u.passives and getattr(u, "started_zero", False):
        if act.get("kind") not in ("pass",):
            act = dict(act)
            act["prior"] = True
            act["dry_fire"] = True
    return act


def cast_move(att, foes, ally, move, cells, mode, soften, riders, chem_on=True):
    before = att.stages["mdef"]
    ORIG_CAST(att, foes, ally, move, cells, mode, soften, riders, chem_on)
    if HONEST_FLOW and "streamlined_flow" in att.passives and move.get("ap", 0) <= 1:
        # The live passive drops Def on every action above 70% HP, including a
        # 1 AP move whose cost the floor does not reduce. PROPOSAL: no drop then.
        if att.stages["mdef"] == before - 1:
            att.stages["mdef"] = before
    if GECKO:
        for unit in [att] + [f for f in foes]:
            if unit.sid != "gilarime" or getattr(unit, "gecko_used", False) or not unit.alive:
                continue
            if unit.hp > 0.50 * unit.maxhp:
                continue
            unit.gecko_used = True
            if GECKO == "live":
                unit.add_stage("mdef", 2)
                unit.add_stage("spd", 1)
            elif GECKO == "speed":
                unit.add_stage("spd", 2)
    if HASHRATE and att.sid in ("kodiax", "minefolk") and att.alive and not getattr(att, "hash_used", False):
        att.hash_used = True
        if att.stages["matk"] < 2:
            att.add_stage("matk", 1)
        att.add_stage("mdef", -1)


def install():
    m.end_unit = end_unit
    m.cast_move = cast_move
    m.raw_hit = raw_hit
    dg.turn_start = turn_start
    dg.pick = pick


def cell_stats(turns):
    n = len(turns)
    k2 = sum(1 for t in turns if t <= 2)
    past7 = sum(1 for t in turns if t > 7)
    ordered = sorted(turns)
    return {
        "n": n,
        "by2_n": k2,
        "by2": k2 / n,
        "mean": sum(turns) / n,
        "median": ordered[n // 2],
        "past7": past7 / n,
    }


def run_n_clock(playable, cells):
    out = {}
    lo, hi = hp.CTX["lo"], hp.CTX["hi"]
    for band, build in dg.BAND_BUILD.items():
        hp.CTX["build"] = build
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            turns = []
            for ka, kb in hp.pairs(playable):
                turn, _killer, _first, _tie = m.fight(
                    ka, kb, "mid", "live", "signature", "current", cells, lo, hi, copies)
                turns.append(turn)
            out[(fmt, band)] = cell_stats(turns)
    return out


def run_order(kits, cells, only=None):
    out = {}
    for band, build in dg.BAND_BUILD.items():
        hp.CTX["build"] = build
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            if only is not None and (fmt, band) not in only:
                continue
            turns = []
            for ka, kb in hp.pairs(kits):
                turn, _killer, _stats = dg.fight(ka, kb, cells, copies)
                turns.append(turn)
            out[(fmt, band)] = cell_stats(turns)
    return out


def count_triggers(kits, cells):
    """One mid 1v1 pass that records how often the live pooled passives fire."""
    hp.CTX["build"] = "C2"
    counts = Counter()
    fights = 0
    seen_ledger = 0
    for ka, kb in hp.pairs(kits):
        fights += 1
        a = dg.prepare_units(ka, 0, 1)
        b = dg.prepare_units(kb, 1, 1)
        for turn in range(1, m.TURN_CAP + 1):
            dg.turn_start(a, b, Counter(), turn)
            for u in a + b:
                if "patience_passive" in u.passives:
                    counts["patience_holders"] += 1
                if "streamlined_flow" in u.passives and u.hp > 0.70 * u.maxhp:
                    counts["flow_above70"] += 1
                if "immutable_ledger" in u.passives:
                    counts["ledger_holders"] += 1
            planned = []
            for u in [x for x in a + b if x.alive]:
                foes = b if u.team == 0 else a
                allies = [x for x in (a if u.team == 0 else b) if x is not u]
                act = dg.pick(u, [f for f in foes if f.alive], allies, cells, turn)
                planned.append((u, act))
            planned.sort(key=lambda row: (
                0 if row[1].get("prior") else 1, -row[0].speed(), row[0].team, row[0].slot,
            ))
            for u, act in planned:
                if not u.alive:
                    continue
                foes = b if u.team == 0 else a
                allies = [x for x in (a if u.team == 0 else b) if x is not u]
                before_def = {id(x): x.stages["mdef"] for x in a + b}
                before_ledger = {id(x): x.ledger_used for x in a + b}
                dg.execute(u, act, foes, allies, cells, Counter(), turn)
                for x in a + b:
                    if "streamlined_flow" in x.passives and x.stages["mdef"] < before_def[id(x)]:
                        counts["flow_def_drops"] += 1
                    if "immutable_ledger" in x.passives and x.ledger_used and not before_ledger[id(x)]:
                        counts["ledger_first_hits"] += 1
                        seen_ledger += 1
                if not any(x.alive for x in a) or not any(x.alive for x in b):
                    break
            before_pat = {id(x): x.stages["mdef"] for x in a + b}
            dg.end_turn(a, b, Counter(), turn)
            for x in a + b:
                if "patience_passive" in x.passives and x.stages["mdef"] > before_pat[id(x)]:
                    counts["patience_def_raises"] += 1
            for x in a + b:
                if not x.alive or "patience_passive" not in x.passives:
                    continue
                if x.stages["mdef"] > 0:
                    counts["patience_def_positive_end"] += 1
            if not any(x.alive for x in a) or not any(x.alive for x in b):
                break
    counts["fights"] = fights
    return counts


def fmt_cell(tag, fmt, band, st, extra=""):
    return (
        f"{tag} {fmt} {band} n={st['n']} by2_n={st['by2_n']} by2={st['by2']:.4f} "
        f"mean={st['mean']:.3f} median={st['median']:.2f} past7={st['past7']:.4f}{extra}"
    )


def gate(name, arm, control, nclock):
    fails = []
    for key in GATED:
        a = arm[key]
        c = control[key]
        n = nclock[key]
        reasons = []
        if a["by2_n"] > c["by2_n"]:
            reasons.append(f"by2_n {a['by2_n']}>{c['by2_n']} vs control")
        if a["mean"] < c["mean"] - MEAN_SLACK:
            reasons.append(f"mean {a['mean']:.3f}<{c['mean'] - MEAN_SLACK:.3f}")
        if reasons:
            fails.append(f"{key[0]} {key[1]}: {'; '.join(reasons)}")
    m6 = []
    for key in GATED:
        if arm[key]["by2_n"] > nclock[key]["by2_n"]:
            m6.append(f"{key[0]} {key[1]} {arm[key]['by2_n']}>{nclock[key]['by2_n']}")
    m6_txt = "M6 PASS under N by2" if not m6 else "M6 FAIL " + ",".join(m6)
    if not fails:
        return f"GATE {name} {m6_txt} SAME_ENGINE PASS"
    return f"GATE {name} {m6_txt} SAME_ENGINE FAIL " + " | ".join(fails)


def clone_kits(playable):
    return [dg.clone_kit(k) for k in playable]


def by_id(kits):
    return {k["sp"]["id"]: k for k in kits}


def give(kit, pid, drop=None):
    if pid in kit["passives"]:
        return
    if len(kit["passives"]) >= 2:
        if drop and drop in kit["passives"]:
            kit["passives"].remove(drop)
        else:
            dg.add_passive(kit, pid)
            return
    kit["passives"].append(pid)


def arm_dsg(playable, drop_hopoch):
    kits = clone_kits(playable)
    for kit in kits:
        if kit["sp"]["id"] == "hopoch":
            give(kit, "double_spend_guard", drop_hopoch)
        else:
            give(kit, "double_spend_guard")
    return kits


def arm_denial(playable):
    return dg.apply_package(playable, "denial")


def arm_denial_dsg(playable):
    kits = arm_denial(playable)
    for kit in kits:
        if kit["sp"]["id"] == "hopoch":
            give(kit, "double_spend_guard", "status_resistance")
        else:
            give(kit, "double_spend_guard")
    return kits


def arm_denial_dry(playable):
    kits = arm_denial(playable)
    kit = by_id(kits)["kitsauto"]
    give(kit, "dry_fire")
    return kits


def arm_script_and_dsg(playable):
    kits = arm_denial(playable)
    kit = by_id(kits)["kitsauto"]
    give(kit, "double_spend_guard")
    give(kit, "script_cap", "double_spend_guard")
    # Both names on one body: the second call drops the guard if the slot is full.
    # Put both in by hand when a slot is free. Kitsauto's pool has no passive,
    # denial adds automated_pressure, so one slot remains.
    if "script_cap" not in kit["passives"]:
        kit["passives"].append("script_cap")
    return kits


def main():
    restore()
    install()
    world = dg.prepare_world()
    playable = world["playable"]
    cells = world["cells"]
    lines = []

    nclock = run_n_clock(playable, cells)
    for (fmt, band), st in nclock.items():
        pub = PUBLISHED[(fmt, band)]
        lines.append(fmt_cell("NCLK", fmt, band, st, extra=f" published_by2={pub:.3f}"))

    restore()
    install()
    control_kits = clone_kits(playable)
    control = run_order(control_kits, cells)
    for (fmt, band), st in control.items():
        lines.append(fmt_cell("CTRL", fmt, band, st))

    trig = count_triggers(control_kits, cells)
    lines.append(
        "TRIG mid1v1 "
        f"fights={trig['fights']} patience_holder_turns={trig['patience_holders']} "
        f"patience_def_raises={trig['patience_def_raises']} "
        f"flow_above70_turns={trig['flow_above70']} flow_def_drops={trig['flow_def_drops']} "
        f"ledger_holder_turns={trig['ledger_holders']} ledger_first_hits={trig['ledger_first_hits']}"
    )

    def emit(name, grid, baseline):
        for (fmt, band), st in grid.items():
            base = baseline[(fmt, band)]
            lines.append(fmt_cell(
                "ARM", fmt, band, st,
                extra=(
                    f" name={name} d_by2_n={st['by2_n'] - base['by2_n']} "
                    f"d_mean={st['mean'] - base['mean']:+.3f}"
                ),
            ))
        lines.append(gate(name, grid, baseline, nclock))

    def jitter(name, kits, baseline_kits, apply_switch):
        for seed in SEEDS:
            restore()
            install()
            global JITTER
            JITTER = seed
            apply_switch()
            seeded_arm = run_order(kits, cells, only=GATED)
            global PATIENCE_CAP, HONEST_FLOW, GECKO, HASHRATE, DRY_FIRE, DEEP
            PATIENCE_CAP, HONEST_FLOW, GECKO, HASHRATE, DRY_FIRE, DEEP = None, False, None, False, False, False
            seeded_base = run_order(baseline_kits, cells, only=GATED)
            JITTER = None
            for key in (("1v1", "mid"), ("1v1", "late"), ("2v2", "mid"), ("2v2", "late")):
                a = seeded_arm[key]
                b = seeded_base[key]
                lines.append(
                    f"JITTER {name} seed={seed} {key[0]} {key[1]} "
                    f"d_by2_n={a['by2_n'] - b['by2_n']} d_mean={a['mean'] - b['mean']:+.3f}"
                )

    def switched(name, kits, apply_switch, baseline=control, baseline_kits=control_kits, do_jitter=True):
        restore()
        install()
        apply_switch()
        grid = run_order(kits, cells)
        emit(name, grid, baseline)
        if do_jitter:
            jitter(name, kits, baseline_kits, apply_switch)

    def cap_on():
        global PATIENCE_CAP
        PATIENCE_CAP = 2

    def honest_on():
        global HONEST_FLOW
        HONEST_FLOW = True

    def gecko_live():
        global GECKO
        GECKO = "live"

    def gecko_speed():
        global GECKO
        GECKO = "speed"

    def hash_on():
        global HASHRATE
        HASHRATE = True

    def dry_on():
        global DRY_FIRE
        DRY_FIRE = True

    def deep_on():
        global DEEP
        DEEP = True

    def no_switch():
        return None

    switched("dsg_keep_patience", arm_dsg(playable, "status_resistance"), no_switch)
    switched("dsg_drop_patience", arm_dsg(playable, "patience_passive"), no_switch)
    switched("patience_cap2", clone_kits(playable), cap_on)
    switched("honest_flow", clone_kits(playable), honest_on)
    switched("gecko_live", clone_kits(playable), gecko_live)
    switched("gecko_speed", clone_kits(playable), gecko_speed)
    switched("hashrate", clone_kits(playable), hash_on)
    deep_kits = clone_kits(playable)
    for kit in deep_kits:
        drop = "status_resistance" if kit["sp"]["id"] == "hopoch" else None
        give(kit, "deep_sustain", drop)
    switched("deep_sustain", deep_kits, deep_on)

    denial_kits = arm_denial(playable)
    restore()
    install()
    denial = run_order(denial_kits, cells)
    emit("denial", denial, control)
    switched(
        "denial_dry_fire", arm_denial_dry(playable), dry_on,
        baseline=denial, baseline_kits=denial_kits,
    )
    denial_dsg_kits = arm_denial_dsg(playable)
    restore()
    install()
    denial_dsg = run_order(denial_dsg_kits, cells)
    emit("denial_dsg", denial_dsg, denial)
    jitter("denial_dsg", denial_dsg_kits, denial_kits, no_switch)

    lines.append(
        "ALLOW dsg=" + str(dg.allowance_of(["double_spend_guard"]))
        + " script=" + str(dg.allowance_of(["script_cap"]))
        + " both=" + str(dg.allowance_of(["double_spend_guard", "script_cap"]))
        + " cold=" + str(dg.allowance_of(["cold_wallet"]))
    )
    hop = by_id(arm_dsg(playable, "status_resistance"))["hopoch"]
    lines.append("SLOT hopoch_dsg_keep_patience passives=" + ",".join(hop["passives"]))
    hop2 = by_id(arm_dsg(playable, "patience_passive"))["hopoch"]
    lines.append("SLOT hopoch_dsg_drop_patience passives=" + ",".join(hop2["passives"]))
    bot = by_id(arm_denial_dry(playable))["kitsauto"]
    lines.append("SLOT kitsauto_dry_fire passives=" + ",".join(bot["passives"]))
    sys.stdout.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
