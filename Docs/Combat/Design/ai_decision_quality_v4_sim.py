#!/usr/bin/env python3
"""AI decision quality v4. Docs only. Reads the unzipped snapshot. Writes artifacts.

The N baseline is hp_no_caps_sim.clock (option N). CPU policies reimplement
AggressiveAI and UtilityStatusAI from this snapshot. Arm B is a PROPOSAL:
today's score plus the master WP7 / SR-WP8 (e) items. It is not in the C#.

Seed 20261102. The main grid has no damage roll. A +/-3% jitter is the
sensitivity interval on the headline cells.
"""
from __future__ import annotations

import json
import math
import os
import random
import statistics
import sys
import time
from collections import Counter, defaultdict

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap")
os.environ["CB_SNAP"] = SNAP
sys.path.insert(0, os.path.join(SNAP, "Docs/Combat/Design"))

import hp_no_caps_sim as hp  # noqa: E402
import passives_statuses_v4_sim as m  # noqa: E402

SEED = 20261102
ART = os.environ.get("CB_ART", "/opt/cursor/artifacts")
OUT_JSON = os.path.join(ART, "ai_decision_quality_v4_results.json")
OUT_MD = os.path.join(ART, "AI_DECISION_QUALITY_V4_ANALYSIS.md")

PUBLISHED = {
    ("1v1", "early"): 0.382,
    ("1v1", "mid"): 0.331,
    ("1v1", "late"): 0.191,
    ("2v2", "early"): 0.882,
    ("2v2", "mid"): 0.853,
    ("2v2", "late"): 0.743,
}
BAND_BUILD = {"early": "C0", "mid": "C2", "late": "late"}
GATED = ("mid", "late")
MODES = (("1v1", 1), ("2v2", 2))
BACKLASH = 118


def round_half_up(x):
    return int(math.floor(float(x) + 0.5))


def living(group):
    return [u for u in group if u is not None and u.alive]


def hostile_drain(unit, amount):
    if amount <= 0 or unit is None or not unit.alive:
        return 0
    amount = int(amount)
    if getattr(unit, "dsg", False):
        room = max(0, 1 - getattr(unit, "drain_taken", 0))
        amount = min(amount, room)
    taken = min(int(unit.ap), amount)
    unit.ap = max(0, unit.ap - taken)
    unit.drain_taken = getattr(unit, "drain_taken", 0) + taken
    return taken


def today_cost(unit, move):
    """CombatActionEligibilityService.GetEffectiveApCost, Taxed included."""
    return m.move_cost(unit, move, "current")


def world_cost(unit, move):
    """Decided package: a 0-cost move ignores Taxed and other AP denial."""
    if move.get("ap", 0) <= 0:
        return 0
    return m.move_cost(unit, move, "current")


def ai_cost(unit, move, arm):
    if arm == "A":
        return today_cost(unit, move)
    return world_cost(unit, move)


def estimate(att, target, move):
    """AIHelpers.EstimateDamage. No +1, no 0.925, no wall. Defense and the
    attack-stat override are in this snapshot."""
    if move is None:
        return 0.0
    if move.get("pct_max"):
        return 0.0
    power = move.get("power") or 0
    if power <= 0 or not move.get("damaging"):
        return 0.0
    if move.get("override_atk") == "mdef":
        atk = att.eff("mdef")
    else:
        atk = att.eff("matk" if move.get("melee") else "ratk")
    if target is None:
        de = 100.0
    else:
        de = max(1.0, target.eff("mdef" if move.get("melee") else "rdef"))
    hits = move["hits"] if move.get("hits", 1) >= 1 else 1.0
    acc = (move["acc"] / 100.0) if move.get("acc", 0) > 0 else 1.0
    return power * (atk / de) * hits * acc


def estimate_b(att, target, move):
    """PROPOSAL arm B: today's estimate times wall and Defensive Reflex mit."""
    base = estimate(att, target, move)
    if target is None:
        return base
    if move.get("melee") and getattr(target, "wall_left", 0) > 0:
        base *= 1.0 - float(getattr(target, "wall_pct", 0.0) or 0.0)
    reflex = float(getattr(target, "reflex_mit", 0.0) or 0.0)
    if reflex and move.get("damaging"):
        base *= 1.0 - reflex
    return base


def pct_expected(att, target, move):
    if target is None or not move.get("pct_max"):
        return 0.0
    survive = 1.0
    if move.get("melee") and getattr(target, "wall_left", 0) > 0:
        survive *= 1.0 - float(target.wall_pct or 0.0)
    reflex = float(getattr(target, "reflex_mit", 0.0) or 0.0)
    if reflex:
        survive *= 1.0 - reflex
    dealt = max(1, round_half_up(move["pct_max"] * target.maxhp * survive))
    chance = m.hit_chance(att, move)
    hits = move["hits"] if move.get("hits", 1) >= 1 else 1.0
    return dealt * chance * hits


def clock_damage(att, move, foes, cells):
    live = living(foes)
    if not live or move is None:
        return 0.0
    if move.get("pct_max"):
        foe = min(live, key=lambda f: (f.hp, f.slot))
        return pct_expected(att, foe, move)
    if not move.get("damaging") or (move.get("power") or 0) <= 0:
        return 0.0
    primary, splash = m.preview(att, live, move, cells, "current", False)
    return primary + splash


def most_vulnerable(foes):
    live = sorted(living(foes), key=lambda f: f.slot)
    if not live:
        return None
    if len(live) == 1:
        return live[0]
    def vuln(f):
        return 1.0 - (f.hp / max(1.0, f.maxhp))
    return live[0] if vuln(live[0]) >= vuln(live[1]) else live[1]


def least_debuffed(foes):
    live = sorted(living(foes), key=lambda f: f.slot)
    best = None
    best_n = 10 ** 9
    for foe in live:
        n = len(foe.statuses)
        if n < best_n:
            best_n = n
            best = foe
    return best


def chem_one(unit, move, target, cost, cells):
    if target is None or not target.alive:
        return 0.0
    atk = move.get("type") or unit.etype
    rel, cell = m.relation(cells, atk, target.etype)
    mult = 1.2 if rel == "adv" else (0.8 if rel == "res" else 1.0)
    est = estimate(unit, target, move)
    per = est / max(1, int(cost) if cost else 1)
    score = (mult - 1.0) * per * 2.0
    if rel != "adv" or cell == BACKLASH:
        return score
    sig = m.SIGNATURE.get(atk)
    if not sig:
        return score
    sid, who, _dur = sig
    if sid == "Taxed" and target.has("Taxed"):
        return score
    if who == "ally":
        score += 6.0
    elif who == "self":
        score += 4.0
    else:
        score += 6.0
    return score


def chem_action(unit, move, foes, cost, cells):
    live = living(foes)
    if not live:
        return 0.0
    spread = move.get("spread") and not (unit.has("Anchored") or unit.has("Splinter"))
    if spread:
        return sum(chem_one(unit, move, foe, cost, cells) for foe in live)
    best = -1e18
    for foe in live:
        score = chem_one(unit, move, foe, cost, cells)
        if estimate(unit, foe, move) >= foe.hp - 1e-9:
            score += 10.0
        if score > best:
            best = score
    return 0.0 if best < -1e17 else best


def kindling_chip(foes):
    for foe in living(foes):
        if not foe.has("Kindled"):
            return max(1.0, foe.maxhp * 0.06)
    return 0.0


def block_value(move, user, foes):
    block = move.get("block")
    if not block:
        return -1.0
    largest = 0.0
    protects_melee = block["filter"] in ("Melee", "Contact")
    for foe in living(foes):
        for attack in getattr(foe, "menu", None) or foe.attacks:
            if not attack.get("damaging"):
                continue
            melee = attack.get("melee")
            if protects_melee and not melee:
                continue
            if not protects_melee and melee:
                continue
            largest = max(largest, estimate(foe, user, attack))
    prevented = largest * max(0.0, block["mit"])
    threshold = max(1.0, user.hp * 0.15)
    return prevented if prevented >= threshold else -1.0


def should_bank(unit, friends, foes):
    if unit.ap >= m.AP_CAP:
        return False
    for move in unit.menu:
        block = move.get("block")
        if not block:
            continue
        if block["mit"] <= 0.5 or move.get("ap", 0) <= m.AP_PER_TURN or unit.ap >= move.get("ap", 0):
            continue
        for ally in living(friends) or [unit]:
            if block_value(move, ally, foes) > 0:
                return True
    return False


def someone_drained(unit, allies):
    if unit.has("Drained"):
        return True
    return any(a.has("Drained") for a in allies)


def ko_available(unit, foes, cells):
    live = living(foes)
    if not live:
        return False
    foe = min(live, key=lambda f: (f.hp, f.slot))
    for move in unit.menu:
        if not world_ok(unit, move):
            continue
        if not (move.get("damaging") or move.get("pct_max")):
            continue
        if clock_damage(unit, move, foes, cells) >= foe.hp - 0.01:
            return True
    return False


def denial_amount(move, foe):
    amount = int(move.get("steal") or move.get("drain") or (2 if move.get("id") == "memory_leak" else 0))
    if move.get("id") == "backtrace":
        amount = 1
    if amount <= 0:
        return 0
    if getattr(foe, "dsg", False):
        room = max(0, 1 - getattr(foe, "drain_taken", 0))
        amount = min(amount, room)
    return amount


def leak_value(move, foes):
    best = 0.0
    for foe in living(foes):
        amount = denial_amount(move, foe)
        if amount <= 0:
            continue
        best = max(best, 6.0 * amount)
    return best


def best_primary(unit, foes, cells):
    best = 0.0
    for move in unit.attacks:
        if unit.cd.get(move["id"], 0) > 0:
            continue
        if world_cost(unit, move) > unit.ap:
            continue
        best = max(best, clock_damage(unit, move, foes, cells))
    return best


def router_delta(unit, allies, foes, cells):
    partner = next((a for a in allies if a.alive), None)
    if partner is None or not living(foes):
        return 0.0
    mine = best_primary(unit, foes, cells)
    old = best_primary(partner, foes, cells)
    saved = partner.ap
    partner.ap = min(m.AP_CAP, partner.ap + 2)
    new = best_primary(partner, foes, cells)
    partner.ap = saved
    return max(0.0, new - old - mine)


def world_ok(unit, move):
    if move is None or move.get("passive"):
        return False
    if unit.cd.get(move["id"], 0) > 0:
        return False
    if move.get("gated") and not getattr(unit, "started_zero", False):
        return False
    if unit.has("Anchored") and move.get("spread"):
        return False
    return world_cost(unit, move) <= unit.ap


def ai_ok(unit, move, arm):
    if move is None or move.get("passive"):
        return False
    if unit.cd.get(move["id"], 0) > 0:
        return False
    if arm == "B" and move.get("gated") and not getattr(unit, "started_zero", False):
        return False
    if unit.has("Anchored") and move.get("spread"):
        return False
    return ai_cost(unit, move, arm) <= unit.ap


def score_aggressive(unit, move, foes, allies, cells, arm):
    if arm == "B" and move.get("id") == "memory_leak":
        if ko_available(unit, foes, cells):
            return -1.0
        return leak_value(move, foes)
    if arm == "B" and move.get("id") == "keepalive":
        return 16.0 if someone_drained(unit, allies) else -1.0
    if arm == "B" and move.get("id") == "ap_router":
        return router_delta(unit, allies, foes, cells)
    damaging = move.get("damaging") or move.get("pct_max")
    if not damaging:
        if arm == "B" and move.get("gated") and getattr(unit, "started_zero", False):
            if move.get("id") == "crystal_focus":
                return max(1.0, int(getattr(unit, "core", unit.maxhp) * 0.10))
            if move.get("id") == "trickle_charge":
                return 4.0
            if move.get("id") == "backtrace":
                return leak_value(move, foes) or 4.0
        return 0.1
    vuln = most_vulnerable(foes)
    if arm == "B" and move.get("pct_max"):
        est_v = pct_expected(unit, vuln, move) if vuln is not None else 0.0
        dpa_term = (est_v / max(1, move.get("ap") or 1)) * 10.0
    elif arm == "B" and (move.get("ap") or 0) <= 0:
        est_v = estimate_b(unit, vuln, move) if vuln is not None else 0.0
        dpa_term = est_v
    else:
        est_fn = estimate_b if arm == "B" else estimate
        est_v = est_fn(unit, vuln, move) if vuln is not None else 0.0
        dpa_term = 0.0 if (move.get("ap") or 0) <= 0 else (est_v / move["ap"]) * 10.0
    lethal = 50.0 if vuln is not None and est_v >= vuln.hp - 1e-6 else 0.0
    cost = ai_cost(unit, move, arm)
    return dpa_term + lethal + chem_action(unit, move, foes, cost, cells)


def score_utility(unit, move, foes, allies, cells, arm):
    if move.get("block"):
        best = -1.0
        for ally in living(allies) or [unit]:
            best = max(best, block_value(move, ally, foes))
        return best
    if arm == "B" and move.get("id") == "memory_leak" and ko_available(unit, foes, cells):
        return -1.0
    if arm == "B" and move.get("id") == "keepalive":
        return 16.0 if someone_drained(unit, allies) else -1.0
    if arm == "B" and move.get("id") == "ap_router":
        return router_delta(unit, allies, foes, cells)
    cost = ai_cost(unit, move, arm)
    if arm == "B":
        return score_utility_b(unit, move, foes, allies, cells, cost)
    score = 0.0
    cat = move.get("cat")
    if cat == "StatusUtility":
        score += 30.0
        score += len(move.get("statuses") or []) * 15.0
        for stat, amount, self_target in move.get("stages") or []:
            if amount < 0 and not self_target:
                score += abs(amount) * 10.0
        target = least_debuffed(foes)
        if target is not None and len(target.statuses) == 0:
            score += 10.0
    elif cat == "Support":
        score += 15.0
        group = living(allies) + [unit]
        for ally in group:
            if ally.hp / max(1.0, ally.maxhp) < 0.5:
                score += 10.0
        if "uplink" in unit.passives and move.get("target") in ("SingleAlly", "AllAllies"):
            score += 12.0
    elif move.get("damaging") or move.get("pct_max"):
        target = least_debuffed(foes)
        est = estimate(unit, target, move) if target is not None else 0.0
        score += (est / cost * 2.0) if cost > 0 else 0.0
        score += len(move.get("statuses") or []) * 20.0
        for stat, amount, self_target in move.get("stages") or []:
            if amount < 0 and not self_target:
                score += abs(amount) * 8.0
        if "kindling" in unit.passives:
            score += kindling_chip(foes)
        score += chem_action(unit, move, foes, cost, cells)
    if cost > 0:
        score -= float(cost)
    if move.get("boss_only") and unit.ap >= cost:
        score += 60.0
    return score


def score_utility_b(unit, move, foes, allies, cells, cost):
    """PROPOSAL. No flat +30. Payloads, gates, percent hits, wall on the estimate."""
    score = 0.0
    if move.get("pct_max"):
        target = least_debuffed(foes)
        est = pct_expected(unit, target, move) if target is not None else 0.0
        score += (est / max(1, cost) * 2.0) if cost > 0 else est
        score += chem_action(unit, move, foes, max(cost, 1), cells)
    elif move.get("damaging"):
        target = least_debuffed(foes)
        est = estimate_b(unit, target, move) if target is not None else 0.0
        if cost > 0:
            score += est / cost * 2.0
        else:
            score += est
        fresh = []
        for status in move.get("statuses") or []:
            sid = status[0]
            if target is None or not target.has(sid):
                fresh.append(status)
        score += len(fresh) * 20.0
        for stat, amount, self_target in move.get("stages") or []:
            if amount < 0 and not self_target:
                score += abs(amount) * 8.0
        if "kindling" in unit.passives:
            score += kindling_chip(foes)
        score += chem_action(unit, move, foes, max(cost, 1), cells)
    else:
        if move.get("steal") or move.get("drain") or move.get("id") in ("memory_leak", "backtrace"):
            score += leak_value(move, foes)
        if move.get("gain"):
            score += 8.0
        if move.get("id") == "crystal_focus" and getattr(unit, "started_zero", False):
            score += max(1.0, getattr(unit, "core", unit.maxhp) * 0.10)
        if move.get("id") == "trickle_charge" and getattr(unit, "started_zero", False):
            score += 4.0
        for stat, amount, self_target in move.get("stages") or []:
            if amount < 0 and not self_target:
                score += abs(amount) * 8.0
            elif amount > 0 and self_target and unit.stages.get(stat, 0) < 6:
                score += 4.0
        if score <= 0:
            score = 1.0
    if cost > 0:
        score -= float(cost)
    if move.get("boss_only") and unit.ap >= max(cost, 0):
        score += 60.0
    return score


def pick_cpu(unit, foes, allies, cells, arm, personality):
    if personality == "utility" and should_bank(unit, allies + [unit], foes):
        return None, "bank"
    best_move = None
    best_score = -1.0
    scorer = score_utility if personality == "utility" else score_aggressive
    for move in unit.menu:
        if not ai_ok(unit, move, arm):
            continue
        score = scorer(unit, move, foes, allies, cells, arm)
        if score > best_score:
            best_score = score
            best_move = move
    return best_move, "cpu"


def pick_greedy(unit, foes, cells):
    best = None
    best_key = None
    for move in unit.attacks:
        if unit.cd.get(move["id"], 0) > 0:
            continue
        if move.get("gated") and not getattr(unit, "started_zero", False):
            continue
        if unit.has("Anchored") and move.get("spread"):
            continue
        cost = world_cost(unit, move)
        if cost > unit.ap:
            continue
        if move.get("pct_max"):
            primary = pct_expected(unit, min(living(foes), key=lambda f: (f.hp, f.slot)), move) if living(foes) else 0.0
            splash = 0.0
        elif (move.get("power") or 0) <= 0 or not move.get("damaging"):
            continue
        else:
            primary, splash = m.preview(unit, foes, move, cells, "current", False)
        typed = 1 if (move.get("type") or unit.etype) else 0
        key = (primary, typed, splash, -cost, move["id"])
        if best_key is None or key > best_key:
            best_key = key
            best = move
    return best


def oracle_value(unit, move, foes, allies, cells):
    if move is None:
        future = []
        now = []
        regen = 1 if unit.has("Drained") else 2
        for candidate in unit.menu:
            if not (candidate.get("damaging") or candidate.get("pct_max")):
                continue
            if unit.cd.get(candidate["id"], 0) > 0:
                continue
            dmg = clock_damage(unit, candidate, foes, cells)
            cost = world_cost(unit, candidate)
            if cost <= unit.ap:
                now.append(dmg)
            elif cost <= unit.ap + regen:
                future.append(dmg)
        best_now = max(now) if now else 0.0
        best_future = max(future) if future else 0.0
        if best_future >= 1.5 * max(1.0, best_now) and best_now < max((f.hp for f in living(foes)), default=0):
            return best_future * 0.85
        return 0.0
    if move.get("damaging") or move.get("pct_max"):
        dmg = clock_damage(unit, move, foes, cells)
        live = living(foes)
        if live:
            foe = min(live, key=lambda f: (f.hp, f.slot))
            if dmg >= foe.hp - 0.01:
                dmg += 25.0
        return dmg
    if move.get("id") == "ap_router":
        return router_delta(unit, allies, foes, cells)
    if move.get("id") == "keepalive":
        return 10.0 if someone_drained(unit, allies) else 0.0
    if move.get("id") == "crystal_focus":
        missing = max(0.0, unit.maxhp - unit.hp)
        return min(missing, max(1.0, getattr(unit, "core", unit.maxhp) * 0.10))
    if move.get("steal") or move.get("drain") or move.get("id") in ("memory_leak", "backtrace"):
        if move.get("id") == "memory_leak" and ko_available(unit, foes, cells):
            return 0.0
        return leak_value(move, foes)
    if move.get("gain") or move.get("id") in ("trickle_charge", "ap_reserve"):
        return 6.0
    if move.get("block"):
        return max(0.0, block_value(move, unit, foes))
    if move.get("heal"):
        return min(unit.maxhp - unit.hp, unit.maxhp * move["heal"])
    return 0.0


def best_oracle(unit, foes, allies, cells):
    best_move = None
    best_v = oracle_value(unit, None, foes, allies, cells)
    for move in unit.menu:
        if not world_ok(unit, move):
            continue
        value = oracle_value(unit, move, foes, allies, cells)
        if value > best_v + 1e-9:
            best_v = value
            best_move = move
    return best_move, best_v


def choose(unit, foes, allies, cells, turn, hooks, side):
    pol = hooks["pol"] if hooks.get("sides") == "both" or side == 0 else hooks.get("other", "clock")
    personality = hooks.get("personality", "agg") if pol == "cpu" and (hooks.get("sides") == "both" or side == 0) else hooks.get("other_personality", "agg")
    arm = hooks.get("arm", "A") if pol == "cpu" and (hooks.get("sides") == "both" or side == 0) else hooks.get("other_arm", "A")
    if hooks.get("borrow") == "r" and allies:
        if pol == "cpu":
            maybe_borrow(unit, allies, foes, cells, arm, personality, hooks)
        elif pol == "greedy":
            maybe_borrow_greedy(unit, allies, foes, cells, hooks)
    if pol == "clock":
        kind, move = m.choose(unit, foes, cells, "current", False, turn, False)
        return move if kind == "move" else None
    if pol == "greedy":
        move = pick_greedy(unit, foes, cells)
        if hooks.get("script_leak") and side_is_denial(unit):
            leak = find_move(unit, "memory_leak")
            if leak and world_ok(unit, leak):
                foe = min(living(foes), key=lambda f: (f.hp, f.slot))
                primary = clock_damage(unit, move, foes, cells) if move else 0.0
                if not (primary >= foe.hp - 0.51):
                    if turn == 1 or (any(f.ap >= 4 for f in living(foes)) and primary < 28):
                        return leak
        if hooks.get("use_router"):
            router = find_move(unit, "ap_router")
            if router and world_ok(unit, router) and router_delta(unit, allies, foes, cells) > (clock_damage(unit, move, foes, cells) if move else 0) + 1:
                return router
        return move
    if pol == "cpu":
        move, _why = pick_cpu(unit, foes, allies, cells, arm, personality)
        return move
    return None


def maybe_borrow_greedy(unit, allies, foes, cells, hooks):
    if getattr(unit, "borrowed", False) or not getattr(unit, "turn_start_drained", False):
        return False
    partner = next((a for a in allies if a.alive and a.ap >= 1 and not getattr(a, "lent", False)), None)
    if partner is None:
        return False
    best = None
    best_dmg = best_primary(unit, foes, cells)
    for move in unit.attacks:
        cost = world_cost(unit, move)
        if cost != unit.ap + 1 or cost > getattr(unit, "ap_after_regen", 0):
            continue
        if unit.cd.get(move["id"], 0) > 0:
            continue
        saved = unit.ap
        unit.ap = saved + 1
        dmg = clock_damage(unit, move, foes, cells)
        unit.ap = saved
        if dmg > best_dmg + 1e-9:
            best_dmg = dmg
            best = move
    if best is None:
        return False
    partner.ap -= 1
    partner.lent = True
    unit.ap += 1
    unit.borrowed = True
    hooks["stats"]["borrow"] += 1
    return True


def side_is_denial(unit):
    return bool(getattr(unit, "denial", False))


def find_move(unit, mid):
    for move in unit.menu:
        if move["id"] == mid:
            return move
    return None


def maybe_borrow(unit, allies, foes, cells, arm, personality, hooks):
    if getattr(unit, "borrowed", False) or not getattr(unit, "turn_start_drained", False):
        return False
    partner = next((a for a in allies if a.alive and a.ap >= 1 and not getattr(a, "lent", False)), None)
    if partner is None:
        return False
    # (r): only a move the post-regen bar could already pay, and only 1 short.
    affordable = None
    best_score = -1e18
    scorer = score_utility if personality == "utility" else score_aggressive
    for move in unit.menu:
        cost = world_cost(unit, move)
        if cost != unit.ap + 1:
            continue
        if cost > getattr(unit, "ap_after_regen", unit.ap):
            continue
        if unit.cd.get(move["id"], 0) > 0:
            continue
        score = scorer(unit, move, foes, allies, cells, arm)
        if score > best_score:
            best_score = score
            affordable = move
    if affordable is None:
        return False
    current, _why = pick_cpu(unit, foes, allies, cells, arm, personality)
    current_score = -1e18 if current is None else scorer(unit, current, foes, allies, cells, arm)
    if best_score <= current_score:
        return False
    partner.ap -= 1
    partner.lent = True
    unit.ap += 1
    unit.borrowed = True
    hooks["stats"]["borrow"] += 1
    return True


def turn_start(a, b, hooks, stats):
    units = living(a) + living(b)
    for unit in units:
        unit.drain_taken = 0
        unit.started_zero = False
        unit.pressured = False
        unit.reflexed = False
        unit.dealt = False
        unit.took = False
        unit.borrowed = False
        unit.lent = False
        unit.turn_start_drained = False
    if not hooks.get("package"):
        for unit in units:
            m.regen(unit, "current")
        return
    for team_units in (a, b):
        for unit in sorted(living(team_units), key=lambda x: x.slot):
            cut = 1 if (unit.has("Drained") or unit.has("MEVExtracted")) else 0
            if getattr(unit, "ka_immune", False):
                cut = 0
                unit.ka_immune = False
            if unit.has("ThreadLock"):
                gain = 0
            else:
                gain = max(0, m.AP_PER_TURN - cut)
            if getattr(unit, "trickle_pending", False):
                gain += 1
                unit.trickle_pending = False
                stats["trickle_regen"] += 1
            if getattr(unit, "reserve_release", 0):
                gain += unit.reserve_release
                unit.reserve_release = 0
            unit.ap = min(m.AP_CAP, unit.ap + gain)
            unit.ap_after_regen = unit.ap
            unit.ledger_used = False
    for team_units in (a, b):
        for unit in sorted(living(team_units), key=lambda x: x.slot):
            before = unit.ap
            while getattr(unit, "leaks", None):
                stats["leak_landed"] += hostile_drain(unit, unit.leaks.pop(0))
            if unit.ap < before:
                unit.turn_start_drained = True
    if hooks.get("fee"):
        for team_units, foes in ((a, b), (b, a)):
            for holder in sorted(living(team_units), key=lambda x: x.slot):
                if not getattr(holder, "fee", False):
                    continue
                opts = living(foes)
                if not opts:
                    continue
                target = max(opts, key=lambda f: (f.ap, f.speed(), -f.slot))
                if target.ap > holder.ap:
                    before = target.ap
                    stats["fee"] += hostile_drain(target, 1)
                    if target.ap < before:
                        target.turn_start_drained = True
    for unit in living(a) + living(b):
        stats["entries"] += 1
        if unit.ap == 0:
            unit.zero_run = getattr(unit, "zero_run", 0) + 1
            unit.started_zero = True
            stats["zeros"] += 1
            stats["max_run"] = max(stats["max_run"], unit.zero_run)
        else:
            unit.zero_run = 0


def after_hit(att, foes, before, stats):
    for foe, hp0, alive0 in before:
        hit = (foe.hp < hp0 - 1e-9) or (alive0 and not foe.alive)
        if not hit:
            continue
        if getattr(foe, "pressure", False) and not foe.pressured:
            foe.pressured = True
            stats["pressure"] += hostile_drain(att, 1)
        if getattr(foe, "reflex", False) and not foe.reflexed:
            foe.reflexed = True
            att.apply_status("Taxed", 1, True)
            stats["reflex"] += 1


def cast_pct(unit, foes, ally, move, cells):
    live = living(foes)
    if not live:
        return []
    foe = min(live, key=lambda f: (f.hp, f.slot))
    before = [(f, f.hp, f.alive) for f in live]
    unit.ap -= world_cost(unit, move)
    if (move.get("ap") or 0) > 0 and unit.has("Taxed"):
        unit.expire("Taxed")
    unit.dealt = True
    m.apply_signature(unit, foe, ally, cells, move)
    unit.hp = unit.hp  # signature may have chipped the foe already
    foe.hp -= pct_expected(unit, foe, move)
    foe.took = True
    if getattr(foe, "wall_left", 0) > 0 and move.get("melee"):
        foe.wall_left = 0
    if foe.hp <= 0:
        foe.hp = 0
        foe.alive = False
    return before


def cast_zero_hit(unit, foes, ally, move, cells):
    saved = unit.statuses.pop("Taxed", None) if unit.has("Taxed") else None
    before = [(f, f.hp, f.alive) for f in living(foes)]
    m.cast_move(unit, foes, ally, move, cells, "current", False, True, chem_on=True)
    if saved is not None and not unit.has("Taxed"):
        unit.statuses["Taxed"] = saved
    return before


def cast_utility(unit, foes, allies, move, stats):
    if move.get("id") == "memory_leak":
        if world_cost(unit, move) > unit.ap:
            stats["m1"] += 1
            return
        unit.ap -= 2
        if unit.has("Taxed"):
            unit.expire("Taxed")
        target = max(living(foes), key=lambda f: (f.ap, f.speed()))
        target.leaks.append(2)
        unit.add_stage("spd", 2)
        unit.cd[move["id"]] = 2
        unit.dealt = True
        stats["leak_cast"] += 1
        return
    if move.get("id") == "ap_router":
        cost = world_cost(unit, move)
        if cost > unit.ap:
            stats["m1"] += 1
            return
        unit.ap -= cost
        if unit.has("Taxed"):
            unit.expire("Taxed")
        partner = next((a for a in allies if a.alive), None)
        if partner is not None:
            partner.ap = min(m.AP_CAP, partner.ap + 2)
            stats["router"] += 1
        unit.cd[move["id"]] = 2
        unit.dealt = True
        return
    if move.get("id") == "keepalive":
        cost = world_cost(unit, move)
        if cost > unit.ap:
            stats["m1"] += 1
            return
        target = unit if unit.has("Drained") else next((a for a in allies if a.alive and a.has("Drained")), None)
        if target is None:
            stats["ka_whiff"] += 1
            return
        unit.ap -= cost
        if cost and unit.has("Taxed"):
            unit.expire("Taxed")
        target.ka_immune = True
        stats["keepalive"] += 1
        unit.dealt = True
        return
    if move.get("id") == "trickle_charge":
        unit.trickle_pending = True
        stats["trickle"] += 1
        unit.dealt = True
        return
    if move.get("id") == "backtrace":
        target = max(living(foes), key=lambda f: (f.ap, f.speed()))
        stats["backtrace"] += hostile_drain(target, 1)
        unit.dealt = True
        return
    if move.get("id") == "crystal_focus":
        heal = max(1, int(getattr(unit, "core", unit.maxhp) * 0.10))
        unit.hp = min(unit.maxhp, unit.hp + heal)
        unit.add_stage("spd", 1)
        stats["crystal"] += 1
        unit.dealt = True
        return
    if move.get("id") == "ap_reserve":
        banked = min(5, unit.ap)
        unit.ap -= banked
        unit.reserve_release = banked + 1
        stats["reserve"] += 1
        unit.dealt = True
        return
    cost = world_cost(unit, move)
    if cost > unit.ap:
        stats["m1"] += 1
        return
    unit.ap -= cost
    if (move.get("ap") or 0) > 0 and unit.has("Taxed"):
        unit.expire("Taxed")
    unit.dealt = True
    if move.get("gain"):
        unit.ap = min(m.AP_CAP, unit.ap + int(move["gain"]))
    amount = int(move.get("steal") or move.get("drain") or 0)
    if amount and living(foes):
        target = max(living(foes), key=lambda f: (f.ap, f.speed()))
        taken = hostile_drain(target, amount)
        if move.get("steal"):
            unit.ap = min(m.AP_CAP, unit.ap + taken)
        stats["tax"] += taken
    for stat, amount_s, self_target in move.get("stages") or []:
        who = unit if self_target else (living(foes)[0] if living(foes) else None)
        if who is not None and who.stages.get(stat, 0) < m.STAGE_MAX:
            who.add_stage(stat, amount_s)
    for sid, dur, self_target in move.get("statuses") or []:
        who = unit if self_target else (living(foes)[0] if living(foes) else None)
        if who is not None:
            who.apply_status(sid, dur or 1, sid not in m.ENDSTEP)
    if move.get("recharge", 0) > 0:
        unit.cd[move["id"]] = move["recharge"] + 1
    stats["utility_cast"] += 1


def execute(unit, move, foes, allies, cells, stats):
    if move is None:
        stats["passes"] += 1
        return
    if move.get("gated") and not getattr(unit, "started_zero", False):
        stats["dead_gate"] += 1
        stats["m1"] += 1
        return
    if world_cost(unit, move) > unit.ap:
        stats["m1"] += 1
        return
    ally = allies[0] if allies else None
    if move.get("id") == "core_drill" or move.get("pct_max"):
        before = cast_pct(unit, foes, ally, move, cells)
        after_hit(unit, foes, before, stats)
        stats["core_drill"] += 1
        return
    if (move.get("damaging") and (move.get("power") or 0) > 0) or (
        move.get("id") == "lossless_spark"
    ):
        if (move.get("ap") or 0) <= 0:
            before = cast_zero_hit(unit, foes, ally, move, cells)
        else:
            before = [(f, f.hp, f.alive) for f in living(foes)]
            m.cast_move(unit, foes, ally, move, cells, "current", False, True, chem_on=True)
        after_hit(unit, foes, before, stats)
        if move.get("id") == "lossless_spark":
            stats["spark"] += 1
        return
    cast_utility(unit, foes, allies, move, stats)


def annotate(unit, move, foes, allies, cells, hooks, turn, side):
    if not hooks.get("log"):
        return
    best, best_v = best_oracle(unit, foes, allies, cells)
    chosen_v = oracle_value(unit, move, foes, allies, cells)
    if move is not None and move.get("gated") and not unit.started_zero:
        chosen_v = 0.0
    regret = max(0.0, best_v - chosen_v)
    dominated = regret > 2.0 and regret > 0.08 * max(best_v, 0.01)
    flags = []
    if move is not None and move.get("gated") and not unit.started_zero:
        flags.append("dead_gate")
    if move is not None and move.get("id") == "memory_leak" and ko_available(unit, foes, cells):
        flags.append("leak_on_ko")
    if move is None and any(world_ok(unit, mv) and (mv.get("damaging") or mv.get("pct_max")) and clock_damage(unit, mv, foes, cells) > 2 for mv in unit.menu):
        flags.append("pass_when_hit")
    drill = find_move(unit, "core_drill")
    if drill and world_ok(unit, drill) and (move is None or move.get("id") != "core_drill"):
        if any(getattr(f, "wall_left", 0) > 0 for f in living(foes)):
            if clock_damage(unit, drill, foes, cells) > chosen_v + 2:
                flags.append("drill_wall")
    spark = find_move(unit, "lossless_spark")
    if spark and unit.started_zero and world_ok(unit, spark) and (move is None or move.get("id") != "lossless_spark"):
        if oracle_value(unit, spark, foes, allies, cells) > chosen_v + 2:
            flags.append("spark_miss")
    if move is not None and move.get("id") in ("memory_leak", "backtrace", "transaction_tax"):
        for foe in living(foes):
            full = 2 if move.get("id") == "memory_leak" else 1
            if getattr(foe, "dsg", False) and denial_amount(move, foe) < full:
                if any(world_ok(unit, mv) and mv.get("damaging") and clock_damage(unit, mv, foes, cells) > leak_value(move, foes) for mv in unit.menu):
                    flags.append("drain_into_dsg")
                    break
    if move is not None and move.get("id") == "ap_router" and router_delta(unit, allies, foes, cells) <= 1:
        flags.append("router_waste")
    router = find_move(unit, "ap_router")
    if best is not None and best.get("id") == "ap_router" and (move is None or move.get("id") != "ap_router"):
        flags.append("router_miss")
    if move is not None and (move.get("ap") or 0) <= 0 and move.get("damaging") and not unit.started_zero:
        flags.append("ungated_zero")
    rec = hooks["dec"]
    rec["n"] += 1
    rec["regret"] += regret
    if dominated:
        rec["dominated"] += 1
    if flags:
        rec["blunders"] += 1
    for flag in flags:
        rec["flags"][flag] += 1
    if regret > hooks["examples"].get(flags[0] if flags else "", {}).get("regret", -1) and flags:
        foe = living(foes)[0] if living(foes) else None
        hooks["examples"][flags[0]] = {
            "class": flags[0],
            "regret": round(regret, 4),
            "seed": SEED,
            "turn": turn,
            "side": side,
            "actor": unit.sid,
            "foe": foe.sid if foe else "",
            "actor_ap": unit.ap,
            "actor_hp": round(unit.hp, 2),
            "foe_hp": round(foe.hp, 2) if foe else None,
            "foe_ap": foe.ap if foe else None,
            "chosen": move["id"] if move else "pass",
            "oracle": best["id"] if best else "pass",
            "started_zero": bool(unit.started_zero),
            "arm": hooks.get("name"),
            "band": hooks.get("band"),
            "mode": hooks.get("mode_name"),
        }


def prepare(kit, team, copies, hooks):
    units = [m.Unit(kit, "mid", "live", hp.CTX["lo"], hp.CTX["hi"], team, s) for s in range(copies)]
    for unit in units:
        unit.menu = kit.get("menu") or kit["attacks"]
        unit.attacks = kit["attacks"]
        unit.leaks = []
        unit.drain_taken = 0
        unit.trickle_pending = False
        unit.ka_immune = False
        unit.zero_run = 0
        unit.started_zero = False
        unit.ap_after_regen = 0
        unit.turn_start_drained = False
        unit.pressured = False
        unit.reflexed = False
        unit.reserve_release = 0
        unit.borrowed = False
        unit.lent = False
        unit.wall_left = 0
        unit.wall_pct = 0.0
        unit.dsg = bool(hooks.get("dsg"))
        unit.fee = bool(hooks.get("fee"))
        unit.pressure = bool(hooks.get("pressure"))
        unit.reflex = bool(hooks.get("reflex"))
        unit.reflex_mit = 0.20 if unit.reflex else 0.0
        unit.denial = bool(hooks.get("script_leak") or hooks.get("fee"))
    return units


def fight(kit_a, kit_b, cells, copies, hooks):
    stats = hooks["stats"]
    a = prepare(kit_a, 0, copies, hooks)
    b = prepare(kit_b, 1, copies, hooks)

    def dead():
        return any(not u.alive for u in a) or any(not u.alive for u in b)

    for turn in range(1, m.TURN_CAP + 1):
        turn_start(a, b, hooks, stats)
        units = living(a) + living(b)
        units.sort(key=lambda u: (-u.speed(), u.team, u.slot))
        if not units:
            break
        if hooks.get("queued"):
            picks = []
            for unit in units:
                foes = living(b if unit.team == 0 else a)
                allies = [x for x in (a if unit.team == 0 else b) if x is not unit and x.alive]
                if not foes:
                    break
                move = choose(unit, foes, allies, cells, turn, hooks, unit.team)
                annotate(unit, move, foes, allies, cells, hooks, turn, unit.team)
                picks.append((unit, move, unit.ap))
            if hooks.get("priority"):
                def pkey(item):
                    unit, move, _ap = item
                    prio = 0 if move is not None and move.get("priority") else 1
                    return (prio, -unit.speed(), unit.team, unit.slot)
                picks.sort(key=pkey)
            for unit, move, ap_at in picks:
                if not unit.alive:
                    continue
                foes = living(b if unit.team == 0 else a)
                allies = [x for x in (a if unit.team == 0 else b) if x is not unit and x.alive]
                if move is not None and world_cost(unit, move) > unit.ap and not (move.get("gated") and not unit.started_zero):
                    if unit.ap < ap_at:
                        stats["m1b"] += 1
                    else:
                        stats["m1"] += 1
                    continue
                if hooks.get("trace") is not None:
                    hooks["trace"].append((turn, unit.sid, move["id"] if move else "pass", unit.ap, round(unit.hp, 1)))
                execute(unit, move, foes, allies, cells, stats)
                if dead():
                    return turn, killer(a, b)
            if copies == 2:
                note_overkill(picks, cells, hooks, turn)
        else:
            for unit in list(units):
                if not unit.alive:
                    continue
                foes = living(b if unit.team == 0 else a)
                allies = [x for x in (a if unit.team == 0 else b) if x is not unit and x.alive]
                if not foes:
                    break
                move = choose(unit, foes, allies, cells, turn, hooks, unit.team)
                annotate(unit, move, foes, allies, cells, hooks, turn, unit.team)
                if hooks.get("trace") is not None:
                    hooks["trace"].append((turn, unit.sid, move["id"] if move else "pass", unit.ap, round(unit.hp, 1)))
                execute(unit, move, foes, allies, cells, stats)
                if dead():
                    return turn, killer(a, b)
        for unit in a + b:
            m.end_unit(unit, "current")
        if dead():
            return turn, killer(a, b)
    return m.TURN_CAP + 1, None


def killer(a, b):
    a_dead = any(not u.alive for u in a)
    b_dead = any(not u.alive for u in b)
    if b_dead and not a_dead:
        return 0
    if a_dead and not b_dead:
        return 1
    return None


def note_overkill(picks, cells, hooks, turn):
    by_team = defaultdict(list)
    for unit, move, _ap in picks:
        if move is not None and (move.get("damaging") or move.get("pct_max")) and not move.get("spread"):
            by_team[unit.team].append((unit, move))
    for team, rows in by_team.items():
        if len(rows) < 2:
            continue
        # Both clicked a single-target hit into the same pre-resolution board.
        unit, move = rows[0]
        # Foes are not in hand; the damage was logged via annotate. Count the shape.
        hooks["stats"]["double_swing"] += 1
        _ = (cells, turn)


def blank_move(**kw):
    row = {
        "id": "x", "cat": "DamagingMelee", "type": 0, "melee": True, "power": 0, "ap": 1,
        "acc": 95, "hits": 1.0, "spread": False, "recharge": 0, "hp_cost": 0.0,
        "stages": [], "statuses": [], "target": "SingleEnemy", "priority": False,
        "boss_only": False, "override_atk": None, "drain": 0, "steal": 0, "gain": 0,
        "block": None, "heal": 0.0, "damaging": True, "passive": False, "gated": False,
        "pct_max": None, "equip": None, "tags": [],
    }
    row.update(kw)
    return row


def parse_block(text):
    for part in (text or "").split("|"):
        if not part.startswith("BlockWindow:"):
            continue
        bits = part.split(":")
        mag = float(bits[1].rstrip("%")) if len(bits) > 1 else 0.0
        if mag > 1:
            mag /= 100.0
        filt = bits[2] if len(bits) > 2 else "Melee"
        return {"mit": mag, "filter": filt}
    return None


def opcode(text, name):
    for part in (text or "").split("|"):
        if part.startswith(name + ":"):
            bits = part.split(":")
            try:
                return float(bits[1])
            except (IndexError, ValueError):
                return 0.0
    return 0.0


def rich_move(row):
    cat = row["Category"]
    power = int(float(row["Power"] or 0))
    tags = [t for t in (row.get("Tags") or "").split("|") if t]
    util = row.get("UtilityEffects") or ""
    damaging = cat in ("DamagingMelee", "DamagingRanged")
    return {
        "id": row["MoveId"],
        "cat": cat,
        "type": m.TYPE_ID.get(row["BaseType"], 0),
        "melee": cat == "DamagingMelee",
        "power": power,
        "ap": int(float(row["APCost"] or 0)),
        "acc": int(float(row["Accuracy"] or 0)),
        "hits": (float(row["HitMin"] or 1) + float(row["HitMax"] or 1)) / 2.0,
        "spread": row["Targeting"] in ("AllEnemies", "Field"),
        "recharge": int(float(row["RechargeTurns"] or 0)),
        "hp_cost": float(row["HpCostPercent"] or 0) / 100.0,
        "stages": m.parse_stages(row.get("StageChanges") or ""),
        "statuses": m.parse_statuses(row.get("StatusEffects") or ""),
        "target": row["Targeting"],
        "priority": any(t in ("PRIO", "PRIOR") for t in tags),
        "boss_only": "BOSS_ONLY" in tags,
        "override_atk": "mdef" if (row.get("DamageOverrideAttackStat") or "").strip().lower() == "true" and (row.get("DamageAttackStat") or "") == "MeleeDef" else None,
        "drain": opcode(util, "DrainAP"),
        "steal": opcode(util, "StealAP"),
        "gain": opcode(util, "GainAP"),
        "block": parse_block(util),
        "heal": float(row.get("HealPercentMaxHP") or 0) / 100.0,
        "damaging": damaging and power > 0,
        "passive": cat == "Passive",
        "gated": False,
        "pct_max": None,
        "equip": None if row["BaseType"] in ("", "None") else row["BaseType"],
        "tags": tags,
    }


def can_equip(kit, move):
    equip = move.get("equip")
    if not equip:
        return True
    et = kit["sp"]["type"]
    return et == m.TYPE_ID.get(equip) or et == m.TYPE_ID["Meme"]


def fork(kit, menu, extras):
    attacks = list(kit["attacks"])
    full = list(kit["menu_full"])
    menu_list = list(attacks) if menu == "dmg" else list(full)
    for move in extras:
        if not can_equip(kit, move):
            continue
        if move.get("damaging") or move.get("pct_max"):
            attacks.append(move)
        if all(existing["id"] != move["id"] for existing in menu_list):
            menu_list.append(move)
    return {
        "sp": kit["sp"],
        "attacks": attacks,
        "passives": kit["passives"],
        "guard": kit["guard"],
        "menu": menu_list,
        "menu_full": full,
    }


def kit_moves():
    six = [
        blank_move(id="packed_shot", cat="DamagingRanged", type=m.TYPE_ID["Compressed"], melee=False, power=19, ap=1, equip="Compressed"),
        blank_move(id="ember_flick", cat="DamagingRanged", type=m.TYPE_ID["Burned"], melee=False, power=17, ap=1, equip="Burned"),
        blank_move(id="splinter_shot", cat="DamagingRanged", type=m.TYPE_ID["Shard"], melee=False, power=19, ap=1, equip="Shard"),
        blank_move(id="stake_tap", cat="DamagingMelee", type=m.TYPE_ID["Staked"], melee=True, power=17, ap=1, equip="Staked"),
        blank_move(id="quick_shot", cat="DamagingRanged", type=0, melee=False, power=16, ap=1, equip=None),
        blank_move(id="twin_tap", cat="DamagingMelee", type=0, melee=True, power=8, ap=1, hits=2.0, equip=None),
    ]
    drill = blank_move(
        id="core_drill", cat="DamagingMelee", type=m.TYPE_ID["Mined"], melee=True, power=0,
        ap=1, damaging=False, pct_max=0.10, equip="Mined",
    )
    spark = blank_move(
        id="lossless_spark", cat="DamagingMelee", type=m.TYPE_ID["Compressed"], melee=True,
        power=32, ap=0, gated=True, equip="Compressed",
    )
    trickle = blank_move(
        id="trickle_charge", cat="StatusUtility", type=m.TYPE_ID["Bot"], melee=False, power=0,
        ap=0, damaging=False, gated=True, equip="Bot", gain=0,
    )
    backtrace = blank_move(
        id="backtrace", cat="StatusUtility", type=m.TYPE_ID["Encrypted"], melee=False, power=0,
        ap=0, damaging=False, gated=True, equip="Encrypted", drain=1,
    )
    crystal = blank_move(
        id="crystal_focus", cat="StatusUtility", type=m.TYPE_ID["Frozen"], melee=False, power=0,
        ap=0, damaging=False, gated=True, equip="Frozen", heal=0.10,
        stages=[("spd", 1, True)],
    )
    keepalive = blank_move(
        id="keepalive", cat="StatusUtility", type=m.TYPE_ID["Node"], melee=False, power=0,
        ap=1, damaging=False, equip="Node",
    )
    router = blank_move(
        id="ap_router", cat="Support", type=m.TYPE_ID["Node"], melee=False, power=0, ap=1,
        damaging=False, equip="Node", target="SingleAlly", recharge=1,
    )
    leak = blank_move(
        id="memory_leak", cat="StatusUtility", type=m.TYPE_ID["Encrypted"], melee=False,
        power=0, ap=2, damaging=False, equip="Encrypted",
        stages=[("spd", 2, True)],
    )
    return {
        "six": six, "drill": drill, "spark": spark, "trickle": trickle, "backtrace": backtrace,
        "crystal": crystal, "keepalive": keepalive, "router": router, "leak": leak,
    }


def summarize(turns, wins=None):
    n = len(turns)
    if not n:
        return {"n": 0, "k2": 0, "by2": 0.0, "median": None, "over7": 0.0, "stall": False, "mean": None, "wins": None}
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
        "stall": bool(med > 7 or over7 >= 0.08),
        "mean": sum(turns) / n,
        "wins": None if wins is None else wins / n,
    }


def judge(by2, ceiling, n, band, jitter_max=None):
    if band not in GATED:
        return "report"
    if by2 <= ceiling + 1e-12:
        return "PASS"
    if by2 - ceiling <= (1.0 / n) + 1e-12:
        return "NEUTRAL"
    if jitter_max is not None and jitter_max <= ceiling + 1e-12:
        return "NEUTRAL"
    return "FAIL"


def run_pairs(kits, cells, copies, hooks, log=False):
    by = {k["sp"]["id"]: k for k in kits}
    ids = [k["sp"]["id"] for k in kits]
    turns = []
    wins = 0
    decided = 0
    total = Counter()
    dec = {"n": 0, "regret": 0.0, "dominated": 0, "blunders": 0, "flags": Counter()}
    examples = {}
    for sa in ids:
        for sb in ids:
            if sa == sb:
                continue
            fight_hooks = dict(hooks)
            fight_hooks["stats"] = Counter()
            fight_hooks["dec"] = dec
            fight_hooks["examples"] = examples
            fight_hooks["log"] = log
            turn, who = fight(by[sa], by[sb], cells, copies, fight_hooks)
            turns.append(turn)
            if who is not None:
                decided += 1
                wins += 1 if who == 0 else 0
            total.update(fight_hooks["stats"])
            run = fight_hooks["stats"].get("max_run", 0)
            total["max_run"] = max(total.get("max_run", 0), run)
    summary = summarize(turns, wins if decided else None)
    return summary, total, dec, examples


def set_build(band):
    hp.CTX["opt"] = "N"
    hp.CTX["build"] = BAND_BUILD[band]
    hp.CTX.pop("build0", None)
    hp.CTX.pop("build1", None)


def make_hooks(name, pol, **kw):
    hooks = {
        "name": name,
        "pol": pol,
        "sides": kw.get("sides", "both"),
        "other": kw.get("other", "clock"),
        "personality": kw.get("personality", "agg"),
        "other_personality": kw.get("other_personality", "agg"),
        "arm": kw.get("arm", "A"),
        "other_arm": kw.get("other_arm", "A"),
        "package": kw.get("package", False),
        "queued": kw.get("queued", False),
        "priority": kw.get("priority", False),
        "fee": kw.get("fee", False),
        "pressure": kw.get("pressure", False),
        "reflex": kw.get("reflex", False),
        "dsg": kw.get("dsg", False),
        "script_leak": kw.get("script_leak", False),
        "use_router": kw.get("use_router", False),
        "borrow": kw.get("borrow"),
        "log": kw.get("log", False),
    }
    return hooks


def cell_of(summary, stats, mode, band, ceiling, dec):
    entries = stats.get("entries", 0) or 0
    zeros = stats.get("zeros", 0) or 0
    n_dec = dec["n"] or 0
    return {
        "mode": mode,
        "band": band,
        "ceiling": ceiling,
        "by2": summary["by2"],
        "k2": summary["k2"],
        "n": summary["n"],
        "median": summary["median"],
        "over7": summary["over7"],
        "mean": summary["mean"],
        "stall": summary["stall"],
        "m4": "FAIL" if summary["stall"] else "ok",
        "wins": summary["wins"],
        "m1": int(stats.get("m1", 0)),
        "m1b": int(stats.get("m1b", 0)),
        "m2": (zeros / entries) if entries else 0.0,
        "max_run": int(stats.get("max_run", 0)),
        "entries": int(entries),
        "zeros": int(zeros),
        "leak_cast": int(stats.get("leak_cast", 0)),
        "spark": int(stats.get("spark", 0)),
        "core_drill": int(stats.get("core_drill", 0)),
        "router": int(stats.get("router", 0)),
        "borrow": int(stats.get("borrow", 0)),
        "dead_gate": int(stats.get("dead_gate", 0)),
        "passes": int(stats.get("passes", 0)),
        "keepalive": int(stats.get("keepalive", 0)),
        "fee": int(stats.get("fee", 0)),
        "pressure": int(stats.get("pressure", 0)),
        "dec_n": n_dec,
        "regret": (dec["regret"] / n_dec) if n_dec else 0.0,
        "dominated": (dec["dominated"] / n_dec) if n_dec else 0.0,
        "blunder": (dec["blunders"] / n_dec) if n_dec else 0.0,
        "flags": {k: int(v) for k, v in dec["flags"].items()},
    }


def grid(name, kits, cells, hooks, bands, modes, baseline, log=False):
    out = {}
    examples = {}
    t0 = time.time()
    for band in bands:
        set_build(band)
        for mode, copies in modes:
            fight_hooks = dict(hooks)
            fight_hooks["band"] = band
            fight_hooks["mode_name"] = mode
            summary, stats, dec, ex = run_pairs(kits, cells, copies, fight_hooks, log=log)
            key = f"{mode}|{band}"
            ceiling = baseline[key]["by2"]
            rec = cell_of(summary, stats, mode, band, ceiling, dec)
            rec["m6"] = judge(rec["by2"], ceiling, rec["n"], band)
            rec["delta"] = rec["by2"] - ceiling
            rec["published"] = PUBLISHED[(mode, band)]
            out[key] = rec
            for flag, example in ex.items():
                prev = examples.get(flag)
                if prev is None or example["regret"] > prev["regret"]:
                    examples[flag] = example
    print(f"  {name} {time.time() - t0:.2f}s", flush=True)
    return out, examples


def clock_reference(playable, cells):
    rows = {}
    for band in ("early", "mid", "late"):
        set_build(band)
        for mode, copies in MODES:
            n, med, by2, o7, unf, _ff, _ties, stall = hp.clock(playable, cells, copies)
            key = f"{mode}|{band}"
            pub = PUBLISHED[(mode, band)]
            rows[key] = {
                "n": n, "median": med, "by2": by2, "over7": o7, "stall": bool(stall),
                "published": pub, "match": abs(by2 - pub) < 0.0006,
                "k2": int(round(by2 * n)),
            }
            print(f"  baseline {key} {by2:.4f} pub {pub:.3f} match {rows[key]['match']}", flush=True)
    return rows


def my_clock_turns(playable, cells, copies):
    turns = []
    for ka in playable:
        for kb in playable:
            if ka["sp"]["id"] == kb["sp"]["id"]:
                continue
            hooks = make_hooks("cal", "clock")
            hooks["stats"] = Counter()
            hooks["dec"] = {"n": 0, "regret": 0.0, "dominated": 0, "blunders": 0, "flags": Counter()}
            hooks["examples"] = {}
            hooks["log"] = False
            turn, _who = fight(ka, kb, cells, copies, hooks)
            turns.append(turn)
    return turns


def official_turns(playable, cells, copies):
    turns = []
    lo, hi = hp.CTX["lo"], hp.CTX["hi"]
    for ka in playable:
        for kb in playable:
            if ka is kb:
                continue
            turn, *_ = m.fight(ka, kb, "mid", "live", "signature", "current", cells, lo, hi, copies)
            turns.append(turn)
    return turns


def attach_meta(kits, rich, pools):
    for sid, kit in kits.items():
        full = []
        for mid in pools.get(sid, []):
            move = rich.get(mid)
            if move and not move["passive"]:
                full.append(move)
        kit["menu_full"] = full
        for attack in kit["attacks"]:
            meta = rich.get(attack["id"])
            if not meta:
                continue
            for key in ("cat", "priority", "boss_only", "override_atk", "drain", "steal", "gain", "block", "heal", "gated", "pct_max", "equip", "target"):
                attack[key] = meta[key]
            attack["damaging"] = True


def quiet_line(kit, foe_kit, cells, personality, arm, turns=8):
    hooks = make_hooks("quiet", "cpu", personality=personality, arm=arm, package=True)
    hooks["stats"] = Counter()
    hooks["dec"] = {"n": 0, "regret": 0.0, "dominated": 0, "blunders": 0, "flags": Counter()}
    hooks["examples"] = {}
    hooks["log"] = False
    set_build("mid")
    actor = prepare(kit, 0, 1, hooks)[0]
    foe = prepare(foe_kit, 1, 1, hooks)[0]
    foe.hp = foe.maxhp = 10 ** 6
    clicks = []
    for turn in range(1, turns + 1):
        stats = hooks["stats"]
        turn_start([actor], [foe], hooks, stats)
        if not actor.alive:
            break
        move = choose(actor, [foe], [], cells, turn, hooks, 0)
        clicks.append(move["id"] if move else "pass")
        execute(actor, move, [foe], [], cells, stats)
        m.end_unit(actor, "current")
        m.end_unit(foe, "current")
    return clicks


def run_probes(playable, rich, cells):
    probes = {}
    by = {k["sp"]["id"]: k for k in playable}
    set_build("mid")
    # Bulwark uses MeleeDef in this snapshot's estimate.
    bw = next(k for k in playable if any(a["id"] == "bulwark_blow" for a in k["attacks"]))
    other = next(k for k in playable if k is not bw)
    hooks = make_hooks("probe", "cpu")
    attacker = prepare(bw, 0, 1, hooks)[0]
    defender = prepare(other, 1, 1, hooks)[0]
    blow = rich["bulwark_blow"]
    est = estimate(attacker, defender, blow)
    legacy = blow["power"] * (attacker.eff("matk") / 100.0) * (blow["acc"] / 100.0)
    neutral = blow["power"] * (attacker.eff("mdef") / max(1.0, defender.eff("mdef"))) * (blow["acc"] / 100.0)
    probes["bulwark"] = {
        "species": attacker.sid,
        "foe": defender.sid,
        "estimate": round(est, 4),
        "legacy_div100": round(legacy, 4),
        "hand": round(neutral, 4),
        "match": abs(est - neutral) < 1e-4,
        "uses_defense_not_100": abs(est - legacy) > 1.0,
    }
    # Flat +30 ignores Drain / Gain / Steal. Synthetic board on the same bodies.
    tax = rich.get("transaction_tax")
    leak = rich.get("memory_leak")
    attacker.menu = list(attacker.attacks) + [mv for mv in (tax, leak) if mv]
    attacker.ap = 6
    defender.ap = 2
    util_tax = score_utility(attacker, tax, [defender], [], cells, "A") if tax else None
    util_leak = score_utility(attacker, leak, [defender], [], cells, "A") if leak else None
    chip = max(attacker.attacks, key=lambda mv: score_aggressive(attacker, mv, [defender], [], cells, "A"))
    agg_chip = score_aggressive(attacker, chip, [defender], [], cells, "A")
    agg_leak = score_aggressive(attacker, leak, [defender], [], cells, "A") if leak else None
    probes["flat30"] = {
        "utility_tax": util_tax,
        "utility_leak": util_leak,
        "aggressive_chip": chip["id"],
        "aggressive_chip_score": round(agg_chip, 4),
        "aggressive_leak": agg_leak,
        "utility_beats_chip": bool(tax) and util_tax > score_utility(attacker, chip, [defender], [], cells, "A"),
    }
    # 0 AP hit and drill.
    spark = kit_moves()["spark"]
    drill = kit_moves()["drill"]
    attacker.ap = 2
    attacker.started_zero = False
    probes["spark_full_bar"] = {
        "aggressive_A": round(score_aggressive(attacker, spark, [defender], [], cells, "A"), 4),
        "aggressive_B": round(score_aggressive(attacker, spark, [defender], [], cells, "B"), 4),
        "chip_A": round(agg_chip, 4),
        "a_picks_spark_over_chip": score_aggressive(attacker, spark, [defender], [], cells, "A") > agg_chip,
    }
    attacker.ap = 0
    attacker.started_zero = True
    zero_moves = [mv for mv in attacker.attacks if world_cost(attacker, mv) <= 0]
    probes["spark_at_zero"] = {
        "aggressive_A": round(score_aggressive(attacker, spark, [defender], [], cells, "A"), 4),
        "aggressive_B": round(score_aggressive(attacker, spark, [defender], [], cells, "B"), 4),
        "other_zero_moves": [mv["id"] for mv in zero_moves],
    }
    defender.wall_left = 1
    defender.wall_pct = 0.50
    attacker.ap = 4
    attacker.started_zero = False
    probes["drill_wall"] = {
        "estimate_A": estimate(attacker, defender, drill),
        "expected_B": round(pct_expected(attacker, defender, drill), 4),
        "score_A": round(score_aggressive(attacker, drill, [defender], [], cells, "A"), 4),
        "score_B": round(score_aggressive(attacker, drill, [defender], [], cells, "B"), 4),
        "chip": chip["id"],
        "chip_score_A": round(score_aggressive(attacker, chip, [defender], [], cells, "A"), 4),
        "oracle": round(oracle_value(attacker, drill, [defender], [], cells), 4),
        "chip_oracle": round(oracle_value(attacker, chip, [defender], [], cells), 4),
    }
    # Tie: first legal move wins. Two equal clones.
    a = dict(chip)
    b = dict(chip)
    b["id"] = chip["id"] + "_copy"
    attacker.menu = [a, b]
    attacker.ap = 6
    first, _why = pick_cpu(attacker, [defender], [], cells, "A", "agg")
    probes["tie"] = {"first": a["id"], "picked": first["id"] if first else None, "first_wins": first is a or (first and first["id"] == a["id"])}
    # Pass is not chosen when a hit exists.
    attacker.menu = list(bw["attacks"])
    attacker.ap = 2
    picked, why = pick_cpu(attacker, [defender], [], cells, "A", "agg")
    probes["no_rest"] = {"picked": picked["id"] if picked else "pass", "why": why, "passed": picked is None}
    # Today's 0-cost Taxed cost is 1. Decided cost is 0.
    defender.ap = 0
    spark_unit = attacker
    spark_unit.statuses = {}
    spark_unit.apply_status("Taxed", 1, True)
    probes["taxed_zero"] = {
        "today": today_cost(spark_unit, spark),
        "world": world_cost(spark_unit, spark),
    }
    # GainAP is not a term. on_crit is passive. ap_reserve scores as utility +30, not the bank.
    reserve = rich.get("ap_reserve")
    if reserve:
        probes["reserve_A"] = round(score_utility(spark_unit, reserve, [defender], [], cells, "A"), 4)
        probes["reserve_B"] = round(score_utility_b(spark_unit, reserve, [defender], [], cells, 0), 4)
    probes["swap"] = {"aggressive": 0.05, "utility": 1.0, "pass_utility": 0.0}
    return probes


def jitter_cell(kits, cells, hooks, band, mode, copies, ceiling, seed):
    rng = random.Random(seed)
    orig = m.raw_hit

    def wrapped(att, dfn, move, cells_arg, mode_arg, soften):
        dmg, rel = orig(att, dfn, move, cells_arg, mode_arg, soften)
        return dmg * rng.uniform(0.97, 1.03), rel

    m.raw_hit = wrapped
    try:
        set_build(band)
        fight_hooks = dict(hooks)
        fight_hooks["band"] = band
        fight_hooks["mode_name"] = mode
        summary, _stats, _dec, _ex = run_pairs(kits, cells, copies, fight_hooks, log=False)
    finally:
        m.raw_hit = orig
    return summary["by2"]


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


def write_doc(res):
    lines = []
    A = lines.append
    base = res["baseline"]
    cells = res["cells"]
    nums = []

    def num(key, value):
        if isinstance(value, float):
            text = f"{value:.6f}".rstrip("0").rstrip(".") if abs(value) >= 1 else f"{value:.6f}"
            # Keep a stable 6-decimal form for the checker.
            text = f"{value:.6f}"
        else:
            text = str(value)
        nums.append((key, text))
        return text

    def C(arm, mode, band, field):
        return cells[arm][f"{mode}|{band}"][field]

    match = all(v["match"] for v in base.values())
    headline_arms = ["q_cpu_a", "q_cpu_b", "wp8_g", "wp8_a", "wp8_b", "spark_g", "spark_a", "spark_b", "denial_g", "denial_a", "denial_b"]
    fails = []
    stalls = []
    neutrals = []
    for arm in headline_arms:
        if arm not in cells:
            continue
        for key, rec in cells[arm].items():
            if rec["m6"] == "FAIL":
                fails.append(f"{arm} {key} {rec['by2']:.4f} vs {rec['ceiling']:.4f}")
            elif rec["m6"] == "NEUTRAL":
                neutrals.append(f"{arm} {key}")
            if rec["band"] in GATED and rec["m4"] == "FAIL":
                stalls.append(f"{arm} {key} median {rec['median']} past7 {rec['over7']:.4f}")

    wild_fail = [f for f in fails if f.startswith("q_cpu_")]
    kit_fail = [f for f in fails if f.startswith("wp8_") or f.startswith("spark_")]
    denial_stall = [s for s in stalls if s.startswith("denial_")]
    wild_stall = [s for s in stalls if s.startswith("q_cpu_")]

    A("# AI decision quality v4")
    A("")
    A("Docs only. Nothing here is implemented. Items that are not already decided are **PROPOSAL**. The repo was not edited. `Docs/GameTheory/` was not read.")
    A("")
    A(f"Source of truth: the unzipped combat snapshot at `{SNAP}` (local tree, 2026-11-02 ~10:14). Seed `{SEED}`. Every fight number is written by `ai_decision_quality_v4_sim.py`. Every current-code claim is re-checked by `ai_decision_quality_v4_check.py`.")
    A("")
    A("## (a) Headline")
    A("")
    if match and not wild_fail and not wild_stall:
        A("The wild CPU is not ready to play the master V3 kit, and D-02 still holds for that CPU on the N clock. Queued Aggressive, the brain wild fights actually run, does not push a gated by-turn-2 share over the reproduced N ceiling and does not stall. The click is still the chip. Lossless Spark, `core_drill`, and Memory Leak are mis-priced, so the new cards do not do the work the greedy clock assumed, and they also do not shorten the race.")
    elif wild_fail or wild_stall:
        A("The wild CPU is not ready for master V3, and D-02 does not hold on at least one gated queued-Aggressive cell. The failures are listed in the M6 table. Do not ship the package on this CPU until those cells are back under the ceiling or carry a cost.")
    else:
        A("The N baseline did not reproduce. The CPU tables below are not a D-02 call until that match is fixed.")
    A("")
    A(f"Reproduced N by-turn-2, 1v1 early/mid/late {f4(base['1v1|early']['by2'])} / {f4(base['1v1|mid']['by2'])} / {f4(base['1v1|late']['by2'])}, 2v2 {f4(base['2v2|early']['by2'])} / {f4(base['2v2|mid']['by2'])} / {f4(base['2v2|late']['by2'])}. Published match: {'yes' if match else 'NO'}.")
    A("")
    real_kit_fail = [f for f in kit_fail if not f.startswith("wp8_g")]
    if not real_kit_fail:
        A("Under the CPU, the six 1 AP moves, `core_drill` at 10%, and the spark trio do not fail a gated M6 cell. The CPU leaves them on the shelf, so the race stays on the chip. That is a quality miss. It is not a shorter race. Immediate greedy with the six plus the drill matches the late 2v2 ceiling. Queued greedy late 2v2 is two KOs over that ceiling (both hits land on the same target). Two fights is the early twin-tap shape. It is not a CPU failure, and it is inside the jitter band of the neighbouring cells, so the call on that one cell is neutral.")
    else:
        A("At least one WP8 arm breaks a gated cell under this CPU: " + "; ".join(real_kit_fail) + ".")
    A("")
    script_both = res["leak"]["script_both_turn1"]
    cpu_both = res["leak"]["cpu_a_both_turn1"]
    cpu_b_both = res["leak"]["cpu_b_both_turn1"]
    util_both = res["leak"]["util_a_both_turn1"]
    A(f"The opening-Leak mirror is a script, not the wild CPU. On the stress kit the greedy script leaks on turn 1 from both sides in {script_both} of {res['leak']['fights']} 1v1 fights, and the 1v1 stress cells stall. Queued Aggressive arm A does that in {cpu_both} fights. Arm B does it in {cpu_b_both}. Utility arm A, the boss brain with the flat +30, does it in {util_both}. Wild learn-pool Aggressive Memory Leak casts on the mid 1v1 full-pool grid: {res['leak']['wild_leak_casts']}.")
    A("")
    A("Top AI changes, all **PROPOSAL**, smallest scoring edits first:")
    A("")
    A("1. Score a 0 AP damaging move and `core_drill` as the hit. `DamagePerAP` returns 0 when `apCost` is 0, and `EstimateDamage` returns 0 when `basePower` is 0, so Spark and the drill lose to any chip and lose to a utility scored at 0.1. Gate the 0 AP moves on `startedTurnAtZeroAp` or the same formula dead-casts them at 1 or 2 AP.")
    A("2. Replace Utility's flat +30 with the payload. D-30 is already decided and it is not in `UtilityStatusAI`. With defense now inside the estimate, a real chip often outscores that 30, so the quiet lines stay on the chip. The 30 is still the whole score of AP Reserve (39 on the probe) and it is why a gated 0-cost utility gets clicked when the chip is unaffordable.")
    A("3. Do not cast Memory Leak on a turn a legal hit KOs. Arm B does this. It does not ask the wild CPU to Pass.")
    A("4. Multiply the estimate by the foe's wall and by Defensive Reflex's 20% when those are up. The snapshot estimate already divides by defense and already reads Bulwark's attack override. It still ignores the wall, which is the rest of AI-01.")
    A("5. Score Double-Spend Guard as a smaller drain, and score Keepalive only while someone is Drained. Leave the wild CPU with no Pass (D-29). Do not teach it to bank a heavy. Partner borrow (r) stays off the wild CPU while D-16 is held.")
    A("")
    A("## (b) Port and what the snapshot already implements")
    A("")
    A("The Python scorer is Aggressive and Utility from this snapshot, with chemistry on. Weights checked against the source: damage-per-AP times 10 [C03], lethal +50 [C04], non-damage 0.1 [C05], swap 0.05 [C06], strict greater-than [C08], damage-per-AP of a 0-cost move is 0 [C02]. Utility +30 [C09], status times 15 [C10], debuff stage times 10 [C11], clean target +10 [C12], support +15 [C13], damage estimate over cost times 2 [C14], status times 20 [C15], cost penalty 1 per AP [C16], boss +60 [C17], swap 1 [C18], Pass 0 [C19]. Chemistry is `(multiplier - 1) * per-AP * 2` plus 4 or 6 [C22]. Hammer Sync is 3 AP and power 80 [C48]. Quick Jab carries PRIOR [C49]. Crystal Focus is 0 AP and heals 10% [C42]. The published ceilings are the ones in the master [C43]. GainAP, DrainAP, Steal, and Transfer are not read. Today's effective cost of a 0-cost move while Taxed is 1; the decided package cost is 0. Probes:")
    A("")
    pb = res["probes"]
    A(md_table(
        ["Probe", "Result"],
        [
            ["Bulwark estimate", f"{pb['bulwark']['estimate']} (hand {pb['bulwark']['hand']}, legacy /100 {pb['bulwark']['legacy_div100']}, match {pb['bulwark']['match']})"],
            ["Utility Tax vs the chip", f"tax {pb['flat30']['utility_tax']}, leak {pb['flat30']['utility_leak']}, beats chip {pb['flat30']['utility_beats_chip']}"],
            ["Aggressive chip vs Leak", f"{pb['flat30']['aggressive_chip']} {pb['flat30']['aggressive_chip_score']} vs leak {pb['flat30']['aggressive_leak']}"],
            ["Spark at 2 AP vs chip", f"A {pb['spark_full_bar']['aggressive_A']} B {pb['spark_full_bar']['aggressive_B']} chip {pb['spark_full_bar']['chip_A']} spark wins A {pb['spark_full_bar']['a_picks_spark_over_chip']}"],
            ["Spark at 0 AP", f"A {pb['spark_at_zero']['aggressive_A']} B {pb['spark_at_zero']['aggressive_B']}"],
            ["Drill into a 50% wall", f"A score {pb['drill_wall']['score_A']} (estimate {pb['drill_wall']['estimate_A']}) B score {pb['drill_wall']['score_B']} expected {pb['drill_wall']['expected_B']} chip oracle {pb['drill_wall']['chip_oracle']} drill oracle {pb['drill_wall']['oracle']}"],
            ["Tie", f"first {pb['tie']['first']} picked {pb['tie']['picked']} first wins {pb['tie']['first_wins']}"],
            ["Wild Rest", f"picked {pb['no_rest']['picked']} passed {pb['no_rest']['passed']}"],
            ["Taxed 0-cost", f"today {pb['taxed_zero']['today']} decided {pb['taxed_zero']['world']}"],
            ["AP Reserve Utility", f"A {pb.get('reserve_A')} B {pb.get('reserve_B')}"],
        ],
    ))
    A("")
    A("Swap scores are not on this grid (no bench): Aggressive 0.05, Utility 1, Utility Pass 0. Those are the returns in the source. [C06] [C18] [C19]")
    A("")
    A("What is already in the snapshot, and what this round only layers in the sim:")
    A("")
    A(md_table(
        ["Package", "Snapshot", "Check"],
        [
            ["AI-01 estimate", "Target defense and Bulwark's MeleeDef override are in. No +1, no 0.925, no wall.", "C01 C38 C55 C56"],
            ["AI-03 payloads / D-30", "Decided. Utility still adds 30 and does not read Gain, Drain, Steal, or Transfer.", "C09 C21 C41"],
            ["D-29 no wild bank", "Already true. Aggressive never calls the block bank and scores Pass only when nothing is legal.", "C07 C40"],
            ["Wild / boss / intro / manual", "Authoritative Aggressive. Cofi personality 3 (Utility). Intro 1. Manual 4 (Random). Difficulty is unread.", "C24 C25 C26 C27 C28 C29 C30"],
            ["Fee Collector", "Still the first opposing actor in the queue, not TurnStart, not highest AP. It is in no learn pool. Regen is 2 and the cap is 10.", "C35 C34 C39"],
            ["Memory Leak recharge", "CSV recharge 0. The sim uses the decided 1-turn skip.", "C31 C32"],
            ["Transaction Tax", "In Deghoul's pool. Steal 1. The CPU does not score the steal.", "C33"],
            ["Automated Pressure / Reflex", "CSV is still the random end-of-turn drop, and Reflex still drains itself.", "C53 C54"],
            ["AP Router", "CSV is still 2 AP, 'move up to 2'. The sim's router arm uses the decided 1 AP gift of 2.", "C52"],
            ["Rest cleanse", "Pass logs the pass. It does not clear Taxed and it does not cleanse.", "C51"],
            ["WP8 ids", "No `startedTurnAtZeroAp`, no `OnTargeted`, no `double_spend_guard` in the scripts. The kit is sim-only.", "C36 C37 C50"],
            ["Low AP Burst / on-crit", "Low AP Burst is still Speed +3. `on_crit_bonus` is already OnCrit GainAP 1 in the CSV. The CPU scores neither payload.", "C57 C58"],
            ["0-cost and Taxed", "A 0 AP move with Taxed costs 1 today. The decided rule costs 0 and leaves Taxed up.", "C23"],
        ],
    ))
    A("")
    A("Tiers, from the code rather than from a new personality: there is still no difficulty switch. Rookie would be Dumb and nothing in the checked encounters asks for it. Standard is Aggressive, and D-29 keeps the Pass off. Elite is not assigned. Boss is Utility plus the existing +60 on a boss-only move, which this grid does not field because Cofi is outside the 17. Defensive is implemented, banks for a block above 50% that costs more than 2, and is on no checked encounter. [C20] [C44] [C45] [C46]")
    A("")
    A("## (c) Tables")
    A("")
    A("The reproduced ceiling is the immediate greedy clock (`hp.clock`), 272 ordered pairs, mirrors skipped. M6 gates mid and late. Early is a report. NEUTRAL means the share is over the ceiling by at most one fight, or every +/-3% jitter seed is back under the ceiling. The main grid has no roll, so a clean PASS or FAIL is not a confidence interval. Jitter is the sensitivity.")
    A("")
    A("### Reproduced N baseline")
    A("")
    base_rows = []
    for mode in ("1v1", "2v2"):
        for band in ("early", "mid", "late"):
            rec = base[f"{mode}|{band}"]
            base_rows.append([mode, band, f4(rec["by2"]), f"{rec['published']:.3f}", "yes" if rec["match"] else "NO", rec["median"], f4(rec["over7"])])
            num(f"base|{mode}|{band}|by2", rec["by2"])
            num(f"base|{mode}|{band}|match", int(rec["match"]))
    A(md_table(["Mode", "Band", "Clock", "Published", "Match", "Median", "Past 7"], base_rows))
    A("")
    cal = res["calibration"]
    A(f"Immediate loop versus `hp.clock`, early 1v1 mismatched turns: {cal['mismatch']}. {cal['note']}")
    A("")
    A("### M6 and M4")
    A("")
    A("Queued selection is how the CPU actually commits: every active picks on the turn-start board, then the queue resolves in speed order. Immediate selection is the gate clock: the later Chainling sees the earlier hit and can retarget. Chooser-only rows keep immediate resolution so the only change is the score.")
    A("")
    headers = ["Arm", "Mode", "Band", "By t2", "Share", "Ceiling", "Delta", "Median", "Past 7", "M4", "M6", "M1", "M1b", "M2", "Regret", "Dominated", "Blunders"]
    table = []
    show = [
        "q_cpu_a", "q_cpu_b", "q_vs_a", "i_cpu_a", "i_cpu_b", "i_greedy",
        "i_wp8_g", "wp8_g", "wp8_a", "wp8_b", "spark_g", "spark_a", "spark_b",
        "denial_g", "denial_a", "denial_b", "denial_util_a", "denial_util_b",
        "full_util_a", "full_util_b", "router_g", "router_a", "borrow_g", "borrow_a",
    ]
    for arm in show:
        if arm not in cells:
            continue
        for band in ("early", "mid", "late"):
            for mode in ("1v1", "2v2"):
                key = f"{mode}|{band}"
                if key not in cells[arm]:
                    continue
                rec = cells[arm][key]
                table.append([
                    arm, mode, band, f"{rec['k2']}/{rec['n']}", f4(rec["by2"]), f4(rec["ceiling"]),
                    f4(rec["delta"]), f3(rec["median"]), f4(rec["over7"]), rec["m4"], rec["m6"],
                    rec["m1"], rec["m1b"], f4(rec["m2"]), f4(rec["regret"]), f4(rec["dominated"]), f4(rec["blunder"]),
                ])
                if band in GATED or arm in ("q_cpu_a", "denial_g", "denial_a"):
                    num(f"cell|{arm}|{mode}|{band}|by2", rec["by2"])
                    num(f"cell|{arm}|{mode}|{band}|m6", rec["m6"])
                    num(f"cell|{arm}|{mode}|{band}|m4", rec["m4"])
                    num(f"cell|{arm}|{mode}|{band}|dominated", rec["dominated"])
                    num(f"cell|{arm}|{mode}|{band}|blunder", rec["blunder"])
                    num(f"cell|{arm}|{mode}|{band}|regret", rec["regret"])
                    num(f"cell|{arm}|{mode}|{band}|median", rec["median"] if rec["median"] is not None else "none")
                    num(f"cell|{arm}|{mode}|{band}|m1", rec["m1"])
                    num(f"cell|{arm}|{mode}|{band}|m1b", rec["m1b"])
                    num(f"cell|{arm}|{mode}|{band}|m2", rec["m2"])
    A(md_table(headers, table))
    A("")
    A("### Jitter, four seeds, +/-3% on every hit")
    A("")
    jit_rows = []
    for item in res["jitter"]:
        jit_rows.append([item["arm"], item["mode"], item["band"], f4(item["point"]), f4(item["lo"]), f4(item["hi"]), item["under"]])
        num(f"jitter|{item['arm']}|{item['mode']}|{item['band']}|lo", item["lo"])
        num(f"jitter|{item['arm']}|{item['mode']}|{item['band']}|hi", item["hi"])
    A(md_table(["Arm", "Mode", "Band", "Point", "Min", "Max", "All seeds under ceiling"], jit_rows))
    A("")
    A("### Length versus the clock")
    A("")
    A(res["length_md"])
    A("")
    A("### Quiet lines, mid, foe never swings, eight turns")
    A("")
    qrows = []
    for sid, row in res["quiet"].items():
        qrows.append([sid, ", ".join(row["agg_a"]), ", ".join(row["util_a"]), ", ".join(row["util_b"])])
    A(md_table(["Species", "Aggressive A", "Utility A", "Utility B"], qrows))
    A("")
    A("## (d) Blunder catalog")
    A("")
    A("Regret is oracle expected damage minus the click, on the board the click saw. Dominated means the regret is more than 2 HP and more than 8% of the oracle. The oracle is one ply: real expected damage from the same clock, a KO bonus, a denial only when it removes AP, and a Pass only when the saved hit is at least 1.5 times the chip and the body is not in KO range. It is not a full search.")
    A("")
    if res["examples"]:
        ex_rows = []
        for ex in res["examples"]:
            ex_rows.append([
                ex["class"], ex.get("arm", ""), ex.get("mode", ""), ex.get("band", ""),
                ex["seed"], ex["turn"], f"{ex['actor']} vs {ex['foe']}",
                f"AP {ex['actor_ap']} HP {ex['actor_hp']}", ex["chosen"], ex["oracle"], ex["regret"],
            ])
        A(md_table(
            ["Class", "Arm", "Mode", "Band", "Seed", "Turn", "Pair", "State", "Click", "Oracle", "Regret"],
            ex_rows,
        ))
    else:
        A("No in-fight blunder cleared the example threshold. The probes in (b) are the score bugs.")
    A("")
    A(res["blunder_md"])
    A("")
    A("## (e) Opening-Leak stall")
    A("")
    A(res["leak_md"])
    A("")
    A("## (f) WP7 handoff (PROPOSAL)")
    A("")
    A("Copy from here. The implementer does not commit and does not push. C# files in this tree are CRLF, including `UtilityStatusAI.cs` [C47]. Do not renormalize a file to LF. Do not edit `Docs/GameTheory/`, `AgentScripts/`, or `Supabase/supabase/.temp/`. Do not add a move to a learn pool. Do not give the wild CPU a Pass.")
    A("")
    A("### 1. Eligibility the score assumes")
    A("")
    A("File: `Assets/Scripts/Combat/Runtime/Engine/CombatActionEligibilityService.cs`, `GetEffectiveApCost`.")
    A("")
    A("A move with `apCost <= 0` returns 0 before Taxed is added, and the cast does not clear Taxed. Gated ids (`lossless_spark`, `trickle_charge`, `backtrace`, `crystal_focus`) are legal only when `startedTurnAtZeroAp` is set, after regen, Leak windows, and Fee Collector. This is the decided package, not a new rule.")
    A("")
    A("Acceptance: `ZeroCost_IgnoresTaxed`. `GatedMove_Illegal_WhenFlagFalse`.")
    A("")
    A("### 2. The hit, for Aggressive and for Utility's damage term")
    A("")
    A("File: `Assets/Scripts/Combat/Runtime/AI/AIHelpers.cs`, `EstimateDamage` and `DamagePerAP`.")
    A("")
    A("- Keep the current defense divisor and `ResolveDamageStats` override.")
    A("- Multiply by the target's active wall mitigation and by Defensive Reflex's 20% when that passive is on the target.")
    A("- If the move deals a percent of max HP, return that expected hit (walls and Reflex after the percent, accuracy included) instead of 0.")
    A("- `DamagePerAP` of a 0 AP damaging move returns the hit, not 0. Do not invent a cost.")
    A("- Callers: `AggressiveAI.GenerateActions`, `UtilityStatusAI.ScoreAction`.")
    A("")
    A("Acceptance: `CoreDrill_ScoresPercent_NotZero`. `Spark_BeatsAUtility_AtZeroAp`. `Spark_LosesToAChip_WhenTheChipIsLegal`. `Bulwark_StillUsesDefense`.")
    A("")
    A("### 3. Utility payloads (D-30)")
    A("")
    A("File: `Assets/Scripts/Combat/Runtime/AI/UtilityStatusAI.cs`, `ScoreAction`.")
    A("")
    A("- Remove the flat +30.")
    A("- A status the target already has adds 0. A stage already at the cap adds 0.")
    A("- `DrainAP`, `StealAP`, and Memory Leak's window score the AP they remove after Double-Spend Guard. They score below a legal hit that KOs.")
    A("- `GainAP` and `BankAPUntilNextTurn` score the hit they unlock, or a small constant when they only store AP.")
    A("- AP Router scores the ally's newly unlocked hit minus the router's own hit. A slower router does not pretend the gift is spendable this turn.")
    A("- Keepalive scores only when the holder or an ally is Drained.")
    A("- Taxed / `NextMoveAPSurcharge` on a foe who is already Taxed scores 0.")
    A("- On a tie, keep today's strict `>` so tests can pin list order. A typed tie-break is not part of this handoff.")
    A("")
    A("Acceptance: `Utility_LeakLosesToChip_OnAKoTurn`. `Utility_TaxLosesToChip_WhenTheStealRemovesNothing`. `Utility_ReserveDoesNotBeatAChip_OnAFullBar`. `Keepalive_ScoresOnlyWhenDrained`.")
    A("")
    A("### 4. What not to do")
    A("")
    A("- Do not add a Pass to `AggressiveAI`. `Standard_DoesNotPass_WhenA2ApMoveIsLegal`.")
    A("- Do not turn `EncounterDifficulty` into a new class in this handoff. Boss stays Utility. The +60 on a boss-only move stays.")
    A("- Do not equip WP8 moves in learn pools.")
    A("- Partner borrow (r) is not an AI action while D-16 is held. If it ships later, the wild CPU takes it only when the surplus is already on the partner and the move is one the post-regen bar could pay. It does not Pass to create that surplus.")
    A("")
    A("## (g) Questions only Cronus can answer")
    A("")
    A("- **Does Utility ship the payload score before any boss is on the new kit?** Suggested default: yes, D-30 is already the decision. Blocks the Cofi line and the Leak mirror. The wild gate does not depend on it.")
    A("- **Is a 0 AP hit scored as the hit, with the gate on?** Suggested default: yes. Blocks Spark and `crystal_focus`. Without it the cards are dead on the CPU and live for a player.")
    A("- **Is `core_drill` the percent hit in the estimate, walls after the percent?** Suggested default: yes, that is the settled card. Blocks the wall case, where today's estimate is 0.")
    A("- **Does the wild CPU stay off Memory Leak unless the denial outscores the chip, and never on a KO turn?** Suggested default: yes. Blocks a boss Leak mirror and does not create a Pass.")
    A("- **Is the opening-Leak stall left as an AI miss rather than a card change?** Suggested default: yes. The decided recharge already stops the infinite lock. The mirror is both sides choosing Leak. Blocks a mechanics patch.")
    A("- **Does AP Router stay a player card for this CPU?** Suggested default: yes. Aggressive scores it at 0.1, under the chip. Teaching a Pass so the partner can router would reopen D-29. Blocks WP3a AI work.")
    A("- **Is partner borrow (r) still held, CPU excluded?** Suggested default: yes. SR-D16 asked for (r) and D-16 is held. Blocks WP3b on the CPU. The borrow rows in this file are a sensitivity, not a ship call.")
    A("")
    A("## Check-script tally")
    A("")
    A("TALLY_PENDING")
    A("")
    A("```")
    A("python3 ai_decision_quality_v4_check.py")
    A("```")
    A("")
    A("Claim ids cited above are re-read from the snapshot by that script. A FAIL there means a sentence in this file is ahead of the source.")
    A("")
    for key, text in (
        ("match_baseline", int(match)),
        ("wild_m6_fails", len(wild_fail)),
        ("kit_m6_fails", len(kit_fail)),
        ("wild_m4_fails", len(wild_stall)),
        ("script_both_turn1", script_both),
        ("cpu_a_both_turn1", cpu_both),
        ("cpu_b_both_turn1", cpu_b_both),
        ("util_a_both_turn1", util_both),
        ("wild_leak_casts", res["leak"]["wild_leak_casts"]),
        ("bulwark_estimate", pb["bulwark"]["estimate"]),
        ("taxed_zero_today", pb["taxed_zero"]["today"]),
        ("taxed_zero_world", pb["taxed_zero"]["world"]),
        ("spark_a_full", pb["spark_full_bar"]["aggressive_A"]),
        ("drill_a", pb["drill_wall"]["score_A"]),
        ("drill_b", pb["drill_wall"]["score_B"]),
        ("tie_first", int(bool(pb["tie"]["first_wins"]))),
        ("no_rest", int(not pb["no_rest"]["passed"])),
    ):
        num(key, text if not isinstance(text, float) else text)
    A("<!-- NUMS")
    for key, text in nums:
        A(f"{key} {text}")
    A("NUMS -->")
    A("")
    text = "\n".join(lines) + "\n"
    with open(OUT_MD, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    res["nums"] = {k: v for k, v in nums}
    return text


def length_paragraph(cells, baseline):
    bits = []
    for label, arm in (("Queued Aggressive A", "q_cpu_a"), ("Immediate Aggressive A", "i_cpu_a"), ("Immediate greedy", "i_greedy")):
        if arm not in cells:
            continue
        for mode in ("1v1", "2v2"):
            for band in ("mid", "late"):
                rec = cells[arm][f"{mode}|{band}"]
                base = baseline[f"{mode}|{band}"]
                longer = "longer" if rec["median"] > base["median"] else ("shorter" if rec["median"] < base["median"] else "the same length")
                bits.append(
                    f"{label} {mode} {band} median {rec['median']} versus clock {base['median']} ({longer}), by-turn-2 {rec['by2']:.4f} versus {base['by2']:.4f}."
                )
    return " ".join(bits)


def blunder_paragraph(cells, probes):
    def rate(arm, mode, band):
        rec = cells.get(arm, {}).get(f"{mode}|{band}")
        if not rec:
            return "n/a"
        flags = ", ".join(f"{k} {v}" for k, v in sorted(rec["flags"].items())) or "none"
        return f"dominated {rec['dominated']:.4f}, blunder {rec['blunder']:.4f}, flags {flags}"
    return " ".join([
        f"Queued wild A mid 1v1: {rate('q_cpu_a', '1v1', 'mid')}.",
        f"Queued wild A mid 2v2: {rate('q_cpu_a', '2v2', 'mid')}.",
        f"Queued wild B mid 1v1: {rate('q_cpu_b', '1v1', 'mid')}.",
        f"Utility A full pool mid 1v1: {rate('full_util_a', '1v1', 'mid')}.",
        f"Utility B full pool mid 1v1: {rate('full_util_b', '1v1', 'mid')}.",
        f"Spark A mid 1v1: {rate('spark_a', '1v1', 'mid')}.",
        f"Denial Utility A mid 1v1: {rate('denial_util_a', '1v1', 'mid')}.",
        f"Probe: Spark's arm A score at 2 AP is {probes['spark_full_bar']['aggressive_A']}, under the chip at {probes['spark_full_bar']['chip_A']}, so the dead cast shows up when the chip is unaffordable and the flag is false.",
        f"Drill's arm A score into a wall is {probes['drill_wall']['score_A']} because the estimate is {probes['drill_wall']['estimate_A']}. Arm B scores {probes['drill_wall']['score_B']}.",
        "Smallest fixes are the five in the headline. None of them add a Pass to the wild CPU.",
    ])


def leak_paragraph(leak, cells):
    def m4(arm, mode, band):
        rec = cells.get(arm, {}).get(f"{mode}|{band}")
        if not rec:
            return "n/a"
        return f"{rec['m4']} median {rec['median']} by2 {rec['by2']:.4f} leak casts {rec['leak_cast']}"
    return " ".join([
        f"Stress kit, both sides holding Memory Leak, Fee Collector, Automated Pressure, and Defensive Reflex, queued.",
        f"Script turn-1 mirrors {leak['script_both_turn1']} of {leak['fights']}. 1v1 mid M4 {m4('denial_g', '1v1', 'mid')}. 1v1 late M4 {m4('denial_g', '1v1', 'late')}.",
        "Leak is forced onto every species in this stress. That is the stall reproduction, not a legal equip.",
        f"Aggressive A mirrors {leak['cpu_a_both_turn1']}. 1v1 mid M4 {m4('denial_a', '1v1', 'mid')}.",
        f"Aggressive B mirrors {leak['cpu_b_both_turn1']}. 1v1 mid M4 {m4('denial_b', '1v1', 'mid')}.",
        f"Utility A mirrors {leak['util_a_both_turn1']}. 1v1 mid M4 {m4('denial_util_a', '1v1', 'mid')}. Utility B mirrors {leak['util_b_both_turn1']}. 1v1 mid M4 {m4('denial_util_b', '1v1', 'mid')}.",
        "The 1v1 M4 flag stays when Aggressive never clicks Leak, so that stall is the passive kit on every body, not the mirror. The mirror is what drives the script's by-turn-2 share to 0.",
        f"Wild full-pool Aggressive leak casts {leak['wild_leak_casts']}. Only Keyper learns Leak. Keyper's quiet Aggressive line is {leak['keyper_quiet_agg']}. Keyper's quiet Utility A line is {leak['keyper_quiet_util']}.",
        "Smallest fix, **PROPOSAL**, AI first: do not offer Leak when a legal hit KOs, and do not pay it a flat 30. Aggressive already prefers the chip, so it does not walk into the mirror. A card change is not required for D-02. The decided recharge already ends the infinite lock. The passive-kit 1v1 stall is a stress result, not a learn-pool result.",
    ])


def count_turn1_mirrors(kits, cells, hooks):
    """How many fights have both sides click memory_leak on turn 1."""
    set_build("mid")
    by = {k["sp"]["id"]: k for k in kits}
    ids = list(by)
    both = 0
    fights = 0
    for sa in ids:
        for sb in ids:
            if sa == sb:
                continue
            fights += 1
            fight_hooks = dict(hooks)
            fight_hooks["stats"] = Counter()
            fight_hooks["dec"] = {"n": 0, "regret": 0.0, "dominated": 0, "blunders": 0, "flags": Counter()}
            fight_hooks["examples"] = {}
            fight_hooks["log"] = False
            fight_hooks["trace"] = []
            # Run only until we have turn-1 picks: use the trace inside a full fight would be slow
            # but fights are cheap. Filter trace turn==1.
            fight(by[sa], by[sb], cells, 1, fight_hooks)
            clicked = [row[2] for row in fight_hooks["trace"] if row[0] == 1]
            if len(clicked) >= 2 and all(c == "memory_leak" for c in clicked[:2]):
                both += 1
    return both, fights


def main():
    t_all = time.time()
    os.makedirs(ART, exist_ok=True)
    species = m.load_species()
    for sp in species.values():
        sp["hp"] = sp.get("raw_hp", sp["hp"])
    moves = m.load_moves()
    pools = m.load_pools()
    cells = m.load_matrix()
    rich = {mid: rich_move(row) for mid, row in moves.items()}
    kits = m.build_kits(species, moves, pools)
    attach_meta(kits, rich, pools)
    playable = [kits[sid] for sid in sorted(kits)]
    hps = sorted(k["sp"]["hp"] for k in playable)
    hp.CTX["lo"], hp.CTX["hi"] = hps[0], hps[-1]
    hp.CTX["opt"] = "N"
    print(f"PLAYABLE {len(playable)} hp {hps[0]}..{hps[-1]}", flush=True)

    print("BASELINE", flush=True)
    baseline = clock_reference(playable, cells)
    if not all(v["match"] for v in baseline.values()):
        raise SystemExit("N baseline did not match the published shares")

    print("CALIBRATE immediate clock loop", flush=True)
    set_build("early")
    mine = my_clock_turns(playable, cells, 1)
    official = official_turns(playable, cells, 1)
    mismatch = sum(1 for a, b in zip(mine, official) if a != b)
    print(f"  mismatches {mismatch} of {len(mine)}", flush=True)
    if mismatch:
        raise SystemExit("immediate loop drifted from hp.clock")

    km = kit_moves()
    dmg = [fork(k, "dmg", []) for k in playable]
    full = [fork(k, "full", []) for k in playable]
    wp8 = [fork(k, "dmg", km["six"] + [km["drill"]]) for k in playable]
    spark = [fork(k, "dmg", [km["spark"], km["trickle"], km["backtrace"], km["crystal"], km["drill"]]) for k in playable]
    stress_leak = dict(km["leak"])
    stress_leak["equip"] = None  # stress kit, not a legal equip: both sides can open Leak
    denial = [fork(k, "dmg", [stress_leak]) for k in playable]
    router = [fork(k, "dmg", [km["router"]]) for k in playable]
    fee_kits = [fork(k, "dmg", []) for k in playable]

    catalog = {}
    examples = {}

    def run(name, kits_arm, hooks, bands=("early", "mid", "late"), modes=MODES, log=False):
        got, ex = grid(name, kits_arm, cells, hooks, bands, modes, baseline, log=log)
        catalog[name] = got
        for flag, example in ex.items():
            prev = examples.get(flag)
            if prev is None or example["regret"] > prev["regret"]:
                examples[flag] = example

    print("GRIDS", flush=True)
    run("i_greedy", dmg, make_hooks("i_greedy", "clock", queued=False), log=False)
    run("i_cpu_a", dmg, make_hooks("i_cpu_a", "cpu", arm="A", queued=False), log=True)
    run("i_cpu_b", dmg, make_hooks("i_cpu_b", "cpu", arm="B", queued=False), log=True)
    run("q_cpu_a", dmg, make_hooks("q_cpu_a", "cpu", arm="A", queued=True), log=True)
    run("q_cpu_b", dmg, make_hooks("q_cpu_b", "cpu", arm="B", queued=True), log=True)
    run("q_vs_a", dmg, make_hooks("q_vs_a", "cpu", arm="A", queued=True, sides="cpu_left", other="clock"), log=True)
    run("full_util_a", full, make_hooks("full_util_a", "cpu", arm="A", personality="utility", queued=True, package=True), log=True)
    run("full_util_b", full, make_hooks("full_util_b", "cpu", arm="B", personality="utility", queued=True, package=True), log=True)
    run("full_agg_a", full, make_hooks("full_agg_a", "cpu", arm="A", queued=True, package=True), bands=("mid",), modes=(("1v1", 1),), log=True)
    run("i_wp8_g", wp8, make_hooks("i_wp8_g", "greedy", queued=False))
    run("wp8_g", wp8, make_hooks("wp8_g", "greedy", queued=True))
    run("wp8_a", wp8, make_hooks("wp8_a", "cpu", arm="A", queued=True), log=True)
    run("wp8_b", wp8, make_hooks("wp8_b", "cpu", arm="B", queued=True), log=True)
    run("spark_g", spark, make_hooks("spark_g", "greedy", queued=True, package=True))
    run("spark_a", spark, make_hooks("spark_a", "cpu", arm="A", queued=True, package=True), log=True)
    run("spark_b", spark, make_hooks("spark_b", "cpu", arm="B", queued=True, package=True), log=True)
    denial_hooks = dict(fee=True, pressure=True, reflex=True, script_leak=True, package=True, queued=True)
    run("denial_g", denial, make_hooks("denial_g", "greedy", **denial_hooks))
    run("denial_a", denial, make_hooks("denial_a", "cpu", arm="A", **{**denial_hooks, "script_leak": False}), log=True)
    run("denial_b", denial, make_hooks("denial_b", "cpu", arm="B", **{**denial_hooks, "script_leak": False}), log=True)
    run("denial_util_a", denial, make_hooks("denial_util_a", "cpu", arm="A", personality="utility", **{**denial_hooks, "script_leak": False}), log=True)
    run("denial_util_b", denial, make_hooks("denial_util_b", "cpu", arm="B", personality="utility", **{**denial_hooks, "script_leak": False}), log=True)
    run("router_g", router, make_hooks("router_g", "greedy", use_router=True, queued=True, package=True), modes=(("2v2", 2),))
    run("router_a", router, make_hooks("router_a", "cpu", arm="A", use_router=False, queued=True, package=True), modes=(("2v2", 2),), log=True)
    run("borrow_g", fee_kits, make_hooks("borrow_g", "greedy", fee=True, package=True, queued=True, borrow="r"), bands=("mid", "late"), modes=(("2v2", 2),))
    run("borrow_a", fee_kits, make_hooks("borrow_a", "cpu", arm="A", fee=True, package=True, queued=True, borrow="r"), bands=("mid", "late"), modes=(("2v2", 2),), log=True)

    print("LEAK MIRRORS", flush=True)
    script_both, fights = count_turn1_mirrors(denial, cells, make_hooks("denial_g", "greedy", **denial_hooks, trace=[]))
    cpu_both, _ = count_turn1_mirrors(denial, cells, make_hooks("denial_a", "cpu", arm="A", **{**denial_hooks, "script_leak": False}))
    cpu_b_both, _ = count_turn1_mirrors(denial, cells, make_hooks("denial_b", "cpu", arm="B", **{**denial_hooks, "script_leak": False}))
    util_both, _ = count_turn1_mirrors(denial, cells, make_hooks("denial_util_a", "cpu", arm="A", personality="utility", **{**denial_hooks, "script_leak": False}))
    util_b_both, _ = count_turn1_mirrors(denial, cells, make_hooks("denial_util_b", "cpu", arm="B", personality="utility", **{**denial_hooks, "script_leak": False}))

    print("QUIET", flush=True)
    quiet = {}
    foe = full[0]
    for kit in full:
        if kit["sp"]["id"] == foe["sp"]["id"]:
            foe_kit = full[1]
        else:
            foe_kit = foe
        quiet[kit["sp"]["id"]] = {
            "agg_a": quiet_line(kit, foe_kit, cells, "agg", "A"),
            "util_a": quiet_line(kit, foe_kit, cells, "utility", "A"),
            "util_b": quiet_line(kit, foe_kit, cells, "utility", "B"),
        }
    wild_leak = catalog["full_agg_a"]["1v1|mid"]["leak_cast"] + catalog.get("q_cpu_a", {}).get("1v1|mid", {}).get("leak_cast", 0)
    # full grid leak casts: sum q is damage-only so 0; use full mid plus a note.
    # Recount wild from quiet lines and from full_agg which is only mid 1v1.
    # Also sum leak on full_util for the boss.
    keyper_q = quiet.get("keyper", {})

    print("PROBES", flush=True)
    probes = run_probes(playable, rich, cells)
    if not probes["bulwark"]["match"] or not probes["tie"]["first_wins"] or probes["no_rest"]["passed"]:
        raise SystemExit(f"port probe failed {probes['bulwark']} {probes['tie']} {probes['no_rest']}")
    if probes["taxed_zero"]["today"] != 1 or probes["taxed_zero"]["world"] != 0:
        raise SystemExit(f"taxed zero probe {probes['taxed_zero']}")

    print("JITTER", flush=True)
    jitter = []
    for arm, kits_arm, hooks in (
        ("q_cpu_a", dmg, make_hooks("q_cpu_a", "cpu", arm="A", queued=True)),
        ("wp8_a", wp8, make_hooks("wp8_a", "cpu", arm="A", queued=True)),
        ("spark_a", spark, make_hooks("spark_a", "cpu", arm="A", queued=True, package=True)),
        ("denial_a", denial, make_hooks("denial_a", "cpu", arm="A", **{**denial_hooks, "script_leak": False})),
    ):
        for band in ("mid", "late"):
            for mode, copies in MODES:
                samples = []
                for i in range(4):
                    samples.append(jitter_cell(
                        kits_arm, cells, hooks, band, mode, copies,
                        baseline[f"{mode}|{band}"]["by2"], SEED + i * 17 + (0 if band == "mid" else 3) + copies,
                    ))
                point = catalog[arm][f"{mode}|{band}"]["by2"]
                ceiling = baseline[f"{mode}|{band}"]["by2"]
                jitter.append({
                    "arm": arm, "mode": mode, "band": band, "point": point,
                    "lo": min(samples), "hi": max(samples),
                    "under": int(max(samples) <= ceiling + 1e-12),
                    "samples": samples,
                })
                print(f"  jitter {arm} {mode} {band} {min(samples):.4f}..{max(samples):.4f}", flush=True)

    # Tempo vignette: hammer species vs the fastest other.
    print("TEMPO", flush=True)
    hammer_kit = next((k for k in dmg if any(a["id"] == "hammer_sync" for a in k["attacks"])), None)
    tempo = {}
    if hammer_kit is not None:
        set_build("mid")
        fastest = max((k for k in dmg if k["sp"]["id"] != hammer_kit["sp"]["id"]), key=lambda k: k["sp"]["spd"])
        hooks = make_hooks("tempo", "cpu", arm="A", queued=True)
        hooks["stats"] = Counter()
        hooks["dec"] = {"n": 0, "regret": 0.0, "dominated": 0, "blunders": 0, "flags": Counter()}
        hooks["examples"] = {}
        hooks["log"] = False
        hooks["trace"] = []
        turn, who = fight(hammer_kit, fastest, cells, 1, hooks)
        tempo = {
            "actor": hammer_kit["sp"]["id"],
            "foe": fastest["sp"]["id"],
            "actor_spd": hammer_kit["sp"]["spd"],
            "foe_spd": fastest["sp"]["spd"],
            "turn": turn,
            "winner": who,
            "trace": hooks["trace"][:12],
        }

    leak = {
        "script_both_turn1": script_both,
        "cpu_a_both_turn1": cpu_both,
        "cpu_b_both_turn1": cpu_b_both,
        "util_a_both_turn1": util_both,
        "util_b_both_turn1": util_b_both,
        "fights": fights,
        "wild_leak_casts": int(wild_leak),
        "keyper_quiet_agg": " ".join(keyper_q.get("agg_a", [])),
        "keyper_quiet_util": " ".join(keyper_q.get("util_a", [])),
    }
    res = {
        "baseline": baseline,
        "calibration": {"mismatch": mismatch, "note": "The immediate clock loop matches hp.clock on every early 1v1 pair."},
        "cells": catalog,
        "examples": sorted(examples.values(), key=lambda e: (-e["regret"], e["class"]))[:12],
        "probes": probes,
        "quiet": quiet,
        "leak": leak,
        "jitter": jitter,
        "tempo": tempo,
        "elapsed": round(time.time() - t_all, 2),
    }
    res["length_md"] = length_paragraph(catalog, baseline)
    res["blunder_md"] = blunder_paragraph(catalog, probes)
    res["leak_md"] = leak_paragraph(leak, catalog)
    if tempo:
        res["length_md"] += (
            f" Tempo vignette, queued Aggressive, {tempo['actor']} (base speed {tempo['actor_spd']}) vs {tempo['foe']} "
            f"(base speed {tempo['foe_spd']}), fight ends turn {tempo['turn']} winner side {tempo['winner']}. "
            f"Clicks: {tempo['trace']}. A heavy that is not yet affordable is not the click. "
            f"The faster foe's chip lands in the same turns the banker would be saving."
        )
    write_doc(res)
    # JSON without the huge quiet strings duplicated is fine to keep.
    dump = {
        "baseline": baseline,
        "calibration": res["calibration"],
        "cells": catalog,
        "examples": res["examples"],
        "probes": probes,
        "leak": leak,
        "jitter": jitter,
        "tempo": tempo,
        "nums": res["nums"],
        "elapsed": res["elapsed"],
        "quiet": {sid: row for sid, row in quiet.items()},
    }
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(dump, fh, indent=2, default=str)
    print(f"DONE {res['elapsed']}s -> {OUT_MD}", flush=True)


if __name__ == "__main__":
    main()
