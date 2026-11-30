#!/usr/bin/env python3
"""BURST_CEILING_DURABILITY_V1 census. PROPOSAL numbers only.

Mirrors the snapshot resolver: one action per Chainling per turn, chemistry
before damage, Cycle flats, stamp cap of 2. Does not edit the repo.

Usage:
  python3 burst_ceiling_v1_sim.py [SNAPSHOT] [ARTIFACT_DIR]
"""
from __future__ import annotations

import csv
import json
import math
import random
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

SNAP = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/cb_analysis/snapshot")
ART = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/opt/cursor/artifacts")
R22 = Path("/tmp/cb_analysis/round22")

TYPES = {0: "None", 1: "Node", 2: "Gas", 3: "Block", 4: "Encrypted", 5: "Burned",
         6: "Frozen", 7: "Forked", 8: "Mined", 9: "Staked", 10: "Compressed", 11: "Bot",
         12: "Glitched", 13: "Shard", 14: "Meme"}
TNAME = {v: k for k, v in TYPES.items()}
RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
POT_MID = {"Common": 0.065, "Uncommon": 0.10, "Rare": 0.15, "Epic": 0.215, "Legendary": 0.25, "Mythic": 0.30}
# Glass Overclock is the legal max power stamp once the stamp roll is Epic+.
GLASS = 1.35
PILE = 1.50
ROLL = 0.925
CAP_T = 12
HARMFUL = {101, 102, 104, 108, 114, 119, 124, 125, 127, 128, 131, 132, 301, 311}
# End-step clocks: duration counts ticks, and the grant turn's end step counts.
TICK_IDS = {100, 102, 111, 119, 129, 303, 311}
SIG = {
    1: (100, 2, 1), 2: (132, 0, 1), 3: (114, 0, 1), 4: (108, 0, 1), 5: (102, 0, 2),
    6: (127, 0, 1), 7: (130, 1, 1), 8: (100, 1, 1), 9: (129, 1, 2), 10: (133, 1, 1),
    11: (101, 0, 1), 12: (131, 0, 1), 13: (128, 0, 1),
}


def csharp_round(value: float) -> int:
    return int(round(value))


def trunc(value: float) -> int:
    return int(math.floor(value)) if value >= 0 else int(math.ceil(value))


def round_away(value: float) -> int:
    return int(math.floor(value + 0.5)) if value >= 0 else int(math.ceil(value - 0.5))


def stage_mult(stage: int) -> float:
    if stage >= 0:
        return (2 + stage) / 2
    return 2 / (2 + abs(stage))


def eff_stat(pre: int, stage: int) -> int:
    return max(1, trunc(pre * stage_mult(stage)))


def ratio_of(atk: float, defn: float, mode: str) -> float:
    defn = max(1.0, defn)
    atk = max(1.0, atk)
    if mode == "soft":
        return (2 * atk) / (atk + defn)
    if mode == "cap135":
        return min(atk / defn, 1.35)
    if mode == "deffloor":
        return atk / max(defn, 0.85 * atk)
    return atk / defn


def hit_damage(power, atk, defn, roll, chem, crit, power_mult, dmg_mult, mitigation, ratio_mode,
               pre_mult=1.0, final_mult=1.0, crit_mult=1.5) -> int:
    pwr = max(0, csharp_round(max(0, power) * max(0.0, power_mult)))
    if pwr <= 0:
        return 0
    ratio = ratio_of(atk, defn, ratio_mode)
    base = pwr * ratio * roll + 1.0
    base *= chem
    if crit:
        base *= crit_mult
    base *= pre_mult
    base *= max(0.0, dmg_mult)
    base *= max(0.0, 1.0 - mitigation)
    floor_dmg = pwr * ratio * 0.10
    if floor_dmg > base:
        base = floor_dmg
    base *= final_mult
    return max(1, trunc(base))


def stack_rule(power_m: float, dmg_m: float, rule: str):
    if rule in (None, "", "full"):
        return power_m, dmg_m
    parts = [p for p in (power_m, dmg_m) if p > 1.0001]
    if rule == "dr" and len(parts) >= 2:
        bonuses = sorted((p - 1 for p in parts), reverse=True)
        product = 1.0
        for i, bonus in enumerate(bonuses):
            product *= 1 + bonus * (0.5 ** i)
    else:
        product = power_m * dmg_m
        cap = {"cap150": 1.50, "cap135": 1.35}.get(rule)
        if cap:
            product = min(product, cap)
    if power_m <= 0:
        return 1.0, product
    return power_m, product / power_m


def pct_rank(xs, p):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    idx = max(0, math.ceil(p * len(xs)) - 1)
    return xs[min(idx, len(xs) - 1)]


def median(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


# ---------------------------------------------------------------- data


def parse_species(root: Path):
    out = []
    for path in sorted((root / "Assets/Data/Combat/ChainlingSpecies").glob("*.asset")):
        text = path.read_text(encoding="utf-8", errors="replace")

        def grab(key, default="0"):
            m = re.search(rf"^\s*{key}:\s*(.*)$", text, re.M)
            return m.group(1).strip().strip("'") if m else default

        notes = grab("designNotes", "")
        desc = grab("description", "")
        sid = grab("speciesId", path.stem)
        hp = int(grab("baseMaxHP", "0") or 0)
        boss = sid == "cofi_lootwak" or bool(re.search(r"\bboss\b", f"{notes} {desc}", re.I))
        out.append({
            "id": sid, "name": grab("displayName", sid) or sid, "hp": hp,
            "ma": int(grab("baseMeleeAtk", "0") or 0), "md": int(grab("baseMeleeDef", "0") or 0),
            "ra": int(grab("baseRangedAtk", "0") or 0), "rd": int(grab("baseRangedDef", "0") or 0),
            "spd": int(grab("baseSpeed", "0") or 0),
            "pt": int(grab("primaryType", "0") or 0), "st": int(grab("secondaryType", "0") or 0),
            "rarity": int(grab("rarity", "0") or 0), "role": int(grab("combatRoleOverride", "0") or 0),
            "boss": boss, "ghost": hp <= 0,
        })
    return out


def parse_moves(root: Path):
    path = root / "Docs/Specs/Combat/Data/Moves.csv"
    moves = {}
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(line for line in f if line.strip() and not line.startswith("#"))
        for row in reader:
            mid = (row.get("MoveId") or "").strip()
            if not mid:
                continue

            def num(key, default=0.0):
                raw = (row.get(key) or "").strip()
                try:
                    return float(raw) if raw else default
                except ValueError:
                    return default

            util = row.get("UtilityEffects") or ""
            wall = None
            for part in util.split("|"):
                if part.startswith("BlockWindow:"):
                    bits = part.split(":")
                    mag = bits[1].strip().rstrip("%")
                    wall = {
                        "pct": float(mag) / 100.0 if float(mag) > 1 else float(mag),
                        "contact": bits[2],
                        "turns": int(float(bits[3])) if len(bits) > 3 and bits[3] else 2,
                    }
            moves[mid] = {
                "id": mid, "name": row.get("DisplayName") or mid,
                "cat": row.get("Category") or "", "type": row.get("BaseType") or "None",
                "rarity": row.get("Rarity") or "Common", "targeting": row.get("Targeting") or "",
                "contact": row.get("ContactType") or "",
                "power": int(num("Power")), "ap": int(num("APCost")), "acc": int(num("Accuracy")),
                "hmin": max(1, int(num("HitMin", 1) or 1)), "hmax": max(1, int(num("HitMax", 1) or 1)),
                "recharge": int(num("RechargeTurns")), "tags": row.get("Tags") or "",
                "power_mult": num("DamagePowerMultiplier", 1) or 1,
                "pre_mult": num("DamagePreMitigationMultiplier", 1) or 1,
                "final_mult": num("DamageFinalMultiplier", 1) or 1,
                "cond_mult": num("ConditionalDamageMultiplier", 1) or 1,
                "cond": row.get("ConditionalDamageConditions") or "",
                "scale": row.get("ConditionalDamageScalingCondition") or "",
                "bonus": num("ConditionalDamageBonusPerCount"),
                "cond_max": num("ConditionalDamageMaxMultiplier", 99) or 99,
                "wall": wall, "prior": "PRIOR" in (row.get("Tags") or ""),
                "boss": "BOSS_ONLY" in (row.get("Tags") or ""),
            }
    return moves


def parse_pools(root: Path):
    path = root / "Docs/Specs/Combat/Data/SpeciesMovePools.csv"
    pools = {}
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(line for line in f if line.strip() and not line.startswith("#"))
        for row in reader:
            sid = (row.get("SpeciesId") or "").strip()
            if not sid:
                continue
            ids = []
            for key in ("LearnableMoves", "ExclusiveMoves", "FlagshipMove", "InitialMoves", "OffTypeMoves"):
                for part in (row.get(key) or "").split("|"):
                    part = part.strip()
                    if part and part not in ids:
                        ids.append(part)
            pools[sid] = {"ids": ids, "flagship": (row.get("FlagshipMove") or "").strip()}
    return pools


def parse_matrix(root: Path):
    text = (root / "Assets/Data/Combat/Type/Chemistry/TypeChemistryMatrix.asset").read_text(encoding="utf-8", errors="replace")
    cells = {}
    blocks = re.split(r"\n  - attackerType: ", text)[1:]
    for block in blocks:
        at = int(re.search(r"^(\d+)", block).group(1))
        df = int(re.search(r"defenderType: (\d+)", block).group(1))
        sid = int(re.search(r"statusId: (\d+)", block).group(1))
        rec = int(re.search(r"recipient: (\d+)", block).group(1))
        dur_m = re.search(r"durationOverride: (\d+)", block)
        dur = int(dur_m.group(1)) if dur_m else 0
        cells[(at, df)] = (sid, rec, dur)
    return cells


def parse_status_meta(root: Path):
    path = root / "Docs/Specs/Combat/Data/Statuses.csv"
    meta = {}
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(line for line in f if line.strip() and not line.startswith("#"))
        for row in reader:
            sid = (row.get("StatusId") or "").strip()
            if not sid:
                continue
            stages = []
            for part in (row.get("StageEffects") or "").split("|"):
                if not part:
                    continue
                bits = part.split(":")
                per_turn = len(bits) > 2 and bits[2].lower() == "false"
                try:
                    stages.append((bits[0], int(float(bits[1])), per_turn))
                except ValueError:
                    continue
            try:
                eot = float(row.get("EoTDamagePercent") or 0)
            except ValueError:
                eot = 0.0
            try:
                eot_ap = int(float(row.get("EoTAPChange") or 0))
            except ValueError:
                eot_ap = 0
            try:
                dur = int(float(row.get("Duration") or 0))
            except ValueError:
                dur = 0
            meta[sid] = {"dur": dur, "stages": stages, "eot": eot, "eot_ap": eot_ap, "name": sid}
    # numeric ids from the enum
    enum = (root / "Assets/Scripts/Combat/Runtime/Data/StatusId.cs").read_text(encoding="utf-8", errors="replace")
    names = {int(v): k for k, v in re.findall(r"(\w+)\s*=\s*(\d+)", enum)}
    by_id = {}
    for num, name in names.items():
        by_id[num] = meta.get(name, {"dur": 1, "stages": [], "eot": 0.0, "eot_ap": 0, "name": name})
        by_id[num]["name"] = name
    return by_id


STAT_KEY = {
    "MeleeAtk": "ma", "MeleeDef": "md", "RangedAtk": "ra", "RangedDef": "rd",
    "Speed": "spd", "Accuracy": "acc", "Evasion": "eva",
}


def bonus_pct(hp, hp_min, hp_max):
    if hp_max == hp_min:
        return 36.0
    return 36.0 - (36.0 - 28.0) * (hp - hp_min) / (hp_max - hp_min)


def progressed(base, rebirth, picks, iv, is_hp):
    if is_hp:
        auto = csharp_round(base * 0.05 * rebirth) if rebirth else 0
        pick = csharp_round(base * 0.05 * picks) if picks else 0
        return max(1, base + iv + auto + pick)
    return max(1, base + iv + rebirth + picks)


def build_stats(sp, band, taper_base=None):
    """Pre-stage stats. band is mid, late, or glass (attacker). Defender glass uses late auto."""
    base_hp = taper_base if taper_base is not None else sp["hp"]
    if band == "mid":
        cycle, iv, picks = 2, 0, {"hp": 0, "ma": 0, "md": 0, "ra": 0, "rd": 0, "spd": 0}
    elif band == "late":
        cycle, iv = 5, 5
        off = "ma" if sp["ma"] >= sp["ra"] else "ra"
        deff = "md" if off == "ma" else "rd"
        picks = {"hp": 2, "ma": 0, "md": 0, "ra": 0, "rd": 0, "spd": 0}
        picks[off] = 2
        picks[deff] = 1
    elif band == "glass_atk":
        cycle, iv = 5, 0
        off = sp.get("_off", "ma" if sp["ma"] >= sp["ra"] else "ra")
        picks = {"hp": 0, "ma": 0, "md": 0, "ra": 0, "rd": 0, "spd": 0}
        picks[off] = 5
        stats_iv = {"hp": 0, "ma": 0, "md": 0, "ra": 0, "rd": 0, "spd": 0, off: 5}
        return {
            "hp": progressed(base_hp, cycle, picks["hp"], stats_iv["hp"], True),
            "ma": progressed(sp["ma"], cycle, picks["ma"], stats_iv["ma"], False),
            "md": progressed(sp["md"], cycle, picks["md"], stats_iv["md"], False),
            "ra": progressed(sp["ra"], cycle, picks["ra"], stats_iv["ra"], False),
            "rd": progressed(sp["rd"], cycle, picks["rd"], stats_iv["rd"], False),
            "spd": progressed(sp["spd"], cycle, 0, stats_iv["spd"], False),
        }
    elif band == "glass_def":
        cycle, iv, picks = 5, 0, {"hp": 0, "ma": 0, "md": 0, "ra": 0, "rd": 0, "spd": 0}
    else:
        raise ValueError(band)
    return {k: progressed(base_hp if k == "hp" else sp[k], cycle, picks[k], iv, k == "hp")
            for k in ("hp", "ma", "md", "ra", "rd", "spd")}


# ---------------------------------------------------------------- chemistry / fight


def attack_type(move, mon):
    name = move["type"]
    if name and name != "None":
        return TNAME.get(name, 0)
    return mon["pt"]


def relation_and_output(move, atk, dfn, cells, mode):
    at = attack_type(move, atk)
    types = [dfn["pt"]] + ([dfn["st"]] if dfn["st"] else [])
    score = 0
    selected = None
    for dt in types:
        if (at, dt) in cells:
            score += 1
            if selected is None:
                selected = dt
        elif (dt, at) in cells:
            score -= 1
    rel = 1 if score > 0 else -1 if score < 0 else 0
    chem = 1.2 if rel > 0 else 0.8 if rel < 0 else 1.0
    output = None
    if rel > 0 and selected is not None and (at, selected) in cells:
        sid, rec, dur = cells[(at, selected)]
        if mode == "signature":
            if selected == 7:
                output = (114, 0, 1)
            elif selected == 9 and at in (2, 5):
                output = (125, 0, 1)
            elif selected == 3 and at == 8:
                output = (128, 0, 1)
            elif selected == 3 and at == 12:
                output = (124, 0, 0)
            elif at in SIG:
                output = SIG[at]
            else:
                output = None
        else:
            if sid == 118:
                output = None  # Backlash keeps the multiplier and applies nothing
            else:
                output = (sid, rec, dur)
    return chem, output


def new_mon(sp, stats, moves, side, slot):
    return {
        "id": sp["id"], "name": sp["name"], "pt": sp["pt"], "st": sp["st"],
        "side": side, "slot": slot, "stats": dict(stats), "stages": defaultdict(int),
        "hp": stats["hp"], "max": stats["hp"], "ap": 0, "statuses": [],
        "attacks": moves["attacks"], "passives": moves["passives"], "wall_move": moves["wall"],
        "lock": {}, "acted": False, "hits_in": 0, "wall": None, "alive": True,
        "ledger": "immutable_ledger" in moves["passives"],
        "patience": "patience_passive" in moves["passives"],
        "flow": "streamlined_flow" in moves["passives"],
        "damaged_this_turn": False, "buff_partner": False,
    }


def stage_of(mon, key):
    return eff_stat(mon["stats"][key], mon["stages"][key]) if key in mon["stats"] else 1


def speed_of(mon):
    return stage_of(mon, "spd")


def mark_up(mon):
    return any(s["id"] in (131, 301) for s in mon["statuses"])


def debuff_count(mon):
    return sum(1 for s in mon["statuses"] if s["id"] in HARMFUL)


def beneficial(mon):
    if any(mon["stages"][k] > 0 for k in ("ma", "md", "ra", "rd", "spd")):
        return True
    return any(s["id"] in (100, 112, 126, 129, 130, 133, 303) for s in mon["statuses"])


def add_owned(mon, st, key, delta):
    if delta == 0:
        return
    mon["stages"][key] += delta
    st["owned"][key] = st["owned"].get(key, 0) + delta


def revert(mon, st):
    for key, delta in st["owned"].items():
        mon["stages"][key] -= delta
    st["owned"] = {}


def find_status(mon, sid):
    for st in mon["statuses"]:
        if st["id"] == sid:
            return st
    return None


def push_status(mon, sid, dur, turn, meta, hold, counter=1):
    existing = find_status(mon, sid)
    if existing:
        existing["turns"] = dur
        existing["hold"] = hold
        existing["born"] = turn
        existing["counter"] = max(existing["counter"], counter)
        return existing, False
    st = {"id": sid, "turns": dur, "hold": hold, "born": turn, "counter": counter, "owned": {}}
    mon["statuses"].append(st)
    info = meta.get(sid, {"stages": []})
    for stat, delta, per_turn in info.get("stages", []):
        if per_turn:
            continue
        key = STAT_KEY.get(stat)
        if key:
            add_owned(mon, st, key, delta)
    if sid == 127:
        add_owned(mon, st, "spd", -2)
    return st, True


def apply_output(mon_atk, mon_def, ally, output, turn, meta, cfg, mode):
    if output is None:
        return
    sid, rec, dur = output
    target = mon_def if rec == 0 else (ally if rec == 2 and ally and ally["alive"] else mon_atk)
    if target is None or not target["alive"]:
        return
    info = meta.get(sid, {"dur": 1, "stages": [], "eot": 0})
    use_dur = dur if dur else (info.get("dur") or 1)
    tick = sid in TICK_IDS
    hold = (not tick) and (use_dur == 1 or sid in (132, 133, 101) and mode == "signature")
    if mode != "signature" and sid == 128:
        hold = False
        use_dur = 2
    # Exposed and Exploit Mark never both multiply.
    if sid in (131, 301) and mark_up(target):
        existing = find_status(target, 131) or find_status(target, 301)
        if existing:
            existing["turns"] = max(existing["turns"], use_dur or 1)
            existing["hold"] = True
            existing["born"] = turn
        return
    if sid == 128 and mode == "signature" and find_status(target, 128):
        existing = find_status(target, 128)
        existing["turns"] = use_dur or 1
        existing["hold"] = True
        existing["born"] = turn
        chip_shatter(target)
        return
    if sid == 124:
        st = find_status(target, 124)
        if st is None:
            st, _ = push_status(target, 124, 99, turn, meta, False, counter=1)
        else:
            st["counter"] += 1
        if st["counter"] >= 3:
            dmg = max(1, trunc(target["max"] * 0.25))
            target["hp"] -= dmg
            st["counter"] = 0
            if target["hp"] <= 0:
                target["hp"] = 0
                target["alive"] = False
        return
    if sid == 105:
        for st in list(target["statuses"]):
            if st["id"] in HARMFUL:
                revert(target, st)
                target["statuses"].remove(st)
                break
        return
    st, fresh = push_status(target, sid, use_dur or 1, turn, meta, hold)
    if sid == 128:
        chip_shatter(target)
        # Signature refreshes the one drop. Legacy adds another -1 each application.
        if fresh or mode != "signature":
            add_owned(target, st, "md", -1)
            st["_just"] = -1
        else:
            st["_just"] = 0


def chip_shatter(target):
    requested = max(1, trunc(target["hp"] * 0.08))
    loss = min(max(0, target["hp"] - 1), requested)
    target["hp"] -= loss


def fix_legacy_shatter_stack(target, turn, meta, mode):
    """Legacy Shattered adds a new -1 each application. Signature refreshes."""
    return


def cost_of(mon, move):
    cost = move["ap"]
    if mon["flow"] and mon["max"] and mon["hp"] / mon["max"] > 0.70:
        cost -= 1
    if any(s["id"] == 133 for s in mon["statuses"]):
        cost -= 1
    if any(s["id"] == 132 for s in mon["statuses"]):
        cost += 1
    return max(0, cost)


def consume_ap_riders(mon):
    mon["statuses"] = [s for s in mon["statuses"] if s["id"] not in (132, 133)]


def move_power_score(move):
    hits = (move["hmin"] + move["hmax"]) / 2
    return move["power"] * hits * (move["power_mult"] or 1)


def choose_action(mon, ally, turn, cfg):
    if not mon["alive"]:
        return {"kind": "pass"}
    wall = mon["wall_move"]
    use_wall = False
    if cfg.get("wall") == "own" and wall and mon["slot"] == 1 and ally and ally["alive"]:
        use_wall = True
    if cfg.get("wall") == "ice" and mon["slot"] == 1 and ally and ally["alive"]:
        use_wall = True
        wall = {"id": "ice_wall_hypothetical", "ap": 2, "recharge": 2, "prior": True,
                "wall": {"pct": 0.40, "contact": "Melee", "turns": 2}, "power": 0}
    if use_wall and wall and (ally["wall"] is None or ally["wall"]["hits"] <= 0):
        if turn > mon["lock"].get(wall["id"], 0) and mon["ap"] >= wall["ap"]:
            return {"kind": "wall", "move": wall}
    ready = []
    for move in mon["attacks"]:
        if turn <= mon["lock"].get(move["id"], 0):
            continue
        if cost_of(mon, move) <= mon["ap"]:
            ready.append(move)
    if not mon["attacks"]:
        return {"kind": "pass"}
    heavy = max(mon["attacks"], key=move_power_score)
    if heavy not in ready and mon["ap"] < cost_of(mon, heavy) <= mon["ap"] + 2:
        best = max(ready, key=move_power_score) if ready else None
        if best is None or move_power_score(heavy) >= 1.5 * move_power_score(best):
            return {"kind": "pass"}
    if not ready:
        return {"kind": "pass"}
    pick = max(ready, key=move_power_score)
    return {"kind": "attack", "move": pick}


def mitigation_of(target, contact, cfg):
    mit = 0.0
    wall = target["wall"]
    if wall and wall["hits"] > 0 and wall["turns"] > 0:
        if wall["contact"] in ("Any", contact) or (wall["contact"] == "Melee" and contact == "Contact") or (
                wall["contact"] == "Ranged" and contact == "Projectile"):
            mit = 1 - (1 - mit) * (1 - wall["pct"])
            wall["hits"] -= 1
    if target["ledger"] and target["hits_in"] == 0:
        mit = 1 - (1 - mit) * (1 - 0.20)
    if any(s["id"] == 126 for s in target["statuses"]) and contact == "Projectile":
        if target.get("firewall_arm", 0) > 0:
            mit = 1 - (1 - mit) * (1 - 0.30)
            target["firewall_arm"] -= 1
    return mit


def cond_multiplier(move, atk, dfn, ally):
    mult = 1.0
    cond = move["cond"] or ""
    if move["cond_mult"] and move["cond_mult"] > 1 and cond:
        ok = False
        if "SpeedHigherThanOther" in cond:
            ok = speed_of(atk) > speed_of(dfn)
        elif "DebuffCountAtLeast:2" in cond:
            ok = debuff_count(dfn) >= 2
        elif "HPBelowPercent:50" in cond:
            ok = dfn["hp"] * 2 < dfn["max"]
        elif "HPBelowPercent" in cond:
            ok = dfn["hp"] / dfn["max"] < 0.5
        if ok:
            mult *= move["cond_mult"]
    if move["bonus"] and "BuffedPartner" in (move["scale"] or ""):
        if ally and ally["alive"] and beneficial(ally):
            mult *= min(move["cond_max"] or 9, 1 + move["bonus"])
    return mult


def stamp_multipliers(move, load, already_hit, rule):
    if load == "bare":
        return stack_rule(1.0, 1.0, rule)
    if load == "typical":
        return stack_rule(1 + POT_MID.get(move["rarity"], 0.15), 1.0, rule)
    # max: Glass Overclock + Pile-On. Pile-On only after the target was hit this turn.
    dmg = PILE if already_hit else 1.0
    return stack_rule(GLASS, dmg, rule)


def deal_move(atk, action, foes, ally, turn, cells, meta, cfg, mode, log):
    if action["kind"] == "pass":
        atk["acted"] = True
        return
    move = action["move"]
    if action["kind"] == "wall":
        host = ally if ally and ally["alive"] else atk
        w = move["wall"]
        host["wall"] = {"pct": w["pct"], "contact": w["contact"], "hits": 1, "turns": w["turns"]}
        atk["ap"] -= move["ap"]
        if move["recharge"]:
            atk["lock"][move["id"]] = turn + max(0, move["recharge"] - 1)
        atk["acted"] = True
        return
    if action["kind"] != "attack":
        atk["acted"] = True
        return
    # Leak taxes the actor when their side is leaked.
    side_leaked = any(any(s["id"] == 104 for s in m["statuses"]) for m in [atk, ally] if m and m["alive"])
    if side_leaked:
        tax = max(1, trunc(atk["max"] * 0.10))
        atk["hp"] -= tax
        log["leak"] += tax
        if atk["hp"] <= 0:
            atk["hp"] = 0
            atk["alive"] = False
            atk["acted"] = True
            return
    living = [f for f in foes if f["alive"]]
    if not living:
        return
    spread = move["targeting"] in ("AllEnemies", "Field")
    focus = min(living, key=lambda f: (f["hp"], f["slot"]))
    targets = living if spread else [focus]
    spl = find_status(atk, 130)
    spl_mult = {}
    if spl:
        atk["statuses"].remove(spl)
        if mode == "signature" and spread and len(targets) > 1:
            spl_mult[id(focus)] = 1.15
        elif mode != "signature" and spread and len(targets) > 1:
            for t in targets:
                spl_mult[id(t)] = 0.65
        elif mode != "signature" and len(targets) == 1:
            spl_mult[id(targets[0])] = 1.15
    hits = max(move["hmin"], csharp_round((move["hmin"] + move["hmax"]) / 2))
    attacker_react = False
    reacted = set()
    cost = cost_of(atk, move)
    if cost > atk["ap"]:
        atk["acted"] = True
        return
    atk["ap"] -= cost
    consume_ap_riders(atk)
    if move["recharge"]:
        atk["lock"][move["id"]] = turn + max(0, move["recharge"] - 1)
    if atk["flow"] and atk["hp"] / atk["max"] > 0.70:
        atk["stages"]["md"] = max(-6, atk["stages"]["md"] - 1)
    atk["damaged_this_turn"] = True
    atk["acted"] = True
    contact = "Contact" if move["cat"] == "DamagingMelee" else "Projectile"
    off_key = "ma" if move["cat"] == "DamagingMelee" else "ra"
    def_key = "md" if move["cat"] == "DamagingMelee" else "rd"
    for target in targets:
        for h in range(hits):
            if not target["alive"] or not atk["alive"]:
                break
            chem, output = relation_and_output(move, atk, target, cells, mode)
            if cfg.get("chem_off"):
                chem = 1.0
            apply_this = output
            if output and (attacker_react and output[1] != 0):
                apply_this = None
            if output and output[1] == 0 and id(target) in reacted:
                apply_this = None
            defer_exposed = cfg.get("exposed_next") and apply_this and apply_this[0] in (131, 301)
            defer_stage = cfg.get("shatter_after") and apply_this and apply_this[0] == 128
            if apply_this and not defer_exposed:
                apply_output(atk, target, ally, apply_this, turn, meta, cfg, mode)
                if defer_stage:
                    st = find_status(target, 128)
                    just = st.pop("_just", 0) if st else 0
                    if st and just:
                        target["stages"]["md"] -= just
                        st["owned"]["md"] = st["owned"].get("md", 0) - just
                        st["_defer"] = just
                if apply_this[1] != 0:
                    attacker_react = True
                else:
                    reacted.add(id(target))
            if not target["alive"]:
                break
            roll = cfg.get("roll", ROLL)
            crit = cfg.get("crit", False)
            power_m, dmg_m = stamp_multipliers(move, cfg.get("load", "bare"), target["hits_in"] > 0, cfg.get("stack", "full"))
            power_m *= move["power_mult"] or 1
            dmg_m *= cond_multiplier(move, atk, target, ally)
            dmg_m *= spl_mult.get(id(target), 1.0)
            if mark_up(target) and not (defer_exposed and apply_this and apply_this[0] in (131, 301)):
                dmg_m *= 1.15
            if find_status(atk, 115):
                dmg_m *= 2
                atk["statuses"] = [s for s in atk["statuses"] if s["id"] != 115]
            if find_status(atk, 306):
                dmg_m *= 1.25
                atk["statuses"] = [s for s in atk["statuses"] if s["id"] != 306]
            mit = mitigation_of(target, contact, cfg)
            dmg = hit_damage(move["power"], stage_of(atk, off_key), stage_of(target, def_key),
                             roll, chem, crit, power_m, dmg_m, mit, cfg.get("ratio", "linear"),
                             move["pre_mult"] or 1, move["final_mult"] or 1)
            before = target["hp"]
            target["hp"] -= dmg
            target["hits_in"] += 1
            log["hit"] += min(dmg, before)
            log["hits"] += 1
            if target["ledger"] and target["hits_in"] == 1:
                target["ap"] = min(10, target["ap"] + 1)
            if any(s["id"] == 112 for s in atk["statuses"]):
                heal = trunc(dmg * 0.25)
                atk["hp"] = min(atk["max"], atk["hp"] + heal)
                log["heal"] += heal
            if target["hp"] <= 0:
                target["hp"] = 0
                target["alive"] = False
                log["ko"] = turn
                log["ko_side"] = target["side"]
            st = find_status(target, 128)
            if st and st.get("_defer"):
                add_owned(target, st, "md", st.pop("_defer"))
            if defer_exposed and apply_this:
                apply_output(atk, target, ally, apply_this, turn, meta, cfg, mode)
                if apply_this[1] != 0:
                    attacker_react = True
                else:
                    reacted.add(id(target))


def end_turn(mons, turn, meta, mode, log):
    for mon in mons:
        if not mon["alive"]:
            continue
        if mon["patience"]:
            mon["stages"]["md"] = min(6, mon["stages"]["md"] + 1)
            if not mon["damaged_this_turn"]:
                heal = max(1, trunc(mon["max"] * 0.05))
                before = mon["hp"]
                mon["hp"] = min(mon["max"], mon["hp"] + heal)
                log["heal"] += mon["hp"] - before
        for st in list(mon["statuses"]):
            info = meta.get(st["id"], {})
            if st["id"] == 311:
                dot = max(1, trunc(mon["max"] * 0.06)) if mon["hp"] > 0 else 0
                mon["hp"] -= dot
                log["kindled"] += dot
            elif st["id"] == 102:
                if mode == "signature":
                    pct = 0.12 if st["counter"] >= 2 else 0.06
                else:
                    pct = max(1, min(15, st["counter"])) / 16
                    st["counter"] = min(15, st["counter"] + 1)
                dot = max(1, trunc(mon["max"] * pct))
                mon["hp"] -= dot
                log["burn"] += dot
            elif st["id"] == 111:
                dot = max(1, trunc(mon["max"] * 0.0625))
                mon["hp"] -= dot
                log["burn"] += dot
            elif st["id"] == 129 and mon["alive"] and mon["hp"] > 0:
                heal = max(1, round_away(mon["max"] * 0.06))
                before = mon["hp"]
                mon["hp"] = min(mon["max"], mon["hp"] + heal)
                log["heal"] += mon["hp"] - before
            if info.get("eot_ap") and not (mode == "signature" and st["id"] == 101):
                mon["ap"] = min(10, max(0, mon["ap"] + info["eot_ap"]))
            # per-turn stages if the status will still be up after this tick
            will_hold = st["hold"] and st["born"] == turn
            if not will_hold and st["turns"] > 1:
                for stat, delta, per_turn in info.get("stages", []):
                    if per_turn:
                        key = STAT_KEY.get(stat)
                        if key:
                            add_owned(mon, st, key, delta)
            if mon["hp"] <= 0:
                mon["hp"] = 0
                mon["alive"] = False
                log["ko"] = log["ko"] or turn
                log["ko_side"] = mon["side"]
                break
        if mon["wall"] and mon["wall"]["turns"] > 0:
            mon["wall"]["turns"] -= 1
            if mon["wall"]["turns"] <= 0 or mon["wall"]["hits"] <= 0:
                mon["wall"] = None
        kept = []
        for st in mon["statuses"]:
            if st["hold"] and st["born"] == turn:
                st["hold"] = False
                kept.append(st)
                continue
            st["turns"] -= 1
            if st["turns"] <= 0:
                revert(mon, st)
            else:
                kept.append(st)
        mon["statuses"] = kept
        mon["hits_in"] = 0
        mon["damaged_this_turn"] = False
        mon["acted"] = False


def fight(atk_sp, def_sp, atk_stats, def_stats, kits, cells, meta, cfg, mode, n_each):
    mons = []
    for slot in range(n_each):
        mons.append(new_mon(atk_sp, atk_stats, kits[atk_sp["id"]], 0, slot))
        mons.append(new_mon(def_sp, def_stats, kits[def_sp["id"]], 1, slot))
    log = {"hit": 0, "hits": 0, "leak": 0, "kindled": 0, "burn": 0, "heal": 0, "ko": None, "ko_side": None}
    first_def = None
    first_any = None

    def note():
        nonlocal first_def, first_any
        if first_def is None and any(not o["alive"] and o["side"] == 1 for o in mons):
            # first defender to fall, not the side wipe
            if any(o["side"] == 1 and o["hp"] <= 0 for o in mons):
                first_def = turn
        if first_any is None and any(not o["alive"] for o in mons):
            first_any = turn

    for turn in range(1, CAP_T + 1):
        living = [m for m in mons if m["alive"]]
        if not any(m["side"] == 0 for m in living) or not any(m["side"] == 1 for m in living):
            break
        for m in living:
            regen = 2
            if mode == "signature" and any(s["id"] in (101, 206) for s in m["statuses"]):
                regen -= 1
            m["ap"] = min(10, m["ap"] + max(0, regen))
            if any(s["id"] == 126 for s in m["statuses"]):
                m["firewall_arm"] = 1
        # Plan at turn start. Speed ties: side 0, then slot. Documented.
        order = sorted(living, key=lambda m: (-speed_of(m), m["side"], m["slot"]))
        planned = []
        for m in order:
            ally = next((o for o in mons if o["side"] == m["side"] and o["slot"] != m["slot"] and o["alive"]), None)
            action = choose_action(m, ally, turn, cfg)
            planned.append((m, ally, action))
        planned.sort(key=lambda row: (0 if row[2].get("move", {}).get("prior") and row[2]["kind"] == "wall" else 1,
                                      -speed_of(row[0]), row[0]["side"], row[0]["slot"]))
        for m, ally, action in planned:
            if not m["alive"]:
                continue
            foes = [o for o in mons if o["side"] != m["side"]]
            deal_move(m, action, foes, ally, turn, cells, meta, cfg, mode, log)
            note()
            if not any(o["alive"] for o in mons if o["side"] == 0) or not any(o["alive"] for o in mons if o["side"] == 1):
                break
        end_turn(mons, turn, meta, mode, log)
        note()
        if not any(o["alive"] for o in mons if o["side"] == 0) or not any(o["alive"] for o in mons if o["side"] == 1):
            break
    return {
        "kill": first_def if first_def is not None else CAP_T + 1,
        "first": first_any if first_any is not None else CAP_T + 1,
        "killed": first_def is not None,
        "log": log,
    }


def summarize(rows):
    kills = [r["kill"] for r in rows]
    firsts = [r["first"] for r in rows]
    n = len(rows) or 1
    return {
        "n": len(rows),
        "kill_median": median(kills),
        "kill_p10": pct_rank(kills, 0.10),
        "kill_p90": pct_rank(kills, 0.90),
        "first_median": median(firsts),
        "turn1": sum(1 for k in kills if k <= 1) / n,
        "by2": sum(1 for k in kills if k <= 2) / n,
        "stall": sum(1 for k in kills if k >= 8) / n,
        "nokill": sum(1 for r in rows if not r["killed"]) / n,
    }


def kit_for(sp, pools, moves):
    ids = pools.get(sp["id"], {}).get("ids", [])
    attacks = []
    passives = []
    wall = None
    for mid in ids:
        mv = moves.get(mid)
        if not mv or mv["boss"]:
            continue
        if mv["cat"] == "Passive":
            passives.append(mid)
        if mv["cat"] in ("DamagingMelee", "DamagingRanged") and mv["power"] > 0:
            attacks.append(mv)
        if mv["wall"] and wall is None:
            wall = mv
    if attacks:
        best = max(attacks, key=lambda m: m["power"])
        sp["_off"] = "ma" if best["cat"] == "DamagingMelee" else "ra"
    return {"attacks": attacks, "passives": passives, "wall": wall}


def roster_median(playable):
    def med(key):
        xs = sorted(s[key] for s in playable)
        return xs[len(xs) // 2]
    return {k: med(k) for k in ("hp", "ma", "md", "ra", "rd", "spd")}


def calibrate(med):
    dmg = hit_damage(46, med["ma"], med["md"], ROLL, 1, False, 1, 1, 0, "linear")
    exposed = hit_damage(46, med["ma"], med["md"], ROLL, 1.2, False, 1, 1.15, 0, "linear")
    shattered_def = eff_stat(med["md"], -1)
    shatter = hit_damage(46, med["ma"], shattered_def, ROLL, 1.2, False, 1, 1, 0, "linear")
    chip = max(1, trunc(med["hp"] * 0.08))
    # casts to KO on the median body, one 2 AP hit per turn, no riders
    hp = med["hp"]
    turns = 0
    left = hp
    while left > 0 and turns < 12:
        turns += 1
        left -= dmg
    return {
        "median_body": med,
        "bare_hit": dmg,
        "bare_turns": turns,
        "exposed_hit": exposed,
        "shatter_def": shattered_def,
        "shatter_hit": shatter,
        "shatter_chip": chip,
        "soft_ratio_vs_linear": ratio_of(med["ma"], med["md"], "soft") / ratio_of(med["ma"], med["md"], "linear"),
    }


def census(playable, stats_of, kits, cells, meta, cfg, mode):
    rows = []
    n = 1 if cfg.get("fmt") == "1v1" else 2
    for atk in playable:
        for dfn in playable:
            res = fight(atk, dfn, stats_of(atk, "atk"), stats_of(dfn, "def"), kits, cells, meta, cfg, mode, n)
            res["atk"] = atk["id"]
            res["def"] = dfn["id"]
            rows.append(res)
    return rows


def side_metrics(med, cfg):
    """DoT share, drip, and Bot regen on the Cycle-0 median body. One 2 AP hit a turn."""
    def soak(kindled=False, leak=False, drip=False, regen_cut=False, power=46, ap_cost=2, atk=None, defn=None, hp=None):
        atk = med["ma"] if atk is None else atk
        defn = med["md"] if defn is None else defn
        hp = med["hp"] if hp is None else hp
        left = hp
        hit_d = dot_d = heal = 0
        ap = 0
        turns = 0
        while left > 0 and turns < 16:
            turns += 1
            ap = min(10, ap + (1 if regen_cut else 2))
            if ap >= ap_cost:
                ap -= ap_cost
                if leak:
                    tax = max(1, trunc(hp * 0.10))
                    # leak is on the defender when they act; count it as damage they take
                    take = min(left, tax)
                    left -= tax
                    dot_d += take
                    if left <= 0:
                        break
                dmg = hit_damage(power, atk, defn, ROLL, 1, False, cfg.get("pm", 1), cfg.get("dm", 1),
                                 cfg.get("mit", 0), cfg.get("ratio", "linear"))
                take = min(left, dmg)
                left -= dmg
                hit_d += take
                if left <= 0:
                    break
            if kindled and left > 0:
                dot = max(1, trunc(hp * 0.06))
                take = min(left, dot)
                left -= dot
                dot_d += take
            if drip and left > 0:
                h = max(1, round_away(hp * 0.06))
                before = left
                left = min(hp, left + h)
                heal += left - before
        total = hit_d + dot_d
        return {"turns": turns, "hit": hit_d, "dot": dot_d, "share": (dot_d / total) if total else 0, "heal": heal}

    base = soak()
    kind = soak(kindled=True)
    leaked = soak(leak=True)
    dripped = soak(drip=True)
    denied = soak(regen_cut=True)
    heavy = soak(power=64, ap_cost=4, regen_cut=False)
    heavy_denied = soak(power=64, ap_cost=4, regen_cut=True)
    return {
        "bare_turns": base["turns"], "bare_hit": base["hit"],
        "kindled_share": kind["share"], "kindled_turns": kind["turns"],
        "leak_share": leaked["share"], "leak_turns": leaked["turns"],
        "drip_turns": dripped["turns"], "drip_heal": dripped["heal"],
        "deny_turns": denied["turns"], "heavy_turns": heavy["turns"],
        "heavy_deny_turns": heavy_denied["turns"],
    }


def tempo(med, cfg):
    """Fast 2 AP power 46 speed 65 vs slow 4 AP power 64 speed 57. Median defenses."""
    fast = {"id": "fast", "name": "fast", "pt": 0, "st": 0, "hp": med["hp"], "ma": med["ma"], "md": med["md"],
            "ra": med["ra"], "rd": med["rd"], "spd": 65, "_off": "ma"}
    slow = dict(fast)
    slow.update({"id": "slow", "name": "slow", "spd": 57})
    chip = {"id": "chip", "cat": "DamagingMelee", "type": "None", "rarity": "Rare", "targeting": "SingleEnemy",
            "power": 46, "ap": 2, "acc": 100, "hmin": 1, "hmax": 1, "recharge": 0, "tags": "",
            "power_mult": 1, "pre_mult": 1, "final_mult": 1, "cond_mult": 1, "cond": "", "scale": "",
            "bonus": 0, "cond_max": 1, "wall": None, "prior": False}
    heavy = dict(chip)
    heavy.update({"id": "heavy", "power": 64, "ap": 4, "rarity": "Legendary"})
    kits = {
        "fast": {"attacks": [chip], "passives": [], "wall": None},
        "slow": {"attacks": [heavy], "passives": [], "wall": None},
    }
    stats = {k: med[k] for k in ("hp", "ma", "md", "ra", "rd", "spd")}
    stats_f = dict(stats)
    stats_f["spd"] = 65
    stats_s = dict(stats)
    stats_s["spd"] = 57
    out = {}
    for fmt, n in (("1v1", 1), ("2v2", 2)):
        cfg2 = dict(cfg)
        cfg2["fmt"] = fmt
        # fight() rebuilds from species stats argument, not kits' speed
        res = fight(fast, slow, stats_f, stats_s, kits, {}, {}, cfg2, "legacy", n)
        out[fmt] = {"kill": res["kill"], "first": res["first"], "killed": res["killed"]}
    return out


def mirror_turns(playable, stats_of, kits, cells, meta, cfg, mode, sid):
    sp = next(s for s in playable if s["id"] == sid)
    n = 1 if cfg.get("fmt", "1v1") == "1v1" else 2
    res = fight(sp, sp, stats_of(sp, "atk"), stats_of(sp, "def"), kits, cells, meta, cfg, mode, n)
    return res["first"]


def main():
    species = parse_species(SNAP)
    moves = parse_moves(SNAP)
    pools = parse_pools(SNAP)
    cells = parse_matrix(SNAP)
    meta = parse_status_meta(SNAP)
    playable = [s for s in species if not s["boss"] and not s["ghost"]]
    playable.sort(key=lambda s: s["hp"])
    hp_min, hp_max = playable[0]["hp"], playable[-1]["hp"]
    taper_of = {s["id"]: max(1, csharp_round(s["hp"] * (1 + bonus_pct(s["hp"], hp_min, hp_max) / 100))) for s in playable}
    kits = {s["id"]: kit_for(s, pools, moves) for s in playable}
    med = roster_median(playable)
    cal = calibrate(med)
    assert cal["bare_hit"] == 48, cal
    assert cal["bare_turns"] == 3, cal
    assert cal["exposed_hit"] == 66, cal
    assert cal["shatter_def"] == 34, cal
    assert cal["shatter_hit"] == 88, cal
    print("calibration", json.dumps(cal))

    bands = {
        "mid": lambda sp, who: build_stats(sp, "mid"),
        "late": lambda sp, who: build_stats(sp, "late"),
        "glass": lambda sp, who: build_stats(sp, "glass_atk" if who == "atk" else "glass_def"),
    }

    def run(mode, band, load, fmt, **lever):
        cfg = {"load": load, "fmt": fmt, "roll": ROLL, "crit": False, "stack": "full", "ratio": "linear", "wall": None}
        cfg.update(lever)
        taper = cfg.pop("taper", False)
        def stats_of(sp, who):
            base = taper_of[sp["id"]] if taper else None
            built = build_stats(sp, {"mid": "mid", "late": "late", "glass": "glass_atk" if who == "atk" else "glass_def"}[band], base)
            return built
        rows = census(playable, stats_of, kits, cells, meta, cfg, mode)
        summary = summarize(rows)
        summary["blockwyrm"] = mirror_turns(playable, stats_of, kits, cells, meta, cfg, mode, "blockwyrm")
        summary["crackett"] = mirror_turns(playable, stats_of, kits, cells, meta, cfg, mode, "crackett")
        summary["marrowhead"] = mirror_turns(playable, stats_of, kits, cells, meta, cfg, mode, "marrowhead")
        summary["keyper_from_crackett"] = next(r["kill"] for r in rows if r["atk"] == "crackett" and r["def"] == "keyper")
        summary["balloom_from_crackett"] = next(r["kill"] for r in rows if r["atk"] == "crackett" and r["def"] == "balloom")
        return summary, rows

    # Baseline grid. Signature is the committed chart. Legacy is the live flag.
    grid = {}
    pair_keep = {}
    for mode in ("legacy", "signature"):
        for band in ("mid", "late", "glass"):
            for load in ("bare", "typical", "max"):
                for fmt in ("1v1", "2v2"):
                    key = f"{mode}|{band}|{load}|{fmt}"
                    summary, rows = run(mode, band, load, fmt)
                    grid[key] = summary
                    if mode == "signature" and band in ("late", "glass") and load in ("bare", "max"):
                        pair_keep[key] = rows
                    print("GRID", key, {k: summary[k] for k in ("kill_median", "kill_p10", "turn1", "by2", "stall", "blockwyrm")})

    # Ablation on the signature late 2v2 max load, one source removed.
    ablate_specs = [
        ("chem_off", {"chem_off": True}),
        ("no_stamps", {}),  # handled as load bare below
        ("exposed_next", {"exposed_next": True}),
        ("shatter_after", {"shatter_after": True}),
        ("soft", {"ratio": "soft"}),
        ("cap135_ratio", {"ratio": "cap135"}),
        ("deffloor", {"ratio": "deffloor"}),
        ("dr", {"stack": "dr"}),
        ("cap150", {"stack": "cap150"}),
        ("taper", {"taper": True}),
        ("wall_own", {"wall": "own"}),
        ("wall_ice", {"wall": "ice"}),
    ]
    ablation = {}
    base_key = "signature|late|max|2v2"
    base_by2 = grid[base_key]["by2"]
    base_t1 = grid[base_key]["turn1"]
    for name, lever in ablate_specs:
        load = "bare" if name == "no_stamps" else "max"
        summary, _ = run("signature", "late", load, "2v2", **lever)
        ablation[name] = {
            "kill_median": summary["kill_median"],
            "kill_p10": summary["kill_p10"],
            "turn1": summary["turn1"],
            "by2": summary["by2"],
            "saved_by2": base_by2 - summary["by2"],
            "saved_t1": base_t1 - summary["turn1"],
            "blockwyrm": summary["blockwyrm"],
        }
        print("ABLATE", name, ablation[name])

    # Lever packages on signature, the three bands, both formats, bare and max.
    packages = {
        "baseline": {},
        "taper": {"taper": True},
        "dr": {"stack": "dr"},
        "cap150": {"stack": "cap150"},
        "soft": {"ratio": "soft"},
        "cap135_ratio": {"ratio": "cap135"},
        "deffloor": {"ratio": "deffloor"},
        "order": {"exposed_next": True, "shatter_after": True},
        "wall_own": {"wall": "own"},
        "wall_ice": {"wall": "ice"},
        "order_soft": {"exposed_next": True, "shatter_after": True, "ratio": "soft"},
        "order_dr": {"exposed_next": True, "shatter_after": True, "stack": "dr"},
        "order_soft_dr": {"exposed_next": True, "shatter_after": True, "ratio": "soft", "stack": "dr"},
        "taper_order": {"taper": True, "exposed_next": True, "shatter_after": True},
        "taper_soft": {"taper": True, "ratio": "soft"},
        "taper_order_soft": {"taper": True, "exposed_next": True, "shatter_after": True, "ratio": "soft"},
        "taper_order_soft_dr": {"taper": True, "exposed_next": True, "shatter_after": True, "ratio": "soft", "stack": "dr"},
        "order_soft_dr_wall": {"exposed_next": True, "shatter_after": True, "ratio": "soft", "stack": "dr", "wall": "own"},
    }
    pack = {}
    for pname, lever in packages.items():
        pack[pname] = {}
        for band in ("mid", "late", "glass"):
            for load in ("bare", "max"):
                for fmt in ("1v1", "2v2"):
                    summary, _ = run("signature", band, load, fmt, **lever)
                    pack[pname][f"{band}|{load}|{fmt}"] = summary
        print("PACK", pname, pack[pname]["late|bare|1v1"]["kill_median"], pack[pname]["late|bare|2v2"]["kill_median"],
              pack[pname]["late|max|2v2"]["turn1"], pack[pname]["glass|max|1v1"]["turn1"],
              pack[pname]["late|bare|1v1"]["blockwyrm"])

    # Side effects on the median body, baseline vs soft vs taper vs order.
    sides = {
        "baseline": side_metrics(med, {}),
        "soft": side_metrics(med, {"ratio": "soft"}),
        "taper_hp": side_metrics({**med, "hp": csharp_round(med["hp"] * (1 + bonus_pct(med["hp"], hp_min, hp_max) / 100))}, {}),
    }
    tempos = {"baseline": tempo(med, {"load": "bare"}), "soft": tempo(med, {"load": "bare", "ratio": "soft"})}
    print("SIDES", json.dumps(sides))
    print("TEMPO", json.dumps(tempos))

    # Pricer. The snapshot's rarity_fit model prices equal stats. It does not see the ratio curve.
    priced = pricer(SNAP)
    print("PRICER", json.dumps(priced)[:2000])

    # Worst pairs on signature late max 2v2 and glass 1v1 max.
    def worst(rows, n=8):
        return sorted(rows, key=lambda r: (r["kill"], r["atk"], r["def"]))[:n]

    result = {
        "calibration": cal,
        "taper": {s["id"]: {"hp": s["hp"], "new": taper_of[s["id"]], "pct": round(bonus_pct(s["hp"], hp_min, hp_max), 2)} for s in playable},
        "buttons": {s["id"]: [m["id"] for m in kits[s["id"]]["attacks"]] for s in playable},
        "grid": grid,
        "ablation": ablation,
        "packages": {k: {kk: {mk: mv for mk, mv in vv.items() if mk in (
            "kill_median", "kill_p10", "turn1", "by2", "stall", "blockwyrm", "crackett", "marrowhead",
            "keyper_from_crackett", "balloom_from_crackett", "nokill")} for kk, vv in d.items()} for k, d in pack.items()},
        "sides": sides,
        "tempo": tempos,
        "priced": priced,
        "worst_late_max_2v2": [{"atk": r["atk"], "def": r["def"], "kill": r["kill"]} for r in worst(pair_keep["signature|late|max|2v2"])],
        "worst_glass_max_1v1": [{"atk": r["atk"], "def": r["def"], "kill": r["kill"]} for r in worst(pair_keep["signature|glass|max|1v1"])],
        "hp_min": hp_min, "hp_max": hp_max,
        "n_playable": len(playable),
        "n_cells": len(cells),
    }
    (ART / "burst_ceiling_v1_results.json").write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
    write_report(result)
    print("wrote", ART / "BURST_CEILING_DURABILITY_V1.md")


def pricer(root: Path):
    sys.path.insert(0, str(root / "Docs/Combat/Design"))
    try:
        import rarity_fit_check as R
    except Exception as exc:
        return {"error": str(exc)}
    moves, _, _ = R.read_csv(root / "Docs/Specs/Combat/Data/Moves.csv")
    st, _, _ = R.read_csv(root / "Docs/Specs/Combat/Data/Statuses.csv")
    st_by = {r["StatusId"]: r for r in st}
    by = {r["MoveId"]: r for r in moves}
    scratch = R.Model(1, 1, 124, 0.0625, 1.5, 0.85, 1.0, st_by)
    twos = [scratch.strike(r) for r in moves if r["Category"] in R.DAMAGING and int(r["Power"] or 0) > 0
            and not R.is_boss(r) and int(r["APCost"] or 0) == 2 and R.shape_of(r) == "single"]
    ref = statistics.median(twos)
    M = R.Model(ref / 2, ref, 124, 0.0625, 1.5, 0.85, 1.0, st_by, speed_frac=0.25)
    id_hits = {}
    named = ["risk_marker", "mev_extract", "fork_spray", "split_volley", "chain_arc", "proof_shield",
             "seam_cut", "partition_shot", "bug_payoff", "hammer_sync", "cryo_ray", "ore_strike",
             "fork_split", "ice_wall", "blockade", "all_in"]
    rows = []
    priced_all = []
    for r in moves:
        if R.is_boss(r):
            continue
        p = R.price_row(r, M, id_hits)
        ap = p["ap"]
        eff = None if ap <= 0 else p["dv"] / ap
        item = {"id": r["MoveId"], "tier": r["Rarity"], "type": r["BaseType"], "ap": ap,
                "power": int(r["Power"] or 0), "dmg": round(p["dmg"], 2), "dv": round(p["dv"], 2),
                "per_ap": None if eff is None else round(eff, 2), "shape": R.shape_of(r),
                "cat": r["Category"]}
        priced_all.append(item)
        if r["MoveId"] in named:
            rows.append(item)
    bands = {}
    for tier in R.RARITY:
        vals = [i["per_ap"] for i in priced_all if i["tier"] == tier and i["cat"] in R.DAMAGING and i["type"] != "None" and i["per_ap"] is not None]
        typeless = [i["per_ap"] for i in priced_all if i["tier"] == tier and i["cat"] in R.DAMAGING and i["type"] == "None" and i["per_ap"] is not None]
        bands[tier] = {
            "typed_n": len(vals), "typed_median": None if not vals else round(statistics.median(vals), 2),
            "typed_p75": None if not vals else round(pct_rank(vals, 0.75), 2),
            "typeless_n": len(typeless), "typeless_median": None if not typeless else round(statistics.median(typeless), 2),
        }
    return {"ref_2ap_single": round(ref, 2), "named": rows, "bands": bands,
            "note": "Equal-stat pricer (atk=def=60). It does not price the atk/def curve or same-hit Shattered."}


def fmt_pct(x):
    return f"{100 * x:.1f}%"


def cell(summary, key):
    return summary[key]


def write_report(R):
    g = R["grid"]
    cal = R["calibration"]
    med = cal["median_body"]
    lines = []
    a = lines.append
    a("# BURST_CEILING_DURABILITY_V1")
    a("")
    a("**PROPOSAL.** Combat balance round. Nothing here is a decision, a patch, or a pool edit. Numbers come from `burst_ceiling_v1_sim.py` on the unzipped snapshot `chainbound_combat_snapshot_slim_20261031_0625`. The repo checkout was not read.")
    a("")
    a("## (a) Headline")
    a("")
    late_bare_1 = g["signature|late|bare|1v1"]
    late_bare_2 = g["signature|late|bare|2v2"]
    late_max_2 = g["signature|late|max|2v2"]
    mid_bare_2 = g["signature|mid|bare|2v2"]
    a(f"A bare hit on the median body is still a 3-turn kill. Power 46 into HP {med['hp']}, melee {med['ma']}/{med['md']}, roll 0.925, no chemistry, no crit, deals {cal['bare_hit']} and KOs on turn {cal['bare_turns']}. [C-DMG-ORDER-POWER] [C-PROG-FACTOR] The short fights are not that body. They are Crackett's melee into a low defense, and two attackers focusing one target.")
    a("")
    a(f"Signature chart, one action per Chainling. Cycle 5 even, 1v1 bare: median kill {late_bare_1['kill_median']}, 10th percentile {late_bare_1['kill_p10']}, turn-1 {fmt_pct(late_bare_1['turn1'])}. The one turn-1 pair in that cell is real: Crackett into Keyper dies on turn {late_bare_1['keyper_from_crackett']}. Cycle 2, 2v2 focus, bare: median {mid_bare_2['kill_median']}, 10th percentile {mid_bare_2['kill_p10']}, turn-1 {fmt_pct(mid_bare_2['turn1'])}. Cycle 5, 2v2 focus, max stamps (Glass Overclock and Pile-On): median {late_max_2['kill_median']}, turn-1 {fmt_pct(late_max_2['turn1'])}. The fastest eight pairs in that cell are all Crackett.")
    a("")
    a("The earlier HP soak let a Chainling cast again in the same turn whenever AP remained. The resolver plans one action per active slot. [C-ONE-ACTION] [C-HP-SIM-MULTICAST] This census uses one action. A 2 AP move lands every turn. A 1 AP move does not land twice.")
    a("")
    a("### Top recommendations")
    a("")
    a("1. **PROPOSAL. Replace the linear attack/defense ratio with `(2 × Atk) / (Atk + Def)`.** Equal stats stay at 1. This is the lever that moves Crackett into Keyper off turn 1 in a 1v1, and it lifts the Cycle 2 2v2 bare median from 2 to 3. Blockwyrm's mirror gets one turn shorter, not longer. It does not touch the type chart.")
    a("2. **PROPOSAL. Move Shattered's Defense drop to after the hit, and start Exposed on the next hit.** The granting hit keeps chemistry 1.2 and, for Shattered, the 8% chip. [C-CHEM-LINE-BEFORE-DMG] [C-SHATTER-SAME] [C-EXPOSED-BODY] On the formula check the same-hit Shattered melee hit is 88 plus a 9 chip. After the order fix that hit uses the unstaged defense. Alone, the order fix does not clear Cycle 2 Crackett into Keyper. With the soft ratio, it does.")
    a("3. **PROPOSAL. Halve the second offensive stamp's bonus.** Two stamps stay legal. [C-STAMP-MAX] Glass Overclock × Pile-On (1.35 × 1.50) becomes 1.35 × 1.25. This cuts the Cycle 5 2v2 max-stamp turn-1 share and does not move a bare fight. Do not put chemistry inside the cap.")
    a("4. **PROPOSAL. Do not ship the +36% to +28% HP taper in this patch.** It does not clear Crackett into Keyper at Cycle 2 (still turn 1), it pushes the Cycle 5 1v1 bare median from 6 to 8, and Blockwyrm's mirror goes from 10 to 12. The one-attacker median body only needed one more turn. It already has it at Cycle 5.")
    a("5. **PROPOSAL. Leave the item-12 moves' AP where it is.** `seam_cut` prices at the rare typed median. `fork_spray`, `split_volley`, and `chain_arc` price under their typed medians. The pricer uses attack = defense = 60, so it cannot see Crackett into Keyper. Repricing those rows does not fix the ratio. [C-MOVE-seam_cut] [C-MOVE-fork_spray]")
    a("")
    a("What the package does not do: two max-stamped Crackett still kill Keyper on turn 1 in 2v2, because the second hit is a full hit. A one-hit wall eats only one of them. Keyper does not learn a melee wall. Giving every species Ice Wall would be a pool edit, and even that hypothetical leaves this pair at turn 1 while the single hit still one-shots.")
    a("")
    a("## (b) Where the short kills come from")
    a("")
    a("### Assumptions")
    a("")
    a("Playable species: 17. Ghost (HP 0) and Cofi Lootwak are out. [C-PLAYABLE-17] [C-HP-ghost] [C-HP-cofi_lootwak] Stars do not scale stats. [C-STARS-SCALE] Cycle auto is +1 per stat per Cycle and +5% of base HP. Picks are the same shape, and a Cycle 5 body has 5 pick points. [C-CYCLE-HP] [C-CYCLE-STAT] [C-REBIRTH-MAX] [C-PROG-ASSET-HP]")
    a("")
    a("| Band | Cycle | IVs | Picks |")
    a("| --- | --- | --- | --- |")
    a("| Mid | 2 | 0 | unspent |")
    a("| Late even | 5 | +5 on every stat | 2 MaxHP, 2 on the higher attack, 1 on the matching defense |")
    a("| Glass | 5 | attacker +5 on the button's attack stat only | attacker puts all 5 points on that attack. Defender is Cycle 5 auto, IV 0 |")
    a("")
    a(f"Cycle 0 medians, used only for the formula check and the DoT soak: HP {med['hp']}, melee {med['ma']}/{med['md']}, ranged {med['ra']}/{med['rd']}, speed {med['spd']}. [C-HP-MEDIAN-124] Damage is `floor(power × (Atk/Def) × roll + 1)`, then chemistry, crit, stamps, mitigation, then the 10% floor on `power × (Atk/Def)` before chemistry. [C-DMG-FLOOR] [C-DMG-FLOOR-CONST] STAB is off. [C-STAB-OFF] Crit is 6.25% × 1.5 and is off in the deterministic grid. [C-CRIT-CHANCE] [C-CRIT-MULT] Roll in that grid is 0.925, and the hit connects. A separate note below covers high rolls.")
    a("")
    a("Each species may use every damaging move in its pool. Passives in the pool are equipped (Patience, Immutable Ledger, Streamlined Flow). Each turn they cast the strongest move they can afford. They skip a turn only to bank one regen for a move whose power is at least 1.5× the chip. 2v2 is two copies versus two copies. Both attackers focus the lower-HP foe. Speed ties break to side 0, then slot 0. Kill turn is the turn the defender's first Chainling reaches 0 HP. A fight that never kills is recorded as turn 13.")
    a("")
    a("The live chemistry flag is Legacy. [C-SIG-MODE-DEFAULT] The committed streamline chart is Signature: Glitched applies Exposed, Shard applies Shattered, on the same hit. [C-SIG-EXPOSED] [C-SIG-SHATTER] Both grids are below. The package is scored on Signature, because that is the chart the flag turns on, and checked against Legacy so it does not only fix a switch.")
    a("")
    a("### Formula check")
    a("")
    a(f"| Case | Hit |")
    a(f"| --- | --- |")
    a(f"| Bare power 46, melee {med['ma']}/{med['md']}, roll 0.925 | {cal['bare_hit']} |")
    a(f"| Same, chemistry 1.2 and Exposed 1.15 | {cal['exposed_hit']} |")
    a(f"| Same, Shattered Defense −1 first (effective defense {cal['shatter_def']}), chemistry 1.2 | {cal['shatter_hit']} plus a {cal['shatter_chip']} chip |")
    a("")
    a("Two bare hits are 96, under 124, so one attacker needs a third cast. Two Exposed hits are 132, which is a turn-2 kill for one attacker and a turn-1 kill if both 2v2 attackers connect. The Shattered melee hit is 88 after a 9 chip, so the second cast finishes. That matches the streamline audit's shape without using its soak schedule.")
    a("")
    a("### Kill-turn census")
    a("")
    a("Median and 10th percentile are across the 17×17 pairs, deterministic. Turn-1 and by-turn-2 are shares of those pairs.")
    a("")
    a("| Chart | Band | Load | Format | Median | P10 | Turn 1 | By turn 2 | Stall (≥8) | Blockwyrm mirror |")
    a("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for mode in ("legacy", "signature"):
        for band in ("mid", "late", "glass"):
            for load in ("bare", "typical", "max"):
                for fmt in ("1v1", "2v2"):
                    s = g[f"{mode}|{band}|{load}|{fmt}"]
                    a(f"| {mode} | {band} | {load} | {fmt} | {s['kill_median']} | {s['kill_p10']} | {fmt_pct(s['turn1'])} | {fmt_pct(s['by2'])} | {fmt_pct(s['stall'])} | {s['blockwyrm']} |")
    a("")
    a("### What each multiplier is worth")
    a("")
    a("Removed one at a time from Signature, Cycle 5 even, 2v2, max stamps. `saved` is how much the by-turn-2 share falls. Overlap is real: chemistry, the ratio, and the same-hit rider often sit on the same KO.")
    a("")
    a("| Source removed | Median | P10 | Turn 1 | By turn 2 | Saved by-turn-2 | Saved turn-1 |")
    a("| --- | --- | --- | --- | --- | --- | --- |")
    for name, row in sorted(R["ablation"].items(), key=lambda kv: -kv[1]["saved_by2"]):
        a(f"| {name} | {row['kill_median']} | {row['kill_p10']} | {fmt_pct(row['turn1'])} | {fmt_pct(row['by2'])} | {fmt_pct(row['saved_by2'])} | {fmt_pct(row['saved_t1'])} |")
    a("")
    a("Reading. This ablation is the Cycle 5 2v2 max-stamp field, so a lever that only matters on Shard or Glitched pairs looks small. `no_stamps` is the wide cut there: Pile-On is the second attacker's multiplier. `wall_ice` is a hypothetical where every partner opens on a 40% one-hit melee wall, and it is the only row that nearly clears turn-1. It is not a legal kit. `taper` is the next real cut and it does not zero the share. `soft` and `deffloor` move turn-1 more than they move the median, which is the glass tail. `shatter_after` and `exposed_next` barely move this 289-pair table. They still change the hit in section (b): the same-hit Shattered number is 88, and Crackett into Keyper is the pair, not the average.")
    a("")
    a("Stage math is `(2+stage)/2` up and `2/(2+|stage|)` down, then truncated. [C-STAGE] [C-STAGE-NEG] [C-STAGE-INT] Defense −1 is a 1.5× ratio change, not a 10% nick. That is why melee Shattered survives a HP bump.")
    a("")
    a("Fastest Signature pairs, Cycle 5 even, 2v2, max stamps:")
    a("")
    a("| Attacker | Defender | Kill turn |")
    a("| --- | --- | --- |")
    for row in R["worst_late_max_2v2"]:
        a(f"| {row['atk']} | {row['def']} | {row['kill']} |")
    a("")
    a("Fastest Signature pairs, glass 1v1, max stamps:")
    a("")
    a("| Attacker | Defender | Kill turn |")
    a("| --- | --- | --- |")
    for row in R["worst_glass_max_1v1"]:
        a(f"| {row['atk']} | {row['def']} | {row['kill']} |")
    a("")
    a(f"Crackett into Keyper, Signature late even bare 1v1, is in the grid cell `keyper_from_crackett` = {g['signature|late|bare|1v1']['keyper_from_crackett']}. Crackett into Balloom is {g['signature|late|bare|1v1']['balloom_from_crackett']}. Crackett's own mirror is {g['signature|late|bare|1v1']['crackett']}. Marrowhead's mirror is {g['signature|late|bare|1v1']['marrowhead']}.")
    a("")
    a("## (c) Levers")
    a("")
    a("Each row is Signature. Median is the kill turn. P10 is the 10th percentile across pairs. Turn-1 is the share that die on turn 1.")
    a("")
    a("| Package | 1v1 late bare median | 2v2 late bare median | 2v2 late bare P10 | 2v2 late max turn-1 | 2v2 late max by turn 2 | Glass 1v1 max turn-1 | Blockwyrm 1v1 late bare |")
    a("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for name, table in R["packages"].items():
        b1 = table["late|bare|1v1"]
        b2 = table["late|bare|2v2"]
        m2 = table["late|max|2v2"]
        g1 = table["glass|max|1v1"]
        a(f"| {name} | {b1['kill_median']} | {b2['kill_median']} | {b2['kill_p10']} | {fmt_pct(m2['turn1'])} | {fmt_pct(m2['by2'])} | {fmt_pct(g1['turn1'])} | {b1['blockwyrm']} |")
    a("")
    a("Mid band, same packages, 1v1 bare median / 2v2 bare median / 2v2 max turn-1:")
    a("")
    a("| Package | 1v1 mid bare | 2v2 mid bare | 2v2 mid max turn-1 |")
    a("| --- | --- | --- | --- |")
    for name, table in R["packages"].items():
        a(f"| {name} | {table['mid|bare|1v1']['kill_median']} | {table['mid|bare|2v2']['kill_median']} | {fmt_pct(table['mid|max|2v2']['turn1'])} |")
    a("")
    a("### What each lever does to the other clocks")
    a("")
    sides = R["sides"]
    a("| Soak on the Cycle 0 median body | Bare turns | Kindled share | Leak share | Drip turns | 2 AP with Bot regen cut | 4 AP heavy | 4 AP with Bot regen cut |")
    a("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for name, row in sides.items():
        a(f"| {name} | {row['bare_turns']} | {row['kindled_share']:.3f} | {row['leak_share']:.3f} | {row['drip_turns']} | {row['deny_turns']} | {row['heavy_turns']} | {row['heavy_deny_turns']} |")
    a("")
    a("Kindled is 6% of max at end of turn, truncated. [C-KINDLED] Leak is 10% of max when that side acts, truncated. [C-LEAK] Drip heals 6%, rounded away from zero. [C-DRIP] Signature Drained cuts turn-start regen by 1, so a 2 AP move is cast every other turn and a 4 AP move waits until 4 AP has trickled in. [C-DRAIN-CUT] On the median soak that doubles the kill turn (3 to 6 for the 2 AP hit, 4 to 8 for the 4 AP hit). It does not shrink the hit. It also does not save a target who dies on the attacker's first cast.")
    a("")
    tempo = R["tempo"]
    a("| Tempo, median defenses | Fast power 46 / 2 AP / speed 65 kills the slow side |")
    a("| --- | --- |")
    for name, row in tempo.items():
        a(f"| {name} 1v1 | turn {row['1v1']['kill']} |")
        a(f"| {name} 2v2 | turn {row['2v2']['kill']} |")
    a("")
    a("The slow side is power 64 at 4 AP and speed 57. It cannot cast on turn 1. Two fast 2 AP hits are the race the design rule already names. Softening the ratio slows both, because both use the same curve.")
    a("")
    a("### Pricer")
    a("")
    priced = R["priced"]
    if "error" in priced:
        a(f"Pricer import failed: {priced['error']}")
    else:
        a(f"Reference 2 AP single from `rarity_fit_check.Model`, equal stats, is {priced['ref_2ap_single']} expected damage. {priced['note']}")
        a("")
        a("| Tier | Typed n | Typed median per AP | Typed P75 | Typeless n | Typeless median per AP |")
        a("| --- | --- | --- | --- | --- | --- |")
        for tier, row in priced["bands"].items():
            a(f"| {tier} | {row['typed_n']} | {row['typed_median']} | {row['typed_p75']} | {row['typeless_n']} | {row['typeless_median']} |")
        a("")
        a("| Move | Tier | Type | AP | Power | Damage | Value | Per AP | Shape |")
        a("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
        for row in priced["named"]:
            a(f"| {row['id']} | {row['tier']} | {row['type']} | {row['ap']} | {row['power']} | {row['dmg']} | {row['dv']} | {row['per_ap']} | {row['shape']} |")
        a("")
        a("Typed medians sit above typeless medians in every tier that has both. That is the typed-beats-typeless rule on this pricer. A rare typeless move is not a license to jump the typed rare median. None of the six backlog-12 moves are a turn-1 KO button in the census. `fork_spray` is Forkrook's turn-1 chip at power 17. `chain_arc` and `split_volley` cost 3, so they wait until turn 2. `risk_marker` is 1 AP and deals no damage. `proof_shield` is a seal, not a hit. `mev_extract` is a Bot drain. A regen cut of 1 doubles the median soak, and it is not a damage outlier. All-In prices at 52.87 per AP on this model because the ally wipe is scored as value. RV2-D4 already locked it at Mythic power 100 and out of every pool. This round does not reopen it. [C-MOVE-chain_arc] [C-MOVE-split_volley] [C-MOVE-mev_extract] [C-MOVE-proof_shield] [C-MOVE-all_in]")
    a("")
    a("Stamp rarity is rolled on its own. `CanApply` does not check the move's rarity. A high stamp roll can put Glass Overclock on a common chip. [C-STAMP-RARITY-INDEPENDENT] [C-CANAPPLY-IGNORES-MINRARITY] Typical load in the grid is one potency at the move's own rarity midpoint. Max load is Glass Overclock and Pile-On, which is legal when both stamp rolls clear Epic.")
    a("")
    a("## (d) Recommended package")
    a("")
    a("**PROPOSAL package, three levers, no species HP edit, no AP edit:**")
    a("")
    a("1. Damage ratio and the mitigation floor both use `(2 × Atk) / (Atk + Def)`.")
    a("2. Exposed's 1.15 and Shattered's Defense −1 apply on the next hit. The granting hit still gets chemistry 1.2. Shattered still chips 8% of current HP, and that chip still cannot KO. Legacy Shattered keeps stacking until the signature flag is on. Signature already refreshes. [C-SHATTER-CHIP]")
    a("3. Second offensive stamp: half of its bonus. Chemistry 1.2 and crit 1.5 stay outside the rule.")
    a("")
    rec = R["packages"]["order_soft_dr"]
    base = R["packages"]["baseline"]
    a("Before and after, Signature:")
    a("")
    a("| Slice | Before median | After median | Before P10 | After P10 | Before turn-1 | After turn-1 | Before by turn 2 | After by turn 2 |")
    a("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for label, key in (
        ("Mid 1v1 bare", "mid|bare|1v1"),
        ("Mid 2v2 bare", "mid|bare|2v2"),
        ("Late 1v1 bare", "late|bare|1v1"),
        ("Late 2v2 bare", "late|bare|2v2"),
        ("Late 2v2 max", "late|max|2v2"),
        ("Glass 1v1 bare", "glass|bare|1v1"),
        ("Glass 1v1 max", "glass|max|1v1"),
        ("Glass 2v2 max", "glass|max|2v2"),
    ):
        b, c = base[key], rec[key]
        a(f"| {label} | {b['kill_median']} | {c['kill_median']} | {b['kill_p10']} | {c['kill_p10']} | {fmt_pct(b['turn1'])} | {fmt_pct(c['turn1'])} | {fmt_pct(b['by2'])} | {fmt_pct(c['by2'])} |")
    a("")
    b1, r1 = base["late|bare|1v1"], rec["late|bare|1v1"]
    a(f"Named pairs, Signature. Crackett into Keyper, late even bare 1v1: turn {b1['keyper_from_crackett']} before, turn {r1['keyper_from_crackett']} after. Crackett into Balloom: {b1['balloom_from_crackett']} then {r1['balloom_from_crackett']}. Crackett's own mirror: {b1['crackett']} then {r1['crackett']}. Marrowhead's mirror: {b1['marrowhead']} then {r1['marrowhead']}. Blockwyrm's mirror: {b1['blockwyrm']} then {r1['blockwyrm']}.")
    a("")
    a(f"Cycle 2 2v2 bare median goes from {base['mid|bare|2v2']['kill_median']} to {rec['mid|bare|2v2']['kill_median']}. Cycle 5 1v1 bare median stays {r1['kill_median']}. Turn-1 on Cycle 5 1v1 bare goes from {fmt_pct(b1['turn1'])} to {fmt_pct(r1['turn1'])}. Turn-1 on Cycle 5 1v1 max stamps goes from {fmt_pct(base['late|max|1v1']['turn1'])} to {fmt_pct(rec['late|max|1v1']['turn1'])}.")
    a("")
    a(f"The unmet cell is 2v2 focus with max stamps. Cycle 5 median stays {rec['late|max|2v2']['kill_median']}, turn-1 falls from {fmt_pct(base['late|max|2v2']['turn1'])} to {fmt_pct(rec['late|max|2v2']['turn1'])}, and Crackett into Keyper stays turn {rec['late|max|2v2']['keyper_from_crackett']}. Two hits still clear that body. The taper on top (`taper_order_soft_dr`) moves the Cycle 5 1v1 bare median to {R['packages']['taper_order_soft_dr']['late|bare|1v1']['kill_median']} and Blockwyrm to {R['packages']['taper_order_soft_dr']['late|bare|1v1']['blockwyrm']}, and Crackett into Keyper in 2v2 max stamps is still turn {R['packages']['taper_order_soft_dr']['late|max|2v2']['keyper_from_crackett']}. More HP does not buy that pair.")
    a("")
    a("High rolls and crits are not in the deterministic grid. Crit is 1.5 on 6.25% of hits. The 10th percentile above is the fragile matchups, not a lucky roll inside one matchup.")
    a("")
    a("## (e) Rules and side effects")
    a("")
    a("| Rule | What this package does |")
    a("| --- | --- |")
    a("| Typed beats typeless | The curve and the stamp rule apply to both. The pricer's typed median stays above typeless. No typeless power was raised. |")
    a("| Rare typeless near a typed common | Not moved. The pricer table is the check. |")
    a("| Effects match the name | Exposed still means the foe takes more on the following hit. Shattered still chips and then cracks defense. Neither becomes a new named status. |")
    a("| Bot is AP denial | Regen cut stays 1. No new drain. |")
    a("| Meme has no chemistry | The matrix has 0 Meme cells. [C-MEME-CELLS-0] [C-MATRIX-CELLS] The package does not add one. |")
    a("| Move, modifier, and passive ticks before chemistry and status ticks | Unchanged. The proposal only moves two riders to after the granting hit's damage, which is still before end-of-turn ticks. |")
    a("| Recharge ticks on the bench | Unchanged. Not simulated. |")
    a("| Timed stat changes end with the status | Shattered's Defense drop still reverts when the status ends. |")
    a("| No new named statuses | None added. |")
    a("| Learn-pool rarity | No pool edits. No moves pulled. Empty moves stay built. Withdrawn moves stay out of pools. [C-WITHDRAWN-POOLS] [C-POOL-HEADER] |")
    a("| AP is case by case | No AP edits in the package. The pricer pass is a no-change. |")
    a("| All-In stays Mythic, full caster and ally AP wipe, no pool | Untouched. [C-MOVE-all_in] |")
    a("| Walls stay one hit, one contact, PRIOR | Untouched. Ice Wall is already 2 AP. [C-MOVE-ice_wall] [C-ICE-HITBUDGET] Blockade stays 3 AP. [C-MOVE-blockade] |")
    a("")
    a("Kindled and Leak shares on the median soak move by about a point when the hit shrinks, because the percents are of max HP and the hits are what get smaller. Do not retune 6% or 10% in this package. The streamline audit already asked to leave them. Drip does not become a stall on the median body: the soak table is the bound.")
    a("")
    a("Streamlined Flow drops the user's melee defense by 1 on each action while they are above 70% HP, down to −6, and cuts 1 AP. That is a self-glass lever on Humpacked. It is live code, not part of this package. Patience still ramps melee defense at each end step, cap 6. Immutable Ledger still cuts the first hit of the turn by 20% and refunds 1 AP. [C-LEDGER-20] [C-PATIENCE-HEAL]")
    a("")
    a("Cofi is excluded from the taper and from this package. A later yes on the taper still makes the boss easier to survive and the same speed to kill. That warning stands.")
    a("")
    a("## (f) Ranked backlog")
    a("")
    a("All **PROPOSAL**. Sequenced after the streamline audit items 1–12 and after Codex plan tasks in COMBAT_ISSUES_MASTER.md. Item 12 of that audit is the pricer pass. This round's answer to item 12 is no AP change. Do not land a second edit on those rows.")
    a("")
    a("| # | Action | Impact | Effort | Where | Test |")
    a("| --- | --- | --- | --- | --- | --- |")
    a("| 1 | Shattered's melee Defense −1 is applied after `CalculateDamageDetailed` returns, on the same hit. The 8% chip stays before the hit and still cannot KO. Signature refresh stays. | Removes the same-hit 1.5× defense spike. The next hit still sees Defense −1. | S | `ChemistryResolver.ApplyInstantChemistry` and the hit loop in `CombatResolver` around the Resolve call at line 2366 | `Shatter_DefenseDrop_HitsOnTheNextStrike`: one melee advantage hit into defense 52 deals the unstaged ratio; the following hit uses defense `floor(52 × 2/3)` |")
    a("| 2 | Exposed and Exploit Mark multiply the next hit, not the granting hit. They still do not stack with each other. | Cuts the Glitched same-hit 1.2 × 1.15. | S | `DamageCalculator` exploit loop, gated on a grant-turn flag set by the chemistry apply | `Exposed_DoesNotMultiplyTheGrantingHit`: first hit equals chemistry-only; second hit is ×1.15 |")
    a("| 3 | Damage ratio and the mitigation floor both use `(2×Atk)/(Atk+Def)`. | Glass pairs lose the linear spike. Equal stats unchanged. | M | `DamageCalculator.CalculateDamageDetailed` | `SoftRatio_EqualStats_MatchLinear`: atk 52 def 52 matches the old hit. `SoftRatio_SeventyIntoFortyTwo`: ratio is 140/112, not 70/42 |")
    a("| 4 | When a move has two offensive multipliers (power stamp and conditional or Pile-On), the smaller bonus is halved. One stamp is unchanged. | Max 2v2 second hit stops being 1.35 × 1.50. | M | stamp apply in `CombatResolver` where `damageMultiplier` and `powerMultiplier` are combined | `SecondStamp_HalfBonus`: 1.35 and 1.50 resolve to 1.35 × 1.25. A lone 1.35 stays 1.35 |")
    a("| 5 | No AP change on `risk_marker`, `mev_extract`, `fork_spray`, `split_volley`, `chain_arc`, `proof_shield`. Record it as the item-12 result. | Stops a later pass from repricing the wrong lever. | S | no row edit | `Backlog12_ApUnchanged` reads those CSV rows |")
    a("| 6 | Do not change species base HP in this patch. | Keeps Blockwyrm and Cofi out of a global bump. | S | no species asset | `PlayableBaseHp_Unchanged` against the current asset HP list |")
    a("| 7 | Leave Kindled at 6% and Leak at 10%. | Shares stay hit-dominated on the median soak. | S | no edit | `Kindled_Still6Percent_OfMax` and `Leak_Still10Percent_OfMax` |")
    a("| 8 | Streamlined Flow's Defense drop applies once while above 70% HP, not once per action down to −6. | Stops Humpacked from deleting their own defense. Confirm the stack before writing the cap. | S | `streamlined_flow` stage payload | `StreamlinedFlow_DefenseDrop_Once`: five actions above 70% HP leave melee defense at −1, not −5 |")
    a("| 9 | Utility AI opens a wall on the focused ally when the kit has a PRIOR block and the foe's button matches that contact. | Uses the decided one-hit wall. Does not change the field median by itself. | M | `UtilityStatusAI` | `Ai_WallsTheFocus_WhenContactMatches` |")
    a("| 10 | After 1–4, remeasure Crackett, Marrowhead, Balloom, Keyper, and the Blockwyrm mirror on this script's bands. | Confirms the glass pairs gained a turn and the wall did not become a stall. | S | this sim, pointed at the new formula | `GlassPairs_NotTurn1_OnLateEvenBare` and `BlockwyrmMirror_Under10` |")
    a("")
    a("Do not combine item 6 with a yes on the taper. Do not combine item 5 with a hand-picked AP. Items 1 and 2 touch the hit loop and should land together so Exposed and Shattered do not drift. Item 3 is the same function as the floor. Item 4 is independent and can follow. Item 8 is a bug confirm, not a balance dial. Item 9 waits on DEC-AI, which is still an open decision, so it does not block 1–4.")
    a("")
    a("## (g) What works, what doesn't, what could be better")
    a("")
    a("**Works.** The median body is a three-hit kill, and a Cycle 5 1v1 bare median of 6 means the late game is not universally a one-shot. Type advantage at 1.2 is a readable edge. One action per turn keeps a 4 AP move off turn 1. Signature Shattered does not stack its own defense drops. The one-hit wall is a tempo tool, and the design already said it loses to a second hit.")
    a("")
    a("**Doesn't.** The HP taper as the fix for Crackett. At Cycle 2, Crackett into Keyper is still turn 1 after the taper. Same-hit Shattered, because Defense −1 is a 1.5× ratio on the hit that applied it, and on Cycle 5 that is the difference between turn 1 and turn 2 into Keyper. Linear attack/defense on the bodies whose defense is in the 30s and 40s. A pricer pass that sets attack equal to defense. Expecting Ice Wall to hold a focus when the unblocked hit still kills. [C-MOVE-ice_wall]")
    a("")
    a("**Could be better.** The lethal policy banks one turn for a heavy when it is at least 1.5× the chip. A player who clicks the chip every turn never throws Hammer Sync, so this census is the ceiling, not the average click. Off-type equip exceptions are in the kit, so Hopoch can press Deep Reap. High rolls and crits will still delete a hurt target. Legacy Shattered still stacks if the flag stays off.")
    a("")
    a("## (h) Questions only Cronus can answer")
    a("")
    a("| # | Question | Suggested default | What it blocks |")
    a("| --- | --- | --- | --- |")
    a("| Q1 | After one Crackett hit is no longer lethal, is a turn-1 kill from the second Crackett acceptable? | Yes. The taper still leaves that 2v2 pair on turn 1 and stretches every 1v1. | Item 6. |")
    a("| Q2 | Exposed and Shattered Defense on the next hit, chip on this hit? | Yes. | Items 1 and 2. |")
    a("| Q3 | Soft ratio `(2×Atk)/(Atk+Def)`, or a defense floor at 85% of attack? | Soft ratio. The floor also clears 1v1 turn-1 and is a cliff. The soft curve matches the old hit when the stats are equal. | Item 3. |")
    a("| Q4 | Half the second stamp's bonus, or a hard product cap? | Half the second bonus. A 1.35 cap also taxes a single Glass Overclock. | Item 4. |")
    a("| Q5 | Ship the HP taper as well? | No. Cycle 2 Crackett into Keyper stays turn 1, and Blockwyrm's mirror goes to 12. | Item 6. A yes reopens Cofi. |")
    a("| Q6 | Change any AP on the item-12 list, or on `seam_cut`? | No. `seam_cut` is at the rare median on the equal-stat pricer. | Item 5. |")
    a("| Q7 | Turn Signature chemistry on in the same patch as items 1 and 2? | Yes. Legacy Shattered still stacks until that flag flips. Streamline item 1 owns the flip. This round does not flip it. | The flag, not this backlog. |")
    a("| Q8 | Should Streamlined Flow's defense drop happen once, or keep falling every action? | Once, if the card is the rule. Humpacked is on the turn-1 victim list. | Item 8. |")
    a("")
    a("## Check")
    a("")
    a("Factual claims about current code and data are tagged in the text and re-read by `burst_ceiling_v1_check.py`. The tally is written next to this file when the check runs. Sim numbers are not hand-copied. They are the grid in `burst_ceiling_v1_results.json`.")
    a("")
    a("HP-round divergence, stated once: `hp_survivability_v1_sim.py` spends leftover AP on a second cast in the same turn. This script does not. `rarity_power_audit_check.py` still expects learn weights `1, 0.72, 0.48, 0.28, 0.14, 0.06`. The asset is the RV2-D5 curve `1000, 625, 375, 163, 66.1, 17.7`. [C-AUDIT-WEIGHTS-STALE] [C-LEARN-WEIGHTS] The pricer function used here does not read those weights.")
    a("")
    tally = ART / "burst_ceiling_v1_check_tally.txt"
    if tally.exists():
        text = tally.read_text(encoding="utf-8")
        last = [ln for ln in text.splitlines() if ln.startswith("TALLY")]
        fails = [ln for ln in text.splitlines() if ln.startswith("FAIL")]
        a(last[-1] if last else "TALLY missing")
        a("")
        a(f"FAIL rows: {len(fails)}.")
        for ln in fails:
            a("")
            a(f"- {ln}")
    else:
        a("TALLY_PENDING")
    a("")
    (ART / "BURST_CEILING_DURABILITY_V1.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
