#!/usr/bin/env python3
"""Expected-HP sim for Chainbound statuses, Prime, and Surge.

Source of truth: the unzipped snapshot passed as argv[1], or
/tmp/chainbound_snapshot. Does not read the git checkout.

Models the snapshot clocks (StatusClock, StatusInstance.Tick, end-step
order in StatusProcessor.ProcessEndOfTurn) and the damage formula in
DamageCalculator (power * atk/def * roll + 1, floor, roll uniform on
[0.85, 1.0)). Crit, STAB, and walls are off, matching the shipped
defaults (enableStab false, no wall in the baseline fight).

Writes status_prime_surge_v1_sim.json beside this script.
"""
from __future__ import annotations

import csv
import json
import math
import os
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

SNAP = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/chainbound_snapshot")
OUT = Path(__file__).with_name("status_prime_surge_v1_sim.json")

AP_PER_TURN = 2
AP_CAP = 10
MOVE_COST = 2
ACCURACY = 95
HORIZON = 4  # grant turn plus three more. Long enough for a 3-tick status, short of a full wipe.
ROLL_BINS = 32
CHEM_ADV = 1.2
CHEM_RES = 0.8

# StatusId from StatusId.cs. Checked by the check script.
SID = {
    "Pumped": 100, "Drained": 101, "Rugged": 102, "Leaked": 104, "Defueled": 105,
    "Jammed": 108, "FOMO": 111, "Siphoned": 112, "Anchored": 114, "Amplified": 115,
    "Dusted": 116, "Corroded": 119, "Reinforced": 121, "CascadeFailure": 124,
    "Isolated": 125, "Firewall": 126, "Slowed": 127, "Shattered": 128, "Drip": 129,
    "Splinter": 130, "Exposed": 131, "Taxed": 132, "Discount": 133,
    "Rekt": 200, "Offline": 201, "GlitchedMind": 202, "FUD": 203, "HODLed": 204,
    "FiftyOnePercentAttacked": 205, "MEVExtracted": 206, "DustStorm": 207,
    "Overleveraged": 208, "BridgedOut": 209, "ForkedChain": 210, "CompressedData": 211,
    "BotSwarm": 212, "MemeSurge": 213, "ShardPartition": 214, "EncryptedSeal": 215,
    "BurnedTokens": 216, "FrozenAssets": 217, "NodeRelay": 218, "GasSpike": 219,
    "ThreadLock": 300, "ExploitMark": 301, "Broadcast": 302, "Yield": 303,
    "Immovable": 304, "Staggered": 305, "Surging": 306, "DamageIntercept": 309,
    "SearField": 310, "Kindled": 311, "CipherLocked": 312,
}

ORPHAN_NAMES = [
    "Reinforced", "DustStorm", "BridgedOut", "ForkedChain",
    "CompressedData", "MemeSurge", "NodeRelay",
]

# SignatureChemistryRules.TryGetSignature / wall-breakers / Forked rule.
SIGNATURE = {
    "Node": ("Pumped", "AttackerAlly", 1),
    "Gas": ("Taxed", "Defender", 1),
    "Block": ("Anchored", "Defender", 1),
    "Encrypted": ("Jammed", "Defender", 1),
    "Burned": ("Rugged", "Defender", 2),
    "Frozen": ("Slowed", "Defender", 1),
    "Forked": ("Splinter", "Attacker", 1),
    "Mined": ("Pumped", "Attacker", 1),
    "Staked": ("Drip", "Attacker", 2),
    "Compressed": ("Discount", "Attacker", 1),
    "Bot": ("Drained", "Defender", 1),
    "Glitched": ("Exposed", "Defender", 1),
    "Shard": ("Shattered", "Defender", 1),
}
WALLS = {
    ("Gas", "Staked"): ("Isolated", "Defender", 1),
    ("Burned", "Staked"): ("Isolated", "Defender", 1),
    ("Mined", "Block"): ("Shattered", "Defender", 1),
    ("Glitched", "Block"): ("CascadeFailure", "Defender", 0),
}

END_STEP_BASE = {
    "Rugged", "Kindled", "Drip", "Pumped", "Yield", "FOMO", "Corroded", "HODLed",
}
NEXT_ACTION = {
    "Staggered", "Surging", "Splinter", "Amplified", "DamageIntercept",
    "Broadcast", "Anchored", "Taxed", "Discount",
}
TURN_START_QUEUED = {"FrozenAssets", "ThreadLock"}


def stage_mult(stage: int) -> float:
    if stage >= 0:
        return (2.0 + stage) / 2.0
    return 2.0 / (2.0 + abs(stage))


def median_int(values):
    values = sorted(values)
    n = len(values)
    if n == 0:
        raise SystemExit("empty median")
    if n % 2 == 1:
        return int(values[n // 2])
    # Average of the two middle, round half away from zero via int(x+0.5) for positives.
    avg = (values[n // 2 - 1] + values[n // 2]) / 2.0
    return int(math.floor(avg + 0.5))


def load_species():
    rows = []
    root = SNAP / "Assets/Data/Combat/ChainlingSpecies"
    for path in sorted(root.glob("*.asset")):
        text = path.read_text(encoding="utf-8", errors="replace")
        if "baseMaxHP:" not in text:
            continue
        def grab(key):
            m = re.search(rf"^\s*{key}:\s*(-?\d+)", text, re.M)
            return int(m.group(1)) if m else 0
        hp = grab("baseMaxHP")
        if hp <= 0:
            continue
        rows.append({
            "id": re.search(r"speciesId:\s*(\S+)", text).group(1),
            "name": re.search(r"displayName:\s*(.+)", text).group(1).strip(),
            "hp": hp,
            "matk": grab("baseMeleeAtk"),
            "mdef": grab("baseMeleeDef"),
            "ratk": grab("baseRangedAtk"),
            "rdef": grab("baseRangedDef"),
            "spd": grab("baseSpeed"),
        })
    return rows


def progress(base_hp, base_stat, rebirth):
    # ProgressionConfig_Default: auto HP percent 0.05, auto stat flat 1, percents 0, pick 0.
    hp = base_hp + int(round(base_hp * 0.05 * rebirth))
    stat = base_stat + rebirth  # flat 1 * n, percent 0
    return max(1, hp), max(1, stat)


def load_status_defs():
    defs = {}
    root = SNAP / "Assets/Data/Combat/StatusDef"
    for path in sorted(root.glob("StatusDef_*.asset")):
        text = path.read_text(encoding="utf-8", errors="replace")
        sid = int(re.search(r"statusId:\s*(\d+)", text).group(1))
        name = re.search(r"displayName:\s*(.+)", text).group(1).strip()
        duration = int(re.search(r"defaultDuration:\s*(-?\d+)", text).group(1))
        sclass = int(re.search(r"statusClass:\s*(\d+)", text).group(1))
        origin = int(re.search(r"origin:\s*(\d+)", text).group(1))
        debuff = re.search(r"isDebuff:\s*(\d+)", text).group(1) == "1"
        buff = re.search(r"isBuff:\s*(\d+)", text).group(1) == "1"
        eot_dmg = float(re.search(r"endOfTurnDamagePercent:\s*([0-9.]+)", text).group(1))
        has_eot_ap = re.search(r"hasEndOfTurnAP:\s*(\d+)", text).group(1) == "1"
        eot_ap = int(re.search(r"endOfTurnAPChange:\s*(-?\d+)", text).group(1))
        stages = []
        # stage blocks are indented list items
        for block in re.finditer(
            r"- stat:\s*(\d+)\s+stages:\s*(-?\d+)\s+applyOnce:\s*(\d+)\s+usesCombatStage:\s*(\d+)\s+combatStage:\s*(\d+)",
            text,
        ):
            stages.append({
                "stat": int(block.group(1)),
                "stages": int(block.group(2)),
                "applyOnce": block.group(3) == "1",
                "combat": block.group(4) == "1",
                "combatStage": int(block.group(5)),
            })
        defs[sid] = {
            "name": name, "duration": duration, "sclass": sclass, "origin": origin,
            "debuff": debuff, "buff": buff, "eot_dmg": eot_dmg, "has_eot_ap": has_eot_ap,
            "eot_ap": eot_ap, "stages": stages, "file": path.name,
        }
    return defs


def load_csv_statuses():
    path = SNAP / "Docs/Specs/Combat/Data/Statuses.csv"
    rows = {}
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows[row["StatusId"]] = row
    return rows


def load_moves():
    path = SNAP / "Docs/Specs/Combat/Data/Moves.csv"
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_matrix():
    text = (SNAP / "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset").read_text(encoding="utf-8")
    cells = []
    for block in re.finditer(
        r"- attackerType:\s*(\d+)\s+defenderType:\s*(\d+)\s+output:\s+statusId:\s*(\d+)\s+recipient:\s*(\d+)",
        text,
    ):
        cells.append({
            "atk": int(block.group(1)),
            "defn": int(block.group(2)),
            "status": int(block.group(3)),
            "recipient": int(block.group(4)),
        })
    return cells


TYPE_NAME = {
    1: "Node", 2: "Gas", 3: "Block", 4: "Encrypted", 5: "Burned", 6: "Frozen",
    7: "Forked", 8: "Mined", 9: "Staked", 10: "Compressed", 11: "Bot", 12: "Glitched",
    13: "Shard", 14: "Meme",
}
ID_NAME = {v: k for k, v in SID.items()}

CORE_STAT = {0: "hp", 1: "matk", 2: "mdef", 3: "ratk", 4: "rdef", 5: "spd"}
COMBAT_STAGE = {0: "matk", 1: "mdef", 2: "ratk", 3: "rdef", 4: "spd", 5: "acc", 6: "eva", 7: "crit"}


class Unit:
    def __init__(self, name, team, slot, body, power):
        self.name = name
        self.team = team
        self.slot = slot
        self.maxhp = body["hp"]
        self.hp = float(body["hp"])
        self.matk = body["matk"]
        self.mdef = body["mdef"]
        self.spd_base = body["spd"]
        self.power = power
        self.ap = AP_PER_TURN  # turn-start regen already happened on the grant turn
        self.atk_stage = 0
        self.def_stage = 0
        self.spd_stage = 0
        self.acc_stage = 0
        self.eva_stage = 0
        self.alive = True
        self.acted = False
        self.skip_action = False
        self.exposed = False
        self.firewall_up = False
        self.firewall_ready = False
        self.leaked = False
        self.next_cost_delta = 0  # +1 taxed, -1 discount, once
        self.next_mult = 1.0  # surging / staggered / amplified / splinter single
        self.spread_next = False
        self.anchor_next = False
        self.focus_next = False
        self.misact = 0.0  # chance the action deals 0
        self.rekt = 0.0
        self.sleep = False
        self.threadlock_pending = False
        self.threadlocked = False
        self.regen_cut = 0
        self.siphon = False
        self.owned = []  # (field, delta) to revert
        self.effects = []  # clocked effects
        self.dmg_taken = 0.0
        self.cap_ko = False

    def speed(self):
        return max(1, int(self.spd_base * stage_mult(self.spd_stage)))


def stage_field(st):
    if st["combat"]:
        return {"acc": "acc_stage", "eva": "eva_stage", "spd": "spd_stage",
                "matk": "atk_stage", "mdef": "def_stage"}.get(COMBAT_STAGE.get(st["combatStage"], ""))
    return {"matk": "atk_stage", "mdef": "def_stage", "spd": "spd_stage"}.get(CORE_STAT.get(st["stat"], ""))


def add_stage(unit: Unit, field: str, delta: int):
    if delta == 0:
        return
    cur = getattr(unit, field)
    # stage clamp -6..6
    nxt = max(-6, min(6, cur + delta))
    applied = nxt - cur
    setattr(unit, field, nxt)
    if applied:
        unit.owned.append((field, applied))


def revert_owned(unit: Unit, owned_snapshot):
    # revert only the deltas in this snapshot, from the end
    for field, delta in reversed(owned_snapshot):
        cur = getattr(unit, field)
        setattr(unit, field, max(-6, min(6, cur - delta)))


def is_end_step(name, defn, mode):
    if mode == "signature" and name in ("Drained", "MEVExtracted"):
        return False
    if name in END_STEP_BASE:
        return True
    if defn and defn["eot_dmg"] > 0 and name not in ("Kindled",):
        return True
    if defn and defn["has_eot_ap"] and defn["eot_ap"] != 0:
        return True
    if defn:
        for st in defn["stages"]:
            if not st["applyOnce"]:
                return True
    return False


def should_hold(name, defn, duration, has_acted, mode):
    if name in NEXT_ACTION:
        return True
    if name in TURN_START_QUEUED:
        return False
    if mode == "signature" and name in ("Drained", "MEVExtracted"):
        return True
    if is_end_step(name, defn, mode):
        return False
    return duration == 1 or has_acted


def expected_damage(attacker: Unit, defender: Unit, power, accuracy, projectile, extra):
    acc = stage_mult(attacker.acc_stage)
    eva = stage_mult(defender.eva_stage)
    chance = min(1.0, (acc / eva) * (accuracy / 100.0))
    atk = max(1, int(attacker.matk * stage_mult(attacker.atk_stage)))
    defn = max(1, int(defender.mdef * stage_mult(defender.def_stage)))
    mult = extra
    if defender.exposed:
        mult *= 1.15
    total = 0.0
    for i in range(ROLL_BINS):
        roll = 0.85 + (1.0 - 0.85) * ((i + 0.5) / ROLL_BINS)
        raw = (power * (atk / defn) * roll + 1.0) * mult
        if projectile and defender.firewall_ready:
            raw *= 0.70
        total += math.floor(max(0.0, raw))
    mean = total / ROLL_BINS
    return chance * mean


def deal(attacker, defender, amount, cap_ko):
    if amount <= 0 or not defender.alive:
        return 0.0
    # Open-book counts the whole hit. A KO race stops at 0 HP.
    dealt = min(defender.hp, amount) if cap_ko else amount
    defender.dmg_taken += dealt
    defender.hp -= dealt
    if cap_ko and defender.hp <= 1e-9:
        defender.hp = 0.0
        defender.alive = False
    if attacker.siphon and dealt > 0 and attacker.alive:
        heal = int(dealt * 0.25)
        attacker.hp = min(attacker.maxhp, attacker.hp + heal)
        attacker.dmg_taken -= heal
    return dealt


def apply_effect(unit: Unit, name, duration, mode, has_acted, defs, projectile_context):
    """Apply one status at the moment of the granting hit. Stages that are apply-once land now."""
    defn = defs.get(SID.get(name, -1))
    unit.effects.append({
        "name": name,
        "turns": duration if name not in ("Shattered",) or mode == "signature" or name == "Shattered" else duration,
        "hold": should_hold(name, defn, duration, has_acted, mode) if name != "Shattered" or mode == "signature" else (mode == "signature"),
        "end_step": is_end_step(name, defn, mode),
        "mode": mode,
        "counter": 1 if name == "Rugged" else 0,
        "defn": defn,
        "owned_at": len(unit.owned),
        "projectile": projectile_context,
    })
    # Shattered chip now. Never KOs (engine leaves 1 HP).
    if name == "Shattered":
        requested = max(1, int(unit.hp * 0.08))
        loss = min(max(0.0, unit.hp - 1.0), float(requested))
        unit.hp -= loss
        unit.dmg_taken += loss
        # stage rider
        if mode == "signature":
            unit.effects[-1]["turns"] = max(1, duration)
            unit.effects[-1]["hold"] = True
            unit.effects[-1]["end_step"] = False
        else:
            unit.effects[-1]["turns"] = 2
            unit.effects[-1]["hold"] = False
            unit.effects[-1]["end_step"] = False
        add_stage(unit, "def_stage", -1)
        unit.effects[-1]["stage_from"] = len(unit.owned) - 1
    elif name == "Exposed" or name == "ExploitMark":
        unit.exposed = True
    elif name == "Firewall":
        unit.firewall_up = True
        unit.firewall_ready = True
    elif name == "Taxed":
        unit.next_cost_delta = max(unit.next_cost_delta, 1)
    elif name == "Discount":
        unit.next_cost_delta = min(unit.next_cost_delta, -1) if unit.next_cost_delta <= 0 else unit.next_cost_delta
        # highest discount wins, separate field. A fresh grant sets -1.
        unit.next_cost_delta = -1
    elif name == "Surging":
        unit.next_mult *= 1.25
    elif name == "Staggered":
        unit.next_mult *= 0.90
    elif name == "Amplified":
        unit.next_mult *= 2.0
    elif name == "Broadcast":
        unit.spread_next = True
    elif name == "Anchored":
        unit.anchor_next = True
    elif name == "Splinter":
        if mode == "signature":
            unit.focus_next = True
        else:
            unit.next_mult *= 1.15  # single-target path; spread path is a separate scenario
    elif name == "ThreadLock":
        unit.threadlock_pending = True  # lands at the next turn start, before regen
    elif name == "Drained" and mode == "signature":
        unit.regen_cut = 1
    elif name == "MEVExtracted" and mode == "signature":
        unit.regen_cut = 1
    elif name == "GlitchedMind":
        unit.misact = 0.50
    elif name == "Rekt":
        unit.rekt = 0.25
    elif name == "Offline":
        unit.sleep = True
    elif name == "Leaked":
        unit.leaked = True
    elif name == "Siphoned":
        unit.siphon = True
    elif defn:
        for st in defn["stages"]:
            if not st["applyOnce"]:
                continue
            field = stage_field(st)
            if field:
                add_stage(unit, field, st["stages"])
    if name == "Slowed":
        # Chemistry applies slowedSpeedStages (-2) itself, not via the asset stage list.
        # The asset has no stageEffects. Don't double-apply if we already added from the asset.
        if not any(e["name"] == "Slowed" for e in unit.effects[:-1]):
            # only if asset didn't already add speed
            already = False
            if defn:
                for st in defn["stages"]:
                    if st["applyOnce"] and not st["combat"] and CORE_STAT.get(st["stat"]) == "spd":
                        already = True
            if not already:
                add_stage(unit, "spd_stage", -2)


def end_step_effects(unit: Unit, allies, foes):
    """Mirror ProcessEndOfTurn effect loop, then the decrement loop."""
    if not unit.alive:
        return
    # Kindled first, 6%, even though it is also in the list.
    for eff in list(unit.effects):
        if eff["name"] == "Kindled" and eff["turns"] > 0:
            dot = max(1, int(unit.maxhp * 0.06))
            unit.dmg_taken += dot
            unit.hp -= dot
            if unit.hp <= 0 and unit.cap_ko:
                unit.hp = 0
                unit.alive = False
                return
    for eff in list(unit.effects):
        if eff["turns"] <= 0:
            continue
        name = eff["name"]
        if name == "Rugged":
            if eff["mode"] == "signature":
                pct = 0.12 if eff["counter"] >= 2 else 0.06
            else:
                tick = max(1, min(15, eff["counter"]))
                pct = tick / 16.0
                eff["counter"] = min(15, tick + 1)
            dot = max(1, int(unit.maxhp * pct))
            unit.dmg_taken += dot
            unit.hp -= dot
            if unit.hp <= 0 and unit.cap_ko:
                unit.hp = 0
                unit.alive = False
                return
        elif name == "FOMO":
            dot = max(1, int(unit.maxhp * 0.0625))
            unit.dmg_taken += dot
            unit.hp -= dot
            if unit.hp <= 0 and unit.cap_ko:
                unit.hp = 0
                unit.alive = False
                return
        elif name == "Drip":
            heal = max(1, int(math.floor(unit.maxhp * 0.06 + 0.5)))
            room = unit.maxhp - unit.hp if unit.cap_ko else heal
            healed = min(heal, max(0.0, room)) if unit.cap_ko else heal
            unit.hp += healed
            unit.dmg_taken -= healed
        elif name in ("Pumped", "Yield") and not unit.threadlocked:
            unit.ap = min(AP_CAP, unit.ap + 1)
        elif name == "Drained" and eff["mode"] != "signature":
            unit.ap = max(0, unit.ap - 1)
        elif name == "MEVExtracted" and eff["mode"] != "signature":
            unit.ap = max(0, unit.ap - 1)
        if eff.get("defn"):
            for st in eff["defn"]["stages"]:
                if st["applyOnce"]:
                    continue
                field = stage_field(st)
                if field:
                    add_stage(unit, field, st["stages"])
    # Decrement.
    kept = []
    for eff in unit.effects:
        if eff["hold"]:
            eff["hold"] = False
            kept.append(eff)
            continue
        eff["turns"] -= 1
        if eff["turns"] <= 0:
            expire_effect(unit, eff)
        else:
            kept.append(eff)
    unit.effects = kept
    # Next-move AP adjustments expire when the grant turn is behind and unused.
    # Handled by the action consumer; leftover cost delta cleared if the clock says so.
    unit.regen_cut = 0
    for eff in unit.effects:
        if eff["mode"] == "signature" and eff["name"] in ("Drained", "MEVExtracted") and eff["turns"] > 0:
            unit.regen_cut = 1


def expire_effect(unit: Unit, eff):
    name = eff["name"]
    # Revert stages owned after the effect was applied. Approximate: revert all
    # owned deltas that this status is responsible for. We snapshot length at apply
    # and also any corroded/hodl adds. Simplest correct approach for a single
    # tested status: revert every owned stage on the unit when ITS status expires.
    # Fights apply one tested status, so this matches "the status owns its stages".
    if name in ("Jammed", "Dusted", "Slowed", "FUD", "BotSwarm", "GasSpike", "Immovable",
                "HODLed", "ShardPartition", "BurnedTokens", "SearField", "Corroded",
                "Shattered", "FiftyOnePercentAttacked", "FOMO", "Reinforced", "CompressedData"):
        revert_owned(unit, unit.owned)
        unit.owned = []
        if name == "Shattered":
            pass
    if name in ("Exposed", "ExploitMark"):
        unit.exposed = False
    if name == "Firewall":
        unit.firewall_up = False
        unit.firewall_ready = False
    if name == "Leaked":
        unit.leaked = False
    if name == "Siphoned":
        unit.siphon = False
    if name == "GlitchedMind":
        unit.misact = 0.0
    if name == "Rekt":
        unit.rekt = 0.0
    if name == "Offline":
        unit.sleep = False
    if name == "ThreadLock":
        unit.threadlocked = False
    if name in NEXT_ACTION:
        unit.next_mult = 1.0
        unit.spread_next = False
        unit.anchor_next = False
        unit.focus_next = False
        unit.next_cost_delta = 0


def start_turn(unit: Unit):
    if not unit.alive:
        return
    if unit.threadlock_pending:
        unit.threadlocked = True
        unit.threadlock_pending = False
        unit.effects.append({
            "name": "ThreadLock", "turns": 1, "hold": False, "end_step": False,
            "mode": "legacy", "counter": 0, "defn": None, "owned_at": 0, "projectile": False,
        })
    if unit.firewall_up:
        unit.firewall_ready = True
    if unit.sleep:
        unit.skip_action = True
    gain = 0 if unit.threadlocked else max(0, AP_PER_TURN - unit.regen_cut)
    unit.ap = min(AP_CAP, unit.ap + gain)
    unit.acted = False


def act(unit: Unit, foes, allies, power, projectile, spread_power):
    if not unit.alive:
        return
    if unit.skip_action:
        unit.skip_action = False
        unit.sleep = False  # one skip, then the status may still be up; engine clears the flag only
        return
    # Wake if a faster foe already hit them.
    if unit.sleep and unit.hp < unit.maxhp:
        unit.sleep = False
        unit.skip_action = False
    p_fail = min(1.0, unit.misact + unit.rekt)
    # One action per active slot per turn (ExecuteTurn2v2). Extra AP is banked, not a second swing.
    # Discount therefore saves 1 AP on that one move. It does not grant another attack.
    cost = max(0, MOVE_COST + unit.next_cost_delta)
    if unit.ap < cost:
        return
    swings = 1
    unit.next_cost_delta = 0
    living = [f for f in foes if f.alive]
    if not living:
        return
    # Leaked taxes the actor before the move, and KOs cancel the move.
    if any(a.leaked for a in allies if a.alive) or unit.leaked:
        tax = max(1, int(unit.maxhp * 0.10))
        unit.dmg_taken += tax
        unit.hp -= tax
        if unit.hp <= 0 and unit.cap_ko:
            unit.hp = 0
            unit.alive = False
            return
    for s in range(swings):
        if unit.ap < cost or not unit.alive:
            break
        unit.ap -= cost
        mult = unit.next_mult
        unit.next_mult = 1.0
        targets = [living[0]]
        if unit.spread_next and not unit.anchor_next:
            targets = [f for f in foes if f.alive]
        elif unit.anchor_next:
            targets = [living[0]]
        # Broadcast / splinter spread uses the move's own power. Our baseline move is single-target,
        # so Broadcast creates a second hit at the same power. Anchored on a single-target move does nothing.
        extra_targets = targets[1:]
        primary = targets[0]
        fail = p_fail
        dmg = expected_damage(unit, primary, power, ACCURACY, projectile, mult) * (1.0 - fail)
        if unit.focus_next and len(targets) > 1:
            dmg *= 1.15
        deal(unit, primary, dmg, unit.cap_ko)
        if primary.sleep and primary.hp < primary.maxhp:
            primary.sleep = False
            primary.skip_action = False
        for extra in extra_targets:
            if not extra.alive:
                continue
            ed = expected_damage(unit, extra, power, ACCURACY, projectile, mult) * (1.0 - fail)
            deal(unit, extra, ed, unit.cap_ko)
        if projectile and primary.firewall_ready:
            primary.firewall_ready = False
        unit.spread_next = False
        unit.anchor_next = False
        unit.focus_next = False
        unit.acted = True
        living = [f for f in foes if f.alive]
        if not living:
            break


def team_hp(units):
    return sum(u.hp for u in units)


def make_units(body, power, shape):
    if shape == "1v1":
        a = [Unit("A1", 0, 0, body, power)]
        b = [Unit("B1", 1, 0, body, power)]
    else:
        a = [Unit("A1", 0, 0, body, power), Unit("A2", 0, 1, body, power)]
        b = [Unit("B1", 1, 0, body, power), Unit("B2", 1, 1, body, power)]
    return a, b


def run_fight(body, power, shape, setup, projectile=False, spread_scenario=False, chain=None, cap_ko=False):
    """setup(units_a, units_b) applies the tested status. chain is None or 'once' or 'sustain'."""
    a, b = make_units(body, power, shape)
    for u in a + b:
        u.cap_ko = cap_ko
    setup(a, b)
    # Grant turn: A1 already spent its action to land the effect. AP was 2, now 0.
    a[0].ap = 0
    a[0].acted = True
    # Remaining actors this turn, speed order. Tie: lower team, then lower slot (A already moved first).
    def order(pool):
        return sorted(pool, key=lambda u: (-u.speed(), u.team, u.slot))

    def living_all():
        return [u for u in a + b if u.alive]

    for turn in range(HORIZON):
        if turn > 0:
            for u in a + b:
                start_turn(u)
        pool = [u for u in (a + b) if u.alive and not u.acted]
        # Chain marks: A1's grant hit already stamped B1 if chain is set.
        if chain and turn == 0:
            b[0].prime = "Node"
            b[0].prime_from = "A1"
            b[0].prime_turn = 0
            b[0].surge_turn = -1
        for u in order(pool):
            if not u.alive:
                continue
            foes = b if u.team == 0 else a
            allies = a if u.team == 0 else b
            # Surge before the hit resolves, matching ResolveChainMark order (detonate, then maybe restamp).
            if chain and foes and foes[0].alive and getattr(foes[0], "prime", None):
                tgt = foes[0]
                relation_ok = True  # non-resisted
                different_person = tgt.prime_from != u.name
                different_type = tgt.prime != ("Node" if u.slot == 0 else "Gas")
                if relation_ok and different_person and different_type and tgt.surge_turn != turn:
                    tgt.prime = None
                    tgt.surge_turn = turn
                    u.ap = min(AP_CAP, u.ap + 1)
                    u.surged = getattr(u, "surged", 0) + 1
                    if chain == "sustain":
                        # The detonation hit is also advantage, so it stamps the hitter's type.
                        tgt.prime = "Node" if u.slot == 0 else "Gas"
                        tgt.prime_from = u.name
                        tgt.prime_turn = turn
            elif chain == "sustain" and foes and foes[0].alive and u.team == 0:
                tgt = foes[0]
                if not getattr(tgt, "prime", None):
                    tgt.prime = "Node" if u.slot == 0 else "Gas"
                    tgt.prime_from = u.name
                    tgt.prime_turn = turn
            use_power = power
            act(u, foes, allies, use_power, projectile, None)
        for u in a + b:
            end_step_effects(u, a if u.team == 0 else b, b if u.team == 0 else a)
            if chain and getattr(u, "prime", None) is not None and turn > getattr(u, "prime_turn", -1):
                # ExpireStaleChainPrime: turn > prime turn clears. A restamp this turn survives.
                if turn > u.prime_turn:
                    u.prime = None
        if not any(u.alive for u in a) or not any(u.alive for u in b):
            break
    surges = sum(getattr(u, "surged", 0) for u in a + b)
    return {
        "a_hp": team_hp(a),
        "b_hp": team_hp(b),
        "a_dmg": sum(u.dmg_taken for u in a),
        "b_dmg": sum(u.dmg_taken for u in b),
        "a_ap": sum(u.ap for u in a),
        "b_ap": sum(u.ap for u in b),
        "a_alive": sum(1 for u in a if u.alive),
        "b_alive": sum(1 for u in b if u.alive),
        "surges": surges,
    }


def swing(control, treat, hit_value):
    """Positive means the tested effect helped team A. Uses uncapped damage taken."""
    hp = (treat["b_dmg"] - control["b_dmg"]) + (control["a_dmg"] - treat["a_dmg"])
    # Leftover AP is worth half a 2 AP hit, so a banked point is not zero and is not a full attack.
    ap = ((treat["a_ap"] - control["a_ap"]) - (treat["b_ap"] - control["b_ap"])) * (hit_value / MOVE_COST)
    return hp, ap, hp + ap


def catalog_duration(name, defs):
    sid = SID.get(name)
    if sid in defs:
        return defs[sid]["duration"]
    return None


def score_status(name, mode, duration, body, power, defs, projectile=False):
    """Return 1v1 and 2v2 swings. Beneficial effects land on A1 (already acted).
    Harmful effects land on B1 (has not acted)."""
    beneficial = name in {
        "Pumped", "Yield", "Siphoned", "Drip", "Firewall", "Splinter", "Amplified",
        "Discount", "Surging", "Broadcast", "HODLed", "ShardPartition", "Immovable",
        "EncryptedSeal", "GasSpike", "FOMO",
    }
    # GasSpike and FOMO are hybrid; they sit on the user.
    target_is_a = beneficial

    def setup(a, b):
        host = a[0] if target_is_a else b[0]
        has_acted = target_is_a  # A1 already acted; B1 has not
        apply_effect(host, name, duration, mode, has_acted, defs, projectile)

    control = run_fight(body, power, "1v1", lambda a, b: None, projectile)
    treat = run_fight(body, power, "1v1", setup, projectile)
    hit = expected_damage(Unit("x", 0, 0, body, power), Unit("y", 1, 0, body, power), power, ACCURACY, projectile, 1.0)
    hp1, ap1, tot1 = swing(control, treat, hit)
    control2 = run_fight(body, power, "2v2", lambda a, b: None, projectile)
    treat2 = run_fight(body, power, "2v2", setup, projectile)
    hp2, ap2, tot2 = swing(control2, treat2, hit)
    return {
        "hit": round(hit, 4),
        "v1_hp": round(hp1, 4),
        "v1_ap": round(ap1, 4),
        "v1": round(tot1, 4),
        "v2_hp": round(hp2, 4),
        "v2_ap": round(ap2, 4),
        "v2": round(tot2, 4),
    }


def main():
    species = load_species()
    defs = load_status_defs()
    csv_rows = load_csv_statuses()
    moves = load_moves()
    matrix = load_matrix()

    bases = {
        "hp": median_int([s["hp"] for s in species]),
        "matk": median_int([s["matk"] for s in species]),
        "mdef": median_int([s["mdef"] for s in species]),
        "ratk": median_int([s["ratk"] for s in species]),
        "rdef": median_int([s["rdef"] for s in species]),
        "spd": median_int([s["spd"] for s in species]),
    }
    bodies = {}
    for label, rebirth in (("mid", 2), ("late", 5)):
        hp, _ = progress(bases["hp"], bases["hp"], rebirth)
        _, matk = progress(bases["hp"], bases["matk"], rebirth)
        _, mdef = progress(bases["hp"], bases["mdef"], rebirth)
        _, spd = progress(bases["hp"], bases["spd"], rebirth)
        # progress() uses the stat base for the flat, but I passed hp as first arg only for hp.
        hp = bases["hp"] + int(round(bases["hp"] * 0.05 * rebirth))
        matk = bases["matk"] + rebirth
        mdef = bases["mdef"] + rebirth
        spd = bases["spd"] + rebirth
        bodies[label] = {"hp": hp, "matk": matk, "mdef": mdef, "spd": spd, "rebirth": rebirth}

    melee = []
    ranged = []
    spreads = []
    producers = defaultdict(list)
    for mv in moves:
        cat = mv["Category"]
        try:
            power = int(mv["Power"] or 0)
            cost = int(mv["APCost"] or 0)
            hmin = int(mv["HitMin"] or 1)
            hmax = int(mv["HitMax"] or 1)
            acc = int(mv["Accuracy"] or 0)
        except ValueError:
            continue
        if cat in ("DamagingMelee", "DamagingRanged") and cost == 2 and power > 0 and hmin == 1 and hmax == 1:
            bucket = melee if cat == "DamagingMelee" else ranged
            bucket.append(power)
        if mv["Targeting"] == "AllEnemies" and cat.startswith("Damaging") and power > 0:
            spreads.append(power)
        blob = mv.get("StatusEffects") or ""
        if blob:
            for part in blob.split("|"):
                sid_name = part.split(":")[0]
                if sid_name:
                    producers[sid_name].append(mv["MoveId"])

    melee_power = median_int(melee)
    ranged_power = median_int(ranged) if ranged else melee_power
    spread_power = median_int(spreads) if spreads else 0

    # Matrix counts
    by_status = Counter()
    for cell in matrix:
        by_status[ID_NAME.get(cell["status"], str(cell["status"]))] += 1

    # One clean hit value at each band, no stages.
    hit_values = {}
    for label, body in bodies.items():
        dummy_a = Unit("a", 0, 0, body, melee_power)
        dummy_b = Unit("b", 1, 0, body, melee_power)
        hit_values[label] = round(expected_damage(dummy_a, dummy_b, melee_power, ACCURACY, False, 1.0), 4)

    # Statuses to score. Duration: signature override when the signature table sets it, else catalog.
    sig_dur = {}
    for _t, (st, _rec, dur) in SIGNATURE.items():
        sig_dur[st] = dur
    for (_a, _d), (st, _rec, dur) in WALLS.items():
        sig_dur.setdefault(st, dur)

    # Reachable general statuses and their typical move duration (mode of the duration field).
    move_dur = defaultdict(list)
    for mv in moves:
        blob = mv.get("StatusEffects") or ""
        for part in blob.split("|"):
            bits = part.split(":")
            if len(bits) >= 2 and bits[0]:
                try:
                    move_dur[bits[0]].append(int(bits[1]))
                except ValueError:
                    pass

    scored = []
    names = []
    # Every non-orphan id we can describe, plus orphans as unreachable.
    for name in SID:
        if name in ORPHAN_NAMES:
            continue
        names.append(name)

    for name in names:
        cat_dur = catalog_duration(name, defs)
        if cat_dur is None:
            cat_dur = 0
        # Shattered catalog class is Instant (duration 0). The engine writes a 2-turn rider in Legacy
        # and the signature duration in Signature.
        for mode in ("legacy", "signature"):
            if mode == "signature" and name in sig_dur:
                duration = sig_dur[name]
            elif name == "Shattered" and mode == "legacy":
                duration = 2
            elif name == "Shattered" and mode == "signature":
                duration = sig_dur.get(name, 1)
            else:
                duration = cat_dur
            # Skip signature rescore when the body is identical and chemistry doesn't retune it,
            # but still score it so the table can say "same".
            if duration <= 0 and name not in ("CascadeFailure", "Defueled", "Shattered"):
                # Instant or empty. Score specials below.
                if name not in ("Defueled", "CascadeFailure"):
                    continue
            for band, body in bodies.items():
                if name in ("Defueled", "CascadeFailure", "EncryptedSeal", "CipherLocked",
                            "Isolated", "FrozenAssets", "DamageIntercept", "Offline"):
                    continue
                result = score_status(name, mode, max(duration, 1) if name != "Shattered" else duration, body, melee_power, defs)
                result.update({
                    "name": name, "mode": mode, "band": band, "duration": duration,
                    "shape_note": "standard",
                })
                scored.append(result)

    # Firewall against a projectile button (same power, so the 30% is the only difference).
    for mode in ("legacy", "signature"):
        for band, body in bodies.items():
            result = score_status("Firewall", mode, 2, body, melee_power, defs, projectile=True)
            result.update({"name": "FirewallProjectile", "mode": mode, "band": band, "duration": 2, "shape_note": "projectile"})
            scored.append(result)

    # Broadcast in 2v2 is the interesting one; already in score_status. Anchored vs a spread is
    # scored by giving B1 a spread_next in the control? Anchored on B doesn't change our attacks.
    # Anchored on A stops A's spread. Score it as A1's next move would have been Broadcast-like.
    # Separate small scenario: A1 has Broadcast in control? We want the value of ANCHORED on the foe,
    # i.e. B1's next move doesn't splash. Model: without anchor, B1's next act hits both A1 and A2
    # at spread_power; with anchor it hits one. That's the denial.
    def score_anchor(band, body):
        def bare(a, b):
            b[0].spread_next = True
        def anchored(a, b):
            b[0].spread_next = True
            b[0].anchor_next = True
        # Use the spread power for that one move by temporarily... act() uses `power` not spread_power.
        # Call run with spread_power as the attack power so the splash is the spread button.
        c = run_fight(body, spread_power, "2v2", bare)
        t = run_fight(body, spread_power, "2v2", anchored)
        hit = hit_values[band]
        hp, ap, tot = swing(c, t, hit)
        return round(tot, 4), round(hp, 4)

    anchor_scores = {band: score_anchor(band, body) for band, body in bodies.items()}

    # Cascade: third application deals 25% max HP, and it does not KO by itself in the engine
    # only if HP is low. The chip is max(1, int(maxhp * 0.25)). Per application over a committed
    # 3-hit is that chip / 3. The chip lands on top of the hits, so the status's own value is the chip.
    cascade = {}
    for band, body in bodies.items():
        chip = max(1, int(body["hp"] * 0.25))
        cascade[band] = {"chip": chip, "per_stack": round(chip / 3.0, 4)}

    # Defueled: value of deleting one fresh harmful. Filled after we have scores.
    # Prime / Surge.
    prime = {}
    for band, body in bodies.items():
        hit = hit_values[band]
        for shape in ("1v1", "2v2"):
            control = run_fight(body, melee_power, shape, lambda a, b: None, chain=None)
            once = run_fight(body, melee_power, shape, lambda a, b: None, chain="once")
            sustain = run_fight(body, melee_power, shape, lambda a, b: None, chain="sustain")
            prime[f"{band}_{shape}_once"] = {
                "swing": round(swing(control, once, hit)[2], 4),
                "hp": round(swing(control, once, hit)[0], 4),
                "ap": round(swing(control, once, hit)[1], 4),
                "surges": once["surges"],
            }
            prime[f"{band}_{shape}_sustain"] = {
                "swing": round(swing(control, sustain, hit)[2], 4),
                "hp": round(swing(control, sustain, hit)[0], 4),
                "ap": round(swing(control, sustain, hit)[1], 4),
                "surges": sustain["surges"],
            }

    # Specials that the generic loop skipped: Offline (faster-sleeper skip), Isolated (0),
    # FrozenAssets (0 in a no-switch fight), DamageIntercept (0 on equal bodies), Seal/Lock (0
    # when the opponent only attacks).
    specials = {
        "Isolated": 0.0,
        "FrozenAssets": 0.0,
        "DamageIntercept": 0.0,
        "EncryptedSeal": 0.0,
        "CipherLocked": 0.0,
        "Defueled_empty": 0.0,
    }

    # Offline: sleeper is faster, so they skip once before being hit. Model by setting B1 speed
    # stage +1 in both, and sleep on B1 in the treatment. Easier: one lost attack = one hit.
    # We'll run it.
    offline = {}
    for band, body in bodies.items():
        def setup_fast_sleep(a, b):
            b[0].spd_stage = 1
            b[0].sleep = True
            b[0].skip_action = False  # skip is armed at their next start, but on the grant turn
            # they have not started; if they are faster they act before being hit only if we
            # reorder. On the grant turn A1 already acted. B still acts this turn unless skip
            # is set. Engine sets skippingNextTurn at start of turn, which already happened.
            # So the skip is NEXT turn if they were put to sleep mid-turn. Wake if hit first.
            b[0].effects.append({
                "name": "Offline", "turns": 2, "hold": False, "end_step": False,
                "mode": "legacy", "counter": 0, "defn": None, "owned_at": 0, "projectile": False,
            })
        # Compare a fast B versus a fast sleeping B. The sleep flag skips their next start.
        def fast(a, b):
            b[0].spd_stage = 1
        c = run_fight(body, melee_power, "1v1", fast)
        t = run_fight(body, melee_power, "1v1", setup_fast_sleep)
        offline[band] = round(swing(c, t, hit_values[band])[2], 4)

    # Tier on late 2v2. Live mode is legacy, except signature-only names.
    sig_only = {"Taxed", "Discount", "Exposed"}
    # Pick the late 2v2 number.
    rank_rows = []
    seen = set()
    for row in scored:
        if row["band"] != "late":
            continue
        if row["name"] in ("FirewallProjectile",):
            continue
        key = row["name"]
        use_mode = "signature" if key in sig_only else "legacy"
        if row["mode"] != use_mode:
            continue
        if key in seen:
            continue
        seen.add(key)
        rank_rows.append(row)

    def tier_of(value, hit):
        if hit <= 0:
            return "D"
        ratio = value / hit
        if ratio >= 1.0:
            return "S"
        if ratio >= 0.50:
            return "A"
        if ratio >= 0.20:
            return "B"
        if ratio >= 0.05:
            return "C"
        return "D"

    late_hit = hit_values["late"]
    ranked = []
    for row in rank_rows:
        ranked.append({
            "name": row["name"],
            "mode": row["mode"],
            "duration": row["duration"],
            "v1": row["v1"],
            "v2": row["v2"],
            "v2_hp": row["v2_hp"],
            "v2_ap": row["v2_ap"],
            "tier": tier_of(row["v2"], late_hit),
            "ratio": round(row["v2"] / late_hit, 4) if late_hit else 0,
        })
    # Add specials and cascade and anchor and firewall projectile and prime.
    extras = [
        ("Anchored", anchor_scores["late"][0], "legacy", 1, "spread denial"),
        ("CascadeFailure", cascade["late"]["per_stack"], "legacy", 0, "per stack of the 25% chip"),
        ("Firewall", next(r["v2"] for r in scored if r["name"] == "FirewallProjectile" and r["band"] == "late" and r["mode"] == "legacy"), "legacy", 2, "projectile"),
        ("Offline", offline["late"], "legacy", 2, "skip if not woken"),
        ("Isolated", 0.0, "legacy", 2, "no support in this fight"),
        ("FrozenAssets", 0.0, "legacy", 1, "no switch in this fight"),
        ("DamageIntercept", 0.0, "legacy", 1, "equal bodies, hit moves seats"),
        ("EncryptedSeal", 0.0, "legacy", 1, "foe only attacks"),
        ("CipherLocked", 0.0, "legacy", 2, "foe only attacks"),
        ("Defueled", 0.0, "legacy", 0, "empty cleanse"),
    ]
    # Remove firewall generic if we replace with projectile.
    ranked = [r for r in ranked if r["name"] != "Firewall"]
    for name, value, mode, dur, note in extras:
        ranked.append({
            "name": name, "mode": mode, "duration": dur, "v1": value, "v2": value,
            "v2_hp": value, "v2_ap": 0, "tier": tier_of(value, late_hit),
            "ratio": round(value / late_hit, 4) if late_hit else 0, "note": note,
        })
    ranked.sort(key=lambda r: -r["v2"])

    # Mid numbers for the same keys.
    mid_map = {}
    for row in scored:
        if row["band"] == "mid" and row["shape_note"] == "standard":
            mid_map[(row["name"], row["mode"])] = row

    # Signature deltas for names scored in both.
    deltas = []
    for name in sorted(SID):
        leg = mid_map.get((name, "legacy"))
        # use late
        leg_l = next((r for r in scored if r["name"] == name and r["mode"] == "legacy" and r["band"] == "late" and r["shape_note"] == "standard"), None)
        sig_l = next((r for r in scored if r["name"] == name and r["mode"] == "signature" and r["band"] == "late" and r["shape_note"] == "standard"), None)
        if leg_l and sig_l and abs(leg_l["v2"] - sig_l["v2"]) > 0.05:
            deltas.append({
                "name": name,
                "legacy": leg_l["v2"],
                "signature": sig_l["v2"],
                "delta": round(sig_l["v2"] - leg_l["v2"], 4),
            })

    # Move duration modes
    move_duration_mode = {}
    for name, durs in move_dur.items():
        move_duration_mode[name] = Counter(durs).most_common(3)

    payload = {
        "species_counted": len(species),
        "species_ids": [s["id"] for s in species],
        "median_base": bases,
        "bodies": bodies,
        "melee_2ap_n": len(melee),
        "melee_2ap_power": melee_power,
        "ranged_2ap_n": len(ranged),
        "ranged_2ap_power": ranged_power,
        "spread_n": len(spreads),
        "spread_power": spread_power,
        "hit_values": hit_values,
        "matrix_cells": len(matrix),
        "matrix_by_status": dict(by_status),
        "status_def_count": len(defs),
        "csv_status_count": len(csv_rows),
        "move_producers": {k: v for k, v in sorted(producers.items())},
        "move_duration_mode": {k: v for k, v in sorted(move_duration_mode.items())},
        "anchor_scores": {k: {"total": v[0], "hp": v[1]} for k, v in anchor_scores.items()},
        "cascade": cascade,
        "offline": offline,
        "prime": prime,
        "ranked_late": ranked,
        "scores": [
            {"name": r["name"], "mode": r["mode"], "band": r["band"], "v1": r["v1"], "v2": r["v2"], "duration": r["duration"]}
            for r in scored
        ],
        "signature_deltas_late_2v2": deltas,
        "scored_count": len(scored),
        "assumptions": {
            "horizon_turns": HORIZON,
            "ap_per_turn": AP_PER_TURN,
            "move_cost": MOVE_COST,
            "accuracy": ACCURACY,
            "roll": "[0.85, 1.0) mean of 32 bin midpoints, then floor, matching CombatRng.NextFloat",
            "crit": "off",
            "stab": "off (enableStab false)",
            "iv": 0,
            "picks": 0,
            "stars_do_not_scale": True,
            "mid_rebirth": 2,
            "late_rebirth": 5,
            "ap_bank_value": "leftover AP * (one hit / 2)",
            "grant_timing": "A1 has already acted and spent 2 AP. B has not acted. Tie break is team A, then slot.",
            "glitched_and_rekt": "scored as that chance the action deals 0. A real mis-act can still be a hit, so Glitched Mind is a high estimate.",
            "firewall": "ranked on a projectile hit. A contact hit makes Firewall worth 0.",
            "anchored": "ranked as denying a spread. On a single-target move it is worth 0.",
            "cascade": "per-stack share of the 25% MaxHP chip. One stack alone deals 0.",
            "defueled": "0 when nothing harmful is up.",
            "seal_and_lock": "0 when the foe only uses the standard attack.",
        },
    }
    OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"species {len(species)} median base {bases}")
    print(f"bodies {bodies}")
    print(f"melee 2AP n={len(melee)} power={melee_power} ranged n={len(ranged)} power={ranged_power} spread n={len(spreads)} power={spread_power}")
    print(f"hits {hit_values}")
    print(f"matrix {len(matrix)} defs {len(defs)} csv {len(csv_rows)}")
    print("--- late ranking ---")
    for r in ranked:
        print(f"{r['tier']:1} {r['v2']:8.2f} {r['ratio']:6.3f} {r['name']:24} {r['mode']:9} d={r['duration']}")
    print("--- signature deltas ---")
    for d in deltas:
        print(f"{d['name']:24} leg {d['legacy']:8.2f} sig {d['signature']:8.2f} d {d['delta']:8.2f}")
    print("--- prime ---")
    for k, v in prime.items():
        print(k, v)
    print("--- anchor", anchor_scores)
    print("--- cascade", cascade)
    print("--- offline", offline)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
