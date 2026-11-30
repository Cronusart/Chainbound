#!/usr/bin/env python3
"""AI decision quality v3 fight and decision sim.

Source of truth is the unzipped snapshot at CB_SNAP (default /tmp/cb_snap).
Does not edit the repo. Reuses the signature-live damage and chemistry helpers
after checking them against DamageCalculator's mean-roll identity
(power 46, atk 58, def 52 -> 48 / 58 / 66 / shattered def 34 / 88).

Live chemistry is Signature with the four overrides removed. That is what
TypeChemistryMatrixSO.TryGetReaction does in this snapshot. The "legacy"
column rebuilds the matrix asset's old cell outputs. It is not a mode the
engine can still select.

Policies on side 0 are reimplementations of Dumb, Aggressive, Defensive, and
UtilityStatusAI, with AIChemistryContext enabled (CombatBattleController sets
it whenever the resolver has chemistry). Side 1 is a greedy oracle: real
expected damage, one-turn bank, payload value, and a second-slot overkill pass.
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import sys
from collections import Counter, defaultdict

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap")
OUT = os.environ.get(
    "CB_OUT",
    "/opt/cursor/artifacts/ai_decision_quality_v3_results.json",
)
DESIGN = os.path.join(SNAP, "Docs/Combat/Design")
CAP_TURNS = 10
ROLL_NOTE = "mean roll 0.925, crit off, accuracy as expected value"

os.environ["CB_SNAP"] = SNAP

spec = importlib.util.spec_from_file_location(
    "sig_live_sim", os.path.join(DESIGN, "signature_live_v1_sim.py"))
sig = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sig)
chk = sig.chk

STAT_KEY = {
    "MeleeAtk": "matk",
    "MeleeDef": "mdef",
    "RangedAtk": "ratk",
    "RangedDef": "rdef",
    "Speed": "spd",
    "Accuracy": "acc",
    "Evasion": "eva",
}


def pct(n, d):
    if not d:
        return 0.0
    return n / d


def median(vals):
    if not vals:
        return None
    ordered = sorted(vals)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2


def parse_num(token):
    token = token.strip().rstrip("%")
    if not token:
        return 0.0
    try:
        return float(token)
    except ValueError:
        return 0.0


def parse_effects(raw):
    raw = (raw or "").strip()
    if not raw:
        return []
    out = []
    for part in raw.split("|"):
        part = part.strip()
        if not part:
            continue
        bits = part.split(":")
        out.append({"type": bits[0], "bits": bits[1:], "raw": part})
    return out


def parse_stages(raw):
    stages = []
    for effect in parse_effects(raw):
        bits = effect["bits"]
        if len(bits) < 2:
            continue
        stages.append({
            "stat": effect["type"],
            "stages": int(parse_num(bits[0])),
            "chance": parse_num(bits[1]) if len(bits) > 1 else 1.0,
            "self": len(bits) > 2 and bits[2].strip().lower() == "true",
        })
    return stages


def parse_statuses(raw):
    statuses = []
    for effect in parse_effects(raw):
        bits = effect["bits"]
        statuses.append({
            "id": effect["type"],
            "dur": int(parse_num(bits[0])) if bits else 1,
            "chance": parse_num(bits[1]) if len(bits) > 1 else 1.0,
            "target": bits[2] if len(bits) > 2 else "",
        })
    return statuses


def block_payload(effects):
    for effect in effects:
        if effect["type"] != "BlockWindow":
            continue
        mag = parse_num(effect["bits"][0]) if effect["bits"] else 0.0
        if mag > 1:
            mag = mag / 100.0
        filt = effect["bits"][1] if len(effect["bits"]) > 1 else "Melee"
        turns = int(parse_num(effect["bits"][2])) if len(effect["bits"]) > 2 else 1
        return {"mit": mag, "filter": filt, "turns": turns}
    return None


def opcode_amount(effects, name):
    for effect in effects:
        if effect["type"] == name and effect["bits"]:
            return parse_num(effect["bits"][0])
    return 0.0


def enrich(row):
    base = sig.parse_move(row)
    effects = parse_effects(row.get("UtilityEffects") or "")
    tags = [t for t in (row.get("Tags") or "").split("|") if t]
    base.update({
        "recharge": int(row.get("RechargeTurns") or 0),
        "heal": parse_num(row.get("HealPercentMaxHP") or "0") / 100.0,
        "tags": tags,
        "priority": any(t in ("PRIO", "PRIOR") for t in tags),
        "boss_only": "BOSS_ONLY" in tags,
        "spend_all": any(t.lower() == "spendremainingap" for t in tags),
        "once": (row.get("TriggerOnce") or "").strip().lower() == "true",
        "stages": parse_stages(row.get("StageChanges") or ""),
        "statuses": parse_statuses(row.get("StatusEffects") or ""),
        "effects": effects,
        "effect_types": [e["type"] for e in effects],
        "block": block_payload(effects),
        "drain": opcode_amount(effects, "DrainAP"),
        "steal": opcode_amount(effects, "StealAP"),
        "gain": opcode_amount(effects, "GainAP"),
        "surcharge": opcode_amount(effects, "NextMoveAPSurcharge"),
        "self_surcharge": 0.0,
    })
    for effect in effects:
        if effect["type"] == "NextMoveAPSurcharge" and effect["bits"]:
            target = effect["bits"][2] if len(effect["bits"]) > 2 else ""
            if target == "Self":
                chance = parse_num(effect["bits"][1]) if len(effect["bits"]) > 1 else 1
                if chance <= 0:
                    chance = 1
                base["self_surcharge"] += math.ceil(parse_num(effect["bits"][0]) * min(1, chance))
    return base


class Unit(sig.Fighter):
    def __init__(self, sid, stats, type_name, moves, passives, side, slot, bench=False):
        super().__init__(sid, dict(stats), type_name, moves, passives, side, slot)
        self.bench = bench
        self.wall = None
        self.cooldown = {}
        self.used_once = set()
        self.dodge = False
        self.pending_ap_loss = 0
        self.stages["eva"] = 0

    def clone_shallow_view(self):
        return self


def attack_type(unit, move):
    if move["type"] != "None":
        return move["type"]
    return unit.type_name


def relation(adv, unit, move, foe):
    return sig.relate(adv, attack_type(unit, move), foe.type_name)


def chem_mult(rel):
    if rel > 0:
        return 1.2
    if rel < 0:
        return 0.8
    return 1.0


def avg_hits(move):
    return max(1, move["hits"])


def estimate_damage(unit, move):
    """AIHelpers.EstimateDamage. No defense, chemistry, +1, wall, or roll."""
    if not move["damaging"] or move["power"] <= 0:
        return 0.0
    stat = "matk" if move["cat"] == "DamagingMelee" else "ratk"
    atk = unit.eff(stat)
    hits = avg_hits(move)
    acc = move["acc"] / 100.0 if move["acc"] > 0 else 1.0
    return move["power"] * (atk / 100.0) * hits * acc


def authored_dpa(unit, move):
    if move["ap"] <= 0:
        return 0.0
    return estimate_damage(unit, move) / move["ap"]


def effective_cost(unit, move):
    if move["spend_all"]:
        return max(0, unit.ap)
    surcharge = max(0, unit.surcharge)
    discount = 0
    if "streamlined_flow" in unit.passives and unit.hp > 0.70 * unit.maxhp:
        discount += 1
    adjusted = move["ap"] + surcharge - discount
    if move["ap"] <= 0:
        adjusted = max(0, adjusted)
    else:
        adjusted = max(1, adjusted)
    if move["recharge"] <= 0 and not move["passive"] and unit.discount > 0:
        adjusted = max(0, adjusted - unit.discount)
    return adjusted


def scoring_cost(unit, move):
    cost = effective_cost(unit, move)
    cost += int(move.get("self_surcharge") or 0)
    return cost


def contact_match(filt, move):
    if filt in ("Contact", "Melee"):
        return move["cat"] == "DamagingMelee"
    if filt in ("Projectile", "Ranged"):
        return move["cat"] == "DamagingRanged"
    return move["damaging"]


def has_status(unit, name):
    return unit.has(name)


def score_block_value(move, target, foes):
    block = move.get("block")
    if not block or target is None:
        return -1.0
    largest = 0.0
    for foe in foes:
        if foe is None or not foe.alive:
            continue
        for attack in foe.moves:
            if not attack["damaging"]:
                continue
            if contact_match(block["filter"], attack):
                largest = max(largest, estimate_damage(foe, attack))
    prevented = largest * max(0.0, block["mit"])
    threshold = max(1.0, target.hp * 0.15)
    return prevented if prevented >= threshold else -1.0


def reaction_identity(cells, name_of, signature, atk, dfn, mode):
    """What PreviewReaction would name, for live or reconstructed legacy."""
    if atk in ("None", None) or dfn in ("None", None):
        return None
    ai, di = chk.TYPE_INDEX[atk], chk.TYPE_INDEX[dfn]
    cell = cells.get((ai, di))
    if cell is None:
        return None
    asset_status = name_of.get(cell["status"], "?")
    if mode == "legacy":
        if asset_status == "BacklashType":
            return {"status": "BacklashType", "recipient": "none", "retired": True}
        recipient = {0: "Defender", 1: "Attacker", 2: "AttackerAlly"}.get(cell["recipient"], "Defender")
        return {"status": asset_status, "recipient": recipient, "retired": False}
    if asset_status == "BacklashType":
        return {"status": "BacklashType", "recipient": "none", "retired": True}
    sig_out = signature.get(atk)
    if not sig_out:
        return {"status": "BacklashType", "recipient": "none", "retired": True}
    return {
        "status": sig_out["status"],
        "recipient": sig_out["recipient"],
        "retired": False,
    }


def would_apply(preview, target):
    if preview is None or preview.get("retired"):
        return False
    if preview["status"] == "Taxed" and target is not None and target.surcharge >= 1:
        return False
    return True


def chemistry_score(actor, move, target, ally, cost, cells, name_of, signature, mode, adv):
    """AIChemistryContext.ScoreTarget. The +10 finishing add is applied by the caller."""
    if target is None or not target.alive:
        return 0.0
    atk = attack_type(actor, move)
    preview = reaction_identity(cells, name_of, signature, atk, target.type_name, mode)
    rel = relation(adv, actor, move, target)
    # Relation comes from the advantage arrows, which both modes share.
    # A missing forward cell can still be a resist via the reverse arrow.
    mult = chem_mult(rel)
    per_ap = estimate_damage(actor, move) / max(1, cost)
    score = (mult - 1.0) * per_ap * 2.0
    if not would_apply(preview, target):
        return score
    recipient = preview["recipient"] if preview else "Defender"
    if recipient == "AttackerAlly":
        score += 6.0
    elif recipient == "Attacker":
        score += 4.0
    else:
        score += 6.0
    return score


def living(units):
    return [u for u in units if u is not None and u.alive and not u.bench]


def slot_units(units):
    return [u for u in units if u is not None and not u.bench]


def move_ready(unit, move):
    if move["passive"]:
        return False
    if move["once"] and move["id"] in unit.used_once:
        return False
    if unit.cooldown.get(move["id"], 0) > 0:
        return False
    if effective_cost(unit, move) > unit.ap:
        return False
    return True


def spread_picks_primary(unit):
    return has_status(unit, "Anchored") or has_status(unit, "Splinter")


def is_spread(move):
    return move["target"] in ("AllEnemies", "Field")


class Action:
    def __init__(self, kind, move=None, target=None, score=0.0, description=""):
        self.kind = kind
        self.move = move
        self.target = target
        self.score = score
        self.description = description

    def key(self):
        mid = self.move["id"] if self.move else ""
        tid = self.target.slot if self.target is not None else -1
        return (self.kind, mid, tid)


def legal_actions(unit, friends, foes, cells, name_of, signature, mode, chemistry_on, adv):
    actions = []
    if unit is None or not unit.alive:
        return [Action("pass", description="dead")]
    adv_cells = cells
    for move in unit.moves:
        if not move_ready(unit, move):
            continue
        if move.get("block"):
            for ally in slot_units(friends):
                if not ally.alive or ally.wall is not None:
                    continue
                actions.append(Action(
                    "move", move, ally,
                    score_block_value(move, ally, living(foes)),
                    move["id"],
                ))
            continue
        if chemistry_on and move["damaging"] and living(foes):
            cost = effective_cost(unit, move)
            ally = next((a for a in living(friends) if a is not unit), None)
            if is_spread(move) and not spread_picks_primary(unit):
                total = 0.0
                for foe in living(foes):
                    total += chemistry_score(
                        unit, move, foe, ally, cost, adv_cells, name_of, signature, mode, adv)
                actions.append(Action("move", move, None, total, move["id"]))
                continue
            added = False
            for foe in slot_units(foes):
                if not foe.alive:
                    continue
                score = chemistry_score(
                    unit, move, foe, ally, cost, adv_cells, name_of, signature, mode, adv)
                if estimate_damage(unit, move) >= foe.hp:
                    score += 10.0
                actions.append(Action("move", move, foe, score, f"{move['id']}->{foe.slot}"))
                added = True
            if not added:
                actions.append(Action("move", move, None, 0.0, move["id"]))
            continue
        if not move["damaging"] and move["target"] == "SingleEnemy" and wp7_has_ap_payload(move) and living(foes):
            for foe in slot_units(foes):
                if foe.alive:
                    actions.append(Action("move", move, foe, 0.0, f"{move['id']}->{foe.slot}"))
            continue
        actions.append(Action("move", move, None, 0.0, move["id"]))
    for ally in friends:
        if ally.bench and ally.alive:
            actions.append(Action("swap", target=ally, description=f"swap-{ally.slot}"))
            break
    if not actions:
        actions.append(Action("pass", description="empty"))
    return actions


def should_bank(unit, friends, foes):
    if unit.ap >= 10:
        return False
    for move in unit.moves:
        block = move.get("block")
        if not block:
            continue
        if block["mit"] <= 0.5 or move["ap"] <= 2 or unit.ap >= move["ap"]:
            continue
        for ally in slot_units(friends):
            if not ally.alive or ally.wall is not None:
                continue
            if score_block_value(move, ally, living(foes)) > 0:
                return True
    return False


def least_debuffed(foes):
    live = living(foes)
    if not live:
        return None
    best = live[0]
    best_n = len(best.statuses)
    for foe in live[1:]:
        n = len(foe.statuses)
        if n < best_n:
            best = foe
            best_n = n
    return best


def kindling_chip(foes):
    for foe in living(foes):
        if not has_status(foe, "Kindled"):
            return max(1.0, foe.maxhp * 0.06)
    return 0.0


# --- WP7 (AI-03, D-30): mirrors UtilityStatusAI.TryScoreApPayload. PROPOSAL. ---
# TransferAP and BankAPUntilNextTurn count as AP payloads but score 0 here:
# this sim has no gift effect, and the C# also gives Bank 0.
WP7_CARRY = 4.0


def wp7_has_ap_payload(move):
    if move["drain"] or move["steal"] or move["gain"]:
        return True
    if "TransferAP" in move["effect_types"] or "BankAPUntilNextTurn" in move["effect_types"]:
        return True
    return bool(move["surcharge"]) and move["self_surcharge"] <= 0


def wp7_best_hit(unit, ap):
    best = 0.0
    for m in unit.moves:
        if not m["damaging"] or m["passive"] or unit.cooldown.get(m["id"], 0) > 0:
            continue
        if effective_cost(unit, m) <= ap:
            best = max(best, estimate_damage(unit, m))
    return best


def wp7_cheapest(unit):
    costs = [effective_cost(unit, m) for m in unit.moves
             if m["damaging"] and not m["passive"] and unit.cooldown.get(m["id"], 0) <= 0]
    return min(costs) if costs else None


def wp7_taxed(unit):
    return unit.surcharge > 0 or has_status(unit, "Taxed")


def wp7_deny(actor, foe, drain, surcharge):
    removed = min(int(drain), max(0, foe.ap))
    if removed <= 0 and surcharge <= 0:
        return 0.0
    cheapest = wp7_cheapest(foe)
    if cheapest is None:
        return (removed + surcharge) * WP7_CARRY
    first = actor.speed() > foe.speed()
    if surcharge > 0:
        nxt = foe.ap if first else max(0, foe.ap - cheapest) + 2
        blanks = nxt < cheapest + surcharge
    else:
        blanks = first and foe.ap - removed < cheapest
    return wp7_best_hit(foe, foe.ap) if blanks else (removed + surcharge) * WP7_CARRY


def wp7_unlock(unit, ap_before, gain):
    gained = min(int(gain), 10 - ap_before)
    if gained <= 0:
        return 0.0
    return max(0.0, wp7_best_hit(unit, ap_before + gained) - wp7_best_hit(unit, ap_before))


def wp7_boss_lookahead(unit, after, gain):
    # Mirrors UtilityStatusAI.BossMoveLookaheadValue: a self gain spent next turn after +2 regen.
    gained = min(int(gain), 10 - after)
    if gained <= 0:
        return 0.0
    nxt_without = min(10, after + 2)
    nxt_with = min(10, after + gained + 2)
    best = 0.0
    for m in unit.moves:
        if not m["boss_only"] or not m["damaging"] or m["passive"] or unit.cooldown.get(m["id"], 0) > 0:
            continue
        c = effective_cost(unit, m)
        if c <= after + gained or c <= nxt_without or c > nxt_with:
            continue
        best = max(best, estimate_damage(unit, m))
    if best <= 0.0:
        return 0.0
    return max(0.0, best - wp7_best_hit(unit, nxt_without))


def wp7_payload_score(unit, action, move, cost, friends, foes):
    live = living(foes)
    if move["target"] == "SingleEnemy":
        tgt = action.target if action.target is not None and action.target in live else (live[0] if live else None)
        targets = [tgt] if tgt is not None else []
        weight = 1.0
    elif move["target"] in ("AllEnemies", "RandomEnemy"):
        targets = list(live)
        weight = 1.0 / len(live) if move["target"] == "RandomEnemy" and live else 1.0
    else:
        targets = []
        weight = 1.0
    after = max(0, unit.ap - cost)
    value = 0.0
    for foe in targets:
        if move["drain"] or move["steal"]:
            value += weight * wp7_deny(unit, foe, move["drain"] + move["steal"], 0)
            if move["steal"]:
                value += weight * wp7_unlock(unit, after, min(int(move["steal"]), foe.ap))
        if move["surcharge"] and move["self_surcharge"] <= 0 and not wp7_taxed(foe):
            value += weight * wp7_deny(unit, foe, 0, int(move["surcharge"]))
    if move["gain"]:
        value += wp7_unlock(unit, after, move["gain"])
        value += wp7_boss_lookahead(unit, after, move["gain"])
    return value * 2.0 / max(2, cost)


def utility_score(unit, action, friends, foes):
    if action.kind == "swap":
        return 1.0
    if action.kind == "pass":
        return 0.0
    move = action.move
    if move.get("block"):
        return action.score
    score = 0.0
    cost = scoring_cost(unit, move)
    if not move["damaging"] and wp7_has_ap_payload(move):
        score += wp7_payload_score(unit, action, move, cost, friends, foes)
        score += len(move["statuses"]) * 15.0
        for stage in move["stages"]:
            if stage["stages"] < 0 and not stage["self"]:
                score += abs(stage["stages"]) * 10.0
        if move["heal"] > 0:
            for ally in living(friends):
                if ally.hp / max(1, ally.maxhp) < 0.5:
                    score += 10.0
    elif move["cat"] == "StatusUtility":
        score += 30.0
        score += len(move["statuses"]) * 15.0
        for stage in move["stages"]:
            if stage["stages"] < 0 and not stage["self"]:
                score += abs(stage["stages"]) * 10.0
        target = least_debuffed(foes)
        if target is not None and len(target.statuses) == 0:
            score += 10.0
    elif move["cat"] == "Support":
        score += 15.0
        for ally in living(friends):
            if ally.hp / max(1, ally.maxhp) < 0.5:
                score += 10.0
        if "uplink" in unit.passives and move["target"] in ("SingleAlly", "AllAllies"):
            score += 12.0
    elif move["damaging"]:
        score += (estimate_damage(unit, move) / cost * 2.0) if cost > 0 else 0.0
        score += len(move["statuses"]) * 20.0
        for stage in move["stages"]:
            if stage["stages"] < 0 and not stage["self"]:
                score += abs(stage["stages"]) * 8.0
        if "kindling" in unit.passives:
            score += kindling_chip(foes)
        score += action.score
    if cost > 0:
        score -= cost
    if move["boss_only"] and unit.ap >= cost:
        score += 60.0
    return score


def most_vulnerable(foes):
    live = living(foes)
    if not live:
        return None
    return max(live, key=lambda u: 1.0 - (u.hp / max(1, u.maxhp)))


def choose_aggressive(unit, friends, foes, ctx):
    actions = legal_actions(unit, friends, foes, ctx["cells"], ctx["name_of"], ctx["signature"], ctx["mode"], True, ctx["adv"])
    best_score = -1.0
    best = Action("pass")
    vuln = most_vulnerable(foes)
    for action in actions:
        score = 0.0
        if action.kind == "move":
            move = action.move
            if move["damaging"]:
                score = authored_dpa(unit, move) * 10.0 + action.score
                if vuln is not None and estimate_damage(unit, move) >= vuln.hp:
                    score += 50.0
            else:
                score = 0.1
        elif action.kind == "swap":
            score = 0.05
        if score > best_score:
            best_score = score
            best = action
    return best, actions


def choose_dumb(unit, friends, foes, ctx):
    actions = legal_actions(unit, friends, foes, ctx["cells"], ctx["name_of"], ctx["signature"], ctx["mode"], True, ctx["adv"])
    for action in actions:
        if action.kind == "move" and action.move["damaging"]:
            return action, actions
    for action in actions:
        if action.kind == "move" and not action.move["passive"]:
            return action, actions
    return Action("pass"), actions


def choose_defensive(unit, friends, foes, ctx):
    actions = legal_actions(unit, friends, foes, ctx["cells"], ctx["name_of"], ctx["signature"], ctx["mode"], True, ctx["adv"])
    hp_frac = unit.hp / max(1, unit.maxhp)
    enemies = living(foes)
    weakest = min(enemies, key=lambda u: u.hp) if enemies else None
    best_lethal = None
    best_lethal_score = -1.0
    if weakest is not None:
        for action in actions:
            if action.kind != "move" or not action.move["damaging"]:
                continue
            if estimate_damage(unit, action.move) >= weakest.hp:
                score = authored_dpa(unit, action.move) + action.score
                if score > best_lethal_score:
                    best_lethal_score = score
                    best_lethal = action
    if best_lethal is not None:
        return best_lethal, actions
    if should_bank(unit, friends, foes):
        return Action("pass", description="bank"), actions
    if hp_frac < 0.20:
        for action in actions:
            if action.kind == "swap":
                return action, actions
    ally_danger = any(a.hp / max(1, a.maxhp) < 0.40 for a in living(friends))
    if ally_danger:
        best = None
        best_score = -1e18
        for action in actions:
            if action.kind != "move":
                continue
            move = action.move
            if move["cat"] == "Support" or "HEAL" in move["tags"]:
                score = action.score if move.get("block") else 0.0
                if score > best_score:
                    best_score = score
                    best = action
        if best is not None and best_score >= 0:
            return best, actions
    stable = all(a.hp / max(1, a.maxhp) >= 0.55 for a in living(friends))
    if stable:
        for action in actions:
            if action.kind != "move":
                continue
            move = action.move
            if move["cat"] == "StatusUtility" and move["target"] == "Self":
                if any(s["stages"] > 0 and s["self"] for s in move["stages"]):
                    return action, actions
    best = Action("pass")
    best_score = -1.0
    for action in actions:
        if action.kind == "move" and action.move["damaging"]:
            score = authored_dpa(unit, action.move) + action.score
            if score > best_score:
                best_score = score
                best = action
    return best, actions


def choose_utility(unit, friends, foes, ctx):
    if should_bank(unit, friends, foes):
        actions = legal_actions(unit, friends, foes, ctx["cells"], ctx["name_of"], ctx["signature"], ctx["mode"], True, ctx["adv"])
        return Action("pass", description="bank"), actions
    actions = legal_actions(unit, friends, foes, ctx["cells"], ctx["name_of"], ctx["signature"], ctx["mode"], True, ctx["adv"])
    best_score = -1.0
    best = Action("pass")
    for action in actions:
        score = utility_score(unit, action, friends, foes)
        if score > best_score:
            best_score = score
            best = action
    return best, actions


CHOOSERS = {
    "aggressive": choose_aggressive,
    "utility": choose_utility,
    "defensive": choose_defensive,
    "dumb": choose_dumb,
}


def hit_targets(actor, move, primary, foes):
    live = living(foes)
    if not live:
        return []
    anchored = has_status(actor, "Anchored")
    if is_spread(move) and not anchored:
        if primary is not None and primary in live:
            return [primary] + [f for f in live if f is not primary]
        return list(live)
    if primary is not None and primary.alive:
        return [primary]
    return [live[0]]


def expected_damage(actor, move, primary, friends, foes, adv, mode):
    targets = hit_targets(actor, move, primary, foes)
    if not targets:
        return 0.0, []
    anchored = has_status(actor, "Anchored")
    splinter = has_status(actor, "Splinter")
    spread = is_spread(move) and len(targets) > 1 and not anchored
    focus = 1.0
    splinter_all = 1.0
    if splinter and not anchored:
        if mode != "legacy" and spread:
            focus = 1.15
        elif mode == "legacy" and spread:
            splinter_all = 0.65
        elif mode == "legacy" and not spread:
            splinter_all = 1.15
    total = 0.0
    parts = []
    for idx, foe in enumerate(targets):
        rel = relation(adv, actor, move, foe)
        chem = chem_mult(rel)
        extra = move["pre_mult"] * move["final_mult"] * move["rand_mult"] * splinter_all
        if idx == 0:
            extra *= focus
        if foe.has("Exposed"):
            extra *= 1.15
        power = max(0, int(round(move["power"] * (move["power_mult"] or 1))))
        if move["override_atk"] and move["atk_stat"] == "MeleeDef":
            atk = actor.eff("mdef")
        elif move["cat"] == "DamagingMelee":
            atk = actor.eff("matk")
        else:
            atk = actor.eff("ratk")
        def_stat = "mdef" if move["cat"] == "DamagingMelee" else "rdef"
        defn = max(1, foe.eff(def_stat))
        mit = 0.0
        if foe.wall and contact_match(foe.wall["filter"], move) and foe.wall["hits"] > 0:
            mit = foe.wall["mit"]
        if "immutable_ledger" in foe.passives and foe.hits_taken == 0:
            mit = 1 - (1 - mit) * (1 - 0.20)
        one = sig.calc_damage(power, atk, defn, chem, extra, mit)
        acc = move["acc"] / 100.0 if move["acc"] > 0 else 1.0
        if foe.stages.get("acc", 0):
            acc *= sig.stage_mult(foe.stages["acc"])
        dealt = min(foe.hp, one * avg_hits(move)) * max(0.0, min(1.0, acc))
        total += dealt
        parts.append((foe, dealt, rel, chem))
    return total, parts


def foe_threat(foe, actor, adv, mode):
    best = 0.0
    for move in foe.moves:
        if not move["damaging"] or not move_ready(foe, move):
            continue
        dmg, _ = expected_damage(foe, move, actor, [foe], [actor], adv, mode)
        best = max(best, dmg)
    return best


def acts_before(a, b):
    if a.speed() != b.speed():
        return a.speed() > b.speed()
    if a.side != b.side:
        return a.side < b.side
    return a.slot < b.slot


def oracle_value(unit, action, friends, foes, ctx, committed):
    adv = ctx["adv"]
    mode = ctx["mode"]
    if action.kind == "pass":
        regen = 2
        if mode != "legacy" and has_status(unit, "Drained"):
            regen = 1
        future = []
        now = []
        for move in unit.moves:
            if not move["damaging"] or move["passive"]:
                continue
            if unit.cooldown.get(move["id"], 0) > 0:
                continue
            cost = effective_cost(unit, move)
            dmg, _ = expected_damage(unit, move, None, friends, foes, adv, mode)
            if cost <= unit.ap:
                now.append(dmg)
            elif cost <= unit.ap + regen:
                future.append(dmg)
        best_now = max(now) if now else 0.0
        best_future = max(future) if future else 0.0
        dying = False
        for foe in living(foes):
            if acts_before(foe, unit) and foe_threat(foe, unit, adv, mode) >= unit.hp:
                dying = True
        if best_future >= 1.5 * max(1.0, best_now) and not dying and best_now < max((f.hp for f in living(foes)), default=0):
            return best_future * 0.85
        return 0.0
    if action.kind == "swap":
        return 0.5
    move = action.move
    if move["damaging"]:
        primary = action.target if action.target in living(foes) or (
            action.target is not None and action.target in foes) else None
        # Subtract damage a teammate already committed onto each foe.
        saved = {f: f.hp for f in living(foes)}
        for foe in living(foes):
            foe.hp = max(1, foe.hp - committed.get(id(foe), 0.0))
        dmg, parts = expected_damage(unit, move, primary, friends, foes, adv, mode)
        for foe, hp in saved.items():
            foe.hp = hp
        value = dmg
        for foe, dealt, _rel, _chem in parts:
            remain = foe.hp - committed.get(id(foe), 0.0)
            if dealt >= remain - 0.01:
                value += 25.0
        return value
    value = 0.0
    if move.get("block") and action.target is not None and action.target.wall is None:
        block = move["block"]
        largest = 0.0
        for foe in living(foes):
            for attack in foe.moves:
                if attack["damaging"] and contact_match(block["filter"], attack):
                    dmg, _ = expected_damage(foe, attack, action.target, foes, friends, adv, mode)
                    largest = max(largest, dmg)
        value = max(value, largest * block["mit"])
    if move["heal"] > 0:
        healed = 0.0
        targets = [unit] if move["target"] == "Self" else living(friends)
        for ally in targets:
            healed += min(ally.maxhp - ally.hp, ally.maxhp * move["heal"])
        value = max(value, healed)
    deny = max(move["drain"], move["steal"], move["surcharge"])
    if deny > 0:
        for foe in living(foes):
            if foe.ap <= 0 and move["surcharge"] <= 0:
                continue
            threat = foe_threat(foe, unit, adv, mode)
            best_cost = None
            for attack in foe.moves:
                if attack["damaging"] and move_ready(foe, attack):
                    cost = effective_cost(foe, attack)
                    best_cost = cost if best_cost is None else min(best_cost, cost)
            after = foe.ap - (move["drain"] + move["steal"])
            if move["surcharge"] and best_cost is not None and foe.ap + 1 < best_cost + move["surcharge"]:
                value = max(value, threat)
            elif best_cost is not None and after < best_cost and acts_before(unit, foe):
                value = max(value, threat)
            else:
                value = max(value, deny * 4.0)
    if move["id"] == "fox_feint":
        incoming = 0.0
        for foe in living(foes):
            incoming = max(incoming, foe_threat(foe, unit, adv, mode))
        value = max(value, incoming)
    for stage in move["stages"]:
        if stage["self"] and stage["stages"] > 0:
            key = STAT_KEY.get(stage["stat"])
            if key and unit.stages.get(key, 0) < 6:
                value = max(value, 6.0 * stage["stages"])
            elif key:
                value = max(value, 0.0)
    if move["statuses"] and action.target is not None and any(
            has_status(action.target, s["id"]) for s in move["statuses"]):
        if not any(s["id"] == "Rugged" for s in move["statuses"]):
            value = min(value, 0.5)
    return value


def best_oracle(unit, actions, friends, foes, ctx, committed):
    best = None
    best_v = -1e18
    for action in actions:
        value = oracle_value(unit, action, friends, foes, ctx, committed)
        if value > best_v + 1e-6:
            best_v = value
            best = action
    if best is None:
        best = Action("pass")
        best_v = 0.0
    return best, best_v


def choose_greedy(unit, friends, foes, ctx, committed):
    actions = legal_actions(unit, friends, foes, ctx["cells"], ctx["name_of"], ctx["signature"], ctx["mode"], True, ctx["adv"])
    best, _value = best_oracle(unit, actions, friends, foes, ctx, committed)
    return best, actions


def apply_stage_list(unit, stages, chance_scale=1.0):
    for stage in stages:
        key = STAT_KEY.get(stage["stat"])
        if not key:
            continue
        if stage["chance"] < 1 and chance_scale == 1:
            # Expected stage, not a roll. 20% of -1 is -0.2, applied as a full
            # stage only when the chance is at least 0.5. Below that, skip the
            # permanent stage and let the score probes count the rider.
            if stage["chance"] < 0.5:
                continue
        unit.add_stage(key, stage["stages"])


def apply_move_statuses(target, move, status_stages):
    for status in move["statuses"]:
        if status["chance"] < 1:
            continue
        if any(s["id"] == status["id"] for s in target.statuses) and status["id"] != "Rugged":
            continue
        inst = {"id": status["id"], "dur": status["dur"] or 1, "skip": True, "sev": 1, "owned": []}
        for stat, delta in status_stages.get(status["id"], []):
            target.add_stage(stat, delta, inst)
        target.statuses.append(inst)


def spend(unit, move):
    cost = effective_cost(unit, move)
    if unit.ap < cost:
        return False
    unit.ap -= cost
    if unit.surcharge:
        unit.surcharge = 0
        unit.statuses = [s for s in unit.statuses if s["id"] != "Taxed"]
    if unit.discount:
        unit.discount = 0
        unit.statuses = [s for s in unit.statuses if s["id"] != "Discount"]
    if move["recharge"] > 0:
        unit.cooldown[move["id"]] = move["recharge"]
    if move["once"]:
        unit.used_once.add(move["id"])
    if move["gain"]:
        unit.ap = min(10, unit.ap + int(move["gain"]))
    return True


def resolve_action(unit, action, friends, foes, ctx):
    if action.kind == "pass" or action.kind == "swap" or action.move is None:
        if action.kind == "swap" and action.target is not None and action.target.bench and action.target.alive:
            action.target.bench = False
            unit.bench = True
            action.target.slot, unit.slot = unit.slot, action.target.slot
        return
    move = action.move
    if not spend(unit, move):
        return
    if "streamlined_flow" in unit.passives and unit.hp > 0.70 * unit.maxhp and move["damaging"]:
        unit.add_stage("mdef", -1)
    if move["id"] == "fox_feint":
        unit.dodge = True
        return
    if move["statuses"] or move["stages"]:
        if move["target"] == "Self" or (not move["damaging"] and move["target"] in ("Self", "")):
            apply_stage_list(unit, [s for s in move["stages"] if s["self"] or move["target"] == "Self"])
            apply_move_statuses(unit, move, ctx["status_stages"])
        elif not move["damaging"]:
            targets = []
            if is_spread(move):
                targets = living(foes)
            elif action.target is not None:
                targets = [action.target]
            else:
                live = living(foes) if move["target"] in ("SingleEnemy", "AllEnemies") else living(friends)
                targets = live[:1]
            for target in targets:
                apply_stage_list(target, [s for s in move["stages"] if not s["self"]])
                apply_stage_list(unit, [s for s in move["stages"] if s["self"]])
                apply_move_statuses(target, move, ctx["status_stages"])
                if move["drain"]:
                    target.ap = max(0, target.ap - int(move["drain"]))
                if move["steal"]:
                    stolen = min(target.ap, int(move["steal"]))
                    target.ap -= stolen
                    unit.ap = min(10, unit.ap + stolen)
                if move["surcharge"]:
                    target.surcharge = max(target.surcharge, int(move["surcharge"]))
    if move.get("block") and action.target is not None:
        action.target.wall = {
            "mit": move["block"]["mit"],
            "filter": move["block"]["filter"],
            "hits": 1,
            "turns": move["block"]["turns"],
        }
    if move["heal"] and not move["damaging"]:
        targets = [unit] if move["target"] == "Self" else living(friends)
        for ally in targets:
            ally.hp = min(ally.maxhp, ally.hp + int(round(ally.maxhp * move["heal"])))
    if not move["damaging"]:
        return
    primary = action.target if action.target is not None and not action.target.bench else None
    targets = hit_targets(unit, move, primary, foes)
    anchored = has_status(unit, "Anchored")
    splinter = has_status(unit, "Splinter")
    if anchored:
        unit.statuses = [s for s in unit.statuses if s["id"] != "Anchored"]
    spread = is_spread(move) and len([t for t in targets if t.alive]) > 1 and not anchored
    if anchored and is_spread(move):
        targets = targets[:1]
        spread = False
    focus = 1.0
    splinter_all = 1.0
    if splinter and not anchored:
        if ctx["mode"] != "legacy" and spread:
            focus = 1.15
            unit.statuses = [s for s in unit.statuses if s["id"] != "Splinter"]
        elif ctx["mode"] == "legacy":
            unit.statuses = [s for s in unit.statuses if s["id"] != "Splinter"]
            splinter_all = 0.65 if spread else 1.15
    reacted = False
    for idx, foe in enumerate(list(targets)):
        if not unit.alive or not foe.alive:
            continue
        if foe.dodge:
            foe.dodge = False
            continue
        rel = relation(ctx["adv"], unit, move, foe)
        if rel > 0 and not reacted:
            reaction = sig.reaction_for(
                ctx["cells"], ctx["name_of"], ctx["signature"], ctx["walls"],
                attack_type(unit, move), foe.type_name, "pure" if ctx["mode"] == "live" else "legacy")
            ally = next((a for a in living(friends) if a is not unit), None)
            sig.apply_reaction(unit, foe, ally, reaction, "pure" if ctx["mode"] == "live" else "legacy", ctx["status_meta"], ctx["log"])
            reacted = True
        extra = move["pre_mult"] * move["final_mult"] * move["rand_mult"] * splinter_all
        if idx == 0:
            extra *= focus
        if foe.has("Exposed"):
            extra *= 1.15
        power = max(0, int(round(move["power"] * (move["power_mult"] or 1))))
        if move["override_atk"] and move["atk_stat"] == "MeleeDef":
            atk = unit.eff("mdef")
        elif move["cat"] == "DamagingMelee":
            atk = unit.eff("matk")
        else:
            atk = unit.eff("ratk")
        defn = max(1, foe.eff("mdef" if move["cat"] == "DamagingMelee" else "rdef"))
        mit = 0.0
        if foe.wall and contact_match(foe.wall["filter"], move) and foe.wall["hits"] > 0:
            mit = foe.wall["mit"]
            foe.wall["hits"] -= 1
            if foe.wall["hits"] <= 0:
                foe.wall = None
        if "immutable_ledger" in foe.passives and foe.hits_taken == 0:
            mit = 1 - (1 - mit) * (1 - 0.20)
        acc = move["acc"] / 100.0 if move["acc"] > 0 else 1.0
        if foe.stages.get("acc", 0):
            acc *= sig.stage_mult(foe.stages["acc"])
        acc = max(0.0, min(1.0, acc))
        for _h in range(avg_hits(move)):
            if not foe.alive:
                break
            one = sig.calc_damage(power, atk, defn, chem_mult(rel), extra, mit)
            dealt = int(math.floor(one * acc))
            foe.hp -= dealt
            foe.hits_taken += 1
            if "immutable_ledger" in foe.passives and foe.hits_taken == 1:
                foe.ap = min(10, foe.ap + 1)
            if foe.hp <= 0:
                foe.hp = 0
                foe.alive = False
                break
        if "kindling" in unit.passives and foe.alive and not foe.has("Kindled"):
            foe.statuses.append({"id": "Kindled", "dur": 1, "skip": False, "sev": 1, "owned": []})
        if move["drain"]:
            foe.ap = max(0, foe.ap - int(move["drain"]))
        if move["steal"]:
            stolen = min(foe.ap, int(move["steal"]))
            foe.ap -= stolen
            unit.ap = min(10, unit.ap + stolen)
        apply_stage_list(foe, [s for s in move["stages"] if not s["self"]])
        apply_move_statuses(foe, move, ctx["status_stages"])
    apply_stage_list(unit, [s for s in move["stages"] if s["self"]])
    unit.acted = True


def end_turn(units, mode):
    for unit in units:
        if not unit.alive:
            continue
        if not unit.bench:
            sig.end_step(unit, "pure" if mode == "live" else "legacy")
        for mid in list(unit.cooldown):
            unit.cooldown[mid] -= 1
            if unit.cooldown[mid] <= 0:
                del unit.cooldown[mid]
        if unit.wall:
            unit.wall["turns"] -= 1
            if unit.wall["turns"] <= 0:
                unit.wall = None
        if unit.pending_ap_loss and not unit.bench:
            unit.ap = max(0, unit.ap - unit.pending_ap_loss)
            unit.pending_ap_loss = 0


def start_regen(units, mode):
    for unit in units:
        if not unit.alive or unit.bench:
            continue
        unit.hits_taken = 0
        unit.acted = False
        gain = 2
        if mode != "legacy" and has_status(unit, "Drained"):
            gain = 1
        unit.ap = min(10, unit.ap + gain)


def side_alive(units):
    return any(u.alive and not u.bench for u in units) or any(u.alive and u.bench for u in units)


def actives_alive(units):
    return any(u.alive and not u.bench for u in units)


def order_units(units):
    live = [u for u in units if u.alive and not u.bench]
    live.sort(key=lambda u: (-u.speed(), u.side, u.slot))
    return live


def decision_flags(unit, chosen, chosen_v, best, best_v, actions, friends, foes, ctx):
    flags = Counter()
    flags["decisions"] += 1
    gap = max(2.0, 0.08 * max(0.0, best_v))
    if best_v > chosen_v + gap:
        flags["dominated"] += 1
        flags["dominated_ap"] += effective_cost(unit, chosen.move) if chosen.move else 0
    if chosen.kind == "pass" and unit.ap > 0 and best.kind != "pass":
        damaging_legal = any(a.kind == "move" and a.move["damaging"] for a in actions)
        if damaging_legal:
            flags["idle_pass"] += 1
    if chosen.kind == "pass" and best.kind == "pass":
        flags["true_bank"] += 1
    if best.kind == "pass" and chosen.kind != "pass" and best_v > chosen_v + gap:
        flags["bank_miss"] += 1
    # Lethal: oracle KO and the click does not KO.
    def kos(action):
        if action.kind != "move" or not action.move["damaging"]:
            return False
        _dmg, parts = expected_damage(unit, action.move, action.target, friends, foes, ctx["adv"], ctx["mode"])
        return any(dealt >= foe.hp - 0.01 for foe, dealt, _r, _c in parts)
    if kos(best) and not kos(chosen):
        flags["lethal_ignore"] += 1
    # Overspend: next turn cannot afford any move, and a legal alternative could.
    def next_ap(action):
        regen = 1 if ctx["mode"] != "legacy" and has_status(unit, "Drained") else 2
        cost = 0 if action.kind != "move" or action.move is None else effective_cost(unit, action.move)
        return min(10, unit.ap - cost + regen)
    def can_act(ap):
        for move in unit.moves:
            if move["passive"] or move["once"] and move["id"] in unit.used_once:
                continue
            if unit.cooldown.get(move["id"], 0) > 0:
                continue
            if move["ap"] <= ap:
                return True
        return False
    if chosen.kind == "move" and not can_act(next_ap(chosen)):
        if any(can_act(next_ap(a)) for a in actions):
            flags["overspend"] += 1
    # Status into an already-present status or a full stage.
    if chosen.kind == "move" and chosen.move is not None:
        move = chosen.move
        target = chosen.target
        if move["statuses"] and target is not None:
            if any(has_status(target, s["id"]) for s in move["statuses"]):
                flags["status_repeat"] += 1
        for stage in move["stages"]:
            key = STAT_KEY.get(stage["stat"])
            who = unit if stage["self"] or move["target"] == "Self" else target
            if key and who is not None:
                cur = who.stages.get(key, 0)
                if stage["stages"] > 0 and cur >= 6:
                    flags["stage_cap"] += 1
                if stage["stages"] < 0 and cur <= -6:
                    flags["stage_cap"] += 1
        if move["surcharge"] and target is not None and target.surcharge >= 1:
            flags["tax_repeat"] += 1
        # Chemistry magnitude: an affordable action has a better multiplier and
        # at least 15% more oracle damage, and it was not the click.
        if move["damaging"]:
            chosen_rel = 0
            if target is not None and target in foes:
                chosen_rel = relation(ctx["adv"], unit, move, target)
            elif living(foes):
                chosen_rel = relation(ctx["adv"], unit, move, living(foes)[0])
            for action in actions:
                if action.kind != "move" or not action.move["damaging"]:
                    continue
                foe = action.target if action.target is not None else (living(foes)[0] if living(foes) else None)
                if foe is None:
                    continue
                rel = relation(ctx["adv"], unit, action.move, foe)
                if rel <= chosen_rel:
                    continue
                dmg, _ = expected_damage(unit, action.move, action.target, friends, foes, ctx["adv"], ctx["mode"])
                mine, _ = expected_damage(unit, move, chosen.target, friends, foes, ctx["adv"], ctx["mode"])
                if dmg >= mine * 1.15 and dmg > mine + 2:
                    flags["chem_outranked"] += 1
                    break
            # Typeless click while a typed move deals at least as much.
            if move["type"] == "None":
                mine, _ = expected_damage(unit, move, chosen.target, friends, foes, ctx["adv"], ctx["mode"])
                for action in actions:
                    if action.kind != "move" or not action.move["damaging"]:
                        continue
                    if action.move["type"] == "None":
                        continue
                    dmg, _ = expected_damage(unit, action.move, action.target, friends, foes, ctx["adv"], ctx["mode"])
                    if dmg >= mine - 0.5:
                        flags["typeless_over_typed"] += 1
                        break
        # Tempo: oracle wanted a cheaper or priority move and the actor is slower
        # than a living foe, or the oracle move is priority.
        if best.kind == "move" and best.move is not None and chosen.move is not best.move:
            slower = any(f.speed() > unit.speed() for f in living(foes))
            cheaper = best.move["ap"] < move["ap"] or (best.move["priority"] and not move["priority"])
            if cheaper and slower and best_v > chosen_v + gap:
                flags["tempo_miss"] += 1
        # Wall into a foe with no matching contact, or onto an existing wall.
        if move.get("block"):
            if chosen.target is not None and chosen.target.wall is not None:
                flags["wall_refresh"] += 1
            matching = False
            for foe in living(foes):
                if any(a["damaging"] and contact_match(move["block"]["filter"], a) for a in foe.moves):
                    matching = True
            if not matching:
                flags["wall_wrong_contact"] += 1
        # Denial left on the table.
        if move["drain"] or move["steal"] or move["surcharge"]:
            if all(f.ap <= 0 for f in living(foes)) and not move["surcharge"]:
                flags["denial_on_empty"] += 1
        else:
            denial_actions = [a for a in actions if a.kind == "move" and (a.move["drain"] or a.move["steal"] or a.move["surcharge"])]
            if denial_actions and best in denial_actions and best_v > chosen_v + gap:
                flags["denial_miss"] += 1
    if chosen.kind == "swap":
        flags["swaps"] += 1
    return flags


def summon(spec, stats, moves_by_id, side, copies, with_bench):
    mids = spec["kit"]
    moves = [moves_by_id[m] for m in mids if m in moves_by_id]
    passives = {m["id"] for m in moves if m["passive"]}
    units = []
    for slot in range(copies):
        units.append(Unit(spec["id"], stats, spec["type"], moves, passives, side, slot, bench=False))
    if with_bench:
        units.append(Unit(spec["id"], stats, spec["type"], moves, passives, side, copies, bench=True))
    return units


def fight(spec_a, spec_b, stats_a, stats_b, moves_by_id, ctx, policy, copies, with_bench=False):
    side0 = summon(spec_a, stats_a, moves_by_id, 0, copies, with_bench)
    side1 = summon(spec_b, stats_b, moves_by_id, 1, copies, with_bench)
    chooser = CHOOSERS[policy]
    flags = Counter()
    buttons = Counter()
    first_ko = None
    winner = None
    for turn in range(1, CAP_TURNS + 1):
        everyone = side0 + side1
        start_regen(everyone, ctx["mode"])
        if not actives_alive(side0) or not actives_alive(side1):
            winner = 0 if actives_alive(side0) else 1
            first_ko = first_ko or turn
            break
        plans = {}
        committed = {0: defaultdict(float), 1: defaultdict(float)}
        for side, units, chooser_side in (
            (0, side0, chooser),
            (1, side1, None),
        ):
            friends = units
            foes = side1 if side == 0 else side0
            for unit in slot_units(units):
                if not unit.alive:
                    plans[id(unit)] = Action("pass")
                    continue
                if side == 0:
                    chosen, actions = chooser_side(unit, friends, foes, ctx)
                    best, best_v = best_oracle(unit, actions, friends, foes, ctx, committed[side])
                    chosen_v = oracle_value(unit, chosen, friends, foes, ctx, committed[side])
                    flags.update(decision_flags(
                        unit, chosen, chosen_v, best, best_v, actions, friends, foes, ctx))
                else:
                    chosen, _actions = choose_greedy(unit, friends, foes, ctx, committed[side])
                plans[id(unit)] = chosen
                if chosen.kind == "move" and chosen.move and chosen.move["damaging"]:
                    dmg, parts = expected_damage(
                        unit, chosen.move, chosen.target, friends, foes, ctx["adv"], ctx["mode"])
                    for foe, dealt, _r, _c in parts:
                        committed[side][id(foe)] += dealt
                if side == 0:
                    if chosen.kind == "move" and chosen.move:
                        buttons[chosen.move["id"]] += 1
                    elif chosen.kind == "pass":
                        buttons["pass"] += 1
        # Resolve swaps, then priority, then normal. Speed inside each band.
        actors = [u for u in side0 + side1 if u.alive and not u.bench]
        def band(u):
            action = plans.get(id(u), Action("pass"))
            if action.kind == "swap":
                return 0
            if action.kind == "move" and action.move and action.move["priority"]:
                return 1
            return 2
        actors.sort(key=lambda u: (band(u), -u.speed(), u.side, u.slot))
        for unit in actors:
            if not unit.alive or unit.bench:
                continue
            foes = side1 if unit.side == 0 else side0
            friends = side0 if unit.side == 0 else side1
            if not actives_alive(foes):
                break
            resolve_action(unit, plans.get(id(unit), Action("pass")), friends, foes, ctx)
        if first_ko is None and (
            any(not u.alive for u in side0 + side1)
        ):
            # first active KO
            if any((not u.alive) and (not u.bench) for u in side0 + side1):
                first_ko = turn
        if not actives_alive(side0) or not actives_alive(side1):
            winner = 0 if actives_alive(side0) and not actives_alive(side1) else 1 if actives_alive(side1) else None
            first_ko = first_ko or turn
            end_turn(side0 + side1, ctx["mode"])
            break
        end_turn(side0 + side1, ctx["mode"])
    else:
        turn = CAP_TURNS
    if winner is None:
        hp0 = sum(u.hp for u in side0 if u.alive)
        hp1 = sum(u.hp for u in side1 if u.alive)
        if hp0 > hp1:
            winner = 0
        elif hp1 > hp0:
            winner = 1
    return {
        "winner": winner,
        "ko": first_ko if first_ko is not None else CAP_TURNS + 1,
        "end": turn if winner is not None and not actives_alive(side0 if winner == 1 else side1) else CAP_TURNS,
        "flags": flags,
        "buttons": buttons,
        "draw": winner is None,
    }


def quiet_line(spec, foe_spec, stats, foe_stats, moves_by_id, ctx, policy, turns=8):
    clicks = []
    side = summon(spec, stats, moves_by_id, 0, 1, False)
    foe = summon(foe_spec, foe_stats, moves_by_id, 1, 1, False)
    foe[0].hp = 8000
    foe[0].maxhp = max(foe[0].maxhp, 156)
    chooser = CHOOSERS[policy]
    for _turn in range(turns):
        start_regen(side + foe, ctx["mode"])
        chosen, _actions = chooser(side[0], side, foe, ctx)
        clicks.append(chosen.move["id"] if chosen.move else chosen.kind)
        resolve_action(side[0], chosen, side, foe, ctx)
        # Foe does not act. Recharge and statuses still tick.
        end_turn(side + foe, ctx["mode"])
        foe[0].hp = 8000
        foe[0].alive = True
    return clicks


def build_context(world, moves, mode):
    cells = {}
    for cell in world["cells"]:
        cells[(cell["atk"], cell["def"])] = cell
    adv = set(cells)
    name_of = world["status_by_id"]
    status_stages = {}
    for name, row in world["statuses"].items():
        stages = []
        raw = (row.get("StageEffects") or "").strip()
        if raw:
            for part in raw.split("|"):
                bits = part.split(":")
                key = STAT_KEY.get(bits[0])
                if key and len(bits) > 1:
                    stages.append((key, int(parse_num(bits[1]))))
        if stages:
            status_stages[name] = stages
    return {
        "cells": cells,
        "adv": adv,
        "name_of": name_of,
        "signature": world["signature"],
        "walls": world["walls"],
        "status_meta": world["status_meta"],
        "status_stages": status_stages,
        "mode": mode,
        "log": Counter(),
        "moves": moves,
    }


def kit_of(pool):
    ordered = []
    for mid in pool["initial"] + [pool["flagship"]] + pool["learnable"] + pool["exclusive"] + pool["offtype"]:
        if mid and mid not in ordered:
            ordered.append(mid)
    return ordered


def verify(world, moves):
    bare = sig.calc_damage(46, 58, 52, 1.0, 1.0)
    adv = sig.calc_damage(46, 58, 52, 1.2, 1.0)
    exposed = sig.calc_damage(46, 58, 52, 1.2, 1.15)
    shattered_def = max(1, int(52 * (2.0 / 3.0)))
    shattered = sig.calc_damage(46, 58, shattered_def, 1.2, 1.0)
    formula = {
        "bare": bare,
        "advantage": adv,
        "exposed": exposed,
        "shattered_def": shattered_def,
        "shattered_hit": shattered,
        "ok": [bare, adv, exposed, shattered_def, shattered] == [48, 58, 66, 34, 88],
    }
    hammer = moves.get("hammer_sync", {})
    cinder = moves.get("cinder_burst", {})
    matrix = world["texts"]["matrix_src"]
    config = world["texts"]["config_src"]
    structural = {
        "signatures": len(world["signature"]),
        "cells": len(world["cells"]),
        "no_mode_enum": "enum ChemistryOutputMode" not in config and "chemistryOutputMode" not in config,
        "backlash_retired": "ChemistryRuleException.Retired" in matrix and "BacklashType" in matrix,
        "try_get_signature": "TryGetSignature" in matrix,
        "no_wall_breaker": "TryGetWallBreaker" not in matrix,
        "hammer_ap": hammer.get("ap"),
        "hammer_power": hammer.get("power"),
        "cinder_ap": cinder.get("ap"),
        "cinder_power": cinder.get("power"),
        "enable_chain_marks_false": "enableChainMarks = false" in config,
    }
    return {"formula": formula, "structural": structural}


def summarize_grid(rows, flag_sum):
    n = len(rows)
    wins = sum(1 for r in rows if r["winner"] == 0)
    draws = sum(1 for r in rows if r["draw"])
    kos = [r["ko"] for r in rows]
    ends = [r["end"] for r in rows]
    decisions = flag_sum.get("decisions", 0)
    def rate(key):
        return round(pct(flag_sum.get(key, 0), decisions), 4)
    return {
        "n": n,
        "wins": wins,
        "draws": draws,
        "win_rate": round(pct(wins, n), 4),
        "draw_rate": round(pct(draws, n), 4),
        "median_first_ko": median(kos),
        "median_end": median(ends),
        "by_turn_2": round(pct(sum(1 for k in kos if k <= 2), n), 4),
        "stall_8": round(pct(sum(1 for k in ends if k >= 8), n), 4),
        "decisions": decisions,
        "dominated_rate": rate("dominated"),
        "lethal_ignore_rate": rate("lethal_ignore"),
        "overspend_rate": rate("overspend"),
        "idle_pass_rate": rate("idle_pass"),
        "bank_miss_rate": rate("bank_miss"),
        "true_bank_rate": rate("true_bank"),
        "status_repeat_rate": rate("status_repeat"),
        "stage_cap_rate": rate("stage_cap"),
        "tax_repeat_rate": rate("tax_repeat"),
        "chem_outranked_rate": rate("chem_outranked"),
        "typeless_over_typed_rate": rate("typeless_over_typed"),
        "tempo_miss_rate": rate("tempo_miss"),
        "wall_wrong_contact_rate": rate("wall_wrong_contact"),
        "wall_refresh_rate": rate("wall_refresh"),
        "denial_miss_rate": rate("denial_miss"),
        "denial_on_empty_rate": rate("denial_on_empty"),
        "swap_rate": rate("swaps"),
        "flag_counts": dict(flag_sum),
    }


def run_grid(specs, order, stat_table, moves_by_id, ctx, policy, copies):
    rows = []
    flags = Counter()
    buttons = Counter()
    for a in order:
        for b in order:
            if a == b:
                continue
            res = fight(
                specs[a], specs[b], stat_table[a], stat_table[b],
                moves_by_id, ctx, policy, copies)
            rows.append({"a": a, "b": b, "winner": res["winner"], "ko": res["ko"], "end": res["end"], "draw": res["draw"]})
            flags.update(res["flags"])
            buttons.update(res["buttons"])
    summary = summarize_grid(rows, flags)
    summary["top_buttons"] = buttons.most_common(12)
    return summary


def score_snapshot(unit, friends, foes, ctx, policy):
    chooser = CHOOSERS[policy]
    chosen, actions = chooser(unit, friends, foes, ctx)
    rows = []
    for action in actions:
        ai = None
        if policy == "utility":
            ai = round(utility_score(unit, action, friends, foes), 3)
        elif policy == "aggressive" and action.kind == "move" and action.move["damaging"]:
            vuln = most_vulnerable(foes)
            ai = authored_dpa(unit, action.move) * 10.0 + action.score
            if vuln is not None and estimate_damage(unit, action.move) >= vuln.hp:
                ai += 50
            ai = round(ai, 3)
        rows.append({
            "kind": action.kind,
            "move": action.move["id"] if action.move else action.kind,
            "target": action.target.slot if action.target is not None else None,
            "helper_score": round(action.score, 3),
            "ai": ai,
            "oracle": round(oracle_value(unit, action, friends, foes, ctx, {}), 3),
            "estimate": round(estimate_damage(unit, action.move), 3) if action.move and action.move["damaging"] else 0,
        })
    return {
        "chosen": chosen.move["id"] if chosen.move else chosen.kind,
        "target": chosen.target.slot if chosen.target is not None else None,
        "rows": rows,
    }


def make_unit(spec, stats, moves_by_id, side, slot, hp=None):
    moves = [moves_by_id[m] for m in spec["kit"] if m in moves_by_id]
    passives = {m["id"] for m in moves if m["passive"]}
    unit = Unit(spec["id"], stats, spec["type"], moves, passives, side, slot)
    if hp is not None:
        unit.hp = hp
    return unit


def main():
    world = chk.load_world()
    raw_moves = {mid: enrich(row) for mid, row in world["moves"].items()}
    checks = verify(world, raw_moves)
    if not checks["formula"]["ok"]:
        print("FORMULA CHECK FAILED", checks["formula"])
        return 1
    specs = {}
    for sid, sp in world["species"].items():
        if sid in ("ghost", "cofi_lootwak"):
            continue
        pool = world["pools"].get(sid)
        if pool is None:
            continue
        kit = kit_of(pool)
        specs[sid] = {
            "id": sid,
            "name": sp["name"],
            "type": chk.TYPES[sp["primary"]],
            "hp": sp["hp"],
            "kit": kit,
            "pool_n": len(kit),
            "raw": sp,
        }
    order = sorted(specs)
    hp_values = [specs[s]["hp"] for s in order]
    hp_min, hp_max = min(hp_values), max(hp_values)
    bands = {}
    for band in ("mid", "late"):
        for taper in (False, True):
            table = {}
            for sid in order:
                stats, bonus = sig.make_profile(specs[sid]["raw"], band, taper, hp_min, hp_max)
                table[sid] = stats
                specs[sid][f"bonus_{band}_{int(taper)}"] = round(bonus, 4)
            bands[(band, taper)] = table
    limit = int(os.environ.get("CB_LIMIT", "0"))
    if limit:
        order = order[:limit]
    policies = os.environ.get("CB_POLICIES", "aggressive,utility,defensive").split(",")
    formats = [1, 2]
    modes = ["live", "legacy"]
    tapers = [False, True]
    band_names = ["mid", "late"]
    if os.environ.get("CB_QUICK") == "1":
        policies = ["aggressive"]
        formats = [1]
        modes = ["live"]
        tapers = [False]
        band_names = ["mid"]
    grids = {}
    for policy in policies:
        for band in band_names:
            for copies in formats:
                for mode in modes:
                    for taper in tapers:
                        ctx = build_context(world, raw_moves, mode)
                        key = f"{policy}|{band}|{copies}v{copies}|{mode}|{'taper' if taper else 'base'}"
                        print("grid", key, flush=True)
                        grids[key] = run_grid(
                            specs, order, bands[(band, taper)], raw_moves, ctx, policy, copies)
                        print(" ", grids[key]["win_rate"], "ko", grids[key]["median_first_ko"],
                              "dom", grids[key]["dominated_rate"], flush=True)
    # Greedy mirror pace, mid 1v1 live, as the survivability reference.
    pace = {}
    if os.environ.get("CB_QUICK") != "1":
        ctx = build_context(world, raw_moves, "live")
        g_rows = []
        g_flags = Counter()
        for a in order:
            for b in order:
                if a == b:
                    continue
                side0 = summon(specs[a], bands[("mid", False)][a], raw_moves, 0, 1, False)
                side1 = summon(specs[b], bands[("mid", False)][b], raw_moves, 1, 1, False)
                first_ko = None
                winner = None
                turn = 0
                for turn in range(1, CAP_TURNS + 1):
                    start_regen(side0 + side1, "live")
                    plans = {}
                    committed = {0: defaultdict(float), 1: defaultdict(float)}
                    for side, units in ((0, side0), (1, side1)):
                        foes = side1 if side == 0 else side0
                        for unit in units:
                            chosen, _ = choose_greedy(unit, units, foes, ctx, committed[side])
                            plans[id(unit)] = chosen
                            if chosen.kind == "move" and chosen.move and chosen.move["damaging"]:
                                _d, parts = expected_damage(unit, chosen.move, chosen.target, units, foes, ctx["adv"], "live")
                                for foe, dealt, _r, _c in parts:
                                    committed[side][id(foe)] += dealt
                    actors = [u for u in side0 + side1 if u.alive]
                    def band_of(u):
                        action = plans.get(id(u), Action("pass"))
                        if action.kind == "move" and action.move and action.move["priority"]:
                            return 1
                        return 2
                    actors.sort(key=lambda u: (band_of(u), -u.speed(), u.side, u.slot))
                    for unit in actors:
                        if not unit.alive:
                            continue
                        foes = side1 if unit.side == 0 else side0
                        friends = side0 if unit.side == 0 else side1
                        if not actives_alive(foes):
                            break
                        resolve_action(unit, plans.get(id(unit), Action("pass")), friends, foes, ctx)
                    if first_ko is None and any(not u.alive for u in side0 + side1):
                        first_ko = turn
                    if not actives_alive(side0) or not actives_alive(side1):
                        winner = 0 if actives_alive(side0) else 1
                        break
                    end_turn(side0 + side1, "live")
                g_rows.append({"winner": winner, "ko": first_ko or CAP_TURNS + 1, "end": turn, "draw": winner is None})
        pace = summarize_grid(g_rows, g_flags)
        pace["note"] = "both sides greedy, mid 1v1, live chemistry, base HP"

    ctx_live = build_context(world, raw_moves, "live")
    # Quiet lines and score probes use mid base stats.
    foil_id = "validape" if "validape" in specs else order[0]
    quiet = {}
    opening = {}
    for sid in order:
        quiet[sid] = {}
        opening[sid] = {}
        for policy in ("aggressive", "utility", "defensive"):
            clicks = quiet_line(
                specs[sid], specs[foil_id], bands[("mid", False)][sid], bands[("mid", False)][foil_id],
                raw_moves, ctx_live, policy, turns=8)
            quiet[sid][policy] = clicks
        unit = make_unit(specs[sid], bands[("mid", False)][sid], raw_moves, 0, 0)
        foe = make_unit(specs[foil_id], bands[("mid", False)][foil_id], raw_moves, 1, 0)
        unit.ap = 6
        snap = score_snapshot(unit, [unit], [foe], ctx_live, "aggressive")
        opening[sid] = {
            "at_6_ap_vs_validape": snap["chosen"],
            "scores": snap["rows"],
        }

    # Target split: slot 0 full tank of a resisted or neutral body, slot 1 advantage body at 40% HP.
    split = []
    for sid in order:
        atk = make_unit(specs[sid], bands[("mid", False)][sid], raw_moves, 0, 0)
        atk.ap = 8
        adv_foe = None
        resist_foe = None
        for other in order:
            rel = sig.relate(ctx_live["adv"], specs[sid]["type"], specs[other]["type"])
            if rel > 0 and adv_foe is None:
                adv_foe = other
            if rel < 0 and resist_foe is None:
                resist_foe = other
        front_id = resist_foe or order[0]
        back_id = adv_foe or foil_id
        front = make_unit(specs[front_id], bands[("mid", False)][front_id], raw_moves, 1, 0)
        back = make_unit(specs[back_id], bands[("mid", False)][back_id], raw_moves, 1, 1)
        back.hp = max(1, int(back.maxhp * 0.40))
        chosen, _ = choose_aggressive(atk, [atk], [front, back], ctx_live)
        dmg_front, _ = expected_damage(atk, chosen.move, front, [atk], [front, back], ctx_live["adv"], "live") if chosen.move and chosen.move["damaging"] else (0, None)
        # Oracle best target among damaging actions.
        _best, actions = choose_aggressive(atk, [atk], [front, back], ctx_live)
        best, best_v = best_oracle(atk, actions, [atk], [front, back], ctx_live, {})
        split.append({
            "attacker": sid,
            "front": front_id,
            "back": back_id,
            "ai_move": chosen.move["id"] if chosen.move else chosen.kind,
            "ai_target": chosen.target.slot if chosen.target is not None else None,
            "oracle_move": best.move["id"] if best.move else best.kind,
            "oracle_target": best.target.slot if best.target is not None else None,
            "ai_hits_front_when_back_is_oracle": bool(
                chosen.target is not None and chosen.target.slot == 0 and best.target is not None and best.target.slot == 1),
        })

    full_hp = []
    for sid in order:
        atk = make_unit(specs[sid], bands[("mid", False)][sid], raw_moves, 0, 0)
        atk.ap = 8
        adv_foe = None
        resist_foe = None
        for other in order:
            rel = sig.relate(ctx_live["adv"], specs[sid]["type"], specs[other]["type"])
            if rel > 0 and adv_foe is None:
                adv_foe = other
            if rel < 0 and resist_foe is None:
                resist_foe = other
        if adv_foe is None or resist_foe is None:
            continue
        front = make_unit(specs[resist_foe], bands[("mid", False)][resist_foe], raw_moves, 1, 0)
        back = make_unit(specs[adv_foe], bands[("mid", False)][adv_foe], raw_moves, 1, 1)
        chosen, actions = choose_aggressive(atk, [atk], [front, back], ctx_live)
        best, _best_v = best_oracle(atk, actions, [atk], [front, back], ctx_live, {})
        full_hp.append({
            "attacker": sid,
            "front": resist_foe,
            "back": adv_foe,
            "ai_move": chosen.move["id"] if chosen.move else chosen.kind,
            "ai_target": chosen.target.slot if chosen.target is not None else None,
            "oracle_target": best.target.slot if best.target is not None else None,
        })

    # Bulwark Blow strikes with Melee Defense. The estimate still reads Melee Attack.
    bulwark = {}
    if "blockwyrm" in specs:
        actor = make_unit(specs["blockwyrm"], bands[("mid", False)]["blockwyrm"], raw_moves, 0, 0)
        actor.ap = 6
        move = next(m for m in actor.moves if m["id"] == "bulwark_blow")
        foe = make_unit(specs["validape"], bands[("mid", False)]["validape"], raw_moves, 1, 0)
        est = estimate_damage(actor, move)
        dealt, _parts = expected_damage(actor, move, foe, [actor], [foe], ctx_live["adv"], "live")
        bulwark = {
            "estimate": round(est, 2),
            "oracle": round(dealt, 2),
            "ratio": round(est / dealt, 3) if dealt else None,
            "attacker_matk": actor.eff("matk"),
            "attacker_mdef": actor.eff("mdef"),
            "foe": "validape",
            "foe_mdef": foe.eff("mdef"),
        }

    # risk_marker vs fork_spray on a taxed board. Probe kit, not a pool edit.
    risk = raw_moves["risk_marker"]
    spray = raw_moves["fork_spray"]
    probe_moves = [risk, spray]
    probe = Unit("probe", bands[("mid", False)][order[0]], "Forked", probe_moves, set(), 0, 0)
    probe.ap = 4
    foes = []
    for slot, sid in enumerate(order[:2]):
        foe = make_unit(specs[sid], bands[("mid", False)][sid], raw_moves, 1, slot)
        foe.surcharge = 1
        foe.statuses.append({"id": "Taxed", "dur": 1, "skip": True, "sev": 1, "owned": []})
        foes.append(foe)
    risk_action = Action("move", risk, None, 0.0)
    spray_action = Action("move", spray, None, 0.0)
    # Chemistry helper score for the spread, live, already taxed.
    ally = None
    spray_helper = 0.0
    for foe in foes:
        spray_helper += chemistry_score(
            probe, spray, foe, ally, effective_cost(probe, spray),
            ctx_live["cells"], ctx_live["name_of"], ctx_live["signature"], "live", ctx_live["adv"])
    spray_action.score = spray_helper
    risk_probe = {
        "utility_risk": round(utility_score(probe, risk_action, [probe], foes), 3),
        "utility_spray": round(utility_score(probe, spray_action, [probe], foes), 3),
        "spray_helper": round(spray_helper, 3),
        "oracle_risk": round(oracle_value(probe, risk_action, [probe], foes, ctx_live, {}), 3),
        "oracle_spray": round(oracle_value(probe, spray_action, [probe], foes, ctx_live, {}), 3),
        "note": "Probe equips risk_marker beside fork_spray. risk_marker is not in a species pool.",
    }

    # Focus undersell: Forkrook with Splinter, compare summed spread score vs per-target score.
    if "forkrook" in specs:
        frog = make_unit(specs["forkrook"], bands[("mid", False)]["forkrook"], raw_moves, 0, 0)
        frog.ap = 6
        frog.statuses.append({"id": "Splinter", "dur": 1, "skip": True, "sev": 1, "owned": []})
        fa = make_unit(specs[order[0]], bands[("mid", False)][order[0]], raw_moves, 1, 0)
        fb = make_unit(specs[order[1]], bands[("mid", False)][order[1]], raw_moves, 1, 1)
        focus_choice, focus_actions = choose_aggressive(frog, [frog], [fa, fb], ctx_live)
        focus_probe = {
            "chosen": focus_choice.move["id"] if focus_choice.move else focus_choice.kind,
            "target": focus_choice.target.slot if focus_choice.target is not None else None,
            "actions": [
                {
                    "move": a.move["id"] if a.move else a.kind,
                    "target": a.target.slot if a.target is not None else None,
                    "helper": round(a.score, 3),
                }
                for a in focus_actions if a.kind == "move"
            ],
        }
    else:
        focus_probe = {}

    # Kitsauto vs Validape, both aggressive, and a greedy Validape.
    tempo = {}
    if "kitsauto" in specs and "validape" in specs:
        for label, pol in (("ai_validape", "aggressive"), ("greedy_validape", "greedy_side")):
            if pol == "aggressive":
                res = fight(
                    specs["validape"], specs["kitsauto"],
                    bands[("mid", False)]["validape"], bands[("mid", False)]["kitsauto"],
                    raw_moves, ctx_live, "aggressive", 1)
                tempo[label] = {
                    "winner": res["winner"],
                    "ko": res["ko"],
                    "buttons": res["buttons"].most_common(8),
                }
            else:
                side0 = summon(specs["validape"], bands[("mid", False)]["validape"], raw_moves, 0, 1, False)
                side1 = summon(specs["kitsauto"], bands[("mid", False)]["kitsauto"], raw_moves, 1, 1, False)
                buttons = Counter()
                winner = None
                ko = None
                for turn in range(1, CAP_TURNS + 1):
                    start_regen(side0 + side1, "live")
                    plans = {}
                    for unit, friends, foes, greedy in (
                        (side0[0], side0, side1, True),
                        (side1[0], side1, side0, False),
                    ):
                        if greedy:
                            chosen, _ = choose_greedy(unit, friends, foes, ctx_live, {})
                        else:
                            chosen, _ = choose_aggressive(unit, friends, foes, ctx_live)
                        plans[id(unit)] = chosen
                        if chosen.move:
                            buttons[("v" if unit.side == 0 else "k") + ":" + chosen.move["id"]] += 1
                        else:
                            buttons[("v" if unit.side == 0 else "k") + ":pass"] += 1
                    actors = [u for u in side0 + side1 if u.alive]
                    actors.sort(key=lambda u: (
                        1 if plans[id(u)].move and plans[id(u)].move["priority"] else 2,
                        -u.speed(), u.side, u.slot))
                    for unit in actors:
                        friends = side0 if unit.side == 0 else side1
                        foes = side1 if unit.side == 0 else side0
                        resolve_action(unit, plans[id(unit)], friends, foes, ctx_live)
                    if any(not u.alive for u in side0 + side1):
                        ko = turn
                        winner = 0 if side0[0].alive else 1
                        break
                    end_turn(side0 + side1, "live")
                tempo[label] = {"winner": winner, "ko": ko, "buttons": buttons.most_common(12),
                                "validape_hp": side0[0].hp, "kitsauto_hp": side1[0].hp}

    # Cofi encounter kit, utility, quiet and vs a greedy kitsauto skim.
    cofi_sp = world["species"].get("cofi_lootwak")
    cofi_probe = {}
    if cofi_sp:
        cofi_stats, _ = sig.make_profile(cofi_sp, "mid", False, hp_min, hp_max)
        cofi_spec = {
            "id": "cofi_lootwak",
            "type": chk.TYPES[cofi_sp["primary"]],
            "kit": ["bean_sip", "civet_beam", "grind_tax"],
        }
        cofi_probe["quiet_utility"] = quiet_line(
            cofi_spec, specs[foil_id], cofi_stats, bands[("mid", False)][foil_id],
            raw_moves, ctx_live, "utility", turns=8)
        cofi_probe["quiet_aggressive"] = quiet_line(
            cofi_spec, specs[foil_id], cofi_stats, bands[("mid", False)][foil_id],
            raw_moves, ctx_live, "aggressive", turns=8)
        unit = make_unit(cofi_spec, cofi_stats, raw_moves, 0, 0)
        unit.ap = 6
        foe = make_unit(specs[foil_id], bands[("mid", False)][foil_id], raw_moves, 1, 0)
        cofi_probe["at_6_ap"] = score_snapshot(unit, [unit], [foe], ctx_live, "utility")

    pool_sizes = Counter(specs[s]["pool_n"] for s in order)
    payload = {
        "snapshot": SNAP,
        "roll": ROLL_NOTE,
        "cap_turns": CAP_TURNS,
        "verify": checks,
        "playable": order,
        "pool_sizes": dict(pool_sizes),
        "hp_min": hp_min,
        "hp_max": hp_max,
        "slots": {"mid_cycle_2": 4 + 2, "late_cycle_5": min(9, 4 + 5)},
        "chemistry_note": "live = Signature, overrides removed, backlash empty. legacy = matrix asset cells, reconstructed.",
        "grids": grids,
        "greedy_pace_mid_1v1_live": pace,
        "quiet_vs_validape": quiet,
        "opening_at_6ap": {sid: {"chosen": opening[sid]["at_6_ap_vs_validape"]} for sid in opening},
        "split_target": {
            "rows": split,
            "n": len(split),
            "ai_hits_front_when_back_is_oracle": sum(1 for r in split if r["ai_hits_front_when_back_is_oracle"]),
            "ai_target_matches_oracle": sum(1 for r in split if r["ai_target"] == r["oracle_target"]),
            "ai_target_slot0": sum(1 for r in split if r["ai_target"] == 0),
        },
        "full_hp_type_split": {
            "n": len(full_hp),
            "ai_target_slot1": sum(1 for r in full_hp if r["ai_target"] == 1),
            "ai_target_slot0": sum(1 for r in full_hp if r["ai_target"] == 0),
            "rows": full_hp,
        },
        "bulwark": bulwark,
        "risk_marker_probe": risk_probe,
        "focus_probe": focus_probe,
        "tempo_validape_kitsauto": tempo,
        "cofi": {
            "quiet_utility": cofi_probe.get("quiet_utility"),
            "quiet_aggressive": cofi_probe.get("quiet_aggressive"),
            "at_6_ap_chosen": (cofi_probe.get("at_6_ap") or {}).get("chosen"),
            "at_6_ap_rows": (cofi_probe.get("at_6_ap") or {}).get("rows"),
        },
        "quiet_heavy_absent": {},
    }
    # Heavies of 3 AP or more that never appear in the aggressive quiet line.
    for sid in order:
        clicks = set(quiet[sid]["aggressive"])
        heavies = [m for m in specs[sid]["kit"] if m in raw_moves and raw_moves[m]["damaging"] and raw_moves[m]["ap"] >= 3]
        payload["quiet_heavy_absent"][sid] = {
            "heavies": heavies,
            "clicked": [m for m in heavies if m in clicks],
            "absent": [m for m in heavies if m not in clicks],
            "line": quiet[sid]["aggressive"],
        }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
    print("wrote", OUT)
    print("formula", checks["formula"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
