#!/usr/bin/env python3
"""Bounded 1v1 and 2v2 turn-order sim for walls as a survivability lever.

Reads the unzipped snapshot. Does not edit it.

Cells: wall policy (none / current / proposed / twohit)
  x HP (live / taper / half)
  x chemistry (current signature-only; the decided table is the same code)
  x band (mid cycle 2 / late cycle 5)
  x format (1v1 / identical 2v2).

Roll is fixed at 0.925. Crits, STAB, and potency stamps are off.
PROPOSAL percents and the half taper are not decisions.
"""
from __future__ import annotations

import csv
import json
import math
import os
import re
import sys
from collections import Counter

SNAP = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("CB_SNAP", "/tmp/chainbound_snap")
OUT = os.environ.get("CB_OUT", "/tmp/walls_v3_sim.json")
ROLL = 0.925
CAP = 12
AP_TURN = 2
AP_CAP = 10
TYPES = [
    "None", "Node", "Gas", "Block", "Encrypted", "Burned", "Frozen", "Forked",
    "Mined", "Staked", "Compressed", "Bot", "Glitched", "Shard", "Meme",
]
RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
# PROPOSAL S. Inside the decided tier bands. Typed stays ahead of typeless.
# Ember stays at the Mid cap. Buffer stays under Vapor. Not a decision.
PROPOSED_PCT = {
    "ember_wall": 0.50,
    "blockade": 0.70,
    "ice_wall": 0.50,
    "barrier_wall": 0.25,
    "vapor_barrier": 0.30,
    "compound_guard": 0.45,
    "ash_guard": 0.45,
    "lattice_guard": 0.50,
}
FAMILY = list(PROPOSED_PCT)
SKIP = {"ghost", "cofi_lootwak"}


def median(xs):
    ys = sorted(xs)
    n = len(ys)
    if n == 0:
        return None
    mid = n // 2
    if n % 2:
        return ys[mid]
    return (ys[mid - 1] + ys[mid]) / 2.0


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def stage_mult(stage):
    if stage >= 0:
        return (2 + stage) / 2
    return 2 / (2 + abs(stage))


def trunc_stat(pre, stage):
    return max(1, int(pre * stage_mult(stage)))


def i_pct(max_hp, pct):
    return max(1, int(max_hp * pct))


def damage_parts(power, atk, defn, chem, extra, mit):
    """Engine order: +1 and chemistry before mitigation, floor without them, min 1."""
    if power <= 0:
        return 0, 0
    defn = max(1.0, float(defn))
    base = (power * (float(atk) / defn) * ROLL + 1.0) * chem * extra
    pre = max(0, math.floor(base))
    after = base * (1.0 - mit)
    floor_min = power * (float(atk) / defn) * 0.10
    if floor_min > 0:
        after = max(after, floor_min)
    final = max(1, math.floor(after))
    return pre, final


def taper_base(hp, hp_min, hp_max, mode):
    if mode == "live":
        return hp, 0.0
    span = 8.0 if mode == "taper" else 4.0
    top = 36.0 if mode == "taper" else 18.0
    bonus = top - span * (hp - hp_min) / (hp_max - hp_min)
    return int(round(hp * (1.0 + bonus / 100.0))), bonus


def progressed(base, iv, cycle, picks, is_hp):
    if is_hp:
        auto = int(round(base * 0.05 * cycle))
        pick = int(round(base * 0.05 * picks))
    else:
        auto = cycle
        pick = picks
    return max(1, base + iv + auto + pick)


def read(rel):
    with open(os.path.join(SNAP, rel), encoding="utf-8", errors="replace") as fh:
        return fh.read()


def load_moves():
    path = os.path.join(SNAP, "Docs/Specs/Combat/Data/Moves.csv")
    out = {}
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for i, row in enumerate(csv.DictReader(fh), start=2):
            row["_line"] = i
            out[row["MoveId"]] = row
    return out


def fnum(row, key, default=0.0):
    raw = (row.get(key) or "").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def parse_move(row):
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
    hits = max(1, int(round((hmin + hmax) / 2)))
    util = row.get("UtilityEffects") or ""
    block = None
    if util.startswith("BlockWindow:") or "|BlockWindow:" in ("|" + util):
        for piece in util.split("|"):
            if piece.startswith("BlockWindow:"):
                # percent:category:turns:key
                bits = piece.split(":")
                block = {
                    "pct": float(bits[1].rstrip("%")) / 100.0,
                    "cat": "melee" if bits[2] == "Melee" else "ranged",
                    "turns": int(bits[3]),
                    "key": bits[4],
                }
    drain = 0
    reflect = 0.0
    ap_gain = 0
    for piece in util.split("|"):
        if piece.startswith("WallHitRetaliation:"):
            drain = int(piece.split(":")[1])
        elif piece.startswith("BlockReflect:"):
            reflect = float(piece.split(":")[1].rstrip("%")) / 100.0
        elif piece.startswith("GainApOnDamageIfSpeedHigher:"):
            ap_gain = int(piece.split(":")[1])
    stage = None
    raw_stage = (row.get("StageChanges") or "").strip()
    if raw_stage.startswith("MeleeDef:"):
        stage = ("mdef", int(raw_stage.split(":")[1]))
    cond = (row.get("ConditionalDamageConditions") or "").strip()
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
        "hits": hits,
        "recharge": int(row["RechargeTurns"] or 0),
        "prior": "PRIOR" in (row.get("Tags") or "").split("|"),
        "power_mult": fnum(row, "DamagePowerMultiplier", 1) or 1,
        "pre_mult": fnum(row, "DamagePreMitigationMultiplier", 1) or 1,
        "final_mult": fnum(row, "DamageFinalMultiplier", 1) or 1,
        "rand_mult": (sum(rands) / len(rands)) if rands else 1,
        "override_def": (row.get("DamageOverrideAttackStat") or "").strip().lower() == "true"
        and (row.get("DamageAttackStat") or "") == "MeleeDef",
        "cond": cond,
        "cond_mult": fnum(row, "ConditionalDamageMultiplier", 0),
        "cond_bonus": fnum(row, "ConditionalDamageBonusPerCount", 0),
        "cond_max": fnum(row, "ConditionalDamageMaxMultiplier", 0),
        "heal": fnum(row, "HealPercentMaxHP", 0) / 100.0,
        "damaging": row["Category"].startswith("Damaging"),
        "passive": row["Category"] == "Passive",
        "block": block,
        "drain": drain,
        "reflect": reflect,
        "ap_gain": ap_gain,
        "stage": stage,
        "armor": (row.get("UtilityEffects") or "") == "MitigationWindow:25%:2:1:armor_guard_posture",
    }


def load_pools():
    path = os.path.join(SNAP, "Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    pools = {}
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            sid = (row.get("SpeciesId") or "").strip()
            if not sid or sid.startswith("#"):
                continue

            def split(col):
                raw = (row.get(col) or "").strip()
                return [p.strip() for p in raw.split("|") if p.strip()] if raw else []

            pools[sid] = split("LearnableMoves") + split("ExclusiveMoves")
    return pools


def load_species():
    folder = os.path.join(SNAP, "Assets/Data/Combat/ChainlingSpecies")
    species = {}
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".asset"):
            continue
        text = open(os.path.join(folder, name), encoding="utf-8").read()

        def grab(key):
            match = re.search(rf"^\s*{key}: (.+)$", text, re.M)
            return match.group(1).strip() if match else ""

        sid = grab("speciesId")
        if not sid:
            continue
        species[sid] = {
            "id": sid,
            "name": grab("displayName"),
            "hp": int(grab("baseMaxHP") or 0),
            "matk": int(grab("baseMeleeAtk") or 0),
            "mdef": int(grab("baseMeleeDef") or 0),
            "ratk": int(grab("baseRangedAtk") or 0),
            "rdef": int(grab("baseRangedDef") or 0),
            "spd": int(grab("baseSpeed") or 0),
            "primary": int(grab("primaryType") or 0),
            "secondary": int(grab("secondaryType") or 0),
            "starter": grab("isStarter") == "1",
            "rarity": int(grab("rarity") or 0),
        }
    return species


def load_matrix_and_signature():
    text = read("Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset")
    cells = set()
    backlash = set()
    parts = re.split(r"\n  - attackerType: ", text)
    status_ids = {}
    body = read("Assets/Scripts/Combat/Runtime/Data/StatusId.cs")
    for name, num in re.findall(r"(\w+)\s*=\s*(\d+)", body):
        status_ids[int(num)] = name
    for part in parts[1:]:
        atk = int(re.match(r"(\d+)", part).group(1))
        dfn = int(re.search(r"defenderType: (\d+)", part).group(1))
        status = int(re.search(r"statusId: (\d+)", part).group(1))
        cells.add((atk, dfn))
        if status_ids.get(status) == "BacklashType":
            backlash.add((atk, dfn))
    chem = read("Assets/Scripts/Combat/Runtime/ScriptableObjects/TypeChemistryMatrixSO.cs")
    switch = chem.split("public static bool TryGetSignature", 1)[1].split("private static ChemistryOutput Output", 1)[0]
    sig = {}
    for typ, status, who, dur in re.findall(
        r"ChainlingType\.(\w+): output = Output\(StatusId\.(\w+), ChemistryRecipient\.(\w+), (\d+)\)",
        switch,
    ):
        sig[typ] = {"status": status, "who": who, "dur": int(dur)}
    return cells, backlash, sig


def make_stats(sp, band, hp_mode, hp_min, hp_max):
    hp, bonus = taper_base(sp["hp"], hp_min, hp_max, hp_mode)
    if band == "mid":
        cycle, iv, picks = 2, 0, [0, 0, 0, 0, 0, 0]
    else:
        cycle, iv = 5, 5
        if sp["matk"] >= sp["ratk"]:
            picks = [2, 2, 1, 0, 0, 0]
        else:
            picks = [2, 0, 0, 2, 1, 0]
    iv_use = iv if band == "late" else 0
    return {
        "hp": progressed(hp, iv_use, cycle, picks[0], True),
        "matk": progressed(sp["matk"], iv_use, cycle, picks[1], False),
        "mdef": progressed(sp["mdef"], iv_use, cycle, picks[2], False),
        "ratk": progressed(sp["ratk"], iv_use, cycle, picks[3], False),
        "rdef": progressed(sp["rdef"], iv_use, cycle, picks[4], False),
        "spd": progressed(sp["spd"], iv_use, cycle, picks[5], False),
        "bonus": bonus,
    }


class Unit:
    def __init__(self, sid, stats, types, moves, passives, side, slot):
        self.sid = sid
        self.pre = dict(stats)
        self.maxhp = stats["hp"]
        self.hp = stats["hp"]
        self.types = types
        self.primary = types[0]
        self.moves = moves
        self.passives = passives
        self.side = side
        self.slot = slot
        self.stages = {"matk": 0, "mdef": 0, "ratk": 0, "rdef": 0, "spd": 0}
        self.ap = 0
        self.statuses = []
        self.block = None
        self.armor = None
        self.recharge = {}
        self.surcharge = 0
        self.discount = 0
        self.hits_turn = 0
        self.alive = True
        self.did_attack = False
        self.wall_casts = 0

    def eff(self, stat):
        return trunc_stat(self.pre[stat], self.stages.get(stat, 0))

    def speed(self):
        return self.eff("spd")

    def add_stage(self, stat, delta):
        self.stages[stat] = max(-6, min(6, self.stages[stat] + delta))

    def has(self, name):
        return any(s["id"] == name for s in self.statuses)


def attack_type(unit, move):
    if move["type"] != "None":
        return move["type"]
    return unit.primary


def relate(cells, atk_type, defender_types):
    if atk_type in ("None", None):
        return 0, None
    ai = TYPES.index(atk_type)
    score = 0
    first = None
    for dfn in defender_types:
        di = TYPES.index(dfn) if isinstance(dfn, str) else dfn
        if (ai, di) in cells:
            score += 1
            if first is None:
                first = di
        elif (di, ai) in cells:
            score -= 1
    if score > 0:
        return 1, first
    if score < 0:
        return -1, first
    return 0, first


def apply_status(attacker, defender, sig_row, log):
    if not sig_row:
        return
    status = sig_row["status"]
    who = sig_row["who"]
    dur = sig_row["dur"]
    target = attacker if who in ("Attacker", "AttackerAlly") else defender
    # 1v1 has no ally. AttackerAlly falls back to the attacker, matching the resolver.
    log[status] += 1
    if status == "Rugged":
        existing = next((s for s in target.statuses if s["id"] == "Rugged"), None)
        if existing:
            existing["sev"] = min(2, existing["sev"] + 1)
            existing["dur"] = dur or 2
            return
        target.statuses.append({"id": "Rugged", "dur": dur or 2, "skip": False, "sev": 1})
        return
    if status == "Shattered":
        existing = next((s for s in target.statuses if s["id"] == "Shattered"), None)
        if existing:
            existing["dur"] = max(1, dur)
            existing["skip"] = True
            return
        chip = min(max(0, target.hp - 1), max(1, int(target.hp * 0.08)))
        target.hp -= chip
        target.add_stage("mdef", -1)
        target.statuses.append({"id": "Shattered", "dur": 1, "skip": True, "sev": 1, "owned": [("mdef", -1)]})
        if target.hp <= 0:
            target.hp = 0
            target.alive = False
        return
    if status == "Taxed":
        target.surcharge = max(target.surcharge, 1)
        target.statuses = [s for s in target.statuses if s["id"] != "Taxed"]
        target.statuses.append({"id": "Taxed", "dur": 1, "skip": True, "sev": 1})
        return
    if status == "Discount":
        target.discount = max(target.discount, 1)
        target.statuses = [s for s in target.statuses if s["id"] != "Discount"]
        target.statuses.append({"id": "Discount", "dur": 1, "skip": True, "sev": 1})
        return
    if status == "Drained":
        target.statuses = [s for s in target.statuses if s["id"] != "Drained"]
        target.statuses.append({"id": "Drained", "dur": 1, "skip": True, "sev": 1})
        return
    if status == "Slowed":
        existing = next((s for s in target.statuses if s["id"] == "Slowed"), None)
        if existing:
            existing["dur"] = 1
            existing["skip"] = True
            return
        target.add_stage("spd", -2)
        target.statuses.append({"id": "Slowed", "dur": 1, "skip": True, "sev": 1, "owned": [("spd", -2)]})
        return
    if status == "Exposed":
        existing = next((s for s in target.statuses if s["id"] == "Exposed"), None)
        if existing:
            existing["dur"] = 1
            existing["skip"] = True
            return
        target.statuses.append({"id": "Exposed", "dur": 1, "skip": True, "sev": 1})
        return
    if status == "Anchored":
        target.statuses = [s for s in target.statuses if s["id"] != "Anchored"]
        target.statuses.append({"id": "Anchored", "dur": 1, "skip": True, "sev": 1})
        return
    if status == "Splinter":
        target.statuses = [s for s in target.statuses if s["id"] != "Splinter"]
        target.statuses.append({"id": "Splinter", "dur": 1, "skip": True, "sev": 1})
        return
    if status == "Pumped":
        target.statuses = [s for s in target.statuses if s["id"] != "Pumped"]
        target.statuses.append({"id": "Pumped", "dur": 1, "skip": False, "sev": 1})
        return
    if status == "Drip":
        target.statuses = [s for s in target.statuses if s["id"] != "Drip"]
        target.statuses.append({"id": "Drip", "dur": 2, "skip": False, "sev": 1})
        return
    if status == "Jammed":
        target.statuses = [s for s in target.statuses if s["id"] != "Jammed"]
        target.statuses.append({"id": "Jammed", "dur": 1, "skip": True, "sev": 1})
        return


def revert_status(unit, status):
    for stat, delta in status.get("owned", []):
        unit.add_stage(stat, -delta)


def cond_multiplier(move, attacker, defender):
    cond = move["cond"]
    if "SpeedHigherThanOther" in cond and attacker.speed() > defender.speed():
        return move["cond_mult"] or 1.15
    if "DebuffCountAtLeast" in cond and defender.statuses:
        return move["cond_mult"] or 1.15
    return 1.0


def move_cost(unit, move):
    cost = move["ap"] + unit.surcharge - unit.discount
    if "streamlined_flow" in unit.passives and unit.hp > 0.70 * unit.maxhp:
        cost -= 1
    return max(0, cost)


def pay(unit, move):
    cost = move_cost(unit, move)
    if unit.ap < cost:
        return False
    unit.ap -= cost
    if "streamlined_flow" in unit.passives and unit.hp > 0.70 * unit.maxhp:
        unit.add_stage("mdef", -1)
    if unit.surcharge:
        unit.surcharge = 0
        unit.statuses = [s for s in unit.statuses if s["id"] != "Taxed"]
    if unit.discount:
        unit.discount = 0
        unit.statuses = [s for s in unit.statuses if s["id"] != "Discount"]
    return True


def contact_of(move):
    if move["cat"] == "DamagingMelee" or move["contact"] == "Contact":
        return "melee"
    if move["cat"] == "DamagingRanged" or move["contact"] == "Projectile":
        return "ranged"
    return "none"


def block_matches(block, move):
    if block is None:
        return False
    return block["cat"] == contact_of(move)


def place_block(target, move, policy):
    src = move["block"]
    pct = src["pct"]
    if policy == "proposed":
        pct = PROPOSED_PCT.get(move["id"], pct)
    hits = 2 if policy == "twohit" else 1
    target.block = {
        "pct": pct,
        "cat": src["cat"],
        "turns": src["turns"],
        "hits": hits,
        "drain": move["drain"],
        "reflect": move["reflect"],
        "ap_gain": move["ap_gain"],
        "id": move["id"],
    }
    if move["stage"]:
        target.add_stage(move["stage"][0], move["stage"][1])
    if move["heal"]:
        target.hp = min(target.maxhp, target.hp + i_pct(target.maxhp, move["heal"]))


def mitigation_for(defender, move, consume, stats):
    """Return (mitigation, block_consumed, armor_consumed). Ledger is additionalMitigation."""
    surviving = 1.0
    consumed = False
    if defender.armor and defender.armor["hits"] > 0 and defender.armor["turns"] > 0:
        surviving *= 1.0 - defender.armor["pct"]
        if consume:
            defender.armor["hits"] -= 1
            if defender.armor["hits"] <= 0:
                defender.armor = None
    block = defender.block
    if block and block["hits"] > 0 and block["turns"] > 0 and block_matches(block, move):
        surviving *= 1.0 - block["pct"]
        if consume:
            block["hits"] -= 1
            consumed = True
            if block["hits"] <= 0:
                defender.block = None
    if "immutable_ledger" in defender.passives and defender.hits_turn == 0:
        surviving *= 0.80
    return 1.0 - surviving, consumed


def strike(attacker, defender, move, cells, sig, log, stats):
    if not attacker.alive or not defender.alive:
        return 0
    rel, _ = relate(cells, attack_type(attacker, move), defender.types)
    chem = 1.2 if rel > 0 else 0.8 if rel < 0 else 1.0
    if rel > 0:
        row = sig.get(attack_type(attacker, move))
        # Backlash cells apply nothing. The matrix still marks the advantage.
        atk_i = TYPES.index(attack_type(attacker, move))
        def_i = TYPES.index(defender.types[0])
        if (atk_i, def_i) in log.get("_backlash", ()):
            row = None
        apply_status(attacker, defender, row if rel > 0 else None, log)
        if not defender.alive:
            return 0
    extra = move["pre_mult"] * move["final_mult"] * move["rand_mult"] * cond_multiplier(move, attacker, defender)
    if defender.has("Exposed"):
        extra *= 1.15
    if attacker.has("Splinter") and move["target"] == "AllEnemies":
        extra *= 1.15
        attacker.statuses = [s for s in attacker.statuses if s["id"] != "Splinter"]
    power = max(0, int(round(move["power"] * (move["power_mult"] or 1))))
    if move["override_def"]:
        atk = attacker.eff("mdef")
    elif contact_of(move) == "melee":
        atk = attacker.eff("matk")
    else:
        atk = attacker.eff("ratk")
    defn = defender.eff("mdef" if contact_of(move) == "melee" else "rdef")
    total = 0
    drained = False
    gained = False
    for _h in range(move["hits"]):
        if not defender.alive:
            break
        # Peek mitigation without consuming, then consume once we know it matched.
        mit, _c = mitigation_for(defender, move, consume=False, stats=stats)
        pre, dmg = damage_parts(power, atk, defn, chem, extra, mit)
        matched = block_matches(defender.block, move) and defender.block and defender.block["hits"] > 0
        block_snapshot = dict(defender.block) if matched else None
        mitigation_for(defender, move, consume=True, stats=stats)
        defender.hp -= dmg
        defender.hits_turn += 1
        total += dmg
        if "immutable_ledger" in defender.passives and defender.hits_turn == 1:
            defender.ap = min(AP_CAP, defender.ap + 1)
        if matched and block_snapshot:
            stats["blocked_hits"] += 1
            stats["prevented"] += max(0, pre - dmg)
            if not drained and block_snapshot["drain"]:
                if attacker.ap > 0:
                    attacker.ap = max(0, attacker.ap - block_snapshot["drain"])
                    stats["drain_landed"] += 1
                else:
                    stats["drain_whiff"] += 1
                drained = True
            if not gained and block_snapshot["ap_gain"] and defender.speed() > attacker.speed():
                defender.ap = min(AP_CAP, defender.ap + block_snapshot["ap_gain"])
                stats["ice_ap"] += 1
                gained = True
            if block_snapshot["reflect"]:
                prevented = max(0, int(math.floor(pre * block_snapshot["pct"])))
                ref = int(math.floor(prevented * block_snapshot["reflect"]))
                if ref > 0 and attacker.alive:
                    attacker.hp = max(0, attacker.hp - ref)
                    stats["reflect"] += ref
                    if attacker.hp <= 0:
                        attacker.alive = False
        if defender.hp <= 0:
            defender.hp = 0
            defender.alive = False
            break
    if defender.alive and "kindling" in attacker.passives and not defender.has("Kindled"):
        defender.statuses.append({"id": "Kindled", "dur": 1, "skip": False, "sev": 1})
    attacker.did_attack = True
    return total


def end_step(unit):
    if not unit.alive:
        return
    if "patience_passive" in unit.passives:
        unit.add_stage("mdef", 1)
        if not unit.did_attack:
            unit.hp = min(unit.maxhp, unit.hp + i_pct(unit.maxhp, 0.05))
    if unit.block:
        unit.block["turns"] -= 1
        if unit.block["turns"] <= 0 or unit.block["hits"] <= 0:
            unit.block = None
    if unit.armor:
        unit.armor["turns"] -= 1
        if unit.armor["turns"] <= 0 or unit.armor["hits"] <= 0:
            unit.armor = None
    for s in list(unit.statuses):
        if s["id"] == "Kindled":
            unit.hp -= i_pct(unit.maxhp, 0.06)
        elif s["id"] == "Rugged":
            pct = 0.12 if s["sev"] >= 2 else 0.06
            unit.hp -= i_pct(unit.maxhp, pct)
        elif s["id"] == "Drip":
            unit.hp = min(unit.maxhp, unit.hp + int(round(unit.maxhp * 0.06)))
        elif s["id"] == "Pumped":
            unit.ap = min(AP_CAP, unit.ap + 1)
        if unit.hp <= 0:
            unit.hp = 0
            unit.alive = False
            return
    kept = []
    for s in unit.statuses:
        if s.get("skip"):
            s["skip"] = False
            kept.append(s)
            continue
        s["dur"] -= 1
        if s["dur"] <= 0:
            revert_status(unit, s)
            if s["id"] == "Taxed":
                unit.surcharge = 0
            if s["id"] == "Discount":
                unit.discount = 0
        else:
            kept.append(s)
    unit.statuses = kept
    for mid in list(unit.recharge):
        if unit.recharge[mid] > 0:
            unit.recharge[mid] -= 1


def damaging_moves(unit):
    return [m for m in unit.moves if m["damaging"] and m["power"] > 0]


def wall_moves(unit):
    return [m for m in unit.moves if m["block"]]


def pick_damage(unit):
    affordable = []
    future = []
    regen = AP_TURN - (1 if unit.has("Drained") else 0)
    for mv in damaging_moves(unit):
        if unit.recharge.get(mv["id"], 0) > 0:
            continue
        cost = move_cost(unit, mv)
        score = mv["power"] * mv["hits"] * mv["power_mult"] * mv["rand_mult"]
        if cost <= unit.ap:
            affordable.append((score, -cost, mv["id"], mv))
        elif cost <= unit.ap + max(0, regen):
            future.append((mv["power"] * mv["hits"], mv["id"], mv))
    if not affordable:
        return None
    affordable.sort(key=lambda t: (t[0], t[1], t[2]), reverse=True)
    best = affordable[0][3]
    if future:
        future.sort(key=lambda t: (t[0], t[1]), reverse=True)
        if future[0][0] >= 1.5 * (best["power"] * best["hits"]) and future[0][2]["id"] != best["id"]:
            return None
    return best


def estimate_hit(attacker, defender, move, cells):
    rel, _ = relate(cells, attack_type(attacker, move), defender.types)
    chem = 1.2 if rel > 0 else 0.8 if rel < 0 else 1.0
    extra = move["pre_mult"] * move["final_mult"] * move["rand_mult"]
    power = max(0, int(round(move["power"] * (move["power_mult"] or 1))))
    if move["override_def"]:
        atk = attacker.eff("mdef")
    elif contact_of(move) == "melee":
        atk = attacker.eff("matk")
    else:
        atk = attacker.eff("ratk")
    defn = defender.eff("mdef" if contact_of(move) == "melee" else "rdef")
    _pre, dmg = damage_parts(power, atk, defn, chem, extra, 0.0)
    return dmg


def incoming_move(foe, target, cells):
    mv = pick_damage(foe)
    if mv is None:
        return None
    return mv


def choose_wall(unit, allies, foes, intentions, reserved, cells, policy):
    if policy == "none":
        return None
    # A kill this turn beats a wall. Use the hit that is already legal.
    intent = intentions.get(id(unit))
    if intent is not None:
        for foe in foes:
            if foe.alive and estimate_hit(unit, foe, intent, cells) >= foe.hp:
                return None
    best = None
    for mv in wall_moves(unit):
        if unit.recharge.get(mv["id"], 0) > 0:
            continue
        if move_cost(unit, mv) > unit.ap:
            continue
        pct = PROPOSED_PCT.get(mv["id"], mv["block"]["pct"]) if policy == "proposed" else mv["block"]["pct"]
        for ally in allies:
            if not ally.alive or id(ally) in reserved:
                continue
            if ally.block is not None:
                continue
            threat = 0
            matched = False
            for foe in foes:
                foe_mv = intentions.get(id(foe))
                if not isinstance(foe_mv, dict) or not foe.alive:
                    continue
                # Foes committed to the lowest-HP ally. Only that ally is threatened
                # by a single-target move. Spreads threaten everyone.
                focus = min((a for a in allies if a.alive), key=lambda a: (a.hp, a.slot))
                hits_ally = foe_mv["target"] == "AllEnemies" or ally is focus
                if not hits_ally:
                    continue
                if contact_of(foe_mv) != mv["block"]["cat"]:
                    continue
                matched = True
                threat = max(threat, estimate_hit(foe, ally, foe_mv, cells))
            if not matched:
                continue
            prevented = threat * pct
            if prevented < 0.15 * max(1, ally.hp):
                continue
            score = prevented
            if best is None or score > best[0]:
                best = (score, mv, ally)
    if best is None:
        return None
    return best[1], best[2]


def preview_block(mv, policy, caster):
    src = mv["block"]
    pct = PROPOSED_PCT.get(mv["id"], src["pct"]) if policy == "proposed" else src["pct"]
    return {
        "pct": pct,
        "cat": src["cat"],
        "turns": src["turns"],
        "hits": 2 if policy == "twohit" else 1,
        "drain": 0,
        "reflect": 0.0,
        "ap_gain": 0,
        "id": mv["id"],
        "fresh": True,
        "tentative": True,
        "caster_speed": caster.speed(),
    }


def switch_around(unit, foes, intentions, cells):
    mv = intentions.get(id(unit))
    if not isinstance(mv, dict) or not mv.get("damaging"):
        return
    focus = min((a for a in foes if a.alive), key=lambda a: (a.hp, a.slot))
    block = focus.block
    # A PRIOR wall committed this turn is previewed on the target.
    if block is None or not block_matches(block, mv):
        return
    # A PRIOR attack that is at least as fast as the wall caster lands first.
    if mv["prior"] and unit.speed() >= block.get("caster_speed", 0):
        return
    alt = None
    best = -1
    for other in damaging_moves(unit):
        if other["id"] == mv["id"]:
            continue
        if move_cost(unit, other) > unit.ap:
            continue
        if contact_of(other) == block["cat"]:
            continue
        score = other["power"] * other["hits"]
        if score > best:
            best = score
            alt = other
    if alt is None:
        return
    if best >= 0.70 * (mv["power"] * mv["hits"]):
        intentions[id(unit)] = alt


def fight(spec_a, spec_b, stats_a, stats_b, moves, cells, backlash, sig, *, copies, policy):
    def squad(spec, stats, side):
        types = [TYPES[spec["primary"]]]
        if spec["secondary"]:
            types.append(TYPES[spec["secondary"]])
        kit = [moves[m] for m in spec["kit"] if m in moves]
        passive = {m for m in spec["kit"] if m in moves and moves[m]["passive"]}
        return [Unit(spec["id"], stats, types, kit, passive, side, slot) for slot in range(copies)]

    side0 = squad(spec_a, stats_a, 0)
    side1 = squad(spec_b, stats_b, 1)
    log = Counter()
    log["_backlash"] = backlash
    stats = Counter()
    first = None
    b_down = None
    for turn in range(1, CAP + 1):
        living = [u for u in side0 + side1 if u.alive]
        for u in living:
            gain = AP_TURN - (1 if u.has("Drained") else 0)
            u.ap = min(AP_CAP, u.ap + max(0, gain))
            u.hits_turn = 0
            u.did_attack = False
            if u.block:
                u.block["fresh"] = False
        intentions = {}
        for u in living:
            intentions[id(u)] = pick_damage(u)
        if policy != "none":
            for side in (side0, side1):
                reserved = set()
                foes = side1 if side is side0 else side0
                for u in sorted((x for x in side if x.alive), key=lambda z: z.slot):
                    choice = choose_wall(u, side, foes, intentions, reserved, cells, policy)
                    if choice is None:
                        continue
                    mv, ally = choice
                    intentions[id(u)] = ("wall", mv, ally)
                    reserved.add(id(ally))
        # Commit walls first so attackers can play around a block that will be up.
        # Resolution still waits for the priority band. Mark the block as incoming
        # by placing it at resolve time, but let switch_around see the commitment.
        tentative = []
        for u in living:
            intent = intentions.get(id(u))
            if isinstance(intent, tuple) and intent[0] == "wall" and intent[2].block is None:
                intent[2].block = preview_block(intent[1], policy, u)
                tentative.append(intent[2])
        for u in living:
            foes = side1 if u.side == 0 else side0
            switch_around(u, foes, intentions, cells)
        for ally in tentative:
            if ally.block and ally.block.get("tentative"):
                ally.block = None

        def sort_key(u):
            return (-u.speed(), u.side, u.slot)

        pri, norm = [], []
        for u in living:
            intent = intentions.get(id(u))
            if intent is None:
                continue
            is_prior = False
            if isinstance(intent, tuple):
                is_prior = intent[1]["prior"]
            elif intent.get("prior"):
                is_prior = True
            (pri if is_prior else norm).append(u)
        pri.sort(key=sort_key)
        norm.sort(key=sort_key)
        for u in pri + norm:
            if not u.alive:
                continue
            intent = intentions.get(id(u))
            if intent is None:
                continue
            foes = [x for x in (side1 if u.side == 0 else side0) if x.alive]
            if not foes and not isinstance(intent, tuple):
                break
            if isinstance(intent, tuple):
                _tag, mv, ally = intent
                if not ally.alive or ally.block is not None:
                    continue
                if not pay(u, mv):
                    continue
                if mv["recharge"]:
                    u.recharge[mv["id"]] = mv["recharge"]
                place_block(ally, mv, policy)
                ally.block["fresh"] = True
                u.wall_casts += 1
                stats["wall_casts"] += 1
                continue
            if not pay(u, intent):
                continue
            if intent["recharge"]:
                u.recharge[intent["id"]] = intent["recharge"]
            if u.has("Anchored"):
                u.statuses = [s for s in u.statuses if s["id"] != "Anchored"]
                targets = foes[:1]
            elif intent["target"] == "AllEnemies":
                targets = list(foes)
            else:
                targets = foes[:1]
            # Committed focus was lowest HP at the start of resolution for this unit,
            # which is the current lowest among the living.
            targets.sort(key=lambda t: (t.hp, t.slot))
            if intent["target"] != "AllEnemies":
                targets = targets[:1]
            for defender in targets:
                strike(u, defender, intent, cells, sig, log, stats)
            if first is None and any(not x.alive for x in side0 + side1):
                first = turn
            if b_down is None and not any(x.alive for x in side1):
                b_down = turn
            if not any(x.alive for x in side0) or not any(x.alive for x in side1):
                break
        if not any(x.alive for x in side0) or not any(x.alive for x in side1):
            if first is None:
                first = turn
            break
        for u in side0 + side1:
            end_step(u)
        if first is None and any(not x.alive for x in side0 + side1):
            first = turn
        if b_down is None and not any(x.alive for x in side1):
            b_down = turn
        if not any(x.alive for x in side0) or not any(x.alive for x in side1):
            break
    return {
        "ko": first,
        "b_down": b_down,
        "wall_casts": stats["wall_casts"],
        "blocked_hits": stats["blocked_hits"],
        "drain_whiff": stats["drain_whiff"],
        "drain_landed": stats["drain_landed"],
        "prevented": stats["prevented"],
        "reflect": stats["reflect"],
    }


def summarize(rows):
    n = len(rows)
    kos = [r["ko"] if r["ko"] else CAP + 1 for r in rows]
    bdowns = [r["b_down"] if r["b_down"] else CAP + 1 for r in rows]
    loops = sum(1 for r, k in zip(rows, kos) if r["wall_casts"] >= 4 and k > 7)
    return {
        "n": n,
        "median_ko": median(kos),
        "by_turn_2": round(sum(1 for k in kos if k <= 2) / n, 4) if n else 0,
        "over_7": round(sum(1 for k in kos if k > 7) / n, 4) if n else 0,
        "unfinished": round(sum(1 for k in kos if k > CAP) / n, 4) if n else 0,
        "wall_casts": round(mean([r["wall_casts"] for r in rows]), 3),
        "wall_loop": round(loops / n, 4) if n else 0,
        "median_b_down": median(bdowns),
        "b_by_2": round(sum(1 for k in bdowns if k <= 2) / n, 4) if n else 0,
        "blocked_hits": round(mean([r["blocked_hits"] for r in rows]), 3),
        "drain_whiff": sum(r["drain_whiff"] for r in rows),
        "drain_landed": sum(r["drain_landed"] for r in rows),
        "prevented": round(mean([r["prevented"] for r in rows]), 2),
    }


def run_units(moves, cells, backlash, sig):
    fails = []

    def check(name, ok, detail):
        print(f"{'PASS' if ok else 'FAIL'} UNIT-{name} {detail}")
        if not ok:
            fails.append(name)

    pre, final = damage_parts(40, 100, 100, 1.0, 1.0, 0.0)
    pre50, final50 = damage_parts(40, 100, 100, 1.0, 1.0, 0.50)
    check("dmg-raw", final == math.floor((40 * 1 * ROLL + 1)), f"power40 equal final={final}")
    check("dmg-half", final50 < final and final50 >= 1, f"50% mit {final} -> {final50} pre={pre50}")
    # Floor: a 90% cut cannot go under 10% of power*(atk/def), and the min is 1.
    _p, floored = damage_parts(40, 100, 100, 1.0, 1.0, 0.90)
    floor_min = math.floor(max(40 * 0.10, 1))
    check("floor", floored == floor_min, f"90% mit final={floored} floor={floor_min}")

    # Scripted: melee wall does not touch a ranged hit. One exchange.
    holder = Unit("h", {"hp": 200, "matk": 80, "mdef": 80, "ratk": 80, "rdef": 80, "spd": 10},
                  ["Block"], [], set(), 1, 0)
    attacker = Unit("a", {"hp": 200, "matk": 80, "mdef": 80, "ratk": 80, "rdef": 80, "spd": 90},
                    ["Burned"], [], set(), 0, 0)
    ranged = {"id": "r", "cat": "DamagingRanged", "type": "Burned", "contact": "Projectile",
              "power": 40, "hits": 1, "ap": 2, "pre_mult": 1, "final_mult": 1, "rand_mult": 1,
              "power_mult": 1, "override_def": False, "cond": "", "cond_mult": 0, "target": "SingleEnemy",
              "prior": False, "recharge": 0, "heal": 0, "stage": None, "block": None, "drain": 0,
              "reflect": 0, "ap_gain": 0, "damaging": True}
    melee = dict(ranged)
    melee.update(id="m", cat="DamagingMelee", contact="Contact", type="Burned")
    holder.block = {"pct": 0.60, "cat": "melee", "turns": 2, "hits": 1, "drain": 0, "reflect": 0,
                    "ap_gain": 0, "id": "blockade", "fresh": False}
    stats = Counter()
    log = Counter()
    log["_backlash"] = backlash
    before = holder.hp
    strike(attacker, holder, ranged, cells, sig, log, stats)
    ranged_loss = before - holder.hp
    check("ranged-ignores-wall", holder.block is not None and holder.block["hits"] == 1,
          f"ranged loss={ranged_loss} block still up")
    holder.hp = 200
    strike(attacker, holder, melee, cells, sig, log, stats)
    melee_loss = 200 - holder.hp
    check("melee-consumes", holder.block is None and melee_loss < ranged_loss,
          f"melee loss={melee_loss} ranged loss={ranged_loss}")

    # Multi-hit: first hit reduced, second full. Rebuild.
    holder.hp = 400
    holder.block = {"pct": 0.50, "cat": "melee", "turns": 2, "hits": 1, "drain": 1, "reflect": 0,
                    "ap_gain": 0, "id": "ember_wall", "fresh": False}
    attacker.ap = 0
    multi = dict(melee)
    multi["hits"] = 2
    stats = Counter()
    strike(attacker, holder, multi, cells, sig, log, stats)
    check("multi-break", stats["blocked_hits"] == 1 and holder.block is None,
          f"blocked_hits={stats['blocked_hits']} whiff={stats['drain_whiff']}")
    check("drain-whiff", stats["drain_whiff"] == 1 and stats["drain_landed"] == 0,
          "ember drain whiffs when the attacker has 0 AP left")
    return fails


def soak(spec, attacker_spec, wall_id, stats_d, stats_a, moves, cells, backlash, sig, policy):
    """Defender only walls or passes. Attacker only attacks. Turns until the defender dies."""
    def one(use_wall):
        types_d = [TYPES[spec["primary"]]]
        if spec["secondary"]:
            types_d.append(TYPES[spec["secondary"]])
        types_a = [TYPES[attacker_spec["primary"]]]
        d = Unit(spec["id"], stats_d, types_d, [moves[m] for m in spec["kit"] if m in moves], set(), 1, 0)
        a_kit = [moves[m] for m in attacker_spec["kit"] if m in moves]
        a = Unit(attacker_spec["id"], stats_a, types_a, a_kit, set(), 0, 0)
        # Force the measured wall into the kit even when the species does not learn it.
        if use_wall and all(m["id"] != wall_id for m in d.moves):
            d.moves = list(d.moves) + [moves[wall_id]]
        casts = 0
        prevented = 0
        for turn in range(1, CAP + 1):
            if not d.alive or not a.alive:
                break
            for u in (a, d):
                u.ap = min(AP_CAP, u.ap + AP_TURN)
                u.hits_turn = 0
                u.did_attack = False
            atk = pick_damage(a)
            wall = None
            if use_wall:
                mv = moves[wall_id]
                if d.recharge.get(wall_id, 0) == 0 and move_cost(d, mv) <= d.ap and d.block is None:
                    if mv["armor"] or (atk is not None and contact_of(atk) == mv["block"]["cat"]):
                        wall = mv
            # PRIOR wall first.
            if wall is not None and wall["prior"]:
                if pay(d, wall):
                    if wall["recharge"]:
                        d.recharge[wall_id] = wall["recharge"]
                    if wall["armor"]:
                        d.armor = {"pct": 0.25, "turns": 2, "hits": 1}
                    else:
                        place_block(d, wall, policy)
                    casts += 1
                wall = None
            if atk is not None and pay(a, atk):
                before = d.hp
                log = Counter()
                log["_backlash"] = backlash
                stats = Counter()
                strike(a, d, atk, cells, sig, log, stats)
                prevented += stats["prevented"]
            if wall is not None and pay(d, wall):
                if wall["recharge"]:
                    d.recharge[wall_id] = wall["recharge"]
                if wall["armor"]:
                    d.armor = {"pct": 0.25, "turns": 2, "hits": 1}
                else:
                    place_block(d, wall, policy)
                casts += 1
            end_step(a)
            end_step(d)
            if not d.alive:
                return turn, casts, prevented
        return CAP + 1, casts, prevented

    no, _, _ = one(False)
    yes, casts, prevented = one(True)
    return {"no": no, "yes": yes, "delta": yes - no, "casts": casts, "prevented": round(prevented, 1)}


def main():
    raw_moves = load_moves()
    moves = {mid: parse_move(row) for mid, row in raw_moves.items()}
    pools = load_pools()
    species = load_species()
    cells, backlash, sig = load_matrix_and_signature()
    expected = {
        "Node": "Pumped", "Gas": "Taxed", "Block": "Anchored", "Encrypted": "Jammed",
        "Burned": "Rugged", "Frozen": "Slowed", "Forked": "Splinter", "Mined": "Pumped",
        "Staked": "Drip", "Compressed": "Discount", "Bot": "Drained", "Glitched": "Exposed",
        "Shard": "Shattered",
    }
    sig_ok = all(sig.get(k, {}).get("status") == v for k, v in expected.items()) and "Meme" not in sig
    print(f"{'PASS' if sig_ok else 'FAIL'} UNIT-signature parsed { {k: v['status'] for k, v in sig.items()} }")
    unit_fails = run_units(moves, cells, backlash, sig)
    if not sig_ok:
        unit_fails.append("signature")
    if unit_fails:
        print(f"UNIT_FAILS {unit_fails}")
        return 1

    playable = [species[s] for s in species if s not in SKIP and s in pools]
    hp_min = min(s["hp"] for s in playable)
    hp_max = max(s["hp"] for s in playable)
    order = sorted((s["id"] for s in playable))
    specs = {}
    for sid in order:
        sp = species[sid]
        specs[sid] = {**sp, "kit": pools[sid]}
    print(f"PLAYABLE {len(order)} hp {hp_min}..{hp_max} dual={sum(1 for s in playable if s['secondary'])}")

    # Value per AP, mid and late, live HP, current and proposed.
    attackers = ["crackett", "kitsauto", "kodiax", "forkrook", "gilarime", "marrowhead"]
    holders = {
        "ember_wall": "cinislug",
        "blockade": "blockwyrm",
        "ice_wall": "gilarime",
        "barrier_wall": "humpacked",
        "compound_guard": "rattlestake",
        "vapor_barrier": "humpacked",
        "ash_guard": "cinislug",
        "lattice_guard": "marrowhead",
        "guard_posture": "blockwyrm",
    }
    value_rows = []
    for wall_id, holder in holders.items():
        for band in ("mid", "late"):
            for policy in ("current", "proposed"):
                if wall_id == "guard_posture" and policy == "proposed":
                    continue
                st_h = make_stats(species[holder], band, "live", hp_min, hp_max)
                for atk_id in attackers:
                    st_a = make_stats(species[atk_id], band, "live", hp_min, hp_max)
                    row = soak(specs[holder], specs[atk_id], wall_id, st_h, st_a, moves, cells, backlash, sig, policy)
                    cat = "any" if wall_id == "guard_posture" else moves[wall_id]["block"]["cat"]
                    value_rows.append({
                        "wall": wall_id, "holder": holder, "band": band, "policy": policy,
                        "attacker": atk_id, "cat": cat, **row,
                    })
    # Compact value: for each wall/band/policy, mean delta vs melee attackers and vs ranged.
    value_summary = []
    for wall_id in holders:
        for band in ("mid", "late"):
            for policy in ("current", "proposed"):
                rows = [r for r in value_rows if r["wall"] == wall_id and r["band"] == band and r["policy"] == policy]
                if not rows:
                    continue
                melee_ids = {"crackett", "kitsauto", "kodiax"}
                ranged_ids = {"forkrook", "gilarime", "marrowhead"}
                def pack(ids):
                    sub = [r for r in rows if r["attacker"] in ids]
                    return {
                        "delta": round(mean([r["delta"] for r in sub]), 2),
                        "yes": round(mean([r["yes"] for r in sub]), 2),
                        "no": round(mean([r["no"] for r in sub]), 2),
                        "casts": round(mean([r["casts"] for r in sub]), 2),
                    }
                def with_rate(pack_row):
                    spent = pack_row["casts"] * moves[wall_id]["ap"]
                    pack_row = dict(pack_row)
                    pack_row["ap_spent"] = round(spent, 2)
                    pack_row["turns_per_ap"] = round(pack_row["delta"] / spent, 3) if spent else 0.0
                    return pack_row
                value_summary.append({
                    "wall": wall_id, "band": band, "policy": policy,
                    "ap": moves[wall_id]["ap"],
                    "melee": with_rate(pack(melee_ids)), "ranged": with_rate(pack(ranged_ids)),
                })

    policies = ("none", "current", "proposed", "twohit")
    hp_modes = ("live", "taper", "half")
    bands = ("mid", "late")
    formats = (1, 2)
    grid = {}
    # Chemistry cross: current resolver IS signature-only. Run the grid once
    # under that ruleset. A second label is recorded as identical by the checker.
    cache_stats = {}
    for band in bands:
        for hp_mode in hp_modes:
            cache_stats[(band, hp_mode)] = {
                sid: make_stats(species[sid], band, hp_mode, hp_min, hp_max) for sid in order
            }
    for policy in policies:
        for hp_mode in hp_modes:
            for band in bands:
                for copies in formats:
                    rows = []
                    for a in order:
                        for b in order:
                            if a == b:
                                continue
                            rows.append(fight(
                                specs[a], specs[b],
                                cache_stats[(band, hp_mode)][a],
                                cache_stats[(band, hp_mode)][b],
                                moves, cells, backlash, sig,
                                copies=copies, policy=policy,
                            ))
                    key = f"{policy}|{hp_mode}|{band}|{copies}v{copies}"
                    grid[key] = summarize(rows)
                    g = grid[key]
                    print(
                        f"CELL {key} n={g['n']} median={g['median_ko']} by2={g['by_turn_2']} "
                        f"over7={g['over_7']} unfinished={g['unfinished']} walls={g['wall_casts']} "
                        f"loop={g['wall_loop']} b_down={g['median_b_down']} blocked={g['blocked_hits']}"
                    )

    # Wall-species survival slice: recompute is inside the full grid's b_down,
    # which mixes every defender. Run a focused slice where side B is a wall learner
    # and side A is each other species, 1v1 mid live, none vs current vs proposed.
    learners = {
        "cinislug": "ember_wall",
        "blockwyrm": "blockade",
        "gilarime": "ice_wall",
        "humpacked": "barrier_wall",
        "rattlestake": "compound_guard",
    }
    slice_rows = []
    for holder, wall_id in learners.items():
        for policy in ("none", "current", "proposed", "twohit"):
            for hp_mode in ("live", "taper", "half"):
                for band in ("mid", "late"):
                    rows = []
                    for a in order:
                        if a == holder:
                            continue
                        rows.append(fight(
                            specs[a], specs[holder],
                            cache_stats[(band, hp_mode)][a],
                            cache_stats[(band, hp_mode)][holder],
                            moves, cells, backlash, sig,
                            copies=1, policy=policy,
                        ))
                    sm = summarize(rows)
                    slice_rows.append({
                        "holder": holder, "wall": wall_id, "policy": policy,
                        "hp": hp_mode, "band": band, **sm,
                    })
                    print(
                        f"SLICE {holder} {policy} {hp_mode} {band} median_b={sm['median_b_down']} "
                        f"b2={sm['b_by_2']} ko={sm['median_ko']} by2={sm['by_turn_2']} "
                        f"over7={sm['over_7']} walls={sm['wall_casts']} loop={sm['wall_loop']}"
                    )

    # 2v2 support slice: wall holder + a striker partner is not identical doubles.
    # Bounded: holder in slot 0, kitsauto in slot 1, versus crackett + forkrook.
    # Built as a custom fight by temporary kits. Reported separately.
    support = []
    partner = "kitsauto"
    foes = ("crackett", "forkrook")
    for holder in learners:
        for policy in ("none", "current", "proposed"):
            for hp_mode in ("live", "half", "taper"):
                for band in ("mid", "late"):
                    # Reuse fight() by synthesizing a 2v2 of mixed species is not
                    # what fight() does (it copies one species). Call a small manual
                    # wrapper below.
                    support.append(support_fight(
                        specs, cache_stats[(band, hp_mode)], moves, cells, backlash, sig,
                        holder, partner, foes[0], foes[1], policy,
                    ) | {"holder": holder, "policy": policy, "hp": hp_mode, "band": band})
                    last = support[-1]
                    print(
                        f"SUPPORT {holder} {policy} {hp_mode} {band} ko={last['ko']} "
                        f"walls={last['wall_casts']} b_down={last['b_down']}"
                    )

    payload = {
        "unit_fails": unit_fails,
        "proposed_pct": PROPOSED_PCT,
        "value": value_summary,
        "grid": grid,
        "slice": slice_rows,
        "support": [
            {k: v for k, v in row.items()}
            for row in support
        ],
        "hp_min": hp_min,
        "hp_max": hp_max,
        "n_playable": len(order),
        "cap": CAP,
        "roll": ROLL,
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(payload, fh)
    print(f"WROTE {OUT}")
    print(f"UNIT_FAILS {unit_fails}")
    return 1 if unit_fails else 0


def support_fight(specs, stats, moves, cells, backlash, sig, holder, partner, foe_a, foe_b, policy):
    """One mixed 2v2. Defender slots: holder, partner. Attacker slots: foe_a, foe_b."""
    built = []
    for sid, side, slot in ((foe_a, 0, 0), (foe_b, 0, 1), (holder, 1, 0), (partner, 1, 1)):
        sp = specs[sid]
        types = [TYPES[sp["primary"]]]
        if sp["secondary"]:
            types.append(TYPES[sp["secondary"]])
        kit = [moves[m] for m in sp["kit"] if m in moves]
        passive = {m for m in sp["kit"] if m in moves and moves[m]["passive"]}
        built.append(Unit(sid, stats[sid], types, kit, passive, side, slot))
    # fight() builds squads itself. Drive the same loop by calling fight on a
    # fake single species is wrong. Inline the turn loop by reusing fight's
    # pieces through a local copy of the two sides.
    side0 = built[:2]
    side1 = built[2:]
    log = Counter()
    log["_backlash"] = backlash
    stat = Counter()
    first = None
    b_down = None
    for turn in range(1, CAP + 1):
        living = [u for u in side0 + side1 if u.alive]
        if not any(u.alive for u in side0) or not any(u.alive for u in side1):
            break
        for u in living:
            gain = AP_TURN - (1 if u.has("Drained") else 0)
            u.ap = min(AP_CAP, u.ap + max(0, gain))
            u.hits_turn = 0
            u.did_attack = False
        intentions = {id(u): pick_damage(u) for u in living}
        if policy != "none":
            for side in (side0, side1):
                reserved = set()
                foes = side1 if side is side0 else side0
                for u in sorted((x for x in side if x.alive), key=lambda z: z.slot):
                    choice = choose_wall(u, side, foes, intentions, reserved, cells, policy)
                    if choice is None:
                        continue
                    mv, ally = choice
                    intentions[id(u)] = ("wall", mv, ally)
                    reserved.add(id(ally))
        tentative = []
        for u in living:
            intent = intentions.get(id(u))
            if isinstance(intent, tuple) and intent[0] == "wall" and intent[2].block is None:
                intent[2].block = preview_block(intent[1], policy, u)
                tentative.append(intent[2])
        for u in living:
            foes = side1 if u.side == 0 else side0
            switch_around(u, foes, intentions, cells)
        for ally in tentative:
            if ally.block and ally.block.get("tentative"):
                ally.block = None

        def sort_key(u):
            return (-u.speed(), u.side, u.slot)

        pri, norm = [], []
        for u in living:
            intent = intentions.get(id(u))
            if intent is None:
                continue
            is_prior = intent[1]["prior"] if isinstance(intent, tuple) else intent.get("prior")
            (pri if is_prior else norm).append(u)
        for u in sorted(pri, key=sort_key) + sorted(norm, key=sort_key):
            if not u.alive:
                continue
            intent = intentions.get(id(u))
            foes = [x for x in (side1 if u.side == 0 else side0) if x.alive]
            if isinstance(intent, tuple):
                _tag, mv, ally = intent
                if ally.alive and ally.block is None and pay(u, mv):
                    if mv["recharge"]:
                        u.recharge[mv["id"]] = mv["recharge"]
                    place_block(ally, mv, policy)
                    stat["wall_casts"] += 1
                continue
            if not foes or intent is None or not pay(u, intent):
                continue
            if u.has("Anchored"):
                u.statuses = [s for s in u.statuses if s["id"] != "Anchored"]
                targets = sorted(foes, key=lambda t: (t.hp, t.slot))[:1]
            elif intent["target"] == "AllEnemies":
                targets = list(foes)
            else:
                targets = sorted(foes, key=lambda t: (t.hp, t.slot))[:1]
            for defender in targets:
                strike(u, defender, intent, cells, sig, log, stat)
            if first is None and any(not x.alive for x in side0 + side1):
                first = turn
            if b_down is None and not any(x.alive for x in side1):
                b_down = turn
            if not any(x.alive for x in side0) or not any(x.alive for x in side1):
                break
        if not any(x.alive for x in side0) or not any(x.alive for x in side1):
            break
        for u in side0 + side1:
            end_step(u)
        if first is None and any(not x.alive for x in side0 + side1):
            first = turn
        if b_down is None and not any(x.alive for x in side1):
            b_down = turn
        if not any(x.alive for x in side0) or not any(x.alive for x in side1):
            break
    return {"ko": first or (CAP + 1), "b_down": b_down or (CAP + 1), "wall_casts": stat["wall_casts"]}


if __name__ == "__main__":
    sys.exit(main())
