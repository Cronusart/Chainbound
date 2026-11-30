#!/usr/bin/env python3
"""Move cost curve v5 fight clock and AI pick-rate sim.

Reproduces the package N by-turn-2 baseline, then measures how Aggressive's
printed damage-per-AP score picks among the learned kit, and whether an AP
edit or a gap spark shortens that clock. Seed 20261105. Does not modify the
snapshot or the repo.

Usage:
  CB_SNAP=/tmp/cb_snap python3 move_cost_curve_v5_sim.py
"""
from __future__ import annotations

import json
import math
import os
import statistics
import sys
import time
import zlib
from collections import Counter
from pathlib import Path

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap")
OUT = Path(os.environ.get("MCC_OUT", "/opt/cursor/artifacts"))
os.environ["CB_SNAP"] = SNAP
DESIGN = os.path.join(SNAP, "Docs/Combat/Design")
sys.path.insert(0, DESIGN)

import hp_no_caps_sim as ncap  # noqa: E402
import passives_statuses_v4_sim as m  # noqa: E402

PUBLISHED = {
    ("1v1", "early"): (104, 272, 0.382),
    ("1v1", "mid"): (90, 272, 0.331),
    ("1v1", "late"): (52, 272, 0.191),
    ("2v2", "early"): (240, 272, 0.882),
    ("2v2", "mid"): (232, 272, 0.853),
    ("2v2", "late"): (202, 272, 0.743),
}
BANDS = ("early", "mid", "late")
BUILDS = {"early": "C0", "mid": "C2", "late": "late"}
GATED = {("1v1", "mid"), ("1v1", "late"), ("2v2", "mid"), ("2v2", "late")}
SEED = 20261105

SINK = Counter()
POLICY = {"name": "greedy"}
JITTER = {"on": False, "span": 0.03, "seed": 0}
ORIG_RAW = m.raw_hit
ORIG_CHOOSE = m.choose


def raw_hit(att, dfn, move, cells, mode, soften):
    dealt, rel = ORIG_RAW(att, dfn, move, cells, mode, soften)
    if JITTER["on"] and dealt:
        key = f"{JITTER['seed']}|{att.sid}|{dfn.sid}|{move['id']}|{int(att.hp)}|{int(dfn.hp)}|{att.team}"
        roll = (zlib.adler32(key.encode("utf-8")) & 0xFFFFFFFF) % 10000 / 10000.0
        factor = 1.0 + (roll * 2.0 - 1.0) * JITTER["span"]
        dealt = max(1, int(math.floor(dealt * factor + 0.5)))
    return dealt, rel


def ai_estimate(att, foe, move):
    """Live EstimateDamage: power * (atk/def) * average hits * accuracy. No roll, no crit."""
    if move.get("power", 0) <= 0:
        return 0.0
    if move.get("override") and move.get("atk_stat") == "MeleeDef":
        atk = att.eff("mdef")
    elif move.get("melee"):
        atk = att.eff("matk")
    else:
        atk = att.eff("ratk")
    de = foe.eff("mdef" if move.get("melee") else "rdef")
    if de < 1:
        de = 1
    hits = move.get("hits") or 1
    acc = move.get("acc") or 0
    acc_f = 1.0 if acc <= 0 else acc / 100.0
    return move["power"] * (atk / de) * hits * acc_f


def chemistry_bonus(att, foe, move, est, divisor):
    atk_type = move.get("type") or att.etype
    rel, _cell = m.relation(m.load_matrix() if False else CELLS, atk_type, foe.etype)
    per = est / max(1, divisor)
    if rel == "adv":
        return (m.CHEM_ADV - 1.0) * per * 2.0 + 6.0
    if rel == "res":
        return (m.CHEM_RES - 1.0) * per * 2.0
    return 0.0


CELLS = {}


def choose(att, foes, cells, mode, soften, turn, allow_guard):
    living = [f for f in foes if f.alive]
    if POLICY["name"] == "greedy":
        kind, move = ORIG_CHOOSE(att, foes, cells, mode, soften, turn, allow_guard)
    else:
        kind, move = choose_dpa(att, living, cells, mode, soften, turn, allow_guard)
    if kind == "move" and move is not None:
        SINK[move["id"]] += 1
        SINK[(POLICY["name"], att.sid, move["id"])] += 1
    elif kind == "pass":
        SINK["__pass__"] += 1
    return kind, move


def choose_dpa(att, living, cells, mode, soften, turn, allow_guard):
    if allow_guard and turn == 1 and att.guard and att.ap >= att.guard["ap"] and not att.has("Immovable"):
        return ("guard", None)
    if not living:
        return ("pass", None)
    foe = min(living, key=lambda f: (f.hp, f.slot))
    best = None
    best_score = -1.0
    for move in att.attacks:
        if att.cd.get(move["id"], 0) > 0:
            continue
        if att.has("Anchored") and move.get("spread"):
            continue
        cost = m.move_cost(att, move, mode)
        if cost > att.ap:
            continue
        est = ai_estimate(att, foe, move)
        printed = move["ap"]
        divisor = printed if POLICY["name"] == "dpa_printed" else max(cost, 1) if POLICY["name"] == "dpa_effective" else printed
        if est <= 0 or printed <= 0 and POLICY["name"] != "dpa_effective":
            score = 0.1
        else:
            if POLICY["name"] == "dpa_effective":
                score = (est / max(cost, 1)) * 10.0
            else:
                score = 0.0 if printed <= 0 else (est / printed) * 10.0
            if est >= foe.hp:
                score += 50.0
            score += chemistry_bonus(att, foe, move, est, max(1, printed if POLICY["name"] == "dpa_printed" else cost))
        # Stable tie break: higher score, then lower printed AP, then id. Seed folds the id.
        if score > best_score + 1e-9 or (abs(score - best_score) <= 1e-9 and (best is None or move["id"] < best["id"])):
            best_score = score
            best = move
    return ("move", best) if best else ("pass", None)


m.raw_hit = raw_hit
m.choose = choose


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
            mv["rarity"] = row.get("Rarity") or ""
            mv["base_type"] = row.get("BaseType") or "None"
    playable = [kits[s] for s in sorted(kits)]
    hps = sorted(k["sp"]["hp"] for k in playable)
    lo, hi = hps[0], hps[-1]
    ncap.CTX["lo"], ncap.CTX["hi"] = lo, hi
    ncap.CTX["opt"] = "N"
    return playable, cells, lo, hi, moves


def clone_playable(playable):
    out = []
    for kit in playable:
        nk = dict(kit)
        nk["attacks"] = [dict(mv) for mv in kit["attacks"]]
        nk["passives"] = list(kit["passives"])
        out.append(nk)
    return out


def run_cell(playable, cells, lo, hi, band, copies):
    ncap.CTX["opt"] = "N"
    ncap.CTX["build"] = BUILDS[band]
    ncap.CTX.pop("build0", None)
    ncap.CTX.pop("build1", None)
    turns = []
    for ka, kb in ncap.pairs(playable):
        turn, killer, _first, _tie = m.fight(
            ka, kb, "mid", "live", "signature", "current", cells, lo, hi, copies)
        turns.append(turn)
    by2 = sum(1 for t in turns if t <= 2)
    return {
        "by2_n": by2,
        "n": len(turns),
        "by2": round(by2 / len(turns), 4) if turns else 0.0,
        "mean": round(statistics.mean(turns), 4) if turns else None,
        "median": statistics.median(turns) if turns else None,
    }


def run_grid(playable, cells, lo, hi, label):
    SINK.clear()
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
    print(f"GRID {label} seconds={time.time() - t0:.1f}", flush=True)
    casts = {k if isinstance(k, str) else f"{k[0]}|{k[1]}|{k[2]}": v for k, v in SINK.items()}
    return out, casts


def gate(grid, base):
    rows = []
    fail = False
    shorten_mean = False
    for key, pub in PUBLISHED.items():
        fmt, band = key
        cell = grid[f"{fmt}:{band}"]
        ceiling = base[f"{fmt}:{band}"]["by2_n"]
        base_mean = base[f"{fmt}:{band}"]["mean"]
        over = cell["by2_n"] > ceiling
        mean_drop = round(base_mean - cell["mean"], 4)
        gated = key in GATED
        if gated and over:
            fail = True
        if gated and mean_drop > 0.02:
            shorten_mean = True
        rows.append({
            "fmt": fmt, "band": band, "by2_n": cell["by2_n"], "n": cell["n"],
            "mean": cell["mean"], "ceiling": ceiling,
            "delta": cell["by2_n"] - ceiling, "mean_delta": round(cell["mean"] - base_mean, 4),
            "gated": gated, "over": over, "pub": pub[0],
        })
        print(
            f"GATE {fmt} {band} k2={cell['by2_n']} ceiling={ceiling} delta={cell['by2_n'] - ceiling} "
            f"mean_delta={cell['mean'] - base_mean:+.4f} over={over}",
            flush=True,
        )
    return {"rows": rows, "fail_m6": fail, "shorten_mean": shorten_mean}


def with_ap(playable, overrides):
    out = clone_playable(playable)
    for kit in out:
        for mv in kit["attacks"]:
            if mv["id"] in overrides:
                mv["ap"] = overrides[mv["id"]]
    return out


def with_gap_spark(playable):
    out = []
    added = []
    for kit in playable:
        nk = dict(kit)
        attacks = [dict(mv) for mv in kit["attacks"]]
        if not any(mv["ap"] <= 1 and mv["power"] > 0 for mv in attacks):
            spark = {
                "id": "gap_spark",
                "type": kit["sp"]["type"],
                "melee": kit["sp"]["matk"] >= kit["sp"]["ratk"],
                "power": 16,
                "ap": 1,
                "acc": 95,
                "hits": 1,
                "spread": False,
                "recharge": 0,
                "hp_cost": 0.0,
                "stages": [],
                "statuses": [],
                "override": False,
                "atk_stat": "",
                "rarity": "Common",
                "base_type": m.TYPES.get(kit["sp"]["type"], "None"),
            }
            attacks.append(spark)
            added.append(kit["sp"]["id"])
        nk["attacks"] = attacks
        nk["passives"] = list(kit["passives"])
        out.append(nk)
    return out, added


def jitter_cell(playable, cells, lo, hi, band, copies, seed):
    JITTER["on"] = True
    JITTER["seed"] = seed
    try:
        return run_cell(playable, cells, lo, hi, band, copies)
    finally:
        JITTER["on"] = False


def opening_picks(playable, cells):
    """Turn-1 bar of 2, full HP, one foe. Three scorers. Deterministic pair order is the seed."""
    ncap.CTX["opt"] = "N"
    ncap.CTX["build"] = "C2"
    counts = {
        "dpa_printed": Counter(),
        "dpa_effective": Counter(),
        "total": Counter(),
    }
    flips = Counter()
    per_species = {}
    for ka, kb in ncap.pairs(playable):
        att = m.Unit(ka, "mid", "live", ncap.CTX["lo"], ncap.CTX["hi"], 0, 0)
        foe = m.Unit(kb, "mid", "live", ncap.CTX["lo"], ncap.CTX["hi"], 1, 0)
        att.ap = 2
        legal = []
        for move in att.attacks:
            cost = m.move_cost(att, move, "current")
            if cost > att.ap:
                continue
            est = ai_estimate(att, foe, move)
            primary, _splash = m.preview(att, [foe], move, cells, "current", "live")
            legal.append((move, cost, est, primary))
        if not legal:
            continue

        def win(key):
            best = None
            best_s = None
            for move, cost, est, primary in legal:
                if key == "total":
                    score = (primary, -cost, move["id"])
                    better = best_s is None or score > best_s
                else:
                    div = move["ap"] if key == "dpa_printed" else max(cost, 1)
                    if move["ap"] <= 0 and key == "dpa_printed":
                        score = 0.1
                    else:
                        score = (est / div) * 10.0
                        if est >= foe.hp:
                            score += 50.0
                        score += chemistry_bonus(att, foe, move, est, div)
                    better = best_s is None or score > best_s + 1e-9 or (
                        abs(score - best_s) <= 1e-9 and move["id"] < best["id"])
                if better:
                    best = move
                    best_s = score
            return best

        winners = {k: win(k) for k in counts}
        for k, mv in winners.items():
            if mv:
                counts[k][mv["id"]] += 1
                counts[k][(att.sid, mv["id"])] += 1
        if winners["dpa_printed"] and winners["total"] and winners["dpa_printed"]["id"] != winners["total"]["id"]:
            flips[(att.sid, winners["dpa_printed"]["id"], winners["total"]["id"])] += 1
        per_species.setdefault(att.sid, Counter())
        if winners["dpa_printed"]:
            per_species[att.sid][winners["dpa_printed"]["id"]] += 1
    # Also the drained bar: selection AP 1, same scorers, printed DPA only.
    drained = Counter()
    by_bar = {}
    for bar in (2, 4, 6, 10):
        bar_counts = Counter()
        bar_species = {}
        for ka, kb in ncap.pairs(playable):
            att = m.Unit(ka, "mid", "live", ncap.CTX["lo"], ncap.CTX["hi"], 0, 0)
            foe = m.Unit(kb, "mid", "live", ncap.CTX["lo"], ncap.CTX["hi"], 1, 0)
            att.ap = bar
            best = None
            best_s = -1.0
            affordable = []
            for move in att.attacks:
                cost = m.move_cost(att, move, "current")
                if cost > att.ap:
                    continue
                affordable.append(move["id"])
                est = ai_estimate(att, foe, move)
                if move["ap"] <= 0:
                    score = 0.1
                else:
                    score = (est / move["ap"]) * 10.0
                    if est >= foe.hp:
                        score += 50.0
                    score += chemistry_bonus(att, foe, move, est, move["ap"])
                if score > best_s + 1e-9 or (abs(score - best_s) <= 1e-9 and (best is None or move["id"] < best["id"])):
                    best_s = score
                    best = move
            if best:
                bar_counts[best["id"]] += 1
                bar_species.setdefault(att.sid, Counter())[best["id"]] += 1
            else:
                bar_counts["__pass__"] += 1
        by_bar[str(bar)] = {
            "moves": {a: b for a, b in bar_counts.items() if isinstance(a, str)},
            "species": {sid: dict(c) for sid, c in bar_species.items()},
        }
        shown = ", ".join(f"{a}:{b}" for a, b in bar_counts.most_common(8) if isinstance(a, str))
        print(f"PICKBAR {bar} {shown}", flush=True)
    for ka, kb in ncap.pairs(playable):
        att = m.Unit(ka, "mid", "live", ncap.CTX["lo"], ncap.CTX["hi"], 0, 0)
        foe = m.Unit(kb, "mid", "live", ncap.CTX["lo"], ncap.CTX["hi"], 1, 0)
        att.ap = 1
        best = None
        best_s = -1.0
        for move in att.attacks:
            cost = m.move_cost(att, move, "current")
            if cost > att.ap:
                continue
            est = ai_estimate(att, foe, move)
            if move["ap"] <= 0:
                score = 0.1
            else:
                score = (est / move["ap"]) * 10.0
                if est >= foe.hp:
                    score += 50.0
                score += chemistry_bonus(att, foe, move, est, move["ap"])
            if score > best_s + 1e-9 or (abs(score - best_s) <= 1e-9 and (best is None or move["id"] < best["id"])):
                best_s = score
                best = move
        if best:
            drained[best["id"]] += 1
        else:
            drained["__pass__"] += 1
    return counts, flips, per_species, drained, by_bar


def scripted_tempo(playable, cells, lo, hi):
    """Mid 1v1. Chip is the lowest-AP damaging move. Heavy is the highest-AP other damaging move.
    Defender clicks their own chip. Package N bodies.
    """
    ncap.CTX["opt"] = "N"
    ncap.CTX["build"] = "C2"
    by_id = {k["sp"]["id"]: k for k in playable}
    rows = []
    ids = sorted(by_id)
    for sid in ids:
        kit = by_id[sid]
        damaging = [mv for mv in kit["attacks"] if mv["power"] > 0]
        if len(damaging) < 2:
            continue
        chip = min(damaging, key=lambda mv: (mv["ap"], -mv["power"], mv["id"]))
        heavy = max(damaging, key=lambda mv: (mv["ap"], mv["power"], mv["id"]))
        if chip["id"] == heavy["id"]:
            continue
        # Rival: the next id, wrapping. Stable.
        rival_id = ids[(ids.index(sid) + 1) % len(ids)]
        rival = by_id[rival_id]
        rival_dmg = [mv for mv in rival["attacks"] if mv["power"] > 0]
        if not rival_dmg:
            continue
        rival_chip = min(rival_dmg, key=lambda mv: (mv["ap"], -mv["power"], mv["id"]))

        def only(src, mv):
            nk = dict(src)
            nk["attacks"] = [dict(mv)]
            nk["passives"] = list(src["passives"])
            nk["guard"] = None
            return nk

        for plan, mv in (("chip", chip), ("heavy", heavy)):
            turn, killer, _first, _tie = m.fight(
                only(kit, mv), only(rival, rival_chip),
                "mid", "live", "signature", "current", cells, lo, hi, 1)
            who = "attacker" if killer == 0 else "defender" if killer == 1 else "none"
            rows.append({
                "attacker": sid, "plan": plan, "move": mv["id"], "ap": mv["ap"],
                "defender": rival_id, "def_move": rival_chip["id"],
                "turn": turn, "who": who,
            })
            print(
                f"TEMPO {sid} {plan} {mv['id']} ap={mv['ap']} vs {rival_id} {rival_chip['id']} "
                f"t={turn} {who}",
                flush=True,
            )
    return rows


def main():
    global CELLS
    t0 = time.time()
    playable, cells, lo, hi, _moves = prepare()
    CELLS = cells
    print(f"PREP playable={len(playable)} lo={lo} hi={hi} seed={SEED}", flush=True)

    POLICY["name"] = "greedy"
    base, base_casts = run_grid(playable, cells, lo, hi, "baseline")
    match = True
    for key, (k2, n, share) in PUBLISHED.items():
        cell = base[f"{key[0]}:{key[1]}"]
        ok = cell["by2_n"] == k2 and cell["n"] == n and abs(cell["by2"] - share) < 0.0006
        match = match and ok
        print(
            f"NCLK {key[0]} {key[1]} k2={cell['by2_n']}/{cell['n']} published={k2}/{n} "
            f"share={share} mean={cell['mean']} match={ok}",
            flush=True,
        )
    print(f"NCLK_MATCH {'yes' if match else 'NO'}", flush=True)

    counts, flips, per_species, drained, by_bar = opening_picks(playable, cells)
    for scorer, counter in counts.items():
        top = counter.most_common(12)
        shown = [(a, b) for a, b in top if isinstance(a, str)]
        print(f"PICKOPEN {scorer} " + ", ".join(f"{a}:{b}" for a, b in shown), flush=True)
    flip_top = flips.most_common(20)
    for (sid, dpa, total), n in flip_top:
        print(f"FLIP {sid} dpa={dpa} total={total} n={n}", flush=True)
    print(f"FLIP pairs={sum(flips.values())} of 272", flush=True)
    drain_top = [(a, b) for a, b in drained.most_common(12)]
    print("PICKAP1 " + ", ".join(f"{a}:{b}" for a, b in drain_top), flush=True)

    # Species that always click one move at AP 2 under printed DPA, across 16 foes.
    always = []
    for sid, counter in sorted(per_species.items()):
        total_n = sum(counter.values())
        top_id, top_n = counter.most_common(1)[0]
        if top_n == total_n:
            always.append((sid, top_id, top_n))
            print(f"ALWAYS {sid} {top_id} {top_n}/{total_n}", flush=True)
        else:
            parts = ", ".join(f"{a}:{b}" for a, b in counter.most_common())
            print(f"MIX {sid} {parts}", flush=True)

    tempo = scripted_tempo(playable, cells, lo, hi)

    # Arms.
    arms = {}
    POLICY["name"] = "dpa_printed"
    dpa_grid, dpa_casts = run_grid(playable, cells, lo, hi, "dpa_printed")
    arms["dpa_printed"] = gate(dpa_grid, base)

    POLICY["name"] = "dpa_effective"
    eff_grid, eff_casts = run_grid(playable, cells, lo, hi, "dpa_effective")
    arms["dpa_effective"] = gate(eff_grid, base)

    POLICY["name"] = "greedy"
    lean = with_ap(playable, {"lean_hit": 2})
    lean_grid, _ = run_grid(lean, cells, lo, hi, "lean_hit_ap2_greedy")
    arms["lean_hit_ap2_greedy"] = gate(lean_grid, base)

    POLICY["name"] = "dpa_printed"
    lean_dpa, _ = run_grid(lean, cells, lo, hi, "lean_hit_ap2_dpa")
    arms["lean_hit_ap2_dpa"] = gate(lean_dpa, base)

    POLICY["name"] = "greedy"
    gap, gap_species = with_gap_spark(playable)
    print(f"GAP species={','.join(gap_species)} n={len(gap_species)}", flush=True)
    gap_grid, gap_casts = run_grid(gap, cells, lo, hi, "gap_spark_p16")
    arms["gap_spark_p16"] = gate(gap_grid, base)

    # Jitter the two move-shaped arms on 1v1 mid, four seeds. The unjittered clock is the gate.
    jitter = {}
    for label, kits, policy in (
        ("lean_hit_ap2_dpa", lean, "dpa_printed"),
        ("gap_spark_p16", gap, "greedy"),
        ("baseline", playable, "greedy"),
    ):
        POLICY["name"] = policy
        rows = []
        base_mid = base["1v1:mid"]["by2_n"]
        for seed in (SEED, SEED + 1, SEED + 2, SEED + 3):
            cell = jitter_cell(kits, cells, lo, hi, "mid", 1, seed)
            over = cell["by2_n"] > base_mid
            rows.append({"seed": seed, "k2": cell["by2_n"], "mean": cell["mean"], "over_point": over})
            print(f"JITTER {label} seed={seed} k2={cell['by2_n']} mean={cell['mean']} over_point={over}", flush=True)
        jitter[label] = rows

    results = {
        "seed": SEED,
        "nclk_match": match,
        "baseline": base,
        "arms": arms,
        "flips": [
            {"species": a, "dpa": b, "total": c, "n": n}
            for (a, b, c), n in flips.most_common()
        ],
        "always": [{"species": a, "move": b, "n": c} for a, b, c in always],
        "pick_open": {
            k: {a: b for a, b in counter.items() if isinstance(a, str)}
            for k, counter in counts.items()
        },
        "pick_ap1": {a: b for a, b in drained.items() if isinstance(a, str)},
        "pick_bar": by_bar,
        "tempo": tempo,
        "gap_species": gap_species,
        "jitter": jitter,
        "seconds": round(time.time() - t0, 1),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "move_cost_curve_v5_sim.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    def arm_line(name):
        arm = arms[name]
        bits = []
        for row in arm["rows"]:
            bits.append(f"{row['fmt']} {row['band']} {row['by2_n']}/{row['n']} d={row['delta']:+d} m={row['mean_delta']:+.4f}")
        return f"fail_m6={arm['fail_m6']} shorten_mean={arm['shorten_mean']} " + "; ".join(bits)

    print(f"S01 NCLK_MATCH {'yes' if match else 'NO'} 1v1 {base['1v1:early']['by2_n']}/{base['1v1:mid']['by2_n']}/{base['1v1:late']['by2_n']} 2v2 {base['2v2:early']['by2_n']}/{base['2v2:mid']['by2_n']}/{base['2v2:late']['by2_n']}", flush=True)
    print("S02 dpa_printed " + arm_line("dpa_printed"), flush=True)
    print("S03 dpa_effective " + arm_line("dpa_effective"), flush=True)
    print("S04 lean_hit_ap2_greedy " + arm_line("lean_hit_ap2_greedy"), flush=True)
    print("S05 lean_hit_ap2_dpa " + arm_line("lean_hit_ap2_dpa"), flush=True)
    print("S06 gap_spark_p16 " + arm_line("gap_spark_p16") + f" species={len(gap_species)}", flush=True)
    print(f"S07 opening flips={sum(flips.values())} always={len(always)} ap1_pass={drained.get('__pass__', 0)}", flush=True)
    print(f"DONE seconds={results['seconds']} nclk_match={match}", flush=True)
    if not match:
        sys.exit(2)


if __name__ == "__main__":
    main()
