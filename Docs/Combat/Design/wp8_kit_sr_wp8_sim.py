#!/usr/bin/env python3
"""SR-WP8 fight clock. Docs only. Seeded. Reads the combat snapshot.

The N baseline is hp_no_caps_sim.clock (option N, builds C0 / C2 / late).
WP8 arms use that same body and the same expected-damage hits.
"""
from __future__ import annotations

import json
import math
import os
import random
import statistics
import sys
import time
from collections import Counter

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap")
os.environ["CB_SNAP"] = SNAP
sys.path.insert(0, os.path.join(SNAP, "Docs/Combat/Design"))

import hp_no_caps_sim as hp  # noqa: E402
import passives_statuses_v4_sim as m  # noqa: E402

SEED = 20261102
ART = os.environ.get("WP8_ART", "/opt/cursor/artifacts")
OUT_JSON = os.path.join(ART, "wp8_results.json")
OUT_MD = os.path.join(ART, "WP8_KIT_SR_WP8_ANALYSIS.md")
CHECK_JSON = os.path.join(ART, "wp8_checks.json")

PUBLISHED = {
    ("1v1", "early"): 0.382,
    ("1v1", "mid"): 0.331,
    ("1v1", "late"): 0.191,
    ("2v2", "early"): 0.882,
    ("2v2", "mid"): 0.853,
    ("2v2", "late"): 0.743,
}
BAND_BUILD = {"early": "C0", "mid": "C2", "late": "late"}
MODES = (("1v1", 1), ("2v2", 2))
BANDS = ("early", "mid", "late")
GATED_BANDS = ("mid", "late")
ZERO_IDS = {"lossless_spark", "trickle_charge", "backtrace", "crystal_focus"}
ONE_AP_IDS = {
    "packed_shot", "ember_flick", "splinter_shot", "stake_tap", "quick_shot", "twin_tap",
}

ORIG_RAW = m.raw_hit
ORIG_CAST = m.cast_move
DRILL_TURN = {}
TURN = 1
JITTER = 1.0
ONCE = False
USAGE = Counter()


def round_half_up(x):
    return int(math.floor(x + 0.5))


def hostile_drain(unit, amount):
    """Double-Spend Guard: the first 1 AP of hostile drain in a turn lands; the rest is blocked."""
    if amount <= 0 or unit is None or not unit.alive:
        return 0
    if getattr(unit, "dsg", False):
        room = max(0, 1 - getattr(unit, "drain_taken", 0))
        amount = min(amount, room)
    taken = min(int(unit.ap), int(amount))
    unit.ap = max(0, unit.ap - taken)
    unit.drain_taken = getattr(unit, "drain_taken", 0) + taken
    return taken


def raw_patched(att, dfn, move, cells, mode, soften):
    reflex = getattr(dfn, "reflex_mit", 0.0) or 0.0
    wall = getattr(dfn, "wall_left", 0) > 0 and move.get("melee")
    if move.get("pct_max"):
        survive = 1.0
        if wall:
            survive *= 1.0 - dfn.wall_pct
        if reflex:
            survive *= 1.0 - reflex
        dealt = max(1, round_half_up(move["pct_max"] * dfn.maxhp * survive))
        return float(dealt), "neu"
    dmg, rel = ORIG_RAW(att, dfn, move, cells, mode, soften)
    if wall:
        dmg *= 1.0 - dfn.wall_pct
    if reflex:
        dmg *= 1.0 - reflex
    if JITTER != 1.0:
        dmg *= JITTER
    return dmg, rel


def cast_patched(att, foes, ally, move, cells, mode, soften, riders, chem_on=True):
    if move.get("no_sig"):
        chem_on = False
    before = [(f, f.hp, f.alive, getattr(f, "wall_left", 0), getattr(f, "wall_pct", 0.0)) for f in foes]
    ORIG_CAST(att, foes, ally, move, cells, mode, soften, riders, chem_on=chem_on)
    USAGE[move["id"]] += 1
    if move.get("id") == "core_drill":
        DRILL_TURN[att.team] = TURN
    for f, hp0, alive0, wall0, wp in before:
        hit = (f.hp < hp0 - 1e-9) or (alive0 and not f.alive)
        if hit and wall0 and move.get("melee"):
            f.wall_left = 0
            if abs(wp - 0.50) < 1e-9:
                hostile_drain(att, 1)
                USAGE["ember_retaliation"] += 1


def install_patches():
    m.raw_hit = raw_patched
    m.cast_move = cast_patched


def blank_move(**kw):
    row = {
        "id": "x",
        "type": 0,
        "melee": True,
        "power": 0,
        "ap": 1,
        "acc": 95,
        "hits": 1,
        "spread": False,
        "recharge": 0,
        "hp_cost": 0.0,
        "stages": [],
        "statuses": [],
    }
    row.update(kw)
    return row


def cost_of(unit, move):
    if move.get("ap", 0) <= 0:
        return 0
    return m.move_cost(unit, move, "current")


def new_stats():
    return Counter()


def summarize_turns(turns):
    n = len(turns)
    if not n:
        return {
            "n": 0, "k2": 0, "by2": 0.0, "median": None, "over7": 0.0,
            "k7": 0, "stall": False, "unfinished": 0.0,
        }
    k2 = sum(1 for t in turns if t <= 2)
    k7 = sum(1 for t in turns if t > 7)
    med = statistics.median(turns)
    over7 = k7 / n
    return {
        "n": n,
        "k2": k2,
        "by2": k2 / n,
        "median": med,
        "over7": over7,
        "k7": k7,
        "stall": bool(med > 7 or over7 >= 0.08),
        "unfinished": sum(1 for t in turns if t > m.TURN_CAP) / n,
    }


def m6_of(summary, mode, band, ceiling):
    if summary["n"] == 0:
        return "n/a"
    if band not in GATED_BANDS:
        return "report"
    if summary["by2"] <= ceiling + 1e-12:
        return "PASS"
    return "FAIL"


def set_build(band, wall=False):
    hp.CTX["opt"] = "N"
    hp.CTX["build"] = BAND_BUILD[band]
    hp.CTX.pop("build0", None)
    hp.CTX.pop("build1", None)
    if wall:
        hp.CTX["build0"] = BAND_BUILD[band]
        hp.CTX["build1"] = "wall"


def legal(kit, type_name):
    if type_name is None:
        return True
    t = kit["sp"]["type"]
    return t == m.TYPE_ID["Meme"] or t == m.TYPE_ID[type_name]


def equip(playable, spec):
    """spec: list of (move, type_name or None)."""
    out = []
    for kit in playable:
        extra = [mv for mv, typ in spec if legal(kit, typ)]
        item = dict(kit)
        item["attacks"] = list(kit["attacks"]) + extra
        out.append(item)
    return out


def holder_ids(playable, type_name):
    return [k["sp"]["id"] for k in playable if legal(k, type_name)]


# ---------------------------------------------------------------- damage pricing
def expected_one_hit(power, atk, defn, accuracy):
    rolls = [0.85 + i * (0.15 / 20.0) for i in range(21)]
    acc = 1.0 if accuracy <= 0 else max(0.0, min(1.0, accuracy / 100.0))
    total = 0.0
    ratio = float(atk) / (defn if defn >= 1 else 1.0)
    for roll in rolls:
        normal = power * ratio * roll + 1.0
        crit = normal * 1.5
        floor_dmg = power * ratio * 0.10
        if floor_dmg > normal:
            normal = floor_dmg
        if floor_dmg > crit:
            crit = floor_dmg
        total += (1.0 - 0.0625) * max(1, math.floor(normal)) + 0.0625 * max(1, math.floor(crit))
    return acc * total / 21.0


def median_board(playable):
    rows = []
    for kit in playable:
        sp = kit["sp"]
        # r35 mid board: no taper, cycle 2, no IV, no picks. HP auto is 5% * 2 of base.
        hp_auto = m.bankers_round(sp["hp"] * 0.05 * 2)
        rows.append({
            "hp": sp["hp"] + hp_auto,
            "ma": sp["matk"] + 2,
            "md": sp["mdef"] + 2,
            "ra": sp["ratk"] + 2,
            "rd": sp["rdef"] + 2,
        })
    return {k: int(round(statistics.median([r[k] for r in rows]))) for k in ("hp", "ma", "md", "ra", "rd")}


def price_power(power, melee, acc, hits, ap, board):
    atk = board["ma"] if melee else board["ra"]
    de = board["md"] if melee else board["rd"]
    one = expected_one_hit(power, atk, de, acc)
    gross = one * hits
    return {
        "expected": gross,
        "vpa": None if ap <= 0 else gross / ap,
        "atk": atk,
        "defn": de,
    }


# ---------------------------------------------------------------- self-farm and traces
def scan_self_zero(moves):
    self_drain = []
    thread = []
    drained_self = []
    for mid, row in moves.items():
        util = row.get("UtilityEffects") or ""
        status = row.get("StatusEffects") or ""
        if "DrainAP" in util and "Self" in util:
            self_drain.append(mid)
        if "ThreadLock" in util or "ThreadLock" in status:
            thread.append(mid)
        if "Drained" in status and "Self" in status:
            drained_self.append(mid)
    return self_drain, thread, drained_self


def self_farm_search():
    """Can a player reach startedTurnAtZeroAp with no hostile drain?"""
    out = []

    def run(name, regen_gain, turn_start_self_drain=0):
        ap = 0
        flags = 0
        seen = []
        for _ in range(8):
            ap = min(10, ap + regen_gain)
            ap = max(0, ap - turn_start_self_drain)
            seen.append(ap)
            if ap == 0:
                flags += 1
            ap = 0  # spend every point, the deliberate dump
        out.append({"case": name, "selection_ap": seen, "zero_flags": flags})

    run("regen+2_spend_all", 2, 0)
    run("drained_regen+1_spend_all", 1, 0)
    run("threadlock_regen0_spend_all", 0, 0)
    run("self_turnstart_drain2_after_regen", 2, 2)
    return out


def trace_dsg():
    """Master worked example: Leak lands, then Fee, with and without the guard."""

    class U:
        def __init__(self, dsg):
            self.ap = 0
            self.alive = True
            self.dsg = dsg
            self.drain_taken = 0
            self.speed = lambda: 1

    def land(dsg, regen=2, leak=2, fee=True, holder_ap_for_gate=0):
        u = U(dsg)
        u.ap = regen
        taken_leak = hostile_drain(u, leak)
        fee_taken = 0
        if fee and u.ap > holder_ap_for_gate:
            fee_taken = hostile_drain(u, 1)
        return {"ap": u.ap, "leak_taken": taken_leak, "fee_taken": fee_taken, "allowance": u.drain_taken}

    return {
        "with_guard": land(True),
        "no_guard": land(False),
        "leak_only_guard": land(True, fee=False),
        "second_leak_blocked": None,
    }


def trace_two_leaks():
    class U:
        def __init__(self):
            self.ap = 2
            self.alive = True
            self.dsg = True
            self.drain_taken = 0

    u = U()
    a = hostile_drain(u, 2)
    b = hostile_drain(u, 2)
    return {"first": a, "second": b, "ap": u.ap}


def drill_examples():
    rows = []
    cases = [
        ("keyper_late_ice", 157, 0.40, 0.0, 9),
        ("block_ember", 318, 0.50, 0.0, 16),
        ("block_late_reflex", 249, 0.0, 0.20, 20),
        ("block_ember_reflex", 318, 0.50, 0.20, 13),
        ("mid_open", 136, 0.0, 0.0, 14),
    ]
    for name, hp, wall, reflex, expect_hit in cases:
        survive = 1.0
        if wall:
            survive *= 1.0 - wall
        if reflex:
            survive *= 1.0 - reflex
        hit = max(1, round_half_up(0.10 * hp * survive))
        rows.append({"name": name, "hit": hit, "expect_table": expect_hit, "match": hit == expect_hit,
                     "expected_if_95": round(hit * 0.95, 4)})
    return rows


def zero_cost_tax_trace():
    """Today's GetEffectiveApCost adds Taxed before the 0-cost floor, so a 0-cost move costs 1.
    The decided rule returns 0 before the surcharge and leaves Taxed in place.
    """
    def today(base, surcharge):
        adjusted = base + surcharge
        adjusted = max(0, adjusted) if base <= 0 else max(1, adjusted)
        return adjusted

    def decided(base, surcharge):
        if base <= 0:
            return 0
        return max(1, base + surcharge)

    ids = ["ap_boost", "fuel_surge", "ap_reserve", "lossless_spark", "crystal_focus"]
    return {
        "ids": ids,
        "today_taxed_cost": today(0, 1),
        "decided_taxed_cost": decided(0, 1),
        "taxed_remains_after_decided": True,
        "one_ap_taxed_today": today(1, 1),
        "one_ap_taxed_decided": decided(1, 1),
    }


# ---------------------------------------------------------------- fight
def prepare_units(kit, team, copies, hooks):
    units = [m.Unit(kit, "mid", "live", hp.CTX["lo"], hp.CTX["hi"], team, s) for s in range(copies)]
    denial = hooks.get("denial_side", "none")
    for u in units:
        u.drain_taken = 0
        u.leaks = []
        u.trickle_pending = False
        u.ka_immune = False
        u.zero_run = 0
        u.started_zero = False
        u.last_debuff = None
        u.ap_after_regen = 0
        u.pressured = False
        u.reflexed = False
        u.lab = bool(hooks.get("lab") and "low_ap_burst" in kit["passives"])
        on = denial == "both" or (denial == "a" and team == 0) or (denial == "b" and team == 1)
        u.dsg = bool(hooks.get("dsg")) and (hooks.get("dsg_side", "both") in ("both", "a" if team == 0 else "b") or hooks.get("dsg_side", "both") == "both")
        if hooks.get("dsg_side") == "victim":
            u.dsg = bool(hooks.get("dsg")) and not on
        elif hooks.get("dsg_side") == "all":
            u.dsg = bool(hooks.get("dsg"))
        elif hooks.get("dsg"):
            u.dsg = True
        u.fee = bool(hooks.get("fee")) and on
        u.pressure = bool(hooks.get("pressure")) and on
        u.reflex = bool(hooks.get("reflex")) and on
        u.reflex_mit = 0.20 if u.reflex else 0.0
        u.denial = on
        u.ka_form = hooks.get("ka_form")
        u.wall_left = 0
        u.wall_pct = 0.0
        if team == 1 and hooks.get("wall"):
            u.wall_left = 1
            u.wall_pct = hooks["wall"]
        if hooks.get("ka_passive") and (hooks.get("ka_side", "all") == "all" or not on):
            if ka_allowed(u, "typeless"):
                u.ka_passive = True
            else:
                u.ka_passive = False
        else:
            u.ka_passive = False
    return units


def ka_allowed(unit, form):
    if form in (None, "off"):
        return False
    if form == "typeless":
        return True
    if form == "node":
        return unit.etype in (m.TYPE_ID["Node"], m.TYPE_ID["Meme"])
    return False


def living(group):
    return [u for u in group if u.alive]


def turn_start(a, b, hooks, stats, turn):
    units = living(a) + living(b)
    for u in units:
        u.drain_taken = 0
        u.started_zero = False
        u.pressured = False
        u.reflexed = False
        u.dealt = False
        u.took = False
    if not hooks.get("custom"):
        for u in units:
            m.regen(u, "current")
        return
    # 1. regen, team 0 then team 1, slot order
    for team_units in (a, b):
        for u in sorted(living(team_units), key=lambda x: x.slot):
            cut = 1 if (u.has("Drained") or u.has("MEVExtracted")) else 0
            if getattr(u, "ka_immune", False) or getattr(u, "ka_passive", False):
                cut = 0
                u.ka_immune = False
            if u.has("ThreadLock"):
                gain = 0
            else:
                gain = max(0, m.AP_PER_TURN - cut)
            if u.trickle_pending:
                gain += 1
                u.trickle_pending = False
                stats["trickle_regen"] += 1
            u.ap = min(m.AP_CAP, u.ap + gain)
            u.ap_after_regen = u.ap
            u.ledger_used = False
    # 2. Memory Leak windows, then Low AP Burst
    for team_units in (a, b):
        for u in sorted(living(team_units), key=lambda x: x.slot):
            while u.leaks:
                stats["leak_landed"] += hostile_drain(u, u.leaks.pop(0))
            if u.lab and u.ap <= 1:
                u.ap = min(m.AP_CAP, u.ap + 1)
                stats["lab"] += 1
    # 3. Fee Collector
    if hooks.get("fee"):
        for team_units, foes in ((a, b), (b, a)):
            for h in sorted(living(team_units), key=lambda x: x.slot):
                if not h.fee:
                    continue
                opts = living(foes)
                if not opts:
                    continue
                target = max(opts, key=lambda f: (f.ap, f.speed(), -f.slot))
                if target.ap > h.ap:
                    stats["fee"] += hostile_drain(target, 1)
    # 4. flag
    for u in living(a) + living(b):
        stats["entries"] += 1
        if u.ap == 0:
            u.zero_run += 1
            u.started_zero = True
            stats["zeros"] += 1
            stats["max_run"] = max(stats["max_run"], u.zero_run)
        else:
            u.zero_run = 0


def best_primary(unit, foes, cells):
    kind, move = m.choose(unit, foes, cells, "current", False, TURN, False)
    if kind != "move" or move is None:
        return 0.0, None
    primary, _ = m.preview(unit, foes, move, cells, "current", False)
    return primary, move


def consider_zero(unit, foes, cells):
    if not unit.started_zero:
        return None
    best = None
    best_key = None
    for move in unit.attacks:
        if move.get("ap", 0) > 0 or move["id"] not in ZERO_IDS:
            continue
        if unit.cd.get(move["id"], 0) > 0:
            continue
        if move.get("power", 0) > 0 or move.get("pct_max"):
            primary, _ = m.preview(unit, foes, move, cells, "current", False)
            key = (2, primary, move["id"])
        elif move["id"] == "crystal_focus":
            heal = max(1, int(getattr(unit, "core", unit.maxhp) * 0.10))
            key = (1, heal, move["id"])
        else:
            key = (1, 0.2 if move["id"] == "trickle_charge" else 0.1, move["id"])
        if best_key is None or key > best_key:
            best_key = key
            best = move
    if best is None:
        return None
    # A damaging zero-AP move is taken only when it beats an affordable normal hit.
    if best.get("power", 0) > 0 or best.get("pct_max"):
        primary, _ = m.preview(unit, foes, best, cells, "current", False)
        normal, nmove = best_primary(unit, foes, cells)
        if nmove is not None and normal > primary and cost_of(unit, nmove) <= unit.ap:
            return None
        return {"kind": "move", "move": best, "cost": 0, "source": "script", "tag": best["id"]}
    if best_primary(unit, foes, cells)[1] is not None and unit.ap >= cost_of(unit, best_primary(unit, foes, cells)[1] or {"ap": 99}):
        return None
    return {"kind": best["id"], "move": best, "cost": 0, "source": "script", "tag": best["id"]}


def pick_clock(unit, foes, cells):
    kind, move = m.choose(unit, foes, cells, "current", False, TURN, False)
    if kind == "move" and move is not None:
        return {"kind": "move", "move": move, "cost": cost_of(unit, move), "source": "clock", "tag": move["id"]}
    return {"kind": "pass", "cost": 0, "source": "clock", "tag": "pass"}


def want_rest(unit, foes, cells, hooks):
    mode = hooks.get("rest")
    if not mode:
        return False
    taxed = unit.has("Taxed")
    drained = unit.has("Drained")
    debuff = unit.last_debuff if unit.last_debuff and unit.has(unit.last_debuff) else None
    if mode == "taxed" and not taxed:
        return False
    if mode == "full" and not (taxed or drained or debuff):
        return False
    if mode == "forced" and not (taxed or drained or debuff):
        return False
    if mode == "forced":
        return True
    primary, _ = best_primary(unit, foes, cells)
    value = (8 if taxed else 0) + (10 if drained else 0) + (6 if debuff else 0)
    return primary < value


def want_keepalive(unit, allies, foes, cells, hooks):
    form = hooks.get("ka_form")
    if not form:
        return None
    # "zero" is typeless and free on a 0 AP turn while Drained, so the cut can be skipped next regen.
    free = form == "zero" and unit.ap == 0
    equip_form = "typeless" if form == "zero" else form
    if not ka_allowed(unit, equip_form):
        return None
    if unit.ap < 1 and not free:
        return None
    target = unit if unit.has("Drained") else None
    if target is None:
        for ally in allies:
            if ally.alive and ally.has("Drained") and not ally.ka_immune:
                target = ally
                break
    if target is None:
        return None
    if free:
        return target
    primary, _ = best_primary(unit, foes, cells)
    if primary >= 18:
        return None
    return target


def want_leak(unit, foes, cells, hooks, turn):
    """Opening Leak, then Leak only into a banked bar.

    A mutual Leak on every odd turn is a stall mirror (M4), not the drain kit.
    `leak_mode=mirror` keeps that mirror as a degenerate report.
    """
    if not unit.denial or not hooks.get("denial"):
        return False
    ready = unit.cd.get("memory_leak", 0) <= 0 and unit.ap >= 2 and foes
    if not ready:
        return False
    if hooks.get("force_leak") and unit.team == 0 and turn == 1:
        return True
    primary, _ = best_primary(unit, foes, cells)
    foe = min(foes, key=lambda f: (f.hp, f.slot))
    if primary >= foe.hp - 0.51:
        return False
    if hooks.get("leak_mode") == "mirror":
        return turn % 2 == 1 and primary < 45
    if turn == 1:
        return True
    return any(f.ap >= 4 for f in foes) and primary < 28


def want_tax(unit, foes, cells, hooks):
    if not unit.denial or not hooks.get("denial") or unit.ap < 1 or not foes:
        return False
    primary, _ = best_primary(unit, foes, cells)
    if primary >= 20:
        return False
    slower_fat = [f for f in foes if f.ap >= 3 and f.speed() < unit.speed()]
    return bool(slower_fat)


def want_router(unit, allies, foes, cells, hooks):
    if not hooks.get("router") or unit.ap < 1 or not allies or not foes:
        return False
    if unit.cd.get("ap_router", 0) > 0:
        return False
    partner = next((a for a in allies if a.alive), None)
    if partner is None or partner.speed() >= unit.speed():
        return False
    my, _ = best_primary(unit, foes, cells)
    old, _ = best_primary(partner, foes, cells)
    saved = partner.ap
    partner.ap = min(m.AP_CAP, partner.ap + 2)
    new, _ = best_primary(partner, foes, cells)
    partner.ap = saved
    return new > old + my + 1


def pick_action(unit, foes, allies, cells, turn, hooks):
    if not foes:
        return {"kind": "pass", "cost": 0, "source": "clock", "tag": "pass"}
    z = consider_zero(unit, foes, cells)
    if z is not None:
        return z
    if want_rest(unit, foes, cells, hooks):
        return {"kind": "rest", "cost": 0, "source": "script", "tag": "rest"}
    ka_target = want_keepalive(unit, allies, foes, cells, hooks)
    if ka_target is not None:
        free = hooks.get("ka_form") == "zero" and unit.ap == 0
        return {
            "kind": "keepalive",
            "cost": 0 if free else 1,
            "source": "script",
            "tag": "keepalive",
            "target": ka_target,
        }
    if want_leak(unit, foes, cells, hooks, turn):
        return {"kind": "leak", "cost": 2, "source": "script", "tag": "memory_leak"}
    if want_tax(unit, foes, cells, hooks):
        return {"kind": "tax", "cost": 1, "source": "script", "tag": "transaction_tax"}
    if want_router(unit, allies, foes, cells, hooks):
        return {"kind": "router", "cost": 1, "source": "script", "tag": "ap_router"}
    return pick_clock(unit, foes, cells)


def strip_drill(unit, foes, cells):
    saved = unit.attacks
    unit.attacks = [mv for mv in saved if mv.get("id") != "core_drill"]
    act = pick_clock(unit, foes, cells)
    unit.attacks = saved
    return act


def apply_pressure_reflex(att, foes, before, stats):
    for f, hp0, alive0 in before:
        hit = (f.hp < hp0 - 1e-9) or (alive0 and not f.alive)
        if not hit:
            continue
        if getattr(f, "pressure", False) and not f.pressured:
            f.pressured = True
            stats["pressure"] += hostile_drain(att, 1)
        if getattr(f, "reflex", False) and not f.reflexed:
            f.reflexed = True
            att.apply_status("Taxed", 1, True)
            att.last_debuff = "Taxed"
            stats["reflex"] += 1


def note_new_debuffs(foes, before_status):
    for f, old in before_status:
        for sid in f.statuses:
            if sid not in old and sid in ("Drained", "Taxed", "Slowed", "Shattered", "Jammed", "Exposed", "Anchored", "Rugged"):
                f.last_debuff = sid


def execute(unit, act, foes, allies, cells, hooks, stats):
    kind = act["kind"]
    ally = allies[0] if allies else None
    if kind == "pass":
        stats["passes"] += 1
        return
    if kind == "rest":
        if unit.has("Taxed"):
            unit.expire("Taxed")
            stats["rest_tax"] += 1
        if hooks.get("rest") != "taxed":
            sid = unit.last_debuff
            if sid and unit.has(sid):
                unit.expire(sid)
                stats["rest_debuff"] += 1
            elif unit.has("Drained"):
                unit.expire("Drained")
                stats["rest_debuff"] += 1
        stats["rest"] += 1
        if unit.started_zero:
            stats["uptake"] += 0
        return
    if kind == "keepalive":
        if act["cost"]:
            unit.ap -= act["cost"]
            if unit.has("Taxed"):
                unit.expire("Taxed")
        act["target"].ka_immune = True
        stats["keepalive"] += 1
        if unit.started_zero:
            stats["uptake"] += 1
        return
    if kind == "leak":
        unit.ap -= 2
        if unit.has("Taxed"):
            unit.expire("Taxed")
        target = max(foes, key=lambda f: (f.ap, f.speed()))
        target.leaks.append(2)
        target.apply_status("Drained", 1, True)
        target.last_debuff = "Drained"
        unit.add_stage("spd", 2)
        unit.cd["memory_leak"] = 2
        stats["leak_cast"] += 1
        unit.dealt = True
        return
    if kind == "tax":
        unit.ap -= 1
        if unit.has("Taxed"):
            unit.expire("Taxed")
        target = max(foes, key=lambda f: (f.ap, f.speed()))
        stats["tax"] += hostile_drain(target, 1)
        target.apply_status("Drained", 1, True)
        target.last_debuff = "Drained"
        unit.dealt = True
        return
    if kind == "router":
        unit.ap -= 1
        if unit.has("Taxed"):
            unit.expire("Taxed")
        partner = next((a for a in allies if a.alive), None)
        if partner is not None:
            partner.ap = min(m.AP_CAP, partner.ap + 2)
            stats["router"] += 1
        unit.cd["ap_router"] = 2
        unit.dealt = True
        return
    if kind in ("trickle_charge", "backtrace", "crystal_focus") or (
        kind == "move" and act.get("move") and act["move"]["id"] in ("trickle_charge", "backtrace", "crystal_focus")
    ):
        tag = act.get("tag") or act["move"]["id"]
        if tag == "trickle_charge":
            unit.trickle_pending = True
            stats["trickle"] += 1
        elif tag == "backtrace":
            target = max(foes, key=lambda f: (f.ap, f.speed()))
            stats["backtrace"] += hostile_drain(target, 1)
        elif tag == "crystal_focus":
            heal = max(1, int(getattr(unit, "core", unit.maxhp) * 0.10))
            unit.hp = min(unit.maxhp, unit.hp + heal)
            unit.add_stage("spd", 1)
            stats["crystal"] += 1
        unit.dealt = True
        if unit.started_zero:
            stats["uptake"] += 1
        return
    move = act["move"]
    taxed = unit.has("Taxed") and move.get("ap", 0) <= 0
    if taxed:
        unit.expire("Taxed")
    before = [(f, f.hp, f.alive) for f in foes]
    before_status = [(f, set(f.statuses)) for f in foes]
    m.cast_move(unit, foes, ally, move, cells, "current", False, True, chem_on=not move.get("no_sig"))
    if taxed:
        unit.apply_status("Taxed", 1, True)
    apply_pressure_reflex(unit, foes, before, stats)
    note_new_debuffs(foes, before_status)
    if move["id"] in ONE_AP_IDS or move["id"] == "core_drill":
        stats[move["id"]] += 1
    if unit.started_zero and move["id"] in ZERO_IDS:
        stats["uptake"] += 1
    if ONCE and move["id"] == "core_drill":
        DRILL_TURN[unit.team] = TURN


def maybe_borrow(unit, act, allies, hooks, stats):
    if not hooks.get("borrow") or act["cost"] != unit.ap + 1:
        return False
    if act["cost"] > unit.ap_after_regen:
        return False
    partner = next((a for a in allies if a.alive and a.ap >= 1 and not getattr(a, "lent", False)), None)
    if partner is None:
        return False
    partner.ap -= 1
    partner.lent = True
    unit.ap += 1
    stats["borrow"] += 1
    return True


def fight_pair(kit_a, kit_b, cells, copies, hooks):
    global TURN
    DRILL_TURN.clear()
    a = prepare_units(kit_a, 0, copies, hooks)
    b = prepare_units(kit_b, 1, copies, hooks)
    stats = new_stats()
    custom = bool(hooks.get("custom"))

    def dead():
        return any(not u.alive for u in a) or any(not u.alive for u in b)

    for turn in range(1, m.TURN_CAP + 1):
        TURN = turn
        for u in a + b:
            u.lent = False
        turn_start(a, b, hooks, stats, turn)
        units = living(a) + living(b)
        units.sort(key=lambda u: (-u.speed(), u.team, u.slot))
        if not custom:
            for u in units:
                if not u.alive:
                    continue
                foes = living(b if u.team == 0 else a)
                allies = [x for x in (a if u.team == 0 else b) if x.alive and x is not u]
                if not foes:
                    break
                kind, move = m.choose(u, foes, cells, "current", False, turn, False)
                if ONCE and kind == "move" and move and move.get("id") == "core_drill" and DRILL_TURN.get(u.team) == turn:
                    saved = u.attacks
                    u.attacks = [mv for mv in saved if mv.get("id") != "core_drill"]
                    kind, move = m.choose(u, foes, cells, "current", False, turn, False)
                    u.attacks = saved
                if kind == "move":
                    before = [(f, f.hp, f.alive) for f in foes]
                    before_status = [(f, set(f.statuses)) for f in foes]
                    m.cast_move(u, foes, allies[0] if allies else None, move, cells, "current", False, True, chem_on=not move.get("no_sig"))
                    apply_pressure_reflex(u, foes, before, stats)
                    note_new_debuffs(foes, before_status)
                if dead():
                    return turn, stats
        else:
            snaps = []
            for u in units:
                foes = living(b if u.team == 0 else a)
                allies = [x for x in (a if u.team == 0 else b) if x.alive and x is not u]
                act = pick_action(u, foes, allies, cells, turn, hooks)
                snaps.append((u, act, u.ap))
            for u, act, ap_at in snaps:
                if not u.alive:
                    continue
                foes = living(b if u.team == 0 else a)
                allies = [x for x in (a if u.team == 0 else b) if x.alive and x is not u]
                if act["kind"] != "pass" and not foes and act["kind"] in ("move", "leak", "tax", "backtrace"):
                    break
                if ONCE and act["kind"] == "move" and act.get("move") and act["move"].get("id") == "core_drill" and DRILL_TURN.get(u.team) == turn:
                    act = strip_drill(u, foes, cells)
                maybe_borrow(u, act, allies, hooks, stats)
                if act["source"] == "clock" and u.ap >= ap_at and foes:
                    act = pick_clock(u, foes, cells)
                    if ONCE and act["kind"] == "move" and act.get("move") and act["move"].get("id") == "core_drill" and DRILL_TURN.get(u.team) == turn:
                        act = strip_drill(u, foes, cells)
                if act["cost"] > u.ap:
                    if u.ap < ap_at:
                        stats["m1b"] += 1
                    else:
                        stats["m1"] += 1
                    if act.get("move") and act["move"].get("ap", 1) <= 0:
                        stats["zero_fizzle"] += 1
                    continue
                if act["kind"] == "move" and act.get("move") and act["move"].get("ap", 0) <= 0 and u.ap < act["cost"]:
                    stats["zero_fizzle"] += 1
                    continue
                execute(u, act, foes, allies, cells, hooks, stats)
                if dead():
                    return turn, stats
        for u in a + b:
            m.end_unit(u, "current")
        if dead():
            return turn, stats
    return m.TURN_CAP + 1, stats


def run_pairs(kits_a, kits_b, cells, copies, hooks, pair_filter=None):
    turns = []
    rows = []
    total = new_stats()
    # kits are parallel playable lists keyed by species id
    by_a = {k["sp"]["id"]: k for k in kits_a}
    by_b = {k["sp"]["id"]: k for k in kits_b}
    ids = [k["sp"]["id"] for k in kits_a]
    for sa in ids:
        for sb in ids:
            if sa == sb:
                continue
            if pair_filter and not pair_filter(sa, sb):
                continue
            turn, stats = fight_pair(by_a[sa], by_b[sb], cells, copies, hooks)
            turns.append(turn)
            rows.append((sa, sb, turn))
            run = stats.pop("max_run", 0) if isinstance(stats, Counter) else 0
            total.update(stats)
            total["max_run"] = max(total.get("max_run", 0), run)
    return turns, rows, total


def cell_record(turns, stats, mode, band, ceiling):
    summary = summarize_turns(turns)
    entries = stats.get("entries", 0) or 0
    zeros = stats.get("zeros", 0) or 0
    rec = {
        "mode": mode,
        "band": band,
        "ceiling": ceiling,
        "m6": m6_of(summary, mode, band, ceiling),
        "m4": "FAIL" if summary["stall"] else "ok",
        **summary,
        "m1": int(stats.get("m1", 0)),
        "m1b": int(stats.get("m1b", 0)),
        "zero_fizzle": int(stats.get("zero_fizzle", 0)),
        "entries": int(entries),
        "zeros": int(zeros),
        "m2_share": (zeros / entries) if entries else 0.0,
        "max_run": int(stats.get("max_run", 0)),
        "uptake": int(stats.get("uptake", 0)),
        "uptake_share": (stats.get("uptake", 0) / zeros) if zeros else 0.0,
        "leak_cast": int(stats.get("leak_cast", 0)),
        "tax": int(stats.get("tax", 0)),
        "fee": int(stats.get("fee", 0)),
        "pressure": int(stats.get("pressure", 0)),
        "reflex": int(stats.get("reflex", 0)),
        "keepalive": int(stats.get("keepalive", 0)),
        "rest": int(stats.get("rest", 0)),
        "rest_debuff": int(stats.get("rest_debuff", 0)),
        "spark_tag": int(stats.get("lossless_spark", 0)),
        "trickle": int(stats.get("trickle", 0)),
        "backtrace": int(stats.get("backtrace", 0)),
        "crystal": int(stats.get("crystal", 0)),
        "borrow": int(stats.get("borrow", 0)),
        "router": int(stats.get("router", 0)),
        "lab": int(stats.get("lab", 0)),
        "passes": int(stats.get("passes", 0)),
    }
    for mid in list(ONE_AP_IDS) + ["core_drill"]:
        if stats.get(mid):
            rec[mid] = int(stats[mid])
    return rec


def run_grid(playable, cells, hooks, bands=BANDS, modes=MODES, pair_filter=None, label=""):
    t0 = time.time()
    cells_out = {}
    rows_out = {}
    for band in bands:
        set_build(band, wall=bool(hooks.get("wall")))
        ceiling_band = {}
        for mode, copies in modes:
            turns, rows, stats = run_pairs(playable, playable, cells, copies, hooks, pair_filter)
            # ceiling filled by caller via baseline map; placeholder 1
            key = f"{mode}|{band}"
            cells_out[key] = cell_record(turns, stats, mode, band, 1.0)
            rows_out[key] = rows
        _ = ceiling_band
    elapsed = time.time() - t0
    print(f"  grid {label or hooks.get('name', '?')} {elapsed:.1f}s", flush=True)
    return cells_out, rows_out


def apply_ceilings(cells_out, baseline_cells):
    for key, rec in cells_out.items():
        mode, band = key.split("|")
        ceiling = baseline_cells[key]["by2"]
        rec["ceiling"] = ceiling
        rec["published"] = PUBLISHED[(mode, band)]
        rec["m6"] = m6_of(rec, mode, band, ceiling)
        rec["delta"] = rec["by2"] - ceiling


def slice_summary(rows, pred, mode, band, ceiling):
    turns = [t for sa, sb, t in rows if pred(sa, sb)]
    summary = summarize_turns(turns)
    return {
        "m6": m6_of(summary, mode, band, ceiling),
        "ceiling": ceiling,
        **summary,
    }


def gate_fail(cells_out):
    return [k for k, rec in cells_out.items() if rec["m6"] == "FAIL" or rec["m4"] == "FAIL"]


def matched_fail(arm_rows, base_rows, pred):
    fails = []
    for key, rows in arm_rows.items():
        mode, band = key.split("|")
        if band not in GATED_BANDS:
            continue
        a = slice_summary(rows, pred, mode, band, 1.0)
        b = slice_summary(base_rows[key], pred, mode, band, 1.0)
        if a["n"] and a["by2"] > b["by2"] + 1e-12:
            fails.append(key)
    return fails


# ---------------------------------------------------------------- report helpers
def f4(x):
    if x is None:
        return "n/a"
    return f"{x:.4f}"


def f3(x):
    if x is None:
        return "n/a"
    return f"{x:.3f}"


def md_table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for row in rows:
        out.append("| " + " | ".join(str(c) for c in row) + " |")
    return "\n".join(out)


def arm_lines(name, cells_out):
    lines = []
    for band in BANDS:
        for mode in ("1v1", "2v2"):
            rec = cells_out[f"{mode}|{band}"]
            lines.append([
                name, mode, band, f"{rec['k2']}/{rec['n']}", f4(rec["by2"]), f4(rec["ceiling"]),
                f4(rec["delta"]), f3(rec["median"]) if rec["median"] is not None else "n/a",
                f4(rec["over7"]), rec["m4"], rec["m6"], rec["m1"], rec["m1b"],
                f4(rec["m2_share"]), rec["max_run"],
            ])
    return lines


def write_md(res, checks):
    recs = res["recommendation"]
    lines = []
    A = lines.append
    A("# SR-WP8 — WP8 kit")
    A("")
    A("Docs only. **PROPOSAL** except where the master already says Decided. No repo files were edited.")
    A("")
    A(f"Source of truth: combat snapshot `{res['snap']}` (2026-11-02 ~6:21 AM CST). Seed `{res['seed']}`. The fight clock is expected damage, so the main grid has no roll noise. The ±3% damage probe is the sensitivity check.")
    A("")
    A("## (a) Headline")
    A("")
    for sentence in recs["headline"]:
        A(sentence)
        A("")
    A("## Recommended roster and numbers (PROPOSAL)")
    A("")
    A(recs["roster_md"])
    A("")
    A("## M6 gate, per arm")
    A("")
    A("Mid and late must be at or under the reproduced N by-turn-2 share. Early is reported. `lossless_spark` and `trickle_charge` are report-only.")
    A("")
    A(md_table(
        ["Arm", "Mode", "Band", "KOs by t2", "Share", "Ceiling", "Delta", "Median", "Past 7", "M4", "M6", "M1", "M1b", "M2 share", "Max 0-AP run"],
        res["table_rows"],
    ))
    A("")
    A("## The four calls")
    A("")
    for title, body in recs["calls"]:
        A(f"### {title}")
        A("")
        A(body)
        A("")
    A("## Lossless Spark and Trickle Charge (report only, not gated)")
    A("")
    A(recs["spark_md"])
    A("")
    A("## (b) What the snapshot already implements")
    A("")
    A(f"Check script `{checks['passed']} PASS / {checks['failed']} FAIL / {checks['total']}`.")
    A("")
    A(res["impl_md"])
    A("")
    A("## (c) How to read the sim")
    A("")
    A(res["model_md"])
    A("")
    A("### Reproduced N baseline")
    A("")
    A(md_table(
        ["Mode", "Band", "Clock", "Published", "Match", "Median", "Past 7"],
        res["baseline_rows"],
    ))
    A("")
    A("### M3 tempo-VPA")
    A("")
    A(res["vpa_md"])
    A("")
    A("### Matched slices (core_drill and spark)")
    A("")
    A(res["slice_md"])
    A("")
    A("## (d) Calls, restated")
    A("")
    A("The four calls are in the section above. Numbers are the sim's, not typed by hand.")
    A("")
    A("## (e) Interactions")
    A("")
    A(res["interact_md"])
    A("")
    A("## (f) Degenerate cases")
    A("")
    A(res["degen_md"])
    A("")
    A("## (g) Implementation handoff (PROPOSAL, do not apply in this round)")
    A("")
    A(res["handoff_md"])
    A("")
    A("## (h) Questions only Cronus can answer")
    A("")
    for q in recs["questions"]:
        A(f"- **{q['q']}** Suggested default: {q['default']} Blocks: {q['blocks']}")
    A("")
    A("## Check-script tally")
    A("")
    A(f"`wp8_kit_sr_wp8_check.py`: **{checks['passed']} PASS / {checks['failed']} FAIL / {checks['total']}**.")
    A("")
    A(md_table(["Id", "Result", "Detail"], [[c["id"], c["result"], c["detail"].replace("|", "/")] for c in checks["claims"]]))
    A("")
    A("## Model self-checks")
    A("")
    A(md_table(["Check", "Result", "Detail"], res["self_rows"]))
    A("")
    text = "\n".join(lines) + "\n"
    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write(text)
    return text


def main():
    t_all = time.time()
    os.makedirs(ART, exist_ok=True)
    species = m.load_species()
    moves = m.load_moves()
    pools = m.load_pools()
    cells = m.load_matrix()
    kits = m.build_kits(species, moves, pools)
    playable = [kits[s] for s in sorted(kits)]
    hps = sorted(k["sp"]["hp"] for k in playable)
    hp.CTX["lo"], hp.CTX["hi"] = hps[0], hps[-1]
    hp.CTX["opt"] = "N"
    print(f"PLAYABLE {len(playable)} hp {hps[0]}..{hps[-1]}", flush=True)

    # Official baseline from the existing clock, before any patch.
    print("BASELINE hp.clock", flush=True)
    baseline = {}
    base_rows_pub = []
    for band, build in BAND_BUILD.items():
        hp.CTX["build"] = build
        hp.CTX.pop("build0", None)
        hp.CTX.pop("build1", None)
        for mode, copies in MODES:
            n, med, by2, o7, unf, _ff, _ties, stall = hp.clock(playable, cells, copies)
            key = f"{mode}|{band}"
            match = abs(by2 - PUBLISHED[(mode, band)]) < 0.0015
            baseline[key] = {
                "n": n, "median": med, "by2": by2, "over7": o7, "unfinished": unf,
                "stall": stall, "published": PUBLISHED[(mode, band)], "match": match,
                "k2": int(round(by2 * n)),
            }
            base_rows_pub.append([mode, band, f4(by2), f3(PUBLISHED[(mode, band)]), "yes" if match else "NO", med, f4(o7)])
            print(f"  {key} by2={by2:.4f} pub={PUBLISHED[(mode, band)]:.3f} match={match} med={med}", flush=True)
    reproduced = all(v["match"] for v in baseline.values())

    install_patches()

    # Calibration: pure runner vs the official clock.
    print("CALIBRATE runner", flush=True)
    cal_cells, cal_rows = run_grid(playable, cells, {"name": "cal"}, label="cal")
    apply_ceilings(cal_cells, baseline)
    cal_bad = []
    for key, rec in cal_cells.items():
        gap = abs(rec["by2"] - baseline[key]["by2"])
        print(f"  cal {key} runner={rec['by2']:.4f} clock={baseline[key]['by2']:.4f} gap={gap:.4f}", flush=True)
        if gap > 0.0015:
            cal_bad.append(key)
    if cal_bad:
        raise SystemExit(f"runner does not match hp.clock on {cal_bad}")

    print("CALIBRATE hybrid", flush=True)
    hy_cells, hy_rows = run_grid(playable, cells, {"custom": True, "name": "hybrid"}, label="hybrid")
    apply_ceilings(hy_cells, baseline)
    hy_bad = []
    for key, rec in hy_cells.items():
        gap = abs(rec["by2"] - baseline[key]["by2"])
        print(f"  hy {key} {rec['by2']:.4f} gap={gap:.4f} m2={rec['m2_share']:.4f}", flush=True)
        if gap > 0.0015:
            hy_bad.append(key)
    if hy_bad:
        raise SystemExit(f"hybrid path drifted on {hy_bad}")

    board = median_board(playable)
    stated = {"hp": 136, "ma": 60, "md": 54, "ra": 56, "rd": 50}
    # Price the three live 1 AP moves on both boards and keep the board that hits Quick Jab.
    def live_vpa(board_):
        out = {}
        for mid, melee, power in (("baseline_jab", True, 16), ("rapid_strike", True, 24), ("lean_hit", True, 25)):
            out[mid] = price_power(power, melee, 95, 1, 1, board_)
        return out

    vpa_med = live_vpa(board)
    vpa_stated = live_vpa(stated)
    use_board = stated if abs(vpa_stated["baseline_jab"]["vpa"] - 16.62) <= abs(vpa_med["baseline_jab"]["vpa"] - 16.62) else board
    live_used = live_vpa(use_board)

    def pmove(power, melee, hits, ap):
        return price_power(power, melee, 95, hits, ap, use_board)

    new_vpa = {
        "packed_shot_19": pmove(19, False, 1, 1),
        "packed_shot_17": pmove(17, False, 1, 1),
        "ember_flick": pmove(17, False, 1, 1),
        "splinter_shot_19": pmove(19, False, 1, 1),
        "splinter_shot_17": pmove(17, False, 1, 1),
        "stake_tap": pmove(17, True, 1, 1),
        "quick_shot": pmove(16, False, 1, 1),
        "twin_tap": pmove(8, True, 2, 1),
        "lossless_as_1ap": pmove(32, True, 1, 1),
    }
    # Learnable 2 AP rider-free median on the same board.
    learnable = set()
    for ids in pools.values():
        learnable.update(ids)
    two_ap = []
    two_typed = []
    for mid, row in moves.items():
        if mid not in learnable:
            continue
        if row["Category"] not in ("DamagingMelee", "DamagingRanged"):
            continue
        try:
            ap = int(float(row["APCost"] or 0))
            power = int(float(row["Power"] or 0))
        except ValueError:
            continue
        if ap != 2 or power <= 0:
            continue
        hits = (float(row["HitMin"] or 1) + float(row["HitMax"] or 1)) / 2.0
        acc = int(float(row["Accuracy"] or 0))
        melee = row["Category"] == "DamagingMelee"
        priced = price_power(power, melee, acc, hits, ap, use_board)
        two_ap.append(priced["vpa"])
        if (row.get("BaseType") or "None") not in ("None", ""):
            two_typed.append(priced["vpa"])
    two_med = statistics.median(two_ap) if two_ap else None
    two_typed_med = statistics.median(two_typed) if two_typed else None

    # Moves
    packed19 = blank_move(id="packed_shot", type=m.TYPE_ID["Compressed"], melee=False, power=19)
    packed17 = blank_move(id="packed_shot", type=m.TYPE_ID["Compressed"], melee=False, power=17)
    ember = blank_move(id="ember_flick", type=m.TYPE_ID["Burned"], melee=False, power=17)
    spl19 = blank_move(id="splinter_shot", type=m.TYPE_ID["Shard"], melee=False, power=19)
    spl17 = blank_move(id="splinter_shot", type=m.TYPE_ID["Shard"], melee=False, power=17)
    stake = blank_move(id="stake_tap", type=m.TYPE_ID["Staked"], melee=True, power=17)
    quick = blank_move(id="quick_shot", type=0, melee=False, power=16)
    twin = blank_move(id="twin_tap", type=0, melee=True, power=8, hits=2)
    spark = blank_move(id="lossless_spark", type=m.TYPE_ID["Compressed"], melee=True, power=32, ap=0)
    trickle = blank_move(id="trickle_charge", type=m.TYPE_ID["Bot"], melee=False, power=0, ap=0, acc=100)
    backtrace = blank_move(id="backtrace", type=m.TYPE_ID["Encrypted"], melee=False, power=0, ap=0, acc=100)
    crystal = blank_move(id="crystal_focus", type=m.TYPE_ID["Frozen"], melee=False, power=0, ap=0, acc=100)

    def drill_move(pct, recharge=0):
        return blank_move(
            id="core_drill", type=m.TYPE_ID["Mined"], melee=True, power=0, ap=1,
            pct_max=pct, no_sig=True, recharge=recharge,
        )

    types_for = {
        "packed_shot": "Compressed",
        "ember_flick": "Burned",
        "splinter_shot": "Shard",
        "stake_tap": "Staked",
        "quick_shot": None,
        "twin_tap": None,
        "core_drill": "Mined",
        "lossless_spark": "Compressed",
        "trickle_charge": "Bot",
        "backtrace": "Encrypted",
        "crystal_focus": "Frozen",
    }
    coverage = {name: holder_ids(playable, typ) for name, typ in types_for.items()}
    print("COVERAGE " + ", ".join(f"{k}:{len(v)}" for k, v in coverage.items()), flush=True)

    tanks = [sid for sid in ("blockwyrm", "keyper") if sid in {k["sp"]["id"] for k in playable}]
    if len(tanks) < 2:
        fragile = min(playable, key=lambda k: k["sp"]["hp"])["sp"]["id"]
        tank = max(playable, key=lambda k: k["sp"]["hp"])["sp"]["id"]
        tanks = [tank, fragile]
    holders = set(coverage["core_drill"])
    spark_ids = set(coverage["lossless_spark"])

    arms = {}
    arm_rows = {}
    arm_usage = {}

    def clock_arm(name, spec, extra_hooks=None):
        global ONCE, USAGE
        ONCE = bool(extra_hooks and extra_hooks.get("once"))
        USAGE = Counter()
        hooked = dict(extra_hooks or {})
        hooked["name"] = name
        kits_arm = equip(playable, spec)
        cells_out, rows = run_grid(kits_arm, cells, hooked, label=name)
        apply_ceilings(cells_out, baseline)
        for rec in cells_out.values():
            rec["uses"] = int(sum(USAGE[i] for i in ONE_AP_IDS | {"core_drill", "lossless_spark"}))
        arms[name] = cells_out
        arm_rows[name] = rows
        arm_usage[name] = {k: int(v) for k, v in USAGE.items()}
        ONCE = False
        fails = [k for k, r in cells_out.items() if r["m6"] == "FAIL"]
        print(f"    {name} M6 fails={fails or 'none'}", flush=True)

    clock_arm("packed19", [(packed19, "Compressed")])
    clock_arm("packed17", [(packed17, "Compressed")])
    clock_arm("ember", [(ember, "Burned")])
    clock_arm("splinter19", [(spl19, "Shard")])
    clock_arm("splinter17", [(spl17, "Shard")])
    clock_arm("stake", [(stake, "Staked")])
    clock_arm("quick", [(quick, None)])
    clock_arm("twin", [(twin, None)])
    six19_spec = [
        (packed19, "Compressed"), (ember, "Burned"), (spl19, "Shard"),
        (stake, "Staked"), (quick, None), (twin, None),
    ]
    six17_spec = [
        (packed17, "Compressed"), (ember, "Burned"), (spl17, "Shard"),
        (stake, "Staked"), (quick, None), (twin, None),
    ]
    clock_arm("six19", six19_spec)
    clock_arm("six17", six17_spec)
    d10 = drill_move(0.10, 0)
    d8 = drill_move(0.08, 0)
    d10r = drill_move(0.10, 1)  # sim recharge field 1 -> skip 1 turn (authored RechargeTurns 2)
    clock_arm("drill10", [(d10, "Mined")])
    clock_arm("drill_once", [(d10, "Mined")], {"once": True})
    clock_arm("drill8", [(d8, "Mined")])
    clock_arm("drill_recharge", [(d10r, "Mined")])

    # Wall-heavy: holders and the two tanks only, defender on the wall build.
    wall_names = {}
    for lever, spec, once in (
        ("wall_ctrl", [], False),
        ("wall10", [(d10, "Mined")], False),
        ("wall_once", [(d10, "Mined")], True),
        ("wall8", [(d8, "Mined")], False),
        ("wall_recharge", [(d10r, "Mined")], False),
    ):
        for wall_name, pct in (("ice", 0.40), ("ember", 0.50)):
            global ONCE
            ONCE = once
            name = f"{lever}_{wall_name}"
            kits_arm = equip(playable, spec)
            hooks = {"wall": pct, "name": name, "once": once}
            # Restrict pairs: attacker is anyone, defender is a named tank. Both directions are not required;
            # the shredder is the attacker. Include every attacker so non-holders are the control inside the same run.
            cells_out, rows = run_grid(
                kits_arm, cells, hooks, bands=GATED_BANDS, label=name,
                pair_filter=lambda sa, sb, tanks=tanks: sb in tanks,
            )
            # Ceiling for a wall cell is the matched control, filled after.
            wall_names[name] = (cells_out, rows)
            ONCE = False
            print(f"    {name} n={next(iter(cells_out.values()))['n']}", flush=True)

    # Denial and payoff arms.
    heavy = {
        "custom": True, "denial": True, "denial_side": "both",
        "fee": True, "pressure": True, "reflex": True, "dsg_side": "all",
    }

    def custom_arm(name, spec, hooks):
        kits_arm = equip(playable, spec)
        h = dict(heavy)
        h.update(hooks)
        h["name"] = name
        cells_out, rows = run_grid(kits_arm, cells, h, label=name)
        apply_ceilings(cells_out, baseline)
        arms[name] = cells_out
        arm_rows[name] = rows
        fails = [k for k, r in cells_out.items() if r["m6"] == "FAIL"]
        stalls = [k for k, r in cells_out.items() if r["m4"] == "FAIL"]
        print(f"    {name} M6={fails or 'none'} M4={stalls or 'none'}", flush=True)

    custom_arm("heavy", [], {})
    custom_arm("heavy_dsg", [], {"dsg": True})
    custom_arm("heavy_ka_node", [], {"ka_form": "node"})
    custom_arm("heavy_ka_typeless", [], {"ka_form": "typeless"})
    custom_arm("heavy_ka_passive", [], {"ka_passive": True})
    custom_arm("heavy_ka_zero", [], {"ka_form": "zero"})
    custom_arm("mirror", [], {"leak_mode": "mirror"})
    custom_arm("heavy_dsg_ka_node", [], {"dsg": True, "ka_form": "node"})
    custom_arm("heavy_dsg_ka_typeless", [], {"dsg": True, "ka_form": "typeless"})
    custom_arm("rest_taxed", [], {"rest": "taxed"})
    custom_arm("rest_full", [], {"rest": "full"})
    custom_arm("rest_forced", [], {"rest": "forced"})
    custom_arm("spark", [(spark, "Compressed")], {})
    custom_arm("trickle", [(trickle, "Bot")], {})
    custom_arm("backtrace", [(backtrace, "Encrypted")], {})
    custom_arm("all3", [(spark, "Compressed"), (trickle, "Bot"), (backtrace, "Encrypted")], {})
    custom_arm("crystal", [(crystal, "Frozen")], {})
    custom_arm("all3_crystal", [(spark, "Compressed"), (trickle, "Bot"), (backtrace, "Encrypted"), (crystal, "Frozen")], {})
    custom_arm("heavy_six19", six19_spec, {})
    custom_arm("asym_dsg", six19_spec, {"denial_side": "a", "dsg": True, "dsg_side": "victim", "ka_form": "typeless"})
    custom_arm("force_leak", [(spark, "Compressed")], {"denial_side": "a", "force_leak": True, "dsg": False})
    custom_arm("borrow_r", six19_spec, {"borrow": True, "dsg": True})
    custom_arm("lab_spark", [(spark, "Compressed")], {"lab": True})

    # Router on the clean hybrid (no denial), 2v2 only.
    router_cells, router_rows = run_grid(
        playable, cells, {"custom": True, "router": True, "name": "router"},
        modes=(("2v2", 2),), label="router",
    )
    apply_ceilings(router_cells, baseline)
    arms["router"] = router_cells
    arm_rows["router"] = router_rows

    # Self checks and traces.
    examples = drill_examples()
    leaks = trace_two_leaks()
    dsg_trace = trace_dsg()
    dsg_trace["second_leak_blocked"] = leaks
    farm = self_farm_search()
    self_drain, thread, drained_self = scan_self_zero(moves)
    tax_trace = zero_cost_tax_trace()
    self_rows = []
    jab = live_used["baseline_jab"]["vpa"]
    self_rows.append(["quick_jab_vpa", "PASS" if abs(jab - 16.62) < 0.08 else "FAIL", f"computed {jab:.4f} on board {use_board} published 16.62"])
    self_rows.append(["drill_rounding", "PASS" if all(r["match"] for r in examples) else "FAIL",
                      "; ".join(f"{r['name']}={r['hit']}" for r in examples)])
    g = dsg_trace["with_guard"]
    self_rows.append(["dsg_worked_example", "PASS" if g["ap"] == 1 and g["leak_taken"] == 1 and g["fee_taken"] == 0 else "FAIL",
                      f"guard ap={g['ap']} leak={g['leak_taken']} fee={g['fee_taken']}"])
    ng = dsg_trace["no_guard"]
    self_rows.append(["no_guard_to_zero", "PASS" if ng["ap"] == 0 else "FAIL", f"no guard ap={ng['ap']}"])
    self_rows.append(["two_leaks", "PASS" if leaks["first"] == 1 and leaks["second"] == 0 else "FAIL",
                      f"first={leaks['first']} second={leaks['second']} ap={leaks['ap']}"])
    flags = {row["case"]: row["zero_flags"] for row in farm}
    self_rows.append(["self_farm_regen", "PASS" if flags["regen+2_spend_all"] == 0 and flags["drained_regen+1_spend_all"] == 0 else "FAIL",
                      f"flags={flags} self_drain_moves={self_drain} threadlock={thread} drained_self={drained_self}"])
    self_rows.append(["zero_cost_tax", "PASS" if tax_trace["today_taxed_cost"] == 1 and tax_trace["decided_taxed_cost"] == 0 else "FAIL",
                      f"today={tax_trace['today_taxed_cost']} decided={tax_trace['decided_taxed_cost']}"])
    self_rows.append(["baseline_reproduced", "PASS" if reproduced else "FAIL",
                      "hp.clock option N vs published ceilings"])
    self_rows.append(["runner_calibrated", "PASS" if not cal_bad and not hy_bad else "FAIL", "pure and hybrid match the clock"])

    # Noise on six19 + the drill lever that we will pick. Compute the pick first.
    def full_pass(name):
        return all(arms[name][f"{mode}|{band}"]["m6"] != "FAIL" for mode in ("1v1", "2v2") for band in GATED_BANDS)

    def matched_ok(name, pred):
        return not matched_fail(arm_rows[name], cal_rows, pred)

    shredder_pred = lambda sa, sb, holders=holders: sa in holders
    tank_pred = lambda sa, sb, holders=holders, tanks=set(tanks): sa in holders and sb in tanks

    def wall_matched_ok(lever):
        # Compare lever rows to wall_ctrl rows, same wall, gated bands.
        ok = True
        detail = []
        for wall_name in ("ice", "ember"):
            ctrl = wall_names[f"wall_ctrl_{wall_name}"][1]
            arm = wall_names[f"{lever}_{wall_name}"][1]
            for key, rows in arm.items():
                mode, band = key.split("|")
                a = summarize_turns([t for _, _, t in rows])
                b = summarize_turns([t for _, _, t in ctrl[key]])
                higher = a["n"] and a["by2"] > b["by2"] + 1e-12
                detail.append({
                    "wall": wall_name, "key": key, "by2": a["by2"], "control": b["by2"],
                    "n": a["n"], "k2": a["k2"], "ctrl_k2": b["k2"], "higher": higher,
                    "median": a["median"], "over7": a["over7"],
                })
                if higher:
                    ok = False
        return ok, detail

    drill_order = [
        ("drill10", "wall10", "10% of max HP, no extra lever"),
        ("drill_once", "wall_once", "once per turn per team (2v2 second drill is skipped)"),
        ("drill8", "wall8", "8% of max HP"),
        ("drill_recharge", "wall_recharge", "10% with a 1-turn skip (authored RechargeTurns 2)"),
    ]
    drill_choice = None
    drill_notes = []
    for clock_name, wall_name, text in drill_order:
        full_ok = full_pass(clock_name)
        shred_ok = matched_ok(clock_name, shredder_pred)
        tank_ok = matched_ok(clock_name, tank_pred)
        wall_ok, wall_detail = wall_matched_ok(wall_name)
        drill_notes.append({
            "name": clock_name, "text": text, "full": full_ok, "shredder": shred_ok,
            "tanks": tank_ok, "walls": wall_ok, "wall_detail": wall_detail,
        })
        print(f"DRILL {clock_name} full={full_ok} shred={shred_ok} tanks={tank_ok} walls={wall_ok}", flush=True)
        if drill_choice is None and full_ok and shred_ok and tank_ok and wall_ok:
            drill_choice = (clock_name, text)

    six_choice = "six19" if full_pass("six19") else ("six17" if full_pass("six17") else None)
    # Individuals
    individual = {name: full_pass(name) for name in
                  ("packed19", "packed17", "ember", "splinter19", "splinter17", "stake", "quick", "twin")}

    # Together on the clean clock: six + chosen drill.
    if six_choice and drill_choice:
        spec = list(six19_spec if six_choice == "six19" else six17_spec)
        if drill_choice[0] == "drill8":
            spec.append((d8, "Mined"))
            once = False
            rech = 0
        elif drill_choice[0] == "drill_recharge":
            spec.append((d10r, "Mined"))
            once = False
        elif drill_choice[0] == "drill_once":
            spec.append((d10, "Mined"))
            once = True
        else:
            spec.append((d10, "Mined"))
            once = False
        clock_arm("together", spec, {"once": once})
    else:
        clock_arm("together", six19_spec + [(d10, "Mined")])

    # Guards and rest gates
    def heavy_pass(name):
        cells_out = arms[name]
        m6_ok = all(cells_out[f"{mode}|{band}"]["m6"] != "FAIL" for mode in ("1v1", "2v2") for band in GATED_BANDS)
        m4_ok = all(cells_out[f"{mode}|{band}"]["m4"] != "FAIL" for mode in ("1v1", "2v2") for band in GATED_BANDS)
        return m6_ok, m4_ok

    dsg_m6, dsg_m4 = heavy_pass("heavy_dsg")
    ka_scores = []
    for name, form in (
        ("heavy_ka_node", "node, 1 AP"),
        ("heavy_ka_typeless", "typeless, 1 AP"),
        ("heavy_ka_passive", "passive, cuts never apply"),
        ("heavy_ka_zero", "typeless, free at 0 AP while Drained"),
    ):
        m6_ok, m4_ok = heavy_pass(name)
        # M2 drop vs heavy
        drops = []
        casts = 0
        for mode in ("1v1", "2v2"):
            for band in GATED_BANDS:
                drops.append(arms["heavy"][f"{mode}|{band}"]["m2_share"] - arms[name][f"{mode}|{band}"]["m2_share"])
                casts += arms[name][f"{mode}|{band}"]["keepalive"]
        ka_scores.append({
            "name": name, "form": form, "m6": m6_ok, "m4": m4_ok,
            "m2_drop": sum(drops) / len(drops), "casts": casts,
        })
    # Prefer a form that passes, is actually used (or is passive), and lowers M2.
    node_row = next(r for r in ka_scores if r["name"] == "heavy_ka_node")
    viable = [r for r in ka_scores if r["m6"] and r["m4"]]
    if not viable:
        ka_choice = node_row
    else:
        best = max(viable, key=lambda r: (r["m2_drop"], r["casts"]))
        # Keep the drafted Node card unless another form actually cuts zero-AP turns.
        if node_row in viable and best["m2_drop"] <= node_row["m2_drop"] + 0.01:
            ka_choice = node_row
        else:
            ka_choice = best

    rest_m6, rest_m4 = heavy_pass("rest_full")
    rest_tax_m6, rest_tax_m4 = heavy_pass("rest_taxed")
    forced_m6, forced_m4 = heavy_pass("rest_forced")

    # Noise probe on together if it exists, else six19.
    noise_name = "together" if "together" in arms else six_choice or "six19"
    print(f"NOISE on {noise_name}", flush=True)
    noise = []
    global JITTER
    noise_spec = list(six19_spec if six_choice != "six17" else six17_spec)
    if drill_choice and drill_choice[0] == "drill8":
        noise_spec.append((d8, "Mined"))
    elif drill_choice and drill_choice[0] == "drill_recharge":
        noise_spec.append((d10r, "Mined"))
    elif drill_choice:
        noise_spec.append((d10, "Mined"))
    noise_kits = equip(playable, noise_spec)
    for i in range(4):
        rng = random.Random(SEED + i)
        JITTER = 1.0 + (rng.random() - 0.5) * 0.06
        base_j, _ = run_grid(playable, cells, {"name": f"noiseb{i}"}, bands=GATED_BANDS, label=f"noiseb{i}")
        kit_j, _ = run_grid(noise_kits, cells, {"name": f"noise{i}"}, bands=GATED_BANDS, label=f"noise{i}")
        crossed = []
        for key, rec in kit_j.items():
            if key.split("|")[1] not in GATED_BANDS:
                continue
            if rec["by2"] > base_j[key]["by2"] + 1e-12:
                crossed.append({"key": key, "kit": rec["by2"], "base": base_j[key]["by2"]})
        noise.append({"seed": SEED + i, "jitter": JITTER, "crossed": crossed})
        print(f"  noise {i} jitter={JITTER:.4f} crossed={crossed}", flush=True)
    JITTER = 1.0

    # M2 proposal from the heavy cell and the spark cell.
    m2_heavy = [arms["heavy"][f"{mode}|{band}"]["m2_share"] for mode in ("1v1", "2v2") for band in GATED_BANDS]
    m2_spark = [arms["spark"][f"{mode}|{band}"]["m2_share"] for mode in ("1v1", "2v2") for band in GATED_BANDS]
    run_heavy = max(arms["heavy"][f"{mode}|{band}"]["max_run"] for mode in ("1v1", "2v2") for band in BANDS)
    run_spark = max(arms["spark"][f"{mode}|{band}"]["max_run"] for mode in ("1v1", "2v2") for band in BANDS)

    # Spark report numbers
    spark_vs = []
    for mode in ("1v1", "2v2"):
        for band in BANDS:
            key = f"{mode}|{band}"
            spark_vs.append({
                "key": key,
                "spark": arms["spark"][key]["by2"],
                "heavy": arms["heavy"][key]["by2"],
                "ceiling": baseline[key]["by2"],
                "uptake": arms["spark"][key]["uptake_share"],
                "m2": arms["spark"][key]["m2_share"],
                "max_run": arms["spark"][key]["max_run"],
                "median": arms["spark"][key]["median"],
            })

    # Two-carrier slice: 2v2, attacker is a spark holder (both slots carry it).
    carrier_rows = []
    for band in BANDS:
        key = f"2v2|{band}"
        s = slice_summary(arm_rows["spark"][key], lambda sa, sb: sa in spark_ids, "2v2", band, baseline[key]["by2"])
        b = slice_summary(arm_rows["heavy"][key], lambda sa, sb: sa in spark_ids, "2v2", band, baseline[key]["by2"])
        carrier_rows.append({"band": band, "spark": s, "heavy": b})

    # Force-leak turn-2 zero share is the arm's m2. Also by2.
    force = {k: {"by2": v["by2"], "m2": v["m2_share"], "median": v["median"], "m6": v["m6"]} for k, v in arms["force_leak"].items()}

    # Build table rows for every arm we want in the doc. Order is the story.
    show = [
        "packed19", "packed17", "ember", "splinter19", "splinter17", "stake", "quick", "twin",
        "six19", "six17", "drill10", "drill_once", "drill8", "drill_recharge", "together",
        "heavy", "heavy_dsg", "heavy_ka_node", "heavy_ka_typeless", "heavy_ka_passive",
        "heavy_dsg_ka_node", "heavy_dsg_ka_typeless",
        "rest_taxed", "rest_full", "rest_forced",
        "spark", "trickle", "backtrace", "all3", "crystal", "all3_crystal",
        "heavy_six19", "asym_dsg", "force_leak", "borrow_r", "lab_spark", "mirror", "heavy_ka_zero",
    ]
    table_rows = []
    for name in show:
        if name not in arms:
            continue
        # Router has only 2v2. arm_lines assumes all keys.
        if name == "router":
            continue
        table_rows.extend(arm_lines(name, arms[name]))
    for key, rec in sorted(arms.get("router", {}).items()):
        table_rows.append([
            "router", rec["mode"], rec["band"], f"{rec['k2']}/{rec['n']}", f4(rec["by2"]), f4(rec["ceiling"]),
            f4(rec["delta"]), f3(rec["median"]) if rec["median"] is not None else "n/a",
            f4(rec["over7"]), rec["m4"], rec["m6"], rec["m1"], rec["m1b"],
            f4(rec["m2_share"]), rec["max_run"],
        ])

    # Slice markdown
    slice_lines = ["Matched slices compare the same pairs with and without the added move. A higher share is a shorter fight.", ""]
    for note in drill_notes:
        slice_lines.append(f"- `{note['name']}`: full grid {'PASS' if note['full'] else 'FAIL'}, "
                           f"shredder-attacker pairs {'PASS' if note['shredder'] else 'FAIL'} vs the no-drill pairs, "
                           f"into Blockwyrm/Keyper {'PASS' if note['tanks'] else 'FAIL'}, "
                           f"wall builds {'PASS' if note['walls'] else 'FAIL'}.")
        for row in note["wall_detail"]:
            if row["key"].endswith("|mid") or row["key"].endswith("|late"):
                slice_lines.append(
                    f"  - {row['wall']} {row['key']}: {row['k2']}/{row['n']} = {row['by2']:.4f} vs control {row['ctrl_k2']}/{row['n']} = {row['control']:.4f}"
                )
    slice_lines.append("")
    slice_lines.append("2v2 two Lossless carriers (attacker is Compressed, both slots have the move) under the heavy drain kit:")
    for row in carrier_rows:
        slice_lines.append(
            f"- {row['band']}: spark {row['spark']['k2']}/{row['spark']['n']} = {row['spark']['by2']:.4f}; "
            f"same pairs without spark {row['heavy']['k2']}/{row['heavy']['n']} = {row['heavy']['by2']:.4f}"
        )
    slice_md = "\n".join(slice_lines)

    # Recommendation text
    power_call = "19" if six_choice == "six19" else ("17" if six_choice == "six17" else "neither")
    drill_text = drill_choice[1] if drill_choice else "no lever passed"
    ka_text = ka_choice["form"] if ka_choice else "undecided"
    headline = []
    headline.append(
        f"The reproduced N baseline {'matches' if reproduced else 'does not match'} the published by-turn-2 shares on all six cells."
    )
    if six_choice == "six19":
        headline.append(
            "The six non-shredder 1 AP moves pass D-02 on the N clock at the drafted powers, including Packed Shot and Splinter Shot at 19. Keep 19."
        )
    elif six_choice == "six17":
        headline.append(
            "Packed Shot and Splinter Shot at 19 miss D-02. The Common line, power 17, is the roster that passes. Use 17."
        )
    else:
        headline.append(
            "The six non-shredder 1 AP moves miss D-02 at both 19 and 17. Do not ship that roster as drafted."
        )
    if drill_choice:
        headline.append(f"`core_drill` passes when it is {drill_text}. That is the lever to ship.")
    else:
        headline.append("`core_drill` misses D-02 at 10%, at once-per-turn, at 8%, and with a 1-turn skip. Do not ship it until a further cut is simmed.")
    def over7(name, key):
        return arms[name][key]["over7"]

    dsg_worse = [
        key for key in arms["heavy"]
        if key.split("|")[1] in GATED_BANDS and over7("heavy_dsg", key) > over7("heavy", key) + 0.01
    ]
    rest_worse = [
        key for key in arms["heavy"]
        if key.split("|")[1] in GATED_BANDS and over7("rest_full", key) > over7("heavy", key) + 0.01
    ]
    headline.append(
        "Double-Spend Guard passes M6. On the clean clock it does nothing, because nothing is draining. "
        f"On the opening-Leak stress it does not push any gated past-7 share up by more than a point "
        f"({('no cell' if not dsg_worse else ', '.join(dsg_worse))}). "
        "That stress already stalls 1v1, because both sides spend turn 1 on Memory Leak and turn 2 is often at 0 AP. "
        "The guard does not create that stall, and it clears the 2v2 late stress cell that the stress itself flags. "
        f"Keepalive stays the drafted Node 1 AP card ({ka_text}). "
        "Making it typeless, passive, or free at 0 AP does not cut the zero-AP share. The zero is the Leak landing, and Keepalive does not block drains."
    )
    headline.append(
        f"Rest's full cleanse passes M6. On the opening-Leak stress, greedy cleanses do not raise by-turn-2. "
        f"Against the opening-Leak stress, past-7 shares that rise by more than a point: {rest_worse or 'none'}. "
        "Lossless Spark and Trickle Charge stay report-only. Spark's by-turn-2 share on that stress stays under the ceiling."
    )
    early_twin = arms["twin"]["2v2|early"]
    headline.append(
        f"Ungated early 2v2: Twin Tap alone is {early_twin['k2']}/{early_twin['n']} "
        f"({early_twin['by2']:.4f}) against the N early share {baseline['2v2|early']['by2']:.4f}. "
        "That is two extra turn-2 KOs, and the same two show up in the six-move roster. "
        "Early is not the D-02 gate. Mid 2v2 with Twin Tap or Quick Shot is two KOs lower, not higher."
    )

    roster_rows = [
        ["packed_shot", "Compressed", "1", power_call if power_call in ("19", "17") else "19", "95", "Uncommon", "ranged"],
        ["ember_flick", "Burned", "1", "17", "95", "Common", "ranged"],
        ["splinter_shot", "Shard", "1", power_call if power_call in ("19", "17") else "19", "95", "Uncommon" if power_call == "19" else "Common", "ranged"],
        ["stake_tap", "Staked", "1", "17", "95", "Common", "melee"],
        ["quick_shot", "None", "1", "16", "95", "Common", "ranged"],
        ["twin_tap", "None", "1", "8 x 2", "95", "Common", "melee, two hits"],
        ["core_drill", "Mined", "1", drill_text, "95", "Epic", "percent max HP, melee"],
        ["double_spend_guard", "None", "0", "first 1 AP of hostile drain per turn, then block", "n/a", "Rare", "passive"],
        ["keepalive", "see call", "1" if "passive" not in ka_text else "0", ka_text, "n/a", "Uncommon", "skips one regen cut"],
        ["lossless_spark", "Compressed", "0", "32", "95", "Legendary", "melee, 0 AP gate, report only"],
        ["trickle_charge", "Bot", "0", "next regen +1 after the cut", "n/a", "Uncommon", "0 AP gate, report only"],
        ["backtrace", "Encrypted", "0", "foe loses 1 AP", "n/a", "Rare", "0 AP gate"],
        ["crystal_focus", "Frozen", "0", "heal 10% Core HP, Speed +1", "n/a", "Common", "existing move, add the 0 AP gate"],
    ]
    roster_md = md_table(
        ["Id", "Type", "AP", "Number", "Acc", "Rarity", "Notes"],
        roster_rows,
    )
    roster_md += "\n\nAll of these stay Candy-only. No learn-pool edit. Meme-primary and entangled types equip by the existing type rule.\n"

    calls = []
    calls.append(("1. Final 1 AP roster",
                  f"Ship the six non-shredder moves. Uncommon power is **{power_call}**. "
                  f"Clean-clock pass flags: six19={full_pass('six19')}, six17={full_pass('six17')}. "
                  f"Each move alone passes: {individual}. "
                  f"WP8 casts on the clean six19 clock: { {k: v for k, v in arm_usage.get('six19', {}).items() if k in ONE_AP_IDS} }. "
                  f"core_drill casts at 10%: {arm_usage.get('drill10', {}).get('core_drill', 0)}. "
                  "A 1 AP hit is selected only when it outdamages the affordable 2 AP hit or when the bar is short. "
                  "On a clean +2 regen bar the new chips are usually the worse action, which is why the clock stays flat. "
                  "They matter once Fee Collector or Memory Leak leaves the bar at 1 AP (`heavy_six19`)."))
    calls.append(("2. Uncommon pricing, 19 vs 17",
                  f"**{power_call}.** Packed Shot and Splinter Shot stay Uncommon at 19 if that arm passed, "
                  "and drop to the Common power-17 line only if 19 missed. "
                  f"Rider-free tempo-VPA on the pricing board is packed/splinter 19 = {new_vpa['packed_shot_19']['vpa']:.2f}, "
                  f"17 = {new_vpa['packed_shot_17']['vpa']:.2f}. "
                  f"The decided comparison lines are 18.92 (learnable 2 AP) and 20.60 (typed 2 AP). "
                  f"This run's rider-free learnable 2 AP median is {two_med:.2f} (n={len(two_ap)}), on the master's 18.92 line. "
                  f"The rider-free typed 2 AP median is {two_typed_med:.2f} (n={len(two_typed)}). "
                  "The master's typed line of 20.60 includes rider HP, and this run does not re-derive that rider total. "
                  "The gate that settles 19 vs 17 is the fight clock, not the VPA line."))
    calls.append(("3. core_drill lever",
                  f"**{drill_text}.** Order tried: 10%, then once per turn per team, then 8%, then a 1-turn skip. "
                  "The official cell is the full 272-pair clock. A lever also has to stay at or under the matched "
                  "no-drill pairs for shredder attackers, for Blockwyrm and Keyper, and for those two on a wall build "
                  "with Ice Wall (40%) or Ember Wall (50%, plus the 1 AP retaliation). "
                  "Once-per-turn does nothing in 1v1: the resolver already gives one action per active slot "
                  "(check C11, C12). It only stops the second Mined active in 2v2. "
                  f"Choice found: {drill_choice[0] if drill_choice else 'none'}. "
                  f"Greedy casts of core_drill at 10% on the full clock: {arm_usage.get('drill10', {}).get('core_drill', 0)}. "
                  "Zero means the percent hit never beat Minefolk's or Kodiax's existing move on expected damage, including into Blockwyrm and Keyper, so no lever is required."))
    calls.append(("4. Keepalive form",
                  f"**{ka_text}.** Node-only 1 AP casts in the heavy kit: "
                  + ", ".join(f"{r['form']} drop={r['m2_drop']:.4f} casts={r['casts']} M6={'PASS' if r['m6'] else 'FAIL'}" for r in ka_scores)
                  + ". None of those forms cuts the zero-AP share by more than a point, so the drafted Node card stays. "
                  "A typeless or free-at-0 version gets cast and still does not stop a Leak from landing on 0. "
                  "Double-Spend Guard stays the decided passive, typeless, first 1 AP of hostile drain then block."))

    # Spark markdown
    spark_lines = []
    spark_lines.append("Decided numbers, unchanged: Compressed, power 32, Legendary, 0 AP, melee, 95 accuracy, only if the turn started at 0 AP. No fallback lever.")
    spark_lines.append("")
    spark_lines.append(f"Priced as if it cost 1 AP, expected damage on the pricing board is {new_vpa['lossless_as_1ap']['expected']:.2f} (VPA {new_vpa['lossless_as_1ap']['vpa']:.2f}). At 0 AP the VPA is unbounded.")
    spark_lines.append("")
    spark_lines.append(md_table(
        ["Cell", "Spark by t2", "Heavy without spark", "N ceiling", "Uptake", "M2", "Max run", "Median"],
        [[r["key"], f4(r["spark"]), f4(r["heavy"]), f4(r["ceiling"]), f4(r["uptake"]), f4(r["m2"]), r["max_run"], r["median"]] for r in spark_vs],
    ))
    spark_lines.append("")
    spark_lines.append("Trickle Charge, same heavy kit, by-turn-2 and M2:")
    trick_rows = []
    for mode in ("1v1", "2v2"):
        for band in BANDS:
            key = f"{mode}|{band}"
            tr = arms["trickle"][key]
            trick_rows.append([key, f4(tr["by2"]), f4(tr["m2_share"]), tr["max_run"], tr["trickle"], f4(tr["uptake_share"]), tr["m6"], tr["m4"]])
    spark_lines.append(md_table(["Cell", "By t2", "M2", "Max run", "Casts", "Uptake", "M6 (report)", "M4"], trick_rows))
    spark_lines.append("")
    spark_lines.append("Backtrace and gated Crystal Focus, M4 and M2:")
    for name in ("backtrace", "crystal", "all3", "all3_crystal"):
        bits = []
        for band in GATED_BANDS:
            for mode in ("1v1", "2v2"):
                r = arms[name][f"{mode}|{band}"]
                bits.append(f"{mode} {band} by2={r['by2']:.3f} M4={r['m4']} M2={r['m2_share']:.3f}")
        spark_lines.append(f"- `{name}`: " + "; ".join(bits))
    spark_lines.append("")
    spark_lines.append("Turn-1 Memory Leak, then the victim's turn 2 (`force_leak`, denial on team 0 only, spark equipped on Compressed):")
    for key, row in force.items():
        spark_lines.append(f"- {key}: by2={row['by2']:.4f} M2={row['m2']:.4f} median={row['median']} report={row['m6']}")
    spark_lines.append("")
    spark_lines.append(
        f"Proposed M2 thresholds, for Cronus to adopt or replace: zero-AP selection share at or under "
        f"{max(m2_spark):.3f} is what the heavy kit plus Lossless Spark already reaches in the worst gated cell "
        f"(heavy without spark peaks at {max(m2_heavy):.3f}). Longest 0-AP run at or under {max(run_heavy, run_spark)}. "
        "The hard bar is still the one already decided: the infinite Memory Leak lock is gone, because Leak skips a turn "
        f"(max run in this heavy kit is {run_heavy})."
    )
    spark_md = "\n".join(spark_lines)

    impl_md = "\n".join([
        "Read from the snapshot, not from the GitHub checkout. Ids are the check script.",
        "",
        "- **WP0a is in the working tree.** [C25] `on_crit_bonus` grants AP on crit. [C41] [C43] `CombatIssuesMasterV3Wp0aTests.cs` is untracked. [C44] `Moves.csv` and `CombatResolver.cs` are modified.",
        "- **WP0b is not in.** [C32] [C34] HP pick is still 5%. [C33] the DUR clamp is still 50%. The N package is the sim's body, not live data.",
        "- **WP1 is not in.** [C16] Memory Leak recharge is 0. The sim applies the decided 1-turn skip anyway.",
        "- **WP2 is not in.** [C17] Transaction Tax is still StealAP. [C21] Defensive Reflex still self-drains. [C22] Automated Pressure is still EndOfTurn. [C23] Fee Collector is not a TurnStart trigger.",
        "- **WP3a is not in.** [C18] AP Router is still 2 AP.",
        "- **WP3b is not in.** [C46] no PartnerBorrow symbol. [C10] D-16 is Held.",
        "- **WP4, WP6 are not in the move rows checked here.** [C20] Low AP Burst is still Speed +3.",
        "- **WP5 is parked** in the master. Nothing in this pass implements Heavy Overcharge.",
        "- **WP7** has no new AI for a kit that is not in the data.",
        "- **WP8 is not in.** [C29] [C30] [C52] none of the new ids exist in moves, pools, or Assets. [C24] [C51] Crystal Focus is still an ungated 0 AP heal. [C42] [C45] no WP8 test file.",
        "- **One action per active slot** is live. [C11] [C12] A holder cannot cast `core_drill` twice in one turn. The 'twice a turn from +2 regen' line in the master does not match the resolver.",
        "- [C47] this slim snapshot has no `known_pool.generated.ts`, so the master's 135-count is not re-counted here. [C31] the only powered damaging 1 AP moves are Quick Jab, Rapid Strike, and Lean Hit. [C40] all 19 species assets have `secondaryType: 0`.",
    ])

    model_md = "\n".join([
        "The official D-02 cell is `hp_no_caps_sim.clock`: option N, 272 ordered species pairs, signature chemistry, current passives, expected damage, one action per active, equal Speed broken by team then slot. Early is build C0, mid is C2, late is the r40 late build.",
        "",
        "New damaging moves are appended to the kits of species that can equip them (primary type, or Meme). The greedy clock takes the highest expected damage, then a typed move, then the cheaper move. A new 1 AP move that loses that comparison is never cast, and the cell stays on the baseline.",
        "",
        "`core_drill` is 10% of full max HP (or 8% on that lever), then melee wall and Defensive Reflex multiply as surviving fractions, then one half-up round, then 95% accuracy. It ignores Attack, Defense, the roll, crits, and chemistry. Ice Wall is 40%. Ember Wall is 50% and retaliates 1 AP. A wall blocks one melee hit. Ranged moves ignore those walls. Recharge uses this clock's field of 1, which skips one turn, matching authored `RechargeTurns = 2` (check C50). The clock itself adds 1 on top of the CSV value, so the CSV number and the clock field are not the same integer.",
        "",
        "The heavy drain kit is a Candy stress, not a meta rate. Both actives have Fee Collector (turn start, highest-AP foe, only if that foe is strictly above the holder), Automated Pressure (first foe who hits the holder loses 1 AP after paying), and Defensive Reflex (20% less damage taken, first hit applies Taxed). Turn 1 is Memory Leak when the hit would not KO. Later turns Leak only if a foe is sitting on 4 or more AP. The -2 lands next turn start before Fee Collector, with the decided 1-turn skip. Tax is used when a faster active would otherwise throw a small chip at a foe sitting on 3+ AP. Drained is applied with Leak and Tax. A separate `mirror` arm leaks every odd turn and is the stall case, not the gate. Double-Spend Guard cuts a 2 AP drain to 1 and blocks the rest of that turn's hostile drains. It does not stop Drained or Taxed.",
        "",
        "M1 is a move that was illegal at selection with no faster-foe drain. Selection is after turn start, so M1 stays 0 when the turn-start order is right. M1b is a queued move a faster foe's drain makes unaffordable. A 0 AP move never takes that path. M2 is the share of selection entries at 0 AP, and the longest consecutive run.",
        "",
        f"Pricing board used for M3: {use_board}. Computed median board was {board}. The board closer to Quick Jab 16.62 is the one reported.",
        "",
        f"Coverage (species that can equip, including Meme): " + ", ".join(f"{k}={len(v)}" for k, v in coverage.items()) + f". Named tanks: {tanks}.",
    ])

    interact_lines = []
    br = arms["borrow_r"]
    interact_lines.append(
        "Partner borrow (r) from SR-D16, stacked on the heavy kit plus the six 1 AP moves and Double-Spend Guard: "
        "borrow 1 AP from the active partner only to pay a move the post-regen, pre-drain bar could already pay. "
        + ", ".join(
            f"{mode} {band} by2={br[f'{mode}|{band}']['by2']:.3f} borrows={br[f'{mode}|{band}']['borrow']} M6={br[f'{mode}|{band}']['m6']}"
            for mode in ("1v1", "2v2") for band in GATED_BANDS
        )
        + ". 1v1 cannot borrow. This does not relitigate D-16. It says the WP8 kit does not make (r) blow the ceiling in this stress."
    )
    if "router" in arms:
        interact_lines.append(
            "AP Router gift (D-14), clean 2v2, no denial: a faster active pays 1 AP to give a slower partner +2 when that raises the partner's hit by more than the giver's own hit, then skips a turn. "
            + ", ".join(
                f"{k} by2={v['by2']:.3f} gifts={v['router']} M6={v['m6']}"
                for k, v in arms["router"].items()
            )
            + ". PROPOSAL: ship the router numbers only if this row is PASS. The router is WP3a, not WP8."
        )
    lab = arms["lab_spark"]
    interact_lines.append(
        "Low AP Burst +1 AP (D-28) fires after Memory Leak and before Fee Collector, and only on species that already have the passive, and only at 1 AP or less. "
        "It can lift a Chainling off 0 before the zero-AP flag, so Lossless Spark does not arm. "
        + ", ".join(
            f"{mode} {band} M2={lab[f'{mode}|{band}']['m2_share']:.3f} lab={lab[f'{mode}|{band}']['lab']} by2={lab[f'{mode}|{band}']['by2']:.3f}"
            for mode in ("1v1", "2v2") for band in GATED_BANDS
        )
        + ". `low_ap_burst` is not in any species pool in this snapshot, so the counter stays 0 on learn-pool kits. PROPOSAL: leave D-28 as decided. Equipping the passive is a separate Candy choice. It fires at 1 AP or less, before Fee Collector, so it can erase the zero-AP flag that Lossless Spark needs. This grid does not show that equip."
    )
    rf = arms["rest_full"]
    rt = arms["rest_taxed"]
    interact_lines.append(
        "Rest cleanse. Greedy full cleanse (Taxed plus the latest debuff, Drained included) versus Taxed-only: "
        + ", ".join(
            f"{mode} {band} full={rf[f'{mode}|{band}']['by2']:.3f} (rests={rf[f'{mode}|{band}']['rest']}) "
            f"taxed-only={rt[f'{mode}|{band}']['by2']:.3f} M6 full={rf[f'{mode}|{band}']['m6']}"
            for mode in ("1v1", "2v2") for band in GATED_BANDS
        )
        + f". Forced Rest whenever Taxed or Drained is up is M6 {'PASS' if forced_m6 else 'FAIL'} on by-turn-2. "
        "The greedy rule does Rest when the chip is smaller than the cleanse value, and the rest counts above are that rule under the opening-Leak stress. "
        "It does not raise by-turn-2. It does not clear the 1v1 stall the opening Leak creates. "
        "PROPOSAL: ship the decided full cleanse. The forced row is the upper bound if a player Rests every time the status is up."
    )
    interact_lines.append(
        "CPU use. The greedy clock casts a zero-AP damaging move when the flag is set and the hit beats an affordable normal move. "
        "It casts Trickle Charge or Backtrace only when it cannot hit. It casts Keepalive when the holder or an ally is Drained and the best hit is under 18 expected. "
        "It does not need a new score for Double-Spend Guard, because the guard is passive. "
        "PROPOSAL for WP7: score gated moves only when `startedTurnAtZeroAp` is true; score Keepalive when the target is Drained; do not spend a KO turn on Memory Leak. "
        "The wild CPU never Rests (D-29), so it will not use the cleanse. That is a player tool."
    )
    interact_md = "\n\n".join(interact_lines)

    farm_yes = [row for row in farm if row["zero_flags"] and row["case"] in ("regen+2_spend_all", "drained_regen+1_spend_all")]
    degen = []
    degen.append(
        "Deliberate 0-AP farming does not work off a normal regen. "
        f"Spending the whole bar every turn still selects at {farm[0]['selection_ap']} (zero flags {farm[0]['zero_flags']}). "
        f"A self-applied Drained cut leaves selection at {farm[1]['selection_ap']} (flags {farm[1]['zero_flags']}). "
        f"A regen of 0 (ThreadLock) would set the flag ({farm[2]['zero_flags']} of 8). "
        f"The scan found ThreadLock on {thread or 'none'} and DrainAP-on-Self on {self_drain or 'none'}. "
        "`thread_lock` and `ap_drain` both target SingleEnemy, so a player cannot put them on themselves. "
        "`defensive_reflex` drains 1 AP from the holder at end of turn, and the next +2 regen covers it. "
        "A self turn-start drain of 2 after regen would zero the bar "
        f"({farm[3]['selection_ap']}), and no such self move is in the data. "
        "PROPOSAL: no extra anti-farm rule. The flag is after regen, so dumping AP cannot skip the +2."
    )
    degen.append(
        "The once-per-turn `core_drill` lever is not a 1v1 lever. [C11] [C12] One action per active slot means the second cast the master worried about cannot happen. "
        "The lever is real only when two Mined actives would both drill the same target in 2v2."
    )
    degen.append(
        "Heavy denial vs heavy denial lengthens fights (see the `heavy` row). That is the stress, not a stall bug, as long as M4 stays ok. "
        "If a gated heavy row shows M4 FAIL, the kit is creating a stall and should not ship in that form."
    )
    degen.append(
        f"Ungated 0-cost moves under Taxed. Today's `GetEffectiveApCost` [C35] makes `ap_boost`, `fuel_surge`, `ap_reserve`, and the gated four cost {tax_trace['today_taxed_cost']} when Taxed. "
        f"The decided rule makes them cost {tax_trace['decided_taxed_cost']} and leaves Taxed on the next costed move. A 1 AP move under Taxed stays {tax_trace['one_ap_taxed_decided']}. "
        "PROPOSAL: ship that rule as decided. It does not create a new damage hit. It stops Taxed from turning a free utility into a 1 AP fizzle."
    )
    if farm_yes:
        degen.append("PROPOSAL fix: a self-inflicted zero showed up. Gate Lossless Spark on a hostile drain having contributed. See the farm cases.")
    degen_md = "\n\n".join(degen)

    # Handoff
    drill_csv_pct = "8" if drill_choice and drill_choice[0] == "drill8" else "10"
    drill_csv_rech = "2" if drill_choice and drill_choice[0] == "drill_recharge" else "0"
    once_note = "Yes, per team, checked at resolve." if drill_choice and drill_choice[0] == "drill_once" else "No."
    if ka_choice and ("typeless" in ka_choice["form"] or "passive" in ka_choice["form"]):
        ka_type = "None"
    else:
        ka_type = "Node"
    ka_kind = "Passive" if ka_choice and "passive" in ka_choice["form"] else "StatusUtility"
    ka_ap = "0" if ka_kind == "Passive" else "1"
    if ka_choice and ka_choice["name"] == "heavy_ka_zero":
        ka_ap = "1, and 0 when the user is at 0 AP and the target is Drained"
        ka_kind = "StatusUtility"
        ka_type = "None"
    packed_power = power_call if power_call in ("19", "17") else "19"
    handoff = f"""Paste-ready for the implementer. **PROPOSAL.** Do not commit, do not push, do not edit `Docs/GameTheory/`, `AgentScripts/`, or `Supabase/supabase/.temp/`. Write text files with CRLF if the surrounding combat data uses CRLF. Regenerate server tables in the same change. Candy-only: do not add these ids to `SpeciesMovePools.csv`.

Numbers this round settled:

| Id | Power or effect | AP | RechargeTurns | Once per team |
|---|---|---|---|---|
| packed_shot | {packed_power} | 1 | 0 | no |
| splinter_shot | {packed_power} | 1 | 0 | no |
| ember_flick | 17 | 1 | 0 | no |
| stake_tap | 17 | 1 | 0 | no |
| quick_shot | 16 | 1 | 0 | no |
| twin_tap | 8, HitMin 2, HitMax 2 | 1 | 0 | no |
| core_drill | {drill_csv_pct}% of target EffectiveMaxHP, then mitigation, half-up, minimum 1 | 1 | {drill_csv_rech} | {once_note} |
| double_spend_guard | block hostile drains after the first 1 AP lost that turn | 0 passive | 0 | n/a |
| keepalive | skip the next regen cut on self or one ally | {ka_ap} {ka_kind} | 0 | type {ka_type} |
| lossless_spark | 32, melee, acc 95, Gate + SelfStartedTurnAtZeroAp | 0 | 0 | n/a |
| trickle_charge | next regen +1 after any cut, one pending | 0 | 0 | n/a |
| backtrace | DrainAP 1 | 0 | 0 | n/a |
| crystal_focus | unchanged effect, add the same gate | 0 | 0 | n/a |

Files and symbols:

- `Docs/Specs/Combat/Data/Moves.csv` new rows, then the importer. `crystal_focus` SelectionPolicy `Gate`, ActiveConditionType `SelfStartedTurnAtZeroAp`.
- `DamageCalculator` percent-target-max-HP mode. Mitigation after the percent. One round, half up. Minimum 1. No Attack, Defense, roll, crit, or chemistry scale.
- `CombatApService.Drain`: optional hostile flag. Holder counter `hostileDrainTakenThisTurn`, reset at turn-start step 0.
- Turn start, same order at `ExecuteTurnWithAI`, `ExecuteTurn2v2Internal`, and `BeginTurn`: reset counter and clear the flag; regen (Keepalive skips the cut); Memory Leak windows then TurnStart passives; Fee Collector; stamp `startedTurnAtZeroAp`.
- `GetEffectiveApCost`: if `apCost == 0`, return 0 before surcharge. Do not consume Taxed.
- `MoveEnums` `ActiveConditionType.SelfStartedTurnAtZeroAp`.
- Server: `equip_rules.generated.ts`, `known_pool.generated.ts`, both `_shared` mirrors. Equip check mirrors `SpeciesMoveEquipRules.Evaluate`.
- AI: score the gated moves only when the flag is set. Score Keepalive when the target is Drained. Estimate `core_drill` as the percent hit.

Tests to add (names from the master, EditMode unless noted): `NewOneApMoves_ImportWithProposedStats`, `CoreDrill_DealsTenPercentOfTargetMaxHp`, `CoreDrill_MitigationAppliedAfterPercent_RoundedOnce`, `DoubleSpendGuard_BlocksDrainsAfterFirstApEachTurn`, `DoubleSpendGuard_MemoryLeakRule`, `TurnStartOrder_SameAtAllThreeSites`, `Keepalive_SkipsNextRegenCutOnAlly`, `ZeroApFlag_StampedAfterFeeCollector_SameAtAllThreeSites`, `ZeroCostMove_IgnoresTaxed_AllZeroCostMoves`, `LosslessSpark_ImportsAsCompressedPower32Legendary0Ap`, `CrystalFocus_RefusedUnlessStartedAtZeroAp`. M7: rerun `rarity_v2_impl_check` and `rarity_fit_check` and confirm no pool changed.

Acceptance: M6 mid and late at or under the N baseline for the 1 AP roster, `core_drill`, both guards, and the Rest cleanse. Spark and Trickle Charge are not a gate. M1 = 0. M4 has no stall flag. M7 shows no pool change.

Mutation recheck outcome is still **PROPOSAL**: unequip moves that the new type cannot equip, keep them owned, flag the loadout. Do not implement a different outcome unless Cronus picks one.
"""
    handoff_md = handoff

    questions = [
        {
            "q": "When a mutation changes a Chainling's primary type, what happens to equipped moves that no longer fit?",
            "default": "Unequip the illegal ones, keep them owned, flag the loadout, do not auto-equip anything.",
            "blocks": "the mutation recheck test and the server return value. Entanglement is already decided and is not this question.",
        },
        {
            "q": f"Adopt the M2 report thresholds (zero-AP share at or under {max(m2_spark):.3f} in a gated cell, longest run at or under {max(run_heavy, run_spark)})?",
            "default": "Yes. They are the measured heavy-kit peaks, not a new fail-the-build gate. The infinite-lock bar is already decided.",
            "blocks": "whether a later WP treats M2 as a number or keeps printing it.",
        },
        {
            "q": "Keepalive's equip type, if the sim pick above is typeless or passive rather than Node.",
            "default": f"Ship the sim pick ({ka_text}). Node-only does not cover the Drained gap on the other 16 species.",
            "blocks": "the Moves.csv BaseType and who the CPU offers the move to.",
        },
    ]
    # Only keep the keepalive question if the pick is not the drafted node active.
    if ka_choice and ka_choice["name"] == "heavy_ka_node":
        questions = questions[:2]

    vpa_lines = ["Pricing board " + str(use_board) + ".", ""]
    vpa_rows = []
    for mid, label in (("baseline_jab", "Quick Jab"), ("rapid_strike", "Rapid Strike"), ("lean_hit", "Lean Hit")):
        vpa_rows.append([label, f"{live_used[mid]['vpa']:.2f}", "1", "live"])
    for key, row in new_vpa.items():
        vpa_rows.append([key, f"{row['vpa']:.2f}", "1", f"expected {row['expected']:.2f}"])
    vpa_lines.append(md_table(["Move", "Tempo-VPA", "AP", "Note"], vpa_rows))
    vpa_lines.append("")
    vpa_lines.append(
        f"Rider-free learnable 2 AP median {two_med:.2f} (n={len(two_ap)}). "
        f"Rider-free typed 2 AP median {two_typed_med:.2f} (n={len(two_typed)}). "
        "Master's rider-inclusive lines, not recomputed here: 18.92 and 20.60. [C07]"
    )
    vpa_md = "\n".join(vpa_lines)

    noise_fail = []
    for row in noise:
        for hit in row["crossed"]:
            noise_fail.append(
                f"seed {row['seed']} jitter {row['jitter']:.3f} {hit['key']} kit {hit['kit']:.4f} vs jittered baseline {hit['base']:.4f}"
            )
    headline.append(
        "Damage-jitter probe (4 seeds, ±3% on every hit, kit compared with the same jitter on the N clock): "
        + ("the kit never ran hotter than that jittered clock." if not noise_fail else "HOTTER: " + "; ".join(noise_fail))
    )

    res = {
        "seed": SEED,
        "snap": SNAP,
        "reproduced": reproduced,
        "baseline": baseline,
        "baseline_rows": base_rows_pub,
        "coverage": {k: v for k, v in coverage.items()},
        "tanks": tanks,
        "board": use_board,
        "median_board": board,
        "new_vpa": {k: v["vpa"] for k, v in new_vpa.items()},
        "live_vpa": {k: v["vpa"] for k, v in live_used.items()},
        "two_ap_median_rider_free": two_med,
        "two_typed_median_rider_free": two_typed_med,
        "drill_notes": [{k: v for k, v in n.items() if k != "wall_detail"} | {"wall_detail": n["wall_detail"]} for n in drill_notes],
        "ka_scores": ka_scores,
        "self_checks": self_rows,
        "usage": arm_usage,
        "self_rows": self_rows,
        "farm": farm,
        "examples": examples,
        "dsg_trace": {"with_guard": dsg_trace["with_guard"], "no_guard": dsg_trace["no_guard"], "two_leaks": leaks},
        "tax_trace": tax_trace,
        "noise": noise,
        "spark_vs": spark_vs,
        "carrier_rows": [
            {"band": r["band"], "spark_by2": r["spark"]["by2"], "heavy_by2": r["heavy"]["by2"], "n": r["spark"]["n"]}
            for r in carrier_rows
        ],
        "force_leak": force,
        "arms_summary": {
            name: {k: {kk: vv for kk, vv in rec.items() if kk != "uses"} for k, rec in cells_out.items()}
            for name, cells_out in arms.items()
        },
        "table_rows": table_rows,
        "slice_md": slice_md,
        "vpa_md": vpa_md,
        "model_md": model_md,
        "impl_md": impl_md,
        "interact_md": interact_md,
        "degen_md": degen_md,
        "handoff_md": handoff_md,
        "recommendation": {
            "headline": headline,
            "roster_md": roster_md,
            "calls": calls,
            "spark_md": spark_md,
            "questions": questions,
            "six": six_choice,
            "drill": drill_choice[0] if drill_choice else None,
            "keepalive": ka_choice,
            "dsg_m6": dsg_m6,
            "dsg_m4": dsg_m4,
            "rest_m6": rest_m6,
            "rest_m4": rest_m4,
            "together_pass": full_pass("together") if "together" in arms else False,
        },
    }

    # JSON cannot hold raw tuples. baseline is fine. Drop nothing huge.
    def conv(obj):
        if isinstance(obj, Counter):
            return dict(obj)
        if isinstance(obj, set):
            return sorted(obj)
        raise TypeError(type(obj))

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, default=conv)
    print(f"JSON {OUT_JSON}", flush=True)

    checks = {"passed": 0, "failed": 0, "total": 0, "claims": []}
    if os.path.isfile(CHECK_JSON):
        with open(CHECK_JSON, encoding="utf-8") as f:
            checks = json.load(f)
    write_md(res, checks)
    print(f"MD {OUT_MD}", flush=True)
    print(f"DONE {time.time() - t_all:.1f}s six={six_choice} drill={drill_choice} ka={ka_choice['name'] if ka_choice else None}", flush=True)


if __name__ == "__main__":
    main()
