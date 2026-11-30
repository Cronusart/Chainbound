#!/usr/bin/env python3
"""Bounded type-vs-type fights on the snapshot rules.

Imports type_chemistry_v3_check.py for data. Writes the analysis markdown
from computed results. Does not edit the repo.
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
from collections import Counter, defaultdict

ART = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("CB_OUT", "/tmp/cb_analysis/out")
DOC = os.path.join(ART, "TYPE_MATCHUPS_AND_CHEMISTRY_V3_ANALYSIS.md")

spec = importlib.util.spec_from_file_location("tc_check", os.path.join(ART, "type_chemistry_v3_check.py"))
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
    # signature: only if the asset cell exists (advantage graph unchanged)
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
    if status == "Shattered" and mode == "signature":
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
        if mode == "signature" and target.has("Shattered"):
            for s in target.statuses:
                if s["id"] == "Shattered":
                    s["dur"] = max(1, dur)
                    s["skip"] = True
            return
        # same-hit def drop
        target.add_stage("mdef", -1, inst)
        if mode == "signature" or dur == 1:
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
            if mode == "signature":
                existing["sev"] = min(2, existing["sev"] + 1)
                existing["dur"] = dur or 2
            else:
                existing["dur"] = max(existing["dur"], dur or 3)
            return
        target.statuses.append({"id": "Rugged", "dur": dur or (2 if mode == "signature" else 3), "skip": False, "sev": 1, "owned": []})
        return
    if existing and status not in ("Shattered",):
        existing["dur"] = dur or existing["dur"]
        return
    inst = {"id": status, "dur": dur if dur else 1, "skip": False, "sev": 1, "owned": []}
    if status == "Exposed":
        inst["skip"] = True
    elif status == "Slowed":
        target.add_stage("spd", -2 if mode == "legacy" else -2, inst)
        if mode == "signature":
            inst["dur"] = 1
            inst["skip"] = True
    elif status == "Dusted":
        target.add_stage("spd", -3, inst)
        target.add_stage("acc", 0, inst)  # evasion is not a damage stage in this deterministic grid
        inst["owned"].append(("spd", 0))  # speed already recorded
    elif status == "Jammed":
        target.add_stage("acc", -1, inst)
        if mode == "signature":
            inst["dur"] = 1
            inst["skip"] = True
    elif status == "FOMO":
        target.add_stage("matk", 1, inst)
    elif status == "Corroded":
        pass
    elif status in ("Splinter", "Anchored"):
        inst["skip"] = True
        inst["dur"] = 1
    elif status == "Pumped" and mode == "signature":
        inst["dur"] = 1
    elif status == "Drained" and mode == "signature":
        inst["dur"] = 1
        inst["skip"] = True
    elif status == "Drip" and mode == "signature":
        inst["dur"] = 2
    elif status == "Isolated" and mode == "signature":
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
        if mode == "signature" and spread:
            focus_bonus = 1.15
        elif mode != "signature" and spread:
            splinter_mult_all = 0.65
        elif mode != "signature" and not spread:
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
            if mode == "signature":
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
        elif s["id"] == "Drained" and mode != "signature":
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
    if mode != "signature":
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


def equal_stat_grid(moves, adv, cells, name_of, signature, walls, status_meta):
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
    for mode in ("legacy", "signature"):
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
                res = fight(spec_a, spec_b, copies=1, band_stats_a=stats, band_stats_b=stats,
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


def main():
    os.makedirs(OUT, exist_ok=True)
    world = chk.load_world()
    claims = chk.run_checks(world)
    tally = claims.tally()
    moves, cells, adv, name_of = build_indexes(world)
    specs = species_specs(world, moves)
    order = sorted(specs, key=lambda s: (specs[s]["type"], s))
    playable_hp = [specs[s]["hp"] for s in order]
    hp_min, hp_max = min(playable_hp), max(playable_hp)
    # formula check
    formula_hit = calc_damage(46, 58, 52, 1, 1)
    formula_adv = calc_damage(46, 58, 52, 1.2, 1)
    formula_exposed = calc_damage(46, 58, 52, 1.2, 1.15)
    shatter_def = trunc_stat(52, -1)
    formula_shatter = calc_damage(46, 58, shatter_def, 1.2, 1)

    bands = {}
    for band in ("mid", "late"):
        bands[band] = {}
        bands[band + "_taper"] = {}
        for sid, spec in specs.items():
            st, _ = make_profile(spec["raw"], band, False, hp_min, hp_max)
            bands[band][sid] = st
            st_t, bonus = make_profile(spec["raw"], band, True, hp_min, hp_max)
            bands[band + "_taper"][sid] = st_t
            spec["taper_bonus"] = bonus
            spec["taper_hp"] = int(round(spec["hp"] * (1 + bonus / 100.0)))

    fight_kwargs_base = dict(
        cells=cells, adv=adv, name_of=name_of, signature=world["signature"],
        walls=world["walls"], status_meta=world["status_meta"],
    )

    def grid(band, copies, mode, potency, loaded, taper, exclude_typeless=False, move_override=None, allow_bank=True):
        use = specs
        if move_override:
            use = {k: dict(v) for k, v in specs.items()}
            for sid, repl in move_override.items():
                usable = [repl["id"] if m == repl["replace"] else m for m in use[sid]["usable"]]
                use[sid]["usable"] = usable
                moves[repl["id"]] = repl["move"]
        stats = bands[band + ("_taper" if taper else "")]
        rows, logs = run_pair_grid(
            use, order, stats,
            copies=copies,
            fight=dict(
                moves_by_id=moves, mode=mode, exclude_typeless=exclude_typeless,
                potency=potency, loaded=loaded, allow_bank=allow_bank, **fight_kwargs_base,
            ),
        )
        summary = summarize(rows, order, use)
        summary["log"] = dict(logs)
        return summary

    print("running grids", flush=True)
    G = {}
    G["leg_mid_1"] = grid("mid", 1, "legacy", False, False, False)
    print(" mid 1v1", G["leg_mid_1"]["median_ko"], flush=True)
    G["leg_mid_2"] = grid("mid", 2, "legacy", False, False, False)
    G["leg_late_1"] = grid("late", 1, "legacy", False, False, False)
    G["leg_late_2"] = grid("late", 2, "legacy", False, False, False)
    G["leg_mid_1_mod"] = grid("mid", 1, "legacy", True, False, False)
    G["leg_mid_2_mod"] = grid("mid", 2, "legacy", True, False, False)
    G["leg_late_1_mod"] = grid("late", 1, "legacy", True, False, False)
    G["leg_late_2_mod"] = grid("late", 2, "legacy", True, False, False)
    G["leg_mid_1_tap"] = grid("mid", 1, "legacy", False, False, True)
    G["leg_mid_2_tap"] = grid("mid", 2, "legacy", False, False, True)
    G["leg_late_1_tap"] = grid("late", 1, "legacy", False, False, True)
    G["leg_late_2_tap"] = grid("late", 2, "legacy", False, False, True)
    G["sig_mid_1"] = grid("mid", 1, "signature", False, False, False)
    G["sig_mid_2"] = grid("mid", 2, "signature", False, False, False)
    G["sig_late_1"] = grid("late", 1, "signature", False, False, False)
    G["sig_late_2"] = grid("late", 2, "signature", False, False, False)
    G["off_mid_1"] = grid("mid", 1, "legacy", False, False, False, exclude_typeless=True)
    G["nobank"] = grid("mid", 1, "legacy", False, False, False, allow_bank=False)
    print("exclusion", flush=True)

    # multiplier-only is approximated by a mode that still uses legacy relation but we need a flag.
    # Reuse legacy and strip reactions by passing empty cells? That would also zero the relation.
    # Run a dedicated flag via mode "mult" handled as legacy with a wrapper. Easiest: temporarily
    # monkeypatch apply by using mode legacy and empty signature reactions... 
    # I'll rerun with a cells copy that keeps advantage for relation but reaction_for returns retired.
    saved_cells = dict(cells)
    # relation uses adv set, not cell body. If I mark every cell Backlash, reaction applies nothing
    # while relation stays. Do that by swapping name lookup? reaction_for legacy reads status id.
    backlash_id = world["status_by_name"]["BacklashType"]
    stripped = {k: dict(v, status=backlash_id) for k, v in cells.items()}
    fight_kwargs_base_stripped = dict(fight_kwargs_base, cells=stripped)
    rows, logs = run_pair_grid(
        specs, order, bands["mid"], copies=1,
        fight=dict(moves_by_id=moves, mode="legacy", exclude_typeless=False, potency=False, loaded=False,
                   **fight_kwargs_base_stripped),
    )
    G["mult_mid_1"] = summarize(rows, order, specs)
    rows, logs = run_pair_grid(
        specs, order, bands["mid"], copies=2,
        fight=dict(moves_by_id=moves, mode="legacy", exclude_typeless=False, potency=False, loaded=False,
                   **fight_kwargs_base_stripped),
    )
    G["mult_mid_2"] = summarize(rows, order, specs)
    print("mult only", flush=True)

    chart = equal_stat_grid(moves, adv, cells, name_of, world["signature"], world["walls"], world["status_meta"])
    chem_value = analytical(world["status_meta"], world["signature"])

    # proposals: built moves at typed common 2 AP single median power
    build_power = int(world["ladder"]["typed_common_single_median"])

    def built(mid, type_name, replace):
        mv = {
            "id": mid, "name": mid, "cat": "DamagingMelee", "type": type_name, "rarity": "Common",
            "target": "SingleEnemy", "contact": "Contact", "power": build_power, "ap": 2, "acc": 95,
            "hits": 1, "power_mult": 1, "pre_mult": 1, "final_mult": 1, "rand_mult": 1,
            "override_atk": False, "atk_stat": "", "cond": "", "cond_mult": 0, "cond_bonus": 0,
            "cond_max": None, "line": 0, "damaging": True, "passive": False,
        }
        return {"id": mid, "replace": replace, "move": mv}

    # cinislug's typed button should be ranged to match the body. Use DamagingRanged.
    ember = built("ember_tap", "Burned", "baseline_shot")
    ember["move"]["cat"] = "DamagingRanged"
    ember["move"]["contact"] = "Projectile"
    stake = built("stake_line", "Staked", "baseline_shot")
    # Rattlestake's ranged attack is the high stat. A melee common would lose to Pulse Shot.
    stake["move"]["cat"] = "DamagingRanged"
    stake["move"]["contact"] = "Projectile"
    node = built("node_tap", "Node", "baseline_striker")
    glitch = built("glitch_tap", "Glitched", "baseline_striker")

    def one_species_grid(override):
        # No bank: the new common is the turn-1 press. The main census still banks for a 1.5× heavy.
        return grid("mid", 1, "legacy", False, False, False, move_override=override, allow_bank=False)

    print("proposals", flush=True)
    G["ember"] = one_species_grid({"cinislug": ember})
    G["stake"] = one_species_grid({"rattlestake": stake})
    G["node"] = one_species_grid({"validape": node})
    G["glitch"] = one_species_grid({"kreechank": glitch})

    # cinder to 2 AP sensitivity: mutate the shared move, restore after
    old_ap = moves["cinder_burst"]["ap"]
    moves["cinder_burst"]["ap"] = 2
    G["cinder2"] = grid("mid", 1, "legacy", False, False, False, allow_bank=False)
    moves["cinder_burst"]["ap"] = old_ap

    # spread exemption: legacy splinter mult skipped. Approximate by signature focus on forkrook only
    # is a different chart. Measure forkrook under signature vs legacy instead, already in G.

    # typed vs typeless equal-stat damage, ratio 1, power as expected hits
    ladder_dmg = []
    for rarity in RARITY:
        typed_powers = []
        less_powers = []
        for mv in moves.values():
            if not mv["damaging"] or mv["id"].startswith("ember_tap") or mv["id"] in ("stake_line", "node_tap", "glitch_tap"):
                continue
            if mv["rarity"] != rarity:
                continue
            dmg = calc_damage(mv["power"], 60, 60, 1, mv["pre_mult"] * mv["final_mult"] * mv["rand_mult"]) * mv["hits"]
            (typed_powers if mv["type"] != "None" else less_powers).append(dmg)
        ladder_dmg.append({
            "rarity": rarity,
            "typed_median": median(typed_powers),
            "typeless_median": median(less_powers),
            "typed_n": len(typed_powers),
            "typeless_n": len(less_powers),
        })

    # rare typeless vs typed common, same AP, equal stats
    rare_rows = []
    for mv in moves.values():
        if not mv["damaging"] or mv["type"] != "None" or mv["rarity"] != "Rare":
            continue
        dmg = calc_damage(mv["power"], 60, 60, 1, 1) * mv["hits"]
        peers = []
        for t in moves.values():
            if not t["damaging"] or t["type"] == "None" or t["rarity"] != "Common" or t["ap"] != mv["ap"]:
                continue
            if t["target"] != mv["target"]:
                continue
            peers.append(calc_damage(t["power"], 60, 60, 1, 1) * t["hits"])
        rare_rows.append({
            "id": mv["id"], "ap": mv["ap"], "power": mv["power"], "hits": mv["hits"],
            "acc": mv["acc"], "dmg": dmg, "typed_common_median": median(peers), "line": mv["line"],
            "in_pool": any(mv["id"] in specs[s]["usable"] for s in specs),
        })

    # producer audit from identity
    producers = world["identity"]["producers"]
    single_typed = []
    inherit_only = []
    for key, info in producers.items():
        if len(info["typed_moves"]) == 1:
            single_typed.append({"cell": key, "move": info["typed_moves"][0], "also_inherit": info["typeless_inherited_moves"]})
        if not info["typed_moves"] and info["typeless_inherited_moves"]:
            inherit_only.append(key)

    # species buttons: modal from the mid 1v1 legacy log is aggregated, not per species.
    # Recompute a cheap modal by asking pick_move on turn 1 against a neutral foe of median stats.
    buttons = {}
    med_stats = bands["mid"][order[len(order)//2]]
    for sid in order:
        unit = Fighter(sid, bands["mid"][sid], specs[sid]["type"],
                       [moves[m] for m in specs[sid]["usable"] if moves[m]["damaging"]],
                       set(specs[sid]["passives"]), 0, 0)
        foe = Fighter("foe", med_stats, "Node", [], set(), 1, 0)
        unit.ap = 2
        pressed = pick_move(unit, foe, 2, False, allow_bank=False)
        banked = pick_move(unit, foe, 2, False, allow_bank=True)
        buttons[sid] = None if pressed is None else pressed["id"]
        buttons[sid + "_banks"] = pressed is not None and banked is None

    # per-type coverage from own typed moves
    coverage = {}
    for sid in order:
        typed_moves = [moves[m] for m in specs[sid]["own_typed"]]
        all_moves = [moves[m] for m in specs[sid]["damaging"]]
        def cover(mlist):
            adv_n = neu = res = 0
            for t in TYPES[1:]:
                best = None
                for mv in mlist:
                    at = attack_type_of(specs[sid]["type"], mv, False)
                    rel = relate(adv, at, t)
                    if best is None or rel > best:
                        best = rel
                if best is None:
                    best = 0
                if best > 0:
                    adv_n += 1
                elif best < 0:
                    res += 1
                else:
                    neu += 1
            return adv_n, neu, res
        own = cover(typed_moves) if typed_moves else (0, 14, 0)
        union = cover(all_moves)
        coverage[sid] = {"own": own, "union": union, "button": buttons[sid],
                         "button_type": moves[buttons[sid]]["type"] if buttons[sid] else None,
                         "button_ap": moves[buttons[sid]]["ap"] if buttons[sid] else None,
                         "banks": buttons.get(sid + "_banks", False)}

    results = {
        "tally": tally,
        "formula": {"hit": formula_hit, "adv": formula_adv, "exposed": formula_exposed,
                    "shatter_def": shatter_def, "shatter": formula_shatter},
        "grids": {k: {kk: vv for kk, vv in g.items() if kk != "log"} | {"log": g.get("log", {})} for k, g in G.items()},
        "chart": chart,
        "chem_value": chem_value,
        "ladder_dmg": ladder_dmg,
        "rare_rows": rare_rows,
        "single_typed": single_typed,
        "inherit_only": inherit_only,
        "buttons": buttons,
        "coverage": {k: {"own": v["own"], "union": v["union"], "button": v["button"],
                         "button_type": v["button_type"], "button_ap": v["button_ap"],
                         "banks": buttons.get(k + "_banks", False)} for k, v in coverage.items()},
        "build_power": build_power,
        "hp_min": hp_min,
        "hp_max": hp_max,
    }
    # logs are counters inside grids already copied
    with open(os.path.join(OUT, "type_chemistry_v3_sim.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, default=str)
    write_doc(world, claims, results, specs, order, coverage)
    print("wrote", DOC)
    print("formula", results["formula"])
    print("mid1", G["leg_mid_1"]["median_ko"], pct(G["leg_mid_1"]["by_turn_2"]))
    print("mid2", G["leg_mid_2"]["median_ko"], pct(G["leg_mid_2"]["by_turn_2"]))


def write_doc(world, claims, results, specs, order, coverage):
    G = results["grids"]
    tally = results["tally"]
    claim_index = {c["id"]: c for c in claims.rows}
    chart_rows = world["chart"]
    sig = world["signature"]
    counts = world["status_counts"]

    def C(cid):
        row = claim_index[cid]
        mark = "PASS" if row["ok"] else "FAIL"
        return f"[{cid} {mark}]"

    lines = []
    w = lines.append
    w("# Type matchups and chemistry — v3")
    w("")
    w("**PROPOSAL.** Re-measure of the type chart and chemistry after the Effects v2 streamline, the rarity v2 pools, and the HP, burst, and status rounds. Nothing here is a decision. No repo file was edited.")
    w("")
    w("Source of truth: the snapshot `chainbound_combat_snapshot_slim_20261031_1223` (local tree, 2026-10-31 ~12:23 CDT). The repo checkout was not used. `type_chemistry_v3_check.py` re-verifies every current-code claim. `type_chemistry_v3_sim.py` wrote every fight number.")
    w("")
    w(f"Check tally: **{tally['pass']} PASS / {tally['fail']} FAIL / {tally['checked']} checked.**")
    w("")
    w("## (a) Headline")
    w("")
    mid = G["leg_mid_1"]
    mid2 = G["leg_mid_2"]
    late = G["leg_late_1"]
    late2 = G["leg_late_2"]
    sig1 = G["sig_mid_1"]
    sig2 = G["sig_mid_2"]
    tap = G["leg_mid_1_tap"]
    mod = G["leg_mid_1_mod"]
    w("The live match is still the 57-cell v1 chart. Signature chemistry is in the code and off. STAB is off. Typeless moves still borrow the attacker's type, so they still take advantage, resist, and the reaction. Meme still has no cells and no playable body. Bot's signature is Drained, but the live Bot row is not all Drained, and a live Drained tick does nothing to a fighter who spent their 2 AP.")
    w("")
    w(f"On real species, one action per turn, roll {ROLL}, no crit: legacy mid 1v1 median first KO is turn {num(mid['median_ko'])}, with {pct(mid['by_turn_2'])} of pairs done by turn 2 and {pct(mid['turn_1'])} on turn 1 ({mid['n']} pairs). Mid 2v2, both copies focusing the lower HP foe, median {num(mid2['median_ko'])}, by turn 2 {pct(mid2['by_turn_2'])}, turn 1 {pct(mid2['turn_1'])}. Late 1v1 median {num(late['median_ko'])}. Late 2v2 median {num(late2['median_ko'])}. A potency inscription on the button moves mid 1v1 to median {num(mod['median_ko'])}, by turn 2 {pct(mod['by_turn_2'])}.")
    w("")
    w(f"The chart directions did not move since the 2026-10-20 v2 note. What changed is the kit around them: Forkrook's pool is spreads under legacy Splinter (a 0.65 cut on a move that already hits both foes), Cinislug's only typed hit is still 3 AP, and Rattlestake, Validape, and Kreechank still open on a typeless common because the typed common does not exist. Signature, if the flag were on today, moves mid 1v1 to median {num(sig1['median_ko'])} and mid 2v2 to median {num(sig2['median_ko'])}.")
    w("")
    # top 3 problems from data
    type_wins = sorted(mid["type"].items(), key=lambda kv: -kv[1]["win"])
    top = type_wins[0]
    botm = type_wins[-1]
    w(f"Three problems, in order. First, typeless inheritance is still live, so the rule \"typed beats typeless\" is not what a Pulse Shot does. Second, three types have no common damaging move (Node, Glitched, Staked) and Burned has no 2 AP common, so the chart's best row is not what turn 1 presses. Third, live Drained is not AP denial against a 2 AP spender, and live Splinter cuts Forkrook's own spreads; Bot's identity and Forked's identity are both in the reactions, not in the damage factors.")
    w("")
    w(f"The widest live type in this sim is {top[0]} at {pct(top[1]['win'])} mid 1v1. The narrowest is {botm[0]} at {pct(botm[1]['win'])}. Those two are kits. On an equal body with the same power-46 hit, the chart's win rates sit in a narrow band, and that band is in section (d).")
    w("")
    w("## (b) The chart that ships")
    w("")
    w(f"Fourteen types. Advantage is a cell in `TypeChemistryMatrix.asset` and deals ×1.2. The reverse of a cell, with no cell of its own, is a resist and deals ×0.8. Anything else, including Meme and a typeless move once inheritance is off, is ×1.0. Dual types would collapse to one of those three; every species secondary type is 0. {C('C-MATRIX-N')} {C('C-CFG-ADV')} {C('C-CFG-DIS')} {C('C-MONO')} {C('C-NO-MUTUAL')} {C('C-NO-SELF')} {C('C-MEME-CELLS')}")
    w("")
    w(f"Default chemistry mode is Legacy. The saved config does not store `chemistryOutputMode` or `enableChainMarks`, and the field initializers are Legacy and false. Legacy reads the asset's status, recipient, and the catalog duration. Signature keeps the same advantage arrows and replaces the status from `SignatureChemistryRules`, with three exceptions: any advantage into Forked is Anchored, Gas or Burned into Staked is Isolated, Mined into Block is Shattered, and Glitched into Block is Cascade Failure. {C('C-CFG-MODE-ABSENT')} {C('C-CFG-MODE-DEFAULT')} {C('C-CFG-MARKS-ABSENT')} {C('C-CFG-MARKS-DEFAULT')} {C('C-SIG-N')} {C('C-SIG-FORKED-ANCHOR')} {C('C-SIG-WALLS')} {C('C-ASSET-MATCHES-V1')}")
    w("")
    w(f"STAB is off. The authored multiplier is 1.2. `ResolveStabMultiplier` returns 1 when the resolved attack type is None, but `ResolveAttackType` returns the attacker's primary type when the move type is None, so a typeless move would get STAB if the flag were turned on. {C('C-CFG-STAB')} {C('C-CFG-STAB-MULT')} {C('C-INHERIT')} {C('C-STAB-NO-TYPELESS-GUARD')}")
    w("")
    w(f"Chemistry runs on the hit, before damage. One action per active. Passives in the pool that this sim actually runs are Kindling, Patience, Immutable Ledger, and Streamlined Flow. Walls are not clicked. {C('C-CHEM-BEFORE-DMG')} {C('C-ONE-ACTION')} {C('C-RESOLVE-ATTACK-TYPE')}")
    w("")
    w("Net is offensive advantages minus defensive weaknesses. Off average is the mean multiplier into all 14 types, self included. The v2 nets are unchanged. " + C("C-V2-NETS") + " " + C("C-PROFILE-BEATS"))
    w("")
    w("| Type | Beats | Weak to | Net | Off avg | Taken avg | Usual legacy cell | Signature output |")
    w("| --- | --- | --- | ---: | ---: | ---: | --- | --- |")
    # legacy output = modal status for that attacker
    from collections import Counter as _C
    leg_modal = {}
    for c in world["cells"]:
        leg_modal.setdefault(TYPES[c["atk"]], []).append(world["status_by_id"].get(c["status"], "?"))
    for row in chart_rows:
        t = row["type"]
        if t == "Meme":
            w(f"| Meme | none | none | — | 1 | 1 | none | none |")
            continue
        modal = _C(leg_modal.get(t, [])).most_common(1)
        modal_s = modal[0][0] if modal else "—"
        sig_s = sig.get(t, {}).get("status", "—")
        beats = ", ".join(row["beats"]) if row["beats"] else "none"
        weak = ", ".join(row["weak"]) if row["weak"] else "none"
        w(f"| {t} | {beats} | {weak} | {row['net']} | {row['off_avg']:.3f} | {row['taken_avg']:.3f} | {modal_s} | {sig_s} |")
    w("")
    w("Cell counts, legacy asset, sum 57. " + C("C-STATUS-SUM"))
    w("")
    w("| Output | Cells |")
    w("| --- | ---: |")
    for name, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        w(f"| {name} | {n} |")
    w("")
    w("### What the v2 note still gets right")
    w("")
    w(f"The 57-cell asset still matches `COMBAT_Interaction_Matrix_v1.csv` and the v1 direction grid. No mutuals, no self cells, no Meme cells, factors 1.2 and 0.8, STAB off, every species mono-type, Rugged cap still 15, Cinder Burst still 3 AP, Pulse Shot still typeless power 26, and there is still no Staked, Node, or Glitched common damaging move and no Burned common at 2 AP. {C('C-ASSET-MATCHES-V1')} {C('C-ASSET-MATCHES-V1-DIR')} {C('C-CINDER-AP')} {C('C-PULSE')} {C('C-NO-STAKED-COMMON')} {C('C-NO-NODE-COMMON')} {C('C-NO-GLITCHED-COMMON')} {C('C-NO-BURNED-COMMON-2')} {C('C-CONST-RUGGED')} {C('C-RATTLE-NO-TYPED')}")
    w("")
    w("### What is stale in that note")
    w("")
    w(f"Signature mode, Taxed, Discount, Exposed, the regen-cut Drained, Focus, and the chain-mark flag did not exist as code on 2026-10-20. They exist now and they do not ship: the asset is Legacy and the marks flag is off. {C('C-SIG-BOT-DRAINED')} {C('C-TAXED-DEF')} {C('C-DISCOUNT-DEF')} {C('C-EXPOSED-DEF')} {C('C-CHAIN-MARKS-GATE')} Forkrook's pool is the spread pool (`fork_split`, `chain_arc`, `split_volley`, `fork_spray`, `chain_fork`), so the live Splinter body cuts those spreads. {C('C-SPLINTER-65')} {C('C-FOCUS-SIG')} Shattered's CSV row is still Instant / 0 while the resolver writes a 2-turn Def drop. {C('C-SHATTER-CSV-INSTANT')} {C('C-SHATTER-LEGACY-2')} Defueled still does not revert owned stages. {C('C-DEFUELED-HOLE')} Learn-pool weights are the 1000-scale curve, not the old fractions. {C('C-LEARN-WEIGHTS')} The wild pools in this snapshot satisfy the band as it is written on `SpeciesMovePools.csv`: the non-signature move may sit at the body tier, the signature only has to be the unique top, Ghost and Cofi are outside the rule. {C('C-POOL-BAND')} {C('C-GHOST-NO-POOL')} {C('C-COFI-BOSS')} {C('C-PLAYABLE-17')}")
    w("")
    w("Backlash cells still count as advantage and apply nothing. " + C("C-BACKLASH-RETIRED") + " " + C("C-BACKLASH-EXCEPTION"))
    w("")
    w("## (c) Per-type identity")
    w("")
    w("Coverage is advantages / neutral / resisted against the 14 types when this species attacks. Own-type uses damaging moves whose type is the species type. Union includes typeless moves, which inherit today, and off-type moves the species may equip. The button is the best damaging move they can afford with 2 AP. If the census banks for a heavier move instead, the row says so.")
    w("")
    w("| Species | Type | HP | Button | Button type | AP | Own coverage | Union coverage |")
    w("| --- | --- | ---: | --- | --- | ---: | --- | --- |")
    for sid in order:
        sp = specs[sid]
        cov = coverage[sid]
        own = "/".join(str(x) for x in cov["own"])
        union = "/".join(str(x) for x in cov["union"])
        button = f"`{cov['button']}`" + (" (census banks)" if cov["banks"] else "")
        w(f"| {sid} | {sp['type']} | {sp['hp']} | {button} | {cov['button_type']} | {cov['button_ap']} | {own} | {union} |")
    w("")
    off_buttons = [
        f"{sid} `{coverage[sid]['button']}` ({coverage[sid]['button_type']})"
        for sid in order
        if coverage[sid]["button_type"] not in (None, specs[sid]["type"])
    ]
    typeless_buttons = [sid for sid in order if coverage[sid]["button_type"] == "None"]
    w("Buttons that are not the species type: " + (", ".join(off_buttons) if off_buttons else "none") + ". Typeless 2 AP buttons: " + ", ".join(typeless_buttons) + ". Rattlestake's own-type coverage is 0/14/0. Hopoch can press Staked moves, and its 2 AP button is still the off-type Mined hit.")
    w("")
    w(f"Meme's only species is Ghost, HP 0, and it is not in the learn-pool file. {C('C-GHOST-MEME')} {C('C-MEME-NO-PLAYABLE')} No Meme cell exists, so Meme has no chemistry. That matches the rule.")
    w("")
    bot_cells = _C(world["status_by_id"].get(c["status"], "?") for c in world["cells"] if TYPES[c["atk"]] == "Bot")
    bot_mix = ", ".join(f"{name} {n}" for name, n in bot_cells.most_common())
    w(f"Bot is Kitsauto. {C('C-BOT-SPECIES')} The signature output is Drained, which is the AP-denial shape once the flag is on. The live row is not only Drained: {bot_mix}. {C('C-BOT-LEGACY-MIX')} {C('C-BOT-HAS-DRAINED')} Live Drained drains 1 AP at the end step for 3 turns. {C('C-DRAINED-CATALOG')} A fighter who spends 2 AP every turn is at 0 when that tick runs, so the drain misses. The sim prices that swing at 0 HP. Signature's regen cut is the denial that actually skips a 2 AP cast. Bot is the AP-denial type in the signature rules and not, today, in the fight.")
    w("")
    ident = world["identity"]["move_counts"]
    w("Damaging moves in the catalog, by type and rarity. This is the shelf, not the pool.")
    w("")
    w("| Type | " + " | ".join(RARITY) + " |")
    w("| --- | " + " | ".join(["---:" for _ in RARITY]) + " |")
    for t in TYPES[1:]:
        buckets = ident[t]
        nums = " | ".join(str(buckets[r]["damaging"]) for r in RARITY)
        w(f"| {t} | {nums} |")
    w("")
    w("Node, Glitched, Staked, and Shard show 0 in the Common column. Shard already has Rare 2 AP hits in the pools (`seam_cut`, `partition_shot`), so it is not the hole. Burned's common is not 2 AP. The empty commons the proposals build are Node, Glitched, and Staked, plus a Burned 2 AP common. Meme's commons have no species to learn them.")
    w("")
    w("## (d) Matchup simulation")
    w("")
    w("Assumptions, taken from `ProgressionConfig_Default.asset` and the species assets. Stars do not scale stats. " + C("C-STARS-NO-SCALE") + " " + C("C-PROG-SUM"))
    w("")
    w("| Band | Cycle | IVs | Picks |")
    w("| --- | ---: | --- | --- |")
    w("| Mid | 2 | 0 | none |")
    w("| Late | 5 | +5 on every stat | 2 MaxHP, 2 on the higher attack, 1 on that defense |")
    w("")
    w(f"Cycle HP is 5% of base per point of Cycle or pick. Other stats are +1 flat. {C('C-CYCLE-HP')} {C('C-CYCLE-STAT')} {C('C-CONST-REBIRTH')} Damage is `floor((power × Atk/Def × {ROLL} + 1) × chemistry × riders)`, then mitigation, then the 10% floor on `power × Atk/Def` before chemistry. The level term in the damage comment is not what runs. {C('C-CFG-FACTOR')} {C('C-CFG-FLOOR')} {C('C-CFG-ROLL')} Crit is 6.25% × 1.5 and is off except where a row says loaded. {C('C-CRIT-CHANCE')} {C('C-CFG-CRIT')} AP starts at 0 and gains 2 at the start of the turn, cap 10. One action. A 3 AP move lands on turn 2. A 4 AP move lands on turn 2 as well if nothing else was spent, because turn 1 banks 2 and turn 2 adds 2. Time to kill is the turn the first fighter reaches 0 HP. The win rate is who clears the other side. In 1v1 those are the same turn. In 2v2 a side can land the first KO and still lose. {C('C-CFG-AP')} {C('C-ONE-ACTION')}")
    w("")
    w(f"The taper, bosses excluded, is `36 − 8 × (HP − {results['hp_min']}) / ({results['hp_max']} − {results['hp_min']})` percent on base HP, then rounded. Ghost is not in it. Cofi is not in it. Starters are. {C('C-COFI-BOSS')}")
    w("")
    w(f"Formula check on the median body the other rounds used (HP 124, melee 58/52): power 46 bare deals {results['formula']['hit']}. Advantage deals {results['formula']['adv']}. Advantage plus Exposed 1.15 deals {results['formula']['exposed']}. Shattered's Def −1 makes defense {results['formula']['shatter_def']}, and that advantage hit deals {results['formula']['shatter']}.")
    w("")
    w("Potency, the modifier column, is the midpoint of the inscription band for the move's rarity (Overclock 6.5% through Critical Mass 25%; Mythic uses 30%). The grid always hits. Jammed's miss rate is in the chemistry table, not in these win rates. Speed ties break to side 0, then slot. Each ordered pair is one fight, so a tie gives each species the first move once across the two directions. The census banks a turn when a move it can afford next turn has at least 1.5× the power of the chip it could press now.")
    w("")
    w("| Chart | Band | Format | Load | HP | Median KO | Turn 1 | By turn 2 | Stall ≥ 8 | Draws |")
    w("| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |")

    def grow(key, chart, band, fmt, load, hp):
        g = G[key]
        w(f"| {chart} | {band} | {fmt} | {load} | {hp} | {num(g['median_ko'])} | {pct(g['turn_1'])} | {pct(g['by_turn_2'])} | {pct(sum(v['stall'] * v['n'] for v in g['species'].values()) / g['n'])} | {pct(g['draws'])} |")

    grow("leg_mid_1", "legacy", "mid", "1v1", "bare", "live")
    grow("leg_mid_2", "legacy", "mid", "2v2", "bare", "live")
    grow("leg_late_1", "legacy", "late", "1v1", "bare", "live")
    grow("leg_late_2", "legacy", "late", "2v2", "bare", "live")
    grow("leg_mid_1_mod", "legacy", "mid", "1v1", "potency", "live")
    grow("leg_mid_2_mod", "legacy", "mid", "2v2", "potency", "live")
    grow("leg_late_1_mod", "legacy", "late", "1v1", "potency", "live")
    grow("leg_late_2_mod", "legacy", "late", "2v2", "potency", "live")
    grow("leg_mid_1_tap", "legacy", "mid", "1v1", "bare", "taper")
    grow("leg_mid_2_tap", "legacy", "mid", "2v2", "bare", "taper")
    grow("leg_late_1_tap", "legacy", "late", "1v1", "bare", "taper")
    grow("leg_late_2_tap", "legacy", "late", "2v2", "bare", "taper")
    grow("sig_mid_1", "signature", "mid", "1v1", "bare", "live")
    grow("sig_mid_2", "signature", "mid", "2v2", "bare", "live")
    grow("sig_late_1", "signature", "late", "1v1", "bare", "live")
    grow("sig_late_2", "signature", "late", "2v2", "bare", "live")
    grow("mult_mid_1", "legacy multipliers only", "mid", "1v1", "bare", "live")
    grow("mult_mid_2", "legacy multipliers only", "mid", "2v2", "bare", "live")
    grow("off_mid_1", "legacy, typeless excluded", "mid", "1v1", "bare", "live")
    w("")
    w("Type win rates are the share of fights that type's species won when they were side 0. A type with two species is the mean of its directed pairs. Dominant here means a mid 1v1 bare win rate at or above 60%. Dead means at or below 40%, or a type with no typed damaging button.")
    w("")
    w("| Type | Mid 1v1 | Median KO | By turn 2 | Mid 2v2 | Late 1v1 | Mid 1v1 taper | Mid 1v1 potency | Signature mid 1v1 | Equal-stat chart |")
    w("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for t, _ in sorted(mid["type"].items(), key=lambda kv: -kv[1]["win"]):
        eq = results["chart"]["legacy"].get(t, {})
        w(
            f"| {t} | {pct(mid['type'][t]['win'])} | {num(mid['type'][t]['median_ko'])} | {pct(mid['type'][t]['by_turn_2'])} | "
            f"{pct(mid2['type'][t]['win'])} | {pct(late['type'][t]['win'])} | {pct(tap['type'][t]['win'])} | "
            f"{pct(mod['type'][t]['win'])} | {pct(sig1['type'][t]['win'])} | {pct(eq.get('win', 0))} |"
        )
    w("")
    eq_wins = [results["chart"]["legacy"][t]["win"] for t in mid["type"]]
    w(f"Equal-stat is a power-46, 2 AP, melee hit of that type into HP 124, melee 58/52, speed tied, so each directed fight gives that type the first move. It is the chart without the kits. Those win rates run from {pct(min(eq_wins))} to {pct(max(eq_wins))}. A type that is wide in the species column and ordinary on this row is a kit problem.")
    w("")
    # dominant / dead lists
    dom = [t for t, v in mid["type"].items() if v["win"] >= 0.60]
    dead = [t for t, v in mid["type"].items() if v["win"] <= 0.40]
    no_button = []
    for t in sorted(set(specs[s]["type"] for s in order)):
        members = [s for s in order if specs[s]["type"] == t]
        if all(coverage[s]["own"][0] == 0 for s in members):
            no_button.append(t)
    w(f"Dominant at the 60% line, legacy mid 1v1 bare: {', '.join(dom) if dom else 'none'}.")
    w("")
    w(f"Dead at the 40% line: {', '.join(dead) if dead else 'none'}. Types whose own-type coverage is 0 advantages: {', '.join(no_button) if no_button else 'none'}.")
    w("")
    w(f"Multipliers only, mid 1v1, median KO {num(G['mult_mid_1']['median_ko'])} and by turn 2 {pct(G['mult_mid_1']['by_turn_2'])}. Full legacy reactions: median {num(mid['median_ko'])}, by turn 2 {pct(mid['by_turn_2'])}. Mid 2v2 is median {num(G['mult_mid_2']['median_ko'])} and by turn 2 {pct(G['mult_mid_2']['by_turn_2'])} with the multiplier alone, and median {num(mid2['median_ko'])} and {pct(mid2['by_turn_2'])} with the status riders. The second attacker is what pulls 2v2 inside two turns. The riders do not.")
    w("")
    w(f"The taper on mid 1v1 moves the median from {num(mid['median_ko'])} to {num(tap['median_ko'])} and by-turn-2 from {pct(mid['by_turn_2'])} to {pct(tap['by_turn_2'])}. That is the same shape the HP round already reported. This round does not ship it.")
    w("")
    w("## (e) Chemistry value")
    w("")
    chem_value = results["chem_value"]
    w(f"The standard hit is power 46 into HP 124, attack 58, defense 52, roll {ROLL}, no crit. Bare it deals {chem_value['hit']}. Advantage deals {chem_value['hit_adv']}. Swing is the HP-equivalent of one application on that body. Live means the legacy asset can apply it today.")
    w("")
    w("| Output | Live | HP swing | What the number is |")
    w("| --- | --- | ---: | --- |")
    for row in chem_value["rows"]:
        w(f"| {row['name']} | {'yes' if row['live'] else 'no'} | {row['swing']} | {row['note']} |")
    w("")
    w("How often the legacy reaction fired in the mid 1v1 bare grid (applications, not fights):")
    w("")
    w("| Output | Applications |")
    w("| --- | ---: |")
    log = G["leg_mid_1"]["log"]
    for name, n in sorted(log.items(), key=lambda kv: -kv[1]):
        w(f"| {name} | {n} |")
    if not log:
        w("| (none) | 0 |")
    w("")
    w(f"Dead cells with no pool move of the attack type, even counting typeless inheritance: {len(world['identity']['dead_cells'])}. {C('C-MATRIX-N')}")
    w("")
    w(f"Cells whose only typed producer is a single move: {len(results['single_typed'])}. Cells that fire only because a typeless move inherits the type: {len(results['inherit_only'])}.")
    w("")
    if results["single_typed"]:
        w("| Cell | Only typed move | Also inherited typeless |")
        w("| --- | --- | --- |")
        for row in sorted(results["single_typed"], key=lambda r: r["cell"]):
            also = ", ".join(row["also_inherit"]) if row["also_inherit"] else "no"
            w(f"| {row['cell']} | `{row['move']}` | {also} |")
        w("")
    w("Readable means a player can see the arrow and know the next thing that happens. Advantage ×1.2 is readable. Rugged's escalating fraction is not, and the cap of 15 never shows up in a fight this short. Shattered's Def drop landing on the same hit is a surprise: the arrow and the damage are one event. Exposed, if the flag flips, has the same surprise. Legacy Drained reads as AP denial and then does nothing when AP is already spent. Splinter reads as a spread setup and, on Forkrook, lowers the spread. Backlash reads as a reaction and applies nothing; the code already calls that retired.")
    w("")
    w("Prime and Surge stay off. A 1v1 cannot spend the sticker. This sim does not turn the flag on. The status guide already priced one Surge as half a hit of banked AP, and the streamline audit already says to leave the flag false. No new number here changes that.")
    w("")
    w("## (f) Typed versus typeless")
    w("")
    w(f"There are {world['ladder']['typed_damaging_n']} typed damaging moves and {world['ladder']['typeless_damaging_n']} typeless damaging moves. {C('C-TYPELESS-N')} {C('C-MOVE-ASSETS')} {C('C-MOVE-POWER-PARITY')} {C('C-MOVE-AP-PARITY')}")
    w("")
    w("Equal stats, attack = defense = 60, so the ratio is 1, chemistry off, one expected hit-count. Median of `floor(power × 0.925 + 1) × hits`.")
    w("")
    w("| Rarity | Typed n | Typed median | Typeless n | Typeless median |")
    w("| --- | ---: | ---: | ---: | ---: |")
    for row in results["ladder_dmg"]:
        w(f"| {row['rarity']} | {row['typed_n']} | {num(row['typed_median'])} | {row['typeless_n']} | {num(row['typeless_median'])} |")
    w("")
    w("Typed median is above typeless median at Common and Uncommon. Epic and above have no typeless damaging moves. Rare is the row to look at, because the rule says a rare typeless move sits near a typed common, not near a typed rare.")
    w("")
    w("| Rare typeless | AP | Power | Hits | Acc | Equal-stat damage | Typed common, same AP and target, median | In a pool | Line |")
    w("| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |")
    for row in results["rare_rows"]:
        w(f"| `{row['id']}` | {row['ap']} | {row['power']} | {row['hits']} | {row['acc']} | {row['dmg']} | {num(row['typed_common_median'])} | {'yes' if row['in_pool'] else 'no'} | Moves.csv:{row['line']} |")
    w("")
    viol = world["ladder"]["violations_above_same_rarity_median"]
    w(f"Moves whose expected power is above the median typed peer of the same rarity, AP, and targeting: {len(viol)}.")
    w("")
    if viol:
        w("| Move | Rarity | AP | Expected power | Typed peer median | Above the best peer | Line |")
        w("| --- | --- | ---: | ---: | ---: | --- | ---: |")
        for v in viol:
            w(f"| `{v['id']}` | {v['rarity']} | {v['ap']} | {v['expected']} | {v['typed_peer_median']} | {'yes' if v['above_best'] else 'no'} | Moves.csv:{v['line']} |")
        w("")
    w("Common typed single-hit 2 AP powers are " + ", ".join(str(int(p)) for p in world["ladder"]["typed_common_2ap_single_powers"]) + f". Median {num(world['ladder']['typed_common_single_median'])}. The built moves below use that median so a new common does not jump the shelf.")
    w("")
    w("## (g) Proposals")
    w("")
    w("Each block is a **PROPOSAL**. The before/after for a new button is the mid 1v1 where each fighter presses the best damaging move they can afford this turn, without banking for a heavier one. The main census above still banks when a move they can reach next turn has at least 1.5× the power, which is why a signature can hide a new common. Chart directions stay. No new named status. Pools stay at five moves and inside the band: a new common replaces a typeless common, and the signature stays the unique top.")
    w("")

    def sp_line(label, key, sid):
        b = G["nobank"]["species"][sid]
        a = G[key]["species"][sid]
        return f"{label}: {sid} win rate {pct(b['win'])} → {pct(a['win'])}, median KO {num(b['median_ko'])} → {num(a['median_ko'])}, by turn 2 {pct(b['by_turn_2'])} → {pct(a['by_turn_2'])}."

    w("**PROPOSAL.** Stop typeless inheritance. `ResolveAttackType` returns None when the move type is None, and chemistry treats None as neutral with no reaction. Leave `enableStab` false in the same change. The rows below are species whose best 2 AP move is typeless. The win rates are the banking census from section (d), so a species that skips that move to bank for a typed one does not move.")
    w("")
    # show species whose button is typeless
    w("| Species | Button | Live win | Excluded win | Live median KO | Excluded median KO |")
    w("| --- | --- | ---: | ---: | ---: | ---: |")
    for sid in order:
        if coverage[sid]["button_type"] != "None":
            continue
        b = G["leg_mid_1"]["species"][sid]
        a = G["off_mid_1"]["species"][sid]
        w(f"| {sid} | `{coverage[sid]['button']}` | {pct(b['win'])} | {pct(a['win'])} | {num(b['median_ko'])} | {num(a['median_ko'])} |")
    w("")
    w(f"Whole grid: median KO {num(mid['median_ko'])} → {num(G['off_mid_1']['median_ko'])}, by turn 2 {pct(mid['by_turn_2'])} → {pct(G['off_mid_1']['by_turn_2'])}.")
    rs0 = G["leg_mid_1"]["species"]["rattlestake"]["win"]
    rs1 = G["off_mid_1"]["species"]["rattlestake"]["win"]
    w(f"Rattlestake is the census row that moves, {pct(rs0)} to {pct(rs1)}. Borrowing Staked was a penalty: that chart is resisted into five types. Cinislug and Validape do not move here because the census banks for a typed move and never presses the typeless common.")
    w("")
    w(f"**PROPOSAL.** Add `ember_tap`, a Burned common ranged hit, power {results['build_power']}, 2 AP, accuracy 95, one hit, no rider. Put it on Cinislug in place of `baseline_shot`. Leave `cinder_burst` at 3 AP. Cinislug's body is Common, Kindling is the one-step Uncommon, Ember Wall stays the Legendary signature. " + sp_line("ember_tap", "ember", "cinislug"))
    w("")
    w("**PROPOSAL.** Do not also drop Cinder Burst to 2 AP in the same pass. " + sp_line("cinder at 2 AP", "cinder2", "cinislug") + " That is the spike the earlier stack note warned about. The new 2 AP common is the build-out. The AP cut is not.")
    w("")
    w(f"**PROPOSAL.** Add `stake_line`, a Staked common ranged hit, power {results['build_power']}, 2 AP, accuracy 95. Ranged, because Rattlestake's ranged attack is the high stat and a melee common would lose to Pulse Shot on that body. Put it on Rattlestake in place of `baseline_shot`. The signature stays `ap_reserve`. There is no Staked common to reuse. " + sp_line("stake_line", "stake", "rattlestake"))
    w("")
    w(f"**PROPOSAL.** Add `node_tap`, a Node common melee hit, same numbers, on Validape in place of `baseline_striker`. Validape is a starter, so the band rule is only that Hammer Sync stays the unique top rarity. " + sp_line("node_tap", "node", "validape"))
    w("")
    w(f"**PROPOSAL.** Add `glitch_tap`, a Glitched common melee hit, same numbers, on Kreechank in place of `baseline_striker`. `bug_payoff` stays the Epic signature. " + sp_line("glitch_tap", "glitch", "kreechank") + " If that win rate does not move, Kreechank was already pressing `bug_payoff`, which is a 2 AP Epic. The common is the button for the turns before that signature is learned, which is the usual folio, not the full-pool greedy line.")
    w("")
    w("**PROPOSAL.** Do not flip `chemistryOutputMode` to Signature in this pass. Signature mid 1v1 median KO is " + f"{num(sig1['median_ko'])} against legacy {num(mid['median_ko'])}, and mid 2v2 is {num(sig2['median_ko'])} against {num(mid2['median_ko'])}. Forkrook's spreads still eat the 0.65 cut until the streamline exemption lands. Shipping the flag first makes Forked's own pool worse and turns every Shard advantage into same-hit Shattered. Both of those are already on other backlogs. This round's test is that the default asset still omits the field.")
    w("")
    w("**PROPOSAL.** Do not edit the 57 advantage arrows. The equal-stat chart is the check. Burned's +3 and Shard's +2 are real and they are the aggressor roles the profile doc already states. The species win rates that scare are the kits (who has a 2 AP typed button, who is faster, who has Patience), not a missing arrow. Adding a Meme arrow would break the no-chemistry rule. Removing a Burned arrow to 'fix' Cinislug would hide the missing 2 AP common.")
    w("")
    w("**PROPOSAL.** Leave the two typeless rows that beat their typed peers, `refined_volley` and `refined_barrage`, alone unless a later pass finds them in a learn pool. They are above the typed peer on expected power. Cutting them is a catalog edit, not a pool edit, and it collides with nothing in the four open backlogs only if they stay out of pools. The check is membership. If either id is in `SpeciesMovePools.csv`, drop its expected power to the typed peer median in the same rarity and AP. If it is not, do not touch the row in this pass.")
    w("")
    # in pool?
    volley_in = any("refined_volley" in specs[s]["usable"] for s in specs)
    barrage_in = any("refined_barrage" in specs[s]["usable"] for s in specs)
    slam_in = any("refined_slam" in specs[s]["usable"] for s in specs)
    snipe_in = any("overdraw_snipe" in specs[s]["usable"] for s in specs)
    w(f"Pool membership from this snapshot: `refined_volley` {'is' if volley_in else 'is not'} in a playable pool, `refined_barrage` {'is' if barrage_in else 'is not'}, `refined_slam` {'is' if slam_in else 'is not'}, `overdraw_snipe` {'is' if snipe_in else 'is not'}.")
    w("")
    w("## (h) Ranked backlog")
    w("")
    w("Sequenced so it does not take the files the other open backlogs already named. Streamline owns the Splinter 0.65 cut, Defueled's stage revert, the status catalog, and the flag flip. Burst owns the attack/defense ratio, Shattered and Exposed timing, and the second stamp. HP owns the taper and the damage factor, both of which this round also leaves alone. Prime and Surge owns the chip words and the marks flag. None of the rows below set `chemistryOutputMode`, edit species HP, or change `CalculateDamage`'s ratio.")
    w("")
    w("| # | PROPOSAL | Impact | Effort | Where | Test |")
    w("| --- | --- | --- | --- | --- | --- |")
    w(f"| 1 | Typeless moves stay neutral. No STAB change. | Pulse Shot and the other inherited buttons stop carrying a type. Grid median KO {num(mid['median_ko'])} → {num(G['off_mid_1']['median_ko'])}. | S | `DamageCalculator.ResolveAttackType` | `TypelessMove_StaysNeutral` asserts a Burned user of `baseline_shot` into Gas is relation Neutral and applies no status. |")
    w(f"| 2 | `ember_tap` on Cinislug, replacing `baseline_shot`. Power {results['build_power']}, 2 AP, Burned, ranged. Cinder stays 3 AP. | Cinislug win rate {pct(G['nobank']['species']['cinislug']['win'])} → {pct(G['ember']['species']['cinislug']['win'])}. | M | `Moves.csv` new row; `SpeciesMovePools.csv` cinislug; `Cinislug.asset` pool | `Cinislug_Turn1_TypedBurned` asserts the pool contains a Burned damaging move of AP 2 and rarity Common, and still contains `cinder_burst` at AP 3. |")
    w(f"| 3 | `stake_line` on Rattlestake, replacing `baseline_shot`. | Rattlestake win rate {pct(G['nobank']['species']['rattlestake']['win'])} → {pct(G['stake']['species']['rattlestake']['win'])}. | M | `Moves.csv`; `SpeciesMovePools.csv` rattlestake; `Rattlestake.asset` | `Rattlestake_HasStakedCommon` asserts a Staked Common damaging move is in the pool and `ap_reserve` is still the unique top rarity. |")
    w(f"| 4 | `node_tap` on Validape, replacing `baseline_striker`. | Validape win rate {pct(G['nobank']['species']['validape']['win'])} → {pct(G['node']['species']['validape']['win'])}. | M | `Moves.csv`; `SpeciesMovePools.csv` validape; `Validape.asset` | `Validape_TypedCommon_SignatureUnchanged` asserts a Node Common damaging move is in the pool and `hammer_sync` is the only Legendary. |")
    w(f"| 5 | `glitch_tap` on Kreechank, replacing `baseline_striker`. | Kreechank win rate {pct(G['nobank']['species']['kreechank']['win'])} → {pct(G['glitch']['species']['kreechank']['win'])}. | M | `Moves.csv`; `SpeciesMovePools.csv` kreechank; `Kreechank.asset` | `Kreechank_TypedCommon_SignatureUnchanged` asserts a Glitched Common damaging move is in the pool and `bug_payoff` is the unique top rarity. |")
    w("| 6 | Do not set `chemistryOutputMode` on the default asset. | Keeps Forkrook off the 0.65 surprise and keeps same-hit Shattered off the Shard row until those backlogs land. | S | No asset edit. A guard test only. | `DefaultChemistry_StaysLegacy` asserts `CombatResolverConfig_Default` leaves the mode at Legacy and `enableChainMarks` false. |")
    w("| 7 | Do not edit advantage arrows, and do not add a Meme cell. | The equal-stat chart already encodes the aggressor roles. A new arrow would be a second balance pass on top of the kit fills. | S | No matrix edit. | `Matrix_Stays57_NoMeme` asserts 57 cells and zero cells whose attacker or defender is Meme. |")
    w("| 8 | If `refined_volley` or `refined_barrage` is added to a pool later, price it at or under the typed peer median first. This pass does not change them while they are out of every pool. | Protects \"typed beats typeless\" at the shelf without a drive-by power edit. | S | `Moves.csv` only if a pool row starts naming them. | `TypelessPeer_NotInPool_Or_UnderTypedMedian` asserts each of those ids is absent from `SpeciesMovePools.csv` or its expected power is ≤ the typed median for that rarity and AP. |")
    w("")
    w("Order: 1 first, because 2–5 are typed buttons and should be measured after typeless stops pretending. 2–5 can land together; they touch different species rows. 6 and 7 are guards and can land any time. 8 is a tripwire, not a power edit.")
    w("")
    w("## (i) Questions only Cronus can answer")
    w("")
    w("| # | Question | Suggested default | What it blocks |")
    w("| --- | --- | --- | --- |")
    w("| Q1 | Is typeless inheritance still unwanted? | Yes. Neutral, no reaction, STAB stays off. | Row 1. A \"no\" means Pulse Shot is a legal typed attack and rows 2–5 are optional flavor. |")
    w("| Q2 | Build the four common typed buttons, or keep those species on typeless commons on purpose? | Build them. Empty shelf, not a pull. | Rows 2–5. |")
    w(f"| Q3 | Is power {results['build_power']} the right common 2 AP single-hit body for those four? | Yes. It is the median of the typed common 2 AP single hits that already exist. | The new `Moves.csv` rows. A different number needs a new sim. |")
    w("| Q4 | Flip Signature after the Splinter spread exemption, or keep Legacy as the live chart for another round? | Keep Legacy until that exemption is in. | Row 6. A \"flip now\" collides with the streamline backlog and makes this round's guards wrong. |")
    w("| Q5 | Should live Drained, while Legacy remains the default, cut the next regen the way Signature already does? | No. Do not fork the body. It lands with the flag. | A yes is a `StatusProcessor` edit the streamline audit already described as Signature-only. |")
    w("| Q6 | Are the rare typeless moves (`refined_slam`, `overdraw_snipe`) allowed to sit near typed rares, as long as they are not in a learn pool? | Yes, while they are out of pools. The \"near a typed common\" rule is for moves a species can learn. | Row 8's scope. |")
    w("| Q7 | Is the 60% / 40% line the right dominant / dead cut for a type, given kits differ this much inside one type? | Use it only on the equal-stat chart. Species win rate is a kit number. | How later rounds name a broken type. |")
    w("")
    w("## Check tally")
    w("")
    w(f"**{tally['pass']} PASS / {tally['fail']} FAIL / {tally['checked']} checked.**")
    w("")
    fails = [c for c in claims.rows if not c["ok"]]
    if fails:
        w("Failures:")
        w("")
        for c in fails:
            w(f"- `{c['id']}` {c['where']}: {c['detail']}")
        w("")
    w("Tagged claims in this file are a subset. The script checks the full set, including move-asset parity, the learn-weight curve, the profile beat lists, and the signature parser.")
    w("")
    text = "\n".join(lines) + "\n"
    with open(DOC, "w", encoding="utf-8") as f:
        f.write(text)
    # verify every tagged claim id exists and passed
    import re
    ids = set(re.findall(r"\[(C-[A-Z0-9-]+) (PASS|FAIL)\]", text))
    missing = [i for i, _ in ids if i not in claim_index]
    bad = [i for i, mark in ids if i in claim_index and ((mark == "PASS") != claim_index[i]["ok"])]
    if missing or bad:
        raise SystemExit(f"doc claim mismatch missing={missing} bad={bad}")


if __name__ == "__main__":
    main()
