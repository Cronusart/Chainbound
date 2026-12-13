#!/usr/bin/env python3
"""Walls, barriers, and armor on the package-N fight clock.

Reproduces the published by-turn-2 counts first (r58-r62: 1v1 104/90/52,
2v2 240/232/202 out of 272). Proposal arms are labeled PROPOSAL. They are
not written back to data.

    CB_SNAP=/tmp/cb_snap_r63 python3 walls_barriers_v4_sim.py
"""
from __future__ import annotations

import math
import os
import statistics
import sys
import zlib
from collections import Counter

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap_r63")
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
SEEDS = (20261127, 20261128, 20261129, 20261130)
RAISE = {
    "blockade": 0.70,
    "ice_wall": 0.50,
    "compound_guard": 0.45,
    "ash_guard": 0.45,
    "lattice_guard": 0.50,
}
MELEE_IDS = ("crackett", "kitsauto", "kodiax")
RANGED_IDS = ("forkrook", "gilarime", "marrowhead")
HOLDERS = (
    ("cinislug", "ember_wall"),
    ("blockwyrm", "blockade"),
    ("gilarime", "ice_wall"),
    ("humpacked", "barrier_wall"),
    ("rattlestake", "compound_guard"),
    ("humpacked", "vapor_barrier"),
    ("cinislug", "ash_guard"),
    ("marrowhead", "lattice_guard"),
)


def parse_block(row):
    util = row.get("UtilityEffects") or ""
    found = None
    drain = 0
    reflect = 0.0
    ap_gain = 0
    for part in util.split("|"):
        bits = part.split(":")
        if bits[0] == "BlockWindow" and len(bits) >= 4:
            found = {
                "id": row["MoveId"],
                "name": row["DisplayName"],
                "ap": int(float(row["APCost"] or 0)),
                "recharge": int(float(row["RechargeTurns"] or 0)),
                "pct": float(bits[1].rstrip("%")) / 100.0,
                "cat": "melee" if bits[2] == "Melee" else "ranged",
                "prior": True,
                "type": row["BaseType"],
                "rarity": row["Rarity"],
            }
        elif bits[0] == "WallHitRetaliation" and len(bits) >= 2:
            drain = int(float(bits[1]))
        elif bits[0] == "BlockReflect" and len(bits) >= 2:
            reflect = float(bits[1].rstrip("%")) / 100.0
        elif bits[0] == "GainApOnDamageIfSpeedHigher" and len(bits) >= 2:
            ap_gain = int(float(bits[1]))
    if not found:
        return None
    found["drain"] = drain
    found["reflect"] = reflect
    found["ap_gain"] = ap_gain
    found["stage_mdef"] = 1 if "MeleeDef:1:" in (row.get("StageChanges") or "") else 0
    found["heal"] = float(row.get("HealPercentMaxHP") or 0) / 100.0
    return found


def clone_kit(kit):
    return {
        "sp": kit["sp"],
        "attacks": [dict(mv) for mv in kit["attacks"]],
        "passives": list(kit["passives"]),
        "guard": kit.get("guard"),
        "utils": {k: dict(v) for k, v in kit.get("utils", {}).items()},
        "zeros": [dict(mv) for mv in kit.get("zeros", [])],
        "flagship": kit.get("flagship", ""),
        "walls": [dict(w) for w in kit.get("walls", [])],
        "armor_offer": dict(kit["armor_offer"]) if kit.get("armor_offer") else None,
    }


def attach_walls(playable, moves, pools):
    parsed = {}
    for mid, row in moves.items():
        block = parse_block(row)
        if block:
            parsed[mid] = block
    for kit in playable:
        sid = kit["sp"]["id"]
        kit["walls"] = [dict(parsed[mid]) for mid in pools.get(sid, []) if mid in parsed]
        kit["armor_offer"] = None
    return parsed


def jitter_of(seed, att, dfn, move):
    if seed is None:
        return 1.0
    key = (
        f"{seed}|{att.sid}|{att.slot}|{dfn.sid}|{dfn.slot}|"
        f"{move.get('id')}|{int(att.hp)}|{int(dfn.hp)}|{int(att.ap)}"
    )
    roll = (zlib.adler32(key.encode("utf-8")) & 0xFFFFFFFF) % 10000 / 10000.0
    return 1.0 + (roll * 2.0 - 1.0) * 0.03


def dealt_one(att, dfn, move, extra, flat, seed):
    """One hit. Block percent and ledger multiply, then flat comes off, then the floor."""
    atk = att.eff("matk" if move["melee"] else "ratk")
    de = dfn.eff("mdef" if move["melee"] else "rdef")
    if de < 1:
        de = 1
    power = move["power"]
    rel, _cell = m.relation(m.CELLS, move["type"] or att.etype, dfn.etype)
    chem = m.CHEM_ADV if rel == "adv" else (m.CHEM_RES if rel == "res" else 1.0)
    base = power * (atk / de) * m.ROLL + 1
    base *= chem
    if dfn.has("Exposed") or dfn.has("ExploitMark"):
        base *= m.EXPOSED_LIVE
    pre = math.floor(base)
    mit = 0.0
    if "immutable_ledger" in dfn.passives and not dfn.ledger_used:
        mit = 1 - (1 - mit) * (1 - 0.20)
    if extra:
        mit = 1 - (1 - mit) * (1 - extra)
    dealt = pre * (1 - mit) - flat
    floor_min = power * (atk / de) * m.MIT_FLOOR
    dealt = max(dealt, floor_min)
    dealt = math.floor(dealt)
    if seed is not None:
        dealt = math.floor(dealt * jitter_of(seed, att, dfn, move))
    dealt = max(1, dealt) if power > 0 else 0
    return dealt


def focus_of(units):
    living = [u for u in units if u.alive]
    if not living:
        return None
    return min(living, key=lambda u: (u.hp, u.slot))


def best_move(att, foes, cells, turn):
    _kind, move = m.choose(att, foes, cells, "current", False, turn, False)
    return move


def would_ko(att, foes, cells, turn):
    move = best_move(att, foes, cells, turn)
    if not move:
        return False
    foe = focus_of(foes)
    if foe is None:
        return False
    dealt, _rel = m.raw_hit(att, foe, move, cells, "current", False)
    hits = move["hits"] if move["hits"] >= 1 else 1
    return dealt * m.hit_chance(att, move) * hits >= foe.hp - 1e-6


def incoming(foe, target, cells, turn):
    if foe is None or target is None or not foe.alive:
        return None
    return best_move(foe, [target], cells, turn)


def pick_wall(unit, allies, foes, cells, turn, pct_override, mode="pilot"):
    walls = getattr(unit, "walls", None) or []
    if not walls:
        return None
    if mode == "pilot" and would_ko(unit, foes, cells, turn):
        return None
    team = [unit] + [a for a in allies if a is not unit]
    target = focus_of(team)
    if target is None or getattr(target, "block", None):
        return None
    foe = focus_of(foes)
    # The faster living foe is the one who hits first on the published speed sort.
    living = [f for f in foes if f.alive]
    if not living:
        return None
    living.sort(key=lambda f: (-f.speed(), f.team, f.slot))
    mover = incoming(living[0], target, cells, turn)
    if mover is None:
        return None
    want = "melee" if mover["melee"] else "ranged"
    best = None
    best_cut = 0.0
    for wall in walls:
        if wall["cat"] != want:
            continue
        if unit.cd.get(wall["id"], 0) > 0:
            continue
        cost = m.move_cost(unit, wall, "current")
        if cost > unit.ap:
            continue
        pct = pct_override.get(wall["id"], wall["pct"])
        raw = dealt_one(living[0], target, mover, 0.0, 0, None)
        cut = raw - dealt_one(living[0], target, mover, pct, 0, None)
        if cut <= 0:
            continue
        if mode == "pilot" and cut < 0.15 * target.hp:
            continue
        score = cut / max(1, cost)
        if best is None or score > best_cut:
            best = wall
            best_cut = score
    if best is None:
        return None
    chosen = dict(best)
    chosen["pct"] = pct_override.get(best["id"], best["pct"])
    chosen["target"] = target
    return chosen


def should_armor(unit, foes, cells, turn, eager):
    offer = getattr(unit, "armor_offer", None)
    if not offer or getattr(unit, "armor", None):
        return False
    if unit.cd.get(offer["id"], 0) > 0:
        return False
    if would_ko(unit, foes, cells, turn):
        return False
    cost = m.move_cost(unit, {"ap": offer["ap"], "recharge": 0}, "current")
    if cost > unit.ap:
        return False
    living = [f for f in foes if f.alive]
    if not living:
        return False
    living.sort(key=lambda f: (-f.speed(), f.team, f.slot))
    mover = incoming(living[0], unit, cells, turn)
    if mover is None:
        return False
    raw = dealt_one(living[0], unit, mover, 0.0, 0, None)
    paid = dealt_one(living[0], unit, mover, 0.0, offer["flat"], None)
    saved = raw - paid
    if eager:
        return saved >= 8
    return saved >= 0.15 * unit.hp


def cast_wall(unit, wall, stats):
    unit.ap -= m.move_cost(unit, wall, "current")
    unit.dealt = True
    target = wall["target"]
    target.block = {
        "id": wall["id"],
        "pct": wall["pct"],
        "cat": wall["cat"],
        "hits": 1,
        "turns": 2,
        "drain": wall["drain"],
        "ap_gain": wall["ap_gain"],
        "reflect": wall["reflect"],
    }
    if wall["stage_mdef"]:
        target.add_stage("mdef", 1)
    if wall["heal"] > 0:
        anchor = getattr(target, "core", target.maxhp)
        target.hp = min(target.maxhp, target.hp + int(anchor * wall["heal"]))
    # Authored recharge 2. The end tick consumes one, so the move skips one turn.
    unit.cd[wall["id"]] = 2
    stats["casts"] += 1
    stats["by_move"][wall["id"]] += 1


def cast_armor(unit, stats):
    offer = unit.armor_offer
    unit.ap -= m.move_cost(unit, {"ap": offer["ap"], "recharge": 0}, "current")
    unit.dealt = True
    unit.armor = {"flat": offer["flat"], "hits": 1, "turns": 2, "id": offer["id"]}
    stats["armor_casts"] += 1


def apply_hit(att, foe, move, cells, seed, break_multi, stats, ally):
    """Return expected HP loss for this target. Consumes a matching block and armor on hit 1."""
    if m.CELLS is None:
        pass
    chance = m.hit_chance(att, move)
    hits = move["hits"] if move["hits"] >= 1 else 1
    block = getattr(foe, "block", None)
    want = "melee" if move["melee"] else "ranged"
    matched = block is not None and block["hits"] > 0 and block["cat"] == want
    armor = getattr(foe, "armor", None)
    use_armor = armor is not None and armor["hits"] > 0
    breaker = break_multi and hits > 1.0 + 1e-9
    if not matched and not use_armor:
        return None
    extra = 0.0 if (not matched or breaker) else block["pct"]
    flat = armor["flat"] if use_armor else 0
    # Ledger still unused here, so the first hit includes it and the reflect peek does too.
    raw = dealt_one(att, foe, move, 0.0, 0, seed)
    blocked = dealt_one(att, foe, move, block["pct"], 0, seed) if matched else raw
    first = dealt_one(att, foe, move, extra, flat, seed)
    if "immutable_ledger" in foe.passives and not foe.ledger_used:
        foe.ledger_used = True
        foe.ap = min(m.AP_CAP, foe.ap + 1)
    rest_hits = max(0.0, hits - 1.0)
    rest = dealt_one(att, foe, move, 0.0, 0, seed) if rest_hits else 0
    if matched:
        foe.block = None
        if block["drain"]:
            before = att.ap
            att.ap = max(0, att.ap - block["drain"])
            if att.ap == before:
                stats["drain_whiff"] += 1
            else:
                stats["drain_land"] += 1
        if block["ap_gain"] and foe.speed() > att.speed():
            foe.ap = min(m.AP_CAP, foe.ap + block["ap_gain"])
            stats["ice_grant"] += 1
        if block["reflect"] and not breaker:
            reflect = math.floor(max(0, raw - blocked) * block["reflect"])
            if reflect:
                att.hp -= reflect
                if att.hp <= 0:
                    att.hp = 0
                    att.alive = False
        stats["blocks_spent"] += 1
    if use_armor:
        foe.armor["hits"] = 0
        foe.armor = None
        stats["armor_spent"] += 1
    return chance * (first + rest * rest_hits)


def cast_attack(att, foes, ally, move, cells, seed, break_multi, stats):
    """Published cast when nothing is blocking. Otherwise the same cast, split on hit 1."""
    living = [f for f in foes if f.alive]
    if not living:
        att.ap -= m.move_cost(att, move, "current")
        att.dealt = True
        return
    splinter = att.has("Splinter")
    targets = living if (move["spread"] or splinter) else [min(living, key=lambda f: (f.hp, f.slot))]
    needs_split = False
    for foe in targets:
        block = getattr(foe, "block", None)
        want = "melee" if move["melee"] else "ranged"
        if block is not None and block["hits"] > 0 and block["cat"] == want:
            needs_split = True
        if getattr(foe, "armor", None):
            needs_split = True
    if not needs_split:
        m.cast_move(att, foes, ally, move, cells, "current", False, True, chem_on=True)
        return
    att.ap -= m.move_cost(att, move, "current")
    att.dealt = True
    if "streamlined_flow" in att.passives and att.hp > 0.70 * att.maxhp:
        att.add_stage("mdef", -1)
    if att.has("Taxed"):
        att.expire("Taxed")
    if att.has("Discount"):
        att.expire("Discount")
    if att.has("Anchored"):
        att.expire("Anchored")
    if splinter:
        att.expire("Splinter")
    chance_targets = targets
    for i, foe in enumerate(chance_targets):
        if not foe.alive:
            continue
        if True:
            m.apply_signature(att, foe, ally, cells, move)
        loss = apply_hit(att, foe, move, cells, seed, break_multi, stats, ally)
        if loss is None:
            dmg, _rel = m.raw_hit(att, foe, move, cells, "current", False)
            hits = move["hits"] if move["hits"] >= 1 else 1
            if splinter and i > 0:
                dmg = math.floor(dmg * 0.65)
            loss = dmg * m.hit_chance(att, move) * hits
            if "immutable_ledger" in foe.passives and not foe.ledger_used:
                foe.ledger_used = True
                foe.ap = min(m.AP_CAP, foe.ap + 1)
        elif splinter and i > 0:
            loss = math.floor(loss * 0.65)
        foe.hp -= loss
        foe.took = True
        if foe.hp <= 0:
            foe.hp = 0
            foe.alive = False
        elif "kindling" in att.passives and foe.alive:
            foe.apply_status("Kindled", 1, False)
        if foe.alive:
            for stat, amount, self_target in move["stages"]:
                (att if self_target else foe).add_stage(stat, amount)
            for sid, dur, self_target in move["statuses"]:
                (att if self_target else foe).apply_status(sid, dur or 1, sid not in m.ENDSTEP)
    if ally is not None and "parallel_passive" in ally.passives:
        ally.ally_hits += 1
        if ally.ally_hits % 4 == 0 and ally.stages["spd"] < 2:
            ally.add_stage("spd", 1)
    if move.get("hp_cost", 0) > 0 and att.alive:
        att.hp -= att.maxhp * move["hp_cost"]
        if att.hp <= 0:
            att.hp = 0
            att.alive = False
    if move["recharge"] > 0:
        att.cd[move["id"]] = move["recharge"] + 1


def tick_defenses(unit):
    block = getattr(unit, "block", None)
    if block is not None:
        block["turns"] -= 1
        if block["turns"] <= 0 or block["hits"] <= 0:
            unit.block = None
    armor = getattr(unit, "armor", None)
    if armor is not None:
        armor["turns"] -= 1
        if armor["turns"] <= 0 or armor["hits"] <= 0:
            unit.armor = None


def decorate(unit, kit, offer_override):
    unit.walls = [dict(w) for w in kit.get("walls") or []]
    offer = kit.get("armor_offer")
    if offer_override and offer:
        offer = dict(offer)
        offer.update(offer_override)
    unit.armor_offer = dict(offer) if offer else None
    unit.block = None
    unit.armor = None


def fight(kit_a, kit_b, copies, cells, policy, stats, seed):
    lo, hi = hp.CTX["lo"], hp.CTX["hi"]

    def make(kit, team):
        units = [m.Unit(kit, "mid", "live", lo, hi, team, s) for s in range(copies)]
        for unit in units:
            decorate(unit, kit, policy.get("armor_ap") and {"ap": policy["armor_ap"]} if False else None)
            if policy.get("armor_ap") and unit.armor_offer:
                unit.armor_offer = dict(unit.armor_offer)
                unit.armor_offer["ap"] = policy["armor_ap"]
        return units

    # decorate's offer_override argument above is unused; armor_ap is applied just after.
    a = make(kit_a, 0)
    b = make(kit_b, 1)
    pct = policy.get("pct") or {}
    use_walls = policy.get("walls", False)
    use_armor = policy.get("armor", False)
    eager = policy.get("eager", False)
    break_multi = policy.get("break_multi", False)

    def killer(actor_team):
        a_dead = any(not u.alive for u in a)
        b_dead = any(not u.alive for u in b)
        if b_dead and not a_dead:
            return 0
        if a_dead and not b_dead:
            return 1
        if a_dead and b_dead:
            return actor_team
        return None

    def act_move(unit, move, foes, ally):
        if move is None:
            return
        cast_attack(unit, foes, ally, move, cells, seed, break_multi, stats)

    for turn in range(1, m.TURN_CAP + 1):
        units = [u for u in a + b if u.alive]
        for unit in units:
            m.regen(unit, "current")
        units.sort(key=lambda u: (-u.speed(), u.team, u.slot))
        wall_decisions = {}
        if use_walls:
            for unit in units:
                foes = [x for x in (b if unit.team == 0 else a) if x.alive]
                allies = [x for x in (a if unit.team == 0 else b) if x.alive and x is not unit]
                wall = pick_wall(unit, allies, foes, cells, turn, pct)
                if wall is not None:
                    wall_decisions[id(unit)] = wall
        if wall_decisions:
            prio = [u for u in units if id(u) in wall_decisions]
            rest = [u for u in units if id(u) not in wall_decisions]
            for unit in prio:
                if not unit.alive:
                    continue
                foes = [x for x in (b if unit.team == 0 else a) if x.alive]
                if not foes:
                    break
                cast_wall(unit, wall_decisions[id(unit)], stats)
                if killer(unit.team) is not None:
                    return turn
            actors = rest
        else:
            actors = units
        for unit in actors:
            if not unit.alive:
                continue
            foes = [x for x in (b if unit.team == 0 else a) if x.alive]
            allies = [x for x in (a if unit.team == 0 else b) if x.alive and x is not unit]
            ally = allies[0] if allies else None
            if not foes:
                break
            if use_armor and should_armor(unit, foes, cells, turn, eager):
                cast_armor(unit, stats)
            else:
                _kind, move = m.choose(unit, foes, cells, "current", False, turn, False)
                if move is not None:
                    act_move(unit, move, foes, ally)
            if killer(unit.team) is not None:
                return turn
        for unit in a + b:
            m.end_unit(unit, "current")
            tick_defenses(unit)
        if killer(None) is not None:
            return turn
    return m.TURN_CAP + 1


def summarize(turns):
    n = len(turns)
    by2 = sum(1 for turn in turns if turn <= 2)
    return {
        "n": n,
        "by2": by2,
        "share": round(by2 / n, 4) if n else 0.0,
        "mean": round(sum(turns) / n, 4) if n else 0.0,
        "median": statistics.median(turns) if turns else 0,
        "past7": round(sum(1 for turn in turns if turn > 7) / n, 4) if n else 0.0,
    }


def grid(playable, cells, policy, seed=None):
    stats = {
        "casts": 0,
        "by_move": Counter(),
        "armor_casts": 0,
        "armor_spent": 0,
        "blocks_spent": 0,
        "drain_whiff": 0,
        "drain_land": 0,
        "ice_grant": 0,
    }
    # Silence unused ledger peek in apply_hit. The real prevented value is computed
    # before consume; the placeholder line is removed by using block fields directly.
    out = {}
    for _band, build in BANDS:
        hp.CTX["build"] = build
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            turns = []
            for ka, kb in hp.pairs(playable):
                turns.append(fight(ka, kb, copies, cells, policy, stats, seed))
            out[(fmt, _band)] = summarize(turns)
    return out, stats


def emit(arm, out, baseline):
    worst = "pass"
    for fmt, band in (("1v1", "early"), ("1v1", "mid"), ("1v1", "late"),
                      ("2v2", "early"), ("2v2", "mid"), ("2v2", "late")):
        rec = out[(fmt, band)]
        pub = PUBLISHED[(fmt, band)]
        base = baseline[(fmt, band)]
        gate = "report"
        if band != "early":
            gate = "pass"
            if rec["by2"] > base["by2"] or rec["by2"] > pub:
                gate = "FAIL"
            if rec["mean"] + 1e-9 < base["mean"] - 0.02:
                gate = "FAIL"
            if gate == "FAIL":
                worst = "FAIL"
        stall = rec["past7"] - base["past7"]
        print(
            f"SIM {arm} {fmt} {band} by2={rec['by2']}/{rec['n']} share={rec['share']} "
            f"mean={rec['mean']} median={rec['median']} past7={rec['past7']} "
            f"dpast7={stall:+.4f} published={pub} d_base={rec['by2'] - base['by2']:+d} gate={gate}",
            flush=True,
        )
    return worst


def baseline_grid(playable, cells):
    out = {}
    for _band, build in BANDS:
        hp.CTX["build"] = build
        for copies, fmt in ((1, "1v1"), (2, "2v2")):
            turns = []
            for ka, kb in hp.pairs(playable):
                turn, _killer, _first, _tie = m.fight(
                    ka, kb, "mid", "live", "signature", "current", cells,
                    hp.CTX["lo"], hp.CTX["hi"], copies)
                turns.append(turn)
            out[(fmt, _band)] = summarize(turns)
    return out


def overlay_matches(playable, cells):
    """A wall-off overlay must reproduce m.fight on mid 1v1. Otherwise the clock drifted."""
    hp.CTX["build"] = "C2"
    mismatches = 0
    sample = []
    policy = {"walls": False, "armor": False}
    stats = {"casts": 0, "by_move": Counter(), "armor_casts": 0, "armor_spent": 0,
             "blocks_spent": 0, "drain_whiff": 0, "drain_land": 0, "ice_grant": 0}
    for ka, kb in hp.pairs(playable):
        published, *_ = m.fight(ka, kb, "mid", "live", "signature", "current", cells,
                                hp.CTX["lo"], hp.CTX["hi"], 1)
        overlay = fight(ka, kb, 1, cells, policy, stats, None)
        if published != overlay:
            mismatches += 1
            if len(sample) < 5:
                sample.append(f"{ka['sp']['id']} vs {kb['sp']['id']} published={published} overlay={overlay}")
    print(f"SIM overlay_off 1v1 mid mismatches={mismatches} sample={sample or 'none'}", flush=True)
    return mismatches == 0


def unit_checks(parsed):
    """Engine-order single hits. Not a fight."""
    # Synthetic equal stats, no ledger.
    class U:
        def __init__(self):
            self.passives = set()
            self.ledger_used = False
            self.etype = 3
            self.base = {"matk": 100, "ratk": 100, "mdef": 100, "rdef": 100}
            self.stages = {k: 0 for k in ("matk", "mdef", "ratk", "rdef", "spd", "acc", "eva")}
            self.statuses = {}
            self.sid = "unit"
            self.slot = 0
            self.hp = 100
            self.ap = 4
        def eff(self, stat):
            return self.base[stat] * m.stage_mult(self.stages[stat])
        def has(self, sid):
            return False
    m.CELLS = {}
    att, dfn = U(), U()
    move = {"id": "probe", "melee": True, "power": 40, "type": 0, "hits": 3, "acc": 100}
    # relation needs m.CELLS and types. Empty cells => neutral.
    open_hit = dealt_one(att, dfn, move, 0, 0, None)
    half = dealt_one(att, dfn, move, 0.50, 0, None)
    floor_hit = dealt_one(att, dfn, move, 0.90, 0, None)
    flat = dealt_one(att, dfn, move, 0.60, 12, None)
    ranged = dict(move)
    ranged["melee"] = False
    # A melee wall does not change a ranged hit: extra 0.
    ranged_hit = dealt_one(att, dfn, ranged, 0, 0, None)
    # 38 * 0.4 = 15.2. Flat 12 or 16 then falls under the unrolled floor of 4.
    flat_floor = dealt_one(att, dfn, move, 0.60, 16, None)
    naked_flat = dealt_one(att, dfn, move, 0.0, 12, None)
    ok = (
        open_hit == 38 and half == 19 and floor_hit == 4
        and flat == 4 and flat_floor == 4 and naked_flat == 26 and ranged_hit == 38
    )
    print(
        f"UNIT open={open_hit} half={half} floor90={floor_hit} wall60_flat12={flat} "
        f"wall60_flat16={flat_floor} flat12_alone={naked_flat} ranged_open={ranged_hit} "
        f"ember={parsed['ember_wall']['pct']} blockade={parsed['blockade']['pct']} "
        f"pass={str(ok).lower()}",
        flush=True,
    )
    return ok


def value_table(kits, cells, parsed):
    """Heaviest matching hits at 6 AP. Turn-1 economy is the soak, not this table."""
    lo, hi = hp.CTX["lo"], hp.CTX["hi"]
    hp.CTX["build"] = "C2"
    by_id = {k["sp"]["id"]: k for k in kits}

    def spawn(sid, team):
        unit = m.Unit(by_id[sid], "mid", "live", lo, hi, team, 0)
        m.regen(unit, "current")
        unit.ap = 6
        return unit

    print(
        "VALUE mid N, one hit, roll 0.925, no crit, attacker AP 6. "
        "per_ap is the top-3 matching cut divided by the wall's AP.",
        flush=True,
    )
    for holder_id, wall_id in HOLDERS:
        wall = parsed[wall_id]
        rows = []
        for aid in by_id:
            if aid == holder_id:
                continue
            att = spawn(aid, 0)
            holder = spawn(holder_id, 1)
            move = best_move(att, [holder], cells, 1)
            if move is None:
                continue
            if ("melee" if move["melee"] else "ranged") != wall["cat"]:
                continue
            raw = dealt_one(att, holder, move, 0.0, 0, None)
            cut = raw - dealt_one(att, holder, move, wall["pct"], 0, None)
            rows.append((cut, aid, move, raw))
        rows.sort(reverse=True)
        top = rows[:3]
        learned = any(w["id"] == wall_id for w in by_id[holder_id].get("walls") or [])
        if not top:
            print(f"VALUE {wall_id} holder={holder_id} learned={str(learned).lower()} no_match", flush=True)
            continue
        mean = sum(row[0] for row in top) / len(top)
        detail = " ".join(
            f"{aid}:{move['id']} ap={move['ap']} hits={move['hits']} "
            f"spread={int(bool(move['spread']))} prior={int(bool(move.get('prior')))} raw={raw} cut={cut}"
            for cut, aid, move, raw in top
        )
        print(
            f"VALUE {wall_id} holder={holder_id} learned={str(learned).lower()} "
            f"ap={wall['ap']} pct={wall['pct']} cat={wall['cat']} "
            f"top3_mean_cut={mean:.2f} per_ap={mean / wall['ap']:.2f} {detail}",
            flush=True,
        )


def soak(kits, cells, parsed):
    """Defender only walls or only passes. Attacker uses the published damage picker."""
    lo, hi = hp.CTX["lo"], hp.CTX["hi"]
    hp.CTX["build"] = "C2"
    by_id = {k["sp"]["id"]: k for k in kits}
    print("SOAK mid N. Defender never attacks. death=17 means still alive at turn 16.", flush=True)

    def until_dead(holder_id, wall_id, attacker_id, use_wall):
        stats = {"casts": 0, "by_move": Counter(), "armor_casts": 0, "armor_spent": 0,
                 "blocks_spent": 0, "drain_whiff": 0, "drain_land": 0, "ice_grant": 0}
        holder_kit = clone_kit(by_id[holder_id])
        # Force the probed wall onto the body even when it is catalog-only.
        holder_kit["walls"] = [dict(parsed[wall_id])]
        att_kit = by_id[attacker_id]
        holder = m.Unit(holder_kit, "mid", "live", lo, hi, 1, 0)
        attacker = m.Unit(att_kit, "mid", "live", lo, hi, 0, 0)
        decorate(holder, holder_kit, None)
        decorate(attacker, att_kit, None)
        ap_spent = 0
        for turn in range(1, 17):
            if not holder.alive or not attacker.alive:
                return turn, ap_spent, stats["casts"]
            m.regen(holder, "current")
            m.regen(attacker, "current")
            # Priority: the wall resolves before the attack when it is cast.
            if use_wall:
                wall = pick_wall(holder, [], [attacker], cells, turn, {}, mode="always")
                if wall is not None:
                    before = holder.ap
                    cast_wall(holder, wall, stats)
                    ap_spent += before - holder.ap
            if attacker.alive and holder.alive:
                move = best_move(attacker, [holder], cells, turn)
                if move is not None:
                    cast_attack(attacker, [holder], None, move, cells, None, False, stats)
            m.end_unit(holder, "current")
            m.end_unit(attacker, "current")
            tick_defenses(holder)
            tick_defenses(attacker)
        return (17 if holder.alive else 16), ap_spent, stats["casts"]

    for holder_id, wall_id in HOLDERS:
        wall = parsed[wall_id]
        ids = MELEE_IDS if wall["cat"] == "melee" else RANGED_IDS
        bare = []
        walled = []
        aps = []
        casts = []
        for aid in ids:
            if aid not in by_id or holder_id not in by_id:
                continue
            death, _ap, _casts = until_dead(holder_id, wall_id, aid, False)
            bare.append(death)
            death_w, ap, cast_n = until_dead(holder_id, wall_id, aid, True)
            walled.append(death_w)
            aps.append(ap)
            casts.append(cast_n)
        if not bare:
            continue
        base = sum(bare) / len(bare)
        yes = sum(walled) / len(walled)
        ap_mean = sum(aps) / len(aps)
        per = (yes - base) / ap_mean if ap_mean else 0
        print(
            f"SOAK {wall_id} holder={holder_id} ap={wall['ap']} "
            f"no={base:.2f} yes={yes:.2f} delta={yes - base:.2f} "
            f"ap_spent={ap_mean:.2f} turns_per_ap={per:.3f} casts={sum(casts) / len(casts):.2f}",
            flush=True,
        )


def scripted_breaker(kits, cells, parsed):
    """Cinislug walls whenever Ember matches. Kitsauto has only Blade Flurry."""
    lo, hi = hp.CTX["lo"], hp.CTX["hi"]
    hp.CTX["build"] = "C2"
    by_id = {k["sp"]["id"]: k for k in kits}
    flurry = next(mv for mv in by_id["kitsauto"]["attacks"] if mv["id"] == "blade_flurry")

    def run(break_multi):
        stats = {"casts": 0, "by_move": Counter(), "armor_casts": 0, "armor_spent": 0,
                 "blocks_spent": 0, "drain_whiff": 0, "drain_land": 0, "ice_grant": 0}
        holder_kit = clone_kit(by_id["cinislug"])
        holder_kit["walls"] = [dict(parsed["ember_wall"])]
        att_kit = clone_kit(by_id["kitsauto"])
        att_kit["attacks"] = [flurry]
        holder = m.Unit(holder_kit, "mid", "live", lo, hi, 1, 0)
        att = m.Unit(att_kit, "mid", "live", lo, hi, 0, 0)
        decorate(holder, holder_kit, None)
        decorate(att, att_kit, None)
        for turn in range(1, 13):
            if not holder.alive or not att.alive:
                return turn, stats
            m.regen(holder, "current")
            m.regen(att, "current")
            wall = pick_wall(holder, [], [att], cells, turn, {}, mode="always")
            if wall is not None:
                cast_wall(holder, wall, stats)
            move = best_move(att, [holder], cells, turn)
            if move is not None:
                cast_attack(att, [holder], None, move, cells, None, break_multi, stats)
            m.end_unit(holder, "current")
            m.end_unit(att, "current")
            tick_defenses(holder)
            tick_defenses(att)
        return (13 if holder.alive else 12), stats

    plain_turn, plain = run(False)
    break_turn, broken = run(True)
    print(
        f"SCRIPTED ember_vs_blade_flurry plain_turn={plain_turn} breaker_turn={break_turn} "
        f"plain_casts={plain['casts']} breaker_casts={broken['casts']} "
        f"plain_blocks={plain['blocks_spent']} breaker_blocks={broken['blocks_spent']} "
        f"flurry_power={flurry['power']} flurry_hits={flurry['hits']}",
        flush=True,
    )


def multi_hit_ids(playable):
    found = []
    for kit in playable:
        for move in kit["attacks"]:
            if move["hits"] > 1.0 + 1e-9:
                found.append(f"{kit['sp']['id']}:{move['id']} hits={move['hits']}")
    return found


def patch_raw(seed):
    def raw_hit(att, dfn, move, cells_arg, mode, soften, _seed=seed):
        dealt, rel = ORIG_RAW(att, dfn, move, cells_arg, mode, soften)
        dealt = math.floor(dealt * jitter_of(_seed, att, dfn, move))
        dealt = max(1, dealt) if move["power"] > 0 else 0
        return dealt, rel
    m.raw_hit = raw_hit


def jitter_arm(playable, cells, policy, baseline_rows):
    fails = 0
    for seed in SEEDS:
        patch_raw(seed)
        try:
            out, _stats = grid(playable, cells, policy, seed)
        finally:
            m.raw_hit = ORIG_RAW
        bits = []
        seed_fail = False
        for key in GATED:
            delta = out[key]["by2"] - baseline_rows[seed][key]["by2"]
            if delta > 0:
                seed_fail = True
            bits.append(f"{key[0]}_{key[1]}={out[key]['by2']}({delta:+d})")
        if seed_fail:
            fails += 1
        print(f"JITTER {policy['name']} {seed} {' '.join(bits)} fail={str(seed_fail).lower()}", flush=True)
    print(f"SIM jitter_{policy['name']} seed_fails={fails}/4", flush=True)
    return fails


def main():
    world = dg.prepare_world()
    playable = world["playable"]
    cells = world["cells"]
    m.CELLS = cells
    parsed = attach_walls(playable, world["moves"], world["pools"])
    print(
        f"SIM playable={len(playable)} lo={world['lo']} hi={world['hi']} "
        f"family={sorted(parsed)}",
        flush=True,
    )
    print("SIM multihit " + (" ".join(multi_hit_ids(playable)) or "none"), flush=True)
    prior = []
    for kit in playable:
        for move in kit["attacks"]:
            if move.get("prior"):
                prior.append(f"{kit['sp']['id']}:{move['id']}")
    print("SIM prior_attacks " + (" ".join(prior) or "none"), flush=True)
    if not unit_checks(parsed):
        print("SIM unit_checks FAIL", flush=True)
        return 1
    # unit_checks replaced m.CELLS with {}. Restore the live chart.
    m.CELLS = cells

    if not overlay_matches(playable, cells):
        print("SIM overlay_off FAIL", flush=True)
        return 1

    base = baseline_grid(playable, cells)
    match = all(base[key]["by2"] == PUBLISHED[key] for key in PUBLISHED)
    print(f"SIM baseline_match by2={str(match).lower()} published=104/90/52 240/232/202", flush=True)
    emit("baseline", base, base)

    pilot = {"name": "pilot_current", "walls": True}
    out, stats = grid(playable, cells, pilot)
    gate = emit("pilot_current", out, base)
    print(
        f"SIM pilot_current gate={gate} casts={stats['casts']} moves={dict(stats['by_move'])} "
        f"blocks_spent={stats['blocks_spent']} drain_land={stats['drain_land']} "
        f"drain_whiff={stats['drain_whiff']} ice_grant={stats['ice_grant']}",
        flush=True,
    )

    raised = {"name": "pilot_raise", "walls": True, "pct": RAISE}
    out_r, stats_r = grid(playable, cells, raised)
    gate_r = emit("pilot_raise", out_r, base)
    print(
        f"SIM pilot_raise gate={gate_r} casts={stats_r['casts']} moves={dict(stats_r['by_move'])} "
        f"PROPOSAL percent raise inside the tier bands",
        flush=True,
    )

    # Pool swap is a sensitivity. Armor V1's homes, kept off the default because
    # they pull a damaging common. Measured so a shortening result is visible.
    swapped = [clone_kit(k) for k in playable]
    by_swap = {k["sp"]["id"]: k for k in swapped}
    removed = []
    for sid, drop, offer in (
        ("deghoul", "baseline_striker", {"id": "guard_posture", "flat": 12, "ap": 1}),
        ("blockwyrm", "stone_barrage", {"id": "guard_stance", "flat": 16, "ap": 1}),
    ):
        kit = by_swap[sid]
        before = [a["id"] for a in kit["attacks"]]
        kit["attacks"] = [a for a in kit["attacks"] if a["id"] != drop]
        kit["armor_offer"] = offer
        removed.append(f"{sid} drop={drop} had={drop in before} attacks_left={len(kit['attacks'])}")
    print("SIM swap_kits " + " ".join(removed), flush=True)

    greedy = {"name": "swap_greedy", "walls": False, "armor": False}
    out_g, _stats_g = grid(swapped, cells, greedy)
    gate_g = emit("swap_greedy", out_g, base)
    print(f"SIM swap_greedy gate={gate_g} PROPOSAL pool swap with armor never cast", flush=True)

    armored = {"name": "swap_armor15", "walls": True, "armor": True, "eager": False}
    out_a, stats_a = grid(swapped, cells, armored)
    gate_a = emit("swap_armor15", out_a, base)
    print(
        f"SIM swap_armor15 gate={gate_a} armor_casts={stats_a['armor_casts']} "
        f"wall_casts={stats_a['casts']} PROPOSAL flat 12/16 at the 15% bar",
        flush=True,
    )

    eager = {"name": "swap_eager", "walls": True, "armor": True, "eager": True}
    out_e, stats_e = grid(swapped, cells, eager)
    gate_e = emit("swap_eager", out_e, base)
    print(
        f"SIM swap_eager gate={gate_e} armor_casts={stats_e['armor_casts']} "
        f"wall_casts={stats_e['casts']} PROPOSAL flat armor whenever it saves 8",
        flush=True,
    )

    if gate_e == "FAIL" or gate_a == "FAIL":
        costly = {"name": "swap_eager_ap2", "walls": True, "armor": True, "eager": True, "armor_ap": 2}
        out_c, stats_c = grid(swapped, cells, costly)
        gate_c = emit("swap_eager_ap2", out_c, base)
        print(
            f"SIM swap_eager_ap2 gate={gate_c} armor_casts={stats_c['armor_casts']} "
            f"PROPOSAL same eager flat armor priced at 2 AP",
            flush=True,
        )

    broken = {"name": "pilot_break", "walls": True, "break_multi": True}
    out_b, stats_b = grid(playable, cells, broken)
    gate_b = emit("pilot_break", out_b, base)
    print(
        f"SIM pilot_break gate={gate_b} casts={stats_b['casts']} blocks={stats_b['blocks_spent']} "
        f"PROPOSAL multi-hit first hit skips the block percent and consumes it",
        flush=True,
    )

    value_table(playable, cells, parsed)
    # Deep Dig into Blockwyrm is the heavy the value table ranks first for Blockade.
    hp.CTX["build"] = "C2"
    lo, hi = hp.CTX["lo"], hp.CTX["hi"]
    by_id = {k["sp"]["id"]: k for k in playable}
    holder = m.Unit(by_id["blockwyrm"], "mid", "live", lo, hi, 1, 0)
    att = m.Unit(by_id["kodiax"], "mid", "live", lo, hi, 0, 0)
    m.regen(att, "current")
    att.ap = 6
    dig = next(mv for mv in by_id["kodiax"]["attacks"] if mv["id"] == "deep_dig")
    raw = dealt_one(att, holder, dig, 0.0, 0, None)
    print(
        "STACK deep_dig into blockwyrm "
        f"open={raw} wall60={dealt_one(att, holder, dig, 0.60, 0, None)} "
        f"wall60_armor25={dealt_one(att, holder, dig, 1 - (1 - 0.60) * (1 - 0.25), 0, None)} "
        f"wall60_flat12={dealt_one(att, holder, dig, 0.60, 12, None)} "
        f"wall60_flat16={dealt_one(att, holder, dig, 0.60, 16, None)} "
        f"flat12_alone={dealt_one(att, holder, dig, 0.0, 12, None)}",
        flush=True,
    )
    soak(playable, cells, parsed)
    scripted_breaker(playable, cells, parsed)

    print("SIM jitter baseline", flush=True)
    seed_base = {}
    for seed in SEEDS:
        patch_raw(seed)
        try:
            seed_base[seed] = baseline_grid(playable, cells)
        finally:
            m.raw_hit = ORIG_RAW
        bits = " ".join(f"{fmt}_{band}={seed_base[seed][(fmt, band)]['by2']}" for fmt, band in GATED)
        print(f"JITTER baseline {seed} {bits}", flush=True)
    jitter_arm(playable, cells, pilot, seed_base)
    # Eager armor is the fight-affecting proposal. Jitter it even when the
    # deterministic gate already failed, so the spread is on the record.
    jitter_arm(swapped, cells, eager, seed_base)
    print(f"SIM baseline_match_final by2={str(match).lower()}", flush=True)
    return 0 if match else 1


ORIG_RAW = m.raw_hit


if __name__ == "__main__":
    sys.exit(main())
