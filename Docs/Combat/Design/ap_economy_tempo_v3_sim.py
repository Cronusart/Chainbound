#!/usr/bin/env python3
"""Bounded AP economy and tempo sim for Chainbound.

Usage:
  python3 ap_economy_tempo_v3_sim.py [SNAPSHOT] [ARTIFACT_DIR]
  python3 ap_economy_tempo_v3_sim.py --doc [ARTIFACT_DIR]

Reads the unzipped snapshot. Writes ap_economy_tempo_v3_sim.json.
With --doc, rebuilds AP_ECONOMY_TEMPO_V3_ANALYSIS.md from that JSON
and the checker JSON. Does not edit the snapshot or the repo.

The fight is a bounded mirror: one action per body, Speed order, signature
rider bodies, and the live damage shape (power * atk/def * roll + 1, chemistry
1.2/0.8, 10% floor, expected accuracy and expected hits). It is not the
Unity resolver.
"""
from __future__ import annotations

import csv
import json
import math
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

TYPES = ["None", "Node", "Gas", "Block", "Encrypted", "Burned", "Frozen", "Forked",
         "Mined", "Staked", "Compressed", "Bot", "Glitched", "Shard", "Meme"]
RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
RANK = {name: i for i, name in enumerate(RARITY)}
ROLL = (0.85 + 1.0) / 2
CRIT_P = 0.0625
CRIT_M = 1.5
FLOOR = 0.10
MAX_TURNS = 12
UNFINISHED = 12

# Signature chart from SignatureChemistryRules. (status, recipient, duration override)
SIG = {
    "Node": ("Pumped", "ally", 1),
    "Gas": ("Taxed", "foe", 1),
    "Block": ("Anchored", "foe", 1),
    "Encrypted": ("Jammed", "foe", 1),
    "Burned": ("Rugged", "foe", 2),
    "Frozen": ("Slowed", "foe", 1),
    "Forked": ("Splinter", "self", 1),
    "Mined": ("Pumped", "self", 1),
    "Staked": ("Drip", "self", 2),
    "Compressed": ("Discount", "self", 1),
    "Bot": ("Drained", "foe", 1),
    "Glitched": ("Exposed", "foe", 1),
    "Shard": ("Shattered", "foe", 1),
}
STATUS_NAME = {
    100: "Pumped", 101: "Drained", 102: "Rugged", 104: "Leaked", 108: "Jammed",
    111: "FOMO", 114: "Anchored", 118: "Backlash", 125: "Isolated", 126: "Firewall",
    127: "Slowed", 128: "Shattered", 129: "Drip", 130: "Splinter", 131: "Exposed",
    132: "Taxed", 133: "Discount",
}
# Catalog durations used only for the legacy counterfactual.
LEGACY_DUR = {
    "Pumped": 3, "Drained": 3, "Rugged": 3, "Jammed": 2, "Slowed": 2,
    "Drip": 3, "Exposed": 1, "Anchored": 1, "Splinter": 1, "Taxed": 1, "Discount": 1,
}

RULES = {
    "current": {"t1": 2, "later": 2, "cap": 10, "heavy": 0},
    "income1": {"t1": 1, "later": 1, "cap": 10, "heavy": 0},
    "heavy1": {"t1": 2, "later": 2, "cap": 10, "heavy": 1},
    "open1": {"t1": 1, "later": 2, "cap": 10, "heavy": 0},
}


def stage_mult(stage: int) -> float:
    stage = max(-6, min(6, int(stage)))
    if stage >= 0:
        return (2 + stage) / 2.0
    return 2.0 / (2 + abs(stage))


def one_hit(power: float, atk: float, defn: float, chem: float, extra: float, crit: bool) -> int:
    pwr = max(0, int(round(power)))
    if pwr <= 0:
        return 0
    defn = 1.0 if defn < 1 else float(defn)
    base = pwr * (float(atk) / defn) * ROLL + 1.0
    base *= chem * extra
    if crit:
        base *= CRIT_M
    floor_dmg = pwr * (float(atk) / defn) * FLOOR
    if floor_dmg > base:
        base = floor_dmg
    return max(1, math.floor(base))


def expected_hit(power, atk, defn, chem=1.0, extra=1.0) -> float:
    normal = one_hit(power, atk, defn, chem, extra, False)
    crit = one_hit(power, atk, defn, chem, extra, True)
    return (1 - CRIT_P) * normal + CRIT_P * crit


def grab(text: str, key: str, default: str = "") -> str:
    m = re.search(rf"^\s*{re.escape(key)}: (.+)$", text, re.M)
    return m.group(1).strip().strip("'\"") if m else default


def load_species(root: Path) -> dict:
    out = {}
    folder = root / "Assets/Data/Combat/ChainlingSpecies"
    for path in sorted(folder.glob("*.asset")):
        text = path.read_text(encoding="utf-8", errors="replace")
        sid = grab(text, "speciesId")
        if not sid or "baseMaxHP" not in text:
            continue
        out[sid] = {
            "id": sid,
            "name": grab(text, "displayName", sid),
            "type": TYPES[int(grab(text, "primaryType", "0"))],
            "hp": int(grab(text, "baseMaxHP", "0")),
            "ma": int(grab(text, "baseMeleeAtk", "0")),
            "md": int(grab(text, "baseMeleeDef", "0")),
            "ra": int(grab(text, "baseRangedAtk", "0")),
            "rd": int(grab(text, "baseRangedDef", "0")),
            "spd": int(grab(text, "baseSpeed", "0")),
            "starter": grab(text, "isStarter", "0") == "1",
            "rarity": int(grab(text, "rarity", "0") or 0),
        }
    return out


def load_moves(root: Path) -> dict:
    path = root / "Docs/Specs/Combat/Data/Moves.csv"
    lines = [ln for ln in path.read_text(encoding="utf-8-sig").splitlines() if ln and not ln.startswith("#")]
    moves = {}
    for r in csv.DictReader(lines):
        util = r.get("UtilityEffects") or ""
        wall = None
        m = re.search(r"BlockWindow:(\d+)%:(\w+)", util)
        if m:
            wall = {"pct": int(m.group(1)) / 100.0, "cat": m.group(2), "retaliate": "WallHitRetaliation:1" in util}
        rand = [float(x) for x in (r.get("RandomDamageMultipliers") or "").split("|") if x]
        cond_mult = float(r.get("ConditionalDamageMultiplier") or 0)
        cond_bonus = float(r.get("ConditionalDamageBonusPerCount") or 0)
        cond_max = float(r.get("ConditionalDamageMaxMultiplier") or 0)
        moves[r["MoveId"]] = {
            "id": r["MoveId"],
            "name": r["DisplayName"],
            "cat": r["Category"],
            "type": r["BaseType"],
            "rarity": r["Rarity"],
            "ap": int(float(r["APCost"] or 0)),
            "power": int(float(r["Power"] or 0)),
            "acc": int(float(r["Accuracy"] or 0)),
            "hmin": int(float(r["HitMin"] or 1)),
            "hmax": int(float(r["HitMax"] or 1)),
            "recharge": int(float(r["RechargeTurns"] or 0)),
            "targeting": r["Targeting"],
            "contact": r["ContactType"],
            "utility": util,
            "status": r.get("StatusEffects") or "",
            "stages": r.get("StageChanges") or "",
            "tags": r.get("Tags") or "",
            "desc": r.get("Description") or "",
            "melee": r["Category"] == "DamagingMelee",
            "damaging": r["Category"] in ("DamagingMelee", "DamagingRanged"),
            "passive": r["Category"] == "Passive",
            "override_def": (r.get("DamageOverrideAttackStat") or "").strip().lower() == "true",
            "atk_stat": r.get("DamageAttackStat") or "",
            "wall": wall,
            "rand_mult": (sum(rand) / len(rand)) if rand else 1.0,
            "cond": r.get("ConditionalDamageConditions") or "",
            "cond_mult": cond_mult,
            "cond_bonus": cond_bonus,
            "cond_max": cond_max,
            "power_mult": float(r.get("DamagePowerMultiplier") or 1) or 1,
            "gain": _token_amount(util, "GainAP"),
            "drain": _token_amount(util, "DrainAP"),
            "steal": _token_amount(util, "StealAP"),
            "surcharge": 1 if "NextMoveAPSurcharge" in util else 0,
            "leak": "ArmUtilityWindow:OwnerTurnStart:1:1:-2" in util,
            "bank": "BankAPUntilNextTurn" in util,
            "thread": "ThreadLock" in (r.get("StatusEffects") or ""),
        }
    return moves


def _token_amount(util: str, name: str) -> int:
    m = re.search(rf"{name}:(\d+)", util)
    return int(m.group(1)) if m else 0


def load_pools(root: Path) -> dict:
    path = root / "Docs/Specs/Combat/Data/SpeciesMovePools.csv"
    lines = [ln for ln in path.read_text(encoding="utf-8-sig").splitlines() if ln and not ln.startswith("#")]
    pools = {}
    for r in csv.DictReader(lines):
        ids = []
        for key in ("LearnableMoves", "ExclusiveMoves"):
            ids.extend([x for x in (r.get(key) or "").split("|") if x])
        pools[r["SpeciesId"]] = {
            "moves": ids,
            "flagship": (r.get("FlagshipMove") or "").strip(),
        }
    return pools


def load_cells(root: Path) -> dict:
    text = (root / "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset").read_text(encoding="utf-8", errors="replace")
    cells = {}
    for a, d, st in re.findall(r"attackerType: (\d+)\s+defenderType: (\d+)\s+output:\s+statusId: (\d+)", text):
        cells[(TYPES[int(a)], TYPES[int(d)])] = int(st)
    return cells


def playable(species: dict) -> list[dict]:
    return [s for s in species.values() if s["hp"] > 0 and s["id"] not in ("ghost", "cofi_lootwak")]


def taper_hp(hp: int, hp_min: int, hp_max: int) -> int:
    if hp_max == hp_min:
        bonus = 36.0
    else:
        bonus = 36.0 - 8.0 * (hp - hp_min) / (hp_max - hp_min)
    return int(round(hp * (1 + bonus / 100.0)))


def progressed(sp: dict, band: str, use_taper: bool, hp_min: int, hp_max: int) -> dict:
    hp = taper_hp(sp["hp"], hp_min, hp_max) if use_taper else sp["hp"]
    if band == "late":
        cycle, iv = 5, 5
        hp_p = 2
        if sp["ma"] >= sp["ra"]:
            ma_p, md_p, ra_p, rd_p = 2, 1, 0, 0
        else:
            ma_p, md_p, ra_p, rd_p = 0, 0, 2, 1
    else:
        cycle, iv = 2, 0
        hp_p = ma_p = md_p = ra_p = rd_p = 0
    maxhp = max(1, hp + iv + int(round(hp * 0.05 * cycle)) + int(round(hp * 0.05 * hp_p)))
    def stat(base, pick):
        return max(1, base + iv + cycle + pick)
    return {
        "hp": maxhp,
        "ma": stat(sp["ma"], ma_p), "md": stat(sp["md"], md_p),
        "ra": stat(sp["ra"], ra_p), "rd": stat(sp["rd"], rd_p),
        "spd": stat(sp["spd"], 0),
    }


class Unit:
    def __init__(self, sid, stats, type_name, side, slot, moves, passives):
        self.sid = sid
        self.stats = stats
        self.type = type_name
        self.side = side
        self.slot = slot
        self.moves = moves
        self.passives = passives
        self.hp = stats["hp"]
        self.maxhp = stats["hp"]
        self.ap = 0
        self.alive = True
        self.spd_stage = 0
        self.acc_stage = 0
        self.md_stage = 0
        self.rd_stage = 0
        self.surcharge = 0
        self.discount = 0
        self.regen_cuts = 0
        self.exposed = 0
        self.rugged = 0
        self.drip = 0
        self.pumped = 0
        self.kindled = 0
        self.splinter = False
        self.anchored = False
        self.leak = False
        self.hits = 0
        self.wall = None  # (pct, cat, retaliate)
        self.lock = {}
        self.release = 0
        self.buffed = False

    def speed(self) -> float:
        return self.stats["spd"] * stage_mult(self.spd_stage)


def attack_type(mover: str, move: dict) -> str:
    if move["type"] not in ("None", "", "SPECIES"):
        return move["type"]
    return mover


def relation(cells, atk, dfn):
    if atk in ("None", None) or dfn in ("None", None):
        return 0, None
    if (atk, dfn) in cells:
        return 1, cells[(atk, dfn)]
    if (dfn, atk) in cells:
        return -1, None
    return 0, None


def reaction_name(atk, status_id, mode):
    if mode == "multiplier" or status_id == 118:
        return None
    if mode == "legacy":
        return STATUS_NAME.get(status_id)
    sig = SIG.get(atk)
    return sig[0] if sig else None


def apply_named(name, actor, foe, ally, mode, dur_override=None, atk_type=None):
    if not name or foe is None:
        return
    if name == "Pumped":
        recipient = "self"
        sig = SIG.get(atk_type or actor.type)
        if sig and sig[0] == "Pumped":
            recipient = sig[1]
        who = ally if recipient == "ally" and ally is not None and ally.alive else actor
        if mode == "legacy":
            who = actor
        who.pumped = max(who.pumped, dur_override or (1 if mode != "legacy" else 3))
        who.buffed = True
        return
    if name == "Drip":
        actor.drip = max(actor.drip, dur_override or (2 if mode != "legacy" else 3))
        actor.buffed = True
        return
    if name == "Discount":
        actor.discount = max(actor.discount, 1)
        actor.buffed = True
        return
    if name == "Splinter":
        actor.splinter = True
        actor.buffed = True
        return
    if name == "Taxed":
        foe.surcharge = max(foe.surcharge, 1)
        return
    if name == "Drained":
        foe.regen_cuts = max(foe.regen_cuts, dur_override or (1 if mode != "legacy" else 3))
        return
    if name == "Slowed":
        foe.spd_stage = max(-6, foe.spd_stage - 2)
        return
    if name == "Jammed":
        foe.acc_stage = max(-6, foe.acc_stage - 1)
        return
    if name == "Shattered":
        chip = min(max(0, foe.hp - 1), max(1, int(foe.hp * 0.08)))
        foe.hp -= chip
        foe.md_stage = max(-6, foe.md_stage - 1)
        foe.rd_stage = max(-6, foe.rd_stage - 1)
        if foe.hp <= 0:
            foe.hp = 0
            foe.alive = False
        return
    if name == "Exposed":
        foe.exposed = max(foe.exposed, dur_override or 1)
        return
    if name == "Rugged":
        foe.rugged = max(foe.rugged, dur_override or (2 if mode != "legacy" else 3))
        return
    if name == "Anchored":
        foe.anchored = True
        return
    if name == "Leaked":
        foe.leak = True
        return
    if name == "Firewall":
        foe.wall = (0.30, "Ranged", False)
        return
    if name == "FOMO":
        actor.buffed = True
        return


def cond_extra(move, actor, foe, allies):
    extra = move["rand_mult"] * (move["power_mult"] or 1)
    cond = move["cond"]
    if "SpeedHigher" in cond and actor.speed() > foe.speed():
        extra *= move["cond_mult"] or 1.25
    elif "BuffedPartner" in cond:
        buffed = sum(1 for a in allies if a is not actor and a.alive and a.buffed)
        mult = (move["cond_mult"] or 1) + (move["cond_bonus"] or 0) * buffed
        if move["cond_max"]:
            mult = min(move["cond_max"], mult)
        extra *= mult or 1
    elif "DebuffCount" in cond and (foe.regen_cuts or foe.surcharge or foe.exposed or foe.acc_stage < 0 or foe.spd_stage < 0 or foe.rugged):
        extra *= move["cond_mult"] or 1.15
    elif move["cond_mult"] and move["cond_mult"] not in (0, 1) and not cond:
        extra *= move["cond_mult"]
    if actor.splinter:
        if move["targeting"] == "AllEnemies":
            extra *= 1.15 if True else 0.65
        actor.splinter = False
    if foe.exposed:
        extra *= 1.15
        foe.exposed = max(0, foe.exposed - 1)
    return extra


def printed_cost(move, rule) -> int:
    cost = move["ap"]
    if rule["heavy"] and move["damaging"] and cost >= 3:
        cost += rule["heavy"]
    return cost


def pay_cost(unit, move, rule) -> int:
    cost = printed_cost(move, rule) + unit.surcharge - unit.discount
    if "streamlined_flow" in unit.passives and unit.hp > 0.70 * unit.maxhp:
        cost -= 1
    return max(0, cost)


def regen_amount(rule, turn, unit) -> int:
    base = rule["t1"] if turn == 1 else rule["later"]
    cut = 1 if unit.regen_cuts > 0 else 0
    if unit.regen_cuts > 0:
        unit.regen_cuts -= 1
    return max(0, base - cut)


def estimate(actor, foe, move, cells, mode) -> float:
    if not move["damaging"] or move["power"] <= 0 and not (move["override_def"] and move["atk_stat"] == "MeleeDef"):
        return 0.0
    atk_type = attack_type(actor.type, move)
    rel, _ = relation(cells, atk_type, foe.type)
    chem = 1.2 if rel > 0 else (0.8 if rel < 0 else 1.0)
    if move["override_def"] and move["atk_stat"] == "MeleeDef":
        atk = actor.stats["md"] * stage_mult(actor.md_stage)
    else:
        atk = actor.stats["ma"] if move["melee"] else actor.stats["ra"]
    defn = foe.stats["md"] * stage_mult(foe.md_stage) if move["melee"] else foe.stats["rd"] * stage_mult(foe.rd_stage)
    hits = (move["hmin"] + move["hmax"]) / 2.0
    acc = 1.0 if move["acc"] <= 0 else move["acc"] / 100.0
    acc *= stage_mult(actor.acc_stage)
    acc = max(0.05, min(1.0, acc))
    return expected_hit(move["power"], atk, defn, chem, move["rand_mult"]) * hits * acc


def ready(unit, move, turn) -> bool:
    return unit.lock.get(move["id"], 0) <= turn


def pick(unit, foes, allies, cells, mode, rule, turn, policy) -> dict | None:
    living = [f for f in foes if f.alive]
    if not living:
        return None
    foe = min(living, key=lambda f: (f.hp, f.slot))
    affordable = []
    future = []
    denial = []
    setup = []
    for mv in unit.moves:
        if mv["passive"] or not ready(unit, mv, turn):
            continue
        cost = pay_cost(unit, mv, rule)
        if mv["damaging"] and (mv["power"] > 0 or mv["override_def"]):
            score = estimate(unit, foe, mv, cells, mode)
            if unit.ap >= cost:
                affordable.append((score, -cost, mv["id"], mv))
            elif policy == "bank" and cost <= unit.ap + (rule["later"] if turn > 1 else rule["t1"]):
                future.append((score, mv["id"], mv))
        elif unit.ap >= cost and (mv["leak"] or mv["steal"] or mv["drain"] or mv["thread"]):
            denial.append((mv["steal"] * 3 + mv["drain"] + (4 if mv["leak"] else 0), mv["id"], mv))
        elif policy == "bank" and unit.ap >= cost and (mv["gain"] or mv["bank"]) and cost == 0:
            setup.append(mv)
    if policy == "deny" and denial:
        denial.sort(key=lambda t: (t[0], t[1]), reverse=True)
        mv = denial[0][2]
        if unit.ap >= pay_cost(unit, mv, rule) and (foe.ap + rule["later"] >= 3 or mv["leak"]):
            return mv
    if policy == "wall" and unit.wall is None:
        for mv in unit.moves:
            if mv["wall"] and ready(unit, mv, turn) and unit.ap >= pay_cost(unit, mv, rule):
                return mv
    if policy == "bank" and setup:
        best_need = None
        for mv in unit.moves:
            if mv["damaging"] and (mv["power"] > 0 or mv["override_def"]):
                cost = pay_cost(unit, mv, rule)
                if cost > unit.ap and (best_need is None or mv["power"] > best_need["power"]):
                    best_need = mv
        if best_need is not None:
            return setup[0]
    if not affordable:
        return None
    affordable.sort(key=lambda t: (t[0], t[1], t[2]), reverse=True)
    best = affordable[0][3]
    if policy == "bank" and future:
        future.sort(key=lambda t: (t[0], t[1]), reverse=True)
        if future[0][0] >= 1.25 * affordable[0][0] and future[0][2]["id"] != best["id"]:
            return None
    return best


def cast_damage(actor, foes, allies, move, cells, mode) -> list:
    living = [f for f in foes if f.alive]
    if not living or not move["damaging"]:
        return []
    if move["targeting"] == "AllEnemies" and not actor.anchored:
        targets = living
    else:
        targets = [min(living, key=lambda f: (f.hp, f.slot))]
    actor.anchored = False
    atk_type = attack_type(actor.type, move)
    hits = (move["hmin"] + move["hmax"]) / 2.0
    acc = 1.0 if move["acc"] <= 0 else move["acc"] / 100.0
    acc *= stage_mult(actor.acc_stage)
    acc = max(0.05, min(1.0, acc))
    out = []
    for foe in targets:
        if not foe.alive:
            continue
        rel, status_id = relation(cells, atk_type, foe.type)
        chem = 1.2 if rel > 0 else (0.8 if rel < 0 else 1.0)
        if rel > 0 and status_id is not None:
            name = reaction_name(atk_type, status_id, mode)
            dur = None
            if mode != "legacy":
                sig = SIG.get(atk_type)
                dur = sig[2] if sig else 1
            else:
                dur = LEGACY_DUR.get(name or "", 1)
            ally = next((a for a in allies if a is not actor and a.alive), None)
            apply_named(name, actor, foe, ally, mode, dur, atk_type)
        extra = cond_extra(move, actor, foe, allies)
        if foe.wall and ((foe.wall[1] == "Melee" and move["melee"]) or (foe.wall[1] == "Ranged" and not move["melee"])):
            extra *= (1 - foe.wall[0])
            if foe.wall[2]:
                actor.ap = max(0, actor.ap - 1)
            foe.wall = None
        if "immutable_ledger" in foe.passives and foe.hits == 0:
            extra *= 0.80
            foe.ap = min(10, foe.ap + 1)
        foe.hits += 1
        if move["override_def"] and move["atk_stat"] == "MeleeDef":
            atk = actor.stats["md"] * stage_mult(actor.md_stage)
        else:
            atk = (actor.stats["ma"] if move["melee"] else actor.stats["ra"])
        defn = (foe.stats["md"] * stage_mult(foe.md_stage) if move["melee"]
                else foe.stats["rd"] * stage_mult(foe.rd_stage))
        dmg = expected_hit(move["power"], atk, defn, chem, extra) * hits * acc
        out.append((foe, dmg))
    return out


def apply_utility(actor, foes, move):
    living = [f for f in foes if f.alive]
    foe = min(living, key=lambda f: (f.hp, f.slot)) if living else None
    if move["gain"]:
        actor.ap = min(10, actor.ap + move["gain"])
    if move["bank"]:
        banked = min(5, actor.ap)
        actor.ap = 0
        actor.release = banked + 1
    if foe is not None and move["drain"]:
        foe.ap = max(0, foe.ap - move["drain"])
    if foe is not None and move["steal"]:
        taken = min(foe.ap, move["steal"])
        foe.ap -= taken
        actor.ap = min(10, actor.ap + taken)
    if foe is not None and move["leak"]:
        foe.leak = True
        actor.spd_stage = min(6, actor.spd_stage + 2)
    if foe is not None and move["thread"]:
        foe.regen_cuts = max(foe.regen_cuts, 1)
    if move["surcharge"]:
        actor.surcharge = max(actor.surcharge, 1)
    if move["wall"]:
        who = actor
        actor.wall = (move["wall"]["pct"], move["wall"]["cat"], move["wall"]["retaliate"])
        return who
    if "Speed:2" in move["stages"] and "true" in move["stages"].split("Speed:2")[-1][:8]:
        pass
    return None


def fight(specs, moves, pools, cells, band, rule_name, use_taper, mode, policy, teams, hp_min, hp_max, strip_riders=False, seat_policy=None):
    """teams: list of (sid, side). Returns a result dict."""
    rule = RULES[rule_name]
    units = []
    for sid, side, slot in teams:
        sp = specs[sid]
        stats = progressed(sp, band, use_taper, hp_min, hp_max)
        kit = []
        passives = set()
        for mid in pools.get(sid, {}).get("moves", []):
            mv = moves.get(mid)
            if not mv:
                continue
            if mv["passive"]:
                passives.add(mid)
            else:
                kit.append(mv)
        units.append(Unit(sid, stats, sp["type"], side, slot, kit, passives))
    local_mode = "multiplier" if strip_riders else mode
    first_ko = None
    ko_side = None
    start_speed = {}
    for u in units:
        start_speed[u.side] = start_speed.get(u.side, 0) + u.speed()
    for turn in range(1, MAX_TURNS + 1):
        for u in units:
            if not u.alive:
                continue
            u.hits = 0
            if u.release:
                u.ap = min(rule["cap"], u.ap + u.release)
                u.release = 0
            gained = regen_amount(rule, turn, u)
            before = u.ap
            u.ap = min(rule["cap"], u.ap + gained)
            if u.leak:
                u.ap = max(0, u.ap - 2)
                u.leak = False
            if "kindling" in u.passives:
                pass
        order = sorted([u for u in units if u.alive], key=lambda u: (-u.speed(), u.side, u.slot))
        for u in order:
            if not u.alive:
                continue
            foes = [o for o in units if o.side != u.side]
            allies = [o for o in units if o.side == u.side]
            pol = seat_policy.get((u.side, u.slot), policy) if seat_policy else policy
            mv = pick(u, foes, allies, cells, local_mode, rule, turn, pol)
            if mv is None:
                continue
            cost = pay_cost(u, mv, rule)
            if u.ap < cost:
                continue
            u.ap -= cost
            if u.surcharge:
                u.surcharge = 0
            if u.discount:
                u.discount = 0
            if mv["recharge"] > 0:
                # Authored recharge includes the granting end tick, so the move
                # is locked for recharge-1 upcoming turns. Recharge 1 means
                # usable again next turn. Recharge 2 skips one turn.
                skip = max(0, mv["recharge"] - 1)
                u.lock[mv["id"]] = turn + skip + 1
            if u.leak and False:
                pass
            if "streamlined_flow" in u.passives and u.hp > 0.70 * u.maxhp:
                u.md_stage = max(-6, u.md_stage - 1)
            packets = cast_damage(u, foes, allies, mv, cells, local_mode)
            apply_utility(u, foes, mv)
            if "kindling" in u.passives and packets:
                for foe, _dmg in packets:
                    if foe.alive:
                        foe.kindled = max(foe.kindled, 1)
            for foe, dmg in packets:
                if not foe.alive:
                    continue
                foe.hp -= dmg
                if foe.hp <= 0:
                    foe.hp = 0
                    foe.alive = False
                    if first_ko is None:
                        first_ko = turn
                        ko_side = u.side
        for u in units:
            if not u.alive:
                continue
            if u.rugged:
                u.hp -= max(1, int(round(u.maxhp * 0.0625)))
                u.rugged -= 1
            if u.drip:
                u.hp = min(u.maxhp, u.hp + max(1, int(round(u.maxhp * 0.06))))
                u.drip -= 1
            if u.kindled:
                u.hp -= max(1, int(round(u.maxhp * 0.06)))
                u.kindled -= 1
            if u.pumped:
                u.ap = min(rule["cap"], u.ap + 1)
                u.pumped -= 1
            if u.hp <= 0 and u.alive:
                u.hp = 0
                u.alive = False
                if first_ko is None:
                    first_ko = turn
                    ko_side = 1 - u.side
        alive_sides = {u.side for u in units if u.alive}
        if len(alive_sides) < 2:
            break
    faster = None
    if start_speed.get(0, 0) > start_speed.get(1, 0):
        faster = 0
    elif start_speed.get(1, 0) > start_speed.get(0, 0):
        faster = 1
    return {
        "first_ko": first_ko,
        "ko_side": ko_side,
        "faster": faster,
        "faster_ko": faster is not None and ko_side == faster and first_ko is not None,
        "speed_edge": faster is not None,
    }


def summarize(rows: list[dict]) -> dict:
    sample = [r["first_ko"] if r["first_ko"] is not None else UNFINISHED for r in rows]
    n = len(rows)
    edged = [r for r in rows if r["speed_edge"] and r["first_ko"] is not None]
    return {
        "n": n,
        "median": round(statistics.median(sample), 2) if sample else None,
        "by2": round(sum(1 for r in rows if r["first_ko"] is not None and r["first_ko"] <= 2) / n, 4) if n else None,
        "over7": round(sum(1 for r in rows if r["first_ko"] is None or r["first_ko"] > 7) / n, 4) if n else None,
        "unfinished": round(sum(1 for r in rows if r["first_ko"] is None) / n, 4) if n else None,
        "faster_ko": round(sum(1 for r in edged if r["faster_ko"]) / len(edged), 4) if edged else None,
        "edged": len(edged),
    }


def flag_cell(cell: dict) -> list[str]:
    flags = []
    if cell["median"] is not None and (cell["median"] > 7 or (cell["over7"] or 0) >= 0.20):
        flags.append("stall")
    if (cell["by2"] or 0) >= 0.45 and (cell["faster_ko"] or 0) >= 0.80:
        flags.append("first-mover")
    if (cell["by2"] or 0) >= 0.50:
        flags.append("two-turn")
    return flags


def afford_turn(cost: int, rule: dict, cap_turns: int = 8) -> int | None:
    ap = 0
    for turn in range(1, cap_turns + 1):
        gain = rule["t1"] if turn == 1 else rule["later"]
        ap = min(rule["cap"], ap + gain)
        if ap >= cost:
            return turn
    return None


def greedy_reaches(best_cost: int, chip_cost: int, rule: dict, turns: int = 8) -> int | None:
    """Spend the chip whenever it is affordable. Return the turn the heavy becomes affordable, if any."""
    ap = 0
    for turn in range(1, turns + 1):
        gain = rule["t1"] if turn == 1 else rule["later"]
        ap = min(rule["cap"], ap + gain)
        if ap >= best_cost:
            return turn
        if ap >= chip_cost:
            ap -= chip_cost
    return None


def build_inventory(moves, pools, species):
    learners = defaultdict(list)
    for sid, pool in pools.items():
        for mid in pool["moves"]:
            learners[mid].append(sid)
    sources = []
    for mv in moves.values():
        kinds = []
        if mv["gain"]:
            kinds.append(f"GainAP {mv['gain']}")
        if mv["drain"]:
            kinds.append(f"DrainAP {mv['drain']}")
        if mv["steal"]:
            kinds.append(f"StealAP {mv['steal']}")
        if mv["surcharge"]:
            kinds.append("NextMoveAPSurcharge 1")
        if mv["leak"]:
            kinds.append("Window -2 next turn start")
        if mv["bank"]:
            kinds.append("BankAPUntilNextTurn")
        if mv["thread"]:
            kinds.append("ThreadLock")
        if "MEVExtracted" in mv["status"]:
            kinds.append("MEVExtracted")
        if "MoveAPDiscountWhileHPAbove" in mv["utility"]:
            kinds.append("AP discount while HP high")
        if not kinds and mv["passive"] and "AP" in mv["desc"]:
            kinds.append("AP mentioned in text, utility cell empty")
        if not kinds:
            continue
        sources.append({
            "id": mv["id"], "name": mv["name"], "type": mv["type"], "rarity": mv["rarity"],
            "cat": mv["cat"], "ap": mv["ap"], "power": mv["power"],
            "kinds": kinds, "learners": sorted(learners.get(mv["id"], [])),
            "recharge": mv["recharge"],
        })
    sources.sort(key=lambda r: (r["type"], r["id"]))
    return sources


def hist_and_curve(moves, pools, species, hp_min, hp_max):
    play = playable(species)
    board = {}
    for band in ("mid", "late"):
        rows = [progressed(sp, band, False, hp_min, hp_max) for sp in play]
        board[band] = {k: int(round(statistics.median([r[k] for r in rows]))) for k in ("hp", "ma", "md", "ra", "rd", "spd")}
    learned = set()
    for pool in pools.values():
        if pool is None:
            continue
        learned.update(pool["moves"])
    # only playable pools
    learned = set()
    for sp in play:
        learned.update(pools.get(sp["id"], {}).get("moves", []))
    hist = defaultdict(int)
    by_rarity = defaultdict(lambda: defaultdict(int))
    for mv in moves.values():
        if mv["passive"]:
            continue
        hist[mv["ap"]] += 1
        by_rarity[mv["rarity"]][mv["ap"]] += 1
    curve = []
    med = board["mid"]
    for mv in moves.values():
        if not mv["damaging"] or mv["power"] <= 0:
            continue
        if mv["id"] not in learned:
            continue
        atk = med["ma"] if mv["melee"] else med["ra"]
        defn = med["md"] if mv["melee"] else med["rd"]
        if mv["override_def"] and mv["atk_stat"] == "MeleeDef":
            atk = med["md"]
        hits = (mv["hmin"] + mv["hmax"]) / 2
        acc = 1.0 if mv["acc"] <= 0 else mv["acc"] / 100.0
        dmg = expected_hit(mv["power"], atk, defn, 1.0, mv["rand_mult"]) * hits * acc
        spread = 2 if mv["targeting"] == "AllEnemies" else 1
        tempo = mv["ap"] + max(0, mv["recharge"] - 1) * 2 + mv["surcharge"]
        curve.append({
            "id": mv["id"], "rarity": mv["rarity"], "type": mv["type"], "ap": mv["ap"],
            "power": mv["power"], "dmg": round(dmg, 2), "per_ap": round(dmg / mv["ap"], 2) if mv["ap"] else None,
            "spread_dmg": round(dmg * spread, 2),
            "per_tempo": round((dmg * spread) / tempo, 2) if tempo else None,
        })
    return {"board": board, "hist": {str(k): hist[k] for k in sorted(hist)}, "curve": curve,
            "by_rarity": {r: {str(k): v for k, v in sorted(d.items())} for r, d in by_rarity.items()}}


def best_lines(species, moves, pools, hp_min, hp_max, cells):
    play = playable(species)
    out = []
    for sp in sorted(play, key=lambda s: s["id"]):
        kit = [moves[m] for m in pools.get(sp["id"], {}).get("moves", []) if m in moves and moves[m]["damaging"] and (moves[m]["power"] > 0 or moves[m]["override_def"])]
        if not kit:
            continue
        for band in ("mid", "late"):
            me = progressed(sp, band, False, hp_min, hp_max)
            # score against the median foe of the same band, neutral
            foe_stats = None
            rows = []
            for cost_rule, rule in RULES.items():
                pass
            actor = Unit(sp["id"], me, sp["type"], 0, 0, kit, set())
            # dummy foe is not needed if we score by power*hits; use a neutral median body
            med_list = [progressed(o, band, False, hp_min, hp_max) for o in play]
            med = {k: statistics.median([r[k] for r in med_list]) for k in ("hp", "ma", "md", "ra", "rd", "spd")}
            foe = Unit("median", {k: int(round(v)) for k, v in med.items()}, "Node", 1, 0, [], set())
            scored = []
            for mv in kit:
                scored.append((estimate(actor, foe, mv, {}, "signature"), mv))
            scored.sort(key=lambda t: t[0], reverse=True)
            best = scored[0][1]
            chips = [mv for mv in kit if mv["ap"] <= 2]
            chip = min(chips, key=lambda mv: mv["ap"]) if chips else None
            entry = {
                "id": sp["id"], "band": band, "best": best["id"], "best_ap": best["ap"],
                "best_power": best["power"], "best_dmg": round(scored[0][0], 1),
                "chip": chip["id"] if chip else None, "chip_ap": chip["ap"] if chip else None,
                "afford": {}, "greedy_reaches": {},
            }
            heavy_cost = best["ap"] + (1 if best["ap"] >= 3 else 0)
            for name, rule in RULES.items():
                cost = best["ap"] + (rule["heavy"] if best["damaging"] and best["ap"] >= 3 else 0)
                entry["afford"][name] = afford_turn(cost, rule)
                if chip:
                    entry["greedy_reaches"][name] = greedy_reaches(cost, chip["ap"], rule)
                else:
                    entry["greedy_reaches"][name] = entry["afford"][name]
            out.append(entry)
    return out


def denial_calendar(rule_name: str, pressure: str, spend: int, turns: int = 8) -> list[int]:
    rule = RULES[rule_name]
    ap = 0
    leak_armed = False
    drained_left = 0
    windows = []
    for turn in range(1, turns + 1):
        gain = rule["t1"] if turn == 1 else rule["later"]
        if drained_left > 0:
            gain = max(0, gain - 1)
            drained_left -= 1
        ap = min(rule["cap"], ap + gain)
        if pressure == "leak" and leak_armed:
            ap = max(0, ap - 2)
        if pressure in ("tax", "skim") and ap > 0:
            ap -= 1
        windows.append(ap)
        if spend and ap >= spend:
            ap -= spend
        if pressure == "leak":
            leak_armed = True
        if pressure == "drained":
            drained_left = max(drained_left, 1)
    return windows


def run_grids(specs, moves, pools, cells, hp_min, hp_max):
    ids = [sp["id"] for sp in sorted(playable(specs), key=lambda s: s["id"])]
    pairs = [(a, b) for a in ids for b in ids if a != b]
    n = len(ids)
    teams = []
    for i in range(n):
        a = (ids[i], ids[(i + 5) % n])
        b = (ids[(i + 1) % n], ids[(i + 8) % n])
        if len(set(a + b)) < 4:
            b = (ids[(i + 2) % n], ids[(i + 11) % n])
        teams.append((a, b))
    scripted = [
        (("kitsauto", "deghoul"), ("validape", "gilarime")),
        (("crackett", "kodiax"), ("keyper", "balloom")),
        (("blockwyrm", "cinislug"), ("validape", "deghoul")),
        (("keyper", "kitsauto"), ("balloom", "rattlestake")),
        (("marrowhead", "forkrook"), ("hopoch", "minefolk")),
    ]
    for a, b in scripted:
        if all(x in specs for x in a + b):
            teams.append((a, b))
    grid = {"1v1": {}, "2v2": {}}
    policies = ("greedy", "bank")
    for fmt, jobs in (("1v1", pairs), ("2v2", teams)):
        for band in ("mid", "late"):
            for rule_name in RULES:
                for taper in (False, True):
                    for mode in ("signature", "legacy"):
                        for policy in policies:
                            key = f"{band}|{rule_name}|{'taper' if taper else 'live'}|{mode}|{policy}"
                            rows = []
                            if fmt == "1v1":
                                for a, b in jobs:
                                    rows.append(fight(
                                        specs, moves, pools, cells, band, rule_name, taper, mode, policy,
                                        [(a, 0, 0), (b, 1, 0)], hp_min, hp_max))
                            else:
                                for (a0, a1), (b0, b1) in jobs:
                                    rows.append(fight(
                                        specs, moves, pools, cells, band, rule_name, taper, mode, policy,
                                        [(a0, 0, 0), (a1, 0, 1), (b0, 1, 0), (b1, 1, 1)], hp_min, hp_max))
                            cell = summarize(rows)
                            cell["flags"] = flag_cell(cell)
                            grid[fmt][key] = cell
                            print(f"{fmt} {key} median {cell['median']} by2 {cell['by2']} over7 {cell['over7']} flags {cell['flags']}", flush=True)
    return grid, {"pairs": len(pairs), "teams": len(teams)}


def denial_fights(specs, moves, pools, cells, hp_min, hp_max):
    """Scripted fights for how much denial moves the first KO.

    A blank first KO means the fight reached 12 turns with nobody down. Keyper
    clicking Leak every turn deals no damage, so a 1v1 of that policy does not
    end. The 2v2 rows put a chipper next to the denier so the lock can be a kill.
    """
    out = []
    ones = [
        (("validape", "greedy"), ("kitsauto", "greedy"), "Both chip. Drained rides Bot's hit."),
        (("validape", "bank"), ("kitsauto", "greedy"), "Validape banks. Kitsauto chips."),
        (("gilarime", "greedy"), ("crackett", "greedy"), "Frozen versus Shard."),
        (("kodiax", "greedy"), ("keyper", "greedy"), "Mined versus Encrypted."),
        (("blockwyrm", "greedy"), ("cinislug", "greedy"), "Block versus Burned."),
        (("validape", "bank"), ("keyper", "deny"), "Validape banks. Keyper leads with Leak and never swings."),
        (("validape", "bank"), ("deghoul", "deny"), "Validape banks. Deghoul leads with Tax."),
    ]
    for (a, pa), (b, pb), note in ones:
        for taper in (False, True):
            for strip in (False, True):
                seats = {(0, 0): pa, (1, 0): pb}
                row = fight(
                    specs, moves, pools, cells, "mid", "current", taper, "signature", "greedy",
                    [(a, 0, 0), (b, 1, 0)], hp_min, hp_max, strip_riders=strip, seat_policy=seats)
                rev_seats = {(0, 0): pb, (1, 0): pa}
                rev = fight(
                    specs, moves, pools, cells, "mid", "current", taper, "signature", "greedy",
                    [(b, 0, 0), (a, 1, 0)], hp_min, hp_max, strip_riders=strip, seat_policy=rev_seats)
                out.append({
                    "pair": f"{a} ({pa}) vs {b} ({pb})", "note": note, "band": "mid",
                    "hp": "taper" if taper else "live",
                    "riders": "off" if strip else "on",
                    "policy": f"{pa}/{pb}",
                    "a_attacks_ko": row["first_ko"], "a_ko_side": row["ko_side"],
                    "b_attacks_ko": rev["first_ko"], "b_ko_side": rev["ko_side"],
                })
    duos = [
        ("keyper", "deny", "Leak plus a chipper against a banking Validape"),
        ("keyper", "greedy", "Same teams, Keyper chips instead of Leak"),
        ("deghoul", "deny", "Tax plus a chipper against a banking Validape"),
        ("deghoul", "greedy", "Same teams, Deghoul chips"),
    ]
    for denier, dpol, note in duos:
        for strip in (False, True):
            seats = {(0, 0): "bank", (0, 1): "greedy", (1, 0): dpol, (1, 1): "greedy"}
            row = fight(
                specs, moves, pools, cells, "mid", "current", False, "signature", "greedy",
                [("validape", 0, 0), ("gilarime", 0, 1), (denier, 1, 0), ("kitsauto", 1, 1)],
                hp_min, hp_max, strip_riders=strip, seat_policy=seats)
            out.append({
                "pair": f"{denier}+kitsauto vs validape+gilarime",
                "note": note, "band": "mid", "hp": "live",
                "riders": "off" if strip else "on", "policy": dpol,
                "a_attacks_ko": row["first_ko"], "a_ko_side": row["ko_side"],
                "b_attacks_ko": None, "b_ko_side": None,
            })
    return out


def dpa_summary(curve: list[dict]) -> dict:
    groups = defaultdict(list)
    rarity_groups = defaultdict(list)
    for row in curve:
        if row["type"] == "None" or row["per_ap"] is None:
            continue
        groups[row["ap"]].append(row["per_ap"])
        rarity_groups[row["rarity"]].append(row["per_ap"])
    def pack(d):
        return {str(k): {"n": len(v), "median": round(statistics.median(v), 2)} for k, v in sorted(d.items(), key=lambda kv: str(kv[0]))}
    return {"by_ap": pack(groups), "by_rarity": pack(rarity_groups)}


def afford_summary(lines: list[dict]) -> dict:
    out = {}
    for band in ("mid", "late"):
        subset = [r for r in lines if r["band"] == band]
        out[band] = {}
        for rule in RULES:
            turns = [r["afford"][rule] for r in subset if r["afford"][rule]]
            reached = [r["greedy_reaches"][rule] for r in subset]
            out[band][rule] = {
                "n": len(subset),
                "median_bank_turn": round(statistics.median(turns), 2) if turns else None,
                "bank_turn1": sum(1 for t in turns if t == 1),
                "bank_turn2": sum(1 for t in turns if t == 2),
                "bank_turn3plus": sum(1 for t in turns if t and t >= 3),
                "greedy_never": sum(1 for t in reached if t is None),
                "greedy_by_turn2": sum(1 for t in reached if t is not None and t <= 2),
            }
    return out


def main_sim(snap: Path, art: Path) -> None:
    specs = load_species(snap)
    moves = load_moves(snap)
    pools = load_pools(snap)
    cells = load_cells(snap)
    play = playable(specs)
    hp_min = min(s["hp"] for s in play)
    hp_max = max(s["hp"] for s in play)
    inventory = build_inventory(moves, pools, specs)
    curve_pack = hist_and_curve(moves, pools, specs, hp_min, hp_max)
    lines = best_lines(specs, moves, pools, hp_min, hp_max, cells)
    calendars = {}
    for pressure in ("none", "drained", "tax", "skim", "leak"):
        calendars[pressure] = {
            "pass": denial_calendar("current", pressure, 0),
            "spend2": denial_calendar("current", pressure, 2),
            "spend3": denial_calendar("current", pressure, 3),
        }
    print("running grids", flush=True)
    grid, counts = run_grids(specs, moves, pools, cells, hp_min, hp_max)
    print("denial fights", flush=True)
    denial = denial_fights(specs, moves, pools, cells, hp_min, hp_max)
    # wall once, mid, current, signature, live and taper, 1v1 only, as a side measure
    wall_rows = {"live": [], "taper": [], "live_greedy": [], "taper_greedy": []}
    ids = [s["id"] for s in play]
    wall_ids = []
    for sp in play:
        kit = pools.get(sp["id"], {}).get("moves", [])
        if any(moves.get(m, {}).get("wall") for m in kit):
            wall_ids.append(sp["id"])
    for taper_name, taper in (("live", False), ("taper", True)):
        for a in wall_ids:
            for b in ids:
                if a == b:
                    continue
                wall_rows[taper_name].append(fight(
                    specs, moves, pools, cells, "mid", "current", taper, "signature", "wall",
                    [(b, 0, 0), (a, 1, 0)], hp_min, hp_max))
                wall_rows[taper_name + "_greedy"].append(fight(
                    specs, moves, pools, cells, "mid", "current", taper, "signature", "greedy",
                    [(b, 0, 0), (a, 1, 0)], hp_min, hp_max))
    result = {
        "hp_min": hp_min, "hp_max": hp_max,
        "playable": sorted(s["id"] for s in play),
        "counts": counts,
        "board": curve_pack["board"],
        "hist": curve_pack["hist"],
        "by_rarity_cost": curve_pack["by_rarity"],
        "dpa": dpa_summary(curve_pack["curve"]),
        "inventory": inventory,
        "afford_summary": afford_summary(lines),
        "afford_lines": lines,
        "calendars": calendars,
        "grid": grid,
        "denial": denial,
        "wall_ids": wall_ids,
        "wall_mid": {k: summarize(v) for k, v in wall_rows.items()},
        "matrix_cells": len(cells),
        "meme_attacker_cells": sum(1 for (a, _d) in cells if a == "Meme"),
    }
    art.mkdir(parents=True, exist_ok=True)
    (art / "ap_economy_tempo_v3_sim.json").write_text(json.dumps(result), encoding="utf-8")
    print("wrote", art / "ap_economy_tempo_v3_sim.json", flush=True)


def cell(grid, fmt, key):
    return grid[fmt][key]


def fmt_pct(x):
    if x is None:
        return "n/a"
    return f"{x * 100:.1f}%"


def write_doc(art: Path) -> None:
    result = json.loads((art / "ap_economy_tempo_v3_sim.json").read_text(encoding="utf-8"))
    check_path = art / "ap_economy_tempo_v3_check.json"
    check = json.loads(check_path.read_text(encoding="utf-8")) if check_path.exists() else None
    grid = result["grid"]

    def C(fmt, band, rule, hp, chem, policy="greedy"):
        return grid[fmt][f"{band}|{rule}|{hp}|{chem}|{policy}"]

    def line(fmt, band, rule, hp, chem, policy="greedy"):
        c = C(fmt, band, rule, hp, chem, policy)
        flags = ",".join(c["flags"]) if c["flags"] else ""
        return f"| {fmt} | {band} | {rule} | {hp} | {chem} | {policy} | {c['median']} | {fmt_pct(c['by2'])} | {fmt_pct(c['over7'])} | {fmt_pct(c['faster_ko'])} | {flags} |"

    rules = ("current", "income1", "heavy1", "open1")
    rows = []
    for fmt in ("1v1", "2v2"):
        for band in ("mid", "late"):
            for rule in rules:
                for hp in ("live", "taper"):
                    for chem in ("signature", "legacy"):
                        rows.append(line(fmt, band, rule, hp, chem, "greedy"))
    bank_rows = []
    for fmt in ("1v1", "2v2"):
        for band in ("mid", "late"):
            for rule in rules:
                for hp in ("live", "taper"):
                    bank_rows.append(line(fmt, band, rule, hp, "signature", "bank"))

    cur_mid_1 = C("1v1", "mid", "current", "live", "signature")
    cur_mid_2 = C("2v2", "mid", "current", "live", "signature")
    cur_late_1 = C("1v1", "late", "current", "live", "signature")
    cur_late_2 = C("2v2", "late", "current", "live", "signature")
    tap_mid_1 = C("1v1", "mid", "current", "taper", "signature")
    tap_mid_2 = C("2v2", "mid", "current", "taper", "signature")
    inc_mid_1 = C("1v1", "mid", "income1", "live", "signature")
    open_mid_1 = C("1v1", "mid", "open1", "live", "signature")
    heavy_mid_1 = C("1v1", "mid", "heavy1", "live", "signature")
    leg_mid_1 = C("1v1", "mid", "current", "live", "legacy")
    both = C("1v1", "mid", "income1", "taper", "signature")
    both_late = C("1v1", "late", "income1", "taper", "signature")
    open_tap = C("1v1", "mid", "open1", "taper", "signature")
    heavy_tap = C("1v1", "mid", "heavy1", "taper", "signature")

    stall_cells = []
    fast_cells = []
    for fmt in ("1v1", "2v2"):
        for key, c in grid[fmt].items():
            if "stall" in c["flags"]:
                stall_cells.append(f"{fmt} {key} median {c['median']} over7 {fmt_pct(c['over7'])}")
            if "two-turn" in c["flags"] and "greedy" in key and "current" in key:
                fast_cells.append(f"{fmt} {key} by2 {fmt_pct(c['by2'])}")

    aff = result["afford_summary"]
    dpa = result["dpa"]
    board = result["board"]
    hist = result["hist"]
    cals = result["calendars"]

    def src_table():
        lines_out = ["| Move | Type | Rarity | AP | What it does to AP | Learned by |",
                     "| --- | --- | --- | ---: | --- | --- |"]
        for row in result["inventory"]:
            who = ", ".join(row["learners"]) if row["learners"] else "no pool"
            lines_out.append(f"| `{row['id']}` | {row['type']} | {row['rarity']} | {row['ap']} | {'; '.join(row['kinds'])} | {who} |")
        return "\n".join(lines_out)

    def afford_table():
        lines_out = ["| Band | Rule | Median turn the best hit is payable if they pass | Payable on turn 2 or earlier | Greedy chip never pays it |",
                     "| --- | --- | ---: | ---: | ---: |"]
        for band in ("mid", "late"):
            for rule in rules:
                s = aff[band][rule]
                lines_out.append(f"| {band} | {rule} | {s['median_bank_turn']} | {s['bank_turn1'] + s['bank_turn2']} of {s['n']} | {s['greedy_never']} of {s['n']} |")
        return "\n".join(lines_out)

    def cal_row(name, key):
        return f"| {name} | {', '.join(str(x) for x in cals[key]['pass'])} | {', '.join(str(x) for x in cals[key]['spend2'])} |"

    check_line = "Checker JSON was not present."
    fail_lines = ""
    if check:
        check_line = f"**{check['pass']} PASS, {check['fail']} FAIL, {check['claims']} claims.**"
        fails = [r for r in check["rows"] if not r["ok"]]
        if fails:
            fail_lines = "\n".join(f"- FAIL `{r['id']}`: {r['detail']}" for r in fails)
        else:
            fail_lines = "No failing claims."

    # denial deltas
    denial_lines = ["| Pair | Band | HP | Riders on, A attacks / B attacks | Riders off, A attacks / B attacks |",
                    "| --- | --- | --- | --- | --- |"]
    grouped = defaultdict(dict)
    for row in result["denial"]:
        grouped[(row["pair"], row["band"], row["hp"])][row["riders"]] = row
    for key in sorted(grouped):
        on = grouped[key].get("on")
        off = grouped[key].get("off")
        if not on or not off:
            continue
        pair, band, hp = key
        def ko(v):
            return "no KO by 12" if v is None else str(v)
        denial_lines.append(
            f"| {pair} | {band} | {hp} | {ko(on['a_attacks_ko'])} / {ko(on['b_attacks_ko'])} | {ko(off['a_attacks_ko'])} / {ko(off['b_attacks_ko'])} |")

    headline = (
        f"The AP economy is readable and it is not the lever that makes mid and late fights short. "
        f"A body still opens at 0 and gains 2, cap 10, and only the active fighter gains it. "
        f"On the greedy click, which is what Aggressive actually does, the full mid 1v1 pair grid ({cur_mid_1['n']} fights) "
        f"has a first KO on turn {cur_mid_1['median']} and {fmt_pct(cur_mid_1['by2'])} are over by turn 2. "
        f"The bounded mid 2v2 sample ({cur_mid_2['n']} team pairs, both bodies swing, focus the lowest HP, expected damage so a hit does not whiff) "
        f"is turn {cur_mid_2['median']}, {fmt_pct(cur_mid_2['by2'])} by turn 2. "
        f"Late is {cur_late_1['median']} in 1v1 and {cur_late_2['median']} in 2v2. "
        f"The faster side does not own these KOs: mid 1v1 faster-side first KO is {fmt_pct(cur_mid_1['faster_ko'])}, "
        f"and the 2v2 sample is {fmt_pct(cur_mid_2['faster_ko'])}. Speed matters inside the turn. It is not a first-mover lock. "
        f"Making heavies cost one more AP (`heavy1`) leaves the mid 1v1 greedy median at {heavy_mid_1['median']} "
        f"and the two-turn share at {fmt_pct(heavy_mid_1['by2'])}. The chip is 2 AP, it is legal on turn 1, and the heavy is never the click. "
        f"Cutting income to 1 (`income1`) does lengthen the same cell to median {inc_mid_1['median']} and {fmt_pct(inc_mid_1['by2'])} by turn 2, "
        f"because the chip itself waits. Stacked on the HP taper that cell goes to median {both['median']} with {fmt_pct(both['over7'])} still going past 7, "
        f"and late 1v1 goes to median {both_late['median']} with {fmt_pct(both_late['over7'])} past 7. "
        f"That is the stall edge. The HP taper alone keeps the mid 1v1 median at {tap_mid_1['median']} "
        f"and cuts the two-turn share from {fmt_pct(cur_mid_1['by2'])} to {fmt_pct(tap_mid_1['by2'])}. "
        f"Mid 2v2 moves from {cur_mid_2['median']} to {tap_mid_2['median']} and {fmt_pct(tap_mid_2['by2'])} are still over by turn 2. "
        f"Signature-only is already the engine. Replaying the old matrix statuses (`legacy`) on the same greedy mid 1v1 lands at {leg_mid_1['median']} "
        f"against the live {cur_mid_1['median']}."
    )

    stall_text = "\n".join(f"- {s}" for s in stall_cells) if stall_cells else "- No greedy or bank cell in this grid crossed the stall line (median over 7, or more than 20% of fights still going past 7)."
    fast_text = "\n".join(f"- {s}" for s in fast_cells[:12]) if fast_cells else "- None."

    wall = result["wall_mid"]
    text = f"""# AP economy and tempo, v3

**PROPOSAL** except where a line is marked as already decided or already in this snapshot. Nothing here edits gameplay data. The source of truth is the unzipped snapshot `chainbound_combat_snapshot_slim_20261101_0627` (local tree, 2026-11-01 about 6:27 AM CST, uncommitted work included). The repo checkout was not used for facts.

Checker: `ap_economy_tempo_v3_check.py`. {check_line} A check id in the text is that row. Sim: `ap_economy_tempo_v3_sim.py`. Every fight number below is from that script. Unfinished fights count as turn 12 in the median. The sim is a bounded mirror (one action, Speed order, signature rider bodies, expected hit at roll 0.925). It is not the Unity resolver.

## (a) Headline

{headline}

The worst problems that are actually about AP are not the regen rate. They are the denial tools that do not belong to Bot, and the Bot kit that no longer has a denial button. Memory Leak still removes 2 after regen with no recharge, so a passer sits at 2 forever and a body that spends 2 sits at 0. Transaction Tax still steals the point it removes, so Deghoul banks while the victim does not. Kitsauto's learned moves are Fox Feint, Blade Flurry, Multi-Thread Shot, Script Loop, and a typeless strike. Packet Skim, Thread Lock, and MEV Extract are in the catalog and in no pool. Bot's live denial is the Drained reaction, and it only lands on an advantage hit. [AP-LEAK] [AP-TAX-STEAL] [AP-KITS-NO-DRAIN] [AP-SKIM-UNPOOLED] [AP-SIG-BOT]

AP pacing is a poor survivability lever next to the HP taper. Raising the cost of 3 AP and 4 AP moves does not touch the turn-1 chip that ends the short fights. Slowing everyone's income does touch that chip, and it is also the change that walks the long 1v1s into the stall flag. Do not ship a full income cut and the full taper together. The taper is the lever that cuts two-turn kills without taking the chip off turn 1. It does not, by itself, get this 2v2 sample off turn 2.

Opening the first turn at 1 AP and then returning to +2 (`open1`) is the only pacing proposal that aims at turn 1 without taxing every later turn. The mid 1v1 median stays {open_mid_1['median']} while the two-turn share falls from {fmt_pct(cur_mid_1['by2'])} to {fmt_pct(open_mid_1['by2'])}. With the taper the median is {open_tap['median']} and {fmt_pct(open_tap['by2'])} are over by turn 2, and the past-7 share is {fmt_pct(open_tap['over7'])}. It is still a **PROPOSAL**, and it changes the feel of turn 1: the 2 AP chip is not legal until turn 2. `heavy1` plus the taper stays at median {heavy_tap['median']} on that same cell, which is the taper doing the work.

On the five species that learn a wall, opening with that wall moves the live median from {wall['live_greedy']['median']} to {wall['live']['median']} (by turn 2 {fmt_pct(wall['live_greedy']['by2'])} to {fmt_pct(wall['live']['by2'])}). The taper on those same tanks, with no wall click, moves the median from {wall['live_greedy']['median']} to {wall['taper_greedy']['median']}. Wall plus taper lands at {wall['taper']['median']}, and {fmt_pct(wall['taper']['over7'])} of those fights run past 7. The wall helps the body that spends the turn casting it. It is not what pulls the full 2v2 sample off turn 2, and stacking it on the full taper is the long-fight cell.

## What is already in this snapshot

Checked before any proposal. The 2026-10-31 chemistry decisions are in the engine. The HP taper, the v3 cost-curve edits, and the v3 wall edits are not.

- Signature is the only reaction path. `TryGetReaction` reads `SignatureChemistryRules` and does not read the cell's authored status. There is no chemistry mode switch. Backlash returns `Retired` and applies nothing. [AP-SIG-LIVE] [AP-NO-OVERRIDE-BRANCH] [AP-BACKLASH-RETIRED]
- Prime and Surge stay off. `enableChainMarks` defaults false, the asset does not turn it on, and the resolver gates the call. [AP-CHAINMARKS-OFF] [AP-SURGE-GATED]
- The HP taper is not applied. Keyper is still 102, Validape 156, Blockwyrm 168, Cofi 168. Ghost is 0. [AP-HP-NOT-TAPERED] [AP-GHOST-0]
- Bulwark Blow is still 3 AP, power 50. Transaction Tax still steals 1. Cryo Ray's Speed −2 is still 25%. The four proposed power-34 taps are not in the catalog. Ember Wall is still 50% melee, 2 AP, and a 1 AP retaliate. [AP-BULWARK] [AP-TAX-STEAL] [AP-CRYO] [AP-NO-TAPS] [AP-EMBER]
- Hammer Sync is 3 AP, power 80, Legendary, Validape's signature. All-In is Mythic, power 100, minimum 4, ally AP wipe, recharge 2, and in no pool. The power-64 2 AP spine is gone. [AP-HAMMER-3] [AP-ALLIN] [AP-ALLIN-UNPOOLED] [AP-SPINE-GONE]
- Fuel Surge is in no pool. AP Reserve is Rattlestake's signature. [AP-FUEL-UNPOOLED] [AP-RESERVE-POOLED]

{fail_lines}

## (b) Status of the earlier AP and tempo findings

Status is against this snapshot. "Still true" is a fact. "Obsolete" means the catalog or the engine moved. "Still open" means a proposal or a defect that is still sitting there. Check ids are the rows that pin the current fact.

### AP economy, 2026-10-17

| Id | Finding | Status |
| --- | --- | --- |
| E1 | Start at 0, gain +2, cap 10, bench does not regen | **Still true** [AP-START-ZERO] [AP-REGEN-CONST] [AP-CAP-CONST] [AP-ACTIVE-ONLY] |
| E2 | Turn 1 window is 2 AP, so a 3 needs a pass | **Still true**, and it is the whole heavy calendar |
| E3 | Catalog tops out at 3 AP and the power-64 2 AP spine is the early nuke | **Obsolete.** Costs run through 6. The spine is gone. [AP-HAS-COST-4] [AP-SPINE-GONE] |
| E4 | All-In is a free 98-power common | **Obsolete.** Mythic, 4 AP minimum, power 100, unpooled. [AP-ALLIN] |
| E5 | Denial does not meet the 2 AP hit, because it lands after the spend | **Partly obsolete.** Drained now cuts the next regen instead of ticking at the end step, so a maintained Drained does skip the following 2 AP chip. A same-turn drain still cannot unpay a move. [AP-DRAINED-IS-REGENCUT] |
| E6 | Thread Lock expires before it can block the next regen | **Still true as a gap, and the move is unpooled.** The clock queues it, and the service blocks Gain, but no pool learns it. [AP-THREADLOCK] [AP-THREAD-UNPOOLED] |
| E7 | Aggressive scores non-damage at 0.1 and will not press denial | **Still true.** [AP-AGG-01] |
| E8 | AP Boost recharge freezes on the bench | **Fixed.** Recharge ticks on the bench. [AP-BENCH-RECHARGE] |
| E9 | Cap drains at 2 per target and refund a whiff | **Still open.** Drain still floors at 0 and has no counter. [AP-DRAIN-FLOOR] [AP-NO-DRAIN-CAP] |

### AP economy v2, 2026-10-19

| Id | Finding | Status |
| --- | --- | --- |
| V2-1 | Ten moves at 4 AP, one at 6, none at 5, 211 rows | **Changed.** None at 5 is still true. The 4 AP and 6 AP counts moved with the ladder. See the histogram in (c). [AP-NO-COST-5] [AP-ROWCOUNT] |
| V2-2 | Keep the 4 AP heavies; a move to 6 kills them | **Still the right call, and several of those heavies are no longer 4.** Hammer Sync is 3. Deep Dig and Gas War are still 4. [AP-HAMMER-3] [AP-DEEP-4] [AP-GASWAR-4] |
| V2-3 | Gas War is ranged on melee bodies and the surcharge makes it lose to Gas Bump | **Still open**, and RV2-D3 already kept the surcharge. This round does not take it off. [AP-GASWAR-4] |
| V2-4 | Cryo Ray and Deep Dig lose per AP to their own 2 AP rares | **Changed for Cryo Ray's cost.** Cryo Ray is 3 AP, power 80. The 25% slow is still the open hole. Deep Dig is still 4 / 72. [AP-CRYO] [AP-DEEP-4] |
| V2-5 | AI may pass only for a threshold heavy | **Still open, and the later AI round narrowed it further.** Aggressive still has no bank. [AP-AGG-NO-BANK] |
| V2-6 | System Reset text and the constants disagree with the rows | **Still open as a docs mismatch.** The damaging ceiling constant is 5 and the utility ceiling constant is 2, while the catalog uses 0 through 6. [AP-DMG-MAX] [AP-UTIL-MAX] |

### AP denial endgame, 2026-10-22

| Id | Finding | Status |
| --- | --- | --- |
| D1 | Memory Leak every turn holds a passer at 2 and a 2 AP spender at 0. The 4 AP hammer never comes | **Still true, at the new costs.** The calendar below is the same shape for a 3 AP hammer. Leak has no recharge and Keyper still learns it. [AP-LEAK] [AP-LEAK-POOLED] |
| D2 | Tax alone or Skim alone delays a hammer to about turn 4. Together, if both are faster, the bar stays at 0 | **Tax is still true. Skim is unpooled**, so the two-move lock is not a learned pair. [AP-TAX-POOLED] [AP-SKIM-UNPOOLED] |
| D3 | A cap of 2 removed AP does not break the leak lock | **Still true.** The leak is 2, equal to the cap, so the cap never fires. |
| D4 | One-turn recharge on Leak frees a passer on the gap turn | **Still open.** Recharge is 0. [AP-LEAK] |
| D5 | Bot's learned denial is Packet Skim, and that is the right size | **Obsolete, and the identity got worse.** Skim left every pool. Kitsauto's signature is Fox Feint, a once-per-battle dodge, not a drain. [AP-KITS-NO-DRAIN] [AP-SKIM-EXISTS] |
| D6 | The lock that ends games is Encrypted, not Bot | **Still true.** |
| D7 | Drained is −1 at each end step for 3 turns | **Obsolete as a clock.** Drained cuts the next turn-start regen by 1. The CSV still says duration 3 and end-step −1. The code skips that end-step when the regen cut applies. [AP-DRAINED-IS-REGENCUT] [AP-DRAINED-CATALOG-STALE] |
| D8 | Ember's drain lands after the move is paid and often whiffs | **Still true.** [AP-EMBER] |

### Tempo and counterplay, 2026-10-20

| Id | Finding | Status |
| --- | --- | --- |
| T1 | A 4 AP heavy is not what makes fights short. A 2 AP hit on turn 1 into a fragile body is | **Still true, and the heavy is often 3 AP now.** The greedy grid's two-turn share is the chip, not the bank. |
| T2 | Ember Wall shuts a banked heavy and does not stop a faster turn-1 hit | **Still true.** This sim's wall subset does not move the short fights off turn 2 by itself. |
| T3 | Fragile bodies drive the outcomes | **Still true.** The taper spends its largest percent on those bodies. It is still the better lever. |
| T4 | Memory Leak plus Packet Skim locks a lone banker and still loses the 2v2 because both defenders spend the action | **Half obsolete.** Skim is unpooled. Leak alone is still the lock. |
| T5 | Fuel Surge plus a melee heavy is a real bank one-shot | **Obsolete as a learned line.** Fuel Surge is in no pool. [AP-FUEL-UNPOOLED] |

## (c) Inventory

### Rules

| Rule | Value | Where |
| --- | --- | --- |
| Start AP | 0 | `ChainlingInstance.currentAP` is an unset int. [AP-START-ZERO] |
| Active income | +2 at the start of the turn, including turn 1, after pending turn-start statuses | `apPerTurn: 2`, `AP_PER_TURN`, `ProcessStartOfTurn`. [AP-REGEN-ASSET] [AP-REGEN-CALL] |
| Bench income | None. The bench keeps the AP it left with until a swap overwrites it | Regen walks `activeIndices` only. [AP-ACTIVE-ONLY] [AP-BENCH-NO-REGEN] |
| Cap | 10, applied inside Gain and ClampAP | [AP-CAP-CLAMP] [AP-CAP-ASSET] |
| Carry-over | Yes, up to the cap. Nothing decays at the end of the turn | Gain only adds |
| Swap cost | 0. The incoming body copies the outgoing slot's current AP | [AP-SWAP-FREE] [AP-SWAP-INHERIT] |
| KO replacement | The corpse's AP is what the slot already held. Not re-measured as a second pool | Same slot continuity |
| Recharge | Ticks at end of turn and on the bench. Player-facing skipped turns are authored recharge minus 1. A sentinel of 999 is once per battle | [AP-BENCH-RECHARGE] [AP-BOOST] |
| Drained | Cuts that regen by 1. It does not also drain at the end step | [AP-DRAIN-CUT] [AP-DRAINED-IS-REGENCUT] |
| Floor | 0 | [AP-DRAIN-FLOOR] |
| STAB | Off | [AP-STAB-OFF] |
| Chemistry | Advantage 1.2, disadvantage 0.8. Signature status, one per attacking type. Meme has no signature | [AP-CHEM-12] [AP-MEME-NO-SIG] |

Non-passive catalog costs, from this snapshot's `Moves.csv`: {hist}.

Constants still say a damaging move tops out at 5 and a utility move at 2. The catalog does not obey either sentence. That is a comment mismatch, not a second ruleset. [AP-DMG-MAX] [AP-UTIL-MAX] [AP-SUPPORT-MAX]

### Mid and late boards the sim priced

Median of the 17 playable non-boss species. Mid is Cycle 2, IV 0, no picks. Late is Cycle 5, IV 5, 2 HP picks and 2 on the higher attack plus 1 on that defense. The taper is not in these boards.

| Band | HP | Melee atk/def | Ranged atk/def | Speed |
| --- | ---: | --- | --- | ---: |
| Mid | {board['mid']['hp']} | {board['mid']['ma']} / {board['mid']['md']} | {board['mid']['ra']} / {board['mid']['rd']} | {board['mid']['spd']} |
| Late | {board['late']['hp']} | {board['late']['ma']} / {board['late']['md']} | {board['late']['ra']} / {board['late']['rd']} | {board['late']['spd']} |

Taper formula used when a cell says taper: +36% at base HP {result['hp_min']} down to +28% at base HP {result['hp_max']}, linear, bosses excluded, applied to the base before Cycle growth. Playable ids: {", ".join(result["playable"])}.

### Damage per AP, learnable typed hits, mid board, neutral

Expected hit at roll 0.925, crit 6.25% × 1.5, accuracy as a chance, expected hits. No chemistry.

| Slice | n | Median damage per AP |
| --- | ---: | ---: |
""" + "\n".join(
        f"| AP {k} | {v['n']} | {v['median']} |" for k, v in dpa["by_ap"].items()
    ) + "\n" + "\n".join(
        f"| {k} | {v['n']} | {v['median']} |" for k, v in dpa["by_rarity"].items()
    ) + f"""

### Every AP gain, refund, drain, and denial source on a move row

Operational means the opcode exists on `UtilityEffectExecutor` or a named resolver method, not that an AI will press it. Empty utility cells are called out. Pool membership is this snapshot's `SpeciesMovePools.csv`.

{src_table()}

Hardcoded, so they are operational even with an empty utility cell:

- `immutable_ledger` grants +1 AP on the first hit the holder takes each turn, and that hit is cut 20%. Learned by Blockwyrm. [AP-LEDGER-EMPTY-UTIL]
- `uplink` grants +1 AP to an ally this Chainling just buffed, once per ally per turn. Learned by Validape. [AP-UPLINK-HARDCODED]
- Modifier section 3.1 (Spare Change, Rebate, Full Refund) refunds 1 AP on a roll. `CheckAPRefund` is the resolver path. It is a stamp, not a move.
- Chemistry, live: Gas applies Taxed (next move +1). Compressed applies Discount (next move −1, not a recharge move). Bot applies Drained (next regen −1). Node and Mined apply Pumped (+1 AP at the end step). [AP-SIG-GAS] [AP-SIG-COMPRESSED] [AP-SIG-BOT] [AP-SIG-NODE] [AP-SIG-MINED] [AP-PUMPED-EOT]
- `precision_focus` still describes a miss refund and ships an empty utility cell. It is not operational. [AP-FOCUS-EMPTY]
- Narration covers AP gained, AP refunded, and the blocked-gain line. The HUD draws up to 10 pips. [AP-NARR-GAIN] [AP-NARR-BLOCK] [AP-HUD-PIPS]

`Statuses.csv` still describes Drained as an end-step −1 for 3 turns. The clock does not do that. The card and the code disagree. [AP-DRAINED-CATALOG-STALE]

## (d) Measurement

### When the best damage line is payable

"Best" is the pool hit with the highest expected damage into the median body of that band. "Pass" means they spend nothing until it is affordable. "Greedy never" means a body that spends its cheapest chip whenever it can never holds enough AP for that best hit inside 8 turns. That is the Aggressive calendar.

{afford_table()}

Under current income, a pass pays almost every best hit on turn 2, because the best hit is usually 2 or 3 AP and turn 2 opens at 4. `income1` pushes that pass out. `heavy1` only moves the hits that already cost 3 or more. `open1` makes turn 1 a 1 AP window, so a 2 AP best hit waits until turn 2 and a 3 AP best hit still fits on turn 2 (1 + 2 = 3).

The greedy column is the important one. A 2 AP chip spends the regen every turn, so a 3 AP or 4 AP move stays unaffordable for as long as the chip is legal. Slowing income is the change that makes the greedy body actually touch its heavy. It does that by taking the chip away, not by making the heavy better.

### Denial calendars, current income

Action AP at the moment the victim would act. The denier is faster, so Tax and Skim resolve before the victim. Leak is armed on turn 1 and fires after regen from turn 2. Drained is applied on turn 1 and cuts later regens. Eight turns. A hammer of 3 is legal when the window is 3 or more. A hammer of 4 needs 4.

| Pressure | Pass, action AP | Spend 2 whenever able |
| --- | --- | --- |
{cal_row("None", "none")}
{cal_row("Drained, reapplied", "drained")}
{cal_row("Tax or Skim, 1", "tax")}
{cal_row("Memory Leak, −2 after regen", "leak")}

Leak is the lock: the pass column stays at 2, so a 3 AP move never becomes legal, and the spend-2 column falls to 0 after the first chip. Tax or Skim, alone, does not hold the bar at 0. On a passer the window steps 1, 2, 3, so a 3 AP move is one turn later than the unpressured pass (turn 2 at 4). Drained on a passer still climbs. Drained on a body that spends 2 makes the next regen 1, so the chip is legal every other turn. That delay is already what Bot's chemistry does on an advantage hit. It is not a lock.

### Scripted 1v1, denial on versus riders stripped

Same damage and the same 1.2, with the status body removed in the "off" column. First-KO turn. A blank means the fight hit 12 with no KO. Policy `deny` leads with Leak or Tax when that move is in the kit.

""" + "\n".join(denial_lines) + f"""

"No KO by 12" means the fight was still going at the cap. The first number is side A moving first in the seat list. The second number is the same pair with the seats swapped, and it is "no KO by 12" on a 2v2 row because that row was only run in one direction. Riders off keeps the 1.2 and drops the status body. A Leak click is a move, not a rider, so turning riders off does not stop Keyper from spending the turn on Leak. Compare the Leak row with the chip row, not the riders-off column, to see what the button costs.

### The grid

{result['counts']['pairs']} ordered 1v1 pairs of the 17 playable species. {result['counts']['teams']} bounded 2v2 team pairs (a rotation plus five scripted teams), no bench, focus the lowest HP foe. Greedy picks the highest expected damaging move it can pay. Bank passes for one turn when a move it can pay next turn deals at least 1.25× that, and it will spend a 0 AP setup if the kit has one. Signature is the live chart. Legacy replays the matrix asset's old status on the same advantage cell, with current effect bodies. That column is a counterfactual. The engine cannot select it.

Stall flag: median over 7, or at least 20% of fights still going past 7. Two-turn flag: at least half the fights KO by turn 2. First-mover flag: the faster side scores the first KO on at least 80% of speed-edged fights, and the cell is also a two-turn cell.

#### Greedy

| Format | Band | AP rule | HP | Chemistry | Policy | Median | By turn 2 | Past 7 | Faster side KO | Flags |
| --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
""" + "\n".join(rows) + """

#### Bank, signature only

| Format | Band | AP rule | HP | Chemistry | Policy | Median | By turn 2 | Past 7 | Faster side KO | Flags |
| --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
""" + "\n".join(bank_rows) + f"""

Cells the flags marked:

{stall_text}

Current-rule greedy cells that are still two-turn fights:

{fast_text}

Wall subset, mid, current AP, signature. The defender is one of the species that actually learns a wall ({", ".join(result["wall_ids"]) or "none"}), and the attacker is every other playable species. `greedy` is the same pairs with no wall click. `wall` spends the first legal turn on the wall, then greeds. This is a soak of those tanks, not the full 2v2 grid.

| HP | Defender policy | Median | By turn 2 | Past 7 |
| --- | --- | ---: | ---: | ---: |
| live | greedy | {wall['live_greedy']['median']} | {fmt_pct(wall['live_greedy']['by2'])} | {fmt_pct(wall['live_greedy']['over7'])} |
| live | opens with the wall | {wall['live']['median']} | {fmt_pct(wall['live']['by2'])} | {fmt_pct(wall['live']['over7'])} |
| taper | greedy | {wall['taper_greedy']['median']} | {fmt_pct(wall['taper_greedy']['by2'])} | {fmt_pct(wall['taper_greedy']['over7'])} |
| taper | opens with the wall | {wall['taper']['median']} | {fmt_pct(wall['taper']['by2'])} | {fmt_pct(wall['taper']['over7'])} |

Matrix cells in the asset: {result['matrix_cells']}. Cells with Meme as the attacker: {result['meme_attacker_cells']}. The signature function returns no reaction for Meme, so those cells do not gain a status. Meme stays the type with no chemistry package. [AP-MEME-NO-SIG]

## (e) AI

The wild and ranked brain is Aggressive. It passes only when the slot is empty or no legal move scored above zero. A damaging move scores damage per AP, plus a KO bonus, plus the chemistry preview that was added on the action. A non-damaging move scores 0.1. There is no "pass so the heavy is legal next turn" branch. [AP-AGG-NO-BANK] [AP-AGG-01]

`AIHelpers.ShouldBankForGreaterBlock` is the only bank, and Defensive and Utility call it. It passes only for a block above 50% mitigation that costs more than 2 AP and is not yet affordable. Ember Wall is 50% and 2 AP, so the gate skips it. Blockade is 60% and 3 AP, so the gate can pass, and the next click is then whatever else scored higher. Walls v3 already measured that the CPU does not cast these. [AP-BANK-BLOCK-ONLY]

Utility, which is the boss personality, scores a utility or support move at a flat 30 before it reads the opcode. Transaction Tax, AP Reserve, and a real chip land in that bucket for the category, not for the AP they move. The AI v3 proposal to score `GainAP`, `StealAP`, `DrainAP`, and `BankAPUntilNextTurn` as the AP they actually change is the right fix. This round does not add a second scorer.

What that means for tempo: the enemy does not bank, and it does not deny, unless the denial is a rider on a damaging move (Drained on a Bot advantage hit) or the personality is Utility and the category bonus happens to pick Tax. A proposal that only makes 4 AP moves come out later will not change a wild fight. The body is clicking the 2 AP move.

## (f) Bot

Bot is the AP-denial type on the type profile, and the starter triangle is still Node beats Frozen, Frozen beats Bot, Bot beats Node. The learned kit does not say denial.

Kitsauto learns `fox_feint` (Epic signature, once per battle, a dodge window), `blade_flurry` (Common, 2 AP, three hits of 12), `multi_thread_shot` (a small chance to gain 1 AP per hit), `script_loop`, and `refined_striker`. No drain, no steal, no Thread Lock. [AP-KITS-NO-DRAIN]

The denial Bot actually delivers in a fight is Drained, from the signature chart, on an advantage. It cuts the next regen by 1. Maintained, a 2 AP victim acts every other turn. That is fair, readable, and typed: you see the Drained pip, and you can spend a 1 AP move on the short turn. It is not a lock. It also only happens into the types Bot beats. Into a resist, Bot is just a fast multi-hit.

The tools that would lock are elsewhere, and two of them are signatures of other types:

- Memory Leak, Encrypted, Keyper, −2 after regen, every turn, plus a permanent Speed +2 on the user. No recharge. This is the lock. [AP-LEAK]
- Transaction Tax, Gas, Deghoul, steals 1. Same removal as Packet Skim, and Deghoul keeps the point. [AP-TAX-STEAL]
- Packet Skim, Thread Lock, MEV Extract, AP Drain, and AP Siphon are real cards with real opcodes and no pool. [AP-SKIM-UNPOOLED] [AP-THREAD-UNPOOLED] [AP-MEV-UNPOOLED]

That split fails the type rule. Bot should be the denial you can read. Encrypted and Gas should be the smaller, rarer versions, not the lock and the refund.

Counterplay that exists today: a 1 AP move still fits under Drained; a swap copies the slot AP and does not cost AP, so it does not escape a leak that will be recast; cleanse does not remove a chemistry Drained; Thread Lock is the hard version and nobody learns it, so there is no lockout loop in a learned Bot kit. The lockout loop that does exist is Keyper clicking Leak.

## (g) PROPOSALS

Ranked. None of these is a decision. Learn-pool rarity tiers stay a hard constraint. Starters keep a unique top-rarity signature. Wild pools stay three at the body tier or lower, one at that tier or one step up, and a signature that is strictly the highest. No new move ids. Build out cards that already exist.

1. **PROPOSAL. Do not change start AP, income, or the cap in this package.** Leave them at 0 / +2 / 10. `heavy1` does not lengthen the greedy fight. `income1` lengthens it by delaying the chip and is the cell that walks into stall once the taper is also on (late 1v1 median {both_late['median']}). `open1` is the only income edit that aims at turn 1 without taxing later turns, and it still makes turn 1 a poke turn. Hold it until Cronus says the taper was not enough. Do not ship `open1` and the full taper together without looking at Blockwyrm.

2. **PROPOSAL. The survivability package is the HP taper, not an AP retune, and not a wall percent.** Prefer the half taper the walls round already asked for if the full +36% to +28% feels long on Blockwyrm in Cronus's own play. This sim's full taper keeps the mid 1v1 greedy median at {tap_mid_1['median']} and cuts the two-turn share from {fmt_pct(cur_mid_1['by2'])} to {fmt_pct(tap_mid_1['by2'])}. Late 1v1 moves to {C('1v1','late','current','taper','signature')['median']}. Mid 2v2 in the sample moves from {cur_mid_2['median']} to {tap_mid_2['median']} and {fmt_pct(tap_mid_2['by2'])} are still over by turn 2. Walls stay at their current numbers. Opening a wall and also taking the full taper is the long cell on the tank subset (median {wall['taper']['median']}, {fmt_pct(wall['taper']['over7'])} past 7). Bosses stay out of the taper. Cofi's 168 does not move.

3. **PROPOSAL. Memory Leak gains a recharge of 1 (the card's "next turn" is one skipped recast).** Power stays 0, cost stays 2, the Speed +2 stays, the −2 stays. Rarity stays Legendary, and it stays Keyper's signature, so the pool band does not change. A passer who spends the open turn can pay a 3. A body that spends the open turn on a chip does not get the hammer, which is the fair version the denial round already described. Do not cut the −2 to −1 in the same change. One lever.

4. **PROPOSAL. Transaction Tax drains 1 and does not grant it.** Cost stays 1, rarity stays Epic, Deghoul stays the signature. The victim's calendar matches Skim. Deghoul stops banking a heavy off the same click that denied one. This is the cost-curve proposal, and it is still open. It does not add damage.

5. **PROPOSAL. Put `packet_skim` back on Kitsauto in place of `refined_striker`.** Skim is Bot, Common, 1 AP, drain 1, and the opcode already runs. Kitsauto is a starter, so the 3+1 wild band does not apply. Fox Feint stays the only Epic, so the unique-top rule holds. The other three stay. This is a membership change that obeys the starter rule, and it builds a card that already exists instead of inventing a tap. Do not also add Thread Lock or MEV Extract. Those are the lock and the unpooled end-step, and either one would fight Fox Feint for the top rarity or sit a second denial on the same starter. Script Loop's text can stay. Skim is the button that says denial.

6. **PROPOSAL. Do not drop Bulwark Blow to 2 AP in this package.** The cost-curve round wanted that because the move is under its rarity rate. It is also the change that gives Blockwyrm a turn-1 hit. That shortens the tank mirror this package is trying to leave alone. Leave it at 3 AP, power 50, Epic. If it is retuned later, retune it in a curve pass, not in the survivability pass.

7. **PROPOSAL. Do not add the four power-34 typed commons in this package.** They would be a legal common-for-common swap on four kits, and they would also be a harder turn-1 button than the typeless chip those kits press now. That is the opposite of a longer fight. Cryo Ray's Speed −2 becoming certain does not change the damage and does not change the AP calendar. It can ride along with a later Frozen pass. It is not a tempo lever. Gas War's surcharge stays, because RV2-D3 already kept it. Do not cut Gas War to 2 AP. That puts 72 power on turn 1.

8. **PROPOSAL. Leave the empty AP cards empty of new mechanics.** `precision_focus` can gain the miss-refund it already describes (refund 1 on a miss, no new status). That is a build-out, it is self-only, and it is not in a pool, so it does not need a pool edit. Do not give it a denial. Do not invent shielded AP, a second cap, or a new named status.

9. **PROPOSAL. Fix the Drained card so it matches the clock.** The status row should say the next regen is 1 lower, once, not "−1 at end of turn" for 3 turns. No mechanical change. The live clock is the one the sim used.

Combined package, in one sentence: keep +2, ship a taper (half if the full one stalls the tank), put one skipped turn on Memory Leak, make Tax a drain, and give Kitsauto Packet Skim back. Leave walls, heavy costs, and income alone. That lengthens the chip fight by about the taper's one turn, removes the lock, and makes Bot's denial a button you can read, without a second clock.

## (h) Implementation handoff

Paste-ready. The implementer does not commit or push. CRLF line endings on edited text files. Do not edit `Docs/GameTheory/`, `AgentScripts/`, or `Supabase/supabase/.temp/`. Re-export `gameplay-manifest.json` once, after the CSV and asset edits, not after each row.

**Phase 1, data only, no engine.** Edit `Docs/Specs/Combat/Data/Moves.csv` and `Docs/Specs/Combat/Data/SpeciesMovePools.csv`, then reimport.

- `memory_leak`: set `RechargeTurns` from 0 to 2 so the player-facing skip is 1. Leave AP 2, the window `ArmUtilityWindow:OwnerTurnStart:1:1:-2`, and the self Speed +2. Description says the foe loses 2 AP next turn and this move cannot be used again next turn.
- `transaction_tax`: replace `StealAP:1:100%:SingleEnemy:transaction_tax` with `DrainAP:1:100%:SingleEnemy:transaction_tax`. Cost stays 1. Description says it cuts 1 AP and does not give it to the user.
- Kitsauto's pool: replace `refined_striker` with `packet_skim` in the learnable list. Flagship stays `fox_feint`. Do not add `thread_lock` or `mev_extract`.
- `precision_focus`: add the utility the description already states, a 1 AP refund on a miss, using the existing refund hook. No new status id.
- `Statuses.csv` Drained: effect summary becomes "Next regen is reduced by 1." Leave the status id. Do not change Duration in a way that fights `StatusClock.IsTurnStartRegenCut`.

Acceptance, asserted, not described:

- Memory Leak's imported recharge is 2, and a cast on turn 1 cannot be selected on turn 2.
- Transaction Tax moves 1 AP off the target and the user's AP does not rise from that effect.
- Kitsauto's pool contains `packet_skim` and does not contain `refined_striker`. Fox Feint is the unique highest rarity in that pool.
- A Bot advantage hit still applies Drained, and the next turn-start regen is `apPerTurn - 1`.
- Start AP is 0, `apPerTurn` is 2, `apCap` is 10. This phase does not touch `CombatResolverConfig_Default.asset`.

**Phase 2, only if Cronus picks a taper.** Species base HP, bosses excluded, Ghost excluded. The full taper is `round(hp * (1 + p))` with p from 0.36 at HP {result['hp_min']} to 0.28 at HP {result['hp_max']}. The half taper is half those percents. One formula, not a hand-typed per-species list. Reimport species. Do not edit Cofi. Do not edit wall percents in the same phase.

Acceptance: Keyper's base HP is the tapered value and Blockwyrm's is the tapered value. Cofi stays 168. A mid-board Rare 2 AP into the median body takes one more turn than the pre-taper soak, and a fight that was already past 7 does not gain a second extra turn from a wall percent change, because no wall percent changed.

**Phase 3, export.** Reimport moves, pools, statuses, and species. Regenerate the gameplay manifest once. Run the AP ladder tests, the chemistry streamline tests, and a pool-rule test that fails if a wild pool breaks 3+1+strict signature or a starter has two moves at the top rarity.

Do not do these in this handoff: income changes, cap changes, Bulwark Blow's AP, new move ids, Thread Lock on a pool, wall percent edits, Prime and Surge.

## (i) Backlog

Sequenced against the handoffs that already exist. All of these are **PROPOSAL**.

1. Signature-live follow-through that is already in the engine stays put. Do not reopen overrides. The remaining chemistry text bug is the Drained card (proposal 9), and it is a one-line status copy fix in phase 1.
2. HP survivability taper, phase 2 here, after Cronus picks full or half. Walls v3 asked for the half taper beside unchanged walls. This round agrees that walls do not move the clock and that the taper does. Do not merge a wall-percent pass into it.
3. This round's denial fixes (Leak recharge, Tax drain, Skim on Kitsauto) can land in phase 1 before the taper, because they do not change damage and they do not depend on the HP numbers.
4. Cost-curve v3's Bulwark Blow cut and the four power-34 taps wait. They shorten the turn-1 click. Cryo Ray's certain slow can wait with them. Gas War's surcharge stays decided.
5. Burst ceiling's damage-ratio proposal is a different lever. It is not required for this package. If it lands, re-measure the taper, because both add turns and together they are the stall risk.
6. AI v3's payload scorer stays its own pass. After phase 1, Utility will still over-score Tax unless that scorer lands, but Tax will at least be a drain, so the mistaken click removes 1 instead of removing 1 and granting 1. Do not block phase 1 on the AI rewrite. Aggressive will not press Skim until a denial score exists. That is acceptable: the chemistry Drained still fires, and the button is there for the player and for a later scorer.
7. Empty-move build-out from the walls round (the breaker text on three catalog moves) does not interact with AP. It can land whenever. It is not this package.

## (j) Questions only Cronus can answer

1. **Does 2v2 also have to leave turn 2?** The full taper keeps the mid 1v1 median at {tap_mid_1['median']} and cuts its two-turn share from {fmt_pct(cur_mid_1['by2'])} to {fmt_pct(tap_mid_1['by2'])}. This sample's mid 2v2 moves from {cur_mid_2['median']} to {tap_mid_2['median']} and {fmt_pct(tap_mid_2['by2'])} are still over by turn 2. Default: accept that. Two attackers still swing. The income cut that pushes 2v2 off turn 2 is the same cut that stalls 1v1 once the taper is on. Blocks the choice between "taper only" and "taper plus an income cut".
2. **Full taper (+36% to +28%) or the half taper walls v3 asked for?** Default: half, bosses excluded, because the full taper plus any income cut is the cell this sim flags, and the full taper spends its biggest absolute HP on the bodies that were already slow. Blocks phase 2.
3. **Does turn 1 have to keep a 2 AP chip?** Default: yes. Keep +2. `open1` is the escape hatch if the taper is declined. Blocks proposal 1.
4. **May Kitsauto lose `refined_striker` for `packet_skim`?** Default: yes. The starter rule still holds, Fox Feint stays the unique Epic, and Bot gets a denial button that already exists. Blocks proposal 5.
5. **Is Memory Leak allowed to skip its next recast?** Default: yes, recharge authored 2, one skipped turn, the −2 unchanged. Blocks proposal 3. If the answer is no, the lock stays and no other legal denial tool in this package removes it.
6. **Does Tax keep the stolen point?** Default: no. It becomes a drain. Deghoul's signature stays the denial, it just stops refunding the denier. Blocks proposal 4.

## Reproduce

```
python3 ap_economy_tempo_v3_check.py /tmp/cb_snap /opt/cursor/artifacts
python3 ap_economy_tempo_v3_sim.py /tmp/cb_snap /opt/cursor/artifacts
python3 ap_economy_tempo_v3_sim.py --doc /opt/cursor/artifacts
```

{check_line}
"""
    (art / "AP_ECONOMY_TEMPO_V3_ANALYSIS.md").write_text(text, encoding="utf-8")
    print("wrote analysis", art / "AP_ECONOMY_TEMPO_V3_ANALYSIS.md")


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--doc":
        art = Path(sys.argv[2] if len(sys.argv) > 2 else "/opt/cursor/artifacts")
        write_doc(art)
        return
    snap = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/cb_snap")
    art = Path(sys.argv[2] if len(sys.argv) > 2 else "/opt/cursor/artifacts")
    main_sim(snap, art)


if __name__ == "__main__":
    main()
