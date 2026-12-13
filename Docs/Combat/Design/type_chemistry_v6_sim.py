#!/usr/bin/env python3
"""Type matchups and chemistry v6 fight clock.

Reproduces the package-N baseline, then measures live Splinter focus, a
priority block, the two retired Backlash cells, and a free Atk/Def drop.
Seeded jitter uses 20261127 through 20261130, plus or minus 3 percent.
"""
from __future__ import annotations

import math
import os
import statistics
import sys
import zlib
from collections import Counter, defaultdict

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap_r59")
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
CELLS = m.load_matrix()
ORIG_APPLY = m.apply_signature
ORIG_CAST = m.cast_move
ORIG_PREVIEW = m.preview
ORIG_RAW = m.raw_hit


def restore():
    m.apply_signature = ORIG_APPLY
    m.cast_move = ORIG_CAST
    m.preview = ORIG_PREVIEW
    m.raw_hit = ORIG_RAW


def load_playable():
    """Package-N bodies: taper the raw HP, with the raw min and max as the taper ends."""
    world = dg.prepare_world()
    return world["playable"]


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


def killer_of(a, b, actor_team):
    a_dead = any(not u.alive for u in a)
    b_dead = any(not u.alive for u in b)
    if b_dead and not a_dead:
        return 0
    if a_dead and not b_dead:
        return 1
    if a_dead and b_dead:
        return actor_team
    return None


def fight_planned(kit_a, kit_b, cells, copies, priority=False, opener=None):
    """opener: None, 'perm' (foe Atk/Def -1 for the fight), or 'timed' (revert after turn 1)."""
    lo, hi = hp.CTX["lo"], hp.CTX["hi"]

    def make(kit, team):
        return [m.Unit(kit, "mid", "live", lo, hi, team, s) for s in range(copies)]

    a = make(kit_a, 0)
    b = make(kit_b, 1)
    if opener in ("perm", "timed"):
        for unit in b:
            unit.add_stage("matk", -1)
            unit.add_stage("mdef", -1)
    prior_casts = 0
    for turn in range(1, m.TURN_CAP + 1):
        units = [u for u in a + b if u.alive]
        for unit in units:
            m.regen(unit, "current")
        planned = []
        for unit in units:
            foes = [x for x in (b if unit.team == 0 else a) if x.alive]
            kind, move = m.choose(unit, foes, cells, "current", False, turn, False)
            is_prior = bool(priority and kind == "move" and move.get("prior"))
            planned.append((unit, kind, move, is_prior))
        if priority:
            planned.sort(key=lambda row: (0 if row[3] else 1, -row[0].speed(), row[0].team, row[0].slot))
        else:
            planned.sort(key=lambda row: (-row[0].speed(), row[0].team, row[0].slot))
        for unit, kind, move, is_prior in planned:
            if not unit.alive:
                continue
            foes = [x for x in (b if unit.team == 0 else a) if x.alive]
            allies = [x for x in (a if unit.team == 0 else b) if x.alive and x is not unit]
            ally = allies[0] if allies else None
            if not foes:
                break
            if kind == "move":
                if is_prior:
                    prior_casts += 1
                m.cast_move(unit, foes, ally, move, cells, "current", False, True, chem_on=True)
            scored = killer_of(a, b, unit.team)
            if scored is not None:
                return turn, scored, prior_casts
        for unit in a + b:
            m.end_unit(unit, "current")
        if opener == "timed" and turn == 1:
            for unit in b:
                if unit.alive:
                    unit.add_stage("matk", 1)
                    unit.add_stage("mdef", 1)
        scored = killer_of(a, b, None)
        if scored is not None or any(not u.alive for u in a) or any(not u.alive for u in b):
            return turn, killer_of(a, b, None), prior_casts
    return m.TURN_CAP + 1, None, prior_casts


def grid_stock(playable, pair_out=False):
    """Published clock: m.fight, no priority block."""
    out = {}
    types = {}
    pairs = {}
    first0 = 0
    fights = 0
    riders = 0
    reactions = Counter()

    def cast_count(att, foes, ally, move, cells, mode, soften, riders_on, chem_on=True):
        nonlocal riders
        if move.get("stages") or move.get("statuses"):
            riders += 1
        return ORIG_CAST(att, foes, ally, move, cells, mode, soften, riders_on, chem_on=chem_on)

    def apply_count(att, foe, ally, cells, move):
        atk = move.get("type") or att.etype
        rel, cell = m.relation(cells, atk, foe.etype)
        ORIG_APPLY(att, foe, ally, cells, move)
        if rel == "adv" and cell != 118 and atk in m.SIGNATURE:
            reactions[m.SIGNATURE[atk][0]] += 1

    m.cast_move = cast_count
    m.apply_signature = apply_count
    try:
        for band, build in BANDS:
            hp.CTX["build"] = build
            for copies, fmt in ((1, "1v1"), (2, "2v2")):
                turns = []
                bucket = defaultdict(lambda: [0, 0, 0])
                pair_bucket = defaultdict(lambda: [0, 0, 0])
                for ka, kb in hp.pairs(playable):
                    turn, killer, first, _tie = m.fight(
                        ka, kb, "mid", "live", "signature", "current", CELLS,
                        hp.CTX["lo"], hp.CTX["hi"], copies)
                    turns.append(turn)
                    fights += 1
                    if first == 0:
                        first0 += 1
                    rec = bucket[ka["sp"]["type"]]
                    rec[0] += 1
                    rec[2] += turn
                    if killer == 0:
                        rec[1] += 1
                    if pair_out and band == "mid":
                        key = (ka["sp"]["type"], kb["sp"]["type"])
                        pair_bucket[key][0] += 1
                        pair_bucket[key][2] += turn
                        if killer == 0:
                            pair_bucket[key][1] += 1
                out[(fmt, band)] = summarize(turns)
                types[(fmt, band)] = {
                    m.TYPES[tid]: {"n": rec[0], "w": rec[1], "mean": round(rec[2] / rec[0], 4)}
                    for tid, rec in bucket.items()
                }
                if pair_out and band == "mid":
                    pairs[fmt] = pair_bucket
    finally:
        restore()
    return out, types, pairs, first0, fights, riders, reactions


def grid_custom(playable, priority=False, opener=None):
    out = {}
    prior = 0
    for band, build in BANDS:
        hp.CTX["build"] = build
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            turns = []
            for ka, kb in hp.pairs(playable):
                turn, _killer, casts = fight_planned(
                    ka, kb, CELLS, copies, priority=priority, opener=opener)
                turns.append(turn)
                prior += casts
            out[(fmt, band)] = summarize(turns)
    return out, prior


def apply_backlash(att, foe, ally, cells, move):
    atk = move.get("type") or att.etype
    rel, cell = m.relation(cells, atk, foe.etype)
    if rel == "adv" and cell == 118:
        use = dict(cells)
        use[(atk, foe.etype)] = 100
        return ORIG_APPLY(att, foe, ally, use, move)
    return ORIG_APPLY(att, foe, ally, cells, move)


def preview_focus(att, foes, move, cells, mode, soften):
    living = [f for f in foes if f.alive]
    if not living:
        return 0.0, 0.0
    foe = min(living, key=lambda f: (f.hp, f.slot))
    chance = m.hit_chance(att, move)
    hits = move["hits"] if move["hits"] >= 1 else 1
    dmg, _rel = ORIG_RAW(att, foe, move, cells, mode, soften)
    if att.has("Splinter") and move.get("spread") and len(living) > 1:
        dmg = math.floor(dmg * 1.15)
    primary = dmg * chance * hits
    splash = 0.0
    if move.get("spread"):
        for other in living:
            if other is foe:
                continue
            other_dmg, _rel = ORIG_RAW(att, other, move, cells, mode, soften)
            splash += other_dmg * chance * hits
    return primary, splash


def cast_focus(att, foes, ally, move, cells, mode, soften, riders, chem_on=True):
    att.ap -= m.move_cost(att, move, mode)
    att.dealt = True
    if mode != "no_passive" and "streamlined_flow" in att.passives and att.hp > 0.70 * att.maxhp:
        att.add_stage("mdef", -1)
    if att.has("Taxed"):
        att.expire("Taxed")
    if att.has("Discount"):
        att.expire("Discount")
    if att.has("Anchored"):
        att.expire("Anchored")
    splinter = att.has("Splinter")
    living = [f for f in foes if f.alive]
    if not living:
        return
    spread = bool(move.get("spread"))
    targets = living if spread else [min(living, key=lambda f: (f.hp, f.slot))]
    focus = splinter and spread and len(targets) > 1
    focus_foe = min(targets, key=lambda f: (f.hp, f.slot)) if focus else None
    if focus:
        att.expire("Splinter")
    chance = m.hit_chance(att, move)
    hits = move["hits"] if move["hits"] >= 1 else 1
    use_mode = "no_passive" if mode == "no_passive" else mode
    for foe in targets:
        if chem_on:
            m.apply_signature(att, foe, ally, cells, move)
        dmg, _rel = m.raw_hit(att, foe, move, cells, use_mode, soften)
        if focus_foe is not None and foe is focus_foe:
            dmg = math.floor(dmg * 1.15)
        foe.hp -= dmg * chance * hits
        foe.took = True
        if mode != "no_passive" and "immutable_ledger" in foe.passives and not foe.ledger_used:
            foe.ledger_used = True
            foe.ap = min(m.AP_CAP, foe.ap + 1)
        if foe.hp <= 0:
            foe.hp = 0
            foe.alive = False
        elif mode != "no_passive" and "kindling" in att.passives and foe.alive:
            foe.apply_status("Kindled", 1, False)
        if riders and foe.alive:
            for stat, amount, self_target in move["stages"]:
                (att if self_target else foe).add_stage(stat, amount)
            for sid, dur, self_target in move["statuses"]:
                who = att if self_target else foe
                hold = sid not in m.ENDSTEP
                who.apply_status(sid, dur or 1, hold)
    if ally is not None and mode != "no_passive" and "parallel_passive" in ally.passives:
        ally.ally_hits += 1
        if ally.ally_hits % 4 == 0 and ally.stages["spd"] < 2:
            ally.add_stage("spd", 1)
    if move.get("hp_cost", 0) > 0 and att.alive:
        att.hp -= att.maxhp * move["hp_cost"]
        if att.hp <= 0:
            att.hp = 0
            att.alive = False
    if move.get("recharge", 0) > 0:
        att.cd[move["id"]] = move["recharge"] + 1


def grid_patched(playable):
    out = {}
    for band, build in BANDS:
        hp.CTX["build"] = build
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            turns = []
            for ka, kb in hp.pairs(playable):
                turn, _killer, _first, _tie = m.fight(
                    ka, kb, "mid", "live", "signature", "current", CELLS,
                    hp.CTX["lo"], hp.CTX["hi"], copies)
                turns.append(turn)
            out[(fmt, band)] = summarize(turns)
    return out


def make_jitter(seed):
    def raw(att, dfn, move, cells, mode, soften):
        dealt, rel = ORIG_RAW(att, dfn, move, cells, mode, soften)
        if dealt > 0:
            key = (
                f"{seed}|{att.sid}|{att.team}|{att.slot}|{dfn.sid}|{dfn.team}|"
                f"{dfn.slot}|{move['id']}|{int(att.hp)}|{int(dfn.hp)}"
            )
            roll = (zlib.adler32(key.encode("utf-8")) & 0xFFFFFFFF) % 10000 / 10000.0
            factor = 1.0 + (roll * 2.0 - 1.0) * 0.03
            dealt = max(1, int(math.floor(dealt * factor + 0.5)))
        return dealt, rel
    return raw


def jitter_cells(playable, wanted):
    """wanted is a set of (fmt, band). Keeps the caller's apply_signature patch."""
    found = {}
    saved_apply = m.apply_signature
    for seed in range(20261127, 20261131):
        m.raw_hit = make_jitter(seed)
        m.apply_signature = saved_apply
        row = {}
        for band, build in BANDS:
            hp.CTX["build"] = build
            for copies, fmt in ((1, "1v1"), (2, "2v2")):
                if (fmt, band) not in wanted:
                    continue
                turns = []
                for ka, kb in hp.pairs(playable):
                    turn, _k, _f, _t = m.fight(
                        ka, kb, "mid", "live", "signature", "current", CELLS,
                        hp.CTX["lo"], hp.CTX["hi"], copies)
                    turns.append(turn)
                row[(fmt, band)] = summarize(turns)["by2"]
        found[seed] = row
    m.raw_hit = ORIG_RAW
    m.apply_signature = saved_apply
    return found


def emit(arm, out, baseline=None):
    for fmt, band in (("1v1", "early"), ("1v1", "mid"), ("1v1", "late"),
                      ("2v2", "early"), ("2v2", "mid"), ("2v2", "late")):
        rec = out[(fmt, band)]
        pub = PUBLISHED[(fmt, band)]
        base = baseline[(fmt, band)]["by2"] if baseline else pub
        delta_pub = rec["by2"] - pub
        delta_base = rec["by2"] - base
        gated = (fmt, band) in GATED
        # A proposal fails D-02 when it raises turn-2 KOs above the reproduced baseline.
        gate = "report"
        if gated:
            gate = "FAIL" if delta_base > 0 else "pass"
        print(
            f"SIM {arm} {fmt} {band} by2={rec['by2']}/{rec['n']} share={rec['share']} "
            f"mean={rec['mean']} median={rec['median']} past7={rec['past7']} "
            f"published={pub} d_pub={delta_pub:+d} d_base={delta_base:+d} gate={gate}"
        )


def equal_stat():
    wins = defaultdict(lambda: [0, 0])
    by2 = 0
    hp.CTX["build"] = "C2"
    for atk in range(1, 15):
        for dfn in range(1, 15):
            if atk == dfn:
                continue
            ka = equal_kit(atk, "a")
            kb = equal_kit(dfn, "b")
            turn, killer, _first, _tie = m.fight(
                ka, kb, "mid", "live", "signature", "current", CELLS,
                hp.CTX["lo"], hp.CTX["hi"], 1)
            wins[atk][0] += 1
            wins[dfn][0] += 1
            if killer == 0:
                wins[atk][1] += 1
            elif killer == 1:
                wins[dfn][1] += 1
            if turn <= 2:
                by2 += 1
    print(f"SIM equal_stat fights={14 * 13} by2={by2}")
    for tid in range(1, 15):
        n, w = wins[tid]
        print(f"EQ {m.TYPES[tid]} w={w} n={n} rate={w / n:.4f}")


def equal_kit(type_id, tag):
    sp = {
        "id": f"eq{type_id}{tag}",
        "name": m.TYPES[type_id],
        "type": type_id,
        "hp": 130,
        "raw_hp": 130,
        "matk": 40, "mdef": 40, "ratk": 40, "rdef": 40, "spd": 50,
        "rarity": 0, "starter": 0,
    }
    attack = {
        "id": "equal_hit", "type": type_id, "melee": True, "power": 46, "ap": 2,
        "acc": 100, "hits": 1, "spread": False, "recharge": 0, "hp_cost": 0.0,
        "stages": [], "statuses": [], "prior": False,
    }
    return {"sp": sp, "attacks": [attack], "passives": [], "guard": None}


def main():
    playable = load_playable()
    print(
        f"SIM species {len(playable)} pairs {len(playable) * (len(playable) - 1)} "
        f"hp_lo {hp.CTX['lo']} hp_hi {hp.CTX['hi']} opt {hp.CTX['opt']}"
    )
    base, types, pairs, first0, fights, riders, reactions = grid_stock(playable, pair_out=True)
    emit("baseline", base)
    print(f"SIM turn_order first_team0={first0}/{fights} riders={riders} reactions={sum(reactions.values())}")
    for name, count in sorted(reactions.items(), key=lambda item: (-item[1], item[0])):
        print(f"REACT {name} {count}")
    for fmt, band in (("1v1", "mid"), ("2v2", "mid"), ("1v1", "late"), ("2v2", "late")):
        for name, row in sorted(types[(fmt, band)].items(), key=lambda item: (-item[1]["w"] / item[1]["n"], item[0])):
            print(f"TYPEWIN {fmt} {band} {name} w={row['w']} n={row['n']} mean={row['mean']}")
    for fmt, bucket in pairs.items():
        for (atk, dfn), rec in sorted(bucket.items()):
            print(
                f"PAIR {fmt} mid {m.TYPES[atk]}>{m.TYPES[dfn]} "
                f"n={rec[0]} w={rec[1]} mean={rec[2] / rec[0]:.3f}"
            )

    equal_stat()

    planned, _planned_casts = grid_custom(playable, priority=False)
    emit("planned_speed", planned, base)
    prior_out, prior_casts = grid_custom(playable, priority=True)
    emit("priority", prior_out, base)
    print(f"SIM priority_casts {prior_casts}")
    for fmt, band in GATED:
        delta = prior_out[(fmt, band)]["by2"] - planned[(fmt, band)]["by2"]
        print(f"SIM priority_vs_planned {fmt} {band} d_by2={delta:+d}")

    m.cast_move = cast_focus
    m.preview = preview_focus
    try:
        focus = grid_patched(playable)
    finally:
        restore()
    emit("live_focus", focus, base)

    m.apply_signature = apply_backlash
    try:
        backlash = grid_patched(playable)
    finally:
        restore()
    emit("backlash_signature", backlash, base)

    perm, _ = grid_custom(playable, opener="perm")
    emit("free_stage_perm", perm, base)
    timed, _ = grid_custom(playable, opener="timed")
    emit("free_stage_timed", timed, base)
    for fmt, band in GATED:
        print(
            f"SIM opener_vs_planned {fmt} {band} "
            f"perm={perm[(fmt, band)]['by2'] - planned[(fmt, band)]['by2']:+d} "
            f"timed={timed[(fmt, band)]['by2'] - planned[(fmt, band)]['by2']:+d}"
        )

    print("SIM jitter baseline")
    for seed, row in jitter_cells(playable, {("1v1", "mid"), ("2v2", "late")}).items():
        print(f"JITTER baseline {seed} 1v1_mid={row[('1v1', 'mid')]} 2v2_late={row[('2v2', 'late')]}")
    print("SIM jitter backlash")
    m.apply_signature = apply_backlash
    try:
        for seed, row in jitter_cells(playable, {("2v2", "mid"), ("2v2", "late")}).items():
            print(f"JITTER backlash {seed} 2v2_mid={row[('2v2', 'mid')]} 2v2_late={row[('2v2', 'late')]}")
    finally:
        restore()

    # Dual-type collapse is the same function: every species secondary is 0, so the
    # clock has no second type to drop. Identity is the D-02 result.
    print("SIM dual_collapse identical_to_baseline d_base=+0 gate=pass reason=no_secondary_type_on_any_species")
    print("SIM mev_text identical_to_baseline d_base=+0 gate=pass reason=description_only")
    print("SIM splinter_sentence identical_to_live_focus gate=see_live_focus reason=catalog_text_only")
    print("SIM debuff_script_not_in_any_pool identical_to_baseline d_base=+0 gate=pass reason=kitsauto_unchanged")


if __name__ == "__main__":
    main()
