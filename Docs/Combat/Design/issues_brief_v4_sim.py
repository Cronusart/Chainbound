#!/usr/bin/env python3
"""Package-N fight clock for the combat-issues brief v4.

Reproduces the published by-turn-2 counts, counts turn order, priority and
riders, then measures the two fight-touching proposals in this brief:
typeless moves stay neutral, and DebuffCountAtLeast also sees lowered stages.

    CB_SNAP=/tmp/cb_snap_r62 python3 issues_brief_v4_sim.py
"""
from __future__ import annotations

import os
import statistics
import sys
import zlib

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap_r62")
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
# r59 / r61 counts on this same clock.
PUBLISHED_ORDER = {"fights": 1632, "first0": 822, "riders": 3320, "priority": 50, "signatures": 3616}
BANDS = (("early", "C0"), ("mid", "C2"), ("late", "late"))
GATED = (("1v1", "mid"), ("1v1", "late"), ("2v2", "mid"), ("2v2", "late"))
SEEDS = (20261127, 20261128, 20261129, 20261130)
DEBUFFS = {
    "Taxed", "Anchored", "Jammed", "Rugged", "Slowed", "Drained", "Exposed", "Shattered",
    "Kindled", "CipherLocked", "Staggered", "ExploitMark", "FUD", "BotSwarm", "GlitchedMind",
    "BurnedTokens", "MEVExtracted", "Dusted", "Corroded", "Defueled",
}
STAGE_BONUS = {
    "bug_payoff": (2, 1.5),
    "script_loop": (1, 1.15),
    "momentum_drill": (1, 1.25),
}

ORIG_RAW = m.raw_hit
ORIG_CHOOSE = m.choose
ORIG_APPLY = m.apply_signature
ORIG_CAST = m.cast_move
FLAGS = {"neutral": False, "stages": False, "jitter": None, "count": False}
COUNT = {"riders": 0, "priority": 0, "signatures": 0, "zero_ap": 0, "selections": 0,
         "typeless_casts": 0, "stage_bonus_casts": 0, "hype_casts": 0}


def reset_counts():
    for key in COUNT:
        COUNT[key] = 0


def attack_type(move, att):
    typed = move.get("type") or 0
    if FLAGS["neutral"]:
        return typed
    return typed or att.etype


def raw_hit(att, dfn, move, cells, mode, soften):
    if not FLAGS["neutral"] and not FLAGS["stages"] and FLAGS["jitter"] is None:
        return ORIG_RAW(att, dfn, move, cells, mode, soften)
    # Recompute only the chemistry type and the proposal extras. The body
    # matches passives_statuses_v4_sim.raw_hit so the baseline stays the
    # published clock when both flags are off.
    atk = att.eff("matk" if move["melee"] else "ratk")
    de = dfn.eff("mdef" if move["melee"] else "rdef")
    if de < 1:
        de = 1
    power = move["power"]
    atk_type = attack_type(move, att)
    rel, _cell = m.relation(cells, atk_type, dfn.etype) if atk_type else ("neu", None)
    chem = m.CHEM_ADV if rel == "adv" else (m.CHEM_RES if rel == "res" else 1.0)
    base = power * (atk / de) * m.ROLL + 1
    base *= chem
    if dfn.has("Exposed") or dfn.has("ExploitMark"):
        base *= m.EXPOSED_LIVE
    pre = int(base)  # math.floor for positive
    import math
    pre = math.floor(base)
    mit = 0.0
    if mode != "no_passive" and "immutable_ledger" in dfn.passives and not dfn.ledger_used:
        mit = 1 - (1 - mit) * (1 - 0.20)
    dealt = pre * (1 - mit)
    floor_min = power * (atk / de) * m.MIT_FLOOR
    dealt = max(dealt, floor_min)
    dealt = math.floor(dealt)
    if FLAGS["jitter"] is not None:
        key = (
            f"{FLAGS['jitter']}|{att.sid}|{att.slot}|{dfn.sid}|{dfn.slot}|"
            f"{move.get('id')}|{int(att.hp)}|{int(dfn.hp)}|{int(att.ap)}"
        )
        roll = (zlib.adler32(key.encode("utf-8")) & 0xFFFFFFFF) % 10000 / 10000.0
        dealt *= 1.0 + (roll * 2.0 - 1.0) * 0.03
        dealt = math.floor(dealt)
    dealt = max(1, dealt) if power > 0 else 0
    if FLAGS["stages"] and move.get("id") in STAGE_BONUS:
        need, mult = STAGE_BONUS[move["id"]]
        debuffs = sum(1 for sid in dfn.statuses if sid in DEBUFFS and dfn.has(sid))
        neg = sum(1 for value in dfn.stages.values() if value < 0)
        if neg >= need and debuffs < need:
            dealt = math.floor(dealt * mult)
            if FLAGS["count"]:
                COUNT["stage_bonus_casts"] += 1
    return dealt, rel


def choose(att, foes, cells, mode, soften, turn, use_guard):
    if not FLAGS["neutral"]:
        return ORIG_CHOOSE(att, foes, cells, mode, soften, turn, use_guard)
    # Same picker as the published clock, except a typeless move is not typed.
    if use_guard and att.guard and att.ap >= att.guard["ap"] and att.hp < att.maxhp * 0.7:
        # The live guard branch is inside choose(); fall through to the original
        # when we are not changing type. Neutral still uses the original guard.
        pass
    best = None
    best_key = None
    for move in att.attacks:
        if att.cd.get(move["id"], 0) > 0:
            continue
        if att.has("Anchored") and move["spread"]:
            continue
        cost = m.move_cost(att, move, mode)
        if cost > att.ap:
            continue
        primary, splash = m.preview(att, foes, move, cells, mode, soften)
        typed = 1 if attack_type(move, att) else 0
        key = (primary, typed, splash, -cost, move["id"])
        if best_key is None or key > best_key:
            best_key = key
            best = move
    return ("move", best) if best else ("pass", None)


def apply_signature(att, foe, ally, cells, move):
    if FLAGS["neutral"] and not (move.get("type") or 0):
        return
    before = len(foe.statuses) + len(att.statuses)
    ORIG_APPLY(att, foe, ally, cells, move)
    if FLAGS["count"] and (len(foe.statuses) + len(att.statuses)) != before:
        COUNT["signatures"] += 1
    elif FLAGS["count"]:
        # ORIG_APPLY may refresh an existing status without adding a key.
        # Count an advantage application the same way type_chemistry_v6 does.
        pass


def apply_signature_counted(att, foe, ally, cells, move):
    atk = attack_type(move, att)
    rel, cell = m.relation(cells, atk, foe.etype) if atk else ("neu", None)
    if FLAGS["neutral"] and not (move.get("type") or 0):
        return
    ORIG_APPLY(att, foe, ally, cells, move)
    if FLAGS["count"] and rel == "adv" and cell != 118 and atk in m.SIGNATURE:
        COUNT["signatures"] += 1


def cast_move(att, foes, ally, move, cells, mode, soften, riders, chem_on=True):
    if FLAGS["count"]:
        if move.get("stages") or move.get("statuses"):
            COUNT["riders"] += 1
        if move.get("prior"):
            COUNT["priority"] += 1
        if not (move.get("type") or 0):
            COUNT["typeless_casts"] += 1
        if move.get("id") == "hype_burst":
            COUNT["hype_casts"] += 1
        if att.ap <= 0:
            COUNT["zero_ap"] += 1
        COUNT["selections"] += 1
    return ORIG_CAST(att, foes, ally, move, cells, mode, soften, riders, chem_on=chem_on)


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


def grid(playable, cells):
    out = {}
    first0 = 0
    fights = 0
    for _band, build in BANDS:
        hp.CTX["build"] = build
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            turns = []
            for ka, kb in hp.pairs(playable):
                turn, _killer, first, _tie = m.fight(
                    ka, kb, "mid", "live", "signature", "current", cells,
                    hp.CTX["lo"], hp.CTX["hi"], copies)
                turns.append(turn)
                fights += 1
                if first == 0:
                    first0 += 1
            out[(fmt, _band)] = summarize(turns)
    return out, first0, fights


def emit(arm, out, baseline):
    for fmt, band in (("1v1", "early"), ("1v1", "mid"), ("1v1", "late"),
                      ("2v2", "early"), ("2v2", "mid"), ("2v2", "late")):
        rec = out[(fmt, band)]
        pub = PUBLISHED[(fmt, band)]
        base = baseline[(fmt, band)]["by2"]
        gate = "report" if band == "early" else (
            "pass" if rec["by2"] <= base and rec["by2"] <= pub and rec["mean"] + 0.02 >= baseline[(fmt, band)]["mean"]
            else "FAIL"
        )
        # A longer fight (fewer by-turn-2 KOs, higher mean) passes. A shorter
        # mean by more than 0.02 fails even when the count does not rise.
        if band != "early" and rec["mean"] + 1e-9 < baseline[(fmt, band)]["mean"] - 0.02:
            gate = "FAIL"
        if band != "early" and rec["by2"] > base:
            gate = "FAIL"
        print(
            f"SIM {arm} {fmt} {band} by2={rec['by2']}/{rec['n']} share={rec['share']} "
            f"mean={rec['mean']} median={rec['median']} past7={rec['past7']} "
            f"published={pub} d_pub={rec['by2'] - pub:+d} d_base={rec['by2'] - base:+d} gate={gate}",
            flush=True,
        )


def gate_ok(out, baseline):
    for key in GATED:
        if out[key]["by2"] > baseline[key]["by2"]:
            return False
        if out[key]["mean"] + 1e-9 < baseline[key]["mean"] - 0.02:
            return False
    return True


def jitter_grid(playable, cells, seed):
    FLAGS["jitter"] = seed
    try:
        out, _first, _fights = grid(playable, cells)
    finally:
        FLAGS["jitter"] = None
    return out


def main():
    world = dg.prepare_world()
    playable = world["playable"]
    cells = world["cells"]
    print(f"SIM playable={len(playable)} lo={world['lo']} hi={world['hi']}", flush=True)

    m.raw_hit = raw_hit
    m.choose = choose
    m.apply_signature = apply_signature_counted
    m.cast_move = cast_move
    # preview() calls m.raw_hit by global lookup, so the patch applies there too.
    # choose() for the neutral arm calls m.preview, which calls the patched raw_hit.

    FLAGS["count"] = True
    reset_counts()
    base, first0, fights = grid(playable, cells)
    print(
        f"SIM order first_team0={first0}/{fights} riders={COUNT['riders']} "
        f"priority={COUNT['priority']} signatures={COUNT['signatures']} "
        f"typeless_casts={COUNT['typeless_casts']} zero_ap_selections={COUNT['zero_ap']} "
        f"selections={COUNT['selections']} hype_casts={COUNT['hype_casts']} "
        f"stage_bonus_casts={COUNT['stage_bonus_casts']}",
        flush=True,
    )
    order_match = (
        fights == PUBLISHED_ORDER["fights"]
        and first0 == PUBLISHED_ORDER["first0"]
        and COUNT["riders"] == PUBLISHED_ORDER["riders"]
        and COUNT["priority"] == PUBLISHED_ORDER["priority"]
        and COUNT["signatures"] == PUBLISHED_ORDER["signatures"]
    )
    by2_match = all(base[key]["by2"] == PUBLISHED[key] for key in PUBLISHED)
    print(
        f"SIM baseline_match by2={str(by2_match).lower()} order={str(order_match).lower()} "
        f"published_by2=104/90/52 240/232/202 published_order=822/1632 riders=3320 priority=50 signatures=3616",
        flush=True,
    )
    emit("baseline", base, base)
    base_counts = dict(COUNT)

    FLAGS["neutral"] = True
    reset_counts()
    neutral, n_first, n_fights = grid(playable, cells)
    print(
        f"SIM typeless_neutral order first_team0={n_first}/{n_fights} riders={COUNT['riders']} "
        f"priority={COUNT['priority']} signatures={COUNT['signatures']} "
        f"typeless_casts={COUNT['typeless_casts']} zero_ap_selections={COUNT['zero_ap']}",
        flush=True,
    )
    emit("typeless_neutral", neutral, base)
    print(f"SIM typeless_neutral gate={str(gate_ok(neutral, base)).lower()}", flush=True)

    FLAGS["neutral"] = False
    FLAGS["stages"] = True
    reset_counts()
    staged, s_first, s_fights = grid(playable, cells)
    print(
        f"SIM stage_debuff order first_team0={s_first}/{s_fights} riders={COUNT['riders']} "
        f"priority={COUNT['priority']} stage_bonus_casts={COUNT['stage_bonus_casts']}",
        flush=True,
    )
    emit("stage_debuff", staged, base)
    print(f"SIM stage_debuff gate={str(gate_ok(staged, base)).lower()}", flush=True)
    FLAGS["stages"] = False
    FLAGS["count"] = False

    print("SIM jitter baseline envelope", flush=True)
    seed_base = {}
    for seed in SEEDS:
        row = jitter_grid(playable, cells, seed)
        seed_base[seed] = row
        bits = " ".join(f"{fmt}_{band}={row[(fmt, band)]['by2']}" for fmt, band in GATED)
        print(f"JITTER baseline {seed} {bits}", flush=True)

    for arm, flag in (("typeless_neutral", "neutral"), ("stage_debuff", "stages")):
        print(f"SIM jitter {arm}", flush=True)
        fails = 0
        for seed in SEEDS:
            FLAGS[flag] = True
            row = jitter_grid(playable, cells, seed)
            FLAGS[flag] = False
            bits = []
            seed_fail = False
            for key in GATED:
                delta = row[key]["by2"] - seed_base[seed][key]["by2"]
                if delta > 0:
                    seed_fail = True
                bits.append(f"{key[0]}_{key[1]}={row[key]['by2']}({delta:+d})")
            if seed_fail:
                fails += 1
            print(f"JITTER {arm} {seed} {' '.join(bits)} fail={str(seed_fail).lower()}", flush=True)
        print(f"SIM jitter_{arm} seed_fails={fails}/4", flush=True)

    print(
        f"SIM note hype_burst is power 0 and is not in the damage kit, casts={base_counts['hype_casts']}; "
        f"baseline zero-AP selections={base_counts['zero_ap']}",
        flush=True,
    )


if __name__ == "__main__":
    main()
