#!/usr/bin/env python3
"""Three-column chemistry fights on the snapshot rules.

Legacy, Signature with the four overrides, and Signature with those overrides
removed. Imports signature_live_v1_check.py. Does not edit the repo.
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
from collections import Counter, defaultdict

ART = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("CB_OUT", "/tmp/cb_analysis/out")

spec = importlib.util.spec_from_file_location(
    "sig_check", os.path.join(ART, "signature_live_v1_check.py"))
chk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(chk)

TYPES = chk.TYPES
RARITY = chk.RARITY
ROLL = 0.925
CAP_TURNS = 14
POTENCY = {
    "Common": 0.065,
    "Uncommon": 0.10,
    "Rare": 0.15,
    "Epic": 0.215,
    "Legendary": 0.25,
    "Mythic": 0.30,
}
HARMFUL = {
    "Drained", "Rugged", "Jammed", "Slowed", "Isolated", "Shattered", "Corroded",
    "Dusted", "Anchored", "BacklashType", "Leaked", "Kindled", "Exposed", "Taxed",
    "CascadeFailure", "FOMO",
}
# FOMO is hybrid in the code (polarity Hybrid) and is not a cleanse target for harmful.
# ChemistryStatusRules: FOMO is Hybrid. Harmful cleanse list excludes it.
HARMFUL_CLEANSE = {
    "Drained", "Rugged", "Jammed", "Slowed", "Isolated", "Shattered", "Corroded",
    "Dusted", "Anchored", "Leaked", "Exposed", "Taxed", "CascadeFailure",
}
ENDSTEP = {"Rugged", "Kindled", "Drip", "Pumped", "FOMO", "Corroded", "Drained"}


def sig_mode(mode):
    """Current Signature and the no-override decision share status bodies."""
    return mode in ("signature", "pure")


def stage_mult(stage):
    if stage >= 0:
        return (2 + stage) / 2
    return 2 / (2 + abs(stage))


def trunc_stat(pre, stage):
    return max(1, int(pre * stage_mult(stage)))


def round_away(x):
    return int(math.floor(x + 0.5)) if x >= 0 else int(math.ceil(x - 0.5))


def i_pct(max_hp, pct):
    return max(1, int(max_hp * pct))


def calc_damage(power, atk, defn, chem, extra, mitigation=0.0):
    if power <= 0:
        return 0
    defn = max(1.0, float(defn))
    base = power * (atk / defn) * ROLL + 1.0
    base *= chem * extra
    mitigated = base * (1.0 - mitigation)
    floor_min = power * (atk / defn) * 0.10
    return max(0, math.floor(max(mitigated, floor_min)))


def parse_move(row):
    def fnum(key, default=0.0):
        raw = (row.get(key) or "").strip()
        if not raw:
            return default
        try:
            return float(raw)
        except ValueError:
            return default

    rands = []
    raw_r = (row.get("RandomDamageMultipliers") or "").strip()
    if raw_r:
        for part in raw_r.replace("|", ",").split(","):
            part = part.strip()
            if part:
                try:
                    rands.append(float(part))
                except ValueError:
                    pass
    hmin = int(row["HitMin"] or 1)
    hmax = int(row["HitMax"] or 1)
    hits = int(round((hmin + hmax) / 2))
    cond = (row.get("ConditionalDamageConditions") or "").strip()
    bonus = fnum("ConditionalDamageBonusPerCount", 0)
    cond_mult = fnum("ConditionalDamageMultiplier", 0)
    cond_max = fnum("ConditionalDamageMaxMultiplier", 0)
    override = (row.get("DamageOverrideAttackStat") or "").strip().lower() == "true"
    atk_stat = (row.get("DamageAttackStat") or "").strip()
    return {
        "id": row["MoveId"],
        "name": row["DisplayName"],
        "cat": row["Category"],
        "type": row["BaseType"] if row["BaseType"] else "None",
        "rarity": row["Rarity"],
        "target": row["Targeting"],
        "contact": row["ContactType"],
        "power": int(row["Power"] or 0),
        "ap": int(row["APCost"] or 0),
        "acc": int(row["Accuracy"] or 0),
        "hits": max(1, hits),
        "power_mult": fnum("DamagePowerMultiplier", 1) or 1,
        "pre_mult": fnum("DamagePreMitigationMultiplier", 1) or 1,
        "final_mult": fnum("DamageFinalMultiplier", 1) or 1,
        "rand_mult": (sum(rands) / len(rands)) if rands else 1,
        "override_atk": override,
        "atk_stat": atk_stat,
        "cond": cond,
        "cond_mult": cond_mult,
        "cond_bonus": bonus,
        "cond_max": cond_max if cond_max else None,
        "line": row["_line"],
        "damaging": row["Category"].startswith("Damaging"),
        "passive": row["Category"] == "Passive",
    }


def build_indexes(world):
    moves = {mid: parse_move(row) for mid, row in world["moves"].items()}
    cells = {}
    for c in world["cells"]:
        cells[(c["atk"], c["def"])] = c
    adv = set(cells)
    name_of = world["status_by_id"]
    return moves, cells, adv, name_of


def progressed(base, iv, cycle, picks, is_hp):
    if is_hp:
        auto = int(round(base * 0.05 * cycle))
        pick = int(round(base * 0.05 * picks))
    else:
        auto = cycle
        pick = picks
    return max(1, base + iv + auto + pick)


def taper_base(hp, hp_min, hp_max):
    bonus = 36 - 8 * (hp - hp_min) / (hp_max - hp_min)
    return int(round(hp * (1 + bonus / 100.0))), bonus


def make_profile(sp, band, use_taper, hp_min, hp_max):
    hp = sp["hp"]
    bonus = 0
    if use_taper:
        hp, bonus = taper_base(sp["hp"], hp_min, hp_max)
    if band == "mid":
        cycle, iv, picks = 2, 0, [0, 0, 0, 0, 0, 0]
    else:
        cycle, iv = 5, 5
        # 2 MaxHP, 2 on the higher attack, 1 on that attack's defense
        if sp["matk"] >= sp["ratk"]:
            picks = [2, 2, 1, 0, 0, 0]
        else:
            picks = [2, 0, 0, 2, 1, 0]
    stats = {
        "hp": progressed(hp, iv if band == "late" else 0, cycle, picks[0], True),
        "matk": progressed(sp["matk"], iv if band == "late" else 0, cycle, picks[1], False),
        "mdef": progressed(sp["mdef"], iv if band == "late" else 0, cycle, picks[2], False),
        "ratk": progressed(sp["ratk"], iv if band == "late" else 0, cycle, picks[3], False),
        "rdef": progressed(sp["rdef"], iv if band == "late" else 0, cycle, picks[4], False),
        "spd": progressed(sp["spd"], iv if band == "late" else 0, cycle, picks[5], False),
    }
    return stats, bonus


class Fighter:
    def __init__(self, sid, stats, type_name, moves, passives, side, slot):
        self.sid = sid
        self.pre = stats
        self.maxhp = stats["hp"]
        self.hp = stats["hp"]
        self.type_name = type_name
        self.moves = moves
        self.passives = passives
        self.side = side
        self.slot = slot
        self.stages = {"matk": 0, "mdef": 0, "ratk": 0, "rdef": 0, "spd": 0, "acc": 0}
        self.ap = 0
        self.statuses = []
        self.surcharge = 0
        self.discount = 0
        self.cascade = 0
        self.firewall_used = False
        self.acted = False
        self.hits_taken = 0
        self.alive = True
        self.did_attack = False

    def eff(self, stat):
        return trunc_stat(self.pre[stat], self.stages.get(stat, 0))

    def speed(self):
        return self.eff("spd")

    def has(self, name):
        return any(s["id"] == name for s in self.statuses)

    def add_stage(self, stat, delta, owner=None):
        self.stages[stat] = max(-6, min(6, self.stages[stat] + delta))
        applied = delta
        # clamp may reduce the applied delta; track the requested delta for revert of owned effects
        if owner is not None:
            owner.setdefault("owned", []).append((stat, applied))

    def revert(self, status):
        for stat, delta in status.get("owned", []):
            self.stages[stat] = max(-6, min(6, self.stages[stat] - delta))


def attack_type_of(mover_type, move, exclude_typeless):
    if move["type"] != "None":
        return move["type"]
    if exclude_typeless:
        return "None"
    return mover_type


def relate(adv, atk, dfn):
    if atk in ("None", None) or dfn in ("None", None):
        return 0
    ai, di = chk.TYPE_INDEX[atk], chk.TYPE_INDEX[dfn]
    if (ai, di) in adv:
        return 1
    if (di, ai) in adv:
        return -1
    return 0


def reaction_for(cells, name_of, signature, walls, atk, dfn, mode):
    if atk in ("None", None) or dfn in ("None", None):
        return None
    ai, di = chk.TYPE_INDEX[atk], chk.TYPE_INDEX[dfn]
    cell = cells.get((ai, di))
    if cell is None:
        return None
    if mode == "legacy":
        status = name_of.get(cell["status"], "?")
        if status == "BacklashType":
            return {"status": "BacklashType", "recipient": "none", "duration": 0, "retired": True}
        recipient = {0: "Defender", 1: "Attacker", 2: "AttackerAlly"}.get(cell["recipient"], "Defender")
        return {"status": status, "recipient": recipient, "duration": 0, "retired": False}
    status_name = name_of.get(cell["status"], "?")
    # The decision keeps backlash empty. Current Signature overwrites it.
    if mode == "pure" and status_name == "BacklashType":
        return {"status": "BacklashType", "recipient": "none", "duration": 0, "retired": True}
    if mode == "pure":
        sig = signature.get(atk)
        if not sig:
            return {"status": "BacklashType", "recipient": "none", "duration": 0, "retired": True}
        return {
            "status": sig["status"],
            "recipient": sig["recipient"],
            "duration": sig["duration"],
            "retired": False,
        }
    # Signature with the four overrides still in the engine.
    if dfn == "Forked":
        return {"status": "Anchored", "recipient": "Defender", "duration": 1, "retired": False}
    for wall in walls:
        if dfn == wall["def"] and atk in wall["atk"]:
            return {
                "status": wall["status"],
                "recipient": wall["recipient"],
                "duration": wall["duration"],
                "retired": False,
            }
    sig = signature.get(atk)
    if not sig:
        return {"status": "BacklashType", "recipient": "none", "duration": 0, "retired": True}
    return {
        "status": sig["status"],
        "recipient": sig["recipient"],
        "duration": sig["duration"],
        "retired": False,
    }


def catalog_duration(status_meta, status, mode, override):
    if override:
        return override
    meta = status_meta.get(status, {})
    if status == "Shattered" and mode == "legacy":
        return 2
    if status == "Shattered" and sig_mode(mode):
        return 1
    return int(meta.get("duration") or 0)


def apply_reaction(attacker, defender, ally, reaction, mode, status_meta, log):
    if reaction is None or reaction.get("retired"):
        if reaction and reaction.get("retired"):
            log["BacklashType"] += 1
        return
    status = reaction["status"]
    dur = catalog_duration(status_meta, status, mode, reaction["duration"])
    who = reaction["recipient"]
    target = defender if who == "Defender" else (ally if who == "AttackerAlly" and ally is not None and ally.alive else attacker)
    log[status] += 1
    if status == "BacklashType":
        return
    if status == "Defueled":
        for i in range(len(target.statuses) - 1, -1, -1):
            if target.statuses[i]["id"] in HARMFUL_CLEANSE:
                # The live hole: remove the status record and leave its stages.
                target.statuses.pop(i)
                break
        return
    if status == "CascadeFailure":
        target.cascade += 1
        if target.cascade >= 3:
            target.cascade = 0
            chip = i_pct(target.maxhp, 0.25)
            target.hp -= chip
            if target.hp <= 0:
                target.hp = 0
                target.alive = False
        return
    if status == "Shattered":
        chip = min(max(0, target.hp - 1), max(1, int(target.hp * 0.08)))
        target.hp -= chip
        inst = {"id": "Shattered", "dur": dur, "skip": False, "sev": 1, "owned": []}
        if sig_mode(mode) and target.has("Shattered"):
            for s in target.statuses:
                if s["id"] == "Shattered":
                    s["dur"] = max(1, dur)
                    s["skip"] = True
            return
        # same-hit def drop
        target.add_stage("mdef", -1, inst)
        if sig_mode(mode) or dur == 1:
            inst["skip"] = True
        target.statuses.append(inst)
        return
    if status == "Taxed":
        target.surcharge = max(target.surcharge, 1)
        target.statuses = [s for s in target.statuses if s["id"] != "Taxed"]
        target.statuses.append({"id": "Taxed", "dur": 1, "skip": True, "sev": 1, "owned": []})
        return
    if status == "Discount":
        target.discount = max(target.discount, 1)
        target.statuses = [s for s in target.statuses if s["id"] != "Discount"]
        target.statuses.append({"id": "Discount", "dur": 1, "skip": True, "sev": 1, "owned": []})
        return
    # refreshable
    existing = next((s for s in target.statuses if s["id"] == status), None)
    if status == "Rugged":
        if existing:
            if sig_mode(mode):
                existing["sev"] = min(2, existing["sev"] + 1)
                existing["dur"] = dur or 2
            else:
                existing["dur"] = max(existing["dur"], dur or 3)
            return
        target.statuses.append({"id": "Rugged", "dur": dur or (2 if sig_mode(mode) else 3), "skip": False, "sev": 1, "owned": []})
        return
    if existing and status not in ("Shattered",):
        existing["dur"] = dur or existing["dur"]
        return
    inst = {"id": status, "dur": dur if dur else 1, "skip": False, "sev": 1, "owned": []}
    if status == "Exposed":
        inst["skip"] = True
    elif status == "Slowed":
        target.add_stage("spd", -2 if mode == "legacy" else -2, inst)
        if sig_mode(mode):
            inst["dur"] = 1
            inst["skip"] = True
    elif status == "Dusted":
        target.add_stage("spd", -3, inst)
        target.add_stage("acc", 0, inst)  # evasion is not a damage stage in this deterministic grid
        inst["owned"].append(("spd", 0))  # speed already recorded
    elif status == "Jammed":
        target.add_stage("acc", -1, inst)
        if sig_mode(mode):
            inst["dur"] = 1
            inst["skip"] = True
    elif status == "FOMO":
        target.add_stage("matk", 1, inst)
    elif status == "Corroded":
        pass
    elif status in ("Splinter", "Anchored"):
        inst["skip"] = True
        inst["dur"] = 1
    elif status == "Pumped" and sig_mode(mode):
        inst["dur"] = 1
    elif status == "Drained" and sig_mode(mode):
        inst["dur"] = 1
        inst["skip"] = True
    elif status == "Drip" and sig_mode(mode):
        inst["dur"] = 2
    elif status == "Isolated" and sig_mode(mode):
        inst["dur"] = reaction["duration"] or 1
        inst["skip"] = inst["dur"] == 1
    target.statuses.append(inst)


def cond_multiplier(move, attacker, defender, allies):
    cond = move["cond"]
    if not cond and not move["cond_bonus"]:
        return 1.0
    mult = 1.0
    if "DebuffCountAtLeast" in cond:
        if any(s["id"] in HARMFUL_CLEANSE or s["id"] == "Rugged" for s in defender.statuses):
            mult = move["cond_mult"] or 1.15
    elif "SpeedHigherThanOther" in cond:
        if attacker.speed() > defender.speed():
            mult = move["cond_mult"] or 1.15
    elif "BuffedPartnerCount" in cond:
        buffed = 0
        for ally in allies:
            if ally is attacker or not ally.alive:
                continue
            if any(s["id"] in ("Pumped", "Drip", "Splinter", "Discount", "Firewall", "Siphoned", "FOMO") for s in ally.statuses):
                buffed += 1
        base = move["cond_mult"] or 1
        bonus = move["cond_bonus"]
        mult = base + bonus * buffed
        if move["cond_max"]:
            mult = min(move["cond_max"], mult)
    elif move["cond_mult"] and move["cond_mult"] != 1:
        mult = move["cond_mult"]
    return mult or 1.0


def move_cost(actor, mv):
    cost = mv["ap"] + actor.surcharge - actor.discount
    if "streamlined_flow" in actor.passives and actor.hp > 0.70 * actor.maxhp:
        cost -= 1
    return max(0, cost)


def pick_move(actor, foe, mode_ap_regen, potency, allow_bank=True):
    """Return a move or None to bank. Scores by rough power, not full chemistry."""
    regen = mode_ap_regen
    affordable = []
    future = []
    for mv in actor.moves:
        if not mv["damaging"]:
            continue
        cost = move_cost(actor, mv)
        power = mv["power"] * mv["hits"] * mv["power_mult"] * mv["rand_mult"]
        if potency:
            power *= 1 + POTENCY.get(mv["rarity"], 0)
        if cost <= actor.ap:
            affordable.append((power, -cost, mv["id"], mv))
        elif allow_bank and cost <= actor.ap + regen:
            future.append((mv["power"] * mv["hits"], mv))
    if not affordable:
        return None
    affordable.sort(key=lambda t: (t[0], t[1]), reverse=True)
    best = affordable[0][3]
    if allow_bank and future:
        future.sort(key=lambda t: t[0], reverse=True)
        if future[0][0] >= 1.5 * (best["power"] * best["hits"]) and future[0][1]["id"] != best["id"]:
            return None
    return best


def mitigation_for(attacker_move, defender):
    mit = 0.0
    if "immutable_ledger" in defender.passives and defender.hits_taken == 0:
        mit = 1 - (1 - mit) * (1 - 0.20)
    if defender.has("Firewall") and attacker_move["contact"] == "Projectile" and not defender.firewall_used:
        mit = 1 - (1 - mit) * (1 - 0.30)
        defender.firewall_used = True
    return mit


def do_move(actor, targets, allies, cells, adv, name_of, signature, walls, status_meta, mode, exclude_typeless, potency, loaded, log, move):
    if "streamlined_flow" in actor.passives and actor.hp > 0.70 * actor.maxhp:
        actor.add_stage("mdef", -1)
    cost = move_cost(actor, move)
    if actor.ap < cost:
        return
    actor.ap -= cost
    if actor.surcharge:
        actor.surcharge = 0
        actor.statuses = [s for s in actor.statuses if s["id"] != "Taxed"]
    if actor.discount:
        actor.discount = 0
        actor.statuses = [s for s in actor.statuses if s["id"] != "Discount"]
    # leaked tax before the swing
    side_leaked = any(a.has("Leaked") for a in allies if a.alive) or actor.has("Leaked")
    if side_leaked:
        actor.hp -= i_pct(actor.maxhp, 0.10)
        if actor.hp <= 0:
            actor.hp = 0
            actor.alive = False
            return
    spread = move["target"] == "AllEnemies" and len([t for t in targets if t.alive]) > 1
    anchored = actor.has("Anchored")
    splinter = actor.has("Splinter")
    if anchored:
        actor.statuses = [s for s in actor.statuses if s["id"] != "Anchored"]
        spread = False
    splinter_mult_all = 1.0
    focus_bonus = 1.0
    if splinter and not anchored:
        actor.statuses = [s for s in actor.statuses if s["id"] != "Splinter"]
        if sig_mode(mode) and spread:
            focus_bonus = 1.15
        elif not sig_mode(mode) and spread:
            splinter_mult_all = 0.65
        elif not sig_mode(mode) and not spread:
            splinter_mult_all = 1.15
    living = [t for t in targets if t.alive]
    if not spread and living:
        living = living[:1]
    reacted = False
    atk_type = attack_type_of(actor.type_name, move, exclude_typeless)
    for idx, defender in enumerate(living):
        if not actor.alive or not defender.alive:
            continue
        rel = relate(adv, atk_type, defender.type_name)
        chem = 1.2 if rel > 0 else 0.8 if rel < 0 else 1.0
        if rel > 0 and not reacted:
            reaction = reaction_for(cells, name_of, signature, walls, atk_type, defender.type_name, mode)
            ally = next((a for a in allies if a is not actor and a.alive), None)
            apply_reaction(actor, defender, ally, reaction, mode, status_meta, log)
            reacted = True
        extra = move["pre_mult"] * move["final_mult"] * move["rand_mult"] * splinter_mult_all
        if idx == 0:
            extra *= focus_bonus
        extra *= cond_multiplier(move, actor, defender, allies)
        if defender.has("Exposed"):
            extra *= 1.15
        if potency:
            extra *= 1 + POTENCY.get(move["rarity"], 0)
        if loaded:
            extra *= 1 + 0.0625 * 0.5
        if "siphoned_mark" in actor.passives:
            pass
        power = max(0, int(round(move["power"] * (move["power_mult"] or 1))))
        mit = 0
        total = 0
        for h in range(move["hits"]):
            if not defender.alive:
                break
            # firewall flag is per hit; mitigation_for sets it. Recompute only first projectile.
            this_mit = mitigation_for(move, defender) if h == 0 else (
                0.20 if "immutable_ledger" in defender.passives and defender.hits_taken == 0 else 0.0
            )
            if move["override_atk"] and move["atk_stat"] == "MeleeDef":
                atk = actor.eff("mdef")
            elif move["cat"] == "DamagingMelee":
                atk = actor.eff("matk")
            else:
                atk = actor.eff("ratk")
            defn = defender.eff("mdef" if move["cat"] == "DamagingMelee" else "rdef")
            dmg = calc_damage(power, atk, defn, chem, extra, this_mit)
            defender.hp -= dmg
            defender.hits_taken += 1
            total += dmg
            if "immutable_ledger" in defender.passives and defender.hits_taken == 1:
                defender.ap = min(10, defender.ap + 1)
            if defender.hp <= 0:
                defender.hp = 0
                defender.alive = False
                break
        if actor.has("Siphoned") and total > 0 and actor.alive:
            heal = int(total * 0.25)
            actor.hp = min(actor.maxhp, actor.hp + heal)
        if "kindling" in actor.passives and defender.alive and not defender.has("Kindled"):
            defender.statuses.append({"id": "Kindled", "dur": 1, "skip": False, "sev": 1, "owned": []})
    actor.acted = True
    actor.did_attack = True


def end_step(actor, mode):
    if not actor.alive:
        return
    # kindled first
    for s in list(actor.statuses):
        if s["id"] == "Kindled":
            actor.hp -= i_pct(actor.maxhp, 0.06)
            if actor.hp <= 0:
                actor.hp = 0
                actor.alive = False
                return
    for s in list(actor.statuses):
        if not actor.alive:
            return
        if s["id"] == "Rugged":
            if sig_mode(mode):
                pct = 0.12 if s["sev"] >= 2 else 0.06
            else:
                pct = max(1, min(15, s["sev"])) / 16
                s["sev"] = min(15, s["sev"] + 1)
            actor.hp -= i_pct(actor.maxhp, pct)
        elif s["id"] == "FOMO":
            actor.hp -= i_pct(actor.maxhp, 0.0625)
        elif s["id"] == "Drip":
            actor.hp = min(actor.maxhp, actor.hp + round_away(actor.maxhp * 0.06))
        elif s["id"] == "Pumped":
            actor.ap = min(10, actor.ap + 1)
        elif s["id"] == "Drained" and not sig_mode(mode):
            actor.ap = max(0, actor.ap - 1)
        elif s["id"] == "Corroded":
            actor.add_stage("mdef", -1, s)
        if actor.hp <= 0:
            actor.hp = 0
            actor.alive = False
            return
    if "patience_passive" in actor.passives and actor.alive:
        actor.add_stage("mdef", 1)
        if not actor.did_attack:
            actor.hp = min(actor.maxhp, actor.hp + i_pct(actor.maxhp, 0.05))
    # decrement
    kept = []
    for s in actor.statuses:
        if s.get("skip"):
            s["skip"] = False
            kept.append(s)
            continue
        if s["id"] in ENDSTEP or s["id"] not in ("Taxed", "Discount", "Splinter", "Anchored"):
            s["dur"] -= 1
        else:
            s["dur"] -= 1
        if s["dur"] <= 0:
            actor.revert(s)
            if s["id"] == "Taxed":
                actor.surcharge = 0
            if s["id"] == "Discount":
                actor.discount = 0
        else:
            kept.append(s)
    actor.statuses = kept


def regen_cut(actor, mode):
    if not sig_mode(mode):
        return 0
    if actor.has("Drained"):
        return 1
    return 0


def fight(a_spec, b_spec, *, copies, band_stats_a, band_stats_b, moves_by_id, mode, exclude_typeless,
          potency, loaded, cells, adv, name_of, signature, walls, status_meta, allow_bank=True):
    def squad(spec, stats, side):
        mids = spec["usable"]
        mv = [moves_by_id[m] for m in mids if m in moves_by_id and moves_by_id[m]["damaging"]]
        passive = {m for m in spec["passives"]}
        out = []
        for slot in range(copies):
            out.append(Fighter(spec["id"], dict(stats), spec["type"], mv, passive, side, slot))
        return out
    side0 = squad(a_spec, band_stats_a, 0)
    side1 = squad(b_spec, band_stats_b, 1)
    log = Counter()
    buttons = Counter()
    first_ko = None
    for turn in range(1, CAP_TURNS + 1):
        for unit in side0 + side1:
            if not unit.alive:
                continue
            unit.firewall_used = False
            unit.hits_taken = 0
            unit.acted = False
            unit.did_attack = False
            gain = max(0, 2 - regen_cut(unit, mode))
            unit.ap = min(10, unit.ap + gain)
        order = [u for u in side0 + side1 if u.alive]
        order.sort(key=lambda u: (-u.speed(), u.side, u.slot))
        for unit in order:
            if not unit.alive:
                continue
            foes = [u for u in (side1 if unit.side == 0 else side0) if u.alive]
            friends = side0 if unit.side == 0 else side1
            if not foes:
                break
            foes.sort(key=lambda u: (u.hp, u.slot))
            mv = pick_move(unit, foes[0], 2 - regen_cut(unit, mode), potency, allow_bank)
            if mv is None:
                continue
            buttons[mv["id"]] += 1
            do_move(unit, foes, friends, cells, adv, name_of, signature, walls, status_meta,
                    mode, exclude_typeless, potency, loaded, log, mv)
            if first_ko is None and any(not u.alive for u in side0 + side1):
                first_ko = turn
            if not any(u.alive for u in side0) or not any(u.alive for u in side1):
                break
        if not any(u.alive for u in side0) or not any(u.alive for u in side1):
            break
        # end step, faster team first is not required; do side 0 then side 1
        for unit in side0 + side1:
            end_step(unit, mode)
            if first_ko is None and any(not u.alive for u in side0 + side1):
                first_ko = turn
        if not any(u.alive for u in side0) or not any(u.alive for u in side1):
            break
    s0 = any(u.alive for u in side0)
    s1 = any(u.alive for u in side1)
    if s0 and not s1:
        winner = 0
    elif s1 and not s0:
        winner = 1
    else:
        winner = None
    return {
        "winner": winner,
        "ko": first_ko if first_ko is not None else (CAP_TURNS + 1),
        "turns": first_ko if first_ko is not None else CAP_TURNS,
        "log": log,
        "buttons": buttons,
        "draw": winner is None,
    }


def species_specs(world, moves):
    specs = {}
    for sid, sp in world["species"].items():
        if sid in ("ghost", "cofi_lootwak"):
            continue
        pool = world["pools"].get(sid)
        if pool is None:
            continue
        members = chk.pool_members(pool)
        usable = list(dict.fromkeys(members + pool["offtype"]))
        passives = [m for m in usable if m in moves and moves[m]["passive"]]
        damaging = [m for m in usable if m in moves and moves[m]["damaging"]]
        own_typed = [m for m in damaging if moves[m]["type"] == TYPES[sp["primary"]]]
        specs[sid] = {
            "id": sid,
            "name": sp["name"],
            "type": TYPES[sp["primary"]],
            "hp": sp["hp"],
            "starter": sp["starter"],
            "rarity": RARITY[sp["rarity"]],
            "usable": usable,
            "damaging": damaging,
            "own_typed": own_typed,
            "passives": passives,
            "offtype": pool["offtype"],
            "raw": sp,
        }
    return specs


def run_pair_grid(specs, order, stats, **kwargs):
    rows = []
    logs = Counter()
    for a in order:
        for b in order:
            if a == b:
                continue
            res = fight(specs[a], specs[b], copies=kwargs["copies"],
                        band_stats_a=stats[a], band_stats_b=stats[b], **kwargs["fight"])
            rows.append({"a": a, "b": b, "type_a": specs[a]["type"], "type_b": specs[b]["type"], **{k: res[k] for k in ("winner", "ko", "draw")}})
            logs.update(res["log"])
    return rows, logs


def summarize(rows, order, specs):
    # per species win rate as side 0, which is each ordered pair once, so each species
    # plays every other species once as the attacker side. Also compute symmetric?
    # Directed: A vs B is one row. Win rate for a species is wins when it is side 0.
    by_species = {}
    for sid in order:
        mine = [r for r in rows if r["a"] == sid]
        wins = sum(1 for r in mine if r["winner"] == 0)
        kos = [r["ko"] for r in mine]
        by_species[sid] = {
            "win": wins / len(mine) if mine else 0,
            "n": len(mine),
            "median_ko": median(kos),
            "by_turn_2": sum(1 for k in kos if k <= 2) / len(kos) if kos else 0,
            "turn_1": sum(1 for k in kos if k <= 1) / len(kos) if kos else 0,
            "stall": sum(1 for r in mine if r["ko"] >= 8) / len(mine) if mine else 0,
        }
    by_type = {}
    types = sorted({specs[s]["type"] for s in order})
    for t in types:
        members = [s for s in order if specs[s]["type"] == t]
        mine = [r for r in rows if r["type_a"] == t]
        wins = sum(1 for r in mine if r["winner"] == 0)
        kos = [r["ko"] for r in mine]
        by_type[t] = {
            "win": wins / len(mine) if mine else 0,
            "n": len(mine),
            "species": members,
            "median_ko": median(kos),
            "by_turn_2": sum(1 for k in kos if k <= 2) / len(kos) if kos else 0,
            "turn_1": sum(1 for k in kos if k <= 1) / len(kos) if kos else 0,
            "stall": sum(1 for r in mine if r["ko"] >= 8) / len(mine) if mine else 0,
        }
    kos = [r["ko"] for r in rows]
    return {
        "species": by_species,
        "type": by_type,
        "median_ko": median(kos),
        "by_turn_2": sum(1 for k in kos if k <= 2) / len(kos),
        "turn_1": sum(1 for k in kos if k <= 1) / len(kos),
        "draws": sum(1 for r in rows if r["draw"]) / len(rows),
        "n": len(rows),
    }


def median(vals):
    if not vals:
        return None
    s = sorted(vals)
    n = len(s)
    mid = n // 2
    if n % 2:
        return s[mid]
    return (s[mid - 1] + s[mid]) / 2


def pct(x):
    return f"{100 * x:.1f}%"


def num(x):
    if x is None:
        return "n/a"
    if isinstance(x, float) and not x.is_integer():
        return f"{x:.1f}"
    return str(int(x) if isinstance(x, float) else x)


def analytical(status_meta, signature):
    """HP swing of one application on the Cycle-0 median body. Power 46 melee hit is 48."""
    hp, atk, defn = 124, 58, 52
    hit = calc_damage(46, atk, defn, 1.0, 1.0)
    hit_adv = calc_damage(46, atk, defn, 1.2, 1.0)
    shattered_def = trunc_stat(defn, -1)
    hit_shatter = calc_damage(46, atk, shattered_def, 1.2, 1.0)
    chip = min(hp - 1, max(1, int(hp * 0.08)))
    exposed_hit = calc_damage(46, atk, defn, 1.2, 1.15)
    rows = []

    def add(name, live, swing, note):
        rows.append({"name": name, "live": live, "swing": swing, "note": note})

    rugged = sum(i_pct(hp, k / 16) for k in (1, 2, 3))
    add("Rugged", True, rugged, "Three live ticks, 1/16 then 2/16 then 3/16 of 124. The cap 15 is not reached.")
    add("Rugged signature", False, i_pct(hp, 0.06) * 2, "Two 6% ticks. A re-hit steps the second tick to 12%.")
    add("Shattered melee", True, (hit_shatter - hit_adv) + chip, "8% current chip plus the Def −1 on the same hit, versus advantage with no drop.")
    add("Exposed", False, exposed_hit - hit_adv, "The granting hit's extra 15% on top of advantage. Later hits add the same 15% again.")
    add("Kindled", True, i_pct(hp, 0.06), "One 6% tick. Kindling refreshes it once a turn.")
    add("Leaked", True, i_pct(hp, 0.10), "10% of max HP when that side acts. A partner on a leaked side pays it too.")
    add("Drip", True, round_away(hp * 0.06) * 3, "Three live heals. Signature is two.")
    add("Pumped", True, int(hit / 2) * 3, "Three banked AP. Priced at half of the 48-point hit, because the move costs 2.")
    add("Pumped signature", False, int(hit / 2), "One tick. Node gives it to the ally.")
    add("Drained legacy", True, 0, "End-step −1 against an empty AP pool. A 2 AP move that is spent every turn loses nothing.")
    add("Drained signature", False, int(hit / 2), "Next regen is +1 instead of +2, so a 2 AP move waits a turn.")
    add("Taxed", False, int(hit / 2), "Next move costs 3. With 2 AP the cast waits. Signature Gas only.")
    add("Discount", False, int(hit / 2), "Saves 1 AP. Does not grant a second action. Signature Compressed only.")
    add("FOMO", True, calc_damage(46, trunc_stat(atk, 1), defn, 1.2, 1) - hit_adv - sum(i_pct(hp, 0.0625) for _ in range(3)),
        "Melee Atk +1 on the granting hit and the next ones, minus three self ticks of 1/16.")
    add("Slowed", True, 0, "Speed −2. No damage. It changes who moves first next turn.")
    add("Dusted", True, 0, "Speed −3. Damage in the deterministic grid ignores the evasion. The speed is the effect.")
    add("Jammed", True, int(round(hit * (1 - (0.95 * (2 / 3)) / 0.95))), "Not in the win-rate grid. A 95% move at Accuracy −1 connects about two times in three, so about one hit in three is lost.")
    add("Firewall", True, int(round(hit_adv * 0.30)), "First projectile each turn, 30% off, for two turns.")
    add("Splinter legacy single", True, int(round(hit_adv * 0.15)), "+15% on the next single-target hit.")
    add("Splinter legacy spread", True, int(round(hit_adv * (1 - 0.65))), "An already-spread move is cut to 65%. This is a loss, not a buff.")
    add("Cascade Failure", True, int(round(i_pct(hp, 0.25) / 3)), "The 25% pop only on the third stack. One stack is 0.")
    add("Siphoned", True, int(hit_adv * 0.25), "A quarter of one advantage hit, healed.")
    add("Corroded", True, calc_damage(46, atk, trunc_stat(defn, -1), 1.2, 1) - hit_adv, "One round of melee Def −1. The second tick is reverted before the next hit. Ranged defense is untouched.")
    add("BacklashType", True, 0, "Advantage damage only. The status applies nothing.")
    add("Defueled", True, 0, "Removes one harmful chemistry status and leaves owned stages in place.")
    add("Anchored", True, 0, "A spread loses its second target. On a single-target move the sticker is the whole effect.")
    add("Isolated", True, 0, "Blocks ally help. This sim has no ally heal to block.")
    return {"hit": hit, "hit_adv": hit_adv, "rows": rows, "shattered_def": shattered_def, "chip": chip, "hit_shatter": hit_shatter}


def equal_stat_grid(moves, adv, cells, name_of, signature, walls, status_meta, copies=1):
    """Same body, power-46 typed 2 AP melee, both initiative orders averaged by running each direction."""
    stats = {"hp": 124, "matk": 58, "mdef": 52, "ratk": 54, "rdef": 48, "spd": 60}
    standard = {
        "id": "chart_hit", "name": "Chart Hit", "cat": "DamagingMelee", "type": "Node",
        "rarity": "Rare", "target": "SingleEnemy", "contact": "Contact", "power": 46, "ap": 2,
        "acc": 100, "hits": 1, "power_mult": 1, "pre_mult": 1, "final_mult": 1, "rand_mult": 1,
        "override_atk": False, "atk_stat": "", "cond": "", "cond_mult": 0, "cond_bonus": 0,
        "cond_max": None, "line": 0, "damaging": True, "passive": False,
    }
    types = [t for t in TYPES[1:] if t != "Meme"]
    out = {}
    for mode in ("legacy", "signature", "pure"):
        wins = {t: 0 for t in types}
        kos = {t: [] for t in types}
        n = {t: 0 for t in types}
        for a in types:
            for b in types:
                if a == b:
                    continue
                spec_a = {"id": a, "type": a, "usable": ["chart_hit"], "passives": []}
                spec_b = {"id": b, "type": b, "usable": ["chart_hit"], "passives": []}
                mv = dict(standard)
                mv["type"] = a
                moves_local = {"chart_hit": mv}
                # monkeypatch by giving each spec its own move via fight's moves_by_id keyed same id
                # both would share type. Build per-side by swapping type inside fight through spec type
                # attack_type_of uses move type if not None. So the move type must match the attacker.
                # Use two move ids.
                ma = dict(standard)
                ma["id"] = "hit_a"
                ma["type"] = a
                mb = dict(standard)
                mb["id"] = "hit_b"
                mb["type"] = b
                spec_a = {"id": a.lower(), "type": a, "usable": ["hit_a"], "passives": []}
                spec_b = {"id": b.lower(), "type": b, "usable": ["hit_b"], "passives": []}
                res = fight(spec_a, spec_b, copies=copies, band_stats_a=stats, band_stats_b=stats,
                            moves_by_id={"hit_a": ma, "hit_b": mb}, mode=mode, exclude_typeless=False,
                            potency=False, loaded=False, cells=cells, adv=adv, name_of=name_of,
                            signature=signature, walls=walls, status_meta=status_meta)
                n[a] += 1
                kos[a].append(res["ko"])
                if res["winner"] == 0:
                    wins[a] += 1
        out[mode] = {
            t: {"win": wins[t] / n[t], "median_ko": median(kos[t]), "n": n[t]}
            for t in types
        }
    return out


def typed_vs_typeless_damage():
    """Equal stats atk=def=60 so the ratio is 1. Compare expected damage."""
    rows = []
    # filled by caller
    return rows



FOCUS_PAIRS = [
    ("Node", "Forked"),
    ("Block", "Forked"),
    ("Staked", "Forked"),
    ("Shard", "Forked"),
    ("Gas", "Staked"),
    ("Burned", "Staked"),
    ("Mined", "Block"),
    ("Glitched", "Block"),
]

# Opening buttons from the v3 census, used only as a drift check.
V3_BUTTONS = {
    "blockwyrm": "stone_barrage",
    "kitsauto": "refined_striker",
    "cinislug": "baseline_shot",
    "humpacked": "zipped_strikes",
    "keyper": "cipher_shot",
    "forkrook": "chain_fork",
    "gilarime": "frost_shot",
    "balloom": "gas_bump",
    "deghoul": "gas_bump",
    "kreechank": "bug_payoff",
    "kodiax": "ore_strike",
    "minefolk": "deep_reap",
    "validape": "baseline_striker",
    "crackett": "seam_cut",
    "marrowhead": "partition_shot",
    "hopoch": "deep_reap",
    "rattlestake": "baseline_shot",
}


def opening_button(spec, stats, moves_by_id):
    mv = [moves_by_id[m] for m in spec["usable"] if m in moves_by_id and moves_by_id[m]["damaging"]]
    actor = Fighter(spec["id"], dict(stats), spec["type"], mv, set(spec["passives"]), 0, 0)
    actor.ap = 2
    best = None
    best_power = -1
    for move in mv:
        cost = move_cost(actor, move)
        power = move["power"] * move["hits"] * move["power_mult"] * move["rand_mult"]
        if cost <= actor.ap and power > best_power:
            best = move
            best_power = power
    chosen = pick_move(actor, None, 2, False, True)
    return {
        "button": best["id"] if best else None,
        "banks": chosen is None and best is not None,
        "pressed": None if chosen is None else chosen["id"],
    }


def slim(summary):
    return {
        "median_ko": summary["median_ko"],
        "turn_1": summary["turn_1"],
        "by_turn_2": summary["by_turn_2"],
        "stall": summary["stall"],
        "draws": summary["draws"],
        "n": summary["n"],
        "type": {
            t: {
                "win": row["win"],
                "median_ko": row["median_ko"],
                "by_turn_2": row["by_turn_2"],
                "turn_1": row["turn_1"],
                "n": row["n"],
            }
            for t, row in summary["type"].items()
        },
        "species": {
            sid: {
                "win": row["win"],
                "median_ko": row["median_ko"],
                "by_turn_2": row["by_turn_2"],
            }
            for sid, row in summary["species"].items()
        },
    }


def pair_slice(rows, specs):
    out = []
    for a_type, b_type in FOCUS_PAIRS:
        for row in rows:
            if row["type_a"] == a_type and row["type_b"] == b_type:
                out.append({
                    "a": row["a"],
                    "b": row["b"],
                    "type_a": a_type,
                    "type_b": b_type,
                    "winner": row["winner"],
                    "ko": row["ko"],
                    "a_won": row["winner"] == 0,
                })
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    world = chk.load_world()
    claims = chk.run_checks(world)
    tally = claims.tally()
    print(f"check {tally['pass']} PASS / {tally['fail']} FAIL / {tally['checked']}", flush=True)
    if tally["fail"]:
        for row in claims.rows:
            if not row["ok"]:
                print("FAIL", row["id"], row["detail"], flush=True)
        raise SystemExit(1)

    hit = calc_damage(46, 58, 52, 1, 1)
    adv = calc_damage(46, 58, 52, 1.2, 1)
    exposed = calc_damage(46, 58, 52, 1.2, 1.15)
    shatter_def = trunc_stat(52, -1)
    shatter = calc_damage(46, 58, shatter_def, 1.2, 1)
    formula = {"hit": hit, "adv": adv, "exposed": exposed, "shatter_def": shatter_def, "shatter": shatter}
    print("formula", formula, flush=True)
    if formula != {"hit": 48, "adv": 58, "exposed": 66, "shatter_def": 34, "shatter": 88}:
        raise SystemExit("formula drifted from the snapshot engine check used in v3")

    moves, cells, adv_set, name_of = build_indexes(world)
    specs = species_specs(world, moves)
    order = sorted(specs, key=lambda s: (specs[s]["type"], s))
    playable_hp = [specs[s]["hp"] for s in order]
    hp_min, hp_max = min(playable_hp), max(playable_hp)
    bands = {}
    taper_rows = []
    for band in ("mid", "late"):
        bands[band] = {}
        bands[band + "_taper"] = {}
        for sid, spec in specs.items():
            st, _bonus = make_profile(spec["raw"], band, False, hp_min, hp_max)
            bands[band][sid] = st
            st_t, bonus = make_profile(spec["raw"], band, True, hp_min, hp_max)
            bands[band + "_taper"][sid] = st_t
            if band == "mid":
                taper_rows.append({"id": sid, "base": spec["hp"], "bonus_pct": round(bonus, 4), "taper_hp": int(round(spec["hp"] * (1 + bonus / 100.0)))})

    buttons = {}
    drift = []
    for sid in order:
        buttons[sid] = opening_button(specs[sid], bands["mid"][sid], moves)
        expect = V3_BUTTONS.get(sid)
        if expect and buttons[sid]["button"] != expect:
            drift.append({"id": sid, "got": buttons[sid]["button"], "v3": expect})
    print("button drift", drift, flush=True)

    fight_base = dict(
        cells=cells, adv=adv_set, name_of=name_of, signature=world["signature"],
        walls=world["walls"], status_meta=world["status_meta"],
    )

    def grid(band, copies, mode, taper):
        stats = bands[band + ("_taper" if taper else "")]
        rows, logs = run_pair_grid(
            specs, order, stats,
            copies=copies,
            fight=dict(
                moves_by_id=moves, mode=mode, exclude_typeless=False,
                potency=False, loaded=False, allow_bank=True, **fight_base,
            ),
        )
        summary = summarize(rows, order, specs)
        summary["log"] = dict(logs)
        summary["stall"] = sum(1 for r in rows if r["ko"] >= 8) / len(rows) if rows else 0
        return rows, summary

    results = {
        "formula": formula,
        "hp_min": hp_min,
        "hp_max": hp_max,
        "taper": taper_rows,
        "buttons": buttons,
        "button_drift": drift,
        "grids": {},
        "focus": {},
        "check_tally": tally,
    }
    modes = ("legacy", "signature", "pure")
    for mode in modes:
        for band in ("mid", "late"):
            for copies, label in ((1, "1v1"), (2, "2v2")):
                for taper, hp in ((False, "live"), (True, "taper")):
                    key = f"{mode}|{band}|{label}|{hp}"
                    print("grid", key, flush=True)
                    rows, summary = grid(band, copies, mode, taper)
                    results["grids"][key] = slim(summary)
                    if label == "1v1":
                        results["focus"][key] = pair_slice(rows, specs)
                    # Keep reaction counts for the live mid 1v1 only.
                    if band == "mid" and label == "1v1" and not taper:
                        results["grids"][key]["log"] = summary["log"]

    print("equal-stat", flush=True)
    chart = equal_stat_grid(moves, adv_set, cells, name_of, world["signature"], world["walls"], world["status_meta"], copies=1)
    chart2 = equal_stat_grid(moves, adv_set, cells, name_of, world["signature"], world["walls"], world["status_meta"], copies=2)
    results["equal_1v1"] = chart
    results["equal_2v2"] = chart2

    path = os.path.join(OUT, "sim_results.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(results, fh)
    # Headline numbers
    for mode in modes:
        g = results["grids"][f"{mode}|mid|1v1|live"]
        print(mode, "mid1v1", "median", g["median_ko"], "t1", round(100*g["turn_1"], 1), "t2", round(100*g["by_turn_2"], 1),
              "Block", round(100*g["type"]["Block"]["win"], 1),
              "Forked", round(100*g["type"]["Forked"]["win"], 1),
              "Staked", round(100*g["type"]["Staked"]["win"], 1),
              flush=True)
    print("wrote", path, flush=True)


if __name__ == "__main__":
    main()
