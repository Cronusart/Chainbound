#!/usr/bin/env python3
"""Seeded AI decision-quality sims for the 2026-11-05 snapshot.

Reproduces the package-N greedy clock, then the live Aggressive damage-per-AP
score, an effective-cost divisor, a one-ply lookahead, and a seeded random
legal policy. Probes cover Utility's landed D-30 path and the moves it still
misses. Does not modify the snapshot or the repo.

    CB_SNAP=/tmp/cb_snapshot python3 ai_decision_quality_v5_sim.py
"""
from __future__ import annotations

import os
import random
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snapshot")
os.environ["CB_SNAP"] = SNAP
sys.path.insert(0, os.path.join(SNAP, "Docs/Combat/Design"))

import hp_no_caps_sim as ncap  # noqa: E402
import passives_statuses_v4_sim as m  # noqa: E402

PUBLISHED = {
    ("1v1", "early"): 104,
    ("1v1", "mid"): 90,
    ("1v1", "late"): 52,
    ("2v2", "early"): 240,
    ("2v2", "mid"): 232,
    ("2v2", "late"): 202,
}
BANDS = ("early", "mid", "late")
BUILDS = {"early": "C0", "mid": "C2", "late": "late"}
GATED = {("1v1", "mid"), ("1v1", "late"), ("2v2", "mid"), ("2v2", "late")}
SEED = 20261105
TURN_CAP = m.TURN_CAP

POLICY = {"name": "greedy"}
SINK = Counter()
ORIG_CHOOSE = m.choose


def ai_estimate(att, foe, move):
    """Live EstimateDamage: power * (atk/def) * average hits * accuracy. No roll, no crit, no wall."""
    power = move.get("power") or 0
    if power <= 0:
        return 0.0
    if move.get("override") and move.get("atk_stat") == "MeleeDef":
        atk = att.eff("mdef")
    elif move.get("melee"):
        atk = att.eff("matk")
    else:
        atk = att.eff("ratk")
    de = foe.eff("mdef" if move.get("melee") else "rdef")
    if de < 1:
        de = 1.0
    hits = move.get("hits") or 1
    acc = move.get("acc") or 0
    acc_f = 1.0 if acc <= 0 else acc / 100.0
    return power * (atk / de) * hits * acc_f


def charged_cost(att, move):
    return m.move_cost(att, move, "current")


def chem_bonus(att, foe, move, est, cells):
    """AIChemistryContext.ScoreTarget: (mult-1) * estimate/effectiveCost * 2, plus 6 on a live advantage."""
    atk_type = move.get("type") or att.etype
    rel, _cell = m.relation(cells, atk_type, foe.etype)
    per = est / max(1, charged_cost(att, move))
    if rel == "adv":
        return (m.CHEM_ADV - 1.0) * per * 2.0 + 6.0
    if rel == "res":
        return (m.CHEM_RES - 1.0) * per * 2.0
    return 0.0


def dpa_score(att, foe, move, cells, mode):
    est = ai_estimate(att, foe, move)
    printed = move.get("ap") or 0
    if mode == "effective":
        divisor = charged_cost(att, move)
        score = 0.0 if est <= 0 else (est / max(1, divisor)) * 10.0
    else:
        score = 0.0 if est <= 0 or printed <= 0 else (est / printed) * 10.0
    if est >= foe.hp:
        score += 50.0
    score += chem_bonus(att, foe, move, est, cells)
    return score, est


def living_of(foes):
    return [f for f in foes if f.alive]


def focus_foe(foes):
    living = living_of(foes)
    if not living:
        return None
    return min(living, key=lambda f: (f.hp / max(1.0, f.maxhp), f.hp, f.slot))


def consider(att, move):
    if att.cd.get(move["id"], 0) > 0:
        return False
    if att.has("Anchored") and move.get("spread"):
        return False
    return charged_cost(att, move) <= att.ap


def choose_dpa(att, foes, cells, mode_name):
    foe = focus_foe(foes)
    if foe is None:
        return ("pass", None)
    best = None
    best_score = -1.0
    for move in att.attacks:
        if not consider(att, move):
            continue
        if move.get("utility_kind"):
            continue
        score, est = dpa_score(att, foe, move, cells, mode_name)
        if mode_name == "priority" and att.speed() < foe.speed() and move.get("prior"):
            foe_hit, _ = m.preview(foe, [att], foe.attacks[0] if foe.attacks else move, cells, "current", False) if foe.attacks else (0.0, 0.0)
            if est >= foe.hp and foe_hit >= att.hp:
                score += 80.0
        if score > best_score:
            best_score = score
            best = move
    if best is None:
        return ("pass", None)
    return ("move", best)


def choose_lookahead(att, foes, cells):
    """Two-turn sum. Pass is legal here. This is a baseline, not the wild CPU."""
    foe = focus_foe(foes)
    if foe is None:
        return ("pass", None)

    def damage_at(ap, cd):
        best = 0.0
        for move in att.attacks:
            if move.get("utility_kind"):
                continue
            if cd.get(move["id"], 0) > 0:
                continue
            if charged_cost(att, move) > ap:
                continue
            primary, _splash = m.preview(att, foes, move, cells, "current", False)
            if primary > best:
                best = primary
        return best

    best = None
    best_key = None
    legal = [mv for mv in att.attacks if consider(att, mv) and not mv.get("utility_kind")]
    for move in legal:
        primary, _splash = m.preview(att, foes, move, cells, "current", False)
        nxt = damage_at(min(m.AP_CAP, att.ap - charged_cost(att, move) + m.AP_PER_TURN), dict(att.cd))
        ko = 1000.0 if primary >= foe.hp else 0.0
        key = (primary + nxt + ko, primary, move["id"])
        if best_key is None or key > best_key:
            best_key = key
            best = (move, primary, nxt)
    pass_next = damage_at(min(m.AP_CAP, att.ap + m.AP_PER_TURN), att.cd)
    if best is None:
        return ("pass", None)
    move, primary, nxt = best
    # Pass only when the saved hit is at least 1.5x the chip and the body is not already in range of the foe's focus hit.
    foe_hit = 0.0
    if foe.attacks:
        foe_hit, _s = m.preview(foe, [att], max(foe.attacks, key=lambda mv: mv["power"]), cells, "current", False)
    if pass_next >= primary * 1.5 and pass_next > primary + nxt and foe_hit < att.hp:
        return ("pass", None)
    return ("move", move)


def choose(att, foes, cells, mode, soften, turn, allow_guard):
    name = POLICY["name"]
    if name == "greedy":
        kind, move = ORIG_CHOOSE(att, foes, cells, mode, soften, turn, allow_guard)
    elif name == "random":
        foe = focus_foe(foes)
        legal = [mv for mv in att.attacks if consider(att, mv) and not mv.get("utility_kind")]
        if not legal or foe is None:
            kind, move = ("pass", None)
        else:
            kind, move = ("move", POLICY["rng"].choice(legal))
    elif name == "lookahead":
        kind, move = choose_lookahead(att, foes, cells)
    elif name in ("printed", "effective", "priority"):
        mode_name = "effective" if name == "effective" else "printed"
        if name == "priority":
            mode_name = "priority"
        kind, move = choose_dpa(att, foes, cells, "printed" if mode_name == "priority" else mode_name)
        if name == "priority":
            kind, move = choose_dpa(att, foes, cells, "priority")
    else:
        kind, move = ORIG_CHOOSE(att, foes, cells, mode, soften, turn, allow_guard)
    if kind == "move" and move is not None:
        SINK[move["id"]] += 1
        SINK[(att.sid, move["id"])] += 1
    elif kind == "pass":
        SINK["__pass__"] += 1
    return kind, move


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
            tags = (row.get("Tags") or "")
            mv["override"] = (row.get("DamageOverrideAttackStat") or "").strip().lower() == "true"
            mv["atk_stat"] = (row.get("DamageAttackStat") or "").strip()
            mv["prior"] = "PRIOR" in tags.split("|") or "PRIO" in tags.split("|")
            mv["base_name"] = row.get("BaseType") or "None"
            mv["rarity"] = row.get("Rarity") or ""
            mv["category"] = row.get("Category") or ""
            mv["utility_kind"] = ""
            mv["util"] = row.get("UtilityEffects") or ""
        kit["sp"] = kit["sp"]
    playable = [kits[s] for s in sorted(kits)]
    hps = sorted(k["sp"]["hp"] for k in playable)
    ncap.CTX["lo"], ncap.CTX["hi"] = hps[0], hps[-1]
    ncap.CTX["opt"] = "N"
    return playable, cells, moves, species, kits


def run_cell(playable, cells, band, copies):
    ncap.CTX["opt"] = "N"
    ncap.CTX["build"] = BUILDS[band]
    ncap.CTX.pop("build0", None)
    ncap.CTX.pop("build1", None)
    turns = []
    for ka, kb in ncap.pairs(playable):
        turn, _killer, _first, _tie = m.fight(
            ka, kb, "mid", "live", "signature", "current", cells, ncap.CTX["lo"], ncap.CTX["hi"], copies)
        turns.append(turn)
    by2 = sum(1 for t in turns if t <= 2)
    past7 = sum(1 for t in turns if t > 7)
    return {
        "by2_n": by2,
        "n": len(turns),
        "by2": round(by2 / len(turns), 4),
        "mean": round(statistics.mean(turns), 4),
        "median": statistics.median(turns),
        "past7": round(past7 / len(turns), 4),
    }


def run_grid(playable, cells, label, bands=BANDS, formats=((1, "1v1"), (2, "2v2"))):
    SINK.clear()
    out = {}
    t0 = time.time()
    for band in bands:
        for copies, fmt in formats:
            cell = run_cell(playable, cells, band, copies)
            out[f"{fmt}:{band}"] = cell
            pub = PUBLISHED[(fmt, band)]
            print(
                f"CELL {label} {fmt} {band} k2={cell['by2_n']}/{cell['n']} "
                f"by2={cell['by2']:.4f} pub={pub} mean={cell['mean']} med={cell['median']} past7={cell['past7']}",
                flush=True,
            )
    print(f"GRID {label} seconds={time.time() - t0:.1f}", flush=True)
    casts = Counter()
    by_species = defaultdict(Counter)
    for key, n in SINK.items():
        if key == "__pass__":
            casts["__pass__"] = n
        elif isinstance(key, tuple):
            by_species[key[0]][key[1]] += n
        else:
            casts[key] += n
    return out, casts, by_species


def gate(grid, base, label):
    fail = False
    for fmt, band in PUBLISHED:
        key = f"{fmt}:{band}"
        if key not in grid or key not in base:
            continue
        cell = grid[key]
        ceiling = base[key]["by2_n"]
        delta = cell["by2_n"] - ceiling
        mean_delta = round(cell["mean"] - base[key]["mean"], 4)
        over = delta > 0
        if (fmt, band) in GATED and over:
            fail = True
        print(
            f"GATE {label} {fmt} {band} k2={cell['by2_n']} ceiling={ceiling} delta={delta} "
            f"mean_delta={mean_delta:+.4f} over={over}",
            flush=True,
        )
    return not fail


def unit_of(kit, band, team=0, slot=0):
    ncap.CTX["opt"] = "N"
    ncap.CTX["build"] = BUILDS[band]
    return m.Unit(kit, "mid", "live", ncap.CTX["lo"], ncap.CTX["hi"], team, slot)


def opening_census(playable, cells):
    """Bar of 2, full HP, one foe. Live printed score versus total expected damage."""
    ncap.CTX["build"] = "C2"
    rows = []
    disagree = []
    per = defaultdict(Counter)
    ties = 0
    typeless_wins = 0
    typed_better_ignored = 0
    ap_waste = 0
    for ka, kb in ncap.pairs(playable):
        att = unit_of(ka, "mid", 0)
        foe = unit_of(kb, "mid", 1)
        att.ap = 2
        best = None
        best_score = -1.0
        scored = []
        for move in att.attacks:
            if charged_cost(att, move) > att.ap:
                continue
            score, est = dpa_score(att, foe, move, cells, "printed")
            primary, _s = m.preview(att, [foe], move, cells, "current", False)
            scored.append((move, score, est, primary, charged_cost(att, move)))
            if score > best_score:
                best_score = score
                best = (move, score, est, primary, charged_cost(att, move))
        total = max(scored, key=lambda t: (t[3], t[0]["id"]))
        # exact score ties
        top = [t for t in scored if abs(t[1] - best_score) < 1e-9]
        if len(top) > 1:
            ties += 1
        click = best[0]
        per[att.sid][click["id"]] += 1
        if click["id"] != total[0]["id"]:
            disagree.append((att.sid, foe.sid, click["id"], total[0]["id"], round(best[3], 2), round(total[3], 2)))
        # typeless click while a typed legal move deals at least as much expected damage
        if click["base_name"] == "None":
            typed = [t for t in scored if t[0]["base_name"] != "None" and t[3] + 1e-9 >= best[3]]
            if typed:
                typeless_wins += 1
                if typed[0][3] > best[3] + 0.5:
                    typed_better_ignored += 1
        # leftover AP cannot buy a heavier move, and a higher-total move was affordable
        leftover = att.ap - best[4]
        heavier = [t for t in scored if t[0]["ap"] > click["ap"]]
        if leftover > 0 and not heavier and total[3] > best[3] + 0.5:
            ap_waste += 1
        rows.append(best)
    # also bars 4, 6, 10 for the always-click table
    bars = {}
    for bar in (2, 4, 6, 10):
        counts = defaultdict(Counter)
        for ka, kb in ncap.pairs(playable):
            att = unit_of(ka, "mid", 0)
            foe = unit_of(kb, "mid", 1)
            att.ap = bar
            best = None
            best_score = -1.0
            for move in att.attacks:
                if charged_cost(att, move) > att.ap:
                    continue
                score, _est = dpa_score(att, foe, move, cells, "printed")
                if score > best_score:
                    best_score = score
                    best = move
            if best is not None:
                counts[att.sid][best["id"]] += 1
            else:
                counts[att.sid]["__pass__"] += 1
        bars[bar] = {sid: dict(c) for sid, c in counts.items()}
    # selection AP 1
    passed = 0
    clicked = Counter()
    for ka, kb in ncap.pairs(playable):
        att = unit_of(ka, "mid", 0)
        foe = unit_of(kb, "mid", 1)
        att.ap = 1
        best = None
        best_score = -1.0
        for move in att.attacks:
            if charged_cost(att, move) > att.ap:
                continue
            score, _est = dpa_score(att, foe, move, cells, "printed")
            if score > best_score:
                best_score = score
                best = move
        if best is None:
            passed += 1
        else:
            clicked[best["id"]] += 1
    return {
        "disagree": disagree,
        "ties": ties,
        "typeless_wins": typeless_wins,
        "typed_better_ignored": typed_better_ignored,
        "ap_waste": ap_waste,
        "per": {k: dict(v) for k, v in per.items()},
        "bars": bars,
        "ap1_pass": passed,
        "ap1_clicks": dict(clicked),
        "n": len(rows),
    }


def humpacked_probe(playable, cells):
    kit = next(k for k in playable if k["sp"]["id"] == "humpacked")
    foe_kit = next(k for k in playable if k["sp"]["id"] == "keyper")
    att = unit_of(kit, "mid")
    foe = unit_of(foe_kit, "mid", 1)
    att.ap = 2
    out = []
    for move in att.attacks:
        if move["id"] not in ("lean_hit", "zipped_strikes"):
            continue
        printed, est = dpa_score(att, foe, move, cells, "printed")
        effective, _e = dpa_score(att, foe, move, cells, "effective")
        primary, _s = m.preview(att, [foe], move, cells, "current", False)
        out.append({
            "id": move["id"],
            "printed_ap": move["ap"],
            "charged": charged_cost(att, move),
            "hits": move["hits"],
            "power": move["power"],
            "est": round(est, 3),
            "printed_score": round(printed, 3),
            "effective_score": round(effective, 3),
            "clock_hit": round(primary, 3),
        })
    return out


def priority_probe(playable, cells):
    """Slower holder, foe at the PRIOR move's clock hit, foe's chip would KO the holder."""
    cases = []
    misses = 0
    checked = 0
    for ka in playable:
        priors = [mv for mv in ka["attacks"] if mv.get("prior")]
        if not priors:
            continue
        for kb in playable:
            if ka is kb:
                continue
            att = unit_of(ka, "mid", 0)
            foe = unit_of(kb, "mid", 1)
            if att.speed() >= foe.speed():
                continue
            att.ap = 4
            foe.ap = 4
            prior = max(priors, key=lambda mv: mv["power"])
            est = ai_estimate(att, foe, prior)
            if est <= 0:
                continue
            foe.hp = min(foe.hp, est)  # the estimate says this is lethal
            clock_hit, _s = m.preview(att, [foe], prior, cells, "current", False)
            # foe chip
            foe_moves = [mv for mv in foe.attacks if charged_cost(foe, mv) <= foe.ap]
            if not foe_moves:
                continue
            foe_best = max(foe_moves, key=lambda mv: m.preview(foe, [att], mv, cells, "current", False)[0])
            foe_hit, _s = m.preview(foe, [att], foe_best, cells, "current", False)
            if foe_hit < att.hp:
                continue
            checked += 1
            att.hp = min(att.hp, foe_hit)  # user dies if they do not act first
            score_prior, _e = dpa_score(att, foe, prior, cells, "printed")
            best = None
            best_score = -1.0
            for move in att.attacks:
                if charged_cost(att, move) > att.ap:
                    continue
                score, _est = dpa_score(att, foe, move, cells, "printed")
                if score > best_score:
                    best_score = score
                    best = move
            took = best["id"] == prior["id"] if best else False
            if not took:
                misses += 1
                if len(cases) < 8:
                    cases.append({
                        "att": att.sid, "foe": foe.sid, "prior": prior["id"],
                        "click": best["id"] if best else "pass",
                        "prior_score": round(score_prior, 2),
                        "click_score": round(best_score, 2),
                        "est": round(est, 2), "clock_prior": round(clock_hit, 2),
                        "foe_hit": round(foe_hit, 2),
                        "att_spd": round(att.speed(), 1), "foe_spd": round(foe.speed(), 1),
                    })
    # Low-HP band: the foe's hit equals the user's HP, and the user's PRIOR clock-hit equals the foe's HP.
    low_checked = 0
    low_misses = 0
    low_cases = []
    for ka in playable:
        priors = [mv for mv in ka["attacks"] if mv.get("prior") and mv["ap"] <= 4]
        if not priors:
            continue
        for kb in playable:
            if ka is kb:
                continue
            att = unit_of(ka, "mid", 0)
            foe = unit_of(kb, "mid", 1)
            if att.speed() >= foe.speed():
                continue
            att.ap = 4
            foe.ap = 4
            prior = max(priors, key=lambda mv: m.preview(att, [foe], mv, cells, "current", False)[0])
            clock_hit, _s = m.preview(att, [foe], prior, cells, "current", False)
            if clock_hit <= 0:
                continue
            foe_moves = [mv for mv in foe.attacks if charged_cost(foe, mv) <= foe.ap]
            if not foe_moves:
                continue
            foe_best = max(foe_moves, key=lambda mv: m.preview(foe, [att], mv, cells, "current", False)[0])
            foe_hit, _s = m.preview(foe, [att], foe_best, cells, "current", False)
            if foe_hit <= 0:
                continue
            foe.hp = clock_hit
            att.hp = foe_hit
            low_checked += 1
            best = None
            best_score = -1.0
            for move in att.attacks:
                if charged_cost(att, move) > att.ap:
                    continue
                score, _est = dpa_score(att, foe, move, cells, "printed")
                if score > best_score:
                    best_score = score
                    best = move
            took = best is not None and best["id"] == prior["id"]
            if not took:
                low_misses += 1
                if len(low_cases) < 6:
                    low_cases.append({
                        "att": att.sid, "foe": foe.sid, "prior": prior["id"],
                        "click": best["id"] if best else "pass",
                        "att_hp": round(att.hp, 2), "foe_hp": round(foe.hp, 2),
                        "att_spd": round(att.speed(), 1), "foe_spd": round(foe.speed(), 1),
                    })
    return {
        "full_hp_checked": checked, "full_hp_misses": misses, "full_hp_cases": cases,
        "low_hp_checked": low_checked, "low_hp_misses": low_misses, "low_hp_cases": low_cases,
    }


def pressure_and_lethal_probe(playable, cells):
    """Two equal foes. Slot 0 holds Automated Pressure. Damage term uses the vulnerable foe for every action."""
    a = next(k for k in playable if k["sp"]["id"] == "kitsauto")
    b = next(k for k in playable if k["sp"]["id"] == "blockwyrm")
    att = unit_of(a, "mid", 0)
    s0 = unit_of(b, "mid", 1, 0)
    s1 = unit_of(b, "mid", 1, 1)
    att.ap = 4
    # equal HP
    move = max(att.attacks, key=lambda mv: mv["power"])
    est0 = ai_estimate(att, s0, move)
    chem0 = chem_bonus(att, s0, move, est0, cells)
    chem1 = chem_bonus(att, s1, move, est0, cells)
    # low HP in slot 1
    s1.hp = 20
    vuln0 = 1 - s0.hp / s0.maxhp
    vuln1 = 1 - s1.hp / s1.maxhp
    target = s0 if vuln0 >= vuln1 else s1
    est_vuln = ai_estimate(att, target, move)
    dpa = 0.0 if move["ap"] <= 0 else est_vuln / move["ap"] * 10.0
    lethal = 50.0 if est_vuln >= target.hp else 0.0
    score0 = dpa + lethal + chem_bonus(att, s0, move, est_vuln, cells)
    score1 = dpa + lethal + chem_bonus(att, s1, move, est_vuln, cells)
    return {
        "move": move["id"],
        "equal_chem0": round(chem0, 3),
        "equal_chem1": round(chem1, 3),
        "slot0_wins_tie": True,
        "low_slot": 1,
        "vulnerable_is_slot": 0 if target is s0 else 1,
        "score_slot0": round(score0, 3),
        "score_slot1": round(score1, 3),
        "keeps_slot0": score0 >= score1,
        "est_on_vulnerable": round(est_vuln, 2),
        "clock_on_slot1": round(m.preview(att, [s1], move, cells, "current", False)[0], 2),
        "clock_on_slot0": round(m.preview(att, [s0], move, cells, "current", False)[0], 2),
    }


def utility_scores(playable, cells, moves):
    """Quiet mirror and the faster-foe blank, for the landed D-30 branches and the holes."""
    ncap.CTX["build"] = "C2"

    def kit(sid):
        return next(k for k in playable if k["sp"]["id"] == sid)

    def parse_amount(text, kind):
        if kind not in (text or ""):
            return 0
        # first payload of that kind
        for part in text.split("|"):
            if part.startswith(kind):
                bits = part.split(":")
                # GainAP:1 / DrainAP:1 / TransferAP:2 / BankAPUntilNextTurn:5
                if len(bits) > 1 and bits[1].lstrip("-").isdigit():
                    return int(bits[1])
        return 0

    def best_hit(att, foe, ap):
        best = 0.0
        for move in att.attacks:
            if move.get("utility_kind"):
                continue
            if charged_cost(att, move) > ap:
                continue
            best = max(best, ai_estimate(att, foe, move))
        return best

    def cheapest(att):
        costs = [charged_cost(att, mv) for mv in att.attacks if not mv.get("utility_kind")]
        return min(costs) if costs else -1

    results = {"lines": {}, "probes": []}

    def line_for(sid, foe_sid, extra_moves):
        att_k = kit(sid)
        foe_k = kit(foe_sid)
        att = unit_of(att_k, "mid")
        foe = unit_of(foe_k, "mid", 1)
        att.ap = 0
        foe.ap = 0
        cd = Counter()
        clicks_a = []
        clicks_u = []
        catalog = list(att.attacks) + extra_moves
        for _turn in range(8):
            att.ap = min(m.AP_CAP, att.ap + m.AP_PER_TURN)
            foe.ap = min(m.AP_CAP, foe.ap + m.AP_PER_TURN)
            for mid in list(cd):
                cd[mid] -= 1
                if cd[mid] <= 0:
                    del cd[mid]
            # aggressive
            best_a = None
            best_as = -1.0
            best_u = None
            best_us = -1.0
            for move in catalog:
                if cd.get(move["id"], 0) > 0:
                    continue
                cost = charged_cost(att, move) if move in att.attacks else move["ap"]
                if cost > att.ap:
                    continue
                if not move.get("utility_kind"):
                    sc, _e = dpa_score(att, foe, move, cells, "printed")
                    if sc > best_as:
                        best_as = sc
                        best_a = move
                    # utility damage branch
                    est = ai_estimate(att, foe, move)
                    us = (est / cost * 2.0 - cost) if cost > 0 else 0.0
                    us += chem_bonus(att, foe, move, est, cells)
                else:
                    sc = 0.1
                    if sc > best_as:
                        best_as = sc
                        best_a = move
                    us = utility_of(att, foe, move, cost, catalog)
                if us > best_us:
                    best_us = us
                    best_u = move
            ca = best_a["id"] if best_a else "pass"
            cu = best_u["id"] if best_u else "pass"
            clicks_a.append(ca)
            clicks_u.append(cu)
            chosen = best_u or best_a
            if chosen is not None:
                cost = charged_cost(att, chosen) if chosen in att.attacks else chosen["ap"]
                att.ap = max(0, att.ap - cost)
                if chosen.get("recharge"):
                    cd[chosen["id"]] = chosen["recharge"]
                if chosen.get("utility_kind") == "gain":
                    att.ap = min(m.AP_CAP, att.ap + chosen.get("amount", 0))
        return clicks_a, clicks_u

    def utility_of(att, foe, move, cost, catalog):
        kind = move.get("utility_kind")
        if kind in ("drain", "steal"):
            removed = min(move.get("amount", 0), foe.ap)
            if removed <= 0:
                value = 0.0
            else:
                acts_first = att.speed() > foe.speed()
                cheap = cheapest(foe)
                blanks = acts_first and cheap >= 0 and foe.ap - removed < cheap
                value = best_hit(foe, att, foe.ap) if blanks else removed * 4.0
            score = value * 2.0 / max(2, cost)
        elif kind == "gain":
            ap_after = max(0, att.ap - cost)
            gained = min(move.get("amount", 0), m.AP_CAP - ap_after)
            unlock = max(0.0, best_hit(att, foe, ap_after + gained) - best_hit(att, foe, ap_after))
            # boss lookahead, grind only, matching the skip rules
            look = 0.0
            if move.get("boss_look"):
                nxt_wo = min(m.AP_CAP, ap_after + m.AP_PER_TURN)
                nxt_w = min(m.AP_CAP, ap_after + gained + m.AP_PER_TURN)
                gcost = 6
                if not (gcost <= ap_after + gained or gcost <= nxt_wo or gcost > nxt_w):
                    look = max(0.0, move["boss_est"] - best_hit(att, foe, nxt_wo))
            score = (unlock + look) * 2.0 / max(2, cost)
        elif kind == "bank":
            score = 0.0
        elif kind == "window":
            # still the flat category bonus
            score = 30.0 + (10.0 if not foe.statuses else 0.0)
        elif kind == "empty":
            score = 30.0 + (10.0 if not foe.statuses else 0.0)
        else:
            score = 0.0
        if cost > 0:
            score -= cost
        if move.get("boss_only") and att.ap >= cost:
            score += 60.0
        return score

    # Deghoul tax vs gas, mirror (same speed: drain does not blank) and vs crackett? use a slow foe
    deg = kit("deghoul")
    tax = {
        "id": "transaction_tax", "ap": 1, "power": 0, "hits": 1, "acc": 0, "melee": False,
        "type": 0, "recharge": 0, "utility_kind": "drain", "amount": 1, "prior": False,
        "base_name": "Gas", "spread": False, "override": False,
    }
    leak = {
        "id": "memory_leak", "ap": 2, "power": 0, "hits": 1, "acc": 0, "melee": False,
        "type": 4, "recharge": 2, "utility_kind": "window", "amount": 2, "prior": False,
        "base_name": "Encrypted", "spread": False, "override": False,
    }
    reserve = {
        "id": "ap_reserve", "ap": 0, "power": 0, "hits": 1, "acc": 0, "melee": False,
        "type": 0, "recharge": 0, "utility_kind": "bank", "amount": 5, "prior": False,
        "base_name": "Staked", "spread": False, "override": False,
    }
    feint = {
        "id": "fox_feint", "ap": 1, "power": 0, "hits": 1, "acc": 0, "melee": False,
        "type": 11, "recharge": 999, "utility_kind": "window", "amount": 0, "prior": False,
        "base_name": "Bot", "spread": False, "override": False,
    }
    focus = {
        "id": "crystal_focus", "ap": 0, "power": 0, "hits": 1, "acc": 0, "melee": False,
        "type": 6, "recharge": 0, "utility_kind": "empty", "amount": 0, "prior": False,
        "base_name": "Frozen", "spread": False, "override": False,
    }
    spark = {
        "id": "lossless_spark", "ap": 0, "power": 32, "hits": 1, "acc": 95, "melee": True,
        "type": 10, "recharge": 0, "utility_kind": "", "prior": False, "base_name": "Compressed",
        "spread": False, "override": False,
    }
    trickle = {
        "id": "trickle_charge", "ap": 0, "power": 0, "hits": 1, "acc": 0, "melee": False,
        "type": 11, "recharge": 0, "utility_kind": "gain", "amount": 1, "prior": False,
        "base_name": "Bot", "spread": False, "override": False,
    }

    lines = {}
    lines["deghoul"] = {
        "aggressive": line_for("deghoul", "deghoul", [tax])[0],
        "utility": line_for("deghoul", "deghoul", [tax])[1],
    }
    lines["keyper"] = {
        "aggressive": line_for("keyper", "keyper", [leak])[0],
        "utility": line_for("keyper", "keyper", [leak])[1],
    }
    lines["rattlestake"] = {
        "aggressive": line_for("rattlestake", "rattlestake", [reserve])[0],
        "utility": line_for("rattlestake", "rattlestake", [reserve])[1],
    }
    lines["kitsauto"] = {
        "aggressive": line_for("kitsauto", "kitsauto", [feint])[0],
        "utility": line_for("kitsauto", "kitsauto", [feint])[1],
    }
    # one-board scores
    probes = []

    def board(att_sid, foe_sid, att_ap, foe_ap, move, foe_speed=None):
        att = unit_of(kit(att_sid), "mid")
        foe = unit_of(kit(foe_sid), "mid", 1)
        att.ap = att_ap
        foe.ap = foe_ap
        if foe_speed is not None:
            foe.base["spd"] = foe_speed
        chip = None
        chip_s = -1.0
        for mv in att.attacks:
            if charged_cost(att, mv) > att.ap:
                continue
            sc, est = dpa_score(att, foe, mv, cells, "printed")
            if sc > chip_s:
                chip_s = sc
                chip = (mv, sc, est)
        us = utility_of(att, foe, move, move["ap"], att.attacks) if move.get("utility_kind") else None
        if move.get("utility_kind") == "" and move.get("power", 0) > 0:
            # damaging 0-cost: aggressive printed path
            sc, est = dpa_score(att, foe, move, cells, "printed")
            us_d = 0.0 if move["ap"] <= 0 else (est / max(1, move["ap"]) * 2.0)
            return {
                "board": f"{att_sid} ap{att_ap} vs {foe_sid} ap{foe_ap}",
                "move": move["id"], "utility": round(us_d, 3), "aggressive": round(sc, 3),
                "chip": chip[0]["id"] if chip else "none", "chip_aggressive": round(chip[1], 3) if chip else None,
                "est": round(est, 3),
            }
        return {
            "board": f"{att_sid} ap{att_ap} vs {foe_sid} ap{foe_ap} spd {round(att.speed(),1)}/{round(foe.speed(),1)}",
            "move": move["id"], "utility": round(us, 3) if us is not None else None,
            "chip": chip[0]["id"] if chip else "none",
            "chip_utility_damage": None,
            "chip_aggressive": round(chip[1], 3) if chip else None,
        }

    # fill chip utility damage on a couple of boards explicitly
    def chip_utility(att, foe, move):
        est = ai_estimate(att, foe, move)
        cost = charged_cost(att, move)
        us = (est / cost * 2.0 - cost) if cost > 0 else 0.0
        us += chem_bonus(att, foe, move, est, cells)
        return us, est

    att = unit_of(kit("deghoul"), "mid")
    foe = unit_of(kit("deghoul"), "mid", 1)
    att.ap, foe.ap = 2, 2
    gas = next(mv for mv in att.attacks if mv["id"] == "gas_bump")
    gu, gest = chip_utility(att, foe, gas)
    tu = utility_of(att, foe, tax, 1, att.attacks)
    probes.append({"id": "tax_mirror", "utility_tax": round(tu, 3), "utility_gas": round(gu, 3),
                   "gas_est": round(gest, 3), "acts_first": att.speed() > foe.speed()})
    foe.base["spd"] = 1
    foe.ap = 2
    tu2 = utility_of(att, foe, tax, 1, att.attacks)
    probes.append({"id": "tax_faster_blank", "utility_tax": round(tu2, 3), "utility_gas": round(gu, 3),
                   "foe_ap": 2, "acts_first": True})
    foe.ap = 6
    tu3 = utility_of(att, foe, tax, 1, att.attacks)
    probes.append({"id": "tax_faster_carry", "utility_tax": round(tu3, 3), "utility_gas": round(gu, 3), "foe_ap": 6})
    foe.ap = 0
    tu4 = utility_of(att, foe, tax, 1, att.attacks)
    probes.append({"id": "tax_empty", "utility_tax": round(tu4, 3), "utility_gas": round(gu, 3)})

    att = unit_of(kit("keyper"), "mid")
    foe = unit_of(kit("keyper"), "mid", 1)
    att.ap, foe.ap = 2, 2
    cipher = next(mv for mv in att.attacks if mv["id"] == "cipher_shot")
    cu, cest = chip_utility(att, foe, cipher)
    lu = utility_of(att, foe, leak, 2, att.attacks)
    probes.append({"id": "leak_mirror", "utility_leak": round(lu, 3), "utility_cipher": round(cu, 3),
                   "cipher_est": round(cest, 3), "leak_reads_recharge": False})
    tank = unit_of(kit("blockwyrm"), "mid", 1)
    tank.ap = 2
    cu_t, cest_t = chip_utility(att, tank, cipher)
    lu_t = utility_of(att, tank, leak, 2, att.attacks)
    probes.append({"id": "leak_vs_blockwyrm", "utility_leak": round(lu_t, 3), "utility_cipher": round(cu_t, 3),
                   "cipher_est": round(cest_t, 3)})

    att = unit_of(kit("rattlestake"), "mid")
    foe = unit_of(kit("rattlestake"), "mid", 1)
    att.ap = 2
    shot = next(mv for mv in att.attacks if mv["power"] > 0 and charged_cost(att, mv) <= 2)
    su, _s = chip_utility(att, foe, shot)
    ru = utility_of(att, foe, reserve, 0, att.attacks)
    probes.append({"id": "reserve_vs_chip", "utility_reserve": round(ru, 3), "utility_chip": round(su, 3),
                   "chip": shot["id"], "swap_score": 1.0, "reserve_loses_to_swap": ru < 1.0})

    att = unit_of(kit("kitsauto"), "mid")
    foe = unit_of(kit("kitsauto"), "mid", 1)
    att.ap = 2
    strike = next(mv for mv in att.attacks if mv["id"] == "refined_striker")
    ku, kest = chip_utility(att, foe, strike)
    fu = utility_of(att, foe, feint, 1, att.attacks)
    probes.append({"id": "feint_vs_striker", "utility_feint": round(fu, 3), "utility_striker": round(ku, 3),
                   "striker_est": round(kest, 3)})

    # crystal focus vs gas at 2 AP on a gas body that does not learn it (probe only)
    att = unit_of(kit("deghoul"), "mid")
    foe = unit_of(kit("deghoul"), "mid", 1)
    att.ap = 2
    gu, _g = chip_utility(att, foe, gas)
    fu = utility_of(att, foe, focus, 0, att.attacks)
    probes.append({"id": "focus_ungated", "utility_focus": round(fu, 3), "utility_gas": round(gu, 3)})

    # 0 AP spark vs trickle, neutral, flag imagined true, bar 0
    att = unit_of(kit("humpacked"), "mid")
    foe = unit_of(kit("keyper"), "mid", 1)
    att.ap = 0
    sc, est = dpa_score(att, foe, spark, cells, "printed")
    tr = utility_of(att, foe, trickle, 0, att.attacks)
    probes.append({"id": "spark_vs_trickle", "aggressive_spark": round(sc, 3), "spark_est": round(est, 3),
                   "utility_trickle": round(tr, 3), "utility_spark_damage_term": 0.0,
                   "non_damage_floor": 0.1, "swap": 0.05})

    # router immediate gift, slower giver
    probes.append({"id": "router_no_speed_test", "note": "TransferAP scores the ally's current AP plus the gift with no speed test",
                   "check": "C16"})

    # meme chemistry
    wild = next(mv for mv in [] ) if False else {
        "id": "wildcard_swap", "ap": 2, "power": 33, "hits": 1, "acc": 95, "melee": True,
        "type": 14, "recharge": 0, "utility_kind": "", "prior": False, "base_name": "Meme",
        "spread": False, "override": False,
    }
    att = unit_of(kit("deghoul"), "mid")
    # a foe weak to Gas (attacker type 2). Find a defender where (2, d) is a cell.
    gas_foe = None
    for k in playable:
        rel, _c = m.relation(cells, 2, k["sp"]["type"])
        if rel == "adv":
            gas_foe = k
            break
    foe = unit_of(gas_foe, "mid", 1)
    att.ap = 2
    gas_sc, gas_est = dpa_score(att, foe, gas, cells, "printed")
    wild_sc, wild_est = dpa_score(att, foe, wild, cells, "printed")
    # typeless inherit: a copy of gas with type 0
    typeless = dict(gas)
    typeless["id"] = "typeless_copy"
    typeless["type"] = 0
    typeless["base_name"] = "None"
    tl_sc, tl_est = dpa_score(att, foe, typeless, cells, "printed")
    probes.append({
        "id": "meme_vs_inherit",
        "foe": foe.sid,
        "gas_score": round(gas_sc, 3), "gas_chem": round(chem_bonus(att, foe, gas, gas_est, cells), 3),
        "wildcard_score": round(wild_sc, 3), "wildcard_chem": round(chem_bonus(att, foe, wild, wild_est, cells), 3),
        "typeless_inherit_chem": round(chem_bonus(att, foe, typeless, tl_est, cells), 3),
        "wildcard_type": 14,
    })

    # self gain immediate unlock on bean sip at 2 AP, cofi base stats
    # Build a tiny attacker from keyper's unit shape but we'll compute with a manual est.
    cofi_beam_power = int(float(moves["civet_beam"]["Power"]))
    cofi_ratk = 24
    # mid-like def of a mirror cofi is 84 melee / ranged def from asset. Use keyper as the foe body for the damage term.
    foe = unit_of(kit("keyper"), "mid", 1)
    # synthetic cofi attacker: copy keyper unit then overwrite base stats to cofi species base (no cycle; bosses excluded)
    cofi = unit_of(kit("keyper"), "mid")
    cofi.base["ratk"] = 24
    cofi.base["matk"] = 18
    cofi.base["spd"] = 16
    cofi.sid = "cofi_lootwak"
    beam = {
        "id": "civet_beam", "ap": 2, "power": cofi_beam_power, "hits": 1, "acc": 95, "melee": False,
        "type": 9, "recharge": 0, "utility_kind": "", "prior": False, "base_name": "Staked",
        "spread": False, "override": False,
    }
    # grind est
    grind = {
        "id": "grind_tax", "ap": 6, "power": 30, "hits": 3, "acc": 95, "melee": False,
        "type": 9, "recharge": 2, "utility_kind": "", "prior": False, "base_name": "Staked",
        "spread": True, "override": False, "boss_only": True,
    }
    sip = {
        "id": "bean_sip", "ap": 1, "power": 0, "hits": 1, "acc": 0, "melee": False,
        "type": 9, "recharge": 2, "utility_kind": "gain", "amount": 1, "prior": True,
        "base_name": "Staked", "spread": False, "override": False, "boss_look": True,
        "boss_est": ai_estimate(cofi, foe, grind), "boss_only": False,
    }
    cofi.attacks = [beam, grind]
    cofi.ap = 2
    sip_u = utility_of(cofi, foe, sip, 1, [beam, grind])
    beam_u, beam_est = chip_utility(cofi, foe, beam)
    # beam_utility uses chem; chip_utility needs charged cost. beam not in cofi.attacks so charged_cost won't see streamlined. OK.
    probes.append({
        "id": "sip_vs_beam_ap2",
        "utility_sip": round(sip_u, 3),
        "utility_beam": round(beam_u, 3),
        "beam_est": round(beam_est, 3),
        "grind_est": round(sip["boss_est"], 3),
        "note": "UnlockValue treats the +1 as spendable this turn, so Sip beats Beam while Grind is still out of reach",
    })
    cofi.ap = 4
    sip_u4 = utility_of(cofi, foe, sip, 1, [beam, grind])
    probes.append({"id": "sip_vs_beam_ap4", "utility_sip": round(sip_u4, 3), "utility_beam": round(beam_u, 3)})

    results["lines"] = {k: {"aggressive": v["aggressive"], "utility": v["utility"]} for k, v in lines.items()}
    results["probes"] = probes
    # silence unused
    _ = (parse_amount, deg, focus)
    return results


def deny_priority_count(playable):
    """Pairs where the user is faster but the foe's cheapest hit is PRIOR, so a non-priority drain does not land first."""
    n = 0
    bad = 0
    examples = []
    for ka in playable:
        for kb in playable:
            if ka is kb:
                continue
            att = unit_of(ka, "mid")
            foe = unit_of(kb, "mid", 1)
            foe_priors = [mv for mv in foe.attacks if mv.get("prior")]
            if not foe_priors:
                continue
            if not (att.speed() > foe.speed()):
                continue
            n += 1
            # DenyValue would say actsFirst. The foe's PRIOR hit is in the priority block, ahead of a non-priority drain.
            bad += 1
            if len(examples) < 6:
                examples.append((att.sid, round(att.speed(), 1), foe.sid, round(foe.speed(), 1), foe_priors[0]["id"]))
    return {"faster_than_prior_holder": n, "misread": bad, "examples": examples}


def bench_scores():
    return {
        "aggressive_swap": 0.05,
        "aggressive_chip_floor": "DamagePerAP * 10, far above 0.05 while any damaging move is legal",
        "utility_swap": 1.0,
        "utility_pass": 0.0,
        "utility_bank": 0.0,
        "bank_loses_to_swap": True,
    }


def wall_probe(playable, cells):
    kit = next(k for k in playable if k["sp"]["id"] == "cinislug")
    foe_k = next(k for k in playable if k["sp"]["id"] == "blockwyrm")
    att = unit_of(kit, "mid")
    foe = unit_of(foe_k, "mid", 1)
    move = next(mv for mv in att.attacks if mv["id"] == "baseline_shot")
    est = ai_estimate(att, foe, move)
    clock, _r = m.preview(att, [foe], move, cells, "current", False)
    return {
        "move": move["id"],
        "estimate": round(est, 3),
        "estimate_into_50_wall": round(est * 0.5, 3),
        "clock_hit": round(clock, 3),
        "estimate_changes_when_wall_is_up": False,
    }


def defensive_divisor(playable):
    """No-target DamagePerAP divides by defense 100. Target-aware uses the foe's defense."""
    att_k = next(k for k in playable if k["sp"]["id"] == "blockwyrm")
    foe_k = next(k for k in playable if k["sp"]["id"] == "validape")
    att = unit_of(att_k, "mid")
    foe = unit_of(foe_k, "mid", 1)
    bul = next(mv for mv in att.attacks if mv["id"] == "bulwark_blow")
    stone = next(mv for mv in att.attacks if mv["id"] == "stone_barrage")
    # legacy: def 100, and bulwark override still uses mdef as the ATTACK stat even in the target-aware path
    def legacy(move):
        if move["power"] <= 0 or move["ap"] <= 0:
            return 0.0
        if move.get("override") and move.get("atk_stat") == "MeleeDef":
            atk = att.eff("mdef")
        elif move.get("melee"):
            atk = att.eff("matk")
        else:
            atk = att.eff("ratk")
        hits = move["hits"]
        acc = move["acc"] / 100.0
        return move["power"] * (atk / 100.0) * hits * acc / move["ap"]
    return {
        "bulwark_legacy_dpa": round(legacy(bul), 3),
        "bulwark_target_dpa": round(dpa_score(att, foe, bul, {}, "printed")[0] / 10.0, 3),
        "stone_legacy_dpa": round(legacy(stone), 3),
        "stone_target_dpa": round((ai_estimate(att, foe, stone) / stone["ap"]), 3),
        "bulwark_est_target": round(ai_estimate(att, foe, bul), 3),
        "stone_est_target": round(ai_estimate(att, foe, stone), 3),
        "foe": foe.sid,
        "note": "FindBestAttack calls the no-target overload, so both moves are divided by 100",
    }


def pick_table(by_species, playable):
    dead = []
    always = []
    for kit in playable:
        sid = kit["sp"]["id"]
        casts = by_species.get(sid, Counter())
        total = sum(casts.values())
        ids = [mv["id"] for mv in kit["attacks"]]
        never = [i for i in ids if casts.get(i, 0) == 0]
        if never:
            dead.append((sid, never, total))
        if casts:
            top, n = casts.most_common(1)[0]
            if n == total and total > 0:
                always.append((sid, top, n))
    return dead, always


def main():
    t0 = time.time()
    playable, cells, moves, _species, _kits = prepare()
    print(f"PLAYABLE {len(playable)} lo={ncap.CTX['lo']} hi={ncap.CTX['hi']}", flush=True)

    base, _c, _b = run_grid(playable, cells, "greedy")
    match = all(base[f"{fmt}:{band}"]["by2_n"] == pub for (fmt, band), pub in PUBLISHED.items())
    print(f"S01 published_match={match}", flush=True)

    POLICY["name"] = "printed"
    printed, pcasts, pby = run_grid(playable, cells, "printed")
    gate(printed, base, "printed")

    POLICY["name"] = "effective"
    effective, _e, _eb = run_grid(playable, cells, "effective")
    gate(effective, base, "effective")

    POLICY["name"] = "lookahead"
    look, _l, _lb = run_grid(playable, cells, "lookahead")
    gate(look, base, "lookahead")

    POLICY["name"] = "random"
    POLICY["rng"] = random.Random(SEED)
    rand, _r, _rb = run_grid(playable, cells, "random")
    gate(rand, base, "random")

    POLICY["name"] = "priority"
    prio, _p, _pb = run_grid(playable, cells, "priority", bands=("mid", "late"))
    gate(prio, base, "priority")

    print("PROBE opening", flush=True)
    census = opening_census(playable, cells)
    print(f"S10 disagree={len(census['disagree'])}/{census['n']} ties={census['ties']} "
          f"typeless_over_typed={census['typeless_wins']} typed_strictly_better={census['typed_better_ignored']} "
          f"leftover_waste={census['ap_waste']} ap1_pass={census['ap1_pass']}", flush=True)
    for row in census["disagree"]:
        print(f"DISAGREE {row[0]} vs {row[1]} click={row[2]} total={row[3]} click_hit={row[4]} total_hit={row[5]}", flush=True)
    for sid, counts in sorted(census["per"].items()):
        print(f"OPEN2 {sid} {counts}", flush=True)
    for bar, table in census["bars"].items():
        summary = []
        for sid, counts in sorted(table.items()):
            top = sorted(counts.items(), key=lambda kv: -kv[1])
            summary.append(f"{sid}:" + ",".join(f"{k}={v}" for k, v in top))
        print(f"BAR {bar} " + " | ".join(summary), flush=True)
    print(f"AP1 clicks={census['ap1_clicks']} pass={census['ap1_pass']}", flush=True)

    dead, always = pick_table(pby, playable)
    print("DEAD " + " || ".join(f"{sid}:{never}" for sid, never, _t in dead), flush=True)
    print("ALWAYS " + " | ".join(f"{sid}:{mv}:{n}" for sid, mv, n in always), flush=True)
    print("CASTS " + " | ".join(f"{k}:{v}" for k, v in pcasts.most_common(30)), flush=True)

    print("PROBE humpacked " + str(humpacked_probe(playable, cells)), flush=True)
    pr = priority_probe(playable, cells)
    print(
        f"PROBE priority full_hp_checked={pr['full_hp_checked']} full_hp_misses={pr['full_hp_misses']} "
        f"low_hp_checked={pr['low_hp_checked']} low_hp_misses={pr['low_hp_misses']}",
        flush=True,
    )
    for case in pr["low_hp_cases"]:
        print(f"PRIOR_MISS {case}", flush=True)
    print("PROBE pressure " + str(pressure_and_lethal_probe(playable, cells)), flush=True)
    print("PROBE deny_prior " + str(deny_priority_count(playable)), flush=True)
    print("PROBE wall " + str(wall_probe(playable, cells)), flush=True)
    print("PROBE defensive " + str(defensive_divisor(playable)), flush=True)
    print("PROBE bench " + str(bench_scores()), flush=True)
    util = utility_scores(playable, cells, moves)
    for sid, row in util["lines"].items():
        print(f"QUIET {sid} A={row['aggressive']} U={row['utility']}", flush=True)
    for probe in util["probes"]:
        print(f"UTIL {probe}", flush=True)

    print(f"DONE seconds={time.time() - t0:.1f}", flush=True)


if __name__ == "__main__":
    main()
