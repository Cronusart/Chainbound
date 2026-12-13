#!/usr/bin/env python3
"""Held decisions sim v1 (r58): D-16, D-20, D-25 (D-26), D-32 on the current local data.

Analysis only. PROPOSAL arms. Reads the combat snapshot (CB_SNAP). Writes JSON to OUT_DIR.
Does not touch the snapshot, the git repo, or any gameplay file.

Engine: the r50 held-items clock (held_items_d20_d25_d32_sim.py), which wraps the
SR-WP8 drain-guard clock (drain_guard_zero_ap_sim.py) and the package-N HP model
(hp_no_caps_sim.py). Those files are imported unchanged from Docs/Combat/Design.
This file adds:
  * D-16 partner-borrow timings on the same clock (a, b, c, r, r_cast, each with a repay offset),
  * per-species outcomes, so win rate by type can be read per arm,
  * an AP-drain lens (the SR-WP8 drain kit: Fee Collector on Deghoul and Balloom,
    Automated Pressure and Packet Skim on Kitsauto),
  * a "current" package: the live tree as it is (learn pools only, no WP8 kit),
    next to the "decided" package (WP8 kit as decided, not yet in the tree).

Run: CB_SNAP=<snapshot root> OUT_DIR=<dir> python3 held_decisions_sim_v1_sim.py
"""
from __future__ import annotations

import json
import os
import statistics
import sys
import time
from collections import Counter, defaultdict

SNAP = os.environ.get("CB_SNAP", "/workspace/balance/r58/snap")
os.environ["CB_SNAP"] = SNAP
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.environ.get("OUT_DIR", HERE)
ENGINE_DIR = os.environ.get("ENGINE_DIR", HERE)
sys.path.insert(0, ENGINE_DIR)
os.environ.setdefault("HELD_ART", OUT_DIR)

import held_items_d20_d25_d32_sim as h  # noqa: E402
import drain_guard_zero_ap_sim as dg  # noqa: E402
import hp_no_caps_sim as hp  # noqa: E402
import passives_statuses_v4_sim as m  # noqa: E402

GATED = h.GATED
BANDS = h.BANDS
FMTS = h.FMTS
MEAN_CUT = h.MEAN_CUT
TYPE_NAME = {v: k for k, v in m.TYPE_ID.items()}

B16 = {"variant": None}
STATS = Counter()

ARMS = [
    {"id": "off", "family": "off"},
    # D-16 partner borrow. Max 1 AP per turn, the partner must have unspent AP.
    {"id": "b16_a", "family": "d16", "b16": "a"},
    {"id": "b16_a_repay", "family": "d16", "b16": "a", "b16_repay": 1},
    {"id": "b16_b", "family": "d16", "b16": "b"},
    {"id": "b16_c", "family": "d16", "b16": "c"},
    {"id": "b16_r", "family": "d16", "b16": "r"},
    {"id": "b16_rcast", "family": "d16", "b16": "rcast"},
    # Offsets: the borrower's next regen is cut by 1 (the borrow is repaid out of next turn).
    {"id": "b16_b_repay", "family": "d16", "b16": "b", "b16_repay": 1},
    {"id": "b16_c_repay", "family": "d16", "b16": "c", "b16_repay": 1},
    {"id": "b16_rcast_repay", "family": "d16", "b16": "rcast", "b16_repay": 1},
    {"id": "b16_b_repay2", "family": "d16", "b16": "b", "b16_repay": 2},
    {"id": "b16_rcast_repay2", "family": "d16", "b16": "rcast", "b16_repay": 2},
    # Once per battle per team.
    {"id": "b16_b_once", "family": "d16", "b16": "b", "b16_once": True},
    {"id": "b16_rcast_once", "family": "d16", "b16": "rcast", "b16_once": True},
    {"id": "b16_b_once_repay", "family": "d16", "b16": "b", "b16_once": True, "b16_repay": 1},
] + [a for a in h.ARMS if a["id"] != "off"]

D16_IDS = ["b16_r", "b16_rcast", "b16_rcast_repay", "b16_rcast_repay2", "b16_rcast_once", "b16_c", "b16_c_repay", "b16_b", "b16_b_repay", "b16_b_repay2", "b16_b_once", "b16_b_once_repay", "b16_a", "b16_a_repay"]
D20_IDS = list(h.D20_IDS)
D25_IDS = list(h.D25_IDS)
D32_IDS = [a["id"] for a in h.ARMS if a.get("family") == "d32"]


def set_arm(spec):
    h.set_arm(spec)
    B16["variant"] = spec.get("b16")
    B16["repay"] = spec.get("b16_repay", 0)
    B16["once"] = spec.get("b16_once", False)


# --------------------------------------------------------------------------- D-16

def _score(u, foes, act, cells):
    if act.get("kind") not in ("move", "zero"):
        return 0.0
    mv = act.get("move")
    if mv is None:
        return 0.0
    if mv.get("pct"):
        return dg.pct_score(u, foes, mv)
    if (mv.get("power") or 0) <= 0:
        return 0.0
    s, _ = m.preview(u, foes, mv, cells, "current", False)
    return s


def _pick_budget(u, foes, allies, cells, turn, budget):
    saved = u.ap
    u.ap = max(0, budget)
    try:
        act = dict(h.pick(u, foes, allies, cells, turn))
    finally:
        u.ap = saved
    act["_cost"] = h._selected_cost(u, act)
    return act


def _cost_of(u, act):
    return h._selected_cost(u, act)


def _foe_has_drain(foes):
    for f in foes:
        if f.fee or f.pressure:
            return True
        if any(k in (f.utils or {}) for k in ("transaction_tax", "memory_leak", "packet_skim", "ember_wall")):
            return True
    return False


def plan_borrow(team, foes, picks, cells, turn):
    """team: two living units. picks: {id(u): act}. Mutates picks and AP per variant."""
    var = B16["variant"]
    if var is None or len(team) < 2:
        return
    if B16.get("once") and any(getattr(x, "borrow_spent", False) for x in team):
        return
    base = sum(_score(u, foes, picks[id(u)], cells) for u in team)
    best = None
    for bi in (0, 1):
        b, lender = team[bi], team[1 - bi]
        gb, gl = picks[id(b)], picks[id(lender)]
        if lender.ap < 1:
            continue
        if gb.get("kind") in ("tax", "leak", "wall", "escrow", "keepalive"):
            continue
        if var in ("a", "c"):
            cap = b.ap + 1
        elif var in ("r", "rcast"):
            extra = getattr(b, "drain_taken", 0)
            if extra <= 0:
                continue
            cap = min(b.ap + 1, b.ap + extra)
        else:
            continue
        others = [x for x in team if x is not b]
        b_act = _pick_budget(b, foes, others, cells, turn, cap)
        if b_act.get("kind") != "move" or b_act["_cost"] != b.ap + 1:
            continue
        l_act = _pick_budget(lender, foes, [b], cells, turn, lender.ap - 1)
        score = _score(b, foes, b_act, cells) + _score(lender, foes, l_act, cells)
        if score > base + 1e-9 and (best is None or score > best[0]):
            down = l_act["_cost"] < gl.get("_cost", 0) or (l_act.get("kind") == "pass" and gl.get("kind") != "pass")
            best = (score, b, lender, b_act, l_act, down)
    if best is not None:
        _s, b, lender, b_act, l_act, down = best
        b_act["_ap"] = b.ap + 1
        l_act["_ap"] = lender.ap - 1
        picks[id(b)] = b_act
        picks[id(lender)] = l_act
        STATS["b16_plans"] += 1
        if down:
            STATS["b16_lender_downgrade"] += 1
        if var == "c":
            b.lock_in = 1
            lender.lock_out = 1
            STATS["b16_lock_tempo"] += 1
        else:
            lender.ap -= 1
            b.ap += 1
            b.borrowed = 1
            lender.lent = 1
            b.borrow_spent = True
            lender.borrow_spent = True
            STATS["b16_borrows"] += 1
            STATS["b16_borrow_sel"] += 1
            if B16.get("repay"):
                b.regen_pen = getattr(b, "regen_pen", 0) + B16["repay"]
                STATS["b16_repay"] += 1
        return
    # (c) insurance lock: only when a foe holds a drain tool and the borrower spends its whole bar.
    if var == "c" and _foe_has_drain(foes):
        for bi in (0, 1):
            b, lender = team[bi], team[1 - bi]
            gb, gl = picks[id(b)], picks[id(lender)]
            if gb.get("kind") != "move" or gb.get("_cost", 0) != b.ap or lender.ap < 1:
                continue
            if gl.get("kind") in ("tax", "leak", "wall", "escrow", "keepalive"):
                continue
            if lender.ap - gl.get("_cost", 0) >= 1:
                b.lock_in = 1
                lender.lock_out = 1
                STATS["b16_lock_insure"] += 1
                return


def cast_shortfall(u, act, ally, planned_cost_of):
    """Called right before execute. Returns True if a borrow was made."""
    var = B16["variant"]
    if var is None or ally is None or not ally.alive:
        return False
    if getattr(u, "borrowed", 0) or getattr(ally, "lent", 0):
        return False
    if B16.get("once") and (getattr(u, "borrow_spent", False) or getattr(ally, "borrow_spent", False)):
        return False
    cost = _cost_of(u, act)
    if u.ap >= cost or cost - u.ap != 1 or ally.ap < 1:
        return False
    need = 0 if getattr(ally, "acted", False) else planned_cost_of(ally)
    if var == "b":
        pass
    elif var == "c":
        if not getattr(u, "lock_in", 0) or not getattr(ally, "lock_out", 0):
            return False
        if ally.ap - 1 < need:
            return False
    elif var == "rcast":
        if getattr(u, "drain_taken", 0) < 1 or cost > u.ap + u.drain_taken:
            return False
        if ally.ap - 1 < need:
            return False
    else:
        return False
    ally.ap -= 1
    u.ap += 1
    u.borrowed = 1
    ally.lent = 1
    ally.lent_short = ally.ap < need
    STATS["b16_borrows"] += 1
    STATS["b16_borrow_cast"] += 1
    u.borrow_spent = True
    ally.borrow_spent = True
    if B16.get("repay"):
        u.regen_pen = getattr(u, "regen_pen", 0) + B16["repay"]
        STATS["b16_repay"] += 1
    return True


# --------------------------------------------------------------------------- fight

def fight(kit_a, kit_b, cells, partner_a=None, partner_b=None, copies=2):
    if copies == 1:
        a = dg.prepare_units(kit_a, 0, 1)
        b = dg.prepare_units(kit_b, 1, 1)
    else:
        a = h._side(kit_a, partner_a, 0)
        b = h._side(kit_b, partner_b, 1)
    for turn in range(1, m.TURN_CAP + 1):
        h.CURRENT_TURN = turn
        for u in a + b:
            u.oc_drained = False
            u.reselect = False
            u._pumped_ally = False
            u._oc_stamp = None
            u.borrowed = 0
            u.lent = 0
            u.lent_short = False
            u.lock_in = 0
            u.lock_out = 0
            u.acted = False
        h._apply_pen(a + b)
        dg.turn_start(a, b, STATS, turn)
        h._restore_pen(a + b)
        picks = {}
        for u in dg.living(a) + dg.living(b):
            foes = b if u.team == 0 else a
            allies = [x for x in (a if u.team == 0 else b) if x is not u]
            act = dict(h.pick(u, [f for f in foes if f.alive], allies, cells, turn))
            act["_cost"] = h._selected_cost(u, act)
            act["_ap"] = u.ap
            picks[id(u)] = act
        if B16["variant"] is not None:
            for team, foes in ((a, b), (b, a)):
                live = dg.living(team)
                if len(live) == 2:
                    plan_borrow(live, [f for f in foes if f.alive], picks, cells, turn)
        planned = [(u, picks[id(u)]) for u in dg.living(a) + dg.living(b)]
        planned.sort(key=lambda row: (0 if row[1].get("prior") else 1, -row[0].speed(), row[0].team, row[0].slot))
        cost_of = {id(u): act.get("_cost", 0) for u, act in planned}
        acted = set()
        i = 0
        while i < len(planned):
            u, act = planned[i]
            if not u.alive:
                i += 1
                continue
            foes = b if u.team == 0 else a
            allies = [x for x in (a if u.team == 0 else b) if x is not u and x.alive]
            if not dg.living(foes) and act["kind"] not in ("pass", "keepalive", "escrow", "zero"):
                i += 1
                continue
            if act["kind"] == "move" and int((act.get("move") or {}).get("ap") or 0) >= 3:
                if getattr(u, "gift_turn", 0) and u.gift_turn < turn:
                    STATS["follow_heavy"] += 1
                    u.gift_turn = 0
            if act["kind"] in ("move", "tax", "leak", "wall", "escrow", "keepalive") and allies:
                cast_shortfall(u, act, allies[0], lambda x: cost_of.get(id(x), 0))
            fizz_before = STATS["fizzle"]
            mv = act.get("move")
            if act["kind"] == "move" and mv is not None and allies:
                foe = min(dg.living(foes), key=lambda f: (f.hp, f.slot))
                atk_type = mv["type"] or u.etype
                rel, cell = m.relation(cells, atk_type, foe.etype)
                sig = m.SIGNATURE.get(atk_type)
                u._pumped_ally = bool(rel == "adv" and cell != 118 and sig and sig[0] == "Pumped" and sig[1] == "ally")
            dg.execute(u, act, foes, allies, cells, STATS, turn)
            if STATS["fizzle"] > fizz_before:
                if u.ap < act.get("_cost", 0):
                    STATS["m1b"] += 1
                    if getattr(u, "oc_drained", False):
                        STATS["oc_fizzle"] += 1
                    if getattr(u, "lent", 0):
                        STATS["b16_lender_fizzle"] += 1
                    if getattr(u, "borrowed", 0):
                        STATS["b16_borrower_fizzle"] += 1
                else:
                    STATS["m1_tax"] += 1
            else:
                if act["kind"] == "move":
                    h._gift(u, act.get("move"), allies[0] if allies else None, acted, turn)
                    if getattr(u, "borrowed", 0):
                        STATS["b16_borrow_used"] += 1
            u.acted = True
            acted.add(id(u))
            if h.HOOKS.get("d20_reselect"):
                for j in range(i + 1, len(planned)):
                    ally, _old = planned[j]
                    if not getattr(ally, "reselect", False) or not ally.alive:
                        continue
                    ally.reselect = False
                    af = b if ally.team == 0 else a
                    aa = [x for x in (a if ally.team == 0 else b) if x is not ally]
                    new_act = dict(h.pick(ally, [f for f in af if f.alive], aa, cells, turn))
                    new_act["_cost"] = h._selected_cost(ally, new_act)
                    new_act["_ap"] = ally.ap
                    planned[j] = (ally, new_act)
                    cost_of[id(ally)] = new_act["_cost"]
                    STATS["reselects"] += 1
            if dg.wiped(a) or dg.wiped(b):
                killer = 0 if dg.wiped(b) and not dg.wiped(a) else 1 if dg.wiped(a) and not dg.wiped(b) else u.team
                return turn, killer
            i += 1
        dg.end_turn(a, b, STATS, turn)
        if dg.wiped(a) or dg.wiped(b):
            killer = 0 if dg.wiped(b) and not dg.wiped(a) else 1 if dg.wiped(a) and not dg.wiped(b) else None
            return turn, killer
    return m.TURN_CAP + 1, None


def summarize(turns):
    n = len(turns)
    k2 = sum(1 for t in turns if t <= 2)
    past = sum(1 for t in turns if t > 7)
    med = statistics.median(turns) if turns else None
    return {"n": n, "k2": k2, "by2": k2 / n if n else 0.0, "mean": sum(turns) / n if n else 0.0,
            "median": med, "past7": past / n if n else 0.0,
            "stall": bool(med is not None and (med > 7 or (past / n) >= 0.08))}


def run_grid(kits_by_id, cells, layout, drain_ids):
    global STATS
    STATS = Counter()
    h.CURRENT_STATS = STATS
    out = {}
    wins = defaultdict(lambda: [0, 0])  # (fmt|band|species) -> [wins, fights]
    for band in BANDS:
        hp.CTX["build"] = dg.BAND_BUILD[band]
        for fmt in FMTS:
            rows = []
            m1b0 = STATS["m1b"]
            dr0 = STATS["drained_ap"]
            for ka, kb in hp.pairs(list(kits_by_id.values())):
                a = kits_by_id[ka["sp"]["id"]]
                b = kits_by_id[kb["sp"]["id"]]
                copies = 1 if fmt == "1v1" else 2
                if layout == "cross" and copies == 2:
                    turn, killer = fight(a, b, cells, partner_a=b, partner_b=a, copies=2)
                else:
                    turn, killer = fight(a, b, cells, copies=copies)
                rows.append(turn)
                if layout == "copy":
                    sa, sb = a["sp"]["id"], b["sp"]["id"]
                    for sid, side in ((sa, 0), (sb, 1)):
                        rec = wins[f"{fmt}|{band}|{sid}"]
                        rec[1] += 1
                        if killer == side:
                            rec[0] += 1
            cell = summarize(rows)
            cell["m1b"] = STATS["m1b"] - m1b0
            cell["drained_ap"] = STATS["drained_ap"] - dr0
            out[(fmt, band)] = cell
    stats = {k: int(v) for k, v in STATS.items()}
    return out, stats, {k: list(v) for k, v in wins.items()}


def type_rates(wins, types, cells_keys):
    agg = defaultdict(lambda: [0, 0])
    for key, (w, n) in wins.items():
        fmt, band, sid = key.split("|")
        if (fmt, band) not in cells_keys:
            continue
        t = types[sid]
        agg[t][0] += w
        agg[t][1] += n
    return {t: (w / n if n else 0.0) for t, (w, n) in agg.items()}


def drain_rate(wins, drain_ids, cells_keys):
    w = n = 0
    for key, (ww, nn) in wins.items():
        fmt, band, sid = key.split("|")
        if (fmt, band) in cells_keys and sid in drain_ids:
            w += ww
            n += nn
    return w / n if n else 0.0


def main():
    t0 = time.time()
    world = dg.prepare_world()
    playable = world["playable"]
    cells = world["cells"]
    audit = h.audit_snapshot()
    shell_ids = set(audit["shell_species"])
    h.HOOKS["shell_ids"] = shell_ids
    print("N clock", flush=True)
    nclock = dg.n_clock(playable, cells)
    h.install_patches()
    types = {k["sp"]["id"]: TYPE_NAME.get(k["sp"]["type"], str(k["sp"]["type"])) for k in playable}

    def kit_ids(kit):
        ids = set(kit["passives"]) | {x["id"] for x in kit["attacks"]} | set(kit["utils"]) | {z["id"] for z in kit["zeros"]}
        return ids

    packages = {"current": "baseline", "decided": "decided", "drain": "denial", "drain_counter": "denial_counter"}
    results = {"nclock": {f"{k[0]}|{k[1]}": v for k, v in nclock.items()}, "grids": {}, "types": types,
               "drain_holders": {}, "kits": {}}
    plan = []
    for pkg in ("current", "decided"):
        for arm in ARMS:
            fam = arm["family"]
            combos = [("greedy", "copy"), ("bank", "copy"), ("greedy", "cross"), ("bank", "cross")]
            if fam == "d32":
                combos = [("greedy", "copy"), ("bank", "copy")]
            for pol, lay in combos:
                plan.append((pkg, arm, pol, lay))
    for pkg in ("drain", "drain_counter"):
        for arm in ARMS:
            for pol in ("greedy", "bank"):
                plan.append((pkg, arm, pol, "copy"))
    for pkg in packages:
        kits = h.prepare_kits(playable, packages[pkg], None)
        results["drain_holders"][pkg] = sorted(sid for sid, k in kits.items() if kit_ids(k) & dg.DRAIN_IDS)
        results["kits"][pkg] = {sid: sorted(kit_ids(k)) for sid, k in kits.items()}
    for pkg, arm, pol, lay in plan:
        spec = dict(arm)
        spec["policy"] = pol
        set_arm(spec)
        kits = h.prepare_kits(playable, packages[pkg], spec.get("hammer_ap"))
        grid, stats, wins = run_grid(kits, cells, lay, set(results["drain_holders"][pkg]))
        key = f"{pkg}|{pol}|{lay}|{arm['id']}"
        results["grids"][key] = {"grid": {f"{a}|{b}": c for (a, b), c in grid.items()}, "stats": stats, "wins": wins}
        g = grid
        print(f"{key} " + " ".join(f"{f}{b[0]}:k2={g[(f, b)]['k2']},mean={g[(f, b)]['mean']:.3f}" for f, b in GATED), flush=True)
    set_arm({"id": "off"})
    results["seconds"] = round(time.time() - t0, 1)
    results["arms"] = ARMS
    results["published"] = {f"{k[0]}|{k[1]}": v for k, v in h.PUBLISHED.items()}
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "held_decisions_sim_v1_results.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(results, f)
    print(f"WROTE {path} in {results['seconds']}s", flush=True)


if __name__ == "__main__":
    main()
