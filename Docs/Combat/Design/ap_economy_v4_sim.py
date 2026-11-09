#!/usr/bin/env python3
"""AP economy v4 seeded clock.

Reproduces the package-N by-turn-2 baseline on the snapshot's expected-damage
clock, then measures AP at selection, leftover, 0-AP entries, and the D-11
Memory Leak calendar. Proposal arms are labeled in the output and are not
applied to data.

Seed 20261105. The damage clock is deterministic (roll fixed at 0.925). A
five-seed damage jitter on 1v1 mid is the spread. Does not modify the snapshot.

Usage:
  CB_SNAP=/tmp/cb_snap python3 ap_economy_v4_sim.py
"""
from __future__ import annotations

import math
import os
import sys
import time
import zlib
from collections import Counter

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap")
DESIGN = os.path.join(SNAP, "Docs/Combat/Design")
sys.path.insert(0, DESIGN)

import hp_no_caps_sim as ncap  # noqa: E402

m = ncap.m

PUBLISHED = {
    ("1v1", "early"): (104, 272),
    ("1v1", "mid"): (90, 272),
    ("1v1", "late"): (52, 272),
    ("2v2", "early"): (240, 272),
    ("2v2", "mid"): (232, 272),
    ("2v2", "late"): (202, 272),
}
BANDS = ("early", "mid", "late")
BUILDS = {"early": "C0", "mid": "C2", "late": "late"}
GATED = {("1v1", "mid"), ("1v1", "late"), ("2v2", "mid"), ("2v2", "late")}
SEED = 20261105
AP_CAP = m.AP_CAP
AP_TURN = m.AP_PER_TURN

DENIAL = {
    "keyper": {"id": "memory_leak", "ap": 2, "kind": "leak", "recharge": 2},
    "deghoul": {"id": "transaction_tax", "ap": 1, "kind": "tax", "recharge": 0},
}

ARM = {
    "name": "base",
    "denial": False,
    "guard": False,
    "lossless": False,
}
JITTER = {"on": False, "seed": 0}

ORIG_RAW = m.raw_hit
STATS = Counter()


def raw_hit(att, dfn, move, cells, mode, soften):
    if move.get("percent_max"):
        dealt = max(1, int(math.floor(dfn.maxhp * move["percent_max"] + 0.5)))
        return dealt, "neu"
    dealt, rel = ORIG_RAW(att, dfn, move, cells, mode, soften)
    if JITTER["on"] and dealt:
        key = f"{JITTER['seed']}|{att.sid}|{dfn.sid}|{move['id']}|{int(att.hp)}|{int(dfn.hp)}|{att.team}"
        roll = (zlib.adler32(key.encode("utf-8")) & 0xFFFFFFFF) % 10000 / 10000.0
        factor = 1.0 + (roll * 2.0 - 1.0) * 0.03
        dealt = max(1, int(math.floor(dealt * factor + 0.5)))
    return dealt, rel


m.raw_hit = raw_hit


def reset_stats():
    STATS.clear()


def note_selection(u):
    if not u.alive:
        return
    STATS["sel"] += 1
    STATS["sel_ap"] += u.ap
    STATS[f"hist_{u.ap}"] += 1
    if u.ap == 0:
        STATS["zero"] += 1
        run = getattr(u, "_zrun", 0) + 1
        u._zrun = run
        if run > STATS["longest_zero"]:
            STATS["longest_zero"] = run
    else:
        u._zrun = 0
    u._enter = u.ap


def apply_drain(u, amount):
    if amount <= 0 or not u.alive:
        return 0
    if ARM["guard"]:
        amount = min(amount, max(0, 1 - getattr(u, "drain_used", 0)))
    take = min(u.ap, amount)
    u.ap -= take
    u.drain_used = getattr(u, "drain_used", 0) + take
    STATS["drained"] += take
    return take


def regen(u, mode):
    before = u.ap
    m_regen_orig(u, mode)
    if not u.alive:
        u.zero_start = False
        return
    cut = 1 if u.has("Drained") or u.has("MEVExtracted") else 0
    intended = 0 if u.has("ThreadLock") else max(0, AP_TURN - cut)
    gained = u.ap - before
    lost = max(0, intended - gained)
    STATS["regen_lost"] += lost
    if lost:
        STATS["cap_events"] += 1
    u.drain_used = 0
    pending = getattr(u, "pending_leak", 0)
    if pending:
        apply_drain(u, pending)
        u.pending_leak = 0
        STATS["leak_lands"] += 1
    u.zero_start = u.ap == 0
    note_selection(u)


def m_regen_orig(u, mode):
    ORIG_REGEN(u, mode)


def choose_arm(att, foes, cells, mode, soften, turn, allow_guard):
    if ARM["denial"] and att.sid in DENIAL:
        spec = DENIAL[att.sid]
        if att.cd.get(spec["id"], 0) <= 0 and att.ap >= spec["ap"] and any(f.alive for f in foes):
            STATS["denial_clicks"] += 1
            return ("denial", spec)
    saved = att.attacks
    if not getattr(att, "zero_start", False):
        att.attacks = [mv for mv in saved if mv.get("id") != "lossless_spark"]
    try:
        kind, move = ORIG_CHOOSE(att, foes, cells, mode, soften, turn, allow_guard)
    finally:
        att.attacks = saved
    if kind == "pass":
        STATS["passes"] += 1
        STATS["leftover"] += att.ap
    elif kind == "guard":
        cost = att.guard["ap"]
        STATS["spent"] += cost
        STATS["leftover"] += max(0, getattr(att, "_enter", att.ap) - cost)
        STATS["casts"] += 1
    elif kind == "move" and move is not None:
        cost = m.move_cost(att, move, mode)
        STATS["spent"] += cost
        STATS["leftover"] += max(0, getattr(att, "_enter", att.ap) - cost)
        STATS["casts"] += 1
        STATS[f"castap_{move['ap']}"] += 1
        if move.get("power", 0) > 0 and move["ap"] <= 1:
            STATS["spark_casts"] += 1
        if move.get("id") == "lossless_spark":
            STATS["lossless_casts"] += 1
    return kind, move


def do_denial(att, foes, spec):
    att.ap -= spec["ap"]
    att.dealt = True
    STATS["spent"] += spec["ap"]
    STATS["leftover"] += max(0, getattr(att, "_enter", att.ap + spec["ap"]) - spec["ap"])
    STATS["casts"] += 1
    # Live recharge: stamp rechargeTurns, this turn's end tick consumes one.
    # end_unit decrements cd, so store the pre-tick remaining.
    if spec["recharge"] > 0:
        att.cd[spec["id"]] = spec["recharge"]
    foe = min((f for f in foes if f.alive), key=lambda f: (f.hp, f.slot))
    if spec["kind"] == "leak":
        foe.pending_leak = getattr(foe, "pending_leak", 0) + 2
    elif spec["kind"] == "tax":
        apply_drain(foe, 1)


ORIG_REGEN = m.regen
ORIG_CHOOSE = m.choose


def fight(kit_a, kit_b, band, hp_mode, chem_mode, passive_mode, cells, hp_min, hp_max, copies):
    def make(kit, team):
        return [m.Unit(kit, band, hp_mode, hp_min, hp_max, team, s) for s in range(copies)]

    a = make(kit_a, 0)
    b = make(kit_b, 1)
    soften = passive_mode in ("soften", "package")
    mode = "no_passive" if passive_mode == "no_passive" else "current"
    if passive_mode in ("shell", "package"):
        mode = passive_mode
    riders = passive_mode != "no_riders"
    chem_on = chem_mode == "signature"
    use_mode = mode
    first_team = None

    def killer_of(actor_team):
        a_dead = any(not u.alive for u in a)
        b_dead = any(not u.alive for u in b)
        if b_dead and not a_dead:
            return 0
        if a_dead and not b_dead:
            return 1
        if a_dead and b_dead:
            return actor_team
        return None

    for turn in range(1, m.TURN_CAP + 1):
        units = [u for u in a + b if u.alive]
        for u in units:
            regen(u, use_mode)
        units.sort(key=lambda u: (-u.speed(), u.team, u.slot))
        if turn == 1 and units:
            first_team = units[0].team
        for u in list(units):
            if not u.alive:
                continue
            foes = [x for x in (b if u.team == 0 else a) if x.alive]
            allies = [x for x in (a if u.team == 0 else b) if x.alive and x is not u]
            ally = allies[0] if allies else None
            if not foes:
                break
            kind, move = choose_arm(u, foes, cells, use_mode, soften, turn, passive_mode == "guard")
            if kind == "guard":
                u.ap -= u.guard["ap"]
                u.dealt = True
                u.apply_status("Immovable", 2, True, "mdef", 2)
            elif kind == "denial":
                do_denial(u, foes, move)
            elif kind == "move":
                m.cast_move(u, foes, ally, move, cells, use_mode, soften, riders, chem_on=chem_on)
            scored = killer_of(u.team)
            if scored is not None:
                return turn, scored, first_team, False
        for u in a + b:
            m.end_unit(u, use_mode if passive_mode != "no_passive" else "no_passive")
        if any(not u.alive for u in a) or any(not u.alive for u in b):
            return turn, killer_of(None), first_team, False
    return m.TURN_CAP + 1, None, first_team, True


def prepare():
    species = m.load_species()
    for sp in species.values():
        sp["hp"] = sp.get("raw_hp", sp["hp"])
    moves = m.load_moves()
    pools = m.load_pools()
    cells = m.load_matrix()
    kits = m.build_kits(species, moves, pools)
    for kit in kits.values():
        for mv in kit["attacks"]:
            row = moves[mv["id"]]
            mv["override"] = (row.get("DamageOverrideAttackStat") or "").strip().lower() == "true"
            mv["atk_stat"] = (row.get("DamageAttackStat") or "").strip()
    playable = [kits[s] for s in sorted(kits)]
    hps = sorted(k["sp"]["hp"] for k in playable)
    lo, hi = hps[0], hps[-1]
    ncap.CTX["lo"], ncap.CTX["hi"] = lo, hi
    ncap.CTX["opt"] = "N"
    return playable, cells, lo, hi


def clone_playable(playable):
    out = []
    for kit in playable:
        nk = dict(kit)
        nk["attacks"] = [dict(mv) for mv in kit["attacks"]]
        nk["passives"] = list(kit["passives"])
        out.append(nk)
    return out


def spark(move_id, type_id, power, ap, melee, hits=1, percent_max=0.0):
    return {
        "id": move_id,
        "type": type_id,
        "melee": melee,
        "power": power,
        "ap": ap,
        "acc": 95,
        "hits": hits,
        "spread": False,
        "recharge": 0,
        "hp_cost": 0.0,
        "stages": [],
        "statuses": [],
        "override": False,
        "atk_stat": "",
        "percent_max": percent_max,
    }


def with_quick_shot(playable, only_gaps):
    out = clone_playable(playable)
    added = []
    for kit in out:
        has = any(mv["ap"] <= 1 and mv["power"] > 0 for mv in kit["attacks"])
        if only_gaps and has:
            continue
        if any(mv["id"] == "quick_shot" for mv in kit["attacks"]):
            continue
        kit["attacks"].append(spark("quick_shot", 0, 16, 1, kit["sp"]["matk"] >= kit["sp"]["ratk"]))
        added.append(kit["sp"]["id"])
    return out, added


def with_roster(playable):
    """Decided candy sparks the equip rule allows, plus typeless Quick Shot on every body."""
    out = clone_playable(playable)
    type_move = {
        "Burned": ("ember_flick", 17, True),
        "Shard": ("splinter_shot", 19, True),
        "Staked": ("stake_tap", 17, False),
        "Compressed": ("packed_shot", 19, True),
    }
    added = []
    for kit in out:
        tname = m.TYPES.get(kit["sp"]["type"], "None")
        melee_body = kit["sp"]["matk"] >= kit["sp"]["ratk"]
        if tname in type_move:
            mid, power, ranged = type_move[tname]
            kit["attacks"].append(spark(mid, kit["sp"]["type"], power, 1, not ranged))
        if tname == "Mined":
            kit["attacks"].append(spark("core_drill", kit["sp"]["type"], 0, 1, True, percent_max=0.10))
        kit["attacks"].append(spark("quick_shot", 0, 16, 1, melee_body))
        if ARM.get("lossless") and tname == "Compressed":
            kit["attacks"].append(spark("lossless_spark", kit["sp"]["type"], 32, 0, True))
        added.append(kit["sp"]["id"])
    return out, added


def with_lossless(playable):
    out = clone_playable(playable)
    added = []
    for kit in out:
        if m.TYPES.get(kit["sp"]["type"]) != "Compressed":
            continue
        kit["attacks"].append(spark("lossless_spark", kit["sp"]["type"], 32, 0, True))
        added.append(kit["sp"]["id"])
    return out, added


def run_cell(playable, cells, lo, hi, band, copies):
    ncap.CTX["opt"] = "N"
    ncap.CTX["build"] = BUILDS[band]
    ncap.CTX.pop("build0", None)
    ncap.CTX.pop("build1", None)
    turns = []
    for ka, kb in ncap.pairs(playable):
        turn, _killer, _first, _tie = fight(
            ka, kb, "mid", "live", "signature", "current", cells, lo, hi, copies)
        turns.append(turn)
    by2 = sum(1 for t in turns if t <= 2)
    n = len(turns)
    return {
        "by2_n": by2,
        "n": n,
        "by2": round(by2 / n, 4) if n else 0.0,
        "mean": round(sum(turns) / n, 4) if n else None,
        "median": sorted(turns)[n // 2] if n else None,
    }


def stats_line():
    sel = STATS["sel"] or 1
    casts = STATS["casts"] or 1
    return (
        f"sel={STATS['sel']} zero={STATS['zero']} zero_share={STATS['zero'] / sel:.4f} "
        f"longest_zero={STATS['longest_zero']} mean_ap={STATS['sel_ap'] / sel:.3f} "
        f"passes={STATS['passes']} casts={STATS['casts']} spark_casts={STATS['spark_casts']} "
        f"lossless={STATS['lossless_casts']} denial_clicks={STATS['denial_clicks']} "
        f"mean_spent={STATS['spent'] / casts:.3f} mean_left={STATS['leftover'] / casts:.3f} "
        f"cap_events={STATS['cap_events']} regen_lost={STATS['regen_lost']} "
        f"drained={STATS['drained']} leak_lands={STATS['leak_lands']} "
        f"hist=" + ",".join(f"{i}:{STATS[f'hist_{i}']}" for i in range(0, 11) if STATS[f"hist_{i}"])
    )


def run_grid(playable, cells, lo, hi, label):
    reset_stats()
    out = {}
    t0 = time.time()
    for band in BANDS:
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            cell = run_cell(playable, cells, lo, hi, band, copies)
            out[f"{fmt}:{band}"] = cell
            print(
                f"CELL {label} {fmt} {band} k2={cell['by2_n']}/{cell['n']} "
                f"by2={cell['by2']:.4f} mean={cell['mean']} med={cell['median']}",
                flush=True,
            )
    print(f"APSTAT {label} {stats_line()}", flush=True)
    print(f"GRID {label} seconds={time.time() - t0:.1f}", flush=True)
    return out


def gate(grid, base, label):
    fail = False
    for key, pub in PUBLISHED.items():
        fmt, band = key
        cell = grid[f"{fmt}:{band}"]
        ceiling = base[f"{fmt}:{band}"]["by2_n"]
        delta = cell["by2_n"] - ceiling
        over = cell["by2_n"] > ceiling and key in GATED
        if over:
            fail = True
        pub_delta = cell["by2_n"] - pub[0]
        print(
            f"GATE {label} {fmt} {band} k2={cell['by2_n']} ceiling={ceiling} delta={delta} "
            f"mean={cell['mean']} mean_delta={cell['mean'] - base[f'{fmt}:{band}']['mean']:+.4f} "
            f"published={pub[0]} pub_delta={pub_delta} over={over}",
            flush=True,
        )
    print(f"GATE_RESULT {label} fail_m6={fail}", flush=True)
    return fail


def calendar():
    """Live turn-start order: +2 regen, then Memory Leak's delayed -2, then an action.
    Leak recharge is the decided cast-then-wait-1 (authored 2, end tick consumes one).
    """

    def run(name, spend, leak_every, guard, spark_ok, lossless):
        ap = 0
        leak_armed = False
        caster_cd = 0
        zeros = 0
        longest = 0
        run_z = 0
        path = []
        for turn in range(1, 9):
            ap = min(AP_CAP, ap + AP_TURN)
            drained = 0
            if leak_armed:
                amount = 2
                if guard:
                    amount = 1
                drained = min(ap, amount)
                ap -= drained
                leak_armed = False
            zero = ap == 0
            if zero:
                zeros += 1
                run_z += 1
                longest = max(longest, run_z)
            else:
                run_z = 0
            acted = "pass"
            if zero and lossless:
                acted = "lossless"
            elif ap >= 2 and spend == 2:
                ap -= 2
                acted = "spend2"
            elif ap >= 1 and spark_ok and (ap < 2 or spend == 1):
                ap -= 1
                acted = "spark"
            elif ap >= 1 and spend == 1:
                ap -= 1
                acted = "spend1"
            path.append(f"T{turn}:sel{ap + drained if False else ''}act={acted}/end={ap}/d={drained}")
            # Fix the selection print: selection AP was ap+drained before the spend, after the drain.
            # Recompute display from the recorded end and action.
            if caster_cd > 0:
                caster_cd -= 1
            if leak_every and caster_cd == 0:
                leak_armed = True
                caster_cd = 2 if leak_every == "recharge" else 1
                if leak_every == "old":
                    caster_cd = 1  # cast every turn: cd consumed so next turn is legal
                    # old model: recharge 0, arm every turn. Set cd 0 by using caster_cd = 0 after arm? 
            path[-1] = f"T{turn}:d={drained}:{acted}:end={ap}"
        # The caster_cd logic above is messy. Rebuild cleanly below.
        return zeros, longest

    def clean(name, victim, leak_mode, guard, spark, lossless):
        ap = 0
        armed = False
        cd = 0  # turns until the caster may cast again; 0 means legal
        zeros = 0
        longest = 0
        run_z = 0
        bits = []
        spent = 0
        for turn in range(1, 9):
            ap = min(AP_CAP, ap + AP_TURN)
            d = 0
            if armed:
                amount = 1 if guard else 2
                d = min(ap, amount)
                ap -= d
                armed = False
            sel = ap
            if sel == 0:
                zeros += 1
                run_z += 1
                longest = max(longest, run_z)
            else:
                run_z = 0
            act = "pass"
            if sel == 0 and lossless:
                act = "lossless"
            elif victim == "spend2" and sel >= 2:
                ap -= 2
                spent += 2
                act = "spend2"
            elif victim == "spend2" and spark and sel >= 1:
                ap -= 1
                spent += 1
                act = "spark"
            elif victim == "pass":
                act = "pass"
            elif victim == "spark_prefer" and spark and sel >= 1 and (sel < 2 or True):
                # Prefer the 2 AP spend when it is affordable; spark only covers the odd bar.
                if sel >= 2:
                    ap -= 2
                    spent += 2
                    act = "spend2"
                else:
                    ap -= 1
                    spent += 1
                    act = "spark"
            if cd > 0:
                cd -= 1
            if leak_mode == "every" and cd == 0:
                armed = True
                cd = 0  # next loop iteration is the landing; caster can cast again the same cadence
                # Casting every turn means arming every turn. cd stays 0.
                # But then we decrement cd (0) and immediately arm again next turn. Good if we don't set cd.
                cd = 0
            elif leak_mode == "recharge" and cd == 0:
                armed = True
                cd = 2  # blocked next turn; legal the turn after. Matches authored 2 with the end tick.
            bits.append(f"T{turn}:sel={sel}:d={d}:{act}:end={ap}")
        print(
            f"CAL {name} zeros={zeros}/8 longest={longest} spent={spent} path={' '.join(bits)}",
            flush=True,
        )

    # Fix every-turn: cd logic sets cd=0 so every turn arms. But the first turn also arms,
    # landing on T2. A recharge cast on T1 lands T2, blocked T2, casts T3, lands T4.
    # cd=2 after cast: at the start of the next turn cd is 2, we decrement to 1, not zero,
    # so we do not cast. Turn after, cd 1 -> 0, cast. That's one skipped turn. Good.
    # For every-turn I should not set cd. The branch `cd == 0` after decrement of 0 stays 0. Good.

    clean("passer_recharge", "pass", "recharge", False, False, False)
    clean("spender_recharge", "spend2", "recharge", False, False, False)
    clean("spender_old_every", "spend2", "every", False, False, False)
    clean("passer_old_every", "pass", "every", False, False, False)
    clean("spender_recharge_guard", "spend2", "recharge", True, True, False)
    clean("spender_recharge_spark_noguard", "spend2", "recharge", False, True, False)
    clean("spender_recharge_lossless", "spend2", "recharge", False, False, True)
    clean("spender_recharge_guard_spark", "spark_prefer", "recharge", True, True, False)
    clean("nodrain_spender", "spend2", "off", False, False, False)


def stack_turn():
    """One selection after +2, then the drains that can still stack. No global cap."""
    sources = [("leak", 2), ("fee", 1), ("pressure", 1), ("tax", 1)]

    def once(guard, drained_regen, carried):
        ap = carried
        gain = 1 if drained_regen else 2
        ap = min(AP_CAP, ap + gain)
        sel_before = ap
        used = 0
        taken = []
        for name, amount in sources:
            if guard:
                amount = min(amount, max(0, 1 - used))
            take = min(ap, amount)
            ap -= take
            used += take
            taken.append(f"{name}:{take}")
        return sel_before, ap, taken

    for carried in (0, 4):
        for guard in (False, True):
            for cut in (False, True):
                before, end, taken = once(guard, cut, carried)
                print(
                    f"STACK carried={carried} guard={guard} regen_cut={cut} "
                    f"before_drains={before} end_ap={end} parts={','.join(taken)}",
                    flush=True,
                )


def taxed_zero():
    """GetEffectiveApCost: a 0-cost move plus Taxed surcharge becomes 1.
    The decided exemption (cost stays 0) is not in this function; both results are printed.
    """
    def cost(ap_cost, surcharge):
        adjusted = ap_cost + surcharge
        adjusted = max(0, adjusted) if ap_cost <= 0 else max(1, adjusted)
        return adjusted

    def exempt(ap_cost, surcharge):
        if ap_cost <= 0:
            return 0
        return max(1, ap_cost + surcharge)

    for label, fn in (("live", cost), ("exempt", exempt)):
        c = fn(0, 1)
        selectable_at_0 = c <= 0
        print(f"TAXED0 {label} effective={c} selectable_at_0={selectable_at_0}", flush=True)


def jitter_mid(playable, cells, lo, hi, label):
    shares = []
    for i in range(5):
        JITTER["on"] = True
        JITTER["seed"] = SEED + i * 17
        reset_stats()
        cell = run_cell(playable, cells, lo, hi, "mid", 1)
        shares.append(cell["by2_n"])
        print(
            f"JITTER {label} seed={JITTER['seed']} k2={cell['by2_n']}/272 mean={cell['mean']} "
            f"zero={STATS['zero']} passes={STATS['passes']}",
            flush=True,
        )
    JITTER["on"] = False
    print(
        f"JITTER_SPAN {label} min={min(shares)} max={max(shares)} seeds={SEED}+0,17,34,51,68",
        flush=True,
    )


def main():
    print(f"SEED {SEED} snap={SNAP}", flush=True)
    t0 = time.time()
    playable, cells, lo, hi = prepare()
    print(f"PLAYABLE {len(playable)} hp_lo={lo} hp_hi={hi}", flush=True)

    # Prove this fight() matches the snapshot clock before any arm.
    ncap.CTX["opt"] = "N"
    ncap.CTX["build"] = "C2"
    ka, kb = playable[0], playable[1]
    a = m.fight(ka, kb, "mid", "live", "signature", "current", cells, lo, hi, 1)
    b = fight(ka, kb, "mid", "live", "signature", "current", cells, lo, hi, 1)
    print(f"MATCH_ONE engine={a[0]} local={b[0]} ok={a[0] == b[0]}", flush=True)

    calendar()
    stack_turn()
    taxed_zero()

    ARM.update(name="base", denial=False, guard=False, lossless=False)
    base = run_grid(playable, cells, lo, hi, "base")
    published_ok = all(base[f"{fmt}:{band}"]["by2_n"] == n for (fmt, band), (n, _d) in PUBLISHED.items())
    print(f"BASELINE_PUBLISHED_MATCH {published_ok}", flush=True)
    gate(base, base, "base")

    jitter_mid(playable, cells, lo, hi, "base")

    gaps, gap_ids = with_quick_shot(playable, only_gaps=True)
    print(f"ARM gap_spark bodies={len(gap_ids)} {','.join(gap_ids)}", flush=True)
    ARM.update(denial=False, guard=False, lossless=False)
    gap_grid = run_grid(gaps, cells, lo, hi, "gap_spark")
    gate(gap_grid, base, "gap_spark")

    every, every_ids = with_quick_shot(playable, only_gaps=False)
    print(f"ARM quick_shot_all bodies={len(every_ids)}", flush=True)
    all_grid = run_grid(every, cells, lo, hi, "quick_shot_all")
    gate(all_grid, base, "quick_shot_all")

    ARM.update(lossless=False)
    roster, _ids = with_roster(playable)
    roster_grid = run_grid(roster, cells, lo, hi, "candy_roster")
    gate(roster_grid, base, "candy_roster")

    ARM.update(denial=True, guard=False, lossless=False)
    den = run_grid(playable, cells, lo, hi, "denial_click")
    gate(den, base, "denial_click")

    ARM.update(denial=True, guard=True, lossless=False)
    grd = run_grid(playable, cells, lo, hi, "denial_guard")
    gate(grd, base, "denial_guard")

    loss_kits, loss_ids = with_lossless(playable)
    print(f"ARM lossless holders={loss_ids}", flush=True)
    ARM.update(denial=True, guard=False, lossless=True)
    los = run_grid(loss_kits, cells, lo, hi, "denial_lossless")
    gate(los, base, "denial_lossless")

    ARM.update(denial=True, guard=True, lossless=True)
    both = run_grid(loss_kits, cells, lo, hi, "denial_guard_lossless")
    gate(both, base, "denial_guard_lossless")

    # Guard with no denial on the wild clock: should match base.
    ARM.update(denial=False, guard=True, lossless=False)
    quiet = run_grid(playable, cells, lo, hi, "guard_no_denial")
    gate(quiet, base, "guard_no_denial")

    print(f"DONE seconds={time.time() - t0:.1f}", flush=True)


if __name__ == "__main__":
    main()
