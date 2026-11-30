#!/usr/bin/env python3
"""SR-D16 partner-borrow fight clock.

Docs-only. Reads the combat snapshot. Writes JSON next to this script.
Does not modify the snapshot or the git repo.

The N baseline is re-derived by importing the snapshot's hp_no_caps_sim clock
(same 272 ordered species pairs, signature chemistry, current passives).
Borrow variants then run on that same body and damage model, with selection
separated from resolution so borrow timing is meaningful.

Seed is fixed. The clock is expected-damage (no hit roll). Equal Speed uses
the r38 order (team, then slot), not the live 50/50 tie roll.
"""
from __future__ import annotations

import json
import os
import statistics
import sys

SNAP = os.environ.get("CB_SNAP", "/tmp/sr_d16_snapshot")
os.environ["CB_SNAP"] = SNAP
sys.path.insert(0, os.path.join(SNAP, "Docs/Combat/Design"))

import hp_no_caps_sim as hp  # noqa: E402
import passives_statuses_v4_sim as m  # noqa: E402

SEED = 20261102
TURN_CAP = m.TURN_CAP
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_JSON = os.path.join(HERE, "partner_borrow_sr_d16_results.json")

# Published N by-turn-2 shares from HP_SCALING_NO_CAPS_ANALYSIS.md section 4
# and COMBAT_ISSUES_MASTER_V3.md M6. early = C0, mid = C2.
PUBLISHED = {
    ("1v1", "early"): 0.382,
    ("1v1", "mid"): 0.331,
    ("1v1", "late"): 0.191,
    ("2v2", "early"): 0.882,
    ("2v2", "mid"): 0.853,
    ("2v2", "late"): 0.743,
}
BAND_BUILD = {"early": "C0", "mid": "C2", "late": "late"}
VARIANTS = ("0", "a", "b", "c", "p", "a_repay", "a_repay2", "a_t2", "r")
MODES = ("1v1", "2v2")
KITS = ("off", "on")


def load_move_tags():
    tags = {}
    costs = {}
    for mid, row in m.load_moves().items():
        tags[mid] = row.get("Tags") or ""
        try:
            costs[mid] = int(float(row.get("APCost") or 0))
        except ValueError:
            costs[mid] = 0
    return tags, costs


def stamp_priority(playable, tags):
    pri = set()
    for kit in playable:
        for mv in kit["attacks"]:
            raw = tags.get(mv["id"], "")
            mv["priority"] = ("PRIOR" in raw.split("|")) or ("PRIO" in raw.split("|"))
            if mv["priority"]:
                pri.add(mv["id"])
    return pri


def kit_inventory(playable):
    """How the learn pools sit on the AP ladder. Borrow tempo needs a 1 AP leave."""
    have1 = 0
    have3 = 0
    have0 = 0
    species = []
    for kit in playable:
        costs = sorted({mv["ap"] for mv in kit["attacks"]})
        flags = {
            "id": kit["sp"]["id"],
            "costs": costs,
            "has0": 0 in costs,
            "has1": 1 in costs,
            "has3": any(c >= 3 for c in costs),
            "priority": sorted(mv["id"] for mv in kit["attacks"] if mv.get("priority")),
        }
        species.append(flags)
        have1 += flags["has1"]
        have3 += flags["has3"]
        have0 += flags["has0"]
    return {
        "playable": len(playable),
        "with_0_ap_attack": have0,
        "with_1_ap_attack": have1,
        "with_3plus_attack": have3,
        "species": species,
    }


def reproduce_clock(playable, cells):
    """Existing hp_no_caps clock, option N, builds C0 / C2 / late, 1v1 and 2v2."""
    out = {}
    hp.CTX["opt"] = "N"
    for band, build in BAND_BUILD.items():
        hp.CTX["build"] = build
        for mode, copies in (("1v1", 1), ("2v2", 2)):
            n, med, by2, o7, unf, _ff, _ties, stall = hp.clock(playable, cells, copies)
            out[f"{mode}|{band}"] = {
                "n": n,
                "median": med,
                "by2": by2,
                "over7": o7,
                "unfinished": unf,
                "stall": stall,
                "published_by2": PUBLISHED[(mode, band)],
                "match": abs(by2 - PUBLISHED[(mode, band)]) < 0.0015,
            }
    return out


def living(group):
    return [u for u in group if u.alive]


def make_best(cells):
    def best_action_cells(unit, foes, budget):
        best = None
        best_key = None
        for move in unit.attacks:
            if unit.cd.get(move["id"], 0) > 0:
                continue
            if unit.has("Anchored") and move["spread"]:
                continue
            cost = m.move_cost(unit, move, "current")
            if cost > budget:
                continue
            primary, splash = m.preview(unit, foes, move, cells, "current", False)
            typed = 1 if (move["type"] or unit.etype) else 0
            key = (primary, typed, splash, -cost, move["id"])
            if best_key is None or key > best_key:
                best_key = key
                best = {
                    "move": move,
                    "cost": cost,
                    "primary": primary,
                    "splash": splash,
                    "typed": typed,
                    "kind": "move",
                }
        if best is None:
            return {
                "move": None,
                "cost": 0,
                "primary": 0.0,
                "splash": 0.0,
                "typed": 0,
                "kind": "pass",
            }
        return best

    return best_action_cells


def plan_score(actions):
    return (
        sum(a["primary"] for a in actions),
        sum(a["typed"] for a in actions),
        sum(a["splash"] for a in actions),
    )


def slower_than(unit, other):
    us, os_ = unit.speed(), other.speed()
    if us != os_:
        return us < os_
    if unit.team != other.team:
        return unit.team > other.team
    return unit.slot > other.slot


def consider_denial(unit, foes, greedy, kit, turn):
    """Kit-on only. Replace a damage pick with Transaction Tax or Memory Leak.

    Tax: a faster Chainling spends 1 AP to drain 1 from a slower foe who is
    holding 3+ AP (a banked heavy). It gives up this turn's hit.
    Leak: punish a foe sitting on 4+ AP. The -2 lands at the foe's next
    turn start, after regen. Authored recharge 2 blocks the next turn.
    """
    if not kit or greedy["kind"] != "move":
        return greedy
    living_foes = [f for f in foes if f.alive]
    if not living_foes:
        return greedy
    # Memory Leak first: it is the heavier denial, and it costs the whole bar on turn 1.
    leak_ready = unit.cd.get("memory_leak", 0) <= 0 and unit.ap >= 2
    fat = [f for f in living_foes if f.ap >= 4]
    if leak_ready and fat and greedy["primary"] < 28:
        target = max(fat, key=lambda f: (f.ap, f.speed()))
        return {
            "move": {"id": "memory_leak", "priority": False},
            "cost": 2,
            "primary": 0.0,
            "splash": 0.0,
            "typed": 0,
            "kind": "leak",
            "target": target,
        }
    tax_ready = unit.cd.get("transaction_tax", 0) <= 0 and unit.ap >= 1
    bankers = [f for f in living_foes if f.ap >= 3 and slower_than(f, unit)]
    if tax_ready and bankers and greedy["cost"] >= 1:
        # Only tax when the chip we give up is the smaller threat.
        target = max(bankers, key=lambda f: (f.ap, -f.slot))
        if greedy["primary"] < 22 or greedy["cost"] <= 1:
            return {
                "move": {"id": "transaction_tax", "priority": False},
                "cost": 1,
                "primary": 0.0,
                "splash": 0.0,
                "typed": 0,
                "kind": "tax",
                "target": target,
            }
    return greedy


def select_team(units, foes, variant, kit, turn, best_fn):
    """Joint plan for one team. Returns a list of action dicts aligned to units."""
    greedy = []
    for u in units:
        g = best_fn(u, foes, u.ap)
        g = consider_denial(u, foes, g, kit, turn)
        g = dict(g)
        g["solo_ap"] = u.ap
        g["borrow"] = 0
        g["role"] = "solo"
        g["downgrade"] = False
        g["lock"] = 0
        greedy.append(g)

    if len(units) < 2 or variant in ("0", "b", "p"):
        return greedy

    # (r) restores a move a turn-start drain just took. It does not fund a heavy
    # the post-regen bar could not pay. One borrow, and only when team damage rises.
    if variant == "r":
        chosen = greedy
        chosen_score = plan_score(greedy)
        for bi in (0, 1):
            li = 1 - bi
            b = units[bi]
            extra = getattr(b, "turnstart_drain", 0)
            if extra <= 0 or units[li].ap < 1:
                continue
            if greedy[li]["kind"] in ("tax", "leak"):
                continue
            clean = b.ap + extra
            want = best_fn(b, foes, clean)
            if want["kind"] != "move" or want["cost"] > b.ap + 1 or want["cost"] <= b.ap:
                continue
            if want["cost"] > clean:
                continue
            l_act = best_fn(units[li], foes, units[li].ap - 1)
            trial = [dict(greedy[0]), dict(greedy[1])]
            ba = dict(want)
            la = dict(l_act)
            ba["solo_ap"] = b.ap
            ba["borrow"] = 1
            ba["role"] = "borrower"
            ba["downgrade"] = False
            ba["lock"] = 0
            la["solo_ap"] = units[li].ap
            la["borrow"] = 0
            la["role"] = "lender"
            la["downgrade"] = la["cost"] < greedy[li]["cost"] or (
                la["kind"] == "pass" and greedy[li]["kind"] != "pass"
            )
            la["lock"] = 0
            trial[bi] = ba
            trial[li] = la
            score = plan_score(trial)
            if score > chosen_score:
                chosen = trial
                chosen_score = score
        return chosen

    # Tempo: one borrower takes a move that needs +1, lender keeps a legal action on ap-1.
    # a_t2 is the same rule with turn 1 blocked, so a clean 2 AP bar cannot open a 3.
    chosen = greedy
    chosen_score = plan_score(greedy)
    chosen_meta = None
    if variant == "a_t2" and turn <= 1:
        return greedy
    for bi in (0, 1):
        li = 1 - bi
        b, lender = units[bi], units[li]
        if lender.ap < 1 or b.ap < 0:
            continue
        # Denial moves are not upgraded into heavies.
        if greedy[bi]["kind"] in ("tax", "leak"):
            continue
        b_act = best_fn(b, foes, b.ap + 1)
        if b_act["kind"] != "move" or b_act["cost"] > b.ap + 1 or b_act["cost"] <= b.ap:
            continue
        l_act = best_fn(lender, foes, lender.ap - 1)
        # Lender may pass. That is legal unspent AP.
        score = plan_score([b_act, l_act] if bi == 0 else [l_act, b_act])
        if score > chosen_score:
            chosen_score = score
            nxt = [dict(x) for x in greedy]
            ba = dict(b_act)
            la = dict(l_act)
            ba["solo_ap"] = b.ap
            ba["borrow"] = 1
            ba["role"] = "borrower"
            ba["downgrade"] = False
            ba["lock"] = 0
            la["solo_ap"] = lender.ap
            la["borrow"] = 0
            la["role"] = "lender"
            la["downgrade"] = la["cost"] < greedy[li]["cost"] or (
                la["kind"] == "pass" and greedy[li]["kind"] != "pass"
            )
            la["lock"] = 1 if variant == "c" else 0
            nxt[bi] = ba
            nxt[li] = la
            chosen = nxt
            chosen_meta = "tempo"

    if chosen_meta == "tempo":
        return chosen

    # (c) insurance: lock 1 leftover AP only when a post-selection drain exists
    # and the borrower is spending their whole bar. Free if the partner already
    # left 1 unspent. Otherwise the partner downgrades only when a move remains.
    if variant == "c" and kit:
        for bi in (0, 1):
            li = 1 - bi
            if greedy[bi]["kind"] != "move":
                continue
            if greedy[bi]["cost"] != units[bi].ap:
                continue
            if units[li].ap < 1:
                continue
            if greedy[li]["kind"] in ("tax", "leak"):
                continue
            natural = units[li].ap - greedy[li]["cost"]
            if natural >= 1:
                chosen = [dict(x) for x in greedy]
                chosen[bi]["borrow"] = 1
                chosen[bi]["role"] = "borrower"
                chosen[bi]["lock"] = 1
                chosen[li]["role"] = "lender"
                chosen[li]["lock"] = 1
                chosen[li]["downgrade"] = False
                return chosen
            backup = best_fn(units[li], foes, units[li].ap - 1)
            if backup["kind"] == "move" and backup["primary"] > 0:
                chosen = [dict(x) for x in greedy]
                la = dict(backup)
                la["solo_ap"] = units[li].ap
                la["borrow"] = 0
                la["role"] = "lender"
                la["downgrade"] = True
                la["lock"] = 1
                chosen[li] = la
                chosen[bi]["borrow"] = 1
                chosen[bi]["role"] = "borrower"
                chosen[bi]["lock"] = 1
                return chosen
    return greedy


def fee_collector(units):
    """D-03 / D-04 decided timing: after regen, before selection. No cap, floor 0."""
    holders = [u for u in units if u.alive]
    holders.sort(key=lambda u: (-u.speed(), u.team, u.slot))
    pulses = 0
    for h in holders:
        foes = [f for f in units if f.alive and f.team != h.team]
        if not foes:
            continue
        foe = max(foes, key=lambda f: (f.ap, f.speed(), -f.slot))
        if foe.ap > h.ap and foe.ap > 0:
            foe.ap -= 1
            foe.turnstart_drain += 1
            pulses += 1
    return pulses


def order_key(unit, action):
    pri = 0 if action.get("move") and action["move"].get("priority") else 1
    return (pri, -unit.speed(), unit.team, unit.slot)


def partner_of(unit, allies):
    for a in allies:
        if a is not unit and a.alive:
            return a
    return None


def queued_need(partner):
    """AP the partner's queued move still needs if they have not resolved."""
    if partner is None or partner.resolved:
        return 0
    return max(0, partner.queued_cost)


def apply_borrow_at_selection(unit, action, allies, variant):
    """(a) and a_repay move the AP now. (c) only locks it."""
    if action["borrow"] != 1 or action["role"] != "borrower":
        return
    p = partner_of(unit, allies)
    if p is None or p.ap < 1:
        action["borrow"] = 0
        action["role"] = "solo"
        return
    if variant in ("a", "a_repay", "a_repay2", "a_t2", "r"):
        p.ap -= 1
        unit.ap += 1
        unit.borrowed_now += 1
        p.lent_now += 1
        if variant == "a_repay":
            unit.regen_penalty += 1
        elif variant == "a_repay2":
            unit.regen_penalty += 2
    elif variant == "c":
        p.locked += 1
        unit.lock_held += 1


def resolve_shortfall(unit, cost, allies, variant, stats):
    """Return True if the move can be paid. Applies at-cast borrow."""
    if unit.ap >= cost:
        if variant == "c" and unit.lock_held and cost <= unit.ap - 0:
            # Own bar covers it. Release happens in release_unused.
            pass
        return True
    need = cost - unit.ap
    if need != 1:
        return False
    p = partner_of(unit, allies)
    if p is None:
        return False
    if variant == "b":
        if p.ap < 1:
            return False
        p.ap -= 1
        unit.ap += 1
        unit.borrowed_now += 1
        p.lent_now += 1
        if p.queued_cost > 0 and not p.resolved and p.ap < p.queued_cost:
            p.borrow_broke = True
        stats["cast_borrow"] += 1
        return True
    if variant == "p":
        spare = p.ap - queued_need(p)
        if spare < 1 or p.ap < 1:
            return False
        p.ap -= 1
        unit.ap += 1
        unit.borrowed_now += 1
        p.lent_now += 1
        p.regen_penalty += 1
        stats["cast_borrow"] += 1
        stats["regen_tax"] += 1
        return True
    if variant == "c":
        if unit.lock_held <= 0 or p.locked <= 0 or p.ap < 1:
            return False
        # The lock is the partner's unspent AP. Do not take AP they already
        # need for an unresolved move (the lock was only legal surplus / a downgrade
        # that already lowered queued_cost).
        if not p.resolved and p.ap - 1 < p.queued_cost:
            return False
        p.ap -= 1
        p.locked -= 1
        unit.lock_held -= 1
        unit.ap += 1
        unit.borrowed_now += 1
        p.lent_now += 1
        unit.lock_spent += 1
        stats["cast_borrow"] += 1
        return True
    return False


def release_locks(units, variant, stats):
    if variant != "c":
        return
    for u in units:
        if u.lock_held > 0:
            stats["lock_unused"] += u.lock_held
            stats["lock_placed"] += u.lock_held
            u.lock_held = 0
        elif u.lock_spent:
            stats["lock_placed"] += u.lock_spent
        # partner.locked that was not spent is the unused side; counted via lock_held
        u.locked = 0
        u.lock_spent = 0


def new_stats():
    keys = [
        "fights", "actions", "passes", "m1", "m1b", "borrow_fizzle",
        "partner_fizzle", "downgrade", "lock_unused", "lock_placed",
        "fizzle_rescue", "fizzle_chance", "tempo_borrow", "early_heavy",
        "turn1_heavy", "turn2_heavy", "cast_borrow", "regen_tax",
        "fee_pulses", "tax_casts", "leak_casts", "pressure_drains", "reflex_taxes",
        "live_fee_would_fizzle", "selections", "wasted_borrow", "reserve_lost",
    ]
    return {k: 0 for k in keys}


def fight_one(kit_a, kit_b, cells, copies, variant, kit_on, best_fn):
    def make(kit, team):
        units = [m.Unit(kit, "mid", "live", hp.CTX["lo"], hp.CTX["hi"], team, s) for s in range(copies)]
        for u in units:
            u.regen_penalty = 0
            u.leak_incoming = 0
        return units

    a = make(kit_a, 0)
    b = make(kit_b, 1)
    stats = new_stats()
    first_ko = None

    def dead_side():
        if any(not u.alive for u in a) and not any(not u.alive for u in b):
            return 1
        if any(not u.alive for u in b) and not any(not u.alive for u in a):
            return 0
        if any(not u.alive for u in a) and any(not u.alive for u in b):
            return 0
        return None

    for turn in range(1, TURN_CAP + 1):
        units = [u for u in a + b if u.alive]
        for u in units:
            u.turnstart_drain = 0
            u.post_sel_drain = 0
            u.borrowed_now = 0
            u.lent_now = 0
            u.locked = 0
            u.lock_held = 0
            u.lock_spent = 0
            u.resolved = False
            u.queued_cost = 0
            u.borrow_broke = False
            u.pressured = False
            u.reflexed = False
            extra = u.regen_penalty
            u.regen_penalty = 0
            before = u.ap
            m.regen(u, "current")
            if u.leak_incoming:
                # Lands after regen. D-11 passer trace: +2 then -2.
                u.ap = max(0, u.ap - 2)
                u.leak_incoming = 0
                u.turnstart_drain += 2
            if extra > 0:
                gain = max(0, u.ap - before)
                u.ap -= min(gain, extra)
        if kit_on:
            stats["fee_pulses"] += fee_collector(a + b)

        # Counterfactual: a move that was affordable before Fee Collector and is
        # not affordable after would have fizzled under the live queue-build drain.
        pre_note = []
        if kit_on:
            # fee already applied. Reconstruct by adding turnstart_drain back only
            # for the counterfactual pick. We stored the drain on the unit.
            pass

        selected = []
        for team_units, foe_units in ((a, b), (b, a)):
            ready = [u for u in team_units if u.alive]
            foes = [u for u in foe_units if u.alive]
            # Solo AP before borrow, after turn-start drains.
            solo = {id(u): u.ap for u in ready}
            if kit_on:
                for u in ready:
                    # What the best move would have cost on the pre-fee bar.
                    pre = u.ap + u.turnstart_drain
                    if u.turnstart_drain <= 0:
                        continue
                    pre_best = best_fn(u, foes, pre)
                    if pre_best["kind"] == "move" and pre_best["cost"] > u.ap:
                        stats["live_fee_would_fizzle"] += 1
            actions = select_team(ready, foes, variant, kit_on, turn, best_fn)
            for u, act in zip(ready, actions):
                act["solo_ap"] = solo[id(u)]
                apply_borrow_at_selection(u, act, ready, variant)
                u.queued_cost = act["cost"] if act["kind"] != "pass" else 0
                selected.append((u, act))
                stats["selections"] += 1
                if act["downgrade"]:
                    stats["downgrade"] += 1
                if act["kind"] == "pass":
                    stats["passes"] += 1

        selected.sort(key=lambda pair: order_key(pair[0], pair[1]))
        ended = False
        for u, act in selected:
            if not u.alive:
                continue
            foes = [x for x in (b if u.team == 0 else a) if x.alive]
            allies = [x for x in (a if u.team == 0 else b) if x is not u]
            if not foes and act["kind"] == "move":
                break
            kind = act["kind"]
            if kind == "pass":
                u.resolved = True
                u.queued_cost = 0
                continue
            stats["actions"] += 1
            cost = act["cost"]
            solo_ap = act["solo_ap"]
            drained_after = u.post_sel_drain
            paid = resolve_shortfall(u, cost, allies, variant, stats)
            if not paid or u.ap < cost:
                # M1 is only a shortfall from a passive or turn-start drain on a
                # move that was legal at selection. A borrow that does not come
                # through is reserve_lost. A faster foe's active drain is M1b.
                if u.borrowed_now:
                    stats["wasted_borrow"] += 1
                post = drained_after + u.post_sel_drain
                if u.borrow_broke or (u.lent_now and u.ap < cost and act.get("role") == "lender"):
                    stats["borrow_fizzle"] += 1
                    stats["partner_fizzle"] += 1
                elif post > 0:
                    stats["m1b"] += 1
                    stats["fizzle_chance"] += 1
                elif cost <= solo_ap:
                    stats["m1"] += 1
                else:
                    stats["reserve_lost"] += 1
                u.resolved = True
                u.queued_cost = 0
                continue
            # Paid, possibly via borrow.
            borrowed = u.borrowed_now
            if borrowed and cost > solo_ap:
                stats["tempo_borrow"] += 1
                if cost >= 3 and turn <= 2:
                    stats["early_heavy"] += 1
                    if turn == 1:
                        stats["turn1_heavy"] += 1
                    else:
                        stats["turn2_heavy"] += 1
            if borrowed and solo_ap >= cost and (drained_after > 0 or u.post_sel_drain > 0):
                stats["fizzle_rescue"] += 1
                stats["fizzle_chance"] += 1
            elif (drained_after > 0 or u.post_sel_drain > 0) and solo_ap >= cost and u.ap >= cost and not borrowed:
                # Drain happened but own bar still covered it.
                pass
            elif not borrowed and u.ap >= cost and solo_ap < cost:
                pass

            if kind == "tax":
                u.ap -= cost
                target = act.get("target")
                if target is None or not target.alive:
                    target = min(foes, key=lambda f: (f.hp, f.slot)) if foes else None
                if target is not None and target.alive and target.ap > 0:
                    target.ap -= 1
                    target.post_sel_drain += 1
                    stats["tax_casts"] += 1
                u.resolved = True
                u.queued_cost = 0
            elif kind == "leak":
                u.ap -= cost
                target = act.get("target")
                if target is None or not target.alive:
                    target = max(foes, key=lambda f: f.ap) if foes else None
                if target is not None:
                    target.leak_incoming = 1
                    stats["leak_casts"] += 1
                u.cd["memory_leak"] = 2
                u.resolved = True
                u.queued_cost = 0
            else:
                # Damage. cast_move pays the cost from the current bar.
                move = act["move"]
                m.cast_move(u, foes, partner_of(u, allies), move, cells, "current", False, True, chem_on=True)
                if kit_on:
                    # Automated Pressure: first foe to target each holder, after pay.
                    for foe in foes:
                        if not foe.alive and foe.hp <= 0:
                            pass
                        if foe.pressured:
                            continue
                        # Targeted if this move could hit them: cast_move already
                        # hit living foes that were legal targets. Count a foe
                        # that took damage this action via foe.took, which regen
                        # clears and cast sets.
                    for foe in list(foes):
                        if getattr(foe, "took", False) and not foe.pressured:
                            foe.pressured = True
                            if u.ap > 0:
                                u.ap -= 1
                                u.post_sel_drain += 1
                                stats["pressure_drains"] += 1
                            if not foe.reflexed and foe.alive:
                                foe.reflexed = True
                                u.apply_status("Taxed", 1, True)
                                stats["reflex_taxes"] += 1
                            elif not foe.reflexed and not foe.alive:
                                foe.reflexed = True
                                u.apply_status("Taxed", 1, True)
                                stats["reflex_taxes"] += 1
                u.resolved = True
                u.queued_cost = 0
            if dead_side() is not None or any(not x.alive for x in a) or any(not x.alive for x in b):
                # KO during the action. Same rule as the r38 clock: first dead side ends it.
                if any(not x.alive for x in a) or any(not x.alive for x in b):
                    first_ko = turn
                    ended = True
                    break
        if ended:
            release_locks(a + b, variant, stats)
            return first_ko, stats
        release_locks(a + b, variant, stats)
        for u in a + b:
            m.end_unit(u, "current")
        if any(not x.alive for x in a) or any(not x.alive for x in b):
            return turn, stats
    return TURN_CAP + 1, stats


def merge_stats(total, part, ko):
    total["kos"].append(ko)
    for k, v in part.items():
        if k == "fights":
            continue
        total[k] += v


def summarize_cell(kos, st):
    n = len(kos)
    med = statistics.median(kos) if kos else None
    by2 = sum(1 for k in kos if k <= 2) / n if n else 0.0
    over7 = sum(1 for k in kos if k > 7) / n if n else 0.0
    unf = sum(1 for k in kos if k > TURN_CAP) / n if n else 0.0
    actions = st["actions"] or 1
    sels = st["selections"] or 1
    return {
        "n": n,
        "median": med,
        "by2": by2,
        "over7": over7,
        "unfinished": unf,
        "m4_stall": bool(med is not None and (med > 7 or over7 >= 0.08)),
        "m1": st["m1"],
        "m1_rate": st["m1"] / actions,
        "m1b": st["m1b"],
        "m1b_rate": st["m1b"] / actions,
        "borrow_fizzle": st["borrow_fizzle"],
        "partner_fizzle": st["partner_fizzle"],
        "partner_fizzle_rate": st["partner_fizzle"] / actions,
        "downgrade": st["downgrade"],
        "downgrade_per_fight": st["downgrade"] / n if n else 0.0,
        "lock_unused": st["lock_unused"],
        "lock_placed": st["lock_placed"],
        "unused_lock_share": (st["lock_unused"] / st["lock_placed"]) if st["lock_placed"] else 0.0,
        "fizzle_rescue": st["fizzle_rescue"],
        "fizzle_chance": st["fizzle_chance"],
        "rescue_rate": (st["fizzle_rescue"] / st["fizzle_chance"]) if st["fizzle_chance"] else 0.0,
        "tempo_borrow": st["tempo_borrow"],
        "tempo_per_fight": st["tempo_borrow"] / n if n else 0.0,
        "early_heavy": st["early_heavy"],
        "early_heavy_per_fight": st["early_heavy"] / n if n else 0.0,
        "turn1_heavy": st["turn1_heavy"],
        "turn2_heavy": st["turn2_heavy"],
        "passes": st["passes"],
        "fee_pulses": st["fee_pulses"],
        "tax_casts": st["tax_casts"],
        "leak_casts": st["leak_casts"],
        "pressure_drains": st["pressure_drains"],
        "reflex_taxes": st["reflex_taxes"],
        "live_fee_would_fizzle": st["live_fee_would_fizzle"],
        "selections": st["selections"],
        "actions": st["actions"],
        "wasted_borrow": st["wasted_borrow"],
        "reserve_lost": st["reserve_lost"],
    }


def router_ledger():
    """Turn-1 AP traces for the decided router gift vs borrow. Not a fight."""
    # Decided D-14: router costs 1, ally gains +2. Both start at 2 (AP_PER_TURN).
    giver, receiver = 2, 2
    giver_after = giver - 1
    receiver_after = receiver + 2
    borrow_only_receiver = 2 + 1
    borrow_only_giver = 2 - 1
    stack_receiver = receiver_after + 1  # also borrow the giver's leftover 1
    stack_giver = giver_after - 1
    return {
        "start_each": 2,
        "router_cost_decided": 1,
        "router_gift_decided": 2,
        "router_giver_after": giver_after,
        "router_receiver_after": receiver_after,
        "router_enables_3ap": receiver_after >= 3,
        "router_enables_4ap": receiver_after >= 4,
        "borrow_only_receiver": borrow_only_receiver,
        "borrow_only_giver": borrow_only_giver,
        "borrow_enables_3ap": borrow_only_receiver >= 3,
        "borrow_enables_4ap": borrow_only_receiver >= 4,
        "stack_receiver": stack_receiver,
        "stack_giver": stack_giver,
        "note": (
            "Live projection only counts a faster ally's gift "
            "(ResolveCommittedFasterGiftAp). A slower router's +2 is not spendable "
            "at selection. Borrow of the giver's leftover 1 can be selected only if "
            "that leftover is already unspent, which a 1-cost router leaves."
        ),
    }


def run_grid(playable, cells, best_fn):
    cells_out = {}
    for kit_on, kit_name in ((False, "off"), (True, "on")):
        for mode, copies in (("1v1", 1), ("2v2", 2)):
            for band, build in BAND_BUILD.items():
                hp.CTX["opt"] = "N"
                hp.CTX["build"] = build
                for variant in VARIANTS:
                    if mode == "1v1" and variant != "0":
                        # Borrow has no active partner. Skip the duplicate grid;
                        # the report marks these N/A and copies variant 0.
                        continue
                    total = new_stats()
                    total["kos"] = []
                    total["fights"] = 0
                    for ka, kb in hp.pairs(playable):
                        ko, st = fight_one(ka, kb, cells, copies, variant, kit_on, best_fn)
                        total["fights"] += 1
                        merge_stats(total, st, ko)
                    key = f"{variant}|{mode}|{band}|{kit_name}"
                    cells_out[key] = summarize_cell(total["kos"], total)
                    cell = cells_out[key]
                    print(
                        f"{key} n={cell['n']} med={cell['median']} by2={cell['by2']:.4f} "
                        f"over7={cell['over7']:.4f} m4={int(cell['m4_stall'])} "
                        f"m1={cell['m1']} m1b={cell['m1b']} rescue={cell['fizzle_rescue']}/"
                        f"{cell['fizzle_chance']} tempo={cell['tempo_borrow']} "
                        f"heavy={cell['early_heavy']} down={cell['downgrade']} "
                        f"pfiz={cell['partner_fizzle']} unused={cell['unused_lock_share']:.3f}",
                        flush=True,
                    )
    # Fill 1v1 non-zero variants as copies of variant 0 (borrow cannot fire).
    for kit_name in KITS:
        for band in BAND_BUILD:
            src = cells_out[f"0|1v1|{band}|{kit_name}"]
            for variant in VARIANTS:
                if variant == "0":
                    continue
                key = f"{variant}|1v1|{band}|{kit_name}"
                cells_out[key] = dict(src)
                cells_out[key]["copied_from_baseline"] = True
    return cells_out


def gate_table(clock, grid):
    """Same-engine gate vs variant 0 kit off, plus the published ceiling."""
    rows = []
    for variant in VARIANTS:
        for mode in MODES:
            for band in BAND_BUILD:
                for kit_name in KITS:
                    cell = grid[f"{variant}|{mode}|{band}|{kit_name}"]
                    base = grid[f"0|{mode}|{band}|off"]
                    published = PUBLISHED[(mode, band)]
                    gated = band in ("mid", "late")
                    # Neutrality: not above the same-engine no-borrow, kit-off bar.
                    same = cell["by2"] <= base["by2"] + 0.0005
                    official = cell["by2"] <= published + 0.0005
                    rows.append({
                        "variant": variant,
                        "mode": mode,
                        "band": band,
                        "kit": kit_name,
                        "by2": cell["by2"],
                        "baseline_by2": base["by2"],
                        "published_by2": published,
                        "gated": gated,
                        "same_engine_pass": (not gated) or same,
                        "official_pass": (not gated) or official,
                        "na_borrow": mode == "1v1",
                    })
    return rows


def main():
    species = m.load_species()
    moves = m.load_moves()
    pools = m.load_pools()
    cells = m.load_matrix()
    tags, _costs = load_move_tags()
    kits = m.build_kits(species, moves, pools)
    playable = [kits[s] for s in sorted(kits)]
    pri = stamp_priority(playable, tags)
    hps = sorted(k["sp"]["hp"] for k in playable)
    hp.CTX["lo"], hp.CTX["hi"] = hps[0], hps[-1]
    best_fn = make_best(cells)
    print(f"PLAYABLE {len(playable)} hp {hps[0]}..{hps[-1]} priority_moves {sorted(pri)}", flush=True)
    inventory = kit_inventory(playable)
    print("CLOCK baseline", flush=True)
    clock = reproduce_clock(playable, cells)
    for k, v in clock.items():
        print(
            f"clock {k} by2={v['by2']:.4f} published={v['published_by2']:.3f} "
            f"match={v['match']} med={v['median']} over7={v['over7']:.4f}",
            flush=True,
        )
    print("GRID", flush=True)
    grid = run_grid(playable, cells, best_fn)
    gates = gate_table(clock, grid)
    payload = {
        "seed": SEED,
        "turn_cap": TURN_CAP,
        "pairs": len(playable) * (len(playable) - 1),
        "playable": len(playable),
        "inventory": inventory,
        "clock": clock,
        "grid": grid,
        "gates": gates,
        "router": router_ledger(),
        "model": {
            "hp": "r40 option N via hp_no_caps_sim body()",
            "damage": "r38 expected-damage clock, signature chemistry, current passives",
            "selection": "joint team plan, then resolve priority then speed then team then slot",
            "tiebreak": "equal speed uses team then slot, matching the r38 clock, not the live 50/50 roll",
            "kit_on": (
                "Every active has Fee Collector (turn start, D-04 target), "
                "Automated Pressure (first targeting foe loses 1 after paying), "
                "Defensive Reflex (first hit applies Taxed), and may cast "
                "Transaction Tax or Memory Leak instead of a chip. Candy stress, not a meta rate."
            ),
            "variants": {
                "0": "no borrow",
                "a": "borrow at selection when the heavy outdamages the partner downgrade",
                "b": "borrow on cast if short by 1; may break the partner's queued move",
                "c": "reserve at selection (tempo or drain insurance), take on cast, else release",
                "p": "PROPOSAL: cast borrow that never spends AP the partner's queued move needs; partner next regen -1",
                "a_repay": "PROPOSAL offset: variant (a) plus the borrower's next regen -1",
                "a_repay2": "PROPOSAL offset: variant (a) plus the borrower's next regen -2",
                "a_t2": "PROPOSAL offset: variant (a) tempo borrow blocked on turn 1",
                "r": "PROPOSAL: selection borrow only to undo a turn-start drain of 1, not to fund a clean-bar heavy",
            },
        },
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f)
    print(f"WROTE {OUT_JSON}", flush=True)


if __name__ == "__main__":
    main()
