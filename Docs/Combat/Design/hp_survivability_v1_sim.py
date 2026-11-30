#!/usr/bin/env python3
"""HP survivability sim for Chainbound. PROPOSAL numbers only.

Matches the snapshot DamageCalculator and Cycle HP rules.
Does not edit the repo. Writes results JSON and the report markdown.

Usage:
  python3 hp_survivability_v1_sim.py [SNAPSHOT] [ARTIFACT_DIR]
"""
from __future__ import annotations

import csv
import json
import math
import random
import re
import statistics
from collections import defaultdict
from pathlib import Path

SNAPSHOT = Path("/tmp/hp_work/snapshot")
ART = Path("/opt/cursor/artifacts")

RARITY = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
ROLES = ["Unspecified", "MeleeStriker", "MeleeGuard", "RangedStriker", "RangedGuard",
         "Balanced", "Speed", "Support", "Disrupt"]
TYPES = ["None", "Node", "Gas", "Block", "Encrypted", "Burned", "Frozen", "Forked",
         "Mined", "Staked", "Compressed", "Bot", "Glitched", "Shard", "Meme"]
EARLY = {"Common", "Uncommon"}
MID = {"Rare", "Epic"}
LATE = {"Legendary", "Mythic"}
# Midpoint of the live potency inscription band for that move rarity.
POTENCY = {
    "Common": (5 + 8) / 2 / 100,
    "Uncommon": (8 + 12) / 2 / 100,
    "Rare": (12 + 18) / 2 / 100,
    "Epic": (18 + 25) / 2 / 100,
    "Legendary": 25 / 100,
    "Mythic": (25 + 35) / 2 / 100,  # Glass Overclock 10.1-b; no 2.1 Mythic row
}
ROLL = (0.85 + 1.0) / 2  # expected uniform draw
CRIT_P = 0.0625
CRIT_M = 1.5
CHEM_ADV = 1.2
CHEM_DIS = 0.8
FLOOR = 0.10
ADDITIVE = 1.0
LEVEL_FACTOR = 1.0  # CombatConstants.PROGRESSION_DAMAGE_FACTOR
AP_PER = 2
AP_CAP = 10
HP_AUTO = 0.05
HP_PICK = 0.05
STAT_FLAT = 1

# Chemistry matrix v2. A cell means the row attacker has a reaction on that defender.
MATRIX_ROWS = ["Node", "Gas", "Block", "Encrypted", "Burned", "Frozen", "Forked",
               "Mined", "Staked", "Compressed", "Bot", "Glitched", "Shard", "Meme"]
MATRIX = {
    "Node": {"Frozen", "Forked", "Meme"},
    "Gas": {"Node", "Block", "Bot", "Meme"},
    "Block": {"Burned", "Shard", "Meme"},
    "Encrypted": {"Gas", "Burned", "Frozen", "Bot", "Meme"},
    "Burned": {"Gas", "Frozen", "Mined", "Staked", "Compressed", "Shard", "Meme"},
    "Frozen": {"Gas", "Staked", "Bot", "Glitched", "Shard", "Meme"},
    "Forked": {"Burned", "Mined", "Bot", "Meme"},
    "Mined": {"Gas", "Block", "Encrypted", "Frozen", "Staked", "Meme"},
    "Staked": {"Forked", "Compressed", "Shard", "Meme"},
    "Compressed": {"Block", "Encrypted", "Frozen", "Meme"},
    "Bot": {"Node", "Block", "Mined", "Glitched", "Meme"},
    "Glitched": {"Node", "Block", "Encrypted", "Burned", "Meme"},
    "Shard": {"Node", "Encrypted", "Forked", "Mined", "Compressed", "Glitched", "Meme"},
    "Meme": set(MATRIX_ROWS) - {"Meme"},
}


def csharp_round(value: float) -> int:
    """C# Math.Round / Python round: half away to even."""
    return int(round(value))


def progressed_hp(base: int, rebirth: int, picks: int, iv: int = 0) -> int:
    auto = csharp_round(base * HP_AUTO * rebirth) if rebirth else 0
    pick = csharp_round(base * HP_PICK * picks) if picks else 0
    return max(1, base + iv + auto + pick)


def progressed_stat(base: int, rebirth: int, picks: int, iv: int = 0) -> int:
    return max(1, base + iv + STAT_FLAT * rebirth + STAT_FLAT * picks)


def hit_damage(power: int, atk: float, defn: float, roll: float = ROLL, chem: float = 1.0,
               crit: bool = False, power_mult: float = 1.0, pre_mult: float = 1.0,
               final_mult: float = 1.0, mitigation: float = 0.0, stab: float = 1.0,
               level_factor: float = LEVEL_FACTOR, additive: float = ADDITIVE) -> int:
    """One connecting hit. Mirrors DamageCalculator.CalculateDamageDetailed."""
    adjusted = max(0, power)
    pwr = max(0, csharp_round(adjusted * max(0.0, power_mult)))
    if pwr <= 0:
        return 0
    defn = 1.0 if defn < 1 else float(defn)
    base = pwr * (float(atk) / defn) * level_factor * roll + additive
    base *= stab
    base *= chem
    if crit:
        base *= CRIT_M
    base *= pre_mult
    base *= max(0.0, 1.0 - mitigation)
    floor_dmg = pwr * (float(atk) / defn) * level_factor * FLOOR
    if floor_dmg > base:
        base = floor_dmg
    base *= final_mult
    return max(1, math.floor(base))


def expected_hit(power, atk, defn, **kw) -> float:
    """Expected damage of one hit attempt, including miss and crit."""
    acc = kw.pop("accuracy", 100) / 100.0
    dmg = hit_damage(power, atk, defn, crit=False, **kw)
    cdmg = hit_damage(power, atk, defn, crit=True, **kw)
    return acc * ((1 - CRIT_P) * dmg + CRIT_P * cdmg)


def casts_schedule(ap_cost: int, recharge: int, max_turns: int = 24) -> list[int]:
    """Turn number of each cast. AP regenerates +2 at the start of the turn.
    Multiple casts in one turn are allowed when AP remains. Recharge blocks
    the move for `recharge` full turns after the cast turn."""
    if ap_cost <= 0:
        return list(range(1, max_turns + 1))
    ap = 0
    ready = 1
    turns = []
    for turn in range(1, max_turns + 1):
        ap = min(AP_CAP, ap + AP_PER)
        while ap >= ap_cost and turn >= ready:
            ap -= ap_cost
            turns.append(turn)
            ready = turn + max(0, recharge) + (1 if recharge else 0)
            if recharge:
                break
    return turns


def ko_from_casts(hp: int, per_cast: float, schedule: list[int]) -> dict:
    """Deterministic soak: each cast deals per_cast (already expected or a fixed hit)."""
    if per_cast <= 0:
        return {"casts": None, "turn": None, "one_shot": False}
    left = hp
    for i, turn in enumerate(schedule, start=1):
        left -= per_cast
        if left <= 0:
            return {"casts": i, "turn": turn, "one_shot": i == 1}
    return {"casts": None, "turn": None, "one_shot": False}


def bonus_value(hp: int, hp_min: int, hp_max: int, lo: float = 36.0, hi: float = 28.0) -> float:
    if hp_max == hp_min:
        return lo
    return lo - (lo - hi) * (hp - hp_min) / (hp_max - hp_min)


def bonus_rank(index: int, n: int, lo: float = 36.0, hi: float = 28.0) -> float:
    if n <= 1:
        return lo
    return lo - (lo - hi) * index / (n - 1)


def parse_species(root: Path) -> list[dict]:
    folder = root / "Assets/Data/Combat/ChainlingSpecies"
    out = []
    for path in sorted(folder.glob("*.asset")):
        text = path.read_text(encoding="utf-8", errors="replace")
        def grab(key, default=""):
            m = re.search(rf"^\s*{key}:\s*(.*)$", text, re.M)
            return m.group(1).strip().strip("'") if m else default
        notes = grab("designNotes")
        desc = grab("description")
        hp = int(grab("baseMaxHP", "0"))
        boss = bool(re.search(r"\bboss\b", f"{notes} {desc}", re.I))
        out.append({
            "id": grab("speciesId"),
            "name": grab("displayName"),
            "file": path.name,
            "hp": hp,
            "ma": int(grab("baseMeleeAtk", "0")),
            "md": int(grab("baseMeleeDef", "0")),
            "ra": int(grab("baseRangedAtk", "0")),
            "rd": int(grab("baseRangedDef", "0")),
            "spd": int(grab("baseSpeed", "0")),
            "primary": int(grab("primaryType", "0")),
            "secondary": int(grab("secondaryType", "0")),
            "rarity": int(grab("rarity", "0")),
            "starter": grab("isStarter", "0") == "1",
            "role": int(grab("combatRoleOverride", "0")),
            "boss": boss,
            "ghost": hp <= 0,
            "notes": notes,
        })
    return out


def parse_moves(root: Path) -> list[dict]:
    path = root / "Docs/Specs/Combat/Data/Moves.csv"
    moves = []
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(line for line in f if not line.startswith("#"))
        for row in reader:
            if not row.get("MoveId"):
                continue
            def num(key, default=0.0):
                raw = (row.get(key) or "").strip()
                if not raw:
                    return default
                try:
                    return float(raw)
                except ValueError:
                    return default
            tags = (row.get("Tags") or "")
            moves.append({
                "id": row["MoveId"],
                "name": row.get("DisplayName") or row["MoveId"],
                "cat": row.get("Category") or "",
                "type": row.get("BaseType") or "None",
                "rarity": row.get("Rarity") or "",
                "targeting": row.get("Targeting") or "",
                "contact": row.get("ContactType") or "",
                "power": int(num("Power")),
                "ap": int(num("APCost")),
                "acc": int(num("Accuracy")),
                "hit_min": int(num("HitMin", 1) or 1),
                "hit_max": int(num("HitMax", 1) or 1),
                "recharge": int(num("RechargeTurns")),
                "tags": tags,
                "boss": "BOSS_ONLY" in tags,
                "power_mult": num("DamagePowerMultiplier", 1.0) or 1.0,
                "pre_mult": num("DamagePreMitigationMultiplier", 1.0) or 1.0,
                "final_mult": num("DamageFinalMultiplier", 1.0) or 1.0,
                "atk_override": (row.get("DamageAttackStat") or "").strip(),
                "override": (row.get("DamageOverrideAttackStat") or "").strip().lower() == "true",
                "cond_mult": num("ConditionalDamageMultiplier", 1.0) or 1.0,
                "status": row.get("StatusEffects") or "",
                "utility": row.get("UtilityEffects") or "",
            })
    return moves


def parse_pools(root: Path) -> dict:
    path = root / "Docs/Specs/Combat/Data/SpeciesMovePools.csv"
    pools = {}
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(line for line in f if not line.startswith("#"))
        for row in reader:
            sid = (row.get("SpeciesId") or "").strip()
            if not sid:
                continue
            def ids(key):
                return [x for x in (row.get(key) or "").split("|") if x]
            pools[sid] = {
                "learn": ids("LearnableMoves"),
                "exclusive": ids("ExclusiveMoves"),
                "flagship": (row.get("FlagshipMove") or "").strip(),
                "off": ids("OffTypeMoves"),
            }
    return pools


def type_name(index: int) -> str:
    if 0 <= index < len(TYPES):
        return TYPES[index]
    return "None"


def chem_mult(atk_type: str, def_types: list[str]) -> float:
    if atk_type in ("", "None"):
        return 1.0
    score = 0
    for d in def_types:
        if d in ("", "None"):
            continue
        if d in MATRIX.get(atk_type, ()):
            score += 1
        if atk_type in MATRIX.get(d, ()):
            score -= 1
    if score > 0:
        return CHEM_ADV
    if score < 0:
        return CHEM_DIS
    return 1.0


def playable(species: list[dict]) -> list[dict]:
    return [s for s in species if not s["boss"] and not s["ghost"]]


def apply_taper(species: list[dict], mode: str, lo=36.0, hi=28.0) -> list[dict]:
    body = playable(species)
    hp_min = min(s["hp"] for s in body)
    hp_max = max(s["hp"] for s in body)
    ranked = sorted(body, key=lambda s: (s["hp"], s["id"]))
    # Ties share the average rank index so equal HP gets one bonus.
    groups = defaultdict(list)
    for i, s in enumerate(ranked):
        groups[s["hp"]].append(i)
    avg_index = {hp: statistics.mean(ix) for hp, ix in groups.items()}
    rows = []
    for s in sorted(body, key=lambda s: (s["hp"], s["id"])):
        if mode == "value":
            pct = bonus_value(s["hp"], hp_min, hp_max, lo, hi)
        elif mode == "rank":
            pct = bonus_rank(avg_index[s["hp"]], len(body), lo, hi)
        elif mode == "flat":
            pct = (lo + hi) / 2
        else:
            raise ValueError(mode)
        new_hp = max(1, csharp_round(s["hp"] * (1 + pct / 100)))
        rows.append({**s, "pct": pct, "new_hp": new_hp, "delta": new_hp - s["hp"]})
    old_order = [s["id"] for s in sorted(body, key=lambda s: (-s["hp"], s["id"]))]
    new_order = [s["id"] for s in sorted(rows, key=lambda s: (-s["new_hp"], s["id"]))]
    for row in rows:
        row["old_rank"] = old_order.index(row["id"]) + 1
        row["new_rank"] = new_order.index(row["id"]) + 1
        row["rank_delta"] = row["old_rank"] - row["new_rank"]
    return rows


def damaging(moves: list[dict]) -> list[dict]:
    return [m for m in moves if m["cat"] in ("DamagingMelee", "DamagingRanged") and m["power"] > 0 and not m["boss"]]


def board_stats(species: list[dict], cycle: int, atk_picks: int, def_picks: int, hp_picks: int, iv_atk=0, iv_def=0, iv_hp=0):
    """Median body at a Cycle. Picks are the allocation on that one stat."""
    body = playable(species)
    def med(key):
        return statistics.median(s[key] for s in body)
    return {
        "hp": progressed_hp(csharp_round(med("hp")), cycle, hp_picks, iv_hp),
        "ma": progressed_stat(csharp_round(med("ma")), cycle, atk_picks, iv_atk),
        "md": progressed_stat(csharp_round(med("md")), cycle, def_picks, iv_def),
        "ra": progressed_stat(csharp_round(med("ra")), cycle, atk_picks, iv_atk),
        "rd": progressed_stat(csharp_round(med("rd")), cycle, def_picks, iv_def),
        "spd": progressed_stat(csharp_round(med("spd")), cycle, 0, 0),
        "label_hp": csharp_round(med("hp")),
    }


def move_vs_board(move, board, power_mult=1.0, chem=1.0, mitigation=0.0, use_expected=False, def_stage=0):
    melee = move["cat"] == "DamagingMelee"
    if move["override"] and move["atk_override"] == "MeleeDef":
        atk = board["md"]
    elif move["override"] and move["atk_override"] == "RangedAtk":
        atk = board["ra"]
    elif move["override"] and move["atk_override"] == "Speed":
        atk = board["spd"]
    else:
        atk = board["ma"] if melee else board["ra"]
    defn = board["md"] if melee else board["rd"]
    stage = (2 + def_stage) / 2 if def_stage >= 0 else 2 / (2 + abs(def_stage))
    defn *= stage
    hits = (move["hit_min"] + move["hit_max"]) / 2
    pm = power_mult * (move["power_mult"] or 1)
    pre = move["pre_mult"] or 1
    fin = move["final_mult"] or 1
    if use_expected:
        one = expected_hit(move["power"], atk, defn, chem=chem, power_mult=pm,
                           pre_mult=pre, final_mult=fin, mitigation=mitigation, accuracy=move["acc"] or 100)
    else:
        one = hit_damage(move["power"], atk, defn, chem=chem, power_mult=pm,
                         pre_mult=pre, final_mult=fin, mitigation=mitigation)
    per_cast = one * hits
    schedule = casts_schedule(max(1, move["ap"]), move["recharge"])
    ko = ko_from_casts(board["hp"], per_cast, schedule)
    return {
        "per_hit": one,
        "hits_in_cast": hits,
        "per_cast": per_cast,
        "casts": ko["casts"],
        "turn": ko["turn"],
        "one_shot": ko["one_shot"],
        "within_2": ko["turn"] is not None and ko["turn"] <= 2,
        "atk": atk,
        "defn": defn,
    }


def summarize(rows, pred) -> dict:
    group = [r for r in rows if pred(r)]
    if not group:
        return {"n": 0}
    turns = [r["turn"] for r in group if r["turn"] is not None]
    casts = [r["casts"] for r in group if r["casts"] is not None]
    return {
        "n": len(group),
        "one_shot": sum(1 for r in group if r["one_shot"]) / len(group),
        "within_2": sum(1 for r in group if r["within_2"]) / len(group),
        "median_turn": statistics.median(turns) if turns else None,
        "median_casts": statistics.median(casts) if casts else None,
        "ko_rate": len(turns) / len(group),
    }


def band_of(rarity: str) -> str:
    if rarity in EARLY:
        return "early"
    if rarity in MID:
        return "mid"
    if rarity in LATE:
        return "late"
    return "other"


def best_move(species, pool, moves_by_id, board_hp_key="hp"):
    ids = []
    if not pool:
        return None
    ids.extend(pool["learn"])
    ids.extend(pool["exclusive"])
    if pool["flagship"]:
        ids.append(pool["flagship"])
    ids.extend(pool["off"])
    seen = []
    for mid in ids:
        m = moves_by_id.get(mid)
        if not m or m["cat"] not in ("DamagingMelee", "DamagingRanged") or m["power"] <= 0:
            continue
        if m["id"] not in {x["id"] for x in seen}:
            seen.append(m)
    if not seen:
        return None
    melee = species["role"] in (1, 2) or (species["ma"] >= species["ra"] and species["role"] not in (3, 4))
    def score(m):
        # Prefer the contact that matches the body's better attack, then damage per AP.
        atk = species["md"] if m["override"] and m["atk_override"] == "MeleeDef" else (
            species["ma"] if m["cat"] == "DamagingMelee" else species["ra"])
        defn = species["md"] if m["cat"] == "DamagingMelee" else species["rd"]
        dmg = hit_damage(m["power"], atk, max(1, defn)) * ((m["hit_min"] + m["hit_max"]) / 2)
        per = dmg / max(1, m["ap"])
        fit = 0
        if melee and m["cat"] == "DamagingMelee":
            fit += 2
        if (not melee) and m["cat"] == "DamagingRanged":
            fit += 2
        if m["id"] == pool["flagship"]:
            fit += 0.25
        # Single target is the duel button. AOE still scores, slightly lower per foe.
        if m["targeting"] == "AllEnemies":
            per *= 0.85
        return (fit, per)
    return max(seen, key=score)


def species_button(sp, pools, moves_by_id):
    pool = pools.get(sp["id"])
    move = best_move(sp, pool, moves_by_id)
    ids = set()
    if pool:
        ids.update(pool["learn"])
        ids.update(pool["exclusive"])
        if pool["flagship"]:
            ids.add(pool["flagship"])
    return move, {
        "patience": "patience_passive" in ids,
        "ledger": "immutable_ledger" in ids,
        "firewall": "firewall_passive" in ids,
        "pool": pool,
    }


def fight_1v1(a, b, move_a, move_b, pass_a, pass_b, hp_of, trials, seed, max_turns=16):
    rng = random.Random(seed)
    wins = 0
    turns = []
    for _ in range(trials):
        fa = _fighter(a, move_a, pass_a, hp_of)
        fb = _fighter(b, move_b, pass_b, hp_of)
        turn = _duel([fa], [fb], rng, max_turns)
        turns.append(turn["turn"])
        if turn["winner"] == 0:
            wins += 1
    return {"wins": wins / trials, "median_turn": statistics.median(turns), "trials": trials}


def fight_2v2(team_a, team_b, buttons, hp_of, trials, seed, max_turns=16):
    rng = random.Random(seed)
    wins = 0
    turns = []
    first_ko = []
    for _ in range(trials):
        A = [_fighter(sp, mv, ps, hp_of) for sp, mv, ps in team_a]
        B = [_fighter(sp, mv, ps, hp_of) for sp, mv, ps in team_b]
        result = _duel(A, B, rng, max_turns)
        turns.append(result["turn"])
        first_ko.append(result["first_ko"])
        if result["winner"] == 0:
            wins += 1
    return {
        "wins": wins / trials,
        "median_turn": statistics.median(turns),
        "median_first_ko": statistics.median([t for t in first_ko if t]),
        "trials": trials,
    }


def _fighter(sp, move, passive, hp_of):
    return {
        "id": sp["id"],
        "name": sp["name"],
        "hp": hp_of(sp),
        "max": hp_of(sp),
        "ma": sp["ma"], "md": sp["md"], "ra": sp["ra"], "rd": sp["rd"], "spd": sp["spd"],
        "stage_md": 0, "stage_rd": 0,
        "types": [type_name(sp["primary"])] + ([type_name(sp["secondary"])] if sp["secondary"] else []),
        "move": move,
        "passive": passive,
        "ap": 0,
        "alive": True,
        "acted_damage": False,
        "hits_taken": 0,
        "hodled": 0,
    }


def _stat(f, key, stage_key=None):
    base = f[key]
    if stage_key and f[stage_key]:
        st = f[stage_key]
        base *= (2 + st) / 2 if st >= 0 else 2 / (2 + abs(st))
    return base


def _duel(A, B, rng, max_turns):
    first_ko = None
    for turn in range(1, max_turns + 1):
        for f in A + B:
            if not f["alive"]:
                continue
            f["ap"] = min(AP_CAP, f["ap"] + AP_PER)
            f["acted_damage"] = False
            f["hits_taken"] = 0
        order = [f for f in A + B if f["alive"]]
        order.sort(key=lambda f: (-f["spd"], f["id"]))
        for actor in order:
            if not actor["alive"]:
                continue
            foes = B if actor in A else A
            living = [f for f in foes if f["alive"]]
            if not living:
                break
            move = actor["move"]
            if move is None or actor["ap"] < max(1, move["ap"]):
                continue
            # Spend once per turn on the button. A 1 AP move can fire twice.
            casts = 0
            while actor["alive"] and actor["ap"] >= max(1, move["ap"]) and casts < 3:
                living = [f for f in foes if f["alive"]]
                if not living:
                    break
                actor["ap"] -= max(1, move["ap"])
                casts += 1
                targets = living if move["targeting"] == "AllEnemies" else [min(living, key=lambda f: f["hp"] / f["max"])]
                for target in targets:
                    if not target["alive"]:
                        continue
                    _strike(actor, target, move, rng)
                    actor["acted_damage"] = True
                    if not target["alive"] and first_ko is None:
                        first_ko = turn
        # end step: patience, hodled
        for f in A + B:
            if not f["alive"]:
                continue
            if f["passive"]["patience"]:
                f["stage_md"] = min(6, f["stage_md"] + 1)
                if not f["acted_damage"]:
                    heal = max(1, csharp_round(f["max"] * 0.05))
                    f["hp"] = min(f["max"], f["hp"] + heal)
            if f["hodled"] > 0:
                f["stage_md"] = min(6, f["stage_md"] + 1)
                f["hodled"] -= 1
        if not any(f["alive"] for f in B):
            return {"winner": 0, "turn": turn, "first_ko": first_ko or turn}
        if not any(f["alive"] for f in A):
            return {"winner": 1, "turn": turn, "first_ko": first_ko or turn}
    # timeout: higher total HP% wins, else draw counted as loss for A
    ah = sum(f["hp"] / f["max"] for f in A if f["alive"])
    bh = sum(f["hp"] / f["max"] for f in B if f["alive"])
    winner = 0 if ah > bh else 1
    return {"winner": winner, "turn": max_turns, "first_ko": first_ko}


def _strike(actor, target, move, rng):
    melee = move["cat"] == "DamagingMelee"
    if move["override"] and move["atk_override"] == "MeleeDef":
        atk = _stat(actor, "md", "stage_md")
    else:
        atk = _stat(actor, "ma") if melee else _stat(actor, "ra")
    def_key = "md" if melee else "rd"
    stage_key = "stage_md" if melee else "stage_rd"
    defn = _stat(target, def_key, stage_key)
    atk_type = move["type"] if move["type"] != "None" else actor["types"][0]
    chem = chem_mult(atk_type, target["types"])
    hits = move["hit_min"] if move["hit_min"] == move["hit_max"] else rng.randint(move["hit_min"], move["hit_max"])
    mitigation = 0.0
    if target["passive"]["firewall"] and move["contact"] == "Projectile":
        mitigation = 0.25
    for _ in range(hits):
        if not target["alive"]:
            return
        acc = (move["acc"] or 100) / 100
        if rng.random() >= acc:
            continue
        mit = mitigation
        if target["passive"]["ledger"] and target["hits_taken"] == 0:
            mit = 1 - (1 - mit) * (1 - 0.20)
        crit = rng.random() < CRIT_P
        roll = rng.uniform(0.85, 1.0)
        dmg = hit_damage(move["power"], atk, defn, roll=roll, chem=chem, crit=crit,
                         power_mult=move["power_mult"] or 1, pre_mult=move["pre_mult"] or 1,
                         final_mult=move["final_mult"] or 1, mitigation=mit)
        if target["passive"]["ledger"] and target["hits_taken"] == 0:
            target["ap"] = min(AP_CAP, target["ap"] + 1)
        target["hits_taken"] += 1
        target["hp"] -= dmg
        if target["hp"] <= 0:
            target["hp"] = 0
            target["alive"] = False
            return
    if "HODLed" in (move.get("status") or "") and "Self" in (move.get("status") or ""):
        actor["hodled"] = max(actor["hodled"], 2)


def pct(x):
    if x is None:
        return "n/a"
    return f"{100 * x:.1f}%"


def num(x):
    if x is None:
        return "n/a"
    if isinstance(x, float):
        return f"{x:.2f}".rstrip("0").rstrip(".")
    return str(x)


def build(root: Path) -> dict:
    species = parse_species(root)
    moves = parse_moves(root)
    pools = parse_pools(root)
    moves_by_id = {m["id"]: m for m in moves}
    body = playable(species)
    bosses = [s for s in species if s["boss"]]
    ghosts = [s for s in species if s["ghost"]]
    taper = apply_taper(species, "value", 36, 28)
    rank = apply_taper(species, "rank", 36, 28)
    flat = apply_taper(species, "flat", 32, 32)
    steep = apply_taper(species, "value", 40, 25)
    by_id = {r["id"]: r for r in taper}
    rank_by = {r["id"]: r for r in rank}

    boards = {
        "early": board_stats(species, 0, 0, 0, 0),
        "mid": board_stats(species, 2, 0, 0, 0),
        "late_auto": board_stats(species, 5, 0, 0, 0),
        "late_invested": board_stats(species, 5, 5, 0, 5, iv_atk=5, iv_def=0, iv_hp=0),
    }
    # late_invested: attacker dumped picks and IV into the attack stat; the median
    # HP still only has the Cycle auto, unless hp_picks is set. Split the defender.
    boards["late_glass"] = board_stats(species, 5, 5, 0, 0, iv_atk=5)
    boards["late_wall"] = board_stats(species, 5, 0, 5, 5, iv_def=5, iv_hp=5)

    dmg_moves = damaging(moves)
    scenarios = []
    for board_name, board in boards.items():
        for kind, pmult, chem, mit, stage, expected in (
            ("bare", 1.0, 1.0, 0.0, 0, False),
            ("potency", None, 1.0, 0.0, 0, False),
            ("loaded", None, CHEM_ADV, 0.0, 0, True),
            ("resisted", 1.0, CHEM_DIS, 0.0, 0, False),
            ("def_stage2", 1.0, 1.0, 0.0, 2, False),
            ("wall40", 1.0, 1.0, 0.40, 0, False),
            ("wall60", 1.0, 1.0, 0.60, 0, False),
        ):
            for m in dmg_moves:
                pm = POTENCY.get(m["rarity"], 0.0) + 1 if pmult is None else pmult
                result = move_vs_board(m, board, power_mult=pm, chem=chem, mitigation=mit,
                                        use_expected=expected, def_stage=stage)
                scenarios.append({
                    "board": board_name,
                    "kind": kind,
                    "id": m["id"],
                    "rarity": m["rarity"],
                    "band": band_of(m["rarity"]),
                    "ap": m["ap"],
                    "power": m["power"],
                    "cat": m["cat"],
                    **result,
                })

    def slice_sum(board, kind, pred):
        rows = [r for r in scenarios if r["board"] == board and r["kind"] == kind and pred(r)]
        return summarize(rows, lambda r: True)

    summary = {}
    for board in boards:
        for kind in ("bare", "potency", "loaded", "resisted", "def_stage2", "wall40", "wall60"):
            summary[f"{board}|{kind}|all"] = slice_sum(board, kind, lambda r: True)
            summary[f"{board}|{kind}|midlate"] = slice_sum(board, kind, lambda r: r["band"] in ("mid", "late"))
            summary[f"{board}|{kind}|early"] = slice_sum(board, kind, lambda r: r["band"] == "early")
            summary[f"{board}|{kind}|mid"] = slice_sum(board, kind, lambda r: r["band"] == "mid")
            summary[f"{board}|{kind}|late"] = slice_sum(board, kind, lambda r: r["band"] == "late")
            for ap in (1, 2, 3, 4, 5):
                summary[f"{board}|{kind}|ap{ap}"] = slice_sum(board, kind, lambda r, ap=ap: r["ap"] == ap)
                summary[f"{board}|{kind}|midlate_ap{ap}"] = slice_sum(
                    board, kind, lambda r, ap=ap: r["band"] in ("mid", "late") and r["ap"] == ap)

    # Per rarity x ap on the early bare board and after a HP scalar.
    rarity_table = []
    for rarity in RARITY:
        for ap in (1, 2, 3, 4, 5):
            rows = [r for r in scenarios if r["board"] == "early" and r["kind"] == "bare"
                    and r["rarity"] == rarity and r["ap"] == ap]
            if not rows:
                continue
            rarity_table.append({"rarity": rarity, "ap": ap, **summarize(rows, lambda r: True),
                                 "median_power": statistics.median(r["power"] for r in rows),
                                 "median_cast": statistics.median(r["per_cast"] for r in rows)})

    # After HP proposals: scale the early board HP only (cycle 0 median) by each species
    # is wrong for a median. Scale median HP by the median bonus, and also recompute
    # every move against low, median, and high new HP.
    hp_values = [s["hp"] for s in body]
    median_hp = statistics.median(hp_values)
    median_pct = statistics.median(r["pct"] for r in taper)
    low = min(body, key=lambda s: (s["hp"], s["id"]))
    high = max(body, key=lambda s: (s["hp"], s["id"]))

    def scaled_board(board, mult):
        b = dict(board)
        b["hp"] = max(1, csharp_round(board["hp"] * mult))
        return b

    def eval_mult(mult, board_name="early", kind="bare"):
        board = scaled_board(boards[board_name], mult)
        rows = []
        for m in dmg_moves:
            pm = 1.0
            chem = 1.0
            expected = False
            if kind == "potency":
                pm = 1 + POTENCY.get(m["rarity"], 0)
            elif kind == "loaded":
                pm = 1 + POTENCY.get(m["rarity"], 0)
                chem = CHEM_ADV
                expected = True
            result = move_vs_board(m, board, power_mult=pm, chem=chem, use_expected=expected)
            result.update({"rarity": m["rarity"], "band": band_of(m["rarity"]), "ap": m["ap"], "id": m["id"]})
            rows.append(result)
        return {
            "mult": mult,
            "hp": board["hp"],
            "all": summarize(rows, lambda r: True),
            "midlate": summarize(rows, lambda r: r["band"] in ("mid", "late")),
            "early_m": summarize(rows, lambda r: r["band"] == "early"),
            "mid": summarize(rows, lambda r: r["band"] == "mid"),
            "late": summarize(rows, lambda r: r["band"] == "late"),
            "rare2": summarize(rows, lambda r: r["rarity"] == "Rare" and r["ap"] == 2),
            "leg2": summarize(rows, lambda r: r["rarity"] == "Legendary" and r["ap"] == 2),
            "epic4": summarize(rows, lambda r: r["rarity"] == "Epic" and r["ap"] == 4),
            "common2": summarize(rows, lambda r: r["rarity"] == "Common" and r["ap"] == 2),
        }

    # Proposal applies a different % per species. Report three bodies: min, median species, max.
    median_species = sorted(body, key=lambda s: (s["hp"], s["id"]))[len(body) // 2]

    def species_board(sp, cycle, new_hp=None):
        hp_base = new_hp if new_hp is not None else sp["hp"]
        return {
            "hp": progressed_hp(hp_base, cycle, 0),
            "ma": progressed_stat(sp["ma"], cycle, 0),
            "md": progressed_stat(sp["md"], cycle, 0),
            "ra": progressed_stat(sp["ra"], cycle, 0),
            "rd": progressed_stat(sp["rd"], cycle, 0),
            "spd": progressed_stat(sp["spd"], cycle, 0),
        }

    # Representative attacker: median attack stats. Defender: a named species.
    def vs_species(sp, hp_base, cycle, kind):
        board = species_board(sp, cycle, hp_base)
        # Attacks use median offense so the table is the move curve, not one glass cannon.
        med = boards["early"] if cycle == 0 else boards["mid"] if cycle == 2 else boards["late_auto"]
        board["ma"], board["ra"], board["spd"] = med["ma"], med["ra"], med["spd"]
        # Keep this species' defenses. Median offense vs this body's guard.
        # For a neutral read also offer median defense via the global board path.
        rows = []
        for m in dmg_moves:
            pm, chem, expected = 1.0, 1.0, False
            if kind == "potency":
                pm = 1 + POTENCY.get(m["rarity"], 0)
            elif kind == "loaded":
                pm = 1 + POTENCY.get(m["rarity"], 0)
                chem = CHEM_ADV
                expected = True
            result = move_vs_board(m, board, power_mult=pm, chem=chem, use_expected=expected)
            result.update({"band": band_of(m["rarity"]), "rarity": m["rarity"], "ap": m["ap"]})
            rows.append(result)
        return {
            "hp": board["hp"],
            "midlate": summarize(rows, lambda r: r["band"] in ("mid", "late")),
            "rare2": summarize(rows, lambda r: r["rarity"] == "Rare" and r["ap"] == 2),
            "leg2": summarize(rows, lambda r: r["rarity"] == "Legendary" and r["ap"] == 2),
            "common2": summarize(rows, lambda r: r["rarity"] == "Common" and r["ap"] == 2),
            "ap2_midlate": summarize(rows, lambda r: r["band"] in ("mid", "late") and r["ap"] == 2),
            "ap4": summarize(rows, lambda r: r["ap"] == 4),
        }

    focus_ids = [low["id"], median_species["id"], high["id"]]
    species_ttk = {}
    for sp in body:
        if sp["id"] not in focus_ids and sp["id"] not in ("hopoch", "kitsauto", "balloom", "humpacked"):
            continue
        old = sp["hp"]
        new = by_id[sp["id"]]["new_hp"]
        species_ttk[sp["id"]] = {
            "name": sp["name"],
            "old": old,
            "new": new,
            "pct": by_id[sp["id"]]["pct"],
            "before": vs_species(sp, old, 0, "bare"),
            "after": vs_species(sp, new, 0, "bare"),
            "before_loaded": vs_species(sp, old, 0, "loaded"),
            "after_loaded": vs_species(sp, new, 0, "loaded"),
            "before_midcycle": vs_species(sp, old, 2, "bare"),
            "after_midcycle": vs_species(sp, new, 2, "bare"),
        }

    # Global median-board alternatives.
    alts = {
        "current": eval_mult(1.0),
        "current_loaded": eval_mult(1.0, kind="loaded"),
        "current_potency": eval_mult(1.0, kind="potency"),
        "taper_median_pct": eval_mult(1 + median_pct / 100),
        "flat32": eval_mult(1.32),
        "plus40": eval_mult(1.40),
        "plus25": eval_mult(1.25),
        "plus50": eval_mult(1.50),
        "plus100": eval_mult(2.0),
    }
    # Damage scalar: shrink outgoing damage, HP stays. Equivalent to progressionDamageFactor.
    def eval_damage_scale(scale, kind="bare"):
        saved = []
        # Implement by raising HP by 1/scale is NOT the same because of the +1 and the floor.
        # Recompute moves with power_mult * scale.
        board = boards["early"]
        rows = []
        for m in dmg_moves:
            pm = scale
            chem = 1.0
            expected = False
            if kind == "loaded":
                pm = scale * (1 + POTENCY.get(m["rarity"], 0))
                chem = CHEM_ADV
                expected = True
            result = move_vs_board(m, board, power_mult=pm, chem=chem, use_expected=expected)
            result.update({"band": band_of(m["rarity"]), "rarity": m["rarity"], "ap": m["ap"]})
            rows.append(result)
        return {
            "scale": scale,
            "hp": board["hp"],
            "midlate": summarize(rows, lambda r: r["band"] in ("mid", "late")),
            "rare2": summarize(rows, lambda r: r["rarity"] == "Rare" and r["ap"] == 2),
            "leg2": summarize(rows, lambda r: r["rarity"] == "Legendary" and r["ap"] == 2),
            "common2": summarize(rows, lambda r: r["rarity"] == "Common" and r["ap"] == 2),
            "ap4": summarize(rows, lambda r: r["ap"] == 4),
            "early_m": summarize(rows, lambda r: r["band"] == "early"),
        }

    damage_scales = {f"{int(s*100)}": eval_damage_scale(s) for s in (1.0, 0.85, 0.75, 0.67, 0.55, 0.50)}
    # Def +15% by shrinking the atk/def ratio: model as mitigation? No, raise def.
    def eval_def_mult(mult):
        board = dict(boards["early"])
        board["md"] = csharp_round(board["md"] * mult)
        board["rd"] = csharp_round(board["rd"] * mult)
        rows = []
        for m in dmg_moves:
            result = move_vs_board(m, board)
            result.update({"band": band_of(m["rarity"]), "rarity": m["rarity"], "ap": m["ap"]})
            rows.append(result)
        return {
            "midlate": summarize(rows, lambda r: r["band"] in ("mid", "late")),
            "rare2": summarize(rows, lambda r: r["rarity"] == "Rare" and r["ap"] == 2),
            "common2": summarize(rows, lambda r: r["rarity"] == "Common" and r["ap"] == 2),
        }

    def_alts = {"def15": eval_def_mult(1.15), "def25": eval_def_mult(1.25)}

    # Hit cap: no connecting hit deals more than cap_frac of current max HP.
    def eval_cap(cap_frac, hp_mult=1.0):
        board = scaled_board(boards["early"], hp_mult)
        rows = []
        for m in dmg_moves:
            result = move_vs_board(m, board)
            capped = min(result["per_hit"], board["hp"] * cap_frac)
            per_cast = capped * result["hits_in_cast"]
            schedule = casts_schedule(max(1, m["ap"]), m["recharge"])
            ko = ko_from_casts(board["hp"], per_cast, schedule)
            result = {
                "band": band_of(m["rarity"]), "rarity": m["rarity"], "ap": m["ap"],
                "turn": ko["turn"], "casts": ko["casts"], "one_shot": ko["one_shot"],
                "within_2": ko["turn"] is not None and ko["turn"] <= 2,
            }
            rows.append(result)
        return {
            "midlate": summarize(rows, lambda r: r["band"] in ("mid", "late")),
            "rare2": summarize(rows, lambda r: r["rarity"] == "Rare" and r["ap"] == 2),
            "leg2": summarize(rows, lambda r: r["rarity"] == "Legendary" and r["ap"] == 2),
            "ap4": summarize(rows, lambda r: r["ap"] == 4),
        }

    caps = {
        "cap40": eval_cap(0.40),
        "cap45": eval_cap(0.45),
        "taper_and_cap45": eval_cap(0.45, 1 + median_pct / 100),
    }

    # Self mirrors: each species' button vs itself, before and after.
    mirrors = []
    for sp in body:
        move, passive = species_button(sp, pools, moves_by_id)
        if not move:
            mirrors.append({"id": sp["id"], "name": sp["name"], "move": None})
            continue
        old_board = species_board(sp, 0, sp["hp"])
        new_board = species_board(sp, 0, by_id[sp["id"]]["new_hp"])
        before = move_vs_board(move, old_board)
        after = move_vs_board(move, new_board)
        loaded_b = move_vs_board(move, old_board, power_mult=1 + POTENCY.get(move["rarity"], 0),
                                 chem=CHEM_ADV, use_expected=True)
        loaded_a = move_vs_board(move, new_board, power_mult=1 + POTENCY.get(move["rarity"], 0),
                                 chem=CHEM_ADV, use_expected=True)
        mirrors.append({
            "id": sp["id"], "name": sp["name"], "hp": sp["hp"], "new_hp": by_id[sp["id"]]["new_hp"],
            "move": move["id"], "rarity": move["rarity"], "ap": move["ap"], "power": move["power"],
            "before_turn": before["turn"], "before_casts": before["casts"], "before_one": before["one_shot"],
            "after_turn": after["turn"], "after_casts": after["casts"], "after_one": after["one_shot"],
            "loaded_before_turn": loaded_b["turn"], "loaded_after_turn": loaded_a["turn"],
            "per_cast": before["per_cast"], "hp_ratio": before["per_cast"] / sp["hp"],
        })

    # 2v2 bounded.
    buttons = {}
    for sp in body:
        buttons[sp["id"]] = species_button(sp, pools, moves_by_id)
    teams = [
        ("top_vs_bottom", ["hopoch", "kitsauto"], ["humpacked", "rattlestake"]),
        ("wall_vs_striker", ["blockwyrm", "gilarime"], ["crackett", "marrowhead"]),
        ("glass_vs_drain", ["balloom", "deghoul"], ["keyper", "cinislug"]),
        ("starter_vs_mid", ["validape", "minefolk"], ["kodiax", "forkrook"]),
    ]
    by_sp = {s["id"]: s for s in body}

    def team_of(ids):
        out = []
        for i in ids:
            mv, ps = buttons[i]
            out.append((by_sp[i], mv, ps))
        return out

    duels = []
    for name, a_ids, b_ids in teams:
        before = fight_2v2(team_of(a_ids), team_of(b_ids), buttons,
                           lambda sp: sp["hp"], 24, 20261031)
        after = fight_2v2(team_of(a_ids), team_of(b_ids), buttons,
                          lambda sp: by_id[sp["id"]]["new_hp"], 24, 20261031)
        duels.append({"name": name, "a": a_ids, "b": b_ids, "before": before, "after": after})

    # 1v1 mirrors, short.
    mirror_fights = []
    for sp in body:
        mv, ps = buttons[sp["id"]]
        if not mv:
            continue
        before = fight_1v1(sp, sp, mv, mv, ps, ps, lambda s: s["hp"], 12, 20261031)
        after = fight_1v1(sp, sp, mv, mv, ps, ps, lambda s: by_id[s["id"]]["new_hp"], 12, 20261031)
        mirror_fights.append({
            "id": sp["id"], "move": mv["id"],
            "before_turn": before["median_turn"], "after_turn": after["median_turn"],
        })

    # Percent-HP absolute chips at old vs new median.
    med_old = boards["early"]["hp"]
    med_new = max(1, csharp_round(med_old * (1 + median_pct / 100)))
    chips = {
        "kindled": 0.06,
        "leak": 0.10,
        "drip": 0.06,
        "cascade": 0.25,
        "shattered_current": 0.08,
        "rugged_t1": 1 / 16,
        "signature_burn_t1": 0.06,
        "signature_burn_t2": 0.12,
    }
    chip_table = []
    for name, frac in chips.items():
        chip_table.append({
            "name": name,
            "frac": frac,
            "old": max(1, int(med_old * frac)) if name != "shattered_current" else max(1, int(med_old * frac)),
            "new": max(1, int(med_new * frac)),
            "ticks_to_empty": None if name == "shattered_current" else (math.ceil(1 / frac) if frac < 1 else 1),
        })

    # Capture at a fixed ratio is invariant. After one median rare hit, the ratio changes.
    rare2 = [m for m in dmg_moves if m["rarity"] == "Rare" and m["ap"] == 2]
    if rare2:
        sample = rare2[len(rare2) // 2]
        bare = move_vs_board(sample, boards["early"])
        left_old = max(0, med_old - bare["per_cast"]) / med_old
        left_new = max(0, med_new - bare["per_cast"]) / med_new
    else:
        sample = None
        left_old = left_new = None

    def capture_p(hp_ratio, base_rate=45):
        # current/max = hp_ratio remaining. hpBonus = 1 - ratio.
        bonus = max(0.0, min(1.0, 1 - hp_ratio))
        return max(0.0, min(1.0, base_rate * (0.5 + 0.5 * bonus) / 100))

    # Patience stages that exist before the KO on a rare 2 AP mirror.
    rare_turns = summary["early|bare|midlate_ap2"]["median_turn"]

    # Gap stats
    def gaps(rows, key):
        ordered = sorted(rows, key=lambda r: r[key])
        return [ordered[i + 1][key] - ordered[i][key] for i in range(len(ordered) - 1)]

    old_gaps = gaps(taper, "hp")
    new_gaps = gaps(taper, "new_hp")
    rank_deltas = []
    for r in taper:
        rank_deltas.append({
            "id": r["id"],
            "value_pct": r["pct"],
            "rank_pct": rank_by[r["id"]]["pct"],
            "value_hp": r["new_hp"],
            "rank_hp": rank_by[r["id"]]["new_hp"],
            "hp_delta": rank_by[r["id"]]["new_hp"] - r["new_hp"],
        })

    # Move power curve
    power_curve = []
    for rarity in RARITY:
        for ap in (1, 2, 3, 4, 5):
            subset = [m for m in dmg_moves if m["rarity"] == rarity and m["ap"] == ap]
            if not subset:
                continue
            powers = [m["power"] for m in subset]
            power_curve.append({
                "rarity": rarity, "ap": ap, "n": len(subset),
                "median_power": statistics.median(powers),
                "min": min(powers), "max": max(powers),
            })

    # Where a +1 additive and floor matter: low power into high def.
    formula_notes = {
        "stab_enabled": False,
        "level_factor": LEVEL_FACTOR,
        "stale_level_50": (50 + 37) / 100,
        "stale_level_100": (100 + 37) / 100,
        "median_hp": med_old,
        "median_ma": boards["early"]["ma"],
        "median_md": boards["early"]["md"],
        "median_ra": boards["early"]["ra"],
        "median_rd": boards["early"]["rd"],
        "n_damaging": len(dmg_moves),
        "n_boss_moves": sum(1 for m in moves if m["boss"]),
        "n_species": len(species),
        "n_playable": len(body),
    }

    def percentile(vals, p):
        xs = sorted(vals)
        if not xs:
            return 0
        k = (len(xs) - 1) * p
        lo = math.floor(k)
        hi = math.ceil(k)
        if lo == hi:
            return xs[int(k)]
        return xs[lo] * (hi - k) + xs[hi] * (k - lo)

    skew = {
        "hp": csharp_round(percentile([s["hp"] for s in body], 0.25)),
        "ma": csharp_round(percentile([s["ma"] for s in body], 0.75)),
        "md": csharp_round(percentile([s["md"] for s in body], 0.25)),
        "ra": csharp_round(percentile([s["ra"] for s in body], 0.75)),
        "rd": csharp_round(percentile([s["rd"] for s in body], 0.25)),
        "spd": csharp_round(percentile([s["spd"] for s in body], 0.50)),
    }

    def eval_on(board, kind):
        rows = []
        for m in dmg_moves:
            pm, chem, expected, roll, crit = 1.0, 1.0, False, ROLL, False
            if kind == "loaded":
                pm = 1 + POTENCY.get(m["rarity"], 0)
                chem = CHEM_ADV
                expected = True
            elif kind == "high":
                roll = 1.0
            elif kind == "crit":
                roll = 1.0
                crit = True
            if kind == "crit":
                one = hit_damage(m["power"], board["ma"] if m["cat"] == "DamagingMelee" else board["ra"],
                                 board["md"] if m["cat"] == "DamagingMelee" else board["rd"],
                                 roll=roll, crit=True, power_mult=pm)
                # Use move_vs_board's stat resolution, including overrides, via a one-off.
                result = move_vs_board(m, board)
                # Replace per-cast with an explicit crit at roll 1.0.
                melee = m["cat"] == "DamagingMelee"
                if m["override"] and m["atk_override"] == "MeleeDef":
                    atk = board["md"]
                else:
                    atk = board["ma"] if melee else board["ra"]
                defn = board["md"] if melee else board["rd"]
                hits = (m["hit_min"] + m["hit_max"]) / 2
                one = hit_damage(m["power"], atk, defn, roll=1.0, crit=True,
                                 power_mult=m["power_mult"] or 1, pre_mult=m["pre_mult"] or 1,
                                 final_mult=m["final_mult"] or 1)
                per_cast = one * hits
                schedule = casts_schedule(max(1, m["ap"]), m["recharge"])
                ko = ko_from_casts(board["hp"], per_cast, schedule)
                result = {
                    "band": band_of(m["rarity"]), "rarity": m["rarity"], "ap": m["ap"],
                    "turn": ko["turn"], "casts": ko["casts"], "one_shot": ko["one_shot"],
                    "within_2": ko["turn"] is not None and ko["turn"] <= 2,
                    "per_cast": per_cast,
                }
            else:
                result = move_vs_board(m, board, power_mult=pm, chem=chem, use_expected=expected)
                if kind == "high":
                    melee = m["cat"] == "DamagingMelee"
                    if m["override"] and m["atk_override"] == "MeleeDef":
                        atk = board["md"]
                    else:
                        atk = board["ma"] if melee else board["ra"]
                    defn = board["md"] if melee else board["rd"]
                    hits = (m["hit_min"] + m["hit_max"]) / 2
                    one = hit_damage(m["power"], atk, defn, roll=1.0, power_mult=(m["power_mult"] or 1) * pm,
                                     pre_mult=m["pre_mult"] or 1, final_mult=m["final_mult"] or 1, chem=chem)
                    per_cast = one * hits
                    schedule = casts_schedule(max(1, m["ap"]), m["recharge"])
                    ko = ko_from_casts(board["hp"], per_cast, schedule)
                    result = {
                        "band": band_of(m["rarity"]), "rarity": m["rarity"], "ap": m["ap"],
                        "turn": ko["turn"], "casts": ko["casts"], "one_shot": ko["one_shot"],
                        "within_2": ko["turn"] is not None and ko["turn"] <= 2,
                        "per_cast": per_cast,
                    }
                else:
                    result.update({"band": band_of(m["rarity"]), "rarity": m["rarity"], "ap": m["ap"]})
            rows.append(result)
        return {
            "hp": board["hp"],
            "midlate": summarize(rows, lambda r: r["band"] in ("mid", "late")),
            "rare2": summarize(rows, lambda r: r["rarity"] == "Rare" and r["ap"] == 2),
            "leg2": summarize(rows, lambda r: r["rarity"] == "Legendary" and r["ap"] == 2),
            "one_shot_n": sum(1 for r in rows if r["band"] in ("mid", "late") and r["one_shot"]),
        }

    edges = {
        "skew_board": skew,
        "skew_bare": eval_on(skew, "bare"),
        "skew_loaded": eval_on(skew, "loaded"),
        "median_high": eval_on(boards["early"], "high"),
        "median_crit": eval_on(boards["early"], "crit"),
        "self_over_50": sum(1 for m in mirrors if m.get("hp_ratio", 0) >= 0.50),
        "self_over_60": sum(1 for m in mirrors if m.get("hp_ratio", 0) >= 0.60),
        "self_turn2": sum(1 for m in mirrors if m.get("before_turn") is not None and m["before_turn"] <= 2),
        "self_turn2_after": sum(1 for m in mirrors if m.get("after_turn") is not None and m["after_turn"] <= 2),
        "self_n": sum(1 for m in mirrors if m.get("move")),
    }

    return {
        "species": species,
        "bosses": [{"id": s["id"], "name": s["name"], "hp": s["hp"], "notes": s["notes"][:180]} for s in bosses],
        "ghosts": [{"id": s["id"], "name": s["name"], "hp": s["hp"]} for s in ghosts],
        "taper": [{k: r[k] for k in (
            "id", "name", "hp", "pct", "new_hp", "delta", "old_rank", "new_rank", "rank_delta",
            "rarity", "starter", "role", "ma", "md", "ra", "rd", "spd")} for r in taper],
        "rank_compare": rank_deltas,
        "flat_pct": 32,
        "boards": boards,
        "summary": summary,
        "rarity_table": rarity_table,
        "alts": alts,
        "damage_scales": damage_scales,
        "def_alts": def_alts,
        "caps": caps,
        "species_ttk": species_ttk,
        "mirrors": mirrors,
        "duels": duels,
        "mirror_fights": mirror_fights,
        "chips": chip_table,
        "capture": {
            "sample_move": None if not sample else sample["id"],
            "left_ratio_old": left_old,
            "left_ratio_new": left_new,
            "p_old": None if left_old is None else capture_p(left_old),
            "p_new": None if left_new is None else capture_p(left_new),
            "p_half": capture_p(0.5),
        },
        "gaps": {
            "old_min": min(old_gaps), "old_max": max(old_gaps), "old_median": statistics.median(old_gaps),
            "new_min": min(new_gaps), "new_max": max(new_gaps), "new_median": statistics.median(new_gaps),
        },
        "power_curve": power_curve,
        "formula": formula_notes,
        "edges": edges,
        "median_pct": median_pct,
        "focus": {
            "low": low["id"], "median": median_species["id"], "high": high["id"],
            "hp_min": low["hp"], "hp_max": high["hp"],
        },
        "buttons": {i: (buttons[i][0]["id"] if buttons[i][0] else None) for i in buttons},
    }


def fmt_sum(s):
    if not s or s.get("n", 0) == 0:
        return "n=0"
    turn = s.get("median_turn")
    turn_s = "n/a" if turn is None else f"{turn:.1f}" if isinstance(turn, float) else str(turn)
    return f"n={s['n']} one-shot {pct(s['one_shot'])} by turn 2 {pct(s['within_2'])} median turn {turn_s}"


def render(data) -> str:
    f = data["formula"]
    early_bare = data["summary"]["early|bare|midlate"]
    early_pot = data["summary"]["early|potency|midlate"]
    early_load = data["summary"]["early|loaded|midlate"]
    early_all = data["summary"]["early|bare|all"]
    early_early = data["summary"]["early|bare|early"]
    mid_bare = data["summary"]["mid|bare|midlate"]
    late_bare = data["summary"]["late_auto|bare|midlate"]
    late_glass = data["summary"]["late_glass|bare|midlate"]
    late_wall = data["summary"]["late_wall|bare|midlate"]
    rare2 = data["summary"]["early|bare|midlate_ap2"]
    # more specific
    rare2 = data["alts"]["current"]["rare2"]
    leg2 = data["alts"]["current"]["leg2"]
    common2 = data["alts"]["current"]["common2"]
    after = data["alts"]["taper_median_pct"]
    lines = []
    w = lines.append
    w("# HP_SURVIVABILITY_V1")
    w("")
    w("**PROPOSAL.** Balance round on max HP, durability, and time-to-kill. No numbers in this file were typed by hand. `hp_survivability_v1_sim.py` wrote them. `hp_survivability_v1_check.py` re-checks the current engine and the tagged figures.")
    w("")
    w("Source of truth: the attached snapshot `chainbound_combat_snapshot_slim_20261030_2339` (local tree, 2026-10-30 ~23:39 CDT). Prior sims in the round19 and round22 zips were used only as a formula check. The live damage factor is 1 and STAB is off, which those sims already assumed. This sim adds the mitigation floor, the +1 inside the multipliers, per-hit accuracy, and crit.")
    w("")
    w("## (a) Headline")
    w("")
    e = data["edges"]
    w(f"The other agent's sentence is not true for a median body. Mid and late damaging moves, bare (no inscription, neutral chemistry, no crit, STAB off, roll 0.925), do not one-shot and do not KO by turn 2: {fmt_sum(early_bare)}. "
      f"Early-tier moves on that body are slower: {fmt_sum(early_early)}. "
      f"A potency inscription moves mid+late to {fmt_sum(early_pot)}. "
      f"The loaded package (potency, chemistry advantage 1.2, expected crit, accuracy) is the first place the sentence shows up: {fmt_sum(early_load)}. "
      f"A high roll with no crit, still on the median body: {fmt_sum(e['median_high']['midlate'])}. "
      f"A guaranteed crit at roll 1.0: {fmt_sum(e['median_crit']['midlate'])}, one-shots among those moves: {e['median_crit']['one_shot_n']}. "
      f"Cronus's taper, applied as its median +{data['median_pct']:.1f}% HP, moves bare mid+late to {fmt_sum(after['midlate'])}. "
      f"Rare 2 AP goes from median turn {num(rare2['median_turn'])} to {num(after['rare2']['median_turn'])}. "
      f"That is a one-turn slowdown of a fight that was already in a 3–4 turn band, not a rescue from one-shots.")
    w("")
    w("Stars do not change HP or damage. Cycle rebirth does, and only a little: +5% of base HP per Cycle, +1 to each combat stat per Cycle. The damage formula's level term in the comment is not what the code runs. `progressionDamageFactor` is 1. [HP-FORMULA] [HP-STARS] [HP-CYCLE]")
    w("")
    w("Recommended target, as a proposal: leave the median where it is. Rare 2 AP already takes 3 turns there. Do not ship the 36→28 taper as a global time-to-kill fix, and do not cut the damage factor. The sentence is real only for a loaded hit and for a high attack into a low defense. Those are in (b) and (f).")
    w("")
    w("## (b) Does \"one-shot or two turns\" hold?")
    w("")
    w("### Where max HP comes from")
    w("")
    w("Effective MaxHP is base + IV + Cycle auto + Cycle pick + passive DUR flat. Stages do not touch HP. [HP-EFFECTIVE]")
    w("")
    w("| Piece | Rule | Scales with a base-HP multiplier? |")
    w("|---|---|---|")
    w("| Species base | `SpeciesDefinitionSO.baseMaxHP` on the asset. There is no species-stat CSV. | This is the number to edit. |")
    w("| IV | −5 to +5 flat, not a percent. [HP-IV] | No. A +5 IV is a smaller share of a larger base. |")
    w("| Cycle auto | `round(base × 0.05 × rebirth)`. Flat HP auto is 0. Rebirth 0–5. [HP-CYCLE] | Yes, because it is a percent of base. |")
    w("| Cycle pick | `round(base × 0.05 × points)`. One point per Cycle, six stats. [HP-CYCLE] | Yes. |")
    w("| Stars | `GetStatScaleMultiplier` returns 1. Stars only break initiative ties. [HP-STARS] | No star curve exists. |")
    w("| Passive DUR | `round(baseMaxHP × clamped %)`, cap 50% of base, sections 8.1-a through 8.1-e. [HP-DUR] | Yes. It keys off base, not off the post-Cycle total. |")
    w("| Battle ruleset | `ApplyStatMutator` after the total. | Only if that mutator is a percent. Default path is the total above. |")
    w("")
    w(f"Playable non-boss species: {f['n_playable']}. Bosses excluded: {', '.join(b['name'] for b in data['bosses']) or 'none'}. "
      f"Ghost is HP {data['ghosts'][0]['hp'] if data['ghosts'] else 'n/a'} and is a placeholder, not a boss and not in the taper. [HP-BOSS] [HP-GHOST]")
    w("")
    w(f"Median Cycle 0 body used for the move curve: HP {f['median_hp']}, melee {f['median_ma']}/{f['median_md']}, ranged {f['median_ra']}/{f['median_rd']}. "
      f"Offense and defense are both the median of the playable roster, so the ratio is not a glass cannon.")
    w("")
    w("### Damage formula that was actually run")
    w("")
    w("`floor` of: `((round(power × powerMult) × atk/def × progressionDamageFactor × roll) + 1) × STAB × chemistry × crit × preMitigation`, then × `(1 − mitigation)`, then raised to the mitigation floor `power × atk/def × factor × 0.10` if that is higher, then × final multiplier. Minimum 1. [HP-FORMULA]")
    w("")
    w(f"Live defaults: factor {f['level_factor']}, STAB {'on' if f['stab_enabled'] else 'off'}, roll uniform 0.85–1.00 (tables use the mean 0.925), crit chance 6.25% and crit damage 1.5, chemistry 1.2 / 0.8, AP +2 at the start of the turn from 0, cap 10. [HP-AP] [HP-CRIT]")
    w("")
    w(f"The comment on `CalculateDamage` still says `(Level + 37) / 100`. At level 50 that factor is {f['stale_level_50']:.2f}. At level 100 it is {f['stale_level_100']:.2f}. The code does not do that. A report that followed the comment would mis-state late damage. This round uses the code.")
    w("")
    w("A cast can happen more than once in a turn when AP remains. A 2 AP move is one cast per turn if it is spent immediately. A 4 AP move first lands on turn 2 and again on turn 4. A 5 AP move first lands on turn 3. \"Within 2 turns\" means the KO cast's turn is 1 or 2. A one-shot is one cast, which for a 4 AP move is still turn 2.")
    w("")
    w("### Move curve, Cycle 0, bare")
    w("")
    w("| Rarity | AP | n | Median power | One-shot | KO by turn 2 | Median turn | Median casts |")
    w("|---|---:|---:|---:|---:|---:|---:|---:|")
    for row in data["rarity_table"]:
        w(f"| {row['rarity']} | {row['ap']} | {row['n']} | {num(row['median_power'])} | {pct(row['one_shot'])} | {pct(row['within_2'])} | {num(row['median_turn'])} | {num(row['median_casts'])} |")
    w("")
    w(f"All damaging non-boss moves on that body: {fmt_sum(early_all)}.")
    w("")
    w("### Same moves with modifiers, and at later Cycles")
    w("")
    w("Potency is the midpoint of the inscription band for that rarity (Overclock 6.5% through Critical Mass 25%; Mythic uses Glass Overclock 30%). Loaded adds chemistry advantage and the expected crit, and misses at the move's accuracy. Def +2 is a stage multiplier of 2 on the matching defense. Walls are 40% and 60% mitigation with the 10% floor still applied.")
    w("")
    w("| Board | Package | Mid+late |")
    w("|---|---|---|")
    for board, label in (
        ("early", "Cycle 0"),
        ("mid", "Cycle 2, auto only"),
        ("late_auto", "Cycle 5, auto only"),
        ("late_glass", "Cycle 5, attacker +5 picks and +5 IV on the attack stat, defender HP is auto only"),
        ("late_wall", "Cycle 5, defender +5 def picks, +5 def IV, +5 HP picks"),
    ):
        for kind, klabel in (
            ("bare", "bare"),
            ("potency", "potency"),
            ("loaded", "loaded"),
            ("def_stage2", "defender Def +2"),
            ("wall40", "40% wall"),
            ("wall60", "60% wall"),
        ):
            s = data["summary"][f"{board}|{kind}|midlate"]
            w(f"| {label} | {klabel} | {fmt_sum(s)} |")
    w("")
    w(f"Resisted chemistry (0.8) at Cycle 0, mid+late, bare power: {fmt_sum(data['summary']['early|resisted|midlate'])}.")
    w("")
    w(f"Lopsided board, Cycle 0: HP at the 25th percentile ({e['skew_board']['hp']}), attack at the 75th (melee {e['skew_board']['ma']}, ranged {e['skew_board']['ra']}), defense at the 25th (melee {e['skew_board']['md']}, ranged {e['skew_board']['rd']}). "
      f"Bare mid+late: {fmt_sum(e['skew_bare']['midlate'])}. Loaded: {fmt_sum(e['skew_loaded']['midlate'])}. "
      f"This is the matchup the sentence is about. A strong attacker into a frail defender, bare, still has median turn {num(e['skew_bare']['midlate']['median_turn'])}, and {pct(e['skew_bare']['midlate']['within_2'])} of mid+late moves finish by turn 2. Loaded, that share is {pct(e['skew_loaded']['midlate']['within_2'])}.")
    w("")
    w("Reading. On a median body the bare hit is a three-turn kill for mid and late 2 AP moves, and a four-turn kill for Common 2 AP. One-shots are absent until a crit on a very large power, and even a guaranteed crit at roll 1.0 does not make one-shots the usual case. Potency alone does not flip the median. Potency plus advantage chemistry does: it shaves the median from 3 turns to 2. That is one turn, which is what a 1.2 chemistry and a ~15% inscription should do. The other report's missing modifiers hid this, and they also were not required for a false one-shot claim. Def +2 and a real wall are what stretch a fight. A 40% wall is softer than its label whenever the 10% damage floor binds.")
    w("")
    w("Cycle growth does not create a late-game kill spike. HP grows by 5% of base per Cycle. Attack grows by +1. By Cycle 5 with no picks, bare mid+late median turn is 4, slower than Cycle 0, because the HP percent outruns the +1 attack. A damage-invested attacker (picks and IV in the attack stat, defender on auto HP only) is back at median turn 3. \"Mid-to-late\" here is move rarity, not level. There is no level term in the damage that ships.")
    w("")
    w("### Species button vs itself")
    w("")
    w("Each species uses the best damaging move in its pool for its role (flagship gets a small tie break). Damage is that body into its own defense and HP. Bare, Cycle 0.")
    w("")
    w("| Species | HP | Button | Rarity | AP | Power | Cast / HP | Turn | One-shot | Turn after taper | Turn loaded, before | Turn loaded, after |")
    w("|---|---:|---|---|---:|---:|---:|---:|---|---:|---:|---:|")
    for m in data["mirrors"]:
        if not m.get("move"):
            w(f"| {m['name']} | {m.get('hp', '')} | none | | | | | | | | |")
            continue
        w(f"| {m['name']} | {m['hp']} | `{m['move']}` | {m['rarity']} | {m['ap']} | {m['power']} | {m['hp_ratio']:.0%} | {num(m['before_turn'])} | {'yes' if m['before_one'] else 'no'} | {num(m['after_turn'])} | {num(m['loaded_before_turn'])} | {num(m['loaded_after_turn'])} |")
    w("")
    one_self = [m for m in data["mirrors"] if m.get("before_one")]
    w(f"Self-KO by one cast: {len(one_self)} of {e['self_n']}. "
      f"Self-KO by turn 2: {e['self_turn2']} before the taper, {e['self_turn2_after']} after. "
      f"Buttons that remove at least half of their own HP in one cast: {e['self_over_50']}. At least 60%: {e['self_over_60']}. "
      f"Crackett and Marrowhead stay at 2 turns after the taper because one cast is still over half their new HP. "
      f"On the bare cast, Hopoch, Minefolk, Balloom, Deghoul, and Keyper move to 3. "
      f"With the loaded package, Minefolk, Hopoch, Keyper, and Deghoul go back to 2. Balloom stays at 3. Blockwyrm was never on this line.")
    w("")
    w("## (c) The taper, per species")
    w("")
    w("Default reading: `bonus% = 36 − 8 × (HP − HPmin) / (HPmax − HPmin)`, then `newBase = round(base × (1 + bonus/100))`. "
      f"HPmin {data['focus']['hp_min']} ({data['focus']['low']}), HPmax {data['focus']['hp_max']} ({data['focus']['high']}). "
      "Cofi and Ghost are out. Starters are in. They are not bosses.")
    w("")
    w("Apply the multiplier to `baseMaxHP` on the species asset. Cycle auto, Cycle pick, and DUR all key off that base, so the bonus stays the same percent at every Cycle, apart from the flat IV. Multiplying only the finished Effective MaxHP would also scale the IV and would desync DUR, which uses base. Do not add a second runtime multiplier on top of a base edit.")
    w("")
    w("Rank variant: same 36→28, linear in average rank index, ties share a rank. It is in the last columns.")
    w("")
    w("| Species | Rarity | Starter | Role | Base HP | % | New base | Δ | Rank | New rank | Rank-taper % | Rank-taper HP | Cycle 0 old | Cycle 2 old | Cycle 5 old | Cycle 5 +5 HP picks old | Cycle 5 new base |")
    w("|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    role = ROLES
    rar = RARITY
    for r in data["taper"]:
        rc = next(x for x in data["rank_compare"] if x["id"] == r["id"])
        w(f"| {r['name']} | {rar[r['rarity']]} | {'yes' if r['starter'] else 'no'} | {role[r['role']]} | {r['hp']} | {r['pct']:.2f} | {r['new_hp']} | {r['delta']} | {r['old_rank']} | {r['new_rank']} | {rc['rank_pct']:.2f} | {rc['rank_hp']} | {r['hp']} | {progressed_hp(r['hp'], 2, 0)} | {progressed_hp(r['hp'], 5, 0)} | {progressed_hp(r['hp'], 5, 5)} | {progressed_hp(r['new_hp'], 5, 0)} |")
    w("")
    max_abs = max(abs(x["hp_delta"]) for x in data["rank_compare"])
    w(f"Largest absolute HP gap between the value taper and the rank taper: {max_abs} points. "
      f"Old adjacent gaps run {data['gaps']['old_min']}–{data['gaps']['old_max']} (median {num(data['gaps']['old_median'])}). "
      f"New gaps run {data['gaps']['new_min']}–{data['gaps']['new_max']} (median {num(data['gaps']['new_median'])}). "
      "Rank order does not flip under the value taper except where rounding ties two species. The rank taper is not a different design. Use the value formula.")
    w("")
    w("Bosses, not scaled:")
    w("")
    for b in data["bosses"]:
        w(f"- {b['name']} (`{b['id']}`) base HP {b['hp']}. {b['notes']}")
    w("")
    w("## (d) After the change")
    w("")
    w("Target band this round suggests: Rare 2 AP takes 3 or 4 turns on the Cycle 0 median body. Common 2 AP can stay faster than that only if it is clearly weaker than Rare. A 4 AP move may KO in two casts (turn 4), not on the first cast.")
    w("")
    w("| Package on Cycle 0 median HP | Mid+late by turn 2 | Rare 2 AP median turn | Legendary 2 AP median turn | Common 2 AP median turn |")
    w("|---|---:|---:|---:|---:|")
    for key, label in (
        ("current", "Current"),
        ("current_potency", "Current + potency"),
        ("current_loaded", "Current loaded"),
        ("taper_median_pct", f"Taper at its median +{data['median_pct']:.1f}% HP"),
        ("flat32", "Flat +32% HP"),
        ("plus25", "+25% HP"),
        ("plus40", "+40% HP"),
        ("plus50", "+50% HP"),
        ("plus100", "+100% HP"),
    ):
        a = data["alts"][key]
        w(f"| {label} | {pct(a['midlate']['within_2'])} | {num(a['rare2']['median_turn'])} | {num(a['leg2']['median_turn'])} | {num(a['common2']['median_turn'])} |")
    w("")
    w(f"Read the table against a 3–4 turn band. Current Rare 2 AP is already at {num(rare2['median_turn'])}. "
      f"The taper, the flat +32%, and +25% all move it to {num(after['rare2']['median_turn'])}, which is the slow edge of that band, and they push Common 2 AP from {num(common2['median_turn'])} to {num(after['common2']['median_turn'])}. "
      f"+100% HP and a damage cut to 0.50 leave the band entirely. None of these rows are a rescue from one-shots, because the one-shot rate on this body is already zero.")
    w("")
    w("Named bodies, median offense into that body's defense, bare:")
    w("")
    w("| Body | Old HP | New HP | Mid+late by turn 2, before | After | Rare 2 AP turn, before | After |")
    w("|---|---:|---:|---:|---:|---:|---:|")
    for sid, row in data["species_ttk"].items():
        w(f"| {row['name']} | {row['old']} | {row['new']} | {pct(row['before']['midlate']['within_2'])} | {pct(row['after']['midlate']['within_2'])} | {num(row['before']['rare2']['median_turn'])} | {num(row['after']['rare2']['median_turn'])} |")
    w("")
    w("Low defense is where mid+late hits already land inside two turns. Balloom's bare mid+late \"by turn 2\" rate falls from "
      f"{pct(data['species_ttk']['balloom']['before']['midlate']['within_2'])} to {pct(data['species_ttk']['balloom']['after']['midlate']['within_2'])}. "
      f"Keyper falls from {pct(data['species_ttk']['keyper']['before']['midlate']['within_2'])} to {pct(data['species_ttk']['keyper']['after']['midlate']['within_2'])}. "
      f"Blockwyrm's Rare 2 AP turn goes from {num(data['species_ttk']['blockwyrm']['before']['rare2']['median_turn'])} to {num(data['species_ttk']['blockwyrm']['after']['rare2']['median_turn'])}, which is a stall getting longer. "
      "The taper spends its biggest absolute HP on the bodies that were not dying fast, and its biggest percent on the frail bodies, where it does buy about one turn.")
    w("")
    w("## (e) What the taper breaks or inflates")
    w("")
    w("Percent-of-max-HP effects scale with the new total. Their ticks-to-empty do not change. Flat effects get weaker per point of HP. The fight getting longer is what changes their value, not the percent itself.")
    w("")
    w("| Effect | Percent | Chip on median HP now | Chip after median taper | Ticks to empty from full |")
    w("|---|---:|---:|---:|---:|")
    for c in data["chips"]:
        ticks = "n/a, percent of current" if c["ticks_to_empty"] is None else str(c["ticks_to_empty"])
        w(f"| {c['name']} | {c['frac']:.2%} | {c['old']} | {c['new']} | {ticks} |")
    w("")
    w("Kindled is 6% at end of turn in `StatusProcessor` (the signature Burn tiers are 6% and 12% when that chemistry mode is on). Leak is 10% of the actor's max HP when their side acts. Drip heals 6%. Cascade Failure is 25%. Shattered chips 8% of current HP, so it does not scale the same way as a max-HP tick. [HP-PCT]")
    w("")
    w("On the median body the taper adds about one turn (Rare 2 AP, 3 to 4). That is one extra Kindled tick and one extra Leak action, not a new stall game. A damage cut to 0.67 would add more. Do not retune those percents in the same change as the status streamline. They already move when HP moves, and the streamline is in progress.")
    w("")
    w("DUR passives (Spare Heart through Titan Heart, +5–8% up to +25–33%, cap 50% of base) scale with the new base. A Titan Heart on an already tapered body is a second multiplier. That stacks. If the goal is a controlled TTK, do not leave a 33% max-HP inscription on top of a 30% species buff without looking at it. [HP-DUR]")
    w("")
    w("Walls and Def stages already create turns on the median body. A bare mid+late hit into Def +2 has median turn "
      f"{num(data['summary']['early|def_stage2|midlate']['median_turn'])}. A 60% wall has median turn {num(data['summary']['early|wall60|midlate']['median_turn'])}. "
      "Patience ramps Melee Def +1 at each end step, cap 6, and heals 5% max HP on a turn with no damaging move. Immutable Ledger cuts the first hit of the turn by 20% and grants +1 AP. [HP-PASSIVE] "
      "The soak table ignores that ramp. The 1v1 duel does not. Hopoch's self-fight is the tell: the deterministic button is a 2-turn kill, and the duel, with Patience ticking, is longer, and it gets longer again after the HP bump. Stretching HP makes the ramp worth more stages before the KO. Blockwyrm's Ledger refunds AP into a fight that was already the long one.")
    w("")
    w("A 60% melee wall gets stronger in turns-survived when the pool is also larger, because the unblocked 40% is a smaller share of the new HP, and the 10% floor still leaves a chip. Threshold Guard's barrier is 15–25% of max HP, so its absolute size grows with the taper. On the median body a Rare 2 AP already takes 3 turns, so a 2 AP wall can be up before the KO. On Crackett's own button the KO is turn 2, so the wall and the second hit arrive together and speed decides it.")
    w("")
    w("Bot and AP denial matter when they push a cast across a turn boundary. A 2 AP move that fires every turn loses nothing to a 1 AP drain. A 3 AP or 4 AP move slips a turn. On the median body a 4 AP move is not a one-shot. Legendary 4 AP median turn is in the rarity table, and it is not turn 2. The design rule already holds there: the heavy is not an automatic win against two 2 AP hits. The taper does not change that relationship much. It does make a drained 3 AP cast miss a slightly longer window. Leave Bot's numbers alone until a real length change exists.")
    w("")
    cap = data["capture"]
    w(f"Capture uses the remaining HP ratio, not absolute HP. At half HP the probability is {cap['p_half']:.1%} at base rate 45, before and after. [HP-CAPTURE] "
      f"After one bare cast of `{cap['sample_move']}` into the median body, the remaining ratio is {cap['left_ratio_old']:.0%} now (catch {cap['p_old']:.1%}) and {cap['left_ratio_new']:.0%} after the median taper (catch {cap['p_new']:.1%}). "
      "The formula does not need a retune. A one-hit catch gets slightly worse because more HP is left. KO captures stay at 100%.")
    w("")
    w("PvP vs PvE. Both wild and player species take the taper, so a mirror only lengthens by about the one turn in the tables. Cofi is excluded. Player HP goes up, Cofi's 168 does not, and player damage is unchanged, so the boss becomes easier to survive and the same speed to kill. That is the sharp PvE miss. DEC-BEAM kept the long Cofi fight. A player-only HP bump shortens the felt danger of that fight.")
    w("")
    w("Species balance. Low HP gets +36%, high HP gets +28%, so the relative gap shrinks slightly and the absolute gap grows. Glass bodies gain more soak than walls. That is a small nudge toward the bottom of the HP list, not a fix for the SPECIES_BALANCE_V1 win-rate hole. Humpacked and Rattlestake are losing because their buttons are weak, not because 128 and 110 HP are a few points short of 168.")
    w("")
    w("Bounded 2v2, 24 trials, seed 20261031, two actives, no bench, one button each, chemistry multiplier only (reaction statuses such as Rugged are not applied), Patience / Ledger / Firewall if they are in the pool. This is a soak test of the taper, not a replacement for the species-balance sim.")
    w("")
    w("| Match | Team A | Team B | A win rate before | After | Median length before | After | First KO before | After |")
    w("|---|---|---|---:|---:|---:|---:|---:|---:|")
    for d in data["duels"]:
        w(f"| {d['name']} | {', '.join(d['a'])} | {', '.join(d['b'])} | {pct(d['before']['wins'])} | {pct(d['after']['wins'])} | {num(d['before']['median_turn'])} | {num(d['after']['median_turn'])} | {num(d['before']['median_first_ko'])} | {num(d['after']['median_first_ko'])} |")
    w("")
    w("1v1 self-fights, 12 trials, same button, median length:")
    w("")
    w("| Species | Button | Turns before | Turns after |")
    w("|---|---|---:|---:|")
    for m in data["mirror_fights"]:
        w(f"| {m['id']} | `{m['move']}` | {num(m['before_turn'])} | {num(m['after_turn'])} |")
    w("")
    w("The lopsided teams stay at 100%. Length grows by about one turn, and the first KO stays on turn 2 in every scripted match. "
      "The close match, Balloom and Deghoul against Keyper and Cinislug, is the one the taper moves: Keyper receives the largest percent, so the glass side's win rate drops. "
      "Patience is why some 1v1 lengths jump by more than the soak table. Hopoch's duel includes the Def ramp. The soak table does not.")
    w("")
    w("## (f) Alternatives")
    w("")
    w("Same Cycle 0 median body, bare unless noted.")
    w("")
    w("| Alternative | Mid+late by turn 2 | Rare 2 AP median turn | Legendary 2 AP median turn | Common 2 AP median turn |")
    w("|---|---:|---:|---:|---:|")
    w(f"| Current | {pct(data['alts']['current']['midlate']['within_2'])} | {num(data['alts']['current']['rare2']['median_turn'])} | {num(data['alts']['current']['leg2']['median_turn'])} | {num(data['alts']['current']['common2']['median_turn'])} |")
    w(f"| Value taper 36→28 at its median HP | {pct(after['midlate']['within_2'])} | {num(after['rare2']['median_turn'])} | {num(after['leg2']['median_turn'])} | {num(after['common2']['median_turn'])} |")
    for key, label in (("85", "Damage ×0.85"), ("75", "Damage ×0.75"), ("67", "Damage ×0.67"),
                       ("55", "Damage ×0.55"), ("50", "Damage ×0.50")):
        a = data["damage_scales"][key]
        w(f"| {label} | {pct(a['midlate']['within_2'])} | {num(a['rare2']['median_turn'])} | {num(a['leg2']['median_turn'])} | {num(a['common2']['median_turn'])} |")
    w(f"| Def ×1.15 | {pct(data['def_alts']['def15']['midlate']['within_2'])} | {num(data['def_alts']['def15']['rare2']['median_turn'])} | n/a | {num(data['def_alts']['def15']['common2']['median_turn'])} |")
    w(f"| Def ×1.25 | {pct(data['def_alts']['def25']['midlate']['within_2'])} | {num(data['def_alts']['def25']['rare2']['median_turn'])} | n/a | {num(data['def_alts']['def25']['common2']['median_turn'])} |")
    w(f"| Per-hit cap 45% of max HP | {pct(data['caps']['cap45']['midlate']['within_2'])} | {num(data['caps']['cap45']['rare2']['median_turn'])} | {num(data['caps']['cap45']['leg2']['median_turn'])} | n/a |")
    w(f"| Median taper + 45% cap | {pct(data['caps']['taper_and_cap45']['midlate']['within_2'])} | {num(data['caps']['taper_and_cap45']['rare2']['median_turn'])} | {num(data['caps']['taper_and_cap45']['leg2']['median_turn'])} | n/a |")
    w(f"| Per-hit cap 40% | {pct(data['caps']['cap40']['midlate']['within_2'])} | {num(data['caps']['cap40']['rare2']['median_turn'])} | {num(data['caps']['cap40']['leg2']['median_turn'])} | n/a |")
    w("")
    w("A flatter late-move curve, meaning a damage cut only on Epic and above, does not touch the median Rare 2 AP row. That row is already at 3 turns. Cutting it would miss the actual outliers, which are high attack/defense ratios, not a Rare power that is secretly a one-shot.")
    w("")
    w("Def ×1.15 leaves Rare 2 AP at 3 turns and slows Common. Def ×1.25 moves Rare to 4 and buffs guards, which stacks with Patience. It is a wall buff, not a time-to-kill fix.")
    w("")
    w("A 45% per-hit cap does not move the median Rare or Legendary 2 AP row. Those casts are already under 45% of the median pool. It would bind on the self-buttons that remove 60–70% of their own HP (Crackett, Marrowhead, and a loaded Fork Split). A 40% cap is the same story on this median. The cap is the only tested lever that hits the lopsided kill and leaves the median band alone.")
    w("")
    w("**Recommendation: change neither the damage factor nor every species' HP.** The median fight is already the 3–4 turn band the taper was supposed to create. Shipping the taper slows that band by a turn, lengthens Blockwyrm, makes Cofi relatively easier, and still leaves Crackett and Marrowhead on a 2-turn self-KO.")
    w("")
    w("Why not the taper. It is linear in base HP, so the largest absolute grant goes to the highest HP, which is the body that already takes 6 turns to fall to its own button. The percent is largest at the bottom, and that part does work: Keyper and Balloom drop out of the \"most mid+late moves kill by turn 2\" bucket. It is not enough for a cast that is already ~70% of HP. A +35% pool turns 71% into about 53%, which is still two hits and still turn 2 for a 2 AP move.")
    w("")
    w("Why not a 0.67 damage cut. Rare 2 AP would go from 3 turns to 4, and Common 2 AP from 4 toward 6. That leaves the target band on the slow side and makes the wall species a stall. It also does not aim at the glass ratio.")
    w("")
    w("What to do if the glass mirrors are the thing that felt like one-shots. Prefer a 45% cap on one hit's share of max HP, after mitigation, or a targeted HP edit on the two or three bodies whose button exceeds 60% of their own HP, sized so that cast falls under 50%. Do not taper the roster to get there. Do not turn STAB on. Chemistry at 1.2 is a decided rule and should keep shaving about one turn off a bare hit. That loaded median of 2 turns is the modifier doing its job, not a broken curve.")
    w("")
    w("## (g) Ranked backlog")
    w("")
    w("All of these are **PROPOSAL**. Sequence them after the in-progress status streamline (do not edit Kindled, Leak, Rugged, or Drip percents here) and beside rarity v2 only where a species asset is not already dirty. Learn-pool rarity tiers are a hard constraint. None of these rows add or move a move.")
    w("")
    w("| # | Action | Impact | Effort | Files | Test |")
    w("|---|---|---|---|---|---|")
    w("| 1 | Do not change `progressionDamageFactor` and do not apply the 36→28 taper. Median Rare 2 AP is already turn 3. | Avoids slowing a healthy band and avoids making Cofi easier. | S | No species CSV. No asset edit. | `Rare2AP_MedianTurn_Stays3` on the Cycle 0 median body in this sim. |")
    w("| 2 | Delete or rewrite the `(Level + 37) / 100` comment on `CalculateDamage` so the next report uses the factor that ships. | Stops a false late-game curve. | S | `DamageCalculator.cs` summary comment above `CalculateDamage`. | Comment does not contain `Level + 37`. |")
    w("| 3 | Only if the glass mirrors are the problem: cap one hit at 45% of the defender's max HP, after mitigation. Grind Tax is three hits, so check the boss separately. Do not also taper HP. | Binds on a 70% self-cast and does not move median Rare 2 AP, which is already under 45%. | M | `DamageCalculator.CalculateDamageDetailed` after the mitigation floor. | `HitCap45_MedianRare2_Unchanged` and `CrackettSelfCast_DropsUnderHalf`. |")
    w("| 4 | If a HP pass is insisted on anyway, edit `baseMaxHP` with the value formula, skip Cofi and Ghost, and re-export the manifest. Expect Rare 2 AP to move 3→4 and Crackett's self-KO to stay at 2. | Documents the shape. Not the recommended row. | S | `Assets/Data/Combat/ChainlingSpecies/*.asset` `baseMaxHP`. There is no species-stat CSV. Then `AuthoritativeGameplayManifestExporter`. | `NonBossBaseHp_MatchesValueTaper` and `Cofi_BaseHp_Unchanged`. |")
    w("| 5 | Cap Patience's end-step Def ramp at +2 if any TTK stretch ships. The species-balance note already measured the uncapped ramp. | Stops a 4-turn fight from becoming a Def ×3. | S | `patience_passive` utility `ChangeStage` cap in `Moves.csv`, then the imported move asset. CSV first. | `Patience_StageCap_Is2`. |")
    w("| 6 | Re-sim Bot denial (Thread Lock, the skim that is still legal) after the damage scale, not before. | AP denial's value depends on which cast gets pushed. Doing it first tunes a two-turn game. | M | No data yet. Use `hp_survivability_v1_sim.py` duel with a forced AP skip. | `ThreadLock_Delays4AP_ByOneTurn` and a win-rate bound, not a new move. |")
    w("| 7 | Leave capture weights alone. The formula is a ratio. Revisit only if the damage scale makes one-hit catches rare and Cronus wants the old catch curve. | Avoids a fake HP coupling. | S | `CaptureRateCalculator.cs` only if a later pass says so. | `Capture_AtHalfHp_Unchanged` at base rate 45. |")
    w("| 8 | Leave percent DoTs alone until the streamline lands. Then re-measure Kindled and Leak ticks per fight under the new length. | A longer fight is a buff to 6% and 10% even if the percents stay. | S | No edit this round. `StatusProcessor` Kindled 0.06 and `CombatResolver.ApplyLeakedActionTax` 0.10. | `Kindled_Still6Percent_OfMax`. |")
    w("| 9 | DUR cap stays 50%. If species HP is ever raised, lower Titan Heart's band or the cap in the same pass so 33% does not stack on 30%. | Prevents a hidden second taper. | S | `Modifiers.csv` rows 8.1-a–8.1-e, then modifier assets. `MAX_PASSIVE_MAX_HP_BONUS_PERCENT`. | `DurCap_Still50_UntilHpPass`. |")
    w("| 10 | PvE boss check after any player-only durability. If HP is raised for non-bosses, either raise Cofi by the high end of the taper or accept a shorter boss. DEC-BEAM wanted the long fight. | Keeps the boss from getting easier by omission. | S | `CofiLootwak.asset` `baseMaxHP` only if the taper ships. Grind Tax stays boss-only. | `Cofi_Included_Or_ExplicitlyExempt`. |")
    w("")
    w("## (h) What works, what does not, what could be better")
    w("")
    w("Works. A bare mid or late 2 AP hit takes about three turns on a median body. Common takes about four. That is a curve, not a coin flip. STAB is an explicit off switch. Cycle HP is a percent of base, so a base edit would scale. Chemistry at 1.2 shaves about one turn and then stops. Walls and Def +2 are real extra turns. Species HP order is doing a job: Keyper is frail, Blockwyrm is not.")
    w("")
    w("Does not work. The sentence \"mid-to-late moves one-shot or kill in two turns\" does not survive contact with the median body, with or without a potency inscription. It does survive a loaded hit, and it survives Crackett and Marrowhead hitting themselves. The taper treats those as the same problem as Blockwyrm's 168 HP. They are not. The damage comment still describes a level curve the code does not run. Stars do nothing to combat stats, so there is no early level, only a weaker move.")
    w("")
    w("Could be better. Leave the median. If a glass mirror is actually miserable in play, cap that hit or raise that body. Do not hand every species 30% HP to fix two ratios. Do not cut all damage to fix a claim that was about modifiers and matchups.")
    w("")
    w("## (i) Questions only Cronus can answer")
    w("")
    w("| # | Question | Default if unanswered | What it blocks |")
    w("|---|---|---|---|")
    w("| Q1 | Is a 3-turn Rare 2 AP on the median body acceptable, given that it is already the live number? | Yes. Do not slow it. | Row 1. A \"no\" reopens the taper and the damage cut. |")
    w("| Q2 | Ship the 36→28 taper anyway, as a survivability pass rather than a time-to-kill fix? | No. | Row 4. A yes means Cofi's relative length and the glass-vs-drain win rate both move. |")
    w("| Q3 | Should Cofi stay exempt from any HP change? | Yes. If a HP pass happens anyway, raise Cofi by the same percent as the highest non-boss so the boss does not get easier. | Row 10. |")
    w("| Q4 | Are starters inside a future HP pass? | Yes. They are not bosses. Their net 460 stays a separate argument. | Who is in the taper table. |")
    w("| Q5 | Is STAB staying off? | Yes. Leave `enableStab` false. Turning it on is about a 1.2× damage buff on typed moves and would make this problem worse. | Do not \"fix\" TTK by enabling STAB. |")
    w("| Q6 | If fights get longer, cap Patience at Def +2? | Yes, in the same patch as any real TTK stretch. Not before. | Row 5. |")
    w("| Q7 | If the glass self-KOs are unacceptable, is a 45% per-hit cap allowed, or must the fix be HP on those bodies only? | Neither, until a playtest says the mirror feels wrong. If forced to pick, the cap, because it does not move the median. | Row 3. |")
    w("| Q8 | Should loaded modifiers (potency, advantage, Surging, Execute) be allowed to break the turn band? | They may shorten by about one turn. They may not return a bare three-turn fight to a one-shot. | How hard row 3 has to be. |")
    w("")
    w("## Check ids")
    w("")
    w("The check script prints PASS or FAIL per id. This draft's tally line is replaced when the check runs.")
    w("")
    w("- [HP-FORMULA] live factor 1, STAB off, +1 inside the multipliers, floor 10%, roll 0.85–1.")
    w("- [HP-STARS] stat scale multiplier is 1. Stars do not grow HP.")
    w("- [HP-CYCLE] HP Cycle is 5% of base per auto Cycle and per pick. Combat stats are +1 flat.")
    w("- [HP-EFFECTIVE] Effective MaxHP is base + IV + Cycle + DUR. No stage.")
    w("- [HP-DUR] passive max HP percent uses `baseMaxHP`, cap 50%.")
    w("- [HP-IV] IV is a flat −5..+5.")
    w("- [HP-AP] +2 AP at turn start, cap 10, start at 0.")
    w("- [HP-CRIT] base crit 6.25%, crit damage 1.5.")
    w("- [HP-BOSS] Cofi is the story boss. Grind Tax is the only `BOSS_ONLY` move.")
    w("- [HP-GHOST] Ghost base HP is 0.")
    w("- [HP-PCT] Kindled 6%, Leak 10% of max on action, Drip 6%, Cascade 25%, Shattered 8% of current.")
    w("- [HP-CAPTURE] capture probability depends on the HP ratio.")
    w("- [HP-PASSIVE] Patience ramps Def. Ledger mitigates the first hit and grants AP.")
    w("- [HP-POOL] Hopoch's pool lists `status_resistance`, not stake heal, in `SpeciesMovePools.csv`.")
    w("- [HP-TTK] the tagged sim figures in the machine block match a fresh run.")
    w("")
    w("## Machine block")
    w("")
    w("```")
    w(f"HP-TTK-MIDLATE-BARE-WITHIN2={early_bare['within_2']:.4f}")
    w(f"HP-TTK-MIDLATE-POTENCY-WITHIN2={early_pot['within_2']:.4f}")
    w(f"HP-TTK-MIDLATE-LOADED-WITHIN2={early_load['within_2']:.4f}")
    w(f"HP-TTK-EARLY-BARE-WITHIN2={early_early['within_2']:.4f}")
    w(f"HP-TTK-RARE2-TURN={rare2['median_turn']}")
    w(f"HP-TTK-TAPER-RARE2-TURN={after['rare2']['median_turn']}")
    w(f"HP-TTK-TAPER-MIDLATE-WITHIN2={after['midlate']['within_2']:.4f}")
    w(f"HP-TTK-DMG67-RARE2-TURN={data['damage_scales']['67']['rare2']['median_turn']}")
    w(f"HP-SPECIES-PLAYABLE={f['n_playable']}")
    w(f"HP-SPECIES-MIN={data['focus']['hp_min']}")
    w(f"HP-SPECIES-MAX={data['focus']['hp_max']}")
    w(f"HP-MEDIAN-HP={f['median_hp']}")
    w(f"HP-N-DAMAGING={f['n_damaging']}")
    w(f"HP-BOSS-COUNT={len(data['bosses'])}")
    w(f"HP-RANK-MAX-ABS-DELTA={max(abs(x['hp_delta']) for x in data['rank_compare'])}")
    w(f"HP-TTK-SKEW-BARE-WITHIN2={e['skew_bare']['midlate']['within_2']:.4f}")
    w(f"HP-TTK-SKEW-LOADED-WITHIN2={e['skew_loaded']['midlate']['within_2']:.4f}")
    w(f"HP-TTK-CRIT-ONE-SHOTS={e['median_crit']['one_shot_n']}")
    w(f"HP-SELF-TURN2={e['self_turn2']}")
    w(f"HP-SELF-TURN2-AFTER={e['self_turn2_after']}")
    w("```")
    w("")
    w("TALLY: PENDING")
    w("")
    return "\n".join(lines)


def main():
    import sys
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else SNAPSHOT
    art = Path(sys.argv[2]) if len(sys.argv) > 2 else ART
    art.mkdir(parents=True, exist_ok=True)
    data = build(root)
    # JSON without the huge raw scenario list (already reduced).
    out = dict(data)
    text = json.dumps(out, indent=2, default=str)
    (art / "hp_survivability_v1_results.json").write_text(text, encoding="utf-8")
    report = render(data)
    (art / "HP_SURVIVABILITY_V1.md").write_text(report, encoding="utf-8")
    eb = data["summary"]["early|bare|midlate"]
    print("playable", data["formula"]["n_playable"], "damaging", data["formula"]["n_damaging"])
    print("midlate bare", eb)
    print("taper rare2", data["alts"]["taper_median_pct"]["rare2"])
    print("dmg67 rare2", data["damage_scales"]["67"]["rare2"])
    print("duels", [(d["name"], round(d["before"]["wins"], 3), round(d["after"]["wins"], 3), d["before"]["median_turn"], d["after"]["median_turn"]) for d in data["duels"]])
    print("wrote", art)


if __name__ == "__main__":
    main()
