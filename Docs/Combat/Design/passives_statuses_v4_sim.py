#!/usr/bin/env python3
"""Bounded 1v1 and 2v2 expected-damage clock for PASSIVES_AND_STATUSES_V4.

One action per active Chainling per turn (CombatResolver builds one action per slot).
Damage is the live formula at roll 0.925, no crit, STAB off, mitigation floor 0.10,
then multiplied by hit chance. HP is that expected loss. Chemistry advantage is x1.2
and a reverse cell with no cell of its own is x0.8. Signature reactions are the live
chart. Walls are not cast. This is a clock, not the Unity resolver.

Every printed number is computed here.
"""

from __future__ import annotations

import csv
import math
import os
import re
import statistics
from collections import defaultdict

SNAP = os.environ.get("CB_SNAP", "/tmp/cb_snap")
ROLL = 0.925
CHEM_ADV = 1.2
CHEM_RES = 0.8
MIT_FLOOR = 0.10
AP_PER_TURN = 2
AP_CAP = 10
TURN_CAP = 12
STAGE_MIN, STAGE_MAX = -6, 6

# PROPOSAL knobs. Not live data.
SHELL_MIT = 0.12
SHELL_HEAL = 0.04
SLOWED_SOFTEN = 0.10
EXPOSED_LIVE = 1.15
EXPOSED_SOFT = 0.85

TYPES = {
    0: "None", 1: "Node", 2: "Gas", 3: "Block", 4: "Encrypted", 5: "Burned",
    6: "Frozen", 7: "Forked", 8: "Mined", 9: "Staked", 10: "Compressed",
    11: "Bot", 12: "Glitched", 13: "Shard", 14: "Meme",
}
TYPE_ID = {v: k for k, v in TYPES.items()}

# Mirrors SignatureChemistryRules. (status, recipient, duration)
# recipient: def, self, ally
SIGNATURE = {
    1: ("Pumped", "ally", 1),
    2: ("Taxed", "def", 1),
    3: ("Anchored", "def", 1),
    4: ("Jammed", "def", 1),
    5: ("Rugged", "def", 2),
    6: ("Slowed", "def", 1),
    7: ("Splinter", "self", 1),
    8: ("Pumped", "self", 1),
    9: ("Drip", "self", 2),
    10: ("Discount", "self", 1),
    11: ("Drained", "def", 1),
    12: ("Exposed", "def", 1),
    13: ("Shattered", "def", 1),
}

ENDSTEP = {"Rugged", "Kindled", "Drip", "Pumped", "Yield", "HODLed"}
HOLD_IDS = {"Drained", "Slowed", "Exposed", "Jammed", "Shattered", "Taxed", "Discount",
            "Anchored", "Splinter", "Immovable", "ExploitMark", "CipherLocked"}

STAT_NAMES = {
    "MeleeAtk": "matk", "MeleeDef": "mdef", "RangedAtk": "ratk", "RangedDef": "rdef",
    "Speed": "spd", "Accuracy": "acc", "Evasion": "eva",
}


def stage_mult(stage: int) -> float:
    if stage >= 0:
        return (2 + stage) / 2
    return 2 / (2 + abs(stage))


def clamp_stage(v: int) -> int:
    return max(STAGE_MIN, min(STAGE_MAX, v))


def bankers_round(x: float) -> int:
    return int(round(x))


def load_species():
    root = os.path.join(SNAP, "Assets/Data/Combat/ChainlingSpecies")
    out = {}
    for name in os.listdir(root):
        if not name.endswith(".asset"):
            continue
        text = open(os.path.join(root, name), encoding="utf-8").read()
        def grab(key, cast=str, default=None):
            m = re.search(rf"^\s*{key}: (.+)$", text, re.M)
            if not m:
                if default is not None:
                    return default
                raise SystemExit(f"missing {key} in {name}")
            return cast(m.group(1).strip())
        sid = grab("speciesId")
        out[sid] = {
            "id": sid,
            "name": grab("displayName"),
            "type": grab("primaryType", int),
            "hp": grab("baseMaxHP", int),
            "raw_hp": grab("rawBaseMaxHP", int, default=grab("baseMaxHP", int)),
            "matk": grab("baseMeleeAtk", int),
            "mdef": grab("baseMeleeDef", int),
            "ratk": grab("baseRangedAtk", int),
            "rdef": grab("baseRangedDef", int),
            "spd": grab("baseSpeed", int),
            "rarity": grab("rarity", int, default=-1),
            "starter": grab("isStarter", int),
        }
    return out


def load_moves():
    path = os.path.join(SNAP, "Docs/Specs/Combat/Data/Moves.csv")
    moves = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if not row.get("MoveId") or row["MoveId"].startswith("#"):
                continue
            moves[row["MoveId"]] = row
    return moves


def load_pools():
    path = os.path.join(SNAP, "Docs/Specs/Combat/Data/SpeciesMovePools.csv")
    pools = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            sid = (row.get("SpeciesId") or "").strip()
            if not sid or sid.startswith("#"):
                continue
            ids = []
            for col in ("LearnableMoves", "ExclusiveMoves", "FlagshipMove", "InitialMoves"):
                for part in (row.get(col) or "").split("|"):
                    part = part.strip()
                    if part and part not in ids:
                        ids.append(part)
            pools[sid] = ids
    return pools


def load_matrix():
    path = os.path.join(SNAP, "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset")
    text = open(path, encoding="utf-8").read()
    cells = {}
    blocks = re.split(r"\n  - attackerType: ", text)[1:]
    for b in blocks:
        atk = int(re.search(r"^(\d+)", b).group(1))
        dfn = int(re.search(r"defenderType: (\d+)", b).group(1))
        sid = int(re.search(r"statusId: (\d+)", b).group(1))
        cells[(atk, dfn)] = sid
    return cells


def parse_stages(text):
    out = []
    if not text:
        return out
    for part in text.split("|"):
        bits = part.split(":")
        if len(bits) < 4:
            continue
        stat = STAT_NAMES.get(bits[0])
        if not stat:
            continue
        amount = int(float(bits[1]))
        self_target = bits[3].strip().lower() == "true"
        out.append((stat, amount, self_target))
    return out


def parse_statuses(text):
    out = []
    if not text:
        return out
    for part in text.split("|"):
        bits = part.split(":")
        if len(bits) < 2:
            continue
        sid = bits[0].strip()
        dur = int(float(bits[1])) if bits[1] else 0
        self_target = any(b.strip().lower() == "self" for b in bits[3:])
        out.append((sid, dur, self_target))
    return out


def build_kits(species, moves, pools):
    kits = {}
    for sid, sp in species.items():
        if sp["hp"] <= 0 or sid == "cofi_lootwak":
            continue
        attacks = []
        passives = []
        guard = None
        for mid in pools.get(sid, []):
            row = moves.get(mid)
            if not row:
                continue
            cat = row["Category"]
            if cat == "Passive":
                passives.append(mid)
                continue
            power = int(float(row["Power"] or 0))
            if cat in ("DamagingMelee", "DamagingRanged") and power > 0:
                attacks.append({
                    "id": mid,
                    "type": TYPE_ID.get(row["BaseType"], 0),
                    "melee": cat == "DamagingMelee",
                    "power": power,
                    "ap": int(float(row["APCost"] or 0)),
                    "acc": int(float(row["Accuracy"] or 0)),
                    "hits": (float(row["HitMin"] or 1) + float(row["HitMax"] or 1)) / 2,
                    "spread": row["Targeting"] in ("AllEnemies", "Field"),
                    "recharge": int(float(row["RechargeTurns"] or 0)),
                    "hp_cost": float(row["HpCostPercent"] or 0) / 100.0,
                    "stages": parse_stages(row.get("StageChanges") or ""),
                    "statuses": parse_statuses(row.get("StatusEffects") or ""),
                })
            if cat == "StatusUtility" and "Immovable" in (row.get("StatusEffects") or ""):
                guard = {
                    "id": mid,
                    "ap": int(float(row["APCost"] or 0)),
                    "dur": 2,
                }
        kits[sid] = {"sp": sp, "attacks": attacks, "passives": passives, "guard": guard}
    return kits


def progressed(base, stat, band, tapered_base_hp=None):
    """Cycle flats. HP percent uses species base (tapered when asked)."""
    if band == "mid":
        rebirth, iv, picks = 2, 0, {"hp": 0, "atk": 0, "defn": 0}
    else:
        rebirth, iv, picks = 5, 5, {"hp": 2, "atk": 2, "defn": 1}
    if stat == "hp":
        b = tapered_base_hp if tapered_base_hp is not None else base
        auto = bankers_round(b * 0.05 * rebirth)
        pick = bankers_round(b * 0.05 * picks["hp"])
        return b + iv + auto + pick
    auto = rebirth  # cycleAutoStatFlat 1, percent 0
    pick = picks["atk"] if stat in ("matk", "ratk") else (picks["defn"] if stat in ("mdef", "rdef") else 0)
    # Late picks: 2 on the higher attack and 1 on that defense. Applied by caller per species.
    return base + iv + auto + pick


def late_picks(sp):
    if sp["matk"] >= sp["ratk"]:
        return {"matk": 2, "ratk": 0, "mdef": 1, "rdef": 0, "spd": 0}
    return {"matk": 0, "ratk": 2, "mdef": 0, "rdef": 1, "spd": 0}


def taper_hp(base, hp_min, hp_max):
    if hp_max == hp_min:
        bonus = 36
    else:
        bonus = 36 - 8 * (base - hp_min) / (hp_max - hp_min)
    return bankers_round(base * (1 + bonus / 100))


class Unit:
    def __init__(self, kit, band, hp_mode, hp_min, hp_max, team, slot):
        sp = kit["sp"]
        self.sid = sp["id"]
        self.team = team
        self.slot = slot
        self.etype = sp["type"]
        self.passives = set(kit["passives"])
        self.attacks = kit["attacks"]
        self.guard = kit["guard"]
        base_hp = sp["hp"]
        if hp_mode == "taper":
            base_hp = taper_hp(sp["hp"], hp_min, hp_max)
        self.maxhp = float(progressed(sp["hp"], "hp", band, base_hp if hp_mode == "taper" else None))
        picks = late_picks(sp) if band == "late" else {k: 0 for k in ("matk", "ratk", "mdef", "rdef", "spd")}
        self.base = {}
        for stat in ("matk", "mdef", "ratk", "rdef", "spd"):
            raw = progressed(sp[stat], stat, band)
            # progressed() added a generic atk/def pick; replace with the real late split.
            if band == "late":
                raw = sp[stat] + 5 + 5 + picks[stat]
            self.base[stat] = raw
        self.hp = self.maxhp
        self.stages = {k: 0 for k in ("matk", "mdef", "ratk", "rdef", "spd", "acc", "eva")}
        self.ap = 0
        self.alive = True
        self.statuses = {}
        self.cd = {}
        self.dealt = False
        self.took = False
        self.ledger_used = False
        self.ally_hits = 0

    def eff(self, stat):
        return self.base[stat] * stage_mult(self.stages[stat])

    def speed(self):
        return self.eff("spd")

    def add_stage(self, stat, delta):
        before = self.stages[stat]
        self.stages[stat] = clamp_stage(before + delta)
        return self.stages[stat] - before

    def has(self, sid):
        st = self.statuses.get(sid)
        return st is not None and st["turns"] > 0

    def apply_status(self, sid, turns, hold, owned_stat=None, owned_delta=0):
        if turns <= 0:
            turns = 1
        cur = self.statuses.get(sid)
        if cur and cur["turns"] > 0:
            cur["turns"] = turns
            cur["hold"] = hold
            if sid == "Rugged":
                cur["tier"] = min(2, cur.get("tier", 1) + 1)
            return
        owned = {}
        if owned_stat and owned_delta:
            applied = self.add_stage(owned_stat, owned_delta)
            if applied:
                owned[owned_stat] = applied
        self.statuses[sid] = {"turns": turns, "hold": hold, "owned": owned, "tier": 1}

    def expire(self, sid):
        st = self.statuses.pop(sid, None)
        if not st:
            return
        for stat, delta in st["owned"].items():
            self.add_stage(stat, -delta)


def relation(cells, atk, dfn):
    if (atk, dfn) in cells:
        return "adv", cells[(atk, dfn)]
    if (dfn, atk) in cells:
        return "res", None
    return "neu", None


def hit_chance(att, move):
    if move["acc"] <= 0:
        return 1.0
    return max(0.0, min(1.0, stage_mult(att.stages["acc"]) / stage_mult(att.stages["eva"]) * (move["acc"] / 100)))


def move_cost(unit, move, mode):
    cost = move["ap"]
    if "streamlined_flow" in unit.passives and mode != "no_passive" and unit.hp > 0.70 * unit.maxhp and cost > 0:
        cost = max(1, cost - 1)
    if unit.has("Discount") and move["recharge"] <= 0:
        cost = max(0, cost - 1)
    if unit.has("Taxed"):
        cost += 1
    return cost


def raw_hit(att, dfn, move, cells, mode, soften):
    atk = att.eff("matk" if move["melee"] else "ratk")
    de = dfn.eff("mdef" if move["melee"] else "rdef")
    if de < 1:
        de = 1
    power = move["power"]
    rel, _ = relation(cells, move["type"] or att.etype, dfn.etype)
    # Typeless moves inherit the attacker's type for chemistry. Live rule from the signature round.
    chem = CHEM_ADV if rel == "adv" else (CHEM_RES if rel == "res" else 1.0)
    base = power * (atk / de) * ROLL + 1
    base *= chem
    if dfn.has("Exposed") or dfn.has("ExploitMark"):
        base *= EXPOSED_SOFT if soften else EXPOSED_LIVE
    if soften and att.has("Slowed"):
        base *= (1 - SLOWED_SOFTEN)
    pre = math.floor(base)
    mit = 0.0
    if mode != "no_passive" and "immutable_ledger" in dfn.passives and not dfn.ledger_used:
        mit = 1 - (1 - mit) * (1 - 0.20)
    if mode in ("shell", "package") and dfn.sid in SHELL_IDS:
        mit = 1 - (1 - mit) * (1 - SHELL_MIT)
    dealt = pre * (1 - mit)
    floor_min = power * (atk / de) * MIT_FLOOR
    dealt = max(dealt, floor_min)
    dealt = math.floor(dealt)
    dealt = max(1, dealt) if power > 0 else 0
    return dealt, rel


def preview(att, foes, move, cells, mode, soften):
    """Score the lowest-HP foe. Splash is a tiebreak, not a reason to give up the focus hit."""
    living = [f for f in foes if f.alive]
    if not living:
        return 0.0, 0.0
    foe = min(living, key=lambda f: (f.hp, f.slot))
    chance = hit_chance(att, move)
    hits = move["hits"] if move["hits"] >= 1 else 1
    dmg, _ = raw_hit(att, foe, move, cells, mode, soften)
    primary = dmg * chance * hits
    splash = 0.0
    if move["spread"] or att.has("Splinter"):
        for other in living:
            if other is foe:
                continue
            od, _ = raw_hit(att, other, move, cells, mode, soften)
            if att.has("Splinter") and not move["spread"]:
                od = math.floor(od * 0.65)
            splash += od * chance * hits
    return primary, splash


def choose(att, foes, cells, mode, soften, turn, allow_guard):
    if allow_guard and turn == 1 and att.guard and att.ap >= att.guard["ap"] and not att.has("Immovable"):
        return ("guard", None)
    best = None
    best_key = None
    for move in att.attacks:
        if att.cd.get(move["id"], 0) > 0:
            continue
        if att.has("Anchored") and move["spread"]:
            continue
        cost = move_cost(att, move, mode)
        if cost > att.ap:
            continue
        primary, splash = preview(att, foes, move, cells, mode, soften)
        typed = 1 if (move["type"] or att.etype) else 0
        key = (primary, typed, splash, -cost, move["id"])
        if best_key is None or key > best_key:
            best_key = key
            best = move
    return ("move", best) if best else ("pass", None)


def apply_signature(att, foe, ally, cells, move):
    atk_type = move["type"] or att.etype
    rel, cell = relation(cells, atk_type, foe.etype)
    if rel != "adv" or cell == 118:
        return
    sig = SIGNATURE.get(atk_type)
    if not sig:
        return
    sid, who, dur = sig
    target = foe
    if who == "self":
        target = att
    elif who == "ally":
        target = ally if ally is not None and ally.alive else att
    hold = sid not in ENDSTEP
    if sid == "Shattered":
        chip = max(1, int(target.hp * 0.08))
        chip = min(chip, max(0, int(target.hp) - 1)) if target.hp > 1 else 0
        target.hp -= chip * hit_chance(att, move)
        if not target.has("Shattered"):
            target.apply_status("Shattered", dur, True, "mdef", -1)
        else:
            target.apply_status("Shattered", dur, True)
        return
    if sid == "Slowed":
        if not target.has("Slowed"):
            target.apply_status("Slowed", dur, True, "spd", -2)
        else:
            target.apply_status("Slowed", dur, True)
        return
    if sid == "Jammed":
        if not target.has("Jammed"):
            target.apply_status("Jammed", dur, True, "acc", -1)
        else:
            target.apply_status("Jammed", dur, True)
        return
    target.apply_status(sid, dur, hold)


def cast_move(att, foes, ally, move, cells, mode, soften, riders):
    att.ap -= move_cost(att, move, mode)
    att.dealt = True
    if mode != "no_passive" and "streamlined_flow" in att.passives and att.hp > 0.70 * att.maxhp:
        att.add_stage("mdef", -1)
    if att.has("Taxed"):
        att.expire("Taxed")
    if att.has("Discount"):
        att.expire("Discount")
    if att.has("Anchored"):
        att.expire("Anchored")
    splinter = att.has("Splinter")
    if splinter:
        att.expire("Splinter")
    living = [f for f in foes if f.alive]
    if not living:
        return
    targets = living if (move["spread"] or splinter) else [min(living, key=lambda f: f.hp)]
    chance = hit_chance(att, move)
    hits = move["hits"] if move["hits"] >= 1 else 1
    for i, foe in enumerate(targets):
        if mode != "no_chem":
            apply_signature(att, foe, ally, cells, move)
        dmg, _ = raw_hit(att, foe, move, cells, mode, soften)
        if splinter and i > 0:
            dmg = math.floor(dmg * 0.65)
        loss = dmg * chance * hits
        if mode != "no_passive" and "immutable_ledger" in foe.passives and not foe.ledger_used:
            foe.ledger_used = True
            foe.ap = min(AP_CAP, foe.ap + 1)
        foe.hp -= loss
        foe.took = True
        if foe.hp <= 0:
            foe.hp = 0
            foe.alive = False
        elif mode != "no_passive" and "kindling" in att.passives:
            foe.apply_status("Kindled", 1, False)
        if riders and foe.alive:
            for stat, amount, self_target in move["stages"]:
                (att if self_target else foe).add_stage(stat, amount)
            for sid, dur, self_target in move["statuses"]:
                who = att if self_target else foe
                hold = sid not in ENDSTEP
                if sid == "HODLed":
                    who.apply_status("HODLed", dur or 2, False)
                elif sid == "ExploitMark":
                    who.apply_status("ExploitMark", dur or 2, True)
                elif sid == "CipherLocked":
                    who.apply_status("CipherLocked", dur or 2, True)
                else:
                    who.apply_status(sid, dur or 1, hold)
    if ally is not None and mode != "no_passive" and "parallel_passive" in ally.passives:
        ally.ally_hits += 1
        if ally.ally_hits % 4 == 0 and ally.stages["spd"] < 2:
            ally.add_stage("spd", 1)
    if move["hp_cost"] > 0:
        att.hp -= att.maxhp * move["hp_cost"]
        if att.hp <= 0:
            att.hp = 0
            att.alive = False
    if move["recharge"] > 0:
        att.cd[move["id"]] = move["recharge"] + 1


def end_unit(u, mode):
    if not u.alive:
        return
    if mode != "no_passive" and "patience_passive" in u.passives:
        if u.stages["mdef"] < 6:
            u.add_stage("mdef", 1)
        if not u.dealt:
            u.hp = min(u.maxhp, u.hp + max(1, int(u.maxhp * 0.05)))
    if u.has("Kindled"):
        u.hp -= max(1, int(u.maxhp * 0.06))
    if u.has("Rugged"):
        pct = 0.12 if u.statuses["Rugged"].get("tier", 1) >= 2 else 0.06
        u.hp -= max(1, int(u.maxhp * pct))
    if u.has("Drip"):
        u.hp = min(u.maxhp, u.hp + max(1, bankers_round(u.maxhp * 0.06)))
    if u.has("Pumped") or u.has("Yield"):
        u.ap = min(AP_CAP, u.ap + 1)
    if u.has("HODLed") and u.stages["mdef"] < 6:
        applied = u.add_stage("mdef", 1)
        u.statuses["HODLed"]["owned"]["mdef"] = u.statuses["HODLed"]["owned"].get("mdef", 0) + applied
    if mode in ("shell", "package") and u.sid in SHELL_IDS and u.took:
        u.hp = min(u.maxhp, u.hp + max(1, int(u.maxhp * SHELL_HEAL)))
    if u.hp <= 0:
        u.hp = 0
        u.alive = False
        return
    gone = []
    for sid, st in u.statuses.items():
        if st["hold"]:
            st["hold"] = False
            continue
        st["turns"] -= 1
        if st["turns"] <= 0:
            gone.append(sid)
    for sid in gone:
        u.expire(sid)
    for mid in list(u.cd):
        u.cd[mid] -= 1
        if u.cd[mid] <= 0:
            del u.cd[mid]


def regen(u, mode):
    if not u.alive:
        return
    cut = 1 if u.has("Drained") or u.has("MEVExtracted") else 0
    if u.has("ThreadLock"):
        gain = 0
    else:
        gain = max(0, AP_PER_TURN - cut)
    u.ap = min(AP_CAP, u.ap + gain)
    u.dealt = False
    u.took = False
    u.ledger_used = False


def fight(kit_a, kit_b, band, hp_mode, chem_mode, passive_mode, cells, hp_min, hp_max, copies):
    def make(kit, team):
        return [Unit(kit, band, hp_mode, hp_min, hp_max, team, s) for s in range(copies)]
    a = make(kit_a, 0)
    b = make(kit_b, 1)
    soften = passive_mode in ("soften", "package")
    mode = "no_passive" if passive_mode == "no_passive" else "current"
    if passive_mode in ("shell", "package"):
        mode = passive_mode
    riders = passive_mode != "no_riders"
    chem_on = chem_mode == "signature"
    use_mode = mode if chem_on else mode
    first_team = None

    def killer_of(actor_team):
        a_dead = any(not u.alive for u in a)
        b_dead = any(not u.alive for u in b)
        if b_dead and not a_dead:
            return 0
        if a_dead and not b_dead:
            return 1
        if a_dead and b_dead:
            return actor_team
        return None

    for turn in range(1, TURN_CAP + 1):
        units = [u for u in a + b if u.alive]
        for u in units:
            regen(u, use_mode)
        units.sort(key=lambda u: (-u.speed(), u.team, u.slot))
        if turn == 1 and units:
            first_team = units[0].team
        for u in list(units):
            if not u.alive:
                continue
            foes = [x for x in (b if u.team == 0 else a) if x.alive]
            allies = [x for x in (a if u.team == 0 else b) if x.alive and x is not u]
            ally = allies[0] if allies else None
            if not foes:
                break
            kind, move = choose(u, foes, cells, use_mode, soften, turn, passive_mode == "guard")
            if kind == "guard":
                u.ap -= u.guard["ap"]
                u.dealt = True
                u.apply_status("Immovable", 2, True, "mdef", 2)
            elif kind == "move":
                cast_move(u, foes, ally, move, cells, use_mode, soften, riders, chem_on=chem_on)
            scored = killer_of(u.team)
            if scored is not None:
                return turn, scored, first_team, False
        for u in a + b:
            end_unit(u, use_mode if passive_mode != "no_passive" else "no_passive")
        if any(not u.alive for u in a) or any(not u.alive for u in b):
            return turn, killer_of(None), first_team, False
    return TURN_CAP + 1, None, first_team, True


# cast_move treats mode "no_chem_passives" as passives on but the caller also passes chem via cast.
# Fix: cast_move always applies signature. Wrap it.

_cast_move = cast_move


def cast_move(att, foes, ally, move, cells, mode, soften, riders, chem_on=True):
    att.ap -= move_cost(att, move, mode)
    att.dealt = True
    if mode != "no_passive" and "streamlined_flow" in att.passives and att.hp > 0.70 * att.maxhp:
        att.add_stage("mdef", -1)
    if att.has("Taxed"):
        att.expire("Taxed")
    if att.has("Discount"):
        att.expire("Discount")
    if att.has("Anchored"):
        att.expire("Anchored")
    splinter = att.has("Splinter")
    if splinter:
        att.expire("Splinter")
    living = [f for f in foes if f.alive]
    if not living:
        return
    targets = living if (move["spread"] or splinter) else [min(living, key=lambda f: (f.hp, f.slot))]
    chance = hit_chance(att, move)
    hits = move["hits"] if move["hits"] >= 1 else 1
    for i, foe in enumerate(targets):
        if chem_on:
            apply_signature(att, foe, ally, cells, move)
        dmg, _ = raw_hit(att, foe, move, cells, "no_passive" if mode == "no_passive" else mode, soften)
        if splinter and i > 0:
            dmg = math.floor(dmg * 0.65)
        foe.hp -= dmg * chance * hits
        foe.took = True
        if mode != "no_passive" and "immutable_ledger" in foe.passives and not foe.ledger_used:
            foe.ledger_used = True
            foe.ap = min(AP_CAP, foe.ap + 1)
        if foe.hp <= 0:
            foe.hp = 0
            foe.alive = False
        elif mode != "no_passive" and "kindling" in att.passives and foe.alive:
            foe.apply_status("Kindled", 1, False)
        if riders and foe.alive:
            for stat, amount, self_target in move["stages"]:
                (att if self_target else foe).add_stage(stat, amount)
            for sid, dur, self_target in move["statuses"]:
                who = att if self_target else foe
                hold = sid not in ENDSTEP
                who.apply_status(sid, dur or 1, hold)
                if sid == "HODLed" and "mdef" not in who.statuses[sid]["owned"]:
                    pass
    if ally is not None and mode != "no_passive" and "parallel_passive" in ally.passives:
        ally.ally_hits += 1
        if ally.ally_hits % 4 == 0 and ally.stages["spd"] < 2:
            ally.add_stage("spd", 1)
    if move["hp_cost"] > 0 and att.alive:
        att.hp -= att.maxhp * move["hp_cost"]
        if att.hp <= 0:
            att.hp = 0
            att.alive = False
    if move["recharge"] > 0:
        att.cd[move["id"]] = move["recharge"] + 1


def summarize(rows):
    kos = [r[0] for r in rows]
    n = len(rows)
    med = statistics.median(kos)
    by2 = sum(1 for k in kos if k <= 2) / n
    over7 = sum(1 for k in kos if k > 7) / n
    unfinished = sum(1 for k in kos if k > TURN_CAP) / n
    decided = [r for r in rows if r[1] is not None and r[2] is not None]
    faster = [r for r in decided if r[3] is False]
    # r = (turn, killer, first, tie)
    first_faster = (sum(1 for r in faster if r[1] == r[2]) / len(faster)) if faster else 0.0
    ties = sum(1 for r in rows if r[3])
    stall = 1 if med > 7 or over7 >= 0.08 else 0
    return n, med, by2, over7, unfinished, first_faster, ties, stall


SHELL_IDS = set()


def run():
    global SHELL_IDS
    species = load_species()
    moves = load_moves()
    pools = load_pools()
    cells = load_matrix()
    kits = build_kits(species, moves, pools)
    playable = [kits[s] for s in sorted(kits)]
    hps = sorted(k["sp"]["hp"] for k in playable)
    hp_min, hp_max = hps[0], hps[-1]
    # 25th percentile, nearest-rank.
    rank = max(0, math.ceil(0.25 * len(hps)) - 1)
    threshold = hps[rank]
    SHELL_IDS = {k["sp"]["id"] for k in playable if k["sp"]["hp"] <= threshold}

    lines = []
    lines.append(f"SHELL threshold={threshold} species={','.join(sorted(SHELL_IDS))}")
    lines.append(
        "SIM_HEADER band format hp chem passive n median by2 over7 unfinished first_faster ties stall"
    )

    bands = ("mid", "late")
    formats = (("1v1", 1), ("2v2", 2))
    hps_m = ("live", "taper")
    chems = ("signature", "damage_only")
    passives = ("current", "no_passive", "no_riders", "shell", "soften", "guard", "package")

    # Speed ties: same base speed after the same band progression.
    def speeds(band):
        out = {}
        for k in playable:
            u = Unit(k, band, "live", hp_min, hp_max, 0, 0)
            out[k["sp"]["id"]] = u.speed()
        return out

    cache_rows = {}

    def rows_for(band, copies, hp_mode, chem, passive):
        key = (band, copies, hp_mode, chem, passive)
        if key in cache_rows:
            return cache_rows[key]
        spd = speeds(band)
        rows = []
        for ka in playable:
            for kb in playable:
                if ka["sp"]["id"] == kb["sp"]["id"]:
                    continue
                turn, killer, first, _ = fight(
                    ka, kb, band, hp_mode, chem, passive, cells, hp_min, hp_max, copies
                )
                tie = abs(spd[ka["sp"]["id"]] - spd[kb["sp"]["id"]]) < 1e-6
                rows.append((turn, killer, first, tie))
        cache_rows[key] = rows
        return rows

    for band in bands:
        for fmt, copies in formats:
            for hp_mode in hps_m:
                for chem in chems:
                    for passive in passives:
                        rows = rows_for(band, copies, hp_mode, chem, passive)
                        n, med, by2, over7, unfinished, first_faster, ties, stall = summarize(rows)
                        lines.append(
                            f"SIM {band} {fmt} {hp_mode} {chem} {passive} n={n} median={med:.2f} "
                            f"by2={by2:.4f} over7={over7:.4f} unfinished={unfinished:.4f} "
                            f"first_faster={first_faster:.4f} ties={ties} stall={stall}"
                        )

    # Strip each pooled passive on the live signature clock.
    base_passives = [
        "immutable_ledger", "patience_passive", "status_resistance", "kindling",
        "streamlined_flow", "parallel_passive", "uplink",
    ]
    lines.append("STRIP_HEADER band format passive median by2 d_median d_by2")
    for band, fmt, copies in (("mid", "1v1", 1), ("late", "1v1", 1), ("mid", "2v2", 2), ("late", "2v2", 2)):
        base = rows_for(band, copies, "live", "signature", "current")
        bn, bmed, bby2, *_ = summarize(base)
        for pid in base_passives:
            saved = {}
            for k in playable:
                saved[k["sp"]["id"]] = list(k["passives"])
                if pid in k["passives"]:
                    k["passives"] = [p for p in k["passives"] if p != pid]
            rows = []
            spd = speeds(band)
            for ka in playable:
                for kb in playable:
                    if ka["sp"]["id"] == kb["sp"]["id"]:
                        continue
                    turn, killer, first, _ = fight(
                        ka, kb, band, "live", "signature", "current", cells, hp_min, hp_max, copies
                    )
                    tie = abs(spd[ka["sp"]["id"]] - spd[kb["sp"]["id"]]) < 1e-6
                    rows.append((turn, killer, first, tie))
            for k in playable:
                k["passives"] = saved[k["sp"]["id"]]
            n, med, by2, *_ = summarize(rows)
            lines.append(
                f"STRIP {band} {fmt} {pid} median={med:.2f} by2={by2:.4f} "
                f"d_median={med - bmed:.2f} d_by2={by2 - bby2:.4f}"
            )

    # Shell species, as the side that owns the shell, median turn they die.
    lines.append("SHELL_FOCUS_HEADER band format hp passive owner_down median_ko")
    for band, fmt, copies in (("mid", "1v1", 1), ("late", "1v1", 1), ("mid", "2v2", 2)):
        for hp_mode in ("live", "taper"):
            for passive in ("current", "shell", "package"):
                downs = []
                kos = []
                for owner in playable:
                    if owner["sp"]["id"] not in SHELL_IDS:
                        continue
                    for other in playable:
                        if other["sp"]["id"] == owner["sp"]["id"]:
                            continue
                        # owner is team 1 so "down" is when team 1 dies.
                        turn, killer, first, _ = fight(
                            other, owner, band, hp_mode, "signature", passive, cells, hp_min, hp_max, copies
                        )
                        kos.append(turn)
                        if killer == 0:
                            downs.append(turn)
                        elif killer is None:
                            downs.append(TURN_CAP + 1)
                if not kos:
                    continue
                down_med = statistics.median(downs) if downs else float("nan")
                lines.append(
                    f"SHELL_FOCUS {band} {fmt} {hp_mode} {passive} "
                    f"owner_down={down_med:.2f} median_ko={statistics.median(kos):.2f} n={len(kos)}"
                )

    # Formula fingerprint so the check can recompute one hit.
    power, atk, de = 46, 60, 54
    base = power * (atk / de) * ROLL + 1
    fingerprint = math.floor(base)
    lines.append(f"FORMULA power=46 atk=60 def=54 roll=0.925 chem=1 mit=0 damage={fingerprint}")
    lines.append(f"PLAYABLE n={len(playable)} hp_min={hp_min} hp_max={hp_max}")
    return lines


def main():
    for line in run():
        print(line)


if __name__ == "__main__":
    main()
