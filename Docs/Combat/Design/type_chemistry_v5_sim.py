#!/usr/bin/env python3
"""Type matchups and chemistry v5.

Reproduces the package-N clock, then the learned drain kit (Memory Leak,
Transaction Tax, Ember Wall) with priority and riders. Every fight number
in the analysis is printed here. Seed spread uses 20261104 plus 0..3.
"""
from __future__ import annotations

import json
import math
import os
import statistics
import sys
import time
import zlib
from collections import Counter, defaultdict

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap")
os.environ["CB_SNAP"] = SNAP
os.environ["CB_SNAPSHOT"] = SNAP
sys.path.insert(0, os.path.join(SNAP, "Docs/Combat/Design"))

import hp_no_caps_sim as hp  # noqa: E402
import passives_statuses_v4_sim as m  # noqa: E402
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
STATE = {
    "chem": "signature",
    "no_inherit": False,
    "focus": False,
    "rugged_flat": False,
    "jitter": None,
    "backlash_sig": False,
}
COUNTS = Counter()
SIG_BASE = {key: tuple(value) for key, value in m.SIGNATURE.items()}
_ORIG_APPLY = m.apply_signature
_ORIG_RAW = m.raw_hit
_ORIG_CAST = m.cast_move
_ORIG_PREVIEW = m.preview
_ORIG_END = m.end_unit


def restore_sig(drop=None, override=None):
    m.SIGNATURE.clear()
    m.SIGNATURE.update(SIG_BASE)
    if drop is not None:
        m.SIGNATURE.pop(drop, None)
    if override:
        m.SIGNATURE.update(override)


def apply_signature(att, foe, ally, cells, move):
    if STATE["chem"] != "signature":
        return
    if STATE["no_inherit"] and not move.get("type"):
        return
    atk_type = move.get("type") or att.etype
    rel, cell = m.relation(cells, atk_type, foe.etype)
    use_cells = cells
    if STATE["backlash_sig"] and cell == 118:
        use_cells = dict(cells)
        use_cells[(atk_type, foe.etype)] = 100
        cell = 100
    _ORIG_APPLY(att, foe, ally, use_cells, move)
    if rel == "adv" and cell != 118 and atk_type in m.SIGNATURE:
        COUNTS[m.SIGNATURE[atk_type][0]] += 1
        COUNTS["reactions"] += 1


def raw_hit(att, dfn, move, cells, mode, soften):
    use = move
    if STATE["chem"] == "neutral" or (STATE["no_inherit"] and not move.get("type")):
        use = dict(move)
        use["type"] = -1
    dealt, rel = _ORIG_RAW(att, dfn, use, cells, mode, soften)
    if STATE["jitter"] and dealt > 0:
        seed, span = STATE["jitter"]
        key = (
            f"{seed}|{att.sid}|{att.team}|{att.slot}|{dfn.sid}|{dfn.team}|"
            f"{dfn.slot}|{move['id']}|{int(att.hp)}|{int(dfn.hp)}"
        )
        roll = (zlib.adler32(key.encode("utf-8")) & 0xFFFFFFFF) % 10000 / 10000.0
        factor = 1.0 + (roll * 2.0 - 1.0) * span
        dealt = max(1, int(math.floor(dealt * factor + 0.5)))
    return dealt, rel


def preview(att, foes, move, cells, mode, soften):
    if not STATE["focus"]:
        return _ORIG_PREVIEW(att, foes, move, cells, mode, soften)
    living = [f for f in foes if f.alive]
    if not living:
        return 0.0, 0.0
    foe = min(living, key=lambda f: (f.hp, f.slot))
    chance = m.hit_chance(att, move)
    hits = move["hits"] if move["hits"] >= 1 else 1
    dmg, _ = m.raw_hit(att, foe, move, cells, mode, soften)
    if att.has("Splinter") and move.get("spread") and len(living) > 1:
        dmg = math.floor(dmg * 1.15)
    primary = dmg * chance * hits
    splash = 0.0
    if move.get("spread"):
        for other in living:
            if other is foe:
                continue
            other_dmg, _ = m.raw_hit(att, other, move, cells, mode, soften)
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
        dmg, _ = m.raw_hit(att, foe, move, cells, use_mode, soften)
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


def cast_move(att, foes, ally, move, cells, mode, soften, riders, chem_on=True):
    if move.get("stages") or move.get("statuses"):
        COUNTS["rider"] += 1
    if move.get("prior"):
        COUNTS["prior_cast"] += 1
    COUNTS["cast:" + move["id"]] += 1
    if STATE["focus"]:
        return cast_focus(att, foes, ally, move, cells, mode, soften, riders, chem_on=chem_on)
    return _ORIG_CAST(att, foes, ally, move, cells, mode, soften, riders, chem_on=chem_on)


def end_unit(u, mode):
    if STATE["rugged_flat"] and u.alive and u.has("Rugged"):
        u.statuses["Rugged"]["tier"] = 1
    return _ORIG_END(u, mode)


def install():
    m.apply_signature = apply_signature
    m.raw_hit = raw_hit
    m.preview = preview
    m.cast_move = cast_move
    m.end_unit = end_unit


def reset_counts():
    COUNTS.clear()


def cell_record(turns, type_rows):
    n = len(turns)
    by2 = sum(1 for turn in turns if turn <= 2)
    return {
        "n": n,
        "by2_n": by2,
        "by2": round(by2 / n, 4) if n else 0.0,
        "mean": round(sum(turns) / n, 4) if n else 0.0,
        "median": statistics.median(turns) if turns else 0,
        "past7": round(sum(1 for turn in turns if turn > 7) / n, 4) if n else 0.0,
        "types": type_rows,
    }


def grid_m(playable, cells, pairs_out=False):
    cells_out = {}
    pair_mid = {}
    for band, build in BANDS:
        hp.CTX["build"] = build
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            turns = []
            bucket = defaultdict(lambda: [0, 0, 0])
            for ka, kb in hp.pairs(playable):
                turn, killer, _first, _tie = m.fight(
                    ka, kb, "mid", "live", "signature", "current", cells, hp.CTX["lo"], hp.CTX["hi"], copies)
                turns.append(turn)
                rec = bucket[ka["sp"]["type"]]
                rec[0] += 1
                rec[2] += turn
                if killer == 0:
                    rec[1] += 1
                if pairs_out and fmt == "1v1" and band == "mid":
                    pair_mid[(ka["sp"]["id"], kb["sp"]["id"])] = (turn, killer)
            types = {
                m.TYPES[tid]: {"n": rec[0], "w": rec[1], "mean": round(rec[2] / rec[0], 4)}
                for tid, rec in bucket.items()
            }
            cells_out[(fmt, band)] = cell_record(turns, types)
    return cells_out, pair_mid


def grid_dg(playable, cells, pairs_out=False):
    cells_out = {}
    pair_mid = {}
    for band, build in BANDS:
        hp.CTX["build"] = build
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            turns = []
            bucket = defaultdict(lambda: [0, 0, 0])
            pair_bucket = defaultdict(lambda: [0, 0, 0])
            for ka, kb in hp.pairs(playable):
                turn, killer, _stats = dg.fight(ka, kb, cells, copies, Counter())
                turns.append(turn)
                rec = bucket[ka["sp"]["type"]]
                rec[0] += 1
                rec[2] += turn
                if killer == 0:
                    rec[1] += 1
                key = (ka["sp"]["type"], kb["sp"]["type"])
                pair_bucket[key][0] += 1
                pair_bucket[key][2] += turn
                if killer == 0:
                    pair_bucket[key][1] += 1
                if pairs_out and fmt == "1v1" and band == "mid":
                    pair_mid[(ka["sp"]["id"], kb["sp"]["id"])] = (turn, killer)
            types = {
                m.TYPES[tid]: {"n": rec[0], "w": rec[1], "mean": round(rec[2] / rec[0], 4)}
                for tid, rec in bucket.items()
            }
            record = cell_record(turns, types)
            if fmt == "1v1" and band == "mid":
                record["pairs"] = {
                    f"{m.TYPES[a]}>{m.TYPES[b]}": {
                        "n": rec[0], "w": rec[1], "mean": round(rec[2] / rec[0], 3),
                    }
                    for (a, b), rec in pair_bucket.items()
                }
            cells_out[(fmt, band)] = record
    return cells_out, pair_mid


def pack_cells(cells_out):
    rows = []
    for fmt, band in (("1v1", "early"), ("1v1", "mid"), ("1v1", "late"),
                      ("2v2", "early"), ("2v2", "mid"), ("2v2", "late")):
        rec = cells_out[(fmt, band)]
        pub = PUBLISHED[(fmt, band)]
        rows.append({
            "fmt": fmt,
            "band": band,
            "by2_n": rec["by2_n"],
            "n": rec["n"],
            "by2": rec["by2"],
            "mean": rec["mean"],
            "median": rec["median"],
            "past7": rec["past7"],
            "published": pub,
            "delta": rec["by2_n"] - pub,
            "gate": "report" if (fmt, band) not in GATED else ("FAIL" if rec["by2_n"] > pub else "pass"),
        })
    return rows


def type_table(cells_out, fmt, band):
    rec = cells_out[(fmt, band)]["types"]
    rows = []
    for name, row in rec.items():
        rows.append({
            "type": name,
            "win": round(row["w"] / row["n"], 4) if row["n"] else 0,
            "n": row["n"],
            "w": row["w"],
            "mean": row["mean"],
        })
    rows.sort(key=lambda item: (-item["win"], item["type"]))
    return rows


def chart(cells):
    rows = []
    for atk in range(1, 15):
        beats, weak = [], []
        dealt = 0.0
        taken = 0.0
        for dfn in range(1, 15):
            if atk == dfn:
                dealt += 1.0
                taken += 1.0
                continue
            if (atk, dfn) in cells:
                beats.append(m.TYPES[dfn])
                dealt += 1.2
            elif (dfn, atk) in cells:
                dealt += 0.8
            else:
                dealt += 1.0
            if (dfn, atk) in cells:
                weak.append(m.TYPES[dfn])
                taken += 1.2
            elif (atk, dfn) in cells:
                taken += 0.8
            else:
                taken += 1.0
        sig = m.SIGNATURE.get(atk)
        rows.append({
            "type": m.TYPES[atk],
            "beats": beats,
            "weak": weak,
            "net": len(beats) - len(weak),
            "off": round(dealt / 14, 3),
            "taken": round(taken / 14, 3),
            "sig": "none" if not sig else f"{sig[0]} {sig[1]} {sig[2]}",
        })
    return rows


def equal_stat(cells):
    wins = defaultdict(lambda: [0, 0])
    for atk in range(1, 15):
        for dfn in range(1, 15):
            if atk == dfn:
                continue
            for team_first, a_type, b_type in ((True, atk, dfn), (False, dfn, atk)):
                ka = equal_kit(a_type if team_first else b_type, "a")
                kb = equal_kit(b_type if team_first else a_type, "b")
                # team 0 is ka. We want each type on team 0 once.
            ka = equal_kit(atk, "a")
            kb = equal_kit(dfn, "b")
            hp.CTX["build"] = "C2"
            turn, killer, _first, _tie = m.fight(
                ka, kb, "mid", "live", "signature", "current", cells, hp.CTX["lo"], hp.CTX["hi"], 1)
            wins[atk][0] += 1
            wins[dfn][0] += 1
            if killer == 0:
                wins[atk][1] += 1
            elif killer == 1:
                wins[dfn][1] += 1
            COUNTS["eq_by2"] += 1 if turn <= 2 else 0
            COUNTS["eq_n"] += 1
    rows = []
    for tid in range(1, 15):
        n, w = wins[tid]
        rows.append({"type": m.TYPES[tid], "win": round(w / n, 4), "n": n, "w": w})
    rows.sort(key=lambda item: (-item["win"], item["type"]))
    return rows


def equal_kit(type_id, tag):
    sp = {
        "id": f"eq{type_id}{tag}",
        "name": m.TYPES[type_id],
        "type": type_id,
        "hp": 130,
        "raw_hp": 130,
        "matk": 40,
        "mdef": 40,
        "ratk": 40,
        "rdef": 40,
        "spd": 50,
        "rarity": 0,
        "starter": 0,
    }
    attack = {
        "id": "equal_hit",
        "type": type_id,
        "melee": True,
        "power": 46,
        "ap": 2,
        "acc": 100,
        "hits": 1,
        "spread": False,
        "recharge": 0,
        "hp_cost": 0.0,
        "stages": [],
        "statuses": [],
        "prior": False,
    }
    return {"sp": sp, "attacks": [attack], "passives": [], "guard": None, "utils": {}, "zeros": [], "flagship": ""}


def shortenings(sig_pairs, neu_pairs, names):
    rows = []
    for key, (turn, _killer) in sig_pairs.items():
        other = neu_pairs.get(key)
        if not other:
            continue
        delta = other[0] - turn
        if delta >= 2:
            rows.append({
                "a": key[0], "b": key[1], "sig": turn, "neu": other[0], "delta": delta,
                "ta": names[key[0]], "tb": names[key[1]],
            })
    rows.sort(key=lambda item: (-item["delta"], item["a"], item["b"]))
    return rows


def gate_line(label, cells_out):
    parts = []
    fail = False
    for fmt, band in GATED:
        rec = cells_out[(fmt, band)]
        delta = rec["by2_n"] - PUBLISHED[(fmt, band)]
        if delta > 0:
            fail = True
        parts.append(f"{fmt} {band} {rec['by2_n']}/272 ({delta:+d})")
    print(f"GATE {label} {'FAIL' if fail else 'pass'} " + " | ".join(parts))
    return not fail


def dump_types(label, rows):
    print(f"TYPES {label}")
    for row in rows:
        print(f"  {row['type']:12} win {row['win']:.4f} n {row['n']} mean {row['mean']}")


def main():
    started = time.time()
    install()
    world = dg.prepare_world()
    playable = world["playable"]
    cells = world["cells"]
    names = {kit["sp"]["id"]: m.TYPES[kit["sp"]["type"]] for kit in playable}
    print(f"PLAYABLE {len(playable)} lo {hp.CTX['lo']} hi {hp.CTX['hi']}")
    chart_rows = chart(cells)
    print("CHART")
    for row in chart_rows:
        print(f"  {row['type']:12} net {row['net']:+d} off {row['off']:.3f} taken {row['taken']:.3f} "
              f"beats {', '.join(row['beats']) or '-'} weak {', '.join(row['weak']) or '-'} sig {row['sig']}")

    reset_counts()
    n_sig, n_pairs = grid_m(playable, cells, pairs_out=True)
    print("N_SIG")
    for row in pack_cells(n_sig):
        print(f"  {row['fmt']} {row['band']} {row['by2_n']}/{row['n']} {row['by2']} mean {row['mean']} "
              f"med {row['median']} past7 {row['past7']} delta {row['delta']:+d} {row['gate']}")
    n_react = {key: COUNTS[key] for key in (
        "reactions", "Pumped", "Taxed", "Anchored", "Jammed", "Rugged", "Slowed", "Splinter",
        "Drip", "Discount", "Drained", "Exposed", "Shattered", "rider", "prior_cast")}
    print("N_REACT", json.dumps(n_react))
    dump_types("n_1v1_mid", type_table(n_sig, "1v1", "mid"))
    dump_types("n_2v2_mid", type_table(n_sig, "2v2", "mid"))
    dump_types("n_1v1_late", type_table(n_sig, "1v1", "late"))

    STATE["chem"] = "neutral"
    reset_counts()
    n_neu, n_neu_pairs = grid_m(playable, cells, pairs_out=True)
    print("N_NEUTRAL")
    for row in pack_cells(n_neu):
        base = n_sig[(row["fmt"], row["band"])]["by2_n"]
        print(f"  {row['fmt']} {row['band']} {row['by2_n']}/272 vs sig {base} ({row['by2_n'] - base:+d}) mean {row['mean']}")

    STATE["chem"] = "damage"
    reset_counts()
    n_dmg, _ = grid_m(playable, cells)
    print("N_DAMAGE")
    for row in pack_cells(n_dmg):
        base = n_sig[(row["fmt"], row["band"])]["by2_n"]
        print(f"  {row['fmt']} {row['band']} {row['by2_n']}/272 vs sig {base} ({row['by2_n'] - base:+d}) mean {row['mean']}")
    STATE["chem"] = "signature"

    print("SHORTEN n mid 1v1 sig vs neutral, delta>=2")
    shorts = shortenings(n_pairs, n_neu_pairs, names)
    for row in shorts[:20]:
        print(f"  {row['a']} ({row['ta']}) vs {row['b']} ({row['tb']}) sig {row['sig']} neu {row['neu']} +{row['delta']}")
    print(f"SHORT_COUNT {len(shorts)}")

    reset_counts()
    eq = equal_stat(cells)
    print("EQUAL")
    for row in eq:
        print(f"  {row['type']:12} win {row['win']:.4f} {row['w']}/{row['n']}")
    print(f"EQUAL_BY2 {COUNTS['eq_by2']}/{COUNTS['eq_n']}")

    print("MUTE signature status off, multiplier stays, N clock")
    mute = {}
    for tid, (status, _who, _dur) in SIG_BASE.items():
        restore_sig(drop=tid)
        reset_counts()
        muted, _ = grid_m(playable, cells)
        restore_sig()
        mute[m.TYPES[tid]] = {}
        bits = []
        for fmt, band in GATED:
            delta = muted[(fmt, band)]["by2_n"] - n_sig[(fmt, band)]["by2_n"]
            mute[m.TYPES[tid]][f"{fmt}:{band}"] = delta
            bits.append(f"{fmt[0]}{band[0]} {delta:+d}")
        mid = type_table(muted, "1v1", "mid")
        own = next(row for row in mid if row["type"] == m.TYPES[tid])
        base_own = next(row for row in type_table(n_sig, "1v1", "mid") if row["type"] == m.TYPES[tid])
        print(f"  {m.TYPES[tid]:12} {status:10} " + " ".join(bits) +
              f" own_win {own['win']:.3f} vs {base_own['win']:.3f}")

    stripped = dg.clone_playable(playable)
    for kit in stripped:
        kit["utils"] = {}
        kit["zeros"] = []
    STATE["chem"] = "signature"
    reset_counts()
    pri, _ = grid_dg(stripped, cells)
    print("PRIORITY no pool drains")
    for row in pack_cells(pri):
        base = n_sig[(row["fmt"], row["band"])]["by2_n"]
        print(f"  {row['fmt']} {row['band']} {row['by2_n']}/272 vs n {base} ({row['by2_n'] - base:+d}) mean {row['mean']} prior_casts {COUNTS['prior_cast']}")

    reset_counts()
    drain, d_pairs = grid_dg(playable, cells, pairs_out=True)
    print("DRAIN pool leak/tax/ember + priority")
    for row in pack_cells(drain):
        base = n_sig[(row["fmt"], row["band"])]["by2_n"]
        print(f"  {row['fmt']} {row['band']} {row['by2_n']}/272 vs n {base} ({row['by2_n'] - base:+d}) "
              f"mean {row['mean']} med {row['median']} gate_vs_published {row['gate']}")
    d_react = {key: COUNTS[key] for key in (
        "reactions", "Pumped", "Taxed", "Anchored", "Jammed", "Rugged", "Slowed", "Splinter",
        "Drip", "Discount", "Drained", "Exposed", "Shattered", "rider", "prior_cast")}
    presses = {key.split(":", 1)[1]: COUNTS[key] for key in COUNTS if key.startswith("cast:")}
    top_press = sorted(presses.items(), key=lambda item: -item[1])[:18]
    print("DRAIN_REACT", json.dumps(d_react))
    print("DRAIN_PRESS", json.dumps(top_press))
    dump_types("drain_1v1_mid", type_table(drain, "1v1", "mid"))
    dump_types("drain_2v2_mid", type_table(drain, "2v2", "mid"))
    dump_types("drain_1v1_late", type_table(drain, "1v1", "late"))
    dump_types("drain_2v2_late", type_table(drain, "2v2", "late"))

    STATE["chem"] = "neutral"
    reset_counts()
    d_neu, d_neu_pairs = grid_dg(playable, cells, pairs_out=True)
    print("DRAIN_NEUTRAL")
    for row in pack_cells(d_neu):
        base = drain[(row["fmt"], row["band"])]["by2_n"]
        print(f"  {row['fmt']} {row['band']} {row['by2_n']}/272 vs drain {base} ({row['by2_n'] - base:+d}) mean {row['mean']}")
    STATE["chem"] = "damage"
    d_only, _ = grid_dg(playable, cells)
    print("DRAIN_DAMAGE")
    for row in pack_cells(d_only):
        base = drain[(row["fmt"], row["band"])]["by2_n"]
        print(f"  {row['fmt']} {row['band']} {row['by2_n']}/272 vs drain {base} ({row['by2_n'] - base:+d}) mean {row['mean']}")
    STATE["chem"] = "signature"
    print("SHORTEN drain mid 1v1 vs its neutral")
    d_shorts = shortenings(d_pairs, d_neu_pairs, names)
    for row in d_shorts[:15]:
        print(f"  {row['a']} ({row['ta']}) vs {row['b']} ({row['tb']}) drain {row['sig']} neu {row['neu']} +{row['delta']}")
    print(f"DRAIN_SHORT_COUNT {len(d_shorts)}")

    # Pair matrix, drain mid 1v1.
    print("PAIR drain 1v1 mid")
    pair_rows = drain[("1v1", "mid")].get("pairs", {})
    for key in sorted(pair_rows):
        rec = pair_rows[key]
        win = rec["w"] / rec["n"] if rec["n"] else 0
        if win >= 0.75 or win <= 0.25 or rec["mean"] <= 2.2:
            print(f"  {key} win {win:.3f} n {rec['n']} mean {rec['mean']}")

    denial = dg.apply_package(playable, "denial")
    reset_counts()
    den, _ = grid_dg(denial, cells)
    print("DENIAL candy fee/skim/pressure on top of pool drains")
    for row in pack_cells(den):
        base = drain[(row["fmt"], row["band"])]["by2_n"]
        print(f"  {row['fmt']} {row['band']} {row['by2_n']}/272 vs drain {base} ({row['by2_n'] - base:+d}) mean {row['mean']}")
    dump_types("denial_1v1_mid", type_table(den, "1v1", "mid"))

    STATE["focus"] = True
    reset_counts()
    focus_n, _ = grid_m(playable, cells)
    print("FOCUS_N live splinter")
    gate_line("focus_n", focus_n)
    for row in pack_cells(focus_n):
        base = n_sig[(row["fmt"], row["band"])]["by2_n"]
        print(f"  {row['fmt']} {row['band']} {row['by2_n']}/272 vs n {base} ({row['by2_n'] - base:+d})")
    dump_types("focus_1v1_mid", type_table(focus_n, "1v1", "mid"))
    dump_types("focus_2v2_mid", type_table(focus_n, "2v2", "mid"))
    focus_d, _ = grid_dg(playable, cells)
    print("FOCUS_DRAIN")
    gate_line("focus_drain", focus_d)
    for row in pack_cells(focus_d):
        base = drain[(row["fmt"], row["band"])]["by2_n"]
        print(f"  {row['fmt']} {row['band']} {row['by2_n']}/272 vs drain {base} ({row['by2_n'] - base:+d})")
    dump_types("focus_drain_1v1_mid", type_table(focus_d, "1v1", "mid"))
    dump_types("focus_drain_2v2_mid", type_table(focus_d, "2v2", "mid"))
    STATE["focus"] = False

    restore_sig(override={11: ("Drained", "def", 2)})
    reset_counts()
    d2, _ = grid_m(playable, cells)
    print("DRAINED2_N duration 2")
    gate_line("drained2_n", d2)
    for row in pack_cells(d2):
        base = n_sig[(row["fmt"], row["band"])]["by2_n"]
        print(f"  {row['fmt']} {row['band']} {row['by2_n']}/272 vs n {base} ({row['by2_n'] - base:+d}) mean {row['mean']}")
    dump_types("drained2_1v1_mid", type_table(d2, "1v1", "mid"))
    d2_drain, _ = grid_dg(playable, cells)
    print("DRAINED2_DRAIN")
    gate_line("drained2_drain", d2_drain)
    for row in pack_cells(d2_drain):
        base = drain[(row["fmt"], row["band"])]["by2_n"]
        print(f"  {row['fmt']} {row['band']} {row['by2_n']}/272 vs drain {base} ({row['by2_n'] - base:+d}) mean {row['mean']}")
    own = next(row for row in type_table(d2_drain, "1v1", "mid") if row["type"] == "Bot")
    print(f"  bot drain-clock win {own['win']:.4f}")
    restore_sig()

    STATE["rugged_flat"] = True
    reset_counts()
    flat, _ = grid_m(playable, cells)
    print("RUGGED_FLAT no 12% tier")
    gate_line("rugged_flat_n", flat)
    for row in pack_cells(flat):
        base = n_sig[(row["fmt"], row["band"])]["by2_n"]
        print(f"  {row['fmt']} {row['band']} {row['by2_n']}/272 vs n {base} ({row['by2_n'] - base:+d}) mean {row['mean']}")
    dump_types("rugged_flat_1v1_mid", type_table(flat, "1v1", "mid"))
    flat_d, _ = grid_dg(playable, cells)
    print("RUGGED_FLAT_DRAIN")
    for row in pack_cells(flat_d):
        base = drain[(row["fmt"], row["band"])]["by2_n"]
        print(f"  {row['fmt']} {row['band']} {row['by2_n']}/272 vs drain {base} ({row['by2_n'] - base:+d})")
    STATE["rugged_flat"] = False

    STATE["backlash_sig"] = True
    reset_counts()
    back, _ = grid_m(playable, cells)
    print("BACKLASH_SIG the two retired cells apply the attacker signature")
    gate_line("backlash_n", back)
    for row in pack_cells(back):
        base = n_sig[(row["fmt"], row["band"])]["by2_n"]
        print(f"  {row['fmt']} {row['band']} {row['by2_n']}/272 vs n {base} ({row['by2_n'] - base:+d}) mean {row['mean']}")
    dump_types("backlash_1v1_mid", type_table(back, "1v1", "mid"))
    back_d, _ = grid_dg(playable, cells)
    print("BACKLASH_DRAIN")
    gate_line("backlash_drain", back_d)
    for row in pack_cells(back_d):
        base = drain[(row["fmt"], row["band"])]["by2_n"]
        print(f"  {row['fmt']} {row['band']} {row['by2_n']}/272 vs drain {base} ({row['by2_n'] - base:+d})")
    STATE["backlash_sig"] = False

    STATE["no_inherit"] = True
    reset_counts()
    inherit, _ = grid_m(playable, cells)
    print("NO_INHERIT_N")
    gate_line("no_inherit_n", inherit)
    for row in pack_cells(inherit):
        base = n_sig[(row["fmt"], row["band"])]["by2_n"]
        print(f"  {row['fmt']} {row['band']} {row['by2_n']}/272 vs n {base} ({row['by2_n'] - base:+d})")
    STATE["no_inherit"] = False

    print("JITTER ±3% on N signature, drained2, focus")
    for label, setup in (
        ("n", lambda: restore_sig()),
        ("drained2", lambda: restore_sig(override={11: ("Drained", "def", 2)})),
        ("focus", lambda: STATE.update(focus=True) or restore_sig()),
    ):
        for seed in range(20261104, 20261108):
            setup()
            STATE["jitter"] = (seed, 0.03)
            if label != "focus":
                STATE["focus"] = False
            jittered, _ = grid_m(playable, cells)
            bits = []
            hot = False
            for fmt, band in GATED:
                got = jittered[(fmt, band)]["by2_n"]
                base = n_sig[(fmt, band)]["by2_n"]
                if got > base:
                    hot = True
                bits.append(f"{fmt[0]}{band[:1]} {got} ({got - base:+d})")
            print(f"  {label} seed {seed} {'HOT' if hot else 'ok'} " + " ".join(bits))
        STATE["focus"] = False
        STATE["jitter"] = None
        restore_sig()

    print(f"ELAPSED {time.time() - started:.1f}")


if __name__ == "__main__":
    main()
