#!/usr/bin/env python3
"""Seeded speed and priority sims for the r54 audit.

Reuses the snapshot's package-N clock (hp_no_caps_sim / passives_statuses_v4_sim)
and the turn-order clock (drain_guard_zero_ap_sim). Does not modify the snapshot.

  CB_SNAP=/tmp/chainbound_snap python3 speed_turn_order_sim.py
"""
from __future__ import annotations

import os
import random
import sys
from collections import Counter

SNAP = os.environ.get("CB_SNAP", "/tmp/chainbound_snap")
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
JITTER_SEEDS = (20261104, 20261105, 20261106, 20261107)
TURN_CAP = dg.TURN_CAP
BOT = m.TYPE_ID["Bot"]

ORIG_RAW = m.raw_hit


def final_speed(u):
    """Engine finalInt: truncate toward zero, then floor at 1."""
    return max(1, int(u.speed()))


def cell_stats(turns):
    n = len(turns)
    k2 = sum(1 for t in turns if t <= 2)
    ordered = sorted(turns)
    return {
        "n": n,
        "by2_n": k2,
        "by2": k2 / n,
        "mean": sum(turns) / n,
        "median": ordered[n // 2],
    }


def install_jitter(seed):
    def raw_hit(att, dfn, move, cells, mode, soften):
        dmg, rel = ORIG_RAW(att, dfn, move, cells, mode, soften)
        key = f"{seed}|{att.sid}|{att.slot}|{dfn.sid}|{dfn.slot}|{move.get('id')}|{int(att.hp)}|{int(dfn.hp)}|{int(att.ap)}"
        roll = random.Random(key).random()
        return dmg * (1.0 + (roll * 2.0 - 1.0) * 0.03), rel

    m.raw_hit = raw_hit


def clear_jitter():
    m.raw_hit = ORIG_RAW


def living(group):
    return dg.living(group)


def pick_for(u, foes, allies, cells, turn, mode):
    act = dg.pick(u, foes, allies, cells, turn)
    if mode not in ("finisher", "spark_finisher"):
        return act
    alive = [f for f in foes if f.alive]
    if not alive:
        return act
    if final_speed(u) > max(final_speed(f) for f in alive):
        return act
    foe = min(alive, key=lambda f: (f.hp, f.slot))
    best = None
    best_score = -1.0
    for mv in u.attacks:
        if not mv.get("prior"):
            continue
        if u.cd.get(mv["id"], 0) > 0:
            continue
        if m.move_cost(u, mv, "current") > u.ap:
            continue
        score, _ = m.preview(u, alive, mv, cells, "current", False)
        if score + 0.51 >= foe.hp and score > best_score:
            best = mv
            best_score = score
    if best is None:
        return act
    return {"kind": "move", "move": best, "prior": True, "finisher": True}


def sort_planned(planned, mode, turn, seed):
    if mode != "engine":
        planned.sort(key=lambda row: (
            0 if row[1].get("prior") else 1,
            -row[0].speed(),
            row[0].team,
            row[0].slot,
        ))
        return
    # Engine: priority block, then finalInt, then a seeded 50/50 inside a tie.
    rng = random.Random(f"{seed}|{turn}|" + ",".join(
        f"{row[0].sid}#{row[0].slot}" for row in planned))
    rolls = {}
    for u, _act in planned:
        rolls[id(u)] = rng.random()
    planned.sort(key=lambda row: (
        0 if row[1].get("prior") else 1,
        -final_speed(row[0]),
        -rolls[id(row[0])],
        row[0].team,
        row[0].slot,
    ))


def fight_obs(kit_a, kit_b, cells, copies, mode="order", seed=0):
    """One fight. Returns turn, winner team or None, and a dict of order facts."""
    stats = Counter()
    a = dg.prepare_units(kit_a, 0, copies)
    b = dg.prepare_units(kit_b, 1, copies)
    facts = {
        "prior_casts": 0,
        "finisher_casts": 0,
        "first_team": None,
        "first_prior": False,
        "speed0": None,
        "speed1": None,
    }
    for turn in range(1, TURN_CAP + 1):
        dg.turn_start(a, b, stats, turn)
        planned = []
        for u in living(a) + living(b):
            foes = b if u.team == 0 else a
            allies = [x for x in (a if u.team == 0 else b) if x is not u]
            act = pick_for(u, [f for f in foes if f.alive], allies, cells, turn, mode)
            planned.append((u, act))
        sort_planned(planned, mode, turn, seed)
        if turn == 1 and planned:
            facts["first_team"] = planned[0][0].team
            facts["first_prior"] = bool(planned[0][1].get("prior"))
            facts["speed0"] = max((final_speed(u) for u in living(a)), default=0)
            facts["speed1"] = max((final_speed(u) for u in living(b)), default=0)
        index = 0
        while index < len(planned):
            if mode == "rebuild":
                tail = planned[index:]
                sort_planned(tail, "order", turn, seed)
                planned[index:] = tail
            u, act = planned[index]
            index += 1
            if not u.alive:
                continue
            foes = b if u.team == 0 else a
            allies = [x for x in (a if u.team == 0 else b) if x is not u]
            if not living(foes) and act["kind"] not in ("pass", "keepalive", "escrow", "zero"):
                continue
            if act.get("prior"):
                facts["prior_casts"] += 1
            if act.get("finisher"):
                facts["finisher_casts"] += 1
            dg.execute(u, act, foes, allies, cells, stats, turn)
            if dg.wiped(a) or dg.wiped(b):
                killer = 0 if dg.wiped(b) and not dg.wiped(a) else 1 if dg.wiped(a) and not dg.wiped(b) else u.team
                return turn, killer, facts
        dg.end_turn(a, b, stats, turn)
        if dg.wiped(a) or dg.wiped(b):
            killer = 0 if dg.wiped(b) and not dg.wiped(a) else 1 if dg.wiped(a) and not dg.wiped(b) else None
            return turn, killer, facts
    return TURN_CAP + 1, None, facts


def bin_of(delta):
    if delta <= 0:
        return "tie"
    if delta <= 4:
        return "1-4"
    if delta <= 9:
        return "5-9"
    if delta <= 19:
        return "10-19"
    return "20+"


def run_grid(playable, cells, mode, seed=0):
    by_id = {k["sp"]["id"]: k for k in playable}
    out = {}
    detail = {}
    for band, build in dg.BAND_BUILD.items():
        hp.CTX["build"] = build
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            turns = []
            rows = []
            for ka0, kb0 in hp.pairs(playable):
                ka = by_id[ka0["sp"]["id"]]
                kb = by_id[kb0["sp"]["id"]]
                turn, killer, facts = fight_obs(ka, kb, cells, copies, mode, seed)
                turns.append(turn)
                rows.append((turn, killer, facts))
            out[(fmt, band)] = cell_stats(turns)
            detail[(fmt, band)] = rows
    return out, detail


def summarize_order(detail):
    lines = []
    for (fmt, band), rows in detail.items():
        decided = [r for r in rows if r[1] is not None and r[2]["speed0"] is not None]
        bins = {}
        for turn, killer, facts in decided:
            delta = abs(facts["speed0"] - facts["speed1"])
            if facts["speed0"] == facts["speed1"]:
                leader = None
            elif facts["speed0"] > facts["speed1"]:
                leader = 0
            else:
                leader = 1
            key = bin_of(delta)
            slot = bins.setdefault(key, {"n": 0, "lead_win": 0, "first_win": 0, "first_prior": 0, "turns": []})
            slot["n"] += 1
            slot["turns"].append(turn)
            if leader is not None and killer == leader:
                slot["lead_win"] += 1
            if facts["first_team"] is not None and killer == facts["first_team"]:
                slot["first_win"] += 1
            if facts["first_prior"]:
                slot["first_prior"] += 1
        prior_casts = sum(r[2]["prior_casts"] for r in rows)
        finisher_casts = sum(r[2]["finisher_casts"] for r in rows)
        lines.append(f"ORDER_USE {fmt} {band} prior_casts={prior_casts} finisher_casts={finisher_casts}")
        for key in ("tie", "1-4", "5-9", "10-19", "20+"):
            slot = bins.get(key)
            if not slot:
                continue
            n = slot["n"]
            lead_base = n if key == "tie" else n
            # On ties, lead_win is 0 because leader is None. Report first-actor win instead.
            mean = sum(slot["turns"]) / n
            lines.append(
                f"BIN {fmt} {band} delta={key} n={n} "
                f"speed_leader_win={slot['lead_win'] / n:.4f} "
                f"first_actor_win={slot['first_win'] / n:.4f} "
                f"first_was_prior={slot['first_prior'] / n:.4f} "
                f"mean={mean:.3f} by2={sum(1 for t in slot['turns'] if t <= 2) / n:.4f}"
            )
        edged = [r for r in decided if r[2]["speed0"] != r[2]["speed1"]]
        if edged:
            wins = 0
            for _t, killer, facts in edged:
                leader = 0 if facts["speed0"] > facts["speed1"] else 1
                if killer == leader:
                    wins += 1
            first_wins = sum(1 for _t, killer, facts in edged if killer == facts["first_team"])
            lines.append(
                f"EDGE {fmt} {band} n={len(edged)} speed_leader_win={wins / len(edged):.4f} "
                f"first_actor_win={first_wins / len(edged):.4f}"
            )
    return lines


def tempo_tap(species_type, recharge):
    return {
        "id": "tempo_tap",
        "type": species_type,
        "melee": True,
        "power": 16,
        "ap": 1,
        "acc": 95,
        "hits": 1,
        "spread": False,
        "recharge": recharge,
        "hp_cost": 0.0,
        "stages": [],
        "statuses": [],
        "prior": True,
        "pct": 0.0,
    }


def arm_spark(playable, recharge, skip_bot=True):
    out = []
    added = []
    for kit in playable:
        k = dg.clone_kit(kit)
        has_prior_hit = any(mv.get("prior") for mv in k["attacks"])
        if has_prior_hit or (skip_bot and k["sp"]["type"] == BOT):
            out.append(k)
            continue
        k["attacks"].append(tempo_tap(k["sp"]["type"], recharge))
        added.append(k["sp"]["id"])
        out.append(k)
    return out, added


def arm_demote(playable):
    out = []
    for kit in playable:
        k = dg.clone_kit(kit)
        for mv in k["attacks"]:
            mv["prior"] = False
        out.append(k)
    return out


def mirror(world, delta, prior_side, copies, band, seed, jitter=None):
    """Same species both sides. delta is added to team 0 final base speed.

    prior_side: None, 0, or 1. That side's attacks are all marked prior.
    Returns list of (turn, winner) one per species.
    """
    hp.CTX["build"] = dg.BAND_BUILD[band]
    rows = []
    if jitter is not None:
        install_jitter(jitter)
    try:
        for kit in world["playable"]:
            a = dg.clone_kit(kit)
            b = dg.clone_kit(kit)
            # Applied after unit init via a wrapper fight.
            turn, killer = mirror_fight(a, b, world["cells"], copies, delta, prior_side, seed)
            rows.append((kit["sp"]["id"], turn, killer))
    finally:
        if jitter is not None:
            clear_jitter()
    return rows


def mirror_fight(kit_a, kit_b, cells, copies, delta, prior_side, seed):
    if prior_side == 0:
        for mv in kit_a["attacks"]:
            mv["prior"] = True
    elif prior_side == 1:
        for mv in kit_b["attacks"]:
            mv["prior"] = True
    a = dg.prepare_units(kit_a, 0, copies)
    b = dg.prepare_units(kit_b, 1, copies)
    for u in a:
        u.base["spd"] += delta
    # Reuse fight_obs kits by running the loop here so the delta sticks
    # (prepare already happened). Inline the same resolution as fight_obs.
    stats = Counter()
    for turn in range(1, TURN_CAP + 1):
        dg.turn_start(a, b, stats, turn)
        planned = []
        for u in living(a) + living(b):
            foes = b if u.team == 0 else a
            allies = [x for x in (a if u.team == 0 else b) if x is not u]
            act = dg.pick(u, [f for f in foes if f.alive], allies, cells, turn)
            planned.append((u, act))
        sort_planned(planned, "engine", turn, seed)
        for u, act in planned:
            if not u.alive:
                continue
            foes = b if u.team == 0 else a
            allies = [x for x in (a if u.team == 0 else b) if x is not u]
            if not living(foes) and act["kind"] not in ("pass", "keepalive", "escrow", "zero"):
                continue
            dg.execute(u, act, foes, allies, cells, stats, turn)
            if dg.wiped(a) or dg.wiped(b):
                killer = 0 if dg.wiped(b) and not dg.wiped(a) else 1 if dg.wiped(a) and not dg.wiped(b) else u.team
                return turn, killer
        dg.end_turn(a, b, stats, turn)
        if dg.wiped(a) or dg.wiped(b):
            killer = 0 if dg.wiped(b) and not dg.wiped(a) else 1 if dg.wiped(a) and not dg.wiped(b) else None
            return turn, killer
    return TURN_CAP + 1, None


def report_mirror(label, rows):
    n = len(rows)
    wins0 = sum(1 for _s, _t, k in rows if k == 0)
    turns = [t for _s, t, _k in rows]
    stats = cell_stats(turns)
    print(
        f"MIRROR {label} n={n} team0_win={wins0 / n:.4f} "
        f"mean={stats['mean']:.3f} by2_n={stats['by2_n']} by2={stats['by2']:.4f}"
    )


def slow_mirror(world, turns_slow, copies, band):
    """Team 1 starts at Speed -2 for `turns_slow` end steps, then the stage drops."""
    hp.CTX["build"] = dg.BAND_BUILD[band]
    rows = []
    for kit in world["playable"]:
        a = dg.prepare_units(kit, 0, copies)
        b = dg.prepare_units(kit, 1, copies)
        for u in b:
            u.add_stage("spd", -2)
            u.slow_left = turns_slow
        stats = Counter()
        cells = world["cells"]
        turn_out, killer = TURN_CAP + 1, None
        for turn in range(1, TURN_CAP + 1):
            dg.turn_start(a, b, stats, turn)
            planned = []
            for u in living(a) + living(b):
                foes = b if u.team == 0 else a
                allies = [x for x in (a if u.team == 0 else b) if x is not u]
                act = dg.pick(u, [f for f in foes if f.alive], allies, cells, turn)
                planned.append((u, act))
            sort_planned(planned, "order", turn, 1)
            for u, act in planned:
                if not u.alive:
                    continue
                foes = b if u.team == 0 else a
                allies = [x for x in (a if u.team == 0 else b) if x is not u]
                if not living(foes) and act["kind"] not in ("pass", "keepalive", "escrow", "zero"):
                    continue
                dg.execute(u, act, foes, allies, cells, stats, turn)
                if dg.wiped(a) or dg.wiped(b):
                    killer = 0 if dg.wiped(b) and not dg.wiped(a) else 1
                    turn_out = turn
                    break
            else:
                dg.end_turn(a, b, stats, turn)
                for u in b:
                    left = getattr(u, "slow_left", 0)
                    if left:
                        u.slow_left = left - 1
                        if u.slow_left == 0:
                            u.add_stage("spd", 2)
                if dg.wiped(a) or dg.wiped(b):
                    killer = 0 if dg.wiped(b) and not dg.wiped(a) else 1
                    turn_out = turn
                    break
                continue
            break
        rows.append((turn_out, killer))
    return rows


def print_arm(name, grid, n_grid, order_grid):
    for fmt, band in (("1v1", "early"), ("1v1", "mid"), ("1v1", "late"),
                      ("2v2", "early"), ("2v2", "mid"), ("2v2", "late")):
        cur = grid[(fmt, band)]
        base_n = n_grid[(fmt, band)]
        base_o = order_grid[(fmt, band)]
        published = PUBLISHED[(fmt, band)]
        gated = (fmt, band) in GATED
        m6 = (not gated) or cur["by2_n"] <= base_n["by2_n"]
        same = cur["mean"] + 1e-9 >= base_o["mean"] - MEAN_SLACK
        print(
            f"ARM {name} {fmt} {band} n={cur['n']} by2_n={cur['by2_n']} by2={cur['by2']:.4f} "
            f"mean={cur['mean']:.3f} med={cur['median']:.2f} "
            f"dBy2={cur['by2_n'] - base_o['by2_n']:+d} dMean={cur['mean'] - base_o['mean']:+.3f} "
            f"nBy2={base_n['by2_n']} published={published:.3f} "
            f"m6={'pass' if m6 else 'FAIL'} same_engine={'pass' if same else 'FAIL'} gated={int(gated)}"
        )


def main():
    world = dg.prepare_world()
    playable = world["playable"]
    cells = world["cells"]
    print(f"PLAYABLE n={len(playable)}")

    # Species speed under each band, stage 0, engine truncation.
    print("BAND_SPEED")
    for band, build in dg.BAND_BUILD.items():
        hp.CTX["build"] = build
        bits = []
        for kit in playable:
            u = dg.prepare_units(kit, 0, 1)[0]
            bits.append(f"{kit['sp']['id']}={final_speed(u)}")
        print(f"SPEEDS {band} " + " ".join(bits))

    n_grid = dg.n_clock(playable, cells)
    print("NCLK")
    n_bad = []
    for fmt, band in (("1v1", "early"), ("1v1", "mid"), ("1v1", "late"),
                      ("2v2", "early"), ("2v2", "mid"), ("2v2", "late")):
        cur = n_grid[(fmt, band)]
        published = PUBLISHED[(fmt, band)]
        gap = abs(cur["by2"] - published)
        ok = gap <= 0.0005
        if not ok:
            n_bad.append(f"{fmt}:{band}:{cur['by2']:.4f}")
        print(
            f"NCLK {fmt} {band} n={cur['n']} by2_n={cur['by2_n']} by2={cur['by2']:.4f} "
            f"mean={cur['mean']:.3f} med={cur['median']:.2f} published={published:.3f} "
            f"gap={gap:.4f} {'ok' if ok else 'MISS'}"
        )
    print("NCLK_MATCH " + ("yes" if not n_bad else "no " + ",".join(n_bad)))

    order_grid, order_detail = run_grid(playable, cells, "order", seed=1)
    print_arm("order", order_grid, n_grid, order_grid)
    for line in summarize_order(order_detail):
        print(line)

    engine_grid, engine_detail = run_grid(playable, cells, "engine", seed=20261104)
    print_arm("engine_tie", engine_grid, n_grid, order_grid)
    for line in summarize_order(engine_detail):
        if line.startswith("EDGE") or line.startswith("ORDER_USE"):
            print("ENGINE " + line)

    demote = arm_demote(playable)
    demote_grid, _ = run_grid(demote, cells, "order", seed=1)
    print_arm("demote_hit_priority", demote_grid, n_grid, order_grid)

    fin_grid, fin_detail = run_grid(playable, cells, "finisher", seed=1)
    print_arm("finisher", fin_grid, n_grid, order_grid)
    for line in summarize_order(fin_detail):
        if line.startswith("ORDER_USE"):
            print("FIN " + line)

    spark, added = arm_spark(playable, recharge=0, skip_bot=True)
    print("SPARK_ADDED " + ",".join(added))
    spark_grid, spark_detail = run_grid(spark, cells, "spark_finisher", seed=1)
    print_arm("tempo_tap", spark_grid, n_grid, order_grid)
    for line in summarize_order(spark_detail):
        if line.startswith("ORDER_USE"):
            print("TAP " + line)

    spark_cd, _ = arm_spark(playable, recharge=2, skip_bot=True)
    spark_cd_grid, _ = run_grid(spark_cd, cells, "spark_finisher", seed=1)
    print_arm("tempo_tap_wait1", spark_cd_grid, n_grid, order_grid)

    rebuild_grid, _ = run_grid(playable, cells, "rebuild", seed=1)
    print_arm("queue_rebuild", rebuild_grid, n_grid, order_grid)

    # Jitter spread on the two arms that can add KOs: finisher and tempo tap.
    for arm_name, kits, mode in (
        ("order_jitter", playable, "order"),
        ("finisher_jitter", playable, "finisher"),
        ("tempo_tap_jitter", spark, "spark_finisher"),
    ):
        for seed in JITTER_SEEDS:
            install_jitter(seed)
            try:
                grid, _ = run_grid(kits, cells, mode, seed=seed)
            finally:
                clear_jitter()
            for fmt, band in (("1v1", "mid"), ("1v1", "late"), ("2v2", "mid"), ("2v2", "late")):
                cur = grid[(fmt, band)]
                base_n = n_grid[(fmt, band)]
                base_o = order_grid[(fmt, band)]
                print(
                    f"JITTER {arm_name} seed={seed} {fmt} {band} by2_n={cur['by2_n']} "
                    f"mean={cur['mean']:.3f} dBy2={cur['by2_n'] - base_o['by2_n']:+d} "
                    f"dMean={cur['mean'] - base_o['mean']:+.3f} "
                    f"m6={'pass' if cur['by2_n'] <= base_n['by2_n'] else 'FAIL'}"
                )

    # Mirrors. Deterministic engine tie-break. Team 0 is the faster side when delta > 0.
    print("MIRROR_GRID")
    for copies, fmt in ((1, "1v1"), (2, "2v2")):
        for band in ("early", "mid", "late"):
            for delta in (0, 1, 2, 5, 10, 20):
                rows = mirror(world, delta, None, copies, band, seed=20261104)
                report_mirror(f"{fmt} {band} delta={delta} prior=none", rows)
            for side, name in ((0, "fast"), (1, "slow")):
                rows = mirror(world, 0, side, copies, band, seed=20261104)
                report_mirror(f"{fmt} {band} delta=0 prior={name}", rows)
            # Faster by 1, and the slower side has priority on every attack.
            rows = mirror(world, 1, 1, copies, band, seed=20261104)
            report_mirror(f"{fmt} {band} delta=1 prior=slow", rows)

    print("SLOW_HOLD")
    for copies, fmt in ((1, "1v1"), (2, "2v2")):
        for queues in (1, 2):
            rows = slow_mirror(world, queues, copies, "mid")
            turns = [t for t, _k in rows]
            wins0 = sum(1 for _t, k in rows if k == 0)
            stats = cell_stats(turns)
            print(
                f"SLOW {fmt} mid queues={queues} n={stats['n']} team0_win={wins0 / stats['n']:.4f} "
                f"mean={stats['mean']:.3f} by2_n={stats['by2_n']} by2={stats['by2']:.4f}"
            )
    print("SLOW_BUFFER")
    hp.CTX["build"] = "C2"
    mids = []
    for kit in playable:
        u = dg.prepare_units(kit, 0, 1)[0]
        base = final_speed(u)
        mids.append((kit["sp"]["id"], base, final_speed_from(base, -1), final_speed_from(base, -2), final_speed_from(base, 1), final_speed_from(base, 2)))
    for sid, base, m1, m2, p1, p2 in mids:
        still_m2 = sum(1 for _s, other, *_r in mids if other < m2 and _s != sid)
        still_m1 = sum(1 for _s, other, *_r in mids if other < m1 and _s != sid)
        print(f"BUFFER {sid} mid={base} stage-1={m1} beats={still_m1} stage-2={m2} beats={still_m2} stage+1={p1} stage+2={p2}")
    print("SIM_DONE")


def final_speed_from(pre, stage):
    mult = (2 + stage) / 2 if stage >= 0 else 2 / (2 + abs(stage))
    return max(1, int(pre * mult))


if __name__ == "__main__":
    main()
